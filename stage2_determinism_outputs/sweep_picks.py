"""Lean pick-only probe for the hash-seed sweep. Prints one line per pool:
   <pool> <#1 main+splash> <archetype> <viability>
plus a stable digest of EVERY config's viability across all pools (so any
score change anywhere shows up, not just the #1 flip)."""
import contextlib, hashlib, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stage2_archetype_selector import (
    select_archetypes, load_pool, tag_archetypes, enumerate_configs, score_config,
)

def quiet():
    return contextlib.redirect_stderr(open(os.devnull, "w", encoding="utf-8"))

pools = json.loads(Path("stage2_anchor_pools.json").read_text(encoding="utf-8"))["pools"]
seed = os.environ.get("PYTHONHASHSEED", "?")
lines, digest_rows = [], []
for p in pools:
    pid = p["pool_id"]
    with quiet():
        res = select_archetypes(p["cards"], top_n=3)
        scored = load_pool(p["cards"])
        tags = tag_archetypes(scored)
        cfgs = enumerate_configs(scored, tags)
        for mc, sp, a in cfgs:
            m = score_config(mc, sp, a, scored, tags)
            digest_rows.append((
                "".join(sorted(mc)), "".join(sorted(sp)), a,
                m["viability_score"], m["raw_score"], m["avg_top23"],
                m["archetype_premium"],
            ))
    r = res[0]
    pk = "".join(r["main_colors"]) + ("+" + "".join(r["splash_colors"]) if r["splash_colors"] else "")
    lines.append(f"{pid}:{pk}:{r['archetype']}:{r['viability_score']}")
digest_rows.sort()
digest = hashlib.sha256(repr(digest_rows).encode()).hexdigest()[:16]
print(f"seed={seed} digest={digest} | " + " | ".join(lines))
