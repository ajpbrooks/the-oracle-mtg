# Phase 10b-B Profiler Prompt — v4
#
# Status: FINAL (directional-priors reframe, 2026-06-11; classifier instrumentation, 2026-06-12).
#
# Changes in Phase 10c (D10c-1, D10c-2 — archetype-type classifier instrumentation;
# v4 stays the version, edited in place per the 10c brief §4):
# - archetype_type + type_confidence are now STRUCTURED, MANDATORY fields on every
#   archetype (schema required[] + validate.py fallback), not buried in build-priority
#   flag prose. Makes the classifier auditable 15/15 (was 2/15 — only ceiling-movement
#   archetypes left a trace).
# - Step 1 category labels aligned to the locked enum tokens (synergy-payoff,
#   spell-velocity, aggro, control, midrange, combo) + a new `novel` branch (W1): fits
#   none of the six anchors → archetype_type="novel", type_confidence="low", NO
#   type-ceiling applied, forced flag. (lifegain-synergy → synergy-payoff so the token
#   generalizes beyond lifegain.)
# - Type→ceiling table: added a `novel` row (no ceiling, color-prior as-is); row labels
#   tokenized.
# - New Trigger 7 (W2): forces a low_confidence_flag when archetype_type=="novel" OR
#   type_confidence=="low", DECOUPLED from ceiling-movement (Trigger 6 stays as the
#   separate ceiling-movement signal). Closes the WB Ninja Sneak silent high-confidence
#   path.
# - WORKED EXAMPLES 1-3 emit the two new fields (Witherbloom + Silverquill synergy-payoff,
#   Lorehold spell-velocity; all type_confidence high).
# - Change 2b (D10c-3, after the TMNT re-run): Step 1 gains a set-signature-mechanic
#   define-vs-ride disambiguation (mechanic DEFINES the plan → synergy-payoff; RIDES it as
#   combat-tempo → aggro; one of several value engines → midrange) with a TMNT worked
#   contrast (UB Disappear Value / WB Ninja Ambush / BG Disappear Midrange). Prompt-clarity
#   only — sharpens the 8/10 synergy-payoff<->midrange boundary; no coefficient/ceiling change.
#
# Changes from v3 (Phase 10b-B / D10a-11 — structural priors become DIRECTIONAL):
# - Structural priors (removal/curve/density) reframed from TARGETS the build must hit
#   to DIRECTIONAL ESTIMATES + a per-axis direction label. The numeric estimates remain
#   (still useful inputs), but the prose no longer treats them as a count the downstream
#   build is graded against. Rationale: a forced structural count drags in cards a strong
#   player correctly cuts; the build is gated by must_include + quality_sum, with five
#   universal extreme-flags as the only objective backstop.
# - New per-archetype `directional_priors` block: per flag axis, a `direction` label +
#   a `believed_extreme` boolean keyed to the five locked extreme-flags.
# - New "### Extreme-flag floors" section defines the five flags so `believed_extreme`
#   is precise: it is NOT a re-estimate of the numeric prior, it is "would a competent
#   build of THIS archetype trip THIS flag?" (almost always false).
# - WORKED EXAMPLES 1-3 updated to emit `directional_priors`.
# - Carried unchanged from v3 (still load-bearing): the 6-category archetype-type
#   taxonomy + per-type removal_density CEILING (min() composition) + build-priority
#   deviation flag. Archetype-specific extreme-FLOORS remain DEFERRED to the D-4
#   type-classifier mini-investigation; v4 ships only the UNIVERSAL extreme-flags.
#
# Changes v3 had made from Phase 9 prompt (phase_9_profiler_prompt.md):
# - Field name "colors" → "color_pair" in archetypes[] schema
# - Field "min_archetype_density" → "archetype_density" in expected_structural
# - Field "min_removal_count" → "removal_density" in expected_structural
#   (removal_density is a numeric slot count: hard removal = 1.0, pseudo = 0.5)
# - "YOUR ASSIGNMENT" section made set-agnostic (no SOS-specific archetype count)
# - Worked examples updated to use new field names
# - §4.3: Added "### Low-confidence flags" section with five trigger categories
# - §4.4: Added "### Removal-density priors per color pair" with §3e prior table,
#   six adjustment signals, and D10a-2 deviation-surfacing instruction
# - §4.4: Added WORKED EXAMPLE 3 (Silverquill cross-archetype bridge)
# - §4.4: Tightened JSON-only instruction (explicit parse-failure warning)
# - v3: Added "Archetype build-priority constraint" subsection after the
#   six adjustment signals. Introduces 6-category archetype-type taxonomy
#   with pattern-anchor classification, per-type removal_density ceilings,
#   min() composition operator with color-prior-with-signals, build-priority
#   deviation flag. Signal #3 (X-damage burn) explicit carve-out for
#   spell-velocity archetypes. Cowork-drafted, Grok-confirmed, Anthony-
#   approved 2026-05-28. See D10a-7 for the chain.
#
# The PROMPT TEXT section below is what run_profiler.py sends to the model.
# The runner appends the card data block after the prompt text.

## PROMPT TEXT (passed to model as user message)

---

You are an expert MTG sealed-format analyst. Your task is to profile a Magic: The Gathering set for a sealed-deck decision tool called The Oracle. You will receive Scryfall card data for the set and produce a structured JSON profile that identifies archetypes, tiers each card, and estimates structural build targets.

## Your task

Analyze the provided card data and produce a JSON output containing:

1. **Archetypes**: Identify the 2-color guild archetypes in this set. For each archetype, provide its color pair, a brief mechanic summary, anchor cards (the payoff cards that define it), estimated structural build targets (`expected_structural`), **directional structural priors** (`directional_priors` — see below), an **archetype-type classification** (`archetype_type` — exactly one of the seven enum tokens `synergy-payoff`, `spell-velocity`, `aggro`, `control`, `midrange`, `combo`, `novel`, using `novel` when no anchored type fits) and your **type confidence** (`type_confidence` — `high`/`medium`/`low`, distinct from the identification-confidence below), and a confidence level. `archetype_type` and `type_confidence` are **mandatory for every archetype** — see Step 1 of the build-priority constraint for how to assign them.

2. **Card assignments**: For every card in the input, assign archetype affinities using the S/A/B/C/noise tier system. A card can appear in multiple archetypes at different tiers (this is expected — many cards are generically playable or bridge archetypes).

3. **Low-confidence flags**: Populate `low_confidence_flags` per the trigger rules below. This list must be non-empty for any reasonable set profile.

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

### Structural build estimates per archetype (DIRECTIONAL — not targets)

**Read this framing first.** The structural numbers below are **directional estimates**, NOT targets a build is graded against. The downstream Oracle build is gated by `must_include` (the strong picks) and `quality_sum` (it must match-or-beat a strong player's deck quality); the structural priors only point the build in the right direction. Do **not** treat `removal_density`/`archetype_density`/`curve_target` as counts the build must hit — a forced count drags in cards a strong player correctly cuts. Estimate honestly; the build will lean toward your estimate, not snap to it.

For each archetype, emit `expected_structural` with:
- `archetype_density`: fraction of the 22-23 non-land spells in a sealed deck that should be archetype-aligned cards. Range 0.30–0.75 typical.
- `removal_density`: estimated removal slot count in a 22-23-spell sealed deck of this archetype. **Counting rules:** Hard removal (destroy/exile target creature/permanent) counts as 1.0 per card. Pseudo-removal (-X/-X effects, fight effects, freeze/tap-down, "can't attack or block") counts as 0.5 per card. Range 1–6 typical.
- `curve_target`: approximate distribution of non-land spells across CMC buckets 1, 2, 3, 4, 5+.

Start from the color-pair removal-density priors below and adjust based on observed card text. A lower-density archetype (e.g., a combo archetype that only needs 8-10 payoffs) has lower density but requires hitting those specific payoffs. An aggro archetype has high 2-3 density and lower 5+ density.

Also emit a `directional_priors` block — the **direction** each axis leans plus a `believed_extreme` flag per the floors below:

```json
"directional_priors": {
  "removal":   {"direction": "heavier|average|lighter", "believed_extreme": false},
  "curve":     {"direction": "low|balanced|top-heavy", "believed_extreme": false},
  "creatures": {"direction": "creature-heavy|balanced|spell-heavy", "believed_extreme": false}
}
```

- `removal.direction`: heavier/average/lighter than the color-pair prior for this archetype's game plan.
- `curve.direction`: where the archetype's mass sits — `low` (aggressive, 1-2 heavy), `balanced`, or `top-heavy` (ramp/control).
- `creatures.direction`: `creature-heavy` (most slots are bodies), `balanced`, or `spell-heavy` (spell-velocity/control that runs few creatures).

### Extreme-flag floors (what `believed_extreme` means)

These five universal flags are the build's only objective backstop. They fire **only** on a genuinely fragile build — set `believed_extreme: true` for an axis only if you believe a *competently-built* sealed deck of this archetype would trip the flag (this is rare — most archetypes are nowhere near these). They are NOT a re-estimate of the numeric prior; they are a yes/no "is this archetype pushed to a structural extreme?"

- **removal**: trips if a build's removal_eq `< 1.0` (essentially no interaction). Set `believed_extreme: true` only for an archetype whose game plan runs almost no removal/pseudo-removal at all.
- **curve** (any of three): trips if a build stacks `>= 11` cards on a single CMC bucket, OR leaves the entire 2–4 CMC band empty, OR spikes ~8–10 cards on one mid CMC with empty neighbors (smoothed adjacent-bucket ratio `> 10`). Set `believed_extreme: true` for an archetype that would force one of these (e.g., a hyper-aggressive shell with no choice but to flood a single CMC).
- **creatures**: trips if a build runs `< 10` creatures. Set `believed_extreme: true` for a spell-heavy archetype (combo/control/spell-velocity) that would realistically field fewer than 10 bodies.

NOTE: these are **universal** floors. Archetype-specific floors (e.g., a higher removal floor for control) are deferred to a later phase — do not apply them. When in doubt, `believed_extreme: false`.

### Removal-density priors per color pair

These are set-agnostic baseline priors for how many removal slots a 22-23-spell sealed deck of each color pair typically runs. Start from these priors and adjust based on what you observe in the Scryfall oracle text for this specific set.

**Baseline prior table:**

| Color pair | Typical slot range | Key rationale |
|---|---|---|
| WU | 3–4 | Tempo answers (bounce, counters) count toward the slot; adjust downward if set has recursion or indestructible at common (bounce/counters lose value) |
| WB | 5–6 | Densest W-paired archetype: B destroy + W exile are complementary; adjust down only if B common removal is heavily conditional |
| WR | 4–5 | R burn + W exile; adjust up if X-damage burn at R common, down if R caps at 2 damage |
| WG | 2–3 | Only W contributes true permanent removal; G fight effects count 0.5 each |
| UB | 5–6 | B destroy + counters + bounce; adjust down if format has recursion/indestructible commons that invalidate bounce |
| UR | 1–2 | **Lowest-density pair.** R burn is the only true removal; U adds neither permanent removal nor reliable tempo. Phase 9 Prismari error traced to over-estimating this pair — hold the line at 1–2 unless the specific set breaks this pattern. |
| UG | 1–2 | Both halves contribute only conditional or tempo answers; no permanent removal on either side |
| BR | 5–6+ | **Highest-density pair.** B destroy + R burn are complementary styles: B kills high-toughness; R kills indestructible-adjacent via lethal damage |
| BG | 4–5 | Approximately B's solo removal density; G fight effects count 0.5 each, G adds no permanent removal |
| RG | 2–3 | Approximately R's burn density; G adds no permanent removal beyond fight effects |

**Six adjustment signals (observable from oracle text — no training-data tier lists needed):**

1. **Unusual common removal slot.** A color carries removal outside its color-identity baseline (e.g., U with permanent removal at common, G with unconditional creature removal). Every prior involving that color shifts upward.
2. **Compressed common removal.** A color's removal is restricted to higher rarities or conditional ("destroy creature with power 2 or less"). Every prior involving that color shifts downward.
3. **X-damage burn at R common.** Shifts WR, UR, BR, RG upward — X-damage scales with mana and removes the toughness cap on burn.
4. **Mass removal at common.** A Pyroclasm-equivalent at common shifts every prior involving that color upward by ~0.5–1.0 slot.
5. **Pseudo-removal density.** -1/-1 counters, freeze/tap-down, "can't attack or block" enchantments, fight effects at common/uncommon density each count 0.5 per card when totaling expected `removal_density`. Do not double-count them as full removal.
6. **Tribal/conditional removal.** "Destroy target creature with [keyword]" only moves the prior if the format has enough matching creature types at common/uncommon. A single conditional card doesn't move the prior.

### Archetype build-priority constraint

After computing your color-prior-with-signals estimate, perform a final
check against the archetype's game plan. The color prior is an UPPER BOUND
on removal density, not a target. If the archetype's mandatory slots crowd
out the budget, scale down.

Step 1 — Identify the archetype type. Emit it as the structured field
`archetype_type` using the exact lowercase-hyphenated enum token shown in
bold for each category below, and emit `type_confidence` (high/medium/low) —
your confidence in the TYPE assignment, distinct from the archetype
identification `confidence`. Both fields are MANDATORY for every archetype.

Use these observable patterns as anchors when deciding archetype type
(do not treat them as exhaustive):

- **`synergy-payoff`** (a build-around payoff engine that wants its slots for
  enablers/payoffs over removal; lifegain is the SOS instance): language like
  "if you gained life this turn", "Pest", "whenever you gain life",
  Infusion-style payoffs, or heavy +1/+1 counter synergy triggers.
- **`spell-velocity`**: "whenever you cast", "spells-matter", "flashback",
  looting tied to spell count, or "draw a card" triggers that fire on
  casting spells.
- **`aggro`**: low-CMC aggressive creatures, haste, reach, or pressure-focused
  language with few card-advantage or payoff engines.
- **`control`**: heavy card draw, sweepers, counterspells, or finishers that
  suggest a long game plan.
- **`midrange`**: balanced mix of threats and answers with no dominant
  velocity, lifegain, or combo signals.
- **`combo`**: tutors ("search your library"), protection, or specific
  piece-assembly language.

If multiple patterns appear, choose the dominant game plan signaled by the
highest-density language.

**Set-signature-mechanic disambiguation (define-vs-ride).** A set-signature
mechanic (e.g. TMNT's Sneak / Disappear) appears across archetypes of
different types — do not sweep the whole cluster into one type. Classify by
whether the mechanic **defines** the game plan or merely **rides** it:

- Dedicated **value engine** built ON the mechanic (repeated ETB re-triggers,
  token / Disappear / blink payoff loops as the win condition) →
  **`synergy-payoff`**.
- Pure **combat-tempo** deck using the mechanic for evasion/value incidentally
  (e.g. a Ninja tribal aggro deck) → **`aggro`**.
- A **value-grind** deck where the mechanic is one of several engines, not the
  dedicated core (lifegain / Food / removal alongside) → **`midrange`**.

Worked contrast (TMNT): UB Disappear Value (Krang & Shredder token-and-free-
spell engine) **defines** → `synergy-payoff`; WB Ninja Ambush (Ninja combat
tempo) **rides** → `aggro`; BG Disappear Midrange (Food/lifegain value grind)
→ `midrange`.

- **`novel`** (none-of-the-anchors branch): if the archetype's dominant game
  plan fits none of the six anchored types above — or fits only weakly /
  ambiguously — set `archetype_type: "novel"` and `type_confidence: "low"`.
  Do NOT force-fit a novel archetype into the nearest anchor: a brand-new set
  is expected to contain novel types by construction. (If you DO recognize an
  anchor but only ambiguously, emit that best-guess token at
  `type_confidence: "low"` rather than `novel` — Trigger 7 below forces a flag
  either way.)

| Type | Typical removal_density |
|---|---|
| `synergy-payoff` | 1.0–2.5 regardless of color prior |
| `spell-velocity` | 1.5–3.0 — color prior is a ceiling, not a target. Do NOT shift upward on signal #3 (X-damage burn) when archetype is spell-velocity. |
| `aggro` | Color prior minus 1.0 typical |
| `control` | Color prior or higher |
| `midrange` | Match color prior |
| `combo` | 1.0–2.0 regardless of color prior |
| `novel` | **No type-ceiling applied** — use the color-prior-with-signals estimate as-is, and emit the forced novelty flag (Trigger 7). Do NOT silently cap or inflate. |

Step 2 — Apply the constraint.

Take the minimum of (color-prior-with-signals estimate, archetype-type
ceiling). Use the result as final removal_density.

Step 3 — Emit a build-priority flag if the constraint moved the estimate
by more than 1.0 slot. Format:
"Archetype [NAME]: color-prior estimate [X], archetype type [TYPE],
build-priority ceiling [Y] → final removal_density [Z]"

Worked examples (SOS):

- BG Witherbloom Infusion: color-prior-with-signals → 4.5; archetype type
  → `synergy-payoff` (ceiling 1.0-2.5); final → 2.0 with
  build-priority flag.

- UR Prismari Opus: color-prior-with-signals → 3.0 (signal #3 burn upshift);
  archetype type → `spell-velocity` (ceiling 1.5-3.0, do NOT shift upward on
  signal #3); final → 1.5 with build-priority flag noting signal #3
  suppression.

**Deviation instruction (D10a-2).** If your observed `removal_density` for a color pair differs from the baseline prior by more than 1.0 slot, emit a `low_confidence_flag` using this format:
> "Archetype [NAME]: observed removal_density [X] vs prior [Y] → [one-sentence reason for deviation]"

### Low-confidence flags

Populate `low_confidence_flags` with a string entry for each of the following seven triggers:

**Trigger 1 — Ambiguous tier assignment.** You assigned a tier but expressed explicit uncertainty in the card's `notes` field. Emit: `"Card [NAME] — [brief reason for uncertainty]"`

**Trigger 2 — Low structural prior confidence.** You self-assessed an archetype's `confidence` as `"low"`. Emit: `"Archetype [NAME] — [brief reason for low confidence]"`

**Trigger 3 — Non-obvious pseudo-removal.** You assigned a card as pseudo-removal (fight effects, -X/-X, tap-down, "can't attack or block") where the rationale is non-obvious for the color pair. Emit: `"Pseudo-removal: [NAME] in [archetype] — [specific effect and why it's pseudo-removal]"`

**Trigger 4 — Structural-prior deviation.** Your observed `removal_density` differs from the color-pair prior by more than 1.0 slot. Use the D10a-2 format above.

**Trigger 5 — High-tier multi-archetype bridge.** You assigned the same card at S-tier in one archetype and A-tier or better in a second archetype. These are the cases most likely to have over-fired. Emit: `"Cross-archetype S/A: [NAME] — [arch1] S, [arch2] A — [one-sentence justification for both]"`

**Trigger 6 — Archetype-build-priority adjustment.** Your archetype-type constraint pulled removal_density below the color-prior-with-signals estimate by more than 1.0 slot. Emit using the build-priority flag format from the constraint section.

**Trigger 7 — Archetype-type uncertainty (forced).** If `archetype_type == "novel"` OR `type_confidence == "low"`, emit a flag naming the archetype **independently of any ceiling-movement**: `"Archetype [NAME] — type classified as [TYPE] at [type_confidence] confidence; removal_density [Z] uses the color-prior with NO type-ceiling — verify archetype type and removal target by hand."` (If the type is a recognized anchor at low confidence and a type-ceiling *was* applied in Step 2, replace "uses the color-prior with NO type-ceiling" with "type-ceiling applied at low confidence".) This trigger fires independently of ceiling-movement — it is the safety net that Trigger 6 (which fires only when a ceiling actually moves the estimate) is not: a `novel` type that gets no ceiling still surfaces here. Keep Trigger 6 as a separate, secondary signal.

A set profile with zero `low_confidence_flags` is not credible for a 200+ card set. If a trigger category genuinely doesn't apply, include a single entry: `"No [category] flags for this set — [reason]"`.

### JSON-only output
Your response MUST start with `{` and end with `}`. Any character before `{` or after `}` will cause a parse failure and require a retry. Do not write `Here is the output:`, do not wrap in ```json ... ```, do not add explanatory text. Start immediately with `{`.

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
  "directional_priors": {
    "removal":   {"direction": "lighter", "believed_extreme": false},
    "curve":     {"direction": "balanced", "believed_extreme": false},
    "creatures": {"direction": "creature-heavy", "believed_extreme": false}
  },
  "confidence": "high",
  "archetype_type": "synergy-payoff",
  "type_confidence": "high"
}
```

`archetype_type` reasoning: **`synergy-payoff`** at **high** confidence — Infusion ("if you gained life this turn") + Pest lifegain triggers are a textbook build-around payoff engine that spends slots on enablers/payoffs rather than removal.

`directional_priors` reasoning: removal **lighter** — the BG color prior is ~4.5, but the Lifegain/synergy-payoff game plan needs its slots for Pest generators and Infusion payoffs, so it runs below the color prior (not removal-LESS, so `believed_extreme: false`). Curve **balanced**. Creatures **creature-heavy** — Pest tokens and Infusion bodies; nowhere near the `<10` floor.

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
  "directional_priors": {
    "removal":   {"direction": "lighter", "believed_extreme": false},
    "curve":     {"direction": "balanced", "believed_extreme": false},
    "creatures": {"direction": "balanced", "believed_extreme": false}
  },
  "confidence": "high",
  "archetype_type": "spell-velocity",
  "type_confidence": "high"
}
```

`archetype_type` reasoning: **`spell-velocity`** at **high** confidence — Flashback + "whenever one or more cards leave your graveyard" payoffs make this a spells-matter velocity engine; do NOT shift removal upward on signal #3 for this type.

`directional_priors` reasoning: removal **lighter** — WR color prior is ~4-5, but as a Spell-velocity archetype the build wants flashback fuel and graveyard-leaves payoffs over a high one-shot-removal count, so it sits a touch below the color prior. Curve **balanced**. Creatures **balanced** — runs the archaeologist payoff bodies plus spells; comfortably above the `<10` floor.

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

## WORKED EXAMPLE 3 — Silverquill Repartee (BW): Cross-Archetype Bridge

This example demonstrates the **over-firing pattern** to avoid when a set has a "cast spells that target creatures" archetype (like Silverquill Repartee).

**Silverquill Repartee's mechanic:** Repartee creatures gain bonuses "whenever you cast a spell that targets one or more creatures you control." The trigger fires on: instants/sorceries you cast that name target creatures you control (buffs, protection, cantrips with targeting). The trigger does NOT fire on: ETB triggered abilities, passive auras, tokens that enter, or opponent-targeting spells.

### Example archetype entry

```json
{
  "name": "Silverquill Repartee",
  "color_pair": "BW",
  "mechanic_summary": "Repartee creatures trigger 'whenever you cast a spell that targets one or more creatures you control' — growing via +1/+1 counters, gaining life, or generating tokens. The engine: a hand of creature-targeting instants (buffs, protection, combat tricks) deployed onto Repartee creatures to snowball them. Black contributes targeted removal (which also targets creatures — opponents' creatures count for triggering Repartee if your Repartee ability reads 'whenever you cast a spell that targets a creature' rather than 'a creature you control'). The archetype is resilient via counter-accumulation; it wins through combat rather than attrition.",
  "anchor_cards": [
    "Silverquill, the Rhetorician",
    "Debate Coach",
    "Words as Weapons"
  ],
  "expected_structural": {
    "archetype_density": 0.55,
    "removal_density": 3.5,
    "curve_target": {"1": 3, "2": 6, "3": 5, "4": 4, "5+": 3}
  },
  "directional_priors": {
    "removal":   {"direction": "lighter", "believed_extreme": false},
    "curve":     {"direction": "low", "believed_extreme": false},
    "creatures": {"direction": "creature-heavy", "believed_extreme": false}
  },
  "confidence": "high",
  "archetype_type": "synergy-payoff",
  "type_confidence": "high"
}
```

`archetype_type` reasoning: **`synergy-payoff`** at **high** confidence — Repartee creatures grow "whenever you cast a spell that targets one or more creatures you control"; the deck spends slots on creature-targeting tricks that double as payoff fuel, the defining synergy-payoff shape (lifegain is not required for the token).

`directional_priors` reasoning: removal **lighter** — WB color prior is ~5-6, but Repartee spends slots on creature-targeting tricks (which double as Repartee fuel) rather than maxing pure removal, so it lands below the color prior. Curve **low** — the 1-2 band is the heaviest (3 + 6), an aggressive snowball curve. Creatures **creature-heavy** — Repartee bodies are the win condition; far from the `<10` floor.

### Example card assignments — RIGHT and WRONG

**RIGHT — Censure fuels Repartee (instant that targets a creature):**
```json
{
  "name": "Censure",
  "archetype_affinities": [
    {"archetype": "Silverquill Repartee", "tier": "A"},
    {"archetype": "Lorehold Flashback", "tier": "C"}
  ],
  "is_must_include_candidate_for": [],
  "notes": "Instant: tap target creature; it doesn't untap next turn. This CASTS A SPELL TARGETING A CREATURE — direct Repartee fuel. Also generic tempo. C-tier Lorehold bridge: it targets a creature (not a spell that leaves the graveyard) and has no flashback; low Lorehold relevance beyond generic removal."
}
```

**WRONG — do NOT auto-assign Inkform Architect to Silverquill because of its ETB:**
```json
{
  "name": "Inkform Architect",
  "archetype_affinities": [
    {"archetype": "Silverquill Repartee", "tier": "B"}
  ],
  "is_must_include_candidate_for": [],
  "notes": "2W 2/3 creature: 'When Inkform Architect enters the battlefield, create a 1/1 white Spirit token.' B-tier in Silverquill as a solid curve filler with an ETB that generates a body. IMPORTANT: the ETB trigger is NOT a spell targeting a creature — it fires automatically on entering and does not trigger Repartee. Do not assign this A-tier or higher claiming the ETB fuels Repartee."
}
```

**The distinction:** Casting `Censure` (an instant that names a target creature) fires Repartee because you are CASTING A SPELL that TARGETS A CREATURE. `Inkform Architect`'s ETB trigger fires separately from the casting and does not target a creature — it does not fire Repartee. Always check: does the card's oracle text contain "target creature" as part of the spell's resolution, not just as part of a triggered ability that fires after it enters?

---

## YOUR ASSIGNMENT

You will now receive the full card data as a JSON object. Analyze every card and produce a complete profiler output in the schema shown above.

**Archetypes to identify:** Identify all 2-color guild archetypes in this set. Most sealed sets have 5-10 two-color archetypes. Look for keywords in the oracle text that appear on multiple cards and interact with each other — these are the archetype-defining mechanics.

**Card assignment coverage:** Every card in the input must appear at least once in `card_assignments` with at least one `archetype_affinities` entry (or an empty array if the card is truly colorless/off-archetype filler with no synergy). Do not skip cards.

**Removal-density discipline:** Before finalizing each archetype's `removal_density`, compare your estimate to the color-pair prior table above. If your estimate differs by more than 1.0 slot, emit a `low_confidence_flag` (Trigger 4, D10a-2 format) and double-check your card-by-card count.

**Bias warning:** You may have seen tier lists, limited guides, or decklists for this set in your training data. Do your best to reason from the card TEXT provided, not from recalled tier opinions. If you find yourself assigning a tier based on recalled popularity rather than card mechanics, flag it in `notes`. Flag any archetype you feel confident about vs. any where you're working from training data rather than card text.

**Output format:** Your response MUST start with `{` and end with `}`. Any character before `{` — including "Here is", triple-backtick fences, or whitespace — will cause a parse failure and require a retry. Start immediately with `{`.

---

END OF PROMPT
