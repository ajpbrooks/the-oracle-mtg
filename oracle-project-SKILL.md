---
name: oracle-project
description: >
  Master context skill for The Oracle — an MTG synergy detection and card valuation tool.
  Use this skill at the start of ANY session involving The Oracle project, MTG card analysis,
  sealed pool optimization, the multi-stage pipeline, Stage 1/2/3, card_quality_scorer,
  role_taxonomy code, or any new architectural design work. Also trigger when the user
  mentions SOS sealed, Standard expansion, the Witherbloom/Lorehold/Quandrix/Prismari/Silverquill
  mechanics, Tragedy Feaster, or asks to build/extend any Oracle feature.
---

# The Oracle — Project Context Skill

**Last updated: 2026-05-15** (post-rebuild + Stage 2/3 evaluation; Stage 3 calibration framework drafted, LP coefficient tuning next)

## What The Oracle Is

An MTG decision and valuation tool. Two product modes that share a pipeline:
- **Mode A — Build for me.** Take a sealed pool, return a build (colors, archetype, 23-card deck).
- **Mode B — Show me the signals.** Surface card quality, archetype tension, splash candidates, role coverage — let the human decide.

Success metric: outputs **clearly better** than what an average player/collector would produce alone, while staying fun and practical.

---

## Project Location

- **Working directory on host:** `C:\dev\the-oracle-mtg` (local; migrated off Google Drive 2026-05-08 after `.git` corruption on the cloud-sync mount).
  - **Do not host the project in any cloud-sync folder** (Google Drive, OneDrive, Dropbox). Cloud-sync corrupts `.git` mid-write. GitHub is the cross-machine source of truth.
- **In Cowork:** mounted at `/sessions/<id>/mnt/the-oracle-mtg/`.
- **GitHub:** `https://github.com/ajpbrooks/the-oracle-mtg`. Master branch tracked; worktrees used for isolated phase work.
- **Live UI entrypoint:** `oracle_app.py` (Streamlit) — still runs against legacy synergy graph, will be re-wired once the new pipeline replaces it.

---

## Current Architecture

The project pivoted from a single monolithic synergy graph + LP solver to a **multi-stage sealed pipeline**:

| Stage | Purpose | Status |
|-------|---------|--------|
| Stage 0 | Pool ingest (Scryfall lookup, normalize) | Working — `stage1_card_loader.py` |
| Stage 1 | Card quality scoring (rules + LLM override) | **Calibrated v1** — mean error 0.82 across 29 anchors |
| Stage 2 | Color / archetype selection (top-3 configs) | **Calibrated v1** — 5/6 PASS on corrected real-play anchors (Pool_3 is a known calibration gap) |
| Stage 3 | Deck construction (LP, curve, role coverage) | **v1 merged to master** — 6/6 LP smoke pass; old Hamming-≤-3 gate is 0/6 but retired as the wrong target; new framework drafted (see Stage 3 section); LP coefficient tuning next |
| Stage 4 | Sideboard, splash justification | Not started |
| Stage 5 | Output (build sheet for Mode A; signal panel for Mode B) | Not started |

The legacy synergy graph (NetworkX pickles) is kept as input/reference for Stage 3 but will be substantially restructured as Stage 3 evolves.

---

## Stage 1 — Card Quality Scorer

**Files:** `card_quality_scorer.py`, `stage1_card_loader.py`, `stage1_llm_override.py`, `stage1_rubric_validator.py` (10-anchor regression check), `stage1_holdout_test.py` (29-anchor held-out test).

### Scoring approach
Hybrid: deterministic rules produce a base score plus a confidence; cards below a confidence threshold (~0.65) are routed to the LLM (claude-haiku-4-5) for override. LLM responses are cached in a version-keyed SQLite cache (`llm_cache_stage1.sqlite`) so calibration changes invalidate cleanly.

### Calibrated coefficients
```
ALPHA_CLASS = 1.0    # class-specific rate (creature/wall/removal/etc.)
ALPHA_EVASION = 1.1  # weighted evasion bundle (flying, deathtouch, lifelink, ...)
ALPHA_CA = 0.4       # card advantage potential
ALPHA_MODAL = 0.3    # modal flexibility
ALPHA_SINK = 0.3     # mana sink (X-cost, etc.)
ALPHA_DEF = 0.5      # defensive value (walls / non-wall defenders)
PIP_PENALTY = 0.15   # per colored pip
SMALL_BODY_PENALTY_WEIGHT = 1.0
```

### Class formulas
Creatures, walls, removal, planeswalkers, spells, artifacts, counterspells, sagas. Each has its own rate function; `class_specific_rate(card)` dispatches.

### Calibration history
- 2026-05-01: original 10 generic anchors → mean error 0.08
- Phase 1A added X-cost, planeswalker_rate, spell_rate, lifelink/extended evasion, refined small-body penalty
- Held-out test expanded to 29 anchors (10 generic + 19 SOS + Maestro)
- Current mean error: **0.82**
- Regression threshold for the original 10: **0.20** (validator enforces)

### Validation gates
- `stage1_rubric_validator.py` — ensures Phase 1A+ extensions don't regress the original 10-anchor calibration. Fails if mean drift > 0.20.
- `stage1_holdout_test.py` — exercises new code paths on real cards; reports mean / max / within-band counts.

### Known gap (deferred)
Stage 1's `is_removal` heuristic misses BG pseudo-removal (End of the Hunt, Knockout Maneuver, etc.). Surfaced during Phase 5 Stage 3 validation — Pool_3's LP output had 0 removal because the heuristic doesn't recognize these. Fix queued as a future Stage 1 brief.

---

## Stage 2 — Archetype Selector

**File:** `stage2_archetype_selector.py`. **Anchor data:** `stage2_anchor_pools.json` (6 real-play SOS pools, rebuilt 2026-05-08 from `test pools/SOS Sealed Decklists.xlsx`).

### Six components
1. `ScoredCard` — wraps Stage 1 output for the selector.
2. `tag_archetypes(card)` — assigns archetype tags from oracle text + types.
3. `enumerate_configs(pool)` — generates (colors, archetype) candidate configs.
4. `score_config(config, pool)` — heuristic with 7 axes: card quality, archetype premium (color-identity filtered), removal density, fixers, curve, splash bomb potential, thinness penalty.
5. `splash_candidate_for(config, pool)` — surfaces 3rd-color bombs reachable via fixing.
6. `select_archetypes(pool)` — returns top-3 (colors, archetype) configs.

### Calibration anchors (real Anthony pools, SOS sealed, post-rebuild)

| Pool | Colors | Archetype | Record |
|------|--------|-----------|--------|
| Pool_1 | BW | SOS Silverquill Repartee | 0-2 |
| Pool_2 | BW + R splash | SOS Silverquill Repartee (Maestro splash via Fields of Strife) | 0-2 |
| Pool_3 | BG | SOS Witherbloom Lifegain | 0-2 |
| Pool_4 | RW | SOS Lorehold Flashback | 1-2 |
| Pool_5 | UR | SOS Prismari Opus | 1-2 |
| Pool_6 | RW | SOS Lorehold Flashback | 2-2 |

Total record: 4-12. **Records are documented but NOT used to weight calibration** — too many outside variables (play quality, mulligan luck, matchup variance) confound the build-vs-outcome signal. Anthony's self-assessment is that colors and anchor cards were strong across all 6; utility/engine mix may have been suboptimal.

### Calibrated archetype names (canonical, in code as of commit 71f6b0e)
- `SOS Silverquill Repartee` (WB)
- `SOS Lorehold Flashback` (RW)
- `SOS Witherbloom Lifegain` (BG) — renamed from "Infusion" 2026-05-08
- `SOS Prismari Opus` (UR)
- `SOS Quandrix Increment` (UG) — no anchor pool yet; "Increment" vs "Incremental" naming unresolved but doesn't bite active calibration

### Phase 4 evaluation result (2026-05-08, against corrected anchors)
**5/6 PASS** — Pool_3 (BG Witherbloom) is the failure. The selector ranks BW Silverquill #1 across most pools (over-firing) and BG Witherbloom only ranks #5 in Pool_3's top-10 expansion. The score gap is real (1.09 points), not a name-mismatch artifact (empirically verified: after renaming "Infusion" → "Lifegain", the 5/6 result was identical).

### Known issue — Silverquill over-firing
Stage 2's tagger output skewed Silverquill across all 6 pools during the Phase 3 archetype confirmations (4 of 6 required Anthony to override). In Phase 4 evaluation, Silverquill ranks #1 in 5/6 pools, wrong in 3 of those 5. Pool_5's Prismari margin is 0.01 points — barely passing. Calibration-adjacent fix queued.

### Phase 1E hypothesis (CLEARED 2026-05-08)
Earlier suspicion that the Phase 1E commits (`065a81e`, `27dfd79`, `ba95e11`) tainted calibration because they were partly motivated by the retracted Pool 5 mislabel: **disproven empirically**. Phase 5 LP output averages 2 removal per deck — the LP *under*-selects removal, opposite of the original concern. The Phase 1E commits stay; they are not the cause of Pool_3's failure.

### Retracted: "Pool 5 honest exception" (RETRACTED 2026-05-08)
A prior version of this skill documented Pool_5 as an "honest selector miss" because the underlying pool allegedly had "zero Opus cards." That framing was an artifact of a JSON mislabel — the original Pool_5 JSON tagged the slot as UR Prismari Opus but the actual card data was a BW Silverquill pool (now correctly Pool_1 in the rebuilt anchor set). The post-rebuild Pool_5 is a real UR pool. The honest-exception framing has been deleted from the project's calibration assumptions.

---

## Stage 3 — Deck Construction (v1 Merged; Calibration Framework Reframed)

**Files:** `stage3_lp.py` (~27KB, Phases 3A–3F implemented), `stage3_validate.py` (validation harness with `--smoke-only` and `--pool` flags), `stage3_anchor_pools.json` (6 anchors, `correct_deck` populated; will gain `must_include` lists in the implementation brief that follows the calibration framework).

**Current status:** v1 LP implementation lives on master. The Phase 5 work (commit `cdf5556` on `claude/wonderful-burnell-858f86`) was originally committed on 2026-05-08 but its merge to master was missed at the time — only the anchor rebuild merge (`0f48086`) landed, NOT the LP code. The miss was caught during Phase 6.5 preflight on 2026-05-15 and the three files (`stage3_lp.py`, `stage3_validate.py`, `phase5_evaluation_report_2026-05-08.md`) were retroactively restored to master in a separate commit. Validation harness runs cleanly. Lesson logged: "Phase X complete" claims require verifying master state, not just feature-branch state.

### Phase 5 results (2026-05-08)
- **3A LP smoke gate: 6/6 PASS.** All solvers return Optimal, 23-card outputs, sub-second solve times. The LP mechanically works.
- **Old §7 Hamming-≤-3 gate: 0/6.** The LP's output differs substantially from Anthony's actual decks on every pool. **This result triggered the calibration framework reframing — see next section.**

### Calibration framework (reframed 2026-05-15)
The 0/6 Hamming result triggered a structural rethink. Hamming-distance-to-Anthony's-deck measures *similarity*, not *quality*. Anthony's 4-12 record across the anchor pools and his own self-assessment ("colors and anchor cards strong; utility/engine mix may be off") confirm his decks are not an unbiased gold standard for "what the LP should produce."

The calibration framework was reframed on 2026-05-15. See `calibration_framework_2026-05-15.md` for the full brief. Summary:

- **Primary pass gate (`must_include`):** each pool gets a list of cards the LP MUST include — generated from Anthony's deck's high-quality cards (Stage 1 `base_quality ≥ 7.0`) with manual review. Captures Anthony's strong choices (colors, archetype, anchor cards) without forcing his weak choices (utility mix).
- **Quality gate:** LP output's Stage 1 quality sum must be ≥ Anthony's deck's quality sum. Catches the LP making genuinely worse builds.
- **Structural gate:** four absolute structural metrics (curve shape, removal count, archetype density, role coverage) within per-pool derived bands.
- **Hamming:** reported as context only, not a pass gate. Hamming > 12 triggers human review; nothing else.

New aggregate pass criterion: must_include 100% satisfied AND quality_sum ≥ Anthony's AND structural fail count ≤ 2 across 24 checks AND no pool with Hamming > 12.

The current 0/6 number is correct as reported but reflects the *old* (retired) target. Re-evaluation under the new framework hasn't happened yet — it follows the `must_include` generation implementation brief.

### Known gaps from Phase 5 (queued for LP coefficient calibration)
1. **Curve penalty too weak.** Pool_1 built 11 CMC-2 cards (target ~4). `CURVE_PENALTY_WEIGHT = 0.05` is too low.
2. **Removal under-selection.** Pool_3's LP output had 0 removal. Both Stage 1's `is_removal` heuristic (misses BG pseudo-removal) and the LP's removal weight likely need work.
3. **Archetype density low (39-57%).** v1 tier multipliers don't pull strongly enough toward on-archetype cards.
4. **Pool_2 length asymmetry.** Anthony's Pool_2 deck is 22 spells (intentional sealed build with extra fixing land); LP outputs 23. `hamming_distance()` `//2` math breaks for unequal lengths. Under the new framework, this is less urgent (Hamming is context only) but still worth fixing eventually.
5. **Splash key/no-key divergence.** Phase 4 found Spectacular Skywhale beating Maestro as splash candidate when no LLM API key is present. Calibration should be environment-independent. Triage queued.

### Stage 3 v1 known gaps (from original code review; mostly deferred)
1. `role_coverage_bonus` missing from LP objective. Brief §3 specified tiered role weights with diminishing returns. Deferred to v1.1.
2. `archetype_premium` floor at 1.0 not 0.8 — anti-synergy detection deferred to v2.
3. Greedy fallback doesn't respect splash cap — minor edge case.

---

## Design Philosophy (Non-Negotiable)
- **Anchors before formulas, formulas before code.** No coefficient gets tuned without a numeric target.
- **Briefs before code.** Investigation briefs before fix briefs. Don't reason from the outside about coefficient interactions; instrument and look.
- **Bands only for ratings.** S/A/B/C/noise tiers or coarse 1-10 quality. Never false-precision percentages.
- **Math where possible, honest subjectivity elsewhere.** LP for sealed, scored quality for cards, explicit flags for uncertain calls.
- **Validate relentlessly.** Held-out anchors, real-play pools, regression gates, validator subagent on every "passed" claim.
- **Cold hard truth over optimism.** Surface problems early.

---

## Workflow Discipline

### Briefs and worktrees
- **Briefs:** every phase gets a `.md` brief before code. Briefs live in the project folder and are committed.
- **Worktrees:** isolated phase work uses git worktrees; merged to master via `--no-ff` merge commit so each phase is a visible block in history.
- **Anchors:** every scoring/selection change must be tested against held-out anchors before merge.

### Validator subagent gate
- **`oracle-validator` subagent** lives at `.claude/agents/oracle-validator.md` (project-level) and `C:\Users\ajpbr\.claude\agents\oracle-validator.md` (user-level fallback for the Claude Code worktree-discovery bug — Issue #25816).
- The validator is read-only (Bash, Read, Grep, Glob; no Edit/Write), runs on Opus 4.6, and verifies specific claims with structured CLAIM / EVIDENCE / VERDICT / CONFIDENCE / NOTES output.
- **Every implementation phase that ends with a "passed" or "working" claim MUST invoke the validator on specific testable sub-claims before declaring done.** This pattern caught real defects across Phases 3, 4, and 5 (e.g., confirming that the Witherbloom-Infusion-vs-Lifegain rename did NOT mask Pool_3's score gap — the score gap was independently real).
- Treat skipping the validator gate as a regression in discipline.

### Git from Cowork — hard rule
- **Never run `git` commands from inside Cowork mode.** Two `.git` index corruption incidents (one on Google Drive, one on local virtiofs) trace to running git through Linux/cowork against the Windows filesystem.
- The fix is workflow: Cowork edits files; Claude Code or PowerShell on the Windows side runs all git operations. The 30 seconds saved by running `git commit` from Cowork is not worth the 5-30 minute recovery from a corrupted index.

### Model selection in handoffs
- **Sonnet 4.6 (with extended thinking)** is the default for implementation work — executing well-specified briefs, running validators, multi-file refactors.
- **Opus 4.6** for reasoning-about-correctness work — architectural decisions, calibration triage, validation. The validator subagent runs Opus by default.
- Every brief should declare a recommended model in its header.

### Diagnosis errors
- When Cowork diagnoses a failure from outside the code, write an *investigation* brief first and let Claude Code instrument the actual cause before writing a fix brief. Cowork has been wrong at least three times on this pattern (Phase 1E, Phase 1E revision, the Pool 5 LLM gap that turned out to be a JSON mislabel).
- Treat prior Claude Code reports as claims requiring verification, not ground truth. Phantom-pass reports happened three times in pre-validator sessions.

---

## Creator Context (Anthony)
- FP&A Manager: strong SQL, data modeling, ETL, Power BI, DAX.
- Python: emerging — write clear, commented, production-ready code with explanations.
- MBA Finance + Competitive Strategy; probabilistic/EV thinking from 10+ years futures trading.
- MTG Arena player, collector/sealed market interest, plays SOS sealed regularly.
- **Preferred code style:** complete runnable scripts, detailed comments on *what* and *why*, explicit flags on sections needing validation.
- **Preferred feedback style:** direct, critical, surface problems early. Cold hard truth over optimism.

---

## Cowork + Claude Code Collaboration Model
- **Cowork (this surface):** project management, briefs, calibration anchors, diagnostic reasoning, light editing. Never runs git.
- **Claude Code:** heavy implementation, multi-file refactors, instrumentation, running validators, diagnosis from inside the code. Native Windows; runs git freely.
- **oracle-validator subagent (within Claude Code):** independent verification of "passed" claims. Read-only.
- Anthony decides which surface to use; Cowork hands off briefs to Claude Code, Claude Code reports back with validator-confirmed results that Cowork digests into the next brief.

---

## Session Startup Checklist
1. Confirm working directory: `C:\dev\the-oracle-mtg` (or the equivalent Cowork mount under `/sessions/<id>/mnt/the-oracle-mtg/`).
2. Check git status and current branch.
3. Read the most recent brief in the project folder to see where the last session left off.
4. Confirm scope: which stage are we working on, and is it a brief / implementation / calibration / diagnosis task?
5. If diagnosis: write an investigation brief first.
6. If kicking off any implementation phase: confirm the model recommendation, confirm the validator gate is in the brief, and confirm the brief is committed before Claude Code starts.

---

## Next Priorities (as of 2026-05-15)

Priority order, derived from `calibration_framework_2026-05-15.md` §10:

1. **`must_include` generation + schema update implementation brief.** Operationalize the calibration framework: generate the per-pool `must_include` lists (Stage 1 quality scoring + Anthony's review), update `stage3_anchor_pools.json` to schema 1.2 with the new fields, update the validation harness to enforce the new pass criteria. ~1-2 sessions.
2. **LP coefficient calibration brief.** Tune `CURVE_PENALTY_WEIGHT`, archetype premium, splash tax against the new framework. The four Phase 5 gaps (curve, removal, archetype density, length asymmetry) are addressed here. ~1-2 sessions.
3. **Stage 1 `is_removal` extension.** Add BG pseudo-removal patterns (End of the Hunt, Knockout Maneuver, etc.). Smaller scope, ~1 session.
4. **Stage 2 Silverquill over-firing fix.** Investigate why Silverquill payoffs trigger on so many non-Silverquill cards. ~1 session.
5. **Per-set calibration overlay (longer-term direction).** Replace hardcoded structural targets (≥3 removal, ≥60% density) with set-specific calibration derived from analyzing each new set's card distribution and mechanics. Likely architecture: agent or coordinated agent team that profiles a new set (by card type and mechanic) and emits prescriptions like "this set's removal density is 1.2× standard." Connects to the existing "two-tier format-overlay architecture for Stage 1" roadmap item. Not next; on the horizon.
6. **Mode A orchestrator design.** Depends on Stage 3 being calibrated. Real product work after the calibration sequence completes.

**Held / not blocking:**
- Streamlit deprecation (`st.components.v1.html` removal) — only blocks if/when we re-wire the UI to the new pipeline.
- Legacy `_diag_pool*.py` and `_build_anchor_pools.py` scripts — archived to `legacy/diag_2026-05-pre-rebuild/`; reference material only.
- Bottom-up archetype discovery (Louvain clustering, seed-card expansion) — roadmap, not active.
- `hamming_distance()` `//2` math fix for unequal-length decks — needed for clean Pool_2 reporting; lower priority under the new framework where Hamming is context only.
- Splash key/no-key environment divergence — separate triage needed.
