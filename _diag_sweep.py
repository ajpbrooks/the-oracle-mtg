"""Fine parameter sweep: find the MAX achievable n_hit across the Silverquill-scoped
lever space (L1 threshold N x L2 fuel-weight x depth target), and record which pools
each setting satisfies. Determines whether Pool_2 (hold) and Pool_5 (flip) can ever be
satisfied together, or whether they are mutually exclusive (and Pool_3 unreachable)."""
import os, sys, json
from pathlib import Path
os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage2_archetype_selector as s2
from stage2_silverquill_experiment import make_patched_tag, make_patched_premium, _ORIG_TAG, _ORIG_PREM, POOLS


def evaluate(N, w, target):
    s2.tag_archetypes = make_patched_tag(N)
    s2._archetype_premium = make_patched_premium(w, target)
    hits = {}
    for p in POOLS:
        res = s2.select_archetypes(p["cards"], top_n=1)
        top = res[0]
        hits[p["pool_id"]] = (sorted(top["main_colors"]) == sorted(p["expected_main_colors"])
                              and top["archetype"] == p["expected_archetype"])
    s2.tag_archetypes = _ORIG_TAG
    s2._archetype_premium = _ORIG_PREM
    return hits


grid = []
for N in [None, 2, 3]:
    for w in [None, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
        for target in [5, 6, 7]:
            if w is None and target != 7:
                continue  # target irrelevant when L2 off
            grid.append((N, w, target))

best = 0
rows = []
pool_ids = [p["pool_id"] for p in POOLS]
for (N, w, target) in grid:
    hits = evaluate(N, w, target)
    n = sum(hits.values())
    rows.append((n, N, w, target, hits))
    best = max(best, n)

# Show all settings achieving the best n_hit, plus any that hold Pool_2 AND flip Pool_5.
print(f"MAX achievable n_hit across the Silverquill-scoped lever space: {best}/6\n")
print("All settings at the max, and whether Pool_2(hold)+Pool_5(flip) co-occur:")
print(f"  {'n':>2} {'N':>4} {'w':>4} {'tgt':>3}  " + " ".join(f"{pid[-1]}" for pid in pool_ids) + "   P2&P5?")
seen = set()
for n, N, w, target, hits in sorted(rows, key=lambda r: -r[0]):
    if n < best:
        break
    key = tuple(hits.values())
    if key in seen:
        continue
    seen.add(key)
    flags = " ".join("Y" if hits[pid] else "." for pid in pool_ids)
    p2p5 = "YES" if (hits["Pool_2"] and hits["Pool_5"]) else "no"
    print(f"  {n:>2} {str(N):>4} {str(w):>4} {target:>3}  {flags}   {p2p5}")

# Explicitly: does ANY setting hold Pool_2 AND flip Pool_5 (=Pool_5 hit)?
any_both = [(N, w, target) for n, N, w, target, hits in rows
            if hits["Pool_2"] and hits["Pool_5"]]
print(f"\nSettings satisfying BOTH Pool_2 (hold Silverquill) AND Pool_5 (flip to Prismari): "
      f"{len(any_both)}")
# Does ANY setting get Pool_3 -> Witherbloom?
any_p3 = [(N, w, target) for n, N, w, target, hits in rows if hits["Pool_3"]]
print(f"Settings achieving Pool_3 -> Witherbloom: {len(any_p3)}")
