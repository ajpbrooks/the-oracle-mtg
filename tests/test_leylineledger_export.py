"""
tests/test_leylineledger_export.py — gate for the export's stall fields (D-2026-09-30-2).

Offline, synthetic archives only; the live archive and the live artifacts/ledger/ files
are never opened for writing.

  L1  ACCEPTANCE (Grok's cases, corrected): replaying the 09-26..28 shape, the exports as of
      10-03 / 10-04 / 10-05 are window_contaminated with effective spans 8 / 9 / 10 days;
      09-29 is NOT contaminated (both endpoints live) though it lists the interior stalls
  L2  a stalled HEAD (as of 09-27) -> head_stalled true, contaminated, rows carry "stall"
  L3  TEETH: a brand-new stall that is in NO list (empty state file, not quarantined) is
      still flagged -- the state-file-only design would label that first morning clean
  L4  if the monitor cannot be imported, the export still writes both files, says
      stall_source="fallback", and still flags the quarantined days
  L5  purely additive: every pre-2026-09-30 key is still present with the same meaning
  L6  a clean archive -> no stall fields fire (the negative for L1/L2)
  Z1  live paths untouched

Usage:  python tests/test_leylineledger_export.py      Exit: 0 PASS, 1 FAIL.
"""
import builtins
import contextlib
import datetime as dt
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import leylineledger_export as lle

failures = []
REPO = Path(__file__).resolve().parent.parent
LIVE = [REPO / "price_history.sqlite", REPO / "artifacts" / "ledger" / lle.PRICE_SNAP_FILENAME,
        REPO / "artifacts" / "ledger" / lle.TAPE_MOVERS_FILENAME, lle.DEFAULT_LIVENESS_STATE]


def fp(paths=LIVE):
    out = {}
    for p in paths:
        try:
            out[str(p)] = (p.stat().st_mtime_ns, p.stat().st_size) if p.exists() else ("absent",)
        except OSError as e:
            out[str(p)] = ("unstattable", e.__class__.__name__)
    return out


BEFORE = fp()


def check(label, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(label)


DDL = """CREATE TABLE price_history (snapshot_date TEXT NOT NULL, oracle_id TEXT NOT NULL,
  name TEXT, usd REAL, usd_foil REAL, usd_etched REAL, set_code TEXT, scryfall_updated_at TEXT,
  PRIMARY KEY (snapshot_date, oracle_id))"""
D = dt.date.fromisoformat


def make_archive(path, first, last, stalled=(), rows=300):
    """Prices move every day for every card; a stalled day repeats the last live day's
    prices (a few cards leak, as the real 155/13/6 did)."""
    conn = sqlite3.connect(path)
    conn.execute(DDL)
    day, live = D(first), None
    while day <= D(last):
        if day.isoformat() not in stalled or live is None:
            live = day
        conn.executemany("INSERT INTO price_history (snapshot_date, oracle_id, name, usd, set_code) "
                         "VALUES (?,?,?,?,?)",
                         [(day.isoformat(), f"oid-{i}", f"Card {i}",
                           round(2.0 + ((i + (day if i < 3 else live).toordinal()) % 9) * 0.35, 2),
                           "tst") for i in range(rows)])
        day += dt.timedelta(days=1)
    conn.commit()
    conn.close()
    return path


def run(db, out, as_of, state=None):
    code = lle.main(["--db", str(db), "--out-dir", str(out), "--as-of", as_of,
                     "--liveness-state", str(state or out / "no_state.json")])
    snap = json.loads((out / lle.PRICE_SNAP_FILENAME).read_text(encoding="utf-8"))
    tape = json.loads((out / lle.TAPE_MOVERS_FILENAME).read_text(encoding="utf-8"))
    return code, snap, tape


SEP = ("2026-09-26", "2026-09-27", "2026-09-28")


def test_l1_acceptance(tmp):
    print("\nL1 - ACCEPTANCE: 10-03/04/05 contaminated with 8/9/10-day spans; 09-29 clean")
    db = make_archive(tmp / "l1.sqlite", "2026-08-20", "2026-10-05", stalled=SEP)
    for as_of, start, eff in (("2026-10-03", "2026-09-26", 8), ("2026-10-04", "2026-09-27", 9),
                              ("2026-10-05", "2026-09-28", 10)):
        code, snap, tape = run(db, tmp / f"l1_{as_of}", as_of)
        check(f"L1 {as_of} written, exit 0", code == 0)
        check(f"L1 {as_of} window_start {start}", tape["window_start"] == start, tape["window_start"])
        check(f"L1 {as_of} window_contaminated", tape["window_contaminated"] is True)
        check(f"L1 {as_of} effective start 09-25, {eff} days",
              tape["window_start_effective"] == "2026-09-25" and tape["window_days_effective"] == eff,
              f"{tape['window_start_effective']} / {tape['window_days_effective']}")
        check(f"L1 {as_of} gap_days still empty (a stall is not a gap)", tape["gap_days"] == [])
        rows = tape["gainers_abs"] + tape["losers_abs"]
        check(f"L1 {as_of} movers rows carry the 'stall' flag",
              bool(rows) and all("stall" in r["flags"] for r in rows), f"{len(rows)} rows")
    code, snap, tape = run(db, tmp / "l1_0929", "2026-09-29")
    check("L1 09-29 NOT contaminated (both endpoints live)", tape["window_contaminated"] is False)
    check("L1 09-29 still lists the interior stalls", tape["window_stall_days"] == list(SEP),
          str(tape["window_stall_days"]))
    check("L1 09-29 effective span is the full 7 days", tape["window_days_effective"] == 7)


def test_l2_stalled_head(tmp):
    print("\nL2 - a stalled head day says so")
    db = make_archive(tmp / "l2.sqlite", "2026-08-20", "2026-09-27", stalled=SEP[:2])
    _, snap, tape = run(db, tmp / "l2", "2026-09-27")
    check("L2 head_stalled", snap["head_stalled"] is True)
    check("L2 contaminated, effective end 09-25",
          tape["window_contaminated"] and tape["window_end_effective"] == "2026-09-25")


def test_l3_new_stall_caught_without_any_list(tmp):
    print("\nL3 - TEETH: a first-morning stall that no list knows about is still flagged")
    db = make_archive(tmp / "l3.sqlite", "2026-08-20", "2026-10-12", stalled=("2026-10-12",))
    state = tmp / "l3_state.json"
    state.write_text(json.dumps({"known_stalls": []}), encoding="utf-8")
    _, snap, tape = run(db, tmp / "l3", "2026-10-12", state)
    check("L3 computed, not fallback", snap["stall_source"] == "computed", snap["stall_source"])
    check("L3 10-12 head_stalled though NO list contains it", snap["head_stalled"] is True,
          str(snap["stall_days"]))
    check("L3 not in the quarantine or the state file (the teeth)",
          "2026-10-12" not in lle.QUARANTINED_STALL_DAYS)


@contextlib.contextmanager
def monitor_unimportable():
    real = builtins.__import__
    saved = sys.modules.pop("snapshotter_liveness_monitor", None)

    def fake(name, *a, **k):
        if name == "snapshotter_liveness_monitor":
            raise ImportError("simulated")
        return real(name, *a, **k)

    builtins.__import__ = fake
    try:
        yield
    finally:
        builtins.__import__ = real
        if saved is not None:
            sys.modules["snapshotter_liveness_monitor"] = saved


def test_l4_fallback(tmp):
    print("\nL4 - monitor unavailable: files still written, fallback declared, quarantine kept")
    db = make_archive(tmp / "l4.sqlite", "2026-08-20", "2026-10-04", stalled=SEP)
    with monitor_unimportable():
        code, snap, tape = run(db, tmp / "l4", "2026-10-04")
    check("L4 exit 0 and both files written", code == 0)
    check("L4 stall_source says fallback", snap["stall_source"] == "fallback", snap["stall_source"])
    check("L4 quarantined days still flag 10-04 as contaminated", tape["window_contaminated"] is True)


OLD_SNAP = {"snapshot_date", "generated_at", "row_count", "source", "gap_days"}
OLD_TAPE = {"as_of", "generated_at", "window_days", "window_start", "window_end", "source",
            "price_basis", "gap_days", "floors", "gainers_rel", "losers_rel", "gainers_abs",
            "losers_abs"}


def test_l5_additive(tmp):
    print("\nL5 - additive only: every old key still present")
    db = make_archive(tmp / "l5.sqlite", "2026-08-20", "2026-09-30", stalled=SEP)
    _, snap, tape = run(db, tmp / "l5", "2026-09-30")
    check("L5 price_snap keeps every old key", OLD_SNAP <= set(snap), str(OLD_SNAP - set(snap)))
    check("L5 tape keeps every old key", OLD_TAPE <= set(tape), str(OLD_TAPE - set(tape)))
    check("L5 window_days still means the LABELED window", tape["window_days"] == 7)


def test_l6_clean(tmp):
    print("\nL6 - a clean archive fires nothing (the negative)")
    db = make_archive(tmp / "l6.sqlite", "2026-08-20", "2026-09-30")
    # Deliberately NOT in the quarantine window, so the ratified list cannot fire either.
    _, snap, tape = run(db, tmp / "l6", "2026-09-24")
    check("L6 no stall days", snap["stall_days"] == [] and tape["window_stall_days"] == [])
    check("L6 not contaminated, not head_stalled",
          not tape["window_contaminated"] and not snap["head_stalled"])
    rows = tape["gainers_abs"] + tape["losers_abs"]
    check("L6 no row carries 'stall'", rows and not any("stall" in r["flags"] for r in rows))


def main():
    print("LEYLINELEDGER EXPORT — STALL FIELDS GATE (D-2026-09-30-2)")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_l1_acceptance(tmp)
        test_l2_stalled_head(tmp)
        test_l3_new_stall_caught_without_any_list(tmp)
        test_l4_fallback(tmp)
        test_l5_additive(tmp)
        test_l6_clean(tmp)
    print("\nZ1 - live paths untouched")
    after = fp()
    for p, b in BEFORE.items():
        check(f"unchanged: {p}", after.get(p) == b, f"{b} -> {after.get(p)}")
    print("\n" + "=" * 78)
    if failures:
        print(f"OVERALL: FAIL — {len(failures)}:")
        for f in failures:
            print("  - " + f)
        return 1
    print("OVERALL: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
