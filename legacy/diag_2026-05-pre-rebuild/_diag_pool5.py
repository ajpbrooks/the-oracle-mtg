"""Diagnostic: dump all config scores for Pool 5 to understand BW vs UR bias."""
import json
from pathlib import Path
from stage2_archetype_selector import load_pool, tag_archetypes, enumerate_configs, score_config

with open("stage2_anchor_pools.json", encoding="utf-8") as f:
    data = json.load(f)

pool5 = next(p for p in data["pools"] if p["pool_id"] == "Pool_5")
pool = load_pool(pool5["cards"])
archetype_tags = tag_archetypes(pool)

print(f"Pool 5: {len(pool)} scored cards (incl lands)")
print(f"\nArchetype tag counts (all pool cards):")
for arch, names in archetype_tags.items():
    print(f"  {arch}: {len(names)} cards")

configs = enumerate_configs(pool, archetype_tags)
print(f"\nTotal configs: {len(configs)}")

scored = []
for main_c, splash_c, arch in configs:
    m = score_config(main_c, splash_c, arch, pool, archetype_tags)
    scored.append((main_c, splash_c, arch, m))

scored.sort(key=lambda x: -x[3]["viability_score"])

print(f"\nAll configs sorted by score (top 20):")
for main_c, splash_c, arch, m in scored[:20]:
    c_str = "/".join(sorted(main_c))
    sp_str = f"+{'/'.join(sorted(splash_c))}" if splash_c else ""
    print(f"  {c_str}{sp_str} | {arch[:25]:25s} | "
          f"score={m['viability_score']:.2f} | "
          f"avg={m['avg_top23']:.2f} | "
          f"arch_prem={m['archetype_premium']:.2f}(raw={m['arch_premium_raw']:.2f},aln={m['color_alignment']:.2f}) | "
          f"removal={m['removal_density']} | "
          f"arch_cnt={m['archetype_card_count']}")

print(f"\nFinding UR Prismari configs:")
for main_c, splash_c, arch, m in scored:
    if frozenset(["R","U"]) == main_c and arch == "SOS Prismari Opus":
        c_str = "/".join(sorted(main_c))
        sp_str = f"+{'/'.join(sorted(splash_c))}" if splash_c else ""
        rank = scored.index((main_c, splash_c, arch, m)) + 1
        print(f"  #{rank}: {c_str}{sp_str} | score={m['viability_score']:.2f} | "
              f"avg={m['avg_top23']:.2f} | arch_prem={m['archetype_premium']:.2f} | "
              f"removal={m['removal_density']} | arch_cnt={m['archetype_card_count']}")
