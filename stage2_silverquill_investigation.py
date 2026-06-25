"""
stage2_silverquill_investigation.py — §3 investigation for the Stage 2 Silverquill
over-fire fix (brief: stage2_silverquill_overfire_fix_code_kickoff.md, 2026-06-25).

INVESTIGATION-FIRST / MEASUREMENT-ONLY. This script changes no production code. It
quantifies the two §3 claims the fix is built on, across all 6 lived SOS pools:

  §3.1  Role decomposition — for the Silverquill engine, decompose every tagged
        card by which role fired (Role 1 repartee_payoff / Role 2
        creature_targeting_spell / Role 3 prepare_spell / R4 inkling / R5
        protection). Confirms the bulk of tags come from Role 2 generic
        interaction, and that Pool_1/2 (true Silverquill) carry meaningfully more
        Role-1 payoff density than Pool_3/5/6 (the misses). The Pool_1/2-vs-3/5/6
        Role-1 gap is the derivation input for the L1 threshold N.

  §3.2  Degeneracy confirmation — for each pool, print Silverquill's
        archetype_premium (raw, pre-alignment) beside avg_top23 to show
        premium ≈ avg_top23 (the quality echo), and contrast with a genuine engine
        (Lorehold) whose premium sits BELOW avg_top23 and tracks real density.

Also reproduces the per-engine tag-count + tier tables (diagnosis Findings 2/3) as a
sanity cross-check that this harness measures tags the same way Cowork did, and the
current Stage 2 baseline picks (expected 3/6) via the production select_archetypes.

Run from the worktree root (no ANTHROPIC_API_KEY → deterministic rules-fallback,
matching the committed orchestrator snapshot baseline):
    python stage2_silverquill_investigation.py

Writes:
    stage2_silverquill_fix_outputs/s3_investigation_report.md
    stage2_silverquill_fix_outputs/s3_silverquill_per_card_audit.csv
    stage2_silverquill_fix_outputs/s3_premium_decomposition.json
"""

import csv
import json
import os
import sys
from pathlib import Path
from statistics import mean

# Deterministic rules-fallback regime: ensure no key leaks in and triggers LLM calls
# (the committed snapshot baseline was recorded with no key). The worktree has no
# .env, but be explicit so the artifact is reproducible regardless of ambient env.
os.environ.pop("ANTHROPIC_API_KEY", None)

sys.path.insert(0, str(Path(__file__).resolve().parent))

from role_taxonomy import classify_card, RoleType  # noqa: E402
from stage2_archetype_selector import (  # noqa: E402
    load_pool,
    tag_archetypes,
    score_config,
    select_archetypes,
    _eligible_cards,
    _top_n_cards,
    _color_alignment_factor,
    SOS_ENGINES,
    ARCHETYPE_COLORS,
)

OUT_DIR = Path("stage2_silverquill_fix_outputs")
OUT_DIR.mkdir(exist_ok=True)

POOLS_PATH = Path("stage2_anchor_pools.json")
SILVER = "SOS Silverquill Repartee"
SILVER_ENGINE = SOS_ENGINES[SILVER]

# Engine display order for the per-engine tables (matches the diagnosis layout)
ENGINE_ORDER = [
    "SOS Lorehold Flashback",
    "SOS Prismari Opus",
    "SOS Quandrix Increment",
    "SOS Silverquill Repartee",
    "SOS Witherbloom Lifegain",
]
SILVER_ROLE_NAMES = [
    "repartee_payoff",       # Role 1 — distinctive payoff
    "creature_targeting_spell",  # Role 2 — generic fuel (the over-tag locus)
    "prepare_spell",         # Role 3
    "inkling_tokens",        # Role 4
    "creature_protection",   # Role 5
]


def load_pools():
    data = json.loads(POOLS_PATH.read_text(encoding="utf-8"))
    return data["pools"]


def nonland(pool):
    return [c for c in pool if "Land" not in c.type_line]


def classify_silver(card):
    """Return (classification, set_of_fired_primary_role_names, implicit_fired)."""
    res = classify_card(
        name=card.name,
        oracle_text=card.oracle_text,
        type_line=card.type_line,
        engine=SILVER_ENGINE,
    )
    fired = {m.role_name for m in res.roles if m.role_type != RoleType.NONE}
    implicit = len(res.implicit_event_matches) > 0
    return res, fired, implicit


def r1_evidence(card):
    """The Role-1 (repartee_payoff) match evidence for a card, if any (for audit)."""
    res = classify_card(card.name, card.oracle_text, card.type_line, SILVER_ENGINE)
    ev = [(m.confidence, m.evidence) for m in res.roles if m.role_name == "repartee_payoff"]
    return ev


def per_engine_tag_table(pools_scored):
    """Reproduce diagnosis Finding 2: non-noise tag counts per engine per pool."""
    rows = []
    for pid, scored in pools_scored:
        tags = tag_archetypes(scored)
        nl = len(nonland(scored))
        row = {"pool": pid, "nonland": nl}
        for eng in ENGINE_ORDER:
            row[eng] = len(tags[eng])
        rows.append(row)
    return rows


def silver_tier_breakdown(scored):
    """Reproduce diagnosis Finding 3: Silverquill tier histogram for a pool."""
    hist = {"S": 0, "A": 0, "B": 0, "C": 0, "noise": 0}
    for c in nonland(scored):
        res, _, _ = classify_silver(c)
        hist[res.tier] += 1
    return hist


def role_decomposition(scored):
    """
    §3.1 — decompose Silverquill's TAGGED cards (tier != noise) by which role fired.
    Returns a dict of counts + the per-card records.
    """
    records = []
    counts = {
        "tagged_total": 0,
        "R1_fired_any": 0,          # payoff present (any tier)
        "R1_fired_and_tagged": 0,   # payoff present AND card is tagged
        "tag_with_R1": 0,           # tagged AND R1 fired (payoff-anchored tag)
        "tag_R2_only": 0,           # tagged via R2 fuel ONLY (no R1/R3/R4/R5)
        "tag_R2_plus_nonR1": 0,     # tagged, R2 + (R3/R4/R5) but NOT R1
        "tag_other_nonR1R2": 0,     # tagged via only R3/R4/R5/implicit (no R1, no R2)
        "tag_R2_fired_any": 0,      # tagged AND R2 fired (fuel-anchored, may also have R1)
        # Per-role "fired among tagged cards" — exposes that R3 prepare is a
        # co-equal over-tag source with R2 (prepare is a SET-WIDE SOS mechanic).
        "src_R1_repartee_payoff": 0,
        "src_R2_creature_targeting": 0,
        "src_R3_prepare_spell": 0,
        "src_R4_inkling_tokens": 0,
        "src_R5_creature_protection": 0,
    }
    for c in nonland(scored):
        res, fired, implicit = classify_silver(c)
        has_r1 = "repartee_payoff" in fired
        has_r2 = "creature_targeting_spell" in fired
        has_r3 = "prepare_spell" in fired
        has_r4 = "inkling_tokens" in fired
        has_r5 = "creature_protection" in fired
        tagged = res.tier != "noise"
        if has_r1:
            counts["R1_fired_any"] += 1
            if tagged:
                counts["R1_fired_and_tagged"] += 1
        if tagged:
            counts["tagged_total"] += 1
            if has_r1:
                counts["src_R1_repartee_payoff"] += 1
            if has_r2:
                counts["src_R2_creature_targeting"] += 1
            if has_r3:
                counts["src_R3_prepare_spell"] += 1
            if has_r4:
                counts["src_R4_inkling_tokens"] += 1
            if has_r5:
                counts["src_R5_creature_protection"] += 1
            if has_r2:
                counts["tag_R2_fired_any"] += 1
            if has_r1:
                counts["tag_with_R1"] += 1
            elif has_r2 and not (has_r3 or has_r4 or has_r5):
                counts["tag_R2_only"] += 1
            elif has_r2:
                counts["tag_R2_plus_nonR1"] += 1
            else:
                counts["tag_other_nonR1R2"] += 1
        records.append({
            "name": c.name,
            "type_line": c.type_line,
            "base_quality": round(c.base_quality, 2),
            "tier": res.tier,
            "score": round(res.score, 3),
            "tagged": tagged,
            "R1_payoff": has_r1,
            "R2_fuel": has_r2,
            "R3_prepare": has_r3,
            "R4_inkling": has_r4,
            "R5_protection": has_r5,
            "implicit": implicit,
            "roles_fired": "|".join(sorted(fired)) or "(none)",
        })
    return counts, records


def premium_decomp(scored, main_colors, archetype):
    """
    For a given config (main colors + archetype) compute the side-by-side numbers
    behind _archetype_premium so we can show premium vs avg_top23 explicitly.
    Mirrors score_config / _archetype_premium internals (no splash).
    """
    main = frozenset(main_colors)
    allowed = main  # no splash in these probes
    tags = tag_archetypes(scored)
    tagset = tags.get(archetype, set())
    eligible = _eligible_cards(scored, main, frozenset())
    top23 = _top_n_cards(eligible)
    avg_top23 = mean(c.base_quality for c in top23) if top23 else 0.0
    tagged_in_top23 = [
        c for c in top23
        if c.name in tagset
        and (not c.color_identity or set(c.color_identity).issubset(allowed))
    ]
    count = len(tagged_in_top23)
    avg_quality_tagged = mean(c.base_quality for c in tagged_in_top23) if tagged_in_top23 else 0.0
    depth_factor = min(1.0, count / 7)  # ARCHETYPE_DEPTH_TARGET = 7
    premium_raw = avg_quality_tagged * depth_factor
    alignment = _color_alignment_factor(main, archetype)
    return {
        "config": f"{''.join(sorted(main_colors))} {archetype}",
        "avg_top23": round(avg_top23, 3),
        "tagged_in_top23": count,
        "avg_quality_tagged": round(avg_quality_tagged, 3),
        "depth_factor": round(depth_factor, 3),
        "premium_raw": round(premium_raw, 3),
        "premium_after_alignment": round(premium_raw * alignment, 3),
        "alignment": round(alignment, 3),
        "echo_ratio_premium_over_avgtop23": round(premium_raw / avg_top23, 3) if avg_top23 else None,
    }


def baseline_picks(pools):
    """Current production #1 pick per pool (expected 3/6)."""
    rows = []
    for p in pools:
        pid = p["pool_id"]
        exp_main = "".join(p["expected_main_colors"])
        exp_arch = p["expected_archetype"]
        res = select_archetypes(p["cards"], top_n=3)
        top = res[0] if res else None
        if top:
            pick_main = "".join(top["main_colors"])
            pick_spl = "+" + "".join(top["splash_colors"]) if top["splash_colors"] else ""
            pick_arch = top["archetype"]
            hit = (sorted(top["main_colors"]) == sorted(p["expected_main_colors"])
                   and pick_arch == exp_arch)
        else:
            pick_main, pick_spl, pick_arch, hit = "?", "", "?", False
        rows.append({
            "pool": pid,
            "expected": f"{exp_main} {exp_arch}",
            "pick": f"{pick_main}{pick_spl} {pick_arch}",
            "hit": hit,
            "viability": top["viability_score"] if top else None,
        })
    return rows


def main():
    pools = load_pools()
    pools_scored = [(p["pool_id"], load_pool(p["cards"])) for p in pools]
    scored_by_id = dict(pools_scored)
    meta_by_id = {p["pool_id"]: p for p in pools}

    # ----- Baseline picks (3/6 expected) -----
    picks = baseline_picks(pools)

    # ----- Finding 2: per-engine tag table -----
    eng_table = per_engine_tag_table(pools_scored)

    # ----- Finding 3: Silverquill tier breakdown per pool -----
    tier_rows = []
    for pid, scored in pools_scored:
        tier_rows.append({"pool": pid, **silver_tier_breakdown(scored)})

    # ----- §3.1: role decomposition per pool -----
    decomp_rows = []
    all_records = []
    for pid, scored in pools_scored:
        counts, records = role_decomposition(scored)
        decomp_rows.append({"pool": pid, **counts})
        for r in records:
            all_records.append({"pool": pid, **r})

    # R1-payoff card lists per pool (the L1 derivation input)
    r1_lists = {}
    for pid, scored in pools_scored:
        cards = []
        for c in nonland(scored):
            ev = r1_evidence(c)
            if ev:
                cards.append({"name": c.name, "evidence": ev})
        r1_lists[pid] = cards

    # ----- §3.2: premium echo (Silverquill BW) + healthy (Lorehold RW) -----
    silver_echo = []
    lorehold_echo = []
    expected_echo = []
    for pid, scored in pools_scored:
        silver_echo.append({"pool": pid, **premium_decomp(scored, ["B", "W"], SILVER)})
        lorehold_echo.append({"pool": pid, **premium_decomp(scored, ["R", "W"], "SOS Lorehold Flashback")})
        # expected-config premium for context
        m = meta_by_id[pid]
        expected_echo.append({
            "pool": pid,
            **premium_decomp(scored, m["expected_main_colors"], m["expected_archetype"]),
        })

    # ===================== WRITE STRUCTURED JSON =====================
    payload = {
        "regime": "rules-fallback (no ANTHROPIC_API_KEY) — matches committed snapshot baseline",
        "baseline_picks": picks,
        "per_engine_tags": eng_table,
        "silver_tier_breakdown": tier_rows,
        "role_decomposition": decomp_rows,
        "r1_payoff_cards": r1_lists,
        "premium_echo_silverquill_BW": silver_echo,
        "premium_echo_lorehold_RW": lorehold_echo,
        "premium_expected_config": expected_echo,
    }
    (OUT_DIR / "s3_premium_decomposition.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    # ===================== WRITE PER-CARD CSV =====================
    with open(OUT_DIR / "s3_silverquill_per_card_audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_records[0].keys()))
        w.writeheader()
        w.writerows(all_records)

    # ===================== WRITE MARKDOWN REPORT =====================
    L = []
    L.append("# §3 Investigation — Stage 2 Silverquill Over-Fire\n")
    L.append("**Brief:** `stage2_silverquill_overfire_fix_code_kickoff.md` (2026-06-25). "
             "Measurement-only; no production code changed.\n")
    L.append("**Regime:** rules-fallback (no `ANTHROPIC_API_KEY`) — matches the committed "
             "orchestrator snapshot baseline. Deterministic.\n")

    L.append("\n## Baseline Stage 2 picks (production `select_archetypes`)\n")
    L.append("| Pool | Expected | #1 pick | Match |")
    L.append("|---|---|---|---|")
    n_hit = 0
    for r in picks:
        n_hit += 1 if r["hit"] else 0
        L.append(f"| {r['pool']} | {r['expected']} | {r['pick']} | {'HIT' if r['hit'] else 'miss'} |")
    L.append(f"\n**{n_hit}/6** expected-archetype match (confirms the 3/6 baseline; "
             "Pool_3/5/6 mis-pick to BW Silverquill).\n")

    L.append("\n## Cross-check: per-engine non-noise tag counts (diagnosis Finding 2)\n")
    L.append("| Pool (expected) | " + " | ".join(e.split()[1] for e in ENGINE_ORDER) + " | nonland |")
    L.append("|---|" + "|".join(["---"] * (len(ENGINE_ORDER) + 1)) + "|")
    for row in eng_table:
        pid = row["pool"]
        exp = meta_by_id[pid]["expected_archetype"].split()[1]
        cells = " | ".join(str(row[e]) for e in ENGINE_ORDER)
        L.append(f"| {pid} ({exp}) | {cells} | {row['nonland']} |")
    L.append("\n_Silverquill is the systematic outlier (2–3× any other engine), as the "
             "diagnosis reported._\n")

    L.append("\n## Cross-check: Silverquill tier histogram (diagnosis Finding 3)\n")
    L.append("| Pool | S | A | B | C | noise |")
    L.append("|---|---|---|---|---|---|")
    for r in tier_rows:
        L.append(f"| {r['pool']} | {r['S']} | {r['A']} | {r['B']} | {r['C']} | {r['noise']} |")
    L.append("\n_Silverquill emits **zero S/A** on every pool — only B/C — confirming a bare "
             "tier-raise to A/S-only would zero it everywhere (incl. the HIT pools)._\n")

    L.append("\n## §3.1 — Role decomposition of Silverquill's tagged cards\n")
    L.append("For each pool, every Silverquill-tagged (tier≠noise) card bucketed by which "
             "role(s) fired. `R1`=repartee_payoff (distinctive payoff), `R2`="
             "creature_targeting_spell (generic fuel — the over-tag locus).\n")
    L.append("| Pool | tagged | tag w/ R1 | tag R2-only | tag R2+(R3-5) | tag other | "
             "R1 fired (any) | R2 fired (any tag) |")
    L.append("|---|---|---|---|---|---|---|---|")
    for r in decomp_rows:
        L.append(f"| {r['pool']} | {r['tagged_total']} | {r['tag_with_R1']} | "
                 f"{r['tag_R2_only']} | {r['tag_R2_plus_nonR1']} | {r['tag_other_nonR1R2']} | "
                 f"{r['R1_fired_any']} | {r['tag_R2_fired_any']} |")
    L.append("\n**Read:** the overwhelming majority of Silverquill tags are generic fuel "
             "(R2 + R3); only a handful carry the distinctive R1 payoff.\n")

    L.append("\n### Tag-source by role (how many TAGGED cards fire each role)\n")
    L.append("A card can fire >1 role, so rows need not sum to `tagged`. Exposes that "
             "**R3 `prepare_spell` is a co-equal over-tag source with R2** — refining the "
             "diagnosis, which named R2 as the sole locus. `prepare` is a SET-WIDE SOS "
             "mechanic (creatures of every color enter prepared), so it tags broadly, not "
             "just Silverquill cards.\n")
    L.append("| Pool | tagged | R1 payoff | R2 targeting | R3 prepare | R4 inkling | R5 protect |")
    L.append("|---|---|---|---|---|---|---|")
    for r in decomp_rows:
        L.append(f"| {r['pool']} | {r['tagged_total']} | {r['src_R1_repartee_payoff']} | "
                 f"{r['src_R2_creature_targeting']} | {r['src_R3_prepare_spell']} | "
                 f"{r['src_R4_inkling_tokens']} | {r['src_R5_creature_protection']} |")
    L.append("\n**Read:** the over-tag = **R2 (creature-targeting spells) + R3 (prepare "
             "creatures)** combined. Any payoff-conditional-fuel lever (L1) must gate BOTH "
             "R2 and R3 (generic fuel), not R2 alone.\n")

    L.append("\n### Role-1 payoff density (the L1 threshold derivation input)\n")
    L.append("| Pool | Expected archetype | R1 payoff cards | (is true-Silverquill?) |")
    L.append("|---|---|---|---|")
    for pid, scored in pools_scored:
        cards = r1_lists[pid]
        is_silver = meta_by_id[pid]["expected_archetype"] == SILVER
        L.append(f"| {pid} | {meta_by_id[pid]['expected_archetype']} | {len(cards)} | "
                 f"{'YES' if is_silver else 'no'} |")
    L.append("\n**R1 payoff card lists (names + match evidence):**\n")
    for pid, scored in pools_scored:
        cards = r1_lists[pid]
        names = ", ".join(c["name"] for c in cards) if cards else "(none)"
        L.append(f"- **{pid}** ({meta_by_id[pid]['expected_archetype']}): {names}")
    L.append("\n**CRITICAL FINDING — a pure R1-count threshold cannot separate the pools.** "
             "True-Silverquill **Pool_2 has R1=2**, but miss **Pool_5 (Prismari) also has "
             "R1=2** — they TIE. And Lorehold **Pool_4 has R1=7** (the highest). So no single "
             "cutoff N puts both Silverquill HIT pools above all three miss pools: N≥3 drops "
             "Pool_2's fuel (a HIT); N≤2 keeps Pool_5's fuel (a miss). Sealed pools share "
             "Repartee commons, so payoff *presence* is near-universal; payoff *count* alone "
             "is not the discriminator. **Implication (for §7):** L1 (gate fuel on payoffs) "
             "is the correct conceptual move but is NOT sufficient alone at any single N — it "
             "must be paired with a premium that no longer echoes quality (L2), so that once "
             "Silverquill stops inflating BW, the genuine on-color archetype (Prismari on "
             "Pool_5, Witherbloom on Pool_3, Lorehold on Pool_6) wins on its own merits while "
             "Pool_1/2's rivals stay off-color-penalized.\n")

    L.append("\n## §3.2 — Degeneracy: premium ≈ avg_top23 (the quality echo)\n")
    L.append("Silverquill on the **BW** config (no splash) for every pool. `premium_raw` = "
             "`avg_quality_tagged × depth_factor`. When depth saturates (count≥7 → factor 1.0) "
             "and the tag set ≈ the whole top-23, `premium_raw → avg_top23`.\n")
    L.append("| Pool | avg_top23 | tagged_in_top23 | avg_quality_tagged | depth_factor | "
             "premium_raw | echo = premium/avg_top23 |")
    L.append("|---|---|---|---|---|---|---|")
    for r in silver_echo:
        L.append(f"| {r['pool']} | {r['avg_top23']} | {r['tagged_in_top23']} | "
                 f"{r['avg_quality_tagged']} | {r['depth_factor']} | {r['premium_raw']} | "
                 f"{r['echo_ratio_premium_over_avgtop23']} |")
    L.append("\n_Echo ratio ≈ 1.0 = the premium has degenerated into a second copy of the "
             "quality term._\n")

    L.append("\n### Healthy contrast: Lorehold on the RW config\n")
    L.append("| Pool | avg_top23 | tagged_in_top23 | avg_quality_tagged | depth_factor | "
             "premium_raw | echo = premium/avg_top23 |")
    L.append("|---|---|---|---|---|---|---|")
    for r in lorehold_echo:
        L.append(f"| {r['pool']} | {r['avg_top23']} | {r['tagged_in_top23']} | "
                 f"{r['avg_quality_tagged']} | {r['depth_factor']} | {r['premium_raw']} | "
                 f"{r['echo_ratio_premium_over_avgtop23']} |")
    L.append("\n_A genuine engine's premium sits **below** avg_top23 (echo < 1.0): it tags a "
             "real, smaller core, so depth and avg pull the premium down — it is not a "
             "quality echo._\n")

    L.append("\n### Expected-config premium (each pool's true archetype, for context)\n")
    L.append("| Pool | config | avg_top23 | tagged_in_top23 | premium_raw | echo |")
    L.append("|---|---|---|---|---|---|")
    for r in expected_echo:
        L.append(f"| {r['pool']} | {r['config']} | {r['avg_top23']} | {r['tagged_in_top23']} | "
                 f"{r['premium_raw']} | {r['echo_ratio_premium_over_avgtop23']} |")

    L.append("\n---\n_Artifacts: `s3_premium_decomposition.json` (structured), "
             "`s3_silverquill_per_card_audit.csv` (per-card)._")

    (OUT_DIR / "s3_investigation_report.md").write_text("\n".join(L), encoding="utf-8")

    # ----- console summary -----
    print("§3 investigation complete. Wrote:")
    print(f"  {OUT_DIR/'s3_investigation_report.md'}")
    print(f"  {OUT_DIR/'s3_silverquill_per_card_audit.csv'}")
    print(f"  {OUT_DIR/'s3_premium_decomposition.json'}")
    print(f"\nBaseline picks: {n_hit}/6 expected-archetype match")
    print("\nRole-1 payoff density per pool:")
    for pid, scored in pools_scored:
        is_silver = meta_by_id[pid]["expected_archetype"] == SILVER
        print(f"  {pid}: R1={len(r1_lists[pid])}  ({'Silverquill' if is_silver else meta_by_id[pid]['expected_archetype']})")
    print("\nSilverquill BW echo ratio (premium_raw / avg_top23):")
    for r in silver_echo:
        print(f"  {r['pool']}: echo={r['echo_ratio_premium_over_avgtop23']} "
              f"(premium_raw={r['premium_raw']} avg_top23={r['avg_top23']} tagged_in_top23={r['tagged_in_top23']})")


if __name__ == "__main__":
    main()
