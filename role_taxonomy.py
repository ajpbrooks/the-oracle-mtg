"""
The Oracle — Role-Taxonomy Classifier (v2)

Enhancements over v1:
- Implicit event layer: detects synergy with side-effects the engine produces
  (e.g., Mutagen sac = artifact leaves battlefield -> triggers "whenever a
  permanent leaves")
- Creature type matching: tribal synergies (e.g., "whenever a Mutant enters")
- Reminder text stripping (bug #1 fix)
- Tightened counter_amplification regex (bug #2 fix - Raphael false positive)
- NaN-safe oracle text handling
- Nested paren stripping for complex reminder text

Architecture unchanged: define an EngineTemplate, call classify_batch().
"""

import csv
import json
import re
from dataclasses import dataclass, field
from enum import Enum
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
    confidence: float              # 0.0-1.0: how confident the regex match is
    evidence: str                  # The Oracle text snippet that triggered the match
    explanation: str               # Human-readable why


@dataclass
class CardClassification:
    """Full classification of a card against an engine."""
    card_name: str
    oracle_text: str
    type_line: str = ""
    roles: list[RoleMatch] = field(default_factory=list)
    implicit_event_matches: list[RoleMatch] = field(default_factory=list)
    tribal_matches: list[RoleMatch] = field(default_factory=list)
    score: float = 0.0
    tier: str = ""                 # "S" / "A" / "B" / "C" / "noise"
    flags: list[str] = field(default_factory=list)

    @property
    def role_count(self) -> int:
        """Distinct roles filled (not total matches -- that would be misleading)."""
        return len({r.role_name for r in self.roles if r.role_type != RoleType.NONE})

    @property
    def has_multiplier(self) -> bool:
        return any(r.role_type == RoleType.MULTIPLIER for r in self.roles)

    @property
    def is_ambiguous(self) -> bool:
        """Cards with only low-confidence matches need LLM review."""
        all_m = self.roles + self.implicit_event_matches + self.tribal_matches
        return all(r.confidence < 0.6 for r in all_m) and len(all_m) > 0

    @property
    def all_matches(self) -> list[RoleMatch]:
        """Every match across all layers — used for display and debugging."""
        return self.roles + self.implicit_event_matches + self.tribal_matches


# ---------------------------------------------------------------------------
# 2. ENGINE TEMPLATE — Roles + Implicit Events + Tribal
# ---------------------------------------------------------------------------

@dataclass
class RoleMatcher:
    """One regex-based matcher for a role, implicit event, or tribal trigger."""
    role_type: RoleType
    pattern: re.Pattern
    confidence: float
    explanation_template: str


@dataclass
class EngineRole:
    """A functional role in the engine loop."""
    name: str
    description: str
    weight: float
    matchers: list[RoleMatcher]
    # Override the default B+ cardinality floor for roles in genuinely small MTG
    # design spaces (e.g. ETB doublers, mill amplifiers). Set min_pool=5–10 only
    # after manual validation against Scryfall. Health report derives FAIL floor
    # as min_pool // 3 so regressions are still caught.
    min_pool: int = 30


@dataclass
class ImplicitEvent:
    """
    A side-effect the engine produces every loop cycle. Cards that trigger
    off these events have real synergy even if they don't fill a primary role.

    Example: Mutagen loop sacrifices an artifact every cycle. A card that says
    "whenever an artifact leaves the battlefield, draw a card" triggers off
    that implicit event -- it doesn't generate tokens, place counters, or
    amplify, but it draws cards for free every loop cycle.
    """
    name: str
    description: str
    weight: float                  # How reliably the engine produces this event
    matchers: list[RoleMatcher]


@dataclass
class TribalSynergy:
    """
    Creature type-based synergy definition. The engine specifies which creature
    types matter. Two-sided matching:
    - "type_caring" matchers: card's Oracle text references the creature type
    - "type_being" check: card's type_line contains a relevant type
    """
    relevant_types: list[str]      # e.g., ["Mutant", "Turtle", "Ninja"]
    weight: float
    matchers: list[RoleMatcher]    # Patterns that care about these types


@dataclass
class EngineTemplate:
    """
    Complete engine definition. To add a new archetype:
    1. Define loop_description and roles (primary synergy detection)
    2. Define implicit_events (side-effect synergy -- the "second layer")
    3. Define tribal (creature type synergy)
    4. Declare escalation_markers (regex patterns where the LLM should take over
       because our regex layer is historically weak -- per-engine because a
       Storm escalation profile looks nothing like a Mutagen one)
    5. Tune scoring params and tier thresholds

    For set-specific archetypes also set:
      - set_tag: short identifier for the set (e.g. "TMNT"). Used to group
        engines by set in the UI and for future per-set filtering.
      - preferred_colors: list of MTG color initials this archetype naturally
        plays in (e.g. ["W","B"] for W/B Ninjas). Used by the auto-detect
        pre-screener to boost fit score when the pool's dominant colors match.
        Leave None for generic archetypes that can appear in any color pair.

    Adding a new set: create engines here following the TMNT block as a template,
    set set_tag="<SET>" and preferred_colors=[...] on each, then add to ALL_ENGINES.
    """
    name: str
    loop_description: str
    roles: list[EngineRole]
    implicit_events: list[ImplicitEvent] = field(default_factory=list)
    tribal: Optional[TribalSynergy] = None

    # Set provenance — None for generic archetypes, short set name for set-specific ones
    set_tag: Optional[str] = None
    # Expected color pair for this archetype (MTG color initials). Used by
    # auto-detect pre-screener to bias toward pool-matching color pairs.
    preferred_colors: Optional[list[str]] = None

    # Hybrid-classifier escalation: when the regex layer scores 0 AND one of
    # these patterns hits the oracle text, the hybrid classifier escalates to
    # the LLM. Each engine owns its own list -- this is the one piece of
    # "which templates do we know our regexes miss" knowledge, and it is
    # engine-specific by nature.
    escalation_markers: list[re.Pattern] = field(default_factory=list)

    # Tier thresholds -- per-engine because role weights can drive very
    # different score distributions across archetypes. Ordered high-to-low:
    # (S_min, A_min, B_min, C_min). Anything below C_min is "noise".
    tier_thresholds: tuple[float, float, float, float] = (4.0, 2.5, 1.2, 0.3)

    # Scoring knobs
    multiplier_bonus: float = 2.5
    repeated_bonus: float = 1.5
    multi_role_bonus: float = 1.3  # Applied per additional DISTINCT role beyond the first
    implicit_event_weight: float = 0.6   # Implicit events worth less than primary roles
    tribal_caring_weight: float = 0.5    # "Whenever a Mutant enters" type triggers
    tribal_being_bonus: float = 0.2      # Flat bonus for being a relevant creature type

    # Fix #3: diminishing-returns decay when multiple matches fall within the
    # same role. The strongest match gets 100% weight, second gets decay^1,
    # third gets decay^2, and so on. 0.6 = moderately steep; raises 2-hit
    # Chatterfang ~60% over 1-hit while keeping 5-hit cards bounded.
    per_role_rank_decay: float = 0.6

    # --- Archetype-membership precision (Stage 2 over-fire guard, 2026-06-25) -----------
    # General mechanism for engines whose "fuel" roles match generic-good cards
    # (removal, set-wide mechanics) that any colour pair owns, which makes the
    # Stage 2 archetype premium degenerate into a quality echo. Default values
    # disable both levers, so engines that do NOT declare them behave exactly as
    # before (no regression). Consumed by stage2_archetype_selector
    # (tag_archetypes = L1, _archetype_premium = L2). See
    # stage2_silverquill_overfire_fix_code_kickoff.md.
    #
    #   payoff_roles            -- role names that signal genuine archetype identity
    #                              (the distinctive payoff). A card that fires one of
    #                              these is "payoff-anchored".
    #   fuel_payoff_threshold   -- L1: generic-fuel tags (any tag NOT payoff-anchored)
    #                              count as archetype membership only if the pool holds
    #                              >= this many payoff-anchored cards. 0 disables L1.
    #   fuel_distinctiveness_weight -- L2: weight a non-payoff (fuel) tagged card gets in
    #                              the archetype premium (payoff-anchored = 1.0). 1.0
    #                              disables L2; <1.0 down-weights breadth-of-fuel so it
    #                              can neither saturate depth nor echo avg_top23.
    payoff_roles: list[str] = field(default_factory=list)
    fuel_payoff_threshold: int = 0
    fuel_distinctiveness_weight: float = 1.0


# ---------------------------------------------------------------------------
# 3. MUTAGEN ENGINE DEFINITION
# ---------------------------------------------------------------------------

def _p(pattern: str) -> re.Pattern:
    """Compile regex with IGNORECASE and DOTALL."""
    return re.compile(pattern, re.IGNORECASE | re.DOTALL)


MUTAGEN_ENGINE = EngineTemplate(
    name="TMNT Mutagen",
    set_tag="TMNT",
    preferred_colors=["G", "U"],  # G/U: growth/mutation/proliferate
    loop_description=(
        "Generate Mutagen token -> Sacrifice artifact token (pay 1, tap, sac) "
        "-> Place +1/+1 counter -> Amplify counter placement -> Payoff from counters/size"
    ),

    # ==================== PRIMARY ROLES ====================
    roles=[
        # ----- ROLE 1: TOKEN GENERATION -----
        EngineRole(
            name="token_generation",
            description="Creates artifact tokens (especially Mutagen, but also Food, Clue, Treasure, Blood, etc.)",
            weight=0.3,  # enabler-bleed fix: was 1.0; solo score now caps at ~0.43 (C tier)
            matchers=[
                # MULTIPLIER: replacement effect that adds extra tokens
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if one or more tokens would be created.*those tokens plus"),
                    0.95,
                    "Replacement effect: adds extra tokens to every token creation"
                ),
                # Fix #3 calibration: Doubling Season / Parallel Lives /
                # Anointed Procession use "twice that many" phrasing, not
                # "those tokens plus". Previously scored 0 -- now MULTIPLIER.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if an effect would create one or more tokens.*(?:twice that many|double that many)"),
                    0.95,
                    "Replacement effect: doubles every token created"
                ),
                # Academy Manufactor: "If you would create a Clue, Food,
                # or Treasure token, instead create one of each." This is
                # a tri-token multiplier on any artifact-token creation,
                # directly relevant to the Mutagen artifact-token loop.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if you would create a.*token,\s*instead create one of each"),
                    0.90,
                    "Replacement effect: triples artifact-token output (Clue/Food/Treasure et al)"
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
                # Create-token bare clause. Raised to 0.60 so single-matcher
                # cards don't flag is_ambiguous and escalate to LLM. Pattern
                # is narrow enough (explicit artifact-token types) that it's
                # reliable signal; low-conf was flooding the ambiguous path.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a |an |\d+ |X )(?:mutagen|artifact|treasure|food|clue|blood)\s+token"),
                    0.60,
                    "Creates an explicit artifact-token type"
                ),
                # Goldvein Hydra et al: "When this creature dies, create..."
                # -- a death trigger that fires once on this card's death.
                # Distinct from the "whenever" REPEATED matcher above.
                # Note: [^|.]*? (not \S+) lets "when this creature dies"
                # match where \S+ would only span one token.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^|.]*?\b(?:dies|leaves the battlefield)\b.*?create[s]?\s+(?:a |an |\d+ |X |a number of )"),
                    0.65,
                    "Death/leave trigger: creates token(s) on this card's death"
                ),
                # Keyword actions that create tokens
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*\binvestigate\b"),
                    0.80,
                    "Triggered investigate: creates Clue tokens repeatedly"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*\binvestigate\b"),
                    0.70,
                    "Activated investigate: creates Clue tokens (repeatable)"
                ),
                # Investigate keyword bare — legitimate token creation.
                # Raised to 0.60 to exit the is_ambiguous flood.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\binvestigate\b"),
                    0.60,
                    "Investigate (creates Clue artifact token)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*\bpopulate\b"),
                    0.75,
                    "Triggered populate: copies a creature token"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bpopulate\b"),
                    0.60,
                    "Populate (copies a creature token you control)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*\bmanifest\s+(?:dread|\w+)?"),
                    0.70,
                    "Triggered manifest: creates face-down creature tokens"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bmanifest\b"),
                    0.60,
                    "Manifest (creates face-down creature)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bfabricate\s+\d"),
                    0.75,
                    "Fabricate: creates Servo tokens (or +1/+1 counters) on ETB"
                ),
            ]
        ),

        # ----- ROLE 2: SACRIFICE OUTLET -----
        EngineRole(
            name="sacrifice_outlet",
            description="Can sacrifice artifacts/tokens/creatures for value (enables the sac step of the loop)",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:a|an|another)\s+(?:artifact|creature|token).*?:"),
                    0.80,
                    "Activated ability: repeatable sacrifice outlet"
                ),
                # Fix #3 calibration: "Sacrifice two Treasures:" /
                # "Sacrifice three Squirrels:" on Olivia/Chatterfang type
                # cards. Requires plural noun + colon for activated context.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:two|three|four|five|\d+|x)\s+\w+s\s*:"),
                    0.75,
                    "Activated ability: sacrifice multiple (repeatable outlet)"
                ),
                # "Sacrifice a Goblin:" / "Sacrifice a Clue:" -- specific
                # token/creature type being sacked, distinct from the
                # generic artifact/creature/token matcher above.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:a|an)\s+\w+\s*:"),
                    0.65,
                    "Activated ability: sacrifice specific type (repeatable outlet)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*sacrific(?:e|es).*?(?:artifact|creature|token)"),
                    0.80,
                    "Triggered: payoff whenever you sacrifice"
                ),
                # Mutagen tokens self-sacrifice, so cost reducers count
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"activated abilities of artifact.*cost.*\{1\} less"),
                    0.90,
                    "Reduces Mutagen activation cost -- effectively doubles throughput"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"untap.*(?:all|each|target)\s+artifact"),
                    0.70,
                    "Untaps artifacts -- could enable extra Mutagen activations"
                ),
            ]
        ),

        # ----- ROLE 3: COUNTER PLACEMENT -----
        EngineRole(
            name="counter_placement",
            description="Places +1/+1 counters on creatures (the core loop output)",
            weight=0.6,
            matchers=[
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
                # Enters-with-counters is weak Mutagen signal (doesn't feed
                # the loop), but we still want to mark it. Raised to 0.60 so
                # single-matcher cards don't flood ambiguous escalation.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"enters.*with.*\+1/\+1 counter"),
                    0.60,
                    "Enters with counters (weak, but legitimate counter signal)"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when.*enters.*put.*\+1/\+1 counter.*on\s+(?:target |it|another)"),
                    0.60,
                    "ETB: places a counter once"
                ),
                # Keyword actions that place +1/+1 counters
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*\bamass\s+\w+\s*\d"),
                    0.80,
                    "Triggered amass: grows Army with +1/+1 counters repeatedly"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bamass\s+\w+\s*\d"),
                    0.60,
                    "Amass (puts +1/+1 counters on an Army)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*\badapt\s+\d"),
                    0.75,
                    "Activated adapt: places +1/+1 counters (repeatable)"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\badapt\s+\d"),
                    0.60,
                    "Adapt (puts +1/+1 counters if it has none)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*\bmonstrosity\s+\d"),
                    0.70,
                    "Activated monstrosity: places +1/+1 counters"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bmonstrosity\s+\d"),
                    0.60,
                    "Monstrosity (puts +1/+1 counters once)"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bfabricate\s+\d"),
                    0.60,
                    "Fabricate (chooses +1/+1 counters or Servo tokens on ETB)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*\bbolster\s+\d"),
                    0.75,
                    "Triggered bolster: places +1/+1 counters on weakest creature"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bbolster\s+\d"),
                    0.60,
                    "Bolster (puts +1/+1 counters on weakest creature)"
                ),
                # Modular N (Zabaz, Arcbound Ravager, etc): enters with
                # +1/+1 counters AND puts them on another artifact when it
                # dies. Counts as a repeatable placement source.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bmodular\s+\d"),
                    0.65,
                    "Modular (dies -> puts +1/+1 counters on target artifact creature)"
                ),
            ]
        ),

        # ----- ROLE 4: COUNTER AMPLIFICATION -----
        EngineRole(
            name="counter_amplification",
            description="Multiplies or adds extra +1/+1 counters -- the true engine accelerant",
            weight=1.5,
            matchers=[
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if one or more \+1/\+1 counters would be (?:put|placed).*(?:that many plus one|twice that many|double that|an additional)"),
                    0.95,
                    "Replacement effect: amplifies every counter placement"
                ),
                # Fix #3 calibration: Doubling Season -- "if an effect
                # would put one or more counters on a permanent you
                # control, it puts twice that many of those counters".
                # Generic "counters" (not just +1/+1) is a broad but
                # correct multiplier for any counter-based engine,
                # including the Mutagen +1/+1 loop.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if an effect would put one or more counters.*(?:twice that many|double that many|that many plus)"),
                    0.95,
                    "Replacement effect: doubles every counter placed on your permanents"
                ),
                # Zabaz, the Glimmerwasp: "If a modular triggered ability
                # would put one or more +1/+1 counters...that many plus one".
                # The prefix isn't "if one or more" so the first matcher
                # misses; this catches it.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"would put one or more \+1/\+1 counters.*?that many plus one"),
                    0.90,
                    "Modular-style replacement: adds an extra +1/+1 counter to placements"
                ),
                # Bug #2 fix: tightened to require "the number of" directly before
                # "counters" so "Double all damage...with counters" doesn't match.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:double|twice)\s+(?:the number of)\s+(?:\+1/\+1 )?counters"),
                    0.90,
                    "Doubles counters"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:that many plus one|an additional) \+1/\+1 counter"),
                    0.90,
                    "Adds extra counters on each placement"
                ),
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

        # ----- ROLE 6: ARTIFACT SYNERGY -----
        EngineRole(
            name="artifact_synergy",
            description="Benefits from artifacts entering/existing -- Mutagen tokens trigger these",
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
                # Scales with artifact count. Original pattern was
                # "(?:for each|equal to).*(?:the number of|artifacts you control)"
                # which matched "equal to the number of creatures/lands/anything"
                # because the two anchors didn't both require artifact context.
                # Tightened: require "artifact" somewhere in the bridge between
                # the scaling anchor and the terminating clause.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:for each|equal to\s+(?:twice\s+)?the\s+number\s+of)\s+(?:\w+\s+){0,3}artifacts?(?:\s+you\s+control)?"),
                    0.60,
                    "Counts artifacts for scaling effect (artifact-anchored)"
                ),
            ]
        ),
    ],

    # ==================== IMPLICIT EVENTS ====================
    # These are game events the Mutagen loop PRODUCES as side-effects every
    # cycle. Cards that trigger off these events have real synergy even if
    # they don't fill a primary role.
    #
    # Each Mutagen cycle produces:
    #   1. Artifact token enters the battlefield
    #   2. You sacrifice an artifact (pay {1}, tap, sac)
    #   3. An artifact leaves the battlefield (consequence of sac)
    #   4. A +1/+1 counter is placed on a creature
    #   5. A creature's power/toughness increases
    implicit_events=[
        ImplicitEvent(
            name="artifact_leaves_bf",
            description="Mutagen sacrifice means an artifact leaves the battlefield every cycle",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*(?:an|another|a nontoken)?\s*(?:artifact|permanent).*leaves the battlefield"),
                    0.75,
                    "Triggers when artifacts/permanents leave -- Mutagen sac fires this"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*(?:an|another|a nontoken)?\s*(?:artifact|permanent).*(?:is put into|goes to).*graveyard from the battlefield"),
                    0.70,
                    "Triggers when artifacts go to graveyard -- Mutagen sac fires this"
                ),
            ]
        ),
        ImplicitEvent(
            name="artifact_etb",
            description="Mutagen token creation means an artifact enters the battlefield",
            weight=0.6,
            matchers=[
                # Post-2022 templating: "Whenever an artifact [you control] enters"
                # (bare "enters" implicitly means "the battlefield"). Also catches
                # "another artifact", "a nontoken artifact", etc.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"(?:an|another|a\s+nontoken)\s+artifact\b"
                        r"[^.]*?\benters\b"
                    ),
                    0.75,
                    "Triggers when an artifact enters -- Mutagen tokens fire this"
                ),
                # Legacy templating: "enters the battlefield" suffix (pre-2022)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"(?:an|another|a\s+nontoken)\s+artifact\b"
                        r"[^.]*?enters\s+the\s+battlefield"
                    ),
                    0.70,
                    "Triggers on artifact ETB (legacy templating)"
                ),
                # "A token" variant -- treasure, clue, food all fire Mutagen ETB too
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"\b(?:a|another)\s+(?:treasure|clue|food|blood|token)\b"
                        r"[^.]*?\benters\b"
                    ),
                    0.65,
                    "Triggers when a treasure/clue/food/token enters"
                ),
            ]
        ),
        ImplicitEvent(
            name="sacrifice_trigger",
            description="The sac step means 'whenever you sacrifice' triggers fire",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever you sacrifice.*(?:a permanent|an artifact|a creature|a token)"),
                    0.75,
                    "Triggers on any sacrifice -- Mutagen activation fires this"
                ),
            ]
        ),
        ImplicitEvent(
            name="creature_grows",
            description="Counters make creatures bigger -- power/toughness triggers fire",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever.*creature.*(?:power|toughness).*(?:change|increase|become|greater)"),
                    0.60,
                    "Triggers when creature stats change -- counters cause this"
                ),
            ]
        ),
    ],

    # ==================== TRIBAL SYNERGY ====================
    # TMNT set cares heavily about Mutant, Turtle, and Ninja types.
    tribal=TribalSynergy(
        relevant_types=["Mutant", "Turtle", "Ninja"],
        weight=0.5,
        matchers=[
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"whenever.*(?:a|another)\s+(?:mutant|turtle|ninja).*(?:enters|dies|attacks|deals)"),
                0.80,
                "Tribal trigger: cares about Mutant/Turtle/Ninja entering/acting"
            ),
            RoleMatcher(
                RoleType.MULTIPLIER,
                _p(r"(?:other\s+)?(?:mutant|turtle|ninja)s?\s+(?:you control\s+)?(?:get|gain|have)\s+\+"),
                0.75,
                "Tribal lord: buffs Mutants/Turtles/Ninjas"
            ),
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"(?:each|all|other)\s+(?:mutant|turtle|ninja)"),
                0.60,
                "References Mutants/Turtles/Ninjas broadly"
            ),
            RoleMatcher(
                RoleType.ONE_SHOT,
                _p(r"target\s+(?:mutant|turtle|ninja)"),
                0.50,
                "Targets a specific Mutant/Turtle/Ninja"
            ),
        ]
    ),

    # Escalation markers — when regex scores 0 AND one of these hits,
    # send the card to the LLM. Templates our regex layer historically
    # misses for token-doubler / replacement-effect patterns.
    #
    # CRITICAL: markers must be narrow enough that they signal Mutagen-
    # relevant content. Prior versions used "\\bif ... would\\b" and
    # "\\binstead (create|put|of)\\b" which matched fundamental Magic
    # templating (every replacement effect, every "exile instead of"
    # counterspell clause) and produced 251 false-positive escalations.
    # These are now anchored to token/counter/artifact/creature context.
    escalation_markers=[
        # Replacement effects on TOKEN creation specifically
        _p(r"\bif\s+(?:an\s+effect\s+)?(?:you\s+)?would\s+create\s+(?:one\s+or\s+more\s+)?(?:tokens?|a\s+(?:\w+\s+)*token)"),
        # Replacement effects on COUNTER placement specifically
        _p(r"\bif\s+(?:an\s+effect\s+)?(?:you\s+)?would\s+put\s+(?:one\s+or\s+more\s+)?(?:\+1/\+1\s+)?counters?"),
        # Numeric-doubling phrases — already narrow
        _p(r"\btwice\s+that\s+many\b"),
        _p(r"\bdouble\s+that\b"),
        _p(r"\bthat\s+many\s+plus\s+one\b"),
        # "Instead, create [token]" — narrow form, excludes generic "instead of"
        _p(r"\binstead\s+create\s+(?:a|an|\d|one|two|that|those|one\s+of\s+each)"),
        # "Plus one/an additional" — only when paired with counter/token context
        _p(r"\bplus\s+(?:one|an?\s+additional)\s+(?:\+1/\+1\s+counter|token|artifact)"),
    ],

    # Tier thresholds — Mutagen-calibrated. Re-tune per engine.
    tier_thresholds=(4.0, 2.5, 1.2, 0.3),

    # Scoring params
    multiplier_bonus=2.5,
    repeated_bonus=1.5,
    multi_role_bonus=1.3,
    implicit_event_weight=0.6,
    tribal_caring_weight=0.5,
    tribal_being_bonus=0.2,
)


# ---------------------------------------------------------------------------
# 3b. LANDFALL ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# Loop: Play extra lands → trigger landfall payoffs → generate tokens /
# counters / damage / lifegain → ramp into more land drops → repeat.
#
# The engine rewards decks that can play 2-3+ lands per turn and convert
# each land drop into incremental value. Fetchlands and land bounce effects
# multiply triggers per turn.

LANDFALL_ENGINE = EngineTemplate(
    name="Landfall",
    loop_description=(
        "Play extra lands per turn -> trigger landfall abilities -> "
        "generate tokens / counters / damage / lifegain -> ramp further -> "
        "repeat with bounce lands or fetchlands for extra triggers"
    ),

    roles=[
        # ----- ROLE 1: LANDFALL PAYOFF -----
        EngineRole(
            name="landfall_payoff",
            description="Has a triggered ability that fires when a land enters the battlefield",
            weight=1.2,
            matchers=[
                # Explicit "Landfall" keyword
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\blandfall\b\s*(?:—|-)"),
                    0.90,
                    "Has Landfall keyword ability"
                ),
                # "Whenever a land enters the battlefield under your control"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+land\s+(?:card\s+)?enters\s+the\s+battlefield\s+under\s+your\s+control"),
                    0.90,
                    "Triggers whenever a land enters under your control"
                ),
                # Shorter form: "whenever a land enters the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+land\s+(?:card\s+)?enters\s+the\s+battlefield"),
                    0.85,
                    "Triggers whenever a land enters the battlefield"
                ),
                # "Whenever you play a land"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+play\s+a\s+land"),
                    0.85,
                    "Triggers whenever you play a land"
                ),
                # "Whenever a Desert enters" (desert-fall subtheme)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+(?:desert|gate|forest|island|mountain|plains|swamp)\s+enters"),
                    0.70,
                    "Triggers on specific land type entering"
                ),
                # "Nontoken creatures you control are Forest lands" — Ashaya.
                # Every creature you play triggers landfall.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:nontoken\s+)?creatures?\s+you\s+control\s+are\s+[^.]*?land"),
                    0.90,
                    "Creatures are lands — creature ETBs trigger landfall (Ashaya)"
                ),
            ],
        ),

        # ----- ROLE 2: EXTRA LAND DROPS -----
        EngineRole(
            name="extra_land_drop",
            description="Allows playing additional lands per turn, multiplying landfall triggers",
            weight=1.5,
            matchers=[
                # "You may play an additional land" / "two additional lands"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"you\s+may\s+play\s+(?:an\s+additional|one\s+additional|two\s+additional|three\s+additional)\s+land"),
                    0.95,
                    "Allows playing additional lands per turn"
                ),
                # "Play with the top card ... you may play lands from the top"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"you\s+may\s+play\s+lands?\s+from\s+(?:the\s+top\s+of\s+your\s+library|your\s+graveyard|exile)"),
                    0.85,
                    "Allows playing lands from non-hand zones"
                ),
                # "Put a land card from your hand onto the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put\s+a\s+land\s+card\s+from\s+your\s+hand\s+onto\s+the\s+battlefield"),
                    0.80,
                    "Puts lands directly onto the battlefield from hand"
                ),
            ],
        ),

        # ----- ROLE 3: LAND RAMP (Fetch to Battlefield) -----
        EngineRole(
            name="land_ramp",
            description="Searches library for lands and puts them onto the battlefield, triggering landfall",
            weight=0.8,
            matchers=[
                # "Search your library for a basic land card, put it onto the battlefield"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+(?:a|an|up\s+to\s+\w+)\s+(?:basic\s+)?land\s+card.*?put\s+(?:it|them)\s+onto\s+the\s+battlefield"),
                    0.80,
                    "Fetches lands to the battlefield (triggers landfall)"
                ),
                # "Put the top card ... if it's a land, put it onto the battlefield"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"if\s+it(?:'s|\s+is)\s+a\s+land\s+card,?\s+put\s+it\s+onto\s+the\s+battlefield"),
                    0.70,
                    "Conditionally puts lands onto the battlefield"
                ),
                # Rampant Growth / Cultivate pattern: "search for a land card and put"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+(?:a|an|two|three|up\s+to\s+\w+)\s+(?:basic\s+)?land"),
                    0.65,
                    "Searches for land cards (ramp spell)"
                ),
            ],
        ),

        # ----- ROLE 4: LAND BOUNCE / REPLAY -----
        EngineRole(
            name="land_bounce",
            description="Returns lands to hand or replays them, allowing extra landfall triggers from the same land",
            weight=1.0,
            matchers=[
                # "Return a land you control to its owner's hand"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:a|target)\s+land\s+(?:you\s+control\s+)?to\s+its\s+owner'?s?\s+hand"),
                    0.85,
                    "Bounces a land to hand for replay"
                ),
                # "Return target land to its owner's hand" (as cost)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:a|target)\s+land\s+to\s+(?:its|your|their)\s+owner'?s?\s+hand"),
                    0.80,
                    "Returns a land to hand"
                ),
                # Bounce lands: "when ~ enters, return a land"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters.*?return\s+a\s+land"),
                    0.75,
                    "Bounce land — returns a land when it enters"
                ),
                # "Play lands from your graveyard" (Crucible of Worlds)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"you\s+may\s+play\s+land\s+cards?\s+from\s+your\s+graveyard"),
                    0.90,
                    "Plays lands from graveyard (Crucible effect)"
                ),
                # Earthbend: land becomes a creature, dies, returns to battlefield tapped.
                # That return is a land-enters event — guaranteed Landfall trigger.
                # Reminder text is stripped so we must key on the keyword itself.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bearth\s*bend\b"),
                    0.65,
                    "Earthbend causes a land to die and re-enter the battlefield (Landfall trigger)"
                ),
            ],
        ),

        # ----- ROLE 5: LAND SACRIFICE -----
        EngineRole(
            name="land_sacrifice",
            description="Sacrifices lands for value, feeding land-from-graveyard engines",
            weight=0.6,
            matchers=[
                # "Sacrifice a land:"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+a\s+land\s*:"),
                    0.80,
                    "Activated ability that sacrifices a land"
                ),
                # Fetch lands: "{T}, sacrifice: search for a land"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"sacrifice\s+(?:this\s+land|~)\s*:?\s*search\s+your\s+library\s+for"),
                    0.70,
                    "Fetch land — sacrifices itself to find another land"
                ),
                # "Whenever a land is put into a graveyard from the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+land\s+is\s+put\s+into\s+(?:a|your)\s+graveyard\s+from\s+the\s+battlefield"),
                    0.75,
                    "Triggers when lands die (pairs with land sacrifice)"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="land_etb",
            description="A land entering the battlefield (the core trigger for landfall)",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+land\s+enters\s+the\s+battlefield"),
                    0.75,
                    "Triggers on land ETB"
                ),
            ],
        ),
        ImplicitEvent(
            name="land_to_graveyard",
            description="A land going to the graveyard from battlefield (fetch lands, sacrifice)",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+land.*?(?:is\s+put\s+into|goes\s+to).*?graveyard"),
                    0.70,
                    "Triggers on land going to graveyard"
                ),
            ],
        ),
        ImplicitEvent(
            name="token_created",
            description="Landfall often produces creature/plant tokens as payoffs",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"create\s+(?:a|an|\d+|x|two|three)\s+[\w\s]*?(?:creature|plant|beast|elemental|insect)\s+token"),
                    0.65,
                    "Creates creature tokens (often from landfall payoffs)"
                ),
            ],
        ),
    ],

    escalation_markers=[
        _p(r"\blandfall\b"),
        _p(r"\bwhenever\s+a\s+land\s+enters\b"),
        _p(r"\bplay\s+(?:an\s+)?additional\s+land\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 3c. LIFEGAIN ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# Loop: Gain life (via lifelink, soul sisters, incidental triggers) →
# payoff cards convert lifegain events into tokens, counters, damage, or
# card draw → more creatures/triggers → more lifegain → repeat.
#
# The engine rewards high density of lifegain triggers and high-impact
# payoffs that convert each lifegain event into board presence.

LIFEGAIN_ENGINE = EngineTemplate(
    name="Lifegain",
    loop_description=(
        "Gain life through lifelink, soul sisters, or incidental triggers -> "
        "payoff cards convert each lifegain event into +1/+1 counters, tokens, "
        "card draw, or drain -> more creatures generate more lifegain -> repeat"
    ),

    roles=[
        # ----- ROLE 1: LIFEGAIN PAYOFF -----
        EngineRole(
            name="lifegain_payoff",
            description="Converts lifegain events into board advantage (counters, tokens, damage, draw)",
            weight=1.3,
            matchers=[
                # "Whenever you gain life" — the core payoff trigger
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+gain\s+life"),
                    0.95,
                    "Triggers whenever you gain life (core payoff)"
                ),
                # "Whenever one or more creatures you control deal combat damage" + gain
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+gain\s+life.*?(?:put\s+a\s+\+1/\+1|create|deal|draw)"),
                    0.90,
                    "Lifegain payoff that generates value"
                ),
                # "If you gained life this turn"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"if\s+you(?:'ve|\s+have)?\s+gained\s+life\s+this\s+turn"),
                    0.80,
                    "Conditional bonus when life was gained this turn"
                ),
                # "If you have more life than your starting life total" / "life greater"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:you\s+have|your\s+life\s+total\s+is)\s+(?:more|greater|higher)\s+(?:life\s+)?than"),
                    0.65,
                    "Rewards having more life than starting total"
                ),
                # "For each 1 life you gained this turn" (scaling payoff)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"for\s+each\s+(?:1\s+)?life\s+you(?:'ve)?\s+gained"),
                    0.85,
                    "Scales with amount of life gained"
                ),
            ],
        ),

        # ----- ROLE 2: LIFEGAIN TRIGGER (Soul Sister) -----
        EngineRole(
            name="lifegain_trigger",
            description="Generates lifegain events reliably (soul sister, ETB lifegain, lifelink enabler)",
            weight=1.0,
            matchers=[
                # "Whenever a creature enters ... gain life" (Soul Warden pattern)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+creature\s+enters.*?gain\s+(?:\d+|life)"),
                    0.90,
                    "Soul sister: gains life on each creature ETB"
                ),
                # "Whenever another creature enters ... you gain 1 life"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:\w+\s+)?(?:creature|permanent)\s+enters.*?you\s+gain\s+\d+\s+life"),
                    0.85,
                    "Gains life when creatures/permanents enter"
                ),
                # "Whenever another [type] enters ... you gain life equal to" (Righteous Valkyrie)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+[\w\s]+?\s+enters.*?you\s+gain\s+life\s+equal\s+to"),
                    0.85,
                    "Gains life equal to something on creature ETB"
                ),
                # "Whenever a creature you control attacks, you gain 1 life" (Linden)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+[\w\s]+?(?:creature|permanent)[\w\s]*?(?:attacks|deals\s+(?:combat\s+)?damage).*?(?:you\s+)?gain\s+\d+\s+life"),
                    0.75,
                    "Gains life when creatures attack or deal damage"
                ),
                # "When ~ enters, gain life" (one-shot but common)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters.*?you\s+gain\s+\d+\s+life"),
                    0.60,
                    "Gains life on ETB"
                ),
                # "At the beginning of your upkeep/end step, gain life"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"at\s+the\s+beginning\s+of\s+(?:your|each).*?(?:upkeep|end\s+step).*?gain\s+\d+\s+life"),
                    0.75,
                    "Gains life each turn"
                ),
                # "{T}: You gain 1 life" or similar tap abilities
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{T\}.*?:\s*(?:you\s+)?gain\s+\d+\s+life"),
                    0.65,
                    "Tap ability that gains life"
                ),
            ],
        ),

        # ----- ROLE 3: LIFELINK -----
        EngineRole(
            name="lifelink_source",
            description="Has or grants lifelink, converting combat damage into lifegain triggers",
            weight=0.8,
            matchers=[
                # Keyword "lifelink"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\blifelink\b"),
                    0.70,
                    "Has lifelink"
                ),
                # "Creatures you control have lifelink" (anthem)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"creatures\s+you\s+control\s+(?:have|gain)\s+lifelink"),
                    0.90,
                    "Grants lifelink to all your creatures"
                ),
                # "Equipped/enchanted creature has lifelink"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:equipped|enchanted)\s+creature\s+(?:has|gains)\s+lifelink"),
                    0.70,
                    "Grants lifelink to equipped/enchanted creature"
                ),
                # "Whenever ~ deals damage, gain that much life"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?deals?\s+(?:combat\s+)?damage.*?gain\s+(?:that\s+much|life\s+equal)"),
                    0.75,
                    "Pseudo-lifelink: gains life equal to damage dealt"
                ),
            ],
        ),

        # ----- ROLE 4: LIFEGAIN DOUBLER -----
        EngineRole(
            name="lifegain_doubler",
            description="Doubles or amplifies the amount of life gained",
            weight=1.5,
            matchers=[
                # "If you would gain life, gain twice that much instead"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if\s+you\s+would\s+gain\s+life.*?(?:twice\s+that\s+much|double\s+that|that\s+much\s+(?:life\s+)?plus)"),
                    0.95,
                    "Doubles or amplifies all lifegain"
                ),
                # "you gain that much life plus 1 instead" (Angel of Vitality)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"you\s+gain\s+that\s+much\s+life\s+plus\s+\d+\s+instead"),
                    0.85,
                    "Adds extra life to every lifegain event"
                ),
                # "Each player's life total can't change" / drain effects
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"you\s+gain\s+(?:life|that\s+much)\s+(?:equal\s+to|for\s+each)"),
                    0.65,
                    "Gains life scaling with some count"
                ),
            ],
        ),

        # ----- ROLE 5: LIFE-TO-RESOURCE CONVERTER -----
        EngineRole(
            name="life_converter",
            description="Converts life into other resources (cards, mana, damage) or uses high life total",
            weight=0.7,
            matchers=[
                # "Pay X life:" — uses life as a resource
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"pay\s+(?:\d+|x)\s+life\s*:"),
                    0.65,
                    "Pays life as a cost (enabled by lifegain)"
                ),
                # "Exchange your life total" or "set life total to"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:exchange|set).*?life\s+total"),
                    0.60,
                    "Manipulates life totals"
                ),
                # "Whenever you gain life, each opponent loses that much life" (drain)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+gain\s+life.*?(?:each\s+opponent|target\s+(?:opponent|player)).*?lose"),
                    0.90,
                    "Drains opponents when you gain life"
                ),
                # "You gain life equal to" + creature's power/toughness/etc
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"you\s+gain\s+life\s+equal\s+to"),
                    0.60,
                    "Gains life equal to some value"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="lifegain_event",
            description="Any lifegain event (the core trigger for payoffs)",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:you\s+)?gain\s+(?:\d+|life|that\s+much)\s+life"),
                    0.60,
                    "Any lifegain event"
                ),
            ],
        ),
        ImplicitEvent(
            name="creature_etb",
            description="Creature entering — feeds soul sister triggers",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+creature\s+enters"),
                    0.60,
                    "Creature ETB trigger"
                ),
            ],
        ),
    ],

    escalation_markers=[
        _p(r"\bwhenever\s+you\s+gain\s+life\b"),
        _p(r"\blifelink\b"),
        _p(r"\bgain\s+\d+\s+life\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 3d. +1/+1 COUNTERS ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# Loop: Place +1/+1 counters on creatures → trigger "whenever a counter is
# placed" payoffs → proliferate / double counters → more triggers → repeat.
#
# Similar to Mutagen's counter sub-theme but as a standalone engine with
# its own tier calibration. Includes modular, undying, adapt, and the
# full proliferate chain.

COUNTERS_ENGINE = EngineTemplate(
    name="+1/+1 Counters",
    loop_description=(
        "Place +1/+1 counters via ETB, combat, or activated abilities -> "
        "payoff cards trigger on counter placement (draw, tokens, damage) -> "
        "proliferate or double counters to multiply triggers -> "
        "creatures grow to dominate combat -> repeat"
    ),

    roles=[
        # ----- ROLE 1: COUNTER PLACEMENT -----
        EngineRole(
            name="counter_placement",
            description="Places +1/+1 counters on creatures",
            weight=0.8,
            matchers=[
                # "Put a +1/+1 counter on" (generic) — includes variable-amount X
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put\s+(?:a|an|one|two|three|\d+|x)\s+\+1/\+1\s+counter"),
                    0.70,
                    "Places +1/+1 counters"
                ),
                # Mass pump via combat/upkeep trigger: "put X +1/+1 counters on each creature you control"
                # e.g. Ouroboroid — exponential because X = this creature's power (which keeps growing)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"put\s+(?:\w+\s+)?\+1/\+1\s+counters?\s+on\s+each\s+(?:other\s+)?creature\s+you\s+control"),
                    0.90,
                    "Mass counter placement on each creature you control (scales with board width)"
                ),
                # "Enters with ... +1/+1 counters"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"enters\s+(?:the\s+battlefield\s+)?with\s+(?:a|\d+|an?\s+additional|x)\s+\+1/\+1\s+counter"),
                    0.65,
                    "Enters with +1/+1 counters"
                ),
                # "Enters with an additional +1/+1 counter" (anthem/lord for counters)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:each\s+)?(?:creature|permanent)s?\s+you\s+control\s+enter.*?(?:an?\s+)?additional\s+\+1/\+1\s+counter"),
                    0.90,
                    "All your creatures enter with extra counters"
                ),
                # "Distribute X +1/+1 counters"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"distribute\s+(?:\w+\s+)?\+1/\+1\s+counter"),
                    0.70,
                    "Distributes +1/+1 counters among creatures"
                ),
                # Adapt: "Adapt N"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\badapt\s+\d"),
                    0.65,
                    "Adapt ability places counters"
                ),
                # "Whenever ~ attacks, put a +1/+1 counter on"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?attacks.*?put\s+(?:a|\d+)\s+\+1/\+1\s+counter"),
                    0.75,
                    "Places counters on attack"
                ),
                # Modular N
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bmodular\s+\d"),
                    0.65,
                    "Modular: enters with counters, moves them on death"
                ),
                # "Undying" — returns with a counter
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bundying\b"),
                    0.60,
                    "Undying: returns from death with a +1/+1 counter"
                ),
                # "Fabricate N"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bfabricate\s+\d"),
                    0.60,
                    "Fabricate: choose counters or tokens on ETB"
                ),
                # Backup N
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bbackup\s+\d"),
                    0.60,
                    "Backup: puts counters on another creature on ETB"
                ),
                # Cathars' Crusade: mass counter placement on every creature entry
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"whenever\s+(?:a|another)\s+creature\s+(?:you\s+control\s+)?enters[^.]*,\s+put\s+a\s+\+1/\+1\s+counter\s+on\s+each\s+(?:other\s+)?creature\s+you\s+control"),
                    0.90,
                    "Mass counter placement on each creature entry (Cathars' Crusade)"
                ),
                # Earthbend: puts a +1/+1 counter on a land-creature (transient, but fires counter
                # payoffs once). Low confidence — counter is on a land, not a permanent creature.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bearth\s*bend\b"),
                    0.45,
                    "Earthbend places a +1/+1 counter on a land-creature (triggers counter payoffs)"
                ),
            ],
        ),

        # ----- ROLE 2: COUNTER PAYOFF -----
        EngineRole(
            name="counter_payoff",
            description="Triggers or benefits when +1/+1 counters are placed",
            weight=1.3,
            matchers=[
                # "Whenever one or more +1/+1 counters are put on"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:one\s+or\s+more|a)\s+\+1/\+1\s+counter.*?(?:is|are)\s+(?:put|placed)\s+on"),
                    0.95,
                    "Triggers on +1/+1 counter placement"
                ),
                # "Whenever you put one or more counters"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+put\s+(?:one\s+or\s+more\s+)?\+1/\+1\s+counter"),
                    0.90,
                    "Triggers when you place +1/+1 counters"
                ),
                # "Whenever a creature you control with a +1/+1 counter" does something
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+creature\s+you\s+control\s+with\s+a\s+\+1/\+1\s+counter"),
                    0.85,
                    "Cares about creatures having +1/+1 counters"
                ),
                # "Remove a +1/+1 counter from a creature you control:"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"remove\s+a\s+\+1/\+1\s+counter\s+from\s+(?:a|target)\s+creature\s+you\s+control\s*:"),
                    0.80,
                    "Spends counters as a resource (activated ability)"
                ),
                # "Each creature you control with a +1/+1 counter gets/has"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:each|creatures?\s+you\s+control)\s+with\s+(?:a\s+)?\+1/\+1\s+counter.*?(?:gets?|has|have|gains?)"),
                    0.80,
                    "Buff for creatures with +1/+1 counters"
                ),
                # "For each +1/+1 counter on ~"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"for\s+each\s+\+1/\+1\s+counter"),
                    0.75,
                    "Scales with number of +1/+1 counters"
                ),
            ],
        ),

        # ----- ROLE 3: PROLIFERATE -----
        EngineRole(
            name="proliferate",
            description="Proliferates to multiply counter placement across all permanents",
            weight=1.5,
            matchers=[
                # "Proliferate" keyword
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"\bproliferate\b"),
                    0.90,
                    "Proliferate: adds a counter to each permanent/player with a counter"
                ),
            ],
        ),

        # ----- ROLE 4: COUNTER DOUBLER / AMPLIFIER -----
        EngineRole(
            name="counter_amplification",
            description="Doubles or adds extra counters when counters are placed",
            weight=1.5,
            matchers=[
                # "If an effect would put one or more +1/+1 counters ... twice that many"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if\s+(?:an\s+effect|one\s+or\s+more\s+\+1/\+1\s+counter).*?(?:twice\s+that\s+many|double\s+that|an\s+additional)"),
                    0.95,
                    "Doubles +1/+1 counter placement"
                ),
                # Vorinclex-style: "If you would put one or more counters on a permanent"
                # (generic "counters", not specifically +1/+1, but applies to +1/+1)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if\s+you\s+would\s+put\s+one\s+or\s+more\s+counters?\s+on.*?(?:twice\s+that\s+many|double\s+that|put\s+that\s+many\s+plus)"),
                    0.90,
                    "Doubles all counter placement (generic)"
                ),
                # "Would put one or more +1/+1 counters ... that many plus one"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"would\s+put\s+one\s+or\s+more\s+(?:\+1/\+1\s+)?counter.*?that\s+many\s+plus\s+one"),
                    0.90,
                    "Adds an extra counter to each placement"
                ),
                # "Hardened Scales" pattern: "that many plus one +1/+1 counters are put"
                # Note: some cards say "put that many plus one" while others say
                # "that many plus one ... are put on it instead" (reversed word order)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:one\s+or\s+more\s+\+1/\+1\s+counter).*?that\s+many\s+plus\s+one"),
                    0.90,
                    "Hardened Scales: +1 to every counter placement"
                ),
                # "Enters with an additional +1/+1 counter" (global anthem)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:each|every)?\s*(?:creature|permanent)s?\s+you\s+control\s+enter.*?additional\s+\+1/\+1\s+counter"),
                    0.85,
                    "All your creatures enter with extra +1/+1 counters"
                ),
                # Winding Constrictor: passive voice "counters would be put on"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if\s+one\s+or\s+more\s+counters?\s+would\s+be\s+put\s+on[^.]*?that\s+many\s+plus\s+one"),
                    0.90,
                    "Passive-voice counter bonus (Winding Constrictor)"
                ),
                # Vorel of the Hull Clade: "Double the number of each kind of counter on target"
                # Note: Vorel's text says "each kind of counter" without specifying +1/+1
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"double\s+the\s+number\s+of\s+(?:each\s+kind\s+of\s+)?(?:\+?1/\+?1\s+)?counters?\s+on\s+target"),
                    0.90,
                    "Doubles existing counters on target creature (Vorel)"
                ),
            ],
        ),

        # ----- ROLE 5: COUNTER MOVER / REDISTRIBUTOR -----
        EngineRole(
            name="counter_mover",
            description="Moves or redistributes +1/+1 counters between creatures",
            weight=0.7,
            matchers=[
                # "Move a +1/+1 counter from"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"move\s+(?:a|one|any\s+number\s+of)\s+\+1/\+1\s+counter"),
                    0.80,
                    "Moves +1/+1 counters between creatures"
                ),
                # Modular's death trigger: "when dies, put its +1/+1 counters on"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?dies.*?put.*?\+1/\+1\s+counter.*?on\s+(?:target|another)"),
                    0.75,
                    "Moves counters on death (modular-style)"
                ),
                # "Redistribute the +1/+1 counters"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"redistribute.*?\+1/\+1\s+counter"),
                    0.70,
                    "Redistributes counters among creatures"
                ),
                # The Ozolith: collects counters from dying creatures
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"if\s+it\s+had\s+counters\s+on\s+it,\s+put\s+those\s+counters\s+on"),
                    0.85,
                    "Collects counters from permanents leaving battlefield (Ozolith)"
                ),
                # The Ozolith second ability: dump stored counters onto a creature
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"move\s+all\s+counters\s+from\s+[^.]+onto\s+target"),
                    0.85,
                    "Moves all stored counters onto a target creature (Ozolith)"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="counter_placed",
            description="A +1/+1 counter being placed on a creature (core trigger for payoffs)",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put\s+(?:a|an|\d+)\s+\+1/\+1\s+counter"),
                    0.55,
                    "+1/+1 counter placement event"
                ),
            ],
        ),
        ImplicitEvent(
            name="creature_modified",
            description="A creature becoming 'modified' (has counter, equipment, or aura)",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bmodified\b"),
                    0.60,
                    "Cares about modified creatures"
                ),
            ],
        ),
        ImplicitEvent(
            name="creature_grows",
            description="A creature's power/toughness changing (from counters or other effects)",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:power|toughness)\s+(?:changes?|increases?|is\s+(?:greater|4\s+or\s+greater))"),
                    0.65,
                    "Triggers on power/toughness change"
                ),
            ],
        ),
    ],

    escalation_markers=[
        _p(r"\+1/\+1\s+counter"),
        _p(r"\bmodular\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 3e. ARISTOCRATS ENGINE
# ---------------------------------------------------------------------------

ARISTOCRATS_ENGINE = EngineTemplate(
    name="Aristocrats",
    loop_description=(
        "Create expendable creatures/tokens -> sacrifice them to outlets for value -> "
        "trigger death/sacrifice payoffs (drain, draw, tokens) -> recur or create more fodder -> repeat"
    ),

    roles=[
        # ----- ROLE 1: SACRIFICE OUTLET -----
        EngineRole(
            name="sac_outlet",
            description="Free or cheap repeatable sacrifice ability that lets you sacrifice creatures at will",
            weight=1.2,
            matchers=[
                # Free sac outlets: "Sacrifice a creature:" or "Sacrifice another creature:"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:a|an|another)\s+(?:creature|token)\s*:"),
                    0.90,
                    "Free repeatable sacrifice outlet (activated ability)"
                ),
                # "Sacrifice a [type]:" e.g. "Sacrifice a Goblin:"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:a|an)\s+\w+\s*:"),
                    0.70,
                    "Repeatable sacrifice outlet (specific type)"
                ),
                # "Sacrifice two/three creatures:"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:two|three|four|\d+)\s+(?:creatures?|tokens?)\s*:"),
                    0.75,
                    "Multi-sacrifice outlet (activated ability)"
                ),
                # "you may sacrifice a creature" (on trigger)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"you\s+may\s+sacrifice\s+(?:a|an|another)\s+(?:creature|token)"),
                    0.75,
                    "Optional sacrifice on trigger"
                ),
                # Exploit keyword
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bexploit\b"),
                    0.70,
                    "Exploit: sacrifice a creature on ETB"
                ),
                # Devour keyword
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bdevour\s+\d"),
                    0.65,
                    "Devour: sacrifice creatures on ETB"
                ),
                # Emerge: "as an additional cost, you may sacrifice a creature"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bemerge\b"),
                    0.55,
                    "Emerge: sacrifice creature to reduce casting cost"
                ),
            ],
        ),

        # ----- ROLE 2: DEATH PAYOFF -----
        EngineRole(
            name="death_payoff",
            description="Triggers or benefits whenever a creature dies or is sacrificed",
            weight=1.2,
            matchers=[
                # "Whenever a creature you control dies" / "whenever another creature you control dies"
                # Also matches "whenever this creature or another creature dies" (Blood Artist)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another|this\s+creature\s+or\s+another)\s+(?:creature|token|nontoken\s+creature)\s+(?:you\s+control\s+)?dies"),
                    0.90,
                    "Triggers whenever a creature dies"
                ),
                # "Whenever you sacrifice a creature/permanent"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+sacrifice\s+(?:a|an|another)\s+(?:creature|permanent|token|nontoken)"),
                    0.90,
                    "Triggers whenever you sacrifice"
                ),
                # "Whenever a creature is put into a graveyard from the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:creature|nontoken\s+creature)\s+(?:is\s+put\s+into\s+(?:a|your)\s+graveyard|dies)"),
                    0.85,
                    "Triggers on creatures going to graveyard"
                ),
                # "Whenever a creature dying causes a triggered ability"
                # Blood Artist / Zulaport Cutthroat pattern: "Whenever ... creature dies, each opponent loses 1 life and you gain 1 life"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?dies.*?(?:each\s+opponent\s+loses|deals?\s+\d+\s+damage\s+to\s+(?:each|any|target)\s+(?:opponent|player))"),
                    0.95,
                    "Death drain: damages opponents when creatures die"
                ),
                # Morbid: "if a creature died this turn"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"if\s+a\s+creature\s+died\s+this\s+turn"),
                    0.60,
                    "Morbid: bonus if a creature died this turn"
                ),
                # Teysa Karlov: death trigger doubler
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"that\s+ability\s+triggers?\s+an\s+additional\s+time"),
                    0.95,
                    "Doubles death/sacrifice triggers (Teysa Karlov)"
                ),
                # Skullclamp: equipment that draws on creature death
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+equipped\s+creature\s+dies"),
                    0.85,
                    "Draws cards when equipped creature dies (Skullclamp)"
                ),
            ],
        ),

        # ----- ROLE 3: FODDER GENERATION -----
        EngineRole(
            name="fodder_generation",
            description="Creates expendable creature tokens to feed sacrifice outlets",
            weight=1.0,
            matchers=[
                # Token multipliers
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if (?:one or more|an effect would) (?:tokens? would be|create).*(?:twice|double|those tokens? plus|additional)"),
                    0.95,
                    "Replacement effect: doubles/multiplies token creation"
                ),
                # "Whenever ... create a creature token"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*create[s]?\s+(?:a |an |\d+ |two |three |X ).*?(?:creature\s+token|token\s+creature)"),
                    0.85,
                    "Triggered ability: creates creature tokens repeatedly"
                ),
                # Recurring creature token creation
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:at the beginning|during|at end).*create[s]?\s+(?:a |an |\d+ ).*?(?:creature\s+token|token)"),
                    0.80,
                    "Recurring token creation on phase/step trigger"
                ),
                # Activated: "{cost}: create a creature token"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*create[s]?\s+(?:a |an |\d+ ).*?(?:creature\s+token|token)"),
                    0.70,
                    "Activated ability: creates creature tokens (repeatable)"
                ),
                # ETB token creation
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+\S+\s+enters.*create[s]?\s+(?:a |an |\d+ |X ).*?(?:creature\s+token|token)"),
                    0.65,
                    "ETB: creates creature tokens once"
                ),
                # Generic token creation — raised from 0.55 to 0.60 so single-match cards
                # are non-ambiguous (is_ambiguous requires all conf < 0.60). At 0.55 this
                # was flooding 952 unrelated token creators into the ambiguous-escalation
                # bucket; C-tier classification without LLM is correct for generic fodder.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a |an |\d+ |X |two |three |four ).*?(?:\d+/\d+).*?(?:creature\s+)?token"),
                    0.60,
                    "Creates creature token(s)"
                ),
                # Afterlife keyword
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bafterlife\s+\d"),
                    0.75,
                    "Afterlife: creates Spirit tokens on death"
                ),
                # Decayed tokens
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a |an |\d+ ).*?zombie\s+creature\s+token.*?\bwith\s+decayed\b"),
                    0.65,
                    "Creates decayed Zombie tokens (expendable fodder)"
                ),
            ],
        ),

        # ----- ROLE 4: RECURSION -----
        EngineRole(
            name="recursion",
            description="Returns creatures from graveyard to hand or battlefield, refueling the sacrifice loop",
            weight=0.9,
            matchers=[
                # "Return target creature card from your graveyard to the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:target|a)\s+creature\s+card\s+from\s+(?:your|a)\s+graveyard\s+to\s+(?:the\s+battlefield|your\s+hand)"),
                    0.80,
                    "Returns creature from graveyard"
                ),
                # "Whenever ... return ... from your graveyard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*return\s+[^.]*?from\s+(?:your|a)\s+graveyard"),
                    0.80,
                    "Triggered recursion from graveyard"
                ),
                # "Return ... from your graveyard to the battlefield"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return\s+[^.]*?from\s+(?:your|a)\s+graveyard\s+to\s+(?:the\s+battlefield|your\s+hand)"),
                    0.65,
                    "Returns card(s) from graveyard"
                ),
                # Unearth
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bunearth\s+\{"),
                    0.70,
                    "Unearth: return from graveyard temporarily"
                ),
                # Undying
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bundying\b"),
                    0.80,
                    "Undying: returns with +1/+1 counter when it dies"
                ),
                # Persist
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bpersist\b"),
                    0.80,
                    "Persist: returns with -1/-1 counter when it dies"
                ),
                # "When this creature dies, return it to"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"when\s+[^.]*?dies.*?return\s+(?:it|this\s+card)"),
                    0.75,
                    "Self-recursion on death"
                ),
                # Reassembling Skeleton / Bloodsoaked Champion pattern
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*return\s+(?:this\s+card|~)\s+from\s+your\s+graveyard"),
                    0.85,
                    "Activated self-return from graveyard (repeatable)"
                ),
            ],
        ),

        # ----- ROLE 5: DRAIN / FINISHER -----
        EngineRole(
            name="drain_finisher",
            description="Converts repeated sacrifices/deaths into life drain or direct damage to close the game",
            weight=0.8,
            matchers=[
                # "Each opponent loses N life" (on death/sacrifice trigger)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:dies|sacrifice).*?(?:each\s+opponent\s+loses|target\s+(?:opponent|player)\s+loses)\s+\d+\s+life"),
                    0.90,
                    "Drains opponents on creature death/sacrifice"
                ),
                # "Deals N damage to each opponent" (on death)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:dies|sacrifice).*?deals?\s+\d+\s+damage\s+to\s+(?:each|any|target)\s+(?:opponent|player)"),
                    0.90,
                    "Damages opponents on creature death/sacrifice"
                ),
                # "Each opponent loses life equal to" (scaling drain)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"each\s+opponent\s+loses\s+life\s+equal\s+to"),
                    0.80,
                    "Scaling life drain"
                ),
                # Generic "target opponent loses N life" not tied to death
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*(?:each\s+opponent|target\s+(?:opponent|player))\s+loses\s+\d+\s+life"),
                    0.65,
                    "Recurring life drain effect"
                ),
            ],
        ),
    ],

    implicit_events=[
        # The engine produces creature deaths every cycle
        ImplicitEvent(
            name="creature_death",
            description="A creature dies (the core byproduct of the sacrifice loop)",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+creature\s+(?:you\s+control\s+)?dies"),
                    0.80,
                    "Triggers on creature death (benefits from sacrifice loop)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:creature|permanent)\s+(?:is\s+put\s+into|enters)\s+(?:a|your)\s+graveyard"),
                    0.70,
                    "Triggers on creatures entering graveyard"
                ),
            ],
        ),
        ImplicitEvent(
            name="graveyard_fill",
            description="Cards accumulate in graveyard from dying creatures",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:number\s+of|for\s+each)\s+(?:creature\s+)?cards?\s+in\s+your\s+graveyard"),
                    0.70,
                    "Scales with graveyard size"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:delirium|threshold)\b"),
                    0.55,
                    "Graveyard threshold mechanic"
                ),
            ],
        ),
    ],

    tribal=TribalSynergy(
        relevant_types=["Skeleton", "Zombie", "Spirit", "Vampire", "Demon", "Cleric"],
        weight=0.3,
        matchers=[
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"whenever\s+(?:a|another)\s+(?:skeleton|zombie|spirit|vampire|demon|cleric)"),
                0.70,
                "Triggers on relevant Aristocrats creature type"
            ),
        ],
    ),

    escalation_markers=[
        # Narrowed from bare \bsacrifice\b.*\bcreature\b and \bdies\b — those were
        # firing on ~1700 cards (removal, punisher effects, reminder text) that regex
        # correctly scores as noise. Scope to triggered/when contexts where a regex
        # miss is actually plausible.
        _p(r"when(?:ever)?\b[^.]*\bsacrifice[^.]*\bcreature\b"),
        _p(r"when(?:ever)?\b[^.]*\bdies\b"),
        # "dying" (gerund form) — catches Teysa Karlov's "If a creature
        # dying causes a triggered ability...to trigger, that ability
        # triggers an additional time". Regex misses this because her
        # text never says "whenever a creature dies" — she's a multiplier
        # for OTHER cards' death triggers.
        _p(r"\bdying\b"),
        # Replacement effects that double death triggers: "triggers an
        # additional time" / "trigger one additional time"
        _p(r"\btriggers?\s+(?:an?\s+)?additional\s+time\b"),
        _p(r"\bblood\s+artist\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 3f. TOKENS / GO-WIDE ENGINE
# ---------------------------------------------------------------------------

TOKENS_ENGINE = EngineTemplate(
    name="Tokens",
    loop_description=(
        "Generate creature tokens en masse -> anthem/buff all creatures -> "
        "attack with superior board presence -> convert wide board into damage/value"
    ),

    roles=[
        # ----- ROLE 1: TOKEN GENERATION -----
        EngineRole(
            name="token_producer",
            description="Creates creature tokens, especially multiple tokens at once",
            weight=1.0,
            matchers=[
                # Token multipliers (Doubling Season, Anointed Procession)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if (?:one or more|an effect would) (?:tokens? would be|create).*(?:twice|double|those tokens? plus|additional)"),
                    0.95,
                    "Replacement effect: doubles token creation"
                ),
                # "Whenever ... create creature token(s)"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*create[s]?\s+(?:a |an |\d+ |two |three |X ).*?(?:creature\s+token|token\s+creature)"),
                    0.85,
                    "Triggered ability: creates creature tokens repeatedly"
                ),
                # Recurring (at beginning of ...)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:at the beginning|during|at end).*create[s]?\s+(?:a |an |\d+ ).*?(?:creature\s+)?token"),
                    0.80,
                    "Recurring token creation"
                ),
                # Activated token creation
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*\}.*:.*create[s]?\s+(?:a |an |\d+ ).*?(?:creature\s+)?token"),
                    0.70,
                    "Activated: creates creature tokens (repeatable)"
                ),
                # ETB token creation
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+\S+\s+enters.*create[s]?\s+(?:a |an |\d+ |X ).*?(?:creature\s+)?token"),
                    0.65,
                    "ETB: creates tokens once"
                ),
                # Generic create multiple tokens
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:\d+ |two |three |four |five |X ).*?(?:\d+/\d+).*?(?:creature\s+)?token"),
                    0.60,
                    "Creates multiple creature tokens"
                ),
                # Populate
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*\bpopulate\b"),
                    0.80,
                    "Triggered populate: copies creature tokens"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bpopulate\b"),
                    0.55,
                    "Populate (copies a creature token)"
                ),
                # Afterlife
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bafterlife\s+\d"),
                    0.70,
                    "Afterlife: creates Spirit tokens on death"
                ),
                # Amass
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bamass\s+(?:orcs?\s+)?\d"),
                    0.60,
                    "Amass: creates/grows Army token"
                ),
                # Typed amass variants (Zombies, Phyrexians, Humans, etc.)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bamass\s+\w+\s+\d"),
                    0.60,
                    "Typed amass: creates/grows creature token of specific type"
                ),
                # Fabricate
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bfabricate\s+\d"),
                    0.65,
                    "Fabricate: can create Servo tokens"
                ),
                # ETB creates a creature token — multi-word subject not caught by single-word pattern
                # e.g. "When this creature enters, create a 1/1..." or "When Mentor enters, create..."
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\b[^.]*\benters\b[^.]*create[s]?\s+(?:a\s+|an\s+|\d+\s+|two\s+|three\s+)[^.]*\bcreature\s+token"),
                    0.60,
                    "ETB: creates creature token (multi-word or named subject)"
                ),
                # Death / leaves-battlefield trigger creates creature token
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\b[^.]*\b(?:dies|leaves\s+the\s+battlefield)\b[^.]*create[s]?\s+(?:a\s+|an\s+|\d+\s+|two\s+|three\s+)[^.]*\bcreature\s+token"),
                    0.60,
                    "Death/leaves trigger: creates creature token"
                ),
                # Spell/ability creates a single creature token (stat line present)
                # e.g. "Create a 3/3 green Ape creature token" or "creates a 1/1 Spirit token"
                # Stat line (\d+/\d+) excludes artifact tokens (Clue, Treasure, etc.)
                # Confidence 0.60 (not < 0.60) keeps is_ambiguous=False for single-match cards.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"creates?\s+a\s+\d+/\d+[^.]*\bcreature\s+token"),
                    0.60,
                    "Creates a single creature token (P/T stat line present)"
                ),
            ],
        ),

        # ----- ROLE 2: ANTHEM / BUFF -----
        EngineRole(
            name="anthem",
            description="Gives +N/+N or other power/toughness buffs to all your creatures",
            weight=1.2,
            matchers=[
                # Static anthem: "Creatures you control get +N/+N"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:other\s+)?creatures?\s+you\s+control\s+get\s+\+\d+/\+\d+"),
                    0.90,
                    "Static anthem: buffs all your creatures"
                ),
                # Conditional anthem: "... creatures you control get +N/+N"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:each|all)\s+(?:other\s+)?creatures?\s+you\s+control\s+(?:gets?|have)\s+\+\d+/\+\d+"),
                    0.85,
                    "Anthem effect for your creatures"
                ),
                # Scaling anthem: "creatures you control get +X/+X where X is"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"creatures?\s+you\s+control\s+get\s+\+X/\+X"),
                    0.90,
                    "Scaling anthem: grows with board state"
                ),
                # Temporary anthem: "creatures you control get +N/+N until end of turn"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"creatures?\s+you\s+control\s+get\s+\+\d+/\+\d+\s+until\s+end\s+of\s+turn"),
                    0.65,
                    "Temporary anthem (one turn)"
                ),
                # "each creature you control gets +1/+1 for each" (scaling with tokens)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:gets?|have)\s+\+\d+/\+\d+\s+for\s+each\s+(?:other\s+)?creature\s+you\s+control"),
                    0.85,
                    "Scales P/T with creature count"
                ),
            ],
        ),

        # ----- ROLE 3: GO-WIDE PAYOFF -----
        EngineRole(
            name="go_wide_payoff",
            description="Benefits from having many creatures or tokens on the battlefield",
            weight=1.0,
            matchers=[
                # "for each creature you control"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:for\s+each|equal\s+to\s+the\s+number\s+of)\s+(?:creatures?|tokens?)\s+you\s+control"),
                    0.85,
                    "Scales with number of creatures you control"
                ),
                # "target player draws cards equal to the number of creatures"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:draws?|deals?\s+damage|gains?\s+life|loses?\s+life)\s+[^.]*?(?:equal\s+to|for\s+each)\s+[^.]*?(?:creatures?|tokens?)"),
                    0.75,
                    "Effect scales with creature/token count"
                ),
                # Convoke
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bconvoke\b"),
                    0.55,
                    "Convoke: creatures help cast this spell"
                ),
                # "Whenever a creature enters the battlefield under your control" (mass ETB)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:creature|token)\s+enters\s+the\s+battlefield\s+under\s+your\s+control"),
                    0.75,
                    "Triggers on each creature/token ETB"
                ),
                # "Whenever one or more creatures attack"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:one\s+or\s+more|you\s+attack\s+with\s+\w+\s+or\s+more)\s+creatures"),
                    0.70,
                    "Payoff for attacking with many creatures"
                ),
            ],
        ),

        # ----- ROLE 4: EVASION / FINISHER -----
        EngineRole(
            name="token_finisher",
            description="Gives tokens evasion or converts a wide board into lethal damage",
            weight=0.8,
            matchers=[
                # Mass evasion: "Creatures you control have flying/trample/menace"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"creatures?\s+you\s+control\s+(?:have|gain)\s+(?:flying|trample|menace|haste|double\s+strike|unblockable)"),
                    0.85,
                    "Gives mass evasion to all creatures"
                ),
                # Overrun effect: +N/+N and trample until end of turn to all
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"creatures?\s+you\s+control\s+get\s+\+\d+/\+\d+\s+and\s+gain\s+trample"),
                    0.80,
                    "Overrun: mass pump + trample for lethal"
                ),
                # "Create X tokens ... where X is" (explosive finisher)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create\s+(?:X|a\s+number\s+of)\s+[^.]*?token"),
                    0.60,
                    "Creates variable number of tokens (potential finisher)"
                ),
                # Extra combat steps
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"additional\s+combat\s+phase"),
                    0.75,
                    "Extra combat: doubles attack damage with wide board"
                ),
            ],
        ),

        # ----- ROLE 5: TOKEN SYNERGY -----
        EngineRole(
            name="token_synergy",
            description="Specifically cares about tokens or benefits token strategies",
            weight=0.7,
            matchers=[
                # "Whenever a token" / "whenever a creature token"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|one\s+or\s+more)\s+(?:creature\s+)?tokens?\s+(?:enters?|you\s+control|is\s+created|are\s+created)"),
                    0.80,
                    "Triggers on token creation/ETB"
                ),
                # "each token you control"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:for\s+)?each\s+token\s+you\s+control"),
                    0.75,
                    "Cares about token count"
                ),
                # "tokens you control have" / "tokens you control get"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"tokens?\s+you\s+control\s+(?:have|get|gain)"),
                    0.75,
                    "Buffs tokens specifically"
                ),
                # "nontoken creature" exclusion suggests token awareness
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"create\s+a\s+token\s+that(?:'s|\s+is)\s+a\s+copy\s+of"),
                    0.70,
                    "Creates token copy of a creature"
                ),
                # "Whenever you create ... a token" — payoff triggers on token creation
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+create\b[^.]*\btoken"),
                    0.75,
                    "Triggers whenever you create a token"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="creature_etb",
            description="Creatures enter the battlefield frequently from token creation",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:creature|token)\s+enters\s+the\s+battlefield\s+under\s+your\s+control"),
                    0.75,
                    "Triggers on creature/token ETB"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        # Narrowed from raw \btoken\b — that caught ~1800 irrelevant mentions (artifact
        # tokens, removal targeting tokens, reminder text). Scope to creature token
        # creation and token-count payoffs that role patterns might still miss.
        _p(r"creates?\s+(?:a\s+|an?\s+|\d+\s+|two\s+|three\s+|X\s+).*?\bcreature\s+token"),
        _p(r"whenever\b[^.]*\bcreate[s]?\b[^.]*\btoken"),
        _p(r"for\s+each\s+token\s+you\s+control"),
    ],

    # Calibration finding: (3.5, 2.2, 1.0, 0.3) produced S=160, A=600 —
    # over-classification. Token creation is too common across MTG.
    # Raised S to 4.5 and A to 2.8 to tighten: targets S=30-50, A=150-300.
    tier_thresholds=(4.5, 2.8, 1.0, 0.3),
)


# ---------------------------------------------------------------------------
# 3g. SPELLSLINGER ENGINE
# ---------------------------------------------------------------------------

SPELLSLINGER_ENGINE = EngineTemplate(
    name="Spellslinger",
    loop_description=(
        "Cast instants/sorceries -> trigger prowess/magecraft/spell payoffs -> "
        "copy or recur spells -> reduce spell costs -> keep the spell chain going"
    ),

    roles=[
        # ----- ROLE 1: SPELL PAYOFF -----
        EngineRole(
            name="spell_payoff",
            description="Benefits from casting instants and sorceries — prowess, magecraft, and similar",
            weight=1.2,
            matchers=[
                # Magecraft
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bmagecraft\b\s*(?:—|-)"),
                    0.90,
                    "Magecraft: triggers when you cast or copy instant/sorcery"
                ),
                # Prowess
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bprowess\b"),
                    0.85,
                    "Prowess: +1/+1 on noncreature spell cast"
                ),
                # "Whenever you cast an instant or sorcery" / "noncreature spell"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+(?:an?\s+)?(?:instant|sorcery|noncreature\s+spell|instant\s+or\s+sorcery)"),
                    0.90,
                    "Triggers whenever you cast instant/sorcery"
                ),
                # "Whenever you cast your second spell" / "third spell"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+your\s+(?:second|third|next)\s+spell"),
                    0.80,
                    "Triggers on casting multiple spells per turn"
                ),
                # "instant and sorcery spells you control" / "instants and sorceries you cast"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"instant\s+and\s+sorcery\s+(?:spells?|cards?)\s+you\s+(?:cast|control)\s+(?:cost|have|get|gain)"),
                    0.80,
                    "Enhances your instant/sorcery spells"
                ),
                # Storm
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"\bstorm\b"),
                    0.85,
                    "Storm: copies itself for each prior spell cast this turn"
                ),
            ],
        ),

        # ----- ROLE 2: SPELL COPY -----
        EngineRole(
            name="spell_copy",
            description="Copies instants and sorceries for extra value",
            weight=1.0,
            matchers=[
                # "Copy target instant or sorcery" / "you may copy it"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"copy\s+(?:target|that|it|a)\s+(?:instant|sorcery|spell|instant\s+or\s+sorcery)"),
                    0.85,
                    "Copies an instant or sorcery spell"
                ),
                # "Whenever you cast ... copy it"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+[^.]*?copy\s+(?:it|that\s+spell)"),
                    0.90,
                    "Triggered spell copying"
                ),
                # Fork/Reverberate pattern: "Copy target ... spell. You may choose new targets"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"copy\s+target\s+[^.]*?spell.*?(?:new\s+targets|choose\s+new)"),
                    0.80,
                    "Fork effect: copies a spell with new targets"
                ),
                # "If you would copy a spell, copy it an additional time"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:copy|copies)\s+[^.]*?(?:additional\s+time|twice|one\s+more\s+time)"),
                    0.90,
                    "Doubles spell copies"
                ),
            ],
        ),

        # ----- ROLE 3: COST REDUCTION -----
        EngineRole(
            name="spell_cost_reduction",
            description="Reduces the cost of instants and sorceries to enable more spells per turn",
            weight=0.9,
            matchers=[
                # "Instant and sorcery spells you cast cost {N} less"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:instant|sorcery|noncreature|instant\s+and\s+sorcery)\s+(?:spells?\s+)?(?:you\s+cast\s+)?cost\s+\{?\d\}?\s+less"),
                    0.90,
                    "Reduces cost of instants/sorceries"
                ),
                # "Spells you cast cost {1} less for each"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"spells?\s+you\s+cast\s+cost\s+[^.]*?less\s+(?:to\s+cast\s+)?for\s+each"),
                    0.85,
                    "Scaling spell cost reduction"
                ),
                # Affinity for instants
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"\baffinity\s+for\s+(?:instants?|sorceries?)"),
                    0.80,
                    "Affinity: cost reduction based on instant/sorcery count"
                ),
            ],
        ),

        # ----- ROLE 4: SPELL RECURSION -----
        EngineRole(
            name="spell_recursion",
            description="Returns instants and sorceries from graveyard for reuse",
            weight=0.8,
            matchers=[
                # "Return target instant or sorcery from your graveyard"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return\s+(?:target|a)\s+(?:instant|sorcery|instant\s+or\s+sorcery)\s+card\s+from\s+(?:your|a)\s+graveyard"),
                    0.80,
                    "Returns instant/sorcery from graveyard"
                ),
                # "You may cast ... from your graveyard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"you\s+may\s+cast\s+(?:instant|sorcery|noncreature|instant\s+and\s+sorcery)\s+(?:spells?|cards?)\s+from\s+your\s+graveyard"),
                    0.90,
                    "Cast instants/sorceries from graveyard"
                ),
                # Flashback
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bflashback\s+\{"),
                    0.75,
                    "Flashback: cast this spell again from graveyard"
                ),
                # "gains flashback" (Snapcaster Mage pattern)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:instant|sorcery)\s+card\s+in\s+your\s+graveyard\s+gains\s+flashback"),
                    0.80,
                    "Grants flashback to instant/sorcery in graveyard"
                ),
                # Jump-start
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bjump[\s-]start\b"),
                    0.70,
                    "Jump-start: cast from graveyard by discarding"
                ),
                # "Whenever you cast an instant or sorcery ... return"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:return|put)\s+[^.]*?(?:instant|sorcery)\s+card\s+from\s+your\s+graveyard"),
                    0.70,
                    "Returns instant/sorcery from graveyard"
                ),
                # Arclight Phoenix: returns from GY if you cast 3+ spells this turn
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"if\s+you(?:'ve|\s+have)\s+cast\s+(?:three|two|four|five|\d+)\s+or\s+more\s+(?:instant\s+and\s+sorcery\s+)?spells?\s+this\s+turn.*?return\s+[^.]*?from\s+your\s+graveyard"),
                    0.90,
                    "Returns from graveyard after casting N spells (Arclight Phoenix)"
                ),
            ],
        ),

        # ----- ROLE 5: CARD DRAW / SELECTION -----
        EngineRole(
            name="spell_draw",
            description="Draws cards or filters library to keep the spell chain going",
            weight=0.6,
            matchers=[
                # "Whenever you cast an instant or sorcery, draw a card"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+[^.]*?(?:instant|sorcery|noncreature).*?draw\s+(?:a|two|three|\d+)\s+card"),
                    0.85,
                    "Draw cards when casting instants/sorceries"
                ),
                # Cantrip pattern (the spell itself draws)
                # Cantrip: draws cards. Low confidence because this is extremely
                # broad — only contributes when combined with other spell roles.
                # Set to 0.25 so standalone cantrips score below C-tier noise.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:draw\s+(?:two|three|four|\d+)\s+card)"),
                    0.35,
                    "Draws multiple cards (fuel for spell chain)"
                ),
                # Scry/surveil + draw
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:scry|surveil)\s+\d+.*?draw"),
                    0.50,
                    "Filters and draws (spell selection)"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="spell_cast",
            description="Instants/sorceries being cast triggers various abilities",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:you\s+cast|a\s+player\s+casts)\s+(?:an?\s+)?(?:instant|sorcery|noncreature\s+spell)"),
                    0.70,
                    "Triggers on instant/sorcery cast"
                ),
            ],
        ),
        ImplicitEvent(
            name="instants_in_graveyard",
            description="Instants/sorceries accumulate in graveyard",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:number\s+of|for\s+each)\s+(?:instant|sorcery|instant\s+and/or\s+sorcery|instant\s+and\s+sorcery)\s+cards?\s+in\s+your\s+graveyard"),
                    0.75,
                    "Scales with instants/sorceries in graveyard"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"\bflashback\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 3h. REANIMATOR ENGINE
# ---------------------------------------------------------------------------

REANIMATOR_ENGINE = EngineTemplate(
    name="Reanimator",
    loop_description=(
        "Get big creatures into graveyard via discard/self-mill -> reanimate them cheaply -> "
        "exploit their ETB/attack triggers -> repeat with sacrifice and re-reanimate"
    ),

    roles=[
        # ----- ROLE 1: REANIMATION -----
        EngineRole(
            name="reanimation",
            description="Returns creatures from graveyard to the battlefield, bypassing mana costs",
            weight=1.5,
            matchers=[
                # "Return target creature card from a graveyard to the battlefield"
                # Handles qualifiers like "nonlegendary creature", "black creature", etc.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:return|put)\s+(?:target|a)\s+(?:\w+\s+)?creature\s+card\s+from\s+(?:a|your|the)\s+graveyard\s+(?:onto|to)\s+the\s+battlefield"),
                    0.90,
                    "Reanimates creature from graveyard to battlefield"
                ),
                # "Return all creature cards from your graveyard"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:return|put)\s+(?:all|each)\s+creature\s+cards?\s+from\s+(?:your|a)\s+graveyard\s+(?:onto|to)\s+the\s+battlefield"),
                    0.95,
                    "Mass reanimation from graveyard"
                ),
                # "You may put a creature card from your graveyard onto the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"you\s+may\s+(?:put|return)\s+(?:a|target)\s+creature\s+card\s+from\s+(?:a|your)\s+graveyard\s+(?:onto|to)\s+the\s+battlefield"),
                    0.85,
                    "Optional reanimation effect"
                ),
                # "Whenever ... put a creature card from your graveyard onto the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*(?:return|put)\s+[^.]*?creature\s+card\s+from\s+[^.]*?graveyard\s+(?:onto|to)\s+the\s+battlefield"),
                    0.90,
                    "Triggered reanimation"
                ),
                # Unearth
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bunearth\s+\{"),
                    0.65,
                    "Unearth: temporary reanimation from graveyard"
                ),
                # Reanimate pattern: "put ... creature card ... from graveyard"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:return|put)\s+[^.]*?(?:creature|permanent)\s+card[^.]*?from\s+[^.]*?graveyard[^.]*?(?:onto|to)\s+the\s+battlefield"),
                    0.75,
                    "Returns creature/permanent from graveyard to battlefield"
                ),
                # Broader graveyard-to-battlefield: catches alternative phrasings
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bgraveyard\b[^.]*?(?:onto|to)\s+the\s+battlefield\b"),
                    0.65,
                    "Graveyard to battlefield (broad phrasing)"
                ),
                # Victimize: "return the chosen cards to the battlefield"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return\s+(?:the\s+)?chosen\s+cards?\s+to\s+the\s+battlefield"),
                    0.90,
                    "Returns chosen graveyard cards to battlefield (Victimize)"
                ),
                # Animate Dead / Dance of the Dead: aura-based reanimation
                # "return enchanted creature card to the battlefield"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return\s+enchanted\s+creature\s+card\s+to\s+the\s+battlefield"),
                    0.90,
                    "Aura-based reanimation: returns enchanted creature (Animate Dead)"
                ),
            ],
        ),

        # ----- ROLE 2: SELF-MILL / ENABLER -----
        EngineRole(
            name="self_mill",
            description="Puts cards from library into graveyard to fuel reanimation targets",
            weight=1.0,
            matchers=[
                # "Mill N cards" / "put the top N cards into your graveyard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:mill|put)\s+(?:the\s+top\s+)?(?:\d+|X|two|three|four|five|six|seven|eight|ten)\s+cards?\s+(?:of\s+your\s+library\s+)?into\s+(?:your|the)\s+graveyard"),
                    0.80,
                    "Self-mill: puts cards from library into graveyard"
                ),
                # Surveil
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bsurveil\s+\d"),
                    0.65,
                    "Surveil: can put cards into graveyard from library top"
                ),
                # "Whenever you surveil" (repeated surveil)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+surveil"),
                    0.70,
                    "Triggers on surveil"
                ),
                # "Mill" keyword
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bmill\s+(?:\d+|X|two|three|four|five)"),
                    0.70,
                    "Mill: puts cards into graveyard"
                ),
                # Dredge
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bdredge\s+\d"),
                    0.85,
                    "Dredge: self-mills while recurring this card"
                ),
                # "Look at the top ... put any number into your graveyard"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"look\s+at\s+the\s+top\s+[^.]*?put\s+[^.]*?into\s+your\s+graveyard"),
                    0.65,
                    "Selective self-mill from library top"
                ),
                # Mill keyword (any form) — fills graveyard with reanimation targets
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bmills?\b"),
                    0.60,
                    "Mill keyword: puts cards into graveyard"
                ),
            ],
        ),

        # ----- ROLE 3: DISCARD ENABLER -----
        EngineRole(
            name="discard_enabler",
            description="Discards cards from hand to graveyard, putting reanimation targets there",
            weight=0.9,
            matchers=[
                # Looting: "draw ... discard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"draw\s+(?:a|two|three|\d+)\s+card[s]?.*?(?:then\s+)?discard\s+(?:a|two|that\s+many|\d+)\s+card"),
                    0.80,
                    "Looting: draw then discard (puts targets in graveyard)"
                ),
                # Rummaging: "discard ... draw"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"discard\s+(?:a|two|\d+)\s+card[s]?.*?draw\s+(?:a|two|that\s+many|\d+)\s+card"),
                    0.80,
                    "Rummaging: discard then draw"
                ),
                # "Discard a card:" activated ability
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"discard\s+(?:a|two|\d+)\s+card[s]?\s*:"),
                    0.75,
                    "Activated ability with discard cost"
                ),
                # "You may discard a card" (optional discard)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"you\s+may\s+discard\s+(?:a|two|\d+)\s+card"),
                    0.60,
                    "Optional discard effect"
                ),
                # Cycling
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bcycling\s+\{"),
                    0.50,
                    "Cycling: puts this card in graveyard"
                ),
                # Channel
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bchannel\s*(?:—|-)"),
                    0.50,
                    "Channel: discard for an effect"
                ),
                # Connive
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bconnive\b"),
                    0.70,
                    "Connive: draw and discard (selective graveyard fill)"
                ),
                # Entomb: search library and put directly into graveyard
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+[^,.]+,?\s+put\s+that\s+card\s+into\s+your\s+graveyard"),
                    0.90,
                    "Tutors directly to graveyard (Entomb)"
                ),
                # Buried Alive: search for up to N creatures, put them into GY
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+up\s+to\s+(?:three|two|four|\d+)\s+creature\s+cards?[^.]*?put\s+them\s+into\s+your\s+graveyard"),
                    0.90,
                    "Puts multiple creatures into graveyard (Buried Alive)"
                ),
            ],
        ),

        # ----- ROLE 4: BIG TARGETS -----
        EngineRole(
            name="reanimate_target",
            description="High-impact creatures worth reanimating — big bodies with ETB/attack triggers",
            weight=0.6,
            min_pool=8,
            matchers=[
                # "When ... enters the battlefield, destroy" / "exile" (powerful ETB)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters\s+the\s+battlefield.*?(?:destroy|exile|return|each\s+opponent)"),
                    0.55,
                    "Powerful ETB effect (good reanimation target)"
                ),
                # "Whenever ... attacks, each opponent"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?attacks.*?each\s+opponent"),
                    0.50,
                    "Attack trigger affecting opponents (good reanimate target)"
                ),
            ],
        ),

        # ----- ROLE 5: GRAVEYARD PAYOFF -----
        EngineRole(
            name="graveyard_payoff",
            description="Benefits from having many cards or creatures in graveyard",
            weight=0.7,
            matchers=[
                # "for each creature card in your graveyard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:for\s+each|equal\s+to\s+the\s+number\s+of)\s+(?:creature\s+)?cards?\s+in\s+your\s+graveyard"),
                    0.80,
                    "Scales with cards in graveyard"
                ),
                # Delirium
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bdelirium\b"),
                    0.60,
                    "Delirium: bonus for 4+ card types in graveyard"
                ),
                # Threshold
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bthreshold\b"),
                    0.55,
                    "Threshold: bonus for 7+ cards in graveyard"
                ),
                # "gets +1/+1 for each creature card in your graveyard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"gets?\s+\+\d+/\+\d+\s+for\s+each\s+[^.]*?(?:card|creature)\s+[^.]*?in\s+(?:your|a)\s+graveyard"),
                    0.75,
                    "P/T scales with graveyard count"
                ),
                # "As long as there are N or more cards in your graveyard"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"as\s+long\s+as\s+there\s+are\s+\d+\s+or\s+more\s+cards?\s+in\s+your\s+graveyard"),
                    0.60,
                    "Threshold-style graveyard bonus"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="graveyard_fill",
            description="Cards accumulate in graveyard from self-mill and discard",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:number\s+of|for\s+each)\s+(?:creature\s+)?cards?\s+in\s+your\s+graveyard"),
                    0.70,
                    "Scales with graveyard size"
                ),
            ],
        ),
        ImplicitEvent(
            name="creature_etb",
            description="Reanimated creatures entering the battlefield trigger ETB abilities",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+creature\s+enters\s+the\s+battlefield\s+under\s+your\s+control"),
                    0.65,
                    "Triggers on creature ETB (from reanimation)"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        # Broad reanimation phrasing — catches Victimize, Exhume variants lacking keyword.
        # reanimate/exhume/dredge/mills?/enchant-creature-card markers removed: fully
        # shadowed by role matchers and caused majority-dead WARN.
        _p(r"\bgraveyard\b.*\b(?:battlefield|return|onto)\b"),
        _p(r"\b(?:return|put)s?\b[^.]*?\bcreature\s+card\b[^.]*?\bgraveyard\b"),
    ],

    tier_thresholds=(3.5, 2.5, 1.2, 0.3),  # Lowered S from 4.0: only 1 card above 4.0, next at 3.58
)


# ---------------------------------------------------------------------------
# 3i. BLINK / FLICKER ENGINE
# ---------------------------------------------------------------------------

BLINK_ENGINE = EngineTemplate(
    name="Blink",
    loop_description=(
        "Play creatures with powerful ETB effects -> blink/flicker them to re-trigger ETB -> "
        "generate value (tokens, removal, draw) -> blink again for repeated value"
    ),

    roles=[
        # ----- ROLE 1: BLINK ENABLER -----
        EngineRole(
            name="blink_enabler",
            description="Exiles and returns creatures to re-trigger enter-the-battlefield abilities",
            weight=1.5,
            matchers=[
                # "Exile target creature you control, then return it/that card/those cards to the battlefield"
                # Flexible: handles "non-Angel creature", "up to one other target creature", etc.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"exile\s+[^.]*?(?:creature|permanent)[^.]*?(?:you\s+(?:control|own))?[^.]*?(?:then\s+)?return\s+(?:it|that\s+card|them|those\s+cards?)\s+to\s+the\s+battlefield"),
                    0.90,
                    "Blink: exiles and returns a creature (re-triggers ETB)"
                ),
                # "Exile ... return it/those cards to the battlefield at the beginning of"
                # Allows period between exile and return (Yorion-style multi-sentence blink)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"exile\s+[^.]*?(?:creature|permanent)[^.]*?return\s+(?:it|that\s+card|them|those\s+cards?)\s+to\s+the\s+battlefield.*?(?:at\s+the\s+beginning|end\s+of\s+turn|next\s+end\s+step)"),
                    0.85,
                    "Delayed blink: exiles, returns at end step"
                ),
                # Multi-sentence blink: "exile ... permanents ... [period] Return those cards to the battlefield"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"exile\s+[^|]*?(?:creature|permanent).*?return\s+(?:it|that\s+card|them|those\s+cards?)\s+to\s+the\s+battlefield"),
                    0.80,
                    "Blink: exiles permanents and returns them (may be delayed)"
                ),
                # "Flicker" / exile and immediately return (flexible creature qualifier)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"exile\s+[^.]*?(?:creature|permanent)[^.]*?return\s+(?:it|that\s+card|those\s+cards?)"),
                    0.80,
                    "Flicker effect (exile + return)"
                ),
                # Repeatable blink: "{cost}: Exile target creature ... return"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{.*?\}\s*:.*?exile\s+[^.]*?(?:creature|permanent)[^.]*?return"),
                    0.90,
                    "Activated blink ability (repeatable)"
                ),
                # "Whenever ... exile ... return"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*?exile\s+[^.]*?(?:creature|permanent)[^.]*?return\s+(?:it|that|them)"),
                    0.85,
                    "Triggered blink effect"
                ),
                # Phase out (functional blink)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:target|a)\s+(?:creature|permanent)\s+(?:you\s+control\s+)?phases?\s+out"),
                    0.60,
                    "Phase out: functional blink (re-triggers ETB on phase-in)"
                ),
            ],
        ),

        # ----- ROLE 2: ETB PAYOFF -----
        EngineRole(
            name="etb_payoff",
            description="Has a powerful enter-the-battlefield ability worth re-triggering via blink",
            weight=1.0,
            matchers=[
                # High-value ETB: destroy, exile, or remove something
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?[,.].*?(?:destroy\s+(?:target|all|each)|exile\s+(?:target|all|each))"),
                    0.85,
                    "ETB removal (destroy/exile) — high blink value"
                ),
                # ETB: draw cards
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?[,.].*?draw\s+(?:a|two|three|\d+)\s+card"),
                    0.85,
                    "ETB draw — repeatable card advantage via blink"
                ),
                # ETB: create tokens
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?[,.].*?create\s+(?:a |an |\d+ |two |three ).*?token"),
                    0.80,
                    "ETB token creation — generates board presence on blink"
                ),
                # ETB: search library (tutor/ramp)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?[,.].*?search\s+your\s+library"),
                    0.80,
                    "ETB tutor/search — repeatable library search via blink"
                ),
                # ETB: return from graveyard
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?[,.].*?return\s+(?:target|a|all)[^.]*?from\s+(?:your|a)\s+graveyard"),
                    0.80,
                    "ETB recursion — repeatable graveyard retrieval via blink"
                ),
                # ETB: damage/drain opponents
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?[,.].*?(?:each\s+opponent\s+loses|deals?\s+\d+\s+damage\s+to\s+(?:each|any|target))"),
                    0.80,
                    "ETB drain/damage — repeatable life pressure via blink"
                ),
                # "you may" ETB with lasting value
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?.*?you\s+may\s+(?:destroy|exile|return|draw|create|search)"),
                    0.75,
                    "Optional ETB with lasting value effect"
                ),
                # ETB: gain significant life (4+)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+[^.]*?enters(?:\s+the\s+battlefield)?[,.].*?gain\s+(?:[4-9]|\d{2,})\s+life"),
                    0.65,
                    "ETB lifegain (significant amount, worth re-triggering)"
                ),
                # "Enters with counters" (refreshes on blink)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"enters(?:\s+the\s+battlefield)?\s+with\s+(?:[3-9]|\d{2,}|X)\s+(?:\+1/\+1\s+counter|charge\s+counter)"),
                    0.60,
                    "Enters with many counters (refreshes on blink)"
                ),
            ],
        ),

        # ----- ROLE 3: ETB MULTIPLIER -----
        EngineRole(
            name="etb_multiplier",
            description="Doubles or enhances ETB triggers for maximum blink value",
            weight=1.3,
            min_pool=8,
            matchers=[
                # Panharmonicon: "If a permanent entering causes a triggered ability, that ability triggers an additional time"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:permanent|creature|artifact)\s+entering\s+(?:the\s+battlefield\s+)?(?:causes|triggers?)\s+[^.]*?(?:additional\s+time|twice|one\s+more\s+time)"),
                    0.95,
                    "Doubles ETB triggers (Panharmonicon effect)"
                ),
                # "Triggered abilities trigger an additional time"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"triggered\s+abilities?\s+[^.]*?trigger\s+(?:an\s+additional|one\s+more)\s+time"),
                    0.90,
                    "Doubles triggered abilities"
                ),
                # "If ... would enter the battlefield, it enters with ... additional"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"enters?\s+the\s+battlefield\s+with\s+[^.]*?additional"),
                    0.70,
                    "Enhances enter-the-battlefield effects"
                ),
            ],
        ),

        # ----- ROLE 4: BOUNCE / SELF-BOUNCE -----
        EngineRole(
            name="bounce_enabler",
            description="Returns creatures to hand to replay for ETB triggers (slower blink alternative)",
            weight=0.7,
            matchers=[
                # "Return target creature you control to its owner's hand"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:target|a)\s+(?:creature|permanent|nonland\s+permanent)\s+(?:you\s+control\s+)?to\s+(?:its|your)\s+owner(?:'s|s')\s+hand"),
                    0.70,
                    "Bounces your creature to hand (replay for ETB)"
                ),
                # Self-bounce: "Return ~ to its owner's hand"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:this\s+creature|~)\s+to\s+(?:its|your)\s+owner(?:'s|s')\s+hand"),
                    0.75,
                    "Self-bounce (can replay for ETB)"
                ),
                # "Whenever ... return ... to your hand"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*return\s+[^.]*?to\s+(?:its|your)\s+owner(?:'s|s')?\s+hand"),
                    0.65,
                    "Triggered bounce effect"
                ),
                # Ninjutsu (return creature to hand as part of cost)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bninjutsu\s+\{"),
                    0.60,
                    "Ninjutsu: bounces attacker to hand (enables replay)"
                ),
            ],
        ),

        # ----- ROLE 5: ETB DRAW / VALUE -----
        EngineRole(
            name="etb_value",
            description="Triggers that generate value whenever creatures enter the battlefield",
            weight=1.0,
            matchers=[
                # "Whenever a creature enters the battlefield under your control, draw/create/gain"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+creature\s+enters\s+the\s+battlefield\s+under\s+your\s+control.*?(?:draw|create|gain|deal|put|scry)"),
                    0.85,
                    "Generates value on each creature ETB"
                ),
                # "Whenever a creature enters the battlefield under your control" (generic)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:creature|nontoken\s+creature)\s+enters\s+the\s+battlefield\s+under\s+your\s+control"),
                    0.70,
                    "Triggers on creature ETB (value engine)"
                ),
                # "Whenever a permanent enters the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:permanent|nontoken\s+permanent)\s+enters\s+the\s+battlefield"),
                    0.65,
                    "Triggers on any permanent ETB"
                ),
                # Alliance keyword
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\balliance\b\s*(?:—|-)"),
                    0.80,
                    "Alliance: triggers on creature ETB"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="creature_etb",
            description="Creatures repeatedly enter the battlefield from blinking",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:creature|permanent)\s+enters\s+the\s+battlefield"),
                    0.70,
                    "Triggers on creature/permanent ETB"
                ),
            ],
        ),
        ImplicitEvent(
            name="leave_battlefield",
            description="Creatures leaving the battlefield (exile step of blink) triggers leave-abilities",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+(?:creature|permanent)\s+(?:you\s+control\s+)?leaves\s+the\s+battlefield"),
                    0.65,
                    "Triggers when creatures leave the battlefield"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"exile.*return.*battlefield"),
        _p(r"\balliance\b"),
    ],

    # Calibration finding: (4.0, 2.5, 1.2, 0.3) produced 0 S-tier cards.
    # Blink regex patterns are narrow and multi-role is rare, so the
    # highest scoring cards max out around 3.9. Lowered S to 3.5 to
    # promote the top multi-role blink pieces (Restoration Angel etc.).
    tier_thresholds=(3.5, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 12. ENERGY ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# The Kaladesh-era energy mechanic: generate {E} counters, spend them on
# activated/triggered abilities for value. Unlike most engines, the "fuel"
# ({E} counters) is a player resource, not a permanent — there's no
# artifact token to sacrifice or creature to blink. The loop is:
#   Generate {E} -> Spend {E} on abilities -> Amplify {E} production ->
#   Payoff from {E} accumulation -> Sustain the loop
#
# The {E} symbol appears literally as {E} in Scryfall Oracle text, which
# makes regex detection unusually clean — false positive rate should be
# near zero since no other mechanic uses this symbol.

ENERGY_ENGINE = EngineTemplate(
    name="Energy",
    loop_description=(
        "Generate {E} counters -> spend {E} on activated/triggered abilities -> "
        "amplify {E} production -> payoff from {E} accumulation -> sustain the loop"
    ),

    # ==================== PRIMARY ROLES ====================
    roles=[
        # ----- ROLE 1: ENERGY PAYOFF -----
        # Cards that spend {E} for direct value — damage, counters, card draw,
        # tokens. This is the core win condition role. The reason this outweighs
        # energy_producer: raw {E} generation without a payoff is just
        # accumulation with no impact on the board state.
        EngineRole(
            name="energy_payoff",
            description="Spends {E} for direct value — damage, counters, card draw, tokens",
            weight=1.3,
            matchers=[
                # Multi-{E} cost followed by a payoff effect: "Pay {E}{E}, ..."
                # or "{E}{E}{E}: ..." — the core energy sink pattern.
                # Tuned to require 2+ {E} in the cost to avoid matching trivial
                # single-{E} cantrip effects that barely qualify as payoffs.
                # Verb list includes cast (Aetherworks Marvel free-cast),
                # untap (Lightning Runner extra combat), look/search
                # (selection effects), plus standard payoff verbs.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{E\}\s*\{E\}[^.]*?(?:deal|damage|create|draw|put|destroy|exile|gain|lose|counter|return|cast|untap|look|search|additional|target|each\s+opponent)"),
                    0.90,
                    "Multi-{E} cost with payoff effect (damage, tokens, draw, etc.)"
                ),
                # "Whenever you get one or more {E}" triggers — cards that
                # chain off energy gain for additional value. Aetherworks Marvel
                # pattern: energy gain itself becomes the trigger.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+get\s+(?:one\s+or\s+more\s+)?\{E\}"),
                    0.90,
                    "Triggers whenever you gain {E} — energy-gain payoff"
                ),
                # Generic "Pay {E}" patterns: single-{E} activations that still
                # provide repeatable value. Lower confidence than multi-{E}
                # because a single {E} cost is cheaper and less committal.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"pay\s+\{E\}[^.]*?(?:deal|damage|create|draw|put|destroy|exile|gain|counter|return|cast|untap|look|search|additional|target|each\s+opponent)"),
                    0.75,
                    "Pay {E} for a payoff effect (single energy cost)"
                ),
                # Scales-with-energy effects: "X is equal to the number of {E}"
                # or "for each {E} counter you have" — these are MULTIPLIER
                # because the payoff grows with energy banked. Dynavolt Tower,
                # Aethersquall Ancient pattern.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:equal\s+to|for\s+each)\s+(?:the\s+number\s+of\s+)?\{E\}\s*(?:counter)?"),
                    0.85,
                    "Scales with {E} count — multiplier payoff"
                ),
            ],
        ),

        # ----- ROLE 2: ENERGY PRODUCER -----
        # Cards that generate {E} counters reliably. The fuel role.
        # Weight 1.0 (baseline) because producers without payoffs just
        # bank energy — valuable but not a win condition.
        EngineRole(
            name="energy_producer",
            description="Generates {E} counters reliably — the fuel for energy payoffs",
            weight=1.0,
            matchers=[
                # Core pattern: "you get {E}" or "you get {E}{E}" etc.
                # This is the most common energy generation template in
                # Kaladesh/Aether Revolt. Matches both "you get {E}" and
                # "you get {E}{E}{E}".
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"you\s+get\s+\{E\}"),
                    0.90,
                    "Direct {E} generation: 'you get {E}'"
                ),
                # Triggered production: "Whenever ~ attacks/enters/deals damage
                # ... you get {E}". The trigger context makes this reliably
                # repeatable rather than one-shot.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b[^.]*?(?:attack|enters|deals?\s+(?:combat\s+)?damage)[^.]*?you\s+get\s+\{E\}"),
                    0.85,
                    "Triggered {E} production (attack/ETB/damage)"
                ),
                # ETB-only production: "When ~ enters the battlefield, you get
                # {E}{E}". ONE_SHOT because it only fires once unless blinked.
                # Fabricate-era cards like Aethertorch Renegade.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+\S+\s+enters[^.]*?you\s+get\s+\{E\}"),
                    0.70,
                    "ETB {E} generation (one-shot unless blinked)"
                ),
                # Upkeep production: "At the beginning of your upkeep, you get
                # {E}". Reliable recurring fuel every turn.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"at\s+the\s+beginning\s+of\s+(?:your|each)\s+(?:upkeep|end\s+step)[^.]*?you\s+get\s+\{E\}"),
                    0.80,
                    "Recurring {E} production on upkeep/end step"
                ),
            ],
        ),

        # ----- ROLE 3: ENERGY AMPLIFIER -----
        # Cards that double or multiply {E} production. Highest weight (1.5)
        # because energy doubling is the loop accelerant — equivalent to a
        # token doubler in Mutagen. Very few cards do this, but when they
        # exist they're the engine's S-tier enablers.
        EngineRole(
            name="energy_amplifier",
            description="Doubles or multiplies {E} production — the loop accelerant",
            weight=1.5,
            min_pool=8,
            matchers=[
                # Replacement effect: "If you would get one or more {E}...
                # get that many plus one" / "twice that many" / "double".
                # This is the Panharmonicon-equivalent for energy.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if\s+you\s+would\s+get\s+(?:one\s+or\s+more\s+)?\{E\}[^.]*?(?:plus|additional|twice|double)"),
                    0.95,
                    "Replacement effect: amplifies {E} generation"
                ),
                # Triggered doubling: "Whenever you get {E}, you get {E}"
                # additional. Not a replacement effect but still amplifies.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"whenever\s+you\s+get\s+(?:one\s+or\s+more\s+)?\{E\}[^.]*?(?:you\s+get|get\s+that\s+many\s+plus)\s+\{E\}"),
                    0.90,
                    "Triggered {E} doubling on energy gain"
                ),
                # Cost reduction for energy-spending abilities: makes each {E}
                # go further, which is functionally amplification. "Activated
                # abilities that cost {E} cost {E} less" or similar.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:cost|costs?)\s+\{E\}\s*(?:less|fewer)"),
                    0.85,
                    "Reduces {E} costs — functional amplification"
                ),
            ],
        ),

        # ----- ROLE 4: ENERGY STORAGE -----
        # Cards that enable banking large amounts of {E} or transferring it.
        # Weight 0.7 (niche): most energy cards already bank naturally since
        # {E} counters persist on the player. This role covers cards that
        # specifically MOVE or EXCHANGE energy, or that generate large {E}
        # reserves without an immediate spend requirement.
        EngineRole(
            name="energy_storage",
            description="Enables banking or transferring large {E} reserves",
            weight=0.7,
            matchers=[
                # Moving energy counters between players/permanents
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"move\s+[^.]*?\{E\}\s*counter"),
                    0.75,
                    "Moves {E} counters"
                ),
                # Exchange energy patterns
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"exchange\s+[^.]*?\{E\}"),
                    0.70,
                    "Exchanges {E} counters"
                ),
                # High natural {E} generation without mandatory spend:
                # cards that dump 3+ {E} per activation/trigger but don't
                # require spending them immediately. Detects "{E}{E}{E}" or
                # more in a generation clause (not a cost clause).
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"you\s+get\s+\{E\}\s*\{E\}\s*\{E\}"),
                    0.65,
                    "High {E} generation (3+) without mandatory spend — banking enabler"
                ),
            ],
        ),

        # ----- ROLE 5: ENERGY SYNERGY -----
        # Cards that care about having energy or reward energy-adjacent
        # mechanics. Kaladesh's Servo/Thopter tokens often appear alongside
        # energy, so artifact token creation gets a low-confidence match.
        EngineRole(
            name="energy_synergy",
            description="Cards that reward having {E} or pair with energy-adjacent mechanics",
            weight=0.8,
            min_pool=8,
            matchers=[
                # "For each {E} you have" scaling effects — these get better
                # the more energy you've banked, rewarding the storage game.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"for\s+each\s+\{E\}\s*(?:counter\s+)?you\s+have"),
                    0.80,
                    "Scales with total {E} count"
                ),
                # Conditional bonuses: "If you have at least {E}{E}{E}"
                # or "if you control ... energy" — threshold-gated effects.
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"if\s+you\s+(?:have|control)\s+(?:at\s+least\s+)?\{E\}\s*\{E\}"),
                    0.70,
                    "Conditional bonus gated on {E} threshold"
                ),
                # Servo/Thopter token creation that pairs with energy payoffs.
                # Lower confidence (0.55) because these aren't energy cards
                # per se — they're artifact token producers from the same
                # Kaladesh ecosystem. Only counts as energy_synergy when
                # the card also has some other energy connection (multi-role
                # bonus will naturally boost cards that do both).
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a|an|\d+|two|three)\s+(?:\d+/\d+\s+)?(?:colorless\s+)?(?:Servo|Thopter)\s+(?:artifact\s+)?(?:creature\s+)?token"),
                    0.55,
                    "Servo/Thopter token creation — Kaladesh-era energy ecosystem"
                ),
            ],
        ),
    ],

    # ==================== IMPLICIT EVENTS ====================
    implicit_events=[
        # ----- EVENT 1: ENERGY GAINED -----
        # Every {E} production fires this. Cards that trigger off energy
        # gain get free value whenever the engine cycles.
        ImplicitEvent(
            name="energy_gained",
            description="Every {E} production event triggers energy-gain payoffs",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+get\s+(?:one\s+or\s+more\s+)?\{E\}"),
                    0.85,
                    "Triggers on energy gain"
                ),
            ],
        ),

        # ----- EVENT 2: ENERGY SPENT -----
        # The spend step fires this. Cards that trigger off paying energy.
        # Lower weight than energy_gained because fewer cards trigger on
        # the spend side vs. the gain side.
        ImplicitEvent(
            name="energy_spent",
            description="Spending {E} triggers energy-spent payoffs",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+(?:pay|spend)\s+\{E\}"),
                    0.75,
                    "Triggers when {E} is spent"
                ),
            ],
        ),

        # ----- EVENT 3: ARTIFACT ETB -----
        # Energy engines (Kaladesh era) produce Servo and Thopter tokens
        # constantly. Artifact ETB triggers fire off these. Matchers
        # copied from Mutagen's artifact_etb implicit event since the
        # mechanical trigger is identical.
        ImplicitEvent(
            name="artifact_etb",
            description="Servo/Thopter token creation fires artifact-ETB triggers",
            weight=0.5,
            matchers=[
                # Post-2022 templating: "Whenever an artifact enters"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"(?:an|another|a\s+nontoken)\s+artifact\b"
                        r"[^.]*?\benters\b"
                    ),
                    0.75,
                    "Triggers when an artifact enters — Servo/Thopter tokens fire this"
                ),
                # Legacy templating: "enters the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"(?:an|another|a\s+nontoken)\s+artifact\b"
                        r"[^.]*?enters\s+the\s+battlefield"
                    ),
                    0.70,
                    "Triggers on artifact ETB (legacy templating)"
                ),
                # Token-specific variant: treasure/clue/food/servo/thopter
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"\b(?:a|another)\s+(?:treasure|clue|food|blood|servo|thopter|token)\b"
                        r"[^.]*?\benters\b"
                    ),
                    0.65,
                    "Triggers when a servo/thopter/artifact token enters"
                ),
            ],
        ),
    ],

    # No tribal synergy for Energy — Kaladesh creature types (Construct,
    # Servo, Thopter) are too generic to add meaningful signal above noise.
    tribal=None,

    # ==================== ESCALATION MARKERS ====================
    # Patterns the regex layer historically misses for energy cards.
    # These trigger LLM escalation when regex scores 0 but the text
    # contains these markers.
    escalation_markers=[
        # Replacement effects on energy gain — regex often misses the
        # "instead" framing because it doesn't pattern-match conditional
        # replacement well.
        _p(r"\bif\s+you\s+would\s+get\b"),
        # Alternative generation: "instead get {E}{E}" etc.
        _p(r"\binstead\s+get\b"),
        # Complex multi-{E} cost patterns with 3+ {E} symbols that may
        # not match the simpler two-{E} regex above.
        _p(r"\{E\}[^,.)]*\{E\}[^,.)]*\{E\}"),
        # Cards that reference "energy counter" as a noun rather than
        # using the {E} symbol — older or non-standard templating.
        _p(r"\benergy\s+counter"),
    ],

    tier_thresholds=(4.2, 2.5, 1.2, 0.3),  # Calibrated: cluster at 4.04 pushed to A, prevents S>A inversion
)


# ---------------------------------------------------------------------------
# 13. ENCHANTRESS ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# The Enchantress archetype: play enchantments, draw cards off enchantment
# ETBs (constellation / enchantress triggers), accumulate value through
# enchantment density. The loop is:
#   Cast enchantment -> trigger enchantress draws -> find more enchantments
#   -> constellation payoffs fire -> enchantment-matters scaling -> repeat
#
# Distinct from other engines because the fuel IS the payoff trigger: each
# enchantment you cast is both board development and card draw. The engine
# rewards high enchantment density in deck construction.

ENCHANTRESS_ENGINE = EngineTemplate(
    name="Enchantress",
    loop_description=(
        "Cast enchantment -> trigger enchantress draw -> find more enchantments -> "
        "constellation/enchantment-ETB payoffs fire -> enchantment-count scaling -> repeat"
    ),

    roles=[
        # ----- ROLE 1: ENCHANTRESS DRAW -----
        # The namesake effect: draw a card whenever you cast/play an
        # enchantment. Argothian Enchantress, Enchantress's Presence,
        # Sythis. This is the engine's card advantage loop.
        EngineRole(
            name="enchantress_draw",
            description="Draws cards when enchantments are cast or enter — the card advantage engine",
            weight=1.3,
            matchers=[
                # "Whenever you cast an enchantment spell" / "whenever you
                # play an enchantment" — the classic enchantress trigger
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+(?:cast|play)\s+(?:an?\s+)?enchantment\s+spell[^.]*?draw"),
                    0.95,
                    "Classic enchantress: draw on enchantment cast"
                ),
                # "Whenever an enchantment enters the battlefield under your
                # control, draw a card" — constellation-style draw
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?enchantment\s+(?:you\s+control\s+)?enters[^.]*?draw"),
                    0.90,
                    "Draw on enchantment ETB (constellation-style)"
                ),
                # Broader: "Whenever an enchantment enters" + any value
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?enchantment\s+(?:you\s+control\s+)?enters"),
                    0.70,
                    "Triggers on enchantment ETB (general value)"
                ),
            ],
        ),

        # ----- ROLE 2: CONSTELLATION PAYOFF -----
        # Cards with constellation or enchantment-ETB triggers that do
        # something other than draw. Damage, tokens, counters, removal.
        EngineRole(
            name="constellation_payoff",
            description="Payoff effects triggered by enchantments entering the battlefield",
            weight=1.2,
            matchers=[
                # Constellation keyword
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bconstellation\b"),
                    0.90,
                    "Constellation: triggers on enchantment ETB"
                ),
                # "Whenever an enchantment enters ... [payoff]" (not draw)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?enchantment\s+(?:you\s+control\s+)?enters[^.]*?(?:create|put|deal|damage|gain|lose|exile|destroy|counter|return|target)"),
                    0.85,
                    "Enchantment ETB with non-draw payoff"
                ),
                # "Whenever you cast an enchantment spell" + non-draw payoff
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+(?:an?\s+)?enchantment\s+spell[^.]*?(?:create|put|deal|damage|gain|lose|exile|destroy|counter|return|target)"),
                    0.85,
                    "Enchantment cast trigger with non-draw payoff"
                ),
            ],
        ),

        # ----- ROLE 3: ENCHANTMENT COUNT -----
        # Cards that scale with the number of enchantments you control.
        # Sphere of Safety, Ethereal Armor, Sigil of the Empty Throne.
        EngineRole(
            name="enchantment_count",
            description="Scales with number of enchantments you control — rewards density",
            weight=1.0,
            matchers=[
                # "for each enchantment you control"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"for\s+each\s+enchantment\s+you\s+control"),
                    0.90,
                    "Scales with enchantment count"
                ),
                # "equal to the number of enchantments"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"equal\s+to\s+the\s+number\s+of\s+enchantments"),
                    0.90,
                    "Power/toughness equal to enchantment count"
                ),
                # "gets +1/+1 for each enchantment" / "gets +1/+1 for each aura"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"gets?\s+\+\d+/\+\d+\s+for\s+each\s+(?:enchantment|aura)"),
                    0.85,
                    "Stat bonus per enchantment/aura"
                ),
                # "the number of enchantments you control" — Sphere of Safety pattern
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:the\s+)?number\s+of\s+enchantments\s+you\s+control"),
                    0.85,
                    "Scales with number of enchantments you control"
                ),
                # "If you control an enchantment" / "as long as you control an enchantment"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:if|as\s+long\s+as)\s+you\s+control\s+(?:an?\s+)?enchantment"),
                    0.60,
                    "Conditional bonus for controlling enchantments"
                ),
            ],
        ),

        # ----- ROLE 4: ENCHANTMENT RECURSION -----
        # Cards that return enchantments from graveyard or provide
        # enchantment-specific tutoring. Keeps the engine fueled.
        EngineRole(
            name="enchantment_recursion",
            description="Returns enchantments from graveyard or tutors for enchantments",
            weight=1.5,
            matchers=[
                # "Return target enchantment card from your graveyard" (Starfield of Nyx, etc.)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:target|a)\s+enchantment\s+card\s+from\s+(?:your|a)\s+graveyard"),
                    0.80,
                    "Returns enchantment from graveyard"
                ),
                # "Return all enchantment cards from your graveyard" (Replenish, Open the Vaults)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return\s+all\s+(?:\w+\s+(?:and\s+))?enchantment\s+cards?\s+from\s+(?:your|all\s+players'|each\s+player's)\s+graveyard"),
                    0.85,
                    "Mass-returns enchantments from graveyard"
                ),
                # "Search your library for an enchantment card"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+(?:an?\s+)?enchantment\s+card"),
                    0.75,
                    "Tutors for enchantments"
                ),
                # "Put an enchantment card from your hand onto the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put\s+(?:an?\s+)?enchantment\s+card\s+from\s+your\s+hand\s+onto\s+the\s+battlefield"),
                    0.70,
                    "Cheats enchantments into play"
                ),
            ],
        ),

        # ----- ROLE 5: AURA SYNERGY -----
        # Cards that specifically reward aura-based strategies. Kor
        # Spiritdancer, Sram, Light Paws. Auras are enchantments that
        # trigger enchantress effects while also providing board presence.
        EngineRole(
            name="aura_synergy",
            description="Rewards playing auras specifically — draws, buffs, or recursion on aura cast/attach",
            weight=0.9,
            matchers=[
                # "Whenever you cast an Aura spell" — also catches
                # Sram-style comma lists: "an Aura, Equipment, or Vehicle spell"
                # Uses a simpler approach: "cast" + "Aura" anywhere before "spell"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+(?:an?\s+)?(?:\w+,?\s+)*?aura[^.]*?\bspell"),
                    0.90,
                    "Triggers on aura cast (including comma-list subtypes)"
                ),
                # "Whenever an Aura becomes attached"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?aura\s+(?:becomes?\s+attached|enters\s+the\s+battlefield\s+attached)"),
                    0.85,
                    "Triggers on aura attachment"
                ),
                # "Auras you control" scaling
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"for\s+each\s+aura\s+(?:you\s+control|attached\s+to)"),
                    0.80,
                    "Scales with aura count"
                ),
                # Totem armor or aura protection
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\btotem\s+armor\b"),
                    0.60,
                    "Totem armor: aura-based protection"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="enchantment_etb",
            description="Each enchantment cast triggers ETB effects",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?(?:enchantment|permanent)\s+(?:you\s+control\s+)?enters"),
                    0.70,
                    "Triggers on enchantment/permanent ETB"
                ),
            ],
        ),
        ImplicitEvent(
            name="enchantment_leaves",
            description="Enchantment removal or sacrifice triggers leave-the-battlefield effects",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?enchantment\s+(?:you\s+control\s+)?(?:is\s+put\s+into|leaves|goes\s+to)"),
                    0.65,
                    "Triggers when enchantments leave the battlefield"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"\baura\b.*\battach"),
        _p(r"\benchantment\b.*\benchantment\b"),
    ],

    tier_thresholds=(5.0, 2.0, 1.2, 0.3),  # Bimodal scores: multi-role 4.2+, single-role <2.5. Raised S, lowered A.
)


# ---------------------------------------------------------------------------
# 14. MILL ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# The Mill archetype: put cards from libraries into graveyards, then either
# win by library depletion or leverage graveyard size for payoffs. The loop:
#   Mill opponent's library -> trigger mill payoffs (damage, tokens) ->
#   graveyard-size scaling -> self-mill for fuel -> repeat
#
# Two sub-strategies: offensive mill (deplete opponent) and graveyard-size
# payoffs (e.g., Consuming Aberration). Both share the same engine because
# the mill action fuels both win conditions.

MILL_ENGINE = EngineTemplate(
    name="Mill",
    loop_description=(
        "Mill cards from libraries -> trigger mill payoffs (damage, tokens, exile) -> "
        "graveyard-size scaling effects -> self-mill for additional fuel -> repeat"
    ),

    roles=[
        # ----- ROLE 1: MILL ENGINE -----
        # Cards that actively mill — the fuel. Hedron Crab, Mesmeric Orb,
        # Bruvac, Glimpse the Unthinkable.
        EngineRole(
            name="mill_engine",
            description="Actively mills cards from libraries — the fuel for the archetype",
            weight=1.2,
            matchers=[
                # "mills X cards" / "mill X cards" (post-2020 keyword)
                # Includes spelled-out numbers (one through twenty) because
                # Scryfall Oracle text uses words not digits for small numbers.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:target\s+(?:player|opponent)\s+)?mills?\s+(?:\d+|X|that\s+many|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|half)\s+cards?"),
                    0.90,
                    "Direct mill: 'mills N cards'"
                ),
                # "put the top X cards of ... library into ... graveyard"
                # (pre-keyword templating)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put\s+the\s+top\s+(?:\d+|X)\s+cards?\s+of\s+[^.]*?library\s+into\s+[^.]*?graveyard"),
                    0.85,
                    "Pre-keyword mill: put top N cards into graveyard"
                ),
                # "each opponent mills"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"each\s+opponent\s+mills?\s+(?:\d+|X|a\s+card|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|twenty|half)"),
                    0.90,
                    "Mass mill: each opponent mills"
                ),
                # "exiles cards from the top of their library until" — Tasha's Hideous Laughter
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"exiles?\s+cards?\s+from\s+the\s+top\s+of\s+[^.]*?library\s+until"),
                    0.85,
                    "Exile-based mill (Tasha's Hideous Laughter)"
                ),
                # Triggered mill: "Whenever ... mill"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b[^.]*?mills?\s+(?:\d+|X|that\s+many|a\s+card|one|two|three|four|five|six|seven|eight|nine|ten|twelve|thirteen|fifteen|twenty|half)\s+cards?"),
                    0.80,
                    "Triggered mill effect"
                ),
                # Landfall mill: Hedron Crab pattern — "mills three cards"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+land\s+enters[^.]*?mills?\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"),
                    0.85,
                    "Landfall-triggered mill"
                ),
                # Traumatize: "mills half their/your library" (no "cards" after "half")
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"mills?\s+half\s+(?:of\s+)?(?:their|your|a\s+player's|target\s+player's)\s+library"),
                    0.90,
                    "Mills half a player's library (Traumatize)"
                ),
                # "top N cards of their/your library" — catches pre-keyword mill phrasing with any number
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\btop\s+(?:\w+\s+)?cards?\s+of\s+(?:their|your|a)\s+library\b"),
                    0.65,
                    "Top-of-library mill (pre-keyword broad phrasing)"
                ),
                # Mill keyword (broad) — catches any remaining mill mentions
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bmills?\b"),
                    0.70,
                    "Mill keyword present"
                ),
            ],
        ),

        # ----- ROLE 2: MILL PAYOFF -----
        # Cards that benefit from opponents having cards in graveyard or
        # from the act of milling. Damage, tokens, exile triggers.
        EngineRole(
            name="mill_payoff",
            description="Benefits from cards being milled — damage, tokens, triggers on mill events",
            weight=1.3,
            matchers=[
                # "Whenever a card is put into an opponent's graveyard from their library"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a\s+card|one\s+or\s+more\s+cards?)\s+(?:is|are)\s+put\s+into\s+(?:an?\s+)?opponent'?s?\s+graveyard"),
                    0.90,
                    "Triggers on cards entering opponent's graveyard"
                ),
                # "Whenever an opponent mills" (post-keyword)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?opponent\s+mills"),
                    0.90,
                    "Triggers whenever an opponent mills"
                ),
                # "Whenever you mill" (self-mill payoff)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+mill"),
                    0.85,
                    "Triggers on self-mill"
                ),
                # "for each card in opponent's graveyard" scaling
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:for\s+each|equal\s+to\s+the\s+number\s+of)\s+cards?\s+in\s+(?:(?:an?\s+)?opponent'?s?\s+)?graveyards?"),
                    0.90,
                    "Scales with graveyard size"
                ),
                # Consuming Aberration pattern: P/T = cards in graveyard
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:power|toughness)\s+(?:is|are)\s+(?:each\s+)?equal\s+to\s+the\s+number\s+of\s+cards?\s+in\s+[^.]*?graveyard"),
                    0.90,
                    "Power/toughness scales with graveyard size"
                ),
                # "cards in your/their/all graveyards" — graveyard-size scaling payoffs
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"cards?\s+in\s+(?:your|their|all)\s+graveyards?"),
                    0.70,
                    "References cards in graveyards — scales with mill output"
                ),
            ],
        ),

        # ----- ROLE 3: MILL AMPLIFIER -----
        # Cards that double mill output or make each mill trigger more
        # impactful. Bruvac the Grandiloquent, Fraying Sanity.
        EngineRole(
            name="mill_amplifier",
            description="Doubles or multiplies mill output — the loop accelerant",
            weight=1.5,
            min_pool=8,
            matchers=[
                # "If a player would mill ... mill twice that many instead"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:if|whenever)\s+[^.]*?(?:would\s+)?mill[^.]*?(?:twice|double|that\s+many\s+plus|additional)"),
                    0.95,
                    "Replacement effect: doubles/multiplies mill"
                ),
                # "Whenever an opponent mills, they mill an additional"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"whenever\s+[^.]*?mills?[^.]*?(?:mills?\s+(?:that\s+many|an?\s+additional|\d+\s+more))"),
                    0.90,
                    "Triggered mill amplification"
                ),
            ],
        ),

        # ----- ROLE 4: SELF-MILL -----
        # Cards that mill yourself for synergy — fuels graveyard payoffs,
        # flashback, escape, delve. Distinct from mill_engine (which
        # targets opponents).
        EngineRole(
            name="self_mill",
            description="Mills your own library for graveyard fuel — flashback, escape, delve enabler",
            weight=0.8,
            matchers=[
                # "Mill X cards" with self target or no target specified
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:you\s+)?mill\s+(?:\d+|X)\s+cards?"),
                    0.70,
                    "Self-mill: mill your own cards"
                ),
                # Surveil (looks at top, puts into graveyard)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bsurveil\s+\d+"),
                    0.65,
                    "Surveil: selective self-mill"
                ),
                # Dredge keyword
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bdredge\s+\d+"),
                    0.75,
                    "Dredge: self-mill to return card"
                ),
            ],
        ),

        # ----- ROLE 5: GRAVEYARD HATE -----
        # Cards that exile opponent's graveyard, preventing them from
        # using their own graveyard while you benefit from the mill.
        # Ashiok, Drannith Magistrate-for-graveyard effects.
        EngineRole(
            name="graveyard_hate",
            description="Exiles cards from opponent's graveyard — offensive disruption that pairs with mill",
            weight=0.7,
            matchers=[
                # "exile target card from a graveyard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"exile\s+(?:target|all)\s+cards?\s+(?:from\s+)?(?:(?:an?\s+)?opponent'?s?\s+)?(?:a\s+)?graveyards?"),
                    0.75,
                    "Exiles cards from graveyard"
                ),
                # "Cards in graveyards can't" (Rest in Peace style)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:cards|spells)\s+(?:in\s+graveyards?|that\s+would\s+be\s+put\s+into\s+(?:a\s+)?graveyard)\s+(?:can'?t|are\s+exiled\s+instead)"),
                    0.70,
                    "Graveyard replacement: exile instead of graveyard"
                ),
                # "Whenever a card is put into an opponent's graveyard, exile it"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:card|creature)[^.]*?(?:opponent'?s?|an?\s+)?graveyard[^.]*?exile"),
                    0.70,
                    "Triggered exile on graveyard entry"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="cards_milled",
            description="Each mill action puts cards into graveyards, triggering mill-payoff effects",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:one\s+or\s+more\s+)?cards?\s+(?:is|are)\s+put\s+into\s+[^.]*?graveyard\s+from\s+[^.]*?library"),
                    0.80,
                    "Triggers when cards move from library to graveyard"
                ),
            ],
        ),
        ImplicitEvent(
            name="graveyard_grows",
            description="Graveyard growing triggers graveyard-size-matters effects",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:for\s+each|number\s+of)\s+cards?\s+in\s+(?:your\s+|all\s+)?graveyards?"),
                    0.70,
                    "Scales with graveyard card count"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"\bmills?\b"),  # "mill" or "mills" — verb form catches Traumatize, Mesmeric Orb, Phenax, etc. (~251 cards)
        _p(r"\bsurveil\b"),
        _p(r"\bdredge\b"),
        _p(r"cards?\s+in\s+(?:your|their|all)\s+graveyards?"),
        _p(r"\btop\s+(?:\w+\s+)?cards?\s+of\s+(?:their|your|target\s+player[s']*)\s+library"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 15. VOLTRON ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# The Voltron archetype: attach equipment and auras to a single creature,
# creating an overwhelming threat that wins through combat damage. The loop:
#   Equip/enchant creature -> trigger equip/attach payoffs -> reduce equip
#   costs -> draw into more equipment/auras -> one-shot kills via
#   commander damage or massive stats
#
# Distinct from Enchantress because Voltron cares about the creature being
# suited up (the target), not about the enchantment count in general.

VOLTRON_ENGINE = EngineTemplate(
    name="Voltron",
    loop_description=(
        "Equip/enchant a creature -> trigger attach payoffs -> reduce equip costs -> "
        "draw into more equipment/auras -> massive stats for one-shot kills"
    ),

    roles=[
        # ----- ROLE 1: EQUIPMENT SYNERGY -----
        # Cards that benefit from equipping or being equipped. Puresteel
        # Paladin, Stoneforge Mystic, Sigarda's Aid.
        EngineRole(
            name="equipment_synergy",
            description="Benefits from equipping — draw, cost reduction, auto-equip",
            weight=1.2,
            matchers=[
                # "Whenever an Equipment enters" / "Whenever you attach an Equipment"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:equipment|equip)[^.]*?(?:enters|attach|equip)"),
                    0.85,
                    "Triggers on equipment ETB or equip"
                ),
                # "Whenever equipped creature deals damage"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+equipped\s+creature\s+deals?\s+(?:combat\s+)?damage"),
                    0.85,
                    "Payoff: equipped creature dealing damage"
                ),
                # "Equip costs you pay cost {X} less" / "equip {0}"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"equip\s+(?:costs?\s+(?:you\s+pay\s+)?(?:cost\s+)?(?:\{\d+\}\s+less|\{0\})|abilities\s+cost\s+\{\d+\}\s+less)"),
                    0.90,
                    "Reduces equip costs — accelerates the engine"
                ),
                # "You may attach ... without paying its equip cost"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:attach|equip)[^.]*?without\s+paying\s+(?:its\s+)?equip\s+cost"),
                    0.90,
                    "Free equip: attach without paying"
                ),
                # "Search your library for an Equipment card"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+(?:an?\s+)?equipment\s+card"),
                    0.75,
                    "Equipment tutor"
                ),
                # Living weapon
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bliving\s+weapon\b"),
                    0.65,
                    "Living weapon: equipment that creates its own creature"
                ),
                # Reconfigure (Kamigawa equipment creatures)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\breconfigure\b"),
                    0.65,
                    "Reconfigure: creature/equipment dual mode"
                ),
                # Equipment card: has "Equip {cost}" activated ability
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bequip\b"),
                    0.60,
                    "Equipment card: has equip ability"
                ),
                # Any mention of equipment (support/synergy cards)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bequipment\b"),
                    0.55,
                    "References equipment"
                ),
            ],
        ),

        # ----- ROLE 2: AURA BUFF -----
        # Auras that provide significant stat boosts or evasion for the
        # Voltron creature. Ethereal Armor, All That Glitters, Rancor.
        EngineRole(
            name="aura_buff",
            description="Auras that provide significant buffs to the suited-up creature",
            weight=1.0,
            matchers=[
                # "Enchanted creature gets +X/+X" with scaling
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"enchanted\s+creature\s+gets?\s+\+[^.]*?for\s+each"),
                    0.85,
                    "Scaling aura: +X/+X for each"
                ),
                # "Enchanted creature gets +X/+X" (flat)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"enchanted\s+creature\s+gets?\s+\+\d+/\+\d+"),
                    0.60,
                    "Flat stat boost aura"
                ),
                # Bestow (enchantment creature that becomes aura)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bbestow\b"),
                    0.60,
                    "Bestow: creature or aura flexibility"
                ),
                # Any aura references "enchanted creature" — broad coverage for aura cards
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\benchanted\s+creature\b"),
                    0.60,
                    "Aura: references enchanted creature"
                ),
            ],
        ),

        # ----- ROLE 3: PROTECTION -----
        # Cards that protect the Voltron creature from removal.
        # Hexproof, indestructible, totem armor, phase out.
        EngineRole(
            name="voltron_protection",
            description="Protects the suited-up creature from removal — hexproof, indestructible, phase",
            weight=1.1,
            matchers=[
                # Hexproof granting: "has hexproof" / "gains hexproof"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:has|gains?|gets?)\s+hexproof"),
                    0.70,
                    "Grants hexproof"
                ),
                # Indestructible granting
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:has|gains?|gets?)\s+indestructible"),
                    0.70,
                    "Grants indestructible"
                ),
                # Phase out protection: "phases out"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"phases?\s+out"),
                    0.60,
                    "Phase out protection"
                ),
                # Totem armor
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\btotem\s+armor\b"),
                    0.65,
                    "Totem armor: aura absorbs lethal damage"
                ),
                # "Enchanted creature has shroud/ward"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:enchanted|equipped)\s+creature\s+(?:has|gains?)\s+(?:shroud|ward)"),
                    0.70,
                    "Grants shroud/ward to equipped/enchanted creature"
                ),
            ],
        ),

        # ----- ROLE 4: EVASION -----
        # Grants evasion (flying, trample, unblockable) to push through
        # damage. Essential for the one-shot kill plan.
        EngineRole(
            name="voltron_evasion",
            description="Grants evasion to the Voltron creature — trample, flying, unblockable",
            weight=0.9,
            matchers=[
                # "Equipped/enchanted creature has flying/trample/menace"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:enchanted|equipped)\s+creature\s+(?:has|gains?)\s+(?:flying|trample|menace|double\s+strike|fear|intimidate)"),
                    0.75,
                    "Grants evasion keyword"
                ),
                # "can't be blocked" / unblockable
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:enchanted|equipped)\s+creature\s+can'?t\s+be\s+blocked"),
                    0.80,
                    "Grants unblockable"
                ),
                # Double strike (doubles effective damage)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:enchanted|equipped)\s+creature\s+(?:has|gains?)\s+double\s+strike"),
                    0.85,
                    "Double strike: doubles effective combat damage"
                ),
            ],
        ),

        # ----- ROLE 5: ATTACH PAYOFF -----
        # Cards that trigger whenever you attach or whenever the creature
        # becomes equipped/enchanted.
        EngineRole(
            name="attach_payoff",
            description="Triggers or benefits whenever equipment/auras are attached",
            weight=0.8,
            matchers=[
                # "Whenever you attach an Equipment/Aura"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:attach|equip)[^.]*?(?:equipment|aura)"),
                    0.80,
                    "Triggers on attach event"
                ),
                # "Whenever ~ becomes the target of an Aura spell"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?becomes?\s+(?:the\s+)?target\s+of\s+(?:an?\s+)?(?:aura|enchantment)\s+spell"),
                    0.75,
                    "Triggers when targeted by aura spell"
                ),
                # "Whenever Equipment enters the battlefield under your control"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?equipment\s+enters\s+the\s+battlefield"),
                    0.70,
                    "Triggers on equipment ETB"
                ),
                # "Whenever you cast an Aura/Equipment spell" — Sram pattern.
                # Draws cards from casting the attach pieces. Core card
                # advantage engine for Voltron.
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+(?:an?\s+)?(?:\w+,?\s+)*?(?:aura|equipment)[^.]*?\bspell"),
                    0.80,
                    "Triggers on Aura/Equipment cast (Sram draw engine)"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="equip_event",
            description="Each equip/attach action triggers equip-matters effects",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:equip|attach)"),
                    0.65,
                    "Triggers on equip/attach"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"\bequipment\b"),
        _p(r"\bequip\b"),
        _p(r"\benchanted\s+creature\b"),
        _p(r"\bequipped\s+creature\b"),
        _p(r"\battach\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 16. ARTIFACTS-MATTER ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# Broader artifact synergy engine distinct from Mutagen's specific token
# loop. This covers affinity, metalcraft, improvise, artifact ETB/death
# triggers, and artifact-count scaling. The loop:
#   Deploy artifacts -> trigger artifact-ETB payoffs -> artifact count
#   enables affinity/metalcraft -> cost-reduced spells -> more artifacts
#
# Does NOT duplicate Mutagen's {1}-tap-sac Mutagen token loop. This engine
# catches the wider ecosystem of artifact synergies across all of MTG.

ARTIFACTS_ENGINE = EngineTemplate(
    name="Artifacts",
    loop_description=(
        "Deploy artifacts -> trigger artifact-ETB payoffs -> artifact count enables "
        "affinity/metalcraft/improvise -> cost-reduced spells deploy more artifacts -> repeat"
    ),

    roles=[
        # ----- ROLE 1: ARTIFACT PAYOFF -----
        # Cards that benefit from having/playing artifacts. Cranial Plating,
        # Thought Monitor, Urza.
        EngineRole(
            name="artifact_payoff",
            description="Benefits from artifact count or artifact events — the core value engine",
            weight=1.3,
            matchers=[
                # "for each artifact you control"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"for\s+each\s+artifact\s+you\s+control"),
                    0.90,
                    "Scales with artifact count"
                ),
                # "equal to the number of artifacts"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"equal\s+to\s+the\s+number\s+of\s+artifacts"),
                    0.90,
                    "Power/value equal to artifact count"
                ),
                # "Whenever an artifact enters the battlefield under your control"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?artifact\s+(?:you\s+control\s+)?enters"),
                    0.85,
                    "Triggers on artifact ETB"
                ),
                # Metalcraft: "if you control three or more artifacts"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:metalcraft|if\s+you\s+control\s+three\s+or\s+more\s+artifacts)"),
                    0.75,
                    "Metalcraft: bonus at 3+ artifacts"
                ),
                # "Whenever you cast an artifact spell"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+(?:an?\s+)?artifact\s+spell"),
                    0.85,
                    "Triggers on artifact spell cast"
                ),
                # Steel Overseer: boosts all artifact creatures each turn
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put\s+a\s+\+1/\+1\s+counter\s+on\s+each\s+artifact\s+creature\s+you\s+control"),
                    0.85,
                    "Pumps all artifact creatures (Steel Overseer)"
                ),
            ],
        ),

        # ----- ROLE 2: COST REDUCTION -----
        # Affinity, improvise, and other artifact-based cost reduction.
        # The engine accelerant that enables explosive turns.
        EngineRole(
            name="artifact_cost_reduction",
            description="Reduces spell costs based on artifacts — affinity, improvise, discounts",
            weight=1.2,
            matchers=[
                # Affinity for artifacts
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"\baffinity\s+for\s+artifacts\b"),
                    0.95,
                    "Affinity for artifacts"
                ),
                # Improvise
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bimprovise\b"),
                    0.80,
                    "Improvise: tap artifacts to pay for spells"
                ),
                # "Artifact spells you cast cost {X} less"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"artifact\s+spells?\s+(?:you\s+cast\s+)?cost\s+\{?\d\}?\s+less"),
                    0.85,
                    "Reduces artifact spell costs"
                ),
                # Generic cost reduction: "spells cost {1} less for each artifact"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:spells?|(?:activated\s+)?abilities?)\s+[^.]*?cost\s+[^.]*?less\s+[^.]*?(?:for\s+each\s+artifact|artifact)"),
                    0.75,
                    "Cost reduction scaling with artifacts"
                ),
                # Semblance Anvil: "spells that share a card type ... cost less"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"spells?\s+you\s+cast\s+that\s+share\s+a\s+card\s+type\s+[^.]*?cost\s+[^.]*?less"),
                    0.85,
                    "Imprint cost reduction (Semblance Anvil)"
                ),
            ],
        ),

        # ----- ROLE 3: ARTIFACT GENERATION -----
        # Cards that create artifact tokens en masse — Treasure, Clue,
        # Food, Thopter, Servo, Construct, Powerstone.
        EngineRole(
            name="artifact_generation",
            description="Creates artifact tokens to fuel artifact-count-matters effects",
            weight=1.0,
            matchers=[
                # Create treasure/clue/food/blood tokens
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:whenever|at\s+the\s+beginning)\b[^.]*?create[s]?\s+(?:a\s+|an?\s+|\d+\s+|two\s+|three\s+)?(?:treasure|clue|food|blood|powerstone)\s+token"),
                    0.80,
                    "Recurring artifact token creation"
                ),
                # Create Thopter/Servo/Construct tokens (including "four", "five", etc.)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"create[s]?\s+(?:a\s+|an?\s+|\d+\s+|one\s+|two\s+|three\s+|four\s+|five\s+|six\s+)?(?:\d+/\d+\s+)?(?:colorless\s+)?(?:thopter|servo|construct|myr|golem)\s+(?:artifact\s+)?(?:creature\s+)?token"),
                    0.75,
                    "Creates artifact creature tokens"
                ),
                # Generic artifact token creation (ETB or one-shot)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a\s+|an?\s+|\d+\s+|two\s+|three\s+)?(?:artifact\s+token|treasure\s+token|clue\s+token|food\s+token)"),
                    0.60,
                    "Creates artifact tokens (one-shot)"
                ),
                # Fabricate keyword (creates Servo tokens)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bfabricate\s+\d+"),
                    0.65,
                    "Fabricate: creates Servo tokens"
                ),
            ],
        ),

        # ----- ROLE 4: ARTIFACT RECURSION -----
        # Returns artifacts from graveyard, keeping the engine fueled.
        # Scrap Trawler, Myr Retriever, Goblin Welder.
        # Weight 1.0 (up from 0.9): recursion is a core loop piece in
        # artifact combo — Scrap Trawler + KCI loops defined Modern.
        EngineRole(
            name="artifact_recursion",
            description="Returns artifacts from graveyard or recycles them",
            weight=1.0,
            matchers=[
                # "Return target artifact card from your graveyard"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:target|a)\s+artifact\s+card\s+from\s+(?:your|a)\s+graveyard"),
                    0.85,
                    "Returns artifact from graveyard"
                ),
                # "Whenever an artifact is put into your graveyard from the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?(?:nontoken\s+)?artifact[^.]*?(?:is\s+put\s+into\s+(?:your|a)\s+graveyard|dies)"),
                    0.80,
                    "Triggers on artifact death/graveyard"
                ),
                # Scrap Trawler pattern: artifact dies -> return cheaper artifact
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?artifact[^.]*?(?:dies|graveyard)[^.]*?return[^.]*?artifact"),
                    0.80,
                    "Chain recursion: artifact death triggers artifact return"
                ),
                # "Search your library for an artifact card"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+(?:an?\s+)?artifact\s+card"),
                    0.70,
                    "Artifact tutor"
                ),
                # Goblin Welder: "simultaneously sacrifices the artifact and returns the artifact card"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"simultaneously\s+sacrifices\s+the\s+artifact\s+and\s+returns\s+the\s+artifact\s+card\s+to\s+the\s+battlefield"),
                    0.90,
                    "Exchanges artifacts between play and graveyard (Goblin Welder)"
                ),
            ],
        ),

        # ----- ROLE 5: ARTIFACT SACRIFICE -----
        # Cards that sacrifice artifacts for value — distinct from
        # Aristocrats because the sacrifice fodder is artifacts, not
        # creatures. Krark-Clan Ironworks, Arcbound Ravager.
        # Weight 1.0 (up from 0.9): KCI-style sacrifice is a core engine
        # piece, not a support role — it converts artifact tokens into mana.
        EngineRole(
            name="artifact_sacrifice",
            description="Sacrifices artifacts for value — mana, counters, damage",
            weight=1.0,
            matchers=[
                # "Sacrifice an artifact:" activated ability
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+(?:a|an|another)\s+artifact\s*:"),
                    0.85,
                    "Activated: sacrifice an artifact"
                ),
                # "Whenever you sacrifice an artifact"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+sacrifice\s+(?:a|an|another)\s+artifact"),
                    0.85,
                    "Triggered: whenever you sacrifice an artifact"
                ),
                # "Sacrifice an artifact" as a cost in a larger ability
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:as\s+an\s+additional\s+cost|,\s+sacrifice\s+(?:an?\s+)?artifact)"),
                    0.65,
                    "Sacrifice artifact as cost"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="artifact_etb",
            description="Each artifact deployed triggers artifact-ETB effects",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"(?:an|another|a\s+nontoken)\s+artifact\b"
                        r"[^.]*?\benters\b"
                    ),
                    0.75,
                    "Triggers when an artifact enters"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(
                        r"whenever\b[^.]*?"
                        r"(?:an|another|a\s+nontoken)\s+artifact\b"
                        r"[^.]*?enters\s+the\s+battlefield"
                    ),
                    0.70,
                    "Triggers on artifact ETB (legacy templating)"
                ),
            ],
        ),
        ImplicitEvent(
            name="artifact_leaves",
            description="Artifacts leaving play triggers artifact-death effects",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:an?\s+)?(?:nontoken\s+)?artifact[^.]*?(?:dies|leaves\s+the\s+battlefield|is\s+put\s+into\s+(?:a|your)\s+graveyard)"),
                    0.70,
                    "Triggers when artifacts leave play"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"\baffinity\b"),
        _p(r"\bartifact\b.*\bartifact\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 17. INFECT / POISON ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# The Infect/Poison archetype: deal damage as poison counters instead of
# life loss, then proliferate to accelerate the 10-counter kill. The loop:
#   Deal combat/direct damage as poison -> proliferate poison counters ->
#   toxic/infect creatures provide the delivery mechanism -> 10 counters = win
#
# Very linear engine: you need delivery (infect/toxic creatures), pump
# (make them hit harder), proliferate (multiply counters), and protection
# (keep them alive).

INFECT_ENGINE = EngineTemplate(
    name="Infect",
    loop_description=(
        "Deal damage as poison counters via infect/toxic -> proliferate to multiply "
        "poison counters -> pump creatures for bigger poison hits -> 10 counters = win"
    ),

    roles=[
        # ----- ROLE 1: POISON DELIVERY -----
        # Creatures with infect or toxic that deliver poison counters.
        # The core combat damage plan.
        EngineRole(
            name="poison_delivery",
            description="Creatures that deal damage as poison counters — infect, toxic, poisonous",
            weight=1.2,
            matchers=[
                # Infect keyword
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\binfect\b"),
                    0.95,
                    "Infect: deals damage as poison counters and -1/-1 counters"
                ),
                # Toxic keyword
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\btoxic\s+\d+"),
                    0.90,
                    "Toxic: gives N poison counters on combat damage"
                ),
                # Poisonous keyword (older)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bpoisonous\s+\d+"),
                    0.85,
                    "Poisonous: gives N poison counters on combat damage"
                ),
                # "target player gets a poison counter"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:target|that|each)\s+(?:player|opponent)\s+gets?\s+(?:a|an|\d+)\s+poison\s+counter"),
                    0.80,
                    "Directly gives poison counters"
                ),
            ],
        ),

        # ----- ROLE 2: PROLIFERATE -----
        # Proliferate multiplies ALL counter types including poison.
        # The primary accelerant for the 10-counter kill.
        EngineRole(
            name="proliferate",
            description="Proliferates counters — multiplies poison counters toward the 10-counter kill",
            weight=1.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bproliferate\b"),
                    0.95,
                    "Proliferate: adds a counter to any number of permanents/players"
                ),
            ],
        ),

        # ----- ROLE 3: PUMP / BUFF -----
        # Temporary or permanent stat boosts to make poison delivery
        # creatures hit harder. +X/+X effects, double strike.
        EngineRole(
            name="infect_pump",
            description="Buffs creatures to increase poison damage per hit",
            weight=1.0,
            matchers=[
                # "target creature gets +X/+X"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"target\s+creature\s+gets?\s+\+\d+/\+\d+"),
                    0.55,
                    "Pump spell: +X/+X to creature"
                ),
                # "creatures you control get +X/+X" (anthem for wide infect)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"creatures?\s+you\s+control\s+get\s+\+\d+/\+\d+"),
                    0.60,
                    "Anthem: buffs all creatures"
                ),
                # Double strike (doubles poison counters dealt)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"\bdouble\s+strike\b"),
                    0.75,
                    "Double strike: doubles combat damage (and poison)"
                ),
                # "Whenever a creature you control with infect/toxic deals combat damage"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:infect|toxic|poison)[^.]*?deals?\s+(?:combat\s+)?damage"),
                    0.80,
                    "Payoff for poison creature dealing damage"
                ),
            ],
        ),

        # ----- ROLE 4: POISON PAYOFF -----
        # Cards that reward the opponent having poison counters.
        # "If an opponent has three or more poison counters" effects,
        # Corrupted keyword.
        EngineRole(
            name="poison_payoff",
            description="Benefits from opponents having poison counters — corrupted, conditional bonuses",
            weight=1.1,
            matchers=[
                # Corrupted keyword: "if an opponent has three or more poison counters"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bcorrupted\b"),
                    0.85,
                    "Corrupted: bonus if opponent has 3+ poison counters"
                ),
                # Explicit poison counter threshold
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:if|as\s+long\s+as)\s+(?:an?\s+)?opponent\s+has\s+(?:\d+|three|one)\s+or\s+more\s+poison\s+counter"),
                    0.85,
                    "Conditional bonus based on opponent's poison count"
                ),
                # "for each poison counter" scaling
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"for\s+each\s+poison\s+counter"),
                    0.90,
                    "Scales with poison counter count"
                ),
            ],
        ),

        # ----- ROLE 5: INFECT EVASION -----
        # Evasion specifically for getting poison damage through.
        # Unblockable, flying, trample on infect/toxic creatures.
        EngineRole(
            name="infect_evasion",
            description="Grants evasion to ensure poison damage connects",
            weight=0.8,
            matchers=[
                # "can't be blocked" effects
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:target\s+creature\s+)?can'?t\s+be\s+blocked"),
                    0.65,
                    "Unblockable: guarantees poison damage"
                ),
                # "target creature gains flying/trample" (temporary evasion)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:target|equipped|enchanted)\s+creature\s+(?:has|gains?)\s+(?:flying|trample)"),
                    0.55,
                    "Grants flying/trample for poison pushthrough"
                ),
                # Apostle's Blessing: protection from chosen color (unblockable by that color)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"gains?\s+protection\s+from\s+(?:artifacts?\s+or\s+from\s+)?the\s+color\s+of\s+your\s+choice"),
                    0.80,
                    "Protection from chosen color — evasion vs specific blockers (Apostle's Blessing)"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="poison_dealt",
            description="Each poison counter placed triggers poison-count-matters effects",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:poison\s+counter|gets?\s+(?:a\s+)?poison)"),
                    0.70,
                    "Triggers when poison counters are placed"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"\btoxic\b"),
        _p(r"\bpoison\s+counter"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# 18. SUPERFRIENDS / PLANESWALKER ENGINE DEFINITION
# ---------------------------------------------------------------------------
#
# The Superfriends archetype: deploy multiple planeswalkers, protect them,
# proliferate loyalty counters, and leverage planeswalker-matters synergies.
# The loop:
#   Deploy planeswalkers -> activate loyalty abilities for value ->
#   proliferate loyalty counters -> planeswalker-count payoffs ->
#   protect walkers with boardwipes/pillowfort -> repeat
#
# Unique engine because planeswalkers are a card type with their own
# resource system (loyalty). Most planeswalker synergies are about
# either protecting them or accelerating their loyalty.

SUPERFRIENDS_ENGINE = EngineTemplate(
    name="Superfriends",
    loop_description=(
        "Deploy planeswalkers -> activate loyalty abilities -> proliferate loyalty counters -> "
        "planeswalker-count payoffs -> protect walkers -> ultimate for game-ending effects"
    ),

    roles=[
        # ----- ROLE 1: PLANESWALKER PAYOFF -----
        # Cards that benefit from controlling planeswalkers or from
        # planeswalker-specific interactions.
        EngineRole(
            name="planeswalker_payoff",
            description="Benefits from controlling planeswalkers — count scaling, ETB triggers",
            weight=1.3,
            matchers=[
                # "for each planeswalker you control"
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"for\s+each\s+planeswalker\s+you\s+control"),
                    0.90,
                    "Scales with planeswalker count"
                ),
                # "Whenever a planeswalker enters the battlefield"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another)\s+planeswalker\s+(?:you\s+control\s+)?enters"),
                    0.85,
                    "Triggers on planeswalker ETB"
                ),
                # "Planeswalkers you control" getting bonuses
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"planeswalkers?\s+you\s+control\s+(?:have|get|gain|enter)"),
                    0.80,
                    "Blanket bonus for planeswalkers you control"
                ),
                # "you may activate loyalty abilities ... as though"
                # (extra activations per turn — Chain Veil effect)
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:activate\s+(?:loyalty\s+)?abilities?|loyalty\s+abilities?)[^.]*?(?:additional\s+time|once\s+more|twice)"),
                    0.95,
                    "Extra planeswalker activations (Chain Veil effect)"
                ),
                # "loyalty abilities ... cost an additional +1" — Carth the
                # Lion pattern. Adds loyalty per activation = accelerant.
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"loyalty\s+abilities?\s+[^.]*?(?:cost\s+(?:an?\s+)?additional\s+\+\d|additional\s+\+\d+\s+to\s+activate)"),
                    0.85,
                    "Adds loyalty per activation (loyalty cost bonus)"
                ),
                # "whenever a planeswalker ... dies" — recurrence value
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?planeswalker\s+[^.]*?dies"),
                    0.70,
                    "Triggers on planeswalker death"
                ),
            ],
        ),

        # ----- ROLE 2: LOYALTY PROLIFERATE -----
        # Proliferate is the primary accelerant: each proliferate adds
        # +1 loyalty to every planeswalker you control. Shared with
        # Infect engine but different strategic context.
        EngineRole(
            name="loyalty_proliferate",
            description="Proliferates loyalty counters to accelerate planeswalker ultimates",
            weight=1.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bproliferate\b"),
                    0.90,
                    "Proliferate: adds loyalty to all your planeswalkers"
                ),
                # "put a loyalty counter on each planeswalker you control"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put\s+(?:a|an?\s+additional|\d+)\s+loyalty\s+counter[s]?\s+on\s+(?:each|target|a)\s+planeswalker"),
                    0.90,
                    "Directly adds loyalty counters to planeswalkers"
                ),
                # "it instead puts twice that many of those counters" — Doubling Season
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:it\s+instead\s+puts?\s+)?twice\s+(?:that\s+many|as\s+many)\s+(?:of\s+those\s+)?counters?"),
                    0.90,
                    "Doubles counters placed on permanents (Doubling Season)"
                ),
                # "double the number of each kind of counter on target permanents" — Deepglow Skate
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"double\s+the\s+number\s+of\s+(?:each\s+kind\s+of\s+)?counters?\s+on\s+[^.]*?permanent"),
                    0.90,
                    "Doubles counters on permanents (Deepglow Skate)"
                ),
                # "if/whenever you (would) put one or more counters on a ... planeswalker" — Lae'zel
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:whenever|if)\s+you\s+(?:would\s+)?put\s+one\s+or\s+more\s+counters?\s+on\s+(?:a\s+)?(?:\w+\s+or\s+)?planeswalker\s+you\s+control"),
                    0.85,
                    "Triggers on counter placement on planeswalkers (Lae'zel)"
                ),
            ],
        ),

        # ----- ROLE 3: WALKER PROTECTION -----
        # Cards that protect planeswalkers from attacks and removal.
        # Boardwipes, pillowfort, blockers, hexproof-granting.
        EngineRole(
            name="walker_protection",
            description="Protects planeswalkers from combat damage and removal",
            weight=1.0,
            matchers=[
                # "Planeswalkers you control have hexproof"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"planeswalkers?\s+you\s+control\s+(?:have|gain)\s+(?:hexproof|shroud|indestructible)"),
                    0.85,
                    "Grants hexproof/indestructible to planeswalkers"
                ),
                # "can't be attacked" / "can't attack planeswalkers"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:can'?t\s+(?:attack|be\s+attacked)|creatures?\s+can'?t\s+attack\s+(?:you\s+or\s+)?planeswalkers?)"),
                    0.80,
                    "Prevents attacks on planeswalkers"
                ),
                # "When a planeswalker you control would be dealt damage, prevent"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:prevent|reduce)[^.]*?damage[^.]*?planeswalker"),
                    0.70,
                    "Prevents or reduces damage to planeswalkers"
                ),
            ],
        ),

        # ----- ROLE 4: PLANESWALKER TUTOR/RECURSION -----
        # Finding and recurring planeswalkers to maintain board density.
        EngineRole(
            name="walker_recursion",
            description="Finds or recurs planeswalkers — tutoring and graveyard return",
            weight=0.8,
            min_pool=8,
            matchers=[
                # "Search your library for a planeswalker card"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"search\s+your\s+library\s+for\s+(?:a|an?\s+)?planeswalker\s+card"),
                    0.80,
                    "Planeswalker tutor"
                ),
                # "Return target planeswalker card from your graveyard"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return\s+(?:target|a)\s+planeswalker\s+card\s+from\s+(?:your|a)\s+graveyard"),
                    0.80,
                    "Returns planeswalker from graveyard"
                ),
                # "put a planeswalker card from your hand onto the battlefield"
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"put\s+(?:a|an?\s+)?planeswalker\s+card\s+[^.]*?onto\s+the\s+battlefield"),
                    0.75,
                    "Cheats planeswalker into play"
                ),
            ],
        ),

        # ----- ROLE 5: TOKEN BLOCKER GENERATION -----
        # Creates creature tokens to protect planeswalkers from attacks.
        # Every token is a potential blocker standing between attackers
        # and your walkers.
        EngineRole(
            name="blocker_generation",
            description="Creates creature tokens to block for planeswalkers",
            weight=0.7,
            matchers=[
                # Recurring token creation (protects walkers every turn)
                # Confidence 0.60 keeps is_ambiguous=False; generic 0.45 was flooding
                # 1600+ unrelated token creators as ambiguous (all creatures can block
                # walkers — this role needs to be more selective).
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:whenever|at\s+the\s+beginning)\b[^.]*?create[s]?\s+(?:a\s+|an?\s+|\d+\s+|two\s+|three\s+).*?creature\s+token"),
                    0.60,
                    "Recurring creature tokens to block for walkers"
                ),
            ],
        ),

        # ----- ROLE 6: WALKER SELF -----
        # Planeswalkers themselves — the core pieces the engine deploys.
        # Matched by loyalty-ability syntax unique to planeswalkers in Oracle text.
        EngineRole(
            name="walker_self",
            description="Is a planeswalker — the core piece the engine deploys",
            weight=1.5,
            matchers=[
                # "+1:", "−3:", "−X:" loyalty ability lines — unique to planeswalkers
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"[+\-\u2212](?:\d+|X)\s*:"),
                    0.90,
                    "Has loyalty abilities — is a planeswalker"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="loyalty_activation",
            description="Each loyalty activation produces value; extra activations multiply it",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+[^.]*?(?:activate|loyalty\s+ability|planeswalker\s+ability)"),
                    0.65,
                    "Triggers on loyalty ability activation"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"\bplaneswalker\b"),
        _p(r"\bloyalty\s+counter\b"),
        _p(r"\bloyalty\s+abilit"),
        _p(r"\bproliferate\b"),
    ],

    tier_thresholds=(4.0, 2.5, 1.2, 0.3),
)


# ---------------------------------------------------------------------------
# TMNT SET-SPECIFIC ENGINES
# These three engines cover the primary keyword mechanics introduced in the
# TMNT Universes Beyond set and are distinct from the generic archetypes above.
# ---------------------------------------------------------------------------

# ---- TMNT SNEAK ENGINE ----
# Loop: Swing with an evasive attacker → during declare blockers, return it to
# hand → cast a Sneak spell at reduced cost, entering tapped and attacking →
# snowball incremental combat value each turn.
TMNT_SNEAK_ENGINE = EngineTemplate(
    name="TMNT Sneak",
    set_tag="TMNT",
    preferred_colors=["W", "B"],  # W/B: ninjas, evasion, tempo
    loop_description=(
        "Attack with an unblocked/evasive creature → return it to hand during "
        "declare blockers → cast Sneak spell mid-combat (enters tapped and attacking) "
        "→ build incremental combat advantage through repeated tempo plays"
    ),

    roles=[
        # ----- ROLE 1: SNEAK PAYOFF -----
        # Cards that have the Sneak keyword — they are the primary payoffs
        # because they can be cast mid-combat at reduced cost.
        EngineRole(
            name="sneak_payoff",
            description="Has the Sneak keyword — can be cast off an unblocked attacker return",
            weight=1.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bsneak\b[^—\n]*—[^.]*unblocked attacker"),
                    0.95,
                    "Sneak keyword: cast mid-combat off an unblocked attacker return"
                ),
                # Fallback for oracle text variants
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bsneak\b[^—\n]*—"),
                    0.70,
                    "Sneak alternate cost present"
                ),
                # Reminder-text-stripped form. After _strip_reminder_text
                # removes "(You may cast this...)", the oracle text becomes
                # "Sneak {2}{W}{B}" with no em-dash. Without this matcher,
                # keyword carriers lose their sneak_payoff signal.
                # Pattern accepts any mana cost form ({2}, {U}, {2}{W}{B})
                # — earlier version required \d and missed single-color Sneak
                # spells like Donatello's Technique (Sneak {U}).
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bsneak\s*\{[^}]+\}"),
                    0.90,
                    "Sneak keyword with explicit alternate cost"
                ),
            ],
        ),

        # ----- ROLE 2: SNEAK ENABLER (EVASION) -----
        # The loop requires a creature to attack unblocked — evasion keywords
        # are the primary enablers. Flying is the most common, but shadow,
        # menace (forces bad blocks), skulk, intimidate all work.
        # Weight lowered 1.1 -> 0.4 (2026-04-18 audit): evasion alone is a
        # ubiquitous primitive (thousands of cards have flying) and must not
        # tier B+ on its own. With w=0.4, max single-role score is
        # 0.4 * 1.5 (repeated) * 0.95 (conf) = 0.57 < 1.0 (B threshold).
        # Still contributes fully when paired with sneak_payoff.
        EngineRole(
            name="evasion_attacker",
            description="Evasive attacker that can reliably connect unblocked to enable Sneak returns",
            weight=0.3,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bflying\b"),
                    0.80,
                    "Flying: reliably attacks unblocked over ground creatures"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bmenace\b"),
                    0.70,
                    "Menace: forces unfavorable double-blocks, often connects"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bskulk\b"),
                    0.75,
                    "Skulk: unblockable by higher-power creatures"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bshadow\b"),
                    0.80,
                    "Shadow: only blockable by shadow creatures"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"can(?:'t| not) be blocked"),
                    0.90,
                    "Unblockable: guaranteed unblocked attacker for Sneak loop"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bhorsemanship\b|\blandwalk\b|\bforest walk\b|\bislandwalk\b"),
                    0.70,
                    "Conditional unblockable: situationally enables Sneak"
                ),
            ],
        ),

        # ----- ROLE 3: ATTACK TRIGGER -----
        # Cards that generate incremental value each time they attack —
        # they reward the repeated swing-and-return loop.
        # Weight lowered 1.0 -> 0.4 (2026-04-18 audit): "whenever this
        # attacks" is one of the most common trigger templates in MTG and
        # is not a Sneak-specific signal without the keyword payoff.
        EngineRole(
            name="attack_trigger",
            description="Generates value when attacking — compounds each Sneak loop iteration",
            weight=0.3,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:this\s+creature|it|\w+)\s+attacks?"),
                    0.85,
                    "Triggered: fires value whenever it attacks"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\brain\b[^\n.]*(?:draw|create|deal|put)"),
                    0.75,
                    "Raid: bonus if you attacked this turn"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:one\s+or\s+more\s+)?creatures?\s+(?:you\s+control\s+)?attack"),
                    0.80,
                    "Triggers whenever any of your creatures attacks"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:creatures?\s+you\s+control|attacking\s+creatures?)\s+(?:get|have|gain)\s+\+"),
                    0.80,
                    "Blanket attacking buff: multiplies Sneak loop pressure"
                ),
            ],
        ),

        # ----- ROLE 4: ETB VALUE -----
        # Sneak creatures enter tapped and attacking — ETB triggers fire
        # immediately, so ETB value compounds each Sneak iteration.
        # Weight lowered 0.9 -> 0.4 (2026-04-18 audit): every ETB creature
        # in Magic matches this pattern. Only relevant as a secondary bonus
        # when paired with a Sneak-keyword carrier.
        EngineRole(
            name="etb_value",
            description="ETB effects that fire when entering tapped and attacking via Sneak",
            weight=0.3,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"when(?:ever)?\s+(?:this\s+(?:creature|permanent)|\w+)\s+enters"),
                    0.75,
                    "ETB trigger: fires on Sneak entry"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+\S+\s+enters.*(?:draw|create|deal|destroy|exile)"),
                    0.70,
                    "Impactful ETB effect when entering via Sneak"
                ),
            ],
        ),

        # ----- ROLE 5: BOUNCE / HAND CYCLE -----
        # Cards that return permanents to hand — directly enable the Sneak
        # loop by bouncing your attacker back, or provide hand refueling.
        # Weight lowered 0.85 -> 0.4 (2026-04-18 audit): bounce effects are
        # generic tempo tools; only archetype-relevant when paired with a
        # Sneak payoff.
        EngineRole(
            name="bounce_enabler",
            description="Returns creatures to hand — enables Sneak loop or refuels hand",
            weight=0.3,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return[s]?\s+(?:\w+\s+)?(?:creature|permanent|it)\s+(?:you\s+control\s+)?to\s+(?:its?\s+owner['s]*\s+)?hand"),
                    0.80,
                    "Returns a creature to hand — enables manual Sneak loop setup"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return[s]?\s+(?:target\s+)?(?:creature|permanent)\s+to\s+(?:its?\s+owner['s]*\s+)?hand"),
                    0.70,
                    "Bounce effect: hand reset for Sneak replay"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"return\s+(?:this|it)\s+to\s+(?:your|its?\s+owner['s]*)\s+hand"),
                    0.85,
                    "Self-bounce: permanently reusable Sneak enabler"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="unblocked_attack",
            description="Unblocked creature attacks — Sneak window is open",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:unblocked|can(?:'t| not) be blocked|whenever.*attack)"),
                    0.60,
                    "Unblocked attack enabler — opens Sneak cast window"
                ),
            ],
        ),
    ],

    tribal=TribalSynergy(
        relevant_types=["Ninja", "Rogue"],
        weight=0.4,
        matchers=[
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"whenever.*(?:a|another)\s+(?:ninja|rogue).*(?:enters|attacks|deals)"),
                0.75,
                "Tribal trigger: cares about Ninjas/Rogues"
            ),
            RoleMatcher(
                RoleType.MULTIPLIER,
                _p(r"(?:other\s+)?(?:ninja|rogue)s?\s+(?:you control\s+)?(?:get|gain|have)\s+\+"),
                0.70,
                "Tribal lord: buffs Ninjas/Rogues"
            ),
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"\bninjutsu\b"),
                0.80,
                "Ninjutsu: Ninja-specific mechanic, pairs with Sneak returns"
            ),
        ],
    ),

    escalation_markers=[
        _p(r"\bsneak\b"),
    ],

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),
    multi_role_bonus=1.25,
)


# ---- TMNT DISAPPEAR ENGINE ----
# Loop: Have a permanent leave the battlefield (sacrifice, bounce, blink) →
# Disappear triggers fire → build board presence through tokens/counters/effects.
# Key insight: you WANT your permanents to leave — the engine rewards impermanence.
TMNT_DISAPPEAR_ENGINE = EngineTemplate(
    name="TMNT Disappear",
    set_tag="TMNT",
    preferred_colors=["G", "B"],  # G/B: food tokens, sacrifice, graveyard value
    loop_description=(
        "Have a permanent leave the battlefield (sacrifice/bounce/blink) → "
        "Disappear triggers fire on entry or end step → generate tokens, counters, "
        "or card advantage → rebuild board and repeat"
    ),

    roles=[
        # ----- ROLE 1: DISAPPEAR PAYOFF -----
        # Cards with the Disappear keyword — they are the direct payoffs
        # for having permanents leave the battlefield each turn.
        EngineRole(
            name="disappear_payoff",
            description="Has the Disappear keyword — triggers when a permanent left the battlefield this turn",
            weight=1.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bdisappear\b[^\n]*—[^\n]*(?:if\s+a\s+permanent\s+left|permanent[^\n]*left\s+the\s+battlefield)"),
                    0.95,
                    "Disappear keyword: triggers when a permanent left the battlefield this turn"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bdisappear\b[^\n]*—"),
                    0.70,
                    "Disappear keyword present"
                ),
            ],
        ),

        # ----- ROLE 2: SACRIFICE OUTLET -----
        # Sacrifice outlets let you freely trigger Disappear whenever you want.
        # They are the engine's primary mana sink and loop initiator.
        # Weight lowered 1.2 -> 0.4 (2026-04-18 audit): sac outlets are
        # ubiquitous (every Aristocrats card, every draft-chaff sac outlet)
        # and must not tier B+ without a Disappear payoff.
        EngineRole(
            name="sacrifice_outlet",
            description="Allows sacrifice of permanents on demand — triggers Disappear at will",
            weight=0.3,
            matchers=[
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:\{[^}]*\},?\s*)?sacrifice\s+(?:a|an|another|this|one\s+or\s+more)\s+(?:creature|artifact|permanent|token):\s"),
                    0.90,
                    "Activated sacrifice outlet: triggers Disappear on demand"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another|one\s+or\s+more)\s+(?:creature|artifact|permanent)\s+(?:is\s+)?(?:sacrifice|dies)"),
                    0.85,
                    "Triggers on sacrifice/death — compounds Disappear value"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"sacrifice\s+(?:a|an|another)\s+(?:creature|permanent)"),
                    0.60,
                    "Requires sacrifice — enables Disappear incidentally"
                ),
            ],
        ),

        # ----- ROLE 3: SELF-BOUNCE / BLINK -----
        # Cards that return themselves to hand or get blinked let you trigger
        # Disappear repeatedly with the same card — the highest-value loop.
        # Weight lowered 1.1 -> 0.4 (2026-04-18 audit): bounce/blink is a
        # generic pattern (Momentary Blink, every flicker creature) that
        # shouldn't tier B+ without Disappear payoff context.
        EngineRole(
            name="self_bounce",
            description="Returns itself to hand or gets blinked — repeatable Disappear trigger",
            weight=0.3,
            matchers=[
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"return\s+(?:this|it|~)\s+to\s+(?:your|its?\s+owner['s]*)\s+hand"),
                    0.90,
                    "Self-bounce: permanent Disappear loop enabler"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"exile[s]?\s+(?:this|it|~)[^.]*(?:return[s]?[^.]*to\s+the\s+battlefield|at\s+the\s+beginning)"),
                    0.85,
                    "Self-exile-and-return: triggers Disappear on exit"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:flicker|blink|exile[^.]+return[^.]+to the battlefield)"),
                    0.80,
                    "Flicker/blink: triggers Disappear and resets ETBs"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"exile\s+(?:target|another)\s+(?:creature|permanent)[^.]*return[^.]*battlefield"),
                    0.70,
                    "Exile-and-return: triggers Disappear on the exiled permanent"
                ),
            ],
        ),

        # ----- ROLE 4: SACRIFICE FODDER -----
        # Cheap tokens and disposable permanents feed the sacrifice outlets,
        # triggering Disappear without losing real card advantage.
        # Weight lowered 1.0 -> 0.4 (2026-04-18 audit): every token maker
        # in Magic matches this. Token generation alone is not Disappear
        # synergy without a payoff.
        EngineRole(
            name="sacrifice_fodder",
            description="Creates tokens or expendable permanents to fuel sacrifice for Disappear triggers",
            weight=0.3,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"create[s]?\s+(?:a|an|\d+|X)\s+(?:\d/\d\s+)?(?:\w+\s+)*(?:creature\s+)?token"),
                    0.80,
                    "Creates creature tokens — free sacrifice fodder for Disappear"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"whenever\b.*(?:create[s]?\s+(?:a|an)\s+token|token.*enters)"),
                    0.85,
                    "Multiplies tokens — exponentially scales sacrifice fodder"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a|an|\d+)\s+(?:food|treasure|clue|blood)\s+token"),
                    0.70,
                    "Artifact tokens: sacrifice for Disappear trigger and additional effect"
                ),
            ],
        ),

        # ----- ROLE 5: LEAVES-THE-BATTLEFIELD PAYOFF -----
        # Generic "when this leaves" or "when a permanent leaves" triggers that
        # stack on top of Disappear for double-dipping value.
        # Weight lowered 0.9 -> 0.5 (2026-04-18 audit): generic death/leave
        # triggers are the single most common pattern in MTG. Kept slightly
        # higher than pure enablers because the "permanent LEFT" phrasing
        # (matched at 0.90 conf) is genuinely Disappear-flavored.
        EngineRole(
            name="leaves_battlefield_payoff",
            description="Triggers or scales when permanents leave the battlefield",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:a|another|one\s+or\s+more)\s+(?:creature|permanent)[^.]*\b(?:dies|leaves\s+the\s+battlefield)"),
                    0.85,
                    "Triggers on permanent death/leaving — layers with Disappear"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"when\s+(?:this|it|\w+)\s+(?:dies|leaves\s+the\s+battlefield)"),
                    0.75,
                    "Death/leave trigger on this card — self-sustaining Disappear fodder"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"if\s+a\s+permanent\s+left\s+the\s+battlefield\s+under\s+your\s+control"),
                    0.90,
                    "Explicitly checks if a permanent left — direct Disappear synergy"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="permanent_leaves",
            description="Any permanent leaving the battlefield — Disappear window",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:dies|leaves\s+the\s+battlefield|sacrifice|is\s+exiled)"),
                    0.65,
                    "Permanent leaves — Disappear trigger condition met"
                ),
            ],
        ),
    ],

    tribal=TribalSynergy(
        relevant_types=["Ninja", "Mutant"],
        weight=0.4,
        matchers=[
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"whenever.*(?:a|another)\s+(?:ninja|mutant).*(?:enters|dies|leaves)"),
                0.75,
                "Tribal trigger: Ninja/Mutant leaving triggers Disappear patterns"
            ),
            RoleMatcher(
                RoleType.MULTIPLIER,
                _p(r"(?:other\s+)?(?:ninja|mutant)s?\s+(?:you control\s+)?(?:get|gain|have)\s+\+"),
                0.65,
                "Tribal lord: buffs Ninjas/Mutants"
            ),
        ],
    ),

    escalation_markers=[
        _p(r"permanent\s+left\s+the\s+battlefield"),
    ],

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),
    multi_role_bonus=1.3,
)


# ---- TMNT ALLIANCE ENGINE ----
# Loop: Play multiple creatures per turn → each additional creature entry
# triggers Alliance abilities → second trigger per turn escalates effect →
# go-wide board floods the opponent while generating compounding value.
TMNT_ALLIANCE_ENGINE = EngineTemplate(
    name="TMNT Alliance",
    set_tag="TMNT",
    preferred_colors=["W", "R"],  # W/R: aggressive go-wide, anthem effects
    loop_description=(
        "Play multiple creatures per turn → each entry triggers Alliance abilities → "
        "second trigger per turn escalates effect → go-wide board generates compounding "
        "value from repeated creature entries"
    ),

    roles=[
        # ----- ROLE 1: ALLIANCE PAYOFF -----
        # Cards with the Alliance keyword — the direct payoffs for flooding
        # the board. Each triggers every time another creature enters.
        EngineRole(
            name="alliance_payoff",
            description="Has the Alliance keyword — triggers (and escalates) on each additional creature entry",
            weight=1.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\balliance\b[^\n]*—[^\n]*whenever\s+another\s+creature"),
                    0.95,
                    "Alliance keyword: triggers on each additional creature entry"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"\balliance\b[^\n]*—[^\n]*second\s+time\s+this\s+ability"),
                    0.95,
                    "Alliance with escalation: second trigger this turn has bigger effect"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\balliance\b[^\n]*—"),
                    0.70,
                    "Alliance keyword present"
                ),
            ],
        ),

        # ----- ROLE 2: CREATURE ENTRY TRIGGER -----
        # Cards that trigger whenever ANY creature enters under your control —
        # these compound Alliance by generating extra value per entry.
        # Weight lowered 1.2 -> 0.5 (2026-04-18 audit): "whenever a creature
        # enters" is a core Magic template (Soul Warden, Purphoros,
        # Impact Tremors — all generic ETB tribal). Keep slightly above pure
        # primitives because it's genuine Alliance-fuel when paired.
        EngineRole(
            name="creature_entry_trigger",
            description="Triggers whenever a creature enters under your control — multiplies Alliance value",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"whenever\s+(?:a|another|one\s+or\s+more)\s+(?:other\s+)?creature[s]?\s+(?:you\s+control\s+)?enters"),
                    0.90,
                    "Triggers on creature ETB — fires every Alliance trigger"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+a\s+creature\s+enters\s+(?:the\s+battlefield\s+)?under\s+your\s+control"),
                    0.90,
                    "Fires on each creature entry under your control"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:creatures?\s+entering|each\s+time\s+a\s+creature\s+enters)"),
                    0.80,
                    "Generic creature entry trigger"
                ),
            ],
        ),

        # ----- ROLE 3: TOKEN GENERATOR -----
        # Token generators create multiple creature entries cheaply —
        # essential for hitting the second Alliance trigger each turn.
        # Weight lowered 1.1 -> 0.4 (2026-04-18 audit): every token maker
        # in Magic matches this role; not Alliance-specific without payoff.
        EngineRole(
            name="token_generator",
            description="Creates creature tokens — each token entry triggers Alliance abilities",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*create[s]?\s+(?:a|an|one\s+or\s+more)\s+(?:\d/\d\s+)?(?:\w+\s+)*creature\s+token"),
                    0.85,
                    "Repeating token creation: multiple Alliance triggers per turn"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:if\s+one\s+or\s+more\s+tokens\s+would\s+be\s+created|whenever.*create.*additional)"),
                    0.90,
                    "Token multiplication: doubles Alliance trigger count"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"create[s]?\s+(?:a|an|\d+|X)\s+(?:\d/\d\s+)?(?:\w+\s+)*creature\s+token"),
                    0.70,
                    "Creates creature tokens — each triggers Alliance"
                ),
            ],
        ),

        # ----- ROLE 4: MASS / CHEAP ENTRY -----
        # Cards that put multiple creatures into play simultaneously or cost
        # very little — the key to hitting the 2nd Alliance trigger per turn.
        # Weight lowered 1.0 -> 0.4 (2026-04-18 audit): this role contained
        # the biggest primitive bleed — 1,322 cards tiered B+ on this alone.
        # Multi-token creators are common across all go-wide archetypes.
        EngineRole(
            name="mass_entry",
            description="Puts multiple creatures into play at once or enables chaining creature plays",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:create[s]?\s+(?:two|three|\d+)\s+(?:\d/\d\s+)?(?:\w+\s+)*creature\s+token|put[s]?\s+(?:two|three|\d+)[^.]+creature[s]?\s+(?:tokens?\s+)?onto\s+the\s+battlefield)"),
                    0.90,
                    "Creates multiple creature entries at once — guaranteed double Alliance trigger"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:convoke|flash|\{0\}|mana\s+cost\s+(?:is\s+)?(?:reduced|less))"),
                    0.70,
                    "Cheap/free casting — enables chaining multiple creatures per turn"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"put[s]?\s+(?:a|an|all|each|\d+)\s+(?:creature[s]?|them)\s+(?:from[^.]+)?(?:onto|into|on)\s+the\s+battlefield"),
                    0.80,
                    "Deploys creatures directly to battlefield — immediate Alliance triggers"
                ),
            ],
        ),

        # ----- ROLE 5: BOARD-WIDE BUFF -----
        # Alliance scales best when the board is wide — anthem effects and
        # global buffs turn the go-wide plan into a game-ending attack.
        # Weight lowered 0.9 -> 0.4 (2026-04-18 audit): every anthem in MTG
        # matches this (Glorious Anthem, Honor of the Pure, etc). Generic
        # aggro tool, not Alliance-specific signal.
        EngineRole(
            name="board_buff",
            description="Buffs all your creatures — converts Alliance's wide board into lethal attacks",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:creatures?\s+you\s+control|each\s+creature\s+you\s+control)\s+(?:get[s]?|have|has|gain[s]?)\s+\+\d"),
                    0.90,
                    "Global creature buff — scales with Alliance's wide board"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\b.*(?:attack[s]?|enters)[^.]*(?:creatures?\s+you\s+control|each\s+creature)[^.]*(?:get[s]?|gain[s]?)\s+\+"),
                    0.80,
                    "Conditional global buff — fires on the attacks Alliance enables"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\banthem\b|(?:\+\d/\+\d)\s+(?:to\s+all|until\s+end\s+of\s+turn[^.]*creatures?\s+you\s+control)"),
                    0.70,
                    "Anthem effect: global power boost for the Alliance army"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="creature_enters",
            description="Creature entering — every entry potentially triggers Alliance",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:whenever.*enters|creature.*enters\s+(?:the\s+battlefield\s+)?under\s+your\s+control)"),
                    0.70,
                    "Creature entry trigger — fires on every Alliance activation"
                ),
            ],
        ),
    ],

    tribal=TribalSynergy(
        relevant_types=["Mutant", "Turtle", "Ninja"],
        weight=0.5,
        matchers=[
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"whenever.*(?:a|another)\s+(?:mutant|turtle|ninja).*enters"),
                0.80,
                "Tribal ETB trigger: Mutant/Turtle/Ninja entries trigger Alliance"
            ),
            RoleMatcher(
                RoleType.MULTIPLIER,
                _p(r"(?:other\s+)?(?:mutant|turtle|ninja)s?\s+(?:you control\s+)?(?:get|gain|have)\s+\+"),
                0.75,
                "Tribal lord: buffs the Alliance army"
            ),
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"(?:each|all|other)\s+(?:mutant|turtle|ninja)"),
                0.60,
                "References tribal type broadly"
            ),
        ],
    ),

    escalation_markers=[
        _p(r"\balliance\b"),
        _p(r"second\s+time\s+this\s+ability"),
        _p(r"whenever\s+another\s+creature[^.]+enters"),
    ],

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),
    multi_role_bonus=1.35,
    repeated_bonus=1.6,
)


# ---------------------------------------------------------------------------
# SECRETS OF STRIXHAVEN (SOS) SET-SPECIFIC ENGINES
# Set releases 2026-04-24. Five college-based archetypes, each with a
# distinct new keyword mechanic (Repartee, Opus, Infusion, Increment) plus
# Lorehold's returning flashback/graveyard-leaves theme.
# ---------------------------------------------------------------------------

# ---- SOS SILVERQUILL REPARTEE (W/B) ----
# Loop: Cast instant/sorcery that targets a creature → Repartee trigger fires
# → counters/damage/life-swing compounds → creatures scale via targeting loop.
# Distinct from normal spellslinger because the trigger requires TARGETING A
# CREATURE specifically, not just casting any instant/sorcery.
SOS_SILVERQUILL_REPARTEE_ENGINE = EngineTemplate(
    name="SOS Silverquill Repartee",
    set_tag="SOS",
    preferred_colors=["W", "B"],
    loop_description=(
        "Cast instant/sorcery targeting a creature → Repartee triggers on your "
        "Repartee creatures → counters/damage/drain pile up → more targets generated, "
        "more triggers fire, combat math shifts in your favor"
    ),

    roles=[
        # ----- ROLE 1: REPARTEE PAYOFF -----
        # The namesake keyword. Every card with "Repartee" triggers when you
        # cast an instant/sorcery that targets a creature. These are the
        # scaling engines the archetype is built around.
        EngineRole(
            name="repartee_payoff",
            description="Has the Repartee keyword — triggers when you cast creature-targeting instants/sorceries",
            weight=1.4,
            matchers=[
                # Full Repartee template with em-dash or hyphen
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"repartee\s*[—\-–][^.]*whenever\s+you\s+cast\s+an\s+instant\s+or\s+sorcery[^.]*targets?\s+a\s+creature"),
                    0.95,
                    "Repartee keyword: triggers on creature-targeting spells"
                ),
                # Reminder-text-less form (oracle text sometimes omits reminder)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\brepartee\b"),
                    0.80,
                    "Repartee keyword present (generic match)"
                ),
                # Cards that trigger on creature-targeting spells without the
                # Repartee keyword explicitly (functionally identical older cards)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+an?\s+(?:instant\s+or\s+sorcery|spell)[^.]*targets?\s+(?:a|another|one\s+or\s+more)\s+creature"),
                    0.85,
                    "Functional Repartee: trigger on creature-targeting cast"
                ),
                # Heroic: triggers when targeted by ANY spell (Hero of Iroas, Battlewise Hoplite, etc.)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bheroic\b"),
                    0.80,
                    "Heroic: triggers when targeted by spells — payoff for creature-targeting"
                ),
            ],
        ),

        # ----- ROLE 2: CREATURE-TARGETING SPELL -----
        # The fuel for Repartee: instants and sorceries that target creatures.
        # Includes combat tricks (pump spells), removal, bounce, tap effects.
        # Cheap ones are ideal — you want many triggers per turn.
        EngineRole(
            name="creature_targeting_spell",
            description="Instant/sorcery that targets a creature — fuels Repartee triggers",
            weight=1.0,
            matchers=[
                # "Target creature gets +X/+Y" — combat tricks
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"target\s+creature\s+(?:you\s+control\s+)?gets?\s+\+"),
                    0.85,
                    "Creature-targeting pump spell"
                ),
                # "Target creature gets -X/-Y" — removal/debuff
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"target\s+creature\s+(?:an\s+opponent\s+controls\s+)?gets?\s+-\d"),
                    0.85,
                    "Creature-targeting debuff (shrink/kill)"
                ),
                # "Destroy target creature" — direct removal
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"(?:destroy|exile)\s+target\s+creature"),
                    0.80,
                    "Creature-targeting removal"
                ),
                # "Damage to target creature" — burn aimed at creatures
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"deals?\s+\d+\s+damage\s+to\s+target\s+creature"),
                    0.85,
                    "Damage to target creature (burn-removal)"
                ),
                # "Return target creature to its owner's hand" — bounce
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"return\s+target\s+creature\s+to\s+(?:its|an?)\s+owner['s]*\s+hand"),
                    0.70,
                    "Creature-targeting bounce"
                ),
                # "Target creature gains [ability] until end of turn" — tricks
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"target\s+creature\s+(?:you\s+control\s+)?gains?\s+\w+(?:\s+and\s+\w+)?\s+until"),
                    0.70,
                    "Creature-targeting ability grant (combat trick)"
                ),
            ],
        ),

        # ----- ROLE 3: PREPARE / PREPARED SPELL ATTACHER -----
        # SOS prepare mechanic: creatures enter prepared with an attached
        # spell; while prepared, you can cast a copy of the spell (which
        # targets a creature, feeding Repartee). Multiple templating forms:
        #   "This creature enters prepared."
        #   "While it's prepared, you may cast a copy of its spell."
        #   "target creature becomes prepared"
        #   "unprepares it"
        EngineRole(
            name="prepare_spell",
            description="References the prepare mechanic — creatures wearing prepared spells",
            weight=0.9,
            min_pool=5,
            matchers=[
                # The most common SOS form: creature enters prepared
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\benters?\s+prepared\b"),
                    0.90,
                    "Creature enters prepared (carries an attached spell)"
                ),
                # "While it's prepared, you may cast..." — the activation
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"while\s+(?:it|this\s+creature)(?:['s]+|\s+is)\s+prepared"),
                    0.90,
                    "While prepared: conditional spell-cast ability"
                ),
                # Effects that set a creature's state to prepared
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bbecomes?\s+prepared\b"),
                    0.90,
                    "Makes a creature prepared (attaches a prepare spell)"
                ),
                # State-clearing trigger
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bunprepares?\b"),
                    0.80,
                    "Unprepares a creature (cast-copy resolution)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bprepare\s+spell"),
                    0.85,
                    "References prepare spells"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"\bprepared\s+creature"),
                    0.70,
                    "Cares about prepared creatures"
                ),
            ],
        ),

        # ----- ROLE 4: INKLING TOKEN CREATION -----
        # Silverquill tribal flavor: Inkling tokens are W/B 2/1 flyers.
        # Bodies to target for Repartee pumps and attack value.
        EngineRole(
            name="inkling_tokens",
            description="Creates Inkling tokens — W/B flying bodies that slot into Repartee plans",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"creates?\s+(?:\w+\s+)?inkling\s+(?:creature\s+)?token"),
                    0.90,
                    "Creates Inkling tokens"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\binkling\b"),
                    0.60,
                    "References Inkling (tribal or token)"
                ),
            ],
        ),

        # ----- ROLE 5: CREATURE PROTECTION -----
        # "Targeted protection" — hex-proof grants, indestructible, counter
        # protection. These let you protect your Repartee engines from
        # opponents' removal so the trigger machine keeps firing.
        EngineRole(
            name="creature_protection",
            description="Protects your creatures — keeps Repartee engines alive through removal",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"target\s+creature\s+(?:you\s+control\s+)?gains?\s+(?:hexproof|indestructible|protection)"),
                    0.85,
                    "Grants protection to target creature (self-target enables Repartee)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"creatures?\s+you\s+control\s+(?:have|gain)\s+(?:hexproof|indestructible|ward)"),
                    0.75,
                    "Blanket protection for your creatures"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="creature_targeted",
            description="A creature becomes the target of your spell — the Repartee trigger condition",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:this\s+creature|a\s+creature\s+you\s+control)\s+becomes\s+the\s+target"),
                    0.70,
                    "Trigger on being targeted (synergizes with Repartee casts)"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[],  # All SOS keywords fully covered by primary roles; LLM escalation never needed

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),  # Set-specific: smaller playable pool, more forgiving
    multi_role_bonus=1.30,

    # --- Archetype-membership precision (Stage 2 over-fire fix, 2026-06-25) ---
    # Repartee is the ONLY role that signals "this pool is Silverquill". Role 2
    # (creature_targeting_spell = all generic removal/tricks) and Role 3
    # (prepare_spell = the SET-WIDE prepare mechanic, on creatures of every colour)
    # are generic FUEL: relevant only when Repartee payoffs exist. Without this
    # guard Silverquill tags 20-25 of ~76 nonland cards (all B/C, no S/A), so its
    # premium degenerates into a quality echo and BW over-fires (3/6 -> see the
    # §3/§4 investigation artifacts). N=2 derived from the Role-1 payoff density
    # gap (true-Silverquill Pool_1=4/Pool_2=2 vs no-payoff Pool_3=1/Pool_6=1);
    # weight 0.5 de-degenerates the premium while holding the genuine Silverquill
    # pools. Fixes Pool_5/Pool_6, holds Pool_1/2/4 (5/6; Pool_3 is an out-of-scope
    # Lorehold-vs-Witherbloom call — see s4_lever_analysis_and_scope_flag.md).
    payoff_roles=["repartee_payoff"],
    fuel_payoff_threshold=2,
    fuel_distinctiveness_weight=0.5,
)


# ---- SOS PRISMARI OPUS (U/R) ----
# Loop: Ramp into 5+ mana → cast instant/sorcery for 5+ mana → Opus "big" mode
# triggers fire → more card draw, more damage, more tokens → snowball.
# Distinct from generic spellslinger because spells must be EXPENSIVE to get
# full value — cheap burn is anti-synergy.
SOS_PRISMARI_OPUS_ENGINE = EngineTemplate(
    name="SOS Prismari Opus",
    set_tag="SOS",
    preferred_colors=["U", "R"],
    loop_description=(
        "Ramp with instant-speed mana sources → cast instant/sorcery for 5+ mana "
        "→ Opus trigger fires its bigger mode → draw/damage/token payoff → find "
        "the next big spell → repeat"
    ),

    roles=[
        # ----- ROLE 1: OPUS PAYOFF -----
        # Cards with the Opus keyword. They give a small bonus on any
        # instant/sorcery cast, and a BIG bonus when 5+ mana is spent.
        EngineRole(
            name="opus_payoff",
            description="Has the Opus keyword — scales up when you cast 5+ mana spells",
            weight=1.4,
            matchers=[
                # Full Opus template
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"opus\s*[—\-–][^.]*whenever\s+you\s+cast\s+an\s+instant\s+or\s+sorcery"),
                    0.95,
                    "Opus keyword: scales with instant/sorcery casts"
                ),
                # Bare keyword
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bopus\b"),
                    0.80,
                    "Opus keyword present"
                ),
                # Functional match: anything that checks "5 or more mana was spent"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:five|5)\s+or\s+more\s+mana\s+was\s+spent"),
                    0.90,
                    "Five-mana threshold trigger (Opus condition)"
                ),
            ],
        ),

        # ----- ROLE 2: INSTANT/SORCERY TRIGGER -----
        # Generic spellslinger-style triggers. Opus payoffs still fire off
        # cheap spells (just without the bonus), so these remain relevant.
        EngineRole(
            name="spellcast_trigger",
            description="Triggers whenever you cast an instant or sorcery — compounds with Opus cards",
            weight=1.0,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+(?:an?\s+)?(?:instant|sorcery|instant\s+or\s+sorcery)(?:\s+spell)?"),
                    0.85,
                    "Classic spellslinger trigger"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bmagecraft\b"),
                    0.90,
                    "Magecraft (Strixhaven returning mechanic)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bprowess\b"),
                    0.70,
                    "Prowess: triggers on noncreature spell cast"
                ),
            ],
        ),

        # ----- ROLE 3: MANA ACCELERATION FOR SPELLS -----
        # Getting to 5+ mana consistently is the hard part. Cards that add
        # mana (especially restricted to instant/sorcery casting) are core.
        EngineRole(
            name="spell_mana_boost",
            description="Produces extra mana — helps reach the 5-mana Opus threshold",
            weight=1.0,
            matchers=[
                # "Add {X}{Y}. Spend this mana only to cast instant/sorcery"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"add\s+\{[^}]+\}(?:\{[^}]+\})*[^.]*spend\s+this\s+mana\s+only\s+to\s+cast\s+(?:instant|sorcery)"),
                    0.95,
                    "Spell-only mana: pure Opus fuel"
                ),
                # Ritual-style mana: must add COLORED mana (not generic {C}{C}
                # rocks like Sol Ring, which are universal staples and shouldn't
                # tier as Prismari-specific signal).
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"add\s+(?:\{[URGBW]\}\s*){2,}"),
                    0.70,
                    "Adds 2+ colored mana (ritual acceleration, excludes Sol Ring)"
                ),
                # Treasure generation (any color, can fund big spells)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"creates?\s+(?:a\s+|\w+\s+)?treasure\s+token"),
                    0.65,
                    "Treasure token: on-demand mana toward the 5-mana threshold"
                ),
            ],
        ),

        # ----- ROLE 4: X-COST / VARIABLE COST SPELL -----
        # X-cost spells naturally cross the 5-mana threshold in the mid-late
        # game and double as early plays. They're the flexible Opus fuel.
        EngineRole(
            name="x_cost_spell",
            description="Has X in mana cost — naturally scales into the 5+ mana Opus bonus band",
            weight=0.9,
            matchers=[
                # X in mana cost (crude — also catches X on the card for other
                # reasons, but X-cost cards are high-signal for Opus decks)
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{X\}"),
                    0.80,
                    "X in mana cost or activation — scales with available mana"
                ),
                # "Mana value equal to" — scales with big spells
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:equal\s+to|\bX\s+is)\s+[^.]*mana\s+value"),
                    0.70,
                    "Effect scales with mana value — rewards big spells"
                ),
            ],
        ),

        # ----- ROLE 5: COST REDUCTION -----
        # Reducing the cost of instants/sorceries makes 5-mana spells
        # castable turn 3-4, dramatically accelerating the Opus trigger curve.
        EngineRole(
            name="spell_cost_reduction",
            description="Reduces the cost of instants/sorceries — accelerates hitting 5-mana Opus mode",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:instant|sorcery)[^.]*costs?\s+\{\d\}\s+less"),
                    0.90,
                    "Instant/sorcery cost reduction"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:this\s+spell|instant\s+and\s+sorcery\s+spells)\s+costs?\s+\{?\w*\}?\s+less"),
                    0.80,
                    "Spell cost reduction (broad)"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="noncreature_spell_cast",
            description="Casting a noncreature spell — generic trigger hook",
            weight=0.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+(?:a\s+)?noncreature"),
                    0.70,
                    "Noncreature-spell trigger"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        _p(r"(?:five|5)\s+or\s+more\s+mana"),
        _p(r"\{X\}"),
    ],

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),
    multi_role_bonus=1.30,
)


# ---- SOS WITHERBLOOM INFUSION (B/G) ----
# Loop: Generate Pest tokens (or gain life by other means) → lifegain triggers
# Infusion payoffs → board grows / opponents lose life → pests attack for more
# lifegain → repeat.
# Distinct from generic Lifegain because Infusion has conditional "if you
# gained life this turn" template — it needs AT LEAST ONE lifegain event per
# turn, not magnitude-scaling like Ajani's Pridemate.
SOS_WITHERBLOOM_INFUSION_ENGINE = EngineTemplate(
    name="SOS Witherbloom Lifegain",
    set_tag="SOS",
    preferred_colors=["B", "G"],
    loop_description=(
        "Generate Pest tokens or gain life → Infusion condition 'you gained life "
        "this turn' is satisfied → Infusion effects turn on (buffs, removal, draw) "
        "→ pests attack for more lifegain → next turn's Infusion fires again"
    ),

    roles=[
        # ----- ROLE 1: INFUSION PAYOFF -----
        # Cards with Infusion keyword. Template: effect conditional on
        # whether you gained life this turn (binary check, not magnitude).
        EngineRole(
            name="infusion_payoff",
            description="Has the Infusion keyword — effect activates if you gained life this turn",
            weight=1.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"infusion\s*[—\-–][^.]*(?:if|unless)\s+you\s+gained\s+life"),
                    0.95,
                    "Infusion keyword: lifegain-conditional effect"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\binfusion\b"),
                    0.80,
                    "Infusion keyword present"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"if\s+you\s+gained\s+life\s+this\s+turn"),
                    0.85,
                    "Conditional effect on turn's lifegain (Infusion pattern)"
                ),
            ],
        ),

        # ----- ROLE 2: LIFEGAIN TRIGGER / SATISFIER -----
        # Any reliable way to gain life ONCE per turn satisfies Infusion.
        # Value beyond that doesn't matter to the keyword (but still helps
        # with Pest tokens, etc.). These are the consistency pieces.
        EngineRole(
            name="lifegain_event",
            description="Produces a lifegain event each turn — satisfies Infusion's 'gained life' check",
            weight=0.3,  # enabler-bleed fix: was 1.0; solo score now caps at ~0.43 (C tier)
            matchers=[
                # "Whenever [X] enters, you gain life" — ETB trigger
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:whenever|when)\s+[^.]+\benters[^.]*you\s+gain\s+\d+\s+life"),
                    0.85,
                    "ETB lifegain trigger"
                ),
                # Lifelink — attacking gains life
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\blifelink\b"),
                    0.75,
                    "Lifelink: combat damage gains life"
                ),
                # Direct lifegain effect
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"you\s+gain\s+\d+\s+life"),
                    0.65,
                    "Direct lifegain effect"
                ),
                # "Whenever you gain life" — payoff that both feeds Infusion and benefits
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+gain\s+life"),
                    0.80,
                    "Lifegain-triggered payoff"
                ),
            ],
        ),

        # ----- ROLE 3: PEST TOKEN CREATION -----
        # Pests are 1/1 B/G tokens that grant life on death/attack. They're
        # the primary Infusion-feeding mechanic because each Pest death is
        # another lifegain event.
        EngineRole(
            name="pest_creator",
            description="Creates Pest tokens — B/G 1/1 bodies that gain life on death/attack",
            weight=0.9,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"creates?\s+(?:\w+\s+)*pest\s+(?:creature\s+)?token"),
                    0.90,
                    "Creates Pest tokens"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bpest\b[^.]*token"),
                    0.75,
                    "Pest token reference"
                ),
            ],
        ),

        # ----- ROLE 4: DRAIN / LIFE-SWING FINISHER -----
        # Cards that drain opponents or convert lifegain into opponent life
        # loss. Caps the deck because lifegain alone doesn't win — you need
        # to translate it into damage.
        EngineRole(
            name="drain_finisher",
            description="Converts lifegain/pest deaths into opponent life loss — closes games",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:each|target)\s+opponent\s+loses?\s+\d+\s+life"),
                    0.85,
                    "Opponent life loss (drain)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:you\s+gain\s+life|a\s+pest)[^.]*loses?\s+life"),
                    0.90,
                    "Lifegain/Pest-triggered drain"
                ),
            ],
        ),

        # ----- ROLE 5: SACRIFICE OUTLET FOR PESTS -----
        # Deliberately sacrificing Pests (vs. waiting for death) accelerates
        # the lifegain tempo — pairs with infusion by compressing triggers.
        EngineRole(
            name="sacrifice_outlet",
            description="Sacrifices creatures for value — accelerates Pest death lifegain",
            weight=0.6,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"sacrifice\s+a\s+creature[:,](?!\s+(?:you\s+)?lose)"),
                    0.80,
                    "Sacrifice a creature as activated cost"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bdevour\b"),
                    0.70,
                    "Devour: sacrifice creatures for counters"
                ),
                # Plumb the Forbidden: additional cost — sacrifice one or more creatures
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"as\s+an\s+additional\s+cost\s+to\s+cast\s+this\s+spell[^.]*sacrifice\s+(?:one\s+or\s+more\s+)?(?:a\s+)?creatures?"),
                    0.85,
                    "Additional-cost sacrifice spell (Plumb the Forbidden)"
                ),
            ],
        ),

        # ----- ROLE 6: CREATURE-COUNT PAYOFF -----
        # Witherbloom floods the board with Pest tokens. Cards with affinity for
        # creatures, convoke, or "for each creature you control" effects scale
        # directly with that board state — they get cheaper or more powerful as
        # the Pest count grows. This role captures that synergy explicitly.
        EngineRole(
            name="creature_count_payoff",
            description="Scales in power or cost with creature count — rewards Pest token flood",
            weight=0.75,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\baffinity\s+for\s+creatures\b"),
                    0.95,
                    "Affinity for creatures: cost reduced by each creature you control"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"costs?\s+\{?1\}?\s+less\s+(?:to\s+cast\s+)?for\s+each\s+creature\s+you\s+control"),
                    0.90,
                    "Explicit per-creature cost reduction"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:instant|sorcery)\s+spells?\s+you\s+cast\s+have\s+affinity\s+for\s+creatures"),
                    0.95,
                    "Grants affinity-for-creatures to all instants/sorceries you cast"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"for\s+each\s+creature\s+you\s+control"),
                    0.70,
                    "Effect scales with creature count"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bconvoke\b"),
                    0.75,
                    "Convoke: tap creatures to help cast this spell"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="lifegain_event",
            description="A lifegain event occurs — satisfies Infusion's binary check",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"you\s+(?:gain|gained)\s+life"),
                    0.70,
                    "Lifegain event reference"
                ),
            ],
        ),
    ],

    tribal=TribalSynergy(
        relevant_types=["Pest"],
        weight=0.4,
        matchers=[
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"whenever\s+(?:a|another)\s+pest"),
                0.80,
                "Pest tribal trigger"
            ),
            RoleMatcher(
                RoleType.MULTIPLIER,
                _p(r"pests?\s+you\s+control\s+(?:get|have|gain)\s+\+"),
                0.75,
                "Pest tribal buff"
            ),
        ],
    ),

    escalation_markers=[
        _p(r"gained\s+life\s+this\s+turn"),
    ],

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),
    multi_role_bonus=1.30,
)


# ---- SOS LOREHOLD FLASHBACK (R/W) ----
# Loop: Cast instant/sorcery from hand → goes to graveyard → cast again via
# flashback → "cards leave your graveyard" payoffs fire → Spirit tokens,
# damage, +1/+1 counters → close the game.
# Distinct from Reanimator because it focuses on INSTANT/SORCERY graveyard
# recursion via flashback, not creature reanimation.
SOS_LOREHOLD_FLASHBACK_ENGINE = EngineTemplate(
    name="SOS Lorehold Flashback",
    set_tag="SOS",
    preferred_colors=["R", "W"],
    loop_description=(
        "Cast instant/sorcery from hand → it goes to graveyard → cast again via "
        "flashback (then exiled) → 'cards leave your graveyard' triggers fire "
        "(tokens/counters/damage) → archeologist creatures scale each cycle"
    ),

    roles=[
        # ----- ROLE 1: GRAVEYARD-LEAVES PAYOFF -----
        # The core Lorehold payoff. Cards like Owlin Historian and Garrison
        # Excavator trigger when cards leave your graveyard — flashback casts
        # (exile from GY) are the main fuel. These define the archetype.
        EngineRole(
            name="graveyard_leaves_payoff",
            description="Triggers when cards leave your graveyard — core Lorehold archeologist payoff",
            weight=1.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:one\s+or\s+more\s+)?cards?\s+leaves?\s+your\s+graveyard"),
                    0.95,
                    "Direct graveyard-leaves trigger"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:one\s+or\s+more\s+)?(?:nonland\s+)?cards?\s+(?:are\s+)?(?:put|exiled)\s+into\s+exile\s+from[^.]*\bgraveyard"),
                    0.90,
                    "Exile-from-graveyard trigger (flashback-style)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+[^.]*from\s+(?:a|your)\s+graveyard"),
                    0.90,
                    "Trigger on casting from graveyard (flashback/escape)"
                ),
            ],
        ),

        # ----- ROLE 2: FLASHBACK CARD -----
        # Cards with flashback are the fuel — they cast twice (hand + GY)
        # and exile on the second cast, feeding the graveyard-leaves triggers.
        EngineRole(
            name="flashback_card",
            description="Has flashback — double-uses spells and feeds graveyard-leaves triggers on exile",
            weight=1.2,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bflashback\b"),
                    0.90,
                    "Flashback keyword present"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"gains?\s+flashback"),
                    0.80,
                    "Grants flashback to other cards"
                ),
                # Escape, jump-start, retrace — flashback-adjacent GY recursion
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\b(?:escape|jump[- ]start|retrace|aftermath|disturb)\b"),
                    0.70,
                    "Flashback-adjacent graveyard recursion"
                ),
            ],
        ),

        # ----- ROLE 3: DISCARD / SELF-MILL ENABLER -----
        # Flashback cards are even better when discarded from hand — you pay
        # the flashback cost and skip the original cost entirely. These fill
        # the graveyard with playable spells.
        EngineRole(
            name="graveyard_filler",
            description="Puts cards from hand/library into your graveyard — fuels flashback casts",
            weight=0.3,  # enabler-bleed fix: was 0.9; solo score now caps at ~0.43 (C tier)
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bdiscard\s+(?:a|two|three|your)\s+(?:card|hand)"),
                    0.80,
                    "Discard to graveyard (flashback enabler)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bsurveil\b"),
                    0.80,
                    "Surveil: selective self-mill"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\blook\s+at\s+the\s+top[^.]*put[^.]*into\s+your\s+graveyard"),
                    0.85,
                    "Selective self-mill (surveil-style)"
                ),
                # Draw-discard "loot" engines also qualify
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"draw\s+(?:a|two)\s+cards?,?\s+then\s+discard"),
                    0.75,
                    "Looting: draws and bins cards"
                ),
                # "exile ... graveyard" — exiling from GY feeds graveyard-leaves triggers
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"exile\b[^.]*\bgraveyard\b"),
                    0.65,
                    "Exiles from graveyard — fuels graveyard-leaves payoffs"
                ),
            ],
        ),

        # ----- ROLE 4: GRAVEYARD CAST / COPY -----
        # Cards that cast directly from your graveyard amplify every flashback
        # by doubling or copying the effect.
        EngineRole(
            name="graveyard_cast",
            description="Casts or copies spells directly from your graveyard — multiplies flashback value",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:you\s+may\s+)?cast\s+(?:target|that)\s+(?:instant\s+or\s+sorcery\s+)?(?:card\s+)?from\s+(?:your|a)\s+graveyard"),
                    0.90,
                    "Explicit 'cast from graveyard' ability"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"copy\s+(?:target|that)\s+(?:instant|sorcery|spell)"),
                    0.70,
                    "Copy effects multiply flashback output"
                ),
                # Broader "cast ... from ... graveyard" — catches non-"target/that" phrasing
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"cast\b[^.]*\bfrom\b[^.]*\bgraveyard\b"),
                    0.70,
                    "Casts spells from graveyard (broader phrasing)"
                ),
            ],
        ),

        # ----- ROLE 5: SPIRIT TOKEN CREATION -----
        # Lorehold's flavor output: flashback-cast triggers often create
        # Spirit tokens (R/W 2/2, or 1/1 flyers). Body creation off GY events.
        EngineRole(
            name="spirit_tokens",
            description="Creates Spirit tokens — Lorehold's flavor board-presence output",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"creates?\s+[^.]*?spirit\s+(?:creature\s+)?token"),
                    0.90,
                    "Creates Spirit tokens"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bspirit\s+token"),
                    0.75,
                    "Spirit token reference"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="graveyard_exit",
            description="A card leaves your graveyard — Lorehold trigger condition",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"exile[^.]*from\s+(?:your|a)\s+graveyard"),
                    0.70,
                    "Graveyard exile event"
                ),
            ],
        ),
    ],

    tribal=TribalSynergy(
        relevant_types=["Spirit"],
        weight=0.3,
        matchers=[
            RoleMatcher(
                RoleType.REPEATED,
                _p(r"whenever\s+(?:a|another)\s+spirit"),
                0.75,
                "Spirit tribal trigger"
            ),
            RoleMatcher(
                RoleType.MULTIPLIER,
                _p(r"spirits?\s+you\s+control\s+(?:get|have|gain)\s+\+"),
                0.70,
                "Spirit tribal buff"
            ),
        ],
    ),

    escalation_markers=[
        _p(r"\bflashback\b"),
        _p(r"leaves?\s+your\s+graveyard"),
        _p(r"cast[^.]*from[^.]*graveyard"),
        _p(r"exile[^.]*graveyard"),
    ],

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),
    multi_role_bonus=1.30,
)


# ---- SOS QUANDRIX INCREMENT (G/U) ----
# Loop: Play small creature with Increment → cast spell with mana value
# greater than creature's P/T → +1/+1 counter → creature's P/T now higher,
# but if you cast even bigger spells it keeps scaling → evasion to connect.
# Distinct from generic +1/+1 Counters because counters arrive only on
# spell cast, conditional on spell cost exceeding current P/T.
SOS_QUANDRIX_INCREMENT_ENGINE = EngineTemplate(
    name="SOS Quandrix Increment",
    set_tag="SOS",
    preferred_colors=["G", "U"],
    loop_description=(
        "Deploy small creature with Increment → cast spell with mana value greater "
        "than creature's power/toughness → +1/+1 counter → cast bigger spell → "
        "more counters → evasion effects carry the scaled creature through blockers"
    ),

    roles=[
        # ----- ROLE 1: INCREMENT PAYOFF -----
        # Cards with Increment. The scaling engine — each qualifying spell
        # cast permanently grows the creature.
        EngineRole(
            name="increment_payoff",
            description="Has the Increment keyword — grows with each spell costing more than its P/T",
            weight=1.4,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"increment\s*\(whenever\s+you\s+cast\s+a\s+spell"),
                    0.95,
                    "Increment keyword (with reminder text)"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bincrement\b"),
                    0.80,
                    "Increment keyword present"
                ),
                # Functional (no keyword): "whenever you cast a spell, if mana
                # value is greater than this creature's power, put a counter"
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+you\s+cast\s+a\s+spell[^.]*greater\s+than\s+this\s+creature['s]*\s+(?:power|toughness)"),
                    0.90,
                    "Functional Increment: cast-triggered counter with P/T gate"
                ),
                # P/T comparison without trigger qualifier — Increment-style gate
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"greater\s+than\s+(?:this\s+creature|its)['s]*\s+(?:power|toughness)"),
                    0.75,
                    "Mana value vs P/T comparison — Increment-style gate"
                ),
            ],
        ),

        # ----- ROLE 2: +1/+1 COUNTER AMPLIFICATION -----
        # Doubling Season, Hardened Scales-style effects. Increment gives one
        # counter per trigger; amplifiers double it. These are the multipliers.
        EngineRole(
            name="counter_amplification",
            description="Doubles or bonuses +1/+1 counters — multiplies each Increment trigger",
            weight=1.0,
            matchers=[
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"(?:twice\s+that\s+many|that\s+many\s+plus\s+one|one\s+more)[^.]*counter"),
                    0.90,
                    "Counter doubling/bonus effect"
                ),
                RoleMatcher(
                    RoleType.MULTIPLIER,
                    _p(r"if\s+(?:one\s+or\s+more\s+)?\+1/\+1\s+counters?\s+would\s+be\s+(?:put|placed)"),
                    0.85,
                    "Replacement effect on +1/+1 counter placement"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bproliferate\b"),
                    0.75,
                    "Proliferate: adds counters to already-incremented creatures"
                ),
                # Tanazir Quandrix: doubles +1/+1 counters on target creature (ETB)
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"double\s+the\s+number\s+of\s+\+1/\+1\s+counters?\s+on\s+target"),
                    0.90,
                    "Doubles +1/+1 counters on target creature (Tanazir Quandrix)"
                ),
            ],
        ),

        # ----- ROLE 3: EVASION GRANTING -----
        # A 5/5 flying creature off Increment wins games; a 5/5 ground pounder
        # gets chump-blocked. Evasion (especially flying/trample) is critical
        # for converting scaled stats to damage.
        EngineRole(
            name="evasion_granter",
            description="Grants flying/trample/unblockable — carries grown Increment creatures past blockers",
            weight=0.3,  # enabler-bleed fix: was 0.9; solo score now caps at ~0.43 (C tier)
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"(?:creatures?\s+you\s+control|target\s+creature)\s+(?:have|gains?|has)\s+(?:flying|trample|menace|unblockable)"),
                    0.85,
                    "Grants evasion to your creatures"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"can(?:'t| not)\s+be\s+blocked"),
                    0.85,
                    "Unblockable effect"
                ),
                RoleMatcher(
                    RoleType.ONE_SHOT,
                    _p(r"target\s+creature\s+you\s+control\s+gets?\s+\+[\d]+/\+[\d]+\s+and\s+gains?\s+(?:flying|trample)"),
                    0.80,
                    "Evasive pump spell"
                ),
            ],
        ),

        # ----- ROLE 4: BIG SPELLCASTING / X-COST -----
        # Increment needs a spell WITH MANA VALUE GREATER than creature's P/T.
        # X-cost spells and high-mana-value sorceries make hitting the trigger
        # threshold reliable as the creature grows.
        EngineRole(
            name="big_mana_spell",
            description="High mana value or X-cost spells — reliably exceeds Increment's P/T gate",
            weight=0.8,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\{X\}"),
                    0.70,
                    "X-cost spell: flexes above current P/T"
                ),
                # Cards that care about mana value of spells cast
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"mana\s+value\s+\d+\s+or\s+(?:greater|more)"),
                    0.75,
                    "References high mana value (big-spell matters)"
                ),
                # Scoped "mana value" — catches threshold comparisons without flooding on all card text
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"mana\s+value\s+(?:is\s+)?(?:greater\s+than|of\s+\d+|\d+\s+or\s+(?:greater|more)|X\s+or\s+greater)"),
                    0.70,
                    "Mana value threshold qualifier — reliably exceeds Increment gate"
                ),
            ],
        ),

        # ----- ROLE 5: FRACTAL TOKEN CREATION -----
        # Quandrix's flavor token: G/U Fractals enter with X +1/+1 counters,
        # which directly feed Increment's counter loop.
        EngineRole(
            name="fractal_tokens",
            description="Creates Fractal tokens — Quandrix's X-variable counter-bearing bodies",
            weight=0.7,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"creates?\s+(?:\w+\s+)*fractal\s+(?:creature\s+)?token"),
                    0.90,
                    "Creates Fractal tokens"
                ),
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"\bfractal\b"),
                    0.65,
                    "Fractal reference (tribal/token)"
                ),
            ],
        ),
    ],

    implicit_events=[
        ImplicitEvent(
            name="counter_placed",
            description="A +1/+1 counter is placed — Increment's output, Amp's input",
            weight=0.5,
            matchers=[
                RoleMatcher(
                    RoleType.REPEATED,
                    _p(r"whenever\s+(?:one\s+or\s+more\s+)?\+1/\+1\s+counters?\s+(?:are|is)\s+put"),
                    0.85,
                    "Trigger on +1/+1 counter placement"
                ),
            ],
        ),
    ],

    tribal=None,

    escalation_markers=[
        # greater-than-P/T marker removed: fully shadowed by increment_payoff role pattern.
        # Narrow "mana value" to threshold comparisons — raw mana_value floods on ~2k+ cards.
        _p(r"mana\s+value\s+(?:is\s+)?(?:greater\s+than|\d+\s+or\s+(?:greater|more)|X\s+or\s+greater)"),
    ],

    tier_thresholds=(3.5, 2.2, 1.0, 0.3),
    multi_role_bonus=1.30,
)


# Collect all engines for easy access
ALL_ENGINES: dict[str, EngineTemplate] = {
    MUTAGEN_ENGINE.name: MUTAGEN_ENGINE,
    LANDFALL_ENGINE.name: LANDFALL_ENGINE,
    LIFEGAIN_ENGINE.name: LIFEGAIN_ENGINE,
    COUNTERS_ENGINE.name: COUNTERS_ENGINE,
    ARISTOCRATS_ENGINE.name: ARISTOCRATS_ENGINE,
    TOKENS_ENGINE.name: TOKENS_ENGINE,
    SPELLSLINGER_ENGINE.name: SPELLSLINGER_ENGINE,
    REANIMATOR_ENGINE.name: REANIMATOR_ENGINE,
    BLINK_ENGINE.name: BLINK_ENGINE,
    ENERGY_ENGINE.name: ENERGY_ENGINE,
    ENCHANTRESS_ENGINE.name: ENCHANTRESS_ENGINE,
    MILL_ENGINE.name: MILL_ENGINE,
    VOLTRON_ENGINE.name: VOLTRON_ENGINE,
    ARTIFACTS_ENGINE.name: ARTIFACTS_ENGINE,
    INFECT_ENGINE.name: INFECT_ENGINE,
    SUPERFRIENDS_ENGINE.name: SUPERFRIENDS_ENGINE,
    TMNT_SNEAK_ENGINE.name: TMNT_SNEAK_ENGINE,
    TMNT_DISAPPEAR_ENGINE.name: TMNT_DISAPPEAR_ENGINE,
    TMNT_ALLIANCE_ENGINE.name: TMNT_ALLIANCE_ENGINE,
    SOS_SILVERQUILL_REPARTEE_ENGINE.name: SOS_SILVERQUILL_REPARTEE_ENGINE,
    SOS_PRISMARI_OPUS_ENGINE.name: SOS_PRISMARI_OPUS_ENGINE,
    SOS_WITHERBLOOM_INFUSION_ENGINE.name: SOS_WITHERBLOOM_INFUSION_ENGINE,
    SOS_LOREHOLD_FLASHBACK_ENGINE.name: SOS_LOREHOLD_FLASHBACK_ENGINE,
    SOS_QUANDRIX_INCREMENT_ENGINE.name: SOS_QUANDRIX_INCREMENT_ENGINE,
}

# Ordered oldest → newest. available_set_tags() uses this so the sealed UI
# defaults to the most recent set. Add new set tags here when new set engines land.
SET_RECENCY_ORDER: list[str] = ["SOS", "TMNT"]


def engines_for_set(set_tag: str) -> dict[str, EngineTemplate]:
    """Return only engines matching the given set tag (case-insensitive)."""
    upper = set_tag.upper()
    return {k: v for k, v in ALL_ENGINES.items() if (v.set_tag or "").upper() == upper}


def available_set_tags() -> list[str]:
    """Return set tags ordered oldest-to-newest per SET_RECENCY_ORDER."""
    known = {t: i for i, t in enumerate(SET_RECENCY_ORDER)}
    all_tags = {e.set_tag for e in ALL_ENGINES.values() if e.set_tag}
    return sorted(all_tags, key=lambda t: known.get(t, len(SET_RECENCY_ORDER)))


# ---------------------------------------------------------------------------
# 4. CLASSIFIER
# ---------------------------------------------------------------------------

def _strip_reminder_text(text: str) -> str:
    """
    Remove reminder text (parenthesized rules explanations) to prevent false
    matches. Handles nested parens by running multiple passes until stable.
    """
    prev = None
    result = text
    while result != prev:
        prev = result
        result = re.sub(r"\([^()]*\)", "", result)
    return result


def _match_best(text: str, matchers: list[RoleMatcher]) -> Optional[RoleMatch]:
    """
    Run all matchers against text, return the single best match.
    Prefers MULTIPLIER > REPEATED > ONE_SHOT, then higher confidence.
    Returns None if nothing matches.
    """
    best: Optional[RoleMatch] = None
    for matcher in matchers:
        m = matcher.pattern.search(text)
        if m:
            candidate = RoleMatch(
                role_name="",  # Caller fills this in
                role_type=matcher.role_type,
                confidence=matcher.confidence,
                evidence=m.group(0)[:120],
                explanation=matcher.explanation_template,
            )
            if best is None or _match_priority(candidate) > _match_priority(best):
                best = candidate
    return best


# Clause boundary used by _split_clauses: " | " is the normalized newline
# separator injected by classify_card before matching. Splitting here
# prevents greedy `.*` patterns (in DOTALL mode) from swallowing the entire
# oracle text into one giant match that eats all subsequent abilities.
_CLAUSE_SPLIT = re.compile(r"\s\|\s")


def _split_clauses(text: str) -> list[tuple[int, str]]:
    """
    Split oracle text into clauses on pipe separators (which classify_card
    uses as newline replacements). Returns (absolute_start_offset, clause)
    tuples so multi-match positions can be rebased onto the original text
    for overlap detection.

    Modal bullets (" | • ...") are treated as continuations of their
    parent clause, not separate clauses. This lets modal activated
    abilities like Marath ({X}, Remove counters: Choose one -- Put
    counters / deal damage / create token) match within a single
    logical clause span.
    """
    clauses: list[tuple[int, str]] = []
    start = 0
    for m in _CLAUSE_SPLIT.finditer(text):
        end = m.start()
        # Look ahead: if the NEXT clause starts with a bullet mode, treat
        # this split as intra-clause (skip it) so the bullet folds into
        # the preceding ability.
        next_char_start = m.end()
        if next_char_start < len(text) and text[next_char_start] in ("•", "●", "+"):
            continue
        if end > start:
            clauses.append((start, text[start:end]))
        start = m.end()
    if start < len(text):
        clauses.append((start, text[start:]))
    return clauses if clauses else [(0, text)]


def _match_all_nonoverlapping(
    text: str, matchers: list[RoleMatcher],
) -> list[RoleMatch]:
    """
    Fix #3 (multi-match per role): find every non-overlapping match across
    all matchers for a role, not just the single best one.

    Algorithm:
      1. Split text into clauses on pipe separators so a greedy ".*" in
         one matcher can't reach across ability boundaries and swallow the
         rest of the card.
      2. For every matcher, run finditer() on each clause, rebasing the
         match positions onto the original text for absolute offsets.
      3. Rank candidates by (priority desc, confidence desc, earliest start).
      4. Greedily accept candidates whose (start, end) interval does not
         overlap any already-accepted interval (half-open).

    This lets Trading Post pick up each of its three sacrifice activated
    abilities independently, and lets Chatterfang register both its token
    multiplier and its Squirrel sac outlet without the greedy regex
    collapsing them into a single span.
    """
    clauses = _split_clauses(text)

    # (matcher, evidence_text, abs_start, abs_end)
    raw: list[tuple[RoleMatcher, str, int, int]] = []
    for base, clause in clauses:
        for matcher in matchers:
            for m in matcher.pattern.finditer(clause):
                raw.append((matcher, m.group(0), base + m.start(), base + m.end()))

    if not raw:
        return []

    type_order = {RoleType.MULTIPLIER: 3, RoleType.REPEATED: 2, RoleType.ONE_SHOT: 1, RoleType.NONE: 0}
    raw.sort(
        key=lambda r: (
            -type_order[r[0].role_type],
            -r[0].confidence,
            r[2],
        )
    )

    accepted: list[tuple[int, int]] = []
    results: list[RoleMatch] = []
    for matcher, evidence, s, e in raw:
        if any(not (e <= a_s or s >= a_e) for (a_s, a_e) in accepted):
            continue
        accepted.append((s, e))
        results.append(RoleMatch(
            role_name="",  # Caller fills this in
            role_type=matcher.role_type,
            confidence=matcher.confidence,
            evidence=evidence[:120],
            explanation=matcher.explanation_template,
        ))

    return results


def _match_priority(match: RoleMatch) -> tuple:
    """Higher = better. Prefer multiplier, then repeated, then higher confidence."""
    type_order = {RoleType.MULTIPLIER: 3, RoleType.REPEATED: 2, RoleType.ONE_SHOT: 1, RoleType.NONE: 0}
    return (type_order[match.role_type], match.confidence)


# Markers for abilities that self-exile or otherwise fire exactly once.
# A MULTIPLIER/REPEATED match whose evidence lives inside one of these
# clauses should be demoted to ONE_SHOT during scoring — the ability
# cannot recur because the card removes itself.
#
# Calibration finding (Sage of the Fang): regex saw "double the number
# of +1/+1 counters" and scored counter_amplification as REPEATED, but
# that clause is gated by "Exile this card from your graveyard" (Renew),
# so it fires only once in the entire game. LLM correctly scored it
# 2.36 vs regex 5.15. This fix closes that gap.
_ONE_SHOT_MARKERS = [
    re.compile(r"exile\s+(?:this|\S+)\s+(?:card\s+)?from\s+(?:your|the)\s+graveyard", re.IGNORECASE),
    re.compile(r"\brenew\s*[—\-]", re.IGNORECASE),
    re.compile(r"\bplot\s*\{", re.IGNORECASE),
    re.compile(r"\bflashback\b", re.IGNORECASE),
    re.compile(r"\bembalm\s*\{", re.IGNORECASE),
    re.compile(r"\beternalize\s*\{", re.IGNORECASE),
    re.compile(r"\bencore\s*\{", re.IGNORECASE),
    re.compile(r"jump[\s\-]start", re.IGNORECASE),
    re.compile(r"\bescape\s*[—\-\{]", re.IGNORECASE),
    re.compile(r"\baftermath\b", re.IGNORECASE),
    re.compile(r"\bdisturb\s*\{", re.IGNORECASE),
]


def _is_one_shot_context(text: str, evidence: str) -> bool:
    """
    Return True if `evidence` appears inside (after, same-clause) a
    one-shot ability marker in `text`. Same-clause = no sentence-terminating
    period between the marker and the evidence.
    """
    if not evidence:
        return False
    probe = evidence[:30].lower()
    ev_idx = text.lower().find(probe)
    if ev_idx < 0:
        return False
    for pat in _ONE_SHOT_MARKERS:
        m = pat.search(text[:ev_idx + len(evidence)])
        if m and m.end() <= ev_idx:
            between = text[m.end():ev_idx]
            # Same clause if no sentence-terminating period lies between them.
            # (Activated-ability colons ":" are fine — they don't end a clause.)
            if "." not in between:
                return True
    return False


def _demote_one_shot_matches(classification: CardClassification) -> None:
    """
    Mutate matches in-place: demote REPEATED/MULTIPLIER matches whose
    evidence is trapped inside a one-shot ability (Renew, Plot, flashback,
    exile-from-graveyard, etc.) down to ONE_SHOT.
    """
    text = classification.oracle_text
    all_matches = (
        classification.roles
        + classification.implicit_event_matches
        + classification.tribal_matches
    )
    for m in all_matches:
        if m.role_type in (RoleType.REPEATED, RoleType.MULTIPLIER):
            if _is_one_shot_context(text, m.evidence):
                m.role_type = RoleType.ONE_SHOT
                m.explanation += " (demoted: one-shot ability context)"


def classify_card(
    name: str,
    oracle_text: str,
    type_line: str,
    engine: EngineTemplate,
) -> CardClassification:
    """
    Classify a single card against an engine template.

    Three-layer matching:
    1. Primary roles -- does the card fill a functional role in the engine loop?
    2. Implicit events -- does the card trigger off side-effects the engine produces?
    3. Tribal -- does the card care about or belong to relevant creature types?

    Profiler→engine adapter (Fork A): `engine` may instead be a
    `profiler_engine.ProfilerEngine`, which classifies by a per-archetype lookup
    over an LLM profiler output rather than regex roles. It is duck-typed
    (`engine.is_profiler_engine`) so this module takes no import on the adapter.
    The authored `EngineTemplate` path below is unchanged.
    """
    if getattr(engine, "is_profiler_engine", False):
        return engine.classify(name)

    if not isinstance(oracle_text, str) or not oracle_text.strip():
        return CardClassification(card_name=name, oracle_text="", type_line=type_line or "",
                                  flags=["no_oracle_text"])

    result = CardClassification(card_name=name, oracle_text=oracle_text, type_line=type_line or "")
    text_clean = _strip_reminder_text(oracle_text.replace("\n", " | "))

    # --- Layer 1: Primary roles ---
    # Fix #3: collect ALL non-overlapping matches per role, not just the
    # single best one. This lets Chatterfang pick up both the multiplier
    # token effect and the sacrifice activated ability within a single
    # role, and lets Trading Post rack up multiple activated abilities
    # under sacrifice_outlet.
    for role in engine.roles:
        matches = _match_all_nonoverlapping(text_clean, role.matchers)
        for m in matches:
            m.role_name = role.name
            result.roles.append(m)

    # --- Layer 2: Implicit events ---
    # Multi-match for implicit events too: a card like Panharmonicon-style
    # ETB doubler could trigger on multiple implicit events, and each
    # independent trigger text deserves its own match.
    for event in engine.implicit_events:
        matches = _match_all_nonoverlapping(text_clean, event.matchers)
        for m in matches:
            m.role_name = f"implicit:{event.name}"
            result.implicit_event_matches.append(m)

    # --- Layer 3: Tribal ---
    if engine.tribal:
        # 3a: Does the card's text CARE about relevant types?
        best = _match_best(text_clean, engine.tribal.matchers)
        if best:
            best.role_name = "tribal:caring"
            result.tribal_matches.append(best)

        # 3b: Does the card's type_line CONTAIN a relevant type?
        tl_lower = (type_line or "").lower()
        for ctype in engine.tribal.relevant_types:
            if ctype.lower() in tl_lower:
                result.tribal_matches.append(RoleMatch(
                    role_name="tribal:being",
                    role_type=RoleType.ONE_SHOT,   # Being a type is passive
                    confidence=0.90,               # High conf -- type_line is unambiguous
                    evidence=f"type_line contains '{ctype}'",
                    explanation=f"Is a {ctype} -- benefits from tribal synergies in this engine",
                ))
                break  # One match is enough, don't double-count Mutant Ninja Turtle

    # --- One-shot demotion pass ---
    # Walk matches, downgrade REPEATED/MULTIPLIER to ONE_SHOT when the
    # evidence is inside a self-exile / Renew / Plot / flashback clause.
    _demote_one_shot_matches(result)

    # --- Scoring ---
    result.score = _compute_score(result, engine)
    result.tier = _assign_tier(result.score, engine)

    if result.is_ambiguous:
        result.flags.append("ambiguous -- recommend LLM review")

    return result


def _compute_score(classification: CardClassification, engine: EngineTemplate) -> float:
    """
    Score = primary_role_score + implicit_event_score + tribal_score

    Primary role score (fix #3 multi-match aware):
      For each role, take ALL matches in that role, rank them by raw value
      (type_bonus * confidence), and apply a decay factor of
      engine.per_role_rank_decay ** rank:
          contribution_i = type_bonus_i * confidence_i * decay^i
      Sum the contributions, multiply by role_weight, then apply the
      multi-role bonus based on the number of DISTINCT roles filled.
    Implicit event score:
      Same rank-decay treatment, grouped by event name, scaled by
      engine.implicit_event_weight.
    Tribal score:
      caring_match_score x tribal_caring_weight + being_bonus.
    """
    if not classification.roles and not classification.implicit_event_matches \
       and not classification.tribal_matches:
        return 0.0

    type_bonus_map = {
        RoleType.MULTIPLIER: engine.multiplier_bonus,
        RoleType.REPEATED: engine.repeated_bonus,
        RoleType.ONE_SHOT: 1.0,
        RoleType.NONE: 0.0,
    }
    decay = engine.per_role_rank_decay

    def _group_by(matches: list[RoleMatch], key_fn) -> dict[str, list[RoleMatch]]:
        groups: dict[str, list[RoleMatch]] = {}
        for m in matches:
            groups.setdefault(key_fn(m), []).append(m)
        return groups

    def _decayed_sum(matches: list[RoleMatch]) -> float:
        """Sum raw match values with rank decay: m0 + m1*d + m2*d^2 + ..."""
        # Rank by raw value (type_bonus * confidence) descending so the
        # strongest match gets full weight.
        ranked = sorted(
            matches,
            key=lambda m: type_bonus_map[m.role_type] * m.confidence,
            reverse=True,
        )
        total = 0.0
        for i, m in enumerate(ranked):
            raw = type_bonus_map[m.role_type] * m.confidence
            total += raw * (decay ** i)
        return total

    # --- Primary roles ---
    primary_total = 0.0
    role_groups = _group_by(classification.roles, lambda m: m.role_name)
    for role_name, matches in role_groups.items():
        role_def = next((r for r in engine.roles if r.name == role_name), None)
        if not role_def:
            continue
        primary_total += role_def.weight * _decayed_sum(matches)

    # Multi-role bonus: count DISTINCT roles filled, not total matches.
    distinct_roles = len({
        m.role_name for m in classification.roles if m.role_type != RoleType.NONE
    })
    if distinct_roles >= 2:
        primary_total *= engine.multi_role_bonus ** (distinct_roles - 1)

    # --- Implicit events ---
    implicit_total = 0.0
    event_groups = _group_by(
        classification.implicit_event_matches,
        lambda m: m.role_name.replace("implicit:", ""),
    )
    for event_name, matches in event_groups.items():
        event_def = next((e for e in engine.implicit_events if e.name == event_name), None)
        if not event_def:
            continue
        implicit_total += event_def.weight * _decayed_sum(matches)

    # Scale implicit events -- they're real synergy but less direct than primary roles
    implicit_total *= engine.implicit_event_weight

    # --- Tribal ---
    tribal_total = 0.0
    for match in classification.tribal_matches:
        if match.role_name == "tribal:caring":
            tribal_total += engine.tribal_caring_weight * type_bonus_map[match.role_type] * match.confidence
        elif match.role_name == "tribal:being":
            tribal_total += engine.tribal_being_bonus

    return round(primary_total + implicit_total + tribal_total, 3)


def _assign_tier(score: float, engine: EngineTemplate) -> str:
    """Band-based tiers. Thresholds come from the engine, not a global."""
    s_min, a_min, b_min, c_min = engine.tier_thresholds
    if score >= s_min:
        return "S"
    elif score >= a_min:
        return "A"
    elif score >= b_min:
        return "B"
    elif score >= c_min:
        return "C"
    else:
        return "noise"


def is_payoff_anchored(classification: CardClassification, engine: EngineTemplate) -> bool:
    """
    True if the card fired at least one of the engine's declared `payoff_roles`
    (the distinctive identity roles), i.e. its archetype tag is anchored by a real
    payoff rather than purely by generic fuel. Engines that declare no payoff_roles
    return False for every card (the membership-precision levers are then inert).

    Used by stage2_archetype_selector for the L1 fuel-gate (tag_archetypes) and the
    L2 distinctiveness-weighted premium (_archetype_premium).
    """
    if not engine.payoff_roles:
        return False
    payoff = set(engine.payoff_roles)
    return any(
        m.role_name in payoff and m.role_type != RoleType.NONE
        for m in classification.roles
    )


# ---------------------------------------------------------------------------
# 5. BATCH RUNNER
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
    Classify a batch of cards. Returns only those at or above min_tier,
    sorted by score descending.

    This is the primary entry point for OracleEngine integration:
        from role_taxonomy import classify_batch, MUTAGEN_ENGINE
        results = classify_batch(cards_as_dicts, MUTAGEN_ENGINE, min_tier="B")
    """
    tier_order = {"S": 4, "A": 3, "B": 2, "C": 1, "noise": 0}
    min_rank = tier_order.get(min_tier, 0)

    results = []
    for card in cards:
        name = card.get(name_key, "Unknown")
        oracle_raw = card.get(oracle_key)
        oracle = oracle_raw if isinstance(oracle_raw, str) else ""
        tl_raw = card.get(type_key)
        tl = tl_raw if isinstance(tl_raw, str) else ""
        c = classify_card(name, oracle, tl, engine)
        if tier_order.get(c.tier, 0) >= min_rank:
            results.append(c)

    results.sort(key=lambda x: x.score, reverse=True)
    return results


def print_results(results: list[CardClassification], top_n: int = 30):
    """Pretty-print top results with all three layers visible."""
    print(f"\n{'='*100}")
    print(f"{'RANK':<5} {'TIER':<5} {'SCORE':<8} {'ROLES':<6} {'IMPL':<5} {'TRIB':<5} {'MULT':<5} {'CARD NAME':<40} {'FLAGS'}")
    print(f"{'='*100}")
    for i, c in enumerate(results[:top_n], 1):
        roles_str = str(c.role_count)
        impl_str = str(len(c.implicit_event_matches)) if c.implicit_event_matches else ""
        trib_str = str(len(c.tribal_matches)) if c.tribal_matches else ""
        mult_str = "YES" if c.has_multiplier else ""
        flags_str = ", ".join(c.flags) if c.flags else ""
        print(f"{i:<5} {c.tier:<5} {c.score:<8.2f} {roles_str:<6} {impl_str:<5} {trib_str:<5} {mult_str:<5} {c.card_name:<40} {flags_str}")

    # Detail view for top 10
    print(f"\n{'='*100}")
    print("DETAIL -- TOP 10")
    print(f"{'='*100}")
    for c in results[:10]:
        print(f"\n  {c.card_name} [{c.tier}] -- Score: {c.score:.2f}")
        if c.roles:
            print("  Primary roles:")
            for r in c.roles:
                print(f"    > {r.role_name} ({r.role_type.value}, conf={r.confidence:.2f})")
                print(f"      {r.explanation}")
                print(f"      Evidence: \"{r.evidence}\"")
        if c.implicit_event_matches:
            print("  Implicit event matches:")
            for r in c.implicit_event_matches:
                print(f"    > {r.role_name} ({r.role_type.value}, conf={r.confidence:.2f})")
                print(f"      {r.explanation}")
        if c.tribal_matches:
            print("  Tribal matches:")
            for r in c.tribal_matches:
                print(f"    > {r.role_name} ({r.role_type.value}, conf={r.confidence:.2f})")
                print(f"      {r.explanation}")
        if c.flags:
            print(f"  ! Flags: {', '.join(c.flags)}")


# ---------------------------------------------------------------------------
# 6. MAIN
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

    impl_cards = [r for r in results if r.implicit_event_matches]
    print(f"Cards with implicit event synergy: {len(impl_cards)}")

    tribal_cards = [r for r in results if r.tribal_matches]
    print(f"Cards with tribal synergy: {len(tribal_cards)}")

    ambiguous = [r for r in results if r.is_ambiguous]
    print(f"Ambiguous (need LLM review): {len(ambiguous)} cards")
    if ambiguous:
        for a in ambiguous[:10]:
            print(f"  - {a.card_name} (score={a.score:.2f})")