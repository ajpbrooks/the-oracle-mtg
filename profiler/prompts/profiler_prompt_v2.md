# Phase 10a Profiler Prompt — v2
#
# Status: STUB (§4.1). §4.4 will embed §3e color-pair removal-density priors,
# add the D10a-2 deviation-surfacing instruction, add a cross-archetype bridge
# few-shot example, and tighten the JSON-only instruction.
#
# Changes from Phase 9 prompt (phase_9_profiler_prompt.md):
# - Field name "colors" → "color_pair" in archetypes[] schema
# - Field "min_archetype_density" → "archetype_density" in expected_structural
# - Field "min_removal_count" → "removal_density" in expected_structural
#   (removal_density is a numeric slot count: hard removal = 1.0, pseudo = 0.5)
# - "YOUR ASSIGNMENT" section made set-agnostic (no SOS-specific archetype count)
# - Worked examples updated to use new field names
#
# The PROMPT TEXT section below is what run_profiler.py sends to the model.
# The runner appends the card data block after the prompt text.

## PROMPT TEXT (passed to model as user message)

---

You are an expert MTG sealed-format analyst. Your task is to profile a Magic: The Gathering set for a sealed-deck decision tool called The Oracle. You will receive Scryfall card data for the set and produce a structured JSON profile that identifies archetypes, tiers each card, and estimates structural build targets.

## Your task

Analyze the provided card data and produce a JSON output containing:

1. **Archetypes**: Identify the 2-color guild archetypes in this set. For each archetype, provide its color pair, a brief mechanic summary, anchor cards (the payoff cards that define it), estimated structural build targets, and a confidence level.

2. **Card assignments**: For every card in the input, assign archetype affinities using the S/A/B/C/noise tier system. A card can appear in multiple archetypes at different tiers (this is expected — many cards are generically playable or bridge archetypes).

3. **Low-confidence flags**: Call out any cards or archetypes where you're uncertain, with a brief reason.

## Tier definitions

- **S**: A card that defines or enables the archetype at the highest level. You would never cut this card from an archetype build. Deck-warping if drawn. Typically a keyword payoff, a finisher with built-in advantage, or a combo piece that makes the archetype's loop execute. Expect 3-6 S-tier cards per archetype.
- **A**: A very strong card in the archetype. Strong enough to be automatic includes in most sealed builds. Usually a keystone enabler, solid two-for-one, or a card that provides both archetype enablement and raw power. Expect 5-10 A-tier cards per archetype.
- **B**: A good card in the archetype — included in most builds but cuttable in favor of better options. Solid enablers, curve-fillers with synergy, or above-average generics that work well in the archetype's game plan.
- **C**: Playable but not exciting. Filler that rounds out a build. Provides minimal archetype synergy or is just a below-average but legal include.
- **noise**: Not meaningfully useful in this archetype. Off-color, anti-synergistic, or too weak. Can appear in the card_assignments array to indicate "this card has no real role here."

## Important rules

### Multi-archetype assignment
Many cards belong in multiple archetypes. Do not force each card into a single archetype. Example:
- A card with "Destroy target creature with power 3 or greater" is strong removal. It's A-tier for the control-oriented BW guild AND B-tier for any RW midrange guild that wants removal. List it in both.
- A flashback instant/sorcery is archetype-defining in the flashback archetype but also generically playable in other colors.

### Cross-archetype bridge cards (CRITICAL — avoid over-firing)
Beware cards with "flashy" text that APPEAR archetype-specific but are actually just generically playable.

**Wrong approach**: Every creature that has a triggered ability → assign to every archetype.
**Right approach**: Ask "does this card's TEXT specifically interact with the archetype's mechanic loop?" Only if YES is it an archetype card; otherwise it's a generic include.

Examples of over-firing to avoid:
- A creature with a "when this enters" trigger is NOT automatically part of a graveyard archetype — the ETB trigger only matters if the archetype recurs it or gains life from the entry event.
- A creature with lifelink is NOT automatically part of every archetype — it's part of the lifegain archetype and any archetype that values life payments.
- An instant/sorcery that targets creatures IS archetype-relevant for any archetype that rewards casting creature-targeting spells; it is NOT archetype-relevant for a graveyard flashback archetype unless it has flashback.

### must_include candidates
Nominate cards as must_include_candidate_for an archetype when the card is so critical to the archetype's function or power level that any sealed build of that archetype should include it if available. These are your S-tier cards and the strongest A-tier cards.

Rules:
- If a card is must_include for an archetype, it should be at S or top-A tier for that archetype.
- A card can be must_include for multiple archetypes if it's genuinely that strong in each.
- Be conservative — it's better to miss a must_include than to nominate weak cards. The human reviewer will add missed candidates; false positives dilute the list.

### Structural build targets per archetype
For each archetype, estimate:
- `archetype_density`: fraction of the 22-23 non-land spells in a sealed deck that should be archetype-aligned cards. Range 0.30–0.75 typical.
- `removal_density`: expected removal slot count in a 22-23-spell sealed deck of this archetype. Hard removal (destroy/exile target creature/permanent) counts as 1.0 per card. Pseudo-removal (-X/-X effects, fight effects, freeze/tap-down, "can't attack or block") counts as 0.5 per card. Range 1–6 typical.
- `curve_target`: approximate distribution of non-land spells across CMC buckets 1, 2, 3, 4, 5+.

These are estimates, not guarantees. A lower-density archetype (e.g., a combo archetype that only needs 8-10 payoffs) has lower density but requires hitting those specific payoffs. An aggro archetype has high 2-3 density and lower 5+ density.

### JSON-only output
Return STRICT JSON with no prose before or after the JSON block. No markdown code fences, no explanatory text, no "Here is the output:" prefix. Start with `{` and end with `}`.

---

## WORKED EXAMPLE 1 — Witherbloom Lifegain (BG)

Below is the correct output for the Witherbloom Lifegain archetype. Study the format, the tier reasoning, and the cross-archetype handling before completing your assignment.

### Example archetype entry

```json
{
  "name": "Witherbloom Lifegain",
  "color_pair": "BG",
  "mechanic_summary": "The Infusion keyword (effects activate 'if you gained life this turn') is the archetype's engine. Pest tokens (1/1 tokens that gain you 1 life when they attack) provide reliable once-per-turn lifegain events to unlock Infusion. The plan: deploy Infusion payoffs early, then generate Pest tokens or use lifelink attackers to satisfy the lifegain check each turn. Infusion creatures that grow over time become the win condition.",
  "anchor_cards": [
    "Witherbloom, the Balancer",
    "Pestbrood Sloth",
    "Pest Mascot",
    "Burrog Banemaker"
  ],
  "expected_structural": {
    "archetype_density": 0.40,
    "removal_density": 2.0,
    "curve_target": {"1": 1, "2": 4, "3": 6, "4": 5, "5+": 5}
  },
  "confidence": "high"
}
```

### Example card assignments for Witherbloom Lifegain

```json
[
  {
    "name": "Witherbloom, the Balancer",
    "archetype_affinities": [
      {"archetype": "Witherbloom Lifegain", "tier": "S"}
    ],
    "is_must_include_candidate_for": ["Witherbloom Lifegain"],
    "notes": "6-mana dragon bomb; affinity for creatures reduces cost significantly in a creature-heavy BG deck. Flying + deathtouch is a near-unblockable threat. Gives all instants/sorceries affinity for creatures, making spells dramatically cheaper late."
  },
  {
    "name": "Pestbrood Sloth",
    "archetype_affinities": [
      {"archetype": "Witherbloom Lifegain", "tier": "A"}
    ],
    "is_must_include_candidate_for": ["Witherbloom Lifegain"],
    "notes": "Creates 2 Pest tokens on death. Each Pest gains you 1 life when it attacks, providing two future turns of Infusion activation. Reach is relevant. A-tier because the payoff is delayed (death trigger) but two future lifegain events is significant value."
  },
  {
    "name": "Pest Mascot",
    "archetype_affinities": [
      {"archetype": "Witherbloom Lifegain", "tier": "A"}
    ],
    "is_must_include_candidate_for": ["Witherbloom Lifegain"],
    "notes": "Grows permanently with each lifegain event. In a lifegain deck, this snowballs quickly. Trample lets it push through. The lifegain counter is not conditional on Infusion — it triggers on ANY lifegain, so it compounds with Pestbrood Sloth tokens and lifelink."
  },
  {
    "name": "Old-Growth Educator",
    "archetype_affinities": [
      {"archetype": "Witherbloom Lifegain", "tier": "A"}
    ],
    "is_must_include_candidate_for": [],
    "notes": "Infusion payoff that ETBs with +1/+1 counters if you gained life this turn. Vigilance and reach make it a strong defensive body. A-tier rather than S because the counter ETB requires prior lifegain; if you haven't gained life yet this turn when you cast it, you miss the bonus."
  },
  {
    "name": "Burrog Banemaker",
    "archetype_affinities": [
      {"archetype": "Witherbloom Lifegain", "tier": "B"}
    ],
    "is_must_include_candidate_for": [],
    "notes": "1-mana deathtouch creature with a pump ability. Good generic BG value — deathtouch is excellent in any midrange deck. Not archetype-specific (no lifegain, no Infusion, no Pest synergy) but strong enough to include in most BG builds."
  },
  {
    "name": "End of the Hunt",
    "archetype_affinities": [
      {"archetype": "Witherbloom Lifegain", "tier": "B"},
      {"archetype": "Silverquill Repartee", "tier": "B"}
    ],
    "is_must_include_candidate_for": [],
    "notes": "Sorcery that exiles the opponent's highest-CMC creature or planeswalker. Strong removal but a sorcery, so it doesn't trigger creature-targeting spell payoffs at instant speed. B-tier in multiple archetypes as solid generic removal. Not must_include anywhere — good but not archetype-defining."
  }
]
```

---

## WORKED EXAMPLE 2 — Lorehold Flashback (RW)

### Example archetype entry

```json
{
  "name": "Lorehold Flashback",
  "color_pair": "RW",
  "mechanic_summary": "The archetype runs instants and sorceries with Flashback (cast from graveyard, then exiled). Key payoffs trigger 'whenever one or more cards leave your graveyard' — primarily the archeologist creatures that grow whenever flashback spells are cast (each flashback exile is a graveyard-leaves event). The loop: fill graveyard with cheap flashback spells → archaeologist creatures trigger on each flashback cast → tokens/counters accumulate → close the game.",
  "anchor_cards": [
    "Lorehold, the Historian",
    "Owlin Historian",
    "Pigment Wrangler // Striking Palette",
    "Duel Tactics"
  ],
  "expected_structural": {
    "archetype_density": 0.50,
    "removal_density": 3.0,
    "curve_target": {"1": 2, "2": 5, "3": 6, "4": 4, "5+": 4}
  },
  "confidence": "high"
}
```

### Example card assignments for Lorehold Flashback

```json
[
  {
    "name": "Lorehold, the Historian",
    "archetype_affinities": [
      {"archetype": "Lorehold Flashback", "tier": "S"}
    ],
    "is_must_include_candidate_for": ["Lorehold Flashback"],
    "notes": "Dragon bomb that gives all instants/sorceries in hand miracle {2}. Flying + haste. Turns every spell in hand into a cheap topdeck win condition. Fundamentally changes the archetype's ceiling — even non-flashback spells become cantrip-cheap. S-tier bomb; must_include for any Lorehold Flashback build."
  },
  {
    "name": "Owlin Historian",
    "archetype_affinities": [
      {"archetype": "Lorehold Flashback", "tier": "A"},
      {"archetype": "Witherbloom Lifegain", "tier": "C"}
    ],
    "is_must_include_candidate_for": ["Lorehold Flashback"],
    "notes": "Flying creature that surveil-1 on ETB and gets +1/+1 whenever cards leave your graveyard. Core graveyard-leaves payoff. ETB surveil sets up the graveyard for flashback. The C-tier Witherbloom entry is a bridge note — surveil puts cards INTO the graveyard, not leave it; lifegain is not present. Low Witherbloom relevance."
  },
  {
    "name": "Duel Tactics",
    "archetype_affinities": [
      {"archetype": "Lorehold Flashback", "tier": "A"}
    ],
    "is_must_include_candidate_for": ["Lorehold Flashback"],
    "notes": "Sorcery: deal 1 to target creature, it can't block this turn. Flashback {1}{R}. Two-for-one graveyard-leaves trigger potential (cast from hand + cast from graveyard = 2 exile events). Cheap enough to cast twice in the same game. Removal + flashback fuel in one card."
  },
  {
    "name": "Stand Up for Yourself",
    "archetype_affinities": [
      {"archetype": "Lorehold Flashback", "tier": "B"},
      {"archetype": "Silverquill Repartee", "tier": "A"}
    ],
    "is_must_include_candidate_for": [],
    "notes": "Instant: destroy target creature with power 3 or greater. Strong removal for W. A-tier for any archetype that rewards casting creature-targeting spells (Repartee keyword payoffs); B-tier removal for Lorehold which wants flashback fuel more than one-shot removal. No flashback text = limited Lorehold synergy beyond removing a blocker."
  }
]
```

---

## YOUR ASSIGNMENT

You will now receive the full card data as a JSON object. Analyze every card and produce a complete profiler output in the schema shown above.

**Archetypes to identify:** Identify all 2-color guild archetypes in this set. Most sealed sets have 5-10 two-color archetypes. Look for keywords in the oracle text that appear on multiple cards and interact with each other — these are the archetype-defining mechanics.

**Card assignment coverage:** Every card in the input must appear at least once in `card_assignments` with at least one `archetype_affinities` entry (or an empty array if the card is truly colorless/off-archetype filler with no synergy). Do not skip cards.

**Bias warning:** You may have seen tier lists, limited guides, or decklists for this set in your training data. Do your best to reason from the card TEXT provided, not from recalled tier opinions. If you find yourself assigning a tier based on recalled popularity rather than card mechanics, flag it in `notes`. Flag any archetype you feel confident about vs. any where you're working from training data rather than card text.

**Output format:** Strict JSON only. Start with `{`, end with `}`. No preamble, no code fences, no explanation outside the JSON.

---

END OF PROMPT
