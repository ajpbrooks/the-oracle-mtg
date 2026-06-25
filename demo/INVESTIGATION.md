# §1 Investigation — Mode A Thin-Slice Demo (committed before build)

Date: 2026-06-25 · Branch: `demo-mode-a` (worktree `C:/dev/the-oracle-mtg-demo-mode-a`) · Model: Opus 4.8

Light investigation per the kickoff §1 — confirm shapes, then build. All facts below were
read live from the repo / a real end-to-end `run_spine` call (Pool_1), not from summaries.

---

## (a) `run_spine` output shape on a real SOS pool — CONFIRMED

`orchestrator.run_spine(pool["cards"], build="top")` on `stage2_anchor_pools.json` `Pool_1`
(82 cards) returned `errors == []`, one build, `lp_status == "Optimal"`, 23-card deck.

Top-level keys:
```
pool_size, stage2_configs[], builds[], errors
```

`builds[0]` keys:
```
config, lp_status, solve_time_s, deck (23 card-name strings, dupes allowed), splash_flags, rationale
```

`builds[0].config` (the adapted Stage-3 config — `_s2_to_s3_config`):
```
colors[list], splash_color[scalar|None], archetype, lean,
_dropped_splash, _stage2_rank, _stage2_viability, _lean_source
```
Live Pool_1: `{colors:['B','W'], splash_color:'G', archetype:'SOS Silverquill Repartee',
lean:'aggro', _lean_source:'auto-derived', _stage2_rank:1, _stage2_viability:9.33}`

`stage2_configs[i]` (raw Stage 2 `select_archetypes` output, per config) keys:
```
rank, main_colors[list], splash_colors[list], archetype, viability_score,
card_count_in_colors, high_score_card_count, archetype_card_count,
removal_density, fixers_available, curve_coverage, color_alignment, reasoning
```
The **`reasoning` string is present and rich** — this is the v1 `why`. Live Pool_1 #1:
> "Solid card quality (avg top-23: 6.7). Strong SOS Silverquill Repartee core (15 tagged,
> avg quality 7.2). Good removal (6 spells). 4 dual land(s) available. Splash + G splash for
> Glorious Decay (8.1) via Titan's Grave."

`builds[0].rationale` carries `curve_distribution` (CMC bucket histogram 1..7, e.g.
`{1:5,2:10,3:4,4:4,5:0,6:0,7:0}`), `role_coverage`, `selected_with_reasoning`, `close_cuts`,
`splash_candidates_considered`, `extreme_flags` — useful for the templated deck-summary line.

**Implication for the view-model:** `builds[0].deck` is a list of card **names only** (with
dupes, e.g. `Thornfist Striker` ×2). To render `{name,cmc,type,qty}` and to count colored pips
for the manabase stub, the view-model needs a per-card lookup. The deck names are all drawn from
the input pool, so `build_view_model` takes a second arg — a `{name: scryfall_dict}` index built
from the resolved pool — alongside `run_spine_result`. (The kickoff's `build_view_model(result)`
is indicative; the contract genuinely needs per-card cmc/type/mana_cost, which `run_spine` does
not return. This is an honest, minimal extension, not a pipeline change.)

## (b) Offline name lookup via `oracle_cards.json` — CONFIRMED, zero network

`oracle_cards.json` is the Scryfall "Oracle Cards" bulk: a JSON **list** of card dicts, one per
oracle name. Each dict is the **same Scryfall shape** as `stage2_anchor_pools.json` `cards[]`
(verified key-for-key) — exactly what `run_spine` / `load_pool` consume. Resolution mirrors the
existing in-repo pattern `removal_depth.build_card_index`:

```
name -> scryfall_dict, with a front-face fallback: idx.setdefault(name.split(" // ")[0], card)
```

The adapter adds case-insensitive matching on top (lowercased key map). Pure file read,
**no Scryfall API / network calls** — the file is the local bulk, read once into a dict index.

**Worktree data caveat (important):** `oracle_cards.json` (176 MB) and `default-cards.json`
(547 MB) are **git-ignored** (`.gitignore`: "Large Scryfall data (regenerable via
refresh_data.py)"). They live only in the **main checkout**, never in a fresh worktree.
`stage2_anchor_pools.json` IS tracked, so the 6 presets are present in the worktree.
The demo resolves `oracle_cards.json` via a small candidate search:
1. `ORACLE_DEMO_DATA_DIR` env override, then
2. repo root (`Path(__file__).parent.parent` — correct once merged to the main checkout), then
3. the **git common-dir parent** (`git rev-parse --git-common-dir` → `…/.git` → parent =
   main checkout) — so the demo runs from the worktree against the main checkout's data with
   **zero 176 MB copy**. Verified: from this worktree the fallback resolves
   `C:/dev/the-oracle-mtg/oracle_cards.json`.

## (c) Per-card render fields — CONFIRMED

Each resolved card dict carries everything render + manabase-stub need:
`name`, `mana_cost` (e.g. `"{1}{U}"`), `cmc` (float), `type_line`, `colors`, `color_identity`,
`oracle_text`. Colored pips for the stub are counted from `mana_cost` with the same `{X}`
token regex `ScoredCard.pip_count_in_color` uses (re-derived in the view-model, not imported,
to keep the adapter self-contained and pipeline-untouching).

---

## Presets

The 6 SOS preset pools = `Pool_1 … Pool_6` in `stage2_anchor_pools.json` (`pools[]`), each with
`cards[]` (80–83 raw dicts) + `expected_main_colors` / `expected_archetype` metadata:

| pool | expected | n cards |
|---|---|---|
| Pool_1 | BW SOS Silverquill Repartee | 82 |
| Pool_2 | BW SOS Silverquill Repartee | 80 |
| Pool_3 | BG SOS Witherbloom Lifegain | 83 |
| Pool_4 | RW SOS Lorehold Flashback | 81 |
| Pool_5 | RU SOS Prismari Opus | 83 |
| Pool_6 | RW SOS Lorehold Flashback | 82 |

## Build decisions that follow from this investigation
- `build_view_model(run_spine_result, card_index)` — second arg is the name→dict pool index
  (necessary for per-card cmc/type/qty + pip counting; not in `run_spine`'s return).
- Manabase stub: count W/U/B/R/G pips over the 23 deck cards' `mana_cost`, allocate 17 basics
  proportionally (largest-remainder round to sum 17), surface pool dual lands as splash hints.
  17 lands + 23 spells = 40. Labeled a suggestion.
- `confidence`: heuristic from viability gap `stage2_configs[0] - stage2_configs[1]`.
- Always surface `unresolved` (adapter) + `errors` (run_spine) — never silently dropped.
- No pipeline file is modified; everything imports read-only.
