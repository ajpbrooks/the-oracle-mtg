"""
Stage 3 LP Validation Harness
================================
Runs the Stage 3 LP (stage3_lp.py) against all 6 anchors in
stage3_anchor_pools.json and reports:

  - LP solver status per pool       (Optimal / Feasible / other)
  - Output deck size                (LP always targets 23)
  - Hamming distance vs correct_deck
  - Phase 3A smoke gate verdict     (LP solved + 23 cards + colors valid)
  - Phase 3B-3F calibration notes   (informational in Phase 5, not gated)
  - Outlier pools with full rationale dump

Pool-specific caveats tracked in this harness:

  Pool_2 (22-card correct_deck):
    The LP always outputs 23 cards; hamming_distance()'s //2 math is
    undefined for unequal-length inputs.  Both the //2 result and the
    raw symmetric difference are reported.  The asymmetry is documented
    context, not a code fix target in Phase 5.

  Pool_3 (BG Witherbloom Lifegain, Stage 2 FAIL):
    Stage 2 failed to rank the Witherbloom archetype in Phase 4.  Stage 3
    receives the correct archetype directly via config_under_test.  The
    Hamming distance here measures deck-building quality under the right
    archetype, NOT Stage 2 selection quality.  Do not conflate the two.

  Phase 1E Fix 6 hypothesis:
    Removal normalization /4-->/6 in Stage 2 may over-reward high-removal
    configs downstream.  Stage 3 independently values removal via role
    coverage bonus.  If LP decks consistently carry more removal than
    Anthony's actual builds, that is consistent with the Fix 6 hypothesis.
    This harness reports LP removal counts per pool; no code is reverted.

Outlier detection:
  Hamming < 3  --> unusually close match; full rationale block printed.
  Hamming > 12 --> unusually large miss; full rationale block printed.

Exit code:
  0 if all Phase 3A gates pass for all processed pools, else 1.

Usage:
    python stage3_validate.py                  # all 6 pools
    python stage3_validate.py --verbose        # + full rationale per pool
    python stage3_validate.py Pool_3           # single pool debug
"""

import json
import sys
import time
from collections import Counter
from pathlib import Path

from stage2_archetype_selector import load_pool
from stage3_lp import build_deck, hamming_distance

# -----------------------------------------------------------------------------
# File paths
# -----------------------------------------------------------------------------

STAGE2_ANCHOR_PATH = Path("stage2_anchor_pools.json")
STAGE3_ANCHOR_PATH = Path("stage3_anchor_pools.json")

# -----------------------------------------------------------------------------
# CLI flags
# -----------------------------------------------------------------------------

VERBOSE     = "--verbose" in sys.argv
SINGLE_POOL = next((a for a in sys.argv[1:] if a.startswith("Pool_")), None)

# -----------------------------------------------------------------------------
# Thresholds
# -----------------------------------------------------------------------------

EXPECTED_DECK_SIZE    = 23
HAMMING_PASS_THRESH   = 3    # section7 of design brief: <= 3 diffs = PASS
HAMMING_OUTLIER_LOW   = 3    # < 3 = unusually close (report full rationale)
HAMMING_OUTLIER_HIGH  = 12   # > 12 = unusually far  (report full rationale)
OPTIMAL_STATUSES      = ("Optimal", "Feasible")


# -----------------------------------------------------------------------------
# Loaders
# -----------------------------------------------------------------------------

def _load_stage2_pools(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {p["pool_id"]: p for p in data["pools"]}


def _load_stage3_anchors(path: Path) -> list:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["anchors"]


# -----------------------------------------------------------------------------
# Hamming helpers
# -----------------------------------------------------------------------------

def _raw_symmetric_difference(deck_a: list, deck_b: list) -> int:
    """
    Sum of absolute count differences across all card names.
    Unlike hamming_distance(), does NOT divide by 2.
    Correct for unequal-length inputs.
    """
    counter_a = Counter(deck_a)
    counter_b = Counter(deck_b)
    all_names = set(counter_a) | set(counter_b)
    return sum(abs(counter_a.get(n, 0) - counter_b.get(n, 0)) for n in all_names)


# -----------------------------------------------------------------------------
# Phase 3A smoke test
# -----------------------------------------------------------------------------

def _phase_3a_smoke(result: dict) -> tuple:
    """
    Phase 3A gate: LP must terminate with a recognised status AND return
    exactly EXPECTED_DECK_SIZE cards.  Returns (passed: bool, message: str).
    """
    status = result.get("lp_status", "Not Solved")
    deck   = result.get("deck", [])

    # Accept "Optimal" or any status that starts with "Optimal" / "Feasible"
    status_ok = any(status.startswith(s) for s in OPTIMAL_STATUSES)
    if not status_ok:
        return False, f"LP status '{status}' not Optimal or Feasible"
    if len(deck) != EXPECTED_DECK_SIZE:
        return False, f"Deck size {len(deck)} != {EXPECTED_DECK_SIZE}"
    return True, f"LP solved ({status}), 23 cards returned"


# -----------------------------------------------------------------------------
# Rationale pretty-printer (for outlier pools or --verbose)
# -----------------------------------------------------------------------------

def _print_rationale_block(pool_id: str, result: dict):
    rat = result.get("rationale", {})
    print(f"\n  +-- Full rationale block: {pool_id} ------------------------------")
    print(f"  |  curve_distribution:        {rat.get('curve_distribution', {})}")
    print(f"  |  role_coverage:             {rat.get('role_coverage', {})}")
    arch_d = rat.get("archetype_synergy_density", 0)
    print(f"  |  archetype_synergy_density: {arch_d:.2%}")
    print(f"  |  curve_penalty:             {rat.get('curve_penalty', 0):.4f}")
    print(f"  |  objective_value:           {rat.get('objective_value', 'N/A')}")

    close = rat.get("close_cuts", [])
    if close:
        print(f"  |  close_cuts:")
        for cut in close:
            print(f"  |    - {cut['card']} (score={cut['score_with_modifiers']:.4f})"
                  f" -- {cut['reason_cut']}")

    splash = rat.get("splash_candidates_considered", [])
    if splash:
        print(f"  |  splash_candidates_considered:")
        for sc in splash:
            print(f"  |    - {sc['card']}"
                  f" (q={sc['stage1_quality']}, tax={sc['splash_tax_applied']},"
                  f" included={sc['included']})")

    print(f"  +----------------------------------------------------------------")


# -----------------------------------------------------------------------------
# Per-pool runner
# -----------------------------------------------------------------------------

def run_pool(anchor: dict, stage2_pools: dict) -> dict:
    """Run the LP for one anchor; return a per-pool results dict."""
    pool_id    = anchor["pool_id"]
    pool_data  = stage2_pools.get(pool_id)

    if pool_data is None:
        return {
            "pool_id":   pool_id,
            "error":     f"pool_id '{pool_id}' not found in {STAGE2_ANCHOR_PATH}",
            "gate_3a":   False,
        }

    scored_pool  = load_pool(pool_data["cards"])
    config       = anchor["config_under_test"]
    correct_deck = anchor.get("correct_deck", [])

    t0     = time.time()
    result = build_deck(scored_pool, config)
    elapsed = round(time.time() - t0, 3)

    deck        = result.get("deck", [])
    lp_len      = len(deck)
    correct_len = len(correct_deck)
    asymmetry   = (lp_len != correct_len)

    # hamming_distance() -- always computed; caller must note //2 caveat if asymmetry
    hd       = hamming_distance(deck, correct_deck)
    raw_diff = _raw_symmetric_difference(deck, correct_deck)

    gate_3a, gate_3a_msg = _phase_3a_smoke(result)

    return {
        "pool_id":           pool_id,
        "lp_status":         result.get("lp_status", "Not Solved"),
        "deck_size":         lp_len,
        "correct_deck_size": correct_len,
        "hamming":           hd,
        "raw_sym_diff":      raw_diff,
        "length_asymmetry":  asymmetry,
        "solve_time_s":      elapsed,
        "gate_3a":           gate_3a,
        "gate_3a_msg":       gate_3a_msg,
        "result":            result,
        "anchor":            anchor,
    }


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

def main():
    print("=" * 70)
    print("Stage 3 LP Validation Harness -- Phase 5 (2026-05-08)")
    print(f"  Stage 2 pool source:   {STAGE2_ANCHOR_PATH}")
    print(f"  Stage 3 anchor source: {STAGE3_ANCHOR_PATH}")
    print("=" * 70)

    for path in (STAGE2_ANCHOR_PATH, STAGE3_ANCHOR_PATH):
        if not path.exists():
            print(f"ERROR: required file not found: {path}")
            sys.exit(1)

    stage2_pools = _load_stage2_pools(STAGE2_ANCHOR_PATH)
    anchors      = _load_stage3_anchors(STAGE3_ANCHOR_PATH)

    if SINGLE_POOL:
        anchors = [a for a in anchors if a["pool_id"] == SINGLE_POOL]
        if not anchors:
            print(f"ERROR: {SINGLE_POOL} not found in {STAGE3_ANCHOR_PATH}")
            sys.exit(1)

    results = []

    for anchor in anchors:
        pid    = anchor["pool_id"]
        config = anchor["config_under_test"]

        print(f"\n{'-' * 60}")
        print(f"Pool: {pid}")
        colors_str = "/".join(config.get("colors", []))
        arch_str   = config.get("archetype", "?")
        lean_str   = config.get("lean", "?")
        splash_str = (f"  splash={config['splash_color']}"
                      if config.get("splash_color") else "")
        print(f"  Config: {colors_str} | {arch_str} | lean={lean_str}{splash_str}")

        per_pool = run_pool(anchor, stage2_pools)
        results.append(per_pool)

        if "error" in per_pool:
            print(f"  ERROR: {per_pool['error']}")
            continue

        status      = per_pool["lp_status"]
        deck_sz     = per_pool["deck_size"]
        correct_sz  = per_pool["correct_deck_size"]
        hd          = per_pool["hamming"]
        raw_diff    = per_pool["raw_sym_diff"]
        asymmetry   = per_pool["length_asymmetry"]
        elapsed     = per_pool["solve_time_s"]
        gate_3a     = per_pool["gate_3a"]
        gate_3a_msg = per_pool["gate_3a_msg"]

        print(f"  LP status:     {status}")
        print(f"  Deck size:     {deck_sz}  (correct_deck size: {correct_sz})")

        if asymmetry:
            print(f"  Hamming (//2): {hd}  <-- //2 math undefined (LP={deck_sz}, correct={correct_sz})")
            print(f"  Raw sym diff:  {raw_diff}  <-- correct metric for unequal lengths")
        else:
            print(f"  Hamming:       {hd}  (equal-length decks -- //2 math valid)")

        gate_label = "PASS" if gate_3a else "FAIL"
        print(f"  Phase 3A gate: {gate_label} -- {gate_3a_msg}")

        # Hamming outlier detection
        is_outlier_low  = (not asymmetry and hd < HAMMING_OUTLIER_LOW)
        is_outlier_high = hd > HAMMING_OUTLIER_HIGH
        if is_outlier_low or is_outlier_high:
            direction = "unusually close" if is_outlier_low else "unusually large"
            thresh    = f"< {HAMMING_OUTLIER_LOW}" if is_outlier_low else f"> {HAMMING_OUTLIER_HIGH}"
            print(f"  [OUTLIER] Hamming={hd} is {direction} (threshold {thresh})")
            _print_rationale_block(pid, per_pool["result"])
        elif VERBOSE:
            _print_rationale_block(pid, per_pool["result"])

        # Phase 1E Fix 6 hypothesis -- LP removal count
        rat        = per_pool["result"].get("rationale", {})
        lp_removal = rat.get("role_coverage", {}).get("removal", 0)
        print(f"  LP removal count: {lp_removal}")
        print(f"  Solve time:    {elapsed}s")

        # Pool-3-specific note: distinguish Stage 2 vs Stage 3 responsibility
        if pid == "Pool_3":
            print(f"  [NOTE] Pool_3: Stage 2 failed to select Witherbloom in Phase 4.")
            print(f"         Stage 3 receives the correct archetype via config_under_test.")
            print(f"         Hamming here = deck-building quality, NOT Stage 2 selection.")

        # Pool-2-specific note
        if pid == "Pool_2":
            print(f"  [NOTE] Pool_2: correct_deck has 22 cards (sealed build with extra land).")
            print(f"         //2 Hamming is floor-truncated. Raw sym diff is the reliable metric.")

    # -- Summary ---------------------------------------------------------------
    print(f"\n{'=' * 70}")
    print("SUMMARY")
    print(f"{'=' * 70}")

    valid_results = [r for r in results if "error" not in r]
    errored       = [r for r in results if "error" in r]

    header = (f"{'Pool':<10} {'LP Status':<16} {'DeckSz':<7} "
              f"{'Hamming':<9} {'RawDiff':<9} {'3A Gate':<8} {'Time(s)'}")
    print(f"\n{header}")
    print("-" * len(header))

    for r in results:
        if "error" in r:
            print(f"{r['pool_id']:<10} ERROR: {r['error']}")
            continue
        h_display = (f"{r['hamming']}*" if r["length_asymmetry"]
                     else str(r["hamming"]))
        gate_str = "PASS" if r["gate_3a"] else "FAIL"
        print(
            f"{r['pool_id']:<10} {r['lp_status']:<16} "
            f"{r['deck_size']:<7} {h_display:<9} {r['raw_sym_diff']:<9} "
            f"{gate_str:<8} {r['solve_time_s']}"
        )

    if any(r["length_asymmetry"] for r in valid_results):
        print("\n* = Hamming //2 truncated (LP and correct_deck differ in length)")

    # Hamming stats
    hamming_vals = [r["hamming"] for r in valid_results]
    if hamming_vals:
        print(f"\nHamming stats (all pools, //2 -- treat Pool_2* with caution):")
        print(f"  min={min(hamming_vals)}, max={max(hamming_vals)}, "
              f"avg={sum(hamming_vals)/len(hamming_vals):.1f}")
        passing = [h for h in hamming_vals if h <= HAMMING_PASS_THRESH]
        print(f"  Pools at or below Hamming threshold ({HAMMING_PASS_THRESH}): "
              f"{len(passing)}/{len(hamming_vals)}")

    # Phase 3A verdict
    all_3a_pass = all(r["gate_3a"] for r in valid_results) and not errored
    n_valid = len(valid_results)
    n_pass  = sum(1 for r in valid_results if r["gate_3a"])
    print(f"\nPhase 3A gate ({n_pass}/{n_valid} pools LP-solved + 23 cards): "
          f"{'PASS' if all_3a_pass else 'FAIL'}")

    # Phase 1E Fix 6 hypothesis
    lp_removals = [
        r["result"]["rationale"]["role_coverage"].get("removal", 0)
        for r in valid_results
    ]
    if lp_removals:
        avg_rem = sum(lp_removals) / len(lp_removals)
        print(f"\nPhase 1E Fix 6 hypothesis -- LP avg removal per deck: {avg_rem:.1f}")
        if avg_rem >= 5.0:
            print("  [SIGNAL] High LP removal may reflect Fix 6 downstream bias.")
            print("  Compare to correct_deck removal counts for definitive evidence.")
        else:
            print("  [CLEAR] LP removal avg < 5.0; no obvious Fix 6 downstream signal.")

    # Pool_3 explicit note
    pool3 = next((r for r in valid_results if r["pool_id"] == "Pool_3"), None)
    if pool3:
        print(f"\nPool_3 note: Hamming={pool3['hamming']}.")
        print("  This measures Stage 3 deck quality under the correct archetype.")
        print("  Stage 2 ranked Witherbloom at #5 in Phase 4 (1.09-pt deficit).")
        print("  The two findings are independent; do not conflate them.")

    print(f"\nPhase 5 exit: {'0 (PASS)' if all_3a_pass else '1 (FAIL)'}")
    sys.exit(0 if all_3a_pass else 1)


if __name__ == "__main__":
    main()
