"""
b2_smoke_test.py — B2 smoke test: load all 24 deployed synergy graphs.

Verifies that every engine's graph file loads without exception via the same
load_graph() path that Streamlit uses. Run from the repo root.

Usage:
    python scripts/b2_smoke_test.py
"""
import sys
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from role_taxonomy import ALL_ENGINES
from synergy_graph import load_graph


def slug(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()


results = []
all_pass = True
repo_root = Path(__file__).resolve().parent.parent

for engine in ALL_ENGINES.values():
    s = slug(engine.name)
    p = repo_root / f"synergy_graph_{s}.pkl"
    try:
        g = load_graph(p)
        if g is None:
            status = f"FAIL (returned None)"
            all_pass = False
        else:
            status = f"PASS nodes={g.number_of_nodes()} edges={g.number_of_edges()}"
    except Exception as e:
        status = f"FAIL {type(e).__name__}: {e}"
        all_pass = False
    results.append((s, status))
    tag = "OK  " if status.startswith("PASS") else "FAIL"
    print(f"  [{tag}] {s}: {status}")

print()
pass_count = sum(1 for _, s in results if s.startswith("PASS"))
print(f"B2 result: {'PASS' if all_pass else 'FAIL'} ({pass_count}/24 loaded OK)")
sys.exit(0 if all_pass else 1)
