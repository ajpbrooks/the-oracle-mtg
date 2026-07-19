"""
probe_determinism.py -- Stage 2 determinism investigation harness (§1)
======================================================================
Brief: stage2_pick_determinism_fix_code_kickoff.md (2026-06-25).

Runs the 6-pool Stage 2 snapshot and dumps, for cross-environment diffing:
  - the official #1 pick + top-3 per pool (via select_archetypes)
  - EVERY config's full metrics (replicating select_archetypes' internal loop
    with the same functions) -- canonical-keyed + stably sorted so two runs
    diff cleanly
  - a head-to-head for the borderline near-tie pools (Pool_3, Pool_5): the two
    top contenders, their viability, their top-23 composition (names + quality),
    and which top-23 cards are archetype-tagged

Output: JSON to stdout (machine-diffable) + a short human summary to stderr.

Usage (compare across hash seeds, same interpreter):
    PYTHONHASHSEED=0 python stage2_determinism_outputs/probe_determinism.py > seed0.json
    PYTHONHASHSEED=1 python stage2_determinism_outputs/probe_determinism.py > seed1.json
    # then diff seed0.json seed1.json

Read-only: no scoring, threshold, or engine code is touched. Pure observation.
Run in the no-key rules-fallback regime (ANTHROPIC_API_KEY unset) -- the canonical
snapshot regime.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Mute Stage 1 [LLM OVERRIDE FAIL] noise on stderr; we assert on returned dicts.
import contextlib

from stage2_archetype_selector import (  # noqa: E402
    select_archetypes,
    load_pool,
    tag_archetypes,
    enumerate_configs,
    score_config,
    _color_set_key,
)

ANCHOR_POOLS = Path("stage2_anchor_pools.json")
NEAR_TIE_POOLS = ("Pool_3", "Pool_5")


def _cfg_key(main_colors, splash_colors, archetype):
    """Canonical, hash-order-independent key for a config."""
    return (
        "".join(sorted(main_colors)),
        "".join(sorted(splash_colors)),
        archetype,
    )


def _quiet():
    devnull = open(os.devnull, "w", encoding="utf-8")
    return contextlib.redirect_stderr(devnull)


def _official_pick(pool_cards):
    """The real Stage 2 output (top-3) via the production entry point."""
    with _quiet():
        res = select_archetypes(pool_cards, top_n=3)
    top3 = [
        {
            "rank": r["rank"],
            "main_colors": r["main_colors"],
            "splash_colors": r["splash_colors"],
            "archetype": r["archetype"],
            "viability_score": r["viability_score"],
        }
        for r in res
    ]
    pick = top3[0] if top3 else None
    return pick, top3


def _all_config_metrics(pool_cards):
    """Replicate select_archetypes' internal scoring loop (same functions) to
    expose EVERY config's metrics, stably sorted by canonical key."""
    with _quiet():
        scored = load_pool(pool_cards)
        tags = tag_archetypes(scored)
        configs = enumerate_configs(scored, tags)
        rows = []
        for main_colors, splash_colors, archetype in configs:
            m = score_config(main_colors, splash_colors, archetype, scored, tags)
            rows.append({
                "key": _cfg_key(main_colors, splash_colors, archetype),
                "viability_score": m["viability_score"],
                "raw_score": m["raw_score"],
                "avg_top23": m["avg_top23"],
                "archetype_premium": m["archetype_premium"],
                "arch_premium_raw": m["arch_premium_raw"],
                "color_alignment": m["color_alignment"],
                "removal_density": m["removal_density"],
                "fixers_available": m["fixers_available"],
                "curve_coverage": m["curve_coverage"],
                "thinness_penalty": m["thinness_penalty"],
                "splash_bomb_value": m["splash_bomb_value"],
                "card_count_in_colors": m["card_count_in_colors"],
                "archetype_card_count": m["archetype_card_count"],
            })
    # Stable sort by canonical key so two runs are line-diffable.
    rows.sort(key=lambda r: r["key"])
    # tag sets (content only -- sorted so order-independent)
    tag_dump = {a: sorted(names) for a, names in sorted(tags.items())}
    return rows, tag_dump


def _head_to_head(pool_cards, contenders):
    """For a near-tie pool, dump the top contenders' full metrics + top-23
    composition so the margin and the order-sensitive locus are visible."""
    with _quiet():
        scored = load_pool(pool_cards)
        tags = tag_archetypes(scored)
        out = []
        for main_colors, splash_colors, archetype in contenders:
            m = score_config(frozenset(main_colors), frozenset(splash_colors),
                             archetype, scored, tags)
            top23 = m["top23"]
            arch_names = tags.get(archetype, set())
            out.append({
                "config": _cfg_key(main_colors, splash_colors, archetype),
                "viability_score": m["viability_score"],
                "raw_score": m["raw_score"],
                "avg_top23": m["avg_top23"],
                "archetype_premium": m["archetype_premium"],
                "arch_premium_raw": m["arch_premium_raw"],
                "color_alignment": m["color_alignment"],
                "removal_density": m["removal_density"],
                "curve_coverage": m["curve_coverage"],
                # ordered top-23 as the function actually saw it (NOT re-sorted):
                "top23_order": [
                    {"name": c.name, "q": round(c.base_quality, 4),
                     "tagged": c.name in arch_names}
                    for c in top23
                ],
                # the boundary: cards at quality ties near the 23-card cutoff
                "top23_quality_multiset": sorted(
                    round(c.base_quality, 4) for c in top23
                ),
            })
    return out


def main():
    seed = os.environ.get("PYTHONHASHSEED", "(unset)")
    data = json.loads(ANCHOR_POOLS.read_text(encoding="utf-8"))
    pools = data["pools"]

    report = {"pythonhashseed": seed, "python": sys.version.split()[0], "pools": {}}
    summary_lines = [f"PYTHONHASHSEED={seed}  python={sys.version.split()[0]}"]

    for p in pools:
        pid = p["pool_id"]
        pick, top3 = _official_pick(p["cards"])
        rows, tag_dump = _all_config_metrics(p["cards"])
        entry = {
            "expected": {
                "main_colors": p["expected_main_colors"],
                "archetype": p["expected_archetype"],
            },
            "pick": pick,
            "top3": top3,
            "all_configs": rows,
            "tag_sets": tag_dump,
        }
        if pid in NEAR_TIE_POOLS:
            # contenders = expected archetype's natural pair + the actual #1
            from stage2_archetype_selector import ARCHETYPE_COLORS
            exp_arch = p["expected_archetype"]
            exp_main = sorted(ARCHETYPE_COLORS.get(exp_arch, frozenset()))
            contenders = []
            if pick:
                contenders.append((pick["main_colors"], pick["splash_colors"],
                                   pick["archetype"]))
            if exp_main:
                cand = (exp_main, [], exp_arch)
                if (cand[0], cand[1], cand[2]) not in [
                    (c[0], c[1], c[2]) for c in contenders
                ]:
                    contenders.append(cand)
            entry["head_to_head"] = _head_to_head(p["cards"], contenders)
        report["pools"][pid] = entry

        pk = (f"{''.join(pick['main_colors'])}"
              f"{'+' + ''.join(pick['splash_colors']) if pick['splash_colors'] else ''} "
              f"{pick['archetype']}" if pick else "(none)")
        exp = f"{''.join(p['expected_main_colors'])} {p['expected_archetype']}"
        match = "HIT " if (pick and sorted(pick["main_colors"]) == sorted(p["expected_main_colors"])
                           and pick["archetype"] == p["expected_archetype"]) else "miss"
        viab = pick["viability_score"] if pick else None
        summary_lines.append(f"  {pid}: exp[{exp}]  #1[{pk}]  {match}  viab={viab}")

    print(json.dumps(report, indent=2, sort_keys=False))
    sys.stderr.write("\n".join(summary_lines) + "\n")


if __name__ == "__main__":
    main()
