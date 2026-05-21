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

_(Filled in by Anthony after edit passes complete)_

| Model | Wall-clock time | Verdict tier |
|---|---|---|
| claude-sonnet-4-6 | N/A (timed out, no output) | N/A |
| claude-opus-4-6 | _(Anthony fills in)_ | _(< 30min / 30-120min / 2-8hr / >8hr)_ |
| Grok | _(Anthony fills in after run)_ | _(same)_ |

---

## §4 Failure Mode Clustering

_Derived from phase_9_investigation.md §3f._

### FM-1: must_include calibration mismatch (CRITICAL)

The profiler finds archetype-best cards, not pool-constrained must_include cards. Must-include is determined by what's available in a specific sealed pool, not by universal archetype strength. The profiler nominated cards that are excellent in the archetype generally but missed the utility players (Wander Off, Summoned Dromedary, Stand Up for Yourself) that became must_include because of pool composition.

**Evidence:** Prismari 0.0 recall (10 nominations, 0 matched Anthony's 7 GT cards). Silverquill 42.9%, Lorehold 42.9%.

**Severity:** Critical for replacing per-pool calibration. Acceptable if profiler output is treated as a 3x nomination list (not near-final decisions).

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
| Edit-pass time | < 2 hours | Anthony fills in | PENDING |
| Failure modes addressable | Prompt-engineerable | FM-2, FM-4: yes; FM-1, FM-3: partial | PARTIAL |

**Summary:** Opus 4.6 PASSES on archetype identification (5/5, all blind archetypes found) and structural density but FAILS on must_include recall (35.1% vs 60%). The must_include failure is the primary blocking gate. The Witherbloom 0.0 result was a harness artifact (D10); corrected to 16.7%. The Prismari 0.0 result is genuine — pool-availability mismatch. The question for §6 is whether 35.1% recall is a "build with adjusted expectations" result (treat nominations as a broad filter, ~3x count) or a "iterate before building" result.

---

## §6 Recommendation: Build / Iterate / Pivot

_(Anthony fills in final recommendation -- AI tiebreaking prohibited per Rule 4)_

**Recommendation:** _(Build / Iterate / Pivot)_

**Rationale:**
_(3-5 sentences explaining the recommendation based on the data above)_

**Framing for Anthony's decision:**

The viability question is not "does the profiler replace calibration?" -- it clearly does not (32.4% must_include recall). The question is "does the profiler accelerate calibration enough to make new-set support commercially viable?"

Key inputs:
- Archetype scaffolding (names, mechanics, mechanic summaries): EXCELLENT. Zero work needed.
- Card tier nominations as 3x filter: If Opus nominates ~10 candidates per archetype and Anthony picks from those, this could cut calibration scope significantly vs. reviewing all 220 cards.
- Structural priors: Density estimates are reasonable starting points; removal requires archetype-specific reasoning. Useful as a starting point, not final values.
- Sonnet 4.6 unusable at current prompt size: If Opus is required, runtime cost (~28 min per set) is a factor.

### If Build (Phase 10):
Key items for Phase 10 brief:
- Reframe must_include as "profiler nominates 3x candidates, Anthony picks from those" (not compare against GT directly)
- Add "SOS " prefix instruction to prompt (FM-2 fix)
- Add 3+ archetype justification requirement (FM-4 fix)
- Validate on Grok output to confirm Opus results generalize across model families
- Plan for testing on a brand-new (post-cutoff) set to measure true generalization vs. training recall

### If Iterate (Phase 9.x):
Prompt improvements to test:
1. Simplify prompt to enable Sonnet 4.6 usage (targeted 59-card subset or stripped few-shot)
2. Add "nominate 3x expected count" instruction for must_include
3. Add explicit win-condition reasoning step before structural priors
4. Test whether training-bias removal (asking model to reason only from card text) changes must_include accuracy

### If Pivot (Approach E):
- Update PROJECT_STATE.md and oracle-project SKILL.md
- Re-scope "What The Oracle Is" for slow-calibration use cases
- Consider Vision doc authoring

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
