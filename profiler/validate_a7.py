"""
A7 acceptance criterion measurement for Phase 10a.

Compares the profiler's per-archetype removal_density against Anthony's actual
deck removal_eq per pool (6 SOS anchor pools). Pass threshold: ≥5/6 pools
within 1.0 slot of Anthony's deck. See D10a-3 for criterion definition.

Usage:
    python -m profiler.validate_a7 <profiler_output_json>
    python -m profiler.validate_a7  # uses most recent file in phase_10a_profiler_outputs/

Anchor data (authoritative, from D10a-6 stage1 scoring of Anthony's correct_deck):
    Pool_1  BW  Silverquill Repartee   anthony_removal_eq=5.5
    Pool_2  BW  Silverquill Repartee   anthony_removal_eq=3.0
    Pool_3  BG  Witherbloom Infusion   anthony_removal_eq=1.5
    Pool_4  RW  Lorehold Flashback     anthony_removal_eq=3.0
    Pool_5  UR  Prismari Opus          anthony_removal_eq=1.0
    Pool_6  RW  Lorehold Flashback     anthony_removal_eq=4.0
"""

import io
import json
import sys
from pathlib import Path

# Force UTF-8 on Windows consoles (cp1252 can't encode arrows/bullets from LLM output)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# Anchor data (D10a-6, authoritative from Stage 1 scoring of Anthony's decks)
# ---------------------------------------------------------------------------

_POOLS = [
    {
        "pool_id": "Pool_1",
        "color_pair": "BW",
        "archetype_name": "Silverquill Repartee",
        "anthony_removal_eq": 5.5,
    },
    {
        "pool_id": "Pool_2",
        "color_pair": "BW",
        "archetype_name": "Silverquill Repartee",
        "anthony_removal_eq": 3.0,
    },
    {
        "pool_id": "Pool_3",
        "color_pair": "BG",
        "archetype_name": "Witherbloom Infusion",
        "anthony_removal_eq": 1.5,
    },
    {
        "pool_id": "Pool_4",
        "color_pair": "RW",
        "archetype_name": "Lorehold Flashback",
        "anthony_removal_eq": 3.0,
    },
    {
        "pool_id": "Pool_5",
        "color_pair": "UR",
        "archetype_name": "Prismari Opus",
        "anthony_removal_eq": 1.0,
    },
    {
        "pool_id": "Pool_6",
        "color_pair": "RW",
        "archetype_name": "Lorehold Flashback",
        "anthony_removal_eq": 4.0,
    },
]

_A7_PASS_THRESHOLD = 5   # ≥5/6 pools within 1.0 slot (D10a-3)
_DEVIATION_LIMIT = 1.0   # max allowed deviation for a pool to count as PASS


def load_profiler_output(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def find_latest_output(output_dir: Path) -> Path:
    candidates = sorted(
        [p for p in output_dir.glob("*.json") if not p.name.startswith("test_")],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"No profiler output JSON found in {output_dir}")
    return candidates[0]


def build_archetype_index(profiler_output: dict) -> dict[str, dict]:
    """Return a dict keyed by archetype name (case-insensitive) → archetype dict."""
    return {a["name"].lower(): a for a in profiler_output.get("archetypes", [])}


def measure_a7(profiler_output: dict) -> None:
    meta = profiler_output.get("_meta", {})
    prompt_version = meta.get("prompt_template_version", "?")
    model_id = meta.get("model_id", "?")
    generated_at = meta.get("generated_at", "?")

    print("=" * 72)
    print(f"A7 Measurement — Phase 10a")
    print(f"  Prompt version : {prompt_version}")
    print(f"  Model          : {model_id}")
    print(f"  Generated at   : {generated_at}")
    print("=" * 72)

    arch_index = build_archetype_index(profiler_output)

    print()
    print(
        f"{'Pool':<8} {'Colors':<6} {'Archetype':<26} "
        f"{'Profiler RD':>12} {'Actual RD':>10} {'Deviation':>10} {'Result':<8}"
    )
    print("-" * 80)

    passes = 0
    pool_results = []

    for pool in _POOLS:
        arch_key = pool["archetype_name"].lower()
        arch = arch_index.get(arch_key)

        if arch is None:
            profiler_rd = None
            deviation = None
            result = "MISSING"
        else:
            profiler_rd = arch["expected_structural"]["removal_density"]
            deviation = abs(profiler_rd - pool["anthony_removal_eq"])
            result = "PASS" if deviation <= _DEVIATION_LIMIT else "FAIL"
            if result == "PASS":
                passes += 1

        rd_str = f"{profiler_rd:.1f}" if profiler_rd is not None else "N/A"
        dev_str = f"{deviation:.1f}" if deviation is not None else "N/A"

        print(
            f"{pool['pool_id']:<8} {pool['color_pair']:<6} {pool['archetype_name']:<26} "
            f"{rd_str:>12} {pool['anthony_removal_eq']:>10.1f} {dev_str:>10} {result:<8}"
        )
        pool_results.append({**pool, "profiler_rd": profiler_rd, "deviation": deviation, "result": result})

    print("-" * 80)
    gate_result = "PASS" if passes >= _A7_PASS_THRESHOLD else "FAIL"
    print(f"\nA7 gate: {passes}/{len(_POOLS)} pools PASS  (threshold >={_A7_PASS_THRESHOLD}/6)  ->  {gate_result}")

    # ------------------------------------------------------------------
    # §7.3 diagnostics: build-priority flags and classification reasoning
    # ------------------------------------------------------------------
    print()
    print("=" * 72)
    print("§7.3 Diagnostics — Build-priority flags and classification reasoning")
    print("=" * 72)

    flags = profiler_output.get("low_confidence_flags", [])
    bp_flags = [f for f in flags if "build-priority" in f.lower() or "color-prior estimate" in f.lower()]
    if bp_flags:
        print(f"\nBuild-priority flags ({len(bp_flags)} total):")
        for flag in bp_flags:
            print(f"  • {flag}")
    else:
        print("\nNo build-priority flags found in low_confidence_flags.")

    print()
    print("Per-archetype removal_density summary:")
    archetypes = profiler_output.get("archetypes", [])
    for a in archetypes:
        name = a["name"]
        rd = a["expected_structural"]["removal_density"]
        color_pair = a.get("color_pair", "??")
        confidence = a.get("confidence", "?")
        print(f"  {name} ({color_pair}): removal_density={rd}  confidence={confidence}")

    print()
    print("Prismari Opus removal_density comparison:")
    prismari = arch_index.get("prismari opus")
    if prismari:
        v3_rd = prismari["expected_structural"]["removal_density"]
        print(f"  Phase 9 unprimed : 2.0")
        print(f"  v2 prompt        : 3.0")
        print(f"  v3 prompt        : {v3_rd}")
        print(f"  Target (≤1.5)    : {'MET' if v3_rd <= 1.5 else 'MISSED'}")
    else:
        print("  Prismari Opus archetype not found in output.")

    print()
    print("Witherbloom Infusion removal_density comparison:")
    witherbloom = arch_index.get("witherbloom infusion")
    if witherbloom:
        v3_rd = witherbloom["expected_structural"]["removal_density"]
        print(f"  v2 prompt  : 4.5  (matched color prior exactly)")
        print(f"  v3 prompt  : {v3_rd}")
        print(f"  Actual (Anthony Pool_3) : 1.5")
        print(f"  Target (≤2.5, ceiling MET) : {'MET' if v3_rd <= 2.5 else 'MISSED'}")
    else:
        print("  Witherbloom Infusion archetype not found in output.")

    return gate_result


def main():
    output_dir = Path("phase_10a_profiler_outputs")

    if len(sys.argv) > 1:
        output_path = Path(sys.argv[1])
    else:
        output_path = find_latest_output(output_dir)

    print(f"Loading: {output_path}\n")
    data = load_profiler_output(output_path)
    measure_a7(data)


if __name__ == "__main__":
    main()
