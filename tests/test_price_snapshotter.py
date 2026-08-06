"""
tests/test_price_snapshotter.py — correctness gate for price_snapshotter.py
                                  (retroactive audit, Code kickoff 2026-07-16 §3).

The price archive is PRECIOUS and NON-REGENERABLE: a wrong value written today is a
wrong value forever, and it is silent — nothing downstream can tell a real $0.50 from
a fabricated one. So each claim in the kickoff's §2 table gets a test with teeth here.

Claims covered:
  C1  missing / None / unparseable price -> SQL NULL, never a fabricated stand-in number
      (+ a MUTATION check: proves the C1 test actually fails if a fallback creeps back in)
  C2  idempotent writes — same date twice refreshes, never duplicates
  C3  cards without oracle_id are skipped
  C4  default_cards aggregates to cheapest non-foil usd; a None never displaces a number
  C6  schema + index + provenance present
  F3  --limit refuses the live archive, so a partial run cannot corrupt a full snapshot
      (§6 scoped change; DEFAULT_DB is monkeypatched to a decoy — never the real archive)
  F4  that guard FAILS CLOSED — a locked/unreadable archive refuses rather than passes
  LOCK a locked archive is a HANDLED miss — nonzero + logged, never a bare traceback
       (lock-resilience follow-up brief §4)
  minors: _to_price finite-guard (inf/nan -> NULL); SCRYFALL_HEADERS single-source

Everything runs offline against a small synthetic bulk JSON and a TEMP db — the live
`price_history.sqlite` is never opened, let alone written.

Usage:
    python tests/test_price_snapshotter.py
Exit code: 0 = PASS (all claims hold), 1 = FAIL.
"""

import contextlib
import hashlib
import io
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import price_snapshotter as ps

DATE = "2026-07-16"
PROV = "2026-07-16T09:02:59.033+00:00"

# Synthetic bulk: one card per hazard the archive can hit.
ORACLE_BULK = [
    # A normal, priced card — the control.
    {"oracle_id": "oid-priced", "name": "Priced Card", "set": "aaa",
     "prices": {"usd": "1.25", "usd_foil": "4.00", "usd_etched": None}},
    # usd explicitly None — the 0.5-fallback hazard.
    {"oracle_id": "oid-none", "name": "No Data Card", "set": "aaa",
     "prices": {"usd": None, "usd_foil": None, "usd_etched": None}},
    # prices key absent entirely.
    {"oracle_id": "oid-noprices", "name": "No Prices Key", "set": "aaa"},
    # usd unparseable garbage.
    {"oracle_id": "oid-garbage", "name": "Garbage Price", "set": "aaa",
     "prices": {"usd": "not-a-number", "usd_foil": "", "usd_etched": None}},
    # A real $0.50 card — must NOT be mistaken for a fallback by our own test.
    {"oracle_id": "oid-real-half", "name": "Real Fifty Cent Card", "set": "aaa",
     "prices": {"usd": "0.50", "usd_foil": None, "usd_etched": None}},
    # C3: no oracle_id at all (token) and an empty-string oracle_id (art series).
    {"name": "Goblin Token", "set": "taaa", "prices": {"usd": "0.10"}},
    {"oracle_id": "", "name": "Art Series Card", "set": "aaaa", "prices": {"usd": "0.30"}},
]

# default_cards: multiple printings per oracle_id, in adversarial orders.
DEFAULT_BULK = [
    # Cheapest arrives LAST — min must still win.
    {"oracle_id": "oid-multi", "name": "Multi A", "set": "aaa", "prices": {"usd": "5.00"}},
    {"oracle_id": "oid-multi", "name": "Multi B", "set": "bbb", "prices": {"usd": "0.75"}},
    {"oracle_id": "oid-multi", "name": "Multi C", "set": "ccc", "prices": {"usd": "3.00"}},
    # None arrives AFTER a real number — must not displace it.
    {"oracle_id": "oid-num-then-none", "name": "Num First", "set": "aaa", "prices": {"usd": "2.00"}},
    {"oracle_id": "oid-num-then-none", "name": "None Second", "set": "bbb", "prices": {"usd": None}},
    # None arrives BEFORE a real number — the number must win.
    {"oracle_id": "oid-none-then-num", "name": "None First", "set": "aaa", "prices": {"usd": None}},
    {"oracle_id": "oid-none-then-num", "name": "Num Second", "set": "bbb", "prices": {"usd": "9.99"}},
    # Every printing unpriced — stays NULL, never 0.5.
    {"oracle_id": "oid-all-none", "name": "All None A", "set": "aaa", "prices": {"usd": None}},
    {"oracle_id": "oid-all-none", "name": "All None B", "set": "bbb", "prices": {"usd": None}},
]

failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(label)


def write_bulk(tmp: Path, name: str, cards: list) -> Path:
    p = tmp / name
    p.write_text(json.dumps(cards), encoding="utf-8")
    return p


def fetch(conn, oid: str):
    return conn.execute(
        "SELECT name, usd, usd_foil, usd_etched, set_code, scryfall_updated_at "
        "FROM price_history WHERE snapshot_date=? AND oracle_id=?", (DATE, oid)
    ).fetchone()


# --------------------------------------------------------------------------- #
# C1 — NULL, never 0.5
# --------------------------------------------------------------------------- #

def test_c1_null_not_fallback(tmp: Path) -> None:
    print("\nC1 — missing/bad prices store as NULL, never the 0.5 fallback")

    # Unit level: the cast itself.
    check("_to_price(None) is None", ps._to_price(None) is None)
    check("_to_price('') is None", ps._to_price("") is None)
    check("_to_price('not-a-number') is None", ps._to_price("not-a-number") is None)
    check("_to_price('1.25') == 1.25", ps._to_price("1.25") == 1.25)

    # End-to-end: parse -> write -> read back out of SQLite.
    conn = ps.init_db(tmp / "c1.sqlite")
    rows = ps.rows_from_bulk(write_bulk(tmp, "c1.json", ORACLE_BULK), "oracle_cards")
    ps.write_snapshot(conn, DATE, rows, PROV)

    # THE TEETH: a stored non-NULL for a no-data card is a hard fail. This is what
    # catches a 0.5 fallback creeping back into the price path.
    for oid in ("oid-none", "oid-noprices", "oid-garbage"):
        stored = fetch(conn, oid)[1]
        check(f"{oid}: usd stored as SQL NULL", stored is None,
              f"got {stored!r}" + (" — 0.5 FALLBACK LEAK" if stored == 0.5 else ""))

    # The control: a genuine 0.50 must survive as 0.50 (the test must not be a
    # blanket "0.5 is always wrong" rule — that would forbid real fifty-cent cards).
    check("oid-real-half: genuine $0.50 stored as 0.5", fetch(conn, "oid-real-half")[1] == 0.5)
    check("oid-priced: usd 1.25 round-trips", fetch(conn, "oid-priced")[1] == 1.25)
    check("oid-garbage: unparseable usd_foil '' -> NULL", fetch(conn, "oid-garbage")[2] is None)
    conn.close()


def test_c1_mutation_teeth(tmp: Path) -> None:
    """Prove the C1 test can actually fail: force the 0.5 fallback in and confirm
    the NULL assertion catches it. A test that cannot fail is not a gate."""
    print("\nC1-MUTATION — the C1 check has teeth (fallback injected on purpose)")

    original = ps._to_price
    try:
        ps._to_price = lambda raw: original(raw) if original(raw) is not None else 0.5
        conn = ps.init_db(tmp / "c1mut.sqlite")
        rows = ps.rows_from_bulk(write_bulk(tmp, "c1mut.json", ORACLE_BULK), "oracle_cards")
        ps.write_snapshot(conn, DATE, rows, PROV)
        leaked = fetch(conn, "oid-none")[1]
        conn.close()
    finally:
        ps._to_price = original

    check("injected 0.5 fallback IS detected by the C1 assertion", leaked == 0.5,
          f"mutant stored {leaked!r}; if this is None the C1 test is toothless")
    check("_to_price restored after mutation", ps._to_price(None) is None)


# --------------------------------------------------------------------------- #
# C2 — idempotency
# --------------------------------------------------------------------------- #

def test_c2_idempotent(tmp: Path) -> None:
    print("\nC2 — writing the same date twice refreshes, never duplicates")
    conn = ps.init_db(tmp / "c2.sqlite")
    rows = ps.rows_from_bulk(write_bulk(tmp, "c2.json", ORACLE_BULK), "oracle_cards")

    ps.write_snapshot(conn, DATE, rows, PROV)
    first = conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0]
    ps.write_snapshot(conn, DATE, rows, PROV)
    second = conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0]
    check("row count unchanged on re-run", first == second, f"{first} -> {second}")

    dupes = conn.execute(
        "SELECT COUNT(*) FROM (SELECT snapshot_date, oracle_id FROM price_history "
        "GROUP BY snapshot_date, oracle_id HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    check("no duplicate (date, oracle_id) pairs", dupes == 0, f"{dupes} dupes")

    # Refresh semantics: a changed price on the same date must overwrite, not stack.
    rows["oid-priced"]["usd"] = 7.77
    ps.write_snapshot(conn, DATE, rows, PROV)
    third = conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0]
    check("re-run with changed price still no growth", third == first, f"{first} -> {third}")
    check("changed price overwrote in place", fetch(conn, "oid-priced")[1] == 7.77)

    # A different date must coexist, not collide.
    ps.write_snapshot(conn, "2026-07-17", rows, PROV)
    dates = conn.execute("SELECT COUNT(DISTINCT snapshot_date) FROM price_history").fetchone()[0]
    check("a second date coexists as its own snapshot", dates == 2, f"{dates} dates")
    conn.close()


# --------------------------------------------------------------------------- #
# C3 — no oracle_id -> skipped
# --------------------------------------------------------------------------- #

def test_c3_skip_no_oracle_id(tmp: Path) -> None:
    print("\nC3 — cards without an oracle_id are skipped")
    rows = ps.rows_from_bulk(write_bulk(tmp, "c3.json", ORACLE_BULK), "oracle_cards")
    check("token (no oracle_id key) absent", "Goblin Token" not in {r["name"] for r in rows.values()})
    check("art-series (empty-string oracle_id) absent", "" not in rows)
    check("no null/empty keys survived", all(k for k in rows))
    check("the 5 real cards did survive", len(rows) == 5, f"got {len(rows)}")


# --------------------------------------------------------------------------- #
# C4 — default_cards min-aggregation
# --------------------------------------------------------------------------- #

def test_c4_cheapest_printing(tmp: Path) -> None:
    print("\nC4 — default_cards aggregates to the cheapest non-foil usd per oracle_id")
    path = write_bulk(tmp, "c4.json", DEFAULT_BULK)
    rows = ps.rows_from_bulk(path, "default_cards")

    check("cheapest printing wins (0.75 of 5.00/0.75/3.00)", rows["oid-multi"]["usd"] == 0.75,
          f"got {rows['oid-multi']['usd']!r}")
    check("winning row carries its own printing's set", rows["oid-multi"]["set_code"] == "bbb")
    check("None after a number does not displace it", rows["oid-num-then-none"]["usd"] == 2.00,
          f"got {rows['oid-num-then-none']['usd']!r}")
    check("number after a None does replace it", rows["oid-none-then-num"]["usd"] == 9.99,
          f"got {rows['oid-none-then-num']['usd']!r}")
    check("all-unpriced oracle_id stays None (not 0.5)", rows["oid-all-none"]["usd"] is None,
          f"got {rows['oid-all-none']['usd']!r}")

    # oracle_cards mode must NOT min-aggregate — it is one representative printing,
    # last-wins. Guards against the two modes silently converging.
    orc = ps.rows_from_bulk(path, "oracle_cards")
    check("oracle_cards mode does not min-aggregate (last printing wins)",
          orc["oid-multi"]["usd"] == 3.00, f"got {orc['oid-multi']['usd']!r}")


# --------------------------------------------------------------------------- #
# C6 — schema, index, provenance
# --------------------------------------------------------------------------- #

def test_c6_schema(tmp: Path) -> None:
    print("\nC6 — schema, index, and provenance")
    db = tmp / "c6.sqlite"
    conn = ps.init_db(db)
    rows = ps.rows_from_bulk(write_bulk(tmp, "c6.json", ORACLE_BULK), "oracle_cards")
    ps.write_snapshot(conn, DATE, rows, PROV)

    cols = {r[1]: r for r in conn.execute("PRAGMA table_info(price_history)")}
    expected = {"snapshot_date", "oracle_id", "name", "usd", "usd_foil",
                "usd_etched", "set_code", "scryfall_updated_at"}
    check("all 8 columns present", set(cols) == expected, f"got {sorted(cols)}")
    check("PK is (snapshot_date, oracle_id)",
          cols["snapshot_date"][5] == 1 and cols["oracle_id"][5] == 2)
    check("usd column is REAL (nullable)", cols["usd"][2] == "REAL" and cols["usd"][3] == 0)

    idx = {r[1] for r in conn.execute("PRAGMA index_list(price_history)")}
    check("time-series index exists", "idx_price_history_oracle" in idx, f"got {idx}")
    check("provenance recorded", fetch(conn, "oid-priced")[5] == PROV)

    # init_db must be safe to call on an existing archive (the daily job does this).
    conn.close()
    conn2 = ps.init_db(db)
    check("init_db is idempotent on an existing db",
          conn2.execute("SELECT COUNT(*) FROM price_history").fetchone()[0] == 5)
    conn2.close()


# --------------------------------------------------------------------------- #
# F3 — --limit must never write a partial snapshot into the live archive
# --------------------------------------------------------------------------- #

def test_f3_limit_refuses_live_archive(tmp: Path) -> None:
    """The §6 regression test: a partial run must not corrupt a full snapshot.

    DEFAULT_DB is monkeypatched to a temp file, so the "live archive" under test is a
    decoy — the real price_history.sqlite is never a candidate here.
    """
    print("\nF3 — --limit refuses the live archive (partial run cannot corrupt a full snapshot)")

    live = tmp / "decoy_live.sqlite"
    conn = ps.init_db(live)
    full = ps.rows_from_bulk(write_bulk(tmp, "f3.json", ORACLE_BULK), "oracle_cards")
    ps.write_snapshot(conn, DATE, full, PROV)
    before = conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0]
    before_priced = fetch(conn, "oid-priced")[1]
    conn.close()

    original_default, original_argv = ps.DEFAULT_DB, sys.argv
    try:
        ps.DEFAULT_DB = live

        check("_is_default_archive: bare default path -> True", ps._is_default_archive(live))
        # The Task Scheduler wrapper passes the archive as an ABSOLUTE path; it must be
        # recognised as the same file, or the guard would be trivially bypassed by the
        # exact invocation that runs every day.
        check("_is_default_archive: absolute form of same file -> True",
              ps._is_default_archive(Path(str(live.resolve()))))
        check("_is_default_archive: a throwaway db -> False",
              ps._is_default_archive(tmp / "smoke.sqlite") is False)

        sys.argv = ["price_snapshotter.py", "--limit", "2", "--db", str(live)]
        rc = ps.main()
        check("main() refuses --limit against the live archive", rc == 2, f"rc={rc}")

        sys.argv = ["price_snapshotter.py", "--limit", "2", "--db", str(live.resolve())]
        rc_abs = ps.main()
        check("main() refuses the absolute (scheduler-style) form too", rc_abs == 2, f"rc={rc_abs}")

        # THE CWD HOLE: DEFAULT_DB is a bare filename, so the path check alone is
        # CWD-relative — invoked from elsewhere, the live archive stops matching it and
        # a path-only guard would wave the partial write straight through. The row
        # check is what closes this, so pin it: with the path check made to miss (by
        # pointing DEFAULT_DB at an unrelated file), a populated target must STILL be
        # refused.
        ps.DEFAULT_DB = tmp / "somewhere_else" / "price_history.sqlite"
        check("path check now misses the archive (hole reproduced)",
              ps._is_default_archive(live) is False)
        sys.argv = ["price_snapshotter.py", "--limit", "2", "--db", str(live)]
        rc_cwd = ps.main()
        check("populated archive refused anyway, via the row check", rc_cwd == 2, f"rc={rc_cwd}")

        # A refusal must leave NOTHING behind — not even an empty schema-only db.
        # (The guard runs before init_db precisely so this holds.)
        ghost = tmp / "never_created.sqlite"
        ps.DEFAULT_DB = ghost
        sys.argv = ["price_snapshotter.py", "--limit", "2", "--db", str(ghost)]
        rc_ghost = ps.main()
        check("refusal on a nonexistent default path returns 2", rc_ghost == 2, f"rc={rc_ghost}")
        check("refusal created no db file", ghost.exists() is False)
    finally:
        ps.DEFAULT_DB, sys.argv = original_default, original_argv

    conn = sqlite3.connect(str(live))
    after = conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0]
    check("full snapshot still intact (no rows dropped/added)", after == before, f"{before} -> {after}")
    check("existing prices untouched", fetch(conn, "oid-priced")[1] == before_priced)
    provs = conn.execute(
        "SELECT COUNT(DISTINCT scryfall_updated_at) FROM price_history WHERE snapshot_date=?", (DATE,)
    ).fetchone()[0]
    check("one provenance stamp in the snapshot (no partial-run mixing)", provs == 1, f"{provs} stamps")
    conn.close()


def test_f3_limit_allowed_on_throwaway(tmp: Path) -> None:
    """The guard must refuse the archive WITHOUT breaking the legitimate smoke test —
    a guard that blocks the valid use would just get removed."""
    print("\nF3 — --limit still works against a fresh throwaway db")
    rows = ps.rows_from_bulk(write_bulk(tmp, "f3b.json", ORACLE_BULK), "oracle_cards", limit=2)
    check("limit=2 truncates the parse", len(rows) == 2, f"got {len(rows)}")

    original_default = ps.DEFAULT_DB
    try:
        ps.DEFAULT_DB = tmp / "decoy_live.sqlite"

        # Not-yet-existing scratch path: the common smoke-test case.
        check("nonexistent scratch path is NOT refused",
              ps._partial_write_refusal(tmp / "brand_new.sqlite") is None)

        # Existing but empty scratch db: also fine, nothing to corrupt.
        scratch = tmp / "smoke.sqlite"
        conn = ps.init_db(scratch)
        check("existing but EMPTY scratch db is NOT refused",
              ps._partial_write_refusal(scratch) is None,
              f"got {ps._partial_write_refusal(scratch)!r}")

        # Once that scratch db holds a snapshot it carries history too, and a second
        # partial run would merge into it — same corruption, so same refusal.
        ps.write_snapshot(conn, DATE, rows, PROV)
        conn.close()
        reason = ps._partial_write_refusal(scratch)
        check("scratch db that now holds rows IS refused", reason is not None, f"got {reason!r}")

        # A file that genuinely isn't one of our archives must not be refused. This is
        # the ONLY sense in which "unreadable" may pass — see test_f4_fails_closed.
        alien = tmp / "not_an_archive.sqlite"
        alien.write_bytes(b"this is not a sqlite database")
        check("non-archive junk file is NOT refused ('file is not a database')",
              ps._partial_write_refusal(alien) is None)

        # A real sqlite db that simply isn't ours ('no such table') is also fine.
        other = sqlite3.connect(str(tmp / "other_app.sqlite"))
        other.execute("CREATE TABLE something_else (x INT)")
        other.commit()
        other.close()
        check("unrelated sqlite db is NOT refused ('no such table')",
              ps._partial_write_refusal(tmp / "other_app.sqlite") is None)
    finally:
        ps.DEFAULT_DB = original_default


def test_f4_fails_closed(tmp: Path) -> None:
    """F4 regression: the guard must FAIL CLOSED on a db it cannot read.

    A LOCKED archive is the realistic race — the daily snapshot committing while someone
    fires a smoke test from another CWD. "Cannot read" must never be treated as "empty":
    that would allow exactly the partial merge the guard exists to prevent, and the
    damage lands in a non-regenerable file. Only "not a database" / "no such table" —
    which genuinely mean "not our archive" — are allowed through.
    """
    print("\nF4 — the guard fails CLOSED on an unreadable/locked archive")

    archive = tmp / "locked_archive.sqlite"
    conn = ps.init_db(archive)
    rows = ps.rows_from_bulk(write_bulk(tmp, "f4.json", ORACLE_BULK), "oracle_cards")
    ps.write_snapshot(conn, DATE, rows, PROV)
    conn.close()

    original_default = ps.DEFAULT_DB
    try:
        # Point DEFAULT_DB elsewhere so the PATH check misses — isolating the row check,
        # which is the branch that must hold the line here.
        ps.DEFAULT_DB = tmp / "elsewhere.sqlite"
        check("path check misses (row check is on its own)",
              ps._is_default_archive(archive) is False)
        check("readable populated archive is refused (control)",
              ps._partial_write_refusal(archive) is not None)

        # Now hold an exclusive lock, as a concurrent snapshot write would.
        locker = sqlite3.connect(str(archive))
        locker.execute("BEGIN EXCLUSIVE")
        try:
            reason = ps._partial_write_refusal(archive)
        finally:
            locker.rollback()
            locker.close()

        check("LOCKED archive is REFUSED, not waved through", reason is not None,
              f"got {reason!r} — fail-OPEN would corrupt the archive under this exact race")
        if reason:
            check("refusal explains it could not read the db", "could not be read" in reason,
                  f"got {reason!r}")

        # And it recovers: once unlocked, the normal row-check reason returns.
        after = ps._partial_write_refusal(archive)
        check("after unlock, refuses via the row check again",
              after is not None and "already holds" in after, f"got {after!r}")
    finally:
        ps.DEFAULT_DB = original_default


def test_f3_limit_zero_coupling(tmp: Path) -> None:
    """`--limit 0` is falsy, so the guard skips it. That is only safe because
    rows_from_bulk treats 0 as "no limit" and parses in FULL — a full run is not a
    partial write. Pin that coupling: if rows_from_bulk ever starts honouring 0 as
    "parse nothing", the guard's skip silently becomes a hole."""
    print("\nF3 — --limit 0 parses in FULL (why the falsy guard-skip is safe)")
    rows = ps.rows_from_bulk(write_bulk(tmp, "f3c.json", ORACLE_BULK), "oracle_cards", limit=0)
    check("limit=0 parses everything, not nothing", len(rows) == 5, f"got {len(rows)}")


# --------------------------------------------------------------------------- #
# Lock resilience — a locked archive is a HANDLED, visible miss
# --------------------------------------------------------------------------- #

def test_lock_resilience(tmp: Path) -> None:
    """Follow-up brief §4: a held-lock archive must surface a HANDLED failure —
    nonzero return, a log line, no uncaught traceback — and leave the archive intact.

    Mirrors test_f4_fails_closed's lock-holding pattern. The distinction that matters:
    F4 is about a PARTIAL run being refused; this is about the REAL daily run failing
    visibly instead of dying in a stack dump. Both must never quietly succeed.
    """
    print("\nLOCK — a locked archive is a handled, logged, nonzero miss (no traceback)")

    archive = tmp / "daily_archive.sqlite"
    conn = ps.init_db(archive)
    rows = ps.rows_from_bulk(write_bulk(tmp, "lock.json", ORACLE_BULK), "oracle_cards")
    ps.write_snapshot(conn, DATE, rows, PROV)
    conn.close()
    before = (archive.stat().st_size, hashlib.sha256(archive.read_bytes()).hexdigest())

    # init_db must WAIT rather than die on SQLite's ~5s default, then raise cleanly.
    locker = sqlite3.connect(str(archive))
    locker.execute("BEGIN EXCLUSIVE")
    try:
        t0 = time.time()
        try:
            # Short timeout: assert the wait/raise contract without a 30s test.
            ps.init_db(archive, timeout=1.0)
            check("init_db raises on a lock rather than returning", False, "it returned a conn")
        except sqlite3.OperationalError as e:
            waited = time.time() - t0
            check("init_db raises OperationalError on a held lock", "locked" in str(e).lower(),
                  f"got {e}")
            check("init_db WAITS for the timeout (not an instant give-up)", waited >= 0.9,
                  f"waited {waited:.2f}s")
            # TEETH — bound it ABOVE too. A lower bound alone proves nothing: if the
            # timeout were dropped from the connect() call, SQLite falls back to its ~5s
            # default and waits ~6.5s, which SATISFIES ">= 0.9" by waiting LONGER. An
            # unwired timeout would look identical to a wired one. Honoured lands ~1.7s
            # (the busy handler overshoots, ~1.5x at this scale); unwired lands ~6.5s.
            # 4.0s sits in the gap. The margin is structural, not just empirical: SQLite
            # never gives up BEFORE its timeout, so the unwired case has a hard 5.0s floor.
            check("init_db HONOURS the passed timeout (not SQLite's ~5s default)",
                  waited < 4.0,
                  f"waited {waited:.2f}s for timeout=1.0 (unwired would be ~6.5s)")

        check("CONNECT_TIMEOUT_S is the long, daily-job-appropriate wait",
              ps.CONNECT_TIMEOUT_S >= 30.0, f"got {ps.CONNECT_TIMEOUT_S}")
        check("and it is longer than the --limit guard's deliberately short wait",
              ps.CONNECT_TIMEOUT_S > ps.LOCK_TIMEOUT_S,
              f"connect={ps.CONNECT_TIMEOUT_S} guard={ps.LOCK_TIMEOUT_S}")

        # main() must HANDLE it: nonzero return, no exception escaping.
        original_default, original_argv = ps.DEFAULT_DB, sys.argv
        original_timeout = ps.CONNECT_TIMEOUT_S
        try:
            ps.CONNECT_TIMEOUT_S = 1.0  # keep the gate fast; the contract is the same
            ps.DEFAULT_DB = tmp / "elsewhere.sqlite"
            sys.argv = ["price_snapshotter.py", "--db", str(archive), "--stats"]
            t_main = time.time()
            try:
                rc = ps.main()
                escaped = None
            except Exception as e:  # an uncaught traceback is exactly the bug
                rc, escaped = None, e
            main_took = time.time() - t_main
            check("main() returns instead of raising on a locked archive", escaped is None,
                  f"escaped: {type(escaped).__name__}: {escaped}" if escaped else "")
            check("main() returns nonzero (a VISIBLE miss, not a fake success)", rc == 1,
                  f"rc={rc}")
            # TEETH — this is why init_db resolves CONNECT_TIMEOUT_S at CALL time. If it
            # were a default argument bound at import, the patch above would be inert,
            # main() would wait the full 30s, and rc==1 would still pass — the test would
            # go quietly slow instead of red. Bound the duration so that regression is a
            # FAILURE, not a 30s pause nobody notices.
            check("main() honours the patched CONNECT_TIMEOUT_S (resolved at call time)",
                  main_took < 10.0,
                  f"took {main_took:.1f}s with CONNECT_TIMEOUT_S patched to 1.0 "
                  f"(import-bound would ignore the patch and wait the full 30s)")

            # The case the brief is actually about: the DAILY job (a write run, no
            # --stats) finding the archive locked. init_db fails before any download, so
            # this exercises the real shape without touching the network.
            real_resolve = ps.resolve_bulk_entry
            try:
                def _must_not_run(_bulk):
                    raise AssertionError("reached the network despite a locked archive")
                ps.resolve_bulk_entry = _must_not_run
                sys.argv = ["price_snapshotter.py", "--db", str(archive)]
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    rc_daily = ps.main()
                said = out.getvalue()
            finally:
                ps.resolve_bulk_entry = real_resolve

            check("daily-shaped run (no --stats) on a locked archive returns 1",
                  rc_daily == 1, f"rc={rc_daily}")
            check("it never reaches the network", "reached the network" not in said)
            check("and it DOES say the day was missed", "SNAPSHOT WAS NOT TAKEN" in said,
                  f"log was: {said!r}")

            # ...whereas the read-only aux run above must NOT say that: --stats writes
            # nothing, so it cannot miss a day. Pins the is_write_run split.
            out = io.StringIO()
            sys.argv = ["price_snapshotter.py", "--db", str(archive), "--stats"]
            with contextlib.redirect_stdout(out):
                ps.main()
            check("a locked --stats does NOT claim a missed snapshot",
                  "SNAPSHOT WAS NOT TAKEN" not in out.getvalue(),
                  f"log was: {out.getvalue()!r}")

            # The same invariant one level up: the __main__ last-resort handler runs
            # outside main() and cannot know the mode, so it must not claim a missed day
            # either — a bad --export-csv path reaches it from a read-only run.
            guard = Path(ps.__file__).read_text(encoding="utf-8").split('if __name__ == "__main__":')[1]
            check("the FATAL guard does not assert a missed snapshot",
                  "SNAPSHOT WAS NOT TAKEN" not in guard,
                  "the last-resort guard claims a missed day it cannot know about")
            check("the FATAL guard still reports the failure and keeps the traceback",
                  "did not complete" in guard and "print_exc" in guard)
        finally:
            ps.CONNECT_TIMEOUT_S = original_timeout
            ps.DEFAULT_DB, sys.argv = original_default, original_argv
    finally:
        locker.rollback()
        locker.close()

    after = (archive.stat().st_size, hashlib.sha256(archive.read_bytes()).hexdigest())
    check("archive byte-identical after the failed run", after == before)

    # And it recovers once the lock clears — the miss is retry-able, which is the whole
    # point of exiting nonzero rather than swallowing it.
    conn = ps.init_db(archive)
    check("after unlock, init_db opens normally again",
          conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0] == 5)
    conn.close()


def test_daily_happy_path(tmp: Path) -> None:
    """Follow-up brief §4: the daily happy path is unchanged — no --limit, unlocked db,
    exit 0. Drives the REAL main() end-to-end with only the network stubbed, so the
    startup restructure (init_db + aux + count now inside a try) is proven not to have
    broken the one path that actually matters every morning.
    """
    print("\nDAILY — the unattended happy path still takes a full snapshot (exit 0)")

    db = tmp / "daily_happy.sqlite"
    bulk = write_bulk(tmp, "daily.json", ORACLE_BULK)

    real_resolve, real_download = ps.resolve_bulk_entry, ps.download_bulk
    original_default, original_argv = ps.DEFAULT_DB, sys.argv
    try:
        # Stub the network only: everything else is the real code path.
        # 2026-08 JSONL schema: entries carry jsonl_download_uri / compressed_size,
        # and download_bulk now receives the whole entry (not a bare URI).
        ps.resolve_bulk_entry = lambda bulk_type: {
            "jsonl_download_uri": "https://example.invalid/bulk.jsonl.gz",
            "updated_at": PROV, "compressed_size": 123,
        }
        ps.download_bulk = lambda entry, dest, **kw: dest.write_bytes(bulk.read_bytes())
        ps.DEFAULT_DB = tmp / "elsewhere.sqlite"

        sys.argv = ["price_snapshotter.py", "--db", str(db), "--date", DATE]
        rc = ps.main()
        check("daily run exits 0", rc == 0, f"rc={rc}")

        conn = sqlite3.connect(str(db))
        check("daily run wrote the full snapshot",
              conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0] == 5)
        check("NULL-not-fabricated still holds end-to-end via main()",
              conn.execute("SELECT usd FROM price_history WHERE oracle_id='oid-none'").fetchone()[0] is None)
        conn.close()

        # Idempotency through main(), the way a manual re-run after a miss would go.
        rc2 = ps.main()
        conn = sqlite3.connect(str(db))
        check("same-day re-run via main() exits 0 and does not duplicate",
              rc2 == 0 and conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0] == 5,
              f"rc={rc2}")
        conn.close()
    finally:
        ps.resolve_bulk_entry, ps.download_bulk = real_resolve, real_download
        ps.DEFAULT_DB, sys.argv = original_default, original_argv


# --------------------------------------------------------------------------- #
# Minors — finite guard + single-source UA header
# --------------------------------------------------------------------------- #

def test_minor_finite_guard(tmp: Path) -> None:
    print("\nMINOR — _to_price rejects non-finite floats (inf/nan are not prices)")
    check("_to_price('inf') is None", ps._to_price("inf") is None, f"got {ps._to_price('inf')!r}")
    check("_to_price('-inf') is None", ps._to_price("-inf") is None, f"got {ps._to_price('-inf')!r}")
    check("_to_price('nan') is None", ps._to_price("nan") is None, f"got {ps._to_price('nan')!r}")
    check("finite prices still parse", ps._to_price("0.01") == 0.01)

    # End-to-end: an inf must not reach the DB as a real infinity.
    conn = ps.init_db(tmp / "inf.sqlite")
    rows = ps.rows_from_bulk(
        write_bulk(tmp, "inf.json", [{"oracle_id": "oid-inf", "name": "Inf Card", "set": "aaa",
                                      "prices": {"usd": "inf"}}]), "oracle_cards")
    ps.write_snapshot(conn, DATE, rows, PROV)
    check("'inf' price stores as NULL, not infinity", fetch(conn, "oid-inf")[1] is None)
    conn.close()


def test_minor_ua_single_source(tmp: Path) -> None:
    """SCRYFALL_HEADERS is imported from data_manager. Pin the contract so a rename or
    removal there fails this gate loudly, instead of the daily job silently 400ing."""
    print("\nMINOR — SCRYFALL_HEADERS has a single source of truth")
    import data_manager

    check("imported from data_manager, not re-declared",
          ps.SCRYFALL_HEADERS is data_manager.SCRYFALL_HEADERS)
    check("carries the project UA", ps.SCRYFALL_HEADERS.get("User-Agent", "").startswith("the-oracle-mtg/"),
          f"got {ps.SCRYFALL_HEADERS.get('User-Agent')!r}")


def main() -> int:
    print("\nPRICE SNAPSHOTTER CORRECTNESS GATE — retroactive audit §3 + §6 scoped change")
    print("Offline: synthetic bulk JSON + temp db. The live archive is never touched.")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_c1_null_not_fallback(tmp)
        test_c1_mutation_teeth(tmp)
        test_c2_idempotent(tmp)
        test_c3_skip_no_oracle_id(tmp)
        test_c4_cheapest_printing(tmp)
        test_c6_schema(tmp)
        test_f3_limit_refuses_live_archive(tmp)
        test_f3_limit_allowed_on_throwaway(tmp)
        test_f3_limit_zero_coupling(tmp)
        test_f4_fails_closed(tmp)
        test_lock_resilience(tmp)
        test_daily_happy_path(tmp)
        test_minor_finite_guard(tmp)
        test_minor_ua_single_source(tmp)

    print("\n" + "=" * 70)
    if failures:
        print(f"OVERALL: FAIL — {len(failures)} check(s) failed:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("OVERALL: PASS — C1, C2, C3, C4, C6 hold; F3 guard + minors hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
