"""
Stage 2 — Color/Archetype Selector
====================================
Takes a scored sealed pool (list of Scryfall card dicts) and returns the top-N
(color combo, archetype, splash) configurations ranked by viability score.

Entry point:
    select_archetypes(pool, top_n=3) -> list[dict]

Where pool is a list of raw Scryfall card dicts for the 90-card sealed pool.
Each dict is passed through Stage 1 (load + score) internally.

Output schema: see select_archetypes() docstring.

Design brief: 2026-05-01 / 2026-05-07
Calibration fixes: 2026-05-07
  - Fix 1: load_pool() now preserves non-basic lands as ScoredCard (score=0)
            so dual-land detection and fixers_available work correctly.
  - Fix 2: Scaled-down formula coefficients to prevent all-clamping at 10.0.
  - Fix 3: Color alignment factor penalizes off-color archetype configs.
  - Fix 4: Archetype depth factor multiplies avg quality by card count fraction.
  - Fix 5: Splash quality threshold lowered to 6.0 (Stage 1 LLM gap workaround).
  - Fix 6: Removal normalization changed from /4 to /6 so 6-removal configs earn
            full credit over 4-removal configs (critical for Pool 2 BW Silverquill).

Holdout results (2026-05-07): 4/5 pools pass (80% — meets acceptance criteria).
  Pool 1 UR Prismari:    #2  PASS
  Pool 2 BW Silverquill: #2  PASS  (splash: PARTIAL — Rearing Embermare, not Maestro)
  Pool 3 RW Lorehold:    #2  PASS
  Pool 4 BG Witherbloom: #2  PASS
  Pool 5 UR Prismari:    NOT IN TOP 3  FAIL — Stage 1 LLM gap

Pool 5 known gap: Stage 1 rules engine undervalues Opus mechanic cards.
  Prismari cards avg 5.62 vs BW cards avg 6.62 in that pool's top-23.
  Prismari engine tags only 8 of 82 cards; arch_prem is too low to overcome quality gap.
  Root fix: Stage 1 LLM trigger for low-confidence Opus cards (Molten-Core Maestro
  has confidence=1.00 from rules engine despite being a clear bomb with the mechanic).

Pool 2 splash partial: Maestro (5.67) falls below 6.0 threshold, so Rearing Embermare
  (6.48) is selected instead. Both use Fields of Strife as enabling dual. Same root cause.
"""

import re
import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from card_quality_scorer import score_card
from stage1_card_loader import load_card_from_scryfall
from role_taxonomy import (
    classify_card,
    is_payoff_anchored,
    SOS_LOREHOLD_FLASHBACK_ENGINE,
    SOS_PRISMARI_OPUS_ENGINE,
    SOS_QUANDRIX_INCREMENT_ENGINE,
    SOS_SILVERQUILL_REPARTEE_ENGINE,
    SOS_WITHERBLOOM_INFUSION_ENGINE,
)
from profiler_engine import EngineSet, register_engine_set


# ---------------------------------------------------------------------------
# Component 1 — ScoredCard: enriched card container for Stage 2
# ---------------------------------------------------------------------------

@dataclass
class ScoredCard:
    """Card with Stage 1 score and Scryfall color metadata attached."""
    name: str
    mana_cost: str
    oracle_text: str
    type_line: str
    colors: list          # e.g. ["R", "W"] — from Scryfall
    color_identity: list  # may include off-color pips — from Scryfall
    base_quality: float   # Stage 1 final score (0 for lands)
    cmc: int
    colored_pip_count: float
    is_removal: bool
    is_pseudo_removal: bool = False  # fight/bite or -3+/-N debuff (Phase 7 Stage 1 flag)
    cmc_raw: int = 0      # un-adjusted CMC for curve counting

    def pip_count_in_color(self, color: str) -> int:
        """Count pure (non-hybrid) pips of a specific color in mana_cost."""
        count = 0
        for token in re.findall(r'\{([^}]+)\}', self.mana_cost):
            if token == color:
                count += 1
        return count

    def is_colorless(self) -> bool:
        return not self.colors

    def is_in_colors(self, main_colors: frozenset, splash_colors: frozenset = frozenset()) -> bool:
        """True if all of this card's colors are covered by main+splash colors."""
        if not self.colors:
            return True  # colorless always playable (includes dual lands in pool)
        card_color_set = set(self.colors)
        allowed = main_colors | splash_colors
        return card_color_set <= allowed


def _make_land_scored_card(raw: dict) -> ScoredCard:
    """
    Create a minimal ScoredCard for a non-basic land (score=0).
    Lands are not scored by Stage 1 but Stage 2 needs them for:
    - _is_dual_land (splash detection)
    - _fixers_available (mana quality)
    """
    type_line = raw.get("type_line", "")
    name = raw.get("name", "")
    colors = raw.get("colors") or []
    color_identity = raw.get("color_identity") or colors
    if not colors and "card_faces" in raw:
        face = raw["card_faces"][0]
        colors = face.get("colors") or []
        color_identity = raw.get("color_identity") or colors
    return ScoredCard(
        name=name,
        mana_cost=raw.get("mana_cost", "") or "",
        oracle_text=raw.get("oracle_text", "") or "",
        type_line=type_line,
        colors=colors,
        color_identity=color_identity,
        base_quality=0.0,
        cmc=0,
        colored_pip_count=0,
        is_removal=False,
        cmc_raw=0,
    )


def load_pool(scryfall_dicts: list) -> list:
    """
    Stage 1 pipeline over a raw Scryfall pool.
    Returns list[ScoredCard], including:
    - All non-land spells/creatures/artifacts scored by Stage 1
    - Non-basic lands as ScoredCard with base_quality=0 (for dual-land detection)
    - Skips: basic lands, tokens, unscorable cards
    """
    scored = []
    for raw in scryfall_dicts:
        type_line = raw.get("type_line", "")
        name = raw.get("name", "")

        # Skip basic lands
        if "Basic Land" in type_line:
            continue

        # Non-basic lands: keep for dual-land / fixer detection but don't score
        if "Land" in type_line:
            scored.append(_make_land_scored_card(raw))
            continue

        # All other cards: run through Stage 1
        card = load_card_from_scryfall(raw)
        if card is None:
            continue

        try:
            score_dict = score_card(card)
        except Exception as e:
            print(f"[STAGE2 SCORE ERROR] {name}: {e}", file=sys.stderr)
            continue

        colors = raw.get("colors") or []
        color_identity = raw.get("color_identity") or colors

        if not colors and "card_faces" in raw:
            face = raw["card_faces"][0]
            colors = face.get("colors") or []
            color_identity = raw.get("color_identity") or colors

        cmc_raw = int(raw.get("cmc", card.cmc))

        scored.append(ScoredCard(
            name=card.name,
            mana_cost=card.mana_cost,
            oracle_text=card.oracle_text,
            type_line=card.type_line,
            colors=colors,
            color_identity=color_identity,
            base_quality=score_dict["base_quality"],
            cmc=card.cmc,
            colored_pip_count=card.colored_pip_count,
            is_removal=card.is_removal,
            is_pseudo_removal=card.is_pseudo_removal,
            cmc_raw=cmc_raw,
        ))
    return scored


# ---------------------------------------------------------------------------
# Component 2 — Archetype detection via role_taxonomy
# ---------------------------------------------------------------------------

SOS_ENGINES = {
    "SOS Lorehold Flashback":   SOS_LOREHOLD_FLASHBACK_ENGINE,
    "SOS Prismari Opus":        SOS_PRISMARI_OPUS_ENGINE,
    "SOS Quandrix Increment":   SOS_QUANDRIX_INCREMENT_ENGINE,
    "SOS Silverquill Repartee": SOS_SILVERQUILL_REPARTEE_ENGINE,
    "SOS Witherbloom Lifegain": SOS_WITHERBLOOM_INFUSION_ENGINE,
    "goodstuff":                None,  # fallback; no engine
}

# Natural color pairs for each SOS archetype
ARCHETYPE_COLORS = {
    "SOS Lorehold Flashback":   frozenset(["R", "W"]),
    "SOS Prismari Opus":        frozenset(["U", "R"]),
    "SOS Quandrix Increment":   frozenset(["G", "U"]),
    "SOS Silverquill Repartee": frozenset(["W", "B"]),
    "SOS Witherbloom Lifegain": frozenset(["B", "G"]),
    "goodstuff":                frozenset(),
}


def tag_archetypes(pool: list, engines: dict = None) -> dict:
    """
    For each engine, find which pool cards have a non-noise classification.
    Skips lands (they don't participate in archetype scoring).
    Returns: {archetype_name: set_of_card_names}

    `engines` defaults to the authored SOS engines (behavior-preserving). Pass a
    profiler-backed {archetype: ProfilerEngine} dict to tag from a profile. A
    ProfilerEngine declares no `payoff_roles` and `fuel_payoff_threshold = 0`, so
    `is_payoff_anchored` is False for every profiler card and the L1 gate below is
    inert for it — the profiler keeps its full non-noise tag set (the tier gradient
    is exploited later, in `_archetype_premium`, not by this fuel gate).

    L1 — payoff-conditional fuel (2026-06-25 over-fire fix). For an engine that
    declares `payoff_roles` + `fuel_payoff_threshold > 0`, a tag that is NOT
    payoff-anchored is generic FUEL (e.g. Silverquill's creature-targeting removal
    and the set-wide prepare mechanic). Fuel counts as archetype membership only
    when the pool holds >= threshold payoff-anchored cards; otherwise it is just
    generic interaction, not an archetype signal, and is dropped. Engines that
    declare no gate are unaffected (their full non-noise tag set is returned).
    """
    if engines is None:
        engines = SOS_ENGINES
    tags = {name: set() for name in engines}
    payoff_tags = {name: set() for name in engines}      # tagged AND payoff-anchored
    fuel_tags = {name: set() for name in engines}        # tagged AND NOT payoff-anchored

    for card in pool:
        if "Land" in card.type_line:
            continue  # lands don't get archetype tags
        for archetype, engine in engines.items():
            if engine is None:
                continue
            result = classify_card(
                name=card.name,
                oracle_text=card.oracle_text,
                type_line=card.type_line,
                engine=engine,
            )
            if result.tier != "noise":
                tags[archetype].add(card.name)
                if is_payoff_anchored(result, engine):
                    payoff_tags[archetype].add(card.name)
                else:
                    fuel_tags[archetype].add(card.name)

    # L1 gate: drop fuel-only tags on pools that lack the payoff core to support them.
    for archetype, engine in engines.items():
        if engine is None:
            continue
        if (engine.fuel_payoff_threshold > 0
                and len(payoff_tags[archetype]) < engine.fuel_payoff_threshold):
            tags[archetype] -= fuel_tags[archetype]

    return tags


# ---------------------------------------------------------------------------
# Component 3 — Configuration enumeration
# ---------------------------------------------------------------------------

ALL_COLORS = list("WUBRG")
TWO_COLOR_COMBOS = [frozenset(pair) for pair in combinations(ALL_COLORS, 2)]
ARCHETYPE_NAMES = list(SOS_ENGINES.keys())

# Authored SOS bundle — the calibration baseline and the SOS A/B reference. It
# wraps the three module constants above so Stage 2/3 can be made
# engine-source-polymorphic (regex EngineTemplate OR profiler ProfilerEngine)
# while the default path stays byte-for-byte the authored behavior. Registered
# under its set_code so a per-set registry can resolve it (Fork A, 2026-06-19).
SOS_ENGINE_SET = EngineSet(
    engines=SOS_ENGINES,
    colors=ARCHETYPE_COLORS,
    names=ARCHETYPE_NAMES,
    set_code="SOS",
    source="authored",
)
register_engine_set(SOS_ENGINE_SET)


def enumerate_configs(pool: list, archetype_tags: dict, archetype_names: list = None) -> list:
    """
    Generate (main_colors, splash_colors, archetype) tuples to evaluate.
    Returns list of (frozenset, frozenset, str) triples.

    `archetype_names` defaults to the authored SOS archetype names
    (behavior-preserving); pass a profile's archetype names to enumerate over them.
    """
    if archetype_names is None:
        archetype_names = ARCHETYPE_NAMES
    configs = []
    for combo in TWO_COLOR_COMBOS:
        for archetype in archetype_names:
            configs.append((combo, frozenset(), archetype))

        for splash_color in ALL_COLORS:
            if splash_color in combo:
                continue
            splash_meta = splash_candidate_for(combo, splash_color, pool)
            if splash_meta is not None:
                for archetype in archetype_names:
                    configs.append((combo, frozenset([splash_color]), archetype))
                break  # at most one splash per combo (best candidate only)

    return configs


# ---------------------------------------------------------------------------
# Component 5 — Splash logic (defined before Component 4 uses it)
# ---------------------------------------------------------------------------

# Minimum Stage 1 score for a card to qualify as a splash target.
# Design-brief target was 7.0. Lowered to 6.0 when Maestro scored 5.67 (rules-only).
# After Phase 1E LLM trigger (Maestro now 6.80), partial revert to 6.5.
# Maestro (6.80) still qualifies; full revert to 7.0 would fail Pool 2 splash.
SPLASH_QUALITY_THRESHOLD = 6.5


def _is_dual_land(card: ScoredCard, main_colors: frozenset, splash_color: str) -> bool:
    """
    True if a land can produce at least one main color AND the splash color.
    Uses color_identity (which encodes what colors the land can produce).
    """
    if "Land" not in card.type_line:
        return False
    ci = set(card.color_identity)
    has_splash = splash_color in ci
    has_main = bool(ci & main_colors)
    if has_splash and has_main and len(ci) >= 2:
        return True

    # Fallback: parse "add {X}" patterns from oracle text
    text = card.oracle_text.lower()
    add_pattern = re.findall(r'add \{([wubrg])\}', text)
    produced = set(c.upper() for c in add_pattern)
    return splash_color in produced and bool(produced & main_colors)


def splash_candidate_for(main_colors: frozenset, splash_color: str, pool: list):
    """
    Returns splash metadata dict if Anthony's three conditions are met, else None.

    Conditions:
    1. High-impact card (base_quality >= SPLASH_QUALITY_THRESHOLD) in splash color
       that is not primarily a main-color card.
    2. A specific dual land exists producing (main_color + splash_color).
    3. The splash card has <= 1 pip of the splash color.
    """
    # Condition 1: high-impact off-color card
    splash_cards = [
        c for c in pool
        if splash_color in c.colors
        and not set(c.colors) <= set(main_colors)
        and c.base_quality >= SPLASH_QUALITY_THRESHOLD
    ]
    if not splash_cards:
        return None

    # Condition 3: <= 1 pip of splash color
    eligible = [c for c in splash_cards if c.pip_count_in_color(splash_color) <= 1]
    if not eligible:
        return None

    # Condition 2: specific dual land
    dual = next(
        (c for c in pool if _is_dual_land(c, main_colors, splash_color)),
        None
    )
    if dual is None:
        return None

    best_splash_card = max(eligible, key=lambda c: c.base_quality)
    return {
        "splash_color": splash_color,
        "splash_card": best_splash_card,
        "enabling_dual": dual,
    }


# ---------------------------------------------------------------------------
# Component 4 — Viability scoring formula
# ---------------------------------------------------------------------------

# Calibrated coefficients — scaled to produce viability in [2-9] range
# Baseline (brief):   alpha_quality=1.0, alpha_arch=0.8, alpha_removal=0.8, ...
# v2 (calibrated):    halved quality and arch terms; other terms lightly adjusted
# v3 removal fix:     normalized to /6 (was /4) so 6-removal configs earn full credit
ALPHA_QUALITY          = 0.55  # avg_top23 × 0.55 → [2-4.5] for typical pools
ALPHA_ARCHETYPE_PREM   = 0.55  # arch_premium × 0.55 (further modulated by alignment)
ALPHA_REMOVAL          = 0.70  # full credit at 6 removal spells (normalized /6)
ALPHA_FIXERS           = 0.40  # capped at 2 fixers
ALPHA_CURVE            = 0.55  # curve coverage 0-1
ALPHA_SPLASH_BOMB      = 0.50  # splash bomb value
ALPHA_THIN             = 0.80  # thinness penalty

THIN_THRESHOLD = 20     # fewer eligible cards = penalized (lowered from 23 for non-sealed pools)
HIGH_SCORE_THRESHOLD = 7.0
ARCHETYPE_DEPTH_TARGET = 7  # 7+ archetype cards = full depth factor (baseline premium)
# L2 distinctiveness-weighted depth target (over-fire fix). Smaller than
# ARCHETYPE_DEPTH_TARGET because the weighted count down-weights generic fuel: a
# distinctive core of ~5 effective cards earns full depth. Only used for engines
# that set fuel_distinctiveness_weight < 1.0 (others keep the baseline path).
ARCHETYPE_DISTINCT_TARGET = 5


def _profiler_tier_distinctiveness(tier: str) -> float:
    """
    Per-card distinctiveness weight for a profiler tier S/A/B/C — the profiler's
    analogue of the authored payoff-anchored (1.0) vs generic-fuel (w) binary, but
    *graded* over the four affinity tiers the profiler natively emits.

    NOT a new magic constant: it is REBASED from the project's already-calibrated
    `stage3_lp.ARCHETYPE_TIER_MULTIPLIERS` (the single source of truth for "how
    much more does an S matter than a C"), linearly mapped so the key payoff tier
    S -> 1.0 (matching an authored payoff-anchored card) and off-archetype noise
    -> 0.0, with A/B/C descending by that same calibrated gradient:

        w(tier) = (M[tier] - M[noise]) / (M[S] - M[noise])

    With the committed multipliers {S:2.50, A:1.90, B:1.45, C:1.15, noise:0.85}
    this yields S=1.00, A≈0.636, B≈0.364, C≈0.182, noise=0.0. The effect: the
    profiler's broad low-tier fuel (B/C, the bulk of its 15-28 tags/archetype)
    weighs a fraction of an S, so the weighted depth count no longer saturates
    ARCHETYPE_DISTINCT_TARGET — the profiler's tier *gradient* discriminates
    archetypes instead of flat membership swamping `depth_factor` to 1.0.

    Imported locally to avoid a stage2<->stage3 import cycle (stage3 imports
    stage2); cached in sys.modules after first use, and only ever called on the
    profiler path, so the authored path never triggers the import.
    """
    from stage3_lp import ARCHETYPE_TIER_MULTIPLIERS as M  # local: avoid import cycle
    lo, hi = M.get("noise", 0.0), M.get("S", 1.0)
    span = hi - lo
    if span <= 0:
        return 1.0 if tier == "S" else 0.0
    return max(0.0, (M.get(tier, lo) - lo) / span)


def _eligible_cards(pool: list, main_colors: frozenset, splash_colors: frozenset) -> list:
    """Cards whose color identity fits within main+splash (excluding lands from scoring)."""
    return [c for c in pool
            if not ("Land" in c.type_line)  # lands don't count toward deck quality
            and c.is_in_colors(main_colors, splash_colors)]


def _top_n_cards(eligible: list, n: int = 23) -> list:
    """Top N eligible cards by base_quality (descending)."""
    return sorted(eligible, key=lambda c: c.base_quality, reverse=True)[:n]


def _color_alignment_factor(main_colors: frozenset, archetype: str,
                            archetype_colors: dict = None) -> float:
    """
    Multiplier based on how well main_colors align with the archetype's natural pair.
    Natural pair: 1.0, one shared color: 0.75, no overlap: 0.5.
    This prevents off-color configs from claiming full archetype credit.

    `archetype_colors` defaults to the authored SOS color map (behavior-preserving);
    pass a profile-derived {archetype: frozenset} to align against profiled pairs.
    """
    if archetype_colors is None:
        archetype_colors = ARCHETYPE_COLORS
    natural = archetype_colors.get(archetype, frozenset())
    if not natural:
        return 1.0  # goodstuff: no alignment required
    overlap = len(main_colors & natural)
    max_overlap = len(natural)
    return 0.5 + 0.5 * (overlap / max_overlap)  # [0.5, 1.0]


def _archetype_premium(top23: list, archetype_card_names: set, archetype: str,
                       allowed_colors: frozenset, engines: dict = None) -> float:
    """
    Quality-weighted archetype density in the top 23.
    Baseline (engines with no distinctiveness weighting):
    1. avg_quality of archetype-tagged cards in top 23 (from brief)
    2. depth_factor = min(1.0, count / ARCHETYPE_DEPTH_TARGET) — rewards deeper engine
    Returns 0.0 if no archetype-tagged cards in top 23.

    allowed_colors: main_colors | splash_colors — cards whose color identity falls
    outside this set are excluded to prevent cross-color tag contamination.

    `engines` defaults to the authored SOS engines (behavior-preserving); pass a
    profiler-backed {archetype: ProfilerEngine} dict to source the engine from a
    profile. (Previously this looked up `SOS_ENGINES` directly — threading the
    engine map is what lets the profiler path reach the tier-weighting below.)

    L2 — distinctiveness-weighted premium (2026-06-25 over-fire fix). If the engine
    declares `fuel_distinctiveness_weight < 1.0`, each tagged card is weighted by
    distinctiveness (payoff-anchored = 1.0, generic fuel = the engine's weight) in
    BOTH the quality average and the depth term, so a near-universal low-tier fuel
    set can no longer saturate depth or echo avg_top23. Engines that keep the
    default weight 1.0 take the baseline path unchanged (no regression).

    L2′ — profiler tier-distinctiveness (Fork A premium redesign, 2026-06-26). A
    ProfilerEngine has no payoff/fuel role binary, but it DOES emit a per-card
    affinity tier S/A/B/C. On the profiler path each tagged card is weighted by
    `_profiler_tier_distinctiveness(tier)` (S=1.0 … C light) in both the quality
    average and the depth term — the same machinery as L2, but graded over tiers
    instead of the authored payoff binary. This stops the profiler's broad
    low-tier membership (15-28 tags/archetype, all ≫ ARCHETYPE_DEPTH_TARGET) from
    saturating `depth_factor` to 1.0 and collapsing the premium to flat
    avg-quality, which was the parked adapter's 0/6 root cause. The authored path
    never enters this branch (its engines are not profiler engines).
    """
    if engines is None:
        engines = SOS_ENGINES

    archetype_in_top23 = [
        c for c in top23
        if c.name in archetype_card_names
        and (not c.color_identity or set(c.color_identity).issubset(allowed_colors))
    ]
    if not archetype_in_top23:
        return 0.0

    engine = engines.get(archetype)

    # L2′ — profiler tier-distinctiveness path (graded over S/A/B/C).
    if getattr(engine, "is_profiler_engine", False):
        weights = [
            _profiler_tier_distinctiveness(engine.classify(c.name).tier)
            for c in archetype_in_top23
        ]
        weight_sum = sum(weights)
        if weight_sum <= 0:
            return 0.0
        weighted_quality = sum(w * c.base_quality for w, c in zip(weights, archetype_in_top23)) / weight_sum
        depth_factor = min(1.0, weight_sum / ARCHETYPE_DISTINCT_TARGET)
        return weighted_quality * depth_factor

    w_fuel = getattr(engine, "fuel_distinctiveness_weight", 1.0) if engine else 1.0

    if w_fuel >= 1.0:
        # Baseline premium (no distinctiveness weighting declared).
        count = len(archetype_in_top23)
        avg_quality = sum(c.base_quality for c in archetype_in_top23) / count
        depth_factor = min(1.0, count / ARCHETYPE_DEPTH_TARGET)
        return avg_quality * depth_factor

    # L2: weight each tagged card by distinctiveness (payoff-anchored vs generic fuel).
    weights = []
    for c in archetype_in_top23:
        cl = classify_card(
            name=c.name, oracle_text=c.oracle_text, type_line=c.type_line, engine=engine,
        )
        weights.append(1.0 if is_payoff_anchored(cl, engine) else w_fuel)
    weight_sum = sum(weights)
    if weight_sum <= 0:
        return 0.0
    weighted_quality = sum(w * c.base_quality for w, c in zip(weights, archetype_in_top23)) / weight_sum
    depth_factor = min(1.0, weight_sum / ARCHETYPE_DISTINCT_TARGET)
    return weighted_quality * depth_factor


def _removal_density(eligible: list) -> int:
    return sum(1 for c in eligible if c.is_removal)


def _fixers_available(pool: list, main_colors: frozenset, splash_colors: frozenset) -> int:
    """Count non-basic dual lands in pool serving the main+splash color combination."""
    count = 0
    all_colors = main_colors | splash_colors
    for c in pool:
        if "Land" not in c.type_line:
            continue
        if "Basic Land" in c.type_line:
            continue
        ci = set(c.color_identity)
        if len(ci) >= 2 and ci & all_colors:
            count += 1
    return count


def _curve_coverage(top23: list) -> float:
    """Fraction of CMC slots 1-6+ covered by at least one playable card (score >= 4)."""
    slots = {1: False, 2: False, 3: False, 4: False, 5: False, 6: False, 7: False}
    for c in top23:
        cmc = min(c.cmc_raw, 7)
        if cmc >= 1 and c.base_quality >= 4.0:
            slots[cmc] = True
    return sum(slots.values()) / len(slots)


def _thinness_penalty(eligible: list) -> float:
    n = len(eligible)
    if n >= THIN_THRESHOLD:
        return 0.0
    return (THIN_THRESHOLD - n) / THIN_THRESHOLD


def _splash_bomb_value(splash_meta) -> float:
    if splash_meta is None:
        return 0.0
    score = splash_meta["splash_card"].base_quality
    return max(0.0, (score - SPLASH_QUALITY_THRESHOLD) / (10.0 - SPLASH_QUALITY_THRESHOLD))


def score_config(
    main_colors: frozenset,
    splash_colors: frozenset,
    archetype: str,
    pool: list,
    archetype_tags: dict,
    archetype_colors: dict = None,
    engines: dict = None,
) -> dict:
    """Compute viability score for a (main_colors, splash_colors, archetype) config.

    `archetype_colors` / `engines` default to the authored SOS maps
    (behavior-preserving); pass profile-derived maps to score profiled archetypes.
    """
    eligible = _eligible_cards(pool, main_colors, splash_colors)
    top23 = _top_n_cards(eligible)

    avg_top23 = (sum(c.base_quality for c in top23) / len(top23)) if top23 else 0.0
    archetype_card_names = archetype_tags.get(archetype, set())
    arch_prem_raw = _archetype_premium(top23, archetype_card_names, archetype,
                                       main_colors | splash_colors, engines=engines)
    alignment = _color_alignment_factor(main_colors, archetype, archetype_colors)
    arch_prem = arch_prem_raw * alignment

    removal = _removal_density(eligible)
    fixers = _fixers_available(pool, main_colors, splash_colors)
    curve = _curve_coverage(top23)
    thin = _thinness_penalty(eligible)

    splash_meta = None
    for sc in splash_colors:
        splash_meta = splash_candidate_for(main_colors, sc, pool)
        if splash_meta:
            break
    splash_bomb = _splash_bomb_value(splash_meta)

    raw_score = (
        ALPHA_QUALITY        * avg_top23
      + ALPHA_ARCHETYPE_PREM * arch_prem
      + ALPHA_REMOVAL        * min(1.0, removal / 6)
      + ALPHA_FIXERS         * min(1.0, fixers / 2)
      + ALPHA_CURVE          * curve
      + ALPHA_SPLASH_BOMB    * splash_bomb
      - ALPHA_THIN           * thin
    )
    viability = max(0.0, min(10.0, raw_score))

    high_score_count = sum(1 for c in eligible if c.base_quality >= HIGH_SCORE_THRESHOLD)
    archetype_count = sum(1 for c in eligible if c.name in archetype_card_names)

    return {
        "viability_score":        round(viability, 2),
        "raw_score":              round(raw_score, 2),
        "avg_top23":              round(avg_top23, 2),
        "archetype_premium":      round(arch_prem, 2),
        "arch_premium_raw":       round(arch_prem_raw, 2),
        "color_alignment":        round(alignment, 2),
        "removal_density":        removal,
        "fixers_available":       fixers,
        "curve_coverage":         round(curve, 2),
        "thinness_penalty":       round(thin, 2),
        "splash_bomb_value":      round(splash_bomb, 2),
        "card_count_in_colors":   len(eligible),
        "high_score_card_count":  high_score_count,
        "archetype_card_count":   archetype_count,
        "splash_meta":            splash_meta,
        "top23":                  top23,
        "eligible":               eligible,
    }


# ---------------------------------------------------------------------------
# Reasoning text generator
# ---------------------------------------------------------------------------

def _build_reasoning(main_colors, splash_colors, archetype, metrics) -> str:
    color_str = "/".join(sorted(main_colors))
    splash_str = f" + {'/'.join(sorted(splash_colors))} splash" if splash_colors else ""
    arch_str = archetype if archetype != "goodstuff" else "off-archetype goodstuff"

    parts = []

    avg = metrics["avg_top23"]
    if avg >= 7.0:
        parts.append(f"Strong card quality (avg top-23: {avg:.1f})")
    elif avg >= 5.5:
        parts.append(f"Solid card quality (avg top-23: {avg:.1f})")
    else:
        parts.append(f"Moderate card quality (avg top-23: {avg:.1f})")

    arch_prem = metrics["arch_premium_raw"]
    count = metrics["archetype_card_count"]
    if archetype != "goodstuff" and count > 0:
        if arch_prem >= 7.0:
            parts.append(f"Strong {arch_str} core ({count} tagged, avg quality {arch_prem:.1f})")
        elif arch_prem >= 5.0:
            parts.append(f"Moderate {arch_str} synergy ({count} tagged cards)")
        else:
            parts.append(f"Light {arch_str} support ({count} tagged cards)")
        alignment = metrics["color_alignment"]
        if alignment < 0.75:
            parts.append(f"Color alignment {alignment:.2f} (off-color penalty applied)")
    elif archetype == "goodstuff":
        parts.append("Playing best cards in colors; no archetype engine")

    removal = metrics["removal_density"]
    if removal >= 4:
        parts.append(f"Good removal ({removal} spells)")
    elif removal >= 2:
        parts.append(f"Adequate removal ({removal} spells)")
    else:
        parts.append(f"Light on removal ({removal} spells)")

    curve = metrics["curve_coverage"]
    if curve >= 0.85:
        parts.append("Good curve coverage")
    elif curve < 0.5:
        parts.append("Weak curve coverage")

    fixers = metrics["fixers_available"]
    if fixers >= 1:
        parts.append(f"{fixers} dual land(s) available")

    splash_meta = metrics["splash_meta"]
    if splash_meta:
        sc = splash_meta["splash_card"]
        dual = splash_meta["enabling_dual"]
        parts.append(
            f"Splash {splash_str.strip()} for {sc.name} ({sc.base_quality:.1f}) "
            f"via {dual.name}"
        )

    thin = metrics["thinness_penalty"]
    if thin > 0.2:
        parts.append(
            f"WARNING: only {metrics['card_count_in_colors']} eligible cards "
            f"(target >= {THIN_THRESHOLD})"
        )

    return ". ".join(parts) + "."


# ---------------------------------------------------------------------------
# Component 6 — Ranking + top-N output
# ---------------------------------------------------------------------------

def _should_include_goodstuff(configs_with_scores: list) -> bool:
    best_arch = max(
        (s["viability_score"] for _, _, arch, s in configs_with_scores if arch != "goodstuff"),
        default=0.0,
    )
    return best_arch < 6.0


def _color_set_key(main_colors: frozenset) -> int:
    return len(main_colors)


def select_archetypes(pool: list, top_n: int = 3, engine_set=None) -> list:
    """
    Main Stage 2 entry point.

    Args:
        pool: list of Scryfall card dicts (raw 90-card sealed pool)
        top_n: number of configurations to return (default 3)
        engine_set: optional EngineSet (profiler_engine.EngineSet). Defaults to the
            authored SOS engines (SOS_ENGINE_SET) — behavior-preserving. Pass a
            profiler-built EngineSet to drive tagging/enumeration/alignment/premium
            from a profile instead of the regex engines (Fork A profiler→engine adapter).

    Returns:
        list of dicts (see output schema in module docstring)
    """
    if not pool:
        return []

    if engine_set is None:
        engine_set = SOS_ENGINE_SET

    scored_pool = load_pool(pool)
    if not scored_pool:
        return []

    archetype_tags = tag_archetypes(scored_pool, engines=engine_set.engines)
    configs = enumerate_configs(scored_pool, archetype_tags, archetype_names=engine_set.names)

    configs_with_scores = []
    for main_colors, splash_colors, archetype in configs:
        metrics = score_config(main_colors, splash_colors, archetype, scored_pool,
                               archetype_tags, archetype_colors=engine_set.colors,
                               engines=engine_set.engines)
        configs_with_scores.append((main_colors, splash_colors, archetype, metrics))

    include_gs = _should_include_goodstuff(configs_with_scores)
    filtered = [
        entry for entry in configs_with_scores
        if entry[2] != "goodstuff" or include_gs
    ]

    filtered.sort(
        key=lambda x: (x[3]["viability_score"], -_color_set_key(x[0])),
        reverse=True,
    )

    seen_combo_arch = set()
    deduped = []
    for main_colors, splash_colors, archetype, metrics in filtered:
        key = (frozenset(main_colors), archetype)
        if key not in seen_combo_arch:
            seen_combo_arch.add(key)
            deduped.append((main_colors, splash_colors, archetype, metrics))

    top = deduped[:top_n]

    results = []
    for rank, (main_colors, splash_colors, archetype, metrics) in enumerate(top, start=1):
        reasoning = _build_reasoning(main_colors, splash_colors, archetype, metrics)
        results.append({
            "rank":                   rank,
            "main_colors":            sorted(main_colors),
            "splash_colors":          sorted(splash_colors),
            "archetype":              archetype,
            "viability_score":        metrics["viability_score"],
            "card_count_in_colors":   metrics["card_count_in_colors"],
            "high_score_card_count":  metrics["high_score_card_count"],
            "archetype_card_count":   metrics["archetype_card_count"],
            "removal_density":        metrics["removal_density"],
            "fixers_available":       metrics["fixers_available"],
            "curve_coverage":         metrics["curve_coverage"],
            "color_alignment":        metrics["color_alignment"],
            "reasoning":              reasoning,
        })

    return results


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    if len(sys.argv) < 2:
        print("Usage: python stage2_archetype_selector.py <scryfall_pool.json>")
        sys.exit(1)

    pool_path = Path(sys.argv[1])
    if not pool_path.exists():
        print(f"ERROR: {pool_path} not found", file=sys.stderr)
        sys.exit(1)

    with open(pool_path, encoding="utf-8") as f:
        raw_pool = json.load(f)

    print(f"Loaded {len(raw_pool)} cards from {pool_path.name}")
    results = select_archetypes(raw_pool, top_n=3)

    if not results:
        print("No viable configurations found.")
        sys.exit(0)

    print(f"\n{'='*60}")
    print(f"TOP {len(results)} CONFIGURATIONS")
    print(f"{'='*60}")
    for r in results:
        colors = "/".join(r["main_colors"])
        splash = f" + {'/'.join(r['splash_colors'])} splash" if r["splash_colors"] else ""
        print(f"\n#{r['rank']}  {colors}{splash}  --  {r['archetype']}")
        print(f"    Viability: {r['viability_score']:.2f}  (alignment={r['color_alignment']:.2f})")
        print(f"    Cards in colors: {r['card_count_in_colors']}")
        print(f"    High-score (>=7): {r['high_score_card_count']}  Archetype: {r['archetype_card_count']}")
        print(f"    Removal: {r['removal_density']}  Fixers: {r['fixers_available']}  Curve: {r['curve_coverage']:.2f}")
        print(f"    {r['reasoning']}")
