#!/usr/bin/env python3
"""
snapshotter_liveness_monitor.py — two external tripwires on the price archive.

WHY THIS EXISTS
  On ~2026-07-28 Scryfall changed its bulk-index schema, `price_snapshotter.py` died, and
  `price_history.sqlite` stopped growing for NINE DAYS. Nobody noticed. Scryfall serves no
  price history, so those nine days are gone for good. Worse, the automated backup *masked*
  the failure: it kept producing a daily .gz of a FROZEN db, so every "did a backup run
  today?" check read healthy. The standing anti-pattern, again: a quiet signal is not a live
  one, and a frozen archive is indistinguishable from a healthy one to every check we
  previously ran.

  This closes the DETECTION gap only. The fetch bug itself was fixed in 8d8b61c / 9fe6ce8.

WHAT IT DOES (per run, read-only against everything precious)
  Tripwire A — archive liveness (primary).
      staleness = today_utc - MAX(snapshot_date); alarm when staleness > --max-staleness-days.
      Plus a RELATIVE row-count floor: the newest day must hold >= 90% of the median of the
      7 snapshot days before it. Absolute floors rot — the card universe grows with every
      set — so the floor is always relative. This is what catches "it ran, but only wrote
      half a universe."
  Tripwire B — backup non-progress (secondary, defense-in-depth).
      Alarm when the newest retained backup has the same CONTENT as the one before it.
      A watches the source, B watches the mirror; either failing alone is caught.
  Tripwire C — interior gaps (days missing INSIDE the series). See check_interior_gaps.
  Tripwire D — content stall (added 2026-09-29, D-2026-09-29-1).
      Alarm when a snapshot day changed far fewer `usd` values than normal: fewer than 50%
      of the median of the 7 prior CLEAN single-day intervals. On 2026-09-26..28 Scryfall
      kept regenerating its bulk file (fresh `updated_at` every day) with prices frozen at
      09-25; rows, counts, dates and backups were all perfect and A/B/C stayed green. The
      bulk `updated_at` is a REGENERATION stamp, not a content stamp, so nothing upstream
      can tell us a price feed stalled. Counting what actually changed is the only detector.

HOST_DOWN vs JOB_BROKEN — the thing that decides whether this survives to October
  A monitor on this host cannot alarm about this host being down: when the PC is off, the
  snapshot job and this monitor are both off. A naive 1-day threshold therefore fires every
  time the machine sleeps through a night (2026-08-26 is missing from the archive for
  exactly that reason), and a monitor that cries wolf on every long weekend gets dismissed —
  which converts a silent failure into an IGNORED one, strictly worse than no monitor.

  So the monitor keeps its own heartbeat: one UTC date per run, in the state file. When it
  finds a gap in `snapshot_date` it asks whether it was itself alive across that gap.

      heartbeats CONTINUOUS across the gap  -> JOB_BROKEN  (loud; escalates by email)
      heartbeats ABSENT across the gap      -> HOST_DOWN   (informational; no escalation)
      no heartbeat at or before the last good day
                                            -> NO_BASELINE (unknown; NEVER reported as OK)

  HOST_DOWN is a positive claim, so it requires positive evidence: an ANCHOR heartbeat on or
  before MAX(snapshot_date), proving the monitor was running before the gap opened. Without
  that anchor, absence of heartbeats is uninformative and we say so rather than guessing.
  A partially-heartbeaten gap resolves to JOB_BROKEN: one day where the host was demonstrably
  up and nothing got written is the real failure, and the loud direction is the safe one.

TWO MEASURED FACTS THAT CHANGED THE DESIGN (2026-08-28) — do not "simplify" these away
  1. Backup .gz files of IDENTICAL content are never byte-identical. Python's gzip writes a
     4-byte MTIME into the header, so two backups of a frozen db differ in bytes 5-8 and
     agree everywhere else. The brief's literal "byte-identical .gz" test would therefore
     NEVER fire — it is theater. Verified against the real incident files: the Aug-01 and
     Aug-03 backups are both exactly 34,972,144 B (same compressed body, different stamp).
     So B compares SIZE first (free, and the true discriminator — a changed db compresses to
     a different length) and, only on a size tie, the sha256 of the DECOMPRESSED stream.
     tests/test_snapshotter_liveness_monitor.py::test_b_teeth_naive_byte_compare_is_blind
     pins this: the naive implementation is shown silent on frozen input before the real one
     is shown alarming.
  2. The backup .gz files are written by the SYSTEM-account task and are NOT READABLE by
     Anthony's user account (only the one hand-made file is). A monitor that "checks" files
     it cannot open would report health forever. So B PROBES readability (one byte from each
     file) even on the fast size-differs path, and an unreadable backup is an ALARM, not a
     skip. Schedule this as SYSTEM — see snapshotter_liveness_monitor_setup_2026-08-28.md.

ALARM CHANNEL (ratified 2026-08-27, D-2026-08-27-2)
  Email primary, sentinel file secondary. A log line and an exit code are what failed us in
  July, so neither is the channel. An alarm that cannot be DELIVERED is itself a failure: if
  escalation is required and email is unconfigured or the send raises, the run still exits 1
  and says UNDELIVERABLE in the sentinel — it never downgrades to quiet.

USAGE
  python snapshotter_liveness_monitor.py                    # check the default archive
  python snapshotter_liveness_monitor.py --db PATH --backup-dir DIR --state PATH
  python snapshotter_liveness_monitor.py --now 2026-08-28   # deterministic "today" (tests)
  python snapshotter_liveness_monitor.py --no-email         # evaluate, never send
  python snapshotter_liveness_monitor.py --json             # machine-readable status
  python snapshotter_liveness_monitor.py --selftest-email   # prove the channel works, exit

UNATTENDED-RUN NOTE
  stdout/stderr are reconfigured to errors="replace" on entry. Task Scheduler redirects to a
  log under the machine's ANSI/OEM codepage, and an em dash in a status line is enough to
  kill the process under cp437 -- which would turn a healthy morning into a contentless
  exit-1 false alarm. Measured, then fixed; see test U1.

EXIT CODES
  0  OK       — a positive health verdict: archive fresh, rows sane, backups progressing.
  1  ALARM    — JOB_BROKEN / ROW_FLOOR / BACKUP_FROZEN / BACKUP_UNREADABLE / ARCHIVE_MISSING
                / GAP_JOB_MISS / GAP_RUN_EXCEEDS_TOLERANCE / CONTENT_STALL.
  2  UNKNOWN  — HOST_DOWN, NO_BASELINE, or not enough history yet. Deliberately NOT 0:
                "we could not tell" must never be encoded as "healthy".
  3  the monitor itself broke (bad path, unreadable state, unexpected exception).

CONFIG (email; environment only — no secret is ever read from, or written to, the repo)
  ORACLE_ALARM_SMTP_HOST   ORACLE_ALARM_SMTP_PORT (default 587)
  ORACLE_ALARM_SMTP_USER   ORACLE_ALARM_SMTP_PASSWORD
  ORACLE_ALARM_EMAIL_FROM (default: SMTP_USER)   ORACLE_ALARM_EMAIL_TO
"""

from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import hashlib
import json
import os
import smtplib
import socket
import sqlite3
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from email.message import EmailMessage
from pathlib import Path
from statistics import median

# ----------------------------------------------------------------------------------------
# CONFIG — edit for this machine. Everything below the block is generic.
# Paths mirror backup_price_archive.py deliberately: the monitor must look at exactly the
# file set the backup script manages, or it is watching something else.
# ----------------------------------------------------------------------------------------
DEFAULT_DB          = Path(r"C:\dev\the-oracle-mtg\price_history.sqlite")
DEFAULT_BACKUP_DIR  = Path(r"C:\dev\oracle-backups")
DEFAULT_STATE       = Path(r"C:\dev\oracle-backups\liveness_state.json")
DEFAULT_SENTINEL    = Path(r"C:\dev\oracle-backups\price_archive_ALARM.txt")
DEFAULT_STATUS_FILE = Path(r"C:\dev\oracle-backups\price_archive_status.json")

TABLE       = "price_history"
FILE_PREFIX = "price_history_"          # -> price_history_YYYY-MM-DD.sqlite.gz
FILE_SUFFIX = ".sqlite.gz"

MAX_STALENESS_DAYS   = 1        # ratified 2026-08-27: alarm when staleness > 1 day
ROW_FLOOR_FRACTION   = 0.90     # ratified: newest day must hold >= 90% of the trailing median
ROW_FLOOR_WINDOW     = 7        # ...median over the 7 snapshot days before the newest
ROW_FLOOR_MIN_DAYS   = 3        # fewer than this = no baseline; say UNKNOWN, never OK
INTERIOR_GAP_WINDOW_DAYS = 30   # ratified 2026-08-28: how far back Tripwire C looks for holes
SNAP_TOLERANCE_DAYS      = 3    # the analysis tolerates a 3-day backward-only snap; a missing
                                # RUN this long breaks it regardless of what caused the run
# Tripwire D (content stall). Validated read-only against the live archive 2026-09-29: over
# the 57 scoreable intervals 2026-07-24..09-29 this fires on exactly 09-26, 09-27 and 09-28
# (0.017x / 0.001x / 0.001x of baseline) and nowhere else. The lowest legitimate day is
# 0.90x (09-12), so any floor from ~0.2 to ~0.85 behaves identically; 0.50 sits mid-margin.
# Catch-up days after a missing day run 1.34x-2.26x and can never trip a LOWER bound.
CONTENT_FLOOR_FRACTION     = 0.50  # alarm when changed-usd < 50% of the baseline median
CONTENT_BASELINE_WINDOW    = 7     # median over the 7 most recent CLEAN baseline intervals
CONTENT_MIN_BASELINE       = 5     # fewer clean intervals than this = no baseline; never OK
CONTENT_LOOKBACK_SNAPSHOTS = 30    # snapshot days read per run (~2 s on the live archive)
HEARTBEAT_KEEP_DAYS  = 180      # bounded state file
STATE_VERSION        = 1
# ----------------------------------------------------------------------------------------

OK, INFO, ALARM = "OK", "INFO", "ALARM"

# Instrumentation. Tripwire B must stay on its O(1) path in the normal case; a monitor that
# decompresses ~640 MB every morning is a monitor that gets unscheduled. Tests assert this
# counter stays 0 when the sizes differ — a counter has teeth where a stopwatch alone does not.
DECOMPRESS_COUNT = 0


def reset_instrumentation() -> None:
    global DECOMPRESS_COUNT
    DECOMPRESS_COUNT = 0


@dataclass
class Finding:
    """One tripwire's verdict. `severity` decides escalation; `code` is the stable label."""
    tripwire: str
    code: str
    severity: str
    headline: str
    detail: dict = field(default_factory=dict)

    def line(self) -> str:
        return f"[{self.severity:<5}] {self.tripwire}: {self.code} — {self.headline}"


# --------------------------------------------------------------------------------------- #
# State (the heartbeat log) — the only thing this program writes, and never inside the repo
# --------------------------------------------------------------------------------------- #

def load_state(path: Path) -> dict:
    """Read the heartbeat state. A missing file is a legitimate first install, not an error.

    A CORRUPT file is different: we refuse to invent a baseline out of it, so we return an
    empty state and flag it, which downgrades classification to NO_BASELINE rather than
    silently letting a garbage file read as "the monitor was down".
    """
    if not path.exists():
        return {"version": STATE_VERSION, "heartbeats": [], "_missing": True}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"version": STATE_VERSION, "heartbeats": [], "_corrupt": str(exc)}
    if not isinstance(data, dict) or not isinstance(data.get("heartbeats"), list):
        return {"version": STATE_VERSION, "heartbeats": [], "_corrupt": "unexpected shape"}
    return data


def heartbeat_dates(state: dict) -> set[_dt.date]:
    out: set[_dt.date] = set()
    for s in state.get("heartbeats", []):
        try:
            out.add(_dt.date.fromisoformat(str(s)))
        except ValueError:
            continue                      # a junk entry is dropped, never guessed at
    return out


def record_heartbeat(state: dict, today: _dt.date, now_iso: str,
                    gap_dates: list[str] | None = None,
                    stall_dates: list[str] | None = None) -> dict:
    """Append today's heartbeat and bound the history. Called AFTER classification, so the
    current run can never vouch for itself across the gap it is judging.

    `gap_dates` are the interior gaps Tripwire C saw THIS run. Persisting them is what makes a
    gap news exactly once. Same ordering rule as the heartbeat: recorded only after the verdict
    is formed, never before, or a run would acknowledge a gap it had not yet reported."""
    dates = heartbeat_dates(state)
    dates.add(today)
    cutoff = today - _dt.timedelta(days=HEARTBEAT_KEEP_DAYS)
    kept = sorted(d for d in dates if d >= cutoff)

    gaps = known_gap_dates(state)
    for g in (gap_dates or []):
        try:
            gaps.add(_dt.date.fromisoformat(str(g)))
        except ValueError:
            continue
    gaps_kept = sorted(d for d in gaps if d >= cutoff)

    # Tripwire D's stalled days: same news-once rule, same after-the-verdict ordering.
    stalls = known_stall_dates(state)
    for g in (stall_dates or []):
        try:
            stalls.add(_dt.date.fromisoformat(str(g)))
        except ValueError:
            continue
    stalls_kept = sorted(d for d in stalls if d >= cutoff)

    return {
        "version": STATE_VERSION,
        "heartbeats": [d.isoformat() for d in kept],
        "known_gaps": [d.isoformat() for d in gaps_kept],
        "known_stalls": [d.isoformat() for d in stalls_kept],
        "first_run_utc": state.get("first_run_utc") or now_iso,
        "last_run_utc": now_iso,
        "host": socket.gethostname(),
    }


def write_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(path)                     # atomic: a killed run never leaves half a baseline


# --------------------------------------------------------------------------------------- #
# Tripwire A — archive liveness + relative row floor
# --------------------------------------------------------------------------------------- #

def archive_day_counts(db: Path) -> list[tuple[_dt.date, int]]:
    """(snapshot_date, rows) newest-first, read-only.

    `?mode=ro` is not decoration: the daily job may hold the db when this runs, and the
    archive is non-regenerable. Read-only means this program cannot be the thing that
    damages it, no matter what else is wrong.
    """
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            f"SELECT snapshot_date, COUNT(*) FROM {TABLE} "
            "GROUP BY snapshot_date ORDER BY snapshot_date DESC"
        ).fetchall()
    finally:
        conn.close()
    out: list[tuple[_dt.date, int]] = []
    for stamp, n in rows:
        try:
            out.append((_dt.date.fromisoformat(str(stamp)), int(n)))
        except ValueError:
            continue
    return out


def classify_staleness(
    max_date: _dt.date,
    today: _dt.date,
    heartbeats: set[_dt.date],
    threshold_days: int,
    have_state: bool,
) -> Finding:
    """The heart of the monitor: is the archive stale, and if so, WHOSE fault is it?"""
    staleness = (today - max_date).days
    common = {"max_snapshot_date": max_date.isoformat(), "today_utc": today.isoformat(),
              "staleness_days": staleness, "threshold_days": threshold_days}

    if staleness <= threshold_days:
        return Finding("A/liveness", "FRESH", OK,
                       f"archive current — newest snapshot {max_date} ({staleness}d behind, "
                       f"tolerance {threshold_days}d)", common)

    # Days that provably should carry a snapshot and do not. `today` is excluded by the
    # threshold arithmetic, so today's job not having run yet is never counted against it.
    gap_days = [max_date + _dt.timedelta(days=i)
                for i in range(1, staleness - threshold_days + 1)]
    covered = sorted(d for d in gap_days if d in heartbeats)
    common |= {"gap_days": [d.isoformat() for d in gap_days],
               "gap_days_with_heartbeat": [d.isoformat() for d in covered]}

    # HOST_DOWN is a positive claim and needs positive evidence: proof the monitor was
    # already running before the gap opened. Without that anchor, "no heartbeats" is just
    # "we weren't here", which tells us nothing about the job.
    anchor = max((h for h in heartbeats if h <= max_date), default=None) if have_state else None
    common["anchor_heartbeat"] = anchor.isoformat() if anchor else None

    if anchor is None:
        return Finding("A/liveness", "NO_BASELINE", INFO,
                       f"archive is {staleness}d stale, but the monitor has no heartbeat at or "
                       f"before {max_date} — cannot tell a dead job from a powered-off PC. "
                       "NOT a health verdict.", common)
    if not covered:
        return Finding("A/liveness", "HOST_DOWN", INFO,
                       f"archive is {staleness}d stale and the monitor was down for the same "
                       f"days ({gap_days[0]}..{gap_days[-1]}) — the host was unavailable (off, "
                       "asleep, or the tasks disabled). Informational; the gap is unrecoverable "
                       "but nothing here is broken.", common)
    return Finding("A/liveness", "JOB_BROKEN", ALARM,
                   f"archive is {staleness}d stale while the monitor was UP on "
                   f"{', '.join(d.isoformat() for d in covered)} — the snapshot job ran or "
                   "should have run and wrote nothing. This is the July failure repeating.",
                   common)


def check_row_floor(day_counts: list[tuple[_dt.date, int]], fraction: float) -> Finding:
    """Relative floor: newest day vs the median of the ROW_FLOOR_WINDOW snapshot days before it.

    Relative, never absolute — the printed universe grows with every set, so any constant
    would either rot into uselessness or start false-alarming. Measured over snapshot days
    present, not calendar days, so a host-down gap does not drag the median around.
    """
    if not day_counts:
        return Finding("A/row-floor", "NO_ROWS", ALARM,
                       "archive contains no snapshot days at all", {})
    newest_date, newest_rows = day_counts[0]
    trailing = [n for _, n in day_counts[1:1 + ROW_FLOOR_WINDOW]]
    detail = {"newest_date": newest_date.isoformat(), "newest_rows": newest_rows,
              "trailing_days": len(trailing), "fraction": fraction}

    if len(trailing) < ROW_FLOOR_MIN_DAYS:
        return Finding("A/row-floor", "INSUFFICIENT_HISTORY", INFO,
                       f"only {len(trailing)} prior snapshot day(s) — need {ROW_FLOOR_MIN_DAYS} "
                       "before a median means anything. NOT a health verdict.", detail)

    med = median(trailing)
    floor = med * fraction
    detail |= {"trailing_median": med, "floor": floor,
               "ratio": (newest_rows / med) if med else None}
    if newest_rows < floor:
        return Finding("A/row-floor", "ROW_FLOOR", ALARM,
                       f"{newest_date} wrote {newest_rows} rows — below {fraction:.0%} of the "
                       f"trailing median {med:g} (floor {floor:.0f}). It ran, but it did not "
                       "write the whole universe.", detail)
    return Finding("A/row-floor", "ROWS_OK", OK,
                   f"{newest_date} wrote {newest_rows} rows ({newest_rows / med:.1%} of trailing "
                   f"median {med:g})", detail)


# --------------------------------------------------------------------------------------- #
# Tripwire C — interior gaps (days missing INSIDE the series)
# --------------------------------------------------------------------------------------- #

def known_gap_dates(state: dict) -> set[_dt.date]:
    """Gap days already reported by a previous run. Junk entries are dropped, never guessed at."""
    out: set[_dt.date] = set()
    for s in state.get("known_gaps", []):
        try:
            out.add(_dt.date.fromisoformat(str(s)))
        except ValueError:
            continue
    return out


def consecutive_runs(days: list[_dt.date]) -> list[list[_dt.date]]:
    """Group dates into runs of consecutive calendar days. Run LENGTH is what breaks the
    backward-only snap, so it is the unit that matters, not the raw count of missing days."""
    runs: list[list[_dt.date]] = []
    for d in sorted(days):
        if runs and (d - runs[-1][-1]).days == 1:
            runs[-1].append(d)
        else:
            runs.append([d])
    return runs


def check_interior_gaps(day_counts: list[tuple[_dt.date, int]], state: dict,
                        today: _dt.date, window_days: int) -> Finding:
    """Missing days inside the series — the blind spot every other tripwire shares.

    A and B are HEAD-OF-SERIES checks: staleness reads MAX(snapshot_date), the row floor reads
    the newest day, backup progress reads the newest .gz. A day that fails and is followed by a
    success therefore leaves all of them perfectly green. Two such holes (2026-08-12 and
    2026-08-26) sat undetected in the live archive until an ad-hoc audit on 2026-08-28 found
    them. Nothing in this monitor would ever have surfaced them.

    Escalation is deliberately narrow. Missed price days are NON-RECOVERABLE — Scryfall serves
    only the current snapshot — so a gap is news exactly once, and an alarm that fires every
    morning about a hole nobody can fill is precisely how an operator learns to ignore the
    monitor. That is the failure this whole system exists to prevent. New gaps escalate; gaps
    already recorded in state stay visible in the headline and detail, and stop shouting.

    Each gap is classified against the heartbeat log, which is what makes this diagnostic
    rather than a bare counter:
      * heartbeat present that day -> the host was up at 09:45 and the snapshot still is not
        there. JOB MISS. This is the alarming class, and it is Aug 12 / Aug 26's signature.
      * heartbeat absent, but inside heartbeat history -> the host was down. Unrecoverable,
        but nothing is broken.
      * earlier than heartbeat history -> UNVERIFIABLE. We refuse to guess. Claiming "host was
        down" about a day we hold no record of would be inventing evidence, and this program
        does not do that.
    """
    present = {d for d, _ in day_counts}
    if len(present) < 2:
        return Finding("C/gaps", "INSUFFICIENT_HISTORY", INFO,
                       f"only {len(present)} snapshot day(s) — too few for a gap to be "
                       "meaningful. NOT a health verdict.", {"snapshot_days": len(present)})

    newest = max(present)
    # Never look past the head: everything after `newest` is staleness, and Tripwire A owns it.
    window_start = max(min(present), today - _dt.timedelta(days=window_days - 1))
    missing: list[_dt.date] = []
    cur = window_start
    while cur <= newest:
        if cur not in present:
            missing.append(cur)
        cur += _dt.timedelta(days=1)

    hb = heartbeat_dates(state)
    earliest_hb = min(hb) if hb else None
    known = known_gap_dates(state)

    def classify(d: _dt.date) -> str:
        if earliest_hb is None or d < earliest_hb:
            return "unverifiable"
        return "job_miss" if d in hb else "host_down"

    classes = {d.isoformat(): classify(d) for d in missing}
    new = [d for d in missing if d not in known]
    runs = consecutive_runs(missing)
    detail = {
        "window_days": window_days,
        "window_start": window_start.isoformat(),
        "newest_snapshot": newest.isoformat(),
        "missing": [d.isoformat() for d in missing],
        "missing_count": len(missing),
        "new_count": len(new),
        "classification": classes,
        "runs": [{"start": r[0].isoformat(), "end": r[-1].isoformat(), "days": len(r)}
                 for r in runs],
        "snap_tolerance_days": SNAP_TOLERANCE_DAYS,
    }

    if not missing:
        return Finding("C/gaps", "NO_GAPS", OK,
                       f"no interior gaps in the last {window_days}d "
                       f"({window_start} .. {newest} contiguous)", detail)

    # A run at or beyond the snap tolerance breaks the analysis no matter WHY it happened, so
    # it escalates even when the cause is a benign host-down. Only a run containing something
    # new escalates -- an already-reported run has already been news.
    long_new = [r for r in runs
                if len(r) >= SNAP_TOLERANCE_DAYS and any(d not in known for d in r)]
    if long_new:
        w = long_new[0]
        return Finding("C/gaps", "GAP_RUN_EXCEEDS_TOLERANCE", ALARM,
                       f"{len(w)} consecutive days missing ({w[0]} .. {w[-1]}) — at or beyond "
                       f"the {SNAP_TOLERANCE_DAYS}-day backward-snap tolerance, so cards will be "
                       "DROPPED from any run covering this window, silently", detail)

    new_job_miss = [d for d in new if classes[d.isoformat()] == "job_miss"]
    if new_job_miss:
        return Finding("C/gaps", "GAP_JOB_MISS", ALARM,
                       f"{len(new_job_miss)} new gap day(s) with the host demonstrably UP "
                       f"({', '.join(d.isoformat() for d in new_job_miss)}) — the job did not "
                       "run or did not write, and the machine was not the reason", detail)

    tally = Counter(classes.values())
    breakdown = ", ".join(f"{v} {k}" for k, v in sorted(tally.items()))
    newness = f"{len(new)} new" if new else "none new"
    return Finding("C/gaps", "GAPS_KNOWN", OK,
                   f"{len(missing)} gap day(s) in the last {window_days}d "
                   f"({breakdown}; {newness}) — already reported, and unrecoverable, so this "
                   "is a standing note rather than an alarm", detail)


def gaps_from_findings(findings: list[Finding]) -> list[str]:
    """Pull the in-window gap list back out so main() can persist it AFTER classification."""
    for f in findings:
        if f.tripwire == "C/gaps":
            got = f.detail.get("missing", [])
            return [str(x) for x in got] if isinstance(got, list) else []
    return []


# --------------------------------------------------------------------------------------- #
# Tripwire D — content stall (prices stopped moving while everything else looked healthy)
# --------------------------------------------------------------------------------------- #

def known_stall_dates(state: dict) -> set[_dt.date]:
    """Stalled days already reported by a previous run. Junk entries are dropped."""
    out: set[_dt.date] = set()
    for s in state.get("known_stalls", []):
        try:
            out.add(_dt.date.fromisoformat(str(s)))
        except ValueError:
            continue
    return out


def archive_usd_churn(db: Path, lookback: int) -> list[tuple[_dt.date, _dt.date, int, int]]:
    """(day, previous snapshot day, changed-usd count, cards compared), oldest-first.

    One read-only query over the newest `lookback` snapshot days. Each day is compared with
    the PREVIOUS SNAPSHOT DAY, not the previous calendar day, so an interval after a missing
    day spans several days (and legitimately runs high). "Changed" is `usd IS NOT prev.usd`,
    so a NULL -> price transition counts as movement, matching the 2026-09-29 briefing's counts.
    Only cards present on both days are compared.
    """
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        lo = conn.execute(
            f"SELECT MIN(snapshot_date) FROM (SELECT DISTINCT snapshot_date FROM {TABLE} "
            "ORDER BY snapshot_date DESC LIMIT ?)", (lookback,)).fetchone()[0]
        if lo is None:
            return []
        rows = conn.execute(f"""
            WITH d AS (SELECT DISTINCT snapshot_date FROM {TABLE} WHERE snapshot_date >= ?),
                 dp AS (SELECT snapshot_date,
                               LAG(snapshot_date) OVER (ORDER BY snapshot_date) AS prev
                        FROM d)
            SELECT dp.snapshot_date, dp.prev, SUM(a.usd IS NOT b.usd), COUNT(*)
            FROM dp
            JOIN {TABLE} a ON a.snapshot_date = dp.snapshot_date
            JOIN {TABLE} b ON b.snapshot_date = dp.prev AND b.oracle_id = a.oracle_id
            WHERE dp.prev IS NOT NULL
            GROUP BY dp.snapshot_date, dp.prev
            ORDER BY dp.snapshot_date""", (lo,)).fetchall()
    finally:
        conn.close()
    out = []
    for day, prev, changed, compared in rows:
        try:
            out.append((_dt.date.fromisoformat(str(day)), _dt.date.fromisoformat(str(prev)),
                        int(changed or 0), int(compared or 0)))
        except ValueError:
            continue
    return out


def score_content(churn: list[tuple[_dt.date, _dt.date, int, int]],
                  floor: float) -> list[dict]:
    """Score every interval against the baseline built from the intervals BEFORE it. PURE.

    The baseline is the median of the most recent CONTENT_BASELINE_WINDOW CLEAN intervals, and
    two kinds of interval are kept OUT of it. Both exclusions are load-bearing:

      * STALLED intervals. Measured 2026-09-29: if stalled days feed the baseline, a sustained
        stall drags its own median down and the tripwire goes quiet after day 5 of a 10-day
        stall -- the monitor would learn to accept frozen data as normal. Excluding them keeps
        it firing every day for as long as the stall lasts.
      * Multi-day (catch-up) intervals. They legitimately carry several days of movement
        (1.34x-2.26x measured) and would inflate the median, making the floor harder to clear
        after every host-down night.

    The test is a LOWER bound only. A catch-up day is high by construction and is never an
    alarm; neither is a volatile market day.
    """
    baseline: list[int] = []
    scored = []
    for day, prev, changed, compared in churn:
        span = (day - prev).days
        rec = {"day": day, "prev": prev, "span_days": span, "changed": changed,
               "compared": compared, "baseline_n": len(baseline), "median": None,
               "ratio": None, "stall": False, "scoreable": False}
        if len(baseline) >= CONTENT_MIN_BASELINE:
            med = median(baseline[-CONTENT_BASELINE_WINDOW:])
            if med > 0:
                rec |= {"median": med, "ratio": changed / med, "scoreable": True,
                        "stall": changed < floor * med}
        scored.append(rec)
        if span == 1 and not rec["stall"]:
            baseline.append(changed)
    return scored


def check_content(db: Path, state: dict, floor: float,
                  lookback: int = CONTENT_LOOKBACK_SNAPSHOTS) -> Finding:
    """Tripwire D. Every interval in the lookback is scored, not only the newest one, for the
    same reason Tripwire C exists: a stalled day followed by a run the monitor missed (host
    down at 09:45) would otherwise never be looked at.

    Escalation mirrors C exactly. A stalled day is NON-RECOVERABLE -- Scryfall serves only the
    current snapshot -- so each stalled day is news exactly once: new stall days ALARM, days
    already recorded in `known_stalls` become a standing note in an OK headline. A stall that
    persists produces a NEW stalled day every morning, so it keeps alarming every morning.
    """
    churn = archive_usd_churn(db, lookback)
    scored = score_content(churn, floor)
    known = known_stall_dates(state)
    stalls = [r for r in scored if r["stall"]]
    new = [r for r in stalls if r["day"] not in known]
    newest = scored[-1] if scored else None

    def fmt(r):
        return {"day": r["day"].isoformat(), "prev": r["prev"].isoformat(),
                "span_days": r["span_days"], "changed": r["changed"],
                "baseline_median": r["median"],
                "ratio": round(r["ratio"], 4) if r["ratio"] is not None else None}

    detail = {"floor_fraction": floor, "baseline_window": CONTENT_BASELINE_WINDOW,
              "lookback_snapshots": lookback, "intervals": len(scored),
              "stalled": [r["day"].isoformat() for r in stalls],
              "new_stalled": [r["day"].isoformat() for r in new],
              "stall_intervals": [fmt(r) for r in stalls],
              "newest": fmt(newest) if newest else None}

    if new:
        days = ", ".join(r["day"].isoformat() for r in new)
        worst = min(new, key=lambda r: r["ratio"])
        return Finding("D/content", "CONTENT_STALL", ALARM,
                       f"{len(new)} snapshot day(s) with prices barely moving ({days}); worst "
                       f"{worst['day']} changed {worst['changed']} usd values vs a baseline "
                       f"median of {worst['median']:g} ({worst['ratio']:.1%}, floor "
                       f"{floor:.0%}). Rows exist and look fresh, but the prices are copies of "
                       "an earlier day. Treat these days as MISSING in every analysis "
                       "(D-2026-09-29-1).", detail)

    if newest is None or not newest["scoreable"]:
        have = newest["baseline_n"] if newest else 0
        if have >= CONTENT_MIN_BASELINE:
            why = (f"the baseline median is 0 changed usd values across {have} clean "
                   "interval(s) -- prices have not moved at all in the baseline, so a stall "
                   "cannot be told from normal")
        else:
            why = (f"only {have} clean single-day interval(s) before the newest snapshot -- "
                   f"need {CONTENT_MIN_BASELINE} before a churn median means anything")
        return Finding("D/content", "CONTENT_NO_BASELINE", INFO,
                       why + ". NOT a health verdict.", detail)

    if stalls:
        return Finding("D/content", "CONTENT_STALLS_KNOWN", OK,
                       f"{newest['day']} changed {newest['changed']} usd values "
                       f"({newest['ratio']:.0%} of baseline). {len(stalls)} earlier stalled "
                       f"day(s) in the last {lookback} snapshots "
                       f"({', '.join(r['day'].isoformat() for r in stalls)}) -- already "
                       "reported, so this is a standing note rather than an alarm", detail)

    return Finding("D/content", "CONTENT_OK", OK,
                   f"{newest['day']} changed {newest['changed']} usd values "
                   f"({newest['ratio']:.0%} of baseline median {newest['median']:g}; floor "
                   f"{floor:.0%})", detail)


def stalls_from_findings(findings: list[Finding]) -> list[str]:
    """Pull the stalled-day list back out so main() can persist it AFTER classification."""
    for f in findings:
        if f.tripwire == "D/content":
            got = f.detail.get("stalled", [])
            return [str(x) for x in got] if isinstance(got, list) else []
    return []


# --------------------------------------------------------------------------------------- #
# Tripwire B — backup non-progress
# --------------------------------------------------------------------------------------- #

def date_from_name(p: Path) -> _dt.date | None:
    """Same parse as backup_price_archive._date_from_name, on purpose.

    It also excludes hand-made files like
    `price_history_2026-08-06_manual_pre-jsonl-capture.sqlite.gz`, which are not part of the
    rotation and must not be compared against a scheduled one.
    """
    name = p.name
    if not (name.startswith(FILE_PREFIX) and name.endswith(FILE_SUFFIX)):
        return None
    try:
        return _dt.date.fromisoformat(name[len(FILE_PREFIX):-len(FILE_SUFFIX)])
    except ValueError:
        return None


def content_digest_gz(path: Path) -> str:
    """sha256 of the DECOMPRESSED stream, read in chunks.

    NOT the digest of the .gz file. Python's gzip stamps the current time into the 4-byte
    MTIME header field, so two archives of identical data differ as files and agree as
    content. Hashing the file is the version of this check that can never fire.
    """
    global DECOMPRESS_COUNT
    DECOMPRESS_COUNT += 1
    h = hashlib.sha256()
    with gzip.open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_readable(path: Path) -> None:
    """Open and read one byte. Raises OSError if we cannot actually read the file.

    `os.path.getsize` succeeds on files this account may not READ — which is the live
    situation here, since the backups are written by the SYSTEM task. Without this probe the
    size-differs fast path would report a healthy backup chain the monitor never opened.
    """
    with path.open("rb") as fh:
        fh.read(1)


def check_backups(backup_dir: Path) -> Finding:
    if not backup_dir.exists():
        return Finding("B/backup", "BACKUP_DIR_MISSING", ALARM,
                       f"backup directory {backup_dir} does not exist", {"dir": str(backup_dir)})

    dated = sorted(((p, d) for p in backup_dir.glob(f"{FILE_PREFIX}*{FILE_SUFFIX}")
                    if (d := date_from_name(p))), key=lambda t: t[1])
    if len(dated) < 2:
        return Finding("B/backup", "INSUFFICIENT_HISTORY", INFO,
                       f"{len(dated)} rotated backup(s) in {backup_dir} — need 2 to compare. "
                       "NOT a health verdict.", {"count": len(dated), "dir": str(backup_dir)})

    (prev_p, prev_d), (new_p, new_d) = dated[-2], dated[-1]
    detail = {"newest": new_p.name, "newest_date": new_d.isoformat(),
              "previous": prev_p.name, "previous_date": prev_d.isoformat()}

    try:
        probe_readable(prev_p)
        probe_readable(new_p)
    except OSError as exc:
        return Finding("B/backup", "BACKUP_UNREADABLE", ALARM,
                       f"cannot read the backups ({exc.__class__.__name__}: {exc}). The backup "
                       "task runs as SYSTEM; run this monitor as SYSTEM too, or it is checking "
                       "files it cannot open.", detail | {"error": str(exc)})

    new_size, prev_size = new_p.stat().st_size, prev_p.stat().st_size
    detail |= {"newest_bytes": new_size, "previous_bytes": prev_size}
    if new_size != prev_size:
        return Finding("B/backup", "BACKUP_PROGRESSING", OK,
                       f"{new_p.name} differs in size from {prev_p.name} "
                       f"({new_size} vs {prev_size} B)", detail)

    # Size tie. Only now is decompression worth it — and it is the only comparison that can
    # actually detect a frozen source, per the gzip-header finding in the module docstring.
    try:
        new_h, prev_h = content_digest_gz(new_p), content_digest_gz(prev_p)
    except OSError as exc:
        return Finding("B/backup", "BACKUP_UNREADABLE", ALARM,
                       f"size tie between {new_p.name} and {prev_p.name}, but the contents could "
                       f"not be read ({exc})", detail | {"error": str(exc)})
    detail |= {"newest_sha256": new_h, "previous_sha256": prev_h}
    if new_h == prev_h:
        return Finding("B/backup", "BACKUP_FROZEN", ALARM,
                       f"{new_p.name} has identical CONTENT to {prev_p.name} — the backup is "
                       "faithfully re-archiving a db that stopped changing. This is exactly the "
                       "Jul 30 -> Aug 5 masking pattern.", detail)
    return Finding("B/backup", "BACKUP_PROGRESSING", OK,
                   f"{new_p.name} ties {prev_p.name} on size but differs in content", detail)


# --------------------------------------------------------------------------------------- #
# Alarm delivery — email primary, sentinel secondary (ratified D-2026-08-27-2)
# --------------------------------------------------------------------------------------- #

@dataclass
class EmailConfig:
    host: str = ""
    port: int = 587
    user: str = ""
    password: str = ""
    sender: str = ""
    to: str = ""

    @classmethod
    def from_env(cls, env: dict | None = None) -> "EmailConfig":
        e = os.environ if env is None else env
        try:
            port = int(e.get("ORACLE_ALARM_SMTP_PORT", "587") or 587)
        except ValueError:
            port = 587
        user = e.get("ORACLE_ALARM_SMTP_USER", "")
        return cls(host=e.get("ORACLE_ALARM_SMTP_HOST", ""), port=port, user=user,
                   password=e.get("ORACLE_ALARM_SMTP_PASSWORD", ""),
                   sender=e.get("ORACLE_ALARM_EMAIL_FROM", "") or user,
                   to=e.get("ORACLE_ALARM_EMAIL_TO", ""))

    @property
    def configured(self) -> bool:
        return bool(self.host and self.sender and self.to)

    def missing(self) -> list[str]:
        names = {"ORACLE_ALARM_SMTP_HOST": self.host,
                 "ORACLE_ALARM_EMAIL_FROM (or _SMTP_USER)": self.sender,
                 "ORACLE_ALARM_EMAIL_TO": self.to}
        return [k for k, v in names.items() if not v]


def compose(findings: list[Finding], status: str, now_iso: str) -> tuple[str, str]:
    alarms = [f for f in findings if f.severity == ALARM]
    codes = ",".join(f.code for f in alarms) or status
    subject = f"[ORACLE ALARM] price archive: {codes}"
    body = [
        f"Price-archive liveness monitor — {status}",
        f"host: {socket.gethostname()}    checked (UTC): {now_iso}",
        "",
    ]
    for f in findings:
        body.append(f.line())
        for k, v in f.detail.items():
            body.append(f"        {k}: {v}")
        body.append("")
    body += [
        "The price archive is NON-REGENERABLE — Scryfall serves no price history, so every",
        "day this stays broken is a day that cannot be recovered. The July outage cost nine.",
        "",
        "First things to check:  Task Scheduler -> the 09:00 snapshot task's last result;",
        r"then  C:\dev\oracle-backups\backup.log  and the snapshotter's own log.",
    ]
    return subject, "\n".join(body)


def send_email(cfg: EmailConfig, subject: str, body: str, transport=None) -> None:
    """Send one alarm. `transport` is injectable so tests exercise this without a network.

    Raises on any failure — the caller turns that into an UNDELIVERABLE alarm rather than
    letting a dead channel read as a quiet morning.
    """
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, cfg.sender, cfg.to
    msg.set_content(body)
    smtp_cls = transport or smtplib.SMTP
    with smtp_cls(cfg.host, cfg.port, timeout=30) as smtp:
        try:
            smtp.starttls()
        except (smtplib.SMTPNotSupportedError, RuntimeError, ValueError):
            pass                              # plain relay (e.g. localhost) — still deliver
        if cfg.user and cfg.password:
            smtp.login(cfg.user, cfg.password)
        smtp.send_message(msg)


def write_sentinel(path: Path, subject: str, body: str, delivery: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{subject}\n\nemail delivery: {delivery}\n\n{body}\n", encoding="utf-8")


def clear_sentinel(path: Path) -> None:
    """Healthy run: the sentinel comes down, so its presence always means 'right now'.

    Safe because email is the durable record; the sentinel is the second surface, not the
    archive of what happened. A sentinel we cannot remove is a stale alarm left standing,
    so that is reported rather than swallowed.
    """
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        print(f"  WARN stale alarm sentinel could not be cleared: {exc}", file=sys.stderr)


# --------------------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------------------- #

def run_checks(db: Path, backup_dir: Path, state: dict, today: _dt.date,
               threshold_days: int, fraction: float,
               gap_window: int = INTERIOR_GAP_WINDOW_DAYS,
               content_floor: float = CONTENT_FLOOR_FRACTION) -> list[Finding]:
    findings: list[Finding] = []
    if not db.exists():
        findings.append(Finding("A/liveness", "ARCHIVE_MISSING", ALARM,
                                f"{db} does not exist — the archive itself is gone",
                                {"db": str(db)}))
    else:
        counts: list[tuple[_dt.date, int]] | None
        try:
            counts = archive_day_counts(db)
        except sqlite3.Error as exc:
            findings.append(Finding("A/liveness", "ARCHIVE_UNREADABLE", ALARM,
                                    f"cannot read {db}: {exc}",
                                    {"db": str(db), "error": str(exc)}))
            counts = None
        if counts is not None:
            if not counts:
                findings.append(Finding("A/liveness", "NO_ROWS", ALARM,
                                        "archive has no snapshot rows at all", {"db": str(db)}))
            else:
                have_state = not state.get("_missing") and not state.get("_corrupt")
                findings.append(classify_staleness(counts[0][0], today, heartbeat_dates(state),
                                                   threshold_days, have_state))
                findings.append(check_row_floor(counts, fraction))
                findings.append(check_interior_gaps(counts, state, today, gap_window))
                try:
                    findings.append(check_content(db, state, content_floor))
                except sqlite3.Error as exc:
                    findings.append(Finding("D/content", "CONTENT_UNREADABLE", ALARM,
                                            f"could not compute price churn from {db}: {exc}",
                                            {"db": str(db), "error": str(exc)}))
    findings.append(check_backups(backup_dir))
    return findings


def overall(findings: list[Finding]) -> tuple[str, int]:
    """Worst-wins. UNKNOWN is deliberately not 0: 'could not tell' is not 'healthy'."""
    if any(f.severity == ALARM for f in findings):
        return "ALARM", 1
    if any(f.severity == INFO for f in findings):
        return "UNKNOWN", 2
    return "OK", 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Liveness tripwires on the non-regenerable price archive "
                    "(archive staleness + row floor + backup non-progress + interior gaps "
                    "+ content stall).")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB, help=f"archive (default {DEFAULT_DB})")
    ap.add_argument("--backup-dir", type=Path, default=DEFAULT_BACKUP_DIR,
                    help=f"rotated .sqlite.gz backups (default {DEFAULT_BACKUP_DIR})")
    ap.add_argument("--state", type=Path, default=DEFAULT_STATE, help="heartbeat state JSON")
    ap.add_argument("--sentinel", type=Path, default=DEFAULT_SENTINEL, help="alarm sentinel file")
    ap.add_argument("--status-file", type=Path, default=DEFAULT_STATUS_FILE,
                    help="machine-readable status written every run")
    ap.add_argument("--now", default=None, help="treat this YYYY-MM-DD as today UTC (tests)")
    ap.add_argument("--max-staleness-days", type=int, default=MAX_STALENESS_DAYS,
                    help=f"alarm when staleness exceeds this (default {MAX_STALENESS_DAYS})")
    ap.add_argument("--row-floor-fraction", type=float, default=ROW_FLOOR_FRACTION,
                    help="newest day must hold this share of the trailing median "
                         f"(default {ROW_FLOOR_FRACTION})")
    ap.add_argument("--gap-window-days", type=int, default=INTERIOR_GAP_WINDOW_DAYS,
                    help="how far back Tripwire C looks for interior gaps "
                         f"(default {INTERIOR_GAP_WINDOW_DAYS})")
    ap.add_argument("--content-floor", type=float, default=CONTENT_FLOOR_FRACTION,
                    help="Tripwire D: alarm when a day's changed-usd count is below this share "
                         f"of the clean baseline median (default {CONTENT_FLOOR_FRACTION})")
    ap.add_argument("--no-email", action="store_true", help="evaluate and report; never send")
    ap.add_argument("--no-state-write", action="store_true", help="do not record a heartbeat")
    ap.add_argument("--json", action="store_true", help="print the status object")
    ap.add_argument("--selftest-email", action="store_true",
                    help="send one test message to prove the channel, then exit")
    args = ap.parse_args(argv)

    # This runs unattended under Task Scheduler with stdout redirected to a log, so the
    # stream encoding is whatever the ANSI/OEM codepage happens to be. Measured 2026-08-28:
    # under cp437 the very first print() raised UnicodeEncodeError on an em dash and the
    # monitor died with a bare traceback and exit 1 -- a CONTENTLESS FALSE ALARM on a healthy
    # morning, from the one program whose whole job is to be trustworthy when nobody is
    # watching. Degrade the characters, never the run.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass

    now = _dt.datetime.now(_dt.timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        today = _dt.date.fromisoformat(args.now) if args.now else now.date()
    except ValueError:
        print(f"--now must be YYYY-MM-DD, got {args.now!r}", file=sys.stderr)
        return 3

    cfg = EmailConfig.from_env()

    if args.selftest_email:
        if not cfg.configured:
            print(f"email NOT configured — missing: {', '.join(cfg.missing())}", file=sys.stderr)
            return 3
        try:
            send_email(cfg, "[ORACLE] liveness monitor self-test",
                       f"Channel works. Sent {now_iso} from {socket.gethostname()}.")
        except Exception as exc:                                    # noqa: BLE001
            print(f"self-test FAILED: {exc.__class__.__name__}: {exc}", file=sys.stderr)
            return 3
        print(f"self-test sent to {cfg.to}")
        return 0

    started = time.perf_counter()
    reset_instrumentation()
    try:
        state = load_state(args.state)
        findings = run_checks(args.db, args.backup_dir, state, today,
                              args.max_staleness_days, args.row_floor_fraction,
                              args.gap_window_days, args.content_floor)
    except Exception as exc:                                        # noqa: BLE001
        print(f"MONITOR FAILURE: {exc.__class__.__name__}: {exc}", file=sys.stderr)
        return 3
    elapsed = time.perf_counter() - started

    status, code = overall(findings)
    subject, body = compose(findings, status, now_iso)

    print(f"PRICE-ARCHIVE LIVENESS MONITOR — {status}   (checked {now_iso}, {elapsed:.2f}s)")
    if state.get("_corrupt"):
        print(f"  NOTE: heartbeat state unreadable ({state['_corrupt']}) — treated as no baseline")
    for f in findings:
        print("  " + f.line())

    delivery = "not required"
    if status == "ALARM":
        if args.no_email:
            delivery = "suppressed (--no-email)"
        elif not cfg.configured:
            delivery = f"UNDELIVERABLE — email unconfigured (missing {', '.join(cfg.missing())})"
            print(f"  {delivery}", file=sys.stderr)
        else:
            try:
                send_email(cfg, subject, body)
                delivery = f"sent to {cfg.to}"
            except Exception as exc:                                # noqa: BLE001
                delivery = f"UNDELIVERABLE — {exc.__class__.__name__}: {exc}"
                print(f"  {delivery}", file=sys.stderr)
        print(f"  email: {delivery}")
        try:
            write_sentinel(args.sentinel, subject, body, delivery)
        except OSError as exc:
            # Never let the SECOND surface failing take down the run that already alarmed.
            print(f"  WARN could not write alarm sentinel: {exc}", file=sys.stderr)
    else:
        clear_sentinel(args.sentinel)

    payload = {"status": status, "exit_code": code, "checked_utc": now_iso,
               "today_utc": today.isoformat(), "host": socket.gethostname(),
               "elapsed_seconds": round(elapsed, 3), "email_delivery": delivery,
               "decompressions": DECOMPRESS_COUNT,
               "findings": [{"tripwire": f.tripwire, "code": f.code, "severity": f.severity,
                             "headline": f.headline, "detail": f.detail} for f in findings]}
    try:
        args.status_file.parent.mkdir(parents=True, exist_ok=True)
        args.status_file.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    except OSError as exc:
        print(f"  WARN could not write status file: {exc}", file=sys.stderr)

    if not args.no_state_write:
        try:
            write_state(args.state, record_heartbeat(state, today, now_iso,
                                                      gaps_from_findings(findings),
                                                      stalls_from_findings(findings)))
        except OSError as exc:
            print(f"  WARN could not write heartbeat state: {exc}", file=sys.stderr)

    if args.json:
        print(json.dumps(payload, indent=2, default=str))
    return code


if __name__ == "__main__":
    sys.exit(main())
