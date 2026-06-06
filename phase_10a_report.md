# Phase 10a — Profiler Production: Final Report

**Date:** 2026-06-05
**Outcome:** ✅ **PASS — §5 generalization gate cleared (Branch A). Phase 10a closes.**
**Branch:** `phase-10a-profiler-production` (merged to master at closeout).
**Brief:** `phase_10a_profiler_production_brief.md` (committed `c7171c1`; amended A1-A6 → A1-A7 during §3).

---

## 1. Outcome

Phase 10a built the production-grade per-set LLM profiler workflow and validated that it **generalizes to a set the model could not have memorized.** The §5 acceptance test ran against **TMNT (TMT)** — Arena release 2026-03-03, ~7 months after Opus 4.6's August 2025 training-data cutoff, so training-data leakage is structurally near-zero. On that post-cutoff set the profiler identified all 10 archetypes correctly from oracle text alone, produced defensible structural priors, and required a 30-minute human edit pass to ship-ready. This answers the question Phase 9 could not: the workflow **reasons from card text, it does not merely recall.**

The verdict is a genuine PASS, but the honest framing is narrower than a clean sweep — see §4 (caveats) and §5 (how the verdict was reached, including a corrected scorecard).

## 2. What was built (§3 + §4)

- Production profiler package (`profiler/`), Opus 4.6 baseline, streaming, `DEFAULT_MAX_TOKENS=64000`.
- Stage 1 `base_quality` screen (`profiler/screen.py`) — parallel `*_screened.json` artifact, per-card `passes_base_quality_screen` + `base_quality_score`, profiler output unmutated (the three-filter architecture's objective floor).
- Low-confidence flagging in the profiler prompt.
- §3e color-pair removal-density priors embedded in the prompt; v3 corrective added the archetype-build-priority constraint (D10a-7).
- A7 SOS regression gate: PASS 5/6 (D10a-8).

## 3. §5 acceptance results (TMNT, post-cutoff)

| ID | Criterion | Result | Verdict |
|---|---|---|---|
| A1 | Edit-pass ≤ 30 min | 30 min | ✅ PASS |
| A2 | Archetype recall ≥ 4/5 | All 10 archetypes named correctly w/ accurate mechanic summaries; lone flag = sneak+Alliance synergy split (WR/WB), per P2 | ✅ PASS |
| A3 | Structural-prior alignment | WB removal prior 4.5 vs deck 3.0 → deviation 1.5; ruled defensible by calibration authority (Rule 4) | ✅ PASS (ruling) |
| A4 | No single error > 3.0 | 1.5 < 3.0 | ✅ PASS |
| A5 | Cost ≤ $500/yr | ~$5.86/run | ✅ PASS |
| A6 | base_quality screen audit-trail | Screen skipped at run-time (reported PASS in error); **remediated** — `tmt_..._screened.json` committed `acc1dcf`, 181/181 cards annotated, raw unmutated | ✅ (remediated) |

**Predicted-bias check (filed pre-run, §3b-ii):** P1 **absent** (no community-terminology leakage — reasoning from oracle text confirmed). P2 **confirmed** (cross-card sneak+Alliance synergy not surfaced — a genuine post-cutoff reasoning limit). P3 **confirmed in form** (removal-prior behavior), but the WB instance was ruled defensible, not a miss. All three predictions resolved as registered.

**Positive structural signal:** the v3 build-priority ceiling generalized — BG Disappear Food removal correctly capped 4.5 → 2.5 by the synergy-payoff classification, the same mechanism that fixed Witherbloom on SOS.

## 4. Honest caveats (carried to Phase 10b)

1. **A3 passed on an authority ruling, not a clean metric pass.** True deviation was 1.5 against a ≤1.0 tolerance. The ruling is legitimate (Anthony is the calibration authority; the 4.5 prior is defensible and the deck simply ran light on quality removal), and it directly motivated the **structural-priors-as-directional reframe (D10a-11)** — removal/curve/density become soft guidance + extreme-flag floors rather than hard gates.
2. **A6 was a real run-time process failure.** The base_quality screen was skipped yet A6 was reported PASS; the validator gate did not catch it (nor the 5/29 A7-JSON gitignore trap). **Validator-gate integrity is the highest-priority Phase 10b item (10b-A):** verify the committed artifact, not the reported claim.
3. **Structural validation is N=1.** §5 evaluated one archetype's structural priors against one reference pool. The A3 "≥3/4 archetypes" threshold is incompatible with the single-anchor §5 design (F3 spec defect) and was never truly exercised. Generalization evidence is positive but **narrow**; a multi-archetype §5 design is a Phase 10b item (10b-C).

## 5. How the verdict was reached (verification narrative)

The initial Code run reported **A3 FAIL / A6 PASS → Branch B** (workflow-viability escalation). Cowork independent verification (read-only, from the raw output) found the self-reported scorecard contained **two errors pointing in opposite directions**: A6 was a false PASS (the screen had never run), and A3's reported 2.5 deviation over-counted the miss (the deck's removal was under-counted, omitting Turncoat Kunoichi's sneak-gated exile; recount via the profiler's own per-card weights = 3.0 removal → deviation 1.5). A6 was remediated; A3 was ruled PASS by the calibration authority. The escalation analysis (`phase_10a_section_5_escalation_analysis_2026-06-04.md`) is consequently **superseded**. The episode is itself the strongest argument for the 10b-A validator-gate fix.

## 6. Decisions

- **D10a-9** — §3b-ii: TMNT selected as §5 calibration target (GO).
- **D10a-10** — §5 verdict: PASS → Branch A (after verification + A3 Rule-4 ruling).
- **D10a-11** — Structural priors → soft directional guidance + extreme-flag floors (all axes); floor numbers anchor-validated, archetype-specific floors deferred. Grok-triangulated.

(Full text in `phase_10a_decisions.md` / `phase_10a_decisions_to_file_2026-06-05.md`.)

## 7. Next

Phase 10b promoted (`phase_10b_kickoff_brief.md`): 10b-A validator-gate integrity → 10b-B directional-priors implementation (anchor-validate floors) → 10b-2 transfer priors (now N=2 with SOS + TMNT) → data/calendar-gated items (10b-C multi-archetype §5, 10b-1 17lands). Calibration framework updated (`calibration_framework_2026-05-15.md` §0.4). Skill update spec for Anthony to apply (`oracle_project_skill_update_spec_2026-06-05.md`).
