"""Dump per-card base_quality for every pool (cwd decides cache regime).
Used to (a) show the warm-cache vs cold base_quality deltas that drive the
Pool_5 flip, and (b) localize any cross-version base_quality differences."""
import contextlib, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stage2_archetype_selector import load_pool

def quiet():
    return contextlib.redirect_stderr(open(os.devnull, "w", encoding="utf-8"))

pools = json.loads(Path("stage2_anchor_pools.json").read_text(encoding="utf-8"))["pools"]
out = {}
for p in pools:
    with quiet():
        scored = load_pool(p["cards"])
    out[p["pool_id"]] = {c.name: round(c.base_quality, 6) for c in scored}
print(json.dumps(out, indent=0, sort_keys=True))
