# Phase 10a — v3 Corrective Brief: Archetype-Build-Priority Constraint

**Type:** Cowork → Code handoff for the one-shot §4.4 corrective revision cycle authorized by D10a-3 (fail-routing) after A7 FAIL (D10a-6).
**Drafted:** 2026-05-28 (Cowork Session, post-Grok consult + Anthony decisions).
**Purpose.** Give Code the final v3 prompt insertion text + decision-log entries to file + validator-gate expectations so the v3 corrective commit is unambiguous.
**Disposition.** Transitional artifact. Once v3 lands in `profiler/prompts/profiler_prompt_v3.md` and the post-v3 A7 re-run is evaluated, this file can be archived or deleted. The canonical artifacts are the v3 prompt file and the D10a-7 decision-log entry.

---

## §1 State at handoff

**Chain leading to v3:**
1. SOS profiler run (D10a-6) failed A7 at 2/6. BG anchored exactly to color prior (under-adjustment); UR over-fired on signal #3 (over-adjustment). Both manifest the same gap: no archetype-build-priority layer in the v2 prompt.
2. Cowork reviewed v2 prompt structure, confirmed framework gap, routed to β (prompt restructuring with archetype-type taxonomy + min() composition operator).
3. Grok consulted (`phase_10a_v3_corrective_grok_review_request_2026-05-28.md`). Outcome: mild-to-strong signal — taxonomy, ceilings, composition operator, asymmetry, BG/UR typing, and signal-#3 suppression all confirmed defensible. One substantive refinement: add pattern-anchor language per type to mitigate classification-reliability risk on future non-SOS sets.
4. Anthony banked three decisions on 2026-05-28:
   - Q1: Include pattern-anchor guardrails in v3 (full 6-type version).
   - Q2: Treat post-v3 SOS re-run as A7 evaluation (no new acceptance criterion needed; A7 already defined this methodology).
   - Q3: Archetype-type should influence other structural outputs (curve first, archetype density second) in future minor revisions — out of scope for v3, filed as Phase 11 candidate (see §5 below).

**Master state.** Awaiting commit of this brief + the Grok review request file. Worktree `phase-10a-profiler-production` at `ee561e6` (SOS profiler run + D10a-6).

---

## §2 Final v3 prompt insertion text — copy verbatim into profiler_prompt_v3.md

Code creates `profiler/prompts/profiler_prompt_v3.md` as a copy of `profiler_prompt_v2.md` with the following insertion. Insertion point: **after the "Six adjustment signals" subsection and before the "Deviation instruction (D10a-2)" paragraph** in the "Removal-density priors per color pair" section.

### Verbatim insertion

```
### Archetype build-priority constraint

After computing your color-prior-with-signals estimate, perform a final
check against the archetype's game plan. The color prior is an UPPER BOUND
on removal density, not a target. If the archetype's mandatory slots crowd
out the budget, scale down.

Step 1 — Identify the archetype type.

Use these observable patterns as anchors when deciding archetype type
(do not treat them as exhaustive):

- **Lifegain / synergy-payoff**: language like "if you gained life this
  turn", "Pest", "whenever you gain life", Infusion-style payoffs, or
  heavy +1/+1 counter synergy triggers.
- **Spell-velocity**: "whenever you cast", "spells-matter", "flashback",
  looting tied to spell count, or "draw a card" triggers that fire on
  casting spells.
- **Aggro**: low-CMC aggressive creatures, haste, reach, or pressure-focused
  language with few card-advantage or payoff engines.
- **Control**: heavy card draw, sweepers, counterspells, or finishers that
  suggest a long game plan.
- **Midrange**: balanced mix of threats and answers with no dominant
  velocity, lifegain, or combo signals.
- **Combo**: tutors ("search your library"), protection, or specific
  piece-assembly language.

If multiple patterns appear, choose the dominant game plan signaled by the
highest-density language.

| Type | Typical removal_density |
|---|---|
| Lifegain / synergy-payoff | 1.0–2.5 regardless of color prior |
| Spell-velocity | 1.5–3.0 — color prior is a ceiling, not a target. Do NOT shift upward on signal #3 (X-damage burn) when archetype is spell-velocity. |
| Aggro | Color prior minus 1.0 typical |
| Control | Color prior or higher |
| Midrange | Match color prior |
| Combo | 1.0–2.0 regardless of color prior |

Step 2 — Apply the constraint.

Take the minimum of (color-prior-with-signals estimate, archetype-type
ceiling). Use the result as final removal_density.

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

### Everything else in the prompt stays unchanged

The §3e color-pair prior table, the six adjustment signals (1-6), the D10a-2 deviation instruction, the low_confidence_flags trigger list (§4.3), the three worked examples (Witherbloom Lifegain / Lorehold Flashback / Silverquill Repartee), and the assignment instructions all remain as in v2.

**Header update at top of v3 file.** Add this entry to the changelog block:

```
# - v3: Added "Archetype build-priority constraint" subsection after the
#   six adjustment signals. Introduces 6-category archetype-type taxonomy
#   with pattern-anchor classification, per-type removal_density ceilings,
#   min() composition operator with color-prior-with-signals, build-priority
#   deviation flag. Signal #3 (X-damage burn) explicit carve-out for
#   spell-velocity archetypes. Cowork-drafted, Grok-confirmed, Anthony-
#   approved 2026-05-28. See D10a-7 for the chain.
```

---

## §3 New low_confidence_flags trigger category

The build-priority flag is a sixth trigger category that didn't exist in v2's §4.3 list (which had five). Update the prompt's "Low-confidence flags" section to add:

> **Trigger 6 — Archetype-build-priority adjustment.** Your archetype-type constraint pulled removal_density below the color-prior-with-signals estimate by more than 1.0 slot. Emit using the build-priority flag format from the constraint section.

Update the "five triggers" reference text to "six triggers" wherever it appears.

---

## §4 D10a-7 decision-log entry to file in `phase_10a_decisions.md`

When v3 commits to the worktree, file the following entry. Sequence number assigned at file-time.

### D10a-7 — §4.4 v3 corrective: archetype-build-priority constraint

**Date:** 2026-05-28
**Authority:** Anthony, 2026-05-28.
**Source:** D10a-6 A7 FAIL + framework-gap diagnosis; `phase_10a_v3_corrective_grok_review_request_2026-05-28.md`; Grok response 2026-05-28; Anthony Q1/Q2/Q3 decisions 2026-05-28; `phase_10a_v3_corrective_brief.md`.

**Decision:** Add an "Archetype build-priority constraint" subsection to `profiler_prompt_v3.md` between the six adjustment signals and the D10a-2 deviation instruction. The subsection introduces a 6-category archetype-type taxonomy (Lifegain/synergy-payoff, Spell-velocity, Aggro, Control, Midrange, Combo) with pattern-anchor classification language per type, per-type removal_density ceilings, and a `min(color-prior-with-signals, archetype-type-ceiling)` composition operator. A new build-priority deviation flag (trigger #6 in the §4.3 list) fires when the constraint pulls the estimate down by more than 1.0 slot.

**Known carve-out (documented).** Signal #3 (X-damage burn at R common) is explicitly suppressed for spell-velocity archetypes (UR Prismari being the SOS case). This is a targeted hack rather than a generalized framework rule. Future work may revisit this with a meta-rule subordinating all adjustment signals to the archetype-type constraint; for the one-shot corrective cycle, the explicit carve-out is the right scope.

**Known limitation (documented).** Archetype-type ceilings (1.0-2.5 for Lifegain, 1.5-3.0 for Spell-velocity, etc.) are uncalibrated heuristics anchored in general MTG sealed format intuition. Grok confirmed they are defensible at the mechanic level but not empirically derived. Phase 11 / future-set onboarding can refine these from observed data.

**Known limitation (documented).** Archetype-type classification is itself a load-bearing prompt step. Pattern-anchor language per type (Lifegain, Spell-velocity, Aggro, Control, Midrange, Combo) mitigates mis-classification risk for non-SOS sets but does not eliminate it. The §5 acceptance test on a non-SOS set is the real generalization check.

**Chain captured:**
- 2026-05-28 (Cowork): A7 FAIL diagnosis, framework-gap identified, β corrective routing proposed.
- 2026-05-28 (Grok): consult confirmed taxonomy + ceilings + composition operator + BG/UR typing + signal-#3 carve-out; added pattern-anchor language.
- 2026-05-28 (Anthony): Q1/Q2/Q3 banked — guardrails included, A7 re-run = exit gate, Phase 11 curve expansion candidate.
- 2026-05-28 (Code): v3 commits with full pattern-anchor table, ready for SOS re-run.

---

## §5 Phase 11 candidate — archetype-type as multi-output structural signal

Anthony's Q3 response surfaces a substantive forward-looking design direction. Capture as Phase 11 (or future-set onboarding) candidate for the project's outstanding-work backlog.

**Headline.** Once archetype-type is a first-class concept in the profiler (via v3), it can usefully influence other structural outputs beyond removal_density. Sequencing:

1. **v3 (now):** Scope strictly to removal_density. Do not expand.
2. **Next minor iteration (post-§5 or Phase 10b):** Add curve_target shape as the second constrained output. Different archetype types have consistent curve-pressure profiles (Aggro front-loaded, Spell-velocity slightly front-loaded with cantrip support, Lifegain/synergy-payoff midrange skew at 3-4 mana, Control higher curve, Midrange balanced bell curve, Combo variable with spike timing).
3. **Later:** Soften archetype_density with archetype-type as a secondary signal rather than a hard ceiling. Archetype density is more pool-dependent than removal or curve — archetype-type acts as soft prior, not floor.

**Risks Anthony flagged for forward work:**
- Set-specific curve drift (an "Aggro" archetype in a set with strong 3-drops curves differently than one with weak 3-drops; archetype-type should be a directional prior, not a rigid template).
- Composition rules across multiple structural outputs (does archetype-type override / combine with / pull against the color-pair prior on each axis? Needs explicit specification per output, not assumed).
- Classification error propagation (the guardrails added in v3 become more important as archetype-type starts influencing multiple outputs).

**Filing recommendation.** File a note in `PROJECT_STATE.md` "Outstanding Artifacts" or a similar section as "Phase 11 candidate: archetype-type as multi-output structural signal (curve_target priority, archetype_density softening; sequenced post-§5 or Phase 10b)." The detailed sequencing rationale lives in this brief's §5 and Anthony's Q3 response.

---

## §6 Brief amendment requirements

**None for v3.** The Phase 10a brief at `phase_10a_profiler_production_brief.md` doesn't need amendment for the v3 corrective:
- A7 acceptance criterion remains as-is (A7 already defines the post-v3 SOS re-run methodology per Anthony's Q2 decision).
- No new acceptance criterion (Anthony rejected the "A8 alongside A7" option).
- The brief's §4.4 description is high-level enough that the v3 prompt addition doesn't require text changes there.
- §3e brief content is unchanged (color-pair priors remain set-agnostic; the new archetype-type constraint is a separate prompt layer, not a re-derivation of §3e).

**Optional small amendment.** If Code wants explicit brief-level acknowledgment that §4.4 now has two layers (color-pair priors + archetype-build-priority constraint), a one-sentence note in §4.4's description (line 220-228) is fine but not required.

---

## §7 Validator gate expectations for v3 commit

### §7.1 — Structural validation of v3 prompt

Equivalent to v2's §4.4 commit gate. Oracle-validator confirms:
- `profiler_prompt_v3.md` exists with v3 changelog entry.
- The "Archetype build-priority constraint" subsection is present in the expected location.
- All 6 archetype types are listed in both the pattern-anchor block and the ceiling table.
- The min() composition operator is specified.
- Trigger 6 (build-priority flag) is added to the §4.3 low_confidence_flags list.
- The signal-#3 carve-out for spell-velocity is present in the Spell-velocity row of the ceiling table.

### §7.2 — Empirical validation of v3 via SOS re-run (A7)

Per Anthony's Q2 decision, the post-v3 SOS re-run IS the A7 evaluation — no new acceptance criterion alongside A7. Code re-runs:

```
python -m profiler.run_profiler --set SOS --model claude-opus-4-6
```

Expected outputs:
- New profiler output JSON: `phase_10a_profiler_outputs/sos_claude_opus_4_6_<v3_timestamp>.json`
- A7 measurement: per-pool deviation table, comparing profiler removal_density vs. Anthony's deck removal_eq.
- Build-priority flags should fire for at least BG (Witherbloom expected ceiling pull-down ~2.5 slots) and possibly UR (Prismari signal #3 suppression).

**Expected A7 result if v3 works:**
- Pool_1 BW: still depends on profiler classification of Silverquill Repartee. If classified as Spell-velocity or Lifegain/synergy-payoff, ceiling pulls down. If classified as Midrange or Control, ceiling matches/exceeds color prior. Could pass or fail.
- Pool_2 BW: same archetype, same classification — structural ceiling means Pool_1 and Pool_2 cannot both pass. At least one fails.
- Pool_3 BG: Should pass if classified as Lifegain/synergy-payoff (ceiling 1.0-2.5 covers actual 1.5).
- Pool_4 RW: depends on Lorehold Flashback classification. Spell-velocity (most likely) → ceiling 1.5-3.0 → may not cover actual 3.0 cleanly.
- Pool_5 UR: Should pass if Prismari Opus classified as Spell-velocity and signal #3 suppressed.
- Pool_6 RW: same archetype as Pool_4; structural ceiling logic applies (one of Pool_4/Pool_6 may have to fail depending on where the estimate lands).

**Realistic A7 outcome:** 4-5/6 depending on Silverquill classification and Lorehold classification. The structural ceiling on BW + the structural ceiling on RW double-count means a clean 5/6 requires the profiler to make TWO favorable classifications. 4/6 is the realistic median case; 5/6 is achievable with good classification.

**If A7 fails again after v3.** Per the brief's failure routing, the corrective cycle is exhausted. Escalate to Anthony for §3e re-derivation at archetype level (γ scope, Phase 10a rescope).

### §7.2.1 — A7 threshold-adjustment latitude (Anthony-authorized 2026-05-28)

Code has explicit latitude to amend the A7 threshold from ≥5/6 to a lower value, alongside the v3 commit, **IF AND ONLY IF** the per-pool deviation analysis from the v3 run reveals additional structural ceilings beyond the known BW Pool_1/Pool_2 conflict that genuinely prevent some pools from being passable regardless of profiler quality.

**Scope of the latitude.**

- **Permissible.** Adjusting A7 to acknowledge documented structural ceilings observed in the actual SOS anchor pool data. Example: if RW Pool_4 (3.0) and Pool_6 (4.0) reveal that a single archetype-type ceiling cannot land within 1.0 of both in practice given how the profiler is composing color-prior + archetype-type + signals, that's a documentable structural ceiling worth recognizing.
- **Permissible.** Reframing A7's threshold as "pass all pools that are achievable given the documented structural ceilings" rather than a raw fraction. This is more rigorous than a number, but harder to validate mechanically.
- **NOT permissible.** Using the latitude to mask framework failures. If the profiler classified BG as Midrange instead of Lifegain/synergy-payoff, that's a v3 framework problem, not a structural ceiling — A7 should fail and route to escalation.
- **NOT permissible.** Adjusting threshold without per-pool documented reasoning. Each pool excluded from the strict A7 count needs a specific structural-ceiling justification recorded in the D10a-N decision-log entry.

**Audit-trail discipline.** If Code uses the latitude, file a separate D10a-N entry distinct from D10a-7. Title pattern: "A7 threshold adjustment: ≥5/6 → ≥X/6 acknowledging documented structural ceilings." Body lists each excluded pool with its specific structural-ceiling rationale. The D10a-7 v3 commit entry and the D10a-N threshold-adjustment entry are filed together but kept separate so the chain is auditable.

**Bound on the latitude.** Code cannot reduce A7 below ≥4/6 without escalating to Anthony. ≥4/6 acknowledges one BW + one RW structural ceiling (the maximum reasonable structural-ceiling envelope given the SOS pool data). Below that, the corrective cycle's framework hasn't earned the threshold reduction and we're back at the routing decision (escalate to §3e re-derivation).

**Cowork's read on this latitude.** Adjusting the threshold IS NOT moving goalposts when the structural ceiling is genuinely documented. The original ≥5/6 was drafted (by Cowork in the §3e prep) before the structural ceiling was understood. Correcting the threshold to reflect what's actually achievable is honest. The risk is using "structural ceiling" as a fig leaf for framework failure — the discipline above (per-pool documentation, ≥4/6 floor, separate D10a-N entry) is the guardrail against that.

### §7.3 — Diagnostic outputs to surface

Regardless of A7 PASS/FAIL, Code surfaces in the post-v3 report:
- Per-archetype: classification chosen, color-prior-with-signals estimate, archetype-type ceiling, final removal_density, whether build-priority flag fired.
- Prismari removal_density vs. Phase 9 (2.0) and v2 (3.0) — target ≤ 1.5 for v3.
- Build-priority flag content for any archetype that fired one — gives Cowork visibility into how the constraint is being applied.
- Pattern-anchor classification reasoning — for each archetype, which pattern-anchor language drove the type classification. This is the diagnostic for whether the guardrails are working.

---

## §8 Disposition

When v3 commits and A7 is re-evaluated:
- This brief becomes redundant as forward-looking input.
- Anthony's call whether to delete, archive, or retain as historical reference. Recommendation: retain through Phase 10a close per the project's "retain if cheap" pattern.
- The canonical v3 artifact is `profiler/prompts/profiler_prompt_v3.md` in the worktree.
- The canonical decision-log entry is D10a-7 in `phase_10a_decisions.md`.

If v3 in-session refinement diverges substantively from this brief, the divergence is recorded in `phase_10a_decisions.md` as a separate D10a-N entry with rationale.

---

**End of v3 corrective brief.**
