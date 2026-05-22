# Phase 10 — Brief Drafting Session Kickoff Context

**Created:** 2026-05-21 (end of Phase 9 closure session)
**Purpose:** Orient a fresh Cowork session to draft the Phase 10 brief.
**This is NOT the Phase 10 brief itself.** This is a carryover document — read this + `SKILL.md` (loaded) + `PROJECT_STATE.md` to get up to speed, then draft `phase_10_*_brief.md`.

---

## Session purpose (single objective)

Draft the Phase 10 brief. Cowork-Chat-role work. Anthony reviews, Grok consult optional on framework-level questions. After Anthony approves and commits, hand to Claude Code for execution.

Do NOT execute Phase 10 in this session. The brief is the artifact; execution is a future Claude Code task.

---

## Why we are at Phase 10

Phase 9 (LLM Profiler Viability Test) closed 2026-05-21 at merge `42fd62d`. Outcome: **Build.** Anthony's 20-minute Opus edit pass was decisively inside the <30 min Build threshold. Phase 10 operationalizes the per-set calibration workflow that Phase 9 validated.

Two principles locked at Phase 9 close that shape Phase 10:

1. **Three-filter architecture:** LLM profiler nominates → Stage 1 base_quality screens (objective floor) → light human edit pass refines (subjective marginal calls). This is the central architectural commitment for Phase 10. The base_quality screen is the "regression to mediocre" mitigation.

2. **must_include subjectivity philosophy:** Anthony's pool-specific must_include selections are one defensible opinion among several, not epistemically privileged. The success metric is **edit-pass-time-to-ship-ready**, not **recall against Phase 6.5 GT**.

---

## Phase 10 scope items (from Phase 9 §6)

Listed roughly by "structural importance to the per-set workflow." Cowork should propose which are MUST for Phase 10 v1 vs. SHOULD-defer-to-10b during brief drafting.

1. **LLM profiler infrastructure** — production-grade. Schema emission directly into a `stage3_anchor_pools.json`-compatible format. Opus 4.6 is the cost/latency baseline (~28 min/run for 220-card set). MUST.

2. **Stage 1 `base_quality` screen** as objective floor between profiler nomination and ship-ready output. Cards below threshold are dropped from must_include candidates regardless of profiler's tier assignment. MUST — this is the "regression to mediocre" mitigation.

3. **Edit-pass tooling** — make the human edit pass cheap and reproducible. Probably a CLI that diffs profiler output vs. previous-pass state, surfaces low_confidence_flags, allows tier overrides. SHOULD; could ship as bare-bones initially and refine.

4. **17lands ingestion** for Stage 1 `base_quality` priors. Card win-rate data only — Anthony confirmed 17lands archetype tagging is not used. SHOULD; depends on 17lands API/export availability and ingestion-cost analysis.

5. **Transfer-prior loader** for Stage 3 LP coefficients (Approach G). New-set defaults inherit Phase 8 values; deltas computed from set-feature analysis. Mechanical-adjacency check required before applying transfer. SHOULD; complexity-bounded but real.

6. **Coarse confidence-band system** — low/medium/high per output. Phase 10 implements emission; UI consumption is Mode A future work. SHOULD; minimal viable version is a string field.

7. **Low-confidence flagging discipline** — Grok's identified mitigation for cascading-miscalibration risk. Profiler outputs `low_confidence_flags` that force human review during edit pass. MUST — this is the safety valve.

8. **Production model cost analysis** — Opus ~28 min/run; what does this mean for cadence (per release? per major patch?), API spend, latency to ship. MUST as analysis, optional as scope-affecting decision.

9. **Set-feature-based prompt engineering for known weak spots** (Phase 9 Prismari removal error 2.0). Color-pair-specific removal-density priors in the profiler prompt. SHOULD; concrete improvement target.

10. **Generalization validation** — test profiler against a NON-SOS set during Phase 10. SOS-as-test-case had training-data bias risk (Grok-flagged). MUST for Phase 10 closure — without this we don't know if the workflow actually generalizes.

---

## Locked decisions to carry into the brief

These were decided during the scalability triangulation (per `per_set_scalability_grok_review_request_2026-05-14.md` cycle) and Phase 9. Do not re-litigate during brief drafting unless new information surfaces.

- **Wall-clock target.** Day-3 70% primary; day-1 stretch. Quality > speed.
- **Validation surface.** Anthony personal use first; 3-4 MTG-experienced friends as project-wide review board (NOT per-release validation channel).
- **Scope.** LLM-driven set profiling is the central commitment. Approach E (narrower product scope) is fallback only — not invoked given Phase 9 Build outcome.
- **Community data.** 17lands win-rate-per-card ONLY. No MTGGoldfish/MTGO ingestion. Routes to Stage 1 `base_quality` adjustments (Stage 1, NOT Stage 2 — the earlier #7 mixup was clarified).
- **Profiler output format.** Direct schema emission close to `stage3_anchor_pools.json`, with human edit pass.
- **Structural ceiling tolerance.** Auto-rescope with flag (matches Phase 8 D3.1-A pattern).
- **Confidence bands.** Coarse — low/medium/high. No granular percentages.
- **Production model.** Opus 4.6 baseline. Sonnet timed out in Phase 9 (D9). Gemini/GPT explicitly excluded earlier in scalability triangulation.

---

## Phase 9 known gaps Phase 10 MUST address

These are the carryover risks/concerns flagged in Phase 9 outcomes.

1. **Cascading miscalibration risk for genuinely-novel sets** (Grok's headline risk). SOS-as-test-case may have had training-data bias (frontier models knew SOS). Phase 10 acceptance criteria must include a validation test against a brand-new set to confirm generalization.

2. **Prismari-style removal-density mis-estimation.** Profiler over-estimated UR removal needs in Phase 9. UR is historically removal-light; the prompt may need color-pair-specific removal-density priors.

3. **Sonnet 4.6 timeout on 220-card output (D9).** Production architecture must use Opus or larger-context models. Phase 10 cost analysis should explicitly cover this.

4. **SOS-as-test-case bias warning.** Phase 9 §6 acceptance for Build was based on SOS data; Phase 10 must not over-anchor on SOS specifics in prompt engineering. Color-pair priors, mechanic-density expectations, etc. should be set-agnostic where possible.

---

## Suggested brief structure (proposal — adapt as needed)

Investigation-first discipline applies — Phase 10 has implementation pieces, but also has empirical investigation embedded (e.g., 17lands data shape analysis, generalization validation).

Proposed sections (Cowork-Chat-role adapts):

- **§1 Context** — Phase 9 outcome, three-filter principle, philosophy shift.
- **§2 Goal** — Concrete success criteria for Phase 10. Bounded numeric where possible.
- **§3 Investigation phase** — What we don't know that must be measured before building. Examples:
  - 17lands data shape, schedule, ingestion-cost analysis
  - Opus production-runtime characteristics under various input sizes
  - Set-similarity heuristic design for transfer-prior loader
  - Brand-new-set selection for generalization validation
- **§4 Implementation chunks** — Each scope item becomes a §4.x subsection with prerequisites, deliverables, validator claims. Order by dependency.
- **§5 Combined integration / acceptance** — End-to-end test on a real new set within Phase 10 scope. This is the generalization validation.
- **§6 Files touched / produced.**
- **§7 Decision log** — Locked decisions repeated here for audit + space for new D entries during execution.
- **§8 Validator claims** — Specific, bounded, audit-trail-friendly per project convention.
- **§9 Out of scope.**
- **§10 Risks** — Cascading miscalibration leads; cost / latency for production; SOS-bias mitigation; etc.
- **§11 Worktree / merge workflow.**
- **§12 Post-phase SKILL update.**

If Phase 10 ends up too large for a single phase, propose Phase 10a / Phase 10b split in §2. Reasonable split lines: 10a = profiler infrastructure + base_quality screen + low-confidence discipline + generalization test (the structural "does it work" set); 10b = 17lands + transfer priors + confidence bands + Mode A integration (the "make it polished" set).

---

## Questions Cowork-Chat-role should resolve during drafting

These are decision points the brief drafting will surface. Cowork drafts a recommendation; Anthony approves/modifies; Grok consult optional on the framework-level ones.

1. **Phase 10 vs Phase 10a/10b split.** If 10 is too big for a single phase, what's the cleanest split? My initial lean above is "structural vs polish," but worth pushing.

2. **Stage 1 `base_quality` screen integration shape.** Where in the pipeline does the screen sit? Does it modify the profiler's output JSON in-place, produce a parallel "screened" file, or annotate cards with `passes_base_quality_screen: bool`? Affects downstream tooling.

3. **Generalization validation set selection.** Which non-SOS set to test against? Needs to be a set Anthony hasn't fully calibrated (to avoid training-data leak between Anthony's plays and the test). Frontier models may still have training data on any released set — this is unavoidable for a public-set test. Best mitigation: use a brand-new set as close to release as possible (Anthony's recent sealed events?), or accept the bias and document.

4. **Edit-pass tooling form factor.** CLI tool? Web UI? Spreadsheet-like? Anthony's 20-minute pass was likely just text-editing JSON. Investing in tooling here may save time long-term but has its own cost.

5. **17lands ingestion cadence.** Pull once per set vs. weekly refresh as data flows in? Implications for "confidence band updates over time."

6. **Transfer-prior set-similarity heuristic.** What features define "mechanically adjacent"? Phase 8 vs. next-set comparison — what attributes drive the priors-transferable-vs-cold-start decision?

---

## Out of scope for the brief

The brief should explicitly NOT include:

- Phase 11+ planning (Mode A orchestrator, Stage 4/5 work, Vision doc).
- Stage 2 Silverquill over-firing fix (separate ~1 session brief; queued).
- `role_coverage_bonus` implementation (Stage 3 v1.1).
- Friend-group structured feedback collection process (they're a project-wide review board, not a per-release channel).
- Re-litigating any locked decision from the "Locked decisions" section above unless new information surfaces.
- Mode A UI design (Phase 10 emits confidence bands; UI consumption is later).

---

## First action for the new Cowork session

1. **Acknowledge state** — read this file, `SKILL.md` (loaded), `PROJECT_STATE.md`. Confirm master is at `42fd62d` (last Phase 9 merge; commit hash for the corrected.json addition may be later — check with PowerShell if precision matters).
2. **Propose Phase 10 scope structure** before drafting the full brief. Push back on the "Phase 10 vs 10a/10b" question explicitly. Surface anything in this kickoff context that looks wrong.
3. **Once scope is locked**, draft the brief in the project root as `phase_10_*_brief.md`. Filename to be decided based on scope (e.g., `phase_10_profiler_production_brief.md` if 10a only, `phase_10_per_set_workflow_brief.md` if full scope).

---

## Reference paths

- `phase_9_llm_profiler_viability_brief.md` — Phase 9 brief (good template structure)
- `phase_9_report.md` — Phase 9 outcome, §6 Build recommendation
- `phase_9_decisions.md` — D9-D11 carryover context
- `phase_9_comparison_report.md` — numeric data Phase 10 should improve on
- `phase_9_investigation.md` §3f — failure modes Phase 10 should address
- `phase_9_profiler_prompt.md` — Phase 9 prompt; Phase 10 production version evolves from here
- `phase_9_profiler_outputs/claude_opus_4_6_sos_20260521T163320Z - CORRECTED.json` — Anthony's 20-min edit-pass output; Phase 10's "human edit pass" tool should produce something analogous
- `phase_9_comparison_harness.py` — alias resolution patterns; Phase 10 must inherit the audit-driven fix discipline
- `ai_tool_governance.md` — discipline reference
- `calibration_framework_2026-05-15.md` — four-axis framework still applies to Stage 3 LP

---

**End of kickoff context.**
