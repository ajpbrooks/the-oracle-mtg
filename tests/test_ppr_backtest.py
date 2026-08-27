#!/usr/bin/env python3
"""
tests/test_ppr_backtest.py -- §7 acceptance gate for ppr_backtest.py
(brief: ppr_price_instrumentation_code_kickoff_2026-07-19.md §7;
 contract: ppr_backtest_s3_findings.md §3.2, Anthony-ratified 2026-07-19).

CORRECTNESS IS PROVEN ON SYNTHETIC TEMP-SQLITE FIXTURES WITH HAND-COMPUTED
ANSWERS. Per §7 this suite must NOT validate metrics against the live 4-day
archive -- it has no signal, so a test written against it would assert noise.
Test T13 enforces that rule structurally: it fails if this file names the live
archive. Every series below is hand-authored and every expected value is
arithmetic done by hand in the comment above the assertion.

What it checks (all HARD -- any failure sets the exit code):
  T1  §3.2 window-delta: happy path, exact abs/pct, gap disclosure
  T2  §3.2 NULL day is a GAP, not a zero -- and 0.5 is a REAL price (LANDMINE)
  T3  §3.2 missing day resolves backward within tolerance
  T4  §3.2 gap beyond tolerance -> measurable=False, reason=no_t0/no_t1
  T5  §3.2 backward-only: a future price is NEVER used to resolve t0
  T6  §3.2 degenerate window + non-positive t0 guards
  T7  §4C hit classification exactly at both boundaries, joint AND semantics
  T8  precision@K, median uplift, and the empty-vs-zero distinction
  T9  Spearman on known-monotone, known-flat, and known-inverse series
  T10 §4E bootstrap reproducibility under a fixed seed + null hit rate
  T11 §4D watchlist scorer end-to-end on a hand-computed fixture
  T12 §4E power table: joint REL^ABS per cell + structural-eligibility math
  T13 read-only guard, live-archive abstention, and determinism of outputs
  T14 §4F reprint sanity check incl. the inverted-signal flag
  T15 §5 pool builder rejects representative-printing dates (the §3.5 bias)
  T16 §4D/§4E composition -- observed-vs-null percentile + baseline deltas
  T17 §4E required_uplift_margin depends on K alone, not on (REL, ABS)
  T18 WIRING -- renderers, loaders, CLI mode=edge (the part that had none)
  T19 ppr_power_table_run.py -- pool threading with NON-default values
  T20 node manifest -- decoupling (AST), toggle, fail-loud, committed
  T21 §1a p0-floor grid: hand-computed math, THE INVERSION, wiring, note
  T22 §1b archive span measured from the DB; caveat DERIVED, not literal
  T23 §1b interpretation DERIVED + CONDITIONAL (the 3-day text in a 21-day run)

COMPANION GATE: tests/test_ppr_manifest_parity.py holds the LIVE-DATA manifest
parity checks (manifest set == live .pkl set; pool 15,793 on / 23,453 off).
They live there, not here, because this suite must never touch the live archive
(T13 verifies that at runtime) -- but they are part of the same DoD, so RUN BOTH:
    python tests/test_ppr_backtest.py && python tests/test_ppr_manifest_parity.py
T20 asserts that companion file exists, so it cannot be quietly deleted.

ONE ordering guarantee -- movers_report's oracle_id tiebreak -- is genuinely
unfalsifiable: the function iterates `sorted(set(oracle_ids))` internally and
Python's sort is stable, so no caller input can reach the tiebreak. It is
labelled as such at the point of assertion (T13), and what IS asserted is the
premise the redundancy rests on. The pool sort is NOT in that category: it is
unfalsifiable only through the PRODUCTION schema (whose composite PK already
yields oracle_id order), and T15 pins it directly on a non-PK fixture.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ppr_backtest as pb  # noqa: E402

FAILURES: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" -- {detail}" if detail else ""))
    if not ok:
        FAILURES.append(label)


def make_db(path: Path, rows) -> None:
    """rows: iterable of (snapshot_date, oracle_id, name, usd)."""
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE price_history (
        snapshot_date TEXT NOT NULL, oracle_id TEXT NOT NULL, name TEXT,
        usd REAL, usd_foil REAL, usd_etched REAL, set_code TEXT,
        scryfall_updated_at TEXT, PRIMARY KEY (snapshot_date, oracle_id))""")
    con.execute("CREATE INDEX idx_price_history_oracle "
                "ON price_history(oracle_id, snapshot_date)")
    con.executemany(
        "INSERT INTO price_history (snapshot_date, oracle_id, name, usd) "
        "VALUES (?,?,?,?)", list(rows))
    con.commit()
    con.close()


# --------------------------------------------------------------------------
# T1 -- window-delta happy path
# --------------------------------------------------------------------------
def t1_window_delta(tmp: Path) -> None:
    print("\nT1 -- §3.2 window-delta happy path")
    db = tmp / "t1.sqlite"
    # HAND-COMPUTED: 2.00 -> 3.50 over 3 days. abs = +1.50; pct = 1.50/2.00 = +0.75
    make_db(db, [("2026-01-01", "A", "Alpha", 2.00),
                 ("2026-01-02", "A", "Alpha", 2.50),
                 ("2026-01-03", "A", "Alpha", 3.00),
                 ("2026-01-04", "A", "Alpha", 3.50)])
    conn = pb.connect_readonly(db)
    d = pb.delta(conn, "A", "2026-01-01", window_days=3, tolerance_days=3)
    check("T1 measurable", d["measurable"] is True, str(d["reason"]))
    check("T1 t0_price == 2.00", d["t0_price"] == 2.00, str(d["t0_price"]))
    check("T1 t1_price == 3.50", d["t1_price"] == 3.50, str(d["t1_price"]))
    check("T1 abs == +1.50", abs(d["abs_change"] - 1.50) < 1e-9, str(d["abs_change"]))
    check("T1 pct == +0.75", abs(d["pct_change"] - 0.75) < 1e-9, str(d["pct_change"]))
    # Gap disclosure (§3.2 clause 6): exact hits mean zero staleness.
    check("T1 gaps both 0 (exact hits)",
          d["t0_gap_days"] == 0 and d["t1_gap_days"] == 0,
          f"{d['t0_gap_days']}/{d['t1_gap_days']}")
    check("T1 resolved dates disclosed",
          d["t0_resolved"] == "2026-01-01" and d["t1_resolved"] == "2026-01-04")
    conn.close()


# --------------------------------------------------------------------------
# T2 -- NULL is a gap, not a zero; and 0.5 is a REAL price (LANDMINE)
# --------------------------------------------------------------------------
def t2_null_and_landmine(tmp: Path) -> None:
    print("\nT2 -- §3.2 NULL is a gap + LANDMINE: 0.5 is a real price")
    db = tmp / "t2.sqlite"
    make_db(db, [
        # NULLCARD: priced 1.00, then NULL on the target day, priced again later.
        ("2026-01-01", "N", "NullCard", 1.00),
        ("2026-01-02", "N", "NullCard", None),
        ("2026-01-03", "N", "NullCard", 4.00),
        # HALF: sits at exactly 0.50 then doubles. 0.50 -> 1.00 is +0.50 / +100%.
        ("2026-01-01", "H", "HalfCard", 0.50),
        ("2026-01-03", "H", "HalfCard", 1.00),
    ])
    conn = pb.connect_readonly(db)

    # The NULL day must NOT be read as 0.00. If it were, pct would be -100%.
    r = pb.price_at(conn, "N", "2026-01-02", tolerance_days=0)
    check("T2 NULL day does not resolve at tolerance 0", r["resolved"] is False, str(r))
    r2 = pb.price_at(conn, "N", "2026-01-02", tolerance_days=1)
    # Backward snap skips the NULL row and lands on 01-01 -> 1.00, gap 1.
    check("T2 NULL skipped, backward snap finds 1.00",
          r2["resolved"] and r2["price"] == 1.00 and r2["gap_days"] == 1, str(r2))
    d = pb.delta(conn, "N", "2026-01-02", window_days=1, tolerance_days=1)
    check("T2 NULL never becomes 0.0 (pct is not -100%)",
          d["measurable"] and abs(d["pct_change"] - 3.0) < 1e-9,
          f"pct={d['pct_change']}")

    # LANDMINE: 0.5 must behave as an ordinary price. HAND: (1.00-0.50)/0.50 = +1.00
    dh = pb.delta(conn, "H", "2026-01-01", window_days=2, tolerance_days=0)
    check("T2 LANDMINE 0.5 measurable as a real price", dh["measurable"] is True)
    check("T2 LANDMINE t0 == 0.50 exactly", dh["t0_price"] == 0.50, str(dh["t0_price"]))
    check("T2 LANDMINE pct == +100%", abs(dh["pct_change"] - 1.0) < 1e-9,
          str(dh["pct_change"]))
    # And 0.5 must not be special-cased anywhere in the module source.
    src = Path(pb.__file__).read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines()
                     if not l.strip().startswith("#"))
    bad = [tok for tok in ("== 0.5", "== 0.50", "!= 0.5", "is 0.5") if tok in code]
    check("T2 LANDMINE no 0.5 special-case in code", not bad, str(bad))
    # N11 (validator follow-up): price_series' docstring promises "NULLs preserved
    # as None -- callers must not read them as zero", and nothing tested it.
    # Unused by the ppr path today, but an untested docstring claim is how the
    # NULL-as-zero error gets reintroduced by a future caller.
    ser = pb.price_series(conn, "N")
    check("T2 price_series preserves NULL as None (never 0.0)",
          ser == [("2026-01-01", 1.00), ("2026-01-02", None), ("2026-01-03", 4.00)],
          str(ser))
    conn.close()


# --------------------------------------------------------------------------
# T3 -- missing day resolves backward within tolerance
# --------------------------------------------------------------------------
def t3_missing_day(tmp: Path) -> None:
    print("\nT3 -- §3.2 missing snapshot day, within tolerance")
    db = tmp / "t3.sqlite"
    # 01-03 and 01-04 are MISSING entirely (snapshotter outage).
    make_db(db, [("2026-01-01", "A", "A", 2.00),
                 ("2026-01-02", "A", "A", 2.20),
                 ("2026-01-05", "A", "A", 4.40)])
    conn = pb.connect_readonly(db)
    # Ask for t1 = 01-04, which does not exist; tolerance 3 snaps back to 01-02.
    # HAND: t0 01-01 = 2.00, t1 resolves 01-02 = 2.20 -> abs +0.20, pct +0.10
    d = pb.delta(conn, "A", "2026-01-01", window_days=3, tolerance_days=3)
    check("T3 measurable via backward snap", d["measurable"] is True, str(d["reason"]))
    check("T3 t1 resolved to 2026-01-02", d["t1_resolved"] == "2026-01-02",
          str(d["t1_resolved"]))
    check("T3 t1 gap disclosed as 2 days", d["t1_gap_days"] == 2, str(d["t1_gap_days"]))
    check("T3 pct == +0.10", abs(d["pct_change"] - 0.10) < 1e-9, str(d["pct_change"]))
    conn.close()


# --------------------------------------------------------------------------
# T4 -- gap beyond tolerance -> dropped, not mis-measured
# --------------------------------------------------------------------------
def t4_beyond_tolerance(tmp: Path) -> None:
    print("\nT4 -- §3.2 gap beyond tolerance -> measurable=False")
    db = tmp / "t4.sqlite"
    make_db(db, [("2026-01-01", "A", "A", 2.00),
                 ("2026-01-20", "A", "A", 9.00)])
    conn = pb.connect_readonly(db)
    # t1 = 01-11; nearest prior priced day is 01-01, a 10-day gap > tolerance 3.
    d = pb.delta(conn, "A", "2026-01-01", window_days=10, tolerance_days=3)
    check("T4 dropped, not measured", d["measurable"] is False)
    check("T4 reason == no_t1", d["reason"] == pb.REASON_NO_T1, str(d["reason"]))
    # The critical property: NO NUMBER is emitted for a dropped card.
    check("T4 emits no pct/abs number",
          d["pct_change"] is None and d["abs_change"] is None)
    # t0 unresolvable -> no_t0
    d0 = pb.delta(conn, "A", "2025-12-01", window_days=3, tolerance_days=3)
    check("T4 reason == no_t0 when t0 unresolvable",
          d0["measurable"] is False and d0["reason"] == pb.REASON_NO_T0, str(d0["reason"]))
    # Census must COUNT drops rather than shrink the denominator silently.
    rep = pb.movers_report(conn, ["A"], "2026-01-01", window_days=10, tolerance_days=3)
    check("T4 drop appears in census",
          rep["n_measurable"] == 0 and rep["n_dropped"] == 1
          and rep["drop_census"] == {pb.REASON_NO_T1: 1}, str(rep["drop_census"]))
    # F19 GAP: a single-drop fixture cannot distinguish a real count from a
    # census hard-coded to 1. movers_report has its OWN census loop (separate
    # from score_watchlist's and score_pool's), so it needs its own multiplicity
    # check. HAND: 3 ghosts, none present at any date -> {no_t0: 3}.
    rep2 = pb.movers_report(conn, ["G1", "G2", "G3"], "2026-01-01",
                            window_days=3, tolerance_days=3)
    check("T4 movers census counts multiplicity (3 drops, not 1)",
          rep2["n_dropped"] == 3 and rep2["drop_census"] == {pb.REASON_NO_T0: 3},
          str(rep2["drop_census"]))
    # And mixed reasons must be counted per-reason, not collapsed.
    rep3 = pb.movers_report(conn, ["G1", "G2", "A"], "2026-01-01",
                            window_days=10, tolerance_days=3)
    # V14 GAP: price_at guards negative tolerance, but only the window_days<=0
    # guard was tested (T6) -- an asymmetry that let the mutant silently return
    # unresolved instead of raising.
    check("T4 negative tolerance raises (not silently unresolved)",
          _raises(pb.price_at, conn, "A", "2026-01-01", -1))
    check("T4 movers census separates reasons",
          rep3["drop_census"] == {pb.REASON_NO_T0: 2, pb.REASON_NO_T1: 1},
          str(rep3["drop_census"]))
    conn.close()


# --------------------------------------------------------------------------
# T5 -- backward-only: never resolve forward
# --------------------------------------------------------------------------
def t5_backward_only(tmp: Path) -> None:
    print("\nT5 -- §3.2 backward-only snap (no lookahead leakage)")
    db = tmp / "t5.sqlite"
    # Nothing on or before 01-05; a price exists on 01-06. Forward-snapping would
    # resolve it -- and would leak post-drop information into the pre-drop baseline.
    make_db(db, [("2026-01-06", "A", "A", 5.00),
                 ("2026-01-09", "A", "A", 9.00)])
    conn = pb.connect_readonly(db)
    r = pb.price_at(conn, "A", "2026-01-05", tolerance_days=3)
    check("T5 future price NOT used for t0", r["resolved"] is False, str(r))
    d = pb.delta(conn, "A", "2026-01-05", window_days=4, tolerance_days=3)
    check("T5 delta drops rather than leaking forward",
          d["measurable"] is False and d["reason"] == pb.REASON_NO_T0, str(d["reason"]))
    # Sanity: asking on/after the row date resolves normally (gap 0).
    r2 = pb.price_at(conn, "A", "2026-01-06", tolerance_days=3)
    check("T5 same-day resolves with gap 0",
          r2["resolved"] and r2["gap_days"] == 0 and r2["price"] == 5.00, str(r2))
    conn.close()


# --------------------------------------------------------------------------
# T6 -- degenerate window + non-positive t0
# --------------------------------------------------------------------------
def t6_guards(tmp: Path) -> None:
    print("\nT6 -- §3.2 degenerate-window + non-positive-t0 guards")
    db = tmp / "t6.sqlite"
    make_db(db, [("2026-01-01", "A", "A", 2.00),     # then a long silence
                 ("2026-01-01", "Z", "Zero", 0.00),
                 ("2026-01-03", "Z", "Zero", 1.00)])
    conn = pb.connect_readonly(db)
    # t0=01-02 snaps back to 01-01; t1=01-03 also snaps back to 01-01. Same row ->
    # a guaranteed 0.00% "move" that was never measured. Must be refused.
    d = pb.delta(conn, "A", "2026-01-02", window_days=1, tolerance_days=3)
    check("T6 degenerate window refused",
          d["measurable"] is False and d["reason"] == pb.REASON_DEGENERATE,
          str(d["reason"]))
    check("T6 degenerate emits no 0.0 pct", d["pct_change"] is None)
    # t0 == 0.00 -> pct undefined; must not divide.
    dz = pb.delta(conn, "Z", "2026-01-01", window_days=2, tolerance_days=0)
    check("T6 non-positive t0 refused",
          dz["measurable"] is False and dz["reason"] == pb.REASON_NONPOSITIVE_T0,
          str(dz["reason"]))
    conn.close()


# --------------------------------------------------------------------------
# T7 -- hit classification at the boundaries, joint AND
# --------------------------------------------------------------------------
def t7_hit_boundaries() -> None:
    print("\nT7 -- §4C hit classification at boundaries (joint REL AND ABS)")
    REL, ABS = 0.50, 1.00
    # Exactly on both thresholds -> HIT (inclusive >=).
    check("T7 exactly at both thresholds hits", pb.is_hit(0.50, 1.00, REL, ABS) is True)
    # A hair under either arm -> MISS.
    check("T7 pct just under misses", pb.is_hit(0.4999, 5.00, REL, ABS) is False)
    check("T7 abs just under misses", pb.is_hit(5.00, 0.9999, REL, ABS) is False)
    # THE §3.6 CASE: a $0.20 card tripling. pct = +200% (clears REL) but abs =
    # +$0.40 (fails the $1.00 floor). This is why the two arms are NOT
    # independent axes -- the ABS floor does the work on a sub-$3 universe.
    check("T7 §3.6 case: +200% but only +$0.40 -> MISS",
          pb.is_hit(2.00, 0.40, REL, ABS) is False)
    # Same card under a $0.25 floor -> HIT. Same move, different grid cell.
    check("T7 same move hits at ABS $0.25", pb.is_hit(2.00, 0.40, REL, 0.25) is True)
    # A big dollar move that is a small percentage -> MISS on REL.
    check("T7 +$5 but only +10% -> MISS", pb.is_hit(0.10, 5.00, REL, ABS) is False)
    # Unmeasurable is never a hit.
    check("T7 None is never a hit",
          pb.is_hit(None, None, REL, ABS) is False
          and pb.is_hit(2.0, None, REL, ABS) is False)
    # Negative moves never hit.
    check("T7 a fall never hits", pb.is_hit(-0.90, -3.00, REL, ABS) is False)


# --------------------------------------------------------------------------
# T8 -- precision@K, median uplift, empty-vs-zero
# --------------------------------------------------------------------------
def t8_aggregates() -> None:
    print("\nT8 -- precision@K and median uplift (incl. empty != zero)")
    hits = [True, True, False, True, False, False, True]   # 4 hits of 7
    # HAND: top-3 = T,T,F -> 2/3; top-5 = T,T,F,T,F -> 3/5; k>len -> 4/7
    check("T8 precision@3 == 2/3", abs(pb.precision_at_k(hits, 3) - 2 / 3) < 1e-12)
    check("T8 precision@5 == 3/5", abs(pb.precision_at_k(hits, 5) - 0.6) < 1e-12)
    check("T8 k>n uses full list (4/7)",
          abs(pb.precision_at_k(hits, 99) - 4 / 7) < 1e-12)
    # Empty must be None, NOT 0.0 -- "no data" and "measured zero" are different
    # claims, and conflating them is how a null result reads as a real one.
    check("T8 empty precision is None (not 0.0)", pb.precision_at_k([], 5) is None)
    check("T8 empty median is None (not 0.0)", pb.median_uplift([]) is None)
    # HAND: median of [0.1,0.2,0.3,0.4,0.5] = 0.3 ; even-length averages middles
    check("T8 median odd == 0.3",
          abs(pb.median_uplift([0.1, 0.2, 0.3, 0.4, 0.5]) - 0.3) < 1e-12)
    check("T8 median even == 0.25",
          abs(pb.median_uplift([0.1, 0.2, 0.3, 0.4]) - 0.25) < 1e-12)


# --------------------------------------------------------------------------
# T9 -- Spearman: monotone, flat, inverse
# --------------------------------------------------------------------------
def t9_spearman() -> None:
    print("\nT9 -- Spearman on known-monotone / known-flat / known-inverse")
    # Perfectly monotone (non-linear on purpose: Spearman is rank-based) -> +1
    xs = [1, 2, 3, 4, 5]
    check("T9 monotone == +1.0",
          abs(pb.spearman(xs, [1, 4, 9, 16, 25]) - 1.0) < 1e-12)
    # Perfect inverse -> -1
    check("T9 inverse == -1.0",
          abs(pb.spearman(xs, [5, 4, 3, 2, 1]) + 1.0) < 1e-12)
    # Flat y: zero rank variance -> UNDEFINED (None), not 0.0. Reporting 0.0
    # would assert "we measured no relationship" when nothing was measurable.
    check("T9 flat series is None (not 0.0)",
          pb.spearman(xs, [7, 7, 7, 7, 7]) is None)
    check("T9 flat x is None", pb.spearman([3, 3, 3], [1, 2, 3]) is None)
    # Fewer than 2 points -> None
    check("T9 n<2 is None", pb.spearman([1], [1]) is None)
    # Tie-corrected: known textbook value. xs=[1,2,3,4], ys=[1,2,2,3]
    # ranks x = 1,2,3,4 ; ranks y = 1,2.5,2.5,4 -> rho = 0.9486832980505138
    got = pb.spearman([1, 2, 3, 4], [1, 2, 2, 3])
    check("T9 tie-corrected == 0.94868329805",
          abs(got - 0.9486832980505138) < 1e-12, str(got))
    check("T9 length mismatch raises", _raises(pb.spearman, [1, 2], [1]))


def _raises(fn, *a, **k) -> bool:
    try:
        fn(*a, **k)
        return False
    except Exception:
        return True


# --------------------------------------------------------------------------
# T10 -- bootstrap reproducibility + null hit rate
# --------------------------------------------------------------------------
def t10_bootstrap() -> None:
    print("\nT10 -- §4E bootstrap: seeded reproducibility + null hit rate")
    pcts = [i / 100.0 for i in range(100)]
    hits = [i >= 90 for i in range(100)]      # exactly 10 of 100 are hits
    a = pb.bootstrap_null(pcts, hits, k=10, r=200, seed=42)
    b = pb.bootstrap_null(pcts, hits, k=10, r=200, seed=42)
    c = pb.bootstrap_null(pcts, hits, k=10, r=200, seed=43)
    check("T10 same seed -> identical distributions",
          a["_precisions"] == b["_precisions"] and a["_uplifts"] == b["_uplifts"])
    check("T10 same seed -> byte-identical JSON",
          json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True))
    check("T10 different seed -> different draw",
          a["_precisions"] != c["_precisions"])
    # HAND: 10 hits / 100 pool = 0.10 exactly.
    check("T10 null hit rate == 0.10", abs(a["null_hit_rate"] - 0.10) < 1e-12,
          str(a["null_hit_rate"]))
    # Sampling is WITHOUT replacement within a draw: a size-100 draw from a
    # 100-card pool must reproduce the pool exactly, so precision == hit rate.
    full = pb.bootstrap_null(pcts, hits, k=100, r=5, seed=1)
    check("T10 k==n draw reproduces the pool exactly",
          all(p == 0.10 for p in full["_precisions"]), str(set(full["_precisions"])))
    check("T10 k>n raises", _raises(pb.bootstrap_null, pcts, hits, 101, 5, 1))
    check("T10 empty pool raises", _raises(pb.bootstrap_null, [], [], 1, 5, 1))
    # Percentile helpers: nearest-rank on a known ramp.
    xs = sorted(pcts)
    check("T10 p50 of 0..0.99 == 0.50", abs(pb._pctl(xs, 50) - 0.50) < 1e-12,
          str(pb._pctl(xs, 50)))
    # V2/V12/V17-V20 GAP (validator 3rd pass): _dist's percentile SURFACE was
    # entirely unasserted -- only p50 was pinned via _pctl. p90/p95/p99/mean/max
    # are each separately reachable and separately wrong-able, and p95 is the one
    # with consequences (it IS the edge bar). HAND, on the ramp 0.00..0.99 with
    # nearest-rank over 100 points (index = round(p/100 * 99)):
    #   p50 -> idx 50 -> 0.50 ; p90 -> idx 89 -> 0.89 ; p95 -> idx 94 -> 0.94
    #   p99 -> idx 98 -> 0.98 ; max -> 0.99 ; mean -> 0.495
    # Note p90 is 0.89 NOT 0.90 -- an off-by-one in the rank span is visible here.
    dist = pb._dist(xs)
    for lbl, got, want in (("mean", dist["mean"], 0.495), ("p50", dist["p50"], 0.50),
                           ("p90", dist["p90"], 0.89), ("p95", dist["p95"], 0.94),
                           ("p99", dist["p99"], 0.98), ("max", dist["max"], 0.99)):
        check(f"T10 _dist {lbl} == {want}", abs(got - want) < 1e-12, str(got))
    # All six must be DISTINCT on this fixture, or a swap between them would hide.
    check("T10 _dist fields are mutually distinct (no swap can hide)",
          len({round(v, 6) for v in dist.values()}) == 6, str(dist))
    check("T10 percentile_of(0.49) == 50%",
          abs(pb.percentile_of(xs, 0.49) - 50.0) < 1e-9,
          str(pb.percentile_of(xs, 0.49)))


# --------------------------------------------------------------------------
# T11 -- watchlist scorer end-to-end
# --------------------------------------------------------------------------
def t11_watchlist(tmp: Path) -> None:
    print("\nT11 -- §4D watchlist scorer end-to-end (hand-computed)")
    db = tmp / "t11.sqlite"
    # Four cards over 01-01 -> 01-04. HAND-COMPUTED:
    #  W1 2.00 -> 4.00 : abs +2.00, pct +1.00  -> HIT (>=50% and >=$1)
    #  W2 3.00 -> 5.00 : abs +2.00, pct +0.6667-> HIT
    #  W3 0.20 -> 0.60 : abs +0.40, pct +2.00  -> MISS (ABS floor) [§3.6 case]
    #  W4 1.00 -> 1.00 : abs  0.00, pct  0.00  -> MISS
    make_db(db, [("2026-01-01", "W1", "W1", 2.00), ("2026-01-04", "W1", "W1", 4.00),
                 ("2026-01-01", "W2", "W2", 3.00), ("2026-01-04", "W2", "W2", 5.00),
                 ("2026-01-01", "W3", "W3", 0.20), ("2026-01-04", "W3", "W3", 0.60),
                 ("2026-01-01", "W4", "W4", 1.00), ("2026-01-04", "W4", "W4", 1.00)])
    wl_path = tmp / "wl.json"
    wl_path.write_text(json.dumps({"watchlist": [
        {"oracle_id": "W1", "name": "W1", "revival_strength": 40.0},
        {"oracle_id": "W2", "name": "W2", "revival_strength": 30.0},
        {"oracle_id": "W3", "name": "W3", "revival_strength": 20.0},
        {"oracle_id": "W4", "name": "W4", "revival_strength": 10.0}]}), encoding="utf-8")
    wl = pb.load_watchlist(wl_path)
    check("T11 loader accepts revival_strength", len(wl) == 4
          and wl[0]["signal_strength"] == 40.0)

    conn = pb.connect_readonly(db)
    res = pb.score_watchlist(conn, wl, "2026-01-01", window_days=3, k=4,
                             rel_threshold=0.50, abs_floor=1.00, tolerance_days=0)
    check("T11 all 4 measurable", res["n_measurable"] == 4 and res["n_dropped"] == 0)
    check("T11 hits are exactly W1,W2",
          [c["hit"] for c in res["cards"]] == [True, True, False, False],
          str([c["hit"] for c in res["cards"]]))
    # HAND: precision@4 = 2/4 = 0.50
    check("T11 precision@4 == 0.50", abs(res["precision_at_k"] - 0.50) < 1e-12,
          str(res["precision_at_k"]))
    # HAND: pcts = [1.0, 0.666..., 2.0, 0.0]; sorted [0, 0.6667, 1.0, 2.0]
    #       median = (0.666666... + 1.0)/2 = 0.8333333333333333
    check("T11 median uplift == 0.8333333",
          abs(res["median_uplift"] - 0.8333333333333333) < 1e-9,
          str(res["median_uplift"]))
    # HAND: signal ranks 4,3,2,1 vs move ranks 3,2,4,1 -> rho = 0.4
    check("T11 spearman == 0.4",
          abs(res["spearman_signal_vs_move"] - 0.4) < 1e-12,
          str(res["spearman_signal_vs_move"]))
    # Order preservation: a pre-registered ranking must not be re-sorted.
    check("T11 watchlist order preserved",
          [c["oracle_id"] for c in res["cards"]] == ["W1", "W2", "W3", "W4"])
    # M25 GAP (found by oracle-validator): the fixture above is already strictly
    # descending in signal (40/30/20/10), so re-sorting by -signal_strength is a
    # NO-OP on it and the mutation survived -- in the FLATTERING direction, which
    # is exactly the one score_watchlist's docstring warns about. A pre-registered
    # ranking that gets re-sorted silently redefines precision@K. Pin it with a
    # watchlist whose given order is deliberately NOT signal-sorted.
    wl_unsorted = [
        {"oracle_id": "W3", "name": "W3", "signal_strength": 20.0},   # weakest-but-first
        {"oracle_id": "W1", "name": "W1", "signal_strength": 40.0},
        {"oracle_id": "W4", "name": "W4", "signal_strength": 10.0},
        {"oracle_id": "W2", "name": "W2", "signal_strength": 30.0},
    ]
    res_u = pb.score_watchlist(conn, wl_unsorted, "2026-01-01", window_days=3, k=4,
                               rel_threshold=0.50, abs_floor=1.00, tolerance_days=0)
    check("T11 given order preserved even when NOT signal-sorted (kills M25)",
          [c["oracle_id"] for c in res_u["cards"]] == ["W3", "W1", "W4", "W2"],
          str([c["oracle_id"] for c in res_u["cards"]]))
    # HAND: the given order is W3(miss), W1(hit), W4(miss), W2(hit).
    # precision@2 over the GIVEN order = 1/2 = 0.50. If the scorer re-sorted by
    # signal it would be W1,W2 -> 2/2 = 1.00 -- the flattering answer.
    res_u2 = pb.score_watchlist(conn, wl_unsorted, "2026-01-01", window_days=3, k=2,
                                rel_threshold=0.50, abs_floor=1.00, tolerance_days=0)
    check("T11 precision@2 == 0.50 on given order (1.00 would mean re-sorted)",
          abs(res_u2["precision_at_k"] - 0.50) < 1e-12, str(res_u2["precision_at_k"]))

    # M32 GAP: T11's fixture has zero drops, so hit_rate's denominator
    # (len(scored)) is indistinguishable from len(watchlist). Add an unmeasurable
    # card so the two diverge -- the drop census exists precisely to stop
    # denominators shrinking silently, so this must be pinned.
    wl_drop = list(wl) + [{"oracle_id": "GHOST", "name": "Ghost",
                           "signal_strength": 5.0},
                          {"oracle_id": "GHOST2", "name": "Ghost2",
                           "signal_strength": 4.0}]
    res_d = pb.score_watchlist(conn, wl_drop, "2026-01-01", window_days=3, k=6,
                               rel_threshold=0.50, abs_floor=1.00, tolerance_days=0)
    # TWO ghosts, not one: a single drop cannot distinguish a real count from a
    # census hard-coded to 1 (score_watchlist has its own census loop).
    check("T11 unmeasurable cards dropped and censused with multiplicity",
          res_d["n_watchlist"] == 6 and res_d["n_measurable"] == 4
          and res_d["n_dropped"] == 2
          and res_d["drop_census"] == {pb.REASON_NO_T0: 2}, str(res_d["drop_census"]))
    # HAND: 2 hits over 4 MEASURABLE cards = 0.50. Over 5 requested it would be
    # 0.40 -- silently penalising the watchlist for a card that was never measured.
    check("T11 hit_rate denominator is MEASURABLE, not requested (kills M32)",
          abs(res_d["hit_rate"] - 0.50) < 1e-12, str(res_d["hit_rate"]))

    # F12 GAP (validator 3rd pass): the drop fixture above pinned hit_rate's
    # denominator but NOT precision@K's. HAND: over the 4 MEASURABLE cards the
    # top-4 are W1(hit),W2(hit),W3,W4 -> 2/4 = 0.50. Counting the dropped GHOST
    # in the denominator would give 2/5 = 0.40.
    check("T11 precision@K denominator excludes dropped cards",
          abs(res_d["precision_at_k"] - 0.50) < 1e-12, str(res_d["precision_at_k"]))

    # F2 / F13 GAP (validator 3rd pass): M32 pinned the measurable-vs-requested
    # denominator in score_watchlist, but score_pool has the IDENTICAL construct
    # and was left unpinned. That matters MORE, not less: score_pool produces the
    # B-random and B-reprint baselines the null is built from, so a silently
    # shrunken denominator there propagates straight into the edge claim.
    # HAND: 4 real cards (2 hits) + 2 ghosts. measurable=4, hit_rate=2/4=0.50.
    # Against n_requested=6 it would read 2/6=0.3333.
    pool_res = pb.score_pool(conn, ["W1", "W2", "W3", "W4", "GHOST1", "GHOST2"],
                             "2026-01-01", window_days=3, rel_threshold=0.50,
                             abs_floor=1.00, tolerance_days=0)
    # V25 GAP: score_pool's n_requested de-duplication was unpinned, though the
    # identical construct in movers_report IS pinned. Same asymmetry pattern as
    # F2/F13 -- an identical construct pinned in one function, missed in a sibling.
    dup_pool = pb.score_pool(conn, ["W1", "W2", "W1", "W2"], "2026-01-01",
                             window_days=3, rel_threshold=0.50, abs_floor=1.00,
                             tolerance_days=0)
    check("T11 score_pool de-duplicates n_requested (kills V25)",
          dup_pool["n_requested"] == 2 and dup_pool["n_measurable"] == 2,
          f"{dup_pool['n_requested']}/{dup_pool['n_measurable']}")
    check("T11 score_pool n_measurable excludes drops (kills F13)",
          pool_res["n_requested"] == 6 and pool_res["n_measurable"] == 4
          and pool_res["n_dropped"] == 2,
          f"{pool_res['n_requested']}/{pool_res['n_measurable']}/{pool_res['n_dropped']}")
    check("T11 score_pool hit_rate denominator is MEASURABLE (kills F2)",
          abs(pool_res["hit_rate"] - 0.50) < 1e-12, str(pool_res["hit_rate"]))
    # F19 GAP: the census must count MULTIPLICITY, not just carry the right key.
    # A census that always reported 1 would look correct on a single-drop fixture.
    check("T11 drop census counts multiplicity, not just the reason key",
          pool_res["drop_census"] == {pb.REASON_NO_T0: 2},
          str(pool_res["drop_census"]))

    # A row with no signal field must RAISE, not default to 0.0.
    bad = tmp / "bad.json"
    bad.write_text(json.dumps([{"oracle_id": "X", "name": "X"}]), encoding="utf-8")
    check("T11 missing signal field raises", _raises(pb.load_watchlist, bad))
    conn.close()


# --------------------------------------------------------------------------
# T12 -- power table: joint constraint + structural eligibility
# --------------------------------------------------------------------------
def t12_power_table(tmp: Path) -> None:
    print("\nT12 -- §4E power table: joint REL^ABS per cell")
    db = tmp / "t12.sqlite"
    rows = []
    # 20 cards at $0.20 that all triple (+200%, +$0.40) and 20 at $4.00 flat.
    # HAND: under REL=50% the $0.20 movers clear REL but only clear an ABS floor
    # of <= $0.40. So ABS 0.25 -> 20 hits; ABS 0.50 -> 0 hits. That is the
    # joint constraint doing work no independent sweep would show.
    for i in range(20):
        rows += [("2026-01-01", f"C{i}", f"C{i}", 0.20),
                 ("2026-01-04", f"C{i}", f"C{i}", 0.60)]
    for i in range(20):
        rows += [("2026-01-01", f"F{i}", f"F{i}", 4.00),
                 ("2026-01-04", f"F{i}", f"F{i}", 4.00)]
    make_db(db, rows)
    conn = pb.connect_readonly(db)
    pool = [f"C{i}" for i in range(20)] + [f"F{i}" for i in range(20)]
    pt = pb.power_table(conn, pool, "2026-01-01", window_days=3, ks=(10,),
                        rels=(0.50,), abss=(0.25, 0.50), r=50, seed=7,
                        tolerance_days=0)
    cells = {(c["rel_threshold"], c["abs_floor"]): c for c in pt["cells"]}
    # HAND: 20 hits / 40 measurable = 0.50 at ABS 0.25 ; 0 / 40 = 0.0 at ABS 0.50
    check("T12 ABS 0.25 -> null hit rate 0.50",
          abs(cells[(0.50, 0.25)]["null_hit_rate"] - 0.50) < 1e-12,
          str(cells[(0.50, 0.25)]["null_hit_rate"]))
    check("T12 ABS 0.50 -> null hit rate 0.00 (joint constraint bites)",
          cells[(0.50, 0.50)]["null_hit_rate"] == 0.0,
          str(cells[(0.50, 0.50)]["null_hit_rate"]))
    # HAND: min t0 for a bare-threshold hit = ABS/REL. 0.25/0.50 = 0.50;
    # only the twenty $4.00 cards clear it -> 20/40 = 50%.
    check("T12 min_t0 == ABS/REL == 0.50",
          abs(cells[(0.50, 0.25)]["min_t0_for_bare_threshold_hit"] - 0.50) < 1e-12)
    check("T12 structurally eligible == 20 of 40",
          cells[(0.50, 0.25)]["structurally_eligible"] == 20
          and abs(cells[(0.50, 0.25)]["structurally_eligible_share"] - 0.5) < 1e-12,
          str(cells[(0.50, 0.25)]["structurally_eligible"]))
    # V21/V22/V23 GAP (validator 3rd pass): T12 asserted null_hit_rate, min_t0,
    # eligibility, census, grids and determinism -- but NOT a single percentile
    # VALUE from either null distribution. So swapping required_uplift_margin
    # from the p95 bar to the p50 bar (i.e. HALVING the edge bar the whole module
    # exists to compute) passed the entire suite. Pin the actual numbers on a
    # fixture with real spread: 20 cards doubling (+100%) and 20 flat (0%).
    db_sp = tmp / "t12_spread.sqlite"
    rows_sp = []
    for i in range(20):
        rows_sp += [("2026-01-01", f"U{i:02d}", f"U{i}", 1.00),
                    ("2026-01-04", f"U{i:02d}", f"U{i}", 2.00)]
    for i in range(20):
        rows_sp += [("2026-01-01", f"Z{i:02d}", f"Z{i}", 1.00),
                    ("2026-01-04", f"Z{i:02d}", f"Z{i}", 1.00)]
    make_db(db_sp, rows_sp)
    c_sp = pb.connect_readonly(db_sp)
    pool_sp = [f"U{i:02d}" for i in range(20)] + [f"Z{i:02d}" for i in range(20)]
    pt_sp = pb.power_table(c_sp, pool_sp, "2026-01-01", window_days=3, ks=(10,),
                           rels=(0.50,), abss=(0.50,), r=500, seed=7,
                           tolerance_days=0)
    cell = pt_sp["cells"][0]
    # HAND: 20 of 40 hit -> null hit rate 0.50. Bootstrap (seed 7, R=500, k=10):
    # precision p50 = 0.5 but p95 = 0.7 ; uplift p50 = 0.5 but p95 = 1.0.
    # The p50/p95 values DIFFER, so a p95->p50 swap is now observable.
    check("T12 cell null_hit_rate == 0.50", abs(cell["null_hit_rate"] - 0.50) < 1e-12,
          str(cell["null_hit_rate"]))
    check("T12 null_precision_at_k_p95 == 0.70 (p50 is 0.50 -- kills V23)",
          abs(cell["null_precision_at_k_p95"] - 0.70) < 1e-12,
          str(cell["null_precision_at_k_p95"]))
    check("T12 required_uplift_margin is the p95 bar == 1.00 "
          "(p50 is 0.50 -- kills V22)",
          abs(cell["required_uplift_margin"] - 1.00) < 1e-12,
          str(cell["required_uplift_margin"]))
    check("T12 null_median_uplift_p50 == 0.50 (mean is 0.539 -- kills V21)",
          abs(cell["null_median_uplift_p50"] - 0.50) < 1e-12,
          str(cell["null_median_uplift_p50"]))
    check("T12 the p95 bar is STRICTLY ABOVE the p50 bar on this fixture",
          cell["required_uplift_margin"] > cell["null_median_uplift_p50"])
    # N14 (validator sign-off follow-up): structural eligibility uses `p >= need_t0`,
    # and the boundary was unpinned. It is LIVE-REACHABLE -- prices and grid
    # need_t0 values are both exact 2-decimals, so on the real archive up to 803
    # cards sit exactly on a boundary, moving structurally_eligible_share by ~4%
    # relative in the committed artifact. HAND: REL 0.50 / ABS 0.50 -> need_t0
    # exactly 1.00, and ALL 40 cards in this fixture start at exactly $1.00 --
    # so every one sits precisely on the boundary and all 40 must count. Under
    # a strict `>` the count would be 0, so this is a maximally sharp test.
    check("T12 eligibility boundary is INCLUSIVE (t0 exactly at need_t0 counts)",
          cell["structurally_eligible"] == 40
          and abs(cell["structurally_eligible_share"] - 1.0) < 1e-12
          and abs(cell["min_t0_for_bare_threshold_hit"] - 1.00) < 1e-12,
          f"{cell['structurally_eligible']} @ {cell['min_t0_for_bare_threshold_hit']}")
    # A hair below the boundary must NOT count -- pins the direction, not just
    # the inclusivity. need_t0 = 0.50/0.25 = 2.00; the $1.00 cards fall out.
    pt_hi = pb.power_table(c_sp, pool_sp, "2026-01-01", window_days=3, ks=(10,),
                           rels=(0.25,), abss=(0.50,), r=10, seed=7,
                           tolerance_days=0)
    check("T12 cards below need_t0 are excluded (boundary direction pinned)",
          pt_hi["cells"][0]["structurally_eligible"] == 0,
          str(pt_hi["cells"][0]["structurally_eligible"]))
    c_sp.close()

    # power_table has a FOURTH, separate census loop; pin its multiplicity too.
    pt_d = pb.power_table(conn, pool + ["GH1", "GH2", "GH3"], "2026-01-01",
                          window_days=3, ks=(10,), rels=(0.50,), abss=(0.25,),
                          r=10, seed=7, tolerance_days=0)
    check("T12 power_table census counts drops with multiplicity",
          pt_d["pool_requested"] == 43 and pt_d["pool_measurable"] == 40
          and pt_d["pool_dropped"] == 3
          and pt_d["drop_census"] == {pb.REASON_NO_T0: 3}, str(pt_d["drop_census"]))
    # V28: power_table's pool_requested de-duplication, unpinned like V25 was.
    pt_dup = pb.power_table(conn, pool + pool, "2026-01-01", window_days=3,
                            ks=(10,), rels=(0.50,), abss=(0.25,), r=10, seed=7,
                            tolerance_days=0)
    check("T12 power_table de-duplicates pool_requested (kills V28)",
          pt_dup["pool_requested"] == 40 and pt_dup["pool_measurable"] == 40,
          f"{pt_dup['pool_requested']}/{pt_dup['pool_measurable']}")
    # V29b: structurally_eligible_share's denominator must be MEASURABLE cards,
    # not requested -- the same denominator trap as F2/F13/M32, one level down.
    # HAND: 40 measurable, 20 of them ($4.00 flat) clear min_t0 0.50 -> 0.50.
    # Against 43 requested it would read 0.4651.
    cell_d = pt_d["cells"][0]
    check("T12 structurally_eligible_share denominator is MEASURABLE (kills V29b)",
          abs(cell_d["structurally_eligible_share"] - 0.50) < 1e-12,
          str(cell_d["structurally_eligible_share"]))
    # Determinism of the whole table.
    pt2 = pb.power_table(conn, pool, "2026-01-01", window_days=3, ks=(10,),
                         rels=(0.50,), abss=(0.25, 0.50), r=50, seed=7,
                         tolerance_days=0)
    check("T12 power table byte-identical under same seed",
          json.dumps(pt, sort_keys=True) == json.dumps(pt2, sort_keys=True))
    # Default grid must reach well below $1.00 (brief §4E amendment).
    check("T12 default ABS grid spans below $1.00",
          min(pb.POWER_GRID_ABS) <= 0.10 and 0.25 in pb.POWER_GRID_ABS,
          str(pb.POWER_GRID_ABS))
    check("T12 default REL grid spans 25%..200%",
          min(pb.POWER_GRID_REL) <= 0.25 and max(pb.POWER_GRID_REL) >= 2.00,
          str(pb.POWER_GRID_REL))
    check("T12 renders without error", "POWER TABLE" in pb.format_power_table(pt))
    conn.close()


# --------------------------------------------------------------------------
# T13 -- read-only guard, live-archive abstention, determinism
# --------------------------------------------------------------------------
def t13_guards(tmp: Path) -> None:
    print("\nT13 -- read-only guard, live-archive abstention, determinism")
    db = tmp / "t13.sqlite"
    make_db(db, [("2026-01-01", "A", "A", 1.00), ("2026-01-02", "A", "A", 2.00)])
    conn = pb.connect_readonly(db)
    # The connection must be genuinely read-only, not read-only by convention.
    try:
        conn.execute("UPDATE price_history SET usd = 99 WHERE oracle_id = 'A'")
        conn.commit()
        wrote = True
    except sqlite3.OperationalError:
        wrote = False
    check("T13 archive connection refuses writes", wrote is False)
    conn.close()

    # §7: this suite must NOT validate metrics against the live archive.
    me = Path(__file__).read_text(encoding="utf-8")
    body = me.split("# T13 STRING GUARD SENTINEL", 1)[0]
    check("T13 suite does not read the live archive",
          "price_history.sqlite" not in body)
    # And the module must never import sealed-pipeline code.
    src = Path(pb.__file__).read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("#"))
    bad = [m for m in ("import price_snapshotter", "import revival_extractor",
                       "import synergy_graph") if m in code]
    check("T13 no sealed-pipeline imports", not bad, str(bad))
    # Determinism of a report's serialized form.
    conn2 = pb.connect_readonly(db)
    r1 = pb.movers_report(conn2, ["A"], "2026-01-01", 1, 0)
    r2 = pb.movers_report(conn2, ["A"], "2026-01-01", 1, 0)
    check("T13 movers report byte-identical across runs",
          json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True))
    conn2.close()
    # Ranking tiebreak is by oracle_id, not iteration accident.
    db2 = tmp / "t13b.sqlite"
    make_db(db2, [("2026-01-01", "B", "B", 1.00), ("2026-01-02", "B", "B", 2.00),
                  ("2026-01-01", "A", "A", 1.00), ("2026-01-02", "A", "A", 2.00)])
    c3 = pb.connect_readonly(db2)
    rep = pb.movers_report(c3, ["B", "A"], "2026-01-01", 1, 0)
    # M15 GAP (found by oracle-validator): every movers_report fixture above
    # used one card, or two with EQUAL pct, so the DESC rank direction -- the
    # entire point of a movers report, and what the table's top-N truncation
    # rests on -- was never asserted. Flipping DESC->ASC passed the suite.
    db3 = tmp / "t13c.sqlite"
    # HAND: LOW 1.00->1.10 = +10%; MID 1.00->1.50 = +50%; HIGH 1.00->3.00 = +200%
    make_db(db3, [("2026-01-01", "LOW", "Low", 1.00), ("2026-01-02", "LOW", "Low", 1.10),
                  ("2026-01-01", "HIGH", "High", 1.00), ("2026-01-02", "HIGH", "High", 3.00),
                  ("2026-01-01", "MID", "Mid", 1.00), ("2026-01-02", "MID", "Mid", 1.50)])
    c4 = pb.connect_readonly(db3)
    rk = pb.movers_report(c4, ["LOW", "HIGH", "MID"], "2026-01-01", 1, 0)
    check("T13 movers ranked by pct DESCENDING (biggest riser first)",
          [m["oracle_id"] for m in rk["movers"]] == ["HIGH", "MID", "LOW"],
          str([m["oracle_id"] for m in rk["movers"]]))
    check("T13 movers pct values are monotonically non-increasing",
          all(rk["movers"][i]["pct_change"] >= rk["movers"][i + 1]["pct_change"]
              for i in range(len(rk["movers"]) - 1)))
    # A faller must rank below every riser, not be ordered by magnitude.
    db4 = tmp / "t13d.sqlite"
    make_db(db4, [("2026-01-01", "UP", "Up", 1.00), ("2026-01-02", "UP", "Up", 1.20),
                  ("2026-01-01", "DOWN", "Down", 10.00), ("2026-01-02", "DOWN", "Down", 1.00)])
    c5 = pb.connect_readonly(db4)
    rk2 = pb.movers_report(c5, ["UP", "DOWN"], "2026-01-01", 1, 0)
    check("T13 a large faller ranks BELOW a small riser",
          [m["oracle_id"] for m in rk2["movers"]] == ["UP", "DOWN"],
          str([m["oracle_id"] for m in rk2["movers"]]))
    c4.close()
    c5.close()

    check("T13 equal-pct ties break on oracle_id",
          [m["oracle_id"] for m in rep["movers"]] == ["A", "B"])
    # HONESTY NOTE (mutation-tested): dropping the `oracle_id` tiebreak from
    # movers_report does NOT fail this suite either. movers_report iterates
    # `sorted(set(oracle_ids))` and Python's sort is stable, so tie order is
    # already deterministic without the explicit tiebreak. Same shape as T15:
    # the guarantee is real but doubly held, so assert the PREMISE instead.
    import inspect
    mv_src = inspect.getsource(pb.movers_report)
    check("T13 PREMISE: movers_report itself iterates a sorted, de-duplicated "
          "input (what makes the tiebreak redundant)",
          "sorted(set(oracle_ids))" in mv_src)
    # Behavioural teeth, not a grep: feed the SAME ids in two different orders
    # and require identical output. This holds under either mechanism, and
    # fails if BOTH the input sort and the tiebreak are ever removed.
    fwd = pb.movers_report(c3, ["A", "B"], "2026-01-01", 1, 0)
    rev = pb.movers_report(c3, ["B", "A"], "2026-01-01", 1, 0)
    check("T13 movers output is input-order-independent",
          json.dumps(fwd, sort_keys=True) == json.dumps(rev, sort_keys=True))
    dup = pb.movers_report(c3, ["A", "B", "A"], "2026-01-01", 1, 0)
    check("T13 duplicate ids are de-duplicated, not double-counted",
          dup["n_requested"] == 2 and len(dup["movers"]) == 2)
    c3.close()


# --------------------------------------------------------------------------
# T14 -- reprint sanity check
# --------------------------------------------------------------------------
def t14_reprint(tmp: Path) -> None:
    print("\nT14 -- §4F B-reprint sanity check")
    db = tmp / "t14.sqlite"
    # Reprints fall (5.00 -> 3.00 = -40%); watchlist rises (2.00 -> 4.00 = +100%).
    make_db(db, [("2026-01-01", "R1", "R1", 5.00), ("2026-01-04", "R1", "R1", 3.00),
                 ("2026-01-01", "R2", "R2", 4.00), ("2026-01-04", "R2", "R2", 2.00),
                 ("2026-01-01", "W1", "W1", 2.00), ("2026-01-04", "W1", "W1", 4.00)])
    conn = pb.connect_readonly(db)
    wl = [{"oracle_id": "W1", "name": "W1", "signal_strength": 1.0}]
    wres = pb.score_watchlist(conn, wl, "2026-01-01", 3, 1, 0.50, 1.00, 0)
    sc = pb.reprint_sanity_check(conn, ["R1", "R2"], wres, "2026-01-01", 3,
                                 0.50, 1.00, 0)
    # HAND: R1 -40%, R2 -50% -> median = -0.45
    check("T14 reprint median == -0.45",
          abs(sc["reprint_median_uplift"] + 0.45) < 1e-12,
          str(sc["reprint_median_uplift"]))
    check("T14 reprints fell as predicted", sc["reprints_fell_as_predicted"] is True)
    # D-2026-08-27-9, instance 3 of 3. This note used to assert "on a 4-day
    # archive" no matter what the archive held. The fixture spans
    # 2026-01-01..01-04 = 3 days, so a DERIVED note says 3 and the old hardcoded
    # one fails here.
    check("T14 note reports the MEASURED archive span (fixture: 3 days), not a "
          "hardcoded '4-day archive'",
          "The archive spans 3 days" in sc["note"] and "4-day" not in sc["note"],
          sc["note"])
    check("T14 no inverted-signal flag when watchlist beats reprints",
          sc["inverted_signal_flag"] is False)
    # Inverted case: watchlist that behaves like the reprints must raise the flag.
    # Uses R2 (-50%), not R1: R1's -40% is ABOVE the -45% reprint median, so a
    # watchlist of R1 correctly does NOT flag. HAND: -0.50 <= -0.45 -> flagged.
    wl2 = [{"oracle_id": "R2", "name": "R2", "signal_strength": 1.0}]
    wres2 = pb.score_watchlist(conn, wl2, "2026-01-01", 3, 1, 0.50, 1.00, 0)
    sc2 = pb.reprint_sanity_check(conn, ["R1", "R2"], wres2, "2026-01-01", 3,
                                  0.50, 1.00, 0)
    check("T14 inverted signal flagged", sc2["inverted_signal_flag"] is True)
    # N20 (validator follow-up): `reprints_fell_as_predicted` is `r_up < 0`, and
    # the exactly-0.00 tie was pinned for inverted_signal_flag (F20) but not for
    # this sibling predicate -- the same asymmetry pattern as F2/F13 and V25/V28.
    # HAND: a reprint median of exactly 0.00 is NOT a fall.
    check("T14 a genuine fall IS 'fell as predicted'",
          sc["reprints_fell_as_predicted"] is True)
    # F20 GAP (validator 3rd pass): the flag fires on `w_up <= r_up`, and the
    # EXACT TIE is the documented common case -- ppr_backtest.py's own note says
    # most cards move exactly 0.00% so ties are expected. It was untested, so
    # flipping <= to < survived. Pin the tie: both sides flat at 0.00 -> FLAG.
    db2 = tmp / "t14_tie.sqlite"
    make_db(db2, [("2026-01-01", "F1", "F1", 1.00), ("2026-01-04", "F1", "F1", 1.00),
                  ("2026-01-01", "F2", "F2", 2.00), ("2026-01-04", "F2", "F2", 2.00)])
    ct = pb.connect_readonly(db2)
    wt = [{"oracle_id": "F1", "name": "F1", "signal_strength": 1.0}]
    wrt = pb.score_watchlist(ct, wt, "2026-01-01", 3, 1, 0.50, 1.00, 0)
    st = pb.reprint_sanity_check(ct, ["F2"], wrt, "2026-01-01", 3, 0.50, 1.00, 0)
    # N20: `reprints_fell_as_predicted` is `r_up < 0`, so a reprint median of
    # EXACTLY 0.00 is not a fall. Must be asserted on a genuinely flat fixture --
    # a RISING reprint set gives False under both `< 0` and `<= 0` and so cannot
    # distinguish them. F2 here is flat at 0.00%, which does.
    check("T14 reprint median of exactly 0.00 is NOT a fall (kills N20)",
          st["reprint_median_uplift"] == 0.0
          and st["reprints_fell_as_predicted"] is False,
          f"{st['reprint_median_uplift']}/{st['reprints_fell_as_predicted']}")
    check("T14 exact tie (both 0.00%) RAISES the flag (kills F20)",
          st["watchlist_median_uplift"] == 0.0 and st["reprint_median_uplift"] == 0.0
          and st["inverted_signal_flag"] is True,
          f"{st['watchlist_median_uplift']}/{st['reprint_median_uplift']}/"
          f"{st['inverted_signal_flag']}")
    ct.close()
    conn.close()


# --------------------------------------------------------------------------
# T15 -- pool builder + the §3.5 representative-printing bias
# --------------------------------------------------------------------------
def t15_pool_builder(tmp: Path) -> None:
    print("\nT15 -- §5 pool builder (and the §3.5 age-date bias it must avoid)")
    db = tmp / "t15.sqlite"
    # THREE eligible cards, inserted in DELIBERATELY REVERSE order (zOLD, mOLD,
    # aOLD). A single-element pool would make the sortedness check below vacuous
    # -- it would pass under every possible ordering -- so the fixture must have
    # >1 eligible card AND a natural insertion order that differs from sorted
    # order, or the determinism guarantee is untested.
    make_db(db, [
        ("2026-01-10", "zOLD", "ZOldStaple", 0.50),  # cheap, old, in graph -> IN
        ("2026-01-10", "mOLD", "MOldStaple", 0.50),  # cheap, old, in graph -> IN
        ("2026-01-10", "aOLD", "AOldStaple", 0.50),  # cheap, old, in graph -> IN
        ("2026-01-10", "NEW", "NewCard", 0.50),      # cheap, but recent      -> OUT
        ("2026-01-10", "EXP", "Expensive", 9.00),    # too expensive          -> OUT
        ("2026-01-10", "STD", "StandardOnly", 0.50), # not eternal-legal      -> OUT
        ("2026-01-10", "OFF", "OffGraph", 0.50),     # not in the graph       -> OUT
        ("2026-01-10", "NUL", "NoPrice", None),      # NULL price             -> OUT
    ])
    conn = pb.connect_readonly(db)
    olds = ("zOLD", "mOLD", "aOLD")
    legal = {k: {"commander": "legal"} for k in olds + ("NEW", "EXP", "OFF", "NUL")}
    legal["STD"] = {"standard": "legal", "commander": "not_legal"}
    graph = set(olds) | {"NEW", "EXP", "STD", "NUL"}     # OFF deliberately absent
    # TRUE first-printing dates (what default-cards.json min(released_at) gives).
    first_true = {"zOLD": "1993-08-05", "mOLD": "1994-04-01", "aOLD": "1995-10-01",
                  "NEW": "2025-12-01", "EXP": "1994-01-01",
                  "STD": "2020-01-01", "OFF": "1995-01-01", "NUL": "1995-01-01"}
    pool = pb.build_b_random_pool(conn, "2026-01-10", first_true, legal, graph,
                                  price_ceiling=3.00, min_age_days=730)
    # HAND: exactly the three old staples, in ASCENDING oracle_id order --
    # which is NOT their insertion order, so this pins the sort, not luck.
    # N18 (validator follow-up): a card with NO legalities entry must FAIL CLOSED
    # (excluded), not be admitted. The guard is `not leg or not any(...)`; without
    # the `not leg` arm an unknown card would silently enter the null pool.
    legal_missing = {k: v for k, v in legal.items() if k != "mOLD"}
    pool_fc = pb.build_b_random_pool(conn, "2026-01-10", first_true, legal_missing,
                                     graph, price_ceiling=3.00, min_age_days=730)
    check("T15 card with NO legalities entry fails CLOSED (excluded)",
          "mOLD" not in pool_fc and pool_fc == ["aOLD", "zOLD"], str(pool_fc))
    check("T15 pool is exactly the 3 eligible cards, sorted",
          pool == ["aOLD", "mOLD", "zOLD"], str(pool))
    check("T15 sortedness check is non-vacuous (>1 element, unsorted input)",
          len(pool) > 1 and pool != ["zOLD", "mOLD", "aOLD"], str(pool))

    # THE §3.5 BIAS, reproduced: oracle_cards.json would report OLD's date as its
    # REPRESENTATIVE printing (a 2026 reprint), so the age filter would drop the
    # very card the thesis is about. This asserts the failure mode is real, so a
    # future change that reintroduces the wrong source cannot pass silently.
    first_rep = dict(first_true)
    for k in olds:
        first_rep[k] = "2026-01-01"      # a recent reprint's date
    biased = pb.build_b_random_pool(conn, "2026-01-10", first_rep, legal, graph,
                                    price_ceiling=3.00, min_age_days=730)
    check("T15 representative-printing dates WOULD drop the old staple",
          biased == [], str(biased))
    check("T15 pool membership is a set-like dedup of eligible ids",
          len(pool) == len(set(pool)))
    # HONESTY NOTE (mutation-tested): deleting `sorted()` from the pool builder
    # does NOT fail this suite THROUGH THE PRODUCTION SCHEMA. `price_history`'s PK is
    # (snapshot_date, oracle_id), so a fixed-date scan already returns
    # oracle_id-ascending -- the explicit sort is REDUNDANT through every public
    # path. It is kept as defense-in-depth for a future query change (a JOIN, a
    # different index, a non-PK scan) that would silently drop that ordering.
    # We assert the PREMISE the redundancy rests on -- if the scan ever stops
    # being ordered, THIS fails and the explicit sort stops being redundant --
    # and then pin the sort contract directly on a non-PK fixture below.
    raw = [r[0] for r in conn.execute(
        "SELECT oracle_id FROM price_history WHERE snapshot_date = ? "
        "AND usd IS NOT NULL", ("2026-01-10",))]
    # NOTE this asserts an ENVIRONMENT assumption (SQLite's PK scan order), not
    # module code -- it cannot catch a mutation inside ppr_backtest.py, and is
    # not claimed to. It fails if SQLite or the schema ever stops delivering the
    # ordering that makes the explicit sort redundant.
    check("T15 PREMISE (environment): PK scan is already oracle_id-ordered",
          raw == sorted(raw), str(raw))
    # ...and pin the sort CONTRACT directly on a fixture WITHOUT the composite
    # PK, where the scan returns insertion order and the explicit sorted()
    # becomes observable. oracle-validator was right that "cannot be made to
    # fail" was too strong: this is exactly the non-PK scan the redundancy is
    # defending against, so it is a legitimate fixture, not a contrived one.
    nopk = tmp / "t15_nopk.sqlite"
    con = sqlite3.connect(nopk)
    con.execute("CREATE TABLE price_history (snapshot_date TEXT, oracle_id TEXT, "
                "name TEXT, usd REAL)")          # deliberately NO primary key
    con.executemany("INSERT INTO price_history VALUES (?,?,?,?)",
                    [("2026-01-10", "zOLD", "z", 0.50),
                     ("2026-01-10", "mOLD", "m", 0.50),
                     ("2026-01-10", "aOLD", "a", 0.50)])
    con.commit()
    con.close()
    c_nopk = pb.connect_readonly(nopk)
    scan = [r[0] for r in c_nopk.execute(
        "SELECT oracle_id FROM price_history WHERE snapshot_date = ? "
        "AND usd IS NOT NULL", ("2026-01-10",))]
    check("T15 non-PK fixture really does scan UNSORTED (fixture is valid)",
          scan == ["zOLD", "mOLD", "aOLD"], str(scan))
    pool_nopk = pb.build_b_random_pool(
        c_nopk, "2026-01-10", first_true, legal, graph,
        price_ceiling=3.00, min_age_days=730)
    check("T15 pool builder sorts even when the scan does not (kills M5)",
          pool_nopk == ["aOLD", "mOLD", "zOLD"], str(pool_nopk))
    c_nopk.close()
    # --- M9/M10: filter boundaries. No fixture card previously sat exactly on
    # the price ceiling or the age cutoff, so both comparisons were unpinned.
    edge = tmp / "t15_edge.sqlite"
    make_db(edge, [("2026-01-10", "AT_CEIL", "AtCeiling", 3.00),   # exactly at ceiling
                   ("2026-01-10", "UNDER", "JustUnder", 2.99),
                   ("2026-01-10", "AT_AGE", "AtCutoff", 1.00)])
    ce = pb.connect_readonly(edge)
    leg_e = {k: {"commander": "legal"} for k in ("AT_CEIL", "UNDER", "AT_AGE")}
    gr_e = {"AT_CEIL", "UNDER", "AT_AGE"}
    # HAND: t0 2026-01-10 minus 730 days = 2024-01-11. AT_AGE first-printed
    # EXACTLY on the cutoff must be INCLUDED (cutoff is inclusive: fp <= cutoff).
    fp_e = {"AT_CEIL": "2000-01-01", "UNDER": "2000-01-01", "AT_AGE": "2024-01-11"}
    pe = pb.build_b_random_pool(ce, "2026-01-10", fp_e, leg_e, gr_e,
                                price_ceiling=3.00, min_age_days=730)
    check("T15 price ceiling is EXCLUSIVE ($3.00 excluded, $2.99 kept)",
          "AT_CEIL" not in pe and "UNDER" in pe, str(pe))
    check("T15 age cutoff is INCLUSIVE (first printing exactly on cutoff kept)",
          "AT_AGE" in pe, str(pe))
    # One day younger than the cutoff must fall out -- pins the direction.
    pe2 = pb.build_b_random_pool(ce, "2026-01-10", dict(fp_e, AT_AGE="2024-01-12"),
                                 leg_e, gr_e, price_ceiling=3.00, min_age_days=730)
    check("T15 one day inside the cutoff is excluded",
          "AT_AGE" not in pe2, str(pe2))
    ce.close()
    # Behavioural teeth for the pool builder: repeated calls must agree exactly.
    again = pb.build_b_random_pool(conn, "2026-01-10", first_true, legal, graph,
                                   price_ceiling=3.00, min_age_days=730)
    check("T15 pool builder is stable across repeated calls", pool == again)
    conn.close()


# --------------------------------------------------------------------------
# T16 -- §4D/§4E composition: the edge claim, assembled
# --------------------------------------------------------------------------
def t16_compare_to_null(tmp: Path) -> None:
    print("\nT16 -- §4D/§4E composition (observed vs null, baseline deltas)")
    db = tmp / "t16.sqlite"
    rows = []
    # Watchlist: 3 cards, all doubling (+100%, +$1.00) -> all hits.
    for i in range(3):
        rows += [("2026-01-01", f"W{i}", f"W{i}", 1.00),
                 ("2026-01-04", f"W{i}", f"W{i}", 2.00)]
    # B-random: 30 cards -- and the pct and abs series must DIFFER, or a bug
    # that classified using pct in place of abs would be invisible:
    #   6 doubling      $1.00 -> $2.00  (pct 1.00, abs $1.00) -> HIT
    #   4 penny-movers  $0.20 -> $0.60  (pct 2.00, abs $0.40) -> MISS on the
    #                                     $1.00 floor, though pct alone clears
    #  20 flat          $1.00 -> $1.00  (pct 0.00, abs $0.00)
    # HAND: null hit rate 6/30 = 0.20; pool median uplift 0.00 (20 of 30 flat).
    # Substituting pct for abs would score the 4 penny-movers as hits -> 0.3333.
    for i in range(6):
        rows += [("2026-01-01", f"R{i:02d}", f"R{i}", 1.00),
                 ("2026-01-04", f"R{i:02d}", f"R{i}", 2.00)]
    for i in range(6, 10):
        rows += [("2026-01-01", f"R{i:02d}", f"R{i}", 0.20),
                 ("2026-01-04", f"R{i:02d}", f"R{i}", 0.60)]
    for i in range(10, 30):
        rows += [("2026-01-01", f"R{i:02d}", f"R{i}", 1.00),
                 ("2026-01-04", f"R{i:02d}", f"R{i}", 1.00)]
    # B-obvious: 4 cards up 50% (+$0.50 -> MISS on the $1.00 floor), median 0.50.
    for i in range(4):
        rows += [("2026-01-01", f"O{i}", f"O{i}", 1.00),
                 ("2026-01-04", f"O{i}", f"O{i}", 1.50)]
    make_db(db, rows)
    conn = pb.connect_readonly(db)
    wl = [{"oracle_id": f"W{i}", "name": f"W{i}", "signal_strength": 10.0 - i}
          for i in range(3)]
    wres = pb.score_watchlist(conn, wl, "2026-01-01", window_days=3, k=20,
                              rel_threshold=0.50, abs_floor=1.00, tolerance_days=0)
    cmp_ = pb.compare_to_null(
        conn, wres, [f"R{i:02d}" for i in range(30)], "2026-01-01",
        b_obvious=[f"O{i}" for i in range(4)], window_days=3, r=500, seed=7,
        tolerance_days=0)

    # K-MATCHING: requested k=20 but only 3 measurable, so the null must be drawn
    # at k=3. Comparing a 3-card observation to a 20-card null would be comparing
    # two different statistics -- and short watchlists are ROUTINE by design,
    # since the drop census exists precisely to shrink them.
    check("T16 k_effective is min(k, n_measurable) == 3",
          cmp_["k_requested"] == 20 and cmp_["k_effective"] == 3,
          f"{cmp_['k_requested']}/{cmp_['k_effective']}")
    # TWO nulls at TWO sizes. precision@K is a top-k statistic so its null is
    # drawn at k_effective; median uplift is computed over ALL n measurable
    # cards, so its null must be drawn at n. Here both are 3, so the sizes
    # coincide -- the divergent case is pinned separately below.
    check("T16 precision null is drawn at k_effective, not k_requested",
          cmp_["null"]["k_for_precision"] == 3,
          str(cmp_["null"]["k_for_precision"]))
    check("T16 uplift null is drawn at n_measurable",
          cmp_["null"]["n_for_uplift"] == 3 and cmp_["n_for_uplift_null"] == 3,
          str(cmp_["null"]["n_for_uplift"]))
    # HAND: 6 of 30 B-random cards hit -> 0.20.
    check("T16 null hit rate == 0.20",
          abs(cmp_["null"]["null_hit_rate"] - 0.20) < 1e-12,
          str(cmp_["null"]["null_hit_rate"]))
    # HAND: watchlist median uplift 1.00; B-random median 0.00 (24 of 30 flat);
    # B-obvious median 0.50. Deltas: +1.00 and +0.50.
    check("T16 median_uplift_vs_b_random == +1.00",
          abs(cmp_["median_uplift_vs_b_random"] - 1.00) < 1e-12,
          str(cmp_["median_uplift_vs_b_random"]))
    check("T16 median_uplift_vs_b_obvious == +0.50",
          abs(cmp_["median_uplift_vs_b_obvious"] - 0.50) < 1e-12,
          str(cmp_["median_uplift_vs_b_obvious"]))
    # C9: the null's hit vector must be built from the JOINT (pct, abs)
    # constraint. HAND: 6 of 30 -- substituting pct for abs would give 10/30.
    check("T16 null hits use abs_changes, not pct twice (joint constraint)",
          abs(cmp_["null"]["null_hit_rate"] - 0.20) < 1e-12
          and cmp_["null"]["pool_size"] == 30,
          str(cmp_["null"]["null_hit_rate"]))
    check("T16 baselines reported with their own drop accounting",
          cmp_["baselines"]["b_random"]["n_measurable"] == 30
          and cmp_["baselines"]["b_obvious"]["n_measurable"] == 4)
    # The percentile IS the edge claim. HAND (seed 7, R=500, k=3): a perfect
    # watchlist tops the precision null at 100.0 and the uplift null at 94.8.
    # The two values DIFFER, which is what makes this pin the right distribution
    # for each statistic -- reading precision off the uplift null (or vice
    # versa) would otherwise be invisible.
    check("T16 observed precision percentile == 100.0",
          cmp_["percentile_vs_null"]["precision_at_k"] == 100.0,
          str(cmp_["percentile_vs_null"]["precision_at_k"]))
    check("T16 observed uplift percentile == 94.8 (its OWN null, not precision's)",
          abs(cmp_["percentile_vs_null"]["median_uplift"] - 94.8) < 1e-9,
          str(cmp_["percentile_vs_null"]["median_uplift"]))
    check("T16 the two percentiles are distinct (each reads its own null)",
          cmp_["percentile_vs_null"]["precision_at_k"]
          != cmp_["percentile_vs_null"]["median_uplift"])
    # A watchlist that behaves exactly like the pool must NOT top the null --
    # otherwise the percentile would be a rubber stamp rather than a test.
    wl_flat = [{"oracle_id": f"R{i:02d}", "name": f"R{i}", "signal_strength": 1.0}
               for i in range(10, 13)]          # three FLAT pool members
    wres_f = pb.score_watchlist(conn, wl_flat, "2026-01-01", 3, 20, 0.50, 1.00, 0)
    cmp_f = pb.compare_to_null(conn, wres_f, [f"R{i:02d}" for i in range(30)],
                               "2026-01-01", window_days=3, r=500, seed=7,
                               tolerance_days=0)
    # HAND: precision 0.0 -> 48.2nd percentile; uplift 0.0 -> 71.6th. Neither
    # tops the null, and again the two differ.
    check("T16 a null-like watchlist does NOT reach the top percentile",
          abs(cmp_f["percentile_vs_null"]["precision_at_k"] - 48.2) < 1e-9
          and abs(cmp_f["percentile_vs_null"]["median_uplift"] - 71.6) < 1e-9,
          str(cmp_f["percentile_vs_null"]))
    check("T16 b_obvious omitted -> delta is None, never a silent 0.0",
          cmp_f["median_uplift_vs_b_obvious"] is None
          and "b_obvious" not in cmp_f["baselines"]
          and "b_obvious_note" not in cmp_f)
    # "not supplied" and "supplied but empty" both yield a None delta, so they
    # must be DISTINGUISHABLE some other way -- otherwise a caller who passed an
    # empty list gets the same silent None as one who passed nothing.
    cmp_e = pb.compare_to_null(conn, wres, [f"R{i:02d}" for i in range(30)],
                               "2026-01-01", b_obvious=[], window_days=3,
                               r=50, seed=7, tolerance_days=0)
    # M5 GAP: compare_to_null's comment claims the deltas are "None-safe ...
    # never a silent 0.0", but T16 pinned that for b_obvious ONLY -- a
    # self-declared invariant tested on one of two symmetric fields. A watchlist
    # with nothing measurable has median_uplift None, so the b_random delta must
    # be None too; 0.0 would read as "measured, and they matched".
    wl_none = [{"oracle_id": "GHOST9", "name": "Ghost", "signal_strength": 1.0}]
    wres_n = pb.score_watchlist(conn, wl_none, "2026-01-01", 3, 1, 0.50, 1.00, 0)
    cmp_n = pb.compare_to_null(conn, wres_n, [f"R{i:02d}" for i in range(30)],
                               "2026-01-01", window_days=3, r=50, seed=7,
                               tolerance_days=0)
    check("T16 b_random delta is None when the watchlist has nothing measurable",
          wres_n["median_uplift"] is None
          and cmp_n["median_uplift_vs_b_random"] is None,
          str(cmp_n["median_uplift_vs_b_random"]))
    check("T16 b_obvious=[] is distinguishable from b_obvious omitted",
          cmp_e["median_uplift_vs_b_obvious"] is None
          and cmp_e.get("b_obvious_note") == "b_obvious supplied but empty",
          str(cmp_e.get("b_obvious_note")))
    # Determinism of the assembled claim.
    cmp_2 = pb.compare_to_null(
        conn, wres, [f"R{i:02d}" for i in range(30)], "2026-01-01",
        b_obvious=[f"O{i}" for i in range(4)], window_days=3, r=500, seed=7,
        tolerance_days=0)
    check("T16 comparison is byte-identical under the same seed",
          json.dumps(cmp_, sort_keys=True) == json.dumps(cmp_2, sort_keys=True))
    # D-2026-08-27-9, instance 2 of 3: the note used to end "On a 4-day archive
    # this is instrument calibration and supports no verdict" on EVERY archive,
    # and it is emitted into the edge-claim artifact where a reader would quote
    # it. This fixture spans 2026-01-01..01-04 = 3 days and the 3-day window fits.
    check("T16 compare_to_null note reports the MEASURED archive coverage",
          "The archive spans 3 days" in cmp_["note"] and "4-day" not in cmp_["note"],
          cmp_["note"])
    check("T16 and reports the window as covered (it is: 01-01 -> 01-04)",
          "INSIDE" in cmp_["note"], cmp_["note"])
    # THE DIVERGENT CASE (auditor finding): when n_measurable > k, the two
    # statistics need DIFFERENT null sizes, and getting this half-right is worse
    # than not doing it -- an n-sample median compared against a distribution of
    # k-sample medians has the wrong spread, so the percentile is wrong in a way
    # that looks entirely reasonable. Watchlist of 12 measurable, k=5.
    db2 = tmp / "t16_diverge.sqlite"
    rows2 = []
    for i in range(4):
        rows2 += [("2026-01-01", f"V{i:02d}", f"V{i}", 1.00),
                  ("2026-01-04", f"V{i:02d}", f"V{i}", 2.00)]
    for i in range(4, 12):
        rows2 += [("2026-01-01", f"V{i:02d}", f"V{i}", 1.00),
                  ("2026-01-04", f"V{i:02d}", f"V{i}", 1.00)]
    for i in range(6):
        rows2 += [("2026-01-01", f"S{i:02d}", f"S{i}", 1.00),
                  ("2026-01-04", f"S{i:02d}", f"S{i}", 2.00)]
    for i in range(6, 10):
        rows2 += [("2026-01-01", f"S{i:02d}", f"S{i}", 0.20),
                  ("2026-01-04", f"S{i:02d}", f"S{i}", 0.60)]
    for i in range(10, 30):
        rows2 += [("2026-01-01", f"S{i:02d}", f"S{i}", 1.00),
                  ("2026-01-04", f"S{i:02d}", f"S{i}", 1.00)]
    make_db(db2, rows2)
    c2 = pb.connect_readonly(db2)
    wl2 = [{"oracle_id": f"V{i:02d}", "name": f"V{i}", "signal_strength": 100.0 - i}
           for i in range(12)]
    w2 = pb.score_watchlist(c2, wl2, "2026-01-01", 3, 5, 0.50, 1.00, 0)
    cmp_d = pb.compare_to_null(c2, w2, [f"S{i:02d}" for i in range(30)],
                               "2026-01-01", window_days=3, r=500, seed=7,
                               tolerance_days=0)
    check("T16 DIVERGENT: n_measurable(12) > k(5), so the sizes must differ",
          cmp_d["k_effective"] == 5 and cmp_d["n_for_uplift_null"] == 12,
          f"k_eff={cmp_d['k_effective']} n_uplift={cmp_d['n_for_uplift_null']}")
    check("T16 DIVERGENT: precision null at 5, uplift null at 12",
          cmp_d["null"]["k_for_precision"] == 5
          and cmp_d["null"]["n_for_uplift"] == 12,
          f"{cmp_d['null']['k_for_precision']}/{cmp_d['null']['n_for_uplift']}")
    # HAND (seed 7, R=500): observed precision@5 = 4/5 = 0.80 -> 99.8th
    # percentile of the 5-draw null; observed uplift 0.00 (8 of 12 flat) ->
    # 87.6th of the 12-draw null. Drawing the uplift null at 5 instead would
    # move this number.
    check("T16 DIVERGENT: precision@5 == 0.80 at the 99.8th percentile",
          abs(w2["precision_at_k"] - 0.80) < 1e-12
          and abs(cmp_d["percentile_vs_null"]["precision_at_k"] - 99.8) < 1e-9,
          str(cmp_d["percentile_vs_null"]["precision_at_k"]))
    check("T16 DIVERGENT: uplift percentile == 87.6 (read off the 12-draw null)",
          abs(cmp_d["percentile_vs_null"]["median_uplift"] - 87.6) < 1e-9,
          str(cmp_d["percentile_vs_null"]["median_uplift"]))
    # D3: the REPORTED median_uplift_null block must also come from the 12-draw,
    # not the 5-draw. HAND: the two distributions are clearly distinguishable --
    # 12-draw p95 = 0.50, 5-draw p95 = 1.00. Asserting only the percentile would
    # leave the reported distribution free to be the wrong one.
    mun = cmp_d["null"]["median_uplift_null"]
    check("T16 DIVERGENT: reported median_uplift_null is the 12-draw (p95 0.50)",
          abs(mun["p95"] - 0.50) < 1e-12 and abs(mun["p90"] - 0.50) < 1e-12,
          str(mun))
    check("T16 DIVERGENT: reported uplift null is NOT the 5-draw (whose p95 is 1.00)",
          mun["p95"] != 1.00)
    # D2: the refusal must guard BOTH draws. A pool big enough for k_effective
    # but too small for the uplift draw must still refuse -- otherwise the
    # uplift null would be drawn from a pool that cannot support it.
    cmp_r = pb.compare_to_null(c2, w2, [f"S{i:02d}" for i in range(8)],
                               "2026-01-01", window_days=3, r=50, seed=7,
                               tolerance_days=0)
    check("T16 refuses when the pool is too small for the UPLIFT draw "
          "even though k_effective would fit",
          cmp_r["null"] is None
          and "n_for_uplift_null=12" in cmp_r["unavailable_reason"],
          str(cmp_r.get("unavailable_reason")))
    c2.close()

    # Degenerate: a B-random pool too small for k_effective must REFUSE, not
    # quietly emit a null it cannot support.
    cmp_small = pb.compare_to_null(conn, wres, ["R00"], "2026-01-01",
                                   window_days=3, r=10, seed=7, tolerance_days=0)
    check("T16 refuses when k_effective exceeds the B-random pool",
          cmp_small["null"] is None and "unavailable_reason" in cmp_small,
          str(cmp_small.get("unavailable_reason")))
    conn.close()


# --------------------------------------------------------------------------
# T17 -- §4E: required_uplift_margin depends on K ALONE
# --------------------------------------------------------------------------
def t17_margin_k_only(tmp: Path) -> None:
    print("\nT17 -- §4E required_uplift_margin is K-only, not per-(REL,ABS)")
    db = tmp / "t17.sqlite"
    # The fixture must be HETEROGENEOUS in both pct and abs, or neither column
    # can vary and both checks below pass vacuously:
    #   10 cards $0.20 -> $0.60  (+200%, +$0.40)  clear high REL, low ABS
    #   10 cards $2.00 -> $3.00  (+50%,  +$1.00)  clear low REL, high ABS
    #   20 cards flat            ( 0%,   $0.00)
    # HAND, at K=10: (REL 0.25, ABS 0.10) both groups hit -> 20/40 = 0.50;
    # (REL 0.25, ABS 0.50) only the B group -> 10/40 = 0.25; (REL 1.00,
    # ABS 0.10) only the A group -> 0.25; (REL 1.00, ABS 1.00) neither -> 0.00.
    rows = []
    for i in range(10):
        rows += [("2026-01-01", f"A{i:02d}", f"A{i}", 0.20),
                 ("2026-01-04", f"A{i:02d}", f"A{i}", 0.60)]
    for i in range(10):
        rows += [("2026-01-01", f"B{i:02d}", f"B{i}", 2.00),
                 ("2026-01-04", f"B{i:02d}", f"B{i}", 3.00)]
    for i in range(20):
        rows += [("2026-01-01", f"C{i:02d}", f"C{i}", 1.00),
                 ("2026-01-04", f"C{i:02d}", f"C{i}", 1.00)]
    make_db(db, rows)
    conn = pb.connect_readonly(db)
    pool = ([f"A{i:02d}" for i in range(10)] + [f"B{i:02d}" for i in range(10)]
            + [f"C{i:02d}" for i in range(20)])
    pt = pb.power_table(conn, pool, "2026-01-01", window_days=3, ks=(10, 20),
                        rels=(0.25, 0.50, 1.00), abss=(0.10, 0.50, 1.00),
                        r=200, seed=7, tolerance_days=0)
    cells = [c for c in pt["cells"] if "skipped" not in c]
    # The median-uplift null comes from realized pct moves, which no threshold
    # touches -- so within a K it MUST be constant across the whole grid. It was
    # previously presented per-cell, inviting a threshold choice on a number that
    # carries no threshold information.
    for k in (10, 20):
        margins = {c["required_uplift_margin"] for c in cells if c["k"] == k}
        check(f"T17 required_uplift_margin constant across (REL,ABS) at K={k}",
              len(margins) == 1, str(margins))
    # ...but it MUST differ between Ks here, or the constancy check above would
    # pass vacuously on a column that is identical everywhere.
    m10 = {c["required_uplift_margin"] for c in cells if c["k"] == 10}.pop()
    m20 = {c["required_uplift_margin"] for c in cells if c["k"] == 20}.pop()
    # HAND: p95 of resampled medians is 1.25 at K=10 and 0.50 at K=20 -- the
    # margin genuinely moves with K, so "constant across (REL,ABS)" above is a
    # real constraint and not an artifact of an all-identical column.
    check("T17 margin DOES vary with K (constancy check is non-vacuous)",
          m10 != m20 and abs(m10 - 1.25) < 1e-12 and abs(m20 - 0.50) < 1e-12,
          f"K10={m10} K20={m20}")
    # null_hit_rate is the threshold-DEPENDENT statistic and must vary, or the
    # grid would be measuring nothing.
    # HAND: the grid yields exactly {0.00, 0.25, 0.50} at K=10 (see the fixture
    # note). This is the pairing that carries the finding: on the SAME cells the
    # threshold-dependent column moves while the margin column does not.
    rates = {c["null_hit_rate"] for c in cells if c["k"] == 10}
    check("T17 null_hit_rate DOES vary across (REL,ABS) at fixed K",
          sorted(rates) == [0.0, 0.25, 0.5], str(sorted(rates)))
    check("T17 cells are labelled with the K-only dependency",
          all(c["required_uplift_margin_depends_on"] == "k_only" for c in cells))
    # The separate by-K block must agree with the per-cell copies.
    for k in (10, 20):
        blk = pt["uplift_null_by_k"][str(k)]
        cell = next(c for c in cells if c["k"] == k)
        check(f"T17 uplift_null_by_k[{k}] agrees with the per-cell copy",
              blk["p95"] == cell["required_uplift_margin"]
              and blk["p50"] == cell["null_median_uplift_p50"])
    conn.close()


# --------------------------------------------------------------------------
# T18 -- WIRING: renderers, loaders, CLI, and the runner's pool threading
# --------------------------------------------------------------------------
def t18_wiring(tmp: Path) -> None:
    """
    The auditor found every symbol added by the composition commit was
    UNPINNED -- format_edge_claim, load_oracle_id_list, --mode edge, and the
    runner's pool parameters. That matters more than usual here: the one defect
    that reached a commit message unverified in this workstream was a WIRING
    failure (F6/F9 claimed but never applied), and wiring was exactly the part
    with no test. These checks exist so a revert cannot pass silently.
    """
    print("\nT18 -- wiring: renderers, loaders, CLI, runner threading")
    db = tmp / "t18.sqlite"
    rows = []
    for i in range(4):
        rows += [("2026-01-01", f"W{i}", f"W{i}", 1.00),
                 ("2026-01-04", f"W{i}", f"W{i}", 2.20)]
    for i in range(6):
        rows += [("2026-01-01", f"R{i:02d}", f"R{i}", 1.00),
                 ("2026-01-04", f"R{i:02d}", f"R{i}", 2.00)]
    for i in range(6, 30):
        rows += [("2026-01-01", f"R{i:02d}", f"R{i}", 1.00),
                 ("2026-01-04", f"R{i:02d}", f"R{i}", 1.00)]
    for i in range(3):
        rows += [("2026-01-01", f"O{i}", f"O{i}", 1.00),
                 ("2026-01-04", f"O{i}", f"O{i}", 1.40)]
    make_db(db, rows)

    # --- load_oracle_id_list: all four accepted shapes, and the REFUSALS ---
    bare = tmp / "bare.json"
    bare.write_text(json.dumps(["a", "b"]), encoding="utf-8")
    objs = tmp / "objs.json"
    objs.write_text(json.dumps([{"oracle_id": "a"}, {"oracle_id": "b"}]),
                    encoding="utf-8")
    wrapped = tmp / "wrapped.json"
    wrapped.write_text(json.dumps({"oracle_ids": ["a", "b"]}), encoding="utf-8")
    cards = tmp / "cards.json"
    cards.write_text(json.dumps({"cards": [{"oracle_id": "a"},
                                           {"oracle_id": "b"}]}), encoding="utf-8")
    for lbl, f_ in (("bare list", bare), ("list of objects", objs),
                    ("{oracle_ids}", wrapped), ("{cards}", cards)):
        check(f"T18 load_oracle_id_list accepts {lbl}",
              pb.load_oracle_id_list(f_) == ["a", "b"],
              str(pb.load_oracle_id_list(f_)))
    # An unrecognized dict shape must RAISE, not silently yield [] -- an empty
    # list would surface downstream as "no measurable B-random cards", blaming
    # the archive for what is actually a malformed input.
    badkey = tmp / "badkey.json"
    badkey.write_text(json.dumps({"ids": ["a", "b"]}), encoding="utf-8")
    check("T18 unrecognized dict key RAISES (never a silent empty list)",
          _raises(pb.load_oracle_id_list, badkey))
    singular = tmp / "singular.json"
    singular.write_text(json.dumps({"oracle_id": "a"}), encoding="utf-8")
    check("T18 singular 'oracle_id' key RAISES (a near-miss shape)",
          _raises(pb.load_oracle_id_list, singular))
    badrow = tmp / "badrow.json"
    badrow.write_text(json.dumps([{"name": "no id"}]), encoding="utf-8")
    check("T18 row without oracle_id RAISES", _raises(pb.load_oracle_id_list, badrow))

    # --- format_edge_claim renders on BOTH paths ---
    conn = pb.connect_readonly(db)
    wl = [{"oracle_id": f"W{i}", "name": f"W{i}", "signal_strength": 10.0 - i}
          for i in range(4)]
    wres = pb.score_watchlist(conn, wl, "2026-01-01", 3, 4, 0.50, 1.00, 0)
    res = pb.compare_to_null(conn, wres, [f"R{i:02d}" for i in range(30)],
                             "2026-01-01", b_obvious=[f"O{i}" for i in range(3)],
                             window_days=3, r=200, seed=7, tolerance_days=0)
    txt = pb.format_edge_claim(res)
    for frag in ("EDGE CLAIM", "precision@k", "median uplift",
                 "vs B-random", "vs B-obvious", "percentile"):
        check(f"T18 edge render contains {frag!r}", frag in txt)
    # M15 GAP: the p50/p95 columns could be swapped in the rendered text while
    # the JSON stayed correct. p95 is the BAR, so mislabeling it in the
    # human-read output is exactly the number a reader would act on.
    n = res["null"]["median_uplift_null"]
    if n["p50"] != n["p95"]:
        row = [l for l in txt.splitlines() if "median uplift  " in l][0]
        i50, i95 = row.find(f"{n['p50']:.4f}"), row.find(f"{n['p95']:.4f}")
        check("T18 render puts null p50 BEFORE null p95 on the uplift row",
              i50 != -1 and i95 != -1 and i50 < i95, row.strip())
    else:
        check("T18 render p50/p95 order (skipped: equal on this fixture)", True)
    # The NULL-UNAVAILABLE path must still render the deltas and the note --
    # they are computed before the null is attempted, so an early return that
    # dropped them would be the same exists-but-does-not-bind-on-all-paths
    # defect the composition fix was for.
    res_u = pb.compare_to_null(conn, wres, ["R00"], "2026-01-01", b_obvious=[],
                               window_days=3, r=10, seed=7, tolerance_days=0)
    txt_u = pb.format_edge_claim(res_u)
    check("T18 unavailable-null path still renders the B-random delta",
          "NULL UNAVAILABLE" in txt_u and "vs B-random" in txt_u, txt_u[:120])
    check("T18 unavailable-null path still renders the b_obvious note",
          "b_obvious supplied but empty" in txt_u, txt_u[:200])

    # --- CLI mode=edge is actually wired ---
    wl_f = tmp / "cli_wl.json"
    wl_f.write_text(json.dumps({"watchlist": [
        {"oracle_id": f"W{i}", "name": f"W{i}", "revival_strength": 10.0 - i}
        for i in range(4)]}), encoding="utf-8")
    br_f = tmp / "cli_br.json"
    br_f.write_text(json.dumps([f"R{i:02d}" for i in range(30)]), encoding="utf-8")
    out_f = tmp / "cli_out.json"
    rc = pb.main(["--db", str(db), "--mode", "edge", "--t0", "2026-01-01",
                  "--window", "3", "--tolerance", "0", "--k", "4",
                  "--watchlist", str(wl_f), "--b-random", str(br_f),
                  "--r", "200", "--json-out", str(out_f)])
    check("T18 CLI --mode edge exits 0", rc == 0, str(rc))
    check("T18 CLI edge json-out exists", out_f.exists())
    payload = json.loads(out_f.read_text(encoding="utf-8"))
    # json-out must carry BOTH halves -- mode=watchlist persists the per-card
    # rows and drop census, and edge mode must not lose them.
    check("T18 CLI edge json-out carries the edge claim AND the watchlist rows",
          "edge" in payload and "watchlist" in payload
          and len(payload["watchlist"]["cards"]) == 4,
          str(sorted(payload)))
    check("T18 CLI edge percentile is present in the payload",
          payload["edge"]["percentile_vs_null"]["median_uplift"] is not None)
    # M16 GAP: --b-obvious was the one CLI path with no end-to-end test, so the
    # whole §5 B-obvious baseline could vanish from the artifact with rc=0. This
    # is the THIRD recurrence of the same shape (claimed-but-unwired), so it is
    # pinned at the CLI level, not just at compare_to_null.
    bo_f = tmp / "cli_bo.json"
    bo_f.write_text(json.dumps([f"O{i}" for i in range(3)]), encoding="utf-8")
    out2 = tmp / "cli_out2.json"
    rc2 = pb.main(["--db", str(db), "--mode", "edge", "--t0", "2026-01-01",
                   "--window", "3", "--tolerance", "0", "--k", "4",
                   "--watchlist", str(wl_f), "--b-random", str(br_f),
                   "--b-obvious", str(bo_f), "--r", "200",
                   "--json-out", str(out2)])
    pay2 = json.loads(out2.read_text(encoding="utf-8"))["edge"]
    check("T18 CLI --b-obvious is actually LOADED and scored", rc2 == 0
          and "b_obvious" in pay2["baselines"]
          and pay2["baselines"]["b_obvious"]["n_measurable"] == 3,
          str(sorted(pay2["baselines"])))
    # HAND: watchlist +120%, B-obvious +40% -> delta +0.80.
    check("T18 CLI --b-obvious produces the delta (not a silent None)",
          abs(pay2["median_uplift_vs_b_obvious"] - 0.80) < 1e-12,
          str(pay2["median_uplift_vs_b_obvious"]))
    # Missing required args must error, not half-run.
    # argparse raises SystemExit, which is a BaseException -- `_raises` catches
    # only Exception, so it would escape and kill the run rather than fail a check.
    def _exits(fn, *args):
        try:
            fn(*args)
            return False
        except BaseException:
            return True
    check("T18 CLI edge without --b-random errors",
          _exits(pb.main, ["--db", str(db), "--mode", "edge",
                           "--t0", "2026-01-01", "--watchlist", str(wl_f)]))
    conn.close()


# --------------------------------------------------------------------------
# T19 -- ppr_power_table_run.py: pool threading + derived provenance
# --------------------------------------------------------------------------
def t19_runner(tmp: Path) -> None:
    """
    The runner had NO test at all, so its pool-parameter threading and its
    derived-provenance logic were unpinned -- and every pool call site in this
    suite passed values byte-identical to the library defaults, so deleting the
    parameters entirely would have gone unnoticed. Uses NON-default values
    throughout, which is the whole point.
    """
    print("\nT19 -- runner: pool threading with NON-default values")
    import ppr_power_table_run as run

    # --- the loaders, on synthetic bulk ---
    dc = tmp / "default-cards.json"
    dc.write_text("[\n" + ",\n".join(json.dumps(c) for c in [
        # Same oracle_id, two printings -- min() must win, and the DIGITAL and
        # non-paper printings must be ignored as first-printing evidence.
        {"oracle_id": "x", "released_at": "2010-01-01", "games": ["paper"]},
        {"oracle_id": "x", "released_at": "2020-01-01", "games": ["paper"]},
        {"oracle_id": "y", "released_at": "1995-01-01", "games": ["mtgo"]},
        {"oracle_id": "y", "released_at": "2015-01-01", "games": ["paper"]},
        {"oracle_id": "z", "released_at": "1990-01-01", "games": ["paper"],
         "digital": True},
        {"oracle_id": "z", "released_at": "2018-01-01", "games": ["paper"]},
    ]) + "\n]\n", encoding="utf-8")
    first = run.load_first_printing(dc)
    check("T19 first-printing takes min() over paper printings",
          first["x"] == "2010-01-01", str(first.get("x")))
    check("T19 non-paper printings are ignored as first-printing evidence",
          first["y"] == "2015-01-01", str(first.get("y")))
    check("T19 digital printings are ignored as first-printing evidence",
          first["z"] == "2018-01-01", str(first.get("z")))

    oc = tmp / "oracle_cards.json"
    oc.write_text(json.dumps([
        {"oracle_id": "x", "legalities": {"commander": "legal"}},
        {"oracle_id": "y", "legalities": {"modern": "legal"}},
        {"oracle_id": "z", "legalities": {}}]), encoding="utf-8")
    legal = run.load_legalities(oc)
    check("T19 legalities load per oracle_id",
          legal["x"] == {"commander": "legal"} and legal["z"] == {},
          str(legal))

    # --- pool threading with NON-DEFAULT values (defaults: 3.00 / 730) ---
    db = tmp / "t19.sqlite"
    make_db(db, [("2026-01-10", "x", "X", 4.00),    # over a $3 ceiling, under $5
                 ("2026-01-10", "y", "Y", 0.50),
                 ("2026-01-10", "z", "Z", 0.50)])
    conn = pb.connect_readonly(db)
    graph = {"x", "y", "z"}
    # ceiling 5.00 (NOT the 3.00 default) admits x; commander-only excludes y.
    pool = pb.build_b_random_pool(conn, "2026-01-10", first, legal, graph,
                                  price_ceiling=5.00, min_age_days=365,
                                  formats=("commander",))
    check("T19 non-default price_ceiling binds (x at $4.00 admitted)",
          "x" in pool, str(pool))
    check("T19 non-default formats binds (modern-only y excluded under "
          "commander-only)", "y" not in pool, str(pool))
    check("T19 empty legalities still fails closed", "z" not in pool, str(pool))
    # Same call at the DEFAULT ceiling must exclude x -- proving the parameter
    # is what did the work, not a coincidence of the fixture.
    pool_default_ceiling = pb.build_b_random_pool(
        conn, "2026-01-10", first, legal, graph, price_ceiling=3.00,
        min_age_days=365, formats=("commander",))
    check("T19 default ceiling EXCLUDES x (so the parameter is load-bearing)",
          "x" not in pool_default_ceiling, str(pool_default_ceiling))
    # min_age_days binds: x first-printed 2010, so a 30-year floor excludes it.
    pool_old = pb.build_b_random_pool(conn, "2026-01-10", first, legal, graph,
                                      price_ceiling=5.00, min_age_days=365 * 30,
                                      formats=("commander",))
    check("T19 non-default min_age_days binds", "x" not in pool_old, str(pool_old))
    conn.close()

    # --- the RULE-1 flag is now RESOLVED, not merely disclosed -------------
    # Was: assert the disclosure text is present. Anthony ratified the manifest
    # on 2026-07-20, so the coupling is GONE and the runner must say so. The
    # actual decoupling is asserted structurally (by AST) in T20 -- this only
    # pins that the resolution is recorded where a reader will find it.
    src = Path(run.__file__).read_text(encoding="utf-8")
    check("T19 runner records the RULE-1 flag as RESOLVED",
          "RULE-1 FLAG RESOLVED" in src)
    check("T19 runner points at the manifest as the node source",
          "synergy_node_manifest.json" in src)
    # And the CLI must actually expose the pool parameters.
    for flag in ("--price-ceiling", "--min-age-days", "--formats"):
        check(f"T19 runner CLI exposes {flag}", flag in src)

    # E6 GAP: exposing a flag and THREADING it are different things -- and
    # "claimed but never wired" is the one defect that reached a commit message
    # unverified in this workstream. Testing build_b_random_pool directly cannot
    # catch an unthreaded main(). So drive main() itself and capture what it
    # actually passes, stubbing the heavy graph load and the power table.
    captured = {}
    real_pool, real_pt, real_graph = (pb.build_b_random_pool, pb.power_table,
                                      run.load_graph_nodes)
    try:
        run.load_graph_nodes = lambda root: {"x", "y", "z"}
        def _spy(conn, t0, first_, legal_, nodes, **kw):
            captured.update(kw)
            return ["x"]
        pb.build_b_random_pool = _spy
        pb.power_table = lambda conn, pool, t0, **kw: {
            "cells": [], "drop_census": {}, "pool_requested": len(pool),
            "pool_measurable": len(pool), "pool_dropped": 0, "seed": kw.get("seed"),
            "r": kw.get("r"), "drop_date": t0, "window_days": kw.get("window_days"),
            "tolerance_days": kw.get("tolerance_days"), "grid_rel": [],
            "grid_abs": [], "grid_k": [], "uplift_null_by_k": {},
            "uplift_null_note": "", "seed_note": "", "caveat": "",
            # SENTINEL span. The runner's provenance must read the archive facts
            # off the power table's own `archive` block -- the same block the
            # caveat is derived from -- so the two can never disagree. 4242 is
            # unreachable from this fixture archive, so a hardcoded literal or an
            # independent re-query would both fail here (D-2026-08-27-9).
            "archive": {"first_snapshot": "2020-01-01",
                        "last_snapshot": "2031-08-09",
                        "span_days": 4242, "snapshot_count": 77}}
        rc = run.main(["--root", str(tmp), "--db", "t19.sqlite",
                       "--t0", "2026-01-10", "--window", "3",
                       "--price-ceiling", "7.25", "--min-age-days", "111",
                       "--formats", "legacy,vintage",
                       "--json-out", str(tmp / "r.json"),
                       "--txt-out", str(tmp / "r.txt")])
        check("T19 runner main() exits 0", rc == 0, str(rc))
        # NON-DEFAULT values throughout, so passing the library defaults instead
        # would fail -- which is exactly what an unthreaded main() would do.
        check("T19 main() THREADS --price-ceiling into the pool builder",
              captured.get("price_ceiling") == 7.25, str(captured.get("price_ceiling")))
        check("T19 main() THREADS --min-age-days into the pool builder",
              captured.get("min_age_days") == 111, str(captured.get("min_age_days")))
        check("T19 main() THREADS --formats into the pool builder",
              captured.get("formats") == ("legacy", "vintage"),
              str(captured.get("formats")))
        # M28: whitespace and empty entries must be stripped -- " vintage"
        # matches no format name and would silently shrink the pool.
        captured.clear()
        run.main(["--root", str(tmp), "--db", "t19.sqlite", "--t0", "2026-01-10",
                  "--window", "3", "--formats", "legacy, vintage ,,",
                  "--json-out", str(tmp / "r2.json"),
                  "--txt-out", str(tmp / "r2.txt")])
        check("T19 --formats strips whitespace and drops empty entries",
              captured.get("formats") == ("legacy", "vintage"),
              str(captured.get("formats")))
        # Provenance must be DERIVED from those values, not hardcoded prose.
        prov = json.loads((tmp / "r.json").read_text(encoding="utf-8"))["provenance"]
        check("T19 provenance records the ACTUAL pool parameters",
              prov["price_ceiling"] == 7.25 and prov["min_age_days"] == 111
              and prov["formats"] == ["legacy", "vintage"], str(prov))
        check("T19 provenance pool_definition is derived, not hardcoded prose",
              "$7.25" in prov["pool_definition"]
              and "111d" in prov["pool_definition"]
              and "legacy|vintage" in prov["pool_definition"],
              prov["pool_definition"])
        # §1b. `archive_span_days` was the literal `4` and it shipped inside the
        # committed R2 artifact while the archive spanned 42 days, next to a
        # caveat saying the table supports no verdict. It must now be DERIVED --
        # from the power table's own archive block, so the provenance line and
        # the caveat cannot disagree about the same archive.
        check("T19 provenance archive_span_days is DERIVED from the power "
              "table's archive block (sentinel 4242, not a hardcoded 4)",
              prov["archive_span_days"] == 4242, str(prov.get("archive_span_days")))
        check("T19 provenance carries the archive endpoints and snapshot count",
              prov["archive_first_snapshot"] == "2020-01-01"
              and prov["archive_last_snapshot"] == "2031-08-09"
              and prov["archive_snapshot_count"] == 77,
              str({k: v for k, v in prov.items() if k.startswith("archive")}))
    finally:
        pb.build_b_random_pool, pb.power_table = real_pool, real_pt
        run.load_graph_nodes = real_graph


# --------------------------------------------------------------------------
# T20 -- synergy node manifest refactor (Rule-1 resolution, 2026-07-20)
# --------------------------------------------------------------------------
def t20_node_manifest(tmp: Path) -> None:
    """
    The B-random pool's graph-node filter used to come from unpickling 24
    sealed, gitignored `synergy_graph_*.pkl` -- which coupled the price track to
    the sealed substrate, broke if `NodeData` changed shape, and could not work
    from a clean clone at all. It now reads a committed manifest.

    These checks are SYNTHETIC-ONLY (no live archive, per §7). The live-data
    parity numbers (15,793 / 23,453) live in tests/test_ppr_manifest_parity.py,
    which is a separate gate precisely so this suite keeps its no-live-archive
    property -- verified at runtime by T13.
    """
    print("\nT20 -- node manifest: decoupling, toggle, fail-loud, hygiene")
    import ast as _ast
    import export_synergy_node_manifest as ex

    root = Path(pb.__file__).resolve().parent

    # --- DECOUPLING, by AST rather than string-grep -------------------------
    # A grep would be fooled by prose (the runner's docstring legitimately
    # DESCRIBES the removed coupling) and by a rename. Parsing means we assert
    # about executable code only.
    def _coupling(path: Path) -> dict:
        tree = _ast.parse(path.read_text(encoding="utf-8"))
        found = {"import_synergy": False, "sys_path_mutation": False,
                 "main_ns_mutation": False, "pickle_load": False}
        # Resolve aliases FIRST: `import sys as _s` then `_s.path.insert(...)`
        # is the same mutation, and a check keyed on the literal name `sys`
        # misses it -- N15 survived the first sweep for exactly this reason.
        sys_aliases, pickle_aliases = {"sys"}, {"pickle"}
        for node in _ast.walk(tree):
            if isinstance(node, _ast.Import):
                for al in node.names:
                    if al.name == "sys":
                        sys_aliases.add(al.asname or "sys")
                    if al.name == "pickle":
                        pickle_aliases.add(al.asname or "pickle")
        for node in _ast.walk(tree):
            if isinstance(node, _ast.Import):
                if any(al.name.split(".")[0] == "synergy_graph"
                       for al in node.names):
                    found["import_synergy"] = True
            if isinstance(node, _ast.ImportFrom):
                if (node.module or "").split(".")[0] == "synergy_graph":
                    found["import_synergy"] = True
            # sys.path.insert/append(...)
            if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Attribute):
                f = node.func
                if (f.attr in ("insert", "append", "extend")
                        and isinstance(f.value, _ast.Attribute)
                        and f.value.attr == "path"
                        and isinstance(f.value.value, _ast.Name)
                        and f.value.value.id in sys_aliases):
                    found["sys_path_mutation"] = True
                if f.attr in ("load", "loads") and isinstance(f.value, _ast.Name) \
                        and f.value.id in pickle_aliases:
                    found["pickle_load"] = True
            # Whole-slot rebinding: `sys.path = [...]` / `sys.path += [...]`
            if isinstance(node, (_ast.Assign, _ast.AugAssign)):
                _tg = (node.targets if isinstance(node, _ast.Assign)
                       else [node.target])
                for _t in _tg:
                    if (isinstance(_t, _ast.Attribute) and _t.attr == "path"
                            and isinstance(_t.value, _ast.Name)
                            and _t.value.id in sys_aliases):
                        found["sys_path_mutation"] = True
            # sys.modules["__main__"].X = ...
            if isinstance(node, _ast.Assign):
                for t in node.targets:
                    if isinstance(t, _ast.Attribute) and isinstance(t.value, _ast.Subscript):
                        sub = t.value
                        if (isinstance(sub.value, _ast.Attribute)
                                and sub.value.attr == "modules"):
                            found["main_ns_mutation"] = True
        return found

    for name in ("ppr_power_table_run.py", "ppr_backtest.py"):
        c = _coupling(root / name)
        check(f"T20 {name} does NOT import synergy_graph", not c["import_synergy"])
        check(f"T20 {name} does NOT mutate sys.path", not c["sys_path_mutation"])
        check(f"T20 {name} does NOT mutate the __main__ namespace",
              not c["main_ns_mutation"])
        check(f"T20 {name} does NOT unpickle", not c["pickle_load"])
    # The generator is the ONE place the sealed read is allowed -- assert it is
    # actually there, so the exemption stays deliberate rather than drifting.
    gen = _coupling(root / "export_synergy_node_manifest.py")
    check("T20 the generator DOES hold the sanctioned sealed import",
          gen["import_synergy"] and gen["pickle_load"])

    # The detector must itself be non-vacuous: hand it a file that DOES couple,
    # including via an ALIAS, and confirm every arm fires. A broken detector
    # would otherwise pass every decoupling assertion above for free.
    probe = tmp / "coupled_probe.py"
    probe.write_text(
        "import sys as _s\n"
        "import pickle as _pk\n"
        "import synergy_graph\n"
        "_s.path.insert(0, '.')\n"
        "_s.modules['__main__'].NodeData = synergy_graph.NodeData\n"
        "_pk.load(open('x','rb'))\n", encoding="utf-8")
    pc = _coupling(probe)
    check("T20 the AST detector fires on ALL four couplings, even aliased",
          all(pc.values()), str(pc))
    # The detector has TWO sys.path arms -- call-based (.insert/.append) and
    # whole-slot rebinding (`sys.path = [...]` / `+=`). The probe above only
    # exercises the first, so the second could be neutered with nothing failing
    # (the validator found exactly that). Probe each rebinding form separately.
    for lbl, body in (
            ("assign", "import sys\nsys.path = ['.']\n"),
            ("augassign", "import sys\nsys.path += ['.']\n"),
            ("aliased-assign", "import sys as _q\n_q.path = ['.']\n")):
        pr = tmp / f"probe_{lbl}.py"
        pr.write_text(body, encoding="utf-8")
        check(f"T20 detector catches sys.path whole-slot rebinding ({lbl})",
              _coupling(pr)["sys_path_mutation"], lbl)
    # ...and must NOT false-positive on an innocuous READ of sys.path.
    clean = tmp / "probe_clean.py"
    clean.write_text("import sys\nprint(len(sys.path))\n", encoding="utf-8")
    check("T20 detector does NOT fire on a mere sys.path READ",
          not _coupling(clean)["sys_path_mutation"])

    # The runner imports the GENERATOR module. That is safe only while the
    # generator's sealed import stays FUNCTION-SCOPED -- hoisted to module
    # scope, importing the runner would transitively import synergy_graph and
    # the decoupling would silently regress.
    gtree = _ast.parse((root / "export_synergy_node_manifest.py")
                       .read_text(encoding="utf-8"))
    module_level = set()
    for n in gtree.body:                      # top level only, NOT walk()
        if isinstance(n, _ast.Import):
            module_level |= {al.name.split(".")[0] for al in n.names}
        if isinstance(n, _ast.ImportFrom):
            module_level.add((n.module or "").split(".")[0])
    check("T20 generator's sealed import is FUNCTION-SCOPED, not module-level "
          "(else importing the runner would re-couple transitively)",
          "synergy_graph" not in module_level, str(sorted(module_level)))

    # --- GENERATOR ASSEMBLY (unit-testable without the gitignored .pkl) ------
    # A well-formed COMMITTED manifest cannot catch a generator that would emit
    # a bad one on the next run, so assemble_manifest is tested directly.
    asm = ex.assemble_manifest({"zzz", "aaa", "mmm"},
                               {"g_b.pkl": 2, "g_a.pkl": 3})
    check("T20 assemble_manifest SORTS the oracle_ids",
          asm["oracle_ids"] == ["aaa", "mmm", "zzz"], str(asm["oracle_ids"]))
    check("T20 assemble_manifest node_count matches the list",
          asm["node_count"] == 3, str(asm["node_count"]))
    check("T20 assemble_manifest sorts the per-graph provenance too",
          list(asm["source_graph_node_counts"]) == ["g_a.pkl", "g_b.pkl"],
          str(list(asm["source_graph_node_counts"])))
    check("T20 assemble_manifest records the graph count",
          asm["source_graph_count"] == 2, str(asm["source_graph_count"]))
    rt, rt2 = tmp / "rt.json", tmp / "rt2.json"
    ex.write_manifest(asm, rt)
    check("T20 manifest round-trips through write/load unchanged",
          ex.load_manifest(rt) == {"aaa", "mmm", "zzz"})
    # Byte-stability: the same node set must serialize identically regardless
    # of the set's iteration order -- that is what makes the manifest diffable.
    ex.write_manifest(ex.assemble_manifest({"mmm", "aaa", "zzz"},
                                           {"g_a.pkl": 3, "g_b.pkl": 2}), rt2)
    check("T20 same node set -> BYTE-IDENTICAL manifest (iteration order moot)",
          rt.read_bytes() == rt2.read_bytes())

    # --- --check STALENESS LOGIC -------------------------------------------
    # `main(--check)` needs the gitignored .pkl, so the comparison it performs
    # had ZERO regression coverage while it lived inline -- the provenance
    # comparison could have been deleted with nothing failing. It is now a pure
    # function, pinned here. ("The feature works but nothing pins it" is the
    # same class of gap as the wiring misses earlier on this branch.)
    live = ex.assemble_manifest({"a", "b"}, {"g1.pkl": 1, "g2.pkl": 2})
    check("T20 compare_manifests: identical -> no problems",
          ex.compare_manifests(json.loads(json.dumps(live)), live) == [])
    stale_nodes = json.loads(json.dumps(live))
    stale_nodes["oracle_ids"] = ["a"]
    check("T20 compare_manifests catches a stale NODE SET",
          any("node set differs" in x
              for x in ex.compare_manifests(stale_nodes, live)))
    # SAME SIZE, different members -- the case a len()-based comparison misses
    # entirely. Without this, swapping set-equality for a count check passes.
    swapped = json.loads(json.dumps(live))
    swapped["oracle_ids"] = ["a", "zzz"]        # same length as live's {"a","b"}
    sw = ex.compare_manifests(swapped, live)
    check("T20 compare_manifests catches SAME-SIZE membership drift "
          "(a count check would miss it)",
          any("node set differs" in x and "only_in_committed=1" in x
              for x in sw), str(sw))
    # THE case node-set comparison alone misses: a graph is added whose nodes
    # are already in the union, so the set is unchanged but provenance is stale.
    stale_prov = json.loads(json.dumps(live))
    stale_prov["source_graph_count"] = 3
    stale_prov["source_graph_node_counts"] = {"g1.pkl": 1, "g2.pkl": 2,
                                              "g3.pkl": 1}
    probs = ex.compare_manifests(stale_prov, live)
    check("T20 compare_manifests catches stale PROVENANCE with an identical "
          "node set (the case a set-only check misses)",
          any("source_graph_count" in x for x in probs)
          and any("source_graph_node_counts" in x for x in probs), str(probs))
    check("T20 the staleness message says WHAT differs, not just THAT it does",
          any("g3.pkl" in x for x in probs), str(probs))
    # ...in BOTH directions. The fixture above puts the extra graph in the
    # COMMITTED doc, so it exercises only the "removed" branch; the "added"
    # branch (a graph present live but not in the manifest -- i.e. the manifest
    # is stale because a graph was ADDED) needs its own case.
    live_more = ex.assemble_manifest({"a", "b"},
                                     {"g1.pkl": 1, "g2.pkl": 2, "g4.pkl": 1})
    probs_added = ex.compare_manifests(json.loads(json.dumps(live)), live_more)
    check("T20 staleness message names a graph ADDED live (not just removed)",
          any("added" in x and "g4.pkl" in x for x in probs_added),
          str(probs_added))
    # And a count change must be reported with both values.
    probs_chg = ex.compare_manifests(
        {**json.loads(json.dumps(live)),
         "source_graph_node_counts": {"g1.pkl": 1, "g2.pkl": 7}}, live)
    check("T20 staleness message reports a count change as old->new",
          any("g2.pkl 7->2" in x for x in probs_chg), str(probs_chg))
    changed = json.loads(json.dumps(live))
    changed["source_graph_node_counts"] = {"g1.pkl": 99, "g2.pkl": 2}
    # NOTE the assertion is on the ARROW form with a FIXED direction. The
    # earlier `"1->99" or "99"` version was not self-satisfying as I first
    # described it (neutering the branch yields "contents differ", which
    # contains no "99", so it would have been caught) -- its real weakness was
    # DIRECTION-BLINDNESS: reversing the arrow to "1->99" satisfied the old
    # disjunct and survived. Correcting the record here since the fix was right
    # for the wrong stated reason.
    check("T20 compare_manifests catches a changed per-graph node count",
          any("g1.pkl 99->1" in x for x in ex.compare_manifests(changed, live)),
          str(ex.compare_manifests(changed, live)))

    # D2: node_count must participate in the comparison, or --check prints
    # "provenance consistent" for a document load_manifest hard-fails on.
    nc_stale = json.loads(json.dumps(live))
    nc_stale["node_count"] = 99999
    check("T20 compare_manifests catches a stale node_count",
          any("node_count" in x
              for x in ex.compare_manifests(nc_stale, live)),
          str(ex.compare_manifests(nc_stale, live)))
    # ...but that input is REJECTED BY THE LOADER first, so it is not reachable
    # through --check. The reachable case is an ABSENT node_count, which the
    # loader tolerates (the checksum is optional) and only this comparison
    # catches. Testing only the unreachable one would leave the live branch
    # unexercised.
    nc_absent = json.loads(json.dumps(live))
    del nc_absent["node_count"]
    check("T20 compare_manifests catches an ABSENT node_count "
          "(the case actually reachable through --check)",
          any("node_count" in x
              for x in ex.compare_manifests(nc_absent, live)),
          str(ex.compare_manifests(nc_absent, live)))
    check("T20 an absent node_count still LOADS (checksum is optional)",
          isinstance(ex.compare_manifests(nc_absent, live), list))
    # schema drift must be caught too -- a v1 manifest against a v2 generator
    # would otherwise report "provenance consistent".
    sch = json.loads(json.dumps(live))
    sch["schema"] = "synergy_node_manifest/v0"
    check("T20 compare_manifests catches SCHEMA drift",
          any("schema" in x for x in ex.compare_manifests(sch, live)),
          str(ex.compare_manifests(sch, live)))

    # D3: the checksum must count DISTINCT ids -- the loader returns a set, so a
    # duplicate-bearing manifest would otherwise pass and deliver a smaller
    # pool than it declares. Hand-editing is how duplicates arrive.
    dup = tmp / "dup.json"
    dup.write_text(json.dumps({"oracle_ids": ["a", "a", "b"], "node_count": 3}),
                   encoding="utf-8")
    check("T20 duplicate oracle_ids fail the node_count checksum",
          _raises(ex.load_manifest, dup))

    # D1: --check must validate the COMMITTED manifest through the same guards
    # as the runner. Extracting compare_manifests originally replaced that with
    # a raw json.loads, silently undoing the fail-loud fix ON THIS PATH ONLY --
    # a regression introduced while closing a different finding.
    # Drive main(--check) ITSELF, not just the reader -- the regression was
    # precisely that --check stopped routing through the guards while the
    # reader kept them. build_manifest is stubbed so this needs no .pkl.
    import io as _io, contextlib
    real_build = ex.build_manifest
    try:
        ex.build_manifest = lambda root: ex.assemble_manifest(
            {"a", "b"}, {"g1.pkl": 1, "g2.pkl": 2})
        for bad_name, raw in (("corrupt", '{"oracle_ids": ['),
                              ("rootlist", '["a","b"]'),
                              ("strcount", '{"oracle_ids":["a"],"node_count":"9"}')):
            d = tmp / f"chkdir_{bad_name}"
            d.mkdir(exist_ok=True)
            (d / ex.MANIFEST_NAME).write_text(raw, encoding="utf-8")
            buf = _io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    rc = ex.main(["--root", str(d), "--check"])
                crashed = None
            except Exception as e:                      # must NOT escape bare
                rc, crashed = None, f"{type(e).__name__}: {e}"
            out = buf.getvalue()
            check(f"T20 --check FAILS CLEANLY on a malformed manifest ({bad_name})",
                  crashed is None and rc == 1 and "CHECK FAIL" in out,
                  str(crashed or f"rc={rc}"))
            check(f"T20 --check names the generator ({bad_name})",
                  "export_synergy_node_manifest.py" in out, out.strip()[:90])
            # The DIAGNOSIS must be specific. Swallowing the parse failure and
            # falling through to the comparison also yields rc=1, but reports
            # "node set differs" for what is actually an unreadable file --
            # a correct verdict reached by a misleading route, which is the
            # misdiagnosis pattern already flagged on this module.
            check(f"T20 --check diagnoses it as UNUSABLE, not as drift "
                  f"({bad_name})",
                  "unusable" in out.lower() and "node set differs" not in out,
                  out.strip()[:90])
        # A MISSING manifest must be reported without doing the sealed read at
        # all -- unpickling 24 graphs just to say "file not found" makes --check
        # unusable in exactly the clean-clone case the manifest exists for.
        # build_manifest is stubbed to RAISE, so reaching it fails the test.
        empty_dir = tmp / "chkdir_missing"
        empty_dir.mkdir(exist_ok=True)
        def _boom(root):
            raise AssertionError("build_manifest must NOT run for a missing "
                                 "manifest (that is the sealed read)")
        ex.build_manifest = _boom
        buf = _io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_missing = ex.main(["--root", str(empty_dir), "--check"])
            ok_missing = rc_missing == 1 and "does not exist" in buf.getvalue()
        except AssertionError as e:
            ok_missing = False
            buf.write(str(e))
        check("T20 --check reports a missing manifest WITHOUT the sealed read",
              ok_missing, buf.getvalue().strip()[:100])
        ex.build_manifest = lambda root: ex.assemble_manifest(
            {"a", "b"}, {"g1.pkl": 1, "g2.pkl": 2})

        # ...and a CONSISTENT manifest must still pass, or the guard would be
        # trivially satisfiable by failing everything.
        good = tmp / "chkdir_good"
        good.mkdir(exist_ok=True)
        ex.write_manifest(ex.assemble_manifest({"a", "b"},
                                               {"g1.pkl": 1, "g2.pkl": 2}),
                          good / ex.MANIFEST_NAME)
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_ok = ex.main(["--root", str(good), "--check"])
        check("T20 --check PASSES on a consistent manifest (guard not trivial)",
              rc_ok == 0 and "CHECK PASS" in buf.getvalue(),
              buf.getvalue().strip()[:90])
    finally:
        ex.build_manifest = real_build
    check("T20 load_manifest is a thin wrapper over the validated doc loader",
          ex.load_manifest(rt) == set(ex.load_manifest_doc(rt)["oracle_ids"]))

    # The live-data parity gate is a SEPARATE file, so nothing in this suite
    # would notice it being deleted -- and it is the only automated tripwire for
    # a stale manifest. Assert it exists and still targets the DoD numbers.
    parity = Path(__file__).resolve().parent / "test_ppr_manifest_parity.py"
    check("T20 the companion live-parity gate still exists", parity.exists(),
          str(parity))
    ptxt = parity.read_text(encoding="utf-8") if parity.exists() else ""
    check("T20 the parity gate still pins the DoD pool numbers",
          "15793" in ptxt and "23453" in ptxt and "20757" in ptxt)
    check("T20 the parity gate distinguishes SKIPPED from verified",
          "PASS (INCOMPLETE)" in ptxt)

    # --- MANIFEST HYGIENE ---------------------------------------------------
    man_path = root / ex.MANIFEST_NAME
    check("T20 manifest exists at the repo root", man_path.exists(), str(man_path))
    man = json.loads(man_path.read_text(encoding="utf-8"))
    ids = man["oracle_ids"]
    check("T20 manifest oracle_ids are SORTED (diffable, byte-stable)",
          ids == sorted(ids))
    check("T20 manifest oracle_ids are unique", len(ids) == len(set(ids)))
    check("T20 manifest node_count matches the list length",
          man["node_count"] == len(ids), f"{man['node_count']} vs {len(ids)}")
    check("T20 manifest carries provenance (graph count + per-graph counts)",
          man["source_graph_count"] == len(man["source_graph_node_counts"])
          and man["source_graph_count"] > 0,
          str(man["source_graph_count"]))
    # Per-graph counts must be consistent with the union: the union cannot be
    # larger than the sum, nor smaller than the biggest single graph.
    counts = list(man["source_graph_node_counts"].values())
    check("T20 union size is bounded by the per-graph counts (max <= n <= sum)",
          max(counts) <= man["node_count"] <= sum(counts),
          f"max={max(counts)} n={man['node_count']} sum={sum(counts)}")
    # The manifest MUST be committed -- the whole point is a clean-clone rebuild.
    tracked = os.popen(
        f'git -C "{root}" ls-files --error-unmatch {ex.MANIFEST_NAME} 2>&1').read()
    check("T20 manifest is COMMITTED (not gitignored) so a clean clone rebuilds",
          ex.MANIFEST_NAME in tracked and "did not match" not in tracked,
          tracked.strip()[:120])

    # --- FAIL LOUD ----------------------------------------------------------
    missing = tmp / "nope.json"
    check("T20 missing manifest RAISES (never a silent empty pool)",
          _raises(ex.load_manifest, missing))
    try:
        ex.load_manifest(missing)
    except FileNotFoundError as e:
        check("T20 the error names the generator to run",
              "export_synergy_node_manifest.py" in str(e), str(e)[:100])
    for bad_name, payload in (("empty.json", {"oracle_ids": []}),
                              ("nolist.json", {"oracle_ids": "abc"}),
                              ("nokey.json", {"nodes": ["a"]}),
                              # Non-string ids: a well-formed NON-EMPTY list that
                              # matches no oracle_id, so the filter would yield a
                              # silent EMPTY pool through the guarded path.
                              ("intids.json", {"oracle_ids": [1, 2, 3]}),
                              # node_count used as a checksum, not decoration.
                              ("badcount.json", {"oracle_ids": ["a"],
                                                 "node_count": 99999}),
                              # A STRING node_count must not FAIL OPEN --
                              # isinstance(x, int) alone would skip the checksum.
                              ("strcount.json", {"oracle_ids": ["a"],
                                                 "node_count": "99"}),
                              ("boolcount.json", {"oracle_ids": ["a"],
                                                  "node_count": True})):
        bad = tmp / bad_name
        bad.write_text(json.dumps(payload), encoding="utf-8")
        check(f"T20 malformed manifest RAISES ({bad_name})",
              _raises(ex.load_manifest, bad))
    # The brief says MISSING *or UNREADABLE* must fail loud NAMING the
    # generator. Unwrapped, these raise bare JSONDecodeError/AttributeError --
    # crashes with no hint which file matters or how to fix it.
    for bad_name, raw in (("corrupt.json", '{"oracle_ids": ['),
                          ("rootlist.json", '["a","b"]')):
        bad = tmp / bad_name
        bad.write_text(raw, encoding="utf-8")
        check(f"T20 unreadable manifest RAISES ({bad_name})",
              _raises(ex.load_manifest, bad))
        try:
            ex.load_manifest(bad)
        except Exception as e:
            check(f"T20 ...and the error names the generator ({bad_name})",
                  "export_synergy_node_manifest.py" in str(e), str(e)[:90])

    # --- TOGGLE, on synthetic fixtures --------------------------------------
    db = tmp / "t20.sqlite"
    make_db(db, [("2026-01-10", "IN1", "In1", 0.50),
                 ("2026-01-10", "IN2", "In2", 0.50),
                 ("2026-01-10", "OUT", "OffGraph", 0.50),   # eligible but off-graph
                 ("2026-01-10", "EXP", "Expensive", 9.00)])
    conn = pb.connect_readonly(db)
    legal = {k: {"commander": "legal"} for k in ("IN1", "IN2", "OUT", "EXP")}
    first = {k: "1995-01-01" for k in ("IN1", "IN2", "OUT", "EXP")}
    nodes = {"IN1", "IN2", "EXP"}          # OUT deliberately absent
    on = pb.build_b_random_pool(conn, "2026-01-10", first, legal, nodes,
                                price_ceiling=3.00, min_age_days=730,
                                graph_filter=True)
    off = pb.build_b_random_pool(conn, "2026-01-10", first, legal, nodes,
                                 price_ceiling=3.00, min_age_days=730,
                                 graph_filter=False)
    # HAND: EXP is excluded by price either way. With the filter ON, OUT is
    # excluded too; with it OFF, OUT joins -- so OFF is a strict superset.
    check("T20 graph_filter=True excludes the off-graph card",
          on == ["IN1", "IN2"], str(on))
    check("T20 graph_filter=False admits it (strict superset)",
          off == ["IN1", "IN2", "OUT"] and set(on) < set(off), str(off))
    check("T20 the toggle is the ONLY difference (price filter still applies)",
          "EXP" not in off)
    # With the filter OFF the node set is irrelevant -- passing None must work,
    # so a caller without a manifest can still build the unrestricted pool.
    off_none = pb.build_b_random_pool(conn, "2026-01-10", first, legal, None,
                                      price_ceiling=3.00, min_age_days=730,
                                      graph_filter=False)
    check("T20 graph_filter=False works with graph_nodes=None (no manifest needed)",
          off_none == off, str(off_none))
    # ...but with the filter ON an absent/empty node set must RAISE rather than
    # silently yield an empty pool, which would make every null a null over
    # nothing.
    check("T20 graph_filter=True with None RAISES",
          _raises(pb.build_b_random_pool, conn, "2026-01-10", first, legal, None))
    check("T20 graph_filter=True with an EMPTY set RAISES",
          _raises(pb.build_b_random_pool, conn, "2026-01-10", first, legal, set()))
    conn.close()

    # --- RUNNER THREADS THE TOGGLE (caller level, not just the function) ----
    import ppr_power_table_run as run
    src = (root / "ppr_power_table_run.py").read_text(encoding="utf-8")
    for flag in ("--graph-filter", "--no-graph-filter"):
        check(f"T20 runner CLI exposes {flag}", flag in src)
    captured = {}
    real_pool, real_pt, real_nodes = (pb.build_b_random_pool, pb.power_table,
                                      run.load_graph_nodes)
    try:
        def _spy(conn_, t0, first_, legal_, nodes_, **kw):
            captured["nodes"] = nodes_
            captured.update(kw)
            return ["IN1"]
        pb.build_b_random_pool = _spy
        pb.power_table = lambda conn_, pool, t0, **kw: {
            "cells": [], "drop_census": {}, "pool_requested": len(pool),
            "pool_measurable": len(pool), "pool_dropped": 0, "seed": kw.get("seed"),
            "r": kw.get("r"), "drop_date": t0, "window_days": kw.get("window_days"),
            "tolerance_days": kw.get("tolerance_days"), "grid_rel": [],
            "grid_abs": [], "grid_k": [], "uplift_null_by_k": {},
            "uplift_null_note": "", "seed_note": "", "caveat": "",
            # SENTINEL span. The runner's provenance must read the archive facts
            # off the power table's own `archive` block -- the same block the
            # caveat is derived from -- so the two can never disagree. 4242 is
            # unreachable from this fixture archive, so a hardcoded literal or an
            # independent re-query would both fail here (D-2026-08-27-9).
            "archive": {"first_snapshot": "2020-01-01",
                        "last_snapshot": "2031-08-09",
                        "span_days": 4242, "snapshot_count": 77}}
        # Synthetic bulk so the runner's loaders have something to read.
        (tmp / "default-cards.json").write_text(
            "[\n" + json.dumps({"oracle_id": "IN1", "released_at": "1995-01-01",
                                "games": ["paper"]}) + "\n]\n", encoding="utf-8")
        (tmp / "oracle_cards.json").write_text(
            json.dumps([{"oracle_id": "IN1",
                         "legalities": {"commander": "legal"}}]), encoding="utf-8")
        (tmp / "synergy_node_manifest.json").write_text(
            json.dumps({"oracle_ids": ["IN1", "IN2"]}), encoding="utf-8")
        run.main(["--root", str(tmp), "--db", "t20.sqlite", "--t0", "2026-01-10",
                  "--window", "3", "--json-out", str(tmp / "a.json"),
                  "--txt-out", str(tmp / "a.txt")])
        check("T20 runner default loads the manifest and passes graph_filter=True",
              captured.get("graph_filter") is True
              and captured.get("nodes") == {"IN1", "IN2"},
              f"{captured.get('graph_filter')} {captured.get('nodes')}")
        prov = json.loads((tmp / "a.json").read_text(encoding="utf-8"))["provenance"]
        check("T20 provenance records graph_filter + node_source",
              prov["graph_filter"] is True
              and prov["node_source"] == "synergy_node_manifest.json", str(prov))
        # --no-graph-filter must not even LOAD the manifest -- delete it first,
        # so a run that still required it would fail rather than pass quietly.
        (tmp / "synergy_node_manifest.json").unlink()
        captured.clear()
        run.main(["--root", str(tmp), "--db", "t20.sqlite", "--t0", "2026-01-10",
                  "--window", "3", "--no-graph-filter",
                  "--json-out", str(tmp / "b.json"),
                  "--txt-out", str(tmp / "b.txt")])
        check("T20 --no-graph-filter runs with the manifest ABSENT",
              captured.get("graph_filter") is False
              and captured.get("nodes") is None,
              f"{captured.get('graph_filter')} {captured.get('nodes')}")
        prov_b = json.loads((tmp / "b.json").read_text(encoding="utf-8"))["provenance"]
        check("T20 provenance records the filter being OFF",
              prov_b["graph_filter"] is False
              and "no graph-node filter" in prov_b["pool_definition"].lower(),
              str(prov_b["pool_definition"]))
        # M13: node_source was unasserted on the OFF path, so a hardcoded value
        # would falsely name the manifest on a run that never loaded it --
        # leaving the artifact self-contradictory about its own provenance.
        check("T20 provenance does NOT claim the manifest when the filter is OFF",
              prov_b["node_source"] != "synergy_node_manifest.json"
              and "none" in prov_b["node_source"].lower(),
              str(prov_b["node_source"]))
    finally:
        pb.build_b_random_pool, pb.power_table = real_pool, real_pt
        run.load_graph_nodes = real_nodes


# --------------------------------------------------------------------------
# T21 -- §1a the p0-floor grid (R2 reproducibility brief, D-2026-08-27-8)
# --------------------------------------------------------------------------
def t21_p0_floor_grid(tmp: Path) -> None:
    """
    The floor grid is the block the pre-registration's PRIMARY bar is frozen
    off, and until now it was computed out-of-band by uncommitted helpers in
    both R2 runs. Every number below is hand-computed in the comment beside it.

    The load-bearing behaviour is the INVERSION -- a floor RAISES nullHit --
    because that is the result a reader is most likely to "fix". So it is
    asserted directionally on a fixture where the arithmetic is visible, not
    merely smoke-tested.
    """
    print("\nT21 -- §1a p0-floor grid: math, inversion, wiring, note")

    # HAND-AUTHORED measurable deltas. p0_floor_grid is PURE -- it takes the
    # already-computed delta dicts, so no sqlite is needed to pin its math.
    #   A  0.10 -> 0.40   abs +0.30   pct +300%
    #   B  1.00 -> 2.00   abs +1.00   pct +100%
    #   C  0.05 -> 0.05   abs  0.00   pct    0%
    #   D  0.60 -> 0.60   abs  0.00   pct    0%
    #   E  0.50 -> 0.80   abs +0.30   pct  +60%   <- sits EXACTLY on the $0.50 floor
    base = [
        {"oracle_id": "A", "t0_price": 0.10, "abs_change": 0.30, "pct_change": 3.00},
        {"oracle_id": "B", "t0_price": 1.00, "abs_change": 1.00, "pct_change": 1.00},
        {"oracle_id": "C", "t0_price": 0.05, "abs_change": 0.00, "pct_change": 0.00},
        {"oracle_id": "D", "t0_price": 0.60, "abs_change": 0.00, "pct_change": 0.00},
        {"oracle_id": "E", "t0_price": 0.50, "abs_change": 0.30, "pct_change": 0.60},
    ]
    grid = pb.p0_floor_grid(base)
    cell = {(c["p0_floor"], c["rel_threshold"], c["abs_floor"]): c for c in grid}

    check("T21 grid is floors x bars, one row each",
          len(grid) == len(pb.POWER_GRID_P0_FLOORS) * len(pb.POWER_GRID_FLOOR_BARS),
          f"{len(grid)} rows")

    # --- 100% ^ $0.50, no floor -------------------------------------------
    # A: pct 300% >= 100% but abs $0.30 < $0.50 -> MISS (the penny-stock trap)
    # B: pct 100% >= 100% and abs $1.00 >= $0.50 -> HIT
    # C, D: no move -> MISS.  E: pct 60% < 100% -> MISS
    # => pool 5, hits 1, nullHit = 1/5 = 0.20
    c = cell[(None, 1.00, 0.50)]
    check("T21 unfloored 100%^$0.50: pool 5, hits 1, rate 0.20",
          c["pool_n"] == 5 and c["hits"] == 1 and abs(c["null_hit_rate"] - 0.20) < 1e-12,
          str(c))

    # --- THE INVERSION: same bar, $0.50 floor -----------------------------
    # Sub-pool at t0 >= $0.50 is {B 1.00, D 0.60, E 0.50} = 3 cards. A ($0.10)
    # and C ($0.05) leave -- and NEITHER could ever have cleared a $0.50 ABS leg
    # on a bare-threshold move (they needed t0 >= 0.50/1.00 = $0.50). Hits still
    # 1 (B). nullHit = 1/3 = 0.3333 -- HIGHER than the unfloored 0.20.
    cf = cell[(0.50, 1.00, 0.50)]
    check("T21 $0.50-floored 100%^$0.50: pool 3, hits 1, rate 1/3",
          cf["pool_n"] == 3 and cf["hits"] == 1
          and abs(cf["null_hit_rate"] - 1 / 3) < 1e-12, str(cf))
    check("T21 THE INVERSION: a p0 floor RAISES nullHit (0.20 -> 0.3333)",
          cf["null_hit_rate"] > c["null_hit_rate"],
          f"{c['null_hit_rate']} -> {cf['null_hit_rate']}")

    # --- floor boundary is INCLUSIVE --------------------------------------
    # E is priced at EXACTLY $0.50. It must be INSIDE the $0.50 floor, matching
    # is_hit's inclusive arms and structurally_eligible's `>= need_t0`. An
    # exclusive `>` would report pool 2 here, and would silently shift every
    # floored denominator in the committed artifact.
    check("T21 floor boundary is inclusive (t0 == floor is IN the sub-pool)",
          cf["pool_n"] == 3,
          f"pool_n={cf['pool_n']}, expected 3 -- an exclusive `>` gives 2")

    # --- 25% ^ $0.10 ------------------------------------------------------
    # A: 300% / +$0.30 HIT. B: 100% / +$1.00 HIT. E: 60% / +$0.30 HIT.
    # C, D: no move. => unfloored 3/5 = 0.60; $0.50-floored {B,D,E} 2/3.
    check("T21 unfloored 25%^$0.10: pool 5, hits 3",
          cell[(None, 0.25, 0.10)]["pool_n"] == 5
          and cell[(None, 0.25, 0.10)]["hits"] == 3, str(cell[(None, 0.25, 0.10)]))
    check("T21 $0.50-floored 25%^$0.10: pool 3, hits 2",
          cell[(0.50, 0.25, 0.10)]["pool_n"] == 3
          and cell[(0.50, 0.25, 0.10)]["hits"] == 2, str(cell[(0.50, 0.25, 0.10)]))

    # --- $1.00 floor ------------------------------------------------------
    # Sub-pool {B} = 1 card, which hits every bar. nullHit = 1.0.
    check("T21 $1.00-floored sub-pool is {B}, rate 1.0",
          cell[(1.00, 1.00, 0.50)]["pool_n"] == 1
          and cell[(1.00, 1.00, 0.50)]["null_hit_rate"] == 1.0,
          str(cell[(1.00, 1.00, 0.50)]))

    # --- empty sub-pool is None, NOT 0.0 ----------------------------------
    # "we measured, and nothing hit" and "there was nothing to measure" are
    # different claims. A $50 floor empties this pool.
    empty = pb.p0_floor_grid(base, floors=(50.00,))
    check("T21 a floor that empties the pool reports rate None, not 0.0",
          all(e["pool_n"] == 0 and e["null_hit_rate"] is None for e in empty),
          str(empty[0]))

    # --- the bars and floors are PARAMETERS, not a frozen grid -------------
    # Non-default values throughout, so a hardcoded grid inside the function
    # would fail here rather than pass by coincidence.
    custom = pb.p0_floor_grid(base, bars=((2.00, 0.05),), floors=(None, 0.60))
    check("T21 bars/floors are threaded (custom grid is 1 bar x 2 floors)",
          len(custom) == 2 and custom[0]["rel_threshold"] == 2.00
          and custom[0]["abs_floor"] == 0.05, str(custom))
    # 200% ^ $0.05, no floor: A (300%, +$0.30) HIT; B (100%) MISS; E (60%) MISS
    # => 1/5. With a $0.60 floor the sub-pool is {B 1.00, D 0.60} -> 0/2.
    check("T21 custom bar 200%^$0.05 unfloored: 1 hit of 5",
          custom[0]["hits"] == 1 and custom[0]["pool_n"] == 5, str(custom[0]))
    check("T21 custom $0.60 floor: sub-pool {B,D}, zero hits (a MEASURED zero)",
          custom[1]["pool_n"] == 2 and custom[1]["hits"] == 0
          and custom[1]["null_hit_rate"] == 0.0, str(custom[1]))

    # --- power_table WIRING -----------------------------------------------
    # Computing the grid correctly and EMITTING it are different things; this
    # workstream's recurring defect is "the function is tested, the caller never
    # calls it". Drive power_table end to end on a real fixture archive.
    db = tmp / "t21.sqlite"
    make_db(db, [("2026-01-01", "A", "A", 0.10), ("2026-01-11", "A", "A", 0.40),
                 ("2026-01-01", "B", "B", 1.00), ("2026-01-11", "B", "B", 2.00),
                 ("2026-01-01", "C", "C", 0.05), ("2026-01-11", "C", "C", 0.05),
                 ("2026-01-01", "D", "D", 0.60), ("2026-01-11", "D", "D", 0.60),
                 ("2026-01-01", "E", "E", 0.50), ("2026-01-11", "E", "E", 0.80)])
    conn = pb.connect_readonly(db)
    pt = pb.power_table(conn, ["A", "B", "C", "D", "E"], "2026-01-01",
                        window_days=10, ks=(2,), r=25, tolerance_days=0)
    check("T21 power_table EMITS p0_floor_grid",
          isinstance(pt.get("p0_floor_grid"), list) and pt["p0_floor_grid"],
          str(type(pt.get("p0_floor_grid"))))
    wired = {(c["p0_floor"], c["rel_threshold"], c["abs_floor"]): c
             for c in pt["p0_floor_grid"]}
    check("T21 the wired grid reproduces the hand-computed inversion",
          wired[(None, 1.00, 0.50)]["null_hit_rate"] == 0.20
          and abs(wired[(0.50, 1.00, 0.50)]["null_hit_rate"] - 1 / 3) < 1e-12,
          f"{wired[(None, 1.00, 0.50)]['null_hit_rate']} -> "
          f"{wired[(0.50, 1.00, 0.50)]['null_hit_rate']}")
    check("T21 artifact records WHICH bars and floors were crossed",
          pt["p0_floor_grid_bars"] == [list(b) for b in pb.POWER_GRID_FLOOR_BARS]
          and pt["p0_floor_grid_floors"] == list(pb.POWER_GRID_P0_FLOORS),
          str(pt.get("p0_floor_grid_bars")))

    # --- floor params are threaded THROUGH power_table --------------------
    pt_custom = pb.power_table(conn, ["A", "B", "C", "D", "E"], "2026-01-01",
                               window_days=10, ks=(2,), r=25, tolerance_days=0,
                               floor_bars=((2.00, 0.05),), p0_floors=(None, 0.60))
    check("T21 power_table THREADS floor_bars/p0_floors (not a fixed grid)",
          len(pt_custom["p0_floor_grid"]) == 2
          and pt_custom["p0_floor_grid"][0]["rel_threshold"] == 2.00,
          str(pt_custom["p0_floor_grid_bars"]))

    # --- CELL INVARIANCE: the new block moved NO existing number -----------
    # The R2 numbers of record must not shift because a floor grid was added.
    # Same seed, same pool, different floor parameters -> byte-identical cells.
    check("T21 adding/changing the floor grid leaves every existing cell "
          "byte-identical",
          json.dumps(pt["cells"], sort_keys=True)
          == json.dumps(pt_custom["cells"], sort_keys=True))
    check("T21 and leaves uplift_null_by_k byte-identical",
          json.dumps(pt["uplift_null_by_k"], sort_keys=True)
          == json.dumps(pt_custom["uplift_null_by_k"], sort_keys=True))

    # --- the inversion note TRAVELS WITH THE NUMBERS ----------------------
    # The brief's actual requirement: a one-line note in the EMITTED .txt, so a
    # future reader (or Grok on a review pass) does not "correct" the sign.
    txt = pb.format_power_table(pt)
    check("T21 rendered table contains the p0-FLOOR GRID block",
          "p0-FLOOR GRID" in txt)
    check("T21 rendered table carries the inversion note",
          pb.P0_FLOOR_INVERSION_NOTE in txt)
    check("T21 the note says the inversion is arithmetic, not a bug",
          "not a bug" in pb.P0_FLOOR_INVERSION_NOTE
          and "Do not 'correct' the sign" in pb.P0_FLOOR_INVERSION_NOTE,
          pb.P0_FLOOR_INVERSION_NOTE)
    check("T21 rendered rows show the floored denominators",
          "$0.50" in txt and "$1.00" in txt and "none" in txt)
    # A power table serialized BEFORE this block existed must still render.
    legacy = {k: v for k, v in pt.items() if not k.startswith("p0_floor_grid")}
    check("T21 renderer degrades cleanly on a pre-2026-08-27 power table",
          "p0-FLOOR GRID" not in pb.format_power_table(legacy))
    conn.close()


# --------------------------------------------------------------------------
# T22 -- §1b archive span + DERIVED caveat (D-2026-08-27-9)
# --------------------------------------------------------------------------
def t22_archive_span(tmp: Path) -> None:
    """
    The committed R2 artifact said `archive_span_days: 4` and carried a caveat
    reading "With a 4-day archive ... supports no verdict", while the archive
    spanned 42 days and both 21-day endpoints were present. A reader quoting
    that caveat would correctly conclude the artifact supports nothing.

    So the test is not "does a span get emitted" -- it is "is the emitted span
    the DB's own MAX - MIN, and is the caveat DERIVED from it". A hardcoded
    literal that happens to match one fixture is killed by using two fixtures
    with different spans and asserting the text changes.
    """
    print("\nT22 -- §1b archive span measured, caveat derived")

    # Fixture 1: 40-day span, 3 snapshot dates inside it.
    db40 = tmp / "t22_40.sqlite"
    make_db(db40, [("2026-01-01", "A", "A", 1.00),
                   ("2026-01-20", "A", "A", 1.50),
                   ("2026-02-10", "A", "A", 2.00)])
    conn = pb.connect_readonly(db40)
    span = pb.archive_span(conn)
    # HAND: 2026-01-01 -> 2026-02-10 is 30 (Jan) + 10 = 40 days.
    check("T22 span_days == MAX - MIN (hand: 40)", span["span_days"] == 40, str(span))
    check("T22 endpoints are the archive's own MIN/MAX",
          span["first_snapshot"] == "2026-01-01"
          and span["last_snapshot"] == "2026-02-10", str(span))
    check("T22 snapshot_count is distinct dates, reported separately from span",
          span["snapshot_count"] == 3, str(span))

    # Independent re-derivation: the test computes MAX - MIN itself, from its
    # OWN query, rather than trusting the value the module reports.
    lo, hi = conn.execute("SELECT MIN(snapshot_date), MAX(snapshot_date) "
                          "FROM price_history").fetchone()
    import datetime as _d
    expect = (_d.date.fromisoformat(hi) - _d.date.fromisoformat(lo)).days
    check("T22 emitted span matches an INDEPENDENT MAX-MIN re-derivation",
          span["span_days"] == expect, f"{span['span_days']} vs {expect}")

    # --- the caveat is DERIVED, both branches -----------------------------
    # Window 30d from 2026-01-01 ends 2026-01-31, inside [01-01, 02-10]: COVERED.
    covered = pb.power_table_caveat(span, "2026-01-01", 30)
    check("T22 covered window: caveat quotes the MEASURED span",
          "40 days" in covered and "2026-01-01 .. 2026-02-10" in covered, covered)
    check("T22 covered window: caveat says the window lies INSIDE the archive",
          "INSIDE" in covered, covered)
    check("T22 covered window: caveat does NOT claim it supports no verdict",
          "supports no verdict" not in covered, covered)
    # Window 90d from 2026-01-01 ends 2026-04-01, past 02-10: NOT covered.
    uncovered = pb.power_table_caveat(span, "2026-01-01", 90)
    check("T22 uncovered window: caveat says the archive does NOT cover it",
          "does NOT cover" in uncovered and "supports no verdict" in uncovered,
          uncovered)
    check("T22 the two branches are different text on the SAME archive",
          covered != uncovered)

    # Fixture 2: a DIFFERENT span. A hardcoded number survives one fixture; it
    # cannot survive two that disagree.
    db4 = tmp / "t22_4.sqlite"
    make_db(db4, [("2026-07-16", "A", "A", 1.00), ("2026-07-20", "A", "A", 1.10)])
    conn4 = pb.connect_readonly(db4)
    span4 = pb.archive_span(conn4)
    check("T22 second fixture reports its OWN span (hand: 4)",
          span4["span_days"] == 4, str(span4))
    cav4 = pb.power_table_caveat(span4, "2026-07-16", 21)
    check("T22 caveat text tracks the archive it was given",
          "4 days" in cav4 and "40 days" not in cav4, cav4)
    check("T22 the same (t0, window) yields DIFFERENT caveats on the two "
          "archives -- so the text cannot be a constant",
          pb.power_table_caveat(span, "2026-01-01", 30)
          != pb.power_table_caveat(span4, "2026-01-01", 30))

    # --- power_table CARRIES both, and the caveat matches its own archive ---
    pt = pb.power_table(conn, ["A"], "2026-01-01", window_days=40, ks=(1,), r=10,
                        tolerance_days=0)
    check("T22 power_table emits the measured archive block",
          pt["archive"] == span, str(pt.get("archive")))
    check("T22 power_table's caveat is the derived one, not a literal",
          pt["caveat"] == pb.power_table_caveat(span, "2026-01-01", 40), pt["caveat"])
    check("T22 the rendered header shows the measured span",
          "40 days" in pb.format_power_table(pt))

    # --- empty archive is 'no snapshots', not 'a zero-length span' ---------
    dbe = tmp / "t22_empty.sqlite"
    make_db(dbe, [])
    conne = pb.connect_readonly(dbe)
    spane = pb.archive_span(conne)
    check("T22 empty archive reports None endpoints and span None (not 0)",
          spane["first_snapshot"] is None and spane["span_days"] is None
          and spane["snapshot_count"] == 0, str(spane))
    check("T22 empty archive caveat says it describes nothing",
          "NO snapshots" in pb.power_table_caveat(spane, "2026-01-01", 21),
          pb.power_table_caveat(spane, "2026-01-01", 21))

    # --- the stale literal is UNREACHABLE from any code path ---------------
    # A direct revert-killer for D-2026-08-27-9: the sentence that shipped
    # inside the committed R2 artifact must not be EMITTABLE. Scanned by AST
    # rather than by substring, because the phrase legitimately appears in
    # prose -- the docstrings explaining why it was removed, and this comment.
    # What must not exist is a string LITERAL, outside a docstring, that could
    # reach an artifact. (A non-docstring literal byte-identical to some
    # docstring in the file would slip through; nothing in this module is.)
    import ast as _ast
    import ppr_power_table_run as _run

    def _emittable_literals(module, docstrings_are_emitted: bool):
        """
        Every string literal in `module` that can reach a user or an artifact.

        `docstrings_are_emitted` is the whole point of the parameter. In
        `ppr_backtest` docstrings are NOT emitted -- `main()` passes a literal
        `description=`, not `__doc__` -- so they are excluded, which is what lets
        the docstrings there explain the removed sentence by quoting it. In
        `ppr_power_table_run` they ARE: `main()` passes `description=__doc__`, so
        the module docstring prints at every --help alongside every `help=`
        string. Scoping the first pass to ppr_backtest-with-docstrings-excluded
        left the runner's entire help surface undefended: oracle-validator
        reintroduced a stale span in the `--window` help text and the module
        banner, and NOTHING failed (2026-08-27 validation, Note 2).
        """
        tree = _ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
        skip = set()
        if not docstrings_are_emitted:
            for node in _ast.walk(tree):
                body_ = getattr(node, "body", None)
                if isinstance(node, (_ast.Module, _ast.FunctionDef,
                                     _ast.AsyncFunctionDef, _ast.ClassDef)) and body_:
                    head = body_[0]
                    if (isinstance(head, _ast.Expr)
                            and isinstance(head.value, _ast.Constant)
                            and isinstance(head.value.value, str)):
                        skip.add(id(head.value))
        return [n.value for n in _ast.walk(tree)
                if isinstance(n, _ast.Constant) and isinstance(n.value, str)
                and id(n) not in skip]

    # The premise the ppr_backtest exclusion rests on, asserted rather than
    # assumed: if that module ever starts passing `description=__doc__`, its
    # docstrings become emittable and this exclusion silently goes wrong.
    _pb_src = Path(pb.__file__).read_text(encoding="utf-8")
    check("T22 ppr_backtest does NOT put its docstring on the --help surface "
          "(the premise the docstring exclusion rests on)",
          "description=__doc__" not in _pb_src)
    _run_src = Path(_run.__file__).read_text(encoding="utf-8")
    check("T22 ppr_power_table_run DOES put its docstring on --help, so its "
          "docstrings are scanned too", "description=__doc__" in _run_src)

    # Every phrasing these two modules actually used: "a 4-day archive" in the
    # three ppr_backtest notes, "the live archive holds 4 days" in its epilog,
    # and "the archive only spans 4" / "HOLDS FOUR DAYS" in the runner's help
    # text and banner. Each was missed by the previous pass's narrower scan;
    # widened here rather than left for the next reader to find.
    STALE_SPAN_PHRASES = ("4-day", "holds 4 days", "only spans 4", "FOUR DAYS",
                          "four consecutive days", "FOUR CONSECUTIVE DAYS")
    for _mod, _docs_emitted in ((pb, False), (_run, True)):
        _stale = [v for v in _emittable_literals(_mod, _docs_emitted)
                  if any(ph in v for ph in STALE_SPAN_PHRASES)]
        check(f"T22 no EMITTABLE string literal in {_mod.__name__} asserts a "
              "hardcoded archive span", not _stale, str(_stale))
    # ...and no archive we can construct produces that phrasing.
    check("T22 no derived caveat contains a hardcoded span",
          all("4-day archive" not in pb.power_table_caveat(sp, "2026-01-01", w)
              for sp in (span, span4, spane) for w in (3, 21, 90)))
    conn.close(); conn4.close(); conne.close()

# --------------------------------------------------------------------------
# T23 -- §1b instance 5: the `interpretation` block is DERIVED and CONDITIONAL
# --------------------------------------------------------------------------
def t23_interpretation_derived(tmp: Path) -> None:
    """
    The fifth and worst instance of D-2026-08-27-9, found while verifying the
    §1a artifact and independently confirmed by oracle-validator.

    `ppr_power_table_run` emitted two `interpretation` warnings measured on a
    3-day run, VERBATIM, into `hob_power_table_21d_v2.json` -- the 21-day figure
    of record for the pre-registration's primary bar. Every clause was false of
    the artifact carrying it:

      * "most cards move exactly 0.00% over 3 days"  -- the run is 21 days
      * "hits are so rare (<0.3%)"                   -- worst cell hits at 2.37%
      * "With a REAL 21-day window these distributions should spread out"
                                                     -- this IS the 21-day window
      * and `cells_with_zero_required_margin` was 0, so the zero-margin warning
        described a condition that did not obtain.

    The test drives `run.main()` end to end at TWO window lengths on ONE fixture,
    with the real `power_table`. Same archive, same pool, same seed -- so
    anything that stays identical across the two runs is a constant, and a
    constant is exactly what the defect was.
    """
    print("\nT23 -- §1b interpretation derived from the run, not remembered")
    import ppr_power_table_run as run

    root = tmp / "t23"
    root.mkdir()
    oids = ["FLAT1", "FLAT2", "FLAT3", "MOVER"]
    (root / "default-cards.json").write_text(
        "[" + ",".join(json.dumps({"oracle_id": o, "released_at": "2000-01-01",
                                   "games": ["paper"]}) for o in oids) + "]",
        encoding="utf-8")
    (root / "oracle_cards.json").write_text(
        "[" + ",".join(json.dumps({"oracle_id": o,
                                   "legalities": {"commander": "legal"}})
                       for o in oids) + "]", encoding="utf-8")
    # Snapshots at t0, t0+3 and t0+21 exactly, so both windows resolve without
    # tolerance slack. HAND: over 3 days ALL FOUR cards are flat (4/4 = 100%);
    # over 21 days MOVER goes 1.00 -> 3.00, so three of four are flat (75%).
    # One fixture, two genuinely different horizons.
    rows = []
    for o in ("FLAT1", "FLAT2", "FLAT3"):
        rows += [("2026-01-01", o, o, 1.00), ("2026-01-04", o, o, 1.00),
                 ("2026-01-22", o, o, 1.00)]
    rows += [("2026-01-01", "MOVER", "M", 1.00), ("2026-01-04", "MOVER", "M", 1.00),
             ("2026-01-22", "MOVER", "M", 3.00)]
    make_db(root / "t23.sqlite", rows)

    real_nodes = run.load_graph_nodes
    out = {}
    try:
        run.load_graph_nodes = lambda r: set(oids)
        for w in (3, 21):
            rc = run.main(["--root", str(root), "--db", "t23.sqlite",
                           "--t0", "2026-01-01", "--window", str(w),
                           "--ks", "2", "--r", "50", "--tolerance", "0",
                           "--json-out", str(root / f"w{w}.json"),
                           "--txt-out", str(root / f"w{w}.txt")])
            check(f"T23 runner main() exits 0 at window {w}", rc == 0, str(rc))
            out[w] = json.loads((root / f"w{w}.json").read_text(encoding="utf-8"))
    finally:
        run.load_graph_nodes = real_nodes

    i3, i21 = out[3]["interpretation"], out[21]["interpretation"]

    # --- the measured flat share, and the ACTUAL window --------------------
    # HAND: window 3 -> 4 of 4 flat = 100.0%; window 21 -> 3 of 4 = 75.0%.
    check("T23 power_table MEASURES the flat share (window 3: 4/4)",
          out[3]["pool_flat_count"] == 4 and out[3]["pool_flat_share"] == 1.0,
          f"{out[3].get('pool_flat_count')}/{out[3].get('pool_measurable')}")
    check("T23 power_table MEASURES the flat share (window 21: 3/4)",
          out[21]["pool_flat_count"] == 3 and out[21]["pool_flat_share"] == 0.75,
          f"{out[21].get('pool_flat_count')}/{out[21].get('pool_measurable')}")
    check("T23 horizon_flatness quotes the MEASURED share and the ACTUAL window",
          "100.0%" in i3["horizon_flatness"] and "3-day window" in i3["horizon_flatness"]
          and "75.0%" in i21["horizon_flatness"] and "21-day window" in i21["horizon_flatness"],
          f"{i3['horizon_flatness']!r} / {i21['horizon_flatness']!r}")

    # --- THE DEFECT: the text was a CONSTANT across every window ------------
    # This is the assertion the old code fails. Its two warnings were byte-
    # identical no matter what was run, which is how a 3-day sentence ended up
    # inside the 21-day artifact of record.
    check("T23 the warning is NOT a constant across window lengths",
          i3["warning"] != i21["warning"],
          "identical text at 3d and 21d would be the original defect")
    check("T23 no warning asserts a window the run did not use",
          "over 3 days" not in i21["warning"]
          and "real 21-day window" not in i3["null_precision_p95_mostly_zero"],
          f"{i21['warning']!r}")

    # --- the warnings are CONDITIONAL on the state they describe ------------
    # Stated as a consistency invariant rather than a predicted branch, so it
    # holds whatever the bootstrap does: the affirmative "do not freeze a
    # threshold off a zero-margin cell" text may appear IF AND ONLY IF such a
    # cell exists. Emitting it over zero zero-margin cells is the v2 defect.
    for w, block in ((3, i3), (21, i21)):
        warns = "Do not freeze a threshold off a zero-margin cell" in block["warning"]
        check(f"T23 window {w}: the zero-margin warning appears iff a "
              f"zero-margin cell exists ({block['cells_with_zero_required_margin']})",
              warns == (block["cells_with_zero_required_margin"] > 0),
              f"warns={warns} count={block['cells_with_zero_required_margin']}")
        rare = "hits are rare enough" in block["null_precision_p95_mostly_zero"]
        check(f"T23 window {w}: the rare-hits warning appears iff a zero-p95 "
              f"cell exists ({block['cells_with_zero_null_precision_p95']})",
              rare == (block["cells_with_zero_null_precision_p95"] > 0),
              f"rare={rare} count={block['cells_with_zero_null_precision_p95']}")

    # BOTH branches must actually be exercised, or "conditional" is untested:
    # over 3 days every card is flat, so every median-uplift null is 0.00 and
    # every cell has a zero margin; over 21 days MOVER gives the null spread.
    check("T23 window 3 (all flat) HAS zero-margin cells",
          i3["cells_with_zero_required_margin"] > 0,
          str(i3["cells_with_zero_required_margin"]))
    check("T23 window 21 (MOVER present) has NONE -- so both branches of the "
          "conditional are exercised by this fixture",
          i21["cells_with_zero_required_margin"] == 0,
          str(i21["cells_with_zero_required_margin"]))
    check("T23 the no-zero-margin branch says so explicitly rather than warning "
          "about a condition that does not obtain",
          "is NOT" in i21["warning"] and "resolution at every K" in i21["warning"],
          i21["warning"])

    # --- max_null_hit_rate is measured, not the remembered "<0.3%" ----------
    # HAND at window 21: MOVER is +200%/+$2.00, so it clears every bar on the
    # grid -> 1 of 4 = 25.0000%. The old text asserted "<0.3%".
    check("T23 max_null_hit_rate is measured (window 21: 1 of 4 = 25%)",
          abs(i21["max_null_hit_rate"] - 0.25) < 1e-12, str(i21["max_null_hit_rate"]))
    check("T23 the rare-hits text quotes that measured rate, not '<0.3%'",
          "0.3%" not in i21["null_precision_p95_mostly_zero"]
          and "25.0000%" in i21["null_precision_p95_mostly_zero"],
          i21["null_precision_p95_mostly_zero"])

    # --- and it reaches the .txt a reader actually opens --------------------
    txt21 = (root / "w21.txt").read_text(encoding="utf-8")
    check("T23 the derived interpretation is rendered into the emitted .txt",
          i21["warning"] in txt21
          and i21["null_precision_p95_mostly_zero"] in txt21)


# T13 STRING GUARD SENTINEL -- T13 scans only the text ABOVE this marker, so the
# live archive filename may appear below it (in the CLI default and this note)
# without tripping the abstention check. The live DB is named
# "price_history.sqlite"; no test above opens it.


def main() -> int:
    print("=" * 70)
    print("tests/test_ppr_backtest.py -- §7 gate (synthetic fixtures only)")
    print("=" * 70)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        t1_window_delta(tmp)
        t2_null_and_landmine(tmp)
        t3_missing_day(tmp)
        t4_beyond_tolerance(tmp)
        t5_backward_only(tmp)
        t6_guards(tmp)
        t7_hit_boundaries()
        t8_aggregates()
        t9_spearman()
        t10_bootstrap()
        t11_watchlist(tmp)
        t12_power_table(tmp)
        t13_guards(tmp)
        t14_reprint(tmp)
        t15_pool_builder(tmp)
        t16_compare_to_null(tmp)
        t17_margin_k_only(tmp)
        t18_wiring(tmp)
        t19_runner(tmp)
        t20_node_manifest(tmp)
        t21_p0_floor_grid(tmp)
        t22_archive_span(tmp)
        t23_interpretation_derived(tmp)

    print("\n" + "=" * 70)
    if FAILURES:
        print(f"OVERALL: FAIL — {len(FAILURES)} check(s) failed:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("OVERALL: PASS — §3.2 contract, §4A–F metrics, landmine, determinism.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
