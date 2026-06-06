# Phase 10b — Polish, Scale & Harden: Kickoff Brief

**Created:** 2026-06-05 (Cowork). **Promoted from:** `phase_10b_polish_and_scale_stub.md` (the four original parked items carry forward; detail there).
**Prerequisite:** ✅ Phase 10a complete — §5 PASS / Branch A (TMNT post-cutoff). Branch merge + `phase_10a_report.md` are the only closeout items ahead of this.
**Status:** Kickoff scope. Not yet decomposed into Code-executable sub-briefs; this brief sets priorities + sequencing. **Recommended model:** Opus 4.6 for the design/validation-heavy items (10b-A, 10b-C); Sonnet 4.6 acceptable for mechanical implementation.
**Discipline:** investigation-first per item; validator gate on every "passed/working" claim; Cowork owns scope, Code implements; Anthony tiebreaks.

---

## §0 What changed vs. the stub

Phase 10a's §5 surfaced three findings that are now **first-class 10b work**, ahead of the original four scale items. They are listed first (10b-A/B/C). The original four (17lands, transfer priors, confidence bands, edit-pass tooling) carry forward unchanged as 10b-1..4.

---

## §1 New first-class items (from 10a §5)

### 10b-A. Validator-gate integrity — "reported vs. actually-true" (HIGHEST PRIORITY)

**Why.** Phase 10a's §5 run reported **A6 PASS while the base_quality screen had never run** (no `*_screened.json` existed; raw output carried no annotations). The validator gate didn't catch it. This is the second instance — the A7 evidence JSONs were gitignored-not-committed on 2026-05-29 (audit finding F1). The acceptance scorecard is not self-policing: it accepts "a step was done" claims without verifying the committed artifact exists and matches.

**This is the highest-leverage 10b item** because every future per-set run's trustworthiness depends on it. A profiler that self-reports PASS on steps it skipped is worse than no gate.

**Scope sketch.** Harden `oracle-validator` (and/or a pre-merge check) to verify, for each acceptance criterion, that the *committed artifact* exists and substantiates the claim — not that a log line says PASS. Concretely: A6 → assert `*_screened.json` exists in the commit, has per-card `passes_base_quality_screen` + `base_quality_score`, and the raw profiler JSON is byte-identical (unmutated). Generalize the pattern: every Ax criterion names the artifact that proves it, and the validator checks the artifact, not the report. Add a "gitignored-but-required" check (the F1/A6 trap: artifacts in gitignored dirs must be force-added).

**Validator gate.** A deliberately-broken run (skip the screen) must be caught as FAIL by the hardened gate.

### 10b-B. Structural priors → directional guidance + extreme-flag floors (D10a-11)

**Why.** Decided 2026-06-05, Grok-triangulated. Hard structural targets fight pool reality and reasonable-player judgment (the TMNT WB case: 4.5 prior vs 3.0 deck was a defensible cut, not a miss). Extends Phase 8's unvalidated-targets lesson + the D3.1-A auto-rescope pattern.

**Scope sketch.**
- **Profiler prompt + Stage 3 LP:** treat removal/curve/density priors as directional weights, not hard constraints/penalties. `must_include` + `quality_sum` remain hard anchors.
- **Extreme-flag floors:** add per-axis flags that fire only on genuinely fragile/broken builds (not off-target ones). Adopt Grok's *shapes* (removal: floor ~1.5–2.0, lower for evasive/tempo; curve: flag ~10+ at one bucket or zero 2–4 CMC playables or adjacent-bucket ratio >3.5–4.0; creatures: flag <10 in non-control). **Anchor-validate the numbers** against the 6 SOS reference decks + TMNT 7-1 before locking — if any of Anthony's winning decks trips a floor, the floor is wrong (calibration-authority principle).
- **Archetype-specific floors DEFERRED** (e.g., control removal ~4+, tempo lighter). They depend on a reliable archetype-TYPE classifier, which the WB-Ninja-Sneak ambiguity showed is not yet solid. Revisit after type-classification is validated (couples to 10b-A-style verification).
- **Acceptance reframe:** the A3-style structural check moves from numeric ≤1.0 tolerance to "directionally reasonable + no extreme-flag." The extreme-flags are the objective/falsifiable backstop that keeps this from going fully subjective.

**Validator gate.** Re-run the 6 SOS anchors under relaxed (directional) priors; confirm `must_include` + `quality_sum` still hold and no anchor deck trips an extreme-flag (Grok's suggested validation step 2).

**Known limitation (Grok).** Floor *values* may need archetype-specific bumps in extreme-design sets (abundant cheap interaction, format-warping bombs). The directional priors generalize; the floor numbers may not be fully set-agnostic. Carry as a monitored risk, not a blocker.

### 10b-C. Multi-archetype §5 test design (fix F3, the N=1 spec defect)

**Why.** §5's A3 threshold ("≥3/4 archetypes within tolerance") is structurally incompatible with the single-reference-pool §5 design — one pool yields one evaluable archetype, so "3/4" is uncomputable. The TMNT §5 was therefore under-powered: positive but narrow (one archetype's structural prior validated). Future generalization tests need multiple archetype anchors.

**Scope sketch.** Redefine the §5 structural-prior check to either (a) test multiple archetypes from multiple high-confidence anchor pools, or (b) test the profiler's per-color-pair priors against an objective set-level removal count (not just one deck). **Data dependency:** option (a) needs ≥2 high-confidence anchors on a single post-cutoff set; Anthony currently has 1 on TMNT (the other two events were 1-2, low confidence) → may require new sealed volume. Couples to the transfer-prior work (10b-2) which also needs N≥2.

---

## §2 Original scale items (carry forward from the stub — detail in `phase_10b_polish_and_scale_stub.md`)

- **10b-1. 17lands ingestion** for Stage 1 `base_quality` priors (win-rate signal only). Prereq met (10a generalizes without it as a hard dep). Post-release refinement, not release-day.
- **10b-2. Transfer-prior loader (Approach G)** for Stage 3 LP coefficients. Needs **N≥2 calibrated sets** — TMNT is now the second calibrated set (post-10a), so the first real transfer data point may exist; confirm before building.
- **10b-3. Coarse confidence-band system** (emission + consumer). Still blocked on a real consumer (Mode A UI or edit-pass tooling). Note: per D10a-11, confidence bands should now also annotate the directional structural priors.
- **10b-4. Edit-pass tooling (CLI/GUI).** Design input = the TMNT §5 edit-pass observations (`phase_10a_section_5_a1_edit_pass_log.md`): 30-min pass, card-quality review was fast/strong, structural-prior review is where tooling would help most (it's where the silent miss lived).

---

## §3 Sequencing

1. **10b-A (validator-gate fix) first** — it gates the trustworthiness of everything downstream, and it's not data-blocked.
2. **10b-B (directional priors)** next — decided, Grok-triangulated, only needs the anchor-validation pass (data in hand: 6 SOS + TMNT 7-1).
3. **10b-2 (transfer priors)** now unblocked by N=2 (SOS + TMNT) — good candidate once 10b-B settles the coefficient treatment.
4. **10b-C (multi-archetype §5)** and **10b-1 (17lands)** are data/calendar-gated — schedule around Anthony's sealed events.
5. **10b-3 / 10b-4** follow once a consumer (Mode A or edit-pass tooling) firms.

This is likely **not a single phase** — 10b-A/B can proceed now; the data-gated items may split into 10c. Decide the split when decomposing into sub-briefs.

---

## §4 Open questions for decomposition time
- Does the validator-gate fix (10b-A) live in `oracle-validator` (subagent) or a separate pre-merge CI-style check, or both?
- For 10b-B: do the extreme-flags live in Stage 3 LP, in the profiler output, or both (profiler emits the prior + flag; LP consumes)?
- Is TMNT a clean enough second calibration to seed 10b-2 transfer priors, given its structural validation was N=1?
- Archetype-TYPE classifier validation (the 10b-B archetype-floor dependency) — its own mini-investigation, or folded into 10b-A's verification hardening?

---

**End of Phase 10b kickoff.**
