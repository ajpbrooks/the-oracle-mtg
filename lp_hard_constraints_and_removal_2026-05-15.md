# Stage 3 Calibration: Hard `must_include` Constraints + Stage 1 `is_removal` Extension

**Date:** 2026-05-15
**Phase:** Implementation, follows Phase 6.5's four-axis harness results
**Implementer:** Claude Code
**Recommended model:** Sonnet 4.6 with extended thinking — execution work; escalate to Opus 4.6 only if the is_removal pattern detection requires careful design judgment (§5).
**Validation gate:** at the end of this phase, invoke the `oracle-validator` subagent with the §10 claim list before declaring done.

---

## 1. Purpose and Relationship to Phase 6.5

Phase 6.5 (commit `b1e419b`) introduced the four-axis pass framework and ran it against the current LP. Results:

| Gate | Verdict | Diagnosis |
|------|---------|-----------|
| 1. must_include | FAIL | LP treats must_include cards as "preferred" via objective bonus, not as hard constraints |
| 2. quality_sum | PASS 6/6 | LP optimization is mechanically sound |
| 3. structural — curve | FAIL 5/6 | `CURVE_PENALTY_WEIGHT = 0.05` too low; max_bucket_ratio up to 5.5× (target 1.5×) |
| 3. structural — archetype density | FAIL 5/6 | Tier multipliers too weak; LP achieves 0.39-0.57 vs. target ≥ 0.6 |
| 3. structural — removal floor | FAIL 3/6 | Two separate causes: Stage 1's `is_removal` misses BG pseudo-removal; LP's removal weight may also be too low |
| 4. Hamming > 12 | FLAG 4/6 | Context only, not blocking |

This brief addresses the two failures that are **code changes**, not coefficient tuning:

- **Work Item A: Hard `must_include` LP constraints.** Diagnosis is unambiguous (the LP doesn't currently constrain on must_include); fix is contained (add equality constraints to the LP model).
- **Work Item B: Stage 1 `is_removal` extension.** Diagnosis: rules-only heuristic misses BG Witherbloom Lifegain's removal-equivalent cards (pseudo-removal via lifegain triggers, sacrifice payoffs, combat-math swings). Fix: extend the heuristic or add a sibling role detection.

Curve/density coefficient tuning (Gate 3 — curve, Gate 3 — archetype density) is **out of scope** for this brief. Both should wait until A and B land, because (a) hard must_include changes the optimization landscape, and (b) extending is_removal will redistribute what counts as "removal" across pools. Tuning against a moving foundation produces unstable coefficients.

---

## 2. Scope

### In scope

- Modify `stage3_lp.py` to add hard equality constraints forcing every card in the per-pool `must_include` list to appear in the LP output (Work Item A).
- Identify SOS-specific BG pseudo-removal cards and extend Stage 1's `is_removal` detection (or add a sibling role flag) to recognize them (Work Item B).
- Re-run Phase 6.5's four-axis harness against the corrected LP + Stage 1 layer; capture the deltas.
- Document the changes in the SKILL and a Phase 7 implementation report.

### Out of scope (explicit)

- **Curve penalty coefficient tuning** (Gate 3 — curve). Follow-up brief after A and B land.
- **Archetype density tier multiplier tuning** (Gate 3 — archetype density). Same.
- **Mode A orchestrator design.** Real product work, waits for full Stage 3 calibration.
- **Stage 2 Silverquill over-firing.** Separate brief.
- **Splash key/no-key environment divergence.** Separate triage.
- **`hamming_distance()` `//2` math fix.** Hamming is context only under the new framework; low priority.
- **Adding new archetype-payoff role detection** beyond what's needed to recognize BG pseudo-removal. If the investigation in §5 reveals broader role-taxonomy gaps, surface them but don't fix in this brief.

---

## 3. Work Item A: Hard `must_include` LP Constraints

### 3.1 Current behavior (the defect)

The LP currently treats `must_include` cards as "preferred" via an additive bonus in the objective function. The LP picks them if they're locally good but bypasses them when other cards score higher in combination. Phase 6.5's Gate 1 caught this: Elite Interceptor // Rejoinder is in `must_include` for multiple pools but the LP didn't pick it.

### 3.2 The fix

Add hard equality constraints to the LP model. For each card name in `must_include`:

- If the card appears once in the pool, force its decision variable to 1 (LP must include).
- If the card appears multiple times in the pool (e.g., Wander Off ×2), force the SUM of its decision variables to be at least the count specified in `correct_deck` (LP must include all copies Anthony played).

In `stage3_lp.py`, this is a few lines added during LP model construction. The constraint takes precedence over the objective — if a forced inclusion makes the rest of the optimization infeasible, the LP returns an error rather than silently dropping the constraint.

### 3.3 Edge cases

**Splash card auto-inclusion (Pool_2):** `Molten-Core Maestro` is in Pool_2's `must_include` per §4.1 of the must_include implementation brief. The LP needs the R color in its color identity to legally include him. Verify that Pool_2's `config_under_test` already specifies `splash_color: R` and the LP recognizes that as part of allowable color identity. If not, the hard constraint on Maestro plus the absence of R in the allowable colors would produce infeasibility. The fix would be in `config_under_test` or LP color-handling, not in the constraint itself — flag if you see this.

**Multi-quantity entries:** if `correct_deck` has `["Wander Off", "Wander Off", ...]` (2 copies), the must_include implementation may have included "Wander Off" only once (the implementation brief's auto-proposal was per-card-name). Verify the must_include data matches what the LP expects. If Wander Off appears once in must_include but twice in correct_deck, decide which count the LP should enforce. **Likely correct answer: enforce the count Anthony played** (from correct_deck), not the count in must_include. This may require schema clarification or a per-card count field in must_include. If you encounter this, surface it before "fixing" — it's a schema decision, not just a constraint detail.

### 3.4 Validation for Work Item A

After implementation:

- Run `python stage3_validate.py` against the updated LP.
- Gate 1 (must_include) should go from FAIL to PASS for all 6 pools.
- Gate 2 (quality_sum) should still PASS (quality optimization unchanged).
- Gate 3 (structural) may change in either direction — adding forced cards constrains the optimization, which may improve or worsen curve/density. Report the deltas.
- Gate 4 (Hamming) will change — forcing must_include includes brings the LP output closer to Anthony's deck on the must_include cards specifically. Report the new Hamming values; expect some movement downward.

If Gate 1 still has any FAIL after the change, that's a defect — the constraint isn't actually enforced. Diagnose before declaring done.

---

## 4. Work Item B: Stage 1 `is_removal` Extension

### 4.1 Current behavior (the defect)

Stage 1's `is_removal` heuristic recognizes cards that explicitly destroy or exile creatures (true removal). It misses **at least three other categories of cards that functionally deal with opposing creatures**. The investigation in §4.3 should check all three; the Phase 5 finding focused on category 2 (BG Witherbloom-specific) but the gap may be broader.

**Category 1 — Soft removal / lockdown auras.** Cards that neutralize an opposing creature without killing it. The creature stays in play but contributes nothing (can't attack, can't block, often can't activate abilities). Standard MTG terminology calls these "soft removal."
- Examples (general MTG, may or may not be in SOS — verify): Pacifism, Arrest, Imprisoned in the Moon, "enchant creature: can't attack or block."
- Pattern signature: enchant-creature aura whose effect text says "can't attack," "can't block," "doesn't untap," or similar permanent state modifications that effectively neutralize the creature.

**Category 2 — Pseudo-removal via combat math, attrition, or sacrifice payoffs.** Cards that eliminate opposing creatures indirectly. Common in BG Witherbloom Lifegain (the Pool_3 finding).
- Examples: End of the Hunt (combat pump enabling kills), Knockout Maneuver (sacrifice-payoff debuff).
- Pattern signatures: lifegain-trigger debuffs (`"whenever you gain life" + "target creature gets -X/-X"`), sacrifice-payoff debuffs (`"sacrifice X: target creature gets -X/-X"` or `"sacrifice X: destroy target creature"`), global -X/-X effects on opponent's creatures, combat-enabling pump spells in attacking-creature decks.

**Category 3 — Conditional removal.** Cards that remove a creature under specific gameplay conditions (controls another card, has certain mana, etc.). Sits between hard and pseudo.
- Pattern signature: `"destroy target creature" + "if you control [X]"` or `"target creature gets -X/-X" + "for each [Y]"` conditional clauses.

**Clarifying what is NOT removal of any flavor:**

- **Counterspells.** Cards that target spells on the stack (Essence Scatter, Erode in counter mode) are a separate role category. They prevent threats from being cast, but they're not removal-equivalent. Whatever detection Stage 2/Stage 3 has for counterspells stays as-is; this brief doesn't change that.
- **Pure self-buff pump.** "Your creatures get +X/+X" with no opponent interaction is not removal even if a creature-heavy deck wins combat as a result. The line is whether the card *directly enables eliminating opposing creatures*.
- **Bounce, tap, untap-skip.** Effects that delay or move creatures (return to hand, tap, "doesn't untap during opponent's untap step") are temporary disruption, not removal. The creature comes back. Separate role.
- **Damage prevention or fog effects.** Same reasoning — disruption, not removal.

The shared property of the three "yes" categories: the LP looking at the oracle text doesn't see "destroy target creature," but the *deck built around enough of these cards* achieves the same effective removal density as a deck built with traditional Doom Blade-style removal.

Pool_3's LP output had 0 removal cards because none of Anthony's actual removal-equivalent cards were flagged. The LP can't pick what it doesn't see. The investigation in §4.3 should also confirm whether Stage 1's heuristic correctly catches soft removal (category 1) in other pools — Pool_1 (BW Silverquill) and Pool_4/Pool_6 (RW Lorehold) may use soft removal that's currently being missed too. If so, those pools' removal counts are also under-reported and the structural metric's removal floor is being passed by coincidence rather than by working heuristic.

### 4.2 The fix — first decide the shape

Two architectural options:

**Option B1: Extend `is_removal` to recognize additional patterns.** Treat pseudo-removal as just removal. Pro: minimal disruption, single heuristic. Con: loses information — true removal and pseudo-removal have different reliability characteristics (a Lightning Bolt always kills; a "-2/-2 when you gain life" only kills if you gain life and the target is small enough).

**Option B2: Add a sibling role flag `is_pseudo_removal`.** Pro: preserves the distinction; downstream code can weight pseudo-removal lower than true removal. Con: requires updating consumers (`stage3_lp.py`, `score_config` in Stage 2, structural metrics in `stage3_validate.py`) to recognize the new flag.

**Recommendation: B1 with a confidence/weight field.** Extend `is_removal` to return both a boolean AND a confidence (1.0 for hard removal, ~0.5-0.7 for pseudo-removal). Consumers can either use the boolean directly (loses info but simpler) or weight by confidence (preserves info). For the structural metrics in `stage3_validate.py`, count pseudo-removal as 0.5 of a removal card toward the min_removal_count target.

This decision is itself a small design judgment. If Claude Code disagrees with the recommendation after looking at the codebase, surface the disagreement before implementing.

### 4.3 Pattern identification

Investigate all three categories from §4.1. Scan the SOS card pool (`oracle_cards.json` filtered to SOS-set cards) by category-specific patterns and surface candidates per category. The Phase 5 finding focused on category 2; categories 1 and 3 may reveal additional cards Stage 1 is missing across other pools.

**Category 1 — Soft removal / lockdown auras (pattern grep):**

- `type_line` contains "Enchantment — Aura" AND oracle text targets a creature AND contains any of: "can't attack," "can't block," "doesn't untap," "loses all abilities," "is a [smaller creature type]"
- Likely candidate cards in SOS to verify: any aura that targets opposing creatures (Anthony has played the pools; he can name examples if pattern grep is ambiguous).

**Category 2 — Pseudo-removal via combat math, attrition, or sacrifice payoffs:**

- Sacrifice-payoff debuffs: `"sacrifice [creature/token]" + "target [opponent's] creature gets -X/-X"` or `"sacrifice ... destroy target creature"`.
- Lifegain-trigger debuffs: `"whenever you gain life" + "target creature gets -X/-X"` (or similar opponent-creature-shrinking effect).
- Global -X/-X effects: `"creatures your opponents control get -X/-X"` or `"all creatures get -X/-X"` with a simple trigger condition.
- Combat-enabling pump in attack-oriented decks: `"creatures you control get +X/+X" + "until end of turn"` instants/sorceries. (Be careful here — pump alone isn't removal; the LP should treat this as conditional category 2 only in pools that look creature-heavy enough to trade up. If pattern detection produces too many false positives, consider weighting lower or excluding.)
- Specifically named cards from Phase 5: **End of the Hunt**, **Knockout Maneuver** — verify oracle text matches one of these patterns.

**Category 3 — Conditional removal:**

- `"destroy target creature" + "if [condition]"` — conditional hard removal.
- `"target creature gets -X/-X" + "for each [Y]"` — conditional scaling removal.

**Confidence weighting (per §4.2 architectural choice):**

- Category 1 (soft removal / lockdown): confidence ~0.9. Reliably neutralizes the creature; mostly downside is enchantment removal which is rare in sealed.
- Category 2 (pseudo-removal): confidence varies. Lifegain-trigger debuffs in a Witherbloom deck: ~0.7. Sacrifice payoffs: ~0.7. Combat pump in attack-heavy deck: ~0.5 (most conditional). Global -X/-X: ~0.8.
- Category 3 (conditional removal): confidence ~0.7. Reliable when condition is met; deck design has to enable the condition.
- True removal (existing detection): confidence 1.0.

**Exclusions to be careful about:**

- Counterspells (Essence Scatter, Erode) — NOT removal. Separate role.
- Pure self-buff pump (e.g., "your creatures get +X/+X" with no opponent-creature interaction) — NOT removal even if the deck wins combat as a result.
- Bounce / tap / untap-skip — NOT removal (the creature returns; it's disruption, not elimination).
- Damage prevention or fog effects — NOT removal (same reasoning).

**Process:** generate candidate lists per category from pattern grep, surface to Anthony for confirmation, then hardcode the confirmed cards/patterns into the heuristic. Include both the cards Claude Code wants to add AND borderline cases where the call wasn't clear — Anthony decides the borderline cases.

### 4.4 Stage 1 calibration safety

`stage1_rubric_validator.py` enforces that the 10-anchor regression doesn't drift by more than 0.20 mean. Extending `is_removal` will change scores for any card now flagged as removal — which means the holdout test (`stage1_holdout_test.py`) and the rubric validator should both be re-run after the change.

If the rubric validator fails (mean drift > 0.20), the extension introduced a regression on one of the original 10 generic anchors. Likely cause: the new patterns are too broad and flagging cards that aren't actually removal. Tighten patterns until the validator passes.

If the holdout test shows surprising score changes (a card that wasn't supposed to be affected now scores differently), investigate before proceeding.

### 4.5 Validation for Work Item B

After implementation:

- `stage1_rubric_validator.py` passes (mean drift ≤ 0.20 on the original 10 anchors).
- `stage1_holdout_test.py` shows expected changes for the newly-flagged cards and no surprises elsewhere.
- Re-run `python stage3_validate.py`. Gate 3's removal floor sub-gate should improve. Report the deltas pool-by-pool.

---

## 5. Sequencing

Two work items, but they're not strictly sequenced. Recommended order:

1. **Work Item A first** (must_include hard constraints). Cleanest fix; one file change; doesn't affect Stage 1 scoring. Validate Gate 1 goes to PASS.
2. **Work Item B second** (is_removal extension). Affects Stage 1, which then ripples through to Stage 2 scoring and Stage 3 LP. Validate Stage 1 regression tests AND Stage 3 harness re-run.
3. After both: write the Phase 7 implementation report with the four-axis harness output. **Do NOT tune coefficients in this phase** — that's the next brief.

Each work item can be its own commit on the feature branch. Final merge to master is `--no-ff` per the project's discipline.

---

## 6. What This Brief Does NOT Decide

- Final values for `CURVE_PENALTY_WEIGHT` or archetype tier multipliers. Follow-up brief.
- Whether to add a sibling `is_pseudo_removal` role flag vs. extending `is_removal` (Option B1 vs. B2). Default to B1 with confidence weighting per §4.2; surface a different recommendation if the codebase suggests it.
- How many pseudo-removal patterns are "enough" for SOS. Investigation in §4.3 produces a candidate list; Anthony confirms; what's confirmed gets implemented.
- Whether Pool_2's must_include enforcement should constrain on Maestro's count (1) or on the splash decision more broadly. Surface the schema question if it arises (§3.3).

---

## 7. Risks and Edge Cases

**Risk 1: Hard must_include constraints make some pools infeasible.** If a pool's must_include list combined with other constraints (curve, color identity, splash cap) can't yield 23 cards, the LP fails. Mitigation: per-pool inspection of the auto-derived constraints; relax non-must_include constraints (curve target) before relaxing must_include.

**Risk 2: Pseudo-removal pattern detection is too broad.** Patterns like "creature gets -X/-X" match cards that aren't really removal (e.g., a pump card with -1/-1 on opponent's creature isn't reliable removal). Mitigation: confidence weighting (§4.2) lets the consumer downweight uncertain matches; Anthony review of the final pattern list catches obvious overmatches.

**Risk 3: Stage 1 regression test fails after is_removal extension.** Mean drift > 0.20 on the original 10 anchors. Mitigation: tighten patterns iteratively; the 10 anchors are deliberate quality calibration points, not all SOS-specific.

**Risk 4: Work Item A changes Hamming distance for pools where must_include doesn't match Anthony's actual choices.** If a pool's must_include includes Card X but Anthony played Card Y in that slot, forcing X means the LP differs from Anthony there. Hamming may go UP for those pools. That's fine under the new framework (Hamming is context, not gated) but worth reporting.

**Risk 5: Schema mismatch on multi-quantity must_include.** §3.3 flags this. If it triggers, schema change might be needed before continuing. Surface before "fixing."

---

## 8. Validation Strategy

Run validation after EACH work item, not just at the end. This isolates which item caused which delta.

After Work Item A:
- `python stage3_validate.py` — Gate 1 → PASS, others may shift, report deltas.

After Work Item B:
- `python stage1_rubric_validator.py` — regression check.
- `python stage1_holdout_test.py` — sanity check.
- `python stage3_validate.py` — Gate 3 removal floor → improved (likely PASS more pools).

After both:
- Combined four-axis harness output captured in `phase7_implementation_report_2026-05-15.md`.
- The report's role: surface what's left for the coefficient calibration brief that follows.

---

## 9. Definition of Done

- `stage3_lp.py` updated with hard `must_include` constraints (Work Item A).
- `card_quality_scorer.py` (or wherever `is_removal` lives) updated with pseudo-removal pattern detection (Work Item B).
- `stage1_rubric_validator.py` passes.
- `stage1_holdout_test.py` passes or surfaces only expected changes.
- `stage3_validate.py` runs against updated LP/Stage1; Gate 1 PASS, Gate 3 removal floor improved.
- `phase7_implementation_report_2026-05-15.md` committed with four-axis harness output.
- §10 validator claims all return PASS.
- Feature branch committed and merged to master via `--no-ff`.

After Done: the LP coefficient calibration brief addresses Gate 3's curve and archetype-density sub-gates against the now-stable Stage 1 + must_include-constrained LP foundation.

---

## 10. Validation Gate — `oracle-validator` Claims

Before declaring this phase done, the implementer MUST invoke the `oracle-validator` subagent with these 8 claims, verbatim and separately (not bundled):

1. `stage3_lp.py` now contains hard LP constraints forcing inclusion of every card in each pool's `must_include` list. (Validator should grep for the constraint logic in the LP construction code and confirm presence.)
2. After Work Item A, `stage3_validate.py` reports Gate 1 (must_include) as 6/6 PASS.
3. `card_quality_scorer.py` (or the file owning `is_removal`) has been extended with new patterns covering at least one example from each of the three categories in §4.1: soft removal / lockdown auras (category 1), pseudo-removal (category 2 — at least End of the Hunt and Knockout Maneuver), and conditional removal (category 3). Validator should grep the relevant file and confirm at least one pattern is present per category, OR confirm via the Phase 7 report that category 1 or 3 yielded zero confirmed candidates in the SOS pool (in which case absence is justified, not a defect).
4. `stage1_rubric_validator.py` passes (mean drift ≤ 0.20 on the original 10 anchors).
5. After Work Item B, `stage3_validate.py` reports Gate 3 removal floor as improved (≥ 4/6 PASS, up from 3/6 prior).
6. Gate 2 (quality_sum) remains 6/6 PASS after both work items (no regression in quality optimization).
7. `phase7_implementation_report_2026-05-15.md` exists, parses as valid markdown, and contains the post-implementation four-axis harness output.
8. The schema-level multi-quantity question from §3.3 was either irrelevant (no multi-quantity must_include entries) or was surfaced to Anthony before being resolved (not silently inferred). Validator confirms by checking the report for a §3.3-related note.

Any FAIL, DID_NOT_RUN, or INCONCLUSIVE on any claim blocks declaration of done.

---

## 11. Follow-up Brief (Already Queued)

After this phase lands cleanly:

- **LP coefficient tuning brief** — investigation-style, scans `CURVE_PENALTY_WEIGHT` values to find what produces max_bucket_ratio ≤ 1.5, scans archetype tier multipliers to find what produces archetype density ≥ 0.6. Will produce new coefficient values, validated against the four-axis harness.

That brief is the natural next step after this one. It depends on this phase being complete (because tuning against unstable A + B foundations is wasted effort).
