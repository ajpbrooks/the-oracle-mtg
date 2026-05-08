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

**Last updated: 2026-05-07** (post-migration to Google Drive + GitHub; Stage 1 calibrated, Stage 2 v1 calibrated, Stage 3 LP refactor next)

> ⚠️ **STALE — partial corrections in progress (2026-05-08).**
> This skill is partly out of date pending an anchor-data rebuild. Specifically:
> - **Project location** has moved from Google Drive to a local folder (`C:\dev\the-oracle-mtg`). Google Drive and OneDrive paths are deprecated.
> - **Stage 2 anchor count and pass rate** below are wrong. Only 2 of the 5 JSON pools match real plays; the rest are synthetic or mislabeled. The Excel has 6 real (pool, deck) pairs that need to be ingested. The "4/5 PASS" metric was measured against a partly-fake anchor set and must be re-measured.
> - **Stage 2 "Honest exception — Pool 5"** below is bogus. It was based on a JSON mislabel (Pool_5 was tagged UR Prismari Opus but the actual pool is BW Silverquill). Do not use it as a calibration assumption.
> - **Stage 3** is no longer "not started" — a v1 implementation exists on branch `claude/quirky-tesla-65f354` (commit `6815731`), unmerged, pending the anchor rebuild before validation can run.
> - The full corrected state will land here after the rebuild + Stage 2 re-eval + Stage 3 validation. Until then, treat the sections below as historical context, not ground truth.

## What The Oracle Is
An MTG decision and valuation tool. Two product modes that share a pipeline:
- **Mode A — Build for me.** Take a sealed pool, return a build (colors, archetype, 23-card deck).
- **Mode B — Show me the signals.** Surface card quality, archetype tension, splash candidates, role coverage — let the human decide.

Success metric: outputs **clearly better** than what an average player/collector would produce alone, while staying fun and practical.

---

## Project Location

- **Working directory on host:** `C:\dev\the-oracle-mtg` (local; migrated off Google Drive 2026-05-08 after `.git` corruption on the cloud-sync mount).
  - **Do not host the project in any cloud-sync folder** (Google Drive, OneDrive, Dropbox). Cloud-sync corrupts `.git` mid-write. GitHub is the cross-machine source of truth; the local folder holds the LLM caches and `.env`. Both prior cloud locations have been deleted.
- **In Cowork:** mounted at `/sessions/<id>/mnt/the-oracle-mtg/`.
- **GitHub:** repo set up 2026-05-06; master branch tracked, worktrees used for isolated phase work.
- **Live UI entrypoint:** `oracle_app.py` (Streamlit) — still runs against legacy synergy graph, will be re-wired once the new pipeline replaces it.

---

## Current Architecture (as of 2026-05-07)

The project pivoted from a single monolithic synergy graph + LP solver to a **multi-stage sealed pipeline**:

| Stage | Purpose | Status |
|-------|---------|--------|
| Stage 0 | Pool ingest (Scryfall lookup, normalize) | Working — `stage1_card_loader.py` |
| Stage 1 | Card quality scoring (rules + LLM override) | **Calibrated v1** — mean error 0.82 across 29 anchors |
| Stage 2 | Color / archetype selection (top-3 configs) | **Calibrated v1** — pass rate ⚠️ STALE pending anchor rebuild (prior "4/5 PASS" was measured against partly-fake anchors) |
| Stage 3 | Deck construction (LP, curve, role coverage) | **v1 implemented** on branch `claude/quirky-tesla-65f354` (commit `6815731`); validation blocked on anchor rebuild |
| Stage 4 | Sideboard, splash justification | Not started |
| Stage 5 | Output (build sheet for Mode A; signal panel for Mode B) | Not started |

The legacy synergy graph (NetworkX pickles) and `sealed_optimizer_lp.py` are kept as inputs/reference for Stage 3 but will be substantially restructured.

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

---

## Stage 2 — Archetype Selector

**File:** `stage2_archetype_selector.py`. **Anchor data:** `stage2_anchor_pools.json` ⚠️ STALE — currently 5 pools, only 2 of which match real plays (Pool_2 real, Pool_5 mislabeled-but-real, Pool_1/3/4 synthetic or half-decks). The Excel `test pools/SOS Sealed Decklists.xlsx` has 6 real (pool, deck) pairs that need to be ingested. Rebuild in progress 2026-05-08.

### Six components
1. `ScoredCard` — wraps Stage 1 output for the selector.
2. `tag_archetypes(card)` — assigns archetype tags from oracle text + types.
3. `enumerate_configs(pool)` — generates (colors, archetype) candidate configs.
4. `score_config(config, pool)` — heuristic with 7 axes:
   - card quality
   - archetype premium (color-identity filtered)
   - removal density
   - fixers
   - curve
   - splash bomb potential
   - thinness penalty
5. `splash_candidate_for(config, pool)` — surfaces 3rd-color bombs reachable via fixing.
6. `select_archetypes(pool)` — returns top-3 (colors, archetype) configs.

### Calibration anchors (real Anthony pools, SOS sealed)
1. BW off-archetype (loose Silverquill), conf 3, went 0-2
2. BW + R splash via Fields of Strife (Molten-Core Maestro), conf 3, went 0-2
3. BG Witherbloom Infusion, conf 2, went 0-2
4. RW Lorehold Flashback (with Capstone), conf 2, went 1-2
5. UR Prismari Opus (close call vs BG Dellian Fel), conf 1, went 1-2
6. RW Lorehold Flashback, conf 3, went 2-2

Total record: **4-12**. Tournament context is bad; that's a feature, not a bug — the anchors capture what real decisions look like, not what idealized ones do.

### ~~Honest exception — Pool 5~~ (RETRACTED 2026-05-08)
The previous "Pool 5 zero Opus cards" framing was **wrong**. It was an artifact of a JSON mislabel: stage2_anchor_pools.json tagged Pool_5 as UR Prismari Opus, but the actual underlying pool (Excel Sheet 1) is BW off-archetype Silverquill. The 0.13 synergy density that previously triggered a "Stage 1 LLM gap" investigation was caused by the mislabel, not by Stage 1. This honest-exception section is **deleted from the project's calibration assumptions**; do not reference it.

---

## Stage 3 — Deck Construction (v1 Implemented, Unmerged)

**Status:** v1 implementation lives on branch `claude/quirky-tesla-65f354` (commit `6815731`). Files: `stage3_lp.py` (~27KB, Phases 3A–3F), `stage3_validate.py` (validation harness with `--smoke-only` and `--pool` flags), `stage3_anchor_pools.json` (5-pool scaffold, `correct_deck` arrays empty pending rebuild).

**Implemented (per brief):** hard constraints, curve linearization, splash tax, lean modifier, archetype premium, full §5 rationale schema.

**Known gaps from code review (do not merge until addressed or explicitly deferred):**
1. `role_coverage_bonus` missing from LP objective. Brief §3 specified tiered role weights with diminishing returns. Decision deferred to v1.1 — let validation surface whether it matters.
2. `archetype_premium` floor at 1.0 not 0.8 — anti-synergy detection deferred to v2.
3. Greedy fallback doesn't respect splash cap — minor edge case.
4. Phase gates 3B–3E require `correct_deck` data which doesn't exist yet; calibration validation is blocked on the anchor rebuild.

**Next:** anchor rebuild (Phase 3 of the 2026-05-08 plan) → Stage 2 re-eval → run `stage3_validate.py` → triage.

---

## Design Philosophy (Non-Negotiable)
- **Anchors before formulas, formulas before code.** No coefficient gets tuned without a numeric target.
- **Briefs before code.** Investigation briefs before fix briefs. Don't reason from the outside about coefficient interactions; instrument and look.
- **Bands only for ratings.** S/A/B/C/noise tiers or coarse 1-10 quality. Never false-precision percentages.
- **Math where possible, honest subjectivity elsewhere.** LP for sealed, scored quality for cards, explicit flags for uncertain calls.
- **Validate relentlessly.** Held-out anchors, real-play pools, regression gates.
- **Cold hard truth over optimism.** Surface problems early.

---

## Workflow Discipline
- **Briefs:** every phase gets a `.md` brief before code. Briefs live in the project folder and are committed.
- **Worktrees:** isolated phase work uses git worktrees; merged to master via merge commit.
- **Anchors:** every scoring/selection change must be tested against held-out anchors before merge.
- **Diagnosis errors:** when I diagnose a failure from outside the code (e.g., "Pool 5 is failing because Opus is underrated"), Anthony's instruction is to write an *investigation* brief first and let Claude Code instrument the actual cause before writing a fix brief. I have been wrong twice on this pattern (Phase 1E and its revision).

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
- **Cowork (this surface):** project management, briefs, calibration anchors, diagnostic reasoning, light editing.
- **Claude Code:** heavy implementation, multi-file refactors, instrumentation, running validators, diagnosis from inside the code.
- Anthony decides which to use; Cowork hands off briefs to Claude Code, Claude Code reports back with results that Cowork digests into the next brief.

---

## Session Startup Checklist
1. Confirm working directory: `C:\dev\the-oracle-mtg` (or the equivalent Cowork mount under `/sessions/<id>/mnt/the-oracle-mtg/`).
2. Check git status and current branch — uncommitted work from a prior session? On master or a feature branch?
3. Read the most recent brief in the project folder to see where the last session left off.
4. Confirm scope: which stage are we working on, and is it a brief / implementation / calibration / diagnosis task?
5. If diagnosis: write an investigation brief first.
6. Treat any prior Claude Code reports as claims requiring verification — last session had three cases of inaccurate self-reports (phantom phase-gate passes, retracted Pool 5 LLM gap, files reported committed that lived only in OneDrive).

---

## Next Priorities (as of 2026-05-08)
1. **Anchor data rebuild** (active). Extract 6 sheets from `test pools/SOS Sealed Decklists.xlsx`, normalize card names (handle DFCs), match Scryfall, derive each pool's `expected_main_colors` and `expected_archetype` from the deck mana base + archetype payoffs, regenerate `stage2_anchor_pools.json` and `stage3_anchor_pools.json` (with `correct_deck` populated from each sheet's column 4).
2. **Re-run Stage 2 evaluation** against the corrected 6-pool anchor set; report actual pass rate.
3. **Run `stage3_validate.py`** against corrected anchors; triage per Stage 3 brief §7. Phase gates 3B–3E will run for the first time.
4. **Decide on `role_coverage_bonus`** based on validation evidence — implement now, defer to v1.1, or drop.
5. **Two-tier format-overlay architecture for Stage 1** — how does the scorer specialize for a given Standard set without forking the rubric? Held until Stage 3 calibration lands.
6. **Streamlit deprecation** still pending from the legacy stack (`st.components.v1.html` removal) — only blocks if/when we re-wire the UI to the new pipeline.

**Held / not blocking:**
- Diagnostic scripts from Phase 1E investigations (uncommitted; keeping for reference, not yet decided whether to fold into the holdout test or delete).
- Bottom-up archetype discovery (Louvain clustering, seed-card expansion) — roadmap, not active.
