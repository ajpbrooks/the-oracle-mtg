# The Oracle — Project State

**Last updated:** 2026-05-21 (post-Phase 9 merge at `42fd62d`)
**Updated by:** Cowork (role: project management)
**Update cadence:** end of each phase merge + when active briefs change

This is the thin living document referenced by `ai_tool_governance.md` Rule 3. When starting a Chat session for idea vetting or a Grok session for domain validation, paste this file as first context.

---

## In flight

**Phase 10 brief drafting.** Phase 9 outcome was Build. Phase 10 is the production-architecture phase that operationalizes the LLM profiler workflow for new sets. Scope items (per Phase 9 §6): LLM profiler infrastructure + Stage 1 base_quality screen + 17lands ingestion (Stage 1 priors) + transfer-prior loader (Stage 3 LP coefficients) + coarse confidence-band system + low-confidence flagging discipline + production model cost analysis (Opus baseline = 28 min/run; Sonnet timed out per D9; Grok skipped per D11). Cowork drafts; Anthony reviews; Grok consult optional on framework-level questions.

## Active briefs

None executing. Phase 9 merged 2026-05-21 at `42fd62d`. Phase 10 brief is in design, not yet committed.

## Recent decisions (last ~30 days)

| Date | Decision | Source |
|---|---|---|
| 2026-05-21 | Phase 9 merged at `42fd62d`. Outcome: **Build (Phase 10).** Opus 4.6 profiler edit-pass time = 20 min (decisively inside <30 min Build threshold). Archetype ID 5/5; structural priors PASS 3/4. must_include recall 35.1% reframed as measuring wrong question (pool-constrained subjectivity per Anthony). | Phase 9 §6 + validator gate |
| 2026-05-21 | Philosophy shift on must_include subjectivity: Anthony's pool-specific must_include selections are one defensible opinion among several, not epistemically privileged over LLM archetype-best nominations. Phase 10 architecture: LLM profiler nominates → Stage 1 base_quality screens (objective floor) → light human edit pass refines (subjective marginal calls). | Anthony (chat) |
| 2026-05-21 | D11 — Grok profiler run skipped per Cowork QA. Cross-validation value didn't justify the manual x.com paste workflow time given Opus's decisive result. Phase 10 may benchmark Grok during production model selection. | Anthony |
| 2026-05-21 | D10 — ARCHETYPE_ALIASES audit fix. Profiler emitted "Witherbloom Infusion" (old name) which fell through canonical_archetype() to None, silently dropping all Witherbloom must_include candidates from comparison. Bug-corrected overall recall: 32.4% → 35.1%. | Cowork QA + Code |
| 2026-05-21 | D9 — Sonnet 4.6 timed out on all 4 SOS profiler runs (220 cards). Opus 4.6 succeeded in ~28 min. Cost/latency baseline for Phase 10 = Opus. | Phase 9 §3c |
| 2026-05-21 | AI tool governance doc finalized; incorporated as SKILL.md section; `PROJECT_STATE.md` established | Anthony + Cowork |
| 2026-05-14 | Phase 8 merged at `57b011f`. CURVE_PENALTY_WEIGHT 0.10, archetype tier 3.0× deviation scaling, removal first-tier 4.00. Per-pool density + removal targets. Floor target met (4/18 fails). | Phase 8 §5 + validator gate |
| 2026-05-14 | D7 — Claim 6 metric ruling: `hamming_distance() //2` (PASS on all 6 pools) | Anthony |
| 2026-05-14 | Grok consultation cycle established as pattern for framework-level structural decisions; not for routine work | Anthony + Cowork |
| 2026-05-14 | D5-B — curve gate metric fixed from ≤1.5 to ≤2.0 (was internally inconsistent with LP's CURVE_TARGETS) | Anthony |
| 2026-05-14 | D3.1-A — per-pool density ceilings (Pools 3-6 to achievable maxes) | Anthony |
| 2026-05-14 | D4 — `is_pseudo_removal` plumbed through ScoredCard to LP; cross-stage classifier-extension plumbing audit added to discipline | Anthony (path a) |
| 2026-05-14 | D2 + D2.1 — Pool_3/Pool_5 removal targets rescoped to physical maxima (1.5/1.0) | Anthony |
| 2026-05-15 | Phase 6.5 merged: must_include schema 1.2 + per-pool lists + four-axis harness | Phase 6.5 validator |
| 2026-05-15 | Calibration framework reframed (Hamming retired as pass gate; must_include + quality_sum + structural + Hamming-context) | Pre-Phase 6.5 design |
| 2026-05-14 | Phase 7 merged: hard LP must_include constraints + Stage 1 `is_removal` extension for BG pseudo-removal | Phase 7 validator |

## Parked / not blocking

- **Reference-deck structural derivation brief.** Subsumed by Phase 10 — under the LLM-profiler-driven architecture, structural targets come from LLM priors + Stage 1 base_quality screen + light human override. The standalone brief no longer needs to exist as planned; its concepts fold into Phase 10.
- **Stage 2 Silverquill over-firing fix.** Calibration-adjacent. Queued. May be partially addressed if Phase 10 redesigns how archetype tagging consumes profiler output.
- **`role_coverage_bonus` implementation (Stage 3 v1.1).** Tiered role weights with diminishing returns. Independent of Phase 10.
- **Friend-review document / friend-group involvement.** Per Anthony, the 3-4 MTG-experienced friends are a project-wide review board, not a per-release validation channel. Loop in on architecture and design milestones; don't depend on them for per-set workflow timing.
- **Mode A orchestrator design.** Depends on Phase 10 Build outcome producing a working per-set workflow.
- **`hamming_distance() //2` math fix for unequal-length decks.** Low priority. Hamming is context only.
- **Splash key/no-key environment divergence.** Phase 4 finding; separate triage.
- **Streamlit deprecation** (`st.components.v1.html` removal). Only blocks if/when UI re-wires to new pipeline.
- **Legacy `_diag_pool*.py` and `_build_anchor_pools.py`** — archived to `legacy/diag_2026-05-pre-rebuild/`.
- **Worktree cleanup**: `C:\dev\the-oracle-mtg-phase-8` (unused). `C:\dev\the-oracle-mtg-phase-9` (now merged; safe to remove). Optional `git worktree remove` whenever convenient.

## Open strategic questions

All Phase 9 strategic decisions resolved. Remaining open items live in Phase 10 brief drafting:

- **Phase 10 scope finalization.** Which scope items from Phase 9 §6 are in vs. out for Phase 10 v1. Cost analysis (Opus 28-min runtime) may force phasing into Phase 10a / 10b.
- **Stage 1 base_quality screen integration.** Where in the pipeline does the screen sit, how does it interact with profiler output, what's the override path for low-base_quality cards the human still wants to include.
- **Confidence-band emission.** Which artifacts carry the band, what tooling consumes it, what UI surfaces it (Mode A future).
- **17lands ingestion shape.** API vs. exports, schedule, where in the pipeline the prior lands.
- **Transfer-prior loader semantics.** "Mechanically adjacent" set similarity threshold; what triggers cold-start vs. transfer.

## Outstanding artifacts

- **Phase 11 candidate: archetype-type as multi-output structural signal.** Once archetype-type is a first-class concept in the profiler (via v3), it can usefully influence other structural outputs beyond `removal_density`. Sequencing: (1) v3 scope-limited to `removal_density` (done); (2) next minor iteration adds `curve_target` shape as the second constrained output — different archetype types have consistent curve-pressure profiles (Aggro front-loaded, Spell-velocity slightly front-loaded with cantrip support, Lifegain/synergy-payoff midrange skew at 3–4 mana, Control higher curve, Midrange balanced bell curve, Combo variable with spike timing); (3) later: soften `archetype_density` with archetype-type as a secondary signal rather than a hard ceiling. Risks flagged by Anthony: set-specific curve drift, composition rules across multiple structural outputs, classification error propagation. Source: `phase_10a_v3_corrective_brief.md` §5 + Anthony Q3 decision 2026-05-28.

- **Vision doc (formalization).** Governance references "the Vision" as the strategic-anchor artifact. No standalone Vision file currently exists; SKILL.md "What The Oracle Is" section serves the role. Decision needed: keep the SKILL section as the Vision (compact, lives where it's loaded) OR author a standalone `vision.md` (separable, allows deeper strategic content without bloating SKILL). Not blocking; defer until scalability brief decisions land — the scalability outcome likely shapes what the Vision should commit to.

## Pointers

- `SKILL.md` (in Claude UI) — full project context. Loaded for Cowork. Contains AI tool governance section.
- `ai_tool_governance.md` (this repo) — full governance with worked example. Audit-trail copy of SKILL section.
- `calibration_framework_2026-05-15.md` — four-axis framework detail.
- `phase_8_lp_coefficient_calibration_brief.md` + `phase_8_decisions.md` (on master post-Phase-8 merge) — coefficient calibration audit trail.
- `phase_9_llm_profiler_viability_brief.md` + `phase_9_investigation.md` + `phase_9_decisions.md` + `phase_9_comparison_report.md` + `phase_9_report.md` (on master post-Phase-9 merge) — LLM profiler viability test full audit trail.
- `phase_9_profiler_outputs/` — raw model outputs, comparison harness inputs, edit-pass corrected output.
- `per_set_scalability_grok_review_request_2026-05-14.md` + Grok response transcripts — strategic-brief input that fed Phase 9.
