"""
tests/test_price_snapshotter.py — correctness gate for price_snapshotter.py
                                  (retroactive audit, Code kickoff 2026-07-16 §3).

The price archive is PRECIOUS and NON-REGENERABLE: a wrong value written today is a
wrong value forever, and it is silent — nothing downstream can tell a real $0.50 from
a fabricated one. So each claim in the kickoff's §2 table gets a test with teeth here.

Claims covered:
  C1  missing / None / unparseable price -> SQL NULL, NEVER the pipeline's 0.5 fallback
      (+ a MUTATION check: proves the C1 test actually fails if 0.5 creeps back in)
  C2  idempotent writes — same date twice refreshes, never duplicates
  C3  cards without oracle_id are skipped
  C4  default_cards aggregates to cheapest non-foil usd; a None never displaces a number
  C6  schema + index + provenance present

Everything runs offline against a small synthetic bulk JSON and a TEMP db — the live
`price_history.sqlite` is never opened, let alone written.

Usage:
    python tests/test_price_snapshotter.py
Exit code: 0 = PASS (all claims hold), 1 = FAIL.
"""

import json
import sqlite3
import sys
import tempfile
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


def main() -> int:
    print("\nPRICE SNAPSHOTTER CORRECTNESS GATE — retroactive audit §3")
    print("Offline: synthetic bulk JSON + temp db. The live archive is never touched.")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_c1_null_not_fallback(tmp)
        test_c1_mutation_teeth(tmp)
        test_c2_idempotent(tmp)
        test_c3_skip_no_oracle_id(tmp)
        test_c4_cheapest_printing(tmp)
        test_c6_schema(tmp)

    print("\n" + "=" * 70)
    if failures:
        print(f"OVERALL: FAIL — {len(failures)} check(s) failed:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("OVERALL: PASS — C1, C2, C3, C4, C6 all hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
