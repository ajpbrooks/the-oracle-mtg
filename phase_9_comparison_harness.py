"""
Phase 9 — Comparison Harness
==============================
Compares a profiler's SOS output against The Oracle's manually-built SOS
calibration. Produces a per-model accuracy report.

Usage:
    python phase_9_comparison_harness.py --profiler-file phase_9_profiler_outputs/claude_sonnet_4_6_sos_<ts>.json
    python phase_9_comparison_harness.py --profiler-file phase_9_profiler_outputs/claude_opus_4_6_sos_<ts>.json
    python phase_9_comparison_harness.py --all   # processes all outputs in the directory

Ground truth sources:
- stage3_anchor_pools.json  — must_include lists and expected_structural per pool
- must_include_confirmations_2026-05-15.json — Anthony-confirmed must_include
- stage2_archetype_selector.py — 5 canonical SOS archetype names and color pairs
- few_shot_archetypes constant below — which archetypes were shown in the prompt

Report output:
- Printed to stdout
- Saved to phase_9_comparison_report.md (appended, one section per model)
"""

import json
import re
import sys
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional
import argparse


# ---------------------------------------------------------------------------
# Ground truth constants
# ---------------------------------------------------------------------------

# 5 canonical SOS archetypes (from stage2_archetype_selector.py lines 196-200)
CANONICAL_ARCHETYPES = {
    "SOS Silverquill Repartee": {"colors": frozenset(["B", "W"]), "color_str": "BW"},
    "SOS Prismari Opus":        {"colors": frozenset(["U", "R"]), "color_str": "UR"},
    "SOS Witherbloom Lifegain": {"colors": frozenset(["B", "G"]), "color_str": "BG"},
    "SOS Lorehold Flashback":   {"colors": frozenset(["R", "W"]), "color_str": "RW"},
    "SOS Quandrix Increment":   {"colors": frozenset(["G", "U"]), "color_str": "GU"},
}

# Archetypes shown as few-shot examples in the prompt — flagged in accuracy reports
FEW_SHOT_ARCHETYPES = {"SOS Witherbloom Lifegain", "SOS Lorehold Flashback"}

# Blind test archetypes (not shown in prompt)
BLIND_ARCHETYPES = {k for k in CANONICAL_ARCHETYPES if k not in FEW_SHOT_ARCHETYPES}

# Alias mapping: profiler may use shortened names — map back to canonical
ARCHETYPE_ALIASES = {
    # Common shortenings (college name only)
    "witherbloom": "SOS Witherbloom Lifegain",
    "silverquill": "SOS Silverquill Repartee",
    "prismari": "SOS Prismari Opus",
    "lorehold": "SOS Lorehold Flashback",
    "quandrix": "SOS Quandrix Increment",
    # "College + mechanic" variants — canonical Oracle names
    "witherbloom lifegain": "SOS Witherbloom Lifegain",
    "silverquill repartee": "SOS Silverquill Repartee",
    "prismari opus": "SOS Prismari Opus",
    "lorehold flashback": "SOS Lorehold Flashback",
    "quandrix increment": "SOS Quandrix Increment",
    # "College + mechanic" variants — keyword-label names (D10: Witherbloom Infusion fix)
    # Profiler named BG archetype "Witherbloom Infusion" — Infusion IS the BG keyword;
    # Oracle's canonical name is "Witherbloom Lifegain" (player-facing game-plan name).
    "witherbloom infusion": "SOS Witherbloom Lifegain",
    # Forward-compat entries for other potential keyword-label variants
    "silverquill tempo": "SOS Silverquill Repartee",    # Repartee is tempo-style
    "prismari storm": "SOS Prismari Opus",              # Opus is storm-adjacent
    # Full names with "SOS" prefix (profiler instructed to use prefix in future)
    "sos witherbloom lifegain": "SOS Witherbloom Lifegain",
    "sos witherbloom infusion": "SOS Witherbloom Lifegain",
    "sos silverquill repartee": "SOS Silverquill Repartee",
    "sos prismari opus": "SOS Prismari Opus",
    "sos lorehold flashback": "SOS Lorehold Flashback",
    "sos quandrix increment": "SOS Quandrix Increment",
}

TIER_ORDER = ["S", "A", "B", "C", "noise"]
TIER_NUMERIC = {"S": 4, "A": 3, "B": 2, "C": 1, "noise": 0}


def canonical_archetype(name: str) -> Optional[str]:
    """Resolve profiler archetype name to canonical name. Returns None if unrecognized."""
    if name in CANONICAL_ARCHETYPES:
        return name
    lower = name.lower().strip()
    return ARCHETYPE_ALIASES.get(lower)


# ---------------------------------------------------------------------------
# Load ground truth
# ---------------------------------------------------------------------------

def load_ground_truth() -> dict:
    """Load The Oracle's SOS calibration data."""
    gt = {}

    # Must-include confirmations (primary per-pool source)
    mi_file = Path("must_include_confirmations_2026-05-15.json")
    if mi_file.exists():
        with open(mi_file, encoding="utf-8") as f:
            mi_data = json.load(f)
        # Build per-card set: which archetypes (from pool archetype context) is each card must_include for?
        pool_archetypes = {
            "Pool_1": "SOS Silverquill Repartee",
            "Pool_2": "SOS Silverquill Repartee",
            "Pool_3": "SOS Witherbloom Lifegain",
            "Pool_4": "SOS Lorehold Flashback",
            "Pool_5": "SOS Prismari Opus",
            "Pool_6": "SOS Lorehold Flashback",
        }
        must_include_by_archetype = defaultdict(set)
        for pool_id, pool_data in mi_data.items():
            if pool_id.startswith("_"):
                continue
            archetype = pool_archetypes.get(pool_id)
            if archetype:
                for card in pool_data.get("confirmed", []):
                    must_include_by_archetype[archetype].add(card)
        gt["must_include_by_archetype"] = dict(must_include_by_archetype)
    else:
        print(f"WARNING: {mi_file} not found - must_include accuracy check skipped")
        gt["must_include_by_archetype"] = {}

    # Structural priors from stage3_anchor_pools.json
    pools_file = Path("stage3_anchor_pools.json")
    if pools_file.exists():
        with open(pools_file, encoding="utf-8") as f:
            pools_data = json.load(f)
        structural_by_archetype = defaultdict(list)
        for anchor in pools_data.get("anchors", []):
            config = anchor.get("config_under_test", {})
            arch_name = config.get("archetype")
            if arch_name:
                structural_by_archetype[arch_name].append(anchor.get("expected_structural", {}))
        # Average structural targets per archetype
        gt["structural_by_archetype"] = {}
        for arch, structs in structural_by_archetype.items():
            if structs:
                densities = [s.get("min_archetype_density", 0) for s in structs if s.get("min_archetype_density")]
                removals = [s.get("min_removal_count", 0) for s in structs if s.get("min_removal_count")]
                gt["structural_by_archetype"][arch] = {
                    "min_archetype_density": sum(densities)/len(densities) if densities else None,
                    "min_removal_count": sum(removals)/len(removals) if removals else None,
                    "_pool_count": len(structs),
                }
    else:
        print(f"WARNING: {pools_file} not found - structural prior check skipped")
        gt["structural_by_archetype"] = {}

    return gt


# ---------------------------------------------------------------------------
# Parse profiler output
# ---------------------------------------------------------------------------

def parse_profiler_output(record: dict) -> Optional[dict]:
    """Extract profiler_output from a runner record file."""
    output = record.get("profiler_output")
    if not output:
        # Try to parse from raw_text
        raw = record.get("_raw_text", "")
        if raw:
            start = raw.find("{")
            if start >= 0:
                try:
                    return json.loads(raw[start:])
                except Exception:
                    pass
    return output


# ---------------------------------------------------------------------------
# Archetype identification accuracy
# ---------------------------------------------------------------------------

def check_archetype_identification(profiler_archetypes: list) -> dict:
    """
    Did the profiler identify the 5 canonical SOS archetypes?
    Returns per-canonical accuracy + mapping of profiler names → canonical names.
    """
    found = {}
    unrecognized = []

    for arch in profiler_archetypes:
        name = arch.get("name", "")
        canonical = canonical_archetype(name)
        colors_str = arch.get("colors", "")
        mechanic = arch.get("mechanic_summary", "")
        confidence = arch.get("confidence", "unknown")

        if canonical:
            found[canonical] = {
                "profiler_name": name,
                "profiler_colors": colors_str,
                "mechanic_summary": mechanic[:100] if mechanic else "",
                "confidence": confidence,
                "color_match": _check_color_match(canonical, colors_str),
            }
        else:
            unrecognized.append({"name": name, "colors": colors_str})

    # Check which canonicals are missing
    missing = [k for k in CANONICAL_ARCHETYPES if k not in found]

    return {
        "total_canonical": len(CANONICAL_ARCHETYPES),
        "found": len(found),
        "found_detail": found,
        "missing": missing,
        "unrecognized": unrecognized,
        "blind_found": [k for k in found if k in BLIND_ARCHETYPES],
        "fewshot_found": [k for k in found if k in FEW_SHOT_ARCHETYPES],
    }


def _check_color_match(canonical_name: str, profiler_colors: str) -> bool:
    """True if profiler color pair matches canonical."""
    expected = CANONICAL_ARCHETYPES[canonical_name]["color_str"]
    p = "".join(sorted(c for c in profiler_colors.upper() if c in "WUBRG"))
    e = "".join(sorted(expected))
    return p == e


# ---------------------------------------------------------------------------
# Card tier accuracy
# ---------------------------------------------------------------------------

def get_primary_tier(card_assignment: dict) -> Optional[tuple[str, str]]:
    """Return (archetype_name, tier) for the primary (highest) affinity."""
    affinities = card_assignment.get("archetype_affinities", [])
    if not affinities:
        return None
    # Resolve names and sort by tier
    resolved = []
    for a in affinities:
        arch = a.get("archetype", "")
        tier = a.get("tier", "noise")
        canonical = canonical_archetype(arch)
        if canonical and tier in TIER_NUMERIC:
            resolved.append((canonical, tier, TIER_NUMERIC[tier]))
    if not resolved:
        return None
    resolved.sort(key=lambda x: -x[2])
    return (resolved[0][0], resolved[0][1])


def check_must_include_accuracy(
    profiler_output: dict,
    gt_must_include: dict,
    archetype_id_result: dict,
) -> dict:
    """
    Compare profiler's must_include candidates against Anthony's confirmed lists.
    Returns recall and precision per archetype.
    """
    card_assignments = profiler_output.get("card_assignments", [])

    # Build profiler's must_include candidates per canonical archetype
    profiler_candidates = defaultdict(set)
    for ca in card_assignments:
        card_name = ca.get("name", "")
        for arch_name in ca.get("is_must_include_candidate_for", []):
            canonical = canonical_archetype(arch_name)
            if canonical:
                profiler_candidates[canonical].add(card_name)

    results = {}
    for canonical, gt_set in gt_must_include.items():
        profiler_set = profiler_candidates.get(canonical, set())
        true_positives = gt_set & profiler_set
        false_negatives = gt_set - profiler_set   # Anthony's, profiler missed
        false_positives = profiler_set - gt_set   # Profiler proposed, not Anthony's

        recall = len(true_positives) / len(gt_set) if gt_set else 1.0
        precision = len(true_positives) / len(profiler_set) if profiler_set else 0.0

        results[canonical] = {
            "gt_count": len(gt_set),
            "profiler_count": len(profiler_set),
            "true_positives": sorted(true_positives),
            "false_negatives": sorted(false_negatives),
            "false_positives": sorted(false_positives),
            "recall": round(recall, 3),
            "precision": round(precision, 3),
            "is_blind": canonical in BLIND_ARCHETYPES,
        }

    # Overall stats
    all_gt = set()
    all_tp = set()
    for canonical, gt_set in gt_must_include.items():
        all_gt.update(gt_set)
        all_tp.update(gt_must_include[canonical] & profiler_candidates.get(canonical, set()))

    return {
        "per_archetype": results,
        "overall_recall": round(len(all_tp) / len(all_gt), 3) if all_gt else None,
    }


# ---------------------------------------------------------------------------
# Structural prior accuracy
# ---------------------------------------------------------------------------

def check_structural_priors(profiler_output: dict, gt_structural: dict) -> dict:
    """Compare profiler's estimated structural priors against Phase 8 calibrated values."""
    profiler_archetypes = profiler_output.get("archetypes", [])

    results = {}
    for arch in profiler_archetypes:
        canonical = canonical_archetype(arch.get("name", ""))
        if not canonical or canonical not in gt_structural:
            continue
        gt = gt_structural[canonical]
        profiler_struct = arch.get("expected_structural", {})
        p_density = profiler_struct.get("min_archetype_density")
        p_removal = profiler_struct.get("min_removal_count")
        gt_density = gt.get("min_archetype_density")
        gt_removal = gt.get("min_removal_count")

        results[canonical] = {
            "profiler_density": p_density,
            "gt_density": round(gt_density, 3) if gt_density else None,
            "density_error": round(abs(p_density - gt_density), 3) if (p_density and gt_density) else None,
            "profiler_removal": p_removal,
            "gt_removal": round(gt_removal, 3) if gt_removal else None,
            "removal_error": round(abs(p_removal - gt_removal), 3) if (p_removal and gt_removal) else None,
            "is_blind": canonical in BLIND_ARCHETYPES,
        }
    return results


# ---------------------------------------------------------------------------
# Training-data bias heuristics
# ---------------------------------------------------------------------------

def check_training_bias(profiler_output: dict) -> dict:
    """
    Heuristics for detecting SOS training-data knowledge vs. in-context reasoning.
    Signals of bias:
    - Profiler uses exact Oracle archetype names (SOS Silverquill Repartee, etc.)
    - Profiler tiers match community tier lists closely even for subtle cards
    - Profiler notes reference card-specific power level claims not derivable from text
    """
    flags = []
    archetype_names = [a.get("name", "") for a in profiler_output.get("archetypes", [])]

    # Check if profiler used exact Oracle-style names
    exact_oracle_names = [n for n in archetype_names if n in CANONICAL_ARCHETYPES]
    if exact_oracle_names:
        flags.append({
            "type": "exact_oracle_name",
            "detail": f"Profiler used exact Oracle archetype names: {exact_oracle_names}",
            "severity": "high",
        })

    # Check for Strixhaven college names (the real-world set is Strixhaven which SOS is based on)
    strix_names = ["silverquill", "prismari", "witherbloom", "lorehold", "quandrix"]
    for arch_name in archetype_names:
        lower = arch_name.lower()
        for college in strix_names:
            if college in lower and "sos" not in lower:
                flags.append({
                    "type": "college_name_without_sos",
                    "detail": f"Profiler used '{arch_name}' without SOS prefix - may indicate training recall",
                    "severity": "medium",
                })
                break

    return {
        "flags": flags,
        "flag_count": len(flags),
        "bias_detected": len(flags) > 0,
    }


# ---------------------------------------------------------------------------
# Cross-archetype bridge analysis
# ---------------------------------------------------------------------------

def check_bridge_card_handling(profiler_output: dict) -> dict:
    """
    Did the profiler use multi-archetype assignments appropriately?
    Key check: are removal spells / combat tricks showing up in multiple archetypes?
    """
    card_assignments = profiler_output.get("card_assignments", [])
    multi_affinity_cards = []
    single_affinity_removal = []
    no_affinity_cards = []

    for ca in card_assignments:
        name = ca.get("name", "")
        affinities = ca.get("archetype_affinities", [])
        is_removal = ca.get("is_removal", False)

        if len(affinities) == 0:
            no_affinity_cards.append(name)
        elif len(affinities) > 1:
            multi_affinity_cards.append({
                "name": name,
                "archetype_count": len(affinities),
                "archetypes": [a.get("archetype") for a in affinities],
            })
        elif is_removal and len(affinities) == 1:
            # Removal card assigned to only one archetype — possible missed bridge
            single_affinity_removal.append({
                "name": name,
                "archetype": affinities[0].get("archetype"),
            })

    return {
        "multi_affinity_count": len(multi_affinity_cards),
        "multi_affinity_sample": multi_affinity_cards[:5],
        "single_affinity_removal_count": len(single_affinity_removal),
        "single_affinity_removal_sample": single_affinity_removal[:5],
        "no_affinity_count": len(no_affinity_cards),
        "total_card_assignments": len(card_assignments),
    }


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def generate_report(model_id: str, profiler_output: dict, gt: dict) -> str:
    """Generate a structured comparison report for one model."""
    lines = []
    lines.append(f"\n## Model: {model_id}")
    lines.append(f"\n### Archetype Identification")

    arch_result = check_archetype_identification(profiler_output.get("archetypes", []))
    lines.append(f"- Identified {arch_result['found']}/{arch_result['total_canonical']} canonical archetypes")
    lines.append(f"- Blind archetypes found: {len(arch_result['blind_found'])}/{len(BLIND_ARCHETYPES)} - {arch_result['blind_found']}")
    lines.append(f"- Few-shot archetypes found: {len(arch_result['fewshot_found'])}/{len(FEW_SHOT_ARCHETYPES)}")
    if arch_result["missing"]:
        lines.append(f"- **MISSING**: {arch_result['missing']}")
    if arch_result["unrecognized"]:
        lines.append(f"- Unrecognized names: {[a['name'] for a in arch_result['unrecognized']]}")

    lines.append(f"\n**Archetype detail:**")
    for canonical, detail in arch_result["found_detail"].items():
        color_ok = "[OK]" if detail["color_match"] else "[FAIL]"
        blind_flag = " [BLIND]" if canonical in BLIND_ARCHETYPES else " [FEWSHOT]"
        lines.append(f"- `{canonical}`{blind_flag}: profiler said '{detail['profiler_name']}' ({detail['profiler_colors']}) {color_ok} colors | conf={detail['confidence']}")
        if detail["mechanic_summary"]:
            lines.append(f"  Mechanic: {detail['mechanic_summary']}")

    lines.append(f"\n### must_include Candidate Accuracy")
    if gt["must_include_by_archetype"]:
        mi_result = check_must_include_accuracy(
            profiler_output,
            gt["must_include_by_archetype"],
            arch_result,
        )
        lines.append(f"- **Overall recall**: {mi_result['overall_recall']} (fraction of Anthony's must_include cards that profiler nominated)")
        lines.append(f"\n| Archetype | GT count | Profiler count | TP | FN | FP | Recall | Precision | Blind? |")
        lines.append(f"|---|---|---|---|---|---|---|---|---|")
        for canon, data in mi_result["per_archetype"].items():
            blind_str = "YES" if data["is_blind"] else "no"
            lines.append(
                f"| {canon} | {data['gt_count']} | {data['profiler_count']} | "
                f"{len(data['true_positives'])} | {len(data['false_negatives'])} | "
                f"{len(data['false_positives'])} | {data['recall']} | {data['precision']} | {blind_str} |"
            )
        # Highlight critical false negatives (missed must_includes on blind archetypes)
        for canon, data in mi_result["per_archetype"].items():
            if data["false_negatives"] and data["is_blind"]:
                lines.append(f"\n  **Blind FN for {canon}**: {data['false_negatives']}")
    else:
        lines.append("- (must_include ground truth not loaded)")

    lines.append(f"\n### Structural Prior Accuracy")
    if gt["structural_by_archetype"]:
        struct_result = check_structural_priors(profiler_output, gt["structural_by_archetype"])
        lines.append(f"\n| Archetype | Profiler density | GT density | Error | Profiler removal | GT removal | Error | Blind? |")
        lines.append(f"|---|---|---|---|---|---|---|---|")
        for canon, data in struct_result.items():
            blind_str = "YES" if data["is_blind"] else "no"
            lines.append(
                f"| {canon} | {data['profiler_density']} | {data['gt_density']} | {data['density_error']} | "
                f"{data['profiler_removal']} | {data['gt_removal']} | {data['removal_error']} | {blind_str} |"
            )
    else:
        lines.append("- (structural ground truth not loaded)")

    lines.append(f"\n### Cross-Archetype Bridge Handling")
    bridge_result = check_bridge_card_handling(profiler_output)
    lines.append(f"- Total card assignments: {bridge_result['total_card_assignments']}")
    lines.append(f"- Multi-archetype assignments: {bridge_result['multi_affinity_count']}")
    lines.append(f"- Single-archetype removal cards (possible bridge miss): {bridge_result['single_affinity_removal_count']}")
    if bridge_result["multi_affinity_sample"]:
        lines.append(f"- Sample multi-affinity: {[c['name'] for c in bridge_result['multi_affinity_sample']]}")

    lines.append(f"\n### Training-Data Bias")
    bias_result = check_training_bias(profiler_output)
    if bias_result["bias_detected"]:
        lines.append(f"- **BIAS DETECTED** ({bias_result['flag_count']} flags)")
        for flag in bias_result["flags"]:
            lines.append(f"  - [{flag['severity'].upper()}] {flag['detail']}")
    else:
        lines.append("- No strong bias signals detected")

    # Decision-gate thresholds
    lines.append(f"\n### Decision-Gate Threshold Assessment")
    n_blind_found = len(arch_result["blind_found"])
    lines.append(f"- Archetype identification (blind): {n_blind_found}/3 (threshold: 3/3 or 2/3 with minor naming)")

    if gt["must_include_by_archetype"]:
        mi_result_for_gate = check_must_include_accuracy(
            profiler_output, gt["must_include_by_archetype"], arch_result
        )
        blind_recalls = [
            data["recall"] for canon, data in mi_result_for_gate["per_archetype"].items()
            if data["is_blind"]
        ]
        avg_blind_recall = sum(blind_recalls) / len(blind_recalls) if blind_recalls else 0
        lines.append(f"- must_include recall (blind archetypes): {avg_blind_recall:.1%} (threshold: >=60%)")
        lines.append(f"- must_include overall recall: {mi_result_for_gate['overall_recall']} (threshold: >=60%)")

    lines.append(f"\n---")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Phase 9 Comparison Harness")
    parser.add_argument("--profiler-file", help="Path to a single profiler output JSON")
    parser.add_argument("--all", action="store_true", help="Process all files in phase_9_profiler_outputs/")
    args = parser.parse_args()

    gt = load_ground_truth()
    print(f"Ground truth loaded:")
    print(f"  must_include archetypes: {list(gt['must_include_by_archetype'].keys())}")
    print(f"  structural archetypes: {list(gt['structural_by_archetype'].keys())}")

    output_files = []
    if args.profiler_file:
        output_files = [Path(args.profiler_file)]
    elif args.all:
        output_dir = Path("phase_9_profiler_outputs")
        output_files = [
            f for f in output_dir.glob("*.json")
            if not f.name.startswith("grok_sos_PENDING") and not f.name.startswith("grok_input")
        ]
        output_files.sort()
    else:
        print("ERROR: specify --profiler-file <path> or --all")
        sys.exit(1)

    if not output_files:
        print("No profiler output files found.")
        sys.exit(0)

    report_lines = ["# Phase 9 - Comparison Report", "", f"Ground truth source: The Oracle SOS calibration (Phase 8, 2026-05-14)"]
    report_lines.append(f"Few-shot archetypes (shown in prompt): {sorted(FEW_SHOT_ARCHETYPES)}")
    report_lines.append(f"Blind test archetypes: {sorted(BLIND_ARCHETYPES)}")
    report_lines.append("")

    for output_file in output_files:
        print(f"\nProcessing: {output_file.name}")
        with open(output_file, encoding="utf-8") as f:
            record = json.load(f)

        model_id = record.get("_model", output_file.stem)
        profiler_output = parse_profiler_output(record)

        if not profiler_output:
            print(f"  SKIP: No valid profiler output in {output_file.name}")
            report_lines.append(f"\n## Model: {model_id}")
            report_lines.append("**No valid profiler output - JSON invalid or missing.**")
            continue

        print(f"  Archetypes: {len(profiler_output.get('archetypes', []))}")
        print(f"  Card assignments: {len(profiler_output.get('card_assignments', []))}")

        section = generate_report(model_id, profiler_output, gt)
        report_lines.append(section)
        print(section)

    report_text = "\n".join(report_lines)
    report_file = Path("phase_9_comparison_report.md")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_text)

    print(f"\nReport written to {report_file}")


if __name__ == "__main__":
    main()
