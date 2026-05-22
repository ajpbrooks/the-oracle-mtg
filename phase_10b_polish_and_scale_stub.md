# Phase 10b — Polish and Scale (Parking-Lot Stub)

**Created:** 2026-05-22 (alongside `phase_10a_profiler_production_brief.md`)
**Status:** Parking lot. Not yet a full brief. Promoted to full brief only after 10a PASSes.
**Prerequisite:** Phase 10a complete and merged. If 10a fails after the corrective cap, this stub is shelved pending the workflow-viability escalation outcome.

This document parks four scope items deferred from Phase 9 §6 / Phase 10 kickoff context. Each item gets a paragraph of rationale, prerequisite, and a one-sentence sketch of what a full brief would cover. The point is to capture the scope decision so it doesn't drift back into 10a or evaporate from project memory — not to design the work in detail. Detail comes when 10b is promoted to a full brief.

---

## 10b-1. 17lands ingestion for Stage 1 `base_quality` priors

**Why deferred from 10a.** 17lands data accumulates over weeks after a set's release. A day-3-after-release per-set workflow has to ship without it. Wiring 17lands ingest into 10a would either (a) force the workflow to wait for community data before it could be useful, defeating the day-3 target, or (b) leave a code path that is dead on arrival for the first weeks of a set's life.

**Prerequisite.** 10a generalization test PASSed; we know the workflow generalizes without 17lands as a hard dependency. Confirms the question "what does 17lands add?" is "post-release refinement," not "release-day necessity."

**Scope sketch for the full brief.** Pull mechanism (API vs. exports), refresh cadence (recommend per-set weekly during the first 4-6 weeks), schema for the ingest artifact, integration shape into `card_quality_scorer.py` as a prior on `base_quality` rather than a override. Use of 17lands data restricted to win-rate-per-card (per Anthony's domain knowledge that 17lands archetype tagging is not trustworthy). Validator gate: ingest produces a versioned snapshot per set; Stage 1 reads the snapshot if present, falls back to the no-17lands path if absent.

**Open questions for full-brief drafting time.** Snapshot format and storage location; how Stage 1 mixes 17lands prior with rule-based score (multiplicative? additive with weight?); whether 17lands data updates over a set's life cycle re-fire any acceptance criteria checks.

---

## 10b-2. Transfer-prior loader for Stage 3 LP coefficients (Approach G)

**Why deferred from 10a.** Transfer priors derive from set-feature deltas between **calibrated sets**. With only SOS calibrated post-Phase 8 (N=1), there's no source set to transfer **from** in any meaningful way. Implementing the loader now would mean hand-coding a delta function with no empirical grounding — the Phase 8 anti-pattern of unvalidated structural targets, just relocated to a different layer.

**Prerequisite.** N≥2 sets fully calibrated via the 10a workflow. The second set's calibration (driven by the 10a-validated workflow) generates the first real transfer data point: which Stage 3 LP coefficients drifted between sets, by how much, and what set features predicted the drift.

**Scope sketch for the full brief.** Set-feature extraction (color-pair removal density, average CMC, density of payoff cards per archetype, etc.); similarity heuristic between sets; threshold above which transfer is applied vs. cold-start re-calibration triggers; storage format for per-set LP coefficient deltas; integration into `stage3_lp.py` as a coefficient-loading shim that resolves "use SOS baseline + delta_for(set)" at run time.

**Open questions for full-brief drafting time.** What set-feature attributes drive coefficient drift (this is empirical — won't know until N=2); whether "mechanically adjacent" is a binary classification or a continuous similarity score; cold-start behavior when no transfer is applicable.

---

## 10b-3. Coarse confidence-band system (emission + consumer)

**Why deferred from 10a.** Phase 9 locked "coarse low/medium/high confidence bands per output" as a strategic decision. But Phase 10a has no downstream consumer for a band beyond what `low_confidence_flags` already provides for the human edit pass. Mode A UI — the natural consumer for a structured confidence-band signal — is future work. Emitting the band into JSON with no consumer is write-only field.

**Prerequisite.** Either (a) Mode A orchestrator design has progressed to the point where the UI will consume confidence bands (which is itself blocked on 10a + 10b-1 + 10b-2 producing a working per-set workflow), or (b) a separate consumer surfaces (e.g., a per-archetype confidence summary in the human edit-pass tooling from 10b-4).

**Scope sketch for the full brief.** Schema extension for `confidence: low|medium|high` at the per-archetype and per-card-tier-assignment levels; rules for the model to self-emit confidence (e.g., low if profiler had to choose between two roughly-equal archetypes for a card); downstream consumer wiring; UI rendering rules in Mode A (color coding, sorting by confidence, etc.).

**Open questions for full-brief drafting time.** Whether confidence bands should also annotate structural priors (probably yes), how the band system relates to `low_confidence_flags` (band is per-item assessment; flags are noteworthy items needing edit-pass attention), whether the band's three values are sufficient or if we need a fourth ("uncertain — needs domain consult").

---

## 10b-4. Edit-pass tooling (CLI / GUI)

**Why deferred from 10a.** Anthony's 20-minute Phase 9 edit pass was direct JSON text editing. We don't know what subset of edits is common, what kinds of mistakes the editor wants to surface, or whether common-pattern tooling delivers meaningful time savings. Building tooling before the ethnography is premature optimization.

**Prerequisite.** 10a §5 generalization test completed. During the §5 edit pass, Anthony captures observation notes on what kinds of edits the workflow required, what kinds of profiler nominations were obviously wrong vs. genuinely subjective edge cases, and what tooling affordances would have saved time. Those notes become the design input for 10b-4.

**Scope sketch for the full brief.** Form factor decision (CLI with structured editing commands? web UI with side-by-side diff? spreadsheet-like grid? something integrated into the screened JSON workflow?). Core operations identified from ethnography (likely candidates: tier-override, must_include add/remove, archetype-affinity edit, low-confidence-flag resolution). Diff-from-previous-pass surface for re-profiling cycles. Validator gate: tooling reads + writes the same JSON schema as 10a's profiler output, no schema drift.

**Open questions for full-brief drafting time.** Whether the tooling should also surface 17lands data (if 10b-1 has landed by then) and `base_quality` screen annotations during the edit pass; whether to versionize edits with audit trail; whether multiple editors are ever a real use case (probably no for personal use; maybe yes if friend-group review board becomes more structured).

---

## Promotion path

Phase 10b is promoted to a full brief when:
1. Phase 10a is merged with PASS verdict, and
2. Anthony decides to invest in the polish-and-scale layer rather than (a) pivot to Mode A orchestrator design, (b) tackle queued items like Stage 2 Silverquill fix or Stage 3 `role_coverage_bonus`, or (c) take a different priority direction surfaced by 10a results.

The four items above are not necessarily a single phase. Some could split into 10b / 10c / etc. if their dependencies don't line up (e.g., 10b-2 transfer priors needs N=2 calibrated sets, which is a calendar dependency on Anthony's sealed-event schedule with a non-SOS set). The full brief drafting at promotion time will decide the split.

---

**End of stub.**
