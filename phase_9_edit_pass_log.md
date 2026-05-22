# Phase 9 — Edit-Pass Log (Anthony)

**Purpose:** Record wall-clock timing and qualitative notes for each model's edit pass (§3e).

Anthony: fill in one block per model after completing the edit pass on that model's profiler output.

---

## Edit-pass targets (from brief §3e)

| Time | Verdict |
|---|---|
| < 30 min | Grok's claim validated; build Phase 10 with confidence |
| 30 min – 2 hr | Build Phase 10 but expect heavier edit-pass discipline |
| 2 hr – 8 hr | Marginal; iterate on prompt before committing |
| > 8 hr | Profiler approach insufficient; pivot to Approach E |

**Hard stop rule:** If any single model's pass exceeds 2 hours, STOP and document the blocker below. Don't burn more time.

---

## claude-sonnet-4-6

**Output file:** `phase_9_profiler_outputs/claude_sonnet_4_6_sos_<timestamp>.json`
**Edit start time:** 10:15
**Edit end time:** 10:35
**Wall-clock duration:** :20

### Archetype fixes needed
_(list each archetype and what needed correction)_

- [Y] Archetype identification correct? Y/N — if N: ___
- [Y] Color pairs correct? Y/N — if N: ___
- [Y] Mechanic summaries accurate? Y/N — notes: ___

### Card tier fixes
_(note specific cards that were mis-tiered and the direction of error)_

Egregious errors (S↔C, S↔noise):
- _(card name)_: profiler said ___, correct is ___, archetype ___

Minor errors (adjacent tiers, S↔A or B↔C):
- _(card name)_: profiler said ___, correct is ___

### must_include candidate accuracy
_(compare profiler's candidates against must_include_confirmations_2026-05-15.json)_

False negatives (Anthony's must_include, profiler missed):
- _(card name)_ in archetype ___

False positives (profiler proposed, not actually must_include):
- _(card name)_ in archetype ___

### Structural prior accuracy
_(compare profiler's density/removal/curve estimates against stage3_anchor_pools.json values)_

| Archetype | Profiler density | Actual density | Profiler removal | Actual removal |
|---|---|---|---|---|
| Silverquill Repartee | | | | |
| Prismari Opus | | | | |
| Witherbloom Lifegain | | | | |
| Lorehold Flashback | | | | |
| Quandrix Increment | | | | |

### Qualitative notes
_(overall impression, training-data bias signals, anything surprising)_
There are a few items in the low_confidence_flags section that I can speak to. 
{
        "item": "Prepared mechanic mana cost",
        "type": "mechanic",
        "reason": "Uncertain whether casting prepared copies requires paying the spell's mana cost or is free. Analysis assumes free based on card design (Seething Song providing RRRRR only makes sense if free). This significantly affects power levels of all prepared creatures."
      }, --The prepared mechanic does required paying the spells mana cost. Essentially the creature card is played, and once on the board, the prepared mechanic allows for the additional spell to be played for it's mana cost. When the spell is played, the creature is no longer "prepared", but there are supplementary mechanics or qualifying events that can "re-prepare" a creature and allow for the additional spell to be played again.
      {
        "item": "Spiritcall Enthusiast + Informed Inkwright combo",
        "type": "card_interaction",
        "reason": "If prepared copies are free, these two cards create an infinite loop: Scrollboost targets creature → Repartee creates Inkling → token entering re-prepares Enthusiast → cast Scrollboost again → repeat. Creates infinite tokens and infinite +2/+2. Flagged for rules verification."
      }, --Parepared not free
      {
        "item": "Paradigm cards (Decorum Dissertation, Germination Practicum, Improvisation Capstone, Restoration Seminar)",
        "type": "mechanic",
        "reason": "Paradigm power depends heavily on game length. First cast is expensive; free copies each subsequent turn are game-winning. Uncertain how often sealed games go long enough. Tier assignments assume moderate game length."
      }, --Sealed games tend to last longer than Standard. I would say on a scale of fast/moderate/slow, sealed are mostly moderate/slow.
      {
        "item": "Converge cards in 2-color",
        "type": "mechanic",
        "reason": "Converge cards are rated assuming max 2 colors of mana. Treasure tokens from Goblin Glasswright, Seize the Spoils, Sanar could add a third color, improving converge. Current tiers may underrate converge in builds with Treasure access."
      }, --Correct, there are several ways to "cheat" mana colors without drawing the additional colors through lands.
      {
        "item": "Culling Ritual",
        "type": "card",
        "reason": "Destroys all MV 2 or less, including your own Pest tokens and small creatures. High variance — devastating vs wide opponent boards but potentially self-destructive. Tier may be too high or too low depending on typical board states."
      }, --Correct, this is highly board state dependent.
      {
        "item": "Scathing Shadelock // Venomous Words in BW",
        "type": "card",
        "reason": "Auto-prepared every turn with a creature-targeting spell is extremely strong for Repartee, but 5 mana for a 4/6 without evasion is a real cost. Rated A but could be S if Repartee density is high."
      }, --Agreed, this card becomes more or less valuable depedning on the other cards/archetypes in the deck.
      {
        "item": "Exhibition Tidecaller",
        "type": "card",
        "reason": "Opus mill is a unique axis. Mill 10 at Opus 5+ could be a viable alternate win condition in very long games, but 0/2 body and mill-only output makes it very risky. Rated C but could be higher in specific builds."
      } -- Agreed, if there was a 'mill your opponent' win condition supported with other cards in the set, it would make this stronger. I actaully think that this card is more valuable as a self-mill engine for decks that need it.



---

## claude-opus-4-6

**Output file:** `phase_9_profiler_outputs/claude_opus_4_6_sos_<timestamp>.json`
**Edit start time:** _(fill in)_
**Edit end time:** _(fill in)_
**Wall-clock duration:** _(fill in)_

### Archetype fixes needed
- [ ] Archetype identification correct? Y/N — if N: ___
- [ ] Color pairs correct? Y/N — if N: ___
- [ ] Mechanic summaries accurate? Y/N — notes: ___

### Card tier fixes

Egregious errors (S↔C, S↔noise):
- _(card name)_: profiler said ___, correct is ___, archetype ___

Minor errors (adjacent tiers, S↔A or B↔C):
- _(card name)_: profiler said ___, correct is ___

### must_include candidate accuracy

False negatives (Anthony's must_include, profiler missed):
- _(card name)_ in archetype ___

False positives (profiler proposed, not actually must_include):
- _(card name)_ in archetype ___

### Structural prior accuracy

| Archetype | Profiler density | Actual density | Profiler removal | Actual removal |
|---|---|---|---|---|
| Silverquill Repartee | | | | |
| Prismari Opus | | | | |
| Witherbloom Lifegain | | | | |
| Lorehold Flashback | | | | |
| Quandrix Increment | | | | |

### Qualitative notes

---

## Grok

**Output file:** `phase_9_profiler_outputs/grok_sos_<timestamp>.json`
**Edit start time:** _(fill in)_
**Edit end time:** _(fill in)_
**Wall-clock duration:** _(fill in)_

### Archetype fixes needed
- [ ] Archetype identification correct? Y/N — if N: ___
- [ ] Color pairs correct? Y/N — if N: ___
- [ ] Mechanic summaries accurate? Y/N — notes: ___

### Card tier fixes

Egregious errors (S↔C, S↔noise):
- _(card name)_: profiler said ___, correct is ___, archetype ___

Minor errors (adjacent tiers, S↔A or B↔C):
- _(card name)_: profiler said ___, correct is ___

### must_include candidate accuracy

False negatives (Anthony's must_include, profiler missed):
- _(card name)_ in archetype ___

False positives (profiler proposed, not actually must_include):
- _(card name)_ in archetype ___

### Structural prior accuracy

| Archetype | Profiler density | Actual density | Profiler removal | Actual removal |
|---|---|---|---|---|
| Silverquill Repartee | | | | |
| Prismari Opus | | | | |
| Witherbloom Lifegain | | | | |
| Lorehold Flashback | | | | |
| Quandrix Increment | | | | |

### Qualitative notes

---

## Cross-model summary (fill in after all passes complete)

| Model | Duration | Archetypes | Tier accuracy (estimate) | must_include recall | Structural priors | Training-data bias? |
|---|---|---|---|---|---|---|
| claude-sonnet-4-6 | | /5 | | | | |
| claude-opus-4-6 | | /5 | | | | |
| Grok | | /5 | | | | |
