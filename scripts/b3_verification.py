"""
b3_verification.py — Code-level B3 verification.

Verifies the no-fallback condition for all UI-accessible engines:
  1. graph_path_for(engine).exists() is True — path exists on disk.
  2. load_graph(path) returns non-None — graph loads successfully.

When both hold, oracle_app.py sets G = get_graph(str(gpath)) which returns
a non-None graph, so the `if G is None:` fallback in Synergy Finder and
Bridge Cards tabs does NOT fire.

This script tests the 9 UI-accessible engines (5 SOS + 4 TMNT) that are
reachable via the sidebar Set selector. The remaining 15 generic engines
(Aristocrats, Lifegain, etc.) have no set_tag and are not UI-selectable;
their graphs are deployed and loadable (confirmed by b2_smoke_test.py) but
would require a UI change to expose.

Run from the repo root:
    python scripts/b3_verification.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from role_taxonomy import available_set_tags, engines_for_set
from synergy_graph import graph_path_for, load_graph

results = []
all_pass = True

for set_tag in available_set_tags():
    for engine_name, engine in engines_for_set(set_tag).items():
        gpath = graph_path_for(engine)
        exists = gpath.exists()
        if exists:
            g = load_graph(gpath)
            ok = g is not None
            desc = (
                f"EXISTS + LOADED (nodes={g.number_of_nodes()}, edges={g.number_of_edges()})"
                if ok
                else "EXISTS but load returned None"
            )
        else:
            ok = False
            desc = f"MISSING: {gpath}"
        tag = "PASS" if ok else "FAIL"
        if not ok:
            all_pass = False
        print(f"  [{tag}] Set={set_tag} | {engine_name}: {desc}")
        results.append((set_tag, engine_name, ok))

print()
ui_engines = len(results)
pass_count = sum(1 for _, _, ok in results if ok)
print(f"UI-accessible engines: {ui_engines}")
print(f"B3 code-level result: {'PASS' if all_pass else 'FAIL'} ({pass_count}/{ui_engines} non-fallback conditions met)")
print()
print("Interpretation: graph_path_for(e).exists() AND load_graph() non-None")
print("=> oracle_app.py 'if G is None' fallback will NOT fire for any of these engines.")
sys.exit(0 if all_pass else 1)
