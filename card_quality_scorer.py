"""
Stage 1 Card Quality Scorer
============================
Rules-based card quality scorer for the sealed pipeline.
Calibrated 2026-05-01 against 10 generic anchors (mean error 0.08).

Extended incrementally with rules-based fixes for structural gaps surfaced
by held-out validation (9 SOS anchors, mean error 2.16 before extensions).

Phase 2 (LLM override): when confidence < 0.65, score_card() calls the LLM
override pathway (stage1_llm_override.py) to produce the final score. The
rules-based score is preserved in the return dict as 'rules_score' for audit.
"""

import re
import sys
from dataclasses import dataclass


@dataclass
class Card:
    name: str
    cmc: int
    colored_pip_count: int
    is_creature: bool = False
    power: int = 0
    toughness: int = 0
    has_wall_type: bool = False
    is_removal: bool = False
    removal_instant: bool = False
    removal_exile: bool = False
    removal_unconditional: bool = False
    removal_rider_count: int = 0
    removal_restriction_count: int = 0
    etb_activated_bonus: float = 0.0
    weighted_evasion_score: float = 0.0
    ca_potential: float = 0.0
    modal_flex: float = 0.0
    mana_sink_bonus: float = 0.0
    # Extended fields — used by new scoring logic
    mana_cost: str = ""           # e.g. "{X}{R}" — enables X-cost detection
    oracle_text: str = ""         # card rules text — for ability/pattern detection
    type_line: str = ""           # e.g. "Legendary Planeswalker" — for class routing
    starting_loyalty: float = 0.0  # planeswalker starting loyalty
    is_counterspell: bool = False  # "counter target spell" Instant
    is_pseudo_removal: bool = False  # -3+/-N until EOT (Extension 5)
    is_increment: bool = False  # Increment creature; drives flat bonus in creature_rate for CMC ≤ 2
    # Test harness fields
    anchor_low: float = 0.0
    anchor_high: float = 0.0
    notes: str = ""


# ---------------------------------------------------------------------------
# Calibrated coefficients — DO NOT change without explicit approval
# ---------------------------------------------------------------------------
ALPHA_CLASS = 1.0
ALPHA_EVASION = 1.1
ALPHA_CA = 0.4
ALPHA_MODAL = 0.3
ALPHA_SINK = 0.3
ALPHA_DEF = 0.5
PIP_PENALTY = 0.15
SMALL_BODY_PENALTY_WEIGHT = 1.0


# ---------------------------------------------------------------------------
# Change 1: Effective CMC for X-cost cards
# Treats X-cost cards as CMC+3 in rate formulas to prevent overrating
# cheap X-floor cards (e.g. Shellshock at cmc=1 was scored as premium removal)
# ---------------------------------------------------------------------------
def effective_cmc(card):
    """For X-cost cards, treat effective CMC as base + 3 to reflect realistic play cost."""
    if "{X}" in card.mana_cost:
        return card.cmc + 3
    return card.cmc


# ---------------------------------------------------------------------------
# Change 2: Ability taxonomy — weighted ability/evasion score from oracle text
#
# Computes a score from detected keywords in oracle_text. Used by the real
# Scryfall pipeline when building Card objects; the holdout test sets
# weighted_evasion_score manually.
#
# Also fixes is_wall_variant: creatures with offensive abilities (non-zero
# ability score or flying/offensive oracle keywords) are NOT walls even if
# their toughness >= 2.5 * power. Fixes Hopesinger (1/3 flier classified as
# wall, scoring 4.98 vs anchor 7.5–8.0).
# ---------------------------------------------------------------------------
ABILITY_WEIGHTS = {
    # Existing (unchanged)
    "flying": 1.5,
    "menace": 0.6,
    "trample": 0.8,       # scaled by power_factor in compute_ability_score
    "deathtouch": 1.5,
    "unblockable": 2.0,
    # New additions (Change 2)
    "lifelink": 1.0,
    "vigilance": 0.6,
    "first strike": 0.5,
    "double strike": 1.5,
    "hexproof": 0.7,
    "ward": 0.4,          # base; add 0.2 per pip if "ward {N}"
    "indestructible": 1.2,
    "haste": 0.4,
    "reach": 0.4,
    "shroud": 0.6,
    "protection from": 0.6,
}

# Keywords that indicate an offensive/evasion role — used to guard is_wall_variant
_OFFENSIVE_KEYWORDS = frozenset({"flying", "menace", "trample", "lifelink", "double strike",
                                  "haste", "unblockable"})


def compute_ability_score(card):
    """Compute weighted_evasion_score from oracle_text for real Scryfall cards.
    The holdout test sets weighted_evasion_score manually; call this in the
    pipeline before constructing Card objects instead of hand-coding the field."""
    if not card.oracle_text:
        return 0.0
    text = card.oracle_text.lower()
    score = 0.0
    power_factor = max(1, card.power) / 3.0  # scales trample with power
    for ability, weight in ABILITY_WEIGHTS.items():
        if ability not in text:
            continue
        if ability == "trample":
            score += weight * power_factor
        elif ability == "ward":
            score += weight
            # Extra bump for costed ward (ward {2}, ward—pay 3 life, etc.)
            m = re.search(r"ward[— ]+(?:pay )?(\d+)", text)
            if m:
                score += 0.2 * int(m.group(1))
        else:
            score += weight
    return round(score, 2)


# ---------------------------------------------------------------------------
# Core rate formulas
# All use effective_cmc instead of card.cmc per Change 1
# ---------------------------------------------------------------------------
def is_wall_variant(card):
    if not card.is_creature:
        return False
    if card.has_wall_type:
        return True
    # Phase 1D-A Fix 1: Increment creatures grow with counters — never walls,
    # even when printed power is 0.
    if card.is_increment:
        return False
    if card.power == 0:
        return card.toughness > 0
    # Creatures with any offensive ability are not walls (Change 2).
    # Covers two cases: manually-set weighted_evasion_score (test anchors)
    # and oracle_text-based detection (real Scryfall pipeline).
    if card.weighted_evasion_score > 0:
        return False
    if card.oracle_text:
        text = card.oracle_text.lower()
        if any(kw in text for kw in _OFFENSIVE_KEYWORDS):
            return False
    return card.toughness >= 2.5 * card.power


# ---------------------------------------------------------------------------
# Change 3: Small-body penalty refinement
# The original penalty fires uniformly on max(P,T)<2, even for creatures with
# relevant abilities (deathtouch, mana sinks, ETBs). A 1/1 with deathtouch is
# meaningfully better than vanilla — suppress the penalty when any ability
# flag is set. Vanilla 1/1 (all flags zero) is unchanged.
# ---------------------------------------------------------------------------
def small_body_penalty(card):
    """Penalty for creatures whose body alone doesn't justify their slot.
    Suppressed when the creature has any relevant ability."""
    if max(card.power, card.toughness) >= 2:
        return 0.0
    has_relevant_ability = (
        card.weighted_evasion_score > 0
        or card.etb_activated_bonus > 0
        or card.mana_sink_bonus > 0
        or card.ca_potential > 0
    )
    if has_relevant_ability:
        return 0.0
    return SMALL_BODY_PENALTY_WEIGHT


# ---------------------------------------------------------------------------
# Extension 1: Drawback detection
# Three patterns; each adds to the total penalty (positive = subtracted from rate).
#
# 1A: Opponent-gets-value — e.g. "its controller draws a card" (-1.5)
#     Common on cheap removal that rewards the opponent for losing a card.
#     "target player" removed (Phase 1C-C): false-positives on self-targeting draws.
# 1B: Additional-cost CMC bump — handled in load_card_from_scryfall (not here).
# 1C: Ongoing-drawback (Phase 1C-C refactor — Type 1 vs Type 2 Infusion):
#     Type 1 = "sacrifice/lose life/discard ... UNLESS [you triggered]" — the card
#              punishes you each turn you don't meet the Infusion condition.
#     Type 2 = "if you gained life, [bonus]" — the card rewards you but no downside
#              if you don't trigger; Type 2 was previously penalized incorrectly.
#     The standalone "infusion —" trigger is removed; the structural detector
#     fires only on the penalty-action-with-unless pattern.
#     Coefficient bumped 0.1 → 0.2 per Anthony's real-play feedback: Tragedy Feaster
#     (7/6 Infusion) at 9.18 vs 7-8 target proves 0.1 was not steep enough.
#     Generic upkeep life-drain (unconditional, no unless) gets a flat 0.5 penalty.
# ---------------------------------------------------------------------------


def _is_type1_penalty_infusion(text):
    """True only when Infusion has 'sacrifice/lose life/discard ... unless' structure.
    Type 2 Infusion ('if you gained life, bonus') does NOT match — no 'unless' present."""
    return bool(re.search(
        r"(sacrifice|lose .{0,20} life|discard) .{0,40} unless",
        text, re.IGNORECASE
    ))


def _infusion_penalty(card):
    """Proportional Type 1 Infusion penalty. Non-creatures get flat 0.5 (no body to lose)."""
    if not card.is_creature:
        return 0.5
    return 0.5 + 0.2 * max(0, card.power + card.toughness - 4)


def drawback_penalty(card):
    """Return total drawback penalty (positive number to subtract from rate)."""
    text = card.oracle_text.lower() if card.oracle_text else ""
    penalty = 0.0

    # 1A: opponent-gets-value
    if re.search(
        r"(its controller|that player) (creates|may search|gains|draws|may put)",
        text,
    ):
        penalty += 1.5

    # 1C: Type 1 penalty Infusion (sacrifice/lose life/discard ... unless)
    if _is_type1_penalty_infusion(text):
        penalty += _infusion_penalty(card)

    # Generic unconditional upkeep life drain (no unless — flat penalty)
    if re.search(
        r"at the beginning of [^,]+, .{0,30}lose \d+ life(?!.{0,30}unless)",
        text,
    ):
        penalty += 0.5

    return penalty


# ---------------------------------------------------------------------------
# Phase 1E: Opus mechanic credit
# Opus is the Prismari (UR) college mechanic — creatures with Opus trigger on
# each instant/sorcery cast. Value is highly body-dependent: a solid 2/2+
# survives long enough to accumulate counters/mana; a 1/1 or a card with an
# ongoing discard-unless drawback captures far less of that upside.
#
# Muse Seeker (1/2 with "discard unless 5+ mana") is the archetypal low-value
# Opus card: the draw is often cancelled by the discard rider, and
# drawback_penalty already applies the structural cost.  A small +0.3 here
# credits having the mechanic at all without overstating its value.
#
# Molten-Core Maestro (2/2 menace, no drawback) is the archetypal high-value
# Opus card: survives typical early removal, grows every spell cast, and
# generates mana once the 5+ threshold is reached.  Full +1.5 credit applies.
# This card also triggers the LLM override pathway via difficulty_class_penalty()
# so the model can refine the context-dependent trigger value.
# ---------------------------------------------------------------------------
def has_opus(card):
    """True if oracle_text contains the Opus mechanic keyword marker."""
    if not card.oracle_text:
        return False
    return bool(re.search(r"opus\s*[—\-:]", card.oracle_text, re.IGNORECASE))


def opus_bonus(card):
    """Opus mechanic credit, conditional on body quality and drawback presence.

    Opus fires on each instant/sorcery cast; value scales with how long the
    creature survives.  An ongoing discard-unless drawback (Type 1 Infusion)
    means the draw is net-neutral on most casts — only minimal Opus credit
    applies because drawback_penalty already captures the structural cost.
    """
    if not has_opus(card):
        return 0.0

    text = card.oracle_text.lower() if card.oracle_text else ""

    # Type 1 ongoing drawback (e.g. Muse Seeker — discard unless 5+ mana):
    # draw is net-neutral; Opus credit = 0.0 because drawback_penalty already
    # captures the structural cost and the Opus upside can't materialize.
    if _is_type1_penalty_infusion(text):
        return 0.0

    # Non-creature Opus (rare — spell or artifact carrying Opus text)
    if not card.is_creature:
        return 1.0

    # Creature Opus: proxy body resilience via max(P, T).
    body_size = max(card.power, card.toughness)
    if body_size >= 2:
        return 1.5   # survives most early removal; full Opus credit
    else:
        return 0.5   # 1/1 body; often dies before accumulating trigger value


# ---------------------------------------------------------------------------
# Phase 1C-C: CMC 1-2 Increment flat bonus
# Phase 1C-A added +2/+2 P/T only for CMC ≥ 3 Increment creatures because at
# low CMC the creature_rate denominator explodes: a 1/1→3/3 at CMC 1 produces
# a rate near 13, wildly over-scoring a 1-drop. For CMC ≤ 2 Increment creatures
# the P/T adjustment was skipped, leaving cards like Tester of the Tangential at
# ~1.4 (well below the 3.5–4.5 real-play anchor). A flat +1.7 bypasses the
# denominator problem and lands these cards in the right band.
# ---------------------------------------------------------------------------
def increment_creature_bonus(card):
    """Flat creature_rate bonus for CMC ≤ 2 Increment creatures.
    CMC ≥ 3 Increment creatures already received the +2/+2 P/T adjustment
    in load_card_from_scryfall; this only adds value for the low-CMC case.

    Phase 1D-A Fix 6: when evasion > 2.0 AND CMC ≤ 2, the flat +2.1 bonus
    stacks too aggressively with a high evasion score — discount it by 30%.
    Cuboid Colony (1/1 flash+fly+trample, evasion=2.7) was 7.35 vs anchor 5.5-6.0.
    Tester (no evasion) is unaffected: evasion=0 ≤ 2.0, full bonus applies."""
    if not card.is_increment:
        return 0.0
    if card.cmc <= 2:
        bonus = 2.1
        if card.weighted_evasion_score > 2.0:
            bonus *= 0.7  # 30% discount when evasion already high
        return bonus
    return 0.0  # CMC ≥ 3 already handled by P/T adjustment


def creature_rate(card):
    eff = effective_cmc(card)
    if eff == 0:
        return 0.5
    rate = 0.5
    rate += ((1.6 * card.power) + card.toughness) / eff * 1.6
    size_bonus = 0.5 * max(0, card.power + card.toughness - 3)
    rate += min(1.0, size_bonus)
    rate += card.etb_activated_bonus
    rate -= small_body_penalty(card)
    rate += increment_creature_bonus(card)  # Phase 1C-C: flat bonus for CMC ≤ 2 Increment
    rate += opus_bonus(card)               # Phase 1E: Opus mechanic credit
    rate -= drawback_penalty(card)
    return rate


def wall_rate(card):
    """Wall variant scoring — flat structure tuned to anchor.
    Re-derived 2026-05-01 after regression detected on 1/8 wall (anchor 6.20).

    Formula: 2.85 + 0.5*toughness + 0.3*power - 0.2*cmc
    Generalization spot-checks:
      0/4 for 1 -> 4.65 (decent 1-drop wall)
      0/5 for 2 -> 4.95 (solid 2-drop wall)
      1/8 for 4 -> 6.35 -> 6.20 after pip (matches anchor)
      0/6 for 4 -> 5.05 (mid 4-drop wall)
    The cmc penalty is small because walls scale less with cmc than creatures.
    """
    eff = effective_cmc(card)
    return 2.85 + 0.5 * card.toughness + 0.3 * card.power - 0.2 * eff


def removal_rate(card):
    eff = effective_cmc(card)
    rate = 9 - (1.6 * eff)
    if card.removal_instant:
        rate += 2.5
    if card.removal_exile:
        rate += 1.5
    if card.removal_unconditional:
        rate += 1.0
    rate += 0.8 * card.removal_rider_count
    restriction_penalty = min(2.4, 0.8 * card.removal_restriction_count)
    rate -= restriction_penalty
    # Cap raw rate first; drawback applied after so it always reduces the final value
    # even when the base rate was already at the ceiling.
    rate = max(3.0, min(10.0, rate))
    rate -= drawback_penalty(card)
    return rate


def defensive_value(card):
    if not card.is_creature or card.cmc == 0:
        return 0.0
    if is_wall_variant(card):
        return 0.0
    if card.toughness > card.power:
        eff = effective_cmc(card)
        return 0.8 * (card.toughness / eff) + 0.4 * max(0, card.toughness - card.power)
    return 0.0


# ---------------------------------------------------------------------------
# Change 4: Planeswalker class scorer
# Fallback 4.0 can't model planeswalkers (Dellian Fel: 5.25 vs anchor 9.0–9.5).
# Dedicated rate uses CMC efficiency, starting loyalty, and oracle text patterns.
# ---------------------------------------------------------------------------
def compute_planeswalker_ability_bonus(card):
    """Detect planeswalker ability strength from oracle text patterns."""
    text = card.oracle_text.lower() if card.oracle_text else ""
    bonus = 0.0
    if any(p in text for p in ["draw a card", "draw two cards", "draw three"]):
        bonus += 0.3
    if "you gain" in text and "life" in text:
        bonus += 0.2
    if any(p in text for p in ["destroy target", "exile target creature"]):
        bonus += 0.6
    if any(p in text for p in ["destroy all", "exile all", "each creature", "each opponent loses"]):
        bonus += 0.8
    if "you get an emblem" in text:
        bonus += 0.4
    if "create" in text and "token" in text:
        bonus += 0.3
    return bonus


def planeswalker_rate(card):
    """Planeswalkers are inherently premium; scale with CMC efficiency,
    starting loyalty (resilience), and ability strength from oracle text."""
    eff = effective_cmc(card)
    base = 6.0
    cmc_efficiency = max(0, (8 - eff) * 0.2)
    loyalty_factor = card.starting_loyalty * 0.15
    ability_bonus = compute_planeswalker_ability_bonus(card)
    return base + cmc_efficiency + loyalty_factor + ability_bonus


# ---------------------------------------------------------------------------
# Change 5: Bomb-spell handling for non-creature, non-removal spells
# Fallback 4.0 can't model game-winning spells (Capstone: 5.05 vs anchor 9.5–10).
# spell_rate detects high-impact oracle text patterns and scores accordingly.
# Rules-based ceiling is ~9.0; LLM override will refine beyond that.
# ---------------------------------------------------------------------------
def compute_spell_pattern_bonus(card):
    """Detect high-impact oracle text patterns for non-creature non-removal spells."""
    text = card.oracle_text.lower() if card.oracle_text else ""
    bonus = 0.0
    if any(p in text for p in ["without paying", "without paying mana", "without paying its mana cost"]):
        bonus += 3.0
    if any(p in text for p in ["draw three", "draw four", "draw cards equal", "draw x cards"]):
        bonus += 1.5
    if any(p in text for p in ["destroy all", "exile all", "destroy each", "exile each"]):
        bonus += 2.0
    if any(p in text for p in ["search your library for", "from your library"]):
        bonus += 1.0
    if "create" in text and "tokens" in text:
        bonus += 0.8
    if any(p in text for p in ["flashback", "paradigm", "rebound", "retrace"]):
        bonus += 0.6
    if "choose one or both" in text or "choose two" in text:
        bonus += 0.4
    return bonus


def spell_rate(card):
    """Score non-creature non-removal sorceries and instants.
    Conservative baseline; pattern bonuses capture bomb-tier effects."""
    eff = effective_cmc(card)
    base = 4.5
    cmc_factor = (6 - eff) * 0.2  # negative for expensive spells — they need pattern bonuses
    pattern_bonus = compute_spell_pattern_bonus(card)
    rate = base + cmc_factor + pattern_bonus
    rate += opus_bonus(card)               # Phase 1E: Opus on non-creature spells (rare)
    # Phase 1D-A Fix 5: sorcery-speed penalty.
    # Sorceries can't be cast on the opponent's turn — real value loss vs instants
    # (no combat tricks, no end-step flash, no opponent reaction). Anthony confirmed
    # all 4 CMC-1 Flashback sorceries were overscored by ~1.3-1.4 each.
    if "Sorcery" in card.type_line and "Instant" not in card.type_line:
        rate -= 0.5
    rate -= drawback_penalty(card)
    return max(3.0, rate)


# ---------------------------------------------------------------------------
# Extension 2: Counterspell class formula
# Cheap hard counters are excellent; expensive ones are weak; conditional ones
# are situational. Base rate 8.5 - 1.0*CMC; restriction and rider adjustments.
# ---------------------------------------------------------------------------
def counterspell_rate(card):
    eff = effective_cmc(card)
    rate = 8.5 - 1.0 * eff   # 1-mana → 7.5, 2-mana → 6.5, 3-mana → 5.5, 4-mana → 4.5
    text = card.oracle_text.lower() if card.oracle_text else ""
    # Restriction discounts
    if "noncreature" in text:
        rate -= 0.8   # Negate-style
    if "creature spell" in text:
        rate -= 0.6
    if "unless its controller pays" in text:
        rate -= 1.2   # Mana Leak / Daze-style soft counter
    # Rider bonuses
    # Phase 1D-A Fix 3: added mana-rebate patterns for Mana Sculpt-style riders
    if any(p in text for p in ["scry", "surveil", "draw a card", "you gain",
                                "add {c}", "add an amount of"]):
        rate += 0.5
    return max(2.5, min(8.5, rate))


# ---------------------------------------------------------------------------
# Extension 3: Saga class formula
# Chapter-based enchantments; base score from CMC efficiency + chapter bonuses.
# ---------------------------------------------------------------------------
def saga_rate(card):
    eff = effective_cmc(card)
    text = card.oracle_text.lower() if card.oracle_text else ""
    chapter_count = len(re.findall(r"^[ivx]+\s*[—\-]", text, re.MULTILINE))
    if chapter_count == 0:
        chapter_count = 3  # fallback if detection fails
    base = 5.5
    base += max(0, (5 - eff) * 0.3)   # CMC efficiency
    if "draw" in text:
        base += 0.5
    if "destroy" in text or "exile" in text:
        base += 0.7
    if "create" in text and "token" in text:
        base += 0.4
    if "you gain" in text and "life" in text:
        base += 0.2
    return max(3.0, min(8.5, base))


# ---------------------------------------------------------------------------
# Extension 4: Artifact class formula
# Non-creature artifacts: base 4.0 + CMC efficiency + activated/trigger bonuses.
# ---------------------------------------------------------------------------
def artifact_rate(card):
    eff = effective_cmc(card)
    text = card.oracle_text.lower() if card.oracle_text else ""
    base = 4.0
    base += max(0, (4 - eff) * 0.3)   # cheap artifacts more flexible
    if re.search(r"\{[^}]+\}.{0,10}:", text):
        base += 0.6   # has activated ability
    if "whenever" in text:
        base += 0.8   # engine trigger
    if "draw a card" in text:
        base += 0.6
    if re.search(r"\{t\}.*?mill", text):
        base += 0.8   # tap-mill engine
    if "create" in text and "token" in text:
        base += 0.4
    if re.search(r"add\s*\{[wubrg]\}", text):
        base += 1.0   # mana rock
    return max(2.5, min(8.5, base))


# ---------------------------------------------------------------------------
# Extension 5: Conditional pseudo-removal
# "target creature gets -3/-3 until end of turn" kills most small/medium
# creatures via state-based actions. Score as discounted removal_rate.
#
# Cannot delegate to removal_rate() because the removal sub-flags (removal_instant,
# removal_unconditional, etc.) are only populated for true removal cards.
# Compute from first principles using type_line for the instant bonus.
# ---------------------------------------------------------------------------
def pseudo_removal_rate(card):
    eff = effective_cmc(card)
    rate = 9 - (1.6 * eff)
    if "Instant" in card.type_line:
        rate += 2.5   # instant pseudo-removal is far more flexible than sorcery speed
    rate = max(3.0, min(10.0, rate))   # cap raw rate (same ceiling as removal_rate)
    return rate - 1.5   # permanent -1.5 discount: temporary effect, not a clean answer


def class_specific_rate(card):
    if "Planeswalker" in card.type_line:
        return planeswalker_rate(card)
    if card.is_pseudo_removal:
        return pseudo_removal_rate(card)
    if card.is_counterspell:
        return counterspell_rate(card)
    if card.is_creature:
        if is_wall_variant(card):
            return wall_rate(card)
        return creature_rate(card)
    if card.is_removal:
        return removal_rate(card)
    if not card.is_creature and not card.is_removal:
        if "Saga" in card.type_line:
            return saga_rate(card)
        # Non-creature artifact (artifact creatures handled by creature_rate above)
        if "Artifact" in card.type_line and "Creature" not in card.type_line:
            return artifact_rate(card)
        if "Sorcery" in card.type_line or "Instant" in card.type_line:
            return spell_rate(card)
    return 4.0  # fallback: enchantments, other non-creature non-removal


# ---------------------------------------------------------------------------
# Change 6: Confidence-trigger refinements
# Flags cards that the rules-based scorer can't model reliably. These will be
# routed to LLM override in phase 2. confidence < 0.65 triggers override.
# ---------------------------------------------------------------------------
def difficulty_class_penalty(card):
    """Higher penalty = lower confidence = more likely to trigger LLM override."""
    text = card.oracle_text.lower() if card.oracle_text else ""
    type_line = card.type_line.lower() if card.type_line else ""

    # Highest difficulty — always trigger LLM
    if "planeswalker" in type_line:
        return 0.7
    if "saga" in type_line:
        return 0.7
    if any(p in text for p in ["lesson", "paradigm", "without paying"]):
        return 0.6
    # Medium-high difficulty
    if "{X}" in card.mana_cost:
        return 0.5
    if any(p in text for p in ["choose one", "choose two", "choose one or both"]):
        return 0.4
    # Medium difficulty
    if any(p in text for p in ["affinity", "convoke", "improvise", "delve"]):
        return 0.4
    # Phase 1D-A Tier 3: patterns rules layer can't evaluate — route to LLM.
    # Engine artifacts with death-trigger + sac-to-reanimate loops.
    if re.search(r"whenever .{0,30} dies", text) and re.search(
        r"sacrifice .{0,30}:? return", text
    ):
        return 0.4
    # Format-warping mana doublers on lands.
    if "lands you control have" in text and re.search(r"add .{0,30}mana", text):
        return 0.4
    # Low-damage burn (deals 1 damage): removal_rate can't distinguish 1-damage
    # from real removal — LLM needed. Brief specified +0.3 but threshold requires
    # diff_pen > 0.35; bumped to 0.4 so the override actually fires.
    if re.search(r"deals 1 damage to target", text):
        return 0.4
    # Phase 1E: Opus creature with a usable body and no ongoing drawback.
    # Rules layer gives flat credit; LLM refines context-dependent trigger value
    # (how often you can reach the 5+ mana threshold, deck density of spells, etc.).
    # Cards with Type 1 drawback (Muse Seeker) are already handled correctly by
    # rules layer and do NOT need LLM review.
    if (has_opus(card) and card.is_creature
            and max(card.power, card.toughness) >= 2
            and not _is_type1_penalty_infusion(text)):
        return 0.4
    return 0.0


_LLM_CONFIDENCE_THRESHOLD = 0.65


def _describe_difficulty(card) -> str:
    """Human-readable explanation of why this card triggered LLM override.
    Mirrors difficulty_class_penalty() — same logic, string return instead of float.
    Collects all applicable reasons so the LLM sees the full picture."""
    text = card.oracle_text.lower() if card.oracle_text else ""
    type_line = card.type_line.lower() if card.type_line else ""
    reasons = []

    if "planeswalker" in type_line:
        reasons.append("Planeswalker — loyalty mechanics and ability tier not modeled by rules layer")
    if "saga" in type_line:
        reasons.append("Saga — chapter-based progression not modeled")
    if "without paying" in text:
        reasons.append("free-cast mechanic (casting spells at zero mana cost not modeled)")
    if "paradigm" in text:
        reasons.append("Paradigm (spell-cast repeatability not modeled)")
    if "lesson" in text:
        reasons.append("Lesson (out-of-pool card access not modeled)")
    if "{X}" in card.mana_cost:
        reasons.append("X-cost (variance across different mana investments not modeled)")
    if "choose one or both" in text or "choose two" in text:
        reasons.append("modal spell (choose two+ paths; rules layer uses single-path scoring)")
    elif "choose one" in text:
        reasons.append("modal spell (rules layer uses single-path scoring)")
    if "affinity" in text:
        reasons.append("affinity (cost reduction not modeled)")
    if "convoke" in text:
        reasons.append("convoke (cost reduction not modeled)")
    if "improvise" in text:
        reasons.append("improvise (cost reduction not modeled)")
    if "delve" in text:
        reasons.append("delve (cost reduction not modeled)")
    # Phase 1D-A Tier 3 patterns
    if (re.search(r"whenever .{0,30} dies", text)
            and re.search(r"sacrifice .{0,30}:? return", text)):
        reasons.append("engine artifact (death-trigger + sac-reanimate loop not modeled)")
    if "lands you control have" in text and re.search(r"add .{0,30}mana", text):
        reasons.append("format-warping mana doubler (lands-have ability not modeled)")
    if re.search(r"deals 1 damage to target", text):
        reasons.append("low-damage burn (removal_rate can't score by damage quantity)")
    # Phase 1E: Opus creature trigger
    if (has_opus(card) and card.is_creature
            and max(card.power, card.toughness) >= 2
            and not _is_type1_penalty_infusion(text)):
        reasons.append(
            "Opus creature with solid body (trigger value depends on deck spell density "
            "and ability to reach 5+ mana threshold — context not modeled by rules layer)"
        )

    return "; ".join(reasons) if reasons else "low confidence — rules layer flagged this card as an edge case"


def log_llm_failure(card, error) -> None:
    """Log LLM override failures to stderr. Card falls back to rules score."""
    print(f"[LLM OVERRIDE FAIL] {card.name}: {error}", file=sys.stderr)


def score_card(card):
    cr = class_specific_rate(card)
    defense = defensive_value(card)
    pip_pen = PIP_PENALTY * card.colored_pip_count
    rules_quality = (
        ALPHA_CLASS * cr
        + ALPHA_EVASION * card.weighted_evasion_score
        + ALPHA_CA * card.ca_potential
        + ALPHA_MODAL * card.modal_flex
        + ALPHA_SINK * card.mana_sink_bonus
        + ALPHA_DEF * defense
        - pip_pen
    )
    anchor_mid = (card.anchor_low + card.anchor_high) / 2
    diff_pen = difficulty_class_penalty(card)
    confidence = max(0.0, 1.0 - diff_pen)
    low_confidence = confidence < _LLM_CONFIDENCE_THRESHOLD

    # --- Phase 2: LLM override for low-confidence cards ---
    # The LLM produces the final score directly (not an adjustment).
    # The rules score is preserved in 'rules_score' for audit.
    final_score = rules_quality
    llm_used = False
    llm_reasoning = None
    llm_confidence_value = None

    if low_confidence:
        try:
            from stage1_llm_override import get_or_compute_llm_score
            llm_response = get_or_compute_llm_score(
                card,
                rules_score=rules_quality,
                confidence=confidence,
                difficulty_reason=_describe_difficulty(card),
            )
            final_score = llm_response["final_score"]
            llm_reasoning = llm_response["reasoning"]
            llm_confidence_value = llm_response["llm_confidence"]
            llm_used = True
        except Exception as e:
            # Graceful fallback: keep rules score, log the failure
            log_llm_failure(card, e)
            llm_used = False

    # Validation metrics computed against the FINAL score (LLM or rules).
    in_band = card.anchor_low <= final_score <= card.anchor_high
    diff_mid = round(final_score - anchor_mid, 2)

    return {
        "name": card.name,
        "class_rate": round(cr, 2),
        "evasion": round(card.weighted_evasion_score, 2),
        "ca": round(card.ca_potential, 2),
        "modal": round(card.modal_flex, 2),
        "sink": round(card.mana_sink_bonus, 2),
        "defense": round(defense, 2),
        "pip_pen": round(pip_pen, 2),
        "rules_score": round(rules_quality, 2),     # pre-LLM score; always present
        "base_quality": round(final_score, 2),       # final score (LLM if override fired)
        "llm_used": llm_used,
        "llm_reasoning": llm_reasoning,              # None for rules-only cards
        "llm_confidence": llm_confidence_value,      # None for rules-only cards
        "confidence": round(confidence, 2),
        "low_confidence": low_confidence,
        "anchor_low": card.anchor_low,
        "anchor_high": card.anchor_high,
        "anchor_mid": anchor_mid,
        "diff_mid": diff_mid,
        "in_band": in_band,
        "notes": card.notes,
    }
