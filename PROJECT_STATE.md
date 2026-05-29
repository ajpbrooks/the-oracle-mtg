# The Oracle — Project State

**Last updated:** 2026-05-29 (Phase 10a §3+§4 complete on worktree `phase-10a-profiler-production` through `d408751`, A7 PASS 5/6, §5 calendar-gated; D10a-1–8 filed; strategic recalibrations from 2026-05-28 alignment folded in. Branch not yet merged to master.)
**Updated by:** Cowork (role: project management)
**Update cadence:** end of each phase merge + when active briefs change

This is the thin living document referenced by `ai_tool_governance.md` Rule 3. When starting a Chat session for idea vetting or a Grok session for domain validation, paste this file as first context.

---

## In flight

**Phase 10a §3 + §4 complete on worktree `phase-10a-profiler-production` (through `d408751`); NOT yet merged to master.** Merge happens at Phase 10a closeout, after §5. §3 investigation (§3a–§3f) and §4 implementation (production profiler package, Stage 1 base_quality screen, low-confidence flagging, §3e color-pair removal-density prompt engineering) are done and validated against SOS as smoke-test set. The v3 corrective cycle landed the archetype-build-priority constraint and cleared the A7 regression gate.

**A7 gate: PASS 5/6 (D10a-8).** Profiler removal-density estimates within 1.0 slot of Anthony's actual deck on 5 of 6 SOS anchor pools (threshold ≥5/6; latitude not exercised). The one FAIL (Pool_2 BW Silverquill) is a documented structural ceiling — one removal_density per archetype cannot satisfy two pools with different actual counts (5.5 vs 3.0). Result robust across two concurrent v3 runs. Canonical artifact: `sos_claude_opus_4_6_20260528T172748Z.json`.

**§5 generalization test — calendar-blocked.** §5 acceptance test on a non-SOS set is the real generalization check and cannot run until Anthony plays a non-SOS Arena sealed event (no candidate set as of 2026-05-29). When it fires: `python -m profiler.run_profiler --set <SET> --model claude-opus-4-6 --prompt-version v3`. The corrective-iteration cap (one §4.4 revision cycle, shared across A1–A4 + A7) is **already exhausted** by the v3 cycle — a §5 FAIL on A1–A4 routes straight to the workflow-viability escalation, not another corrective pass.

**Strategic recalibration (2026-05-28 alignment).** Four reframings now in auto-memory, to carry into any paid-product discussion: (1) Arena sealed requires manual card drag — Oracle's Mode A is a *build guide*, not an automator; "export to Arena" is moot for sealed. (2) Profiler is a maintainer cost (~$10/yr API, run once per Standard set), not a per-user cost; per-user latency is fast (LP only) — the "28-min runs incompatible with paid usage" framing was wrong. (3) Claude Design integrates at Stage 4-5, not earlier; data layer is UI-agnostic, so don't invest in Streamlit-grade UX. (4) Paid-product readiness is closer to viable than first assessed; real gaps are per-set onboarding (§5), Stage 4-5 build, auth/billing, and the "guide me through manual construction" UX.

**Previously completed (2026-05-23):** Synergy Finder + Bridge Cards revival merged at `efe2723` (24 Gen4 graphs deployed via `scripts/deploy_synergy_graphs.py`; B1-B5 PASS; 9/9 UI engines non-fallback; `*.pkl` gitignored). Legacy cleanup merged at `e20467b` (OI-1/2/3 + 29 Gen1/2/3 graphs archived; Validator Claims 1-6 PASS; smoke test PASS on Python 3.14.4). Phase 10a §3b-i prep drafted (`phase_10a_section_3b_i_prep.md`) — selection criteria + bias-assessment template + execution checklist for the non-SOS set selection.

**Previously completed (2026-05-22):** Legacy features archaeology merged at `b61eb2c`. 5-session deep-historical reconstruction of pre-sealed-optimizer prototype features (Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder), 5 historical lineages, 24 archetype engines / 53 pickled graphs. Document: `legacy_features_archaeology.md` (1,429 lines). All 6 features Revive-recommended.

## Active briefs

- **`phase_10a_profiler_production_brief.md`** (committed `c7171c1`; §3+§4 executed, A7 PASS; amended to A1-A7 during the §3 cycle). Phase 10a scope: production profiler infrastructure + Stage 1 base_quality screen + low-confidence flagging + color-pair removal-density prompt engineering. §5 generalization test on non-SOS set remains; corrective-iteration cap now exhausted.
- **`phase_10a_section_3_kickoff_brief.md`** — Cowork→Code execution manifest for §3 work (now executed).
- **`phase_10a_v3_corrective_brief.md`** — Cowork→Code handoff for the v3 corrective cycle (archetype-build-priority constraint). Contains the final v3 prompt insertion, decision-log entries, and threshold-adjustment latitude. Executed; A7 PASS 5/6 (D10a-8).
- **§3 prep docs** (master): `phase_10a_section_3a_prep.md`, `phase_10a_section_3e_prep.md`, `phase_10a_section_3b_i_prep.md`, plus Grok review requests `phase_10a_section_3e_grok_review_request_2026-05-28.md` and `phase_10a_v3_corrective_grok_review_request_2026-05-28.md`. Cowork-side supporting content feeding the §3 / v3 cycles.
- **`phase_10b_polish_and_scale_stub.md`** (committed `c7171c1`; pending 10a). Parks 17lands ingestion, transfer-prior loader, coarse confidence-band system, edit-pass tooling.
- **`legacy_features_archaeology_brief.md`** — complete and merged at `b61eb2c` (2026-05-22).

## Recent decisions (last ~30 days)

| Date | Decision | Source |
|---|---|---|
| 2026-05-29 | **Calibration framework v2 reframe applied** to `calibration_framework_2026-05-15.md` (§0 section + inline superseded markers, body preserved). Records current framing: edit-pass-time-to-ship-ready headline; `must_include` demoted to diagnostic; profiler-nominate → base_quality-screen → human-edit-pass pipeline; A1-A7 gating. Propagates already-logged Phase 9 / 10a-brief decisions; no new framework decision. Also: D10a-1–8 artifact audit sweep (`phase_10a_d10a_audit_sweep_2026-05-29.md`) — all specified artifacts present/correct; lone finding (gitignored A7 evidence JSONs) resolved by force-adding the canonical artifact. | Cowork (handoff §4.3, §4.4) |
| 2026-05-28 | **D10a-8 — A7 gate PASS 5/6 (v3 SOS re-run).** Profiler removal-density within 1.0 slot of Anthony's deck on 5/6 anchor pools; threshold ≥5/6 met without exercising latitude. Sole FAIL (Pool_2 BW) is the documented one-density-per-archetype structural ceiling, not a framework failure. Robust across two concurrent v3 runs; canonical artifact `sos_..._172748Z.json`. §5 (non-SOS) remains calendar-blocked. | `phase_10a_decisions.md` D10a-8 |
| 2026-05-28 | **D10a-7 — §4.4 v3 corrective: archetype-build-priority constraint.** Added a 6-category archetype-type taxonomy (Lifegain/synergy, Spell-velocity, Aggro, Control, Midrange, Combo) with per-type removal_density ceilings and a `min(color-prior-with-signals, archetype-type-ceiling)` operator; build-priority deviation flag (trigger #6). Signal-#3 burn carve-out for spell-velocity (UR) documented as a targeted hack. Ceilings are uncalibrated heuristics (Grok-confirmed defensible; refine in Phase 11). | D10a-7; v3 corrective brief; Grok consult |
| 2026-05-28 | **D10a-6 — A7 gate FAIL 2/6 (v2 run); corrective cycle routed.** v2 prompt + §3e priors gave 2/6 PASS. Root cause: §3e priors are color-identity heuristics; prompt lacked archetype-build-priority reasoning (BG Witherbloom anchored to color prior 4.5 vs actual 1.5; Prismari reasoned past prior to 3.0). Infra fixes: streaming required for long runs; max_tokens 32K→64K for 252-card SOS. Routed to the v3 corrective (D10a-7). | D10a-6; run `sos_..._162521Z.json` |
| 2026-05-28 | **D10a-3 — A7 acceptance criterion added (SOS regression gate).** Brief expanded A1-A6 → A1-A7. A7 evaluates end of §4.4, pre-§5: ≥5/6 SOS pools within 1.0 slot of Anthony's actual deck `removal_eq` (primary anchor); Phase 8 LP `removal_eq` is secondary diagnostic, non-gating. Measurement via `profiler/validate_a7.py`. Failure shares the A1-A4 corrective-iteration cap. | D10a-3; §3e prep |
| 2026-05-28 | **D10a-1 — §3e bucket reassessment chain.** Four reassessments to the color-pair removal-density prior table (WG medium→low-medium; UG low-medium→low; RG medium→low-medium; bucket→slot-count conversion: low=1–2, low-medium=2–3, medium=3–4, medium-high=4–5, high=5–6+). No bucket *assignments* changed (Grok confirmed all 10). Grok added adjustment signals #4–6 + WU/UB recursion downgrade flag. | D10a-1; §3e prep; Grok consult |
| 2026-05-28 | **D10a-2 / D10a-4 / D10a-5 — supporting §4.4 decisions.** D10a-2: deviation surfaced as auditable numeric (`observed X vs prior Y → flag`), no qualitative prose. D10a-4: pseudo-removal weighted explicitly at 0.5, matching Stage 1 `removal_eq`; now a cross-stage constant (Stage 1 rollup, LP gate, §4.4 profiler) requiring coordinated change. D10a-5: §3a Stage 1 audit outcome = proceed as planned (Path A), 0.5 weight locked for 10a, re-derivation deferred to Phase 11/onboarding. | D10a-2/4/5; §3a + §3e prep |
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
- **PPR Scanner + Card Database + Cross-Engine revival — MEDIUM cost.** Require sweep CSV regeneration via `sweep_engine.py`. **Correction (2026-05-29):** the earlier "Phase 10 produces per-set sweeps as byproduct" framing overstated it — Phase 10 produces archetype *profiles*, not engine-keyed sweeps. A small adapter layer is needed to feed these consumers. Recommend deferring the adapter until §5 PASS (so it's built on generalization-validated profile data); interim option is refreshing the 5-week-stale `backups/` sweep CSVs (2026-04-23) via `sweep_engine.py`.

### Legacy cleanup recommendations

**Executed 2026-05-23 (merge `e20467b`):** OI-1 (`sweep_mutagen.py` archive), OI-2 (`role taxonomy/` folder archive, v1 `role_taxonomy.py` preserved), OI-3 (corrupted `oracle_engine_v12` discarded), Gen1/Gen2/Gen3 pickled graphs archived to `synergy_graphs_superseded/`. Validator Claims 1-6 PASS.

**Still pending:**

- **Archive `sealed_optimizer_v4.py` and `sealed_optimizer_v4_fixed.py`.** Patch chain (dedup fix); retain `v4_2.py` as terminal only. Not in scope of the 2026-05-23 cleanup; carry forward as a candidate item for future hygiene work.

### Calibration / architecture parking

- **Calibration framework v2 reframing — DONE (2026-05-29).** Applied in-place to `calibration_framework_2026-05-15.md` via a §0 v2-reframe section + inline superseded markers (body preserved per audit-trail discipline). Records the current framing: edit-pass-time-to-ship-ready as headline metric, `must_include` demoted from primary gate to subjective diagnostic, profiler-nominate → base_quality-screen → human-edit-pass pipeline, gating on A1-A7. No new framework decision — propagates Phase 9 / Phase 10a-brief decisions already logged.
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

- **Phase 10a §5 generalization test (the make-or-break gate).** Calendar-blocked on Anthony's next non-SOS Arena sealed event. §3b-i methodology + bias-assessment template ready; §3b-ii set selection + §5 run wait for the calendar dependency. Corrective-iteration cap is exhausted — a §5 FAIL on A1-A4 routes to the workflow-viability escalation, not another corrective pass. Outcome branches: A (PASS → 10a closeout + 10b scoping), B (FAIL A1-A4 → Approach E pivot / §3e re-derivation eval), C (FAIL A5 cost → §3d chunked-Sonnet eval).
- **Should Stage 4-5 design work start surfacing now?** This is the actual "make it an optimizer, not a profiler" question (sideboard logic + output format), and it's currently nowhere on the active queue. Per the 2026-05-28 recalibration, Stage 4-5 is the inflection point where output format binds to UI rendering and Claude Design context comes in — so it shouldn't start blind, but scoping it is the highest-leverage forward move once §5 clears.
- **Should Phase 10b be pre-scoped before §5 PASS?** Trade-off: continuous progress vs. risk that a §5 FAIL invalidates 10b assumptions. No decision yet.
- **Per-set onboarding cadence target.** Candidate to translate the productionization north star into a measurable (e.g., "next Standard set: profiler ready within N days of release"). Per-set onboarding is now a hard dependency for the sealed optimizer and the make-or-break paid-product gap. Not yet committed.
- **17lands ingestion cadence and shape** (Phase 10b). API vs. exports; refresh schedule.
- **Transfer-prior loader semantics** (Phase 10b). "Mechanically adjacent" set similarity threshold; what triggers cold-start vs. transfer. Blocked on N≥2 calibrated sets.
- ~~**Should the calibration framework v2 reframing** be a standalone post-10a brief, or fold alongside 10a closure?~~ **Resolved 2026-05-29:** done in-place on `calibration_framework_2026-05-15.md` (§0 v2 section + inline markers). See Parked / Calibration.
- **Should remaining legacy revival candidates be acted on** during the §5 calendar block? Synergy Finder + Bridge Cards (LOW cost) complete at `efe2723`. Remaining: PPR Scanner + Card Database + Cross-Engine (MEDIUM). **Correction to prior framing:** Phase 10 produces archetype *profiles*, not engine-keyed sweeps — a small adapter layer is needed (recommend deferring until §5 PASS; interim refresh of the 5-week-stale `backups/` sweep CSVs via `sweep_engine.py` if a PPR Scanner is wanted sooner). Competes with Stage 2 Silverquill fix and `role_coverage_bonus`.

## Outstanding artifacts

- **Phase 11 candidate — archetype-type as a multi-output structural signal.** The v3 archetype-type taxonomy (D10a-7) currently constrains only removal_density. Forward-work item: promote archetype-type to a general structural signal driving multiple outputs. Sequencing (per Anthony's Q3 decision + v3 corrective brief §5): v3 done → `curve_target` next (Phase 10b or post-§5) → `archetype_density` softening later. Also fold in the calibration of the currently-uncalibrated archetype-type ceilings (D10a-7 known limitation) and the signal-#3 carve-out generalization. Not blocking; gated behind §5 PASS to avoid building on un-generalized priors.
- **Vision doc (formalization).** Governance references "the Vision" as the strategic-anchor artifact. No standalone Vision file currently exists; SKILL.md "What The Oracle Is" section serves the role. With archaeology complete and Phase 10a scoped, the Vision doc has more material to draw from than before. Decision still pending: keep SKILL section compact vs. author standalone `vision.md`. Not blocking.

## Pointers

- `SKILL.md` (in Claude UI) — full project context. Loaded for Cowork. Contains AI tool governance section.
- `ai_tool_governance.md` (this repo) — full governance with worked example. Audit-trail copy of SKILL section.
- `calibration_framework_2026-05-15.md` — four-axis framework detail. **§0 (added 2026-05-29) carries the current v2 framing**; the 2026-05-15 body is preserved as historical record with superseded passages marked inline. Read §0 first.
- `phase_8_lp_coefficient_calibration_brief.md` + `phase_8_decisions.md` — coefficient calibration audit trail.
- `phase_9_llm_profiler_viability_brief.md` + `phase_9_investigation.md` + `phase_9_decisions.md` + `phase_9_comparison_report.md` + `phase_9_report.md` — LLM profiler viability test full audit trail.
- `phase_9_profiler_outputs/` — raw model outputs, comparison harness inputs, edit-pass corrected output.
- `phase_10a_profiler_production_brief.md` + `phase_10b_polish_and_scale_stub.md` — Phase 10 brief + stub (committed 2026-05-22).
- `synergy_bridge_revival_report.md` + `synergy_bridge_revival_investigation.md` + `synergy_bridge_revival_decisions.md` — Synergy Finder + Bridge Cards revival audit trail (merge `efe2723`, 2026-05-23).
- `legacy_features_archaeology.md` (1,429 lines) + `legacy_features_archaeology_decisions.md` — legacy prototype features inventory + audit trail.
- `legacy_features_archaeology_brief.md` + `legacy_archaeology_session_prompts.md` — archaeology brief + 5-session Claude Code prompts.
- `ideas_backlog.md` (26 entries) — forward-looking ideas capture container. Frictionless append; ChatRole vetting before plan inclusion.
- `per_set_scalability_grok_review_request_2026-05-14.md` + Grok response transcripts — strategic-brief input that fed Phase 9.
