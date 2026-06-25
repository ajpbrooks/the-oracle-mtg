# The Oracle — Mode A thin-slice demo (workstream (b) v1)

A friend-playable, **local** demo: *paste a sealed pool → recommended 23-card Mode-A
build + why*, running on the new pipeline (`run_spine`, Stage 2→3). Optimized for
time-to-feedback, not fidelity. Everything lives in this contained `demo/` dir and
imports the pipeline **read-only** — no pipeline file is modified.

## Run

```bash
pip install fastapi uvicorn          # pulp is already a pipeline dep
python -m demo.server                # serves http://127.0.0.1:8000  (local-only)
#   or:  uvicorn demo.server:app --host 127.0.0.1 --port 8000
#   pick a port:  python -m demo.server --port 8001
```

Open <http://127.0.0.1:8000>, choose an **SOS preset** (Pool_1…Pool_6) and click
*Build preset*, or paste a card list (one per line, optional `Nx` prefix) and click
*Build from paste*.

> First paste warms a one-time index of `oracle_cards.json` (~176 MB) — a few seconds.
> Presets don't need it (each preset carries its own card data).

## Data files it reads (read-only)

| file | tracked? | needed for |
|---|---|---|
| `stage2_anchor_pools.json` | yes (in git) | the 6 SOS presets |
| `oracle_cards.json` | **no** — git-ignored (regenerable via `refresh_data.py`) | resolving pasted names |

`oracle_cards.json` / `default-cards.json` are large Scryfall bulk and live only in the
**main checkout**, never in a fresh worktree. The demo finds the file by searching, in
order: `$ORACLE_DEMO_DATA_DIR` → the repo root → the **git common-dir parent** (the main
checkout). So running from a worktree resolves the main checkout's bulk automatically —
no copy. If it can't be found, paste returns an honest `503` naming where it looked;
presets still work. (Regenerate the bulk with `python refresh_data.py` if needed.)

## Scores & the Stage 1 LLM override (operational note)

The demo inherits Stage 1's behavior unchanged: low-confidence cards are scored by an
**LLM override** (`stage1_llm_override.py`) when `ANTHROPIC_API_KEY` is available, else
they fall back to the rules score.
- **Run from the main checkout (with `.env` + the warm LLM cache):** scores match the
  calibrated pipeline; the cache makes `/build` fast and deterministic. This is the
  intended friend-demo deployment.
- **Run from a bare worktree (no `.env`):** low-confidence cards fall back to rules
  scores — the server logs `[LLM OVERRIDE FAIL] … ANTHROPIC_API_KEY is not set` (stderr
  only; the UI is unaffected), and viability/quality **magnitudes** differ slightly. The
  **picks** (archetype/colors/rank) are stable either way.

This is the pre-existing Stage-1 LLM-override / no-key determinism caveat, not a demo
behavior — no pipeline file is modified. The smoke gate asserts deck **structure**
(23 spells, 40 total, contract), which is invariant to this.

## What it does (the thin slice)

```
[paste names | preset]
   → pool_adapter.names_to_pool   (offline lookup in oracle_cards.json; Nx/DFC/Arena-tail tolerant)
      → orchestrator.run_spine(pool_raw, build="top")   (REUSED as-is, read-only)
         → view_model.build_view_model                  (run_spine output → §4 contract)
            → static/index.html                         (one hand-written page, no React)
```

### Files
- `pool_adapter.py` — `names_to_pool(text) -> (pool_raw, unresolved)`. Pure, offline.
- `view_model.py` — `build_view_model(run_spine_result, pool_raw, *, unresolved, set_label)`
  → the spec §4 view-model: recommendation (colors/archetype/viability/why/deck/
  splash_flags/manabase_stub/confidence), top-3 alternatives, stage status, caveats,
  and always-surfaced `unresolved` + `errors`.
- `server.py` — minimal FastAPI (`GET /`, `GET /presets`, `POST /build`); binds 127.0.0.1.
- `data_paths.py` — locates the data files (worktree-aware, read-only).
- `static/index.html` — the single page (vanilla HTML/JS).
- `test_smoke.py` — the §5 gate (below).
- `INVESTIGATION.md` — the §1 shape-confirmation note (committed before the build).

## The §4 response contract (POST /build)

```json
{
  "pool_size": 82, "resolved": 82, "unresolved": [],
  "recommendation": {
    "colors": ["B","W"], "splash": ["G"],
    "archetype": "SOS Silverquill Repartee", "viability": 9.33,
    "why": "<Stage 2 reasoning string>\n\nBuild summary: …",
    "deck": [{"name":"…","cmc":2,"type":"Creature","qty":2}, …],
    "splash_flags": ["Glorious Decay"],
    "manabase_stub": [{"land":"Swamp","qty":9},{"land":"Plains","qty":8}],
    "confidence": {"level":"high","note":"gap to #2 = +1.20 (heuristic, not a calibrated band)"}
  },
  "alternatives": [{"colors","splash","archetype","viability"}, …],
  "stage_status": {"stage1":"done","stage2":"done","stage3":"Optimal"},
  "caveats": ["Manabase is a naive pip-split SUGGESTION …", …],
  "errors": []
}
```
(`errors` and the alternatives' `splash` are honest additions over the spec §4 sketch;
everything else matches exactly.)

## Honest v1 stubs (rendered as caveats in the UI — spec §5)
- **Manabase** = naive pip-split: count W/U/B/R/G pips across the 23 spells, allocate 17
  basics proportionally (largest-remainder → sums to 17; 17 + 23 = 40). Pool nonbasic
  lands are surfaced as "slot over basics" hints. Labeled a suggestion; Stage 4 refines it.
- **Why** = the Stage 2 `reasoning` string + a templated one-line deck summary
  (colors · archetype · removal · curve). Not a rationale layer.
- **Confidence** = heuristic from the #1→#2 viability gap. Not a calibrated band.
- **Set-generality** = quality is calibrated on SOS; the demo is strongest on the 6 SOS
  presets. A pasted non-SOS pool runs but quality is only as good as that set's calibration.

## Smoke gate (§5)

```bash
python -m demo.test_smoke        # exit 0 = all PASS
```
Checks: all 6 SOS presets build with `errors == []` and a 23-card deck; a pasted list
(round-tripped from Pool_1) resolves + builds and a deliberate typo surfaces as
`unresolved`; manabase stub + 23 spells = 40; the server binds 127.0.0.1, `GET /` serves
the page, and `POST /build` returns the §4 contract (via TestClient **and** a real socket).

## Scope (v1)
Mode A only. No Mode B, signals, synergy graph, cross-engine, PPR, React, real rationale
layer, real confidence bands, or Stage 4 manabase — all parked for v2, driven by friend
feedback. If the slice seemed to need a pipeline change, it was flagged, not built.
