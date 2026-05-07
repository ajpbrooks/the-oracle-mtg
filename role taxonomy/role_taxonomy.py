"""
The Oracle — Role-Taxonomy Classifier (v1)

Instead of scoring cards by keyword overlap, this module:
1. Defines an engine as a loop of functional ROLES (e.g., Mutagen = generate → sacrifice → place counter → amplify → payoff)
2. Classifies each candidate card into roles it can fill
3. Distinguishes MULTIPLIERS (repeated/replacement effects) from PARTICIPANTS (one-shot)
4. Scores = weighted role coverage × multiplier bonus

This is designed to be engine-agnostic: define a new EngineTemplate for any archetype.
"""

import csv
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# 1. DATA MODEL
# ---------------------------------------------------------------------------

class RoleType(Enum):
    """How a card fills a role — the critical distinction the old system missed."""
    MULTIPLIER = "multiplier"      # Replacement/triggered effect that scales with the loop
    REPEATED = "repeated"          # Can do it every turn / multiple times
    ONE_SHOT = "one_shot"          # ETB or single activation, then done
    NONE = "none"


@dataclass
class RoleMatch:
    """A card's match to a single engine role."""
    role_name: str
    role_type: RoleType
    confidence: float              # 0.0–1.0: how confident the regex match is
    evidence: str                  # The Oracle text snippet that triggered the match
    explanation: str               # Human-readable why


@dataclass
class CardClassification:
    """Full classification of a card against an engine."""
    card_name: str
    oracle_text: str
    roles: list[RoleMatch] = field(default_factory=list)
    score: float = 0.0
    tier: str = ""                 # "S" / "A" / "B" / "C" / "noise"
    flags: list[str] = field(default_factory=list)  # warnings, ambiguities

    @property
    def role_count(self) -> int:
        return len([r for r in self.roles if r.role_type != RoleType.NONE])

    @property
    def has_multiplier(self) -> bool:
        return any(r.role_type == RoleType.MULTIPLIER for r in self.roles)

    @property
    def is_ambiguous(self) -> bool:
        """Cards with only low-confidence matches need LLM review."""
        return all(r.confidence < 0.6 for r in self.roles) and len(self.roles) > 0


# ---------------------------------------------------------------------------
# 2. ENGINE TEMPLATE — Define any engine as a loop of roles + matchers
# ---------------------------------------------------------------------------

@dataclass
class RoleMatcher:
    """
    One regex-based matcher for a role. Each role can have multiple matchers
    (one for multiplier patterns, one for repeated, one for one-shot).
    """
    role_type: RoleType
    pattern: re.Pattern
    confidence: float              # Base confidence for this pattern
    explanation_template: str      # e.g., "Creates mutagen tokens on ETB"


@dataclass
class EngineRole:
    """A functional role in the engine loop."""
    name: str
    description: str
    weight: float                  # How important this role is to the engine
    matchers: list[RoleMatcher]


@dataclass
class EngineTemplate:
    """
    Complete engine definition. To add a new archetype:
    1. Define the loop description
    2. List roles with matchers
    3. Set scoring params
    """
    name: str
    loop_description: str          # Human-readable loop for documentation
    roles: list[EngineRole]
    multiplier_bonus: float = 2.5  # Score multiplier for MULTIPLIER role_type
    repeated_bonus: float = 1.5    # Score multiplier for REPEATED role_type
    multi_role_bonus: float = 1.3  # Extra per additional role filled


# ---------------------------------------------------------------------------
# 3. MUTAGEN ENGINE DEFINITION
# ---------------------------------------------------------------------------
# The loop: Generate Mutagen token → Sacrifice token (pay {1}, tap, sac)
#   → Place +1/+1 counter on creature → Amplify counter placement → Payoff

# Helper: compile with IGNORECASE and DOTALL so we match across line breaks
def _p(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE | re.DOTALL)


MUTAGEN_ENGINE = EngineTemplate(
    name="TMNT Mutagen",
    loop_description=(
        "Generate Mutagen token → Sacrifice artifact token (pay 1, tap, sac) "
        "→ Place +1/+1 counter → Amplify counter placement → Payoff from counters/size"
    ),
    roles=[
        # ----- ROLE 1: TOKEN GENERATION -----
        EngineRole(
            name="token_generation",
            description="Creates artifact tokens (especially Mutagen, but also Food, Clue, Treasure, Blood, etc.)",
            weight=1.0,
            matchers=[
                # MULTIPLIER: replacement effect that adds extra tokens
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if one or more tokens would be created.*those tokens plus"),
                    0.95,
                    "Replacement effect: adds extra tokens to every token creation"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"whenever.*create[s]?\s+(?:a|an)\s+(?:artifact|token).*create\s+(?:a|an)\s+additional"),
                    0.85,
                    "Triggered: creates additional tokens on token creation"
                ),
                # REPEATED: triggers that fire multiple times
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*(?:enters|dies|leaves|attacks|cast).*create[s]?\s+(?:a |an |.*?)(?:mutagen|artifact|treasure|food|clue|blood|token)"),
                    0.85,
                    "Triggered ability: creates tokens repeatedly on game action"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:at the beginning|during|at end).*create[s]?\s+(?:a |an |.*?)(?:token)"),
                    0.80,
                    "Recurring token creation on phase/step trigger"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*create[s]?\s+(?:a |an |.*?)(?:artifact|token)"),
                    0.70,
                    "Activated ability: creates tokens (repeatable)"
                ),
                # ONE-SHOT: ETB or single effect
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+\S+\s+enters.*create[s]?\s+(?:a |an |\d+ |X )(?:mutagen|artifact|treasure|food|clue|blood|token)"),
                    0.70,
                    "ETB: creates token(s) once"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a |an |\d+ |X )(?:mutagen|artifact|treasure|food|clue|blood)\s+token"),
                    0.50,
                    "Creates token (context unclear — may be one-shot)"
                ),
            ]
        ),

        # ----- ROLE 2: SACRIFICE OUTLET -----
        EngineRole(
            name="sacrifice_outlet",
            description="Can sacrifice artifacts/tokens/creatures for value (enables the sac step of the loop)",
            weight=0.8,
            matchers=[
                # REPEATED: free or cheap repeatable sac
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:a|an|another)\s+(?:artifact|creature|token).*:"),
                    0.80,
                    "Activated ability: repeatable sacrifice outlet"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*sacrific(?:e|es).*(?:artifact|creature|token)"),
                    0.80,
                    "Triggered: payoff whenever you sacrifice"
                ),
                # Mutagen tokens self-sacrifice, so cards that reduce activation
                # cost or untap artifacts also count
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"activated abilities of artifact.*cost.*\{1\} less"),
                    0.90,
                    "Reduces Mutagen activation cost — effectively doubles throughput"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"untap.*(?:all|each|target)\s+artifact"),
                    0.70,
                    "Untaps artifacts — could enable extra Mutagen activations"
                ),
            ]
        ),

        # ----- ROLE 3: COUNTER PLACEMENT (the direct output of the loop) -----
        EngineRole(
            name="counter_placement",
            description="Places +1/+1 counters on creatures (the core loop output)",
            weight=0.6,  # Lower weight — Mutagen itself does this, so extra sources are nice but not the bottleneck
            matchers=[
                # REPEATED
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*put.*\+1/\+1 counter.*on\s+(?:target |each |another |a )?creature"),
                    0.75,
                    "Triggered: places counters repeatedly"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*put.*\+1/\+1 counter"),
                    0.65,
                    "Activated: places counters (repeatable)"
                ),
                # ONE-SHOT: ETB counter placement — this is the trap category
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"enters.*with.*\+1/\+1 counter"),
                    0.30,  # LOW confidence — this barely helps the engine
                    "Enters with counters (one-shot, doesn't feed the loop)"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when.*enters.*put.*\+1/\+1 counter.*on\s+(?:target |it|another)"),
                    0.40,
                    "ETB: places a counter once"
                ),
            ]
        ),

        # ----- ROLE 4: COUNTER AMPLIFICATION (the key multiplier role) -----
        EngineRole(
            name="counter_amplification",
            description="Multiplies or adds extra +1/+1 counters — the true engine accelerant",
            weight=1.5,  # Highest weight — this is what separates good from great
            matchers=[
                # MULTIPLIER: replacement effects (Doubling Season, Hardened Scales, etc.)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if one or more \+1/\+1 counters would be (?:put|placed).*(?:that many plus one|twice that many|double that|an additional)"),
                    0.95,
                    "Replacement effect: amplifies every counter placement"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:double|twice).*(?:the number of|all).*(?:\+1/\+1 )?counters"),
                    0.90,
                    "Doubles counters"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:that many plus one|an additional) \+1/\+1 counter"),
                    0.90,
                    "Adds extra counters on each placement"
                ),
                # Proliferate is a special case — repeated counter amplification
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"proliferate"),
                    0.65,
                    "Proliferate: incremental counter amplification"
                ),
            ]
        ),

        # ----- ROLE 5: PAYOFF FROM COUNTERS/SIZE -----
        EngineRole(
            name="counter_payoff",
            description="Converts +1/+1 counters or large creatures into value beyond combat damage",
            weight=1.0,
            matchers=[
                # MULTIPLIER: scales with counter count
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"double all damage.*(?:creatures|creature).*(?:with|that have).*counter"),
                    0.90,
                    "Doubles damage from creatures with counters"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:creatures|each creature).*with.*\+1/\+1 counter.*(?:gain|have|get).*(?:trample|flying|menace|lifelink|deathtouch|indestructible|ward|hexproof)"),
                    0.80,
                    "Grants keywords to creatures with counters"
                ),
                # REPEATED: triggered payoff
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*\+1/\+1 counter.*(?:is put|is placed|are put|are placed).*(?:draw|deal|create|gain|lose)"),
                    0.85,
                    "Triggered: converts counter placement into card draw/damage/tokens"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"remove.*\+1/\+1 counter.*:.*(?:draw|deal|destroy|exile|create)"),
                    0.75,
                    "Activated: converts counters to value (repeatable)"
                ),
            ]
        ),

        # ----- ROLE 6: ARTIFACT SYNERGY (Mutagen tokens are artifacts) -----
        EngineRole(
            name="artifact_synergy",
            description="Benefits from artifacts entering/existing — Mutagen tokens trigger these",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*(?:a|an) artifact.*(?:enters|is put|is sacrificed|leaves).*(?:draw|deal|create|put|gain|scry)"),
                    0.80,
                    "Triggered: payoff whenever artifacts enter/leave"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"affinity for artifacts"),
                    0.60,
                    "Affinity: cost reduced by artifact count"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:for each|equal to).*(?:the number of|artifacts you control)"),
                    0.50,
                    "Counts artifacts for scaling effect"
                ),
            ]
        ),
    ],
    multiplier_bonus=2.5,
    repeated_bonus=1.5,
    multi_role_bonus=1.3,
)


# ---------------------------------------------------------------------------
# 4. CLASSIFIER
# ---------------------------------------------------------------------------

def classify_card(
    name: str,
    oracle_text: str,
    type_line: str,
    engine: EngineTemplate,
) -> CardClassification:
    """
    Classify a single card against an engine template.
    Returns all matched roles with types and confidence.
    """
    if not oracle_text:
        return CardClassification(card_name=name, oracle_text="", flags=["no_oracle_text"])

    result = CardClassification(card_name=name, oracle_text=oracle_text)
    text = oracle_text.replace("\n", " | ")

    for role in engine.roles:
        best_match: Optional[RoleMatch] = None

        for matcher in role.matchers:
            m = matcher.pattern.search(text)
            if m:
                candidate = RoleMatch(
                    role_name=role.name,
                    role_type=matcher.role_type,
                    confidence=matcher.confidence,
                    evidence=m.group(0)[:120],
                    explanation=matcher.explanation_template,
                )
                # Keep the best match per role: prefer MULTIPLIER > REPEATED > ONE_SHOT,
                # then higher confidence
                if best_match is None or _match_priority(candidate) > _match_priority(best_match):
                    best_match = candidate

        if best_match:
            result.roles.append(best_match)

    # --- Scoring ---
    result.score = _compute_score(result, engine)
    result.tier = _assign_tier(result.score)

    # --- Flag ambiguous cards for LLM review ---
    if result.is_ambiguous:
        result.flags.append("ambiguous — recommend LLM review")

    return result


def _match_priority(match: RoleMatch) -> tuple:
    """Higher = better. Prefer multiplier, then repeated, then higher confidence."""
    type_order = {RoleType.MULTIPLIER: 3, RoleType.REPEATED: 2, RoleType.ONE_SHOT: 1, RoleType.NONE: 0}
    return (type_order[match.role_type], match.confidence)


def _compute_score(classification: CardClassification, engine: EngineTemplate) -> float:
    """
    Score = sum over matched roles of (role_weight × type_bonus × confidence)
            × multi-role bonus if filling 2+ roles.
    """
    if not classification.roles:
        return 0.0

    role_scores = []
    for match in classification.roles:
        role_def = next((r for r in engine.roles if r.name == match.role_name), None)
        if not role_def:
            continue

        type_bonus = {
            RoleType.MULTIPLIER: engine.multiplier_bonus,
            RoleType.REPEATED: engine.repeated_bonus,
            RoleType.ONE_SHOT: 1.0,
            RoleType.NONE: 0.0,
        }[match.role_type]

        role_scores.append(role_def.weight * type_bonus * match.confidence)

    total = sum(role_scores)

    # Multi-role bonus: filling multiple roles in the loop is very valuable
    roles_filled = len([r for r in classification.roles if r.role_type != RoleType.NONE])
    if roles_filled >= 2:
        total *= engine.multi_role_bonus ** (roles_filled - 1)

    return round(total, 3)


def _assign_tier(score: float) -> str:
    """Band-based tiers. Thresholds tuned to Mutagen engine — adjust per engine."""
    if score >= 4.0:
        return "S"
    elif score >= 2.5:
        return "A"
    elif score >= 1.2:
        return "B"
    elif score >= 0.3:
        return "C"
    else:
        return "noise"


# ---------------------------------------------------------------------------
# 5. BATCH RUNNER — Load cards, classify, rank
# ---------------------------------------------------------------------------

def load_cards_from_csv(path: str) -> list[dict]:
    """Load TMNT card data from CSV."""
    cards = []
    with open(path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cards.append(row)
    return cards


def load_cards_from_json(path: str, max_cards: int = 0) -> list[dict]:
    """Load Scryfall JSON (oracle_cards or default_cards)."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if max_cards > 0:
        data = data[:max_cards]
    return data


def classify_batch(
    cards: list[dict],
    engine: EngineTemplate,
    min_tier: str = "C",
    name_key: str = "name",
    oracle_key: str = "oracle_text",
    type_key: str = "type_line",
) -> list[CardClassification]:
    """
    Classify a batch of cards. Returns only those at or above min_tier, sorted by score desc.
    """
    tier_order = {"S": 4, "A": 3, "B": 2, "C": 1, "noise": 0}
    min_rank = tier_order.get(min_tier, 0)

    results = []
    for card in cards:
        name = card.get(name_key, "Unknown")
        oracle = card.get(oracle_key) or ""
        tl = card.get(type_key) or ""
        c = classify_card(name, oracle, tl, engine)
        if tier_order.get(c.tier, 0) >= min_rank:
            results.append(c)

    results.sort(key=lambda x: x.score, reverse=True)
    return results


def print_results(results: list[CardClassification], top_n: int = 30):
    """Pretty-print top results."""
    print(f"\n{'='*90}")
    print(f"{'RANK':<5} {'TIER':<5} {'SCORE':<8} {'ROLES':<6} {'MULT':<5} {'CARD NAME':<40} {'FLAGS'}")
    print(f"{'='*90}")
    for i, c in enumerate(results[:top_n], 1):
        roles_str = str(c.role_count)
        mult_str = "YES" if c.has_multiplier else ""
        flags_str = ", ".join(c.flags) if c.flags else ""
        print(f"{i:<5} {c.tier:<5} {c.score:<8.2f} {roles_str:<6} {mult_str:<5} {c.card_name:<40} {flags_str}")

    # Detail view for top 10
    print(f"\n{'='*90}")
    print("DETAIL — TOP 10")
    print(f"{'='*90}")
    for c in results[:10]:
        print(f"\n  {c.card_name} [{c.tier}] — Score: {c.score:.2f}")
        for r in c.roles:
            print(f"    → {r.role_name} ({r.role_type.value}, conf={r.confidence:.2f})")
            print(f"      {r.explanation}")
            print(f"      Evidence: \"{r.evidence}\"")
        if c.flags:
            print(f"    ⚠ Flags: {', '.join(c.flags)}")


# ---------------------------------------------------------------------------
# 6. MAIN — Run against TMNT CSV
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    csv_path = sys.argv[1] if len(sys.argv) > 1 else "/mnt/project/tmnt_cards.csv"

    print(f"Loading cards from {csv_path}...")
    cards = load_cards_from_csv(csv_path)
    print(f"Loaded {len(cards)} cards.")

    print(f"\nClassifying against engine: {MUTAGEN_ENGINE.name}")
    print(f"Loop: {MUTAGEN_ENGINE.loop_description}\n")

    results = classify_batch(cards, MUTAGEN_ENGINE, min_tier="C")
    print_results(results, top_n=30)

    # Summary stats
    tier_counts = {}
    for r in results:
        tier_counts[r.tier] = tier_counts.get(r.tier, 0) + 1
    print(f"\n\nTier distribution: {tier_counts}")
    ambiguous = [r for r in results if r.is_ambiguous]
    print(f"Ambiguous (need LLM review): {len(ambiguous)} cards")
    if ambiguous:
        for a in ambiguous[:10]:
            print(f"  - {a.card_name} (score={a.score:.2f})")