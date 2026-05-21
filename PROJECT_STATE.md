# The Oracle — Project State

**Last updated:** 2026-05-21
**Updated by:** Cowork (role: project management)
**Update cadence:** end of each phase merge + when active briefs change

This is the thin living document referenced by `ai_tool_governance.md` Rule 3. When starting a Chat session for idea vetting or a Grok session for domain validation, paste this file as first context.

---

## In flight

**Per-set scalability strategic brief.** Prep stage. Grok consultation cycle complete (`per_set_scalability_grok_review_request_2026-05-14.md` returned). Anthony's strategic-decision inputs pending. Next step: Anthony weighs in on the 9 open decisions surfaced in the Cowork triangulation, then Phase 9 brief gets drafted with hybrid (A+B+C+D+G) as the proposed structure, centered on the cascading-miscalibration risk Grok flagged.

## Active briefs

None executing right now. Phase 8 merged 2026-05-14 at `57b011f`. Phase 9 brief drafting will follow the scalability decisions.

## Recent decisions (last ~30 days)

| Date | Decision | Source |
|---|---|---|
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

- **Reference-deck structural derivation brief.** Was scheduled as next priority post-Phase 8 but now subsumed by scalability brief — under hybrid+G path, structural targets are derived initially from LLM/community priors and refined by Anthony's plays. The standalone brief may not need to exist.
- **Stage 2 Silverquill over-firing fix.** Calibration-adjacent. Queued.
- **`role_coverage_bonus` implementation (Stage 3 v1.1).** Tiered role weights with diminishing returns.
- **Friend-review document.** For 2-3 experienced players. Phase 8 produces coherent decks; unblocked but timing depends on scalability brief outcome.
- **Mode A orchestrator design.** Depends on Stage 3 calibrated AND per-set workflow viable.
- **`hamming_distance() //2` math fix for unequal-length decks.** Low priority under new framework where Hamming is context only.
- **Splash key/no-key environment divergence.** Phase 4 finding; separate triage.
- **Streamlit deprecation** (`st.components.v1.html` removal). Only blocks if/when UI re-wires to new pipeline.
- **Legacy `_diag_pool*.py` and `_build_anchor_pools.py`** — archived to `legacy/diag_2026-05-pre-rebuild/`.
- **Worktree cleanup**: `C:\dev\the-oracle-mtg-phase-8` (unused). Optional `git worktree remove` whenever convenient.

## Open strategic questions (Anthony to decide)

These are surfaced by the scalability triangulation but not yet answered:

1. **Wall-clock target.** Day-1 / day-3 / day-7 for new-set Oracle viability?
2. **Product positioning.** Personal / friends-and-community / broader release?
3. **Scope pivot openness.** Approach E (narrower scope) fallback available, or off the table?
4. **17lands data quality.** Domain-knowledge validation needed.
5. **MTGGoldfish/MTGO data worth the engineering.**
6. **LLM profiler output format** (direct schema emission vs intermediate).
7. **Community data routing priority** (Stage 1 base_quality vs Stage 2 density first).
8. **Structural ceiling tolerance** (auto-rescope-with-flag vs force manual review).
9. **Confidence-band granularity** (coarse low/med/high vs granular percentages).

## Outstanding artifacts

- **Vision doc (formalization).** Governance references "the Vision" as the strategic-anchor artifact. No standalone Vision file currently exists; SKILL.md "What The Oracle Is" section serves the role. Decision needed: keep the SKILL section as the Vision (compact, lives where it's loaded) OR author a standalone `vision.md` (separable, allows deeper strategic content without bloating SKILL). Not blocking; defer until scalability brief decisions land — the scalability outcome likely shapes what the Vision should commit to.

## Pointers

- `SKILL.md` (in Claude UI) — full project context. Loaded for Cowork. Contains AI tool governance section.
- `ai_tool_governance.md` (this repo) — full governance with worked example. Audit-trail copy of SKILL section.
- `calibration_framework_2026-05-15.md` — four-axis framework detail.
- `phase_8_lp_coefficient_calibration_brief.md` — most recent completed phase brief.
- `phase_8_decisions.md` (in `.claude/worktrees/dreamy-mirzakhani-f0c229/` — will be on master post worktree consolidation) — Phase 8 D1-D7 decision log.
- `per_set_scalability_grok_review_request_2026-05-14.md` — current active strategic-brief input.
