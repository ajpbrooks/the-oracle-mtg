"""
tests/test_snapshotter_liveness_monitor.py — P-4 gate for snapshotter_liveness_monitor.py
                                             (Code kickoff 2026-08-27 §4).

A monitor that cannot fail its own test is theater — and this one guards a NON-REGENERABLE
asset, so "it printed OK" is worth nothing on its own. Every claim below is paired with the
evidence that the check can also come out the other way.

Covered (each bullet in the kickoff's §4, plus the teeth the design needed):
  A1  3 days stale + CONTINUOUS heartbeats                 -> JOB_BROKEN, escalates (exit 1)
  A2  fresh archive                                        -> silent (exit 0), no email
  A3  3 days stale + MATCHING heartbeat gap                -> HOST_DOWN, exit 2, NO email
  A4  TEETH: a heartbeat-blind classifier cannot tell A1 from A3 — proving the heartbeat is
      load-bearing and not decoration
  A5  newest day at 80% of the trailing median             -> ROW_FLOOR alarms
      newest day at 98%                                    -> silent
  A6  the monitor never manufactures its own baseline (today's heartbeat cannot anchor a gap)
  B1  two .gz with IDENTICAL content                       -> BACKUP_FROZEN alarms
  B2  two .gz with different content                       -> silent
  B3  TEETH: the brief's literal "byte-identical .gz" test is BLIND — gzip stamps a 4-byte
      mtime, so frozen backups differ as files. The naive check is shown silent on the exact
      input the real check alarms on.
  B4  an unreadable backup is an ALARM, never a skip (the live SYSTEM-ACL situation)
  B5  TEETH: without the readability probe, that same unreadable pair reads as healthy
  F1  first install — no state, no sentinel, fresh archive -> no false alarm
  F2  first install — no state, stale archive              -> NO_BASELINE, exit 2, never "OK"
  F3  corrupt state file                                   -> treated as no baseline, not OK
  F4  too little history for a median / < 2 backups        -> UNKNOWN, never a health verdict
  E1  the email body actually reaches the transport (injected; no network)
  E2  an ALARM with email UNCONFIGURED still exits 1 and records UNDELIVERABLE
  E3  an ALARM whose send RAISES still exits 1 and records UNDELIVERABLE
  E4  the sentinel is written on alarm and cleared on a healthy run
  U1  a restrictive console codepage (cp437 / ascii) cannot kill an unattended run —
      measured: it used to, turning a healthy morning into a contentless exit-1 false alarm
  T1  UPPER-bound timing on a full run, plus a decompression COUNTER pinned at 0 on the fast
      path. Upper bound, never lower: a lower bound passes by waiting longer (the unwired
      -timeout lesson from the 2026-07-16 lock-resilience follow-up).
  R1  read-only — the fixture archive is byte-identical after a run, and the connection URI
      is asserted to carry mode=ro
  D1  REGRESSION: the 2026-09-26..28 stall replayed morning by morning -> CONTENT_STALL on
      each stalled morning while A/B/C are all green; catch-up morning quiet, stall persisted
  D2  a catch-up day after a missing day                   -> not a stall (lower bound only)
  D3  floor boundary: 55% of baseline churn passes, 45% alarms
  D4  a 10-day stall is flagged on EVERY day (stalls are kept out of their own baseline)
  D5  too little history for a churn median                -> UNKNOWN, never OK
  Z1  suite-wide: every production path (live archive, live backup dir, state, sentinel,
      status file) is fingerprinted at import and re-checked once everything has run

Everything runs offline against temp fixtures. The live price_history.sqlite, the live
backup directory, and the live state/sentinel files are never opened, let alone written.

Usage:
    python tests/test_snapshotter_liveness_monitor.py
Exit code: 0 = PASS, 1 = FAIL.
"""

import datetime as _dt
import gzip
import hashlib
import io
import json
import os
import contextlib
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import snapshotter_liveness_monitor as slm

TODAY = _dt.date(2026, 8, 28)          # fixed "today" everywhere; no wall-clock dependence
BASE_ROWS = 38_626                     # the live archive's real per-day row count

failures: list[str] = []

# Every path the monitor would touch in production, fingerprinted at import time and
# re-checked after the whole suite has run (Z1). This exists because the first version of
# the read-only guard was a per-test "...or its mtime is more than 5s old" check, which a
# stale write slips straight past — flagged by oracle-validator on 2026-08-28. Fingerprinting
# the real paths across the ENTIRE suite is the claim that actually matters: not "this one
# test behaved" but "nothing in here went near the precious archive".
LIVE_PATHS = (slm.DEFAULT_DB, slm.DEFAULT_BACKUP_DIR, slm.DEFAULT_STATE,
              slm.DEFAULT_SENTINEL, slm.DEFAULT_STATUS_FILE)


def fingerprint_live_paths(paths=LIVE_PATHS) -> dict:
    out = {}
    for path in paths:
        try:
            if not path.exists():
                out[str(path)] = ("absent",)
            else:
                st = path.stat()
                out[str(path)] = ("present", st.st_mtime_ns,
                                  st.st_size if path.is_file() else None)
        except OSError as exc:
            out[str(path)] = ("unstattable", exc.__class__.__name__)
    return out


LIVE_BEFORE = fingerprint_live_paths()


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(label)


# --------------------------------------------------------------------------------------- #
# Fixture builders
# --------------------------------------------------------------------------------------- #

# Same DDL as price_snapshotter.py's archive, so the monitor is exercised against the real
# shape rather than a convenient stub.
DDL = """
CREATE TABLE IF NOT EXISTS price_history (
    snapshot_date        TEXT NOT NULL,
    oracle_id            TEXT NOT NULL,
    name                 TEXT,
    usd                  REAL,
    usd_foil             REAL,
    usd_etched           REAL,
    set_code             TEXT,
    scryfall_updated_at  TEXT,
    PRIMARY KEY (snapshot_date, oracle_id)
)
"""


def fixture_price(i: int, price_day: _dt.date) -> float:
    """Deterministic price that MOVES every day for every card. Real prices churn (~9,500 of
    ~38,700 usd values change on a normal day), so a fixture with constant prices would be a
    permanently stalled archive -- and Tripwire D would rightly refuse to call it healthy."""
    return round(1.0 + ((i + price_day.toordinal()) % 5) * 0.01, 2)


def _price_day(i: int, day: _dt.date, last_live: _dt.date, rows: int, leak: int,
               moved_share: dict | None) -> _dt.date:
    """Which day's price card `i` shows on `day`."""
    if i < leak:
        return day
    if moved_share and day in moved_share and i >= int(rows * moved_share[day]):
        return day - _dt.timedelta(days=1)          # this card did not move today
    return last_live


def make_archive(path: Path, day_rows: list[tuple[_dt.date, int]],
                 stalled: set[_dt.date] | frozenset = frozenset(), leak: int = 0,
                 moved_share: dict | None = None) -> Path:
    """Build an archive holding exactly `rows` rows on each given snapshot day.

    `stalled` days carry the prices of the most recent NON-stalled day before them -- the
    2026-09-26..28 shape: rows present, count normal, dates contiguous, prices frozen.
    `leak` cards keep live prices even on stalled days (the real stall still moved 155, 13 and
    6 values). `moved_share` {day: fraction} makes only that share of cards move on a day,
    for boundary tests of the floor."""
    conn = sqlite3.connect(path)
    try:
        conn.execute(DDL)
        last_live = None
        for day, rows in sorted(day_rows):
            if day not in stalled or last_live is None:
                last_live = day
            conn.executemany(
                "INSERT OR REPLACE INTO price_history "
                "(snapshot_date, oracle_id, name, usd) VALUES (?,?,?,?)",
                [(day.isoformat(), f"oid-{i}", f"Card {i}",
                  fixture_price(i, _price_day(i, day, last_live, rows, leak, moved_share)))
                 for i in range(rows)],
            )
        conn.commit()
    finally:
        conn.close()
    return path


def flat_days(n_days: int, newest: _dt.date, rows: int = 40, newest_rows: int | None = None):
    """`n_days` consecutive snapshot days ending at `newest`, all the same size but the last."""
    out = []
    for i in range(n_days):
        day = newest - _dt.timedelta(days=n_days - 1 - i)
        out.append((day, rows if day != newest or newest_rows is None else newest_rows))
    return out


def make_state(path: Path, heartbeats: list[_dt.date]) -> Path:
    path.write_text(json.dumps({
        "version": slm.STATE_VERSION,
        "heartbeats": [d.isoformat() for d in heartbeats],
        "first_run_utc": "2026-08-01T09:45:00Z",
        "last_run_utc": "2026-08-27T09:45:00Z",
    }, indent=2), encoding="utf-8")
    return path


def make_gz(path: Path, payload: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wb", compresslevel=6) as fh:
        fh.write(payload)
    return path


def make_backup_dir(root: Path, payloads: dict[str, bytes]) -> Path:
    """payloads: {"2026-08-26": b"...", ...} -> rotated-looking .sqlite.gz files."""
    d = root / "backups"
    d.mkdir(parents=True, exist_ok=True)
    for stamp, payload in payloads.items():
        make_gz(d / f"{slm.FILE_PREFIX}{stamp}{slm.FILE_SUFFIX}", payload)
        time.sleep(0.01)
    return d


def healthy_backups(root: Path) -> Path:
    return make_backup_dir(root, {"2026-08-26": b"day-26" + b"\x00" * 5000,
                                  "2026-08-27": b"day-27-longer" + b"\x00" * 6000})


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class FakeSMTP:
    """Stand-in for smtplib.SMTP. Records what a real relay would have been handed."""
    sent: list[dict] = []

    def __init__(self, host, port, timeout=None):
        self.host, self.port, self.timeout = host, port, timeout

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        FakeSMTP.sent.append({"login": user})

    def send_message(self, msg):
        FakeSMTP.sent.append({"subject": msg["Subject"], "from": msg["From"],
                              "to": msg["To"], "body": msg.get_content(),
                              "host": self.host, "port": self.port})


class EmailRecorder:
    """Replaces slm.send_email in end-to-end runs so no network is ever touched."""

    def __init__(self, raises: Exception | None = None):
        self.calls: list[tuple[str, str]] = []
        self.raises = raises

    def __call__(self, cfg, subject, body, transport=None):
        self.calls.append((subject, body))
        if self.raises:
            raise self.raises


@contextlib.contextmanager
def patched(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


@contextlib.contextmanager
def env(**overrides):
    """Set/clear ORACLE_ALARM_* vars for one test and restore them afterwards."""
    keys = ["ORACLE_ALARM_SMTP_HOST", "ORACLE_ALARM_SMTP_PORT", "ORACLE_ALARM_SMTP_USER",
            "ORACLE_ALARM_SMTP_PASSWORD", "ORACLE_ALARM_EMAIL_FROM", "ORACLE_ALARM_EMAIL_TO"]
    saved = {k: os.environ.get(k) for k in keys}
    for k in keys:
        os.environ.pop(k, None)
    os.environ.update({k: v for k, v in overrides.items() if v is not None})
    try:
        yield
    finally:
        for k in keys:
            os.environ.pop(k, None)
            if saved[k] is not None:
                os.environ[k] = saved[k]


def run_monitor(tmp: Path, db: Path, backups: Path, state: Path, *extra: str,
                today: _dt.date = TODAY) -> tuple[int, dict]:
    """Drive main() exactly as Task Scheduler would, with every path pinned into tmp."""
    sentinel = tmp / "ALARM.txt"
    status_file = tmp / "status.json"
    code = slm.main(["--db", str(db), "--backup-dir", str(backups), "--state", str(state),
                     "--sentinel", str(sentinel), "--status-file", str(status_file),
                     "--now", today.isoformat(), *extra])
    payload = json.loads(status_file.read_text(encoding="utf-8")) if status_file.exists() else {}
    payload["_sentinel_exists"] = sentinel.exists()
    payload["_sentinel_text"] = sentinel.read_text(encoding="utf-8") if sentinel.exists() else ""
    return code, payload


def finding(payload: dict, tripwire_prefix: str) -> dict:
    for f in payload.get("findings", []):
        if f["tripwire"].startswith(tripwire_prefix):
            return f
    return {}


# --------------------------------------------------------------------------------------- #
# A — archive liveness, and the HOST_DOWN / JOB_BROKEN split
# --------------------------------------------------------------------------------------- #

def test_a1_job_broken(tmp: Path) -> None:
    """3 days stale while the monitor was demonstrably up -> the loud one."""
    print("\nA1 — stale archive + CONTINUOUS heartbeats -> JOB_BROKEN (escalates)")
    d = tmp / "a1"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=3)))
    state = make_state(d / "state.json",
                       [TODAY - _dt.timedelta(days=i) for i in range(1, 11)])   # T-1 .. T-10
    rec = EmailRecorder()
    with env(ORACLE_ALARM_SMTP_HOST="localhost", ORACLE_ALARM_EMAIL_FROM="a@b",
             ORACLE_ALARM_EMAIL_TO="anthony@example.invalid"), patched(slm, "send_email", rec):
        code, p = run_monitor(d, db, healthy_backups(d), state)

    f = finding(p, "A/liveness")
    check("classified JOB_BROKEN", f.get("code") == "JOB_BROKEN", f"got {f.get('code')}")
    check("severity ALARM", f.get("severity") == "ALARM")
    check("exit code 1", code == 1, f"got {code}")
    check("email escalated exactly once", len(rec.calls) == 1, f"got {len(rec.calls)}")
    check("gap days are the two provably-missed days",
          f.get("detail", {}).get("gap_days") == ["2026-08-26", "2026-08-27"],
          str(f.get("detail", {}).get("gap_days")))
    check("both gap days carry a heartbeat",
          f.get("detail", {}).get("gap_days_with_heartbeat") == ["2026-08-26", "2026-08-27"])
    check("anchor heartbeat recorded", f.get("detail", {}).get("anchor_heartbeat") == "2026-08-25")


def test_a2_fresh_is_silent(tmp: Path) -> None:
    print("\nA2 — fresh archive -> silent")
    d = tmp / "a2"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY))
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=i) for i in range(1, 11)])
    rec = EmailRecorder()
    with patched(slm, "send_email", rec):
        code, p = run_monitor(d, db, healthy_backups(d), state)

    check("status OK", p.get("status") == "OK", f"got {p.get('status')} / {p.get('findings')}")
    check("exit code 0", code == 0, f"got {code}")
    check("no email", rec.calls == [])
    check("no sentinel", not p["_sentinel_exists"])
    check("liveness reads FRESH", finding(p, "A/liveness").get("code") == "FRESH")


def test_a2b_one_day_behind_tolerated(tmp: Path) -> None:
    """The ratified threshold is `staleness > 1 day`, so this morning's job not having run
    yet is never an alarm. Pinning it stops a future 'tighten it up' from re-introducing a
    daily false positive."""
    print("\nA2b — exactly 1 day behind is inside tolerance")
    d = tmp / "a2b"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=1)))
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=i) for i in range(1, 11)])
    with patched(slm, "send_email", EmailRecorder()):
        code, p = run_monitor(d, db, healthy_backups(d), state)
    check("FRESH at staleness == threshold", finding(p, "A/liveness").get("code") == "FRESH")
    check("exit code 0", code == 0, f"got {code}")


def test_a3_host_down(tmp: Path) -> None:
    """Same stale archive as A1. Only the heartbeats differ — and that must change the verdict."""
    print("\nA3 — stale archive + MATCHING heartbeat gap -> HOST_DOWN (does NOT escalate)")
    d = tmp / "a3"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=3)))
    state = make_state(d / "state.json",
                       [TODAY - _dt.timedelta(days=i) for i in range(3, 11)])   # T-3 .. T-10
    rec = EmailRecorder()
    with env(ORACLE_ALARM_SMTP_HOST="localhost", ORACLE_ALARM_EMAIL_FROM="a@b",
             ORACLE_ALARM_EMAIL_TO="anthony@example.invalid"), patched(slm, "send_email", rec):
        code, p = run_monitor(d, db, healthy_backups(d), state)

    f = finding(p, "A/liveness")
    check("classified HOST_DOWN", f.get("code") == "HOST_DOWN", f"got {f.get('code')}")
    check("severity INFO, not ALARM", f.get("severity") == "INFO")
    check("does NOT escalate — no email sent", rec.calls == [], f"got {rec.calls}")
    check("no sentinel raised", not p["_sentinel_exists"])
    check("exit 2 (UNKNOWN), not 0 and not 1", code == 2, f"got {code}")
    check("no gap day carries a heartbeat",
          f.get("detail", {}).get("gap_days_with_heartbeat") == [])


def test_a4_teeth_heartbeat_is_load_bearing(tmp: Path) -> None:
    """TEETH. The A1 and A3 archives are IDENTICAL; only the heartbeat log differs. A
    classifier that ignores heartbeats — i.e. the brief's original design — returns the same
    verdict for both, so it cannot possibly distinguish a dead job from a sleeping PC. Shown
    failing here, then shown passing with the real classifier."""
    print("\nA4 — TEETH: heartbeat-blind classification cannot tell the two apart")
    max_date = TODAY - _dt.timedelta(days=3)
    up = {TODAY - _dt.timedelta(days=i) for i in range(1, 11)}
    down = {TODAY - _dt.timedelta(days=i) for i in range(3, 11)}

    def naive(_heartbeats):
        """The pre-mitigation design: stale is stale, alarm either way."""
        return "ALARM"

    check("NAIVE: same verdict for job-broken and host-down (blind)",
          naive(up) == naive(down) == "ALARM")

    real_up = slm.classify_staleness(max_date, TODAY, up, 1, True)
    real_down = slm.classify_staleness(max_date, TODAY, down, 1, True)
    check("REAL: verdicts diverge on the same archive",
          (real_up.code, real_down.code) == ("JOB_BROKEN", "HOST_DOWN"),
          f"got {real_up.code} / {real_down.code}")
    check("REAL: only the job-broken one escalates",
          (real_up.severity, real_down.severity) == ("ALARM", "INFO"))


def test_a5_row_floor(tmp: Path) -> None:
    print("\nA5 — relative row floor: 80% alarms, 98% silent")
    d = tmp / "a5"; d.mkdir()

    low = make_archive(d / "low.sqlite",
                       flat_days(10, TODAY, rows=100, newest_rows=80))
    f_low = slm.check_row_floor(slm.archive_day_counts(low), slm.ROW_FLOOR_FRACTION)
    check("80% of trailing median -> ROW_FLOOR", f_low.code == "ROW_FLOOR", f"got {f_low.code}")
    check("80% -> severity ALARM", f_low.severity == "ALARM")

    high = make_archive(d / "high.sqlite",
                        flat_days(10, TODAY, rows=100, newest_rows=98))
    f_high = slm.check_row_floor(slm.archive_day_counts(high), slm.ROW_FLOOR_FRACTION)
    check("98% of trailing median -> silent", f_high.code == "ROWS_OK", f"got {f_high.code}")
    check("98% -> severity OK", f_high.severity == "OK")

    # And end-to-end: a partial write must be loud even while the archive looks fresh.
    rec = EmailRecorder()
    with patched(slm, "send_email", rec):
        code, p = run_monitor(d, low, healthy_backups(d),
                              make_state(d / "state.json",
                                         [TODAY - _dt.timedelta(days=i) for i in range(1, 11)]))
    check("end-to-end: fresh-but-partial archive still exits 1", code == 1, f"got {code}")
    check("end-to-end: liveness says FRESH while row floor alarms",
          finding(p, "A/liveness").get("code") == "FRESH"
          and finding(p, "A/row-floor").get("code") == "ROW_FLOOR")


def test_a6_no_self_manufactured_baseline(tmp: Path) -> None:
    """A first install during an outage must not become 'HOST_DOWN' tomorrow just because it
    has now written heartbeats of its own. The anchor must predate the last good snapshot."""
    print("\nA6 — the monitor cannot manufacture its own baseline")
    d = tmp / "a6"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=3)))
    state = d / "state.json"                          # deliberately absent: first install
    backups = healthy_backups(d)

    with patched(slm, "send_email", EmailRecorder()):
        code1, p1 = run_monitor(d, db, backups, state)
    check("run 1 (no state) -> NO_BASELINE", finding(p1, "A/liveness").get("code") == "NO_BASELINE")
    check("run 1 wrote a heartbeat", state.exists())

    with patched(slm, "send_email", EmailRecorder()):
        code2, p2 = run_monitor(d, db, backups, state, today=TODAY + _dt.timedelta(days=1))
    check("run 2 STILL NO_BASELINE — its own heartbeats post-date the gap",
          finding(p2, "A/liveness").get("code") == "NO_BASELINE",
          f"got {finding(p2, 'A/liveness').get('code')}")
    check("run 2 still exit 2, never 0", code2 == 2, f"got {code2}")


# --------------------------------------------------------------------------------------- #
# B — backup non-progress
# --------------------------------------------------------------------------------------- #

def test_b1_frozen_backups_alarm(tmp: Path) -> None:
    print("\nB1 — two .gz with identical CONTENT -> BACKUP_FROZEN")
    d = tmp / "b1"; d.mkdir()
    frozen = b"the db stopped changing" + b"\x00" * 20000
    backups = make_backup_dir(d, {"2026-08-26": frozen, "2026-08-27": frozen})
    slm.reset_instrumentation()
    f = slm.check_backups(backups)
    check("alarms BACKUP_FROZEN", f.code == "BACKUP_FROZEN", f"got {f.code}")
    check("severity ALARM", f.severity == "ALARM")
    check("size tie forced exactly 2 decompressions", slm.DECOMPRESS_COUNT == 2,
          f"got {slm.DECOMPRESS_COUNT}")
    check("content digests match", f.detail["newest_sha256"] == f.detail["previous_sha256"])


def test_b2_progressing_backups_silent(tmp: Path) -> None:
    print("\nB2 — two differing .gz -> silent, and on the O(1) path")
    d = tmp / "b2"; d.mkdir()
    backups = make_backup_dir(d, {"2026-08-26": b"a" * 20000, "2026-08-27": b"b" * 30000})
    slm.reset_instrumentation()
    f = slm.check_backups(backups)
    check("silent (BACKUP_PROGRESSING)", f.code == "BACKUP_PROGRESSING", f"got {f.code}")
    check("severity OK", f.severity == "OK")
    check("NO decompression on the size-differs path", slm.DECOMPRESS_COUNT == 0,
          f"got {slm.DECOMPRESS_COUNT}")


def test_b3_teeth_naive_byte_compare_is_blind(tmp: Path) -> None:
    """TEETH, and the reason Tripwire B is not implemented as the brief literally wrote it.

    gzip writes the current time into a 4-byte MTIME header field, so two backups of a
    FROZEN db are never byte-identical as files. The brief's "byte-identical .gz" test is
    therefore silent on exactly the input it was written to catch. Shown failing first."""
    print("\nB3 — TEETH: file-level byte comparison never fires on a frozen archive")
    d = tmp / "b3"; d.mkdir()
    frozen = b"identical payload" + b"\x00" * 40000

    # Same basename in two directories, so the ONLY difference left is the header stamp.
    p1 = make_gz(d / "t0" / "price_history_2026-08-01.sqlite.gz", frozen)
    time.sleep(1.05)                       # cross a whole second, so the header stamp differs
    p2 = make_gz(d / "t1" / "price_history_2026-08-01.sqlite.gz", frozen)
    b1, b2 = p1.read_bytes(), p2.read_bytes()

    check("NAIVE byte-identical test stays SILENT on a frozen archive (it is theater)",
          sha256_file(p1) != sha256_file(p2))
    check("...and the files really are the same length (so size alone cannot decide either)",
          p1.stat().st_size == p2.stat().st_size, f"{p1.stat().st_size} vs {p2.stat().st_size}")
    check("...differing in exactly the 4-byte gzip MTIME header field and nowhere else",
          b1[:4] == b2[:4] and b1[4:8] != b2[4:8] and b1[8:] == b2[8:])

    # Second, independent reason the naive test is blind: gzip.open() also embeds the source
    # FILENAME, which for real rotated backups differs by date. Two rotated backups of a
    # frozen db therefore differ in two places at once, and agree on content.
    q1 = make_gz(d / "price_history_2026-08-01.sqlite.gz", frozen)
    q2 = make_gz(d / "price_history_2026-08-03.sqlite.gz", frozen)
    check("...and rotated backups also differ in the embedded FNAME field",
          q1.read_bytes() != q2.read_bytes()
          and b"price_history_2026-08-01.sqlite" in q1.read_bytes()[:64])
    check("...while still tying on size, exactly as the real Aug-01/Aug-03 pair did "
          "(34,972,144 B each)", q1.stat().st_size == q2.stat().st_size)

    check("REAL content digest catches it",
          slm.content_digest_gz(q1) == slm.content_digest_gz(q2))
    check("REAL check_backups alarms on that pair",
          slm.check_backups(d).code == "BACKUP_FROZEN", slm.check_backups(d).code)


def test_b4_unreadable_backup_is_an_alarm(tmp: Path) -> None:
    """The live backups are SYSTEM-owned and this account cannot read them. A monitor that
    treats 'cannot open' as 'nothing to report' would print OK forever."""
    print("\nB4 — an unreadable backup ALARMS (never a silent skip)")
    d = tmp / "b4"; d.mkdir()
    backups = make_backup_dir(d, {"2026-08-26": b"a" * 20000, "2026-08-27": b"b" * 30000})

    def denied(_path):
        raise PermissionError(13, "Access is denied")

    with patched(slm, "probe_readable", denied):
        f = slm.check_backups(backups)
    check("alarms BACKUP_UNREADABLE", f.code == "BACKUP_UNREADABLE", f"got {f.code}")
    check("severity ALARM", f.severity == "ALARM")
    check("message names the SYSTEM-account cause", "SYSTEM" in f.headline)


def test_b5_teeth_probe_is_load_bearing(tmp: Path) -> None:
    """TEETH for B4. Without the probe, the size-differs fast path never opens either file,
    so an entirely unreadable backup chain reads as healthy. `stat()` succeeds on files this
    account may not read — that is exactly the live situation, not a hypothetical."""
    print("\nB5 — TEETH: drop the probe and the same unreadable pair reads healthy")
    d = tmp / "b5"; d.mkdir()
    backups = make_backup_dir(d, {"2026-08-26": b"a" * 20000, "2026-08-27": b"b" * 30000})

    def naive_check_no_probe(backup_dir: Path):
        """slm.check_backups with the readability probe removed — the pre-fix version."""
        dated = sorted(((p, dd) for p in backup_dir.glob(f"{slm.FILE_PREFIX}*{slm.FILE_SUFFIX}")
                        if (dd := slm.date_from_name(p))), key=lambda t: t[1])
        prev_p, new_p = dated[-2][0], dated[-1][0]
        return "OK" if new_p.stat().st_size != prev_p.stat().st_size else "TIE"

    def denied(_path):
        raise PermissionError(13, "Access is denied")

    with patched(slm, "probe_readable", denied):
        naive_verdict = naive_check_no_probe(backups)
        real_verdict = slm.check_backups(backups).severity
    check("NAIVE (no probe) reports healthy on unreadable files", naive_verdict == "OK")
    check("REAL (with probe) alarms on the same input", real_verdict == "ALARM")


def test_b6_insufficient_backups(tmp: Path) -> None:
    print("\nB6 — fewer than 2 rotated backups is UNKNOWN, not OK")
    d = tmp / "b6"; d.mkdir()
    backups = make_backup_dir(d, {"2026-08-27": b"only one" * 100})
    f = slm.check_backups(backups)
    check("INSUFFICIENT_HISTORY", f.code == "INSUFFICIENT_HISTORY", f"got {f.code}")
    check("severity INFO — explicitly not a health verdict", f.severity == "INFO")
    check("headline says so", "NOT a health verdict" in f.headline)


def test_b7_manual_files_excluded(tmp: Path) -> None:
    """The hand-made `..._manual_pre-jsonl-capture.sqlite.gz` is not part of the rotation and
    must not be compared against a scheduled backup — same parse as backup_price_archive.py."""
    print("\nB7 — off-pattern files are not part of the comparison")
    d = tmp / "b7"; d.mkdir()
    backups = make_backup_dir(d, {"2026-08-26": b"a" * 20000, "2026-08-27": b"b" * 30000})
    make_gz(backups / f"{slm.FILE_PREFIX}2026-08-28_manual_pre-jsonl-capture{slm.FILE_SUFFIX}",
            b"c" * 40000)
    f = slm.check_backups(backups)
    check("newest compared file is the rotated 08-27, not the manual 08-28",
          f.detail.get("newest") == "price_history_2026-08-27.sqlite.gz",
          str(f.detail.get("newest")))
    check("date_from_name rejects the manual name",
          slm.date_from_name(backups /
                             f"{slm.FILE_PREFIX}2026-08-28_manual_x{slm.FILE_SUFFIX}") is None)


# --------------------------------------------------------------------------------------- #
# F — first install / no-baseline paths
# --------------------------------------------------------------------------------------- #

def test_f1_first_install_no_false_alarm(tmp: Path) -> None:
    print("\nF1 — first install on a healthy system raises nothing")
    d = tmp / "f1"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY))
    rec = EmailRecorder()
    with patched(slm, "send_email", rec):
        code, p = run_monitor(d, db, healthy_backups(d), d / "state.json")
    check("no state file, no sentinel, fresh archive -> OK", p.get("status") == "OK",
          f"got {p.get('status')}")
    check("exit 0", code == 0, f"got {code}")
    check("no email", rec.calls == [])
    check("a baseline was laid down for next time", (d / "state.json").exists())


def test_f2_first_install_stale_is_unknown_not_ok(tmp: Path) -> None:
    print("\nF2 — first install on a stale archive: UNKNOWN, never a health verdict")
    d = tmp / "f2"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=5)))
    rec = EmailRecorder()
    with patched(slm, "send_email", rec):
        code, p = run_monitor(d, db, healthy_backups(d), d / "state.json")
    f = finding(p, "A/liveness")
    check("NO_BASELINE", f.get("code") == "NO_BASELINE", f"got {f.get('code')}")
    check("status is UNKNOWN, not OK", p.get("status") == "UNKNOWN")
    check("exit 2 — 'could not tell' is not encoded as healthy", code == 2, f"got {code}")
    check("no false alarm email", rec.calls == [])
    check("headline refuses to claim health", "NOT a health verdict" in f.get("headline", ""))


def test_f3_corrupt_state_is_not_a_baseline(tmp: Path) -> None:
    print("\nF3 — a corrupt state file is treated as no baseline, not as 'monitor was down'")
    d = tmp / "f3"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=3)))
    state = d / "state.json"
    state.write_text("{ this is not json", encoding="utf-8")
    with patched(slm, "send_email", EmailRecorder()):
        code, p = run_monitor(d, db, healthy_backups(d), state)
    check("NO_BASELINE, not HOST_DOWN", finding(p, "A/liveness").get("code") == "NO_BASELINE",
          f"got {finding(p, 'A/liveness').get('code')}")
    check("exit 2", code == 2, f"got {code}")
    check("the corrupt file was replaced with a valid one",
          json.loads(state.read_text(encoding="utf-8"))["heartbeats"] == [TODAY.isoformat()])


def test_f4_thin_history_is_unknown(tmp: Path) -> None:
    print("\nF4 — too few snapshot days for a median is UNKNOWN, never OK")
    d = tmp / "f4"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(2, TODAY))
    f = slm.check_row_floor(slm.archive_day_counts(db), slm.ROW_FLOOR_FRACTION)
    check("INSUFFICIENT_HISTORY", f.code == "INSUFFICIENT_HISTORY", f"got {f.code}")
    check("severity INFO", f.severity == "INFO")
    with patched(slm, "send_email", EmailRecorder()):
        code, p = run_monitor(d, db, healthy_backups(d), d / "state.json")
    check("whole run is UNKNOWN / exit 2", (p.get("status"), code) == ("UNKNOWN", 2),
          f"got {p.get('status')} / {code}")


def test_f5_missing_archive_alarms(tmp: Path) -> None:
    print("\nF5 — a missing archive is the loudest thing there is")
    d = tmp / "f5"; d.mkdir()
    rec = EmailRecorder()
    with env(ORACLE_ALARM_SMTP_HOST="localhost", ORACLE_ALARM_EMAIL_FROM="a@b",
             ORACLE_ALARM_EMAIL_TO="t@x"), patched(slm, "send_email", rec):
        code, p = run_monitor(d, d / "nope.sqlite", healthy_backups(d), d / "state.json")
    check("ARCHIVE_MISSING", finding(p, "A/liveness").get("code") == "ARCHIVE_MISSING")
    check("exit 1", code == 1, f"got {code}")
    check("email escalated", len(rec.calls) == 1)


# --------------------------------------------------------------------------------------- #
# E — the alarm channel
# --------------------------------------------------------------------------------------- #

def test_e1_email_reaches_the_transport(tmp: Path) -> None:
    print("\nE1 — the composed alarm actually reaches the SMTP transport")
    FakeSMTP.sent = []
    cfg = slm.EmailConfig(host="smtp.example.invalid", port=587, user="u", password="p",
                          sender="oracle@example.invalid", to="anthony@example.invalid")
    f = slm.Finding("A/liveness", "JOB_BROKEN", slm.ALARM, "archive is 3d stale",
                    {"staleness_days": 3})
    subject, body = slm.compose([f], "ALARM", "2026-08-28T09:45:00Z")
    slm.send_email(cfg, subject, body, transport=FakeSMTP)

    msg = [m for m in FakeSMTP.sent if "subject" in m]
    check("exactly one message handed to the transport", len(msg) == 1)
    check("subject names the failure", msg[0]["subject"] == "[ORACLE ALARM] price archive: JOB_BROKEN",
          msg[0]["subject"])
    check("addressed correctly", (msg[0]["from"], msg[0]["to"]) ==
          ("oracle@example.invalid", "anthony@example.invalid"))
    check("body carries the finding and its detail",
          "JOB_BROKEN" in msg[0]["body"] and "staleness_days: 3" in msg[0]["body"])
    check("body says why it matters", "NON-REGENERABLE" in msg[0]["body"])
    check("logged in with the configured user", {"login": "u"} in FakeSMTP.sent)


def test_e2_unconfigured_email_still_exits_alarm(tmp: Path) -> None:
    """An alarm that cannot be delivered is not a quiet morning — it is a second failure."""
    print("\nE2 — ALARM with email UNCONFIGURED still exits 1 and says UNDELIVERABLE")
    d = tmp / "e2"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=3)))
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=i) for i in range(1, 11)])
    with env():                                   # every ORACLE_ALARM_* var cleared
        code, p = run_monitor(d, db, healthy_backups(d), state)
    check("exit 1 — never downgraded to quiet", code == 1, f"got {code}")
    check("status records UNDELIVERABLE", "UNDELIVERABLE" in p.get("email_delivery", ""),
          p.get("email_delivery"))
    check("sentinel raised as the second surface", p["_sentinel_exists"])
    check("sentinel says the email did not go out", "UNDELIVERABLE" in p["_sentinel_text"])


def test_e3_send_failure_still_exits_alarm(tmp: Path) -> None:
    print("\nE3 — a raising SMTP send still exits 1 and records UNDELIVERABLE")
    d = tmp / "e3"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY - _dt.timedelta(days=3)))
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=i) for i in range(1, 11)])
    rec = EmailRecorder(raises=OSError("relay unreachable"))
    with env(ORACLE_ALARM_SMTP_HOST="localhost", ORACLE_ALARM_EMAIL_FROM="a@b",
             ORACLE_ALARM_EMAIL_TO="t@x"), patched(slm, "send_email", rec):
        code, p = run_monitor(d, db, healthy_backups(d), state)
    check("send was attempted", len(rec.calls) == 1)
    check("exit 1", code == 1, f"got {code}")
    check("UNDELIVERABLE recorded with the cause",
          "UNDELIVERABLE" in p.get("email_delivery", "")
          and "relay unreachable" in p.get("email_delivery", ""), p.get("email_delivery"))


def test_e4_sentinel_lifecycle(tmp: Path) -> None:
    """The sentinel means 'right now'. It goes up on alarm and comes down when healthy —
    email is the durable record, so a stale sentinel would only teach Anthony to ignore it."""
    print("\nE4 — sentinel raised on alarm, cleared on the next healthy run")
    d = tmp / "e4"; d.mkdir()
    backups = healthy_backups(d)
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=i) for i in range(1, 11)])
    broken = make_archive(d / "broken.sqlite", flat_days(10, TODAY - _dt.timedelta(days=3)))
    good = make_archive(d / "good.sqlite", flat_days(10, TODAY))

    with env():
        _, p1 = run_monitor(d, broken, backups, state)
    check("sentinel present after the alarm", p1["_sentinel_exists"])
    check("sentinel names the failure", "JOB_BROKEN" in p1["_sentinel_text"])
    with env():
        _, p2 = run_monitor(d, good, backups, state)
    check("sentinel cleared once healthy", not p2["_sentinel_exists"])


# --------------------------------------------------------------------------------------- #
# T / R — cost and read-only guarantees
# --------------------------------------------------------------------------------------- #

def test_t1_upper_bound_timing_and_no_wasted_work(tmp: Path) -> None:
    """UPPER bound, deliberately. A lower-bound timing assertion has no teeth — an unwired
    timeout passes it by simply waiting longer (2026-07-16 lock-resilience lesson). The
    sharper instrument is the decompression counter: it pins the O(1) fast path directly
    instead of inferring it from a stopwatch."""
    print("\nT1 — upper-bound run time, and zero wasted decompression on the healthy path")
    d = tmp / "t1"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(30, TODAY, rows=200))
    # ~6 MB and ~9 MB of incompressible data: decompressing these would be visible work.
    backups = make_backup_dir(d, {"2026-08-26": os.urandom(6_000_000),
                                  "2026-08-27": os.urandom(9_000_000)})
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=i) for i in range(1, 11)])

    started = time.perf_counter()
    with patched(slm, "send_email", EmailRecorder()):
        code, p = run_monitor(d, db, backups, state)
    elapsed = time.perf_counter() - started

    check("healthy run", code == 0, f"got {code} / {p.get('findings')}")
    check("UPPER bound: whole run under 5.0 s", elapsed < 5.0, f"took {elapsed:.2f}s")
    check("UPPER bound: the monitor's own measurement agrees",
          p.get("elapsed_seconds", 99) < 5.0, str(p.get("elapsed_seconds")))
    check("zero decompressions on the size-differs path", p.get("decompressions") == 0,
          str(p.get("decompressions")))


def test_u1_survives_an_unattended_console_codepage(tmp: Path) -> None:
    """The monitor's only job is to be trustworthy when nobody is watching, so it has to
    survive the console it will actually be run under. Task Scheduler redirects stdout to a
    log encoded with the machine's OEM codepage; measured 2026-08-28, an em dash in the first
    status line killed the process under cp437 and produced a bare traceback + exit 1 — a
    CONTENTLESS FALSE ALARM on a perfectly healthy morning. Run as a subprocess, because that
    is the only way to exercise a real stream encoding."""
    print("\nU1 — a restrictive console codepage cannot kill the run")
    import subprocess
    d = tmp / "u1"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY))
    backups = healthy_backups(d)
    cmd = [sys.executable, str(Path(slm.__file__)),
           "--db", str(db), "--backup-dir", str(backups), "--state", str(d / "state.json"),
           "--sentinel", str(d / "ALARM.txt"), "--status-file", str(d / "status.json"),
           "--now", TODAY.isoformat(), "--no-email"]
    for codepage in ("cp437", "ascii"):
        environ = dict(os.environ, PYTHONIOENCODING=codepage)
        for k in ("ORACLE_ALARM_SMTP_HOST", "ORACLE_ALARM_EMAIL_TO", "ORACLE_ALARM_EMAIL_FROM"):
            environ.pop(k, None)
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=environ)
        check(f"[{codepage}] exits 0 on a healthy fixture", p.returncode == 0,
              f"got {p.returncode}: {p.stderr.strip()[:200]}")
        check(f"[{codepage}] no traceback", "Traceback" not in p.stderr, p.stderr.strip()[:200])
        check(f"[{codepage}] the verdict still reaches the log",
              "LIVENESS MONITOR" in p.stdout and "FRESH" in p.stdout, p.stdout.strip()[:200])


def test_r1_read_only_against_the_archive(tmp: Path) -> None:
    print("\nR1 — the archive is opened read-only and comes back byte-identical")
    d = tmp / "r1"; d.mkdir()
    db = make_archive(d / "archive.sqlite", flat_days(10, TODAY))
    before, before_size = sha256_file(db), db.stat().st_size

    uris: list[str] = []
    real_connect = slm.sqlite3.connect

    def spy(dsn, *a, **kw):          # not named `uri` — sqlite3.connect takes uri= as a kwarg
        uris.append(str(dsn))
        return real_connect(dsn, *a, **kw)

    with patched(slm.sqlite3, "connect", spy), patched(slm, "send_email", EmailRecorder()):
        code, _ = run_monitor(d, db, healthy_backups(d), d / "state.json")

    check("run completed", code == 0, f"got {code}")
    check("every archive connection carried mode=ro",
          bool(uris) and all("mode=ro" in u for u in uris), str(uris))
    check("archive byte-identical after the run", sha256_file(db) == before)
    check("archive size unchanged", db.stat().st_size == before_size)

    # And prove mode=ro is not cosmetic: a write through that same URI must be refused.
    conn = real_connect(f"file:{db}?mode=ro", uri=True)
    try:
        conn.execute("INSERT INTO price_history (snapshot_date, oracle_id) VALUES ('x','y')")
        refused = False
    except sqlite3.OperationalError:
        refused = True
    finally:
        conn.close()
    check("a write through the monitor's URI is refused by SQLite", refused)

    # The suite-wide version of this claim is Z1, which fingerprints every production path.


# --------------------------------------------------------------------------------------- #
# C — interior gaps: the blind spot A and B structurally share
# --------------------------------------------------------------------------------------- #

def gap_archive(tmp: Path, name: str, missing: list[_dt.date],
                span: int = 10, newest: _dt.date = TODAY) -> Path:
    """A contiguous span ending at `newest`, minus the days in `missing`."""
    days = [(newest - _dt.timedelta(days=span - 1 - i), 40) for i in range(span)]
    return make_archive(tmp / name, [(d, r) for d, r in days if d not in missing])


def test_c1_interior_gap_with_host_up_alarms(tmp: Path) -> None:
    """The Aug-12 / Aug-26 signature: one hole, host demonstrably up, head perfectly fresh."""
    print("\nC1 - an interior hole with the host up is a JOB MISS")
    hole = TODAY - _dt.timedelta(days=2)
    db = gap_archive(tmp, "c1.sqlite", [hole])
    state = make_state(tmp / "c1_state.json",
                       [TODAY - _dt.timedelta(days=i) for i in range(1, 8)])
    code, out = run_monitor(tmp, db, healthy_backups(tmp / "c1_bk"), state,
                            "--no-email", "--no-state-write")
    c = finding(out, "C/gaps")
    check("C1 interior gap alarms", c.get("code") == "GAP_JOB_MISS", str(c.get("code")))
    check("C1 exit code is 1", code == 1, f"exit {code}")
    check("C1 names the day", hole.isoformat() in c.get("headline", ""), c.get("headline", ""))
    check("C1 classified as job_miss",
          c.get("detail", {}).get("classification", {}).get(hole.isoformat()) == "job_miss",
          str(c.get("detail", {}).get("classification")))


def test_c2_contiguous_is_silent(tmp: Path) -> None:
    print("\nC2 - a contiguous archive says nothing")
    db = gap_archive(tmp, "c2.sqlite", [])
    state = make_state(tmp / "c2_state.json",
                       [TODAY - _dt.timedelta(days=i) for i in range(1, 8)])
    code, out = run_monitor(tmp, db, healthy_backups(tmp / "c2_bk"), state,
                            "--no-email", "--no-state-write")
    c = finding(out, "C/gaps")
    check("C2 contiguous archive is NO_GAPS", c.get("code") == "NO_GAPS", str(c.get("code")))
    check("C2 stays exit 0", code == 0, f"exit {code}")


def test_c3_teeth_head_checks_are_blind_to_it(tmp: Path) -> None:
    """THE NEGATIVE. Without C this archive reads perfectly healthy. If A or B ever catches an
    interior hole on its own, C is redundant and this test should start failing."""
    print("\nC3 - TEETH: every head-of-series check is green on the same fixture")
    hole = TODAY - _dt.timedelta(days=2)
    db = gap_archive(tmp, "c3.sqlite", [hole])
    state = make_state(tmp / "c3_state.json",
                       [TODAY - _dt.timedelta(days=i) for i in range(1, 8)])
    _, out = run_monitor(tmp, db, healthy_backups(tmp / "c3_bk"), state,
                         "--no-email", "--no-state-write")
    check("C3 A/liveness is blind to the hole",
          finding(out, "A/liveness").get("severity") == "OK", str(finding(out, "A/liveness")))
    check("C3 A/row-floor is blind to the hole",
          finding(out, "A/row-floor").get("severity") == "OK", str(finding(out, "A/row-floor")))
    check("C3 B/backup is blind to the hole",
          finding(out, "B/backup").get("severity") == "OK", str(finding(out, "B/backup")))
    check("C3 only C sees it", finding(out, "C/gaps").get("severity") == "ALARM",
          str(finding(out, "C/gaps")))


def test_c4_a_known_gap_stops_shouting(tmp: Path) -> None:
    """A hole nobody can fill is news exactly once. An alarm that repeats forever is how an
    operator learns to ignore the monitor - the failure this whole system exists to prevent."""
    print("\nC4 - a gap is news once, then stays visible without shouting")
    hole = TODAY - _dt.timedelta(days=2)
    db = gap_archive(tmp, "c4.sqlite", [hole])
    state = make_state(tmp / "c4_state.json",
                       [TODAY - _dt.timedelta(days=i) for i in range(1, 8)])
    bk = healthy_backups(tmp / "c4_bk")
    code1, out1 = run_monitor(tmp, db, bk, state, "--no-email")
    code2, out2 = run_monitor(tmp, db, bk, state, "--no-email", "--no-state-write")
    c1, c2 = finding(out1, "C/gaps"), finding(out2, "C/gaps")
    check("C4 first sighting alarms", code1 == 1 and c1.get("severity") == "ALARM", str(c1))
    check("C4 second run is quiet", c2.get("code") == "GAPS_KNOWN", str(c2.get("code")))
    check("C4 second run exits 0", code2 == 0, f"exit {code2}")
    check("C4 the gap stays visible", "1 gap day" in c2.get("headline", ""),
          c2.get("headline", ""))
    check("C4 state persisted the gap",
          hole.isoformat() in json.loads(state.read_text(encoding="utf-8")).get("known_gaps", []),
          state.read_text(encoding="utf-8"))


def test_c5_before_heartbeat_history_is_unverifiable_not_invented(tmp: Path) -> None:
    """We refuse to call a day 'host down' when we hold no record of that day at all."""
    print("\nC5 - a gap older than the heartbeat log is UNVERIFIABLE, never guessed at")
    hole = TODAY - _dt.timedelta(days=5)
    db = gap_archive(tmp, "c5.sqlite", [hole])
    state = make_state(tmp / "c5_state.json", [TODAY - _dt.timedelta(days=1)])
    code, out = run_monitor(tmp, db, healthy_backups(tmp / "c5_bk"), state,
                            "--no-email", "--no-state-write")
    c = finding(out, "C/gaps")
    check("C5 unverifiable, not job_miss",
          c.get("detail", {}).get("classification", {}).get(hole.isoformat()) == "unverifiable",
          str(c.get("detail", {}).get("classification")))
    check("C5 no alarm on one unverifiable day", code == 0, f"exit {code}")


def test_c6_long_run_alarms_even_when_the_host_was_down(tmp: Path) -> None:
    """A 3-day hole breaks the backward-only snap no matter WHY it happened. Benign cause,
    real consequence: cards get dropped from any run covering it."""
    print("\nC6 - a run at the snap tolerance alarms even on a benign cause")
    holes = [TODAY - _dt.timedelta(days=d) for d in (5, 4, 3)]
    db = gap_archive(tmp, "c6.sqlite", holes)
    hb = [TODAY - _dt.timedelta(days=d) for d in (9, 8, 7, 6, 2, 1)]
    state = make_state(tmp / "c6_state.json", hb)
    code, out = run_monitor(tmp, db, healthy_backups(tmp / "c6_bk"), state,
                            "--no-email", "--no-state-write")
    c = finding(out, "C/gaps")
    check("C6 run at tolerance alarms", c.get("code") == "GAP_RUN_EXCEEDS_TOLERANCE",
          str(c.get("code")))
    check("C6 cause was host_down, not job_miss",
          set(c.get("detail", {}).get("classification", {}).values()) == {"host_down"},
          str(c.get("detail", {}).get("classification")))
    check("C6 exits 1", code == 1, f"exit {code}")


def test_c7_staleness_at_the_head_is_not_a_gap(tmp: Path) -> None:
    """Days after the newest snapshot belong to Tripwire A. C must not double-count them, or a
    stale archive would fire two alarms for one fault."""
    print("\nC7 - the head belongs to Tripwire A; C does not double-count it")
    newest = TODAY - _dt.timedelta(days=4)
    db = gap_archive(tmp, "c7.sqlite", [], span=8, newest=newest)
    state = make_state(tmp / "c7_state.json",
                       [TODAY - _dt.timedelta(days=i) for i in range(0, 8)])
    _, out = run_monitor(tmp, db, healthy_backups(tmp / "c7_bk"), state,
                         "--no-email", "--no-state-write")
    c = finding(out, "C/gaps")
    check("C7 head staleness is not a gap", c.get("code") == "NO_GAPS", str(c.get("code")))
    check("C7 A/liveness is the one that fires",
          finding(out, "A/liveness").get("severity") == "ALARM",
          str(finding(out, "A/liveness")))



# --------------------------------------------------------------------------------------- #
# D — content stall: prices frozen while rows, counts, dates and backups all look healthy
# --------------------------------------------------------------------------------------- #

def stall_archive(tmp: Path, name: str, newest: _dt.date, stalled: list[_dt.date],
                  span: int = 20, rows: int = 200, leak: int = 3,
                  missing: list[_dt.date] | None = None, moved_share: dict | None = None) -> Path:
    days = [newest - _dt.timedelta(days=span - 1 - i) for i in range(span)]
    days = [d for d in days if d not in (missing or [])]
    return make_archive(tmp / name, [(d, rows) for d in days], stalled=set(stalled),
                        leak=leak, moved_share=moved_share)


def test_d1_regression_replays_sep_26_28(tmp: Path) -> None:
    """THE REGRESSION TEST. Replays the 2026-09-26..28 shape morning by morning: three days
    whose prices are copies of the day before them (a few cards still leak through, as 155/13/6
    did), then a catch-up day. Each stalled morning must alarm, and only D may see it; the
    catch-up morning must go quiet and keep the stall visible as a standing note."""
    print("\nD1 - REGRESSION: replay of the 2026-09-26..28 stall, one morning at a time")
    d = tmp / "d1"; d.mkdir()
    stall = [TODAY - _dt.timedelta(days=k) for k in (3, 2, 1)]
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=k) for k in range(4, 15)])
    bk = healthy_backups(d / "bk")
    for step, morning in enumerate(stall + [TODAY], start=1):
        db = stall_archive(d, f"a{step}.sqlite", morning, [x for x in stall if x <= morning])
        code, out = run_monitor(d, db, bk, state, "--no-email", today=morning)
        dd = finding(out, "D/content")
        if morning in stall:
            check(f"D1 {morning} stalled morning alarms CONTENT_STALL",
                  dd.get("code") == "CONTENT_STALL" and code == 1, f"{dd.get('code')} exit {code}")
            check(f"D1 {morning} names the day", morning.isoformat() in dd.get("headline", ""),
                  dd.get("headline", ""))
            check(f"D1 {morning} TEETH: A/B/C are all green on the same morning",
                  all(finding(out, t).get("severity") == "OK"
                      for t in ("A/liveness", "A/row-floor", "C/gaps", "B/backup")),
                  str([(t, finding(out, t).get("code"))
                       for t in ("A/liveness", "A/row-floor", "C/gaps", "B/backup")]))
        else:
            check("D1 catch-up morning is quiet (exit 0)", code == 0, f"exit {code} {dd}")
            check("D1 catch-up morning keeps the stall visible",
                  dd.get("code") == "CONTENT_STALLS_KNOWN"
                  and all(x.isoformat() in dd.get("headline", "") for x in stall),
                  dd.get("headline", ""))
    persisted = json.loads(state.read_text(encoding="utf-8")).get("known_stalls", [])
    check("D1 all three stalled days persisted in known_stalls",
          all(x.isoformat() in persisted for x in stall), str(persisted))


def test_d2_catch_up_after_a_gap_is_not_a_stall(tmp: Path) -> None:
    """A day after a missing day spans two days of movement. The tripwire is a LOWER bound, so
    that can never trip it, and the multi-day interval is kept out of the baseline."""
    print("\nD2 - a catch-up day after a host-down gap is not a stall")
    d = tmp / "d2"; d.mkdir()
    hole = TODAY - _dt.timedelta(days=1)
    db = stall_archive(d, "a.sqlite", TODAY, [], missing=[hole])
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=k) for k in range(2, 15)])
    _, out = run_monitor(d, db, healthy_backups(d / "bk"), state, "--no-email", "--no-state-write")
    dd = finding(out, "D/content")
    check("D2 catch-up interval is CONTENT_OK", dd.get("code") == "CONTENT_OK", str(dd.get("code")))
    check("D2 newest interval really spans 2 days",
          (dd.get("detail", {}).get("newest") or {}).get("span_days") == 2,
          str(dd.get("detail", {}).get("newest")))


def test_d3_floor_boundary(tmp: Path) -> None:
    """The floor with a shown negative on each side: a quiet-but-real day at 55% of normal
    churn is fine; 45% is a stall. (Live archive: lowest legitimate day 0.90x, stall 0.017x.)"""
    print("\nD3 - floor boundary: 55% of baseline churn passes, 45% alarms")
    for share, want in ((0.55, "CONTENT_OK"), (0.45, "CONTENT_STALL")):
        d = tmp / f"d3_{int(share * 100)}"; d.mkdir()
        db = stall_archive(d, "a.sqlite", TODAY, [], leak=0, moved_share={TODAY: share})
        state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=k) for k in range(1, 15)])
        _, out = run_monitor(d, db, healthy_backups(d / "bk"), state, "--no-email",
                             "--no-state-write")
        dd = finding(out, "D/content")
        check(f"D3 {share:.0%} of normal churn -> {want}", dd.get("code") == want,
              f"{dd.get('code')} {(dd.get('detail') or {}).get('newest')}")


def test_d4_sustained_stall_keeps_alarming(tmp: Path) -> None:
    """Measured 2026-09-29: if stalled days are allowed into the baseline, a long stall drags
    its own median down and the tripwire stops firing after day 5 of 10. Every one of ten
    stalled days must still be flagged -- the monitor must never learn frozen data as normal."""
    print("\nD4 - a 10-day stall is flagged on every day, not just the first five")
    d = tmp / "d4"; d.mkdir()
    stall = [TODAY - _dt.timedelta(days=k) for k in range(9, -1, -1)]
    db = stall_archive(d, "a.sqlite", TODAY, stall, span=25)
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=k) for k in range(1, 26)])
    code, out = run_monitor(d, db, healthy_backups(d / "bk"), state, "--no-email",
                            "--no-state-write")
    dd = finding(out, "D/content")
    flagged = set(dd.get("detail", {}).get("stalled", []))
    check("D4 all 10 stalled days flagged", all(x.isoformat() in flagged for x in stall),
          f"{len(flagged)} flagged: {sorted(flagged)}")
    check("D4 the newest (10th) stalled day alarms", code == 1 and dd.get("code") == "CONTENT_STALL",
          f"{dd.get('code')} exit {code}")


def test_d5_no_baseline_is_unknown_not_ok(tmp: Path) -> None:
    print("\nD5 - too little history for a churn median is UNKNOWN, never OK")
    d = tmp / "d5"; d.mkdir()
    db = stall_archive(d, "a.sqlite", TODAY, [], span=4)
    state = make_state(d / "state.json", [TODAY - _dt.timedelta(days=k) for k in range(1, 5)])
    code, out = run_monitor(d, db, healthy_backups(d / "bk"), state, "--no-email",
                            "--no-state-write")
    dd = finding(out, "D/content")
    check("D5 CONTENT_NO_BASELINE", dd.get("code") == "CONTENT_NO_BASELINE", str(dd.get("code")))
    check("D5 severity INFO, not OK", dd.get("severity") == "INFO", str(dd.get("severity")))
    check("D5 overall exit is not 0", code != 0, f"exit {code}")

# --------------------------------------------------------------------------------------- #

def test_z1_live_paths_untouched() -> None:
    """Suite-wide: after everything above has run, every production path is exactly as it was.

    Covers the live archive, the live backup directory, and the three files the monitor
    writes in production — not only the one path the read-only test happened to look at."""
    print("\nZ1 — no production path was touched by the whole suite")
    after = fingerprint_live_paths()
    for path, before in LIVE_BEFORE.items():
        check(f"unchanged: {path}", after.get(path) == before,
              f"before={before} after={after.get(path)}")

    # Teeth for the fingerprint itself, exercised through the SAME function, on a throwaway
    # file — an equality check that cannot detect inequality would report "untouched"
    # forever. Never pointed at a live path.
    with tempfile.TemporaryDirectory() as td:
        probe = Path(td) / "probe.bin"
        check("absent is distinguishable", fingerprint_live_paths([probe])[str(probe)]
              == ("absent",))
        probe.write_bytes(b"before")
        first = fingerprint_live_paths([probe])
        check("creating the file changes the fingerprint", first != {str(probe): ("absent",)})
        probe.write_bytes(b"after-and-rather-longer")
        check("writing to the file changes the fingerprint",
              fingerprint_live_paths([probe]) != first)


def main() -> int:
    print("\nPRICE-ARCHIVE LIVENESS MONITOR — P-4 GATE (kickoff 2026-08-27 §4)")
    print("Offline: temp fixture archives, temp .gz, injected SMTP. The live archive, the")
    print("live backup dir and the live state/sentinel files are never opened.")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_a1_job_broken(tmp)
        test_a2_fresh_is_silent(tmp)
        test_a2b_one_day_behind_tolerated(tmp)
        test_a3_host_down(tmp)
        test_a4_teeth_heartbeat_is_load_bearing(tmp)
        test_a5_row_floor(tmp)
        test_a6_no_self_manufactured_baseline(tmp)
        test_b1_frozen_backups_alarm(tmp)
        test_b2_progressing_backups_silent(tmp)
        test_b3_teeth_naive_byte_compare_is_blind(tmp)
        test_b4_unreadable_backup_is_an_alarm(tmp)
        test_b5_teeth_probe_is_load_bearing(tmp)
        test_b6_insufficient_backups(tmp)
        test_b7_manual_files_excluded(tmp)
        test_f1_first_install_no_false_alarm(tmp)
        test_f2_first_install_stale_is_unknown_not_ok(tmp)
        test_f3_corrupt_state_is_not_a_baseline(tmp)
        test_f4_thin_history_is_unknown(tmp)
        test_f5_missing_archive_alarms(tmp)
        test_e1_email_reaches_the_transport(tmp)
        test_e2_unconfigured_email_still_exits_alarm(tmp)
        test_e3_send_failure_still_exits_alarm(tmp)
        test_e4_sentinel_lifecycle(tmp)
        test_t1_upper_bound_timing_and_no_wasted_work(tmp)
        test_u1_survives_an_unattended_console_codepage(tmp)
        test_r1_read_only_against_the_archive(tmp)
        test_c1_interior_gap_with_host_up_alarms(tmp)
        test_c2_contiguous_is_silent(tmp)
        test_c3_teeth_head_checks_are_blind_to_it(tmp)
        test_c4_a_known_gap_stops_shouting(tmp)
        test_c5_before_heartbeat_history_is_unverifiable_not_invented(tmp)
        test_c6_long_run_alarms_even_when_the_host_was_down(tmp)
        test_c7_staleness_at_the_head_is_not_a_gap(tmp)
        test_d1_regression_replays_sep_26_28(tmp)
        test_d2_catch_up_after_a_gap_is_not_a_stall(tmp)
        test_d3_floor_boundary(tmp)
        test_d4_sustained_stall_keeps_alarming(tmp)
        test_d5_no_baseline_is_unknown_not_ok(tmp)

    test_z1_live_paths_untouched()

    print("\n" + "=" * 78)
    if failures:
        print(f"OVERALL: FAIL — {len(failures)} check(s) failed:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("OVERALL: PASS — A/B/C/D tripwires, HOST_DOWN vs JOB_BROKEN, row floor, interior gaps,")
    print("content stall (incl. the 2026-09-26..28 replay),")
    print("first-install, alarm delivery, cost bound and read-only access all hold, each with a")
    print("shown negative.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
