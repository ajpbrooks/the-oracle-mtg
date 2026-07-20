#!/usr/bin/env python3
"""
tests/test_ppr_manifest_parity.py -- LIVE-DATA parity gate for the node manifest
refactor (brief: ppr_node_manifest_refactor_code_kickoff_2026-07-20.md §3).

=============================================================================
THIS IS A SEPARATE GATE, NOT PART OF THE UNIT SUITE -- AND DELIBERATELY SO.
=============================================================================
`tests/test_ppr_backtest.py` must never touch the live archive (§7: the 4-day
archive has no signal, so a metric asserted against it would be asserting
noise), and T13 verifies that property at runtime. But the DoD's parity numbers
-- 15,793 with the graph filter on, 23,453 with it off, both at t0=2026-07-16 --
are by definition live-archive facts. Putting them in the unit suite would break
the very guarantee that makes that suite trustworthy.

So they live here. This file reads:
  - price_history.sqlite   (READ-ONLY, mode=ro URI)
  - default-cards.json, oracle_cards.json
  - synergy_node_manifest.json           (committed)
  - synergy_graph_*.pkl                  (GITIGNORED -- absent in a clean clone)

The .pkl-vs-manifest parity check SKIPS (loudly, without failing) when the
graphs are absent, because a clean clone legitimately has no .pkl -- that is the
entire point of the refactor. It is a hard check whenever they ARE present.

Run:  python tests/test_ppr_manifest_parity.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ppr_backtest as pb            # noqa: E402
import ppr_power_table_run as run    # noqa: E402
import export_synergy_node_manifest as ex  # noqa: E402

FAILURES: list[str] = []
SKIPS: list[str] = []

T0 = "2026-07-16"
EXPECTED_NODES = 20757        # findings §3.5 / manifest
EXPECTED_POOL_ON = 15793      # brief §3: graph filter ON
EXPECTED_POOL_OFF = 23453     # brief §3: pre-graph-filter pool @ 2026-07-16


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" -- {detail}" if detail else ""))
    if not ok:
        FAILURES.append(label)


def skip(label: str, why: str) -> None:
    print(f"  [SKIP] {label} -- {why}")
    SKIPS.append(label)


def main() -> int:
    print("=" * 70)
    print("tests/test_ppr_manifest_parity.py -- LIVE-DATA gate (reads the archive)")
    print("=" * 70)

    manifest_nodes = ex.load_manifest(ROOT / ex.MANIFEST_NAME)
    check(f"P1 manifest holds {EXPECTED_NODES} nodes",
          len(manifest_nodes) == EXPECTED_NODES, str(len(manifest_nodes)))

    # --- P2 MEMBERSHIP PARITY: manifest set == live .pkl node set -----------
    graphs = sorted(ROOT.glob(ex.GRAPH_GLOB))
    if not graphs:
        skip("P2 manifest == live .pkl node set",
             f"no {ex.GRAPH_GLOB} present (expected in a clean clone; the "
             f"manifest exists so the pool does not need them)")
    else:
        pkl_nodes, per_graph = ex.load_graph_nodes(ROOT)
        # Set equality, not count equality -- "same size" is not "same members",
        # and it is the members the pool filter actually uses.
        check("P2 manifest node set == live .pkl node set (EXACT)",
              manifest_nodes == pkl_nodes,
              f"manifest={len(manifest_nodes)} pkl={len(pkl_nodes)} "
              f"only_manifest={len(manifest_nodes - pkl_nodes)} "
              f"only_pkl={len(pkl_nodes - manifest_nodes)}")
        check(f"P2 graph count is {len(per_graph)}", len(per_graph) == 24,
              str(len(per_graph)))

    # --- P3/P4 TOGGLE PARITY against the live archive -----------------------
    db = ROOT / "price_history.sqlite"
    if not db.exists():
        skip("P3/P4 pool parity", "price_history.sqlite absent")
    else:
        first = run.load_first_printing(ROOT / "default-cards.json")
        legal = run.load_legalities(ROOT / "oracle_cards.json")
        conn = pb.connect_readonly(db)
        try:
            pool_on = pb.build_b_random_pool(conn, T0, first, legal,
                                             manifest_nodes, graph_filter=True)
            pool_off = pb.build_b_random_pool(conn, T0, first, legal, None,
                                              graph_filter=False)
            check(f"P3 graph filter ON  -> {EXPECTED_POOL_ON} @ {T0}",
                  len(pool_on) == EXPECTED_POOL_ON, str(len(pool_on)))
            check(f"P4 graph filter OFF -> {EXPECTED_POOL_OFF} @ {T0}",
                  len(pool_off) == EXPECTED_POOL_OFF, str(len(pool_off)))
            # ON must be a strict SUBSET of OFF -- the filter may only remove.
            # A mere count comparison would miss a filter that swapped members.
            check("P5 the ON pool is a strict subset of the OFF pool",
                  set(pool_on) < set(pool_off),
                  f"on-not-in-off={len(set(pool_on) - set(pool_off))}")
            # And the pool built from the manifest must equal the pool built
            # from the live graphs -- the actual refactor claim.
            if graphs:
                pool_pkl = pb.build_b_random_pool(conn, T0, first, legal,
                                                  pkl_nodes, graph_filter=True)
                check("P6 manifest-built pool == .pkl-built pool (identical list)",
                      pool_on == pool_pkl,
                      f"manifest={len(pool_on)} pkl={len(pool_pkl)}")
            else:
                skip("P6 manifest-built pool == .pkl-built pool", "no .pkl present")
        finally:
            conn.close()

    # --- P7 the committed artifact still describes this pool ----------------
    art = ROOT / "ppr_power_table_archive.json"
    if art.exists():
        a = json.loads(art.read_text(encoding="utf-8"))
        check("P7 committed artifact's pool matches the ON pool",
              a["pool_measurable"] == EXPECTED_POOL_ON, str(a["pool_measurable"]))
        check("P7 committed artifact records the manifest as its node source",
              a["provenance"]["node_source"] == "synergy_node_manifest.json"
              and a["provenance"]["graph_filter"] is True,
              str(a["provenance"].get("node_source")))

    print("\n" + "=" * 70)
    if FAILURES:
        print(f"OVERALL: FAIL — {len(FAILURES)} check(s) failed:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    # A gate that prints "PASS — parity holds" when the parity checks did not
    # RUN is a reporting hazard: deleting or renaming the .pkl would turn the
    # refactor's central claim into a green PASS, and that line could be pasted
    # into a sign-off. Skips get their own verdict word, and the exit code stays
    # 0 only because skipping is legitimate on a clean clone (§3's
    # reproducibility item REQUIRES the manifest to work without the graphs).
    if SKIPS:
        print(f"OVERALL: PASS (INCOMPLETE) — {len(SKIPS)} check(s) SKIPPED, "
              f"membership parity NOT verified in this environment:")
        for k in SKIPS:
            print(f"  - {k}")
        print("  The .pkl are gitignored, so this is expected on a clean clone "
              "— but do NOT report this run as parity-verified. Run it in a "
              "checkout containing the graphs to verify parity.")
        return 0
    print("OVERALL: PASS — manifest parity holds (all checks executed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
