#!/usr/bin/env python3
"""
ppr_power_table_run.py -- generate the §4E null/power table on the archive's own
B-random pool.

This is the §7 DoD artifact that REPLACED the Marvel smoke run (brief amended
2026-07-19: Marvel deferred to a separately-scoped follow-on).

READ-ONLY. Reads `price_history.sqlite` via a mode=ro URI, Scryfall bulk, and the
committed `synergy_node_manifest.json`. Writes only its own output artifacts.

Kept SEPARATE from `ppr_backtest.py` on purpose: the metric module takes the pool
as plain data, so it stays pure, fast and unit-testable. The heavy I/O (streaming
a 547MB bulk file) lives here.

  !! WHAT THE ARCHIVE HOLDS IS MEASURED, NOT ASSERTED. This banner used to name
  !! a day count, and it stayed true for about that many days. The emitted
  !! artifact now derives its own caveat from the archive's actual MIN/MAX
  !! snapshot range (`ppr_backtest.power_table_caveat`) and says whether the
  !! requested window fits inside it. Read the caveat in the artifact; do not
  !! read a date range out of this docstring.
  !!
  !! NOTE THIS DOCSTRING IS ITSELF A USER-FACING SURFACE: `main()` passes it as
  !! `description=__doc__`, so it prints at every --help. That is why the old
  !! sentence is described here rather than quoted -- a quoted stale literal on
  !! an emitted surface is still a stale literal on an emitted surface, and
  !! T22's guard treats it as one.

RULE-1 FLAG RESOLVED 2026-07-20 (Anthony ratified the manifest option).
This file previously imported the sealed `synergy_graph` module and mutated
`sys.path` + the `__main__` namespace, purely to unpickle 24 gitignored graphs
for a SET OF ORACLE_IDs. That coupling is GONE: the node set now comes from the
committed `synergy_node_manifest.json`. The sealed read survives only in
`export_synergy_node_manifest.py`, which is run once and is the only file in the
price track permitted that import -- and `tests/test_ppr_backtest.py` asserts
this file never reacquires it. A side benefit: the pool now rebuilds from a
clean clone, which was impossible while it depended on gitignored `.pkl`.

Usage:
    python ppr_power_table_run.py --t0 2026-07-16 --window 3
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import ppr_backtest as pb
from scryfall_bulk import iter_bulk_records


def load_first_printing(default_cards: Path) -> dict[str, str]:
    """
    TRUE first-printing date per oracle_id = min(released_at) over PAPER,
    non-digital printings, streamed from `default-cards.json` via the shared
    `scryfall_bulk.iter_bulk_records`.

    The layout is NOT one-object-per-line any more. Since the 2026-08-06 JSONL
    migration `scryfall_bulk._materialize_array` writes the array as a SINGLE
    623 MB line, so the line-streaming idiom this function used to carry read
    nothing. Reading and writing that layout now live in one module, and the
    reader fails loudly rather than returning an empty iterator.

    Must NOT come from `oracle_cards.json`: that file's `released_at` is the
    REPRESENTATIVE printing's date, so Lightning Bolt reads as released
    2026-06-26 and an age filter built on it excludes cards BECAUSE they were
    reprinted -- biasing the pool away from the frequently-reprinted eternal
    staples that are the revival-candidate class (findings §3.5; the correction
    recovered 1,048 cards and dropped none).
    """
    first: dict[str, str] = {}
    for c in iter_bulk_records(default_cards):
        oid, ra = c.get("oracle_id"), c.get("released_at")
        if not oid or not ra or c.get("digital"):
            continue
        if "paper" not in (c.get("games") or []):
            continue
        if oid not in first or ra < first[oid]:
            first[oid] = ra
    return first


def load_legalities(oracle_cards: Path) -> dict[str, dict[str, str]]:
    """
    Legalities per oracle_id, streamed from `oracle_cards.json` via the shared
    `scryfall_bulk.iter_bulk_records`.

    `oracle_cards.json` is the correct SOURCE for this -- the
    representative-printing caveat applies to dates, not to legality. What was
    wrong was the READ: a whole-file `json.load` of the 202 MB array peaked at
    1,051 MB, which is the entire memory cost of an R2 run and the last
    remaining whole-file load on the Commit-2 path (bulk-reader family sweep,
    D-2026-08-27-10). Same defect family as the OOM in `load_first_printing`,
    just below the threshold that killed the process.

    Only the two fields the pool builder needs are retained, so peak memory is
    bounded by one record plus the accumulating dict rather than by the whole
    parsed document.
    """
    legal: dict[str, dict[str, str]] = {}
    for c in iter_bulk_records(oracle_cards):
        oid = c.get("oracle_id")
        if oid:
            # `or {}` preserves the pre-existing contract exactly: a card with a
            # null or absent `legalities` maps to {}, and `build_b_random_pool`
            # then fails it closed. T19 pins that -- do not "simplify" it to a
            # skip, which would drop the key and change nothing visibly until a
            # caller distinguishes absent from empty.
            legal[oid] = c.get("legalities") or {}
    return legal


def load_graph_nodes(root: Path) -> set[str]:
    """
    Node oracle_ids, read from the COMMITTED manifest -- no sealed import, no
    `sys.path` mutation, no `__main__` hack, no unpickling.

    Delegates to `export_synergy_node_manifest.load_manifest`, which fails loud
    (naming the generator to run) rather than returning an empty set. An empty
    set here would silently empty the B-random pool and every downstream null
    would be computed over nothing.
    """
    from export_synergy_node_manifest import load_manifest, MANIFEST_NAME
    return load_manifest(root / MANIFEST_NAME)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--db", default="price_history.sqlite")
    ap.add_argument("--t0", required=True)
    ap.add_argument("--window", type=int, default=3,
                    # NOT "the archive only spans 4" -- that help text was the
                    # same stale literal as the provenance field, printed at
                    # every --help. The emitted caveat reports whether the
                    # window actually fits; the default stays 3 for continuity
                    # with the reproduction canary.
                    help="days in the measurement window. The emitted caveat "
                         "reports whether the archive actually covers it.")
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
    # Default ON preserves the historical pool exactly. OFF matters going
    # forward: the watchlist is now human/Grok-curated rather than
    # graph-derived, so a real watchlist's null must be drawn from the
    # watchlist's ACTUAL universe, not a graph-restricted one.
    ap.add_argument("--graph-filter", dest="graph_filter",
                    action="store_true", default=True,
                    help="restrict the pool to synergy-graph nodes (DEFAULT)")
    ap.add_argument("--no-graph-filter", dest="graph_filter",
                    action="store_false",
                    help="build the pool WITHOUT the graph restriction")
    ap.add_argument("--json-out", default="ppr_power_table_archive.json")
    ap.add_argument("--txt-out", default="ppr_power_table_archive.txt")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()

    print("loading first-printing dates (streaming default-cards.json)...", flush=True)
    first = load_first_printing(root / "default-cards.json")
    print(f"  {len(first)} oracle_ids with a paper first-printing date", flush=True)
    print("loading legalities...", flush=True)
    legal = load_legalities(root / "oracle_cards.json")
    if a.graph_filter:
        print("loading node manifest...", flush=True)
        nodes = load_graph_nodes(root)
        print(f"  {len(nodes)} manifest nodes", flush=True)
    else:
        # Not merely unused -- not LOADED. With the filter off the manifest is
        # irrelevant, so the run must not require it to exist.
        nodes = None
        print("graph filter OFF -- manifest not loaded", flush=True)

    conn = pb.connect_readonly(root / a.db)
    try:
        formats = tuple(f.strip() for f in a.formats.split(",") if f.strip())
        pool = pb.build_b_random_pool(conn, a.t0, first, legal, nodes,
                                      price_ceiling=a.price_ceiling,
                                      min_age_days=a.min_age_days,
                                      formats=formats,
                                      graph_filter=a.graph_filter)
        print(f"B-random pool @ {a.t0}: {len(pool)} cards", flush=True)
        pt = pb.power_table(conn, pool, a.t0, window_days=a.window,
                            ks=tuple(int(x) for x in a.ks.split(",")),
                            r=a.r, seed=a.seed, tolerance_days=a.tolerance)
    finally:
        conn.close()

    # Single source of truth for the archive facts: whatever `power_table`
    # measured and built its caveat from. `.get` with a default keeps the runner
    # working against a power table that predates the block.
    archive = pt.get("archive") or {}
    pt["provenance"] = {
        "generator": "ppr_power_table_run.py",
        # DERIVED from the values actually used, never hardcoded prose -- a
        # provenance string that restates defaults would keep reading "$3.00 /
        # 2y" after a default changed, i.e. it would lie precisely when it
        # mattered most.
        "pool_definition": (f"usd < ${a.price_ceiling:.2f} AND legal in ANY of "
                            f"({'|'.join(formats)}) AND first paper printing "
                            f">= {a.min_age_days}d old"
                            + (" AND present in the synergy node manifest"
                               if a.graph_filter else
                               " (NO graph-node filter)")),
        "price_ceiling": a.price_ceiling,
        "min_age_days": a.min_age_days,
        "formats": list(formats),
        "graph_filter": a.graph_filter,
        "node_source": ("synergy_node_manifest.json" if a.graph_filter
                        else "none (graph filter off)"),
        "pool_size": len(pool),
        "first_printing_source": "default-cards.json min(released_at), paper non-digital",
        "legality_source": "oracle_cards.json",
        # DERIVED, like every other field above it. This read `4` -- a literal
        # written when the archive held four days -- and shipped inside the
        # committed R2 artifact while the archive spanned 42, alongside a
        # caveat saying the table "supports no verdict". A pre-registration
        # reader quoting that would have been right to conclude it supports
        # nothing (D-2026-08-27-9). The value comes off the power table's own
        # `archive` block rather than a second query, so the provenance line and
        # the caveat cannot disagree.
        "archive_span_days": archive.get("span_days"),
        "archive_first_snapshot": archive.get("first_snapshot"),
        "archive_last_snapshot": archive.get("last_snapshot"),
        "archive_snapshot_count": archive.get("snapshot_count"),
    }
    # A reader must not mistake "required margin +0.0000" for "any positive move
    # wins". It is an artifact of the horizon: when most of the pool moves exactly
    # 0.00% over the window, the median of a K-card draw is 0.00 in almost every
    # resample and the median-uplift statistic has NO RESOLUTION at that K. That
    # is a real, reportable property of the instrument -- and exactly what the
    # power table exists to expose before a threshold is frozen.
    #
    # FIFTH INSTANCE of D-2026-08-27-9 (found while verifying the §1a artifact).
    # These two warnings were measured on a 3-day run and then emitted VERBATIM
    # -- "most cards move exactly 0.00% over 3 days", "hits are so rare (<0.3%)",
    # "with a REAL 21-day window these distributions should spread out" -- inside
    # `hob_power_table_21d_v2.json`, which IS a 21-day run whose worst cell hits
    # at 2.37%. Every clause was false of the artifact carrying it, and that
    # artifact was the figure of record for the pre-registration's primary bar.
    #
    # Both warnings are now CONDITIONAL on the state they describe and quote
    # MEASURED values. A run where the condition does not hold says so, instead
    # of warning about something that is not happening.
    zero_margin = [c for c in pt["cells"]
                   if "skipped" not in c and c["required_uplift_margin"] == 0.0]
    scored = [c for c in pt["cells"] if "skipped" not in c]
    max_hit = max((c["null_hit_rate"] for c in scored), default=0.0)
    zero_p95 = [c for c in scored if c["null_precision_at_k_p95"] == 0.0]
    flat_share = pt.get("pool_flat_share")
    horizon = (f"{pt['pool_flat_share']:.1%} of the measurable pool moved exactly "
               f"0.00% over the {pt['window_days']}-day window "
               f"({pt['pool_flat_count']:,} of {pt['pool_measurable']:,})"
               if flat_share is not None else
               "the flat-share statistic is absent from this power table")
    pt["interpretation"] = {
        "cells_with_zero_required_margin": len(zero_margin),
        "cells_with_zero_null_precision_p95": len(zero_p95),
        "scored_cells": len(scored),
        "max_null_hit_rate": max_hit,
        "horizon_flatness": horizon,
        "warning": (
            "A required_uplift_margin of 0.0000 does NOT mean 'any positive move "
            f"clears the null'. It means the median-uplift statistic has no "
            f"resolution at that K on this window: {horizon}, so most resampled "
            "medians are exactly 0.00. Do not freeze a threshold off a "
            "zero-margin cell -- it is a horizon artifact, not a low bar."
            if zero_margin else
            f"No cell has a required_uplift_margin of 0.0000 ({horizon}), so the "
            "median-uplift statistic has resolution at every K on this grid. The "
            "zero-margin horizon artifact this field exists to warn about is NOT "
            "present in this run."),
        "null_precision_p95_mostly_zero": (
            f"Null precision@K p95 = 0.0000 in {len(zero_p95)} of {len(scored)} "
            f"scored cells: hits are rare enough (max nullHit {max_hit:.4%}) that "
            "a size-K draw usually contains none. If that does not spread out on "
            "a longer window, the metric is not measuring anything at that K."
            if zero_p95 else
            f"Null precision@K p95 is non-zero in every scored cell (max nullHit "
            f"{max_hit:.4%}), so the precision null has spread at every K on this "
            "grid."),
    }
    Path(a.json_out).write_text(
        json.dumps(pt, indent=2, sort_keys=True), encoding="utf-8")
    txt = pb.format_power_table(pt)
    # Heading says WHICH grid: `format_power_table` now renders the
    # p0-floor block (with its own legend) between the main table and
    # this one, so a bare "COLUMN LEGEND" here would read as the floor
    # grid's legend.
    txt += ("\n\n  COLUMN LEGEND -- MAIN (REL x ABS x K) GRID\n"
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
