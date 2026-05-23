# The Oracle — Project State

**Last updated:** 2026-05-23 (synergy-bridge-revival merged at `efe2723`; post-legacy-cleanup merge at `e20467b`; Phase 10a §3b-i prep drafted)
**Updated by:** Cowork (role: project management)
**Update cadence:** end of each phase merge + when active briefs change

This is the thin living document referenced by `ai_tool_governance.md` Rule 3. When starting a Chat session for idea vetting or a Grok session for domain validation, paste this file as first context.

---

## In flight

**Phase 10a engineering work — ready for Claude Code execution.** Phase 10a brief (`phase_10a_profiler_production_brief.md`) is committed. §3 investigation + §4 implementation work is executable now against SOS as smoke-test set. §5 acceptance test is **calendar-blocked** on Anthony's next non-SOS Arena sealed event (no candidate set today). Engineering and acceptance gate are decoupled in scheduling, not in scope.

**Just completed (2026-05-23):** Synergy Finder + Bridge Cards revival merged at `efe2723`. 24 Gen4 graphs deployed to repo root via `scripts/deploy_synergy_graphs.py`. B1-B5 all PASS: 24 files ≥1KB, all 24 load OK, 9/9 UI-accessible engines (5 SOS + 4 TMNT) non-fallback, Stage 3 gate results Phase-8-identical (no regression), backups untouched. SLUG_OVERRIDES handled Witherbloom rename. `*.pkl` remains gitignored; re-deploy via `scripts/deploy_synergy_graphs.py` on fresh clone. Generic engines (15: Aristocrats, Lifegain, etc.) have deployed graphs but no UI entry point — separate future brief.

**Also completed (2026-05-23):** Legacy cleanup merged at `e20467b`. Executed OI-1 (`sweep_mutagen.py` archived), OI-2 (`role taxonomy/` folder archived, v1 `role_taxonomy.py` preserved at `backups/`), OI-3 (corrupted no-extension `oracle_engine_v12` discarded), and Gen1/Gen2/Gen3 pickled graphs archived to `synergy_graphs_superseded/` (29 files; 24 Gen4 canonical retained in root). Validator Claims 1-6 PASS. Cleanup brief: `legacy_cleanup_brief.md`. Smoke test PASS on Python 3.14.4. One documentation discrepancy from archaeology corrected (CRLF/LF line-ending delta, not bitwise-identical).

**Also drafted (2026-05-23):** Phase 10a §3b-i prep (`phase_10a_section_3b_i_prep.md`) — selection criteria, bias-assessment template, execution checklist for the non-SOS generalization-test set selection. Cowork-side supporting content; Claude Code translates into `phase_10a_investigation.md` §3b-i during the next Phase 10a execution session.

**Previously completed (2026-05-22):** Legacy features archaeology merged at `b61eb2c`. 5-session deep-historical reconstruction of pre-sealed-optimizer prototype features (Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder), 5 historical lineages, 24 archetype engines / 53 pickled graphs. Document: `legacy_features_archaeology.md` (1,429 lines). All 6 features Revive-recommended.

## Active briefs

- **`phase_10a_profiler_production_brief.md`** (committed `c7171c1`; not yet executed). Phase 10a scope: production profiler infrastructure + Stage 1 base_quality screen + low-confidence flagging + color-pair removal-density prompt engineering. §5 generalization test on non-SOS set; one corrective-iteration cap before workflow-viability escalation.
- **`phase_10b_polish_and_scale_stub.md`** (committed `c7171c1`; pending 10a). Parks 17lands ingestion, transfer-prior loader, coarse confidence-band system, edit-pass tooling.
- **`legacy_features_archaeology_brief.md`** — complete and merged at `b61eb2c` (2026-05-22).

## Recent decisions (last ~30 days)

| Date | Decision | Source |
|---|---|---|
| 2026-05-23 | **Synergy Finder + Bridge Cards revival merged at `efe2723`.** 24 Gen4 graphs deployed from `backups/` to repo root via `scripts/deploy_synergy_graphs.py`. B1-B5 all PASS. SLUG_OVERRIDES handled Witherbloom rename (`sos_witherbloom_infusion` → `sos_witherbloom_lifegain`). `*.pkl` gitignored; re-deploy via script on fresh clone. 9/9 UI-accessible engines confirmed non-fallback. Stage 3 gate identical to Phase 8 baseline. Generic-engine UI exposure deferred (no set_tag). | synergy-bridge-revival brief + B1-B5 validator gate |
| 2026-05-23 | **Legacy cleanup merged at `e20467b`.** OI-1 (`sweep_mutagen.py`), OI-2 (`role taxonomy/`), OI-3 (corrupted no-extension `oracle_engine_v12`) executed; 29 Gen1/2/3 pickled graphs archived to `synergy_graphs_superseded/`; 24 Gen4 canonical retained in root. Validator Claims 1-6 PASS. 3 deletions, 0 modifications; smoke test PASS on Python 3.14.4. Cleanup brief: `legacy_cleanup_brief.md`. One archaeology-doc discrepancy corrected: role taxonomy/oracle_engine_v12.py and backups/legacy/oracle_engine_v12.py are semantically identical, not bitwise-identical (77-byte CRLF/LF delta). | Legacy cleanup brief §11 + validator gate |
| 2026-05-23 | **Phase 10a §3b-i prep drafted** (`phase_10a_section_3b_i_prep.md`). Cowork-side supporting content for §3b-i: four selection criteria (recency informational, sealed event volume ≥3 gating, reference-deck confidence gating, divergence informational), fillable bias-assessment template, 12-step execution checklist with stop-checks, five validator-readable claims, A1-A6 coupling spec. Translates near-verbatim into `phase_10a_investigation.md` §3b-i during the next Phase 10a session. | Cowork |
| 2026-05-22 | Legacy features archaeology merged at `b61eb2c`. 5-session effort produced `legacy_features_archaeology.md` (1,429 lines). All 6 legacy features recommended **Revive** (Deck Builder NONE / Synergy Finder + Bridge Cards LOW / PPR Scanner + Card Database + Cross-Engine MEDIUM — Phase 10 produces sweeps as byproduct). Streamlit launches cleanly on Python 3.14 / Streamlit 1.56; 24/24 canonical Gen4 pickled graphs load via `load_graph`. Validator Claims 1-9 PASS (8 HIGH, 1 MEDIUM). | Archaeology brief §8 + validator gate |
| 2026-05-22 | **Phase 10a brief + Phase 10b stub committed at `c7171c1`.** Phase 10a structural set: profiler infrastructure + base_quality screen + low-confidence flagging + color-pair prompt engineering + generalization validation. Phase 10b parks 17lands, transfer priors, confidence bands, edit-pass tooling. A5 cost ceiling = $500/year; §3d chunked Sonnet evaluation triggers at 40% cost-reduction threshold. Acceptance criteria A1-A6 pre-committed with one corrective-iteration cap. §3b set selection is calendar-blocked. | Anthony + Cowork |
| 2026-05-22 | **Cowork Sessions 1-5 + Grok summary consolidated to `ideas_backlog.md`** at `878ae03`. 26 entries spanning UI direction (Bloomberg aesthetic, classic MTG naming, motifs), Mode A/B architecture, Stage 1-3 calibration extensions, product positioning (11 sub-principles), scope expansion (Approach E candidates), design principles (human elements, LLM-end-goal data shape, strong-vs-weak claim distinction). Frictionless capture container; ChatRole vetting before plan inclusion per governance. | Cowork |
| 2026-05-21 | Phase 9 merged at `42fd62d`. Outcome: **Build (Phase 10).** Opus 4.6 profiler edit-pass time = 20 min (decisively inside <30 min Build threshold). Archetype ID 5/5; structural priors PASS 3/4. must_include recall 35.1% reframed as measuring wrong question (pool-constrained subjectivity per Anthony). | Phase 9 §6 + validator gate |
| 2026-05-21 | Philosophy shift on must_include subjectivity: Anthony's pool-specific must_include selections are one defensible opinion among several, not epistemically privileged over LLM archetype-best nominations. Phase 10 architecture: LLM profiler nominates → Stage 1 base_quality screens (objective floor) → light human edit pass refines (subjective marginal calls). | Anthony (chat) |
| 2026-05-21 | D11 — Grok profiler run skipped per Cowork QA. Cross-validation value didn't justify the manual x.com paste workflow time given Opus's decisive result. Phase 10 may benchmark Grok during production model selection. | Anthony |
| 2026-05-21 | D10 — ARCHETYPE_ALIASES audit fix. Profiler emitted "Witherbloom Infusion" (old name) which fell through `canonical_archetype()` to None, silently dropping all Witherbloom must_include candidates from comparison. Bug-corrected overall recall: 32.4% → 35.1%. | Cowork QA + Code |
| 2026-05-21 | D9 — Sonnet 4.6 timed out on all 4 SOS profiler runs (220 cards). Opus 4.6 succeeded in ~28 min. Cost/latency baseline for Phase 10 = Opus. | Phase 9 §3c |
| 2026-05-21 | AI tool governance doc finalized; incorporated as SKILL.md section; `PROJECT_STATE.md` established. | Anthony + Cowork |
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

### Legacy feature revival candidates (post-archaeology, 2026-05-22)

- **Deck Builder revival — NONE cost.** Tab is already fully functional. Use as-is. No revival project needed.
- **Synergy Finder + Bridge Cards revival — COMPLETE (merge `efe2723`, 2026-05-23).** 24 Gen4 graphs deployed to repo root via `scripts/deploy_synergy_graphs.py`. 9/9 UI-accessible engines (5 SOS + 4 TMNT) non-fallback. `*.pkl` gitignored — re-deploy via `scripts/deploy_synergy_graphs.py` on fresh clone. Generic engines (15: Aristocrats, Lifegain, etc.) have deployed graphs but no UI entry point; activating them requires a separate UI brief.
- **PPR Scanner + Card Database + Cross-Engine revival — MEDIUM cost.** Require sweep CSV regeneration via `sweep_engine.py`. **Phase 10 produces per-set sweeps as byproduct** at zero marginal cost — natural sequencing is "let Phase 10 activate these three for free."

### Legacy cleanup recommendations

**Executed 2026-05-23 (merge `e20467b`):** OI-1 (`sweep_mutagen.py` archive), OI-2 (`role taxonomy/` folder archive, v1 `role_taxonomy.py` preserved), OI-3 (corrupted `oracle_engine_v12` discarded), Gen1/Gen2/Gen3 pickled graphs archived to `synergy_graphs_superseded/`. Validator Claims 1-6 PASS.

**Still pending:**

- **Archive `sealed_optimizer_v4.py` and `sealed_optimizer_v4_fixed.py`.** Patch chain (dedup fix); retain `v4_2.py` as terminal only. Not in scope of the 2026-05-23 cleanup; carry forward as a candidate item for future hygiene work.

### Calibration / architecture parking

- **Calibration framework v2 reframing.** Precision-with-edit-pass-time as headline metric (Phase 9 close implied this). `calibration_framework_2026-05-15.md` doc lags Phase 10a operational reality (A1-A4 already use the v2 framing). Small standalone post-10a brief or fold alongside 10a closure. Captured in `ideas_backlog.md`.
- **Reference-deck structural derivation brief.** Subsumed by Phase 10 — under the LLM-profiler-driven architecture, structural targets come from LLM priors + Stage 1 base_quality screen + light human override.
- **Stage 2 Silverquill over-firing fix.** Calibration-adjacent. May be partially addressed if Phase 10 redesigns how archetype tagging consumes profiler output.
- **`role_coverage_bonus` implementation (Stage 3 v1.1).** Tiered role weights with diminishing returns. Independent of Phase 10.
- **Mode B design (formally deferred).** Per Cowork Session 3 framing: "Mode A rationale panel as 80% of Mode B's value." Two measurable trigger conditions for revisiting: (a) user routinely disagrees with Mode A auto-picks, (b) user base expanding beyond N=1. Captured in `ideas_backlog.md`.
- **Mode A orchestrator design.** Depends on Phase 10 producing a working per-set workflow.

### Other parked

- **Friend-review document / friend-group involvement.** Per Anthony, the 3-4 MTG-experienced friends are a project-wide review board, not a per-release validation channel.
- **`hamming_distance() //2` math fix for unequal-length decks.** Low priority. Hamming is context only.
- **Splash key/no-key environment divergence.** Phase 4 finding; separate triage.
- **Streamlit deprecation** (`use_container_width` past 2025-12-31 cutoff per Session 2; `st.components.v1.html` removal). Only blocks if/when Streamlit is upgraded.
- **Legacy `_diag_pool*.py` and `_build_anchor_pools.py`** — archived to `legacy/diag_2026-05-pre-rebuild/`.
- **Worktree cleanup**: `C:\dev\the-oracle-mtg-phase-8`, `C:\dev\the-oracle-mtg-phase-9`, `C:\dev\the-oracle-mtg-legacy-archaeology` (all merged; safe to remove). Optional `git worktree remove` whenever convenient.

## Open strategic questions

- **Phase 10a §3b non-SOS test set selection.** Calendar-blocked on Anthony's next non-SOS Arena sealed event. §3b-i methodology + bias-assessment template executable now; §3b-ii set-specific work waits for the calendar dependency.
- **17lands ingestion cadence and shape** (Phase 10b). API vs. exports; refresh schedule.
- **Transfer-prior loader semantics** (Phase 10b). "Mechanically adjacent" set similarity threshold; what triggers cold-start vs. transfer. Blocked on N≥2 calibrated sets.
- **Should the calibration framework v2 reframing** be a standalone post-10a brief, or fold alongside 10a closure?
- **Should remaining legacy revival candidates be acted on** during Phase 10a calendar block? Synergy Finder + Bridge Cards (LOW cost) complete at `efe2723`. Remaining: PPR Scanner + Card Database + Cross-Engine (MEDIUM — require sweep CSV regen, natural byproduct of Phase 10). Compete with Stage 2 Silverquill fix and `role_coverage_bonus` for engineering attention.

## Outstanding artifacts

- **Vision doc (formalization).** Governance references "the Vision" as the strategic-anchor artifact. No standalone Vision file currently exists; SKILL.md "What The Oracle Is" section serves the role. With archaeology complete and Phase 10a scoped, the Vision doc has more material to draw from than before. Decision still pending: keep SKILL section compact vs. author standalone `vision.md`. Not blocking.

## Pointers

- `SKILL.md` (in Claude UI) — full project context. Loaded for Cowork. Contains AI tool governance section.
- `ai_tool_governance.md` (this repo) — full governance with worked example. Audit-trail copy of SKILL section.
- `calibration_framework_2026-05-15.md` — four-axis framework detail (note: framework v2 reframing pending; Phase 10a uses v2 framing operationally).
- `phase_8_lp_coefficient_calibration_brief.md` + `phase_8_decisions.md` — coefficient calibration audit trail.
- `phase_9_llm_profiler_viability_brief.md` + `phase_9_investigation.md` + `phase_9_decisions.md` + `phase_9_comparison_report.md` + `phase_9_report.md` — LLM profiler viability test full audit trail.
- `phase_9_profiler_outputs/` — raw model outputs, comparison harness inputs, edit-pass corrected output.
- `phase_10a_profiler_production_brief.md` + `phase_10b_polish_and_scale_stub.md` — Phase 10 brief + stub (committed 2026-05-22).
- `synergy_bridge_revival_report.md` + `synergy_bridge_revival_investigation.md` + `synergy_bridge_revival_decisions.md` — Synergy Finder + Bridge Cards revival audit trail (merge `efe2723`, 2026-05-23).
- `legacy_features_archaeology.md` (1,429 lines) + `legacy_features_archaeology_decisions.md` — legacy prototype features inventory + audit trail.
- `legacy_features_archaeology_brief.md` + `legacy_archaeology_session_prompts.md` — archaeology brief + 5-session Claude Code prompts.
- `ideas_backlog.md` (26 entries) — forward-looking ideas capture container. Frictionless append; ChatRole vetting before plan inclusion.
- `per_set_scalability_grok_review_request_2026-05-14.md` + Grok response transcripts — strategic-brief input that fed Phase 9.
