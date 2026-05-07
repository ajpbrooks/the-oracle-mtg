"""
Stage 1 Rubric Validator (Original 10-Anchor Calibration)
==========================================================
Regression check against the 10 generic anchors used to calibrate the rubric.
Calibration achieved mean error 0.08 in the original tuning session (2026-05-01).

This file's purpose: confirm that Phase 1A extensions (Changes 1-6 from the
implementation brief) did NOT regress the original calibration.

Acceptance: mean abs diff < 0.20 (allowing slight drift; the calibration was 0.08).
If mean drift exceeds 0.20, isolate which change caused the regression.

The 10 anchors here are GENERIC (vanilla creatures, generic removal, walls).
They DO NOT exercise the new Phase 1A code paths (X-cost, planeswalker_rate,
spell_rate, lifelink/extended evasion, refined small-body penalty). That's
intentional — this validator is testing that the new code doesn't BREAK the
old calibration, not that it adds new functionality. The held-out test
(stage1_holdout_test.py) tests new functionality.
"""

from card_quality_scorer import Card, score_card


# --- Original 10 anchors (Anthony's hand-scored, calibrated 2026-05-01) ---
ANCHORS = [
    Card(
        name="Stock Bear (2/2 vanilla, 1G)",
        cmc=2, colored_pip_count=1,
        is_creature=True, power=2, toughness=2,
        anchor_low=5.0, anchor_high=5.0,
        notes="Baseline filler creature",
    ),
    Card(
        name="4/4 vanilla for 4 (3G)",
        cmc=4, colored_pip_count=1,
        is_creature=True, power=4, toughness=4,
        anchor_low=5.5, anchor_high=5.5,
        notes="Solid mid-curve threat, unexciting",
    ),
    Card(
        name="1/8 wall for 4 (3W)",
        cmc=4, colored_pip_count=1,
        is_creature=True, power=1, toughness=8, has_wall_type=True,
        anchor_low=6.2, anchor_high=6.2,
        notes="Defensive value test — must route to wall_rate",
    ),
    Card(
        name="Hideous End (1B inst, destroy nonblack creature, rider)",
        cmc=2, colored_pip_count=1,
        is_removal=True, removal_instant=True, removal_unconditional=True,
        removal_rider_count=1, removal_restriction_count=2,
        anchor_low=8.2, anchor_high=8.2,
        notes="Premium 2-mana removal with rider",
    ),
    Card(
        name="Murder (1BB instant, destroy any creature)",
        cmc=3, colored_pip_count=2,
        is_removal=True, removal_instant=True, removal_unconditional=True,
        removal_restriction_count=1,
        anchor_low=6.8, anchor_high=6.8,
        notes="Generic 3-mana destroy",
    ),
    Card(
        name="Vanilla 1/1 for 1 (W)",
        cmc=1, colored_pip_count=1,
        is_creature=True, power=1, toughness=1,
        anchor_low=3.5, anchor_high=3.5,
        notes="Marginal 1-drop — small-body penalty must fire (vanilla)",
    ),
    Card(
        name="3/3 vanilla for 3 (1WG)",
        cmc=3, colored_pip_count=2,
        is_creature=True, power=3, toughness=3,
        anchor_low=5.0, anchor_high=5.0,
        notes="Curve filler",
    ),
    Card(
        name="2/4 vanilla for 4 (3W)",
        cmc=4, colored_pip_count=1,
        is_creature=True, power=2, toughness=4,
        anchor_low=5.0, anchor_high=5.0,
        notes="Defensive but not wall-coded — defensive_value (non-wall) path",
    ),
    Card(
        name="5/5 flying for 5 (3WW), ETB draw",
        cmc=5, colored_pip_count=2,
        is_creature=True, power=5, toughness=5,
        weighted_evasion_score=1.5,  # flying
        etb_activated_bonus=1.5,  # ETB draw a card
        anchor_low=8.5, anchor_high=8.5,
        notes="Bomb-tier flier with ETB",
    ),
    Card(
        name="5/4 deathtouch for BBB",
        cmc=4, colored_pip_count=3,
        is_creature=True, power=5, toughness=4,
        weighted_evasion_score=1.5,  # deathtouch (per calibrated weighting)
        anchor_low=7.5, anchor_high=7.5,
        notes="Pip-cost stress test",
    ),
]


def main():
    print("=" * 105)
    print("STAGE 1 RUBRIC VALIDATOR (Original 10-Anchor Regression Check)".center(105))
    print("Phase 1A extensions must NOT regress the calibrated baseline".center(105))
    print("=" * 105)
    print(f"\n{'Card':<55} {'class':>6} {'def':>5} {'pip':>5} {'Score':>6} {'Anchor':>7} {'Diff':>6}")
    print("-" * 105)

    results = []
    for c in ANCHORS:
        r = score_card(c)
        results.append(r)
        anchor = r["anchor_low"]  # point anchor; low == high
        diff = round(r["base_quality"] - anchor, 2)
        print(
            f"{r['name'][:55]:<55} "
            f"{r['class_rate']:>6.2f} "
            f"{r['defense']:>5.2f} "
            f"{r['pip_pen']:>5.2f} "
            f"{r['base_quality']:>6.2f} "
            f"{anchor:>7.2f} "
            f"{diff:>+6.2f}"
        )

    print(f"\n{'=' * 105}")
    print("DIAGNOSTICS".center(105))
    print("=" * 105)
    diffs = [abs(r["base_quality"] - r["anchor_low"]) for r in results]
    mean_diff = sum(diffs) / len(diffs)
    max_diff = max(diffs)
    within_05 = sum(1 for d in diffs if d <= 0.5)
    within_10 = sum(1 for d in diffs if d <= 1.0)
    print(f"  Mean absolute diff: {mean_diff:.2f}  (calibration baseline: 0.08; regression threshold: 0.20)")
    print(f"  Max absolute diff:  {max_diff:.2f}")
    print(f"  Within ±0.5: {within_05} / {len(results)}")
    print(f"  Within ±1.0: {within_10} / {len(results)}")

    if mean_diff > 0.20:
        print(f"\n  REGRESSION DETECTED: mean drift {mean_diff:.2f} > threshold 0.20")
        print("  Isolate which Phase 1A change caused the regression before proceeding.")
    else:
        print(f"\n  No regression detected (mean drift {mean_diff:.2f} within tolerance).")


if __name__ == "__main__":
    main()
