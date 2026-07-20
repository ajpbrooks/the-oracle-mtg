#!/usr/bin/env python3
"""
export_synergy_node_manifest.py -- export the synergy-graph node set to a flat,
committed JSON manifest.

Brief: ppr_node_manifest_refactor_code_kickoff_2026-07-20.md (Anthony-ratified
2026-07-20, resolving the RULE-1 flag raised in ppr_power_table_run.py).

=============================================================================
THIS IS THE ONLY FILE IN THE PRICE TRACK PERMITTED TO IMPORT `synergy_graph`.
=============================================================================
The acknowledged, isolated, run-once sealed read lives here and nowhere else.
`tests/test_ppr_backtest.py` asserts that `ppr_power_table_run.py` and
`ppr_backtest.py` contain no such import, no `sys.path` mutation and no
`__main__` hack -- so if a future change reintroduces the coupling elsewhere,
the suite fails.

WHY a manifest at all (brief §1): the runner used to unpickle 24 sealed
`synergy_graph_*.pkl` files purely to obtain a SET OF ORACLE_IDs. That dragged
`synergy_graph.NodeData` onto the path via a `sys.path` + `__main__` mutation,
which (1) coupled the price track to the sealed substrate it is supposed to be
independent of, (2) broke if `NodeData` ever changed shape, and (3) could not
work from a clean clone at all, because the `.pkl` are gitignored. A flat
committed manifest fixes all three.

READ-ONLY over the `.pkl`. Modifies no sealed file. Writes exactly one output.

Determinism: oracle_ids are sorted; the graph file list is sorted; the JSON is
written with sorted keys. Same inputs -> byte-identical manifest.

Usage:
    python export_synergy_node_manifest.py                    # write the manifest
    python export_synergy_node_manifest.py --check            # verify, write nothing
"""

from __future__ import annotations

import argparse
import glob as _glob
import json
import pickle
import sys
from pathlib import Path

MANIFEST_NAME = "synergy_node_manifest.json"
GRAPH_GLOB = "synergy_graph_*.pkl"


def load_graph_nodes(root: Path) -> tuple[set[str], dict[str, int]]:
    """
    Union the node ids across every `synergy_graph_*.pkl`, read-only.

    The pickles reference `NodeData` as a `__main__` attribute, so the class
    must be resolvable there before `pickle.load` -- which is the entire reason
    the sealed import exists, and the entire reason this generator is isolated.
    Nothing in `synergy_graph` is invoked and no sealed file is modified.

    Returns (union_of_node_ids, {graph_filename: node_count}).
    """
    sys.path.insert(0, str(root))
    import synergy_graph  # THE sanctioned sealed read -- see the module header
    sys.modules["__main__"].NodeData = synergy_graph.NodeData

    paths = sorted(_glob.glob(str(root / GRAPH_GLOB)))
    if not paths:
        raise FileNotFoundError(
            f"no {GRAPH_GLOB} found under {root}. The graphs are gitignored; "
            f"this generator can only run in a checkout that has them.")

    nodes: set[str] = set()
    per_graph: dict[str, int] = {}
    for p in paths:
        with open(p, "rb") as fh:
            g = pickle.load(fh)
        ids = set(g.nodes())
        per_graph[Path(p).name] = len(ids)
        nodes |= ids
    return nodes, per_graph


def assemble_manifest(nodes: set[str], per_graph: dict[str, int]) -> dict:
    """
    Pure assembly of the manifest dict from an already-loaded node set.

    Split out from `build_manifest` so the sorting and the count-consistency
    can be unit-tested WITHOUT the gitignored `.pkl` -- otherwise the only test
    of this logic would be the committed artifact itself, which cannot catch a
    generator that would produce a bad manifest on the NEXT run.
    """
    return {
        "schema": "synergy_node_manifest/v1",
        "description": ("Flat union of synergy-graph node oracle_ids, exported "
                        "so the PPR price track can build its B-random pool "
                        "without importing sealed pipeline code."),
        "generated_by": "export_synergy_node_manifest.py",
        "source_glob": GRAPH_GLOB,
        "source_graph_count": len(per_graph),
        "source_graph_node_counts": dict(sorted(per_graph.items())),
        "node_count": len(nodes),
        "provenance_note": (
            "Derived from the gitignored synergy_graph_*.pkl present in the "
            "main checkout at generation time. Those pickles are NOT in version "
            "control, so this manifest is the committed record of that node "
            "set -- regenerating it requires a checkout that has the graphs. "
            "The union is over node identity only; no edge, weight or NodeData "
            "attribute is read or reproduced here."),
        # Sorted: the manifest is a committed artifact and must be diffable and
        # byte-stable across regenerations.
        "oracle_ids": sorted(nodes),
    }


def build_manifest(root: Path) -> dict:
    """Load the graphs (the sealed read) and assemble the manifest."""
    nodes, per_graph = load_graph_nodes(root)
    return assemble_manifest(nodes, per_graph)


def write_manifest(manifest: dict, path: Path) -> None:
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def load_manifest(path: str | Path) -> set[str]:
    """
    Read the committed manifest and return the node oracle_id set.

    FAILS LOUD on a missing or malformed manifest, naming the generator to run.
    A silent empty set here would quietly empty the B-random pool and every
    downstream null would be computed over nothing -- the exact silent-wrong-
    number failure the §3.2 contract exists to prevent, one layer up.

    This function is imported by the runner; it does NOT import synergy_graph.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"{p} not found. The B-random pool's graph-node filter needs it. "
            f"Regenerate with:  python export_synergy_node_manifest.py  "
            f"(requires a checkout containing the gitignored "
            f"{GRAPH_GLOB} files), or pass --no-graph-filter to build the "
            f"pool without the graph restriction.")
    data = json.loads(p.read_text(encoding="utf-8"))
    ids = data.get("oracle_ids")
    if not isinstance(ids, list) or not ids:
        raise ValueError(
            f"{p} has no non-empty 'oracle_ids' list (found "
            f"{type(ids).__name__}). Refusing to build a pool from an empty "
            f"or malformed manifest; regenerate with "
            f"export_synergy_node_manifest.py")
    return set(ids)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default=None,
                    help=f"output path (default <root>/{MANIFEST_NAME})")
    ap.add_argument("--check", action="store_true",
                    help="compare the live .pkl node set against the committed "
                         "manifest and report; write nothing")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    out = Path(a.out) if a.out else root / MANIFEST_NAME

    manifest = build_manifest(root)
    print(f"graphs: {manifest['source_graph_count']}   "
          f"distinct nodes: {manifest['node_count']}")

    if a.check:
        if not out.exists():
            print(f"CHECK FAIL: {out} does not exist")
            return 1
        committed = load_manifest(out)
        live = set(manifest["oracle_ids"])
        if committed == live:
            print(f"CHECK PASS: committed manifest matches the live graphs "
                  f"({len(live)} nodes)")
            return 0
        # Report BOTH directions -- "counts match" is not "sets match".
        print(f"CHECK FAIL: manifest != live graphs. "
              f"committed={len(committed)} live={len(live)} "
              f"only_in_committed={len(committed - live)} "
              f"only_in_live={len(live - committed)}")
        return 1

    write_manifest(manifest, out)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
