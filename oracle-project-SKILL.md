---
name: oracle-project
description: >
  Master context skill for The Oracle — an MTG synergy detection and card valuation tool.
  Use this skill at the start of ANY session involving The Oracle project, MTG card analysis,
  sealed pool optimization, the multi-stage pipeline, Stage 1/2/3, card_quality_scorer,
  role_taxonomy code, or any new architectural design work. Also trigger when the user
  mentions SOS sealed, Standard expansion, the Witherbloom/Lorehold/Quandrix/Prismari/Silverquill
  mechanics, Tragedy Feaster, TMNT sealed, the sneak/Alliance/Disappear mechanics, the LLM
  profiler / per-set workflow, structural priors, or asks to build/extend any Oracle feature.
---

# The Oracle — Project Context Skill

**Last updated: 2026-08-28.** *This skill is durable orientation; `PROJECT_STATE.md` is canonical for live phase status — read it first.* (**Current state:** the active track is the **PPR price forward-test**, not sealed. **Sealed optimizer is DONE-FOR-NOW** (2026-07-16) with a mapped, taxonomy-bound ceiling; **symbolic revival detection is an EARNED NEGATIVE** (2026-07-18) — leave both down. **HOB (Hobbit) forward test:** pre-registration **fully locked 2026-08-27** — §B watchlist N=15 unranked, §C/§D frozen from `hob_power_table_21d_v3`; primary bar `50%∧$0.25` at `p0`≥$0.50, null **2.7789%**, 3 hits needed, **34.7% power at 5×**. Pre-registered as underpowered: **a null on 2026-09-05 is not evidence against the thesis.** HOB is a non-kill-eligible protocol rehearsal. **Reality Fracture (Oct 2) is decisive**, and its kill criterion is RATIFIED (D-2026-08-27-12/14): a single properly-powered null puts the price-to-power thesis down — **and so does failure to assemble N≥50 at the same bar.** Prior history: `steering_2026-08-27_decisions.md`, `phase_10c_decisions.md`, `phase_10b_decisions.md`.)

## What The Oracle Is

An MTG decision and valuation tool. Two product modes that share a pipeline:
- **Mode A — Build for me.** Take a sealed pool, return a build (colors, archetype, 23-card deck).
- **Mode B — Show me the signals.** Surface card quality, archetype tension, splash candidates, role coverage — let the human decide.

Success metric: outputs **clearly better** than what an average player/collector would produce alone, while staying fun and practical.

---

## Project Location

- **Working directory on host:** `C:\dev\the-oracle-mtg` (local).
  - **Never host the project in any cloud-sync folder.** Cloud-sync corrupts `.git` mid-write. GitHub is the cross-machine source of truth.
- **In Cowork:** mounted at `/sessions/<id>/mnt/the-oracle-mtg/`.
- **GitHub:** `https://github.com/ajpbrooks/the-oracle-mtg`. Master branch tracked; worktrees used for isolated phase work.
- **Live UI entrypoint:** `oracle_app.py` (Streamlit) — still runs against legacy synergy graph, will be re-wired once the new pipeline replaces it.

---

## AI Tool Governance

**Authoritative reference:** `ai_tool_governance.md` in repo. Full standalone doc with worked example. This section is the compact loaded-for-enforcement version.

### Tool Identity

The four roles below are **functions**, not specific Claude instances. In practice, one Claude instance may wear multiple role-hats — particularly Cowork, which frequently handles Chat-role architecture and brief-drafting work in the same session. The discipline does not relax when one instance wears multiple hats. **The workflow artifacts (briefs, decision-log entries, scope-expansion acknowledgments, state-doc updates) still must be produced.** If you can't point to the artifact, the discipline slipped.

Surfaces:
- **Cowork** — Claude desktop app with file access to the workspace folder. Primary day-to-day surface. Default role: Cowork. Also wears Chat-role hat for brief drafting and architecture work in the same session.
- **Claude Chat** — Claude.ai web chat. Separate context window. For independent review or fresh perspective on contested decisions.
- **Claude Code** — CLI on Windows with repo + git access. Implementation only.
- **Grok** — external AI, narrow consultation only. Surfaces: x.com chat + **Grok Build** (reads the GitHub repo via connector + terminal/code-execution).

### The Four Roles

**Cowork — Project Manager / System of Record.** Single source of truth for project state. Owns `PROJECT_STATE.md`, decision log, active briefs, phase status. Does NOT implement production code, skip brief artifacts for Chat-role work it does, or accept external ideas directly into the plan without vetting.

**Claude Code — Implementation.** Writes code, runs validators, executes briefs in the repo. **Stops and flags** scope-expansion candidates (defect, mis-spec, adjacent issue); does NOT improvise on scope. Does NOT design architecture or decide what to build next.

**Claude Chat — Idea Development & Architecture.** Pre-brief filter. Vets ideas, stress-tests reasoning, drafts briefs that Cowork then owns. Stress-tests external ideas before they reach the plan. Does NOT write production code or hold canonical state.

**Grok — Outside Perspective & Domain Spot-Check.** Narrow bounded consultation: MTG domain validation, architecture sanity check on isolated questions, community-data domain knowledge (17lands, MTGGoldfish, player behavior norms). Does NOT generate planning content, get pointed at the full plan / crawl the repo, or land output directly in the plan. **(2026-06-17: Grok Build can now read the whole repo via GitHub connector + run terminal — leverage it for direct file reads + scoped checks, but "narrow / no-crawl" is now instruction-enforced, not access-enforced: name the committed files in scope, say "do not crawl the repo," state the non-planning role inline, and pin freshness to a pushed commit. See `ai_tool_governance.md` → Information Access → Grok.)**

### The Four Discipline Rules

1. **Single direction of flow.** Ideas flow Chat → Cowork → Code. Code → Cowork is allowed for flag-and-stop only. Grok → Cowork directly is prohibited (vet via Chat-role first). Chat → Code via briefs is normal; what's prohibited is Chat writing production code directly.
2. **Cowork is canonical.** If Chat and Cowork disagree about state, Cowork wins. If Code thinks the brief should be different, Code stops and flags it.
3. **Briefs are the handoff artifact.** Chat produces; Cowork owns; Code implements. Anything bypassing the brief is a discipline slip.
4. **Anthony is the final tiebreaker.** When roles disagree about state, scope, direction, or interpretation, Anthony's call is canonical. AI tools never tie-break each other.

### The State Doc Pattern

`PROJECT_STATE.md` (repo-tracked) captures: which phase is in flight, which brief is active, recent decisions (last ~30 days), what's parked. Paste it as first context for Chat or Grok sessions.

### Anti-Patterns

1. **Grok producing planning documents.** Vet in Chat-role before any plan change.
2. **Code improvising on a brief.** Stop at brief scope; flag adjacent issues.
3. **Chat writing production code.** Chat produces briefs/pseudocode; Code implements.
4. **Cowork drifting from canonical.** `PROJECT_STATE.md` is the only source of truth.
5. **External ideas landing directly in the plan.** Vetting must produce an artifact.
6. **Multi-hat discipline slipping.** Artifact requirement enforces; if you can't point to the artifact, produce it before moving on.

### Quick Reference Card

| Question | Tool |
|---|---|
| "Should we build X?" | Chat (idea vetting) |
| "What's the current state of the project?" | Cowork → `PROJECT_STATE.md` |
| "Implement this brief" | Code |
| "Is this MTG interaction correct?" | Grok |
| "What's the architecture for Stage 3?" | Chat (then Cowork owns the brief) |
| "Did Stage 2 validation pass?" | Cowork (status) → Code (run details) |
| "Is this card actually in the SOS pool?" | Grok |
| "Does this design have logical holes?" | Chat |
| "What should I build next?" | Chat → Cowork (never Grok, never Code) |
| "How does sealed-format usage curve look?" | Grok (community / player behavior) |
| "Roles disagree — what do we do?" | Anthony tiebreaks (Rule 4) |

---

## Current Architecture

| Stage | Purpose | Status |
|-------|---------|--------|
| Stage 0 | Pool ingest (Scryfall lookup, normalize) | Working — `stage1_card_loader.py` |
| Stage 1 | Card quality scoring (rules + LLM override) | **Calibrated v1; `is_removal` + `is_pseudo_removal` plumbed Phases 7/8** — mean error 0.82 across 29 anchors |
| Stage 2 | Color / archetype selection (top-3 configs) | **Calibrated v1** — 5/6 PASS on corrected real-play anchors |
| Stage 3 | Deck construction (LP, curve, role coverage) | **Phase 8 complete (2026-05-14)** — coefficients calibrated; per-pool structural targets; 4/18 tunable-axis fails (≤6/18 floor met). **Structural targets being reframed to directional guidance + extreme-flag floors in Phase 10b (D10a-11).** |
| Stage 4 | Sideboard, splash justification | Not started |
| Stage 5 | Output (build sheet for Mode A; signal panel for Mode B) | Not started |
| **Per-set workflow** | LLM profiler + edit pass workflow for new sets | **Phase 10a COMPLETE — §5 PASS / Branch A (2026-06-05).** Generalization validated on TMNT (post-cutoff): A1–A6 all PASS/remediated. A3 passed by Rule-4 authority ruling (4.5 WB prior defensible; true deviation 1.5 after removal recount). Independent Cowork verification overturned an erroneous Code Branch-B report (A6 false-PASS / A3 over-counted). Phase 10b promoted (`phase_10b_kickoff_brief.md`): validator-gate integrity, directional structural priors, multi-archetype §5, then 17lands / transfer priors / confidence bands / edit-pass tooling. |
| **Legacy prototype layer** | 6 Mode-B-style feature tabs in `oracle_app.py` (Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder) + 5 historical lineages (`oracle_engine` v1-v12, `sealed_optimizer` v1-v4_2, `sealed_simulator`, `revival_scorer`, `synergy_parser`) + 24 archetype engines / 53 pickled graphs across 4 generations | **Archaeology complete (2026-05-22, merge `b61eb2c`).** Streamlit launches cleanly; 1 PASS (Deck Builder), 5 PARTIAL (graph + sweep CSV data-disconnected, not code-broken). 24/24 canonical Gen4 graphs load via `load_graph`. All 6 features recommended **Revive** (NONE / LOW / MEDIUM cost). v11→v12 architectural break delegated classification to `role_taxonomy.classify_batch` — active pipeline absorbed legacy work, didn't discard. Full inventory: `legacy_features_archaeology.md`. |

---

## Stage 1 — Card Quality Scorer

**Files:** `card_quality_scorer.py`, `stage1_card_loader.py`, `stage1_llm_override.py`, `stage1_rubric_validator.py`, `stage1_holdout_test.py`.

Hybrid: deterministic rules produce base score + confidence; cards below ~0.65 confidence go to LLM (claude-haiku-4-5) for override. Version-keyed SQLite cache.

Calibrated coefficients (stable across SOS calibration):
```
ALPHA_CLASS = 1.0    ALPHA_EVASION = 1.1   ALPHA_CA = 0.4
ALPHA_MODAL = 0.3    ALPHA_SINK = 0.3      ALPHA_DEF = 0.5
PIP_PENALTY = 0.15   SMALL_BODY_PENALTY_WEIGHT = 1.0
```

Mean error: **0.82** across 29 anchors. Original-10 regression threshold: 0.20.

**Phase 7 + Phase 8 plumbing.** Phase 7 added `is_removal` BG pseudo-removal extension. Phase 8 D4 plumbed `is_pseudo_removal` through `ScoredCard` to LP's `_detect_roles()` (fires on `is_removal OR is_pseudo_removal`, equal weighting). **Lesson:** cross-stage classifier extensions need explicit plumbing checks.

**Note (Phase 10a).** The Stage 1 `base_quality` screen (`profiler/screen.py`) is the production "objective floor" filter in the per-set workflow — emits a parallel `*_screened.json` (per-card `passes_base_quality_screen` + `base_quality_score`, profiler output unmutated). It makes Haiku override calls for low-confidence cards (it is NOT purely deterministic — a Phase 10a correction).

---

## Stage 2 — Archetype Selector

**File:** `stage2_archetype_selector.py`. **Anchor data:** `stage2_anchor_pools.json` (6 SOS sealed pools, rebuilt 2026-05-08).

### Six components
1. `ScoredCard` — wraps Stage 1 output. **Carries `is_pseudo_removal` as of Phase 8 D4.**
2. `tag_archetypes(card)` — archetype tags from oracle text + types.
3. `enumerate_configs(pool)` — (colors, archetype) candidates.
4. `score_config(config, pool)` — 7-axis heuristic.
5. `splash_candidate_for(config, pool)` — 3rd-color bombs.
6. `select_archetypes(pool)` — top-3 configs.

### Calibration anchors (SOS sealed, real Anthony pools)

| Pool | Colors | Archetype | Record |
|------|--------|-----------|--------|
| Pool_1 | BW | SOS Silverquill Repartee | 0-2 |
| Pool_2 | BW + R splash | SOS Silverquill Repartee | 0-2 |
| Pool_3 | BG | SOS Witherbloom Lifegain | 0-2 |
| Pool_4 | RW | SOS Lorehold Flashback | 1-2 |
| Pool_5 | UR | SOS Prismari Opus | 1-2 |
| Pool_6 | RW | SOS Lorehold Flashback | 2-2 |

Records documented, not used to weight calibration.

Phase 4 result: 5/6 PASS. Pool_3 (BG Witherbloom) is the failure — Silverquill over-firing pattern. Calibration-adjacent fix queued (may be partially addressed by Phase 10).

---

## Stage 3 — Deck Construction (Phase 8 Complete)

**Files:** `stage3_lp.py`, `stage3_validate.py`, `stage3_anchor_pools.json`.

**Authoritative coefficients (post Phase 8, merge `57b011f`):**
- `CURVE_PENALTY_WEIGHT`: 0.10 (D5-B: curve gate also relaxed from ≤1.5 to ≤2.0)
- Archetype tier multipliers (3.0× deviation scaling): S=2.50, A=1.90, B=1.45, C=1.15, noise=0.85
- Removal role bonus schedule: first=4.00, second=2.40, third=1.60, fourth=0.80, fifth=0.40
- Per-pool density targets: Pool_1=0.60, Pool_2=0.60, Pool_3=0.391, Pool_4=0.521, Pool_5=0.434, Pool_6=0.478
- Per-pool removal targets: Pool_3=1.5, Pool_5=1.0, others=3.0

Final gate result: 4/18 tunable-axis fails (all curve hard floors). must_include 43/43. quality_sum dual floor 6/6. Pool_3 removal_eq = 1.5 (End of the Hunt + Knockout Maneuver in deck). Validator OVERALL: PASS.

> **Phase 10b change (D10a-11).** The per-pool structural targets above (removal, curve, density) are being reframed from near-hard targets/penalties to **soft directional guidance + per-axis extreme-flag floors**. `must_include` + `quality_sum` remain hard anchors. Floor *numbers* anchor-validated against the 6 SOS decks + TMNT 7-1; archetype-specific floors deferred until the archetype-type classifier is validated. See `calibration_framework_2026-05-15.md` §0.4 and `phase_10b_kickoff_brief.md` §10b-B.

### Calibration framework
See `calibration_framework_2026-05-15.md` (current framing in §0 v2 + §0.4 v3, 2026-06-05). **Central principle:** Anthony's reference decks are the calibration baseline for `must_include` (his strong picks become hard LP constraints) and `quality_sum` (LP must match-or-beat his quality). Structural priors (curve, density, removal, role coverage) are **directional guidance with extreme-flag floors**, not hard gates. Hamming is context only.

### Phase 8 lessons (committed)
1. **Universal structural targets were unvalidated assumptions.** D2/D5/D3.1 rescopes corrected curve/density/removal targets that turned out infeasible against pool reality or framework internals. **(Phase 10a / D10a-11 extended this: structural targets are directional, not hard — even when technically feasible, forcing a count drags in cards a strong player correctly cuts.)**
2. **Investigation-first discipline works.** §3a/§3b split caught all three structural defects pre-tuning.
3. **Cross-stage classifier extensions need plumbing audits** (D4 lesson).
4. **Axis interactions are real and not currently modeled** (Anthony's insight). Compensation dynamics: high-CMC decks need more removal/counters; aggro needs less removal but more pump/evasion.
5. **External consultation (Grok) has triangulation value but lived MTG experience is highest-signal.**

### Stage 3 known gaps (deferred)
1. `role_coverage_bonus` missing from LP objective (v1.1).
2. `archetype_premium` floor at 1.0 not 0.8 (v2).
3. Greedy fallback doesn't respect splash cap (minor).
4. `hamming_distance() //2` math for unequal-length decks (low priority).
5. Splash key/no-key environment divergence (triage queued).

---

## Per-Set Calibration Workflow (Phase 10a COMPLETE — §5 PASS)

The Phase 9 strategic investigation tested whether an LLM set profiler can accelerate per-set calibration enough to support a new MTG set within its commercially relevant window (~4-6 weeks). Outcome: **Build (Phase 10).** Merged at `42fd62d`. Phase 10a then built the production workflow and **validated generalization** on a post-cutoff set (TMNT) — §5 PASS / Branch A (2026-06-05). See `phase_10a_report.md`.

### Phase 10a §5 outcome (2026-06-05)
- **§5 PASS on TMNT (post-cutoff)** — A1 edit-pass 30 min, A2 archetype-ID strong (10/10 named correctly from oracle text), A3 PASS (Rule-4 ruling — profiler's 4.5 WB removal prior defensible; recount put true deviation at 1.5), A4/A5 PASS, A6 remediated.
- **Discipline win.** Cowork independent verification overturned an erroneous Code report (A6 false-PASS — screen never ran; A3 over-counted deviation — missed Turncoat Kunoichi). Lesson → Phase 10b 10b-A: the validator gate must verify the committed artifact, not the reported claim.
- **Caveats carried to 10b.** A3 passed on authority ruling over a marginal metric; structural validation is N=1 (one archetype/pool — F3 spec defect: A3's ≥3/4 threshold incompatible with single-anchor §5).

### Phase 9 outcome summary
- **Edit-pass time: 20 minutes** (Opus 4.6 profiler output → Oracle-ready calibration). Decisively inside <30 min Build threshold. (TMNT §5 confirmed 30 min on a harder post-cutoff set.)
- **Archetype identification: 5/5 post bug fix** (D10 ARCHETYPE_ALIASES audit). Blind subset: 3/3.
- **Structural priors: 3/4 archetypes PASS.** Prismari removal error 2.0 was the one miss — prompt-engineering target addressed in Phase 10a §3e/§4.4.
- **must_include recall: 35.1% post bug fix.** Reframed: the metric measured agreement with one subjective baseline, not correctness. See philosophy section below.

Sonnet 4.6 timed out on all 4 SOS profiler runs (D9). Opus 4.6 is the cost/latency baseline (~28 min/run for SOS; TMNT ~$5.86/run). Grok skipped (D11) — Opus result was decisive.

### Philosophy shift on must_include subjectivity (Phase 9 close, 2026-05-21)

Anthony's pool-specific `must_include` selections are **one defensible opinion among several**, not epistemically privileged over an LLM profiler's archetype-best nominations. Concrete example: Anthony included Ennis Debate Moderator as must_include for SOS Silverquill Repartee; a peer reviewer saw it as filler. Two experienced humans, two defensible answers.

This doesn't mean the model is "right." It means must_include selection is **inherently subjective and pool-dependent**, and the Phase 6.5 recall metric was measuring agreement with one subjective baseline rather than absolute correctness. The right metric is **edit-pass-time-to-ship-ready** (Phase 9: 20 min; TMNT §5: 30 min) rather than recall against pool-specific GT.

### Phase 10 architectural principle (locked at Phase 9 close)

Per-set calibration workflow has three filters in series:
1. **LLM profiler** nominates archetype-best candidates per archetype (fast, broad, set-aware).
2. **Stage 1 `base_quality` screen** drops anything below threshold (objective, automatic — the "regression to mediocre" mitigation; `profiler/screen.py`).
3. **Human edit pass** intervenes only on edge cases that survive both filters (light, subjective, ~20-30 min).

This preserves objective quality grounding (Stage 1's base_quality framework remains the floor) while accepting LLM judgment at the margins where ambiguity is genuine.

### Phase 10b outcome (CLOSED 2026-06-11) + 10c scope
**Phase 10b shipped:**
- **10b-A — Validator-gate integrity ✅ merged + verified.** Deterministic `profiler/validate_acceptance.py` checks *committed* artifacts (criterion→artifact→field→check) + gitignore force-add guard; pre-merge gate + oracle-validator evidence source. Teeth confirmed (8f6daea→A6 FAIL; 5d2a3e7→A6 PASS).
- **10b-B — Directional priors + extreme-flag floors ✅ merged + verified (D10b-3).** Five flags in one pure module `profiler/structural_flags.py` (removal<1.0; single-bucket≥11; empty-2–4; smoothed adj-ratio>10.0; creatures<10); curve hard floor removed from validator; A3 reframed. All 7 defended decks clear.
- **10b-2 — Transfer-prior loader (Approach G) = NO-GO (D10b-5).** 10b-B retired the hard-target regime it transferred; per-set priors are now profiler-generated/directional, remaining LP coefficients universal. → 10c, gated behind payload-re-derivation (may *retire* it) + D-4 + a 3rd clean set.
- **D-4 — Archetype-TYPE classifier = NO-GO (D10b-6).** The type is not a structured field — recorded for only 2/15 archetypes; WB Ninja Sneak silent high-conf error confirmed. → archetype-specific floors deferred; redesign (instrument type emission + novel/none branch + decouple flag) is 10c.

**10c — Scale & Refine (each carries an explicit unblock; see `phase_10b_2_transfer_prior_gate_decision.md` §5):**
- **Classifier instrumentation redesign** — unblocks archetype-specific floors + any archetype-type transfer. Natural first 10c pickup.
- **10b-C — Multi-archetype §5** — needs ≥2 high-conf anchors on one post-cutoff set (new sealed volume).
- **10b-2 transfer priors (re-scoped)** / **10b-1 17lands** / **10b-3 confidence bands** (needs consumer) / **10b-4 edit-pass tooling** (needs consumer).

---

## Design Philosophy (Non-Negotiable)
- **Anchors before formulas, formulas before code.** No coefficient gets tuned without a numeric target.
- **Briefs before code.** Investigation briefs before fix briefs.
- **Bands only for ratings.** S/A/B/C/noise tiers or coarse 1-10 quality. Never false-precision percentages.
- **Math where possible, honest subjectivity elsewhere.** LP for sealed, scored quality for cards, explicit flags for uncertain calls.
- **Validate relentlessly.** Held-out anchors, real-play pools, regression gates, validator subagent on every "passed" claim. **And verify the committed artifact, not the reported claim** (Phase 10a A6 lesson).
- **Verify code correctness, not only reports and artifacts** (Pipeline Integrity lesson, 2026-07-10). The validator/committed-artifact discipline gates *what was claimed*, not *whether the code is right* — an external review found 4 verified LP/parsing defects (phantom splash cap, constraint-dropping fallback, dead ETB regex, any-target burn invisible to removal) that survived every calibration phase because nothing unit-tested the parsing layer. **Definition of Done: any change touching a regex, an LP constraint, or a cross-stage field ships with a unit test in the same commit.** Standing Stage-1 golden-card fixture suite (`tests/test_stage1_parsing.py`) is the regression net against Scryfall re-templating.
- **A dead-code defect is a decision, not an auto-fix.** When a bonus/pattern has been dead through calibration (e.g. the ETB-damage regex), "fixing" it is a scoring change nobody chose and perturbs gates for no validated gain. Decide delete-vs-fix-and-recalibrate deliberately; never let a red/green test ritual smuggle it in.
- **A ratification is not evidence.** Ratifying a spec that has never been probed against reality ratifies an *assumption*. Twice on 2026-08-27: the "migration-robust idiom" was ratified without being run against the layout it was written for (D-3), and two of the three ratified liveness-monitor behaviours turned out to be unimplementable as specified (byte-identical gzip comparison can never fire; `stat()` succeeds on files you cannot read). Prefer specs grounded in measurement over specs grounded in reasoning, and probe before ratifying.
- **A merged fix is not necessarily a complete one** (D-2026-08-27-3). The JSONL migration was merged and gate-verified while one file's fix sat uncommitted in the working tree for three weeks — invisible because no acceptance criterion covered that file. When a fix spans several files, assert a criterion per file.
- **True statements expire.** `archive_span_days: 4` and "~57% of cards move exactly 0.00% over 3 days" were both *correct when written* and became false as the archive grew — and nobody caught them because they were right where they came from. **Any provenance string describing the shape of moving data must be derived from that data, not authored beside it.** For a log rather than code, annotate as superseded; never rewrite history.
- **Revival requires a supply gap, not a shared keyword** (D-2026-08-27-11, Anthony's principle). Evergreen axes — Equipment, Treasure, tribal — cannot produce revival, because nothing was ever dormant: across 164 HOB candidates the dominant cut was *"this card already has a home"*. The axis that works is the inverse: a capability the new set's mechanics **demand but do not print** (HOB shipped 14 Amass cards and zero proliferate; 8 of 15 locked entries fill that hole). Generate on supply gaps; text overlap produces hubs and false positives.
- **State power before the readout, not after.** Every forward test declares its detectable effect size in advance, so a null cannot be re-read as "the test was weak" and a weak run cannot be scored as a pass. A test that cannot reach significance at any plausible effect size should be re-specified or abandoned, not run.
- **Cold hard truth over optimism.** Surface problems early.
- **Anthony's reference decks are the calibration baseline FOR `quality_sum` AND `must_include`** (Phase 8 principle). Universal numbers drift from this and produce unvalidated structural targets.
- **must_include selection is inherently subjective** (Phase 9 principle). Anthony's specific choices are one defensible answer; LLM profiler nominations are another. The framework respects both by screening profiler output through Stage 1 base_quality (objective floor) and accepting LLM judgment at the subjective margin via light human edit pass.
- **Structural priors are directional, not gating** (Phase 10a / D10a-11 principle). Removal density, curve, and creature/archetype density shape the build as soft directional guidance with **extreme-flag floors** — they do not hard-gate it. `must_include` + `quality_sum` remain the hard anchors. Floor *shapes* + archetype-dependence come from sealed-domain reasoning (Grok-triangulated); floor *numbers* are anchor-validated against Anthony's reference decks before lock. Rationale: pool availability + reasonable-player disagreement mean a forced removal/curve/creature count drags in cards a strong player correctly cuts.

---

## Operational Discipline

The AI Tool Governance section defines roles, rules, and flow. This section captures operational specifics that complement governance.

### Briefs and worktrees
- Every phase gets a `.md` brief before code, committed to repo.
- Isolated phase work uses git worktrees; merged via `--no-ff`.
- **Phase 8 lesson:** Direct Claude Code to the explicit Phase worktree in the kickoff prompt, otherwise it spawns its own internal `.claude/worktrees/`.
- **Phase 9 lesson:** Work may commit directly to the phase branch (e.g., `phase-9-llm-profiler-viability`) rather than a `claude/<adjective>-<name>` sub-branch. Either pattern works; just be consistent within a phase.
- **2026-06-19 lesson (stranded worktree):** Code must commit where the MAIN repo can see it — a worktree created via `git worktree add` *from* `C:\dev\the-oracle-mtg`, or a branch in the main checkout. A sibling dir the main repo doesn't track strands the work: commits reach the shared object store but `master` can't see the branch, so `git merge <branch>` fails "branch not found" and it looks lost. Kickoffs should require Code to report the commit SHA + `git log --oneline` line. Verify handoffs from `git log` (ground truth), never `git status` — a tracked-unmodified file and an absent file both read "clean." Full rule: `ai_tool_governance.md` → Claude Code → Git discipline.

### Validator subagent gate
- `oracle-validator` at `.claude/agents/oracle-validator.md` + user-level fallback at `C:\Users\ajpbr\.claude\agents\oracle-validator.md`.
- Read-only (Bash, Read, Grep, Glob). Opus 4.8 (per the model convention; set in the agent config). Structured CLAIM / EVIDENCE / VERDICT / CONFIDENCE / NOTES output.
- **Required for every implementation phase ending in a "passed" or "working" claim.**
- May return INCONCLUSIVE on metric-definition ambiguity; resolve via decision-log entry, not autonomous validator ruling.
- Validator may PASS pending-Anthony fields under OR-clauses where required actor is named (Phase 9 pattern). Watch for placeholders that should be substantive content.
- **Verify the committed artifact, not the reported claim (Phase 10a A6 lesson).** Phase 10a §5 reported A6 PASS while the base_quality screen had never run, and the A7 JSONs were gitignored-not-committed (5/29). The gate must confirm each acceptance criterion's *committed artifact* exists and substantiates the claim — including a "gitignored-but-required → must be `git add -f`'d" check. Phase 10b §10b-A hardens this.

### Code-auditor gate — spec-vs-code (standing, from 2026-07-10)
- **`oracle-code-auditor` (`.claude/agents/oracle-code-auditor.md`) runs at every phase close alongside `oracle-validator`.** They are complementary: `oracle-validator` verifies that gates RAN and artifacts EXIST; `oracle-code-auditor` verifies that the CODE MATCHES THE SPEC (EXISTS ≠ BINDS; dead-pattern, constraint-integrity, comment-vs-code, cross-stage-constant sweeps). Read-only, Opus.
- **Why it's standing policy:** the verification culture caught every *process* error and zero *code* defects. The Pipeline Integrity review (2026-07-10) found 4 verified LP/parsing defects (phantom splash cap, constraint-dropping fallback, dead ETB regex, any-target burn invisible to removal) that survived every phase because nothing audited code-vs-spec — the auditor was drafted but left uninstalled. Invoke it on any brief claim that a constraint/coefficient/pattern is "implemented".
- **Make it fire, don't just install it.** Subagents don't self-trigger — name the auditor in each brief's acceptance section and wire it into the `Makefile verify` target so "did the code-audit run?" is not a question.

### Git from Cowork — hard rule
- **Never run `git` from inside Cowork.** Two corruption incidents trace to this.
- Cowork edits files; Claude Code or PowerShell handles git.

### Model selection (convention updated 2026-06-13)
- **Code tasks → Opus 4.8 by default.** Implementation, multi-file refactors, instrumentation, and the oracle-validator subagent all run on **Opus 4.8** (ample Code-plan usage; Opus's reasoning is worth it and carries no per-use cost). **Supersedes** the prior "Sonnet 4.6 for implementation" default.
- **Per-use API calls (LLM-as-component) → cost-tiered, NOT Opus-by-default.** These bill per use, so pick the cheapest model *validated* for the job:
  - **Profiler (`run_profiler --model`) → `claude-opus-4-6`.** Opus is *necessary* here, not a luxury: Sonnet 4.6 timed out on full-set profiling (D9, 220 cards) and `opus-4-6` is the validated cost/latency baseline (~$5–6/run). Do **not** bump to a newer Opus without re-validation — the profiler model is a calibration variable, not a free swap.
  - **Base-quality screen / Stage 1 overrides → `claude-haiku-4-5`** (cheap; already the floor).
- Every brief declares its recommended model in the header.
- **Config note:** the oracle-validator agent uses `model: opus` in `.claude/agents/oracle-validator.md` — an alias that already resolves to the **latest Opus (4.8)**, so it tracks this convention automatically; no version-pin needed.

### Decision log
- Anthony-via-chat decisions during a phase get a `phase_N_decisions.md` entry with timestamp. Validator-readable audit trail.
- Phase 8 D1-D7 + Phase 9 D9-D11 + Phase 10a D10a-1–11 are the pattern examples.

### Brief discipline
- **Investigation-first split** (Phase 8 + 9 standard): §3 of any tuning/calibration/investigation brief is mandatory observation (inventory + baseline) before §4 prescriptive work.
- **Reference-deck principle:** for any structural metric or threshold, prefer derivation from `correct_deck` per pool over universal numbers.
- **Audit-driven fixes over patch-driven** (Phase 9 D10 pattern): when a bug surfaces in a comparison/alias/mapping table, enumerate the full universe of inputs and add all missing mappings — don't patch only the named case.

### External consultation (Grok)
- **Trigger phrase:** "this would change the framework, the calibration philosophy, or a sealed-MTG assumption I'm making."
- **Pattern:** Cowork drafts review request → Anthony carries across → response → Cowork triangulates with Anthony tiebreaking.
- **Don't institutionalize for routine decisions.** Latency tax is real.
- **Grok strength varies by sub-domain.** Strong on community/product/player-behavior questions (Phase 9 scalability cycle; the D10a-11 structural-priors-directional consult). Less strong on framework calibration math (Phase 8 cycle). Treat Anthony's MTG-specific gut as the heaviest vote regardless.

---

## Creator Context (Anthony)
- FP&A Manager: strong SQL, data modeling, ETL, Power BI, DAX.
- Python: emerging — write clear, commented, production-ready code with explanations.
- MBA Finance + Competitive Strategy; probabilistic/EV thinking from 10+ years futures trading.
- MTG Arena player, collector/sealed market interest, plays SOS sealed regularly; also played TMNT sealed (the §5 generalization anchor).
- **Preferred code style:** complete runnable scripts, detailed comments on *what* and *why*, explicit flags on sections needing validation.
- **Preferred feedback style:** direct, critical, surface problems early. Cold hard truth over optimism.

---

## Cowork + Claude Code + Grok Collaboration Model
- **Cowork:** project management, briefs, calibration anchors, diagnostic reasoning, light editing, brief QA, independent verification of reported results. Never runs git.
- **Claude Code:** heavy implementation, multi-file refactors, instrumentation, running validators. Native Windows; runs git freely.
- **oracle-validator subagent (Claude Code):** independent verification of "passed" claims. Read-only. Opus 4.8 (per the 2026-06-13 model convention).
- **Grok (external):** triangulation on framework-level structural decisions per consultation discipline above.
- Anthony decides which surface(s) to engage; lived MTG experience is the heaviest vote when AIs disagree or converge on something his gut flags.

---

## Session Startup Checklist
1. Read `PROJECT_STATE.md` for current state.
2. Confirm working directory: `C:\dev\the-oracle-mtg` (or Cowork mount).
3. Check git status and current branch (PowerShell, not Cowork).
4. Read the most recent brief in the project folder.
5. Confirm scope: which stage / brief / implementation / calibration / diagnosis?
6. If diagnosis: write an investigation brief first.
7. If kicking off any implementation phase: confirm model recommendation, validator gate in brief, brief committed before Claude Code starts.

---

## Next Priorities (as of 2026-08-28)

**The active track is the PPR price forward-test. Sealed and symbolic revival are both deliberately down — do not restart either without a Rule-4 decision.**

1. **Snapshotter liveness monitor — BUILT, NOT LIVE.** Branch `snapshotter-liveness-monitor`, gate-verified, validator CONFIRMED. **It protects nothing until it is merged and registered** (`schtasks /RU SYSTEM`, machine-level `setx /M` mail vars, `--selftest-email`). Tripwire B is unverified in production until then, and alarms degrade to `UNDELIVERABLE` + sentinel — the exact July surface that failed. **This is the only item on the board whose failure mode is permanent:** a dead archive between now and Oct 2 cannot be recovered, because Scryfall bulk is current-snapshot-only.
2. **Reality Fracture (Oct 2) runway — the decisive run.** Build the **supply-gap generator** (D-11) and run it against RF spoilers *as they appear in September*. The ratified kill criterion needs **N ≥ 50 at ≥ 80% power**, and D-14 makes failure to assemble that list *itself* a verdict — so reachability must be known in early September, not on Oct 1. Lock the watchlist **before spoilers**, on a date set in advance; both prior windows died because the lock depended on a session happening.
3. **HOB readout 2026-09-05.** Mechanical. Score the locked N=15 list at all three bars vs `nullHit` and B-obvious. **Expect nothing** — 34.7% power at 5×. Carry the honesty clause; it bears on no verdict.
4. **R3 B-reprint artifact** (owed by Code from `hob_prereg_code_kickoff_2026-08-15.md`). Not blocking — static pre-`t0` data, producible at readout.
5. **`price_snapshotter.rows_from_bulk`** — deferred past `t1` (D-10). Same whole-file-load family as the fixed iterator; ~3.2 GB under `--bulk default_cards`. Fix after 2026-09-05, own branch, demonstrated live run before leaving it unattended.
6. **Stage-2 archetype-signal re-weight** (D10c-16) — the standing sealed lead if sealed ever reopens. Gates set-agnostic/profiler-adapter revival.
7. **Friend Tier-1 demo** — armed passive loop since June, still unanswered. **No user has yet said they would use the sealed tool.** Any resumption of sealed build work should be gated on this.

**The open strategic question, still unanswered:** *what is a validated PPR scanner actually worth to Anthony* — a personal tool used a few times a year, or something others pay for? Every downstream scope decision depends on it and nothing in the repo answers it (`oracle_go_no_go_assessment_2026-08-27.md` §5).

**The diagnosed failure mode (`oracle_go_no_go_assessment_2026-08-27.md`):** the analytical discipline is excellent; **the operating cadence is where this project fails.** Work happens in intense bursts separated by weeks, but a live archive feeding time-boxed forward tests against release dates requires continuity. Two pre-registration windows, nine days of unrecoverable price history, and a five-week-stale remote were all lost in the gaps between sessions — not inside them. **Finish deadline-bound work in the session you start it.**

**Held / not blocking:**
- Streamlit deprecation (`use_container_width`; only blocks if Streamlit is upgraded).
- Bottom-up archetype discovery (Louvain clustering, seed-card expansion).
- `hamming_distance() //2` math, splash key/no-key triage.
- Acceptance-manifest split (PPR-BULK-* live in the profiler manifest; revisit after Oct 2 — D-11 in the R2 kickoff appendix).
- Worktree cleanup: phase-8/9/10a/legacy-archaeology plus `the-oracle-mtg-bulk-iterator`, all safe to `git worktree remove`.
- **Git hygiene, learned the hard way 2026-08-27:** `git merge` **always with `-m`** (a bare merge opens vim); **`git branch -v` after every merge** — the main checkout was left on a feature branch and Commit 1 silently landed there, with `git push origin master` reporting success while pushing nothing.

**Recently completed (audit trail):**
- **2026-08-27/28:** HOB pre-registration **fully locked** (§B N=15 unranked; §C/§D frozen from `hob_power_table_21d_v3`); Oct 2 kill criterion **ratified + amended** (D-12/D-14); bulk-iterator OOM found, re-derived, gate-verified, merged; liveness monitor built (not yet live); 21-day commit backlog cleared; five-week-stale `origin/master` fixed. Record: `steering_2026-08-27_decisions.md` (D-1..D-14).
- 2026-07-20: PPR price-instrumentation harness shipped + merged (`c96b8d5`).
- 2026-07-18: Symbolic revival extractor — **EARNED NEGATIVE**, rested like sealed.
- 2026-07-16: Sealed optimizer **DONE-FOR-NOW**; §5 calendar gate retired.
- 2026-07-10: Marvel Phase B CLOSED (22% capture, taxonomy-bound); Pipeline Integrity brief filed (D-1..D-5 still open).
- 2026-06-05 → 05-14: Phases 10a/10b/10c, Phase 9 profiler viability, Phase 8 LP calibration. See `phase_*_decisions.md`.
