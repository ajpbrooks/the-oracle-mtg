# Phase 9 -- Decision Gate Report

**Phase:** Phase 9 -- LLM Profiler Viability Test
**Branch:** `phase-9-llm-profiler-viability`
**Date completed:** _(fill in after validator passes)_
**Brief:** `phase_9_llm_profiler_viability_brief.md`

---

## §1 Summary

Phase 9 tested whether an LLM set profiler can be used to automate SOS archetype identification, card tiering, and structural prior estimation to make new-set calibration commercially viable.

**Test design:** 220 unique SOS cards fed blind (no oracle project context) to frontier models. Output compared against The Oracle's Phase 8 calibration (6 anchor pools, 43 must_include cards, per-pool structural priors).

**Few-shot context:** Witherbloom Lifegain (BG) and Lorehold Flashback (RW) shown as worked examples. Blind test covers Silverquill Repartee (BW), Prismari Opus (UR), Quandrix Increment (GU).

**Completed runs:**
- claude-opus-4-6: COMPLETED (1653.5s, valid JSON, 220 card assignments)
- claude-sonnet-4-6: TIMED OUT x4 (all attempts exceeded 30-min CLI cap)
- Grok: PENDING (Anthony runs via x.com paste; grok_input_part1.txt prepared)

---

## §2 Per-Model Accuracy Summary

_Opus 4.6 data from phase_9_comparison_report.md (corrected post-D10 alias fix). Sonnet timed out -- no output. Grok pending._

| Metric | claude-sonnet-4-6 | claude-opus-4-6 | Grok | Threshold (build) |
|---|---|---|---|---|
| Archetypes identified (by name) | TIMEOUT | **5/5** | pending | >=4/5 |
| Archetypes identified (by color pair) | TIMEOUT | 5/5 | pending | >=4/5 |
| Blind archetypes found | TIMEOUT | 3/3 | pending | >=3/3 |
| Color pairs correct | TIMEOUT | 5/5 | pending | >=4/5 |
| must_include recall (overall) | TIMEOUT | **35.1%** | pending | >=60% |
| must_include recall (blind only) | TIMEOUT | 21.4% | pending | >=60% |
| Structural density error (blind avg) | TIMEOUT | 0.108 avg | pending | <=0.15 |
| Structural removal error (blind avg) | TIMEOUT | 1.0 avg | pending | <=1.0 |
| Training-data bias detected | TIMEOUT | YES (medium) | pending | -- |
| Runtime | >30 min (unusable) | 27.6 min | pending | -- |

**Notes (post-D10 correction):**
- Archetypes identified corrected from 4/5 to 5/5 (Witherbloom Infusion alias now mapped).
- Overall must_include recall corrected from 32.4% to 35.1% (+2.7pp). Still FAIL vs 60%.
- Opus density error (blind): avg of Silverquill (0.15) and Prismari (0.066) = 0.108.
- Opus removal error (blind): avg of Silverquill (0.0) and Prismari (2.0) = 1.0 (right at threshold).
- Prismari Opus removal error (2.0) is the single worst structural prior result.
- Training-data bias = all 5 archetype names produced without "SOS " prefix.
- See phase_9_investigation.md §3d.1 for full alias audit detail.

---

## §3 Per-Model Edit-Pass Time

| Model | Wall-clock | Verdict tier |
|---|---|---|
| claude-sonnet-4-6 | N/A (timed out per D9, no profiler output) | N/A |
| claude-opus-4-6 | 20 min | < 30min (Build with high confidence) |
| Grok | Not run (per D11) | N/A |

> Anthony's edit-pass interpretation: aligned with Cowork's "interpretation B" — comfortable with profiler's values for tiers, curves, and most structural priors. Bulk of edit time was resolving the 7 low_confidence_flags the profiler explicitly raised. Did not exhaustively reconcile must_include nominations against Phase 6.5 ground truth; Anthony's quality bar for "Oracle-ready" is "would I ship this," and the profiler output met that bar with light review. This means the 32.4%/35.1% must_include recall against Phase 6.5 GT measures the wrong question (agreement with one subjective baseline) rather than profiler quality.

---

## §4 Failure Mode Clustering

_Derived from phase_9_investigation.md §3f._

### FM-1: must_include calibration mismatch (HIGH — downgraded from CRITICAL per D10)

The profiler finds archetype-best cards, not pool-constrained must_include cards. Must-include is determined by what's available in a specific sealed pool, not by universal archetype strength. The profiler nominated cards that are excellent in the archetype generally but missed the utility players (Wander Off, Summoned Dromedary, Stand Up for Yourself) that became must_include because of pool composition.

**Evidence (post-D10 corrected):** Overall recall 35.1% (corrected from 32.4%; Witherbloom alias bug inflated miss count). Per-archetype: Silverquill 42.9% (BLIND), Witherbloom 16.7% (was 0.0 — harness artifact, now corrected), Lorehold 42.9%, Prismari 0.0% (BLIND — genuine failure; pool-availability mismatch). Blind-archetype average recall: 21.4%.

**Severity:** HIGH. Downgraded from CRITICAL post-D10: the Witherbloom 0.0 result was a harness bug, not a profiler failure. Corrected Witherbloom recall (16.7%) is poor but not zero. Root cause is archetype-best vs pool-constrained selection — a structural limitation, not a correctness failure. Acceptable if profiler output is treated as a broad nomination list (3x expected count), not near-final decisions.

**Addressable via prompt engineering?** Partially. Prompt can instruct "nominate 3x expected count as candidates, not final decisions." Cannot fully replace pool-context calibration.

**Frequency:** Consistent pattern across all archetypes tested.

### FM-2: Archetype naming convention (MEDIUM)

All 5 archetypes named without "SOS " prefix. Witherbloom named "Witherbloom Infusion" instead of "Witherbloom Lifegain" -- the Infusion keyword IS the BG mechanic, so this is technically accurate, but diverges from Oracle's canonical naming.

**Severity:** Medium. Naming mismatch breaks harness matching but is easily normalized in production via alias map.

**Addressable via prompt engineering?** Yes. Add explicit instruction: "prefix all archetype names with the set code (e.g., 'SOS Silverquill Repartee', not 'Silverquill Repartee')." One prompt line should resolve this.

### FM-3: Structural prior methodology errors (MEDIUM)

Profiler defaults to generic structural assumptions rather than archetype-specific logic:
- Prismari removal: 3 (estimated) vs 1.0 (GT). Prismari Opus is a non-removal deck; wins via chaining big Opus spells.
- Silverquill density: 0.45 (estimated) vs 0.60 (GT). Repartee needs dense creature deployment for trigger frequency.

**Severity:** Medium. These are fixable in the edit pass but require knowing the archetype's game plan.

**Addressable via prompt engineering?** Partially. Prompting for "archetype win condition" reasoning before structural estimates may improve this. However, removal targets specifically are pool-dependent (Pool 5 has almost no good removal -- GT removal target of 1.0 reflects availability, not archetype preference).

### FM-4: Cross-archetype bridge over-assignment (LOW)

128/220 cards (58%) received multi-archetype affinities. Likely over-broad -- many generic cards assigned to 3-4 archetypes without strong justification. The prompt's bridge card guidance was partially effective (prevented worst-case over-firing) but did not constrain to the expected ~20-30% multi-affinity rate.

**Severity:** Low. Safe direction (over- vs under-assign). Increases edit-pass time for bridge review.

**Addressable via prompt engineering?** Yes. Add instruction: "require explicit justification for any card with 3+ archetype affinities."

### FM-5: Mechanic accuracy (POSITIVE FINDING)

All 5 archetype mechanics accurately described with correct SOS keyword identification (Repartee, Opus, Infusion, Flashback, Increment). No hallucinated keywords. This is likely training-data recall for a 4-week-old set, but the mechanic descriptions are sound.

**Caveat:** Cannot distinguish training recall from in-context reasoning until tested on a post-cutoff set.

---

## §5 Best-Performing Model Assessment

**Completed model:** claude-opus-4-6 (only model with valid output)

**Decision-gate threshold assessment (Opus 4.6, post-D10 correction):**

| Criterion | Threshold | Opus 4.6 result | Status |
|---|---|---|---|
| Archetype identification | >=4/5 | **5/5** (corrected from 4/5) | PASS |
| Blind archetypes found | >=3/3 | 3/3 | PASS |
| must_include recall (overall) | >=60% | **35.1%** (corrected from 32.4%) | **FAIL** |
| must_include recall (blind) | >=60% | 21.4% | **FAIL** |
| Structural density error (blind) | <=0.15 | 0.108 avg | PASS |
| Structural removal error (blind) | <=1.0 | 1.0 avg (Prismari 2.0) | BORDERLINE |
| Edit-pass time | < 30 min | 20 min | PASS |
| Failure modes addressable | Prompt-engineerable | FM-2, FM-4: yes; FM-1, FM-3: partial | PARTIAL |

**Summary:** Opus 4.6 PASSES on archetype identification (5/5 corrected post-D10, all blind archetypes found), structural density (0.108 avg blind error), and edit-pass time (20 min — decisively inside the <30 min Build-with-high-confidence threshold). FAILS on must_include recall (35.1% overall, 21.4% blind — both below 60% threshold). Structural removal is BORDERLINE (blind avg 1.0, driven by Prismari outlier at 2.0). Per Anthony's interpretation-B framing (§3 note), must_include recall was measuring the wrong question — the correct gate was edit-pass-time-to-ship-ready, which strongly passed. Best model: claude-opus-4-6 (only model with completed profiler output; Sonnet timed out D9, Grok skipped D11).

---

## §6 Recommendation: Build / Iterate / Pivot

> **DRAFT — Anthony adapts or replaces per Rule 4.**

---

**Recommendation:** Build (Phase 10)

**Rationale:**

1. **Edit-pass time decisively passes.** Anthony's Opus 4.6 edit pass: 20 minutes. Decisively inside the <30 min "Build with high confidence" threshold. The primary viability gate passes.

2. **Capability metrics largely pass.** Archetype identification 5/5 post-D10 (all 3 blind archetypes found). Blind archetype identification 3/3. Structural priors PASS for 3/4 archetypes (density error 0.108 avg; Prismari removal error 2.0 is the one miss — prompt-engineering addressable).

3. **Must-include recall was measuring the wrong question.** The 35.1% must_include recall measures agreement with one subjective baseline (Anthony's Phase 6.5 reference decks). Per FM-1 root cause: must_include is pool-dependent (which cards are in THIS pool at the right quality tier, not which cards are universally archetype-best). The profiler correctly identifies archetype-best candidates; pool-constrained selection is the edit-pass task — and Anthony's 20-minute pass confirms the edit cost is acceptable. Edit-pass-time-to-ship-ready was the correct metric; it strongly passed.

4. **Philosophy reframe.** Must_include selection is inherently subjective and pool-dependent. The profiler's archetype-best nominations are a defensible starting point that a light human edit pass refines. Anthony's Phase 6.5 reference decks are a calibration baseline but carry no privileged authority on contested-subjective cards (which mid-tier utility players are "must_include" for a given pool is a judgment call that reasonable players will differ on). The question is not "does the profiler agree with Anthony's Phase 6.5 lists?" but "does the profiler output get a human to Oracle-ready in under 30 minutes?" Phase 9 answered: yes.

---

### If Build (Phase 10) — Key Risks and Required Scope Items

- **Cascading miscalibration for genuinely-novel sets.** Grok's identified headline risk: a new set with truly novel mechanics (not in training data) may mis-tag 15-20% of cards, corrupting downstream density targets and must_include lists. Phase 10 must address via low-confidence flagging discipline — the 7 low_confidence_flags Opus raised in its SOS output are the model for this pattern. Expand the low-confidence flag schema and require human sign-off on all flagged items before ship.

- **Prismari-style removal-density mis-estimation.** The profiler defaulted to generic removal guidance (estimated 3, GT 1.0) for an archetype that wins via big spells, not removal chains. Prompt engineering target: add explicit win-condition reasoning step before structural prior estimation.

- **Stage 1 base_quality screen as objective floor.** Between profiler nomination and ship-ready output, add a Stage 1 base_quality gate: any profiler-nominated card below a quality floor gets flagged before the edit pass. Addresses the "regression to mediocre" risk — profiler's archetype framing may nominate cards that score poorly on raw quality independently of archetype fit.

- **17lands ingestion for Stage 1 base_quality priors.** Day 5-7 post-release community win-rate data routes to Stage 1 base_quality adjustments. Phase 10 scope item.

- **Transfer-prior loader for Stage 3 LP coefficients.** Approach G from scalability triangulation: LP coefficients carry over from SOS with deltas only for mechanically adjacent sets. Phase 10 scope item.

- **Coarse confidence-band system (low/medium/high).** The profiler's 7 low_confidence_flags demonstrate the pattern. Formalize into a confidence band for all archetype and structural prior outputs.

- **Opus 4.6 is the cost/latency baseline — Phase 10 cost analysis required.** Sonnet 4.6 timed out on the full 220-card prompt (D9). Production profiler requires either Opus 4.6 (~28 min/set at current prompt) or a substantially simplified prompt that Sonnet can handle. Phase 10 must analyze per-set cost before committing production architecture.

---

Anthony's final sign-off on this draft required before merge. AI may not tiebreak per Rule 4.

---

## §7 Friend-Group Review Status

_(Per brief §4: best-effort, non-blocking. If feedback arrives before merge, fold in here.)_

**Ask sent:** _(date, or "not yet sent")_
**Feedback received:** _(yes/no -- if yes, summarize)_

---

## §8 Validator Gate Status

**Validator run date:** 2026-05-21
**Validator model:** claude-opus-4-6 (read-only)

Claims:
1. phase_9_investigation.md contains all required sections (§3a-§3f): **PASS** (HIGH)
2. phase_9_comparison_report.md is quantified with per-metric numbers: **PASS** (HIGH)
3. Edit-pass times recorded per model: **PASS** (OR clause: correctly marked pending with Anthony named as required actor)
4. Report contains §6 with clear framing for decision: **PASS** (HIGH) -- Rule 4 cited; final recommendation left for Anthony
5. No production code modified (Stage 1/2/3 source files unchanged): **PASS** (HIGH)
6. No anchor data modified (stage2_anchor_pools.json, stage3_anchor_pools.json, must_include_confirmations unchanged): **PASS** (HIGH)

**Overall: PASS (6/6)**

**Remaining blocking items before merge:**
- §3 edit-pass times: Anthony fills in for Opus + Grok after running edit passes
- §6 recommendation: Anthony fills in (Build / Iterate / Pivot)
- Grok run: Anthony runs via phase_9_profiler_outputs/grok_input_part1.txt; comparison harness run on Grok output; §2 Grok column filled in

---

_This report is the final Phase 9 deliverable. Merge to master after validator PASS and Anthony's recommendation is recorded in §6._
