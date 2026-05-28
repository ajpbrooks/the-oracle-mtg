# The Oracle — Phase 10a v3 Corrective Cycle: Archetype-Build-Priority Constraint Review

**Date:** 2026-05-28 (later)
**Reviewer:** Grok
**Requester:** Anthony (project owner) + Claude (in-Cowork drafter / QA)
**Feedback style requested:** Direct, critical, realistic. Actively probe for logical holes, weak assumptions, and structural flaws. Cold hard truth over optimism. Supportive in tone, rigorous in analysis — surface problems clearly, not softly.

**Continuity note.** You confirmed the §3e color-pair removal-density priors earlier today. The SOS production profiler run executed against that table and **A7 failed at 2/6**. The diagnosis surfaced a framework gap not visible during the §3e consult: priors operate at the color-pair level, but removal density is also shaped by archetype game plan, which the current prompt does not reason about. This review request is a targeted ask on the proposed β corrective intervention — a new "archetype-build-priority constraint" layer that operates after color-prior-with-signals.

**One-shot constraint.** Per the parent brief, exactly one §4.4 prompt revision cycle is authorized after A7 FAIL. If v3 also fails A7, escalation routes to §3e re-derivation at archetype level (Phase 10a rescope, blocks §5). This review's stakes are sharp: getting v3 right materially affects whether Phase 10a closes on schedule.

---

## 1. What happened on the SOS run

A7 measured profiler `removal_density` against Anthony's actual deck `removal_eq` for 6 SOS anchor pools. ≥ 5/6 within 1.0 slot = PASS. Actual result:

| Pool | Archetype | Profiler RD | Actual RD | Deviation | Result |
|---|---|---|---|---|---|
| Pool_1 | BW Silverquill Repartee | 5.5 | 5.5 | 0.0 | PASS |
| Pool_2 | BW Silverquill Repartee | 5.5 | 3.0 | 2.5 | FAIL |
| Pool_3 | BG Witherbloom Infusion | 4.5 | 1.5 | 3.0 | FAIL |
| Pool_4 | RW Lorehold Flashback | 4.5 | 3.0 | 1.5 | FAIL |
| Pool_5 | UR Prismari Opus | 3.0 | 1.0 | 2.0 | FAIL |
| Pool_6 | RW Lorehold Flashback | 4.5 | 4.0 | 0.5 | PASS |

**Prismari delta from Phase 9.** Phase 9 unprimed = 2.0; this v2 run = 3.0. Worse, not better. The D10a-2 deviation flag fired correctly (profiler self-reported "observed 3.0 vs prior 1-2"), but the deviation existed because the profiler followed adjustment signal #3 (X-damage burn at R common — Unsubtle Mockery 4 damage, Heated Argument 6 damage) and shifted UR upward.

**BG behavior.** 4.5 output matched the §3e prior exactly. No deviation flag fired because there was no deviation to flag. The profiler correctly described Witherbloom Infusion's mechanics (lifegain triggers, Pest tokens, Infusion payoffs) but did not connect the archetype's game plan to removal density.

---

## 2. Diagnosis — two failure modes, same gap

The two failures (BG and UR) look opposite — one anchored exactly to the prior; the other moved away from the prior in the wrong direction. They are different surfaces of the same missing framework layer.

**The v2 prompt teaches the profiler to:**
1. Start from the §3e color-pair prior
2. Apply six color-text adjustment signals (mass removal at common, X-damage burn, compressed removal, etc.)
3. Emit a deviation flag if the result differs from the prior by > 1.0 slot

**The v2 prompt does NOT teach the profiler to:**
4. Consider whether the archetype's game plan crowds removal slots (mandatory payoffs/enablers consume the spell budget)
5. Apply an archetype-level constraint that can override color-text signals

**BG failure mode (under-adjustment).** No mechanism existed to pull BG down. Profiler matched the prior; no flag fired. The profiler had the knowledge (correctly described Witherbloom's mechanic) but no licensed mechanism to apply it to `removal_density`.

**UR failure mode (over-adjustment).** Mechanism existed to push UR up (signal #3: X-damage burn at R common). No counter-mechanism to suppress that push when the archetype is spell-velocity. Profiler followed the explicit signal; the soft caveat in the UR row ("hold the line at 1-2 unless the set breaks this pattern") was overridden by the concrete signal #3 instruction.

Both failures point to the same missing layer: an archetype-build-priority constraint that operates AFTER color-prior-with-signals and can override in both directions — pull down for crowded-out archetypes (BG fix), suppress upward signal-firing for spell-velocity archetypes (UR fix).

---

## 3. Proposed β corrective — archetype-build-priority constraint

A new prompt section inserted between the existing "Six adjustment signals" and the deviation-flag instruction. The section operationalizes the missing layer.

**Verbatim proposed prompt insertion:**

```
### Archetype build-priority constraint

After computing your color-prior-with-signals estimate, perform a final
check against the archetype's game plan. The color prior is an UPPER BOUND
on removal density, not a target. If the archetype's mandatory slots crowd
out the budget, scale down.

Step 1 — Identify the archetype type.

| Type | Game plan | Typical removal_density |
|---|---|---|
| Lifegain / synergy-payoff | Many payoffs trigger off a specific event (lifegain, +1/+1 counters, sacrifice). Mandatory payoffs + enablers consume most spell slots. | 1.0–2.5 regardless of color prior |
| Spell-velocity | Each spell cast is a payoff trigger (spells-matter, flashback-density, prowess). Removal counts toward spell count but excess removal crowds the value loop. | 1.5–3.0 — color prior is a ceiling, not a target. Do NOT shift upward on signal #3 (X-damage burn) when archetype is spell-velocity. |
| Aggro | Low-CMC creatures + reach. Removal supports clearing blockers but does not dominate the slot budget. | Color prior minus 1.0 typical |
| Control | Card advantage + finishers. Removal-heavy by design. | Color prior or higher |
| Midrange | Threats + answers in balance. | Match color prior |
| Combo | Combo pieces + tutors + protection. Removal incidental. | 1.0–2.0 regardless of color prior |

Step 2 — Apply the constraint.

Take the minimum of (color-prior-with-signals estimate, archetype-type ceiling).
Use the result as final removal_density.

Step 3 — Emit a build-priority flag if the constraint moved the estimate
by more than 1.0 slot. Format:
"Archetype [NAME]: color-prior estimate [X], archetype type [TYPE],
build-priority ceiling [Y] → final removal_density [Z]"

Worked examples (SOS):

- BG Witherbloom Infusion: color-prior-with-signals → 4.5; archetype type
  → Lifegain/synergy-payoff (ceiling 1.0-2.5); final → 2.0 with
  build-priority flag.

- UR Prismari Opus: color-prior-with-signals → 3.0 (signal #3 burn upshift);
  archetype type → Spell-velocity (ceiling 1.5-3.0, do NOT shift upward on
  signal #3); final → 1.5 with build-priority flag noting signal #3
  suppression.
```

This is the entire new content the v3 prompt would add. The existing §3e color-pair prior table, adjustment signals 1-6, and D10a-2 deviation flag instruction remain as-is.

---

## 4. Critical questions for Grok

### 4.1 Is the 6-category archetype-type taxonomy right?

Specifically:
- Are 6 the right number? Should "Tempo-aggro" be split from "Aggro"? Should "Synergy-payoff" be split from "Lifegain" (e.g., +1/+1 counter synergies behave differently from lifegain)?
- Are any categories redundant? "Midrange" matching color prior — does that category add anything, or is it just "no constraint applies"?
- Is there a category I'm missing entirely? Tribal? Reanimator? Storm-style?

### 4.2 Are the per-type removal-density ceilings defensible?

For each category, is the claimed ceiling range supported by your knowledge of historical sealed formats?

- Lifegain / synergy-payoff: 1.0-2.5 — is this right for sealed format, or do lifegain decks actually run 2-3 to clear blockers for the synergy plan?
- Spell-velocity: 1.5-3.0 — does "spell-velocity" actually cap removal density, or do spell-velocity decks run more removal because every removal spell is also a payoff trigger?
- Aggro: color-prior-minus-1.0 — does aggro really run less removal than the color pie supports, or does it run the color baseline?
- Control: color prior or higher — is "color prior" the right anchor for control, or should control's ceiling be set higher independent of color?
- Midrange: match color prior — too generic to add value?
- Combo: 1.0-2.0 — does this match the actual sealed combo experience (combos in sealed are rare; the category may be vestigial)?

### 4.3 Is `min(color-prior-with-signals, archetype-type-ceiling)` the right composition operator?

The proposal takes a hard minimum. Alternatives:
- **Multiplier.** archetype_type provides a 0.0-1.5 multiplier on color-prior-with-signals.
- **Weighted average.** final = α × color_prior + (1-α) × archetype_ceiling for some α.
- **Conditional.** Use archetype_ceiling only when it's lower than color_prior; otherwise use color_prior.

Is the hard minimum right, or does one of these alternatives better capture how removal density actually behaves?

### 4.4 Is the asymmetry (constraint only pulls down) a problem?

In some sealed sets, a control archetype in low-removal colors (e.g., UG control if it existed) might want MORE removal than the color prior provides, because the control game plan demands it. The proposed constraint can't pull up. Is this a real issue in actual sealed formats, or is "pull down only" sufficient because color availability is the more common bottleneck?

### 4.5 Are BG Witherbloom and UR Prismari typed correctly?

- BG Witherbloom Infusion → "Lifegain / synergy-payoff." Correct?
- UR Prismari Opus → "Spell-velocity." Correct?
- The mechanic descriptions are: Witherbloom = "Infusion (effects activate if you gained life this turn) + Pest tokens"; Prismari = "spells-matter triggers, looting, double-spell turns."

If these are mis-typed, the v3 corrective fails on the very pools it's designed to fix.

### 4.6 Is the "signal #3 suppression for spell-velocity" a hack?

The proposal has a specific carve-out: when the archetype is spell-velocity, do NOT shift upward on signal #3 (X-damage burn at R common) even though signal #3 normally would. This handles UR Prismari but creates an asymmetric interaction between adjustment signals and archetype-type constraint.

Is there a cleaner way to express this? Options:
- Make all six adjustment signals subordinate to the archetype-type constraint (more invasive restructure)
- Add a generic "if archetype-type constraint pulls down, suppress the adjustment signals that pushed up" meta-rule (less specific)
- Accept the hack as a known patch (current proposal)

Which is most honest for the corrective cycle?

### 4.7 Biggest blind spot

What's the largest hidden risk in this proposal? The §3e consult identified the recursion+bounce coincidence flag as something Cowork had missed. The pattern suggests there's probably a blind spot here too. Be aggressive about probing for it.

Candidates worth considering (not necessarily right):
- **Archetype-type classification reliability.** The proposal makes archetype-type classification a load-bearing prompt step. The profiler must correctly classify each archetype into one of the 6 types before applying the ceiling. For SOS we know BG=Lifegain and UR=Spell-velocity, but on a future non-SOS set, mis-classification (e.g., calling a tempo-aggro deck "Spell-velocity" or calling a midrange deck "Control") propagates the wrong ceiling into removal_density. Is there guardrail language we should add to the prompt to make classification more robust — e.g., specific oracle-text patterns that anchor each type?
- Multi-archetype overlap (a card that's a payoff for one archetype and removal for another).
- Sideboard implications (the constraint operates on maindeck slots only).
- Cross-pool variance (Pool_1 BW and Pool_2 BW are the same archetype but different actual removal counts — does the constraint say anything about this, or is this just the structural ceiling we already accept?).

---

## 5. What we're NOT asking

Not in scope:
- Re-validation of the §3e color-pair priors. Confirmed in prior consult; unchanged in v3.
- γ-scope re-derivation of §3e at the archetype level. Out of scope for the corrective cycle.
- The §4.4 prompt structure beyond this single insertion. v3 changes only this section.
- A1-A6 acceptance criteria revision. Unchanged.
- A7 threshold revision. The structural ceiling (5/6 max due to Pool_1/Pool_2 BW conflict) is acknowledged but not re-litigated.

In scope:
- Whether the 6 archetype types are the right partition.
- Whether the per-type ceilings are defensible.
- Whether `min(...)` is the right composition operator.
- Whether the asymmetry is a problem.
- Whether BG and UR are typed correctly.
- Whether the signal-#3 suppression is acceptable as a hack vs. needing cleaner expression.
- Anything missing — additional archetype types, additional risks, additional adjustment-signal interactions.

---

## 6. Process

When you respond:

- Anthony will read your response alongside Claude's draft.
- The three of us triangulate.
- Anthony's lived MTG sealed experience is the heaviest vote when AIs disagree.
- Output: refined v3 prompt insertion + a D10a-N decision-log entry capturing the Cowork → Grok → Code chain.

**Two response shapes are valid:**

- **Pushback.** You disagree with the taxonomy, ceilings, composition operator, or examples. Provide alternative + rationale anchored in mechanic-level archetype patterns. We refine v3 before commit.
- **Null signal.** You agree with the proposal substantially as-is. Explicitly say so — don't manufacture pushback to look rigorous. v3 commits as drafted.

**One process note specific to the stakes.** The corrective cycle is one-shot. If v3 fails A7 after this Grok-validated revision, the next step is escalation to §3e re-derivation at the archetype level — a Phase 10a rescope. So the cost of a wrong v3 is high, but the cost of analysis paralysis is also high (delays §5 calendar gate further). Aim for confident routing.

---

**End of review request.**
