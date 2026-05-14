"""
Stage 1 Phase 1B — Scryfall Card Loader
=========================================
Maps a raw Scryfall card dict (from oracle_cards.json) to a populated Card object
suitable for scoring by card_quality_scorer.score_card().

This module is the integration layer between the Scryfall bulk data format and the
Stage 1 rules scorer. All derived field computation lives here so card_quality_scorer.py
stays calibration-locked.

Key design decisions:
- Conservative classification: when ambiguous, leave flags False rather than guess.
  Misses surface in Phase 1B eyeball review and are fixed in Phase 1C.
- Removal detection is Instant/Sorcery only — creature/PW abilities with removal text
  are NOT counted as removal for scoring purposes.
- ETB bonus is only computed for creatures (it feeds into creature_rate; non-creature
  ETBs contribute through ca_potential / spell_rate instead).
- DFC cards use front face (card_faces[0]) for all text fields; back face is deferred.
- Returns None for: lands, tokens, DFC missing card_faces, and any card that errors.
  The runner skips None entries and counts them as skipped.
"""

import re
import sys

from card_quality_scorer import Card, compute_ability_score


# ---------------------------------------------------------------------------
# Utility parsers — Scryfall returns power/toughness/loyalty as strings
# (and sometimes as "*" or "+1" for variable P/T), so coerce safely.
# ---------------------------------------------------------------------------

def _parse_int(val, default=0):
    """Parse a Scryfall P/T string to int; returns default for non-numeric."""
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _parse_float(val, default=0.0):
    """Parse a Scryfall loyalty string to float; returns default for non-numeric."""
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# Colored pip count
# Counts {W}, {U}, {B}, {R}, {G} symbols; hybrid pips ({W/B}, {2/W}) each count
# as 1 since they require at least one colored mana in practice.
# {X} and generic numerics ({1}, {2}, ...) do NOT count.
# ---------------------------------------------------------------------------

def _colored_pip_count(mana_cost):
    """Count colored mana symbols in a mana cost string like '{2}{B}{G}'.
    Hybrid pips ({W/B}, {2/W}) count at 0.7x — they're easier to pay than pure pips."""
    if not mana_cost:
        return 0
    count = 0.0
    for token in re.findall(r'\{([^}]+)\}', mana_cost):
        if any(c in token for c in 'WUBRG'):
            count += 0.7 if '/' in token else 1.0
    return count


# ---------------------------------------------------------------------------
# Removal detection
# Conservative: only fires on Instant/Sorcery type_line with clear removal verbs.
# Counterspells are NOT removal in this scheme (no "destroy/exile" verb).
# ---------------------------------------------------------------------------

# Patterns checked against lowercased oracle_text.
# Note: -X/-Y stat debuffs are NOT included here — they require a separate
# permanence check (_is_permanent_stat_reduction) because temporary debuffs
# ("target creature gets -3/-3 until end of turn") are combat tricks, not removal.
_REMOVAL_PATTERNS = [
    r"destroy target (?:\w+ )*(?:creature|permanent)",   # destroy target [adj]* creature/permanent
    r"exile target (?:\w+ )*(?:creature|permanent)",     # exile target [adj]* creature/permanent
    r"destroy all creatures",                            # mass removal
    r"exile all creatures",
    r"deals \d+ damage to target creature",              # fixed-damage burn
    r"deals x damage to target creature",               # X-cost burn (e.g. Shellshock)
    r"target (?:\w+ )?opponent exiles? (?:a |an )?(?:\w+ )*(?:creature|planeswalker)",  # opponent forced-exile (End of the Hunt)
]


def _is_permanent_stat_reduction(text):
    """
    True only if oracle_text (lowercased) contains a -X/-Y stat debuff that is
    permanent (no 'until end of turn' in the 80 characters following the match).

    Temporary debuffs like 'target creature gets -3/-3 until end of turn' are
    combat tricks, not removal — they return False. Permanent debuffs like
    'target creature gets -3/-3' (no qualifier) return True.
    """
    for m in re.finditer(r"target (?:\w+ )*creature gets -\d+/-\d+", text):
        trailing = text[m.end(): m.end() + 80]
        if "until end of turn" not in trailing:
            return True   # found a permanent reduction — classify as removal
    return False


def _detect_removal(type_line, oracle_text):
    """
    Detect whether a card is removal and compute sub-flags.

    Returns:
        (is_removal, removal_instant, removal_exile, removal_unconditional,
         removal_rider_count, removal_restriction_count)

    All False/0 if not removal or not an Instant/Sorcery.
    """
    if not oracle_text:
        return False, False, False, False, 0, 0
    if "Sorcery" not in type_line and "Instant" not in type_line:
        return False, False, False, False, 0, 0

    text = oracle_text.lower()

    is_removal = (
        any(re.search(p, text) for p in _REMOVAL_PATTERNS)
        or _is_permanent_stat_reduction(text)
    )
    if not is_removal:
        return False, False, False, False, 0, 0

    # Guard: "exile/destroy target ... creature you control" is a self-targeting effect
    # (flicker, pump, Fling-type) — not removal. Conservative: exclude it.
    if re.search(r"(?:exile|destroy|deals? \d+ damage to) target (?:\w+ )*creature you control", text):
        return False, False, False, False, 0, 0

    removal_instant = "Instant" in type_line

    # Exile vs. destroy: check whether the primary effect uses "exile target"
    removal_exile = bool(
        re.search(r"exile target", text)
        or re.search(r"opponent exiles? (?:a |an )?(?:\w+ )*(?:creature|planeswalker)", text)
    )

    # Unconditional: no qualifier words between "destroy/exile" and "target creature/permanent"
    # e.g. "Destroy target creature." → unconditional
    #      "Destroy target nonblack creature." → conditional (1 word between target and creature)
    removal_unconditional = bool(
        re.search(r"(?:destroy|exile) target (?:creature|permanent)", text)
    )

    # Rider count: bonus effects accompanying the removal.
    # +1 per present keyword; cap at 2 per the brief.
    rider_count = sum(
        1 for p in ["scry", "surveil", "draw a card", "you gain"]
        if p in text
    )
    rider_count = min(2, rider_count)

    # Restriction count: words between "target" and "creature/permanent"
    # e.g. "destroy target nonblack creature" → 1 restriction
    # e.g. "destroy target non-flying creature" → 1 restriction
    # If no qualifier match, leave at 0.
    restriction_count = 0
    m = re.search(r"(?:destroy|exile) target (.*?)(?:creature|permanent)", text)
    if m:
        between = m.group(1).strip()
        restriction_count = len(between.split()) if between else 0

    return (True, removal_instant, removal_exile, removal_unconditional,
            rider_count, restriction_count)


# ---------------------------------------------------------------------------
# ETB triggered ability detection
# Only used for creatures (feeds into creature_rate via etb_activated_bonus).
# Patterns support both modern ("enters,") and legacy ("enters the battlefield,").
# Multiple triggers stack; cap at 3.0.
# ---------------------------------------------------------------------------

_ETB_PATTERNS = [
    # Each: (regex, value)
    # Order: highest-value first so we don't need to de-dup.
    (r"when .{0,30} enters(?:\s+the battlefield)?,\s*deal \d+ damage",         2.0),
    (r"when .{0,30} enters(?:\s+the battlefield)?,\s*.{0,40}target creature gets", 1.5),
    (r"when .{0,30} enters(?:\s+the battlefield)?,\s*draw a card",              1.5),
    (r"when .{0,30} enters(?:\s+the battlefield)?,\s*create a .{0,30} token",  1.2),
    (r"when .{0,30} enters(?:\s+the battlefield)?,\s*you gain \d+ life",       0.6),
]


def _etb_bonus(oracle_text):
    """Detect ETB trigger strength. Returns float 0.0–3.0."""
    if not oracle_text:
        return 0.0
    text = oracle_text.lower()
    total = 0.0
    for pattern, value in _ETB_PATTERNS:
        if re.search(pattern, text):
            total += value
    return min(3.0, total)


# ---------------------------------------------------------------------------
# Card advantage potential
# Counts draw, recursion, and token generation effects across the full oracle text.
# Capped at 3.0 to prevent non-creature spells from scoring as pure bombs
# through ca_potential alone.
# ---------------------------------------------------------------------------

_DRAW_WORD_TO_N = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def _ca_potential(oracle_text):
    """
    Detect card advantage potential. Returns float 0.0–5.0.

    Note: "draw a card" contributes here AND potentially to ETB detection for creatures.
    This is intentional: ETB captures the trigger timing bonus, ca_potential captures
    the raw card advantage value.
    """
    if not oracle_text:
        return 0.0
    text = oracle_text.lower()
    total = 0.0

    # Draw effects: count total cards drawn across all draw phrases.
    # "draw a card" = 1 card; "draw two/three/four cards" = 2/3/4 cards.
    # Each card drawn is worth 1.4 CA; cap below applies overall.
    draw_total = len(re.findall(r"draw a card", text))
    for token in re.findall(r"draw (two|three|four|five|six|\d+) cards?", text):
        if token in _DRAW_WORD_TO_N:
            draw_total += _DRAW_WORD_TO_N[token]
        elif token.isdigit():
            draw_total += int(token)
    total += draw_total * 1.4

    # Recursion from graveyard or hand
    if re.search(r"return target .{0,30} to your hand", text):
        total += 1.6
    if re.search(r"return .{0,30} from your graveyard", text):
        total += 1.6

    # Token generation: broadly counts "create ... token[s]"
    if re.search(r"create .{0,30} tokens?", text):
        total += 1.0

    return min(5.0, total)


# ---------------------------------------------------------------------------
# Modal flexibility
# Detects choose-one / choose-two / choose-one-or-both wording.
# ---------------------------------------------------------------------------

def _modal_flex(oracle_text):
    """Detect modal choice bonus. Returns 0.0, 1.0, 1.5, or 2.0."""
    if not oracle_text:
        return 0.0
    text = oracle_text.lower()
    if "choose one or both" in text:
        return 2.0
    if "choose two" in text:
        return 1.5
    if "choose one" in text:
        return 1.0
    # "gains your choice of double strike or lifelink" — single-mode chooser
    if "your choice of" in text:
        return 1.0
    return 0.0


# ---------------------------------------------------------------------------
# Mana sink bonus
# Detects activated abilities that scale with mana investment.
# Priority-ordered: X-cost beats high-cost beats low-cost.
# A card with multiple activations gets credit for its best one (no stacking)
# to avoid inflating multi-activation artifacts.
# Cap at 2.0 per brief.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Phase 1C-A Mechanic 4: Flashback recurring value
#
# Flashback spells can be cast a second time from the graveyard.  The second
# cast is shaped like card advantage — it contributes to ca_potential.
#
# Credit scales with Flashback cost efficiency vs. the card's CMC:
#   cheap (FB cost < CMC)  → +1.0 (great value — second cast at a discount)
#   equal (FB cost == CMC) → +0.7 (reasonable — same cost, second use)
#   expensive (FB cost > CMC) → +0.4 (limited — second cast costs more)
#
# Detection: "Flashback {cost}" must appear at the start of a line to avoid
# false-positives on cards that GRANT flashback to other cards
# (e.g. "Target card gains flashback" — not this card's own flashback).
#
# Non-mana flashback costs (e.g. "Flashback—Tap three creatures") default to
# the equal-cost fallback (+0.7) per the brief.
# ---------------------------------------------------------------------------

def _parse_mana_cost_cmc(cost_str):
    """
    Parse a Scryfall-formatted mana cost string like '{2}{W}{G}' to its CMC.
    Counts generic integers, single-color pips (W/U/B/R/G/C), and hybrid pips
    (each hybrid counts as 1). X, Y, Z do not contribute.
    """
    if not cost_str:
        return 0
    total = 0
    for token in re.findall(r'\{([^}]+)\}', cost_str):
        upper = token.upper()
        if token.isdigit():
            total += int(token)
        elif upper in ('W', 'U', 'B', 'R', 'G', 'C'):
            total += 1
        elif '/' in upper:
            total += 1  # hybrid pip counts as 1 regardless of composition
        # X, Y, Z: no contribution
    return total


def _flashback_ca_bonus(oracle_text, card_cmc):
    """
    Return ca_potential bonus for a card with Flashback.
    0.0 if the card doesn't have Flashback as its own ability.
    """
    if not oracle_text:
        return 0.0

    # Guard: must appear as "Flashback" at start of a line (own ability),
    # not mid-sentence as "gains flashback" (granting it to another card).
    if not re.search(r"(?:^|\n)flashback", oracle_text, re.IGNORECASE | re.MULTILINE):
        return 0.0

    # Attempt to parse a mana-cost flashback line: "Flashback {X}{Y}..."
    m = re.search(
        r"(?:^|\n)flashback\s*(\{[^}]+\}(?:\{[^}]+\})*)",
        oracle_text,
        re.IGNORECASE | re.MULTILINE,
    )
    if not m:
        # Non-mana flashback cost (e.g. tap alt-cost): use equal-cost fallback
        return 0.7

    flashback_cmc = _parse_mana_cost_cmc(m.group(1))
    if flashback_cmc < card_cmc:
        return 1.0   # cheap: second cast is discounted
    elif flashback_cmc == card_cmc:
        return 0.7   # equal cost
    else:
        return 0.4   # expensive: second cast costs more than the first


def _mana_sink_bonus(oracle_text):
    """Detect mana sink activated abilities. Returns float 0.0–2.0."""
    if not oracle_text:
        return 0.0
    text = oracle_text.lower()

    # {X}-cost activation: highest value mana sink (scales with all available mana)
    # Pattern: "{x}" appearing before a colon on the same line
    if re.search(r'\{x\}[^:\n]*:', text):
        return 1.5  # already <= 2.0 cap

    # {2}–{9}-mana activation: meaningful sink but fixed-value
    if re.search(r'\{[2-9]\}[^:\n]*:', text):
        return 0.8

    # {1}-mana activation: minor sink
    if re.search(r'\{1\}[^:\n]*:', text):
        return 0.4

    return 0.0


# ---------------------------------------------------------------------------
# DFC field extraction
# For transform / modal_dfc layouts, use card_faces[0] for all text fields.
# CMC always comes from the top-level dict (Scryfall puts CMC at top level for DFCs).
# ---------------------------------------------------------------------------

def _extract_face_fields(scryfall_dict):
    """
    Extract card text fields from a Scryfall dict, handling DFC by using front face.

    Returns a plain dict with keys: name, mana_cost, type_line, oracle_text,
    power, toughness, loyalty. All string fields default to "" if missing.

    Raises ValueError for DFC cards with missing card_faces.
    """
    layout = scryfall_dict.get("layout", "")

    if layout in ("transform", "modal_dfc", "prepare"):
        # "prepare" is the SOS custom DFC layout (Creature // Spell format).
        # Like transform/modal_dfc, oracle_text is empty at the top level;
        # all text fields live on card_faces[0] (front face).
        faces = scryfall_dict.get("card_faces", [])
        if not faces:
            raise ValueError(f"DFC/prepare layout but card_faces is empty or missing")
        face = faces[0]
        return {
            "name":        face.get("name") or scryfall_dict.get("name") or "",
            # Scryfall sometimes puts mana_cost on the face, sometimes top-level
            "mana_cost":   face.get("mana_cost") or scryfall_dict.get("mana_cost") or "",
            "type_line":   face.get("type_line") or scryfall_dict.get("type_line") or "",
            "oracle_text": face.get("oracle_text") or "",
            "power":       face.get("power", scryfall_dict.get("power")),
            "toughness":   face.get("toughness", scryfall_dict.get("toughness")),
            "loyalty":     face.get("loyalty", scryfall_dict.get("loyalty")),
        }

    # Standard single-face card
    return {
        "name":        scryfall_dict.get("name") or "",
        "mana_cost":   scryfall_dict.get("mana_cost") or "",
        "type_line":   scryfall_dict.get("type_line") or "",
        "oracle_text": scryfall_dict.get("oracle_text") or "",
        "power":       scryfall_dict.get("power"),
        "toughness":   scryfall_dict.get("toughness"),
        "loyalty":     scryfall_dict.get("loyalty"),
    }


# ---------------------------------------------------------------------------
# Converge / Increment P/T inference (Bug B fix)
#
# Cards with Converge, Increment, or "enters with counters" mechanics have
# printed P/T = 0/0 in Scryfall. creature_rate() then computes near-zero scores
# (Wildgrowth Archaic: 0.94) even though these creatures are typically 3/3 or
# larger in actual play.
#
# Fix: when P=0, T=0, and a counter-enter mechanic is detected, override P/T to
# a 3/3 heuristic — the typical realized size in a 2-color sealed deck. This is
# deliberately coarse; a future Phase 1C pass can parse the actual counter formula
# (e.g. "X +1/+1 counters where X is the number of colors spent") for more
# precision.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Phase 1C-A Mechanic 1: Prepare bonus
#
# Prepare is a SOS DFC mechanic: the creature can cast its back-face spell once.
# This is one-shot built-in spell — shaped like card advantage.
#
# Credit: +0.6 to ca_potential for any Prepare card; +1.0 if the back face is
# "impactful" (removal, draw 2+, recursion, burn 3+, non-land tutor, or 3/3+ tokens).
# ---------------------------------------------------------------------------

def _is_impactful_back_face(back_text):
    """
    True when a Prepare back face provides meaningful non-pump value.
    Impactful = removal, recursion, draw 2+, 3+ damage burn, non-land tutor,
    or 3/3+ token creation.  Pump spells, single-draw, lifegain, and mana
    generation are filler (return False → use the smaller +0.6 bonus).
    """
    if not back_text:
        return False
    text = back_text.lower()
    return bool(
        # Removal (creature/permanent)
        re.search(r"(?:destroy|exile) target (?:\w+ )*(?:creature|permanent)", text)
        # Burn: 3+ fixed damage (Lightning Bolt, etc.)
        or re.search(r"deals? [3-9] damage", text)
        # Draw 2+ (draw two / draw three / etc., with or without trailing 's')
        or re.search(r"draws? (?:two|three|four|five|\d+) cards?", text)
        # Any return-from-graveyard (recursion to hand or battlefield)
        or re.search(r"return .{0,60} from .{0,30} graveyard", text)
        # Reanimate / cheat in: "put ... creature/card ... onto the battlefield"
        or re.search(r"put .{0,60} (?:creature|card) .{0,20} onto the battlefield", text)
        # Non-land tutor: "search your library for a/an <non-basic>"
        or re.search(r"search your library for (?:a|an) (?!basic)", text)
        # 3/3 or larger token creation
        or re.search(r"create .{0,30} [3-9]/[3-9]", text)
    )


def _detect_prepare(scryfall_dict, oracle_text):
    """
    Detect Prepare mechanic and whether the back face is impactful.

    Returns (has_prepare, back_impactful):
    - has_prepare: True if front face contains "enters prepared"
    - back_impactful: True if back face text meets impactful criteria
    """
    if not oracle_text or "enters prepared" not in oracle_text.lower():
        return False, False

    faces = scryfall_dict.get("card_faces", [])
    if len(faces) < 2:
        return True, False  # Prepare keyword present but no back face data — use base bonus

    back_text = faces[1].get("oracle_text") or ""
    return True, _is_impactful_back_face(back_text)


# ---------------------------------------------------------------------------
# Phase 1C-A Mechanic 2: Increment growth
#
# Increment creatures put +1/+1 counters on themselves as you cast spells.
# In a typical sealed game they grow to ~+2/+2 above their printed P/T by
# the mid-game.
#
# Credit: +2/+2 effective P/T for non-zero base Increment creatures at CMC 3+.
# CMC 1-2 are excluded: dividing a +2/+2 boost by CMC 2 produces unrealistic
# scores (e.g. 1/1 → 3/3 at CMC 2 = 7.6, vs real-play 3.5-4.5). Low-CMC
# Increment cards are deferred to Phase 1C-C for a separate formula.
# ---------------------------------------------------------------------------

def _has_increment(oracle_text):
    """True if oracle_text contains the Increment mechanic keyword."""
    if not oracle_text:
        return False
    return "increment" in oracle_text.lower()


# ---------------------------------------------------------------------------
# Phase 1C-A Mechanic 3 (converge helper — also used in _infer_effective_pt)
# ---------------------------------------------------------------------------

def _has_converge(oracle_text):
    """True if oracle_text contains the Converge mechanic keyword."""
    if not oracle_text:
        return False
    text = oracle_text.lower()
    return "converge" in text or "for each color of mana spent to cast" in text


def _infer_effective_pt(power, toughness, oracle_text):
    """
    For 0/0 creatures with Converge/Increment/counter-enter mechanics, return
    an inferred effective P/T of (3, 3) for scoring purposes.

    Returns (power, toughness) unchanged if:
    - Base P/T is already non-zero, OR
    - No counter-enter mechanic is detected
    """
    if power != 0 or toughness != 0:
        return power, toughness  # already has base stats — no override needed

    if not oracle_text:
        return power, toughness

    text = oracle_text.lower()
    has_counter_mechanic = (
        bool(re.search(r"enters with .{0,30}\+1/\+1 counter", text))
        or "converge" in text
        or "increment" in text
    )

    if not has_counter_mechanic:
        return power, toughness

    # Heuristic: 3/3 is a reasonable median for Converge/Increment in 2-color sealed.
    # Undershoots 5-color Converge bombs; overshoots 1-mana increment 1-drops.
    # Better than scoring as vanilla 0/0.
    return 3, 3


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_card_from_scryfall(scryfall_dict):
    """
    Map a Scryfall card dict to a populated Card object.

    Returns None (with a stderr log) for:
    - Cards with "Land" in type_line
    - Cards with "Token" in type_line
    - DFC cards with missing card_faces
    - Any card that raises an exception during field extraction

    The runner script should skip None returns.
    """
    try:
        fields = _extract_face_fields(scryfall_dict)

        name        = fields["name"]
        mana_cost   = fields["mana_cost"]
        type_line   = fields["type_line"]
        oracle_text = fields["oracle_text"]
        printed_power     = _parse_int(fields["power"])
        printed_toughness = _parse_int(fields["toughness"])
        loyalty           = _parse_float(fields["loyalty"])
        cmc               = int(scryfall_dict.get("cmc", 0))

        # Extension 1B: additional-cost CMC bump.
        # "As an additional cost to cast" (sacrifice, exile cards, etc.) is roughly
        # +1 mana equivalent in tempo/value — bump card.cmc so rate formulas see it.
        _ot_lower = oracle_text.lower() if oracle_text else ""
        if _ot_lower and "as an additional cost to cast" in _ot_lower:
            cmc += 1

        # Extension 6: cost-reduction CMC adjustments.
        # Convoke/improvise/delve let players pay less mana; adjust cmc so rate
        # formulas reflect the typical effective cost in a sealed game.
        # Heuristics: convoke -2 (tap 2 creatures), improvise -1, delve -2 (exile 2 cards).
        # Floor at 1 (free spells are modeled by the LLM override / spell_rate pattern).
        if "convoke" in _ot_lower:
            cmc = max(1, cmc - 2)
        elif "improvise" in _ot_lower:
            cmc = max(1, cmc - 1)
        elif "delve" in _ot_lower:
            cmc = max(1, cmc - 2)

        # Phase 1D-A Fix 4: Counterspell with conditional cost reduction.
        # E.g. Brush Off: "costs {1}{U} less if targeting an instant/sorcery spell."
        # Effective CMC vs instants/sorceries is ~2 mana in practice (the condition
        # covers the majority of relevant spells you want to counter in sealed).
        if "counter target spell" in _ot_lower and re.search(
            r"costs?\s*\{[^}]+\}\s*(?:\{[^}]+\}\s*)*less.{0,40}(instant|sorcery)",
            _ot_lower, re.IGNORECASE
        ):
            cmc = max(1, cmc - 2)

        # Bug B fix: infer effective P/T for 0/0 counter-enter creatures
        power, toughness = _infer_effective_pt(printed_power, printed_toughness, fields["oracle_text"])

        # Skip lands and tokens — these are never scored
        if "Land" in type_line:
            return None
        if "Token" in type_line:
            return None

        # --- Derived field computation ---

        colored_pips = _colored_pip_count(mana_cost)
        is_creature  = "Creature" in type_line

        # Phase 1C-A Mechanic 2: Increment growth
        # Increment creatures grow ~+2/+2 over a typical sealed game.
        # Gate: CMC >= 3 only. At CMC 1-2 the creature_rate formula divides by
        # such a small denominator that +2/+2 produces unrealistic scores
        # (1/1→3/3 at CMC 2 ≈ 7.6; 1/1→3/3 at CMC 1 ≈ 13+). Those cards
        # are deferred to Phase 1C-C for a denominator-aware formula.
        # Only applies to non-zero base P/T — the 0/0 case is already handled
        # by _infer_effective_pt (sets to 3/3 heuristic).
        if (is_creature
                and _has_increment(oracle_text)
                and (printed_power > 0 or printed_toughness > 0)
                and cmc >= 3):
            power += 2
            toughness += 2

        # Phase 1C-A Mechanic 3: Converge growth
        # Converge creatures enter with +1/+1 counters per color of mana spent.
        # Phase 1D-A Fix 2: reduced from +2/+2 to +1/+1. Anthony rated all 4
        # Converge creatures at 3-3.5 in SOS sealed (2-color deck); +2/+2 was
        # over-crediting the mechanic for a format where multi-color casting is
        # unreliable. The 0/0 Converge case (e.g. Wildgrowth Archaic) is handled
        # by _infer_effective_pt (sets to 3/3 — no change there).
        if (is_creature
                and _has_converge(oracle_text)
                and (printed_power > 0 or printed_toughness > 0)):
            power += 1
            toughness += 1

        # Wall detection: explicit type OR "Defender" keyword in oracle_text
        has_wall = "Wall" in type_line or "defender" in oracle_text.lower()

        # Removal detection (Instant/Sorcery only)
        (is_removal, removal_instant, removal_exile, removal_unconditional,
         removal_rider_count, removal_restriction_count) = _detect_removal(type_line, oracle_text)

        # Extension 2: counterspell detection
        # Must be an Instant with "counter target spell" in oracle_text.
        is_counterspell = (
            "Instant" in type_line
            and bool(re.search(r"counter target (?:\w+ )*spell", oracle_text, re.IGNORECASE))
        )

        # Extension 5 + Phase 7: pseudo-removal detection.
        # Original: temporary -3/-3 or larger debuffs on Instants/Sorceries.
        # Phase 7 adds: fight/bite mechanics (deals damage equal to power, or fights target).
        # Guard: `and not is_removal` prevents double-flagging; pseudo-removal scores lower.
        _pt_text = oracle_text.lower()
        is_pseudo_removal = (
            ("Instant" in type_line or "Sorcery" in type_line)
            and not is_counterspell
            and not is_removal
            and bool(
                re.search(r"target (?:\w+ )*creature gets -[3-9]/-\d+ until end of turn", _pt_text)
                or re.search(r"target (?:\w+ )*creature gets -\d+/-[3-9] until end of turn", _pt_text)
                or re.search(r"deals damage equal to its power to target (?:\w+ )*creature", _pt_text)
                or re.search(r"fights? (?:up to one )?target (?:\w+ )*creature (?:an )?(?:opponent|they) control", _pt_text)
            )
        )

        # ETB bonus: only meaningful for creatures (feeds into creature_rate).
        # Non-creature permanents with ETBs contribute through ca_potential instead.
        etb_bonus = _etb_bonus(oracle_text) if is_creature else 0.0

        ca    = _ca_potential(oracle_text)

        # Extension 6: cascade gives a bonus spell — shaped like card advantage.
        if _ot_lower and "cascade" in _ot_lower:
            ca = min(5.0, ca + 1.5)

        # Phase 1C-A Mechanic 1: Prepare — one-shot built-in spell on the creature.
        # Impactful back face (removal, draw 2+, recursion, burn 3+, tutor, 3/3+ token)
        # gets the full +1.0; filler back faces get +0.6.
        _has_prepare, _prepare_back_impactful = _detect_prepare(scryfall_dict, oracle_text)
        if _has_prepare:
            ca += 1.0 if _prepare_back_impactful else 0.6

        # Phase 1C-A Mechanic 4: Flashback — second cast from graveyard is card advantage.
        # Bonus scales with cost efficiency: cheap (+1.0), equal (+0.7), expensive (+0.4).
        ca += _flashback_ca_bonus(oracle_text, cmc)

        modal = _modal_flex(oracle_text)
        mana_sink = _mana_sink_bonus(oracle_text)

        # Build Card with weighted_evasion_score=0.0 first, then compute it.
        # compute_ability_score() needs the Card object (for card.power in trample scaling),
        # so we must construct Card before calling it.
        card = Card(
            name=name,
            cmc=cmc,
            colored_pip_count=colored_pips,
            is_creature=is_creature,
            power=power,
            toughness=toughness,
            has_wall_type=has_wall,
            is_removal=is_removal,
            removal_instant=removal_instant,
            removal_exile=removal_exile,
            removal_unconditional=removal_unconditional,
            removal_rider_count=removal_rider_count,
            removal_restriction_count=removal_restriction_count,
            etb_activated_bonus=etb_bonus,
            weighted_evasion_score=0.0,   # filled in below
            ca_potential=ca,
            modal_flex=modal,
            mana_sink_bonus=mana_sink,
            mana_cost=mana_cost,
            oracle_text=oracle_text,
            type_line=type_line,
            starting_loyalty=loyalty,
            is_counterspell=is_counterspell,
            is_pseudo_removal=is_pseudo_removal,
            # Phase 1C-C: flag drives increment_creature_bonus() in creature_rate().
            # Set for all Increment creatures; the bonus function gates on cmc <= 2
            # so CMC ≥ 3 cards (which already got +2/+2 P/T) return 0.0.
            is_increment=is_creature and _has_increment(oracle_text),
        )

        # Compute weighted_evasion_score from oracle_text, but only for creatures.
        # Non-creatures (instants, sorceries, enchantments) can have ability keywords
        # in their text describing effects on tokens or other permanents — e.g. a
        # sorcery that creates "a 3/3 token with flying" would incorrectly pick up
        # flying=1.5 as the spell's own evasion value. The calibration assumes
        # evasion=0 for non-creatures (all holdout test non-creatures are set to 0).
        if is_creature:
            card.weighted_evasion_score = compute_ability_score(card)

        return card

    except Exception as e:
        print(f"[SKIP] {scryfall_dict.get('name', '?')}: {e}", file=sys.stderr)
        return None
