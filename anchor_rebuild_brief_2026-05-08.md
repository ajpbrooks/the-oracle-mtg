# Anchor Data Rebuild — Brief

**Date:** 2026-05-08
**Phase:** 2 (brief), preceding Phase 3 (implementation)
**Implementer:** Claude Code (Cowork hands off; never run git from Cowork)
**Source data:** `test pools/SOS Sealed Decklists.xlsx`
**Outputs:** new `stage2_anchor_pools.json`, new `stage3_anchor_pools.json`
**Backup target:** `backups/2026-05-08_pre_anchor_rebuild/`
**Recommended model:** Sonnet 4.6 with extended thinking ("High") is sufficient — the brief is detailed enough that this is execution work, not design work. Escalate to Opus 4.6 only if §11 risks materialize and you need to diagnose (especially card-name resolution gaps that span multiple sheets, or DFC ambiguity cases).
**Validation gate:** at the end of Phase 3, BEFORE declaring done, invoke the `oracle-validator` subagent with the §9 integrity claims as input. Do not self-certify; let the read-only validator independently confirm. See §13 below.
**Tainted-rationale flag for Phase 4 (downstream):** Phase 1E commits (`065a81e`, `27dfd79`, `ba95e11`) adjusted Stage 2 coefficients partly in response to Pool 5's "low synergy density" — which we now know was caused by a JSON mislabel, not a real selector miss. Do NOT pre-emptively revert those commits during Phase 3. The rebuild fixes the data; Phase 4 (Stage 2 re-eval against corrected anchors) is the diagnostic that tells us whether those coefficients still produce correct rankings. If Phase 4 passes, the coefficients earned their place regardless of original rationale. If Phase 4 fails, those commits are candidates for re-examination. Phase 3 stays focused on data correction only.

---

## 1. Why this exists

The existing `stage2_anchor_pools.json` is partly synthetic. Of its 5 pools, only 2 match real plays from Anthony's history:

- **Pool_1** — synthetic UR Prismari Opus (81 cards). Not from Anthony's history.
- **Pool_2** — real, matches Excel Sheet2 (BW Silverquill + R splash).
- **Pool_3** — 41 cards. Too small to be a sealed pool (~75-90); this is a **deck** mistakenly tagged as a pool.
- **Pool_4** — 42 cards. Same issue. A deck, not a pool.
- **Pool_5** — 82 cards but **mislabeled**. Card data matches Excel Sheet1 (BW off-archetype Silverquill); JSON labels it UR Prismari Opus.

Two problems compound:

1. **Stage 2 calibration claims (e.g., "4/5 PASS") were measured against a partly-fake anchor set.** They aren't reliable signals.
2. **Stage 3's `correct_deck` arrays are all empty**, blocking phase gates 3B–3E. There's no way to populate them without correct (pool, deck) pairs — which are exactly what `SOS Sealed Decklists.xlsx` contains.

Additionally, `stage3_anchor_pools.json` `_notes` admits: *"brief §6 said minimum 6 anchors but stage2_anchor_pools.json has always had 5 pools throughout git history — brief target amended to 5."* That's a paper-over of broken data. The rebuild restores the original 6-anchor target.

---

## 2. Scope

### In scope

Read all 6 sheets of `test pools/SOS Sealed Decklists.xlsx`. Each sheet provides one `(pool, deck)` pair. The rebuild produces:

- A new `stage2_anchor_pools.json` with 6 pools, each populated with full Scryfall card objects, derived `expected_main_colors`, confirmed `expected_archetype`, and derived `expected_splash`.
- A new `stage3_anchor_pools.json` with 6 anchors, each with `pool_id` joining to the Stage 2 file, `config_under_test` mirroring the Stage 2 expectations, and `correct_deck` populated as a 23-card spell list (basics excluded — see §6).

### Out of scope (explicit)

- `test pools/SOS Sealed Pools.xlsx` (11 sheets, broader pool history). Future calibration data candidate; not touched in this rebuild.
- `test pools/*.csv` (10 timestamped exports). Probably MTG Arena pool exports; not part of the calibration set.
- Stage 1 card scoring. Cards in the JSON have `score = None`; scoring is computed at evaluation time, not pre-baked.
- Stage 2 selector logic and Stage 3 LP logic. Rebuild is a data-only change.

---

## 3. Excel format (already verified)

For each of the 6 sheets in `SOS Sealed Decklists.xlsx`:

| Col | Header | Content |
|-----|--------|---------|
| A | `Pool:` (row 1) | `"{quantity} {card_name}"` per row from row 2 onward. Excludes basic lands. |
| B, C | empty | — |
| D | `Decklist:` (row 1) | `"{quantity} {card_name}"` per row from row 2 onward. Includes basic lands. |

Quantity is always a leading integer, space-separated from the name. Trailing rows on the shorter side (pool or deck) have `None` cells.

---

## 4. Schema — output files

### 4.1 `stage2_anchor_pools.json`

```json
{
  "pools": [
    {
      "pool_id": "Pool_1",
      "expected_main_colors": ["W", "B"],
      "expected_archetype": "SOS Silverquill Repartee",
      "expected_splash": [],
      "splash_card": null,
      "splash_dual": null,
      "notes": "Auto-generated from SOS Sealed Decklists.xlsx Sheet1. Anthony-confirmed archetype.",
      "alternatives": [],
      "cards": [ /* full Scryfall card objects, one per pool card respecting quantity */ ],
      "pool_size_raw": <int>,
      "cards_found": <int>,
      "cards_missed": [ /* names that failed to resolve */ ]
    }
  ]
}
```

**Schema changes vs. existing file:**

- `splash_card` and `splash_dual` are now declared null (not absent) when no splash. Consistent presence simplifies parsing.
- `notes` is a short generated string identifying the source sheet and noting Anthony confirmed the archetype.
- `alternatives` ships empty for all pools. Annotation can be added in a separate pass if needed.

**Removed fields:** none. The schema is a strict superset of the existing one to minimize downstream breakage.

### 4.2 `stage3_anchor_pools.json`

```json
{
  "_schema_version": "1.1",
  "_notes": "Stage 3 anchor pools for LP regression gate. Pool card data lives in stage2_anchor_pools.json (joined on pool_id). Built from test pools/SOS Sealed Decklists.xlsx, 6 anchors. correct_deck is 23 spells; basic lands handled separately by the LP.",
  "anchors": [
    {
      "pool_id": "Pool_1",
      "anchor_type": "a",
      "config_under_test": {
        "colors": ["W", "B"],
        "archetype": "SOS Silverquill Repartee",
        "lean": "midrange"
      },
      "correct_deck": [ /* 23 card-name strings, no basics */ ],
      "must_include": [],
      "must_exclude": [],
      "notes": "Auto-generated from SOS Sealed Decklists.xlsx Sheet1."
    }
  ]
}
```

**Schema changes vs. existing file:**

- `_schema_version` bumped to `"1.1"`.
- `_notes` rewritten — removes the "amended to 5" paper-over admission.
- **Removed field: `anthony_actual_record`.** Was empty across all anchors, never used. Trim the noise.
- `config_under_test.lean` defaults to `"midrange"` for all 6 anchors initially. Anthony can override post-rebuild if any pool was an aggressive or controlling build.
- `config_under_test.splash_color` only present when `expected_splash` is non-empty in the matching Stage 2 pool.

---

## 5. Pool-ID assignment

**Strict mapping: `Sheet{N}` → `Pool_{N}` for N in 1..6.**

This breaks compatibility with the existing JSON's pool IDs:

- Existing `Pool_2` (real, matches Sheet2) — unchanged.
- Existing `Pool_5` (Sheet1's BW pool, mislabeled UR) — **becomes new `Pool_1`**.
- Existing `Pool_1`, `Pool_3`, `Pool_4` — synthetic/half-decks, deleted; new `Pool_1` through `Pool_6` are entirely from the Excel.

**Action item for Claude Code after rebuild:** grep the project for hardcoded `"Pool_5"`, `"Pool_3"`, `"Pool_4"`, `"Pool_1"` references and audit each one. Update or annotate accordingly. The 6 `_diag_pool*.py` files in the project are likely candidates.

---

## 6. Card-name normalization

Scryfall bulk source: **`oracle_cards.json`** (one entry per oracle ID; has full SOS coverage with 271 cards). NOT `default-cards.json` — that file has only 11 SOS cards and was incorrectly cited in an earlier draft of this brief. Confirmed via Phase 3 preflight 2026-05-08.

Build a name index from Scryfall once, then resolve Excel names against it. Index must support:

1. **Direct match.** `"Burst Lightning"` → Scryfall record.
2. **Front-face match.** Excel uses front-face only for DFCs; Scryfall uses `"Front // Back"`. Build a secondary index keyed on front-face name (split Scryfall `name` on `" // "` and key on the first part). Apply only when direct match fails.
3. **Apostrophe normalization.** Both `"Archaic's Agony"` (curly U+2019) and `"Potioner's Trove"` (straight ASCII) appear in the same Excel file. Canonicalize: replace U+2019, U+2018, U+02BC with `'` before lookup. Apply on both Excel side and Scryfall side.
4. **Whitespace and case.** `.strip()` and lowercase comparison only as final fallback (avoid case-folding by default to keep error messages clean).

**Failure mode:** if a card name fails to resolve through all three rules, append it to `cards_missed` and continue. Do not abort the rebuild on a single miss; aggregate the misses, report at the end, and let Anthony decide whether to fix the spelling and re-run or accept the gap.

---

## 7. Derivation rules

### 7.1 `expected_main_colors`

Read deck (Column D) basic-land counts. The deck's main colors are the colors of basic lands present in non-trivial counts (≥3).

```
basics = {"Plains": "W", "Island": "U", "Swamp": "B", "Mountain": "R", "Forest": "G"}
main_colors = sorted([color for basic, color in basics.items() if deck_basic_count[basic] >= 3])
```

Edge cases:
- 3-color decks: a third color with ≥3 basics counts as a main color, not a splash. Document if any sheet hits this; SOS sealed is rarely true tri-color.
- All-basics-≥3: probably means the deck is genuinely tri-color. Annotate; let Anthony confirm.

### 7.2 `expected_splash`

A color is a splash if:
- It has < 3 basic lands in the deck, AND
- At least one non-basic dual land in the deck produces it (e.g., Fields of Strife, snow duals if relevant in SOS), AND
- At least one card in the deck has that color in its mana cost.

Any color qualifying becomes a `expected_splash` entry. For each splash color, derive:
- `splash_card`: the highest-`base_quality` card in the deck whose mana cost includes the splash color. (Quality is computed via Stage 1 at derivation time.)
- `splash_dual`: the dual land producing the splash color. If multiple, list the first one alphabetically.

If no splash, `expected_splash = []`, `splash_card = null`, `splash_dual = null`.

### 7.3 `expected_archetype` — hybrid: auto-propose, Anthony confirms

**Auto-proposal:** match deck cards to Stage 2's archetype tagger (`tag_archetypes` from `stage2_archetype_selector.py`). Count tag frequencies; the dominant tag among `{SOS Silverquill Repartee, SOS Lorehold Flashback, SOS Witherbloom Infusion, SOS Prismari Opus, SOS Quandrix Mutate}` (or whatever tags the tagger emits for SOS) is the proposal.

**Confirmation step:** the rebuild script prints, for each sheet:

```
Sheet1: proposed expected_archetype = "SOS Silverquill Repartee"
        evidence: 7/23 spells tagged Silverquill Repartee (Honorbound Page, Owlin Historian, ...)
                  2/23 spells tagged Witherbloom Infusion (...)
        deck colors derived: W, B
Confirm Sheet1 archetype? [Enter to accept, or type override]:
```

Anthony confirms or overrides per sheet. Confirmations are written to `archetype_confirmations_2026-05-08.json` so the rebuild is reproducible without re-prompting.

**Why hybrid, not pure auto-derive:** the auto-derived archetype validates against Stage 2's tagger; if the tagger is wrong about a card, the anchor inherits that wrongness, and Stage 2 then validates against itself. Hybrid keeps the cheap auto-proposal but Anthony has the final say, which is the calibration ground-truth role.

### 7.4 `correct_deck` (Stage 3)

Stage 3 LP outputs 23-card decks (`stage3_lp.py:614, 686`), but real-play sealed decks occasionally use a 22-spell + extra-land construction, especially when splashing. The rebuild captures what Anthony actually played, not an idealized 23.

- Extract Column D entries from the sheet, expanding by quantity.
- Filter out **ALL lands**, not just basic land names. Use Scryfall's `type_line` field — any card whose type_line starts with `"Land"` (case-insensitive) is filtered. This catches basics (Plains, Island, etc.) AND non-basic lands (Fields of Strife, Forum of Amity, Titan's Grave, Paradox Gardens, etc.). Do NOT use a hardcoded list of basic names — that misses the non-basic lands in real decks.
- Accept `correct_deck` length in the range **22–23 cards**.
- Hard-abort only if the resulting length is outside [22, 23]. That indicates a real Excel entry error, not an intentional sealed construction.
- For any sheet with `correct_deck` length 22, add a metadata note in the anchor: `"22 non-land cards — sealed build with extra land in mana base; Hamming gate may need adjustment in Phase 5"`. Specifically, this is known to apply to Sheet 2 (per Phase 3 preflight 2026-05-08).

**Downstream impact (Phase 5 to handle, not Phase 3):** `stage3_lp.py`'s `hamming_distance()` function assumes both decks are exactly 23 cards — its integer-division-by-2 math breaks for unequal lengths. When the Hamming gate runs on a 22-card anchor in Phase 5, either the function needs updating to handle unequal lengths, or that anchor needs reclassification from `anchor_type: "a"` to `anchor_type: "b"`. Phase 3 just writes the correct data; the gate fix is Phase 5's problem.

### 7.5 `cards` (Stage 2 pool)

Extract Column A entries, expand by quantity. For each name, fetch the Scryfall card object via the name index and append to the `cards` list. Final list length should equal the quantity-expanded sum.

`pool_size_raw` = sum of quantities in Column A (the intended count).
`cards_found` = `len(cards)` after Scryfall match.
`cards_missed` = list of names that failed to match (see §6 failure mode).

---

## 8. Implementation outline (for Claude Code)

```
1. Setup
   - Create backups/2026-05-08_pre_anchor_rebuild/ and copy current
     stage2_anchor_pools.json + stage3_anchor_pools.json into it.
   - Verify default-cards.json is present and recent.

2. Build Scryfall name index
   - Load default-cards.json.
   - Filter to SOS-relevant cards (or just keep all — index size is fine).
   - Build {canonical_name: card_obj} dict.
   - Build {front_face_name: card_obj} dict for DFC fallback.
   - Both keyed on apostrophe-normalized lowercase names.

3. Parse each Excel sheet (Sheet1 .. Sheet6)
   - Read Column A → pool_entries: list[(qty, name)]
   - Read Column D → deck_entries: list[(qty, name)]
   - Skip header row, skip None cells.

4. Per sheet, build pool-side data (Stage 2)
   - Resolve each pool name to Scryfall via index. Apply normalization rules.
   - Expand by quantity; build cards list.
   - Track misses.

5. Per sheet, derive expected_main_colors and expected_splash (§7.1, §7.2)
   - Use deck_entries for basic-land counts.
   - Use Scryfall data for non-basic dual land detection.

6. Per sheet, propose expected_archetype, prompt confirmation (§7.3)
   - Print tag frequencies from Stage 2's tagger.
   - Read confirmation; cache to archetype_confirmations_2026-05-08.json.

7. Per sheet, build deck-side data (Stage 3)
   - Filter basics from deck_entries; expand by quantity.
   - Assert len == 23 or abort with sheet identifier.
   - correct_deck = list of canonical card names (post-normalization).

8. Assemble JSON outputs and write atomically
   - Build pools list and anchors list.
   - Write to .tmp files first, then rename. (Avoid mid-write corruption visibility.)
   - Validate JSON parses round-trip before declaring success.

9. Print summary
   - 6 pools written, N total cards resolved, M cards missed (with names).
   - Per-pool summary: pool_id, expected_main_colors, expected_archetype,
     expected_splash, deck size (should be 23 for all).
   - Audit hint: list of project files containing hardcoded "Pool_1" through
     "Pool_5" so reviewer can audit references (per §5).
```

---

## 9. Validation gates the rebuild itself must pass

Before declaring the rebuild complete:

1. Both output JSONs parse as valid JSON.
2. `len(pools) == 6` and `len(anchors) == 6`.
3. `pool_id` values match `Pool_1` through `Pool_6` exactly.
4. Every `correct_deck` is exactly 23 entries.
5. `cards_missed` is empty for every pool. If non-empty, print loudly but do not auto-fail; Anthony reviews.
6. Every `expected_archetype` was either auto-derived AND confirmed, OR overridden AND confirmed. None are blank.
7. `pool_id` values are referenced consistently between the two output files (every Stage 3 anchor's `pool_id` exists in Stage 2's pools).

These are not Stage 2/3 calibration gates — those run AFTER the rebuild, in Phases 4 and 5. These are integrity gates on the rebuild itself.

---

## 10. What this rebuild does NOT do

Explicit list to prevent scope creep:

- Does not change Stage 1 scoring.
- Does not change Stage 2 selector logic.
- Does not change Stage 3 LP code.
- Does not run any calibration validation. (Phases 4 and 5 do that.)
- Does not retrofit `anthony_actual_record` (field dropped per Anthony's call).
- Does not import from `SOS Sealed Pools.xlsx` (out of scope, future work).
- Does not touch Mode A/B orchestrator code.
- Does not update `oracle-project-SKILL.md`. (Phase 6 does that, after Phases 4 and 5 produce real numbers.)

---

## 11. Risks and likely failure modes

1. **Card name resolution gaps.** Some Excel name doesn't match Scryfall even after normalization. Likely culprits: typos in the Excel, retro/promo printings with weird Scryfall canonical names, cards printed in SOS with unusual naming. Mitigation: failure mode in §6 — aggregate, don't abort. Anthony reviews the miss list.

2. **DFC ambiguity.** If the Excel has `"Elite Interceptor"` and Scryfall has both `"Elite Interceptor // Rejoinder"` (DFC) AND a hypothetical reprint named just `"Elite Interceptor"` (single-faced), the front-face fallback could resolve to the wrong record. Mitigation: in the secondary index, log a warning if multiple candidates exist for a front-face key and prefer the SOS-set printing.

3. **Sheet ordering inconsistency.** Sheet1 might not chronologically be Anthony's first pool; the Sheet1→Pool_1 convention is structural, not chronological. Mitigation: brief §5 documents this explicitly.

4. **Archetype tagger gaps.** Stage 2's tagger may not have entries for all SOS archetypes if it was calibrated on the partial anchor set. Mitigation: the hybrid confirmation step lets Anthony override; if multiple sheets need overrides, that's evidence the tagger needs work — surface as a follow-up brief, not a block on the rebuild.

5. **Correct_deck != 23.** If filtering basics yields ≠ 23 cards on any sheet, the input data is wrong. Mitigation: hard abort with sheet identifier and printed deck contents. Anthony fixes the Excel and re-runs.

---

## 12. Definition of Done

- `stage2_anchor_pools.json` and `stage3_anchor_pools.json` regenerated and pass §9 gates.
- Backup of pre-rebuild JSON in `backups/2026-05-08_pre_anchor_rebuild/`.
- `archetype_confirmations_2026-05-08.json` checked into git for reproducibility.
- Audit report printed showing per-sheet derivation results.
- Hardcoded pool ID references in project audited (output of `grep -rn "Pool_[1-5]" --include="*.py" --include="*.md"`); each reviewed by Anthony.
- Both JSON files committed to a feature branch (Claude Code, on Windows side, never from Cowork).
- This brief and the inspection note (`anchor_rebuild_inspection_2026-05-08.md`) committed alongside.

After Done: Phase 4 (Stage 2 re-eval) unblocks, Phase 5 (Stage 3 validate) unblocks, Phase 6 (skill update with corrected numbers) becomes possible.

---

## 13. Mandatory validation gate — invoke `oracle-validator`

Before Phase 3 is declared done, the implementer MUST invoke the `oracle-validator` subagent (definition at `.claude/agents/oracle-validator.md`, model: Opus 4.6) with the following claims, verbatim:

1. `stage2_anchor_pools.json` exists, parses as valid JSON, and contains exactly 6 pools.
2. Every pool in `stage2_anchor_pools.json` has `pool_id` matching `Pool_{1..6}`, non-empty `expected_main_colors` using only the codes W/U/B/R/G, a non-empty `expected_archetype` string, and a `cards_missed` array (which may legitimately be non-empty if Anthony reviewed and accepted the misses — the validator should INCONCLUSIVE rather than FAIL in that case and surface the names).
3. `stage3_anchor_pools.json` exists, parses as valid JSON, and contains exactly 6 anchors.
4. Every anchor in `stage3_anchor_pools.json` has `pool_id` matching one in the Stage 2 file, `correct_deck` length in the range **22–23** (per §7.4 — Sheet 2's real-play deck is 22 cards), no entry in `correct_deck` whose Scryfall `type_line` starts with `"Land"` (this excludes both basics AND non-basic lands like Fields of Strife, Forum of Amity, Titan's Grave, Paradox Gardens), and a `config_under_test.archetype` matching the Stage 2 pool's `expected_archetype`.
5. The backup directory `backups/2026-05-08_pre_anchor_rebuild/` exists and contains the prior versions of both JSON files.
6. The schema-removed field `anthony_actual_record` is no longer present in any anchor in `stage3_anchor_pools.json`.
7. The paper-over note "brief target amended to 5" is no longer present in `stage3_anchor_pools.json`'s `_notes` field.
8. The file `archetype_confirmations_2026-05-08.json` exists and records all 6 archetype confirmations from the hybrid prompt (§7.3).

The implementer reports the validator's verdicts alongside their own claim of done. Any `FAIL`, `DID_NOT_RUN`, or `INCONCLUSIVE` verdict on any sub-claim blocks the declaration of done — the implementer must resolve and re-run, not paper over.

Phases 4, 5, and any future phase that ends with a "passed" or "working" claim follows the same pattern: invoke `oracle-validator` with claim list before declaring done. The pattern is the discipline; do not skip it because the work "obviously" succeeded.
