#!/usr/bin/env python3
"""
leylineledger_export.py — daily content-feed export for the @LeylineLedger X account.

WHY THIS EXISTS
---------------
price_history.sqlite is the load-bearing archive for the PPR/revival track, but it is
not something a separate content pipeline (running on its own cloud machine, driven by
Grok) should query directly — no network path to it, and no reason to hand a bot layer
raw SQL access to a non-regenerable archive. This script is the one-way seam: it reads
the archive READ-ONLY and writes two small, self-contained JSON files. A SEPARATE step
(mirror_leylineledger_to_gdrive.bat — this script does not touch Google Drive itself)
syncs them to Drive, because the daily snapshot runs as SYSTEM and SYSTEM cannot see a
per-user Drive-for-Desktop mount. Same two-tier split as the existing price-archive
backup (see backup_setup_2026-07-22.md) — proven pattern, reused rather than reinvented.

WHAT IT PRODUCES (in --out-dir, default artifacts/ledger/ — fixed filenames, overwritten
every run, no date-stamping, so the bot layer always reads the current one)
--------------------------------------------------------------------------------------
  price_snap_latest.json   Liveness only — no card data. snapshot_date, generated_at,
                            row_count, source, gap_days[], plus (2026-09-30) stall_days[],
                            head_stalled, stall_source — see STALL FIELDS below. This is the file to check
                            before trusting anything in tape_movers_latest.json: the
                            archive has, historically, silently missed days (see
                            snapshotter_liveness_monitor_*.md — misses on 2026-08-26 and
                            2026-09-09, the latter AFTER the liveness monitor was
                            supposedly already catching this). gap_days is a rolling
                            14-day lookback on both files.
  tape_movers_latest.json  The TAPE input — see MOVERS below for the exact spec (this
                            went through two rounds of review with Anthony on
                            2026-09-17; the eligibility floors and four-way split are
                            deliberate, not a simplification to revisit casually).

MOVERS — four lists on purpose, not one
-----------------------------------------
gainers_rel / losers_rel / gainers_abs / losers_abs, capped at --top-n (15) each,
comparing the latest snapshot against the nearest available date <= (latest -
--window-days, default 7). A $0.10 card doubling and a $200 card moving +$15 are
different desks — collapsing to one ranked list buries one or the other, so Grok gets
all four and unions/picks three itself.

Eligibility (see FLOORS_* constants):
  *_abs   usd_now >= FLOOR_MIN_USD_NOW ($1.00). No percentage floor — a cheap card's
          triple-digit % swing does not belong on the dollar tape.
  *_rel   usd_now >= FLOOR_MIN_USD_NOW ($1.00) AND |rel_pct| >= FLOOR_MIN_REL_PCT (15%)
          AND |abs_delta| >= FLOOR_MIN_ABS_USD ($0.50) — the last one specifically so a
          $1.05 card doing +16%/+$0.17 doesn't crowd out real percentage movers.
rel_pct is reported as a FRACTION (0.619, not 61.9) and abs_delta/usd_t0/usd_now in
dollars. Comparisons only use rows where both endpoints have SOME price (usd, or
usd_foil as a fallback when usd is NULL — see the `foil` flag below); NULL-both means
"no market data", never treated as $0 (price_snapshotter's own correctness rule).

FLAGS (per ratified definitions, 2026-09-17)
-----------------------------------------------
  sub_dollar      usd_now < $1. Should essentially never appear given the $1 floor
                  above; computed anyway for robustness rather than assumed impossible.
  gap             The comparison window itself crossed a missing snapshot_date — window
                  is nominally 7 days but actually spans more. Archive-wide per run, not
                  per-card, so it is identical across every row in a given file.
  foil            This card had no non-foil (`usd`) price at one or both endpoints, so
                  `usd_foil` was used as a fallback despite `printing_note` describing
                  non-foil pricing.
  ub              Universes Beyond / licensed set (LOTR, Doctor Who, 40K, etc.) — see
                  UB_SET_CODES below. THIS IS A MAINTAINED ALLOW-LIST, NOT A SCRYFALL
                  FIELD (Scryfall exposes no reliable "is this UB" boolean). It WILL go
                  stale as new UB products release — check it when a new crossover set
                  drops, especially anything this project's own docs reference by
                  codename (HOB, Marvel/MSH) once those have real Scryfall set codes.
  stall           (added 2026-09-30, D-2026-09-30-2) An ENDPOINT of the comparison
                  window is a stalled snapshot day -- a day whose prices are copies of an
                  earlier day (Scryfall regenerated its bulk file with frozen prices on
                  2026-09-26..28). The window is labeled window_days but really measured
                  window_days_effective. Archive-wide per run, like `gap`. A stall BETWEEN
                  the endpoints does not set this: an endpoint-to-endpoint delta across it
                  is exact.
  special_frame   DROPPED for now (ratified 2026-09-17) — detecting frame/border variants
                  needs default_cards (all-printings) data this archive doesn't carry.
                  Never appears in flags[]. Revisit only alongside a default_cards
                  migration, which is an explicit non-goal of this export script.

STALL FIELDS (added 2026-09-30, D-2026-09-30-2 — additive; every old field is unchanged)
------------------------------------------------------------------------------------------
gap_days only sees days with NO rows. It cannot see the 2026-09-26..28 failure: rows,
counts and dates all normal, prices frozen at 09-25. So both files now also carry:
  stall_days[]          stalled snapshot dates in the same 14-day lookback as gap_days
  stall_source          how they were determined: "computed" (normal) or "fallback"
  price_snap_latest.json:
    head_stalled        the snapshot this export is built on is itself stalled. If true,
                        NOTHING in today's files reflects today's market.
  tape_movers_latest.json:
    window_stall_days[]         stalled dates inside [window_start, window_end]
    window_contaminated         true iff window_start or window_end is a stalled day
    window_start_effective /    the last NON-stalled snapshot at or before each endpoint --
    window_end_effective        the day whose prices the endpoint actually carries
    window_days_effective       the real span. 10-04's "7-day" window starting on stalled
                                09-27 really measures 09-25 -> 10-04: 9 days.
Reported, never acted on: no lookup changes, and the files are ALWAYS written. Flag,
don't vanish -- a missing file reads as "pipeline down", not "data suspect".

WHY STALLS ARE COMPUTED HERE, NOT READ FROM THE MONITOR'S STATE FILE. This export runs at
~09:00 straight after the snapshot; the liveness monitor that records known_stalls runs
at 09:45. Reading its state would label the FIRST morning of any new stall clean --
exactly the file the bots would post from. So this imports the monitor's own
archive_usd_churn/score_content (one definition of "stalled" in the codebase, the same
50%-of-clean-baseline rule, D-2026-09-29-1) and runs it on the archive directly. The
state file's known_stalls and the ratified quarantine list are unioned in as a
fallback, and used ALONE only if the computation itself fails (stall_source="fallback").

PRINTING BASIS (ratified 2026-09-17 — do NOT quietly "improve" this)
------------------------------------------------------------------------
price_history.sqlite stores ONE row per oracle_id from Scryfall's oracle_cards bulk —
the REPRESENTATIVE printing's price, not the cheapest across all paper printings.
Getting true cheapest-nonfoil would require switching the daily snapshot to
default_cards (all printings, ~1GB vs ~25MB — a real pipeline/schema change, explicitly
out of scope for this export). So printing_note and price_basis are both the honest
label "representative printing (oracle_cards)", not "cheapest nonfoil paper" — do not
compute or claim a cheapest-across-printings price from data this archive doesn't have.

USAGE
-----
    python leylineledger_export.py                      # normal daily run
    python leylineledger_export.py --db price_history.sqlite --out-dir artifacts/ledger
    python leylineledger_export.py --dry-run             # compute + print, write nothing
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
import time
from pathlib import Path

DEFAULT_DB = Path("price_history.sqlite")
DEFAULT_OUT_DIR = Path("artifacts/ledger")
PRICE_SNAP_FILENAME = "price_snap_latest.json"
TAPE_MOVERS_FILENAME = "tape_movers_latest.json"

GAP_LOOKBACK_DAYS = 14
WINDOW_DAYS = 7
TOP_N = 15

FLOOR_MIN_USD_NOW = 1.00   # applies to all four lists
FLOOR_MIN_REL_PCT = 0.15   # applies only to *_rel (fraction, i.e. 15%)
FLOOR_MIN_ABS_USD = 0.50   # applies only to *_rel, on top of FLOOR_MIN_REL_PCT

# Ratified quarantine (D-2026-09-29-1). Always part of the stall set, so these days stay
# flagged even after they age out of the monitor's 30-snapshot lookback.
QUARANTINED_STALL_DAYS = frozenset({"2026-09-26", "2026-09-27", "2026-09-28"})
DEFAULT_LIVENESS_STATE = Path(r"C:\dev\oracle-backups\liveness_state.json")

PRINTING_NOTE = "representative printing (oracle_cards)"
SOURCE = "the-oracle-mtg/price_history.sqlite"

# Universes Beyond / licensed-set allow-list — see the `ub` flag docs above. This is a
# MAINTAINED ALLOW-LIST, not a Scryfall field, and it WILL miss any UB product released
# after this list was last touched. Ratified 2026-09-17 (rev c): expanded past the 2023
# baseline to cover paper-legal main-set and Commander-product codes already treated as
# licensed/crossover by this point in 2026. APPEND ON EACH UB ONBOARDING — when a new
# crossover set drops (or this project starts tracking one under an internal codename),
# add its real Scryfall set code here in the SAME commit, don't defer it.
#
# Explicitly NOT on this list, and never add: "fra" / "frc" (Reality Fracture and its
# Commander decks) — that set is in-universe Magic, not a licensed crossover, and does
# not belong here no matter how it gets discussed elsewhere in this project.
UB_SET_CODES = {
    "ltr",   # The Lord of the Rings: Tales of Middle-earth
    "ltc",   # LTR Commander decks
    "who",   # Doctor Who Commander decks
    "40k",   # Warhammer 40,000 Commander decks
    "pip",   # Fallout Commander decks
    "acr",   # Assassin's Creed
    "fin",   # Final Fantasy
    "spe",   # 2026 licensed set code — VERIFY against Scryfall before relying on this in production, see note below
    "msh",   # Marvel (Marvel's Spider-Man / MSH) — set code as tracked internally; VERIFY against Scryfall's actual code once confirmed
    "mar",   # Marvel Commander product — VERIFY against Scryfall's actual code once confirmed
    "hob",   # Internal codename for an in-flight UB product this project already tracks; VERIFY against Scryfall's real set code once assigned and swap it in
    "spm",   # 2026 licensed set/Commander code — VERIFY against Scryfall before relying on this in production, see note below
    "tla",   # 2026 licensed set/Commander code — VERIFY against Scryfall before relying on this in production, see note below
    "tmt",   # 2026 licensed set/Commander code — VERIFY against Scryfall before relying on this in production, see note below
    "trk",   # 2026 licensed set/Commander code — VERIFY against Scryfall before relying on this in production, see note below
    "fic",   # 2026 licensed set/Commander code — VERIFY against Scryfall before relying on this in production, see note below
    "msc",   # 2026 licensed set/Commander code — VERIFY against Scryfall before relying on this in production, see note below
}
# NOTE ON UNVERIFIED CODES: "spe", "msh", "mar", "hob", "spm", "tla", "tmt", "trk",
# "fic", "msc" above are carried over from Anthony's own working list rather than
# cross-checked against Scryfall's live set-code registry in this session (no network
# call was made to confirm them). Before the first public TAPE run, verify each of these
# against https://scryfall.com/sets and swap in the real code where it differs — a wrong
# code here means `ub` silently never fires for that set, not a crash, so it fails
# quietly.


def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


# --------------------------------------------------------------------------- #
# Archive reads
# --------------------------------------------------------------------------- #

def open_readonly(db_path: Path) -> sqlite3.Connection:
    """Open the archive strictly read-only (uri mode) so this can never corrupt it."""
    if not db_path.exists():
        raise FileNotFoundError(f"{db_path} does not exist")
    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, timeout=30.0)


def snapshot_dates(conn: sqlite3.Connection) -> list[str]:
    cur = conn.execute("SELECT DISTINCT snapshot_date FROM price_history ORDER BY snapshot_date")
    return [r[0] for r in cur.fetchall()]


def nearest_date_at_or_before(dates: list[str], target: str) -> str | None:
    """Latest date in `dates` that is <= target, or None. `dates` must be sorted."""
    candidate = None
    for d in dates:
        if d <= target:
            candidate = d
        else:
            break
    return candidate


def gap_dates_in_window(dates: list[str], lookback_days: int, as_of: str) -> list[str]:
    """Calendar dates in the `lookback_days` before `as_of` with no snapshot row,
    excluding dates before the archive's first snapshot (those aren't gaps, the archive
    just didn't exist yet)."""
    if not dates:
        return []
    as_of_d = dt.date.fromisoformat(as_of)
    have = set(dates)
    gaps = []
    for i in range(1, lookback_days + 1):
        d = (as_of_d - dt.timedelta(days=i)).isoformat()
        if d not in have and d >= dates[0]:
            gaps.append(d)
    return sorted(gaps)


def window_has_gap(dates: list[str], from_date: str, to_date: str) -> bool:
    """True if any calendar date strictly between from_date and to_date is missing from
    the archive — i.e. the comparison window is nominally WINDOW_DAYS but actually spans
    more because a day in between was skipped."""
    have = set(dates)
    d = dt.date.fromisoformat(from_date) + dt.timedelta(days=1)
    end = dt.date.fromisoformat(to_date)
    while d < end:
        if d.isoformat() not in have:
            return True
        d += dt.timedelta(days=1)
    return False


# --------------------------------------------------------------------------- #
# Stall detection (2026-09-30) — see STALL FIELDS in the module docstring
# --------------------------------------------------------------------------- #

def stalled_dates(db_path: Path, state_path: Path | None) -> tuple[set[str], str, str | None]:
    """(stalled snapshot dates, source, error-or-None). Never raises: a failure to compute
    degrades to the fallback set and SAYS so, rather than crashing the daily export."""
    fallback = set(QUARANTINED_STALL_DAYS)
    if state_path is not None:
        try:
            state = json.loads(Path(state_path).read_text(encoding="utf-8"))
            fallback |= {str(d) for d in state.get("known_stalls", [])}
        except (OSError, ValueError):
            pass                              # a missing/unreadable state file is not fatal
    try:
        import snapshotter_liveness_monitor as slm
        churn = slm.archive_usd_churn(Path(db_path), slm.CONTENT_LOOKBACK_SNAPSHOTS)
        scored = slm.score_content(churn, slm.CONTENT_FLOOR_FRACTION)
        computed = {r["day"].isoformat() for r in scored if r["stall"]}
        return computed | fallback, "computed", None
    except Exception as exc:                  # noqa: BLE001 -- flag, don't vanish
        return fallback, "fallback", f"{exc.__class__.__name__}: {exc}"


def effective_date(dates: list[str], d: str | None, stalls: set[str]) -> str | None:
    """The last NON-stalled snapshot date at or before `d`: whose prices `d` really carries."""
    if d is None:
        return None
    for x in reversed([x for x in dates if x <= d]):
        if x not in stalls:
            return x
    return None


def stall_days_in_lookback(dates: list[str], stalls: set[str], as_of: str,
                           lookback_days: int = GAP_LOOKBACK_DAYS) -> list[str]:
    lo = (dt.date.fromisoformat(as_of) - dt.timedelta(days=lookback_days)).isoformat()
    return sorted(d for d in dates if lo <= d <= as_of and d in stalls)


# --------------------------------------------------------------------------- #
# price_snap_latest.json — liveness only
# --------------------------------------------------------------------------- #

def build_price_snap(conn: sqlite3.Connection, dates: list[str], latest: str,
                     stalls: set[str] = frozenset(), stall_source: str = "computed") -> dict:
    row_count = conn.execute(
        "SELECT COUNT(*) FROM price_history WHERE snapshot_date = ?", (latest,)
    ).fetchone()[0]
    return {
        "snapshot_date": latest,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "row_count": row_count,
        "source": SOURCE,
        "gap_days": gap_dates_in_window(dates, GAP_LOOKBACK_DAYS, latest),
        "stall_days": stall_days_in_lookback(dates, stalls, latest),
        "head_stalled": latest in stalls,
        "stall_source": stall_source,
    }


# --------------------------------------------------------------------------- #
# tape_movers_latest.json — the TAPE input
# --------------------------------------------------------------------------- #

def fetch_comparison_rows(conn: sqlite3.Connection, from_date: str, to_date: str) -> list[dict]:
    """One row per oracle_id present at both dates with SOME price at both (usd, or
    usd_foil as a fallback). Returns dicts with the raw fields needed to compute deltas
    and flags — filtering/ranking happens in build_tape_movers."""
    rows = conn.execute(
        """
        SELECT a.oracle_id, a.name, b.set_code,
               a.usd AS usd_t0, a.usd_foil AS usd_foil_t0,
               b.usd AS usd_now, b.usd_foil AS usd_foil_now
        FROM price_history a
        JOIN price_history b ON a.oracle_id = b.oracle_id
        WHERE a.snapshot_date = ? AND b.snapshot_date = ?
          AND (a.usd IS NOT NULL OR a.usd_foil IS NOT NULL)
          AND (b.usd IS NOT NULL OR b.usd_foil IS NOT NULL)
        """,
        (from_date, to_date),
    ).fetchall()

    out = []
    for oracle_id, name, set_code, usd_t0, usd_foil_t0, usd_now, usd_foil_now in rows:
        foil_t0 = usd_t0 is None
        foil_now = usd_now is None
        price_t0 = usd_t0 if usd_t0 is not None else usd_foil_t0
        price_now = usd_now if usd_now is not None else usd_foil_now
        out.append({
            "oracle_id": oracle_id, "name": name, "set_code": set_code,
            "usd_t0": price_t0, "usd_now": price_now,
            "used_foil_fallback": foil_t0 or foil_now,
        })
    return out


def build_tape_movers(
    conn: sqlite3.Connection, dates: list[str], latest: str, window_days: int, top_n: int,
    stalls: set[str] = frozenset(), stall_source: str = "computed",
) -> dict:
    target = (dt.date.fromisoformat(latest) - dt.timedelta(days=window_days)).isoformat()
    from_date = nearest_date_at_or_before(dates, target)

    empty_lists = {"gainers_rel": [], "losers_rel": [], "gainers_abs": [], "losers_abs": []}

    start_eff = effective_date(dates, from_date, stalls)
    end_eff = effective_date(dates, latest, stalls)
    contaminated = (from_date in stalls) or (latest in stalls)
    stall_fields = {
        "stall_days": stall_days_in_lookback(dates, stalls, latest),
        "stall_source": stall_source,
        "window_stall_days": sorted(d for d in dates
                                    if from_date and from_date <= d <= latest and d in stalls),
        "window_contaminated": bool(contaminated),
        "window_start_effective": start_eff,
        "window_end_effective": end_eff,
        "window_days_effective": ((dt.date.fromisoformat(end_eff)
                                   - dt.date.fromisoformat(start_eff)).days
                                  if start_eff and end_eff else None),
    }
    if from_date is None or from_date == latest:
        return {
            "as_of": latest, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "window_days": window_days, "window_start": from_date, "window_end": latest,
            "source": SOURCE, "price_basis": PRINTING_NOTE,
            "gap_days": gap_dates_in_window(dates, GAP_LOOKBACK_DAYS, latest),
            "floors": {
                "min_usd_now": FLOOR_MIN_USD_NOW, "min_rel_pct": FLOOR_MIN_REL_PCT,
                "min_abs_usd": FLOOR_MIN_ABS_USD,
            },
            "note": "insufficient history for this window",
            **stall_fields,
            **empty_lists,
        }

    gap_in_window = window_has_gap(dates, from_date, latest)
    raw = fetch_comparison_rows(conn, from_date, latest)

    candidates = []
    for r in raw:
        if r["usd_now"] < FLOOR_MIN_USD_NOW:
            continue
        abs_delta = r["usd_now"] - r["usd_t0"]
        rel_pct = (abs_delta / r["usd_t0"]) if r["usd_t0"] > 0 else None

        flags = []
        if r["usd_now"] < 1.0:
            flags.append("sub_dollar")
        if gap_in_window:
            flags.append("gap")
        if contaminated:
            flags.append("stall")
        if r["used_foil_fallback"]:
            flags.append("foil")
        if r["set_code"] and r["set_code"].lower() in UB_SET_CODES:
            flags.append("ub")

        candidates.append({
            "name": r["name"], "oracle_id": r["oracle_id"], "set_code": r["set_code"],
            "printing_note": PRINTING_NOTE,
            "usd_t0": round(r["usd_t0"], 2), "usd_now": round(r["usd_now"], 2),
            "abs_delta": round(abs_delta, 2),
            "rel_pct": round(rel_pct, 3) if rel_pct is not None else None,
            "flags": flags,
        })

    # *_abs — usd_now floor only, ranked by |abs_delta|.
    abs_pool = candidates
    gainers_abs = sorted((c for c in abs_pool if c["abs_delta"] > 0),
                         key=lambda c: c["abs_delta"], reverse=True)[:top_n]
    losers_abs = sorted((c for c in abs_pool if c["abs_delta"] < 0),
                        key=lambda c: c["abs_delta"])[:top_n]

    # *_rel — usd_now floor + rel_pct floor + abs_delta floor, ranked by |rel_pct|.
    rel_pool = [
        c for c in candidates
        if c["rel_pct"] is not None
        and abs(c["rel_pct"]) >= FLOOR_MIN_REL_PCT
        and abs(c["abs_delta"]) >= FLOOR_MIN_ABS_USD
    ]
    gainers_rel = sorted((c for c in rel_pool if c["rel_pct"] > 0),
                         key=lambda c: c["rel_pct"], reverse=True)[:top_n]
    losers_rel = sorted((c for c in rel_pool if c["rel_pct"] < 0),
                        key=lambda c: c["rel_pct"])[:top_n]

    return {
        "as_of": latest,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "window_days": window_days,
        "window_start": from_date,
        "window_end": latest,
        "source": SOURCE,
        "price_basis": PRINTING_NOTE,
        "gap_days": gap_dates_in_window(dates, GAP_LOOKBACK_DAYS, latest),
        "floors": {
            "min_usd_now": FLOOR_MIN_USD_NOW,
            "min_rel_pct": FLOOR_MIN_REL_PCT,
            "min_abs_usd": FLOOR_MIN_ABS_USD,
        },
        **stall_fields,
        "gainers_rel": gainers_rel, "losers_rel": losers_rel,
        "gainers_abs": gainers_abs, "losers_abs": losers_abs,
    }


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Daily content-feed export for @LeylineLedger")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--window-days", type=int, default=WINDOW_DAYS)
    ap.add_argument("--top-n", type=int, default=TOP_N)
    ap.add_argument("--dry-run", action="store_true", help="Compute and log, write nothing")
    ap.add_argument("--liveness-state", type=Path, default=DEFAULT_LIVENESS_STATE,
                    help="monitor state file; its known_stalls are a FALLBACK only")
    ap.add_argument("--as-of", default=None,
                    help="build the files as of this snapshot_date instead of the newest "
                         "(replay/testing; the archive is still read read-only)")
    args = ap.parse_args(argv)

    t0 = time.time()
    conn = open_readonly(args.db)
    try:
        dates = snapshot_dates(conn)
        if not dates:
            log("ERROR: archive has no snapshots yet.")
            return 1
        if args.as_of:
            if args.as_of not in dates:
                log(f"ERROR: --as-of {args.as_of} is not a snapshot_date in the archive.")
                return 1
            dates = [d for d in dates if d <= args.as_of]
        latest = dates[-1]

        stalls, stall_source, stall_err = stalled_dates(args.db, args.liveness_state)
        if stall_err:
            log(f"WARN stall detection fell back to the known list ({stall_err})")

        price_snap = build_price_snap(conn, dates, latest, stalls, stall_source)
        tape_movers = build_tape_movers(conn, dates, latest, args.window_days, args.top_n,
                                        stalls, stall_source)

        log(f"snapshot_date={latest}  row_count={price_snap['row_count']}  "
            f"gap_days(14d)={price_snap['gap_days']}")
        any_rows = (tape_movers.get("gainers_rel", []) + tape_movers.get("losers_rel", [])
                    + tape_movers.get("gainers_abs", []) + tape_movers.get("losers_abs", []))
        window_gap = any("gap" in row.get("flags", []) for row in any_rows)
        log(f"tape window: {tape_movers['window_start']} -> {tape_movers['window_end']}  "
            f"(gap_in_window={window_gap})")
        log(f"  stalls({stall_source}): stall_days(14d)={price_snap['stall_days']}  "
            f"head_stalled={price_snap['head_stalled']}  "
            f"window_contaminated={tape_movers['window_contaminated']}  "
            f"effective {tape_movers['window_start_effective']} -> "
            f"{tape_movers['window_end_effective']} "
            f"({tape_movers['window_days_effective']}d)")
        log(f"  gainers_rel={len(tape_movers.get('gainers_rel', []))}  "
            f"losers_rel={len(tape_movers.get('losers_rel', []))}  "
            f"gainers_abs={len(tape_movers.get('gainers_abs', []))}  "
            f"losers_abs={len(tape_movers.get('losers_abs', []))}")

        if args.dry_run:
            log("--dry-run: not writing output files.")
            log(json.dumps(price_snap, indent=2))
            log(json.dumps(tape_movers, indent=2))
            return 0

        args.out_dir.mkdir(parents=True, exist_ok=True)
        (args.out_dir / PRICE_SNAP_FILENAME).write_text(
            json.dumps(price_snap, indent=2), encoding="utf-8"
        )
        (args.out_dir / TAPE_MOVERS_FILENAME).write_text(
            json.dumps(tape_movers, indent=2), encoding="utf-8"
        )
        log(f"Wrote {PRICE_SNAP_FILENAME} and {TAPE_MOVERS_FILENAME} -> {args.out_dir} "
            f"in {time.time() - t0:.1f}s")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
