# Code Kickoff — Mode A Thin-Slice Demo (workstream (b) v1) (2026-06-25)

**Handoff:** Cowork (drafts/owns) → Claude Code (implements). **Model: Opus 4.8.** Branch: fresh worktree off master named `demo-mode-a` (create it explicitly; don't spawn an internal `.claude/worktrees/`). Git is Code/Anthony — Cowork never runs git.

**Read first:** `demo_mode_a_thin_slice_spec_2026-06-25.md` (the full spec — this brief is its build instructions). **All four §7 defaults are ratified by Anthony:** FastAPI + single static HTML page · naive pip-split manabase stub · local-only · 6 SOS presets + paste box.

**Goal:** a friend-playable, local "paste a sealed pool → recommended 23-card Mode-A build + why," running on the *new* pipeline. Optimize for time-to-feedback. **v1 touches NO pipeline internals.**

---

## §1 — Light investigation first (confirm, then build)
This is a greenfield build, not calibration — so investigation is light but not skipped. Before writing adapters, confirm and note:
1. **`run_spine` output shape** on a real SOS pool: call `orchestrator.run_spine(pool["cards"], build="top")` for a `stage2_anchor_pools.json` pool; record the exact keys of `builds[0]` (`config`, `lp_status`, `deck`, `splash_flags`, `rationale`) and what `select_archetypes`'s per-config dict contains (esp. the `reasoning` string, `main_colors`, `splash_colors`, `archetype`, `viability_score`).
2. **Offline name lookup:** confirm `oracle_cards.json` resolves card names → the dict shape `run_spine`/`load_pool` expects (the same shape as `stage2_anchor_pools.json` `cards[]`). Note the lookup key (exact name; handle DFC `//` and case). Confirm it works with **zero network calls**.
3. **Per-card fields for render** (cmc, type_line, colors) available from the resolved dicts.
Commit a short investigation note with these confirmations before §2.

## §2 — Components to build (all NEW; pipeline untouched)
Keep everything in a **single contained dir `demo/`** so it's isolable and deletable:
- **`demo/pool_adapter.py`** — `names_to_pool(text:str) -> (pool_raw:list, unresolved:list)`. Parse a pasted list (one card/line, optional `Nx ` prefix → expand to N copies), resolve each against `oracle_cards.json` (offline), return raw dicts + the list of unresolved names. Pure, no network.
- **`demo/view_model.py`** — `build_view_model(run_spine_result) -> dict` matching the spec §4 contract exactly. Includes: the `reasoning` string as `why`, the top-3 configs as `alternatives`, a derived `confidence` (from the viability gap #1→#2), `stage_status`, and the **manabase stub** (`manabase_stub`): count colored pips across the 23 `deck` cards, allocate 17 basics proportionally (round to sum 17), surface pool dual lands as splash hints. Label it a suggestion.
- **`demo/server.py`** — minimal FastAPI: `POST /build {names:[str] | preset:str}` → `names_to_pool` (or load a preset SOS pool) → `run_spine(build="top")` → `build_view_model` → JSON; and `GET /` serving the static page. Bind `127.0.0.1` only.
- **`demo/static/index.html`** — one page, hand-written HTML/JS (NO React build): a textarea + a preset dropdown (the 6 SOS pools) + a "Build" button → fetch `/build` → render: chosen colors/archetype + viability, the 23-card deck grouped by type then CMC, splash flags, the manabase stub, the `why` text, the top-3 alternatives, stage chips, and the `caveats`/`unresolved` honestly. Plain, readable styling; the `ui_design/` mock is *inspiration only*, not the target.
- **`demo/README.md`** — how to run (`pip install fastapi uvicorn`, `python -m demo.server` or `uvicorn demo.server:app`, open `http://127.0.0.1:<port>`).

## §3 — Stubs / caveats to honor (render them honestly; see spec §5)
- Manabase = labeled naive pip-split suggestion ("manabase refinement is the next stage").
- `why` = the Stage 2 `reasoning` string + a one-line templated deck summary (colors · archetype · removal count · curve). Not a rationale layer.
- `confidence` = heuristic from the #1→#2 viability gap; label as such (not 10b-3 bands).
- Set-generality: default to the 6 SOS presets; paste works but note quality = that set's calibration. SOS is strongest.
- Always surface `unresolved` names and `errors` from `run_spine` — never silently drop.

## §4 — Scope guards (hard)
- **Do NOT modify** `orchestrator.py`, `stage2_archetype_selector.py`, `stage3_lp.py`, `role_taxonomy.py`, `card_quality_scorer.py`, or any pipeline file. v1 = adapters + server + page only, importing the pipeline read-only.
- **Do NOT** build Mode B, signals, synergy graph, cross-engine, PPR, or the React UI. All parked.
- **Do NOT** add a real rationale layer, real confidence bands, or real Stage 4 manabase — those are v2, driven by friend feedback.
- If the slice appears to need a pipeline change, **flag-and-stop** and report.

## §5 — Gate (demo-appropriate, not a calibration gate)
End-to-end smoke, committed as a small `demo/test_smoke.py` or a documented manual run:
- All **6 SOS preset pools** return a rendered Mode-A build with `errors == []` and a 23-card `deck`.
- A **pasted custom list** resolves and builds; **unresolved names** surface (test with a deliberate typo).
- **Manabase stub** + 23 spells **sum to 40**.
- Server starts on `127.0.0.1`, `GET /` serves the page, `POST /build` returns the §4 contract.
- oracle-validator is **optional/light** here (this is a demo, not a calibrated subsystem) — a passing smoke test + one rendered build captured in the report is sufficient evidence.

## §6 — Handoff (governance)
- Commit on the `demo-mode-a` branch where master can see it (`git log`); do NOT self-certify or merge. Cowork verifies the smoke run from the committed artifact; Anthony/Code does the `--no-ff` merge.
- Final report: the §1 investigation confirmations, the file list, the smoke-test result, one rendered example (a SOS preset build: colors/archetype/deck/why), and any scope flags.

---

**Definition of done:** `demo/` slice built (pool adapter · view-model+manabase stub · FastAPI server · static page · README); §5 smoke gate passes on the 6 SOS presets + a paste; no pipeline file modified; committed on branch. Then Cowork verifies and it goes in front of the friend group — whose feedback drives v2.
