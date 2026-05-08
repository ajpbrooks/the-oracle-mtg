# Anchor Rebuild — Inspection Note (Phase 1)

**Date:** 2026-05-08
**Author:** Cowork
**Purpose:** Document the actual structure of the source Excel files and the existing JSON anchor schemas before writing the rebuild brief. Read-only — no code or data changes.

---

## 1. Source Excel files

### `test pools/SOS Sealed Decklists.xlsx` — the rebuild source
6 sheets named `Sheet1` through `Sheet6`. Per-sheet layout:

| Col | Header | Content |
|-----|--------|---------|
| A | `Pool:` | `{quantity} {card_name}` per row, no basic lands |
| B | (empty) | — |
| C | (empty) | — |
| D | `Decklist:` | `{quantity} {card_name}` per row, **including** basic lands |

Cell content uses simple text format: `"1 Essence Scatter"`, `"2 Hydro-Channeler"`, `"7 Plains"`. No qty/name separation, no other metadata. Quantity and name are space-separated, quantity always leading.

Card-name conventions seen in the cells:
- Front-face only for double-faced cards (e.g., `"Elite Interceptor"`, not `"Elite Interceptor // Rejoinder"`). Scryfall data in the existing JSON uses `// Back` form. **Normalization required.**
- Apostrophes use straight ASCII (`'`) and curly (`'`) inconsistently across cells (e.g., `"Archaic's Agony"`, `"Potioner's Trove"`). Both forms appear. **Normalization required.**
- Multi-word card names with spaces are intact (`"Burst Lightning"`, `"Stand Up for Yourself"`).

Row counts vary (Sheet1: 68 rows, Sheet6: 72 rows). These represent variable pool + deck sizes; the longer of pool-side or deck-side governs the sheet length and the shorter side has trailing `None` cells.

### `test pools/SOS Sealed Pools.xlsx` — out of scope for rebuild
11 sheets named by date (`4.23.2026`, `4.23.2026 2`, ..., `5.1.2026 2`). Larger row counts (up to 79). These appear to be Anthony's broader sealed-pool history (11 pools logged across 7 dates), not the 6 anchor pairs. Brief should explicitly call this file out of scope for the rebuild — but flag it as candidate calibration data for a future expansion.

### `test pools/*.csv` (10 files) — out of scope
Filenames like `2026-04-19T19-02_export.csv`. Not inspected this phase. These look like sealed pool exports from MTG Arena (filename timestamp pattern matches Arena export). Probably draft tools, not anchor data. Brief should call them out of scope explicitly.

---

## 2. Existing `stage2_anchor_pools.json` — schema and condition

Top level: `{"pools": [PoolObj, ...]}` — currently 5 pools, target after rebuild = 6.

### PoolObj fields (from Pool_1, representative)

| Field | Type | Notes |
|-------|------|-------|
| `pool_id` | string | `"Pool_1"`, `"Pool_2"`, ... |
| `expected_main_colors` | list[str] | Two-letter color codes, e.g. `["U","R"]` |
| `expected_archetype` | string | e.g. `"SOS Prismari Opus"`, `"SOS Silverquill Repartee"` |
| `expected_splash` | list[str] | Splash colors, often empty `[]` |
| `splash_card` | string | (optional) Specific splash bomb name |
| `splash_dual` | string | (optional) Fixing dual land name |
| `notes` | string | Free-form annotation |
| `alternatives` | list[dict] | Alternate (colors, archetype, label) configs Stage 2 should rank in top-3 |
| `cards` | list[dict] | Full Scryfall card objects — see §4 |
| `pool_size_raw` | int | Raw count of cards in the source data |
| `cards_found` | int | Count successfully matched to Scryfall |
| `cards_missed` | list | Cards that failed to match |

### Current data-integrity status (matches handoff finding)

| Pool | Cards | Real play? | Notes |
|------|-------|------------|-------|
| Pool_1 | 81 | ❌ Synthetic | Generated UR Prismari Opus, not from Anthony's history |
| Pool_2 | 80 | ✅ Real | Matches Excel Sheet2 — BW Silverquill + R splash |
| Pool_3 | **41** | ❌ Half-sized | A deck mistakenly labeled as a pool |
| Pool_4 | **42** | ❌ Half-sized | A deck mistakenly labeled as a pool |
| Pool_5 | 82 | ⚠️ Mislabeled | Card data is Excel Sheet1 (BW Silverquill), but JSON labels it UR Prismari Opus |

Sealed pools should be ~75-90 cards. Pool_3 and Pool_4 at 41 and 42 are unambiguously decks, not pools.

---

## 3. Existing `stage3_anchor_pools.json` — schema and condition

Top level: `{"_schema_version": "1.0", "_notes": "...", "anchors": [AnchorObj, ...]}`. Currently 5 anchors.

### AnchorObj fields

| Field | Type | Notes |
|-------|------|-------|
| `pool_id` | string | Joins to `stage2_anchor_pools.json` on `pool_id` |
| `anchor_type` | string | `"a"` (correct_deck filled) or `"b"` (must_include/must_exclude critique) |
| `config_under_test` | dict | `{"colors": [...], "archetype": str, "lean": str, "splash_color": str?}` |
| `correct_deck` | list[str] | **Currently empty across all 5 anchors** — blocks Phase 3B–3E gates |
| `must_include` | list[str] | Type-(b) anchor: cards that must be in the deck |
| `must_exclude` | list[str] | Type-(b) anchor: cards that must NOT be in the deck |
| `notes` | string | Free-form |
| `anthony_actual_record` | string | Match record (e.g., "0-2", "2-2") — currently empty |

### Issue to undo in the rebuild

The `_notes` field reads:

> "NOTE: brief §6 said minimum 6 anchors but stage2_anchor_pools.json has always had 5 pools throughout git history — brief target amended to 5."

This is a paper-over: the brief target was changed to match broken data instead of fixing the data. The rebuild restores 6 anchors and removes this note.

---

## 4. Card object schema (Scryfall full)

The existing `cards` arrays use full Scryfall objects, not a slimmed-down representation. Top-level fields seen include:

`object`, `id`, `oracle_id`, `multiverse_ids`, `mtgo_id`, `tcgplayer_id`, `cardmarket_id`, `name`, `lang`, `released_at`, `uri`, `scryfall_uri`, `layout`, `highres_image`, `image_status`, `image_uris`, `mana_cost`, `cmc`, `type_line`, `oracle_text`, `power`, `toughness`, `colors`, `color_identity`, `keywords`, `legalities`, `games`, `card_faces` (DFC only).

DFC cards: `name = "Front // Back"`, `mana_cost = "{cost1} // {cost2}"`, `card_faces = [{...front...}, {...back...}]`. Example from Pool_5: `"Elite Interceptor // Rejoinder"`.

Note: a `score` field appears on the cards but is `None` — Stage 1 scoring is computed at evaluation time, not pre-baked into the JSON. **Rebuild does NOT need to populate `score`.**

---

## 5. Derivation methods — open questions for the brief

### `expected_main_colors`
Pool_1 notes: "Anthony confirmed UR from 7 Islands + 8 Mountains in deck." Implies derivation = **count basic lands in the deck (Column D) → those are the main colors**. Reliable, deterministic.

Open question: Is "main colors" always exactly 2 colors, or can it be 3 (e.g., a true tri-color deck)? Brief should specify.

### `expected_archetype`
Existing values are strings like `"SOS Silverquill Repartee"`, `"SOS Lorehold Flashback"`. These match Stage 2's archetype tagger output. Two derivation options:

- **Option A — annotated by Anthony.** He knows what he built. Most reliable.
- **Option B — auto-derived from deck composition.** Match deck cards to Stage 2's archetype tags, pick the dominant tag. Risk: if the rebuild auto-derives, validation against Stage 2 becomes circular (we're checking whether the selector picks the archetype the same selector tagged).

**Recommendation: Option A.** Anthony annotates each sheet's archetype based on what he played. Anchors are calibration ground truth and should not be derived from the system being calibrated.

### `expected_splash`
Some sheets have splash colors (Pool_2 = R splash). Derivation: any color that has < N basic lands in the deck but has at least one non-basic dual land producing it (e.g., Fields of Strife). Brief should specify the basic-land threshold (probably 3) and the dual-land detection rule.

### `correct_deck` (Stage 3)
Each Excel sheet's Column D becomes the `correct_deck` for that pool's Stage 3 anchor. Question: should basic lands be included in `correct_deck`, or is it the 23 spells only? Stage 3 LP optimizes the spell slots; basics are added separately. **Probably spells only.** Brief should confirm by reading `stage3_lp.py`.

### `anthony_actual_record`
Match record per pool (e.g., "0-2", "2-2"). Source: Anthony's notes. Not in the Excel; needs separate input. Brief should ask whether to leave empty or have Anthony fill it.

### `alternatives` (Stage 2)
Currently only Pool_5 has a populated `alternatives` array. The rebuild should preserve the option to annotate alternatives but they're not strictly required for every pool. Brief should clarify whether to start blank or carry over annotations.

---

## 6. Card-name normalization — what the rebuild's matcher must handle

Observed in Excel cells:

1. **DFC front-face only.** `"Elite Interceptor"` in Excel → `"Elite Interceptor // Rejoinder"` in Scryfall. Rule: if Scryfall has no exact match, look up the card by front-face name in Scryfall's index.
2. **Apostrophe variants.** `"Archaic's Agony"` (curly) and `"Potioner's Trove"` (straight) both seen. Normalize both forms to a canonical lookup key.
3. **Possible split cards.** Not yet seen in SOS but if any are present, same `// Back` form will appear in Scryfall.
4. **Adventure cards.** Not yet seen; if present, name is `"Hero // Adventure"` in Scryfall but Excel may use the front name only. Same lookup-by-front-face rule.

Scryfall bulk data is presumably available locally (the `scryfall-data` skill exists; need to confirm what file holds it — likely `default-cards.json` in the project root, which is `scryfall-data` skill territory).

---

## 7. Open questions to resolve in the rebuild brief

1. Confirm 6 anchors is the target (rolls back the "amended to 5" note).
2. `expected_archetype` derivation: Anthony-annotated (A) or auto-derived (B)? **Recommend A.**
3. `correct_deck` for Stage 3: spells only or include basics?
4. `anthony_actual_record`: leave empty for now or block on Anthony's input?
5. `alternatives` array: blank or carry over?
6. Pool ordering in JSON: by date (4.23 → 4.30 etc.) or by Excel sheet number? Recommend by date for chronological calibration.
7. Card-name normalization rules confirmed (Section 6).
8. Scope: what to do with `SOS Sealed Pools.xlsx` (11 historical pools) and the 10 CSV exports — both out of scope but document explicitly.
9. Output: regenerate both `stage2_anchor_pools.json` and `stage3_anchor_pools.json` atomically; do NOT keep partial state.
10. Backup: snapshot the existing (broken) JSON files to `backups/` before overwriting, with a date-stamped filename.

---

## 8. What the brief does NOT need to specify

- LP solver internals (Stage 3 brief covers this).
- Stage 1 card scoring (already calibrated; not a rebuild concern).
- Stage 2 selector logic (the rebuild produces inputs for Stage 2, doesn't change Stage 2).
- Validation gate logic in `stage3_validate.py` (calibration validation runs **after** the rebuild).

The rebuild is purely a data-correction exercise. No model logic changes.
