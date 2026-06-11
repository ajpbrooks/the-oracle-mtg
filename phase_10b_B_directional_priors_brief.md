# Phase 10b-B — Directional Structural Priors + Extreme-Flag Floors Brief

**Created:** 2026-06-11 (Cowork). **Owner:** Cowork drafts; Claude Code implements; oracle-validator + Anthony verify.
**Recommended model:** Opus 4.6 (calibration-correctness work; LP + profiler-prompt changes that interact).
**Prereq:** 10b-A landed (so the hardened validator gate verifies this phase's "passed" claims). Floors anchor-validated — see `phase_10b_B_anchor_validation_analysis.md` (D10b-3).
**Implements:** D10a-11 (structural priors → directional guidance + extreme-flag floors). `must_include` + `quality_sum` stay hard.
**Discipline:** Investigation-first (§3 before §4). Validator gate in §5. Cowork never runs git — commit commands in §7.

---

## §0 What this changes (one sentence)

Stage 3 LP and the profiler stop treating removal/curve/creature-density priors as near-hard targets with penalties, and instead treat them as **soft directional weights** backstopped by a small set of **objective extreme-flags** that fire only on genuinely fragile builds — while `must_include` and `quality_sum` remain hard anchors.

---

## §1 Scope / non-scope

**In scope:**
1. **Profiler prompt** (`profiler/prompts/`, `prompt_builder.py`): emit removal/curve/density priors as *directional* guidance + emit a per-axis `extreme_flag` boolean + the prior value, rather than a hard target the downstream is expected to hit.
2. **Stage 3 LP** (`stage3_lp.py`): demote the per-pool structural targets (removal/curve/density) from penalized near-hard targets to soft directional weights; add the five extreme-flags as a post-build check, not as LP constraints.
3. **The five extreme-flags**, with the exact anchor-validated numbers (§2). Implemented as a standalone checkable function so the validator and the build can both call it.
4. **The A3-specific validator assertion deferred out of 10b-A** lands here: the acceptance manifest entry for "structural-prior alignment" is rewritten from "numeric ≤1.0 tolerance" to "directionally reasonable AND no extreme-flag tripped." (Couples to 10b-A's `validate_acceptance.py`.)
5. **Acceptance reframe:** the A3-style structural check moves from numeric ≤1.0 to "directionally reasonable + no extreme-flag." The flags are the falsifiable backstop.

**Out of scope (deferred):**
- **Archetype-specific floors** (control removal ~4+, tempo lighter). They depend on the archetype-TYPE classifier, which the WB-Ninja-Sneak ambiguity showed is not solid. Blocked on the **D-4 mini-investigation** (separate brief). Note the dependency; ship universal floors only.
- 17lands win-rate priors (10b-1), transfer-prior coefficients (10b-2), confidence bands (10b-3).

---

## §2 The five extreme-flags (anchor-validated — DO NOT re-derive; these clear all 7 defended decks)

From `phase_10b_B_anchor_validation_analysis.md` / D10b-3. A build trips a flag → it is surfaced as a genuinely-fragile candidate for human attention; an *off-target-but-not-flagged* build is accepted as directionally fine.

1. **Removal:** flag if `removal_eq < 1.0`. (Universal. Grok's 1.5–2.0 was too high — trips Pool_5=1.0 + Pool_3=1.5, both defended. Archetype-specific higher floors deferred.)
2. **Curve — single bucket:** flag if any CMC bucket (1↓, 2, 3, 4, 5, 6↑) holds `≥ 11` cards. (Observed max 9.)
3. **Curve — empty mid:** flag if the **2–4 CMC band is empty** (sum of buckets 2,3,4 == 0).
4. **Curve — adjacent ratio (smoothed):** flag if `(max(a,b)+1)/(min(a,b)+1) > 10.0` for any adjacent bucket pair. (Raw ratio rejected — div-by-zero on legitimate empty buckets. Binding anchor Pool_4 = 8.00 smoothed.)
5. **Creatures:** flag if creature count `< 10`. (Min observed 12. "Non-control" qualifier deferred to the type classifier; applied universally for now.)

**Implementation note:** put these in one pure function, e.g. `structural_extreme_flags(deck) -> dict[str,bool]`, taking the 23-card spell deck and returning per-axis booleans + the measured values. Both `stage3_lp.py` (post-build) and `validate_acceptance.py` (10b-A) import it. Single source of truth; no duplicated thresholds.

---

## §3 Investigation-first (before changing LP behavior)

**3a. Map the current penalty/target machinery.** In `stage3_lp.py`, locate every place the per-pool structural targets enter the objective or constraints: `CURVE_PENALTY_WEIGHT` (0.10), the curve hard floor (≤2.0 gate, D5-B), per-pool density targets, per-pool removal targets (Pool_3=1.5, Pool_5=1.0, others=3.0), removal role-bonus schedule. Document which are *hard constraints*, which are *penalties*, which are *bonuses*. This is the surface that gets demoted to directional.

**3b. Baseline the anchors under the CURRENT system.** Re-run `stage3_validate.py` on all 6 SOS anchors; record current deck outputs, `must_include` satisfaction (43/43 expected), `quality_sum` dual floor (6/6 expected), and the current 4/18 curve-hard-floor fails. This is the before-state the directional reframe must not regress on the hard anchors.

**3c. Confirm the flag function reproduces §2 on the anchors.** Implement `structural_extreme_flags`, run it on all 7 defended decks (the 6 SOS `correct_deck`s + TMNT 7-1), and confirm **zero flags trip** (matches the analysis). If any trips, STOP — either the implementation diverges from the analysis or a threshold is wrong; reconcile before touching the LP.

**Deliverable of §3:** a short `phase_10b_B_section_3_baseline.md` — current-machinery map + anchor before-state + flag-function-clears-all-7 confirmation.

---

## §4 Implementation (after §3 committed)

**4a. Demote structural targets to directional weights in the LP.** Remove the curve *hard floor* (the ≤2.0 gate that produces the 4/18 fails) and convert curve/density/removal targets from penalties-toward-a-target into low-weight directional nudges (prefer-more/prefer-less, no hard cliff). Keep `must_include` as hard LP constraints and `quality_sum` as the dual floor — unchanged. The LP should no longer drag in a card purely to hit a removal/curve/density count (the D10a-11 rationale: a forced count pulls in cards a strong player correctly cuts).

**4b. Add the extreme-flags as a post-build surface, not a constraint.** After the LP returns the 23-card deck, run `structural_extreme_flags`. Any tripped flag is surfaced (Mode B signal / build-sheet annotation / edit-pass attention), **not** auto-corrected. The flags inform the human; they don't re-run the LP.

**4c. Profiler prompt: directional priors + flag emission.** Update the prompt so the profiler emits, per archetype/axis: the directional prior (e.g., "removal: lean heavier / average / lighter") + the numeric estimate + whether it believes the axis is at an extreme. Stop framing priors as targets the build must match. (This is also where the Phase 9 Prismari removal-error-2.0 / generic-fallback failure mode gets addressed — directional framing tolerates the spread that a point-target punished.)

**4d. Rewrite the A3 acceptance entry** (the piece deferred from 10b-A). In the acceptance manifest, replace the structural criterion's check: PASS = (profiler priors are directionally reasonable vs the reference deck) AND (no extreme-flag trips on the built deck). The numeric ≤1.0 tolerance is retired. Wire it into `validate_acceptance.py`.

---

## §5 Validator gate for THIS brief

A "passed/working" claim on 10b-B is accepted only if oracle-validator confirms, from committed evidence:

1. **Hard anchors hold under the relaxed system:** re-run the 6 SOS anchors — `must_include` still 43/43, `quality_sum` dual floor still 6/6. (D10a-11 / Grok validation step 2.) Any regression here is a FAIL.
2. **No anchor trips an extreme-flag:** `structural_extreme_flags` returns all-clear on all 7 defended decks. (If a real anchor trips, the flag numbers are wrong — calibration-authority violation.)
3. **The curve hard-floor fails are gone:** the prior 4/18 curve-hard-floor fails no longer exist as *hard* fails (they're now directional, surfaced if extreme).
4. **A3 reframe is live:** `validate_acceptance.py` evaluates the structural criterion via the directional+flag rule, not the ≤1.0 numeric tolerance, and a deliberately-broken deck (e.g., a synthetic 0-removal or 12-at-one-CMC build) trips the corresponding flag → surfaced as FAIL/attention.

---

## §6 Decisions / open items
- **STANDING ARTIFACT-COMMIT REQUIREMENT (from 10b-A verification).** Every profiler run in this phase (and onward) must **force-add the cost/audit log** (`run_audit.log`) and the screened JSON alongside the profiler output JSON — all three live under gitignored `phase_*_profiler_outputs/`, so use `git add -f`. Rationale: 10b-A found A5 (production cost) is mechanically *unverifiable* because `run_audit.log` was never committed in 10a. Committing it makes A5 gateable by `validate_acceptance.py` going forward.
- **Floors are locked (D10b-3) — do not re-open in implementation.** If a number feels wrong mid-build, STOP and flag to Anthony (calibration authority); do not improvise.
- **Archetype-specific floors are deferred to the D-4 classifier.** Do not add control/tempo-specific removal floors in this phase, even though §2.1 makes the universal removal floor permissive as a result.
- **Directional weight magnitudes are a tuning choice** — pick low weights such that no structural nudge can override a `must_include` or pull the deck below `quality_sum`. Confirm the chosen weights don't silently re-create a hard target.
- Fresh worktree/branch (recommend `the-oracle-mtg-phase-10b-b` / `phase-10b-b-directional-priors`); direct Code explicitly (Phase 8 lesson).

---

## §7 Commit commands (Cowork drafts; Anthony/Code commit)

```
# on the 10b-B worktree/branch
git add phase_10b_B_directional_priors_brief.md phase_10b_B_anchor_validation_analysis.md phase_10b_decisions.md
git commit -m "Phase 10b-B: directional-priors brief + anchor-validation analysis + D10b-3"
# after §3:
git add phase_10b_B_section_3_baseline.md stage3_*.py profiler/structural_flags.py
git commit -m "Phase 10b-B §3: machinery map + anchor baseline + extreme-flag fn (clears all 7)"
# after §4:
git add stage3_lp.py profiler/prompt_builder.py profiler/prompts/* profiler/validate_acceptance.py
git commit -m "Phase 10b-B §4: directional priors in LP + flag surface + profiler emission + A3 reframe"
```

---

## §8 Pointers
- `phase_10b_B_anchor_validation_analysis.md` — the floor derivation (D10b-3).
- `phase_10b_kickoff_brief.md` §10b-B; `calibration_framework_2026-05-15.md` §0.4 (D10a-11).
- `stage3_lp.py` / `stage3_validate.py` — the LP + harness being reframed.
- `phase_8_decisions.md` (D2/D3.1/D5) — prior structural-target rescopes; precedent.
- `phase_10b_A_validator_gate_integrity_brief.md` — the A3 assertion (§4d here) plugs into its `validate_acceptance.py`.
