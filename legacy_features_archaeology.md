# Legacy Features Archaeology

**Created:** 2026-05-22 (Session 1)
**Updated:** 2026-05-22 (Session 2 — §4 functional testing complete)
**Branch:** `legacy-features-archaeology`
**Brief:** `legacy_features_archaeology_brief.md`
**Status:** Session 2 complete — §4 functional testing executed; all 6 tabs have documented functional state. Parts 2, 3, 5, 6 are stubs pending Sessions 3–5.

---

## Executive Summary

*TBD — Session 5 synthesis. Will include: one-paragraph summary, disposition table, headline findings.*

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

**Recommendation:** TBD — Session 5 synthesis.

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

**Recommendation:** TBD — Session 5 synthesis.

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

**Recommendation:** TBD — Session 5 synthesis.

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

**Recommendation:** TBD — Session 5 synthesis.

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

**Recommendation:** TBD — Session 5 synthesis.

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

**Recommendation:** TBD — Session 5 synthesis.

---

## Part 2: Historical Evolution

*TBD — Session 2/3 (§3b discovery). Will cover:*

### oracle_engine lineage (v1 → v12_final)

*TBD*

### sealed_optimizer lineage (v1 → v4_2)

*TBD*

### sealed_simulator lineage

*TBD*

### revival_scorer lineage

*TBD*

### synergy_parser (standalone)

*TBD*

---

## Part 3: Pickled Synergy Graph Audit

*TBD — Session 2/3 (§3c discovery). Will cover:*

### Engine inventory

*TBD — 54+ pickled graphs in `backups/` (main repo, gitignored). Engines identified from filenames: 1_1_counters, aristocrats, artifacts, blink, enchantress, energy, infect, landfall, lifegain, mill, reanimator, sos_lorehold_flashback, sos_prismari_opus, sos_quandrix_increment, sos_silverquill_repartee, sos_witherbloom_infusion, spellslinger, superfriends, tmnt_alliance, tmnt_disappear, tmnt_mutagen, tmnt_sneak, tokens, voltron.*

### Generation analysis

*TBD — Four generations: Apr 12, Apr 14, Apr 16, Apr 23 2026.*

### Canonical-vs-superseded per engine

*TBD*

### Load-test results

*TBD*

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

Both files are **identical in content** (confirmed by reading both: same class definition, same `__main__` block, same comments). The `role taxonomy/oracle_engine_v12.py` file appears to be the working copy that existed when `oracle_engine_v12` was first developed inside the `role taxonomy/` directory, which at that time was the working environment alongside the v1 `role_taxonomy.py`. When the project was reorganized, `oracle_engine_v12.py` was archived to `backups/legacy/`, but the copy in `role taxonomy/` was not cleaned up.

**Note:** `backups/legacy/` also contains `oracle_engine_v12` (no file extension). Reading this file reveals identical class content to `oracle_engine_v12.py`, but with a visible encoding artifact: `â€"` instead of `—` (UTF-8 em dash read as Latin-1). This is the same file with a broken encoding — likely a copy operation that lost the UTF-8 encoding.

**Disposition signal:** The `role taxonomy/` folder contains two files that are either superseded (v1 role_taxonomy) or exact duplicates (oracle_engine_v12.py). The folder does not serve any active role in the current architecture. Recommended as candidate for archival (Session 5 will formalize).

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

*TBD — Session 5 synthesis. Will include per-feature recommendations (revive / archive / salvage-for-future) with rationale citing functional state, design value, and fit with current Phase 10 direction.*

---

## Part 6: Open Questions

*TBD — Session 5 (items where intent could not be recovered or Anthony input is needed). Preliminary open questions noted during Session 1 discovery:*

1. **`sweep_mutagen.py` definitive status.** MANIFEST.md (Apr 15) flagged this as "left in place pending confirmation it's truly dead." As of Session 1, it is not imported by the active pipeline. Confirm with Anthony whether the unique LLM-cache inspection capabilities warrant retention or if the file can be archived.

2. **`role taxonomy/` folder cleanup.** The `role taxonomy/` folder contains only legacy/duplicate files (v1 role_taxonomy, duplicate oracle_engine_v12.py). Whether to archive the folder or merge its contents into `backups/legacy/` is a disposition decision for Session 5.

3. **`oracle_engine_v12` (no extension) in `backups/legacy/`.** This file appears identical in content to `oracle_engine_v12.py` but with a UTF-8 encoding artifact (`â€"` instead of `—`). It is likely a corrupted copy. Should it be kept (for completeness of the archive) or is it safe to treat `oracle_engine_v12.py` as the authoritative copy?

4. **smoke_test_sos_engines.py not in §3e scope list.** This active QA file was discovered during inventory but was not listed in §3e. Added to the miscellany inventory above. See decisions file for scope expansion flag.
