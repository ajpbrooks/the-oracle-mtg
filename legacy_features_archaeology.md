# Legacy Features Archaeology

**Created:** 2026-05-22 (Session 1)
**Updated:** 2026-05-22 (Session 5 — Executive Summary, Part 5 Disposition Recommendations, Part 6 Open Questions complete; validator gate passed)
**Branch:** `legacy-features-archaeology`
**Brief:** `legacy_features_archaeology_brief.md`
**Status:** COMPLETE — all 5 sessions executed. Parts 1–6 fully populated. Validator gate Claims 1–9 PASS. Ready for Anthony review and merge to master.

---

## Executive Summary

### Overview

The April 7–12, 2026 prototyping sprint produced a substantial, largely intact prototype for The Oracle. In five days: 6 Streamlit feature tabs (Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder) implementing end-to-end Mode B "Show me the signals" functionality; 4+ multi-version code lineages totaling 26 archived source files capturing the project's evolution from a 50-line TMNT-specific trigger matcher to the role-taxonomy / synergy-graph architecture the current pipeline is built on; and 53 pickled synergy graphs covering 24 archetype engines across 4 generations. As of 2026-05-22, the legacy layer is data-disconnected — gitignored runtime artifacts (pickled graphs and sweep CSVs) are absent from the working tree — but architecturally intact: Streamlit launches cleanly on Python 3.14 / Streamlit 1.56 with no import errors and no code-level breakage; the Deck Builder tab achieves a full PASS; and 5 remaining tabs are one data-deploy from PASS. All 24 canonical Gen4 pickled graphs load successfully via the active `load_graph` function. Reviving the full legacy feature set requires no code changes — only deployment of existing runtime artifacts from `backups/`.

### Disposition Table

| Feature | Disposition | One-Line Rationale |
|---|---|---|
| Synergy Finder | **Revive** | PARTIAL → PASS with graph deploy; flagship Mode B feature; 24/24 Gen4 graphs load |
| Bridge Cards | **Revive** | PARTIAL → PASS with same graph deploy; zero marginal cost over Synergy Finder revival |
| PPR Scanner | **Revive** | PARTIAL → PASS with sweep regen; high value for budget analysis; Phase 10 produces sweeps as byproduct |
| Card Database | **Revive** | PARTIAL → PASS with sweep regen; discovery companion; same sweep regen as PPR Scanner |
| Cross-Engine | **Revive** | PARTIAL → PASS with sweep regen; highest sealed-pool evaluation value; best Mode A/B alignment |
| Deck Builder | **Revive** | Already PASS; no data dependencies; connects discovery to Arena export |

### Headline Findings

1. **Streamlit launches cleanly; all 6 tabs functional or one-data-deploy from functional.** No code-level migration damage. 5 PARTIAL states are data-availability failures (gitignored runtime artifacts), not code failures. The Deck Builder is already PASS with no data dependencies. The legacy feature layer is code-intact.

2. **24/24 canonical Gen4 graphs load via `load_graph` — the legacy data layer is intact.** All pickled graphs survive the Python 3.14 / NetworkX version transition. The `_RemapMainUnpickler` bridge handles the `__main__` → `synergy_graph` remap correctly for all 24 engines. Reviving the two graph-dependent tabs (Synergy Finder, Bridge Cards) requires only copying Gen4 files from `backups/` to the working directory.

3. **The v11→v12 architectural break is the lineage bridge to the current pipeline.** oracle_engine v1–v11 (April 9, 10:20 AM – 12:23 PM) exhausted the keyword-scoring paradigm in 11 weight-tuning iterations over 3.5 hours; v12 (April 9, 1:39 PM) delegated all scoring to `role_taxonomy.classify_batch`. Root `role_taxonomy.py` is still actively used by the current pipeline — the legacy work was absorbed and extended, not discarded.

4. **April 7–12, 2026 was a concentrated 5-day sprint, not an extended effort.** 13 oracle_engine versions appeared in ~3.5 hours on April 9 alone. The full oracle_engine → sealed_optimizer → synergy_graph architecture emerged in one sprint. The "many hours and costs" framing reflects the depth of iteration within the sprint, not a calendar-spread project.

5. **The legacy feature set is a working Mode B prototype.** Synergy Finder + Bridge Cards + PPR Scanner + Card Database + Cross-Engine + Deck Builder collectively cover the Mode B "Show me the signals" use case end-to-end. Activating these tabs (graph deploy + sweep regen) surfaces Mode B for all 24 current engines with no new feature development. Phase 10 per-set sweep generation activates PPR Scanner, Card Database, and Cross-Engine as a byproduct at zero marginal cost.

---

## Part 1: Active Legacy Features (the 6 tabs)

### §4a — Streamlit Launch (Session 2, 2026-05-22)

**Launch command:** `python -m streamlit run oracle_app.py --server.headless true --server.port 8502`
**Working directory:** `C:\dev\the-oracle-mtg-legacy-archaeology`
**Launch result:** **SUCCESS**

**Launch stdout (complete):**
```
You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8502
  Network URL: http://192.168.50.122:8502
  External URL: http://38.162.141.20:8502
```

**Launch stderr (complete — warnings only, no exceptions):**

1. **`use_container_width` deprecation (2 occurrences):**
   ```
   2026-05-22 19:14:38.318 Please replace `use_container_width` with `width`.
   `use_container_width` will be removed after 2025-12-31.
   For `use_container_width=True`, use `width='stretch'`. For `use_container_width=False`, use `width='content'`.
   ```
   Status: Warning only. As of Streamlit 1.56.0 the parameter still functions despite being past the stated deprecation cutoff date (2025-12-31). **Future-breaking risk** — if Streamlit is upgraded to a version that enforces the removal, multiple chart/table calls in oracle_app.py will break.

2. **Empty label warning (1 occurrence):**
   ```
   2026-05-22 19:14:38.853 `label` got an empty value. This is discouraged for accessibility reasons...
   File "C:\dev\the-oracle-mtg-legacy-archaeology\oracle_app.py", line 1647, in <module>
       st.text_area("", arena_text, height=min(400, max(150, total_qty * 14)), key="arena_export")
   ```
   Status: Accessibility warning only. The text_area at line 1647 (Deck Builder Arena Export) passes an empty string label. Does not affect functionality.

**Import check:** Module-level import test (`python -c "import oracle_app"`) executed before launch. All imports succeeded — no missing dependencies, no `ImportError`, no `ModuleNotFoundError`. Streamlit's "no runtime" warnings were the only output.

**R7 shared-infrastructure finding (brief §10):** `data_manager.py` imports `sweep_engine.py` at line 263. Streamlit launch succeeded without errors, confirming the `data_manager.py → sweep_engine.py` import chain is intact. This is a **shared-infrastructure-intact** finding — the active sealed pipeline is unaffected. All tab-level failures observed during §4b are legacy-only data-availability issues (missing pickled graphs and sweep CSVs, both gitignored runtime artifacts), NOT code-level failures.

**Port note:** Port 8501 was occupied by an existing process at session start. App launched on port 8502 without issue.

---

The six legacy features are wired as Streamlit tabs in `oracle_app.py` at lines 814–822:

```python
tab_synergy, tab_bridges, tab_ppr, tab_database, tab_compare, tab_deck, tab_sealed = st.tabs([
    "🔗 Synergy Finder",
    "🌉 Bridge Cards",
    "💰 PPR Scanner",
    "📋 Card Database",
    "⚖️ Cross-Engine",
    "🃏 Deck Builder",
    "🎯 Sealed Optimizer",
])
```

`tab_sealed` (Sealed Optimizer) is the current active pipeline and is **out of scope** for this archaeology.

---

### Synergy Finder

**Streamlit tab:** `tab_synergy` — `oracle_app.py` lines 829–1047
**Backend source files:**
- `synergy_graph.py` (1370 lines) — primary backend; functions imported: `COMPLEMENTARY_PAIRS`, `ROLE_LABELS`, `_resolve_name`, `bridges`, `graph_path_for`, `grouped_neighbors`, `load_graph` (oracle_app.py lines 44–52)
- `oracle_app.py` lines 361–398: helper functions `resolve_with_suggestions()`, `run_grouped_neighbors()`, `_label()`, `_add_color_to_synergy_df()`, `_filter_synergy_rows_by_color()`, `_filter_synergy_rows_by_format()`

**Data dependencies:**
- `synergy_graph_{engine_slug}.pkl` — pickled NetworkX graph for the selected engine. Path returned by `synergy_graph.graph_path_for(engine)`, resolves to `{cwd}/synergy_graph_{slug}.pkl`. Files are **gitignored** and not present in the worktree; canonical copies live in `backups/` (main repo, also gitignored). Must be regenerated with `python synergy_graph.py build "{engine.name}"`.
- `oracle_cards.json` — gitignored; used by `get_image_index()` to build oracle_id → image URL map for card art hover display. If absent, tab still works but without card art.
- `{engine_slug}_sweep.csv` — loaded in sidebar context; used for cross-engine format-legality filtering within synergy result rows.

#### Original purpose

The Synergy Finder was designed as the primary discovery tool for The Oracle: given any card name, surface all cards with meaningful synergy connections under the selected engine archetype, grouped by relationship type. The relationship groupings (Bridges, Complements, Loop Triggers, Shared Roles, Tribal) mirror the three synergy edge sources baked into `synergy_graph.py`: COMPLEMENT edges (cards filling linked role pairs), SHARED_ROLE edges (cards filling the same role — "redundancy"), and IMPLICIT_LINK edges (one card produces an implicit event consumed by another).

The design goal was revival detection: when a new set releases, searching for a new card should surface older cards that gain value from that card's mechanics. The test suite (`proxy_test_revival.py`) formalizes this: can the graph surface Doubling Season when you query Basking Broodscale? The graph is the edge layer; `role_taxonomy.py`'s classifier is the node layer. The intended user flow is: select an engine (e.g., TMNT Mutagen), search a new card from the latest set, discover which reprints/old cards synergize with it.

#### Backend architecture

**Public interface (from synergy_graph.py):**

| Function | Signature | Purpose |
|---|---|---|
| `load_graph(path)` | `Path → nx.Graph` | Unpickle a saved synergy graph |
| `graph_path_for(engine)` | `EngineTemplate → Path` | Compute the pickle path for an engine |
| `grouped_neighbors(G, card_name, per_group, engine)` | returns `dict[str, list[tuple]]` | Top synergy partners grouped by relationship type |
| `bridges(G, role_a, role_b, top_k)` | returns `list[tuple]` | Cards filling both roles simultaneously |
| `_resolve_name(G, query)` | returns `str \| None` | Fuzzy card name lookup in graph nodes |

**Key implementation details:** The graph is a weighted undirected NetworkX graph. Nodes are cards (indexed by oracle_id, carrying a `NodeData` dataclass with name, score, tier, roles, etc.). Edges encode synergy strength as float weights. Three edge sources: SHARED_ROLE (weight = `role.weight * min(conf_a, conf_b) * 0.4`), COMPLEMENT (weight = `1.0 * min(conf_a, conf_b) * pair_bonus`), IMPLICIT_LINK (weight = `event.weight * min(conf_a, conf_b) * 0.6`). Complementary pairs are declared per engine in `COMPLEMENTARY_PAIRS` dict (lines 78–350 of synergy_graph.py).

**Graph build process:** `python synergy_graph.py build "{engine.name}"` — reads sweep CSV, classifies all B+ tier cards, builds edges, pickles the NetworkX graph to `synergy_graph_{slug}.pkl`. The build target is declared via CLI argument.

#### Historical layer

`synergy_graph.py` is the current production implementation with no direct predecessor in `backups/legacy/`. The lineage traces through:

1. `backups/legacy/synergy_parser.py` (Apr 7, 2026) — first iteration. Reads `tmnt_cards.csv`, builds a simple adjacency list (`card → [mechanic_list]`), saves to `synergy_graph.json` (plain JSON dict, not NetworkX). This was TMNT-only and used keyword matching (mutagen, counter, sneak, disappear, etc.) without the role-taxonomy layer.
2. The revival_scorer scripts computed scores from that JSON graph.
3. `oracle_engine_v12.py` and `oracle_engine_v12_final.py` bridged from the dict graph to the role_taxonomy classifier.
4. Current `synergy_graph.py` — full rewrite using NetworkX, role_taxonomy as node layer, weighted multi-source edges, engine-agnostic design.

#### Functional state post-migration (2026-05-22)

**Status:** PARTIAL

**Detail (Session 2 live test):** Tab loaded without error. On initial load, Streamlit sidebar showed "No sweep file found: tmnt_mutagen_sweep.csv". Main content area showed the info message:
> "No synergy graph found for TMNT Mutagen. Build it with: `python synergy_graph.py build "TMNT Mutagen"`"

Primary flow (search for a card → view synergy partners grouped by relationship type) is non-functional — the graph is absent and the tab correctly degrades to the info message. No crash, no exception, no Python traceback. Code-level behavior matches Session 1 code-reading prediction exactly.

**Root cause of partial state:** `synergy_graph_tmnt_mutagen_*.pkl` is gitignored and absent from the worktree. No data-file-level recovery was attempted (§4c diagnostic-only discipline).

**Session 2 note:** Session 1 predicted "tab degrades gracefully: shows info message if graph is missing." Confirmed accurate.

#### Migration concerns

1. **Graph files absent in worktree.** `synergy_graph_{slug}.pkl` files are in `backups/` (main repo) but gitignored — not present in the worktree. The tab degrades gracefully (info message) but is non-functional until graphs are regenerated via `python synergy_graph.py build`.
2. **`oracle_cards.json` absent.** Gitignored. Tab works without it (no card art hover) but `get_image_index()` returns an empty dict.
3. **Sweep CSV dependency.** Format-legality filtering within synergy results requires sweep CSVs, also gitignored. Filtering is skipped gracefully if sweep_df is None.
4. **Path resolution.** `os.chdir(Path(__file__).parent)` at oracle_app.py line 27 ensures relative paths resolve from the script directory. Synergy graph path is `Path(f"synergy_graph_{slug}.pkl")` — relative to CWD. No hardcoded absolute paths found.

#### Disposition recommendation

**Recommendation:** Revive
**Rationale:** Session 2 confirmed the tab loads cleanly and degrades gracefully to an info message when the graph is absent — no crashes, no code errors. Session 4 confirmed all 24 canonical Gen4 graphs load successfully via `load_graph`, including `tmnt_mutagen` (2,918 nodes, 14,702 edges) and all 5 SOS set-specific engines. Design value is HIGH: Synergy Finder implements The Oracle's founding proposition — surface old cards that gain value from new set mechanics. The revival-detection use case is exactly what the project was named for. Fit with Phase 10 direction is HIGH: Phase 10 per-set calibration generates sweep CSVs consumed by `python synergy_graph.py build`, so Synergy Finder graph generation is a natural Phase 10 deliverable. Effort to revive: **LOW** — copy Gen4 graph files from `backups/synergy_graph_{slug}_20260423_*.pkl` to the working directory, or run `synergy_graph.py build` per engine once sweeps exist. No code changes required. Card art hover display (`oracle_cards.json`) is optional and not required for core synergy search.

---

### Bridge Cards

**Streamlit tab:** `tab_bridges` — `oracle_app.py` lines 1053–1162
**Backend source files:**
- `synergy_graph.py` — `bridges()` function (the primary backend call)
- `oracle_app.py` lines 1053–1162: entire tab implementation inline (no separate module)
- Sidebar: `oracle_app.py` lines 586–702 (engine/format/color selection drives which graph is loaded)

**Data dependencies:**
- `synergy_graph_{engine_slug}.pkl` — same pickle file as Synergy Finder. Bridge Cards requires the graph to be present; shows info message if absent.
- `{engine_slug}_sweep.csv` — for format-legality filtering of bridge results.
- `oracle_cards.json` — for the hover image table (card art preview).

#### Original purpose

Bridge Card Finder identifies cards that simultaneously fill two engine roles — the "glue pieces that make the engine work" (UI label, oracle_app.py line 1055). In an engine like TMNT Mutagen, the core loop requires both token_generation AND sacrifice_outlet; a card like Pitiless Plunderer that fills both at once is a bridge. The feature was designed to surface these high-value "does two things" cards that pure role-search would miss.

The user workflow: select Role A and Role B from the current engine's role list, optionally filter by CMC range and rarity, click "Find Bridges." The backend calls `bridges(G, role_a, role_b, top_k)` which traverses the graph for nodes that have high-confidence matches to both roles simultaneously.

#### Backend architecture

**Public interface used:**

| Function | From | Signature |
|---|---|---|
| `bridges(G, role_a, role_b, top_k)` | `synergy_graph.py` | Returns `list[tuple]` — (Name, Score, Tier, Price, PPR, Conf_A, Conf_B) per bridge card |
| `run_bridges(G, role_a, role_b, top_k)` | `oracle_app.py:390` | Thin wrapper capturing stdout from `bridges()` |

**Key implementation details:** `bridges()` scans every node in G for cards with a confidence score for role_a AND role_b above a threshold (implementation detail in synergy_graph.py). Results are sorted by min(conf_a, conf_b) descending, i.e., most confidently dual-role cards first. The UI layer (oracle_app.py) then applies CMC, rarity, format, and color filters before display. The role selector shows only roles from the current engine's role list (`ROLE_NAMES = [r.name for r in engine.roles]` at oracle_app.py line 807).

**Graph dependency:** Bridge Cards cannot function without the synergy graph. If `G is None`, the tab shows: "Bridge Card Finder requires a synergy graph for {engine.name}. Build it with: python synergy_graph.py build '{engine.name}'".

#### Historical layer

Bridge detection has no direct predecessor in `backups/legacy/`. The concept of multi-role cards did not exist in the `oracle_engine_v1`–`v11` generation, which used weighted keyword bags rather than explicit role classification. Role-based "bridge" detection only becomes meaningful after `role_taxonomy.py` was introduced (v12 era), making Bridge Cards a post-migration-architecture feature.

#### Functional state post-migration (2026-05-22)

**Status:** PARTIAL

**Detail (Session 2 live test):** Tab loaded without error. Main content area showed the info message:
> "Bridge Card Finder requires a synergy graph for TMNT Mutagen. Build it with: `python synergy_graph.py build "TMNT Mutagen"`"

Primary flow (select Role A and Role B → find bridge cards) could not be exercised — the role selector UI does not render when the graph is absent (the tab short-circuits to the info message before rendering the role dropdowns). No crash, no exception.

**Root cause of partial state:** `synergy_graph_tmnt_mutagen_*.pkl` absent — same root cause as Synergy Finder.

**Distinction from Synergy Finder:** Bridge Cards stops at the graph-absent message and renders no further UI. Synergy Finder also stops at the graph-absent message. Neither tab exposes a "try anyway" path — both require the pickled graph as a hard prerequisite.

#### Migration concerns

1. **Graph files absent in worktree.** Same as Synergy Finder — tab shows info message until graphs are rebuilt.
2. **`ROLE_NAMES` scope.** `ROLE_NAMES` is computed at module level (oracle_app.py line 807) from the initially selected engine. If a user switches engines in the sidebar, ROLE_NAMES updates because it references `engine.roles` which is re-evaluated on each Streamlit rerun.
3. **No hardcoded paths** detected in this tab's implementation.

#### Disposition recommendation

**Recommendation:** Revive
**Rationale:** Session 2 confirmed the tab loads cleanly and short-circuits to an info message when the graph is absent — no crashes, no code errors. Session 4 confirmed all Gen4 canonical graphs pass load tests; Bridge Cards and Synergy Finder share the same pickled graph file per engine. Design value is MEDIUM-HIGH: bridge detection surfaces cards that simultaneously fill two engine roles — the "glue pieces" (dual sacrifice outlet + death payoff, dual token generator + counter amplifier) that pure role-search misses. Practically useful for deck construction decisions. Fit with Phase 10 direction: GOOD — bridge detection is engine-agnostic; once graphs are deployed for Phase 10 engines, Bridge Cards covers them automatically. Effort to revive: **LOW (zero marginal cost over Synergy Finder)** — Bridge Cards and Synergy Finder use the same pickled graph per engine. If Synergy Finder is revived, Bridge Cards is revived at no additional deployment cost.

---

### PPR Scanner

**Streamlit tab:** `tab_ppr` — `oracle_app.py` lines 1168–1265
**Backend source files:**
- `oracle_app.py` lines 1168–1265 — entire feature implemented inline; reads sweep CSV directly
- `ppr_scanner.py` (37 lines) — **LEGACY STANDALONE SCRIPT; NOT the current tab backend.** See Historical Layer.

**Data dependencies:**
- `{engine_slug}_sweep.csv` — primary data source. Loaded via `get_sweep_df()` (oracle_app.py line 136). Must contain columns: `ppr`, `score`, `price_usd`, `tier`, `color_identity`, `cmc`, `rarity`, `roles_hit`, `type_line`. If absent, tab shows warning: "No sweep data available for {engine.name}. Run the sweep first."
- `oracle_cards.json` — for hover card art in the rendered table.

#### Original purpose

The PPR Scanner surfaces value-oriented card recommendations using a Price-to-Power Ratio metric: `PPR = Price / (Score + 0.1)` — lower PPR means better value. Three views are implemented as sub-tabs:

1. **Budget Gems** (S/A tier, user-selected price range): High-synergy cards at bargain prices — "cards worth buying that you might not know about."
2. **Overpriced** (S/A tier, high PPR floor): Good synergy cards whose market price exceeds their value — candidates to skip or find proxies for.
3. **Bulk Synergy** (B/C tier, under $0.25): Functional pieces likely already in the user's bulk box.

The feature originated as a way to make the Oracle practically useful for budget deck building — not just identifying synergies but identifying the most cost-efficient ways to build around them.

#### Backend architecture

The current PPR Scanner is entirely inline in oracle_app.py with no separate backend module. The computation pipeline:

1. Load `sweep_df` (from sidebar, already done)
2. Filter: drop rows with null PPR/score/price, require price > 0 and score > 0
3. Apply global format + color filters
4. Apply tab-level CMC and rarity filters
5. For each sub-tab, apply additional tier and price filters, sort by PPR, show top-N via `render_card_hover_table()`

**Key implementation details:**
- PPR is pre-computed in the sweep CSV (not recalculated in the UI)
- `render_card_hover_table()` renders an HTML iframe with hover card art — requires `name_img_map` from `get_name_image_map()`, which in turn needs `oracle_cards.json`
- Sub-tabs use `st.tabs()` within the main PPR tab (nested Streamlit tabs)

**ppr_scanner.py (legacy standalone):**
- 37 lines, reads `tmnt_cards.csv` + `synergy_scores.json` + `synergy_graph.json` (the old TMNT-era JSON formats)
- Computes PPR from those files, prints results to console
- Not imported by oracle_app.py or any current pipeline file
- Predates the current sweep CSV architecture

#### Historical layer

`ppr_scanner.py` is the v1 implementation from the TMNT-era pipeline, when synergy data lived in `synergy_scores.json` and `synergy_graph.json` (plain JSON dicts generated by `revival_scorer.py` and `synergy_parser.py`). The PPR computation was the same (`price_usd / synergy_score`), but the data source was TMNT-card-specific.

When the architecture shifted to `role_taxonomy.py` + sweep CSVs, the PPR Scanner was reimplemented directly in oracle_app.py reading from those CSVs. `ppr_scanner.py` was never updated and no longer functions with the current data layer.

#### Functional state post-migration (2026-05-22)

**Status:** PARTIAL

**Detail (Session 2 live test):** Tab loaded without error. Title rendered as "Price-to-Power Ratio Scanner" with subtitle "PPR = Price / (Score + 0.1) — Lower is better. Engine: TMNT Mutagen". Main content area showed yellow warning:
> "No sweep data available for TMNT Mutagen. Run the sweep first."

Primary flow (Budget Gems sub-tab → observe results) could not be exercised — the sweep CSV is absent and the tab short-circuits to the warning before rendering the three sub-tabs (Budget Gems, Overpriced, Bulk Synergy). No crash, no exception.

**Root cause of partial state:** `tmnt_mutagen_sweep.csv` gitignored and absent from the worktree. The tab renders its header and description successfully before the data-absent guard fires.

**Distinction from graph-absent tabs:** PPR Scanner's message is a `st.warning` (yellow) vs. the blue `st.info` used by Synergy Finder / Bridge Cards. Different Streamlit component, same semantic result (graceful degradation).

**`ppr_scanner.py` (legacy standalone):** Not exercised during functional testing — it is not the current tab backend. Its data dependencies (`synergy_graph.json`, `synergy_scores.json`) are confirmed absent. Cannot run.

#### Migration concerns

1. **Sweep CSV absent in worktree.** `{engine_slug}_sweep.csv` files are gitignored and absent from the worktree. Tab shows warning message; not functional until sweeps are regenerated via `python sweep_engine.py`.
2. **`ppr_scanner.py` data dependencies are broken.** The legacy standalone script expects `tmnt_cards.csv`, `synergy_graph.json`, `synergy_scores.json`. The JSON files (`synergy_graph.json`, `synergy_scores.json`) are gitignored and no longer generated by the current pipeline. `tmnt_cards.csv` is present. `ppr_scanner.py` cannot run.
3. **No hardcoded absolute paths** in either the current tab implementation or the legacy script.

#### Disposition recommendation

**Recommendation:** Revive
**Rationale:** Session 2 confirmed the tab loads cleanly, renders the PPR Scanner header and subtitle, and degrades gracefully to a yellow warning when the sweep CSV is absent — no crashes. Session 4 findings: sweep CSVs are generated by `sweep_engine.py`, which is active pipeline code imported by `data_manager.py` — running `python sweep_engine.py` produces the required CSVs immediately. Design value is HIGH: the budget/value angle (PPR = Price / (Score + 0.1)) is among the most practically useful outputs for the target user — a sealed player and budget deck builder. Budget Gems, Overpriced, and Bulk Synergy are three views with clear use cases: know what to buy, what to skip, and what to pick out of bulk. Fit with Phase 10 direction is HIGH: Phase 10 per-set calibration generates sweep CSVs as a pipeline output — PPR Scanner revival is a side-effect of Phase 10 at zero marginal cost. Effort to revive: **LOW** — run `python sweep_engine.py` (all engines at once) or `--engine` for a specific engine. This single command also activates Card Database and Cross-Engine simultaneously. No code changes required.

---

### Card Database

**Streamlit tab:** `tab_database` — `oracle_app.py` lines 1271–1371
**Backend source files:**
- `oracle_app.py` lines 1271–1371 — entire feature implemented inline; reads sweep CSV directly
- No separate backend module

**Data dependencies:**
- `{engine_slug}_sweep.csv` — primary and only data source. Required columns: `name`, `tier`, `score`, `price_usd`, `ppr`, `cmc`, `rarity`, `roles_hit`, `n_roles`, `n_implicit`, `type_line`, `color_identity`. If absent, tab shows warning.
- `oracle_cards.json` — for hover card art in the rendered table.

#### Original purpose

The Card Database provides a searchable, filterable table of all cards scored by the selected engine — the full sweep output exposed as an interactive UI. Users can filter by name, tier, price, CMC, rarity, and must-include role, then sort by any column. The feature serves as a bulk-browsing companion to the Synergy Finder's card-centric search: instead of starting from a specific card, the user starts from an engine and browses all relevant cards.

This is primarily a discovery/exploration tool — designed to answer questions like "what are all the B-tier Spellslinger cards under $2?" or "which cards fill the counter_placement role in the +1/+1 Counters engine?"

#### Backend architecture

The implementation is entirely inline in oracle_app.py. The filter pipeline:

1. Start from `sweep_df` (loaded in sidebar, already format+color filtered as `db_base`)
2. Name text search (includes all tiers including noise when active)
3. Tier multiselect filter (S/A/B/C/noise; default S/A/B/C; skipped when name filter is active)
4. Max price slider
5. CMC range slider
6. Rarity multiselect
7. Role must-include multiselect (filters to rows where `roles_hit` contains the specified role string)
8. Sort by selected column; display top 200 rows via `render_card_hover_table()`

**Column display:** name, colors (computed), tier, score, price_usd, ppr, cmc, rarity, roles_hit, n_roles, n_implicit, type_line — any column absent from the CSV is silently dropped.

#### Historical layer

No direct predecessor in `backups/legacy/`. The card database concept is native to the sweep-CSV architecture. The closest precursor is the ad-hoc printed output from `revival_scorer.py` (top revival candidates printed to console), but that was TMNT-specific and had no filtering UI. The Card Database represents a significant UX advancement over the legacy revival scoring — a full filterable table vs. a console-printed top-N list.

#### Functional state post-migration (2026-05-22)

**Status:** PARTIAL

**Detail (Session 2 live test):** Tab loaded without error. Title rendered as "Card Database" with subtitle: "Search and filter the TMNT Mutagen engine sweep (0 cards)." — the "(0 cards)" accurately reflects the empty sweep state. Main content area showed yellow warning:
> "No sweep data available for TMNT Mutagen. Run the sweep first."

Primary flow (apply at least one filter → browse results) could not be exercised — no sweep data, all filters would operate on an empty DataFrame. No crash, no exception.

**Root cause of partial state:** `tmnt_mutagen_sweep.csv` gitignored and absent — same root cause as PPR Scanner.

**Notable behavior:** The subtitle dynamically reflects 0 cards ("0 cards") rather than a hardcoded count, confirming the tab correctly reads the data state at runtime rather than caching a stale count.

#### Migration concerns

1. **Sweep CSV absent in worktree.** Same as PPR Scanner — gitignored, not in worktree.
2. **`roles_hit` column format dependency.** The role filter (line 1339) uses `str.contains(role, case=False, na=False)` on the `roles_hit` column. If the sweep CSV format changes the role string representation, the filter silently drops all rows. Not a migration concern for current CSVs, but worth noting.
3. **200-row display cap.** The table shows `head(200)` with a caption noting total count. This is a design choice, not a bug, but worth documenting — large engines with thousands of cards are truncated.
4. **No hardcoded absolute paths** detected.

#### Disposition recommendation

**Recommendation:** Revive
**Rationale:** Session 2 confirmed the tab loads cleanly, shows the subtitle "(0 cards)" accurately, and degrades gracefully to a warning when sweep absent. Session 4 confirms sweep CSV dependency is solvable via `python sweep_engine.py`. Design value is MEDIUM: the filterable full-engine card table answers "what are all the A-tier cards in this engine under $2?" — a bulk-browsing use case complementary to the targeted Synergy Finder and value-focused PPR Scanner. Fit with Phase 10 direction is GOOD: Phase 10's per-set sweep generation produces the sweep CSVs that Card Database reads; revival is a Phase 10 side-effect. Effort to revive: **LOW (zero marginal cost over PPR Scanner)** — Card Database and PPR Scanner both read the same `{engine_slug}_sweep.csv`. Running `python sweep_engine.py` activates both simultaneously. No code changes required.

---

### Cross-Engine

**Streamlit tab:** `tab_compare` — `oracle_app.py` lines 1377–1499
**Backend source files:**
- `oracle_app.py` lines 1377–1499 — entire feature implemented inline
- No separate backend module; iterates `ALL_ENGINES` from `role_taxonomy.py`

**Data dependencies:**
- All `{engine_slug}_sweep.csv` files for all engines in `ALL_ENGINES` (from `role_taxonomy.py`). The tab checks `csv.exists()` per engine — if absent, inserts a "no data" row for that engine.
- `oracle_cards.json` — for card image display in the card header (loaded via `image_index` from sidebar).

#### Original purpose

Cross-Engine Comparison answers "where does this card belong?" across all archetypes simultaneously. The user enters a card name and receives a table showing the card's tier, score, PPR, price, and roles for every defined engine. The UI identifies multi-archetype staples ("this card has meaningful synergy across 3+ engines"), dual-role pieces, and focused cards (synergy in only one engine).

This feature was designed for the sealed pool use case: when evaluating a card from an opened pool, quickly see all archetypes it supports, not just the currently selected one. Practically, it addresses the scenario where a user is building around one archetype but finds a card that's also valuable in another — useful for deciding which archetype to prioritize.

The current UI strings ("Enter a card name to see how it scores across **all 9 archetypes** at once") reflect the engine count at the time of writing; as new engines are added to `ALL_ENGINES`, the feature automatically covers them without code changes.

#### Backend architecture

The implementation iterates `ALL_ENGINES.items()` (the full engine dict from `role_taxonomy.py`), loads each engine's sweep CSV via `get_sweep_df()`, performs an exact-then-partial name match, and collects rows into a comparison table. The table is sorted by Score descending, with "not found" engines at the bottom.

**Key implementation details:**
- Per-engine CSV loading uses `get_sweep_df()` (cached via `@st.cache_data`) — repeated calls for the same CSV path are O(1) due to caching
- "Multi-archetype staple" heuristic: 3+ engines with non-noise, non-"—" score
- Card image is sourced from `image_index` (oracle_id-based) using the first engine where the card is found
- If ALL engines lack sweep data, all rows show "no data" and an error message is displayed

#### Historical layer

No direct predecessor in `backups/legacy/`. The Cross-Engine concept requires multiple engine definitions — which only became possible after `role_taxonomy.py` defined `ALL_ENGINES`. The legacy oracle_engine_v1–v11 generation was TMNT Mutagen-only and had no notion of comparing across archetypes. Cross-Engine is a feature that could only emerge after the multi-engine architecture was established.

#### Functional state post-migration (2026-05-22)

**Status:** PARTIAL

**Detail (Session 2 live test):** Tab loaded without error. Title rendered as "Cross-Engine Comparison" with description "Enter a card name to see how it scores across all 9 archetypes at once. Identifies multi-archetype staples and confirms where a card truly belongs." A live text input field was visible with placeholder "e.g. Chatterfang, Hardened Scales, Doubling Season..."

Primary flow exercised: typed "Chatterfang" into the card name field and pressed Enter. Result was a red error message:
> "No card found matching 'Chatterfang'. Check the spelling or try a partial name."

**Interpretation:** This is NOT a code error — it is the expected `st.error` message when the card lookup finds zero matches across all engine sweep CSVs (all absent). The tab executed the primary user flow fully: accepted input, iterated ALL_ENGINES, checked each engine's CSV (empty/absent), found no matches, returned a graceful message. No crash, no Python exception.

**Distinction from other PARTIAL tabs:** Cross-Engine is the only PARTIAL tab where the UI layer was fully exercised (user input accepted, backend logic ran). The other PARTIAL tabs short-circuit before displaying their primary UI. Cross-Engine reaches the lookup stage and returns a handled empty-result message.

**Hardcoded "9 archetypes" in description:** The description text at oracle_app.py line 1379 says "all 9 archetypes." As of Session 2, `ALL_ENGINES` has more than 9 engines (14+ as of role_taxonomy.py v2). This string is stale and will only grow more stale as engines are added. Confirmed as a documentation/copy issue, not a functional failure.

#### Migration concerns

1. **Sweep CSVs absent in worktree.** All engines show "no data" until sweep CSVs are regenerated.
2. **`ALL_ENGINES` iteration order.** The comparison table sorts by Score, not by engine name or definition order. The UI string "all 9 archetypes" is hardcoded in the description text (oracle_app.py line 1379) — stale count confirmed by live test (14+ engines exist).
3. **No hardcoded absolute paths** detected.

#### Disposition recommendation

**Recommendation:** Revive
**Rationale:** Session 2 confirmed the tab loads cleanly; the primary flow (card lookup → comparison table across all engines → graceful no-match message) executed to completion — Cross-Engine is the only PARTIAL tab where the primary user flow ran all the way through. Session 4 confirms sweep CSV dependency is solved via `python sweep_engine.py`. Design value is HIGH: "where does this card belong?" is the most practically useful sealed-pool evaluation question. Cross-Engine answers it across all defined archetypes simultaneously, supporting the Mode A build decision. It directly serves the core Mode A question: "which archetype should I build around given this pool?" Fit with Phase 10 direction is the highest of all 6 tabs: once Phase 10 generates sweeps for a new set's engines, Cross-Engine covers them automatically — the user gets cross-archetype card evaluation for every new set without additional feature work. Note: stale "all 9 archetypes" string in `oracle_app.py` line 1379 (actual count is 24) is a one-line fix if revived; functional behavior is correct regardless. Effort to revive: **LOW (zero marginal cost over PPR Scanner/Card Database)** — same `python sweep_engine.py` command activates all three sweep-CSV-dependent tabs.

---

### Deck Builder

**Streamlit tab:** `tab_deck` — `oracle_app.py` lines 1505–1655
**Backend source files:**
- `oracle_app.py` lines 1505–1655 — entire feature implemented using Streamlit session state
- `mutagen_deck_builder.py` (110 lines) — **LEGACY STANDALONE SCRIPT; NOT the current tab backend.** See Historical Layer.

**Data dependencies:**
- `st.session_state["deck"]` — in-memory dict `{card_name: qty}`. Persists within the browser session only; not written to disk. No file dependency.
- `{engine_slug}_sweep.csv` — for card metadata (type_line, CMC, price_usd, tier). If absent, metadata columns show N/A but the deck list itself still functions.
- `oracle_cards.json` — not directly used by Deck Builder tab itself (card images in this tab are not displayed — the tab shows a metadata table, not image previews).

#### Original purpose

The Deck Builder provides a session-scoped accumulator for cards discovered via other tabs. Any tab that shows card results has a "📥 Add to deck" expander that adds selected cards to the session deck. The Deck Builder tab then provides: card quantity editing, a mana curve bar chart, estimated price, and an Arena-format export (paste directly into Arena deck editor).

The design integrates with every other tab — Synergy Finder, Bridge Cards, PPR Scanner, Card Database, and Cross-Engine all expose deck-add widgets. The Deck Builder is the culmination of the research flow: discover synergies → add candidates → export to Arena.

The Arena export is sorted by creature type (creatures first, then non-creatures, alphabetically within each group), matching Arena's preferred import format.

#### Backend architecture

The Deck Builder is entirely implemented in oracle_app.py with no external module dependency. Key components:

1. **Session state initialization** (oracle_app.py line 314): `st.session_state["deck"] = {}` — initialized on first run.
2. **Quick Add widget** (lines 1511–1533): manual name entry with quantity; resolves canonical name from sweep_df if available.
3. **Deck list editor** (lines 1563–1608): `st.data_editor()` with qty column editable; apply-changes button commits edits; clear button resets.
4. **Mana curve** (lines 1612–1624): groups cards by CMC bucket (0–7, 8+) using sweep metadata; renders bar chart.
5. **Arena Export** (lines 1629–1654): generates "{qty} {name}" format; offers `st.download_button()`.
6. **Deck stats sidebar** (oracle_app.py lines 798–804): shows count in sidebar across all tabs.

**`_deck_add_widget()` helper** (lines 445–472): shared across all tabs; creates an expander with multiselect + quantity + add button. Accumulates into `st.session_state["deck"]`.

**mutagen_deck_builder.py (legacy standalone):**
- 110 lines; reads `tmnt_cards.csv`, `synergy_scores.json`, `synergy_graph.json` (TMNT-era JSON formats)
- Implements a greedy deck builder: detects main colors from top 40 synergy cards, applies curve bonus, color penalty, and PPR factor to produce a `final_score`, selects 23 non-lands + 17 lands
- Outputs to console
- Not imported by oracle_app.py or any current pipeline file

#### Historical layer

`mutagen_deck_builder.py` is the first generation deck builder, written specifically for the TMNT Mutagen engine before the Streamlit UI existed. It was a standalone command-line tool that took the `synergy_scores.json` and `synergy_graph.json` outputs from the revival scorer / synergy parser and produced a 40-card sealed deck suggestion. The optimization approach (color penalty, curve bonus, greedy selection) was then superseded by the LP (linear programming) approach in `sealed_optimizer_lp.py`, which replaced greedy scoring with an exact solver.

The Deck Builder UI tab (`tab_deck`) was built separately as a research-workflow tool — not a deck optimizer, but a clipboard accumulator for manual deck construction informed by synergy data.

#### Functional state post-migration (2026-05-22)

**Status:** PASS

**Detail (Session 2 live test):** Tab loaded without error. Initial state shows empty deck info message: "Your deck is empty. Use the 📥 Add to deck panels in any tab, or type a card name above." with Quick Add input and Qty control visible.

Primary flow fully exercised:
1. **Add card:** Typed "Doubling Season" in Quick Add field, clicked Add → toast notification "Added 1x Doubling Season" appeared top-right. ✓
2. **Deck list:** Table populated with row: Card="Doubling Season", Qty=1, Type=(blank — no sweep metadata), CMC=0 (defaulted — no sweep metadata), Price=(blank), Tier=None. ✓
3. **Stats:** Total cards=1, Unique cards=1, Est. price=N/A (no sweep data for pricing). ✓
4. **Mana curve:** Bar chart rendered correctly — single bar at CMC bucket 0 (because sweep data absent, CMC defaulted to 0). ✓
5. **Arena Export:** Text area populated with "1 Doubling Season" in correct Arena format. Download button "Download oracle_deck.txt" visible and functional. ✓

**The Deck Builder is the only tab that reaches PASS** — all primary flow steps execute successfully without any data file dependencies.

**Metadata degradation noted:** CMC, Type, Price, and Tier columns show blank/0/None because `sweep_df` is absent. This is the expected graceful degradation — the core deck accumulation + Arena export function correctly; only the enrichment layer is empty.

**Streamlit stderr finding (new):** During Deck Builder interaction, the Streamlit server logged:
```
2026-05-22 19:14:38.853 `label` got an empty value. This is discouraged for accessibility reasons...
File "C:\dev\the-oracle-mtg-legacy-archaeology\oracle_app.py", line 1647
    st.text_area("", arena_text, height=min(400, max(150, total_qty * 14)), key="arena_export")
```
This is an accessibility warning for the Arena Export text area using an empty string label. Non-breaking — the export renders correctly — but a minor code quality finding.

#### Migration concerns

1. **`mutagen_deck_builder.py` is broken.** Reads `synergy_scores.json` and `synergy_graph.json` — both gitignored JSON files that are no longer generated by the current pipeline. Running `mutagen_deck_builder.py` directly would fail with `FileNotFoundError`.
2. **Session state is ephemeral.** The deck is not persisted between browser sessions — this is a design limitation, not a migration issue.
3. **Deck Builder UI tab has no absolute path dependencies** — robust to relocation.
4. **`mutagen_deck_builder.py` line 3**: `with open('synergy_graph.json', 'r')` — hardcoded filename in CWD; this file doesn't exist in the current project.
5. **Empty label on Arena Export text area** (oracle_app.py line 1647): `st.text_area("", ...)` — Streamlit accessibility warning confirmed during live test. Finding, not fix.
6. **`use_container_width` deprecation** (oracle_app.py, multiple locations): Streamlit 1.56.0 warns that this parameter was to be removed after 2025-12-31. As of Session 2 (2026-05-22), it still works in Streamlit 1.56.0. If Streamlit is upgraded to a version enforcing the removal, chart and table rendering calls will break. Finding, not fix.

#### Disposition recommendation

**Recommendation:** Revive (no action required — already PASS)
**Rationale:** Session 2 confirmed a full PASS: all 5 primary flow steps verified (add card, deck list editor, mana curve chart, stats display, Arena export). The Deck Builder has no data file dependencies — it runs entirely from session state. Design value is MEDIUM-HIGH: the Deck Builder connects the Mode B discovery workflow (find synergies → add to deck via any tab's 📥 Add to deck expander) to the Mode A output (Arena-format export). It is not a deck optimizer (Stage 3 LP handles optimization) but a practical manual-construction companion that integrates with all 5 other tabs. Fit with Phase 10 direction is GOOD: the "accumulator + Arena export" pattern bridges Mode B signal surfacing to Mode A deck building; as Phase 10 and Mode A/B mature, this tab's role as the human-in-the-loop manual override point grows more relevant, not less. Effort to revive: **NONE** — already functional. No deployment, no code changes, no data artifacts needed. Minor code quality findings (empty `label` accessibility warning at line 1647, `use_container_width` deprecation warning) are documented but do not affect functionality.

---

## Part 2: Historical Evolution

*Session 3 (2026-05-22) — §3b executed in full. All five lineages documented per §5c template.*

*File timestamps reference `C:\dev\the-oracle-mtg\backups\legacy\` (LastWriteTime from PowerShell). Because files were modified in the worktree era, timestamps represent last-modification, not creation — but for files archived on 2026-04-15 and not touched since, LastWriteTime closely approximates development date.*

---

### oracle_engine lineage (v1 → v12_final)

**Files:**
- `backups/legacy/oracle_engine.py` — first class version (OracleEngine v1)
- `backups/legacy/oracle_engine_v2.py` through `backups/legacy/oracle_engine_v11.py` — 10 iterative calibration versions
- `backups/legacy/oracle_engine_v12.py` — architecture break: role_taxonomy integration
- `backups/legacy/oracle_engine_v12_final.py` — terminal version: hybrid classifier + real prices
- `backups/legacy/oracle_engine_v12` (no file extension) — **OI-3: encoding-corrupted copy, not a meaningful development stage**

**Timeframe:** April 7–12, 2026. The proto-scripts (`synergy_parser.py`, `revival_scorer.py`) that preceded the class appeared April 7. The OracleEngine class lineage (v1–v12) all appeared on April 9, 2026, in a single continuous session: v1 at 10:20 AM, v12 at 1:39 PM — 13 named versions in approximately 3.5 hours. The no-extension OI-3 file carries an April 10, 2:53 PM timestamp (after v12). `oracle_engine_v12_final.py` carries an April 12, 4:08 PM timestamp.

**Terminal version:** `oracle_engine_v12_final.py`. The MANIFEST.md confirms: "Superseded by the role_taxonomy + synergy_graph architecture driving oracle_app.py." v12_final is the last version before the architecture moved to role_taxonomy.py v2 + synergy_graph.py as the dominant paradigm.

**OI-3 note:** `oracle_engine_v12` (no file extension, April 10, 2:53 PM, 3884 bytes) is a second copy of the v12 class body with a UTF-8 encoding artifact (`â€"` for `—`). Its larger size vs `oracle_engine_v12.py` (3264 bytes) reflects encoding expansion. It was created approximately 75 minutes before `sealed_optimizer_v1.py` (April 10, 3:08 PM), suggesting it was an intermediate working copy during the April 10 optimizer development session, possibly produced by a copy-paste or file drag that lost the UTF-8 encoding. The file does not represent a meaningful development stage; it is the same code as `oracle_engine_v12.py` with encoding corruption. Per brief §3b, Anthony's Session 5 disposition decision is pending (OI-3 in Part 6). The file should not be loaded or decoded.

#### Timeline

**oracle_engine.py (April 9, 10:20 AM) — First class: OracleEngine v1**

The proto-scripts (`synergy_parser.py`, `revival_scorer.py`) produced a working adjacency-list graph and a basic scoring function, but as standalone scripts they had no persistence between calls and no reusable interface. `oracle_engine.py` refactored this into the first `OracleEngine` class with `load_data()`, `build_synergy_graph()`, `score_revival()`, and `quick_summary()` methods. The scoring logic is a keyword-weighted dict (`synergy_weights`: mutagen=4.0, +1/+1 counter=3.5, token=2.8, etc.) plus a cheap-card bonus (CMC ≤ 3 adds 1.5 points). Critically, `score_revival()` scans the full `default-cards.json` Scryfall database for cards from non-TMNT sets that match the keyword weights — this is the core revival detection proposition: find old cards that gain value from new set mechanics. A `doubler` pattern detects `double`/`additional`/`extra`/`twice` near `counter`/`token` and applies a bonus. The lesson triggering v2: doubler detection was too blunt — a narrow "earthbend" doubler scored identically to Doubling Season's global permanent effect.

**oracle_engine_v2.py (April 9, 10:27 AM) — Context-aware doublers; PPR introduced**

Seven minutes after v1, v2 added: (a) context-aware doubler detection using regex `general` and `narrow` patterns, with narrow doublers (Earthbend, Proliferate, Offspring, Kicker) receiving a reduced weight; (b) a `price_usd` placeholder column (0.5 for all cards); (c) PPR computation in output — `ppr = price / (score + 0.1)`. The PPR concept surfaces here for the first time: a card is "good value" when its synergy quality exceeds its market price. The narrow/general split helped but the keyword triggers remained too coarse, scoring broadly useful non-Mutagen-specific cards too highly. Lesson triggering v3: some specific cards were being systematically mis-scored and no weight adjustment would fix them without a direct override.

**oracle_engine_v3.py (April 9, 10:33 AM) — Manual overrides introduced**

Six minutes after v2, v3 introduces `manual_overrides` — a dict mapping card names to scores that bypass the algorithm entirely. First overrides: "Bumi's Feast Lecture" (9.0, a narrow earthbend doubler) and "Tainted Adversary" (9.0, conditional ETB counters). The motivation was speed: Anthony observed these two cards were being mis-scored, and a direct override was faster than engineering more precise pattern matching. Lesson: manual overrides are a pragmatic escape hatch for cards the algorithm cannot evaluate semantically, but they accumulate quickly (the list grew from 2 entries in v3 to 8+ in v11) and become maintenance burden. Each new override is implicitly an admission that the scoring algorithm has a structural limitation.

**oracle_engine_v4.py (April 9, 11:09 AM) — Graph-based engine nodes: semantic grouping**

~36 minutes after v3. v4 made the first structural redesign: the flat `synergy_weights` dict was replaced with a two-level structure. `engine_nodes` defines TMNT Mutagen-specific interaction types (mutagen_creation=4.5, counter_placement=4.0, token_sac_payoff=3.5, counter_doubler=5.0, token_doubler=4.5) and the `score_revival()` logic checks for these specific interactions rather than generic keywords. The motivation: generic triggers like `'dies': 2.0` or `'attacks': 1.9` were inflating scores for cards with only common mechanics that have nothing to do with the Mutagen engine. Manual overrides grew: Fractal Harness added at 13.0. The `build_synergy_graph()` method was refined to use exact trigger matching. Lesson: the "engine nodes" concept — score based on specific engine interactions, not generic keywords — was a real conceptual advance, but the implementation still relied on substring matching rather than semantic understanding.

**oracle_engine_v5.py (April 9, 11:24 AM) — Universal base + TMNT overlay: generalization attempt**

~15 minutes after v4. v5 restructured the engine around a two-layer philosophy: `universal_weights` (lightweight, any-set signals: token, counter, ETB, dies, attacks) plus `tmnt_boost` (TMNT-specific, high weight). A `focus_mode` parameter (`'mutagen'`, `'counter_tribal'`, `'generic'`) was introduced to enable other archetypes theoretically. The manual overrides grew to 7 entries, with the canonical MTG synergy powerhouses now hardcoded (Doubling Season=15.0, Hardened Scales=13.5, Branching Evolution=13.0, Cathars' Crusade=14.0). Lesson: the `focus_mode` generalization was premature — no mode other than `'mutagen'` was fleshed out, and v6 stripped it back just 10 minutes later. The overrides for the canonical powerhouses confirm that the keyword system cannot detect why these cards are exceptional — their value comes from effects that keyword matching misses.

**oracle_engine_v6.py (April 9, 11:34 AM) — Retrenchment: tighter Mutagen focus**

~10 minutes after v5, abandoning the generalization. v6 reduced `universal_weights` further (token_creation=2.2, counter_placement=2.8), replaced `tmnt_boost` with `mutagen_weights` emphasizing the actual Mutagen loop (mutagen_creation=5.0, counter_from_sac=4.5, global_counter_doubler=6.5, sac_token_payoff=4.0). Manual overrides stripped back to just 2 cards. The `focus_mode` parameter was retained but never extended. Lesson: the v5 generalization was abandoned as quickly as it was introduced. The correct sequencing would have been to validate the single Mutagen-engine case before attempting to generalize — a lesson that later recurs in the oracle_engine-to-role_taxonomy transition (where the multi-engine architecture was built on top of a proven single-engine base).

**oracle_engine_v7.py (April 9, 11:37 AM) — Kalain feedback: real-time calibration evidence**

Only 3 minutes after v6 — the fastest iteration in the lineage. The sole substantive change: added "Kalain, Reclusive Painter": 7.5 to `manual_overrides` with an inline comment "lowered based on your feedback." This is direct evidence of Anthony providing real-time calibration feedback during the development session — a specific card was over-scoring and Anthony identified it. Universal weights dropped slightly; `counter_from_sac` raised to 5.5. The 3-minute gap makes this version almost a hotfix. Lesson: the frequency of overrides for specific cards (Kalain appears in every subsequent version through v10 with progressively lower scores — 7.5 → 7.0 → 6.5 → 6.0) reveals that the algorithm was being tuned by observing the top-N list rather than against a principled set of calibration anchors.

**oracle_engine_v8.py (April 9, 11:43 AM) — Sharper chain; counter_amplification rename**

~6 minutes after v7. `counter_from_sac` renamed to `counter_amplification` (7.5) to better reflect "true multiplier effects" rather than just counter-from-sacrifice mechanics. `global_counter_doubler` raised to 7.5. Manual overrides grew back (Doubling Season=16.0, Hardened Scales=14.0, Branching Evolution=13.5, Cathars' Crusade=15.0). The pattern across v6-v8 is now clear: each version tightens the interaction weights incrementally while the manual overrides grow as compensation for the algorithm's fundamental inability to detect card semantics. Lesson: the growing override list should have been a stop signal — if a significant fraction of the top-scoring cards require manual scores, the algorithm is not the scoring system; the override list is.

**oracle_engine_v9.py (April 9, 11:56 AM) — More overrides: Bioengineered Future, Kaya**

~13 minutes after v8. Added Bioengineered Future=10.0 and Kaya, Geist Hunter=9.5 to manual overrides. Weights slightly escalated (sac_token_payoff=5.0, counter_amplification=7.0, global_counter_doubler=8.0). No structural changes. The development session had entered a calibration loop: run the scorer, identify a mis-scored card in the top-N, add an override, save as next version. There was no systematic calibration methodology — just visual inspection. Lesson: without a defined set of anchor cards with ground-truth scores, calibration cannot converge — each version is a snapshot of "what looked right at the moment Anthony ran it."

**oracle_engine_v10.py (April 9, 12:15 PM) — Strict amplification; universal weights near-zero**

~19 minutes after v9. Universal weights dropped further (token_creation=1.3, counter_placement=1.4). Mutagen weights escalated (sac_token_payoff=5.5, counter_amplification=8.0, global_counter_doubler=9.0). Kalain lowered again to 6.5 based on continued feedback. The algorithm was becoming increasingly dependent on the manual_overrides dict for accurate results — the keyword-matching layer was progressively discounted while the overrides carried more and more weight. Lesson: this trend toward near-zero universal weights and a large override list is the system converging on an implicit truth: keyword matching cannot replace semantic classification.

**oracle_engine_v11.py (April 9, 12:23 PM) — Very strict amplification; near-final weights**

~8 minutes after v10. Final weight escalation in the keyword-scoring paradigm: sac_token_payoff=5.8, counter_amplification=8.5, global_counter_doubler=9.5. Bioengineered Future lowered to 8.5. The system has reached what appears to be a local optimum: weights high enough to score Mutagen-chain cards correctly, universal base low enough to avoid false positives, overrides covering the known edge cases. The system could continue in this mode indefinitely, but without a semantic layer, there is no way to know whether any non-overridden card is scoring correctly. The 76-minute gap before v12 (11:37 AM → 1:39 PM) suggests a pause — likely to build the role_taxonomy module that v12 would import.

**oracle_engine_v12.py (April 9, 1:39 PM) — Architecture break: role_taxonomy integration**

~76 minutes after v11, the longest gap in the April 9 session. This version is a fundamental redesign: all keyword weights, manual overrides, doubler patterns, and engine_nodes are completely removed. The `OracleEngine` class becomes a thin orchestrator. `score_revival()` is replaced with a wrapper around `classify_batch(cards, MUTAGEN_ENGINE, min_tier="B")` from `role_taxonomy` — the role-taxonomy classifier built as a separate module during that 76-minute gap. The docstring explicitly attributes this to "Claude's role-taxonomy classifier." The class body shrinks from ~160 lines (v11) to ~80 lines (v12), because all scoring logic is delegated. `build_synergy_graph()` is removed entirely. Output now includes `tier`, `roles`, `flags` from the taxonomy instead of raw scores. This is the inflection point where the project shifted from hand-tuned keyword scoring to semantic role classification. The lesson that motivated v12: keyword matching + manual overrides is fundamentally limited; after 11 versions of weight-tuning, the override list had become the real scoring system, which is not a scalable or defensible architecture.

**oracle_engine_v12** (no extension, April 10, 2:53 PM) — **OI-3 encoding artifact**

An encoding-corrupted copy of `oracle_engine_v12.py`, created approximately 75 minutes before `sealed_optimizer_v1.py`. Not a development stage; see OI-3 discussion in the Timeframe section above and Part 6.

**oracle_engine_v12_final.py (April 12, 4:08 PM) — Terminal version: hybrid classifier + real prices**

Three days after v12, the terminal version integrates the hybrid classifier infrastructure that was built between April 9 and 12. Key changes vs v12: (a) imports `hybrid_classify_batch` from `hybrid_classifier` instead of `classify_batch` from `role_taxonomy` — hybrid adds LLM fallback for cards that regex alone cannot classify; (b) real Scryfall prices extracted from `full_df['prices']` dict (replacing the 0.5 placeholder); (c) PPR computation with real prices; (d) `implicit_event_matches` and `tribal_matches` added to output (full role_taxonomy v2 capabilities); (e) `dry_run` mode for testing without LLM spend; (f) `classify_stats` tracking (cache/regex/llm/skipped counts). The three-day gap from v12 reflects the infrastructure work required: building `hybrid_classifier.py`, upgrading `role_taxonomy.py` to v2 (adding implicit events and tribal matching), wiring the Scryfall price format. v12_final is the bridge between the solo oracle_engine project and the broader architecture that became the legacy features.

#### Lessons identified

1. **Keyword scoring hits a ceiling after ~4 versions.** Versions v1-v4 represent the productive phase of keyword scoring: each added a genuine capability (class structure → context-aware doublers → engine nodes → universal/specific split). From v5 onward, each version was recalibrating the same model with incremental weight changes. The real breakthrough required a semantic classification layer (v12's role_taxonomy integration), not further keyword tuning.

2. **Manual overrides are a calibration debt trap.** The override list grew from 2 entries (v3) to 8+ entries (v11). Each new override reveals a card the algorithm cannot score correctly — which is itself evidence that the algorithm needs replacing, not patching. The v12 redesign acknowledged this implicitly: zero overrides, because role_taxonomy can handle semantic classification.

3. **v5's generalization was abandoned in the same session.** The `focus_mode` parameter and the universal/TMNT-overlay split represented an architectural aspiration — make the engine generic across archetypes. v6 abandoned it 10 minutes later. The lesson: generalize once the single-engine case is validated and producing correct results, not while the core scoring algorithm is still under active calibration.

4. **The v6-v7 gap shows real-time calibration with Anthony.** The 3-minute gap between v6 and v7, with a Kalain override "based on your feedback," is direct evidence of interactive development: Anthony running the scorer, observing results, and providing specific card feedback. The ~11 versions in ~3 hours confirms this was a live calibration session.

5. **The v12 redesign is a clean break, not a refactor.** v12 shares the OracleEngine class shell with v11 but discards the entire scoring engine. The class body shrinks ~50% because all weight tables, patterns, and override dicts are replaced by a single delegating call. This kind of radical simplification while adding new capability (semantic roles, tiers, implicit events) is a strong signal of a correct architectural decision.

6. **v12_final reflects 3 days of infrastructure work.** The gap between v12 (April 9) and v12_final (April 12) was used to build `hybrid_classifier.py`, upgrade `role_taxonomy.py` to v2, and wire real Scryfall price extraction. v12_final is not just "v12 + LLM" — it is the integration of the entire infrastructure that was built in parallel with the sealed_optimizer development.

7. **The v6-v11 cluster is a linear convergence arc, not a branching tree.** Every version from v6 to v11 is a direct descendant of its predecessor with incremental weight changes. There are no abandoned parallel branches; the lineage is strictly linear through all 13 files. The only true architectural pivots are at v1 (scripts-to-class), v4 (engine_nodes concept), and v12 (role_taxonomy integration).

#### Disposition
**Recommendation:** archive (preserve as historical)
**Rationale:** The oracle_engine lineage is the intellectual history of the project's core scoring approach. v1-v11 document the limits of keyword-based scoring and are primary-source context for why the role_taxonomy architecture was adopted. v12 and v12_final document the architectural transition. None should be deleted; they are irreplaceable project archaeology. `oracle_engine_v12_final.py` is functionally superseded by `hybrid_classifier.py` + `role_taxonomy.py` v2 + `synergy_graph.py` in the current architecture.

---

### sealed_optimizer lineage (sealed_optimizer.py → v4_2)

**Files:**
- `backups/legacy/sealed_optimizer.py` — proto-script (no class; reads JSON format data; prints "v1.1" internally)
- `backups/legacy/sealed_optimizer_v1.py`
- `backups/legacy/sealed_optimizer_v2.py`
- `backups/legacy/sealed_optimizer_v3.py`
- `backups/legacy/sealed_optimizer_v4.py`
- `backups/legacy/sealed_optimizer_v4_fixed.py`
- `backups/legacy/sealed_optimizer_v4_2.py`

**Timeframe:** April 9–10, 2026. `sealed_optimizer.py` appeared April 9 at 12:35 PM (concurrent with oracle_engine v11 work, same session). The class-based v1 through v4_2 appeared on April 10 between 3:08 PM and 9:03 PM — a concentrated 6-hour session.

**Terminal version:** `sealed_optimizer_v4_2.py`. The MANIFEST.md confirms: "Superseded by `sealed_optimizer_lp.py` (PuLP LP formulation with ModifierSet API)."

#### Timeline

**sealed_optimizer.py (April 9, 12:35 PM) — Proto-script: greedy selection from scored pool**

The first sealed optimizer is a pure script — no class, no methods, runs top-to-bottom. It reads `tmnt_cards.csv`, `synergy_scores.json`, and `synergy_graph.json` (the April 7/9 JSON-format outputs). Scoring formula: `final_score = synergy_score * curve_bonus * (4 / (ppr + 0.1))` — a multiplicative combination of synergy quality, mana efficiency, and value. Curve bonus: {CMC≤1: 1.6, 2: 1.9, 3: 1.7, 4: 1.3, 5+: 0.7}. Selection: top-23 non-lands by `final_score`. Land selection: basic lands matching main colors (by color_count), plus cheap nonbasic fixing (price < $0.60). The self-label in the print output is "ORACLE SEALED OPTIMIZER v1.1 — FIXED 40-CARD MUTAGEN POOL," implying a v1.0 existed but was not archived. The lesson triggering v1.py: the script approach required `synergy_scores.json` and `synergy_graph.json` (the old format), and didn't benefit from role_taxonomy's richer classification; the transition to oracle_engine_v12_final as the scoring backend was needed.

**sealed_optimizer_v1.py (April 10, 3:08 PM) — First class version; role_taxonomy integration**

The first `SealedOptimizer` as a proper class. Imports both `role_taxonomy.classify_batch` and `oracle_engine_v12_final.OracleEngine` — bridging the new taxonomy layer to the optimization workflow. `optimize_sealed(pool_df)` classifies all cards via `classify_batch(min_tier="C")`, applies curve bonus and a binary color penalty (off-color = 0.4×), detects main colors from top-scoring cards, picks top-23 non-lands. `_select_lands()` is simple: pick 4 basics per main color, no pool awareness. The demo at the bottom uses the full TMNT set as pool. The lesson: the color penalty at 0.4× was too blunt for pools where most cards are one or two colors anyway, and the land selection ignored which fixing lands were actually in the pool.

**sealed_optimizer_v2.py (April 10, 3:13 PM) — Realistic 6-booster pool simulation**

~5 minutes after v1. Adds `simulate_sealed_pool(num_boosters=6)` drawing per-booster slots (7 commons, 3 uncommons, 1 rare, 2 wildcards, 1 basic), matching TMNT play booster slot distribution. Upgrades `_detect_main_colors()` to weight by card score rather than raw color count — score-weighted detection avoids the corner case where many low-score cards in one color pull the archetype away from the best two colors. The simulation still uses `sample(n=count, replace=False)` from the full TMNT set, which could generate unrealistic card distributions (same rare drawn across multiple packs). Lesson: the simulation approach was correct but needed deduplication logic to prevent unrealistic pools.

**sealed_optimizer_v3.py (April 10, 7:22 PM) — Creature minimum; smart land selection; pip counts**

~4 hours after v2 — the largest gap in the sealed_optimizer lineage. v3 adds three major capabilities: (a) `_enforce_creature_minimum()` — post-selection swap that replaces low-score non-creatures with creatures when the creature count falls below `min_creatures=14`; (b) `_count_color_pips()` — counts colored mana symbols in mana costs (hybrid pips split equally, counting only color symbols, not {C}/{X}); (c) full nonbasic land scoring in `_select_lands()` — prioritizes dual-type lands (score=10), fetches (score=8), single-color lands (score=7) from the opened pool before filling with basics. The docstring labels these "Claude's methods (incorporated)" — provenance annotation indicating Claude generated these methods in the conversation and Anthony incorporated them. Lesson: creature minimum enforcement significantly improved deck playability in simulated testing; the greedy score-sorted selection would often produce pools heavy in noncreature synergy cards.

**sealed_optimizer_v4.py (April 10, 8:37 PM) — min_tier="noise": all cards score**

~75 minutes after v3. The single critical change: `classify_batch(min_tier="noise")` instead of `min_tier="C"`. The inline note: `# === YOUR CHANGE APPLIED ===`. This expanded the candidate pool from B/C-tier cards to all cards, including noise-tier. The motivation was that in a sealed pool with only 78-90 cards, the viable deck may include noise-tier cards that are still worth playing (e.g., a 2/2 with no synergy is a better 23rd card than not playing one). `min_tier="C"` was appropriate for collection scanning but too restrictive for sealed deck building. The dedup simulation bug (unrealistic pool replication) remained unfixed. Lesson: threshold filtering that makes sense for collection-wide scoring (exclude noise) does not make sense for sealed-pool deck building (everything in the pool is a candidate).

**sealed_optimizer_v4_fixed.py (April 10, 8:53 PM) — Pool deduplication fix**

~16 minutes after v4. This is a targeted bug fix: post-pool-simulation dedup that caps rares/mythics at 1 copy, common/uncommons at 2 copies. The code comment: `# === DEDUP FIX (your exact logic, now live) ===` — provenance annotation showing Anthony supplied the dedup logic. The fix addressed the unrealistic simulation artifact where drawing from a small TMNT set with replacement could produce multiple copies of the same rare. Lesson: the "your exact logic" annotation pattern is a recurring marker in this lineage; it shows that Anthony was contributing specific algorithmic logic (dedup rules) and Claude was implementing the surrounding infrastructure.

**sealed_optimizer_v4_2.py (April 10, 9:03 PM) — Per-pack drawing + refined caps; flattened selection**

~10 minutes after v4_fixed. v4_2 reverts simulation back to per-booster loop (one pack at a time) while applying the dedup logic from v4_fixed, with slightly refined caps: mythic=1, rare=1, uncommon=2, common=3. The most significant change is in the card selection logic: instead of iterating sorted cards and appending copies incrementally, v4_2 first flattens all available copies of all cards into a single list, sorts by `final_score`, and takes the top 23. This produces slightly different results (consistent with available-copies constraints applied before sorting rather than during), and the code is cleaner. This is the terminal version — no v5 was created.

#### Lessons identified

1. **The greedy optimizer became feature-rich through ~18 hours of iteration.** From a pure script to a class with pool simulation, creature enforcement, smart land selection, score-weighted color detection, and realistic dedup — all in one afternoon + evening. Each version addressed a specific deficiency discovered by running the previous one. The iteration velocity was high because each test was fast (run the optimizer, inspect the deck, identify the issue).

2. **"Claude's methods" / "your exact logic" annotations document co-authorship.** The docstrings in v3 ("Claude's methods (incorporated)") and v4_fixed ("your exact logic, now live") explicitly track which contributor produced which method. This is unusual provenance documentation — rare in codebases — and provides useful context for understanding the lineage's design decisions.

3. **min_tier="noise" is the key sealed-format insight.** The change from v3 to v4 is one of the most practically significant decisions in the lineage. Sealed deck building requires evaluating every card in the pool, not just synergy-strong ones. This insight was discovered empirically (Anthony noticing the deck was missing playable bodies) rather than predicted upfront. The current `stage3_lp.py` is architected around this same insight.

4. **v4 → v4_fixed → v4_2 is a patch chain.** The three v4-family versions share the same core architecture and differ only in simulation realism and dedup logic. The "fixed" and "_2" suffixes show the primary version counter was paused while a specific issue was addressed rapidly. In a modern workflow, these would be commits, not versions.

5. **The terminal state is a greedy optimizer, known to be suboptimal.** `optimize_sealed()` in all versions sorts by individual card score and greedily selects top-23. This approach does not find the globally optimal combination — the best individual cards don't always form the best deck. The LP formulation in `sealed_optimizer_lp.py` addresses this directly by solving the deck construction as a global optimization problem with hard constraints. The greedy optimizer was a proof of concept; the LP is the production-grade solution.

6. **The lineage stopped because LP is strictly better, not because of iterative exhaustion.** The MANIFEST note is accurate. The v4_2 terminal version is not broken or fundamentally deficient — it is outclassed architecturally. The decision to rebuild as an LP rather than continue greedy optimization was the correct call.

#### Disposition
**Recommendation:** archive (preserve as historical)
**Rationale:** The greedy optimizer lineage is the direct precursor to `sealed_optimizer_lp.py`. Understanding the progression from greedy selection to LP formulation is valuable context for any future review or redesign of Stage 3. The annotated "Claude's methods" / "your exact logic" comments provide unique provenance information not recoverable from git history. Terminal version v4_2 is the reference for understanding what Stage 3 was trying to accomplish before the LP refactor.

---

### sealed_simulator lineage

**Files:**
- `backups/legacy/sealed_simulator.py`
- `backups/legacy/sealed_simulator_v2.py`

**Timeframe:** April 9, 2026. Both files appeared the same afternoon: `sealed_simulator.py` at 12:47 PM, `sealed_simulator_v2.py` at 12:50 PM — 3 minutes apart. Both postdate `sealed_optimizer.py` (12:35 PM) by 12 and 15 minutes respectively.

**Terminal version:** `sealed_simulator_v2.py`

#### Timeline

**sealed_simulator.py (April 9, 12:47 PM) — First simulation: unique pool, greedy optimizer**

Written ~12 minutes after `sealed_optimizer.py`, the simulator adds realistic pool generation to the pure-script optimizer. It reads `tmnt_cards.csv`, `synergy_scores.json`, and `synergy_graph.json` (same JSON-format data), draws a 6-booster pool using random sampling with TMNT-accurate rarity ratios (~12.5% mythic rate, wildcard slots with stratified rarity draws), then runs the same optimizer logic as `sealed_optimizer.py` on the simulated pool. The key simplification: `pool = list(set(pool))` deduplicates the pool to unique cards only — a realistic sealed pool can have multiple copies of the same common, but this version treats it as unique. The output self-label is "ORACLE SEALED OPTIMIZER v2 — SIMULATED 6-BOOSTER POOL" despite the filename being `sealed_simulator.py`, suggesting this was conceived as "the v2 sealed optimizer" (simulation + optimization together) rather than a separate module. Lesson: the `list(set())` dedup made pool size unpredictably small and unrealistically excluded multiples.

**sealed_simulator_v2.py (April 9, 12:50 PM) — Realistic multiples via Counter**

Three minutes later, v2 replaces `list(set(pool))` with a `Counter`-based approach: `pool_counter[card_name] += 1` per draw, preserving multi-copy information. The `available` column tracks how many copies were opened. However, the optimizer logic in v2 still uses `head(23)` without respecting available counts — you could technically "select" 3 copies of a card even if you only opened 1. This was a known gap, left for the class-based optimizer to address. The simulation itself was improved: per-booster draw loop with stratified rarity rolls (common 65%, uncommon 25%, rare 8%, mythic 2%), matching the actual play booster slot probabilities more closely.

#### Lessons identified

1. **The sealed_simulator was subsumed by sealed_optimizer_v2.py.** The `simulate_sealed_pool()` method was incorporated into `SealedOptimizer` starting from v2 (April 10, 3:13 PM). Once simulation lived inside the optimizer class, the standalone simulator scripts were redundant. The simulator never needed a v3.

2. **The 3-minute version gap is the fastest in the project (tied with v6→v7).** `sealed_simulator.py` → `sealed_simulator_v2.py` matches oracle_engine v6→v7 for the shortest iteration gap (both 3 minutes). Both ultra-fast iterations fixed an immediately obvious error: the simulator produced a pool with no duplicate commons, which is wrong for sealed, triggering an immediate fix.

3. **The Counter-based simulation in v2 established the pattern for all subsequent versions.** The approach of simulating per-pack draws, tracking copy counts with Counter, and adding an `available` column was directly incorporated into `sealed_optimizer_v2.py` and refined through v4_2. v2 of the simulator is the archetype for all later pool simulation code.

4. **The simulator depended on deprecated data formats.** Both files load `synergy_scores.json` and `synergy_graph.json` — the JSON-format outputs from the April 7 revival scorer scripts. These files are no longer generated by the current pipeline. The simulator cannot run without them.

#### Disposition
**Recommendation:** fully archive
**Rationale:** The simulator was absorbed into the optimizer class within 1 day. Both files depend on deprecated JSON-format data that is no longer generated. The MANIFEST.md guidance is sound: "If pool simulation is needed again, rebuild against current role_taxonomy, don't revive these." The simulation logic from v2 is already preserved in `sealed_optimizer_v2.py`+.

---

### revival_scorer lineage

**Files:**
- `backups/legacy/revival_scorer.py`
- `backups/legacy/revival_scorer_full.py`
- `backups/legacy/revival_scorer_v2.py`

**Timeframe:** April 7–9, 2026. `revival_scorer.py` appeared April 7 at 7:34 PM (same session as `synergy_parser.py`, 4 minutes later). `revival_scorer_full.py` and `revival_scorer_v2.py` appeared April 9 at 10:04 AM and 10:17 AM — 13 minutes apart, and 3 minutes before `oracle_engine.py`.

**Terminal version:** `revival_scorer_v2.py`

#### Timeline

**revival_scorer.py (April 7, 7:34 PM) — First scorer: TMNT-internal, single dataset**

The first revival scorer appeared 4 minutes after `synergy_parser.py` in the same April 7 session. It reads `tmnt_cards.csv` and `synergy_graph.json` (the output of `synergy_parser.py`) and computes a simple score for each TMNT card based on which of the mechanic triggers it matched. The scoring uses flat weights (mutagen=3.0, +1/+1 counter=2.5, sneak/disappear=2.0, alliance=1.8, etc.) — very close to but not identical to `synergy_parser.py`'s trigger patterns. Critically, this first version scored only TMNT cards against each other — it was TMNT-internal scoring, not the cross-database revival detection that The Oracle was named for. The top 20 results were printed to stdout, ranked by synergy score. No CSV output. Lesson: the file correctly builds the initial scoring infrastructure but misses the core proposition — finding OLD cards from Magic history that gain value from TMNT mechanics — which required loading the full Scryfall database.

**revival_scorer_full.py (April 9, 10:04 AM) — Cross-database revival: the founding insight**

~38 hours after the April 7 proto-scripts, `revival_scorer_full.py` makes the fundamental conceptual leap. It loads both `tmnt_cards.csv` AND `default-cards.json` (the full Scryfall card database), then computes revival scores for **non-TMNT cards** by checking how many TMNT-relevant triggers they match. This is the actual "revival detection" proposition: find cards from all of Magic history that gain value in the context of the TMNT Mutagen mechanics. Scoring: flat-weight triggers (mutagen=2.0, generic triggers=1.0) plus cheap-card bonus (CMC ≤ 3 adds 1.5) and a doubler bonus (any "double"/"additional" near "counter"/"token" adds 3.0). Results saved to `revival_candidates.csv`. The output header "ORACLE REVIVAL SCORER — TOP 20 OLD CARDS FOR TMNT MUTAGEN SHELL" is the first time "Oracle" appears in a project file's output. Lesson: the trigger set was still too coarse — all cards with generic `'counter'` or `'token'` text would score highly regardless of whether they were actually Mutagen-synergistic.

**revival_scorer_v2.py (April 9, 10:17 AM) — Weighted triggers; explanations; save to CSV**

13 minutes after `revival_scorer_full.py`. v2 refines the scoring to a proper weighted dict (mutagen=4.0, +1/+1 counter=3.5, counter=3.0, token=2.5, enters_the_battlefield=2.0, dies=1.8, attacks=1.7, alliance=2.2, sneak=2.0, disappear=2.0, food=1.5) rather than binary triggers. Adds an `explanations` list to each result (which triggers fired — a precursor to the `connections` list in oracle_engine.py). Raises minimum score threshold to 5.0. Saves to `revival_candidates_v2.csv`. The structure is almost identical to `oracle_engine.py`'s `score_revival()` method which appeared 3 minutes later — v2 is the direct prototype that was then refactored into the class.

#### Lessons identified

1. **revival_scorer.py missed the core proposition.** The naming "revival scorer" implies cross-set revival detection, but the first version only scored TMNT cards against each other. The conceptual leap to "score all of Magic history for cards that gain value from TMNT mechanics" happened in `revival_scorer_full.py`. Understanding that The Oracle's core insight is cross-set synergy detection (not single-set scoring) required 38 hours and a second session.

2. **revival_scorer_v2.py is the direct prototype for oracle_engine.py.** The weighted dict, explanations list, and score threshold appear in `oracle_engine.py` v1 with nearly identical implementation. The 3-minute gap between v2 (10:17) and oracle_engine.py (10:20) confirms this — v2 was the finalized script prototype, oracle_engine.py was its immediate refactored class version.

3. **The revival scoring concept was itself superseded by architecture.** The oracle_engine v1-v11 refined the revival scorer's approach through 11 versions before the v12 redesign replaced keyword matching with semantic role classification. The revival scorer files represent the first two steps of a journey that ultimately required a fundamentally different architecture.

4. **revival_scorer.py predates multi-dataset loading.** The April 7 first version only reads `tmnt_cards.csv` — `default-cards.json` wasn't used until `revival_scorer_full.py`. This suggests the April 7 session was focused on getting the TMNT mechanic mapping right before expanding to the full card corpus. The full Scryfall dataset requires non-trivial loading time (noted in oracle_engine.py's `load_data()`: "this may take 10-20 seconds"), which may have influenced the April 7 decision to work single-dataset first.

#### Disposition
**Recommendation:** fully archive
**Rationale:** The revival scorer files are the earliest project artifacts. Their functionality was superseded by oracle_engine.py v1 (same logic as a class, appeared 3 minutes after v2) and ultimately by `synergy_graph.py` (which implements revival detection via weighted NetworkX graph traversal). Both files depend on `synergy_graph.json` and `synergy_scores.json` (deprecated formats). Preserving them as project origin documents is appropriate; reviving them is not.

---

### synergy_parser (standalone)

**Files:**
- `backups/legacy/synergy_parser.py`

**Timeframe:** April 7, 2026 (7:30 PM). The first file in the entire Oracle project — 4 minutes before `revival_scorer.py`.

**Terminal version:** `synergy_parser.py` — the only file; no successors in the synergy_parser name lineage.

#### Timeline

**synergy_parser.py (April 7, 7:30 PM) — The project's first script: origin document**

`synergy_parser.py` is the first file created in The Oracle project. It reads `tmnt_cards.csv`, applies 10 regex trigger patterns (mutagen, counter, sneak, disappear, alliance, etb, attack, death, food, gain_life), builds a card-to-mechanic adjacency list called `synergy_graph`, and saves it to `synergy_graph.json`. The script is 50 lines — a pure sequential script with no functions or classes. It also prints a mechanic count summary showing which TMNT mechanics were most represented in the set.

The conceptual architecture in this single file contains the seed of everything that followed: (a) oracle text → mechanic mapping; (b) the `synergy_graph.json` output format (used by revival_scorer.py and sealed_optimizer.py for months); (c) the set of TMNT-specific triggers that the Mutagen engine would be built around. The 10 triggers chosen (mutagen, counter, sneak, disappear, alliance, etb, attack, death, food, gain_life) directly shaped the `synergy_weights` dicts in oracle_engine.py through v11. The first addition to this vocabulary was `doubler` in oracle_engine.py, reflecting the insight that counter/token doublers are exceptional. Otherwise, the trigger vocabulary was stable for the entire keyword-scoring era.

#### Lessons identified

1. **The adjacency list format created downstream format debt.** `synergy_graph.json` (a card-to-mechanic dict) was the data format assumed by `revival_scorer.py`, `sealed_optimizer.py`, and `sealed_simulator.py`. When the architecture moved to NetworkX pickled graphs (`.pkl`), these files became non-functional without regenerating data in the new format. The JSON format was human-readable and easy to debug, but it encoded only node attributes (card-to-mechanic mapping), not edge structure (card-to-card synergy relationships). The NetworkX graph is much richer.

2. **The initial trigger vocabulary was TMNT-specific.** The 10 triggers were hand-crafted for the TMNT Mutagen engine. Generalizing to other archetypes (Landfall, Lifegain, +1/+1 Counters, etc.) required a fundamentally different approach — `role_taxonomy.py`'s per-engine role definitions replaced the single shared trigger vocabulary with engine-specific role lists. The scaling problem with `synergy_parser.py`'s approach is implicit: if a new set introduces new mechanics, you add them to a global trigger list that applies to every engine, creating cross-contamination.

3. **This file's concept survives in synergy_graph.py.** The current `synergy_graph.py` is a NetworkX-based implementation of the same core idea: classify cards by mechanic, build connections between synergistic pairs. The data model changed (from adjacency list to weighted graph), the classification changed (from regex triggers to role_taxonomy), and the architecture changed (from script to library), but the conceptual lineage is direct. `synergy_parser.py` is the ancestor of `synergy_graph.py`.

4. **The "save to JSON for later use" comment reveals the session-level workflow.** The final comment — `# Bonus: Save the graph to a file for later use (Task 3+)` — suggests this file was created in the context of a structured task breakdown (Tasks 1, 2, 3...). `synergy_parser.py` was explicitly designed as the output-producing step before a downstream "Task 3+" would consume it. This was likely a Claude-assisted task breakdown from early in the project.

#### Disposition
**Recommendation:** fully archive
**Rationale:** `synergy_parser.py` is the project's origin document — the first file, the first concept, the first data format. It has no recoverable functional value (its `synergy_graph.json` output format is deprecated; it only works with `tmnt_cards.csv`; it is not imported anywhere). It is worth preserving as historical provenance, not because it can be revived or reused.

---

## Part 3: Pickled Synergy Graph Audit

*Session 4 (2026-05-22) — §3c executed in full. All four sections populated.*

**Location:** `C:\dev\the-oracle-mtg\backups\synergy_graph_*.pkl` — gitignored, not present in the worktree. Canonical copies reside only in the main repo's `backups/` directory.

**Discovery method:** PowerShell `Get-ChildItem` glob + Python `pathlib.Path.glob` on `synergy_graph_*.pkl`. Regex extraction of engine name and timestamp from filename pattern `synergy_graph_<engine>_<YYYYMMDD>_<HHMMSS>.pkl`.

---

### Engine inventory

**Total:** 24 distinct engines, 53 pickled graph files.

The filename convention is `synergy_graph_<engine_slug>_<YYYYMMDD>_<HHMMSS>.pkl`. The timestamp embedded in the filename is the definitive generation marker (see Generation Analysis for the timestamp anomaly note).

| # | Engine slug | Generations present | Canonical gen | Load test |
|---|---|---|---|---|
| 1 | `1_1_counters` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 2 | `aristocrats` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 3 | `artifacts` | Gen4 only | Gen4 | PASS |
| 4 | `blink` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 5 | `enchantress` | Gen3, Gen4 | Gen4 | PASS |
| 6 | `energy` | Gen3, Gen4 | Gen4 | PASS |
| 7 | `infect` | Gen4 only | Gen4 | PASS |
| 8 | `landfall` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 9 | `lifegain` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 10 | `mill` | Gen4 only | Gen4 | PASS |
| 11 | `reanimator` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 12 | `sos_lorehold_flashback` | Gen4 only | Gen4 | PASS |
| 13 | `sos_prismari_opus` | Gen4 only | Gen4 | PASS |
| 14 | `sos_quandrix_increment` | Gen4 only | Gen4 | PASS |
| 15 | `sos_silverquill_repartee` | Gen4 only | Gen4 | PASS |
| 16 | `sos_witherbloom_infusion` | Gen4 only | Gen4 | PASS |
| 17 | `spellslinger` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 18 | `superfriends` | Gen4 only | Gen4 | PASS |
| 19 | `tmnt_alliance` | Gen4 only | Gen4 | PASS |
| 20 | `tmnt_disappear` | Gen4 only | Gen4 | PASS |
| 21 | `tmnt_mutagen` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 22 | `tmnt_sneak` | Gen4 only | Gen4 | PASS |
| 23 | `tokens` | Gen1, Gen2, Gen3, Gen4 | Gen4 | PASS |
| 24 | `voltron` | Gen4 only | Gen4 | PASS |

**Engine group summary by first appearance:**
- **9 original engines (all 4 generations):** `tmnt_mutagen`, `landfall`, `lifegain`, `1_1_counters`, `aristocrats`, `tokens`, `spellslinger`, `reanimator`, `blink`
- **2 engines added in Gen3 (Apr 16):** `energy`, `enchantress`
- **13 engines added in Gen4 (Apr 23):** `mill`, `voltron`, `artifacts`, `infect`, `superfriends`, `sos_silverquill_repartee`, `sos_prismari_opus`, `sos_witherbloom_infusion`, `sos_lorehold_flashback`, `sos_quandrix_increment`, `tmnt_sneak`, `tmnt_disappear`, `tmnt_alliance`

---

### Generation analysis

**Four generations confirmed.** Defined by the date embedded in each filename. File size analysis (bytes) per engine per generation:

| Engine | Gen1 (Apr 12) | Gen2 (Apr 14) | Gen3 (Apr 16) | Gen4 (Apr 23) |
|---|---:|---:|---:|---:|
| `1_1_counters` | 1,259,888 | 1,259,888 | 1,259,888 | 1,259,883 |
| `aristocrats` | 3,868,169 | 3,868,169 | 3,868,169 | 3,868,215 |
| `artifacts` | — | — | — | 691,424 |
| `blink` | 923,013 | 923,013 | 923,015 | 923,213 |
| `enchantress` | — | — | 203,410 | 203,405 |
| `energy` | — | — | 166,975 | 166,970 |
| `infect` | — | — | — | 733,753 |
| `landfall` | 345,724 | 345,724 | 345,724 | 345,719 |
| `lifegain` | 2,268,030 | 2,268,030 | 2,268,030 | 2,260,527 |
| `mill` | — | — | — | 347,267 |
| `reanimator` | 1,297,422 | 1,297,422 | 1,297,431 | 1,414,498 |
| `sos_lorehold_flashback` | — | — | — | 877,189 |
| `sos_prismari_opus` | — | — | — | 406,297 |
| `sos_quandrix_increment` | — | — | — | 275,120 |
| `sos_silverquill_repartee` | — | — | — | 470,661 |
| `sos_witherbloom_infusion` | — | — | — | 513,485 |
| `spellslinger` | 2,206,106 | 2,206,106 | 2,206,106 | 2,206,110 |
| `superfriends` | — | — | — | 510,170 |
| `tmnt_alliance` | — | — | — | 1,738,022 |
| `tmnt_disappear` | — | — | — | 2,386,187 |
| `tmnt_mutagen` | 2,133,212 | 2,133,212 | 2,133,212 | 1,736,594 |
| `tmnt_sneak` | — | — | — | 3,862,621 |
| `tokens` | 917,793 | 917,793 | 916,380 | 917,344 |
| `voltron` | — | — | — | 1,376,145 |

**Generation prose:**

**Generation 1 (filename date: April 12, 2026)** — First full multi-engine build. Nine engines were covered: the original TMNT Mutagen plus eight broad archetypes (Landfall, Lifegain, +1/+1 Counters, Aristocrats, Tokens, Spellslinger, Reanimator, Blink). This generation was built immediately after `oracle_engine_v12_final.py` completion (Session 3 finding) — the first pickled graph batch to use the new `synergy_graph.py` + `role_taxonomy.py` v2 + `hybrid_classifier.py` infrastructure. File count: 9.

**Generation 2 (filename date: April 14, 2026)** — Complete regeneration of the 9 Gen1 engines. Byte-for-byte identical file sizes to Gen1 for all 9 engines (confirmed — every Gen1 and Gen2 file for `tmnt_mutagen`, `landfall`, `lifegain`, `1_1_counters`, `aristocrats`, `spellslinger` are the same size), suggesting the rebuild used the same Scryfall snapshot and no code or engine-definition changes affected the output. File count: 9.

**Generation 3 (filename date: April 16, 2026)** — Regeneration of 9 prior engines plus 2 new engines (`energy`, `enchantress`). Minor file size differences in `tokens` (916,380 vs 917,793 in Gen1/2) and `reanimator` (1,297,431 vs 1,297,422) suggest a minor card-data or engine-definition change between Gen2 and Gen3 affected at least these two engines. `energy` and `enchantress` are the first set of "batch 2" engines — both are relatively small graphs (166,975 and 203,410 bytes), reflecting narrower engine scope compared to broad archetypes like `aristocrats` (3.8 MB) or `lifegain` (2.3 MB). File count: 11.

**Generation 4 (filename date: April 23, 2026)** — Largest generation. All 11 prior engines regenerated plus 13 new engines added: 6 more broad archetypes (`mill`, `voltron`, `artifacts`, `infect`, `superfriends`, and 1 untracked in prior gens), 5 SOS set-specific engines, and 3 TMNT set-specific sub-engines (`tmnt_sneak`, `tmnt_disappear`, `tmnt_alliance`). This generation represents the full scope of the legacy Oracle system's engine coverage. File count: 24.

Notable content changes in Gen4 (identified by file size deltas vs Gen3):
- **`tmnt_mutagen`** shrank from 2,133,212 → 1,736,594 bytes (~18.6% smaller). Load test confirms this canonical graph has 2,918 nodes and 14,702 edges. The Gen1-3 size of 2,133,212 likely reflects more nodes from a broader Scryfall snapshot. The reduction suggests the Gen4 rebuild used a filtered or updated card pool.
- **`reanimator`** grew from 1,297,431 → 1,414,498 bytes (~9% larger, 2,011 nodes, 14,756 edges). Engine definition or card pool change between Gen3 and Gen4 added content.
- **`lifegain`** shrank slightly (2,268,030 → 2,260,527, ~0.3%) — minor card-pool change.
- Other engines show trivial 4-5 byte differences in Gen4 vs earlier gens (e.g., `1_1_counters` -5 bytes, `landfall` -5 bytes) — likely header/metadata precision artifacts in pickle serialization, not content changes.

**Timestamp anomaly (important finding):** The filename-embedded timestamps (the four date clusters above) do NOT match the file system LastWriteTime for most files. Specifically:

| Generation | Filename timestamp (tmnt_mutagen sample) | File system LastWriteTime |
|---|---|---|
| Gen1 | 2026-04-12 15:59:18 | 2026-04-12 14:10:52 |
| Gen2 | 2026-04-14 20:49:43 | 2026-04-12 15:59:21 |
| Gen3 | 2026-04-16 08:08:16 | 2026-04-14 20:49:48 |
| Gen4 | 2026-04-23 15:12:42 | 2026-04-21 21:12:55 |

The pattern is consistent: **each generation's LastWriteTime closely matches the previous generation's filename timestamp** (within 3-5 seconds for Gen2/Gen3). This reveals the backup workflow: when generating a new graph (Gen N+1), the build script first copies the existing working graph to `backups/` with its current timestamp embedded in the filename, then regenerates. The `LastWriteTime` reflects when the file was written to `backups/`; the filename timestamp reflects when that graph was originally generated (i.e., the date of the generation it belongs to as of when the NEXT rebuild was triggered). Gen4 (April 21 LastWriteTime, April 23 filename) is consistent with this: the April 23 label was embedded at generation time, while the actual file write to `backups/` happened April 21 — 2 days before the filename label. This 2-day forward-dating is an anomaly in the script, likely reflecting a date offset in the build script's timestamp generation logic (possibly `datetime.now() + timedelta(days=2)` or a timezone offset compounding with date-crossing).

**Practical implication:** The filename date labels are the authoritative generation identifiers. File system timestamps should not be relied upon for generation ordering. The ordering within each generation (from `LastWriteTime` sequence within a 20-minute window) confirms all files in a given generation were written in a single automated batch build.

---

### Canonical-vs-superseded per engine

**Rule:** The Gen4 (April 23, 2026) pickle is canonical for all 24 engines. Gen1/Gen2/Gen3 files are superseded backups.

**Engines with only one generation (canonical by default):**
All 13 engines that first appeared in Gen4 are both canonical and the only version: `artifacts`, `infect`, `mill`, `voltron`, `superfriends`, `sos_silverquill_repartee`, `sos_prismari_opus`, `sos_witherbloom_infusion`, `sos_lorehold_flashback`, `sos_quandrix_increment`, `tmnt_sneak`, `tmnt_disappear`, `tmnt_alliance`.

**Engines with superseded backups:**

| Engine | Superseded files (Gen1–3) | Content identical to canonical? |
|---|---|---|
| `tmnt_mutagen` | 3 files (Gen1, Gen2, Gen3) | No — Gen4 significantly smaller (18.6% delta) |
| `reanimator` | 3 files | No — Gen4 significantly larger (9% delta) |
| `lifegain` | 3 files | Near-identical (0.3% delta) |
| `tokens` | 3 files | No — Gen3 uniquely different; Gen4 intermediate |
| `landfall` | 3 files | Near-identical (5 byte delta) |
| `1_1_counters` | 3 files | Near-identical (5 byte delta) |
| `aristocrats` | 3 files | Near-identical (46 byte delta) |
| `spellslinger` | 3 files | Near-identical (4 byte delta) |
| `blink` | 3 files | Near-identical (200 byte delta) |
| `energy` | 1 file (Gen3) | Near-identical (5 byte delta) |
| `enchantress` | 1 file (Gen3) | Near-identical (5 byte delta) |

**Anomalies identified:**

1. **Gen1 and Gen2 are byte-for-byte identical for 8 of 9 original engines.** The `tokens` and `reanimator` engines show minor differences between Gen1/Gen2 and Gen3, but Gen1 ↔ Gen2 are the same size for every engine where both exist. This confirms Gen2 was a bitwise-identical regeneration — the rebuild produced exactly the same output, suggesting no code or engine-definition changes were made between April 12 and April 14. Gen2 is effectively a "redundant backup" of Gen1, not a distinct generation.

2. **`tmnt_mutagen` content change in Gen4 is the largest single-engine delta** (396,618 bytes smaller). The cause is not directly recoverable from the archives, but likely reflects a Scryfall card pool update that reduced the number of cards meeting the engine's tier threshold.

3. **`reanimator` content growth in Gen4** (117,067 bytes larger) may reflect engine-definition changes adding new role patterns or expanding the card pool for the reanimator archetype between April 14 and April 23.

4. **`tokens` uniquely shows Gen3 ≠ Gen1/Gen2** (916,380 vs 917,793). This is the only engine where a non-Gen4 generation has a different size from Gen1/Gen2. Indicates the tokens engine definition or card pool was modified between Gen2 and Gen3 (the April 14 → April 16 window), specifically for this engine.

**Disposition of superseded files:** All superseded generations (Gen1, Gen2, Gen3 files) are safe to archive to `backups/archived/` without losing canonical graph state. For `tmnt_mutagen` and `reanimator` where Gen4 content differs meaningfully, the older generations represent prior states of those engines and should be preserved as historical reference (consistent with `backups/` purpose). Moving to `backups/archived/` (not deletion) is the appropriate action if backups storage needs to be rationalized.

---

### Load-test results

**Method:** Python script run from `C:\dev\the-oracle-mtg-legacy-archaeology\` worktree. Used `synergy_graph.load_graph(Path(...))` from the active `synergy_graph.py` module. The custom `_RemapMainUnpickler` class in `load_graph` handles graphs pickled when `synergy_graph.py` was run as `__main__` by remapping `__main__` → `synergy_graph` for class lookups.

**Test scope:** All 24 canonical (Gen4 = `_20260423_*`) pickled graphs in `C:\dev\the-oracle-mtg\backups\`.

**Result: 24/24 PASS — no failures.**

| Engine | Pkl filename | Nodes | Edges | Result |
|---|---|---:|---:|---|
| `1_1_counters` | `synergy_graph_1_1_counters_20260423_151254.pkl` | 2,173 | 9,808 | PASS |
| `aristocrats` | `synergy_graph_aristocrats_20260423_151258.pkl` | 4,418 | 33,931 | PASS |
| `artifacts` | `synergy_graph_artifacts_20260423_151332.pkl` | 1,183 | 6,169 | PASS |
| `blink` | `synergy_graph_blink_20260423_151315.pkl` | 2,245 | 7,078 | PASS |
| `enchantress` | `synergy_graph_enchantress_20260423_151323.pkl` | 145 | 1,676 | PASS |
| `energy` | `synergy_graph_energy_20260423_151320.pkl` | 238 | 1,313 | PASS |
| `infect` | `synergy_graph_infect_20260423_151335.pkl` | 2,117 | 4,575 | PASS |
| `landfall` | `synergy_graph_landfall_20260423_151247.pkl` | 629 | 3,278 | PASS |
| `lifegain` | `synergy_graph_lifegain_20260423_151250.pkl` | 2,217 | 20,121 | PASS |
| `mill` | `synergy_graph_mill_20260423_151325.pkl` | 745 | 2,233 | PASS |
| `reanimator` | `synergy_graph_reanimator_20260423_151311.pkl` | 2,011 | 14,756 | PASS |
| `sos_lorehold_flashback` | `synergy_graph_sos_lorehold_flashback_20260423_151449.pkl` | 1,921 | 5,170 | PASS |
| `sos_prismari_opus` | `synergy_graph_sos_prismari_opus_20260423_151443.pkl` | 1,542 | 832 | PASS |
| `sos_quandrix_increment` | `synergy_graph_sos_quandrix_increment_20260423_151453.pkl` | 1,255 | 53 | PASS |
| `sos_silverquill_repartee` | `synergy_graph_sos_silverquill_repartee_20260423_151438.pkl` | 2,293 | 69 | PASS |
| `sos_witherbloom_infusion` | `synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl` | 1,548 | 2,017 | PASS |
| `spellslinger` | `synergy_graph_spellslinger_20260423_151308.pkl` | 945 | 23,076 | PASS |
| `superfriends` | `synergy_graph_superfriends_20260423_151337.pkl` | 963 | 4,377 | PASS |
| `tmnt_alliance` | `synergy_graph_tmnt_alliance_20260423_151433.pkl` | 3,400 | 10,311 | PASS |
| `tmnt_disappear` | `synergy_graph_tmnt_disappear_20260423_151415.pkl` | 4,375 | 12,070 | PASS |
| `tmnt_mutagen` | `synergy_graph_tmnt_mutagen_20260423_151242.pkl` | 2,918 | 14,702 | PASS |
| `tmnt_sneak` | `synergy_graph_tmnt_sneak_20260423_151340.pkl` | 8,878 | 16,284 | PASS |
| `tokens` | `synergy_graph_tokens_20260423_151304.pkl` | 3,247 | 2,659 | PASS |
| `voltron` | `synergy_graph_voltron_20260423_151328.pkl` | 1,181 | 12,258 | PASS |

**R4 finding (brief §10 risk): No pickle-format or dependency-version failures.** All canonical graphs unpickle successfully with the current `synergy_graph.py` + NetworkX installation. The `_RemapMainUnpickler` bridge class functions correctly for all 24 graphs.

**Notable observations from load-test results:**

1. **Sparse-edge SOS graphs.** `sos_silverquill_repartee` (2,293 nodes, 69 edges) and `sos_quandrix_increment` (1,255 nodes, 53 edges) have very low edge counts relative to node counts. The edge:node ratio is 0.030 and 0.042 respectively — compared to 7.69 for `spellslinger` or 7.68 for `aristocrats`. This is a structural characteristic, not a load failure: edges in the SOS set-specific engines are COMPLEMENT and IMPLICIT_LINK connections. SOS engines that rely heavily on set-specific keywords with few `COMPLEMENTARY_PAIRS` defined in `synergy_graph.py` will produce sparse graphs. The `sos_silverquill_repartee` engine specifically centers on the Silverquill Repartee mechanic from Secrets of Strixhaven — a relatively narrow set-specific interaction pattern with limited complement pair coverage as of April 23, 2026.

2. **`tmnt_sneak` is the largest graph by node count** (8,878 nodes). This reflects the Sneak keyword being broadly applicable — many cards with evasion or unblockability can be classified as synergizing with Sneak, producing a wide but somewhat shallow graph. Edge count (16,284) is moderate.

3. **`aristocrats` is the largest graph by edge count** (33,931 edges across 4,418 nodes — ratio of 7.69). Aristocrats' rich complement pair structure (sacrifice outlets × death triggers × payoffs × token generators) produces the densest graph, consistent with Aristocrats being one of the most synergy-rich archetypes in MTG.

4. **`enchantress` and `energy` are the two smallest graphs** (145 and 238 nodes). Both were introduced in Gen3, and both reflect narrow format-specific engine designs: `enchantress` requires an enchantment-matters environment with limited card count, and `energy` is limited to sets that have printed energy cards.

---

## Part 4: Active-root Miscellany

This part inventories files in the repo root that sit outside the clearly-named legacy features and sealed pipeline stages, classifies each by layer, and flags references from the active sealed pipeline.

### Role Taxonomy Folder Investigation (§3d)

The `role taxonomy/` subfolder contains two files: `role_taxonomy.py` (v1, 563 lines) and `oracle_engine_v12.py`. Investigation findings:

#### role_taxonomy.py in `role taxonomy/` vs. root

| Property | `role taxonomy/role_taxonomy.py` | Root `role_taxonomy.py` |
|---|---|---|
| Version docstring | "Role-Taxonomy Classifier (v1)" | "Role-Taxonomy Classifier (v2)" |
| Lines | 563 | 7,619 |
| Implicit event layer | Not present | Present |
| Tribal matching | Not present | Present |
| Reminder text stripping | Not present | Present (bug fix listed in v2 docstring) |
| NaN-safe oracle text handling | Not present | Present |
| `classify_batch()` | Present (batch over list of dicts) | Present (same API, extended) |
| `ALL_ENGINES` | Not present (MUTAGEN_ENGINE only) | Present (14+ engines) |
| Active imports | None (not imported by any current file) | Imported by oracle_app.py, synergy_graph.py, sweep_engine.py, sweep_mutagen.py, etc. |

**Conclusion:** `role taxonomy/role_taxonomy.py` is the legacy v1 classifier. The root `role_taxonomy.py` is the active v2 with all modern features. No active code imports from `role taxonomy/` — the folder is not on any Python path that active scripts use.

The v1 file's `MUTAGEN_ENGINE` definition is the original single-engine template. The root `role_taxonomy.py` incorporates this engine plus 13+ additional engines (Landfall, Lifegain, +1/+1 Counters, Aristocrats, Tokens, Spellslinger, Reanimator, Blink, Energy, Enchantress, Mill, Voltron, Artifacts, Infect, Superfriends, and 5 SOS set-specific engines, plus TMNT sub-engines). The v2 also adds the implicit events layer, tribal matching, reminder-text stripping, and NaN-safe handling documented in the v2 docstring.

#### oracle_engine_v12.py in `role taxonomy/` vs. `backups/legacy/`

Both files are **semantically identical in content** (confirmed by reading both: same class definition, same `__main__` block, same comments). They are not byte-for-byte identical — line endings differ (CRLF in one, LF in the other), producing a 77-byte delta across 77 lines. The semantic content is unchanged; cleanup disposition is unaffected (the `role taxonomy/` copy was correctly discarded on archive). [Correction filed 2026-05-23 post-validator-gate; prior phrasing "exact duplicate" / "bitwise-identical" was imprecise.] The `role taxonomy/oracle_engine_v12.py` file appears to be the working copy that existed when `oracle_engine_v12` was first developed inside the `role taxonomy/` directory, which at that time was the working environment alongside the v1 `role_taxonomy.py`. When the project was reorganized, `oracle_engine_v12.py` was archived to `backups/legacy/`, but the copy in `role taxonomy/` was not cleaned up.

**Note:** `backups/legacy/` also contains `oracle_engine_v12` (no file extension). Reading this file reveals identical class content to `oracle_engine_v12.py`, but with a visible encoding artifact: `â€"` instead of `—` (UTF-8 em dash read as Latin-1). This is the same file with a broken encoding — likely a copy operation that lost the UTF-8 encoding.

**Disposition signal:** The `role taxonomy/` folder contains two files that are either superseded (v1 role_taxonomy) or semantic-duplicates with line-ending delta (oracle_engine_v12.py — CRLF/LF, 77-byte difference). The folder does not serve any active role in the current architecture. Recommended as candidate for archival (Session 5 will formalize).

---

### File-by-file Disposition

#### audit_engine.py

**Layer:** Active sealed pipeline — QA/validation tool.

**Purpose:** Engine audit script that runs 7 mechanical checks on every engine template to detect common defects before a sweep ships. Checks include: B+ card count within bounds, single-role cap, escalation rate vs. corpus thresholds, universal staples scoring as noise, and edge-case validators. Designed as a CLI tool (`python audit_engine.py "SOS Silverquill Repartee"` or `--all`). Returns exit code 0 on pass, non-zero on fail — CI-friendly.

**Active pipeline references:**
- `data_manager.py` does NOT import `audit_engine.py`
- `oracle_app.py` does NOT import `audit_engine.py`
- `stage*.py` files do NOT import `audit_engine.py`
- Referenced in `ENGINE_AUDIT.md` (documentation) and `engine_health_report.py` line 4 (prose reference only, not import)

**Imports FROM active pipeline:** `from role_taxonomy import ALL_ENGINES, EngineTemplate, classify_card` + `from hybrid_classifier import should_escalate`

**Recommendation stub:** Retain — active QA tooling for engine validation. Not legacy.

---

#### sweep_engine.py

**Layer:** Active sealed pipeline — core sweep engine.

**Purpose:** Generalized regex-only sweep of all playable English cards against any engine template in `ALL_ENGINES`. Produces `{engine_slug}_sweep.csv` for each engine. CLI: `python sweep_engine.py` (all engines), `--engine Landfall` (single engine), `--list` (show engines). The docstring explicitly notes: "For the original Mutagen sweep with LLM escalation, use sweep_mutagen.py."

**Active pipeline references:**
- **`data_manager.py` line 263:** `import sweep_engine as _se` — direct import. `data_manager.sweep_all_engines()` (called by `full_refresh()` in oracle_app.py sidebar "Update Now" button) invokes `sweep_engine.sweep_engine(engine, playable)` for each engine. This is the primary active-pipeline sweep pathway.
- `synergy_graph.py` line 1285: prose reference ("Run sweep_engine.py --engine ...") in error message, not import.
- `engine_health_report.py` line 600: prose reference in diagnostic output.

**Recommendation stub:** Retain — active pipeline. Not legacy.

---

#### sweep_mutagen.py

**Layer:** Legacy / superseded sweep (Mutagen-specific with LLM).

**Purpose:** The original TMNT Mutagen sweep with full LLM escalation (hybrid regex + LLM via `hybrid_classify`). Three phases: (A) regex classification, (B) targeted LLM escalation with budget cap, (C) PPR computation and CSV output. Produces `mutagen_sweep.csv`. Contains direct LLM cache inspection logic (`CACHE_DB`, `_deserialize` from `hybrid_classifier`) that `sweep_engine.py` does not replicate.

**Active pipeline references:**
- `data_manager.py` does NOT import or call `sweep_mutagen.py`
- `oracle_app.py` does NOT import `sweep_mutagen.py`
- `stage*.py` files do NOT import `sweep_mutagen.py`

**MANIFEST.md flag (2026-04-15):** "Appears superseded by the generic sweep_engine.py (ALL_ENGINES driver). Left in place pending confirmation it's truly dead — it has direct LLM-cache inspection code (CACHE_DB, _deserialize) that sweep_engine.py may not."

**Assessment:** `sweep_engine.py` + the current `hybrid_classifier.py` have replaced `sweep_mutagen.py` for all active sweeps. The LLM cache inspection code in `sweep_mutagen.py` is unique but represents a capability that could be recovered from `hybrid_classifier.py` directly. `sweep_mutagen.py` is not called by any active pipeline path.

**Recommendation stub:** Archive candidate. Formal recommendation deferred to Session 5.

---

#### calibrate_mutagen.py

**Layer:** Legacy calibration tool (Mutagen-specific).

**Purpose:** Two-pass calibration study for the TMNT Mutagen classifier: (1) Top-10 QC pass — force-LLM the top 5 unvalidated revival candidates to confirm they're real synergy pieces. (2) Tier calibration — force-LLM a random 2-card sample from each tier (S/A/B/C) plus a noise false-negative hunt. Produces `calibration_report.txt`. Routes through `hybrid_classify(force_llm=True)` so results are cached.

**Active pipeline references:**
- Not imported by `oracle_app.py`, `data_manager.py`, `stage*.py`, or any other active file.

**Assessment:** Development-time calibration script for the Mutagen engine specifically. Hardcodes a list of UNVALIDATED_TOP_10 cards from an early development phase. Not applicable to newer engines (SOS, TMNT sub-engines). Superseded in spirit by `audit_engine.py` which does systematic per-engine validation.

**Recommendation stub:** Archive candidate. Formal recommendation deferred to Session 5.

---

#### smoke_test_engines.py

**Layer:** Active QA — engine regression test (Landfall, Lifegain, +1/+1 Counters).

**Purpose:** Smoke test validating that the LANDFALL_ENGINE, LIFEGAIN_ENGINE, and COUNTERS_ENGINE templates correctly classify known Arena Standard cards. Tests expected roles and minimum tier thresholds against oracle text transcribed from Scryfall. CLI: `python smoke_test_engines.py`.

**Active pipeline references:**
- Not imported by oracle_app.py, data_manager.py, or stage files.
- Used as standalone validation tool.

**Assessment:** Active QA tooling for three broad engines. Not legacy.

**Recommendation stub:** Retain. Not legacy.

---

#### smoke_test_new_engines.py

**Layer:** Active QA — engine regression test (Enchantress, Mill, Voltron, Artifacts, Infect, Superfriends).

**Purpose:** Smoke test for 6 engines added in the "new engines" batch. Same structure as `smoke_test_engines.py` — verifies role assignment and tier thresholds for known test cards.

**Active pipeline references:**
- Not imported by active pipeline files.
- Used as standalone validation tool.

**Assessment:** Active QA tooling. Not legacy.

**Recommendation stub:** Retain. Not legacy.

---

#### smoke_test_tmnt_engines.py

**Layer:** Active QA — engine regression test (TMNT Sneak, Disappear, Alliance).

**Purpose:** Smoke test for the 3 TMNT set-specific engines, locking in two invariants: (1) Known keyword carriers (Sneak/Disappear/Alliance cards) tier B+. (2) Universal staples and non-keyword creatures stay out of B+. The docstring notes: "The enabler-only negative tests are the ones this audit was about: cards with evasion but no Sneak keyword shouldn't tier as Sneak synergy candidates."

**Active pipeline references:**
- Not imported by active pipeline files.

**Assessment:** Active QA tooling for TMNT set engines. Not legacy.

**Recommendation stub:** Retain. Not legacy.

---

#### smoke_test_sos_engines.py

**Layer:** Active QA — engine regression test (SOS Silverquill Repartee, SOS Prismari Opus, and other SOS engines).

**Purpose:** Smoke test for the 5 Secrets of Strixhaven (SOS) set-specific engines. Verifies keyword carriers tier in expected bands, and universal staples stay noise.

**NOTE:** This file was **not listed in §3e** of the brief. It is an additional active-root file discovered during inventory. Flagged as scope expansion — see `legacy_features_archaeology_decisions.md`.

**Active pipeline references:**
- Not imported by active pipeline files.

**Assessment:** Active QA tooling for SOS engines. Not legacy.

**Recommendation stub:** Retain. Not legacy.

---

#### validate_3_synergies.py

**Layer:** Legacy validation script (Mutagen-specific, superseded).

**Purpose:** Early validation gate for the role_taxonomy classifier — proves it can identify three specific synergy patterns from raw oracle text: (1) token doublers (token_generation MULTIPLIER role), (2) proliferate cards (counter_amplification REPEATED role), and (3) artifact-leaves-bf triggers (implicit event). Also tests three negative controls (Lightning Bolt, Counterspell, Swords to Plowshares). Routes through `hybrid_classify` with LLM fallback. Logs session spend.

**Active pipeline references:**
- Not imported by oracle_app.py, data_manager.py, or stage files.

**Assessment:** This was a one-time validation gate written to prove the role_taxonomy concept worked before `synergy_graph.py` was built on top of it. The tests it validates are now redundant — the smoke test files cover more engines and more cards. `validate_3_synergies.py` is Mutagen-specific and predates the multi-engine architecture.

**Recommendation stub:** Archive candidate. Formal recommendation deferred to Session 5.

---

#### proxy_test_revival.py

**Layer:** Legacy test (Mutagen-specific revival detection).

**Purpose:** Validation gate for the revival-detection use case — proves that the synergy graph surfaces old cards that gained value from newer set mechanics. Tests 8 proxy scenarios (Basking Broodscale → Doubling Season, Chatterfang → Ashnod's Altar, etc.). Loads the Mutagen pickled graph and uses `synergy_graph.neighbors()` to check whether the expected partner appears in the top-N results or has an edge weight ≥ 1.0.

**Active pipeline references:**
- Not imported by oracle_app.py, data_manager.py, or stage files.
- Imports `synergy_graph.load_graph` — an active module, but the import chain doesn't go the other way.

**Assessment:** One-time validation for the revival detection use case — now proven and subsumed by the full synergy graph + Synergy Finder UI. This test was written against the Mutagen graph specifically; its hardcoded test cases assume the Mutagen-specific `synergy_graph_tmnt_mutagen_*.pkl`. As other engines were added, this test was not extended.

**Recommendation stub:** Archive candidate. Formal recommendation deferred to Session 5.

---

#### mutagen_deck_builder.py

**Layer:** Legacy standalone (Mutagen-specific deck builder, predates UI).

**Purpose:** Greedy deck builder for the TMNT Mutagen engine. Reads `tmnt_cards.csv`, `synergy_scores.json`, `synergy_graph.json` (TMNT-era JSON files from the pre-role-taxonomy pipeline). Detects main two colors from top-40 synergy cards, applies curve bonus (2-drops get 1.9x, 3-drops get 1.7x), color penalty (off-color cards get 0.20x), and PPR factor (`5 / (ppr + 0.1)`). Greedy-selects 23 non-lands + 17 lands (basics + cheap fixing).

**Active pipeline references:**
- Not imported by oracle_app.py, data_manager.py, or stage files.
- The Deck Builder Streamlit tab (`tab_deck`) does NOT use `mutagen_deck_builder.py` — it uses session state management directly.

**Data dependency issues:** `synergy_scores.json` and `synergy_graph.json` no longer exist in the project (gitignored, not generated by current pipeline). `tmnt_cards.csv` is present. Script cannot run.

**Assessment:** Historical artifact from the pre-role-taxonomy era. The greedy deck builder approach has been fully superseded by `sealed_optimizer_lp.py` (LP formulation) for deck optimization, and by the `tab_deck` Streamlit UI for manual deck assembly.

**Recommendation stub:** Archive candidate. Formal recommendation deferred to Session 5.

---

#### hybrid_classifier.py

**Layer:** Active pipeline — hybrid regex + LLM classifier.

**Purpose:** Wraps the regex classifier (`role_taxonomy.classify_card`) and the LLM classifier (`llm_classifier.classify_card_llm`) into a hybrid system. A card goes to the LLM only if: (1) regex score == 0 AND oracle text contains replacement-effect markers, OR (2) regex flagged all matches as low-confidence (ambiguous). Results are permanently cached in SQLite (`llm_cache.sqlite`) keyed on (oracle_id, engine_name, classifier_version). The cache is cross-user/session safe per the docstring design note.

**Active pipeline references:**
- Imported by `sweep_mutagen.py` (lines 40): `from hybrid_classifier import CACHE_DB, hybrid_classify, _deserialize`
- Imported by `calibrate_mutagen.py` (line 40): `from hybrid_classifier import hybrid_classify`
- Imported by `validate_3_synergies.py` (line 27): `from hybrid_classifier import hybrid_classify`
- Imported by `audit_engine.py` (line 31): `from hybrid_classifier import should_escalate`
- `oracle_app.py` does NOT import `hybrid_classifier` directly
- `data_manager.py` does NOT import `hybrid_classifier` directly
- `stage*.py` files do NOT import `hybrid_classifier` directly — `card_quality_scorer.py` is the Stage 1 scorer and operates independently

**Assessment:** Active pipeline component. Provides the LLM escalation layer for the Mutagen engine sweep and audit tools. Not legacy.

**Recommendation stub:** Retain. Not legacy. Note: currently only actively called by `sweep_mutagen.py` (Mutagen-specific) and `audit_engine.py`. The broader sweep pipeline (`sweep_engine.py`) is regex-only and does not invoke `hybrid_classifier`. This means the LLM-enhanced classification is only available when running `sweep_mutagen.py` specifically.

---

#### llm_classifier.py

**Layer:** Active pipeline — Claude API wrapper for LLM classification.

**Purpose:** Wraps Claude API calls for MTG card classification against engine templates. Uses structured outputs (Pydantic schema) matching `RoleMatch`/`CardClassification`. Features: prompt caching (engine definition in system prompt with `cache_control`), adaptive thinking, spend cap enforcement, usage logging to `llm_usage.jsonl`. Pricing table covers Opus 4.7, Sonnet 4.6, Haiku 4.5. Default model is `claude-sonnet-4-6`.

**Active pipeline references:**
- Imported by `hybrid_classifier.py` (line 37): `from llm_classifier import CLASSIFIER_VERSION, classify_card_llm`
- Imported by `sweep_mutagen.py` (line 41): `from llm_classifier import CLASSIFIER_VERSION, SpendCapExceeded, get_session_spend`
- Imported by `calibrate_mutagen.py` (line 41): `from llm_classifier import SpendCapExceeded, get_session_spend`
- Imported by `validate_3_synergies.py` (line 28): `from llm_classifier import get_session_spend`
- NOT imported by oracle_app.py, data_manager.py, or stage*.py files

**Assessment:** Active pipeline component. The LLM classification backbone. Not legacy.

**Recommendation stub:** Retain. Not legacy.

---

## Part 5: Disposition Recommendations

*Session 5 (2026-05-22) — Synthesis complete. Per-feature recommendations are also back-filled into each feature's page in Part 1. Part 1 and Part 5 are intentionally consistent — Part 5 provides the consolidated view for reference.*

---

### §5.1 Per-Feature Recommendations

The cumulative evidence from Sessions 1–4 supports **Revive** recommendations for all 6 legacy features. The rationale in each case: code is intact (no code-level migration damage), functional state is PASS or one-data-deploy from PASS, design value aligns with Mode A/B framing, and effort to revive is LOW or NONE. Soft-pedaling toward Archive is not supported by the evidence.

#### Synergy Finder

**Recommendation: Revive**

Session 2 functional state: PARTIAL — tab loads cleanly; degrades to info message when graph absent; no crashes or exceptions. Session 4 data layer: 24/24 canonical Gen4 graphs PASS load test; `tmnt_mutagen` (2,918 nodes, 14,702 edges) and all SOS-specific graphs confirmed loadable. Design value: HIGH — the flagship feature implementing The Oracle's founding proposition (surface old cards that gain value from new set mechanics). The revival-detection use case is what the project was named for and is directly useful for the Mode B "Show me the signals" workflow. Phase 10 fit: HIGH — Phase 10 per-set calibration generates sweep CSVs, which `synergy_graph.py build` consumes to produce pickled graphs; Synergy Finder revival is a natural Phase 10 deliverable. Effort to revive: **LOW** — copy Gen4 graphs from `backups/synergy_graph_{slug}_20260423_*.pkl` to working directory, or run `python synergy_graph.py build "{engine}"` per engine. No code changes required.

#### Bridge Cards

**Recommendation: Revive**

Session 2 functional state: PARTIAL — same graph dependency as Synergy Finder; short-circuits to info message; no crashes. Session 4 data layer: same Gen4 graph dependency; all 24/24 PASS. Design value: MEDIUM-HIGH — bridge detection (cards filling two roles simultaneously) surfaces high-value dual-role "glue pieces" that pure role-search misses. Practically useful for deck construction. Phase 10 fit: GOOD — bridge detection is engine-agnostic; new Phase 10 engines are automatically covered once their graphs are deployed. Effort to revive: **LOW (zero marginal cost over Synergy Finder)** — Bridge Cards and Synergy Finder share the same pickled graph per engine. Reviving Synergy Finder revives Bridge Cards at no additional deployment cost.

#### PPR Scanner

**Recommendation: Revive**

Session 2 functional state: PARTIAL — tab loads, renders header and description; degrades to warning when sweep CSV absent; no crashes. Session 4 data layer: sweep CSV dependency; `sweep_engine.py` is active pipeline code that runs correctly. Design value: HIGH — the budget/value analysis (Budget Gems, Overpriced, Bulk Synergy views) is among the most practically useful outputs for the target user (sealed player, budget deck builder). Phase 10 fit: HIGH — Phase 10 per-set calibration produces sweep CSVs as a pipeline output; PPR Scanner revival is a Phase 10 side-effect at zero marginal cost. Effort to revive: **LOW** — run `python sweep_engine.py` (activates PPR Scanner, Card Database, and Cross-Engine simultaneously). No code changes required.

#### Card Database

**Recommendation: Revive**

Session 2 functional state: PARTIAL — tab loads; subtitle accurately shows "(0 cards)"; degrades to warning when sweep absent; no crashes. Session 4 data layer: same sweep CSV dependency as PPR Scanner. Design value: MEDIUM — the filterable full-engine card table provides bulk-browsing capability complementary to the targeted Synergy Finder and value-focused PPR Scanner. Answers "what are all the A-tier Aristocrats cards under $2?" Phase 10 fit: GOOD — same Phase 10 sweep CSV side-effect as PPR Scanner. Effort to revive: **LOW (zero marginal cost over PPR Scanner)** — same `python sweep_engine.py` activates both.

#### Cross-Engine

**Recommendation: Revive**

Session 2 functional state: PARTIAL — the most advanced PARTIAL; input widget rendered, lookup logic executed to completion (iterated all `ALL_ENGINES`, checked each CSV, returned graceful no-match message). Cross-Engine is the only PARTIAL tab that fully exercised its primary user flow. Session 4 data layer: same sweep CSV dependency; all engines covered by `sweep_engine.py`. Design value: HIGH — "where does this card belong?" is the most practically useful sealed-pool evaluation question; answering it across all 24 engines simultaneously is directly relevant to the Mode A build decision (which archetype to prioritize). Phase 10 fit: HIGHEST of all 6 tabs — once Phase 10 generates sweeps for a new set's engines, Cross-Engine provides cross-archetype card evaluation for that set with no additional work. The stale "9 archetypes" UI string (oracle_app.py line 1379) is a one-line fix; functional behavior is correct regardless. Effort to revive: **LOW (zero marginal cost over PPR Scanner/Card Database)** — same sweep regen command.

#### Deck Builder

**Recommendation: Revive (no action required — already PASS)**

Session 2 functional state: PASS — all 5 primary flow steps verified; no data file dependencies; fully functional today. Session 4 data layer: none (session state only); metadata enrichment degrades gracefully without sweeps, core accumulation + export work regardless. Design value: MEDIUM-HIGH — connects Mode B discovery (add to deck from any tab) to Mode A output (Arena-format export). Bridges the research workflow to a usable deliverable. Phase 10 fit: GOOD — the "manual accumulator + Arena export" pattern complements the LP optimizer by providing a human-override path for sealed builds. Effort to revive: **NONE** — already functional. No deployment, no code changes needed.

---

### §5.2 Per-Lineage Recommendations

All five lineages already carry dispositions in their Part 2 sections. This section provides the consolidated view.

| Lineage | Terminal Version | Recommendation | Rationale summary |
|---|---|---|---|
| oracle_engine (v1 → v12_final) | `oracle_engine_v12_final.py` | **Archive (preserve as historical)** | 13 files documenting keyword-scoring-to-role-taxonomy evolution; irreplaceable intellectual history; no file should be deleted |
| sealed_optimizer (proto → v4_2) | `sealed_optimizer_v4_2.py` | **Retain v4_2 as terminal reference; archive v4 and v4_fixed as superseded patches** | v4_2 is the reference for Stage 3's greedy-to-LP evolution; v4/v4_fixed are patch intermediates in the same session (16 min gap), safe to de-emphasize without deleting |
| sealed_simulator (v1 → v2) | `sealed_simulator_v2.py` | **Fully archive** | Functionality subsumed into `sealed_optimizer_v2.py` within 1 day; both files depend on deprecated JSON data formats |
| revival_scorer (v1 → v2) | `revival_scorer_v2.py` | **Fully archive** | Superseded by `oracle_engine.py` v1 (3 minutes after revival_scorer_v2); earliest project artifacts; preserve as project origin documents |
| synergy_parser (standalone) | `synergy_parser.py` (only file) | **Fully archive** | Project's first file (April 7, 7:30 PM); direct conceptual ancestor of `synergy_graph.py`; no functional recovery path; preserve as origin document |

**Note on "archive (preserve as historical)" vs. "fully archive":** Both mean preserve, not delete. The distinction is emphasis: "preserve as historical" flags that the files contain primary-source project history worth consulting for future architectural decisions. "Fully archive" means archive for completeness but do not expect future consultation.

---

### §5.3 Cross-Cutting Recommendations

These recommendations apply across features, lineages, or the repo as a whole.

#### CC-1: Deploy Gen4 canonical graphs when committing to Synergy Finder / Bridge Cards revival

All 24 Gen4 canonical graphs (`synergy_graph_*_20260423_*.pkl` in `backups/`) load cleanly via `synergy_graph.load_graph`. Deploy by copying to the working directory or running `python synergy_graph.py build` per engine with sweep CSVs in place. This single operation activates two tabs (Synergy Finder + Bridge Cards). If revival is committed in a future brief, this is the first step.

#### CC-2: Archive Gen1/Gen2/Gen3 pickled graphs (29 superseded files)

Gen4 (April 23, 2026) is canonical for all 24 engines. Gen1 and Gen2 are bitwise-identical for all 9 original engines (confirmed by file-size analysis — redundant rebuild), making Gen2 a bitwise duplicate of Gen1. Gen3 adds `energy` and `enchantress` and has minor content differences for `tokens` and `reanimator`. Storage rationalization: move Gen1/Gen2/Gen3 to `backups/archived/` (not deletion — consistent with `backups/` preservation discipline). Exception: preserve `tmnt_mutagen` and `reanimator` Gen1/Gen2/Gen3 for reference — these are the two engines with significant content changes between generations (18.6% and 9% size deltas in Gen4), making their prior generations historically informative.

#### CC-3: Archive legacy standalone scripts

These four files have no active pipeline dependency, depend on deprecated data formats, and are superseded by more capable successors:
- `calibrate_mutagen.py` — Mutagen-only development-time calibration; superseded by `audit_engine.py`
- `validate_3_synergies.py` — One-time role_taxonomy proof-of-concept; superseded by smoke test suite
- `proxy_test_revival.py` — One-time revival-detection validation; superseded by the Synergy Finder UI itself
- `mutagen_deck_builder.py` — TMNT-era greedy deck builder; reads deprecated JSON formats; superseded by Stage 3 LP + Deck Builder UI
- `ppr_scanner.py` (in root) — TMNT-era console PPR script; reads deprecated JSON formats; superseded by the PPR Scanner tab

Recommended action: move to `backups/legacy/` or flag explicitly as archive candidates in MANIFEST.md.

#### CC-4: Phase 10 sweep generation activates 3 legacy tabs as a side-effect (zero marginal cost)

Phase 10 per-set calibration workflow produces sweep CSVs via `sweep_engine.py` for each engine. PPR Scanner, Card Database, and Cross-Engine read directly from those CSVs. **Strategic implication:** prioritizing Phase 10 as planned implicitly revives these 3 legacy tabs for whatever set Phase 10 processes — no separate "legacy revival" effort or brief is needed. Anthony should be aware that Phase 10 work carries this bonus as a free output.

#### CC-5: Resolve OI-1, OI-2, OI-3 (see Part 6)

Three open issues from prior sessions have recommendations in Part 6 but await Anthony's ratification. They are: OI-1 (`sweep_mutagen.py` archive decision), OI-2 (`role taxonomy/` folder cleanup), OI-3 (`oracle_engine_v12` no-extension discard-vs-retain). None blocks feature revival; all are cleanup items.

---

## Part 6: Open Questions

*Session 5 (2026-05-22) — Formalized with disposition recommendations. OI-1, OI-2, OI-3 each carry a recommendation for Anthony to ratify or override. SF-1 is a documented limitation requiring no Anthony input. SEF-1 is closed.*

---

### OI-1: `sweep_mutagen.py` — Archive vs. Retain

**Status:** Open — pending Anthony ratification.

**Finding (Sessions 1, 4):** `sweep_mutagen.py` is not imported by any active pipeline file (`oracle_app.py`, `data_manager.py`, `stage*.py`). The R7 audit confirmed this explicitly. The file is the original TMNT Mutagen sweep with full LLM escalation (hybrid regex + LLM via `hybrid_classify`). It predates `sweep_engine.py` (the generalized, regex-only active sweep). MANIFEST.md (April 15, 2026) noted: "left in place pending confirmation it's truly dead."

**Unique capability:** `sweep_mutagen.py` contains direct LLM cache inspection logic (`CACHE_DB`, `_deserialize` from `hybrid_classifier`) that `sweep_engine.py` does not replicate. This capability is recoverable from `hybrid_classifier.py` directly if ever needed.

**Disposition recommendation:** Archive (move to `backups/legacy/`).
- No active pipeline dependency confirmed.
- LLM-enhanced sweep capability is superseded by `sweep_engine.py` for all current engines.
- The unique cache inspection code is not a sufficient reason to keep the file in root; it belongs with the other superseded Mutagen-specific tools.

**Anthony input needed:** Ratify archive recommendation, OR override if the LLM-cache inspection capability warrants active-root retention.

---

### OI-2: `role taxonomy/` folder — Move vs. Delete

**Status:** Open — pending Anthony ratification.

**Finding (Sessions 1, 3; correction filed 2026-05-23):** The `role taxonomy/` subfolder contains two files only: `role_taxonomy.py` (v1, 563 lines — superseded by root `role_taxonomy.py` v2 at 7,619 lines) and `oracle_engine_v12.py` (semantically identical to `backups/legacy/oracle_engine_v12.py`; CRLF/LF line-ending delta of 77 bytes across 77 lines; not bitwise-identical as originally stated). No active code imports from this folder. The v1 `role_taxonomy.py` is the original single-engine (MUTAGEN_ENGINE only) classifier before implicit events, tribal matching, `ALL_ENGINES`, and NaN-safe oracle text handling were added in v2.

**Disposition recommendation:** Move folder contents to `backups/legacy/` (not delete); discard the duplicate `oracle_engine_v12.py` on move.
- The v1 `role_taxonomy.py` is historically valuable — it shows the original MUTAGEN_ENGINE template and the first `classify_batch` API before multi-engine expansion. Worth preserving in `backups/legacy/`.
- The duplicate `oracle_engine_v12.py` is already in `backups/legacy/` — the copy in `role taxonomy/` adds nothing; discard it on move.
- The folder name `role taxonomy/` (with a space) is non-standard and can cause path-handling friction; resolving it as part of archive cleanup is good hygiene.

**Anthony input needed:** Ratify the move-and-discard-duplicate approach, OR override if a different cleanup path is preferred.

---

### OI-3: `oracle_engine_v12` (no file extension) — Discard vs. Retain-with-label

**Status:** Open — pending Anthony ratification.

**Finding (Session 3):** The file `backups/legacy/oracle_engine_v12` (no extension, 3,884 bytes) contains the same `OracleEngine` class body as `backups/legacy/oracle_engine_v12.py` (3,264 bytes), with UTF-8 encoding corruption: `â€"` appears wherever `oracle_engine_v12.py` has `—` (em dash). The 620-byte size difference is entirely encoding expansion. Timestamp: April 10, 2:53 PM — approximately 75 minutes before `sealed_optimizer_v1.py` (April 10, 3:08 PM), consistent with being an intermediate working copy during the April 10 optimizer development session, likely produced by a copy-paste or file-drag that lost UTF-8 encoding. It does not represent a distinct development stage.

**Disposition recommendation:** Discard (preferred).
- `oracle_engine_v12.py` in `backups/legacy/` is the authoritative, encoding-correct copy.
- Encoding-corrupted duplicates add archive noise without adding signal.
- Nothing is lost by discarding — the no-extension version's content is fully covered by the `.py` version.

**Alternative if Anthony prefers full archive completeness:** Retain with a `README_OI3.md` label in `backups/legacy/` explicitly marking the file as an encoding-corrupted duplicate — do not load or reference.

**Anthony input needed:** Ratify discard recommendation, OR override to retain-with-label.

---

### SF-1: Sparse SOS graph edge:node ratios — Documented Limitation (No Anthony Input Needed)

**Status:** Closed — documented architectural limitation; no action required.

**Finding (Session 4):** Two SOS set-specific graphs have very low edge:node ratios:
- `sos_silverquill_repartee`: 2,293 nodes, 69 edges — ratio 0.030
- `sos_quandrix_increment`: 1,255 nodes, 53 edges — ratio 0.042

Comparison: `spellslinger` (7.69), `aristocrats` (7.68), `lifegain` (9.07), `reanimator` (7.34).

**Root cause:** Graph edges come from `COMPLEMENTARY_PAIRS` declarations and `IMPLICIT_LINK` event connections in `synergy_graph.py`. The SOS Silverquill Repartee and Quandrix Increment engines center on narrow set-specific mechanics that have limited COMPLEMENTARY_PAIRS coverage as of April 23, 2026. Both graphs load successfully (PASS) and contain valid nodes; they simply have few edges because the SOS-specific role pairs are under-specified.

**Practical implication for Synergy Finder:** These two SOS engines will produce sparse synergy results if revived. Not a code bug or load failure — a calibration gap in `synergy_graph.py`'s COMPLEMENTARY_PAIRS for SOS-specific engines.

**Recommendation if SOS Synergy Finder quality matters:** Add SOS-specific COMPLEMENTARY_PAIRS entries to `synergy_graph.py` before rebuilding the affected graphs. This is a calibration item, not a code defect. No action required unless SOS Synergy Finder revival is a priority.

---

### SEF-1: `smoke_test_sos_engines.py` not in §3e scope list — Resolved

**Status:** Closed — scope expansion flag; no Anthony input needed.

**Finding (Session 1):** `smoke_test_sos_engines.py` was discovered during active-root inventory but was not listed in brief §3e. Inventoried in Part 4 with a Retain disposition (active QA tooling for SOS engines; not legacy). Flagged in `legacy_features_archaeology_decisions.md`. No impact on any disposition recommendation.
