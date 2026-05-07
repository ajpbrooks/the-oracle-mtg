---
name: oracle-project
description: >
  Master context skill for The Oracle — an MTG synergy detection and card valuation tool.
  Use this skill at the start of ANY session involving The Oracle project, MTG card analysis,
  synergy graph work, PPR (Price-to-Power Ratio) scanning, sealed pool optimization, or
  role_taxonomy code. Also trigger when the user mentions TMNT cards, Mutagen engine,
  old-card revival detection, or asks to build/extend any Oracle feature. This skill captures
  project state, design philosophy, validated decisions, and session startup checklist so
  context never needs to be manually re-pasted.
---

# The Oracle — Project Context Skill

**Last updated: 2026-04-26** (state sync — all 19 core engines + 5 SOS engines now graphed; sealed LP partially fixed; engine audit harness shipped)

## What The Oracle Is
An MTG decision and valuation tool with two non-negotiable MVP features:
1. **Synergy Graph + Old-Card Revival Detection** — Identifies cards from MTG's full history that gain new value when new sets drop. Detects mechanical synergies, keyword overlaps, type interactions, and revival opportunities via Oracle text analysis.
2. **Price-to-Power Ratio (PPR) Scanner** — Flags undervalued cards by comparing current non-foil market price against estimated mechanical power. Goal: genuine edges, not noise.

Success metric: outputs **clearly better** than what an average player/collector would produce alone, while staying fun and practical.

---

## Project Location
- **Working directory on host:** `C:\Users\ajpbr\OneDrive\Desktop\The Oracle MTG`
- In Cowork this is mounted at `/sessions/<id>/mnt/Desktop--The Oracle MTG/`
- In Claude Code: open the same Desktop folder as the project root
- **Live UI entrypoint:** `oracle_app.py` (Streamlit)

---

## Current State (2026-04-26)

### What's Built and Working
- **Scryfall data pipeline**: `oracle_cards.json` (171MB, 37,238 cards) + `default-cards.json`. Refresh via `refresh_data.py` / `data_manager.py`. State tracked in `oracle_meta.json`.
- **Role taxonomy v2+**: `role_taxonomy.py` (~332KB, grew from 258KB) — primary roles, implicit events, tribal, Mutagen engine, and ALL_ENGINES registry (19 archetypes).
- **Hybrid classifier**: `hybrid_classifier.py` + `llm_classifier.py` + `config.py`. Regex-first, LLM-fallback for ambiguous cards. SQLite cache at `llm_cache.sqlite` (~202MB warm), usage log at `llm_usage.jsonl`.
- **Sweep engine**: `sweep_engine.py` runs any engine across full Scryfall data. Output: `<engine>_sweep.csv` (~10MB each). **All 24 sweep CSVs refreshed 2026-04-25** (19 core + 5 SOS experimental).
- **Synergy graphs**: `synergy_graph.py` builds NetworkX graphs from sweep output. **24 graphs pickled as of 2026-04-23**: all 19 core engines + 5 SOS Strixhaven college engines. **Note: a full batch rebuild is planned once the hybrid LLM classification pass is confirmed complete — existing pkls may be stale.**
- **Sealed optimizer (LP)**: `sealed_optimizer_lp.py` (~95KB) — PuLP linear program with a `ModifierSet` API (colors, budget, must_include, stubbed gameplan/format). Wired into the UI. **Partially fixed (2 of 6 modeling flaws patched 2026-04-16) — see active issues.**
- **Engine audit harness**: `audit_engine.py` + `ENGINE_AUDIT.md` (shipped 2026-04-18). 7-check CI gate required before any engine ships. Catches tier pyramid inversion, B+ breadth overflow, single-role flooding, escalation rate runaway, dead escalation markers, universal-staple pollution, and known-carrier coverage gaps.
- **Streamlit UI**: `oracle_app.py` (~97KB). Running. Imports: `synergy_graph`, `role_taxonomy`, `sealed_optimizer_lp`.
- **Validation harness**: `validate_3_synergies.py`, `engine_validation_report.txt` (70KB), `smoke_test_engines.py`, `smoke_test_new_engines.py`, `smoke_test_tmnt_engines.py`, `smoke_test_sos_engines.py`, `ppr_validation_report.py`, `proxy_test_revival.py`, `generate_validation_report.py`.
- **Calibration layer**: `calibrate_mutagen.py` + `calibration_report.txt`.
- **Roadmap**: `ROADMAP.md` tracks deferred work (e.g., ModifierSet UI waits for Constructed mode).

### Live Python Files (23 after 2026-04-18 additions)
UI: `oracle_app.py`
Core: `role_taxonomy.py`, `synergy_graph.py`, `sealed_optimizer_lp.py`
Classifier stack: `hybrid_classifier.py`, `llm_classifier.py`, `config.py`
Data pipeline: `data_manager.py`, `refresh_data.py`, `load_full_mtg.py`
Sweeps: `sweep_engine.py`, `sweep_mutagen.py` (possibly superseded — see `backups/legacy/MANIFEST.md`)
Validation/tests: `validate_3_synergies.py`, `smoke_test_engines.py`, `smoke_test_new_engines.py`, `smoke_test_tmnt_engines.py`, `smoke_test_sos_engines.py`, `generate_validation_report.py`, `ppr_validation_report.py`, `proxy_test_revival.py`, `calibrate_mutagen.py`
Engine QA: `audit_engine.py`
Utilities: `ppr_scanner.py`, `mutagen_deck_builder.py`

### Archived (`backups/legacy/`, 2026-04-15)
All `oracle_engine_v*` (v2 through v12_final), all `sealed_optimizer_v*` (v1 through v4_fixed) and original `sealed_optimizer.py`, both `sealed_simulator*`, all `revival_scorer*`, `synergy_parser.py`. See `backups/legacy/MANIFEST.md` for rationale.

### Active Issues (as of 2026-04-26)
1. **Sealed LP — C(n,2) pair-bonus explosion (#1 of 6):** Highest-distortion remaining flaw. Plan: replace intra-cluster pair bonuses with a concave cluster value `v·(1 - ρ^k)`, linearized via binary tiers. Not yet implemented. The 2026-04-14 failure LP dumps haven't been re-tested against the 2026-04-16 patches — do that before declaring them closed.
2. **Streamlit deprecation (~5 weeks).** `st.components.v1.html` removed 2026-06-01, `use_container_width` already past sunset. Non-fatal, active time-bomb.
3. **`role_taxonomy.py` at 332KB** — active development has grown it; refactor candidate when growth stabilizes.
4. **Full graph rebuild pending** — all 19 core graphs exist but may be stale (built before LLM classification pass was complete). Do not extend individual graphs until the full batch rebuild is done.

---

## Design Philosophy (Non-Negotiable)
- **Protect MVP scope**: Synergy Graph + PPR first. Challenge any feature that doesn't directly strengthen these two.
- **Bands only for ratings**: High/Medium/Low or S/A/B/C/noise tiers. Never false-precision percentages.
- **Math where possible, honest subjectivity elsewhere**: LP for sealed, graph weights for synergy, explicit flags for uncertain scores.
- **Complexity management**: If a feature makes the tool harder to use or maintain without clear payoff, kill it.
- **Fun + edge**: Flag when optimizing risks burnout, format bans, or power creep issues.
- **Validate relentlessly**: Test against known synergy pairs, real sealed pools, historical undervalued cards.

---

## Technical Stack (as of 2026-04-26)
| Layer | Tool | Status |
|-------|------|--------|
| Card data | Scryfall Oracle Cards bulk JSON | Working — 37,238 cards loaded, refresh pipeline live |
| Classification | `role_taxonomy.py` (regex) + hybrid LLM fallback | Working — SQLite-cached (~202MB) |
| Synergy graph | NetworkX (24 pickled archetype graphs) | Working — rebuild pending after LLM pass confirmation |
| Sealed optimizer | PuLP LP (`sealed_optimizer_lp.py`) | Partially fixed — 2 of 6 flaws patched; #1 C(n,2) explosion next |
| Engine audit | `audit_engine.py` (7-check CI gate) | Working — required for all new engines |
| LLM layer | Claude via `llm_classifier.py` | Working — spend-capped |
| UI | Streamlit (`oracle_app.py`) | Running — deprecation time-bomb (~5 weeks) |
| Cache | SQLite (`llm_cache.sqlite`) | Warm |
| Primary language | Python | Active |

---

## Scoring Model (role_taxonomy.py)

### Tier Thresholds (Mutagen Engine — reference point; other engines have their own)
| Tier | Score |
|------|-------|
| S | ≥ 4.0 |
| A | ≥ 2.5 |
| B | ≥ 1.2 |
| C | ≥ 0.3 |
| noise | < 0.3 |

### Score Formula
```
score = primary_role_score + implicit_event_score + tribal_score
primary_role_score = Σ(role_weight × type_bonus × confidence) × multi_role_bonus^(roles-1)
implicit_event_score = Σ(event_weight × type_bonus × confidence) × 0.6
tribal_score = caring_score × 0.5 + being_bonus (0.2 flat)
```

### Type Bonuses
- MULTIPLIER: ×2.5 (replacement effects that scale with loop)
- REPEATED: ×1.5 (triggers multiple times per game)
- ONE_SHOT: ×1.0 (ETB or single activation)

### PPR Formula
```python
ppr = price_usd / (score + 0.1)
# Lower PPR = better value relative to power
# 0.1 floor prevents division-by-zero on score=0 cards
```

---

## The Mutagen Engine (Core Validation Target)
Loop: **Generate Mutagen token → Sacrifice artifact (pay {1}, tap, sac) → Place +1/+1 counter → Amplify counter placement → Payoff from counters/size**

Six primary roles: `token_generation`, `sacrifice_outlet`, `counter_placement`, `counter_amplification`, `counter_payoff`, `artifact_synergy`

Four implicit events produced each cycle: `artifact_leaves_bf`, `artifact_etb`, `sacrifice_trigger`, `creature_grows`

Tribal types: Mutant, Turtle, Ninja

---

## Known Validated Synergy Patterns (Reference for Testing)
- **Token doubler + token generator**: Replacement effects ("if one or more tokens would be created... plus one additional") pair with any token creation trigger.
- **Proliferate + counter placement**: Proliferate extends any +1/+1 counter loop.
- **Artifact ETB trigger + Mutagen token creation**: Any "whenever an artifact enters" trigger fires on every Mutagen token creation.
- **Sacrifice outlet cost reducer**: "Activated abilities of artifacts cost {1} less" effectively doubles Mutagen throughput (removes the {1} activation cost).

---

## Creator Context
- FP&A Manager: strong SQL, data modeling, ETL, Power BI, DAX.
- Python: emerging — write clear, commented, production-ready code with explanations.
- MBA Finance + Competitive Strategy; probabilistic/EV thinking from 10+ years futures trading.
- MTG Arena player, collector/sealed market interest.
- **Preferred code style**: Complete runnable scripts, detailed comments on *what* and *why*, explicit flags on sections needing validation.
- **Preferred feedback style**: Direct, critical, surface problems early. Cold hard truth over optimism.

---

## Session Startup Checklist
1. Confirm project directory: `Desktop\The Oracle MTG` (Cowork) or open same folder in Claude Code.
2. Check `oracle_meta.json` for last Scryfall refresh timestamp. Refresh via `refresh_data.py` if stale.
3. Read `ROADMAP.md` for deferred work status.
4. Check `sealed_solver_errors.log` and `streamlit_crash.log` for open issues before starting new work.
5. Confirm scope: Synergy Graph/PPR work (MVP) or a secondary feature?

---

## Next Priorities (as of 2026-04-26)
1. **Streamlit API migration** (time-bomb — `st.components.v1.html` removed 2026-06-01, ~5 weeks out).
2. **Sealed LP fix #1: C(n,2) explosion** — implement concave cluster value to replace runaway pair bonuses.
3. **Full 19-engine graph rebuild** — batch re-run once hybrid LLM classification pass is confirmed complete; existing pkls potentially stale.
4. **Re-test 2026-04-14 LP failure dumps** against the 2026-04-16 patches before closing that bug.
5. **`role_taxonomy.py` refactor pass** — 332KB and growing; schedule when active development stabilizes.

**Open design decisions (not blocking):**
- Utility card scoring in sealed LP (removal/draw/tricks score low in engine model) — Option C (LP necessity constraints) is leading candidate; revisit with real practice run examples.
- SOS Strixhaven college engines — 5 exist (swept + graphed) but keep/drop not decided.
- Bottom-up archetype discovery — top-down only today; Louvain clustering + seed-card expansion are roadmap candidates.

**Highest-risk open assumption**: Whether the current regex + LLM-fallback classifier is accurate enough that synergy graph edges are trustworthy at scale (37k cards × multiple archetypes). Validation reports exist — review them before investing more in graph coverage.
