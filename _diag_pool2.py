"""Diagnostic: dump all config scores for Pool 2 to understand BW Silverquill ranking."""
import json
from stage2_archetype_selector import load_pool, tag_archetypes, enumerate_configs, score_config

with open("stage2_anchor_pools.json", encoding="utf-8") as f:
    data = json.load(f)

pool2 = next(p for p in data["pools"] if p["pool_id"] == "Pool_2")
pool = load_pool(pool2["cards"])
archetype_tags = tag_archetypes(pool)

print(f"Pool 2: {len(pool)} scored cards (incl lands)")
print(f"\nArchetype tag counts:")
for arch, names in archetype_tags.items():
    print(f"  {arch}: {len(names)} cards")

configs = enumerate_configs(pool, archetype_tags)
scored = []
for main_c, splash_c, arch in configs:
    m = score_config(main_c, splash_c, arch, pool, archetype_tags)
    scored.append((main_c, splash_c, arch, m))

scored.sort(key=lambda x: -x[3]["viability_score"])

print(f"\nTop 10 configs:")
for i, (main_c, splash_c, arch, m) in enumerate(scored[:10]):
    c_str = "/".join(sorted(main_c))
    sp_str = f"+{'/'.join(sorted(splash_c))}" if splash_c else ""
    print(f"  #{i+1}: {c_str}{sp_str} | {arch[:25]:25s} | "
          f"score={m['viability_score']:.2f} | "
          f"avg={m['avg_top23']:.2f} | "
          f"arch_prem={m['archetype_premium']:.2f}(raw={m['arch_premium_raw']:.2f},aln={m['color_alignment']:.2f}) | "
          f"removal={m['removal_density']} | fixers={m['fixers_available']} | "
          f"arch_cnt={m['archetype_card_count']} | thin={m['thinness_penalty']:.2f}")

print(f"\nBW Silverquill configs:")
for i, (main_c, splash_c, arch, m) in enumerate(scored):
    if arch == "SOS Silverquill Repartee" and frozenset(["W","B"]) <= main_c:
        c_str = "/".join(sorted(main_c))
        sp_str = f"+{'/'.join(sorted(splash_c))}" if splash_c else ""
        print(f"  #{i+1}: {c_str}{sp_str} | score={m['viability_score']:.2f} | "
              f"avg={m['avg_top23']:.2f} | arch_prem={m['archetype_premium']:.2f} | "
              f"removal={m['removal_density']} | arch_cnt={m['archetype_card_count']}")
