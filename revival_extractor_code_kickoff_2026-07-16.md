# Code Kickoff — Revival Extractor (v1)

**Status:** NEW — ACTIVE, ready for Code (gated behind the snapshotter audit landing, so v1 can re-price from a clean archive). Cowork-drafted 2026-07-16.
**Type:** New standalone module on the PPR/synergy track. **Not** sealed-pipeline code.
**Implements:** the revival-detection half of the PPR pivot — produces the ranked "old cards this set revives" **watchlist** that `ppr_edge_validation_spec_2026-07-16.md` pre-registers and later scores against price movement.
**Governance note:** production module → Code's job (this is the correct brief→Code path; contrast the snapshotter deviation). Cowork drafted this brief and will independently verify the committed artifact.

---

## §1 Goal & what it produces

Given a **new set**, emit a ranked watchlist of **cheap, eternal-playable OLD cards that gain meaningful new synergy support from that set's cards** — each row carrying the new card(s) responsible, the synergy rationale, a **fresh** price, and a revival-strength score. That artifact is the thing the PPR spec commits before a set drops and scores after.

This is the decisive-signal engine: if what it flags is nonsense, the revival thesis is falsified cheaply (face-validity, no price wait); if sensible, the same watchlist becomes the pre-registered Reality Fracture run.

---

## §2 Scope — STRICT

- **New module** (suggested `revival_extractor.py`) + a committed test. Read-only over existing artifacts.
- **May import** `synergy_graph.py` public helpers (`load_graph`, `neighbors`/`grouped_neighbors`, `NodeData`, and the edge-scoring logic — see §4). **Reuse, do not fork.**
- **Touches NO sealed-pipeline code.** If v1 genuinely needs the edge-scoring logic refactored out of `build_graph` to be reusable, **stop and flag** (Rule 1) — do not refactor pipeline internals under this brief; we'll scope that separately.
- No LLM in v1 (pure symbolic graph work). LLM nuance-scoring is a noted post-v1 enhancement, not now.

---

## §3 Inputs (all local, all read-only)

1. **The 24 archetype synergy graphs** — `synergy_graph_{slug}.pkl` in repo root. Nodes keyed by `oracle_id`; `NodeData` carries `roles`, `score`, `price_usd`, `ppr`, `set`, `rarity`, `tier`, `cmc`, `color_identity`, `implicit_events`. Edges are weighted with `reasons` (`shared:{role}`, `implicit:{event}`, `tribal:{tribe}`).
2. **The new set's card list** — filter `default-cards.json` by `set == <code>` (all-prints bulk; use `get_oracle_text`/`get_type_line` DFC-safe helpers per the `scryfall-data` skill).
3. **Fresh prices** — `price_history.sqlite` (the snapshotter archive), latest `snapshot_date`. **Do NOT trust the `price_usd`/`ppr` baked into the graph nodes** — they're stale April Gen4 values. Re-price every candidate from the archive. (This is exactly why the snapshotter exists; note the F1 lesson — a stale/fabricated price silently corrupts the signal.)
4. **Legalities** — from the `default-cards.json` card object's `legalities` dict, to filter eternal-playable.

---

## §4 Approach (v1)

**Step A — theme mapping.** For each new-set card, determine which of the 24 themes it strengthens. The principled definition of "strengthens theme T" = the new card would form high-weight synergy edges to existing nodes in T's graph. Reuse the **same edge-scoring logic** the graphs were built from (the `_add_edge` / role-overlap / implicit-event / tribal logic in `synergy_graph.build_graph`). If that logic is cleanly callable per-pair, use it; if it's entangled in `build_graph` and would require a pipeline refactor to reuse, **flag-and-stop** and fall back to the documented v1 proxy: shared `roles` ∩ `implicit_events` ∩ tribes between the new card and T's nodes (this is what the edges encode anyway).

**Step B — revival-strength score.** For each existing node `Y` in a strengthened theme, revival strength = the aggregate weight of new edges the set's cards would form to `Y` (optionally scaled by the new card's own `score`, so a strong new enabler counts more than a filler one). Rank candidates by this.

**Step C — candidate filter.** Keep `Y` only if it is:
- **cheap** — fresh price (from §3.3) below a configurable ceiling (default e.g. `< $3`; make it a CLI arg);
- **eternal-playable** — legal in at least one of Modern / Pioneer / Commander;
- **old** — has NO printing in the new set (`Y` is revived, not introduced);
- **not a reprint** — excluded if the new set reprints it (reprints usually *fall* in price — the PPR spec's B-reprint baseline; a signal that surfaces reprints is inverted).

**Step D — output watchlist.** Ranked rows, each: `oracle_id`, `name`, themes strengthened, the new card(s) responsible + edge `reasons`, fresh `price_usd` + `snapshot_date`, revival-strength score, formats. Emit as JSON (machine, for the scorer) **and** a readable table. Deterministic ordering (stable sort; ties broken by oracle_id).

---

## §5 v1 limitations (state them in the module + output header)

- **Recall bounded to the 24 themes.** A revival in an uncovered archetype is invisible to v1. This is a known ceiling, not a bug.
- **Heuristic theme-mapping** (esp. if the §4 fallback proxy is used) misses multi-step / thematic synergies; edges carry confidence, the watchlist should surface it.
- **No LLM** — symbolic only; nuance is a later enhancement.
- Node `price_usd`/`ppr` are stale and must be ignored in favor of the archive (§3.3).

---

## §6 Acceptance gate (pre-registered)

- **Face-validity run on a PAST set** — run the extractor on a recent set already in `default-cards.json` (e.g. SOS `sos` or Marvel `msh`) against the graphs, produce the watchlist. **Pre-registered checkable criterion:** of the top-K (K=20) flagged revivals, **≥ 60% are defensible synergies** on Anthony's review (the new card genuinely supports the old card). Below that → v1 signal is weak, stop and reassess before wiring it to the PPR spec. (This is the cheap face-validity kill the whole approach is designed to allow.)
- **Determinism** — same inputs → byte-identical watchlist across runs.
- **No-pipeline-touch guard** — a check/confirmation that no sealed-pipeline file changed; sealed smoke (`python tests/test_orchestrator.py`) still passes.
- **Committed test** — `tests/test_revival_extractor.py` with a synthetic mini-graph + synthetic new-set cards proving: theme-mapping fires, the candidate filter excludes reprints / expensive / in-set cards, re-pricing reads the archive (temp DB) not node prices, and ordering is deterministic.
- **`oracle-validator` + `oracle-code-auditor` PASS.**

---

## §7 Flag-and-stop & handoff

- If theme-mapping needs a `build_graph` refactor to reuse the edge logic → **stop and flag** (do not refactor pipeline internals here).
- If the face-validity criterion fails → **stop and report**, do not tune the extractor to pass its own gate without Cowork/Anthony review (that's the theme-refactor overfit lesson from Marvel).
- Report commit SHA + `git log --oneline` per Code git-discipline. Cowork independently verifies the committed watchlist + test before merge.

---

*Cross-refs: `ppr_edge_validation_spec_2026-07-16.md` (the pre-registration + scoring this feeds), `synergy_bridge_revival_brief.md` (the deployed graph substrate), `price_snapshotter.py` (the fresh-price source), `legacy_features_archaeology.md` (PPR Scanner lineage), `ai_tool_governance.md` (why this is a brief→Code handoff).*
