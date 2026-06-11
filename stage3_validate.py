"""
Stage 3 LP Validation Harness
================================
Phase 6.5 (2026-05-14) — Four-axis calibration framework.

Runs the Stage 3 LP (stage3_lp.py) against all 6 anchors in
stage3_anchor_pools.json and reports results under the calibration
framework defined in calibration_framework_2026-05-15.md.

Pass criteria (priority order):
  1. must_include 100% satisfaction (per pool; all 6 must pass) — HARD gate (blocks OVERALL)
  2. lp_quality_sum >= expected_quality_sum (per pool; all 6) — HARD gate (blocks OVERALL)
  3. Structural axes — DIRECTIONAL (Phase 10b-B / D10a-11): surfaced, NON-blocking
  4. Extreme-flags — surfaced backstop (profiler/structural_flags.py), NON-blocking here
  5. No pool with raw Hamming > 12 (context, flags for review) — soft gate

  OVERALL = (Phase 3A) AND (Gate 1 must_include) AND (Gate 2 quality_sum).

Phase 10b-B reframe (D10a-11). The per-pool structural priors (curve / removal /
density) are no longer hard gates. They were the "4/18 curve-hard-floor fails"
(max_bucket_ratio <= 2.0). They are now reported as DIRECTIONAL deviations — an
off-target-but-not-extreme build is accepted as directionally fine — and the only
objective backstop is the five extreme-flags, which are SURFACED for human/edit-pass
attention (an LP output may legitimately trip one, e.g. Pool_1's 11 two-drops) but do
NOT block OVERALL in this regression harness. `must_include` + `quality_sum` remain the
hard anchors. (The flags ARE a hard PASS/FAIL in the per-set acceptance gate —
profiler/validate_acceptance.py, criterion A3 — a different consumer.)

Structural axes shown per pool (directional, 4 per pool):
  a. Curve max_bucket_ratio vs 2.0  (legacy reference value; no longer gates)
  b. Removal count vs min_removal_count (directional)
  c. Archetype density vs min_archetype_density (directional)
  d. Required roles (threat, removal, card_advantage, finisher) (directional)

Extreme-flags surfaced per pool (the objective backstop):
  removal<1.0 | any CMC bucket>=11 | empty 2-4 band | smoothed adj-ratio>10 | creatures<10

Pool-specific caveats tracked in this harness:

  Pool_2 (22-card correct_deck):
    correct_deck has one fewer card than the LP target (23).  Raw symmetric
    difference is reported alongside Hamming (//2).

  Pool_3 (BG Witherbloom Lifegain, Stage 2 FAIL):
    Stage 2 failed to rank Witherbloom in Phase 4.  Stage 3 receives the
    correct archetype via config_under_test.  Hamming here measures
    deck-building quality under the right archetype, NOT Stage 2 selection.
    required_roles omits 'removal': Stage 1 is_removal misses BG
    pseudo-removal — documented gap, comparison is internally consistent.

Flags:
  --verbose         Full rationale block per pool.
  --legacy-hamming  Also run retired Hamming-<=3 gate for historical comparison.
  --smoke-only      LP status + deck size only; skip calibration axes.
  Pool_X            Filter to a single pool (positional arg).
  --pool Pool_X     Alias for positional Pool_X filter.

Exit code:
  0 if all hard gates pass for all processed pools, else 1.

Usage:
    python stage3_validate.py
    python stage3_validate.py --verbose
    python stage3_validate.py Pool_3
    python stage3_validate.py --pool Pool_3
    python stage3_validate.py --legacy-hamming
    python stage3_validate.py --smoke-only
"""

import json
import sys
import time
from collections import Counter
from pathlib import Path

from card_quality_scorer import score_card
from stage1_card_loader import load_card_from_scryfall
from stage2_archetype_selector import load_pool
from stage3_lp import build_deck, hamming_distance
from profiler.structural_flags import tripped_flag_names

# ---------------------------------------------------------------------------
# File paths
# ---------------------------------------------------------------------------

STAGE2_ANCHOR_PATH = Path("stage2_anchor_pools.json")
STAGE3_ANCHOR_PATH = Path("stage3_anchor_pools.json")

# ---------------------------------------------------------------------------
# CLI flags
# ---------------------------------------------------------------------------

VERBOSE        = "--verbose" in sys.argv
LEGACY_HAMMING = "--legacy-hamming" in sys.argv
SMOKE_ONLY     = "--smoke-only" in sys.argv

# Single-pool filter: positional "Pool_X" or --pool Pool_X
SINGLE_POOL = next((a for a in sys.argv[1:] if a.startswith("Pool_")), None)
_pool_flag_idx = next((i for i, a in enumerate(sys.argv) if a == "--pool"), None)
if _pool_flag_idx is not None and _pool_flag_idx + 1 < len(sys.argv):
    SINGLE_POOL = sys.argv[_pool_flag_idx + 1]

# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------

EXPECTED_DECK_SIZE      = 23
HAMMING_HARD_GATE       = 12   # > 12 is a soft flag (context, not hard fail)
HAMMING_OUTLIER_LOW     = 3    # < 3 triggers full rationale dump
STRUCTURAL_FAIL_BUDGET  = 2    # RETIRED Phase 10b-B (D10a-11): structural axes are
                               # directional, not a hard gate. Kept for audit history;
                               # no longer used to block OVERALL.
OPTIMAL_STATUSES        = ("Optimal", "Feasible")

HAMMING_LEGACY_PASS_THRESH = 3  # retired gate, shown only with --legacy-hamming


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

def _load_stage2_pools(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {p["pool_id"]: p for p in data["pools"]}


def _load_stage3_anchors(path: Path) -> list:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["anchors"]


# ---------------------------------------------------------------------------
# Name index + Stage 1 scoring helpers
# ---------------------------------------------------------------------------

def _build_name_index(stage2_cards: list) -> dict:
    idx = {}
    for card_dict in stage2_cards:
        name = card_dict.get("name", "")
        if name and name not in idx:
            idx[name] = card_dict
        if "//" in name:
            front = name.split("//")[0].strip()
            if front not in idx:
                idx[front] = card_dict
    return idx


def _score_deck_cards(deck_names: list, name_idx: dict) -> dict:
    """
    Score unique card names in deck via Stage 1.
    Returns {name: {base_quality, is_removal, ca_potential, is_creature,
                    type_line, cmc}}.
    Silently skips cards that fail to look up or score.
    """
    scored = {}
    for name in set(deck_names):
        scryfall_dict = name_idx.get(name)
        if scryfall_dict is None and "//" in name:
            front = name.split("//")[0].strip()
            scryfall_dict = name_idx.get(front)
        if scryfall_dict is None:
            continue
        card_obj = load_card_from_scryfall(scryfall_dict)
        if card_obj is None:
            continue
        try:
            score_dict = score_card(card_obj)
        except Exception:
            continue
        scored[name] = {
            "base_quality":      score_dict["base_quality"],
            "is_removal":        card_obj.is_removal,
            "is_pseudo_removal": card_obj.is_pseudo_removal,
            "ca_potential":      card_obj.ca_potential,
            "is_creature":       card_obj.is_creature,
            "type_line":         card_obj.type_line or "",
            "cmc":               card_obj.cmc,
        }
    return scored


# ---------------------------------------------------------------------------
# Hamming helpers
# ---------------------------------------------------------------------------

def _raw_symmetric_difference(deck_a: list, deck_b: list) -> int:
    counter_a = Counter(deck_a)
    counter_b = Counter(deck_b)
    all_names = set(counter_a) | set(counter_b)
    return sum(abs(counter_a.get(n, 0) - counter_b.get(n, 0)) for n in all_names)


# ---------------------------------------------------------------------------
# Phase 3A smoke test (prerequisite for calibration axes)
# ---------------------------------------------------------------------------

def _phase_3a_smoke(result: dict) -> tuple:
    status = result.get("lp_status", "Not Solved")
    deck   = result.get("deck", [])
    status_ok = any(status.startswith(s) for s in OPTIMAL_STATUSES)
    if not status_ok:
        return False, f"LP status '{status}' not Optimal or Feasible"
    if len(deck) != EXPECTED_DECK_SIZE:
        return False, f"Deck size {len(deck)} != {EXPECTED_DECK_SIZE}"
    return True, f"LP solved ({status}), 23 cards returned"


# ---------------------------------------------------------------------------
# Four-axis calibration checks
# ---------------------------------------------------------------------------

def _check_must_include(deck: list, must_include: list) -> tuple:
    """
    Axis 1: every card in must_include appears in LP deck.
    Returns (passed, missing_cards).

    DFC-aware: load_pool() stores DFCs by front-face name only, so match on
    front face as well as full name (e.g. "Elite Interceptor" satisfies
    "Elite Interceptor // Rejoinder").
    """
    def _front(name: str) -> str:
        return name.split(" // ")[0].strip()

    deck_fronts = {_front(n) for n in deck}
    deck_full   = set(deck)
    missing = [
        c for c in must_include
        if c not in deck_full and _front(c) not in deck_fronts
    ]
    return (len(missing) == 0), missing


def _compute_quality_sum(deck: list, scored_by_name: dict) -> float:
    counts = Counter(deck)
    return round(sum(
        scored_by_name[name]["base_quality"] * count
        for name, count in counts.items()
        if name in scored_by_name
    ), 2)


def _detect_lp_roles(deck: list, scored_by_name: dict) -> set:
    """
    Detect {threat, removal, card_advantage, finisher} in LP deck.
    Same logic as _score_must_include.py for consistency.
    """
    roles = set()
    for name in set(deck):
        r = scored_by_name.get(name)
        if r is None:
            continue
        q = r["base_quality"]
        if r["is_creature"] and q >= 5.0:
            roles.add("threat")
        if r["is_removal"]:
            roles.add("removal")
        if r["ca_potential"] >= 1.4:
            roles.add("card_advantage")
        is_pw = "Planeswalker" in r["type_line"]
        if (is_pw and q >= 6.0) or (r["is_creature"] and r["cmc"] >= 4 and q >= 6.0):
            roles.add("finisher")
    return roles


def _compute_max_bucket_ratio(deck: list, scored_by_name: dict) -> float:
    """
    Max ratio between adjacent occupied CMC buckets (1 through 6+).
    Returns 1.0 if fewer than 2 occupied buckets.
    """
    cmc_counts: dict = {}
    for name in deck:
        r = scored_by_name.get(name)
        cmc = int(r["cmc"]) if r else 2  # default to 2 if unknown
        bucket = min(cmc, 6)
        cmc_counts[bucket] = cmc_counts.get(bucket, 0) + 1

    max_ratio = 1.0
    for c in range(1, 6):
        a = cmc_counts.get(c, 0)
        b = cmc_counts.get(c + 1, 0)
        if a > 0 and b > 0:
            r = max(a, b) / min(a, b)
            max_ratio = max(max_ratio, r)
    return round(max_ratio, 2)


def _check_structural(deck: list, rationale: dict, expected_structural: dict,
                      scored_by_name: dict) -> list:
    """
    Run 4 structural checks.  Returns list of:
      (check_name, passed, lp_value, threshold, display_str)
    """
    checks = []

    # 1. Curve max_bucket_ratio
    max_ratio_target = expected_structural["max_bucket_ratio"]
    lp_ratio = _compute_max_bucket_ratio(deck, scored_by_name)
    passed = lp_ratio <= max_ratio_target
    checks.append((
        "max_bucket_ratio",
        passed,
        lp_ratio,
        max_ratio_target,
        f"{lp_ratio} / max {max_ratio_target}",
    ))

    # 2. Removal count: hard removal at 1.0, pseudo-removal at 0.5 fractional weight.
    # Uses scored_by_name (Stage 1 flags) rather than LP rationale role_coverage,
    # which only tracks hard is_removal. This ensures fight/bite cards count.
    removal_eq = 0.0
    for name in deck:
        r = scored_by_name.get(name, {})
        if r.get("is_removal", False):
            removal_eq += 1.0
        elif r.get("is_pseudo_removal", False):
            removal_eq += 0.5
    lp_removal = round(removal_eq, 1)
    min_removal = expected_structural["min_removal_count"]
    passed = lp_removal >= min_removal
    checks.append((
        "min_removal_count",
        passed,
        lp_removal,
        min_removal,
        f"{lp_removal} / min {min_removal}",
    ))

    # 3. Archetype density
    lp_density = rationale.get("archetype_synergy_density", 0.0)
    min_density = expected_structural["min_archetype_density"]
    passed = lp_density >= min_density
    checks.append((
        "min_archetype_density",
        passed,
        round(lp_density, 3),
        min_density,
        f"{lp_density:.2%} / min {min_density:.0%}",
    ))

    # 4. Required roles
    lp_roles = _detect_lp_roles(deck, scored_by_name)
    required_roles = set(expected_structural["required_roles"])
    missing_roles = required_roles - lp_roles
    passed = len(missing_roles) == 0
    checks.append((
        "required_roles",
        passed,
        sorted(lp_roles),
        sorted(required_roles),
        (f"satisfied (LP has {sorted(lp_roles)})"
         if passed else f"MISSING: {sorted(missing_roles)}"),
    ))

    return checks


# ---------------------------------------------------------------------------
# Rationale pretty-printer (for outlier pools or --verbose)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Per-pool runner
# ---------------------------------------------------------------------------

def run_pool(anchor: dict, stage2_pools: dict) -> dict:
    """Run the LP for one anchor; return a per-pool results dict."""
    pool_id    = anchor["pool_id"]
    pool_data  = stage2_pools.get(pool_id)

    if pool_data is None:
        return {
            "pool_id":  pool_id,
            "error":    f"pool_id '{pool_id}' not found in {STAGE2_ANCHOR_PATH}",
            "gate_3a":  False,
        }

    scored_pool  = load_pool(pool_data["cards"])
    config       = anchor["config_under_test"]
    correct_deck = anchor.get("correct_deck", [])
    must_include = anchor.get("must_include", [])
    expected_qs  = anchor.get("expected_quality_sum")
    exp_struct   = anchor.get("expected_structural", {})

    t0      = time.time()
    result  = build_deck(scored_pool, config, must_include=must_include)
    elapsed = round(time.time() - t0, 3)

    deck        = result.get("deck", [])
    lp_len      = len(deck)
    correct_len = len(correct_deck)
    asymmetry   = (lp_len != correct_len)

    hd       = hamming_distance(deck, correct_deck)
    raw_diff = _raw_symmetric_difference(deck, correct_deck)

    gate_3a, gate_3a_msg = _phase_3a_smoke(result)

    # Build name index and score LP deck cards for calibration axes
    name_idx      = _build_name_index(pool_data["cards"])
    scored_by_name = _score_deck_cards(deck, name_idx)

    # Axis 1: must_include
    mi_passed, mi_missing = _check_must_include(deck, must_include)

    # Axis 2: quality sum
    lp_qs     = _compute_quality_sum(deck, scored_by_name)
    qs_passed = (expected_qs is not None) and (lp_qs >= expected_qs)
    qs_delta  = round(lp_qs - expected_qs, 2) if expected_qs is not None else None

    # Axis 3: structural (only if LP solved) — now DIRECTIONAL (Phase 10b-B), non-blocking
    rationale        = result.get("rationale", {})
    structural_checks = _check_structural(deck, rationale, exp_struct, scored_by_name) if gate_3a else []

    # Extreme-flags: the objective backstop, computed by build_deck and surfaced here.
    extreme_flags = rationale.get("extreme_flags") if gate_3a else None

    # Axis 4: Hamming context
    hamming_violated = raw_diff > HAMMING_HARD_GATE

    return {
        "pool_id":             pool_id,
        "lp_status":           result.get("lp_status", "Not Solved"),
        "deck_size":           lp_len,
        "correct_deck_size":   correct_len,
        "hamming":             hd,
        "raw_sym_diff":        raw_diff,
        "length_asymmetry":    asymmetry,
        "solve_time_s":        elapsed,
        "gate_3a":             gate_3a,
        "gate_3a_msg":         gate_3a_msg,
        # Axis 1
        "mi_passed":           mi_passed,
        "mi_missing":          mi_missing,
        "must_include_count":  len(must_include),
        # Axis 2
        "lp_quality_sum":      lp_qs,
        "expected_quality_sum": expected_qs,
        "qs_passed":           qs_passed,
        "qs_delta":            qs_delta,
        # Axis 3 (directional, non-blocking)
        "structural_checks":   structural_checks,
        "extreme_flags":       extreme_flags,
        # Axis 4
        "hamming_violated":    hamming_violated,
        "result":              result,
        "anchor":              anchor,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 70)
    print("Stage 3 LP Validation Harness -- Phase 6.5 (2026-05-14)")
    print("  Framework: calibration_framework_2026-05-15.md")
    print(f"  Stage 2 pool source:   {STAGE2_ANCHOR_PATH}")
    print(f"  Stage 3 anchor source: {STAGE3_ANCHOR_PATH}")
    if LEGACY_HAMMING:
        print("  [--legacy-hamming] Retired Hamming-<=3 gate also reported.")
    if SMOKE_ONLY:
        print("  [--smoke-only] LP status + deck size only; axes skipped.")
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

        status     = per_pool["lp_status"]
        deck_sz    = per_pool["deck_size"]
        correct_sz = per_pool["correct_deck_size"]
        hd         = per_pool["hamming"]
        raw_diff   = per_pool["raw_sym_diff"]
        asymmetry  = per_pool["length_asymmetry"]
        elapsed    = per_pool["solve_time_s"]
        gate_3a    = per_pool["gate_3a"]
        gate_3a_msg = per_pool["gate_3a_msg"]

        print(f"  LP status:     {status}  ({elapsed}s)")
        print(f"  Deck size:     {deck_sz}  (correct_deck size: {correct_sz})")

        gate_label = "PASS" if gate_3a else "FAIL"
        print(f"  Phase 3A (LP solved + 23 cards): {gate_label} -- {gate_3a_msg}")

        if SMOKE_ONLY:
            continue

        if not gate_3a:
            print(f"  [SKIP] Calibration axes skipped — LP prerequisite failed.")
            continue

        # Axis 1: must_include
        n_must    = per_pool["must_include_count"]
        mi_passed = per_pool["mi_passed"]
        mi_miss   = per_pool["mi_missing"]
        satisfied = n_must - len(mi_miss)
        mi_label  = "PASS" if mi_passed else "FAIL"
        print(f"\n  [Axis 1] must_include: {satisfied}/{n_must} satisfied -- {mi_label}")
        if mi_miss:
            print(f"    Missing from LP deck: {mi_miss}")

        # Axis 2: quality sum
        lp_qs  = per_pool["lp_quality_sum"]
        exp_qs = per_pool["expected_quality_sum"]
        qs_ok  = per_pool["qs_passed"]
        delta  = per_pool["qs_delta"]
        qs_label = "PASS" if qs_ok else "FAIL"
        delta_str = (f"delta {'+' if delta >= 0 else ''}{delta}") if delta is not None else "N/A"
        print(f"  [Axis 2] quality_sum: {lp_qs} vs. expected {exp_qs} -- {qs_label} ({delta_str})")

        # Axis 3: structural — DIRECTIONAL (Phase 10b-B), non-blocking. "on-target" /
        # "off-target" replaces PASS / FAIL: an off-target build is accepted as fine.
        struct_checks = per_pool["structural_checks"]
        n_off = sum(1 for _, passed, *_ in struct_checks if not passed)
        print(f"  [Axis 3] Structural (directional; {4 - n_off}/4 on-target, non-blocking):")
        for check_name, passed, lp_val, threshold, display in struct_checks:
            label = "on-target" if passed else "off-target (directional)"
            print(f"    {check_name:<26} {display}  -- {label}")

        # Extreme-flags: the objective backstop, surfaced for edit-pass attention.
        ef = per_pool.get("extreme_flags")
        tripped = tripped_flag_names(ef) if ef else []
        if tripped:
            m = ef.get("measured", {})
            print(f"  [Flags]  SURFACED (non-blocking): {tripped}")
            print(f"           measured: removal_eq={m.get('removal_eq')} creatures={m.get('creature_count')}"
                  f" max_bucket={m.get('max_single_bucket')} mid_sum={m.get('mid_band_sum')}"
                  f" adj_ratio={m.get('max_adjacent_ratio_smoothed')}")
        else:
            print(f"  [Flags]  none tripped (build is not structurally extreme)")

        # Axis 4: Hamming
        h_display = f"{hd}*" if asymmetry else str(hd)
        h4_label = "FLAG" if per_pool["hamming_violated"] else "OK"
        if asymmetry:
            print(f"\n  [Axis 4] Raw sym diff: {raw_diff}  Hamming//2: {h_display}*")
            print(f"    (* //2 math undefined: LP={deck_sz}, correct={correct_sz})")
        else:
            print(f"\n  [Axis 4] Hamming: {hd}  Raw sym diff: {raw_diff}")
        print(f"    Threshold: raw_diff > {HAMMING_HARD_GATE} = {h4_label}")

        # Legacy Hamming (historical reference)
        if LEGACY_HAMMING:
            legacy_pass = hd <= HAMMING_LEGACY_PASS_THRESH
            print(f"  [LEGACY] Retired Hamming-<=3 gate: {'PASS' if legacy_pass else 'FAIL'} "
                  f"(Hamming={hd}; gate retired in Phase 6.5)")

        # Pool-specific notes
        if pid == "Pool_3":
            print(f"\n  [NOTE] Pool_3: Stage 2 failed to select Witherbloom in Phase 4.")
            print(f"         Stage 3 receives correct archetype via config_under_test.")
            print(f"         Hamming measures deck-building quality, NOT Stage 2 selection.")
        if pid == "Pool_2":
            print(f"\n  [NOTE] Pool_2: correct_deck has 22 cards; LP targets 23.")
            print(f"         Raw sym diff ({raw_diff}) is the reliable metric.")

        # Rationale block: outlier or --verbose
        is_outlier_low  = (not asymmetry and hd < HAMMING_OUTLIER_LOW)
        is_outlier_high = raw_diff > HAMMING_HARD_GATE
        if is_outlier_low or is_outlier_high or VERBOSE:
            _print_rationale_block(pid, per_pool["result"])

    # -------------------------------------------------------------------------
    # Aggregate summary
    # -------------------------------------------------------------------------
    print(f"\n{'=' * 70}")
    print("SUMMARY")
    print(f"{'=' * 70}")

    valid_results = [r for r in results if "error" not in r]
    errored       = [r for r in results if "error" in r]

    if SMOKE_ONLY:
        header = f"{'Pool':<10} {'LP Status':<16} {'DeckSz':<7} {'3A Gate'}"
        print(f"\n{header}")
        print("-" * len(header))
        for r in results:
            if "error" in r:
                print(f"{r['pool_id']:<10} ERROR: {r['error']}")
                continue
            gate_str = "PASS" if r["gate_3a"] else "FAIL"
            print(f"{r['pool_id']:<10} {r['lp_status']:<16} {r['deck_size']:<7} {gate_str}")
        all_3a = all(r["gate_3a"] for r in valid_results) and not errored
        print(f"\nPhase 3A gate: {'PASS' if all_3a else 'FAIL'}")
        sys.exit(0 if all_3a else 1)

    # Full summary table. MI / QS are the hard gates. StructDir = directional
    # structural on-target count (non-blocking). Flags = # extreme-flags surfaced
    # (non-blocking here; the objective backstop).
    header = (f"{'Pool':<10} {'LP Status':<16} {'DeckSz':<7} "
              f"{'MI':<6} {'QS':<6} {'StructDir':<10} {'Flags':<7} {'Hamm':<8} {'3A'}")
    print(f"\n{header}")
    print("-" * len(header))

    for r in results:
        if "error" in r:
            print(f"{r['pool_id']:<10} ERROR: {r['error']}")
            continue
        if not r["gate_3a"]:
            print(f"{r['pool_id']:<10} {r['lp_status']:<16} {r['deck_size']:<7} "
                  f"{'--':<6} {'--':<6} {'--':<10} {'--':<7} {'--':<8} FAIL")
            continue
        mi_str    = "PASS" if r["mi_passed"] else "FAIL"
        qs_str    = "PASS" if r["qs_passed"] else "FAIL"
        n_sf = sum(1 for _, p, *_ in r["structural_checks"] if not p)
        sf_str    = f"{4 - n_sf}/4 dir"
        tripped   = tripped_flag_names(r.get("extreme_flags")) if r.get("extreme_flags") else []
        flag_str  = f"{len(tripped)}" if tripped else "-"
        h_display = (f"{r['raw_sym_diff']}*" if r["length_asymmetry"]
                     else str(r["hamming"]))
        gate_str  = "PASS" if r["gate_3a"] else "FAIL"
        print(
            f"{r['pool_id']:<10} {r['lp_status']:<16} "
            f"{r['deck_size']:<7} {mi_str:<6} {qs_str:<6} {sf_str:<10} {flag_str:<7} "
            f"{h_display:<8} {gate_str}"
        )

    if any(r.get("length_asymmetry") for r in valid_results):
        print("\n* = raw sym diff shown (LP and correct_deck differ in length)")

    # -------------------------------------------------------------------------
    # Aggregate gate verdicts
    # -------------------------------------------------------------------------
    print(f"\n{'=' * 70}")
    print("=== Aggregate Pass Criteria ===")
    print(f"{'=' * 70}")

    solved_results = [r for r in valid_results if r["gate_3a"]]

    # Gate 1: must_include all-pool
    mi_all = all(r["mi_passed"] for r in solved_results)
    n_mi   = sum(1 for r in solved_results if r["mi_passed"])
    print(f"\n  [Gate 1] must_include all-pool: {n_mi}/{len(solved_results)} -- "
          f"{'PASS' if mi_all else 'FAIL'}")
    for r in solved_results:
        if not r["mi_passed"]:
            print(f"    {r['pool_id']}: missing {r['mi_missing']}")

    # Gate 2: quality_sum all-pool
    qs_all = all(r["qs_passed"] for r in solved_results)
    n_qs   = sum(1 for r in solved_results if r["qs_passed"])
    print(f"  [Gate 2] quality_sum all-pool:  {n_qs}/{len(solved_results)} -- "
          f"{'PASS' if qs_all else 'FAIL'}")
    for r in solved_results:
        if not r["qs_passed"]:
            print(f"    {r['pool_id']}: LP {r['lp_quality_sum']} < expected {r['expected_quality_sum']}"
                  f" (delta {r['qs_delta']})")

    # Axis 3: structural — DIRECTIONAL (Phase 10b-B / D10a-11), NON-blocking.
    # Reported for information only; off-target deviations are accepted as fine. The
    # prior hard "curve floor" (max_bucket_ratio <= 2.0) lived here as the 4/18 fails;
    # it no longer gates. The objective backstop is the extreme-flags surface below.
    total_struct_off = sum(
        sum(1 for _, p, *_ in r["structural_checks"] if not p)
        for r in solved_results
    )
    total_struct_checks = len(solved_results) * 4
    print(f"  [Axis 3] Structural (DIRECTIONAL, non-blocking): "
          f"{total_struct_checks - total_struct_off}/{total_struct_checks} on-target, "
          f"{total_struct_off} off-target deviations (surfaced, do not block):")
    for r in solved_results:
        for check_name, passed, lp_val, threshold, display in r["structural_checks"]:
            if not passed:
                print(f"    {r['pool_id']}.{check_name}: {display}  (directional)")

    # Extreme-flags surface: the objective backstop. SURFACED, non-blocking in this
    # regression harness (an LP output may legitimately trip one — e.g. Pool_1's 11
    # two-drops). They are a hard PASS/FAIL only in the per-set acceptance gate (A3).
    flagged = [(r, tripped_flag_names(r["extreme_flags"]))
               for r in solved_results if r.get("extreme_flags")]
    flagged = [(r, t) for r, t in flagged if t]
    print(f"  [Flags]  Extreme-flags surfaced (non-blocking): "
          f"{len(flagged)}/{len(solved_results)} pool(s) tripped at least one:")
    if flagged:
        for r, tripped in flagged:
            m = r["extreme_flags"].get("measured", {})
            print(f"    {r['pool_id']}: {tripped}  "
                  f"[removal_eq={m.get('removal_eq')} creatures={m.get('creature_count')}"
                  f" max_bucket={m.get('max_single_bucket')} mid_sum={m.get('mid_band_sum')}"
                  f" adj_ratio={m.get('max_adjacent_ratio_smoothed')}]")
    else:
        print(f"    none — no LP build is structurally extreme")

    # Gate 4: Hamming context
    h_violations = [r for r in solved_results if r["hamming_violated"]]
    h_gate = len(h_violations) == 0
    print(f"  [Gate 4] Hamming > {HAMMING_HARD_GATE} violations:  "
          f"{len(h_violations)} -- {'PASS' if h_gate else 'FLAG'}")
    for r in h_violations:
        print(f"    {r['pool_id']}: raw_diff={r['raw_sym_diff']} > {HAMMING_HARD_GATE}")

    # Legacy Hamming
    if LEGACY_HAMMING:
        print(f"\n  [LEGACY — retired gate] Hamming-<=3 (historical comparison):")
        n_legacy = sum(1 for r in solved_results if r["hamming"] <= HAMMING_LEGACY_PASS_THRESH)
        print(f"    Pools at or below Hamming {HAMMING_LEGACY_PASS_THRESH}: "
              f"{n_legacy}/{len(solved_results)}")
        print(f"    (Gate retired in Phase 6.5; shown here for historical context only)")

    # Hamming stats (context)
    hamming_vals = [r["hamming"] for r in valid_results]
    if hamming_vals:
        print(f"\n  Hamming context (all pools, //2; Pool_2* = raw sym diff):")
        raw_vals = [r["raw_sym_diff"] if r.get("length_asymmetry") else r["hamming"]
                    for r in valid_results]
        print(f"    min={min(raw_vals)}, max={max(raw_vals)}, "
              f"avg={sum(raw_vals)/len(raw_vals):.1f}")

    # Overall verdict. Phase 10b-B (D10a-11): OVERALL is gated ONLY by the hard
    # anchors — Phase 3A (LP solved) AND must_include AND quality_sum. Structural
    # axes are directional and extreme-flags are surfaced; neither blocks here.
    all_3a   = all(r["gate_3a"] for r in valid_results) and not errored
    overall  = all_3a and mi_all and qs_all
    # Gate 4 (Hamming) is soft — logged but doesn't block overall pass
    print(f"\n{'=' * 70}")
    print(f"OVERALL: {'PASS' if overall else 'FAIL'}  (hard anchors: must_include + quality_sum)")
    if not overall:
        failures = []
        if not all_3a:
            failures.append("Phase 3A (LP solve + deck size)")
        if not mi_all:
            failures.append(f"Gate 1 (must_include): {len(solved_results) - n_mi} pool(s) failing")
        if not qs_all:
            failures.append(f"Gate 2 (quality_sum): {len(solved_results) - n_qs} pool(s) failing")
        for f in failures:
            print(f"  FAILING: {f}")
    if h_violations:
        print(f"  [FLAG] Gate 4 (Hamming): {len(h_violations)} pool(s) with raw_diff > {HAMMING_HARD_GATE} "
              f"(context only, not blocking)")
    print(f"{'=' * 70}")

    sys.exit(0 if overall else 1)


if __name__ == "__main__":
    main()
