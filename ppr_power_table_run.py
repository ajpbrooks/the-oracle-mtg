#!/usr/bin/env python3
"""
ppr_power_table_run.py -- generate the §4E null/power table on the archive's own
B-random pool.

This is the §7 DoD artifact that REPLACED the Marvel smoke run (brief amended
2026-07-19: Marvel deferred to a separately-scoped follow-on).

READ-ONLY. Reads `price_history.sqlite` via a mode=ro URI, plus Scryfall bulk and
the synergy graphs as data. Writes only its own output artifacts.

Kept SEPARATE from `ppr_backtest.py` on purpose: the metric module takes the pool
as plain data, so it stays pure, fast and unit-testable. All the heavy, messy I/O
(streaming a 547MB bulk file, unpickling graphs) lives here.

  !! THE ARCHIVE HOLDS FOUR DAYS. This output calibrates the INSTRUMENT and
  !! demonstrates the pipeline end to end. It is NOT a null estimate for a
  !! 21-day metric and supports NO thesis verdict (brief §2).

  !! RULE-1 DISCLOSURE (brief §2) -- FLAGGED FOR ANTHONY, NOT DECIDED HERE.
  !! `load_graph_nodes` below IMPORTS the sealed module `synergy_graph`, and
  !! mutates two pieces of global interpreter state to do it: it inserts the
  !! repo root on `sys.path` and binds `synergy_graph.NodeData` into the
  !! `__main__` namespace. That second mutation is the ACTUAL reason the import
  !! is needed -- the committed `synergy_graph_*.pkl` files reference `NodeData`
  !! as a `__main__` attribute and are otherwise unloadable.
  !! No synergy_graph code is invoked and no synergy_graph file is modified, but
  !! brief §2 says to stop-and-flag before depending on something only a sealed
  !! module exposes, rather than to judge the coupling acceptable unilaterally.
  !! ALTERNATIVE if the coupling is unwanted: export a one-off oracle_id-only
  !! node manifest (a plain JSON list) and read that instead, which removes the
  !! import and the two global mutations entirely.

Usage:
    python ppr_power_table_run.py --t0 2026-07-16 --window 3
"""

from __future__ import annotations

import argparse
import glob as _glob
import json
import pickle
import sys
from pathlib import Path

import ppr_backtest as pb


def load_first_printing(default_cards: Path) -> dict[str, str]:
    """
    TRUE first-printing date per oracle_id = min(released_at) over PAPER,
    non-digital printings, streamed from `default-cards.json` (one JSON object
    per line).

    Must NOT come from `oracle_cards.json`: that file's `released_at` is the
    REPRESENTATIVE printing's date, so Lightning Bolt reads as released
    2026-06-26 and an age filter built on it excludes cards BECAUSE they were
    reprinted -- biasing the pool away from the frequently-reprinted eternal
    staples that are the revival-candidate class (findings §3.5; the correction
    recovered 1,048 cards and dropped none).
    """
    first: dict[str, str] = {}
    with open(default_cards, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip().rstrip(",")
            if not line or line in ("[", "]"):
                continue
            c = json.loads(line)
            oid, ra = c.get("oracle_id"), c.get("released_at")
            if not oid or not ra or c.get("digital"):
                continue
            if "paper" not in (c.get("games") or []):
                continue
            if oid not in first or ra < first[oid]:
                first[oid] = ra
    return first


def load_legalities(oracle_cards: Path) -> dict[str, dict[str, str]]:
    """Legalities per oracle_id. `oracle_cards.json` is correct for THIS -- the
    representative-printing caveat applies to dates, not to legality."""
    with open(oracle_cards, encoding="utf-8") as fh:
        cards = json.load(fh)
    return {c["oracle_id"]: (c.get("legalities") or {})
            for c in cards if c.get("oracle_id")}


def load_graph_nodes(root: Path) -> set[str]:
    """Union of synergy-graph node ids. The pickles reference `NodeData` as a
    `__main__` attribute, so it must be resolvable before `pickle.load`."""
    sys.path.insert(0, str(root))
    import synergy_graph  # read as a data schema; never mutated
    sys.modules["__main__"].NodeData = synergy_graph.NodeData
    nodes: set[str] = set()
    for p in sorted(_glob.glob(str(root / "synergy_graph_*.pkl"))):
        with open(p, "rb") as fh:
            nodes |= set(pickle.load(fh).nodes())
    return nodes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--db", default="price_history.sqlite")
    ap.add_argument("--t0", required=True)
    ap.add_argument("--window", type=int, default=3,
                    help="days; the archive only spans 4, so 3 is the max real window")
    ap.add_argument("--tolerance", type=int, default=pb.DEFAULT_TOLERANCE_DAYS)
    ap.add_argument("--r", type=int, default=pb.DEFAULT_BOOTSTRAP_R)
    ap.add_argument("--seed", type=int, default=pb.DEFAULT_SEED)
    ap.add_argument("--ks", default="10,20")
    # Pool-definition parameters. Exposed so the committed artifact's pool is
    # not silently fixed at whatever the library defaults happen to be, and so
    # provenance can record what was ACTUALLY used rather than a hardcoded
    # sentence that would keep reading "$3.00 / 2y" after a default changed.
    ap.add_argument("--price-ceiling", type=float, default=3.00,
                    help="B-random pool: exclusive max t0 usd (default 3.00)")
    ap.add_argument("--min-age-days", type=int, default=730,
                    help="B-random pool: min age of the FIRST paper printing "
                         "(default 730 = 2y)")
    ap.add_argument("--formats", default="commander,legacy,vintage,modern",
                    help="B-random pool: 'eternal-playable' means legal in ANY "
                         "of these")
    ap.add_argument("--json-out", default="ppr_power_table_archive.json")
    ap.add_argument("--txt-out", default="ppr_power_table_archive.txt")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()

    print("loading first-printing dates (streaming default-cards.json)...", flush=True)
    first = load_first_printing(root / "default-cards.json")
    print(f"  {len(first)} oracle_ids with a paper first-printing date", flush=True)
    print("loading legalities...", flush=True)
    legal = load_legalities(root / "oracle_cards.json")
    print("loading synergy graphs...", flush=True)
    nodes = load_graph_nodes(root)
    print(f"  {len(nodes)} graph nodes", flush=True)

    conn = pb.connect_readonly(root / a.db)
    try:
        formats = tuple(f.strip() for f in a.formats.split(",") if f.strip())
        pool = pb.build_b_random_pool(conn, a.t0, first, legal, nodes,
                                      price_ceiling=a.price_ceiling,
                                      min_age_days=a.min_age_days,
                                      formats=formats)
        print(f"B-random pool @ {a.t0}: {len(pool)} cards", flush=True)
        pt = pb.power_table(conn, pool, a.t0, window_days=a.window,
                            ks=tuple(int(x) for x in a.ks.split(",")),
                            r=a.r, seed=a.seed, tolerance_days=a.tolerance)
    finally:
        conn.close()

    pt["provenance"] = {
        "generator": "ppr_power_table_run.py",
        # DERIVED from the values actually used, never hardcoded prose -- a
        # provenance string that restates defaults would keep reading "$3.00 /
        # 2y" after a default changed, i.e. it would lie precisely when it
        # mattered most.
        "pool_definition": (f"usd < ${a.price_ceiling:.2f} AND legal in ANY of "
                            f"({'|'.join(formats)}) AND first paper printing "
                            f">= {a.min_age_days}d old AND present in a "
                            f"synergy graph"),
        "price_ceiling": a.price_ceiling,
        "min_age_days": a.min_age_days,
        "formats": list(formats),
        "pool_size": len(pool),
        "first_printing_source": "default-cards.json min(released_at), paper non-digital",
        "legality_source": "oracle_cards.json",
        "archive_span_days": 4,
    }
    # A reader must not mistake "required margin +0.0000" for "any positive move
    # wins". It is an artifact of the horizon: on a 3-day window ~57% of cards
    # move exactly 0.00%, so the median of a 20-card draw is 0.00 in almost every
    # resample and the median-uplift statistic has NO RESOLUTION at that K. That
    # is a real, reportable property of the instrument at this horizon -- and
    # exactly what the power table exists to expose before a threshold is frozen.
    zero_margin = [c for c in pt["cells"]
                   if "skipped" not in c and c["required_uplift_margin"] == 0.0]
    pt["interpretation"] = {
        "cells_with_zero_required_margin": len(zero_margin),
        "warning": (
            "A required_uplift_margin of 0.0000 does NOT mean 'any positive move "
            "clears the null'. It means the median-uplift statistic has no "
            "resolution at that K on this window: most cards move exactly 0.00% "
            "over 3 days, so most resampled medians are exactly 0.00. Do not "
            "freeze a threshold off a zero-margin cell -- it is a horizon "
            "artifact, not a low bar."),
        "null_precision_p95_mostly_zero": (
            "Likewise null precision@K p95 = 0.0000 in most cells: hits are so "
            "rare (<0.3%) that a size-K draw usually contains none. With a real "
            "21-day window these distributions should spread out; if they do "
            "not, the metric is not measuring anything at that K."),
    }
    Path(a.json_out).write_text(
        json.dumps(pt, indent=2, sort_keys=True), encoding="utf-8")
    txt = pb.format_power_table(pt)
    txt += ("\n\n  COLUMN LEGEND\n"
            "  nullHit    share of the B-random pool that HITS at this "
            "(REL AND ABS) -- the base rate.\n"
            "  minT0      ABS/REL: the t0 price a card needs to clear ABS on a "
            "BARE-threshold move.\n"
            "  elig%      share of the pool at or above minT0. NOT an upper "
            "bound on nullHit -- a\n"
            "             card moving far past REL can hit from below minT0, "
            "which is why elig%\n"
            "             can read 0.0% while nullHit is non-zero.\n"
            "  reqMargin  the p95 median-uplift bar. DEPENDS ON K ALONE -- no "
            "threshold enters\n"
            "             it, so it is identical across every (REL, ABS) at a "
            "given K. Do NOT\n"
            "             pick a threshold cell by comparing this column.\n"
            "\n  All cells share one RNG seed, so every cell resamples identical "
            "index sets\n  (a deliberate paired comparison).\n"
            "\n\n  INTERPRETATION -- READ BEFORE USING ANY CELL\n"
            f"  {pt['interpretation']['warning']}\n\n"
            f"  {pt['interpretation']['null_precision_p95_mostly_zero']}\n")
    Path(a.txt_out).write_text(txt + "\n", encoding="utf-8")
    print("\n" + txt)
    print(f"\nwrote {a.json_out} and {a.txt_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
