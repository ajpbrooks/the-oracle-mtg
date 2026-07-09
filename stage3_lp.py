"""
Stage 3 — Deck Construction LP (v1)
=====================================
Builds the strongest 23-spell sealed deck for a given archetype
configuration using integer linear programming (ILP) via PuLP.

Design brief: stage3_lp_refactor_brief.md (2026-05-08)

Entry point:
    build_deck(pool, config) -> dict

Arguments:
    pool:   list[ScoredCard] from load_pool() in stage2_archetype_selector.py
    config: dict with keys:
        colors         list[str]  main colors, e.g. ["B", "G"]
        archetype      str        e.g. "SOS Witherbloom Lifegain"
        lean           str        "aggro" | "midrange" | "defensive"
        splash_color   str        optional third-color splash, e.g. "R"

Output schema (§5 of design brief):
    {
        "deck": [card_name, ...],           # 23 spells
        "splash_flags": [card_name, ...],   # cards Stage 4 must validate mana for
        "lp_status": str,                   # "Optimal" | "Feasible" | etc.
        "solve_time_s": float,
        "rationale": {
            "config": {...},
            "objective_value": float | None,
            "stage2_input_score": None,     # filled by orchestrator; not known here
            "role_coverage": {...},
            "curve_distribution": {...},
            "curve_penalty": float,
            "archetype_synergy_density": float,
            "selected_with_reasoning": [...],
            "close_cuts": [...],
            "splash_candidates_considered": [...],
        }
    }

Calibration state (Phase 5 baseline — 2026-05-08):
    Phase 3A: LP scaffolding + hard constraints        IMPLEMENTED
    Phase 3B: Archetype premium                        IMPLEMENTED (uncalibrated v1)
    Phase 3C: Curve constraint                         IMPLEMENTED (uncalibrated v1)
    Phase 3D: Lean modifier                            IMPLEMENTED (uncalibrated v1)
    Phase 3E: Splash candidate handling                IMPLEMENTED (eyeballed tax = 0.85)
    Phase 3F: Rationale output                         IMPLEMENTED (schema-conformant)

All coefficient ranges are v1 eyeballed; calibration debt documented in §8
of the design brief. The hamming_distance() function at the bottom of this
file is the regression metric used by stage3_validate.py.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Optional

import pulp

from stage2_archetype_selector import (
    ScoredCard,
    load_pool,
    splash_candidate_for,
    SOS_ENGINES,
    ARCHETYPE_COLORS,
    SOS_ENGINE_SET,
)
from role_taxonomy import classify_card
from profiler.structural_flags import structural_extreme_flags


# ─────────────────────────────────────────────────────────────────────────────
# LP configuration constants
# v1 uncalibrated — calibration debt documented per §8 of the design brief.
# ─────────────────────────────────────────────────────────────────────────────

DECK_SIZE = 23           # exactly 23 non-land spells per §3 hard constraints
S_MAX = 2                # max splash cards per §3 hard constraints
SOLVE_TIMEOUT_SECS = 30  # CBC solver wall-clock limit

# Splash tax: multiplier < 1.0 applied to off-color splash candidates.
# v1 eyeballed at 0.85 per §8 calibration debt table.
# Calibration deferred until 5+ splash-bearing anchors are collected.
SPLASH_TAX_DEFAULT = 0.85

# ─────────────────────────────────────────────────────────────────────────────
# Role coverage bonus schedule with diminishing returns (§3 objective function).
# Format: {role: [(count_threshold, bonus_awarded), ...]}
# The LP awards bonus_awarded when at least count_threshold cards with that
# role are included. Each entry represents an incremental tier.
#
# Phase 10b-B (D10a-11): the removal schedule is DEMOTED from a near-hard target
# (Phase 8 first=4.0 — large enough to swap a quality-7 card for a quality-3
# removal, i.e. "drag in a card to hit a removal count") to a low DIRECTIONAL
# nudge (first=0.50, diminishing fast, capped at 4 pieces). The nudge only breaks
# ties toward interaction among similar-quality cards; it cannot override a
# must_include (a hard constraint) or pull the deck below quality_sum (shrinking
# an additive bonus can only raise the realized base-quality sum). The objective
# backstop against a genuinely removal-LESS build is now the post-build
# `removal < 1.0` extreme-flag (profiler/structural_flags.py), surfaced for human
# attention — NOT a forced count. The other role-coverage bonuses are already
# nudge-level and are functional role coverage (threat/CA/finisher), not the
# removal/curve/density structural priors the D10b-3 reframe targets — left as-is.
# ─────────────────────────────────────────────────────────────────────────────

ROLE_BONUS_SCHEDULE: dict[str, list[tuple[int, float]]] = {
    "removal":   [(1, 0.50), (2, 0.30), (3, 0.15), (4, 0.05)],  # Phase 10b-B: demoted from [(1,4.0),(2,2.4),(3,1.6),(4,0.8),(5,0.4)] to a directional nudge (D10a-11)
    "card_draw": [(1, 0.30), (2, 0.15), (3, 0.05)],
    "evasion":   [(1, 0.20), (2, 0.10), (3, 0.05)],
    "fixer":     [(1, 0.15), (2, 0.10)],
    "finisher":  [(1, 0.30), (2, 0.15), (3, 0.05)],
}

# ─────────────────────────────────────────────────────────────────────────────
# Generic v1 curve targets per lean (must each sum to DECK_SIZE = 23).
# CMC bucket 7 captures all CMC ≥ 7.
# Archetype-specific curve targets are calibration debt (§8).
# ─────────────────────────────────────────────────────────────────────────────

CURVE_TARGETS: dict[str, dict[int, int]] = {
    # Bell curve centered at CMC 3 for midrange (2+4+6+5+4+2+0 = 23)
    "midrange":  {1: 2, 2: 4, 3: 6, 4: 5, 5: 4, 6: 2, 7: 0},
    # Front-loaded for aggro (4+6+5+4+3+1+0 = 23)
    "aggro":     {1: 4, 2: 6, 3: 5, 4: 4, 5: 3, 6: 1, 7: 0},
    # Back-loaded for defensive (1+3+5+6+5+2+1 = 23)
    "defensive": {1: 1, 2: 3, 3: 5, 4: 6, 5: 5, 6: 2, 7: 1},
}
DEFAULT_LEAN = "midrange"

# Penalty weight per card of deviation from curve target per CMC bucket.
# Phase 10b-B (D10a-11): this is now explicitly a LOW-WEIGHT DIRECTIONAL NUDGE,
# not a target the build must hit. At 0.10 it is already dominated by base_quality
# (~5.5/card) — the LP freely deviates (e.g. Pool_1 stacks 11 two-drops), so it
# imposes no hard cliff and cannot pull the deck below quality_sum. There is NO
# curve hard floor in the LP; the prior ≤2.0 "curve hard floor" was a gate in
# stage3_validate.py (max_bucket_ratio), demoted to directional in this phase. The
# objective backstop against a genuinely broken curve is the post-build extreme-flag
# set (single-bucket ≥11 / empty 2-4 band / smoothed adjacent ratio >10), surfaced
# for human attention — not a forced shape. Weight left at the Phase 8 value:
# lowering it only spikes curves further (more flagged LP outputs), no QS benefit.
CURVE_PENALTY_WEIGHT = 0.10  # Phase 8 §5: 0.05 → 0.10; Phase 10b-B: reframed as directional nudge (hard floor removed from validator)

# ─────────────────────────────────────────────────────────────────────────────
# Archetype premium — role_taxonomy tier → objective multiplier mapping.
# Ranges [0.95, 1.50] per §3 of the design brief.
# Calibration of exact per-archetype ranges is §8 debt.
# ─────────────────────────────────────────────────────────────────────────────

ARCHETYPE_TIER_MULTIPLIERS: dict[str, float] = {
    # Phase 8 §5: 3.0× deviation scaling from 1.0 (D3.1-A candidate; §4 scan 3.0× row).
    # new = 1.0 + (old - 1.0) * 3.0; no quality_sum regression at any scan point.
    "S":     2.50,  # key payoff; e.g. Witherbloom sacrifice payoff in Witherbloom deck
    "A":     1.90,  # strong synergy card
    "B":     1.45,  # supports the engine
    "C":     1.15,  # tangential
    "noise": 0.85,  # off-archetype filler penalty
}
ARCHETYPE_NEUTRAL_MULTIPLIER = 1.0  # used for goodstuff / unknown archetype


# ─────────────────────────────────────────────────────────────────────────────
# Archetype premium function
# ─────────────────────────────────────────────────────────────────────────────

def archetype_premium(card: ScoredCard, archetype: str, engines: dict = None) -> float:
    """
    Per-card archetype multiplier in [0.95, 1.50] based on role_taxonomy tier.
    Returns ARCHETYPE_NEUTRAL_MULTIPLIER (1.0) for goodstuff, unknown archetypes,
    or lands (which don't participate in archetype premium scoring).

    `engines` defaults to the authored SOS engines (behavior-preserving). Pass a
    profiler-backed {archetype: ProfilerEngine} dict to derive the tier from a
    profile instead of the regex engine — `classify_card` dispatches on engine type.
    """
    if engines is None:
        engines = SOS_ENGINES
    # Goodstuff: no engine, no differentiation
    engine = engines.get(archetype)
    if engine is None:
        return ARCHETYPE_NEUTRAL_MULTIPLIER

    # Lands don't get archetype premium
    if "Land" in (card.type_line or ""):
        return ARCHETYPE_NEUTRAL_MULTIPLIER

    try:
        result = classify_card(
            name=card.name,
            oracle_text=card.oracle_text or "",
            type_line=card.type_line or "",
            engine=engine,
        )
        tier = result.tier
    except Exception:
        # Defensive fallback: scoring errors don't break the LP
        return ARCHETYPE_NEUTRAL_MULTIPLIER

    return ARCHETYPE_TIER_MULTIPLIERS.get(tier, ARCHETYPE_NEUTRAL_MULTIPLIER)


# ─────────────────────────────────────────────────────────────────────────────
# Lean modifier function
# ─────────────────────────────────────────────────────────────────────────────

def lean_modifier(card: ScoredCard, lean: str) -> float:
    """
    Per-card multiplier in [0.85, 1.20] expressing how well the card fits
    the chosen lean (aggro / midrange / defensive).
    midrange returns 1.0 for all cards (neutral baseline).
    v1: single global lean axis; archetype-specific axes are §8 calibration debt.
    """
    if lean not in ("aggro", "defensive"):
        return 1.0  # midrange or unknown: neutral

    text = (card.oracle_text or "").lower()
    type_line = (card.type_line or "").lower()
    is_creature = "creature" in type_line
    cmc = card.cmc_raw

    if lean == "aggro":
        # Small creatures are the engine of aggro builds
        if cmc <= 2 and is_creature:
            return 1.15
        # Cheap interaction is premium in aggro
        if cmc <= 2 and card.is_removal:
            return 1.10
        # High-end spells are too slow
        if cmc >= 5:
            return 0.90
        # 3-drops are acceptable
        if cmc == 3 and is_creature:
            return 1.05
        return 1.0

    # lean == "defensive"
    # Card draw is premium in defensive builds
    if re.search(r"draw \d+ card", text):
        return 1.15
    # Counterspells
    if "counter target" in text:
        return 1.10
    # Mid-range blockers preferred over small attackers
    if is_creature and cmc in (3, 4):
        return 1.05
    # Fewer small attackers in defensive builds
    if is_creature and cmc <= 2:
        return 0.90
    return 1.0


# ─────────────────────────────────────────────────────────────────────────────
# Splash tax function
# ─────────────────────────────────────────────────────────────────────────────

def splash_tax(card: ScoredCard, splash_card_names: set) -> float:
    """
    Multiplier < 1.0 for cards in splash_card_names; 1.0 for all other cards.
    Encodes the implicit cost of fixing burden + mana inconsistency (§3 of brief).
    v1 uses a fixed SPLASH_TAX_DEFAULT (0.85); calibration deferred to §8.
    """
    if card.name in splash_card_names:
        return SPLASH_TAX_DEFAULT
    return 1.0


# ─────────────────────────────────────────────────────────────────────────────
# Role detection — identify which functional roles a card fills.
# Five roles tracked: removal, card_draw, evasion, fixer, finisher.
# A card can fill multiple roles simultaneously.
# ─────────────────────────────────────────────────────────────────────────────

_CARD_DRAW_RE = re.compile(
    r"draw \d+ card|scry \d+|surveil \d+|look at the top \d+|investigate",
    re.IGNORECASE,
)
_EVASION_RE = re.compile(
    r"\bflying\b|\btrample\b|\bmenace\b|can't be blocked|"
    r"\bshadow\b|\bintimidation\b|\bfear\b|\bninjutsu\b",
    re.IGNORECASE,
)
_FINISHER_QUALITY_FLOOR = 6.0  # minimum Stage 1 score to qualify as a finisher
_FINISHER_CMC_FLOOR = 5        # minimum CMC for creature finisher qualification


def _detect_roles(card: ScoredCard) -> set:
    """
    Return the set of functional roles this card fills.
    Roles: "removal", "card_draw", "evasion", "fixer", "finisher".
    """
    roles: set = set()
    text = card.oracle_text or ""
    type_line = card.type_line or ""
    is_creature = "Creature" in type_line
    is_land = "Land" in type_line

    # Removal: hard removal (is_removal) and pseudo-removal (fight/bite, -3/-N debuffs).
    # Phase 7 classified is_pseudo_removal at Stage 1; Phase 8 plumbs it through
    # ScoredCard so the LP objective can incentivize both equally via the role bonus.
    if card.is_removal or card.is_pseudo_removal:
        roles.add("removal")

    # Card draw / selection (cantrips, surveil, investigate count)
    if _CARD_DRAW_RE.search(text):
        roles.add("card_draw")

    # Evasion: only creatures push through damage
    if is_creature and _EVASION_RE.search(text):
        roles.add("evasion")

    # Fixer: non-basic dual lands producing 2+ colors
    if is_land and not is_creature and len(card.color_identity) >= 2:
        roles.add("fixer")

    # Finisher: high-CMC creature threat or planeswalker at quality floor
    is_planeswalker = "Planeswalker" in type_line
    if (is_creature
            and card.cmc_raw >= _FINISHER_CMC_FLOOR
            and card.base_quality >= _FINISHER_QUALITY_FLOOR):
        roles.add("finisher")
    if is_planeswalker and card.base_quality >= _FINISHER_QUALITY_FLOOR:
        roles.add("finisher")

    return roles


def _curve_bucket(card: ScoredCard) -> int:
    """Map card CMC to a curve bucket 1–7 (bucket 7 captures CMC ≥ 7)."""
    return min(max(card.cmc_raw, 1), 7)


# ─────────────────────────────────────────────────────────────────────────────
# Main LP builder
# ─────────────────────────────────────────────────────────────────────────────

def build_deck(pool: list, config: dict, must_include: Optional[list] = None,
               engine_set=None) -> dict:
    """
    Build the optimal 23-spell deck for the given config using ILP (PuLP/CBC).

    Arguments:
        pool:         list[ScoredCard] — full scored pool from load_pool()
        config:       dict — must contain 'colors', 'archetype', 'lean';
                             optional 'splash_color'
        must_include: list[str] | None — card names that MUST appear in the deck.
                      Each name gets a hard equality constraint (sum of decision
                      variables for that name >= 1). Cards absent from eligible
                      candidates are skipped — Gate 1 in stage3_validate.py will
                      catch the miss post-solve rather than crashing the LP.

        engine_set:   optional EngineSet (profiler_engine.EngineSet). Defaults to the
                      authored SOS engines (SOS_ENGINE_SET) — behavior-preserving.
                      Pass a profiler-built EngineSet to source the archetype premium
                      from a profile (Fork A profiler→engine adapter).

    Returns a dict matching the Stage 3 output schema (§5 of design brief).
    LP failure falls back to a greedy top-23-by-quality pick with a status note.
    """
    if engine_set is None:
        engine_set = SOS_ENGINE_SET
    t_start = time.time()

    # ── 0. Parse config ──────────────────────────────────────────────────────
    main_colors = frozenset(config.get("colors", []))
    archetype = config.get("archetype", "goodstuff")
    lean = config.get("lean", DEFAULT_LEAN)
    if lean not in CURVE_TARGETS:
        lean = DEFAULT_LEAN
    splash_color_raw = config.get("splash_color")
    splash_colors = frozenset([splash_color_raw]) if splash_color_raw else frozenset()

    # ── 1. Identify splash candidates ────────────────────────────────────────
    splash_meta = None
    splash_card_names: set = set()
    splash_candidates_considered = []

    if splash_color_raw:
        splash_meta = splash_candidate_for(main_colors, splash_color_raw, pool)
        if splash_meta:
            sc = splash_meta["splash_card"]
            splash_card_names.add(sc.name)
            splash_candidates_considered.append({
                "card":               sc.name,
                "stage1_quality":     round(sc.base_quality, 2),
                "splash_tax_applied": SPLASH_TAX_DEFAULT,
                "included":           None,  # resolved after solve
                "rationale":          (
                    f"Best {splash_color_raw} bomb"
                    f" via {splash_meta['enabling_dual'].name}"
                ),
            })

    # ── 2. Build candidate list (non-land, color-eligible cards) ─────────────
    candidates = []
    for card in pool:
        if "Land" in (card.type_line or ""):
            continue  # lands are not in the 23-spell build
        if card.is_in_colors(main_colors, splash_colors):
            candidates.append(card)

    if len(candidates) < DECK_SIZE:
        return _infeasible_result(
            config, splash_candidates_considered, t_start,
            reason=f"Pool too shallow: {len(candidates)} eligible cards < {DECK_SIZE}",
        )

    # ── 3. Pre-compute per-card effective values ─────────────────────────────
    card_roles = [_detect_roles(c) for c in candidates]
    arch_prems = [archetype_premium(c, archetype, engines=engine_set.engines) for c in candidates]
    lean_mods  = [lean_modifier(c, lean) for c in candidates]
    splash_taxes = [splash_tax(c, splash_card_names) for c in candidates]

    eff_values = [
        candidates[i].base_quality * arch_prems[i] * lean_mods[i] * splash_taxes[i]
        for i in range(len(candidates))
    ]

    # ── 4. Construct ILP ─────────────────────────────────────────────────────
    prob = pulp.LpProblem("Stage3_DeckBuild", pulp.LpMaximize)
    n = len(candidates)

    # Binary selection variable x[i] = 1 if card i is included
    x = [pulp.LpVariable(f"x_{i}", cat="Binary") for i in range(n)]

    # Hard constraint: exactly 23 cards (§3)
    prob += pulp.lpSum(x) == DECK_SIZE, "deck_size"

    # Hard constraint: splash count limit (§3)
    if splash_card_names:
        splash_idxs = [i for i, c in enumerate(candidates) if c.name in splash_card_names]
        if splash_idxs:
            prob += pulp.lpSum(x[i] for i in splash_idxs) <= S_MAX, "splash_cap"

    # ── 4b. Hard must_include constraints (Phase 7 Work Item A) ──────────────
    # For each card name in must_include, force the LP to select at least one
    # copy. Uses the per-name sum of decision variables >= 1. Cards missing from
    # eligible candidates (wrong color identity, not in pool) are skipped — the
    # LP won't be made infeasible by an impossible constraint, and Gate 1 in
    # stage3_validate.py will report the miss after solve.
    #
    # DFC name matching: load_pool() stores DFC cards by front-face name only
    # (e.g. "Elite Interceptor"), but must_include uses the full name
    # ("Elite Interceptor // Rejoinder"). Match on front-face equality so the
    # constraint fires correctly for double-faced cards.
    def _dfc_front(name: str) -> str:
        return name.split(" // ")[0].strip()

    _must_include_names = set(must_include) if must_include else set()
    for _k, _mi_name in enumerate(sorted(_must_include_names)):
        _mi_front = _dfc_front(_mi_name)
        _mi_idxs = [
            i for i, c in enumerate(candidates)
            if c.name == _mi_name or _dfc_front(c.name) == _mi_front
        ]
        if _mi_idxs:
            prob += (
                pulp.lpSum(x[i] for i in _mi_idxs) >= 1,
                f"must_include_{_k}",
            )

    # ── 5. Role coverage bonus terms (diminishing returns, §3 objective) ─────
    role_card_idxs: dict = {r: [] for r in ROLE_BONUS_SCHEDULE}
    for i, roles in enumerate(card_roles):
        for role in roles:
            if role in role_card_idxs:
                role_card_idxs[role].append(i)

    role_bonus_expr = pulp.lpSum([])

    for role, schedule in ROLE_BONUS_SCHEDULE.items():
        idxs = role_card_idxs[role]
        role_count = pulp.lpSum(x[i] for i in idxs) if idxs else pulp.lpSum([])
        prev_y = None
        for k_idx, (threshold, bonus) in enumerate(schedule):
            y = pulp.LpVariable(f"y_{role}_{k_idx}", cat="Binary")
            # y can only be 1 if at least `threshold` role cards are selected
            prob += threshold * y <= role_count, f"role_{role}_thresh{threshold}"
            # Monotonicity: higher threshold implies lower threshold met first
            if prev_y is not None:
                prob += y <= prev_y, f"role_{role}_mono{k_idx}"
            prev_y = y
            role_bonus_expr = role_bonus_expr + bonus * y

    # ── 6. Curve penalty terms (linearized absolute value, §3 objective) ─────
    curve_target = CURVE_TARGETS[lean]
    curve_penalty_expr = pulp.lpSum([])

    for bucket, target_count in curve_target.items():
        bucket_idxs = [i for i, c in enumerate(candidates) if _curve_bucket(c) == bucket]
        actual_count = (
            pulp.lpSum(x[i] for i in bucket_idxs) if bucket_idxs else pulp.lpSum([])
        )
        d_plus  = pulp.LpVariable(f"d_plus_{bucket}",  lowBound=0)
        d_minus = pulp.LpVariable(f"d_minus_{bucket}", lowBound=0)
        # actual - target = d_plus - d_minus (linearized |deviation|)
        prob += actual_count - target_count == d_plus - d_minus, f"curve_dev_{bucket}"
        curve_penalty_expr = curve_penalty_expr + CURVE_PENALTY_WEIGHT * (d_plus + d_minus)

    # ── 7. Set full objective ─────────────────────────────────────────────────
    base_expr = pulp.lpSum(eff_values[i] * x[i] for i in range(n))
    prob += base_expr + role_bonus_expr - curve_penalty_expr

    # ── 8. Solve ──────────────────────────────────────────────────────────────
    solver = pulp.PULP_CBC_CMD(msg=0, timeLimit=SOLVE_TIMEOUT_SECS)
    prob.solve(solver)

    raw_status = pulp.LpStatus.get(prob.status, "Not Solved")
    lp_status = raw_status.capitalize() if raw_status else "Not Solved"

    # ── 9. Extract deck ───────────────────────────────────────────────────────
    selected = [
        candidates[i]
        for i in range(n)
        if (pulp.value(x[i]) or 0.0) > 0.5
    ]

    # Fallback: greedy top-23 when LP didn't return a usable deck
    if len(selected) != DECK_SIZE:
        selected = sorted(candidates, key=lambda c: c.base_quality, reverse=True)[:DECK_SIZE]
        lp_status = f"{lp_status} (fallback greedy)"

    deck_names = [c.name for c in selected]
    splash_flags = [c.name for c in selected if c.name in splash_card_names]

    # Resolve splash inclusion for rationale
    for entry in splash_candidates_considered:
        entry["included"] = entry["card"] in deck_names

    # ── 10. Build rationale dict ──────────────────────────────────────────────
    selected_set = {id(c) for c in selected}
    selected_with_reasoning = [
        {
            "card":              candidates[i].name,
            "stage1_quality":    round(candidates[i].base_quality, 2),
            "archetype_premium": round(arch_prems[i], 2),
            "lean_modifier":     round(lean_mods[i], 2),
            "splash_tax":        round(splash_taxes[i], 2),
            "role_tags":         sorted(card_roles[i]),
            "selection_reason":  _classify_selection_reason(
                card_roles[i], arch_prems[i]
            ),
        }
        for i in range(n)
        if id(candidates[i]) in selected_set
    ]

    role_coverage  = _compute_role_coverage(selected)
    curve_dist     = _compute_curve_distribution(selected)
    arch_density   = _compute_arch_density(selected, archetype, engines=engine_set.engines)
    curve_pen_val  = _compute_curve_penalty_value(curve_dist, lean)
    close_cuts     = _build_close_cuts(candidates, selected, eff_values, card_roles)
    obj_val        = pulp.value(prob.objective)

    # Phase 10b-B (D10a-11): post-build extreme-flag surface. The structural priors
    # (removal/curve/density) are directional nudges in the objective above; these
    # five flags are the objective backstop, computed AFTER the solve and attached to
    # the rationale for the human (Mode B signal / build-sheet annotation / edit-pass).
    # They do NOT re-run the LP and never auto-correct the deck. Single source of truth
    # is profiler/structural_flags.py — ScoredCard exposes cmc_raw/type_line/is_removal/
    # is_pseudo_removal, which that module's accessors read directly.
    extreme_flags = structural_extreme_flags(selected)

    return {
        "deck":         deck_names,
        "splash_flags": splash_flags,
        "lp_status":    lp_status,
        "solve_time_s": round(time.time() - t_start, 3),
        "rationale": {
            "config": {
                "colors":    sorted(main_colors),
                "archetype": archetype,
                "lean":      lean,
                "splash":    splash_color_raw,
            },
            "objective_value":           round(obj_val, 4) if obj_val is not None else None,
            "stage2_input_score":        None,
            "role_coverage":             role_coverage,
            "curve_distribution":        curve_dist,
            "curve_penalty":             round(curve_pen_val, 4),
            "archetype_synergy_density": round(arch_density, 4),
            "extreme_flags":             extreme_flags,
            "selected_with_reasoning":   selected_with_reasoning,
            "close_cuts":                close_cuts,
            "splash_candidates_considered": splash_candidates_considered,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# Rationale helpers
# ─────────────────────────────────────────────────────────────────────────────

def _compute_role_coverage(deck: list) -> dict:
    counts = {r: 0 for r in ROLE_BONUS_SCHEDULE}
    for card in deck:
        for role in _detect_roles(card):
            if role in counts:
                counts[role] += 1
    return counts


def _compute_curve_distribution(deck: list) -> dict:
    dist = {b: 0 for b in range(1, 8)}
    for card in deck:
        dist[_curve_bucket(card)] += 1
    return dist


def _compute_arch_density(deck: list, archetype: str, engines: dict = None) -> float:
    if not deck:
        return 0.0
    if engines is None:
        engines = SOS_ENGINES
    engine = engines.get(archetype)
    if engine is None:
        return 0.0
    on_arch = 0
    for card in deck:
        if "Land" in (card.type_line or ""):
            continue
        try:
            result = classify_card(
                card.name, card.oracle_text or "", card.type_line or "", engine
            )
            if result.tier != "noise":
                on_arch += 1
        except Exception:
            pass
    return on_arch / len(deck)


def _compute_curve_penalty_value(dist: dict, lean: str) -> float:
    target = CURVE_TARGETS.get(lean, CURVE_TARGETS[DEFAULT_LEAN])
    return sum(
        CURVE_PENALTY_WEIGHT * abs(dist.get(b, 0) - target.get(b, 0))
        for b in range(1, 8)
    )


def _classify_selection_reason(roles: set, arch_prem: float) -> str:
    if arch_prem >= 1.40:
        return "bomb"
    if arch_prem >= 1.10:
        return "core_synergy"
    if roles:
        return "role_filler"
    return "quality_pick"


def _build_close_cuts(
    candidates: list,
    selected: list,
    eff_values: list,
    roles: list,
    n: int = 5,
) -> list:
    selected_set = {id(c) for c in selected}
    cuts = [
        {
            "card":                 candidates[i].name,
            "score_with_modifiers": round(eff_values[i], 4),
            "reason_cut":           _infer_cut_reason(candidates[i], roles[i]),
        }
        for i in range(len(candidates))
        if id(candidates[i]) not in selected_set
    ]
    cuts.sort(key=lambda e: e["score_with_modifiers"], reverse=True)
    return cuts[:n]


def _infer_cut_reason(card: ScoredCard, roles: set) -> str:
    cmc = card.cmc_raw
    if cmc >= 5:
        return f"curve overflow at CMC {cmc}"
    if not roles:
        return "low role utility"
    return "displaced by higher-value alternative"


def _infeasible_result(config: dict, splash_considered: list, t_start: float,
                       reason: str = "") -> dict:
    """Structured failure result when pool is too shallow or LP fails hard."""
    return {
        "deck":         [],
        "splash_flags": [],
        "lp_status":    "Infeasible",
        "solve_time_s": round(time.time() - t_start, 3),
        "rationale": {
            "config":                        config,
            "objective_value":               None,
            "stage2_input_score":            None,
            "role_coverage":                 {},
            "curve_distribution":            {},
            "curve_penalty":                 0.0,
            "archetype_synergy_density":     0.0,
            "extreme_flags":                 None,  # not evaluated — no deck was built
            "selected_with_reasoning":       [],
            "close_cuts":                    [],
            "splash_candidates_considered":  splash_considered,
            "infeasible_reason":             reason,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# Hamming distance between two card lists (treated as multisets).
#
# //2 is correct for equal-length lists (symmetric difference always even:
# cards A has extra equals cards B has extra, so diff/2 = min swaps).
# For UNEQUAL-LENGTH lists (Pool_2: correct_deck=22 vs LP output=23),
# diff_total can be odd and //2 truncates — making the result 0.5 too small.
# stage3_validate.py reports the raw symmetric difference alongside the //2
# result for all pools where len(deck_a) != len(deck_b).
# DO NOT MODIFY — defined regression metric; changing it invalidates
# cross-phase Hamming comparisons. Asymmetric-length fix is a separate triage.
# ─────────────────────────────────────────────────────────────────────────────

def hamming_distance(deck_a: list, deck_b: list) -> int:
    """
    Minimum card-swap distance between two decks (multisets).
    Correct for equal-length inputs; //2 truncates for unequal lengths.
    See implementation note above.
    """
    counter_a = Counter(deck_a)
    counter_b = Counter(deck_b)
    all_names = set(counter_a) | set(counter_b)
    diff_total = sum(abs(counter_a.get(n, 0) - counter_b.get(n, 0)) for n in all_names)
    return diff_total // 2


# ─────────────────────────────────────────────────────────────────────────────
# CLI entry point — quick per-pool debug
# ─────────────────────────────────────────────────────────────────────────────

def _cli_main():
    """
    Quick debug runner:
        python stage3_lp.py <stage2_anchor_pools.json> <pool_id> [archetype] [lean]
    """
    if len(sys.argv) < 3:
        print("Usage: python stage3_lp.py <stage2_pools.json> <pool_id> [archetype] [lean]")
        sys.exit(1)

    anchor_path = Path(sys.argv[1])
    pool_id_arg = sys.argv[2]
    arch_arg  = sys.argv[3] if len(sys.argv) > 3 else "SOS Silverquill Repartee"
    lean_arg  = sys.argv[4] if len(sys.argv) > 4 else "midrange"

    with open(anchor_path, encoding="utf-8") as f:
        data = json.load(f)

    pool_data = next((p for p in data["pools"] if p["pool_id"] == pool_id_arg), None)
    if pool_data is None:
        print(f"ERROR: {pool_id_arg} not found in {anchor_path}")
        sys.exit(1)

    scored_pool = load_pool(pool_data["cards"])
    config = {
        "colors":    pool_data.get("expected_main_colors", []),
        "archetype": arch_arg,
        "lean":      lean_arg,
    }

    result = build_deck(scored_pool, config)
    print(f"\nLP Status:   {result['lp_status']}")
    print(f"Solve time:  {result['solve_time_s']}s")
    print(f"Deck ({len(result['deck'])} cards):")
    for card in sorted(result["deck"]):
        print(f"  {card}")
    rat = result["rationale"]
    print(f"\nRole coverage:    {rat['role_coverage']}")
    print(f"Curve dist:       {rat['curve_distribution']}")
    print(f"Arch density:     {rat['archetype_synergy_density']:.2%}")
    print(f"Curve penalty:    {rat['curve_penalty']:.4f}")
    print(f"Objective value:  {rat['objective_value']}")


if __name__ == "__main__":
    _cli_main()
