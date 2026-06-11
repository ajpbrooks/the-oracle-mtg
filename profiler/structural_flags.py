"""
profiler/structural_flags.py — Extreme-flag floors for directional structural priors.
=====================================================================================

Phase 10b-B (2026-06-11). Implements D10b-3 / `phase_10b_B_anchor_validation_analysis.md`.

ONE pure source of truth for the five structural extreme-flags. Both the Stage 3 LP
(`stage3_lp.py`, post-build surface) and the acceptance checker
(`profiler/validate_acceptance.py`, the reframed A3 criterion) import from here. No
thresholds are duplicated anywhere else.

Design principle (D10a-11). Removal / curve / creature-density priors are *directional*
guidance, NOT hard gates. These five flags are the only objective backstop: they fire
*only* on genuinely fragile builds, and a tripped flag is **surfaced** for human
attention (Mode B signal / build-sheet annotation / edit-pass), never auto-corrected and
never used to re-run the LP. `must_include` + `quality_sum` remain the hard anchors
(enforced elsewhere — not here).

The five flags (anchor-validated against all 7 defended decks — 6 SOS `correct_deck`s +
the TMNT 7-1 — so that NONE of them trips; see the analysis doc). DO NOT re-derive these
numbers in implementation; they are locked (D10b-3). If a number feels wrong mid-build,
STOP and flag to Anthony (calibration authority).

  1. removal               : flag if removal_eq < 1.0
  2. curve_single_bucket   : flag if any CMC bucket holds >= 11 cards
  3. curve_empty_mid       : flag if the 2-4 CMC band is empty (b2 + b3 + b4 == 0)
  4. curve_adjacent_ratio  : flag if smoothed (max+1)/(min+1) > 10.0 for any adjacent pair
  5. creatures             : flag if creature count < 10

Curve bucketing matches the analysis exactly: six buckets [<=1, 2, 3, 4, 5, >=6].
This differs from the LP's 1..7 bucketing (`stage3_lp._curve_bucket`) and the harness's
min(cmc,6) bucketing (`stage3_validate._compute_max_bucket_ratio`) — both of those are
left untouched; this module owns the *flag* bucketing only.

removal_eq convention (matches Stage 1 / `stage3_validate._check_structural` and the
authoritative `anthony_removal_eq` in `profiler/validate_a7.py`): hard removal = 1.0,
pseudo-removal = 0.5, additive per card.

Input contract
--------------
`structural_extreme_flags(deck)` accepts a list of "card-like" items. Each item may be:
  - a `ScoredCard` (as in stage3_lp post-build): read `.cmc_raw`/`.cmc`, `.type_line`,
    `.is_removal`, `.is_pseudo_removal`; or
  - a plain dict (as in a committed deck artifact): keys `cmc`, `is_creature`,
    `is_removal`, `is_pseudo_removal` (with `type_line` accepted as a fallback for
    `is_creature`).
This module imports nothing from the Oracle stack, so it stays trivially testable and
cannot create an import cycle between stage3_lp.py and the profiler package.

For fixtures where only the per-axis metrics are known (e.g. the TMNT 7-1, whose
card-level Scryfall data is not committed), call
`structural_extreme_flags_from_metrics({"removal_eq":..., "creature_count":...,
"curve":{...}})` directly with the analysis-measured axes.
"""

from __future__ import annotations

# ─────────────────────────────────────────────────────────────────────────────
# Locked floor numbers (D10b-3). Single source of truth — no duplication elsewhere.
# ─────────────────────────────────────────────────────────────────────────────

REMOVAL_FLOOR = 1.0              # flag if removal_eq < REMOVAL_FLOOR
CURVE_SINGLE_BUCKET_FLOOR = 11   # flag if any bucket count >= this (observed max 9)
CREATURE_FLOOR = 10              # flag if creature_count < this (min observed 12)
ADJ_RATIO_FLOOR = 10.0           # flag if smoothed adjacent ratio > this (binding Pool_4 = 8.00)
# curve_empty_mid has no tunable number: the 2-4 band being empty is the breakage signal.

# Curve buckets, in adjacency order. "le1" = CMC <= 1, "ge6" = CMC >= 6.
CURVE_BUCKETS: tuple[str, ...] = ("le1", "2", "3", "4", "5", "ge6")
# The "mid" band whose emptiness trips curve_empty_mid.
MID_BUCKETS: tuple[str, ...] = ("2", "3", "4")


# ─────────────────────────────────────────────────────────────────────────────
# Card-like accessors — tolerate both ScoredCard objects and plain dicts.
# ─────────────────────────────────────────────────────────────────────────────

def _card_cmc(card) -> float:
    if isinstance(card, dict):
        val = card.get("cmc", card.get("cmc_raw"))
    else:
        val = getattr(card, "cmc", None)
        if val is None:
            val = getattr(card, "cmc_raw", None)
    try:
        return float(val) if val is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _card_is_creature(card) -> bool:
    if isinstance(card, dict):
        if card.get("is_creature") is not None:
            return bool(card["is_creature"])
        return "creature" in (card.get("type_line", "") or "").lower()
    if getattr(card, "is_creature", None) is not None:
        return bool(card.is_creature)
    return "creature" in (getattr(card, "type_line", "") or "").lower()


def _card_is_removal(card) -> bool:
    if isinstance(card, dict):
        return bool(card.get("is_removal", False))
    return bool(getattr(card, "is_removal", False))


def _card_is_pseudo_removal(card) -> bool:
    if isinstance(card, dict):
        return bool(card.get("is_pseudo_removal", False))
    return bool(getattr(card, "is_pseudo_removal", False))


def _bucket_for_cmc(cmc: float) -> str:
    """Map a CMC to one of the six flag buckets [<=1, 2, 3, 4, 5, >=6]."""
    if cmc <= 1:
        return "le1"
    if cmc >= 6:
        return "ge6"
    return str(int(cmc))


# ─────────────────────────────────────────────────────────────────────────────
# Metric computation
# ─────────────────────────────────────────────────────────────────────────────

def compute_structural_metrics(deck) -> dict:
    """
    Compute the per-axis structural metrics the flags operate on.

    Returns:
        {
          "n_cards":        int,
          "removal_eq":     float,   # 1.0 * hard + 0.5 * pseudo
          "creature_count": int,
          "curve":          {"le1":n, "2":n, "3":n, "4":n, "5":n, "ge6":n},
        }
    """
    curve = {b: 0 for b in CURVE_BUCKETS}
    removal_eq = 0.0
    creature_count = 0

    for card in deck:
        curve[_bucket_for_cmc(_card_cmc(card))] += 1
        if _card_is_creature(card):
            creature_count += 1
        if _card_is_removal(card):
            removal_eq += 1.0
        elif _card_is_pseudo_removal(card):
            removal_eq += 0.5

    return {
        "n_cards": len(deck),
        "removal_eq": round(removal_eq, 1),
        "creature_count": creature_count,
        "curve": curve,
    }


def _max_smoothed_adjacent_ratio(curve: dict) -> float:
    """
    Largest smoothed ratio (max(a,b)+1)/(min(a,b)+1) over adjacent bucket pairs.
    Smoothing (+1) is what tolerates legitimate empty buckets in spiky sealed curves
    (raw ratio div-by-zeros on Pool_4's 7@3/0@4 and Pool_3's 5@4/0@5). D10b-3.
    """
    max_ratio = 0.0
    for left, right in zip(CURVE_BUCKETS, CURVE_BUCKETS[1:]):
        a = curve.get(left, 0)
        b = curve.get(right, 0)
        ratio = (max(a, b) + 1) / (min(a, b) + 1)
        if ratio > max_ratio:
            max_ratio = ratio
    return round(max_ratio, 2)


# ─────────────────────────────────────────────────────────────────────────────
# The five flags
# ─────────────────────────────────────────────────────────────────────────────

def structural_extreme_flags_from_metrics(metrics: dict) -> dict:
    """
    Evaluate the five extreme-flags from precomputed metrics.

    `metrics` must provide: removal_eq (float), creature_count (int),
    curve (dict over CURVE_BUCKETS). Use this entry point for fixtures where only
    the per-axis values are known (e.g. the TMNT 7-1).

    Returns:
        {
          "flags": {
            "removal": bool,
            "curve_single_bucket": bool,
            "curve_empty_mid": bool,
            "curve_adjacent_ratio": bool,
            "creatures": bool,
          },
          "any_flag": bool,
          "measured": {
            "removal_eq": float,
            "creature_count": int,
            "curve": {...},
            "max_single_bucket": int,
            "mid_band_sum": int,
            "max_adjacent_ratio_smoothed": float,
          },
        }
    """
    curve = {b: int(metrics.get("curve", {}).get(b, 0)) for b in CURVE_BUCKETS}
    removal_eq = float(metrics.get("removal_eq", 0.0))
    creature_count = int(metrics.get("creature_count", 0))

    max_single_bucket = max(curve.values()) if curve else 0
    mid_band_sum = sum(curve[b] for b in MID_BUCKETS)
    max_adj_ratio = _max_smoothed_adjacent_ratio(curve)

    flags = {
        "removal": removal_eq < REMOVAL_FLOOR,
        "curve_single_bucket": max_single_bucket >= CURVE_SINGLE_BUCKET_FLOOR,
        "curve_empty_mid": mid_band_sum == 0,
        "curve_adjacent_ratio": max_adj_ratio > ADJ_RATIO_FLOOR,
        "creatures": creature_count < CREATURE_FLOOR,
    }

    return {
        "flags": flags,
        "any_flag": any(flags.values()),
        "measured": {
            "removal_eq": round(removal_eq, 1),
            "creature_count": creature_count,
            "curve": curve,
            "max_single_bucket": max_single_bucket,
            "mid_band_sum": mid_band_sum,
            "max_adjacent_ratio_smoothed": max_adj_ratio,
        },
    }


def structural_extreme_flags(deck) -> dict:
    """
    Evaluate the five extreme-flags on a 22-23-card spell deck (length-agnostic).

    `deck` is a list of card-like items (ScoredCard objects or plain dicts — see the
    module docstring's input contract). Returns the same structure as
    `structural_extreme_flags_from_metrics`.
    """
    return structural_extreme_flags_from_metrics(compute_structural_metrics(deck))


def tripped_flag_names(result: dict) -> list[str]:
    """Convenience: sorted list of flag names that tripped in a result dict."""
    return sorted(name for name, tripped in result.get("flags", {}).items() if tripped)
