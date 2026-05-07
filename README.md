# The Oracle MTG
 
Personal MTG sealed deckbuilder for Strixhaven Of Sealed (SOS) format. Long-term goal is a multi-format suite (sealed → Standard → broader). Current build is the SOS sealed pipeline.

## Architecture

Multi-stage pipeline:

| Stage | Job | Status |
|---|---|---|
| 0 | Pool ingest from Arena export | Existing |
| 1 | Card quality scorer (vacuum quality per card, hybrid rules + LLM) | **Complete** |
| 2 | Color/archetype selection (rank viable configurations) | In design |
| 3 | Archetype LP (deck construction with synergy + base quality) | Existing LP refactors here |
| 4 | Mana base selection (curve-aware land selection) | Existing logic to refine |
| 5 | Sanity pass (notable exclusions, baseline warnings) | Not yet designed |

## Status (2026-05-07)

- Stage 1: Complete. Hybrid rules+LLM scorer, 28-anchor calibrated (mean error 0.84 on held-out, 0.08 on regression baseline), 252-card SOS pool fully scored.
- Stage 2: In design. Brief at `stage2_color_archetype_selection_brief.md`.
- Stages 3-5: Not yet started.

## Quick reference

- **Vision and product direction:** `Oracle_Project_Vision_v3.md`
- **Stage 1 technical reference:** `stage1_final_status.md`
- **Active phase briefs:** `stage1_phase1*.md`, `stage2_*.md`

## Key source files

| File | Purpose |
|---|---|
| `card_quality_scorer.py` | Stage 1 scorer module — class formulas, ability detection, drawback handling |
| `stage1_card_loader.py` | Scryfall dict → Card object integration |
| `stage1_llm_override.py` | LLM override pathway (confidence-triggered) |
| `role_taxonomy.py` | Archetype engine definitions (24 engines, including 5 SOS) |
| `stage1_holdout_test.py` | 28-anchor held-out validation |
| `stage1_rubric_validator.py` | 10-anchor regression baseline |
| `score_full_sos_pool.py` | Full SOS pool scoring runner |
| `oracle_meta.json` | Pipeline state (last refresh, engines swept/built) |

## Quick start

Requires `oracle_cards.json` (Scryfall bulk data, ~171MB). Gitignored due to size — download fresh via:

```bash
