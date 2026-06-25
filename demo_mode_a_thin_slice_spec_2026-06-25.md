# (b) Integration Spine — Mode A Thin-Slice Demo Spec (2026-06-25)

**Role:** Cowork/Chat-role design artifact for workstream (b). Decisions locked by Anthony: **first demo = Mode A "Build for me"; delivery = thin vertical slice.** This spec defines the slice, the minimal data contract, what to reuse vs build, the honest stubs, and the path to a Code kickoff. Grounded in a live read of the repo (not the handover summary).

**Goal:** a **friend-playable** "paste a sealed pool → get a recommended 23-card build + why" that runs locally, on the *new* pipeline (not legacy `oracle_app.py`). Optimize for time-to-feedback, not fidelity.

---

## 1. Verified starting point (repo read, 2026-06-25)
- **Build engine exists:** `orchestrator.run_spine(pool_raw, build="top")` → `{pool_size, stage2_configs[], builds:[{config, lp_status, deck:[23 names], splash_flags, rationale}], errors}`. Stage 0→2→3, stops at Stage 3.
- **Rationale seed exists:** `select_archetypes` emits a human-readable `reasoning` string per config (`_build_reasoning`). Reuse it — do NOT build a rationale layer for v1 (the durable "why-text" gap is real but out of scope for the thin slice).
- **Offline card data exists:** `oracle_cards.json` (+ `default-cards.json`) → a pasted name list resolves to raw card dicts **with no Scryfall API calls**.
- **Gaps for a demo:** (1) no name-list→pool adapter, (2) no API/serving layer, (3) no render surface, (4) **no manabase** (Stage 3 = 23 spells only; Stage 4 unbuilt), (5) `rationale` is a dict + the `reasoning` string, not a styled panel.
- **Just-merged:** the Silverquill fix (Stage 2 now 5/6 on SOS) — the demo's picks are the improved ones.

## 2. The thin slice (one flow)
```
[paste card names]                         ← static page, <textarea> or pick a preset SOS pool
   → names→pool adapter (offline lookup in oracle_cards.json)   [BUILD NEW, small]
      → run_spine(pool_raw, build="top")    [REUSE as-is]
         → view_model adapter               [BUILD NEW, small]  (run_spine output → §4 contract)
            → render                          [BUILD NEW, minimal page]
```
- **Serving:** one minimal local backend (FastAPI, `127.0.0.1`) with a single `POST /build {names:[...]}` endpoint + serve one static `index.html`. No React build step required for v1 — a single hand-written HTML/JS page is enough and keeps it thin. (The `ui_design/` React mock is *inspiration for v2*, not the v1 target.)
- **Mode A only.** No signals tabs, no cross-engine, no synergy graph.

## 3. Reuse vs build-new
| Piece | Disposition |
|---|---|
| Stage 2/3 compute (`run_spine`, `select_archetypes`, `build_deck`, `load_pool`) | **Reuse as-is** — zero changes |
| Stage 2 `reasoning` string | **Reuse** as the v1 "why" text |
| `oracle_cards.json` offline lookup | **Reuse** (read-only) |
| names→pool adapter (name → raw dict; handle "Nx", DFCs, not-found) | **Build new** (small, pure) |
| view-model adapter (`run_spine` dict → §4 flat contract) | **Build new** (small, pure — the API layer the contract-read flagged) |
| `POST /build` endpoint + static page server | **Build new** (minimal FastAPI) |
| `index.html` render (deck + rationale + manabase stub) | **Build new** (one page) |
| Manabase | **Stub** (see §5) |

## 4. Minimal Mode-A view-model (the v1 contract — a deliberate SUBSET of the 2026-06-12 read)
`POST /build {names:[str]} →`
```json
{
  "pool_size": int,
  "resolved": int, "unresolved": [str],         // name-lookup honesty
  "recommendation": {
    "colors": ["W","B"], "splash": ["R"],
    "archetype": "SOS Silverquill Repartee",
    "viability": 9.1,                            // Stage 2 #1 score
    "why": "<select_archetypes reasoning string>",
    "deck": [ {"name","cmc","type","qty"} ... ], // 23 spells
    "splash_flags": [str],
    "manabase_stub": [ {"land","qty"} ],         // §5 stub, labeled
    "confidence": {"level":"med","note":"gap to #2 = +0.6"}  // derived from viability gap, §5
  },
  "alternatives": [ {"colors","archetype","viability"} x top-3 ],  // the configs considered
  "stage_status": {"stage1":"done","stage2":"done","stage3":"Optimal"},
  "caveats": [str]                                // set-generality, manabase-stub, etc.
}
```
This is the **only** contract v1 commits to. The full mock (signals, synergy, PPR, cross-engine, CONFIDENCE.sub[]) stays parked.

## 5. Honest stubs / caveats (label them in the UI)
- **Manabase = naive stub.** Stage 4 isn't built. v1 allocates 17 lands by counting colored pips across the 23 spells and splitting basics proportionally (+ surface any dual lands the pool has as `splash_flags`). Labeled "suggested basics — manabase refinement is the next stage."
- **"Why" = the existing Stage 2 reasoning string** + a templated deck summary (colors, archetype, removal count, curve coverage). Not the eventual rationale layer; honest for v1.
- **Confidence = derived, not modeled.** From the viability gap between config #1 and #2 (big gap → higher confidence). Clearly a heuristic, not 10b-3 bands (those stay parked).
- **Set-generality.** Stage 1 card-quality is calibrated on SOS (and the per-set workflow for TMNT/Marvel). The demo is strongest on SOS; on other sets it runs but quality is only as good as that set's calibration. Default the demo to the 6 SOS preset pools + allow paste.
- **Input.** Paste a name list (one per line, optional `Nx` prefix). Arena sealed pools export via the save-as-deck workaround (per project notes) → paste that list.

## 6. Build path & gate
1. **This spec → a Code kickoff brief** (Cowork drafts next) → Code builds the slice in a worktree.
2. **Scope guard:** v1 touches NO pipeline internals (run_spine/Stage 2/3 unchanged) — it's adapters + a thin server + a page. If the slice seems to need a pipeline change, flag-and-stop.
3. **Gate (demo-appropriate, not a calibration gate):** end-to-end smoke — the 6 SOS preset pools each return a rendered Mode-A build with no errors; a pasted custom list resolves + builds; unresolved names surface honestly; manabase stub sums to 40 with the 23. oracle-validator on the "it runs end-to-end" claim is optional/light (this is a demo, not a calibrated subsystem). Model: Opus 4.8.
4. **Then:** put it in front of the 3–4 MTG friends, collect feedback, and let *that* drive v2 (Stage 4 manabase, rationale layer, Mode B signals, the React UI).

## 7. Open decisions for Anthony (defaults chosen; adjust if wanted)
1. **Serving stack:** minimal **FastAPI + single static HTML** (default — thinnest genuinely-interactive path) vs. a no-server "generate an HTML report" script (even thinner, but not interactive). Default: FastAPI.
2. **Manabase:** ship the **naive pip-split stub** for v1 (default) vs. pull Stage 4 manabase forward into the demo (bigger; defeats "thin"). Default: stub.
3. **Hosting:** **local-only** (`python -m oracle_demo`, open localhost) for the friend demo (default) vs. anything hosted (out of scope for v1). Default: local.
4. **Input default:** **6 SOS preset pools + paste box** (default) vs. paste-only. Default: presets + paste.

---

**Definition of done (spec):** Anthony ratifies §7 defaults (or adjusts) → Cowork drafts the Code kickoff from this spec → Code builds the slice to the §6 gate. v1 is intentionally small; its job is to produce the first real friend feedback, which is the actual unlock the handover brief called for.
