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


def load_manifest_doc(path: str | Path) -> dict:
    """
    Read and VALIDATE the committed manifest; return the whole document.

    This is the single validation path. `load_manifest` (the node set) and
    `--check` (the staleness comparison) both route through it, so no reader
    can bypass the guards -- which is exactly what `--check` did do until
    2026-07-20, having been switched to a raw `json.loads` during a refactor.

    FAILS LOUD on a missing or malformed manifest, naming the generator to run.
    A silent empty set here would quietly empty the B-random pool and every
    downstream null would be computed over nothing -- the exact silent-wrong-
    number failure the §3.2 contract exists to prevent, one layer up.

    Imports nothing sealed; safe for the runner to reach transitively.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"{p} not found. The B-random pool's graph-node filter needs it. "
            f"Regenerate with:  python export_synergy_node_manifest.py  "
            f"(requires a checkout containing the gitignored "
            f"{GRAPH_GLOB} files), or pass --no-graph-filter to build the "
            f"pool without the graph restriction.")
    _FIX = ("Regenerate with:  python export_synergy_node_manifest.py  "
            "(or pass --no-graph-filter to build the pool without the graph "
            "restriction).")
    # The brief says MISSING *or UNREADABLE* must fail loud naming the
    # generator. Unguarded, `json.loads` raises a bare JSONDecodeError and a
    # non-object root raises AttributeError on `.get` -- crashes, but with no
    # hint what file matters or how to fix it. Those are exactly the
    # "unreadable" half of the clause, so they are wrapped.
    try:
        raw = p.read_text(encoding="utf-8")
    except OSError as e:
        raise ValueError(f"{p} could not be read ({e}). {_FIX}") from e
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"{p} is not valid JSON ({e}). {_FIX}") from e
    if not isinstance(data, dict):
        raise ValueError(
            f"{p} root is a {type(data).__name__}, expected an object with an "
            f"'oracle_ids' key. {_FIX}")
    ids = data.get("oracle_ids")
    if not isinstance(ids, list) or not ids:
        raise ValueError(
            f"{p} has no non-empty 'oracle_ids' list (found "
            f"{type(ids).__name__}). Refusing to build a pool from an empty "
            f"or malformed manifest. {_FIX}")
    # Element types matter: a list of ints is a well-formed non-empty list that
    # matches NO oracle_id, so the filter would silently yield an EMPTY pool --
    # the precise failure this loader claims to prevent, reached through the
    # guarded path. Caught downstream by power_table's empty-pool guard, but
    # with an error that misdiagnoses the cause.
    bad = [x for x in ids if not isinstance(x, str)][:3]
    if bad:
        raise ValueError(
            f"{p} 'oracle_ids' contains non-string entries (e.g. {bad!r}); "
            f"oracle_ids must be strings or the pool filter matches nothing. "
            f"{_FIX}")
    # node_count is written as provenance; use it as a CHECKSUM rather than
    # decoration, so a hand-edited or truncated manifest is caught here.
    declared = data.get("node_count")
    if declared is not None:
        # `isinstance(declared, int)` alone would FAIL OPEN on a string "99" --
        # a type-drifted manifest would skip the checksum entirely. A present
        # node_count must be a usable int AND agree.
        if isinstance(declared, bool) or not isinstance(declared, int):
            raise ValueError(
                f"{p} has a non-integer node_count ({declared!r}); it is a "
                f"checksum, not decoration. {_FIX}")
        # Compare against the DISTINCT count: this function returns a set, so a
        # duplicate-bearing manifest would pass a plain len() check and then
        # deliver a smaller pool than it declares. Hand-editing is exactly how
        # duplicates arrive, and catching that is this guard's stated purpose.
        if declared != len(set(ids)):
            raise ValueError(
                f"{p} declares node_count={declared} but carries "
                f"{len(set(ids))} distinct oracle_ids "
                f"({len(ids)} entries, {len(ids) - len(set(ids))} duplicate) "
                f"-- the manifest is internally inconsistent. {_FIX}")
    return data


def load_manifest(path: str | Path) -> set[str]:
    """The node set. Thin wrapper over `load_manifest_doc`, which holds the
    validation -- so every reader, including `--check`, gets the same guards."""
    return set(load_manifest_doc(path)["oracle_ids"])


def compare_manifests(committed: dict, live: dict) -> list[str]:
    """
    Compare a committed manifest against a freshly-built one; return a list of
    human-readable staleness problems (empty == consistent).

    Split out of `main` so `--check` has regression coverage WITHOUT needing the
    gitignored `.pkl`. It previously lived inline, which meant the provenance
    comparison -- the whole point of the check -- could be deleted with no test
    failing. "The feature works but nothing pins it" is the same class of gap as
    the wiring misses already on this branch's record.

    Compares the NODE SET plus `schema`, `node_count`, `source_graph_count`
    and `source_graph_node_counts`. NOT compared: `generated_by`, `source_glob`,
    `description` and `provenance_note` -- all static prose or module constants
    that carry no state which can go stale.

    Asymmetric by design: only the COMMITTED document has passed
    `load_manifest_doc` (`--check` routes it through first), so it is read
    defensively with `.get`; `live` comes straight from `build_manifest` and is
    indexed directly.

    NOTE `node_count` can only differ ALONE when the committed value is absent
    -- the loader already enforces `node_count == len(set(oracle_ids))`, so a
    present-but-stale count is rejected upstream and never reaches here.

    Node-set equality alone is not enough: adding a 25th graph whose nodes are
    a subset of the existing union leaves the set identical while
    `source_graph_count` silently goes stale -- a manifest whose provenance
    lies, which this artifact has been burned by before.
    """
    problems: list[str] = []
    c_ids, l_ids = set(committed.get("oracle_ids") or []), set(live["oracle_ids"])
    if c_ids != l_ids:
        # Report BOTH directions -- "counts match" is not "sets match".
        problems.append(
            f"node set differs. committed={len(c_ids)} live={len(l_ids)} "
            f"only_in_committed={len(c_ids - l_ids)} "
            f"only_in_live={len(l_ids - c_ids)}")

    # A format change must not be reported as "provenance consistent": a v1
    # manifest read against a v2 generator is not comparable field-by-field.
    c_schema, l_schema = committed.get("schema"), live["schema"]
    if c_schema != l_schema:
        problems.append(
            f"'schema' differs: committed={c_schema!r} live={l_schema!r} -- "
            f"the manifest format changed; regenerate rather than trusting it")

    # node_count is provenance AND a load-blocking checksum. See the docstring
    # note: a PRESENT-but-stale count is rejected by load_manifest_doc before
    # this runs, so this branch is what catches an ABSENT one.
    c_nc, l_nc = committed.get("node_count"), live["node_count"]
    if c_nc != l_nc:
        problems.append(
            f"provenance 'node_count' is stale: committed={c_nc!r} "
            f"live={l_nc!r}")

    c_n, l_n = committed.get("source_graph_count"), live["source_graph_count"]
    if c_n != l_n:
        problems.append(
            f"provenance 'source_graph_count' is stale: committed={c_n!r} "
            f"live={l_n!r}")

    c_pg = committed.get("source_graph_node_counts") or {}
    l_pg = live["source_graph_node_counts"]
    if c_pg != l_pg:
        # Say WHAT differs, not just THAT it differs -- a message reading
        # "committed 24 graphs, live 24" is true and useless.
        added = sorted(set(l_pg) - set(c_pg))
        removed = sorted(set(c_pg) - set(l_pg))
        changed = sorted(k for k in set(c_pg) & set(l_pg) if c_pg[k] != l_pg[k])
        detail = []
        if added:
            detail.append(f"graphs added: {added}")
        if removed:
            detail.append(f"graphs removed: {removed}")
        if changed:
            detail.append("node counts changed: " + ", ".join(
                f"{k} {c_pg[k]}->{l_pg[k]}" for k in changed))
        problems.append("provenance 'source_graph_node_counts' is stale ("
                        + "; ".join(detail or ["contents differ"]) + ")")
    return problems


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

    # Check the cheap precondition BEFORE the expensive sealed read: unpickling
    # 24 graphs merely to report a missing manifest makes --check unusable in
    # precisely the clean-clone scenario the manifest exists for.
    if a.check and not out.exists():
        print(f"CHECK FAIL: {out} does not exist. "
              f"Regenerate with: python export_synergy_node_manifest.py")
        return 1

    manifest = build_manifest(root)
    print(f"graphs: {manifest['source_graph_count']}   "
          f"distinct nodes: {manifest['node_count']}")

    if a.check:
        # Validate the committed doc through the SAME guards the runner uses.
        # Extracting compare_manifests originally replaced this with a raw
        # json.loads, which silently undid the fail-loud fix on this path:
        # corrupt JSON raised a bare JSONDecodeError and a non-object root an
        # AttributeError, neither naming the generator.
        try:
            committed_doc = load_manifest_doc(out)
        except (ValueError, OSError) as e:
            print(f"CHECK FAIL: committed manifest is unusable -- {e}")
            return 1
        problems = compare_manifests(committed_doc, manifest)
        if not problems:
            print(f"CHECK PASS: committed manifest matches the live graphs "
                  f"({manifest['node_count']} nodes, "
                  f"{manifest['source_graph_count']} graphs, "
                  f"provenance consistent)")
            return 0
        for line in problems:
            print(f"CHECK FAIL: {line}")
        print("Regenerate with: python export_synergy_node_manifest.py")
        return 1

    write_manifest(manifest, out)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
