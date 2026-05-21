# Phase 9 — Decision Gate Report

**Phase:** Phase 9 — LLM Profiler Viability Test
**Branch:** `phase-9-llm-profiler-viability`
**Date completed:** _(fill in after validator passes)_
**Brief:** `phase_9_llm_profiler_viability_brief.md`

---

## §1 Summary

Phase 9 tested whether an LLM set profiler can be used to automate SOS archetype identification, card tiering, and structural prior estimation to make new-set calibration commercially viable.

**Test design:** 220 unique SOS cards fed blind (no oracle project context) to frontier models. Output compared against The Oracle's Phase 8 calibration (6 anchor pools, 43 must_include cards, per-pool structural priors).

**Few-shot context:** Witherbloom Lifegain (BG) and Lorehold Flashback (RW) shown as worked examples. Blind test covers Silverquill Repartee (BW), Prismari Opus (UR), Quandrix Increment (GU).

---

## §2 Per-Model Accuracy Summary

_(Generated from phase_9_comparison_report.md after all runs complete)_

| Metric | claude-sonnet-4-6 | claude-opus-4-6 | Grok | Threshold (build) |
|---|---|---|---|---|
| Archetypes identified | /5 | /5 | /5 | ≥4/5 |
| Blind archetypes found | /3 | /3 | /3 | ≥3/3 |
| Color pairs correct | /5 | /5 | /5 | ≥4/5 |
| must_include recall (overall) | — | — | — | ≥60% |
| must_include recall (blind only) | — | — | — | ≥60% |
| Structural density error (avg) | — | — | — | ≤0.15 |
| Structural removal error (avg) | — | — | — | ≤1.0 |
| Training-data bias detected | Y/N | Y/N | Y/N | — |

---

## §3 Per-Model Edit-Pass Time

_(Filled in by Anthony after edit passes complete)_

| Model | Wall-clock time | Verdict tier |
|---|---|---|
| claude-sonnet-4-6 | _(Anthony fills in)_ | _(< 30min / 30-120min / 2-8hr / >8hr)_ |
| claude-opus-4-6 | _(Anthony fills in)_ | _(same)_ |
| Grok | _(Anthony fills in)_ | _(same)_ |

---

## §4 Failure Mode Clustering

_(Summary derived from phase_9_investigation.md §3f after runs + edit passes complete)_

### Category 1: Subtle synergies missed

_(Examples: lifegain payoffs without "lifegain" text; Infusion payoffs that require prior-turn setup)_

**Severity:** _(high/medium/low — determined after edit passes)_
**Frequency across models:** _(common / occasional / rare)_
**Addressable via prompt engineering?** _(yes/no/partial)_

### Category 2: Cross-archetype bridges over-fired

_(The Silverquill over-firing pattern: creatures with triggered abilities getting S-tier in too many archetypes)_

**Severity:** _(to be determined)_
**Frequency:** _(to be determined)_
**Addressable via prompt engineering?** _(The prompt explicitly addresses this — was it effective?)_

### Category 3: Anchor cards missed

_(Core archetype payoffs the profiler failed to nominate as must_include candidates)_

**Severity:** _(to be determined)_
**Frequency:** _(to be determined)_

### Category 4: Mechanic-novel cards

_(Cards with SOS keywords — Repartee, Opus, Infusion, Increment — that were misunderstood)_

**Severity:** _(to be determined)_

### Category 5: Tier confusion

_(S↔A is acceptable; S↔C is a calibration failure)_

**Worst-case tier errors found:** _(list examples)_

### Category 6: Structural prior accuracy

_(Were density/removal/curve estimates close to Phase 8 calibrated values?)_

### Category 7: Training-data bias

_(Did models appear to "know" SOS from training data rather than reasoning from card text?)_

**Signals:** _(exact oracle names used? tier matches community tier lists?)_

---

## §5 Best-Performing Model Assessment

**Best model:** _(fill in after comparison)_
**Rationale:** _(why this model performed best)_

**Decision-gate threshold assessment:**

| Criterion | Threshold | Best model result | PASS/FAIL |
|---|---|---|---|
| Archetype identification | ≥4/5 | | |
| Card-tier accuracy (S/A correct) | ≥70% | | |
| must_include recall | ≥60% | | |
| Edit-pass time | < 2 hours | | |
| Failure modes addressable | Prompt-engineerable | | |

---

## §6 Recommendation: Build / Iterate / Pivot

_(Anthony fills in final recommendation — AI tiebreaking prohibited per Rule 4)_

**Recommendation:** _(Build / Iterate / Pivot)_

**Rationale:**
_(3-5 sentences explaining the recommendation based on the data above)_

### If Build (Phase 10):
Key risks to address in Phase 10 brief:
- _(list identified failure modes that need prompt engineering fixes)_
- _(estimated edit-pass discipline needed)_
- _(plan for validating on a brand-new set to check generalization)_

### If Iterate (Phase 9.x):
Specific prompt improvements to try:
- _(list concrete prompt changes based on failure mode analysis)_

### If Pivot (Approach E):
- Update PROJECT_STATE.md and oracle-project SKILL.md
- Re-scope "What The Oracle Is" for slow-calibration use cases
- Consider Vision doc authoring

---

## §7 Friend-Group Review Status

_(Per brief §4: best-effort, non-blocking. If feedback arrives before merge, fold in here.)_

**Ask sent:** _(date, or "not yet sent")_
**Feedback received:** _(yes/no — if yes, summarize)_

---

## §8 Validator Gate Status

**Validator run date:** _(fill in)_
**Claims 1-6 result:** _(PASS / FAIL + details)_

Claims:
1. phase_9_investigation.md contains all required sections: _(PASS/FAIL)_
2. phase_9_comparison_report.md is quantified: _(PASS/FAIL)_
3. Edit-pass times recorded per model: _(PASS/FAIL — Anthony must fill in §3 above)_
4. Report ends with explicit recommendation: _(PASS/FAIL)_
5. No production code modified: _(PASS/FAIL)_
6. No anchor data modified: _(PASS/FAIL)_

**Overall:** _(PASS / FAIL)_

---

_This report is the final Phase 9 deliverable. Merge to master after validator PASS and Anthony's recommendation is recorded._
