# The Oracle MTG

A personal Magic: The Gathering **sealed deckbuilding and valuation tool**. Give it a sealed pool; it returns a build and/or surfaces the signals (card quality, archetype options, synergy, confidence) so the player can decide. Began as a Strixhaven (SOS) sealed pipeline; the architecture now supports **onboarding any new set** via an LLM set-profiler workflow. Long-term goal: a multi-format suite (sealed → Standard → broader).

> **📍 For current project status, always read [`PROJECT_STATE.md`](PROJECT_STATE.md) — it is the single source of truth.**
> This README is a stable orientation doc and deliberately avoids dated per-stage status (which is what made the previous version rot). Phase, what's in flight, what's parked, and recent decisions all live in `PROJECT_STATE.md`.

## Two product modes
- **Mode A — Build for me.** Pool in → colors, archetype, and a 23-card maindeck out (a build *guide*; Arena sealed is built by hand).
- **Mode B — Show me the signals.** Card quality, archetype tension, splash candidates, synergy, role coverage — the human decides.

## Architecture — the pipeline

| Stage | Job | Where |
|---|---|---|
| 0 | Pool ingest (Scryfall lookup, normalize) | `stage1_card_loader.py` |
| 1 | Card quality scoring (deterministic rules + confidence-triggered LLM override) | `card_quality_scorer.py`, `stage1_*.py` |
| 2 | Color / archetype selection (rank viable configs) | `stage2_archetype_selector.py` |
| 3 | Deck construction (LP: synergy + base quality + directional structural priors) | `stage3_lp.py`, `stage3_validate.py` |
| 4 | Sideboard / splash justification | _not started_ |
| 5 | Output shaping (Mode A build sheet / Mode B signal panel) | _not started_ |

Stage maturity changes over time — see `PROJECT_STATE.md` for the live calibration status of each stage.

## Per-set onboarding workflow (LLM profiler)

New sets are calibrated via a three-filter workflow rather than hand-tuning:
**LLM set profiler** (nominates archetype-best cards + structural priors, set-aware) → **Stage 1 `base_quality` screen** (objective floor) → **light human edit pass** (~30 min on edge cases).

- **How to onboard a set:** follow [`NEW_SET_ONBOARDING_RUNBOOK.md`](NEW_SET_ONBOARDING_RUNBOOK.md) — exact commands, prerequisites, validation gate, and troubleshooting.
- Code lives in `profiler/` (`run_profiler.py`, `screen.py`, `prompts/`, `validate.py`, `structural_flags.py`, `validate_acceptance.py`).

## Quick start

```bash
pip install anthropic jsonschema          # add --break-system-packages if needed
python refresh_data.py --download-only     # fetch oracle_cards.json (Scryfall bulk ~170MB, gitignored)
export ANTHROPIC_API_KEY=...               # or put it in .env at the repo root

# Profile a set (lowercase Scryfall code):
python -m profiler.run_profiler --set sos --model claude-opus-4-6
```
For a full new-set run, use the runbook above (it covers the screen, edit pass, validation, and artifact discipline).

## Key documents
| Doc | Purpose |
|---|---|
| [`PROJECT_STATE.md`](PROJECT_STATE.md) | **Living state — read first.** Current phase, active briefs, parked work, recent decisions. |
| [`NEW_SET_ONBOARDING_RUNBOOK.md`](NEW_SET_ONBOARDING_RUNBOOK.md) | Step-by-step procedure to onboard a new set. |
| `calibration_framework_2026-05-15.md` | Calibration philosophy (reference decks as baseline; directional structural priors). |
| `ai_tool_governance.md` | How the project is run — the Cowork / Claude Code / Chat / Grok roles and discipline. |
| `oracle-project-SKILL.md` | The context skill loaded at the start of any Oracle session. |

## How this project is run (governance in brief)
Work flows **Chat (idea/architecture) → Cowork (project management + canonical state) → Claude Code (implementation)**, with Grok for narrow MTG-domain spot-checks and Anthony as final tiebreaker. **Cowork never runs git** (it edits files and hands over exact commands); Code runs git, the profiler, and validators. Every "passed" claim is verified against the *committed artifact* via `profiler/validate_acceptance.py` + the `oracle-validator` subagent. Phase work uses git worktrees; briefs precede code. See `ai_tool_governance.md` for the full model.

## Legacy layer
`oracle_app.py` (Streamlit) and the engines under `role_taxonomy.py` / `synergy_graph.py` are the **legacy prototype** (Synergy Finder, Bridge Cards, etc.). The live UI still runs against this layer and will be re-wired once the new pipeline is exposed (see the Mode A orchestrator workstream in `PROJECT_STATE.md`).

---
*Personal project. Not affiliated with Wizards of the Coast. Card data via [Scryfall](https://scryfall.com).*
