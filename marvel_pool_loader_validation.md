# Marvel Multi-Code Pool Loader — §4 Implementation + §5 Validation Evidence

**Branch:** `marvel-multicode-pool` (worktree `the-oracle-mtg-marvel-pool-loader`, off master `b7bb52c`).
**Spec:** `marvel_multicode_pool_loader_brief.md` §4/§5 + `phase_10c_decisions.md` D10c-8.
**Data:** fresh Scryfall bulks fetched in-worktree 2026-06-14 (`refresh_data.py --download-only`:
`oracle_cards.json` 176 MB, `default-cards.json` 547 MB / 115,805 cards) — the merged
refresh-tooling fix (UA + default_cards) worked end-to-end.
**Status:** implemented + self-validated (§5 gate PASS). NOT merged — awaiting Cowork +
oracle-validator. One §5 spot-check **mis-spec flagged** (see §C); loader is unaffected.

---

## A. What was implemented (`profiler/prompt_builder.py`)

Exactly §4 (D10c-8):

1. **Pool-spec abstraction.** A "set" resolves to a `POOL_SPECS` pool = ordered list of
   `_Slice(bulk, set_code, predicate, source)`. Slices are unioned and **deduped by
   `oracle_id`** (representative print = first occurrence in bulk file order; all prints of
   one oracle card share the slim fields). Each distinct bulk is read once.
2. **msh = ALL-DEFAULT (ruling 1).** Both Marvel slices load from `default-cards.json`; the
   msh main set resolves to **256 nonland** (recovers Crimson Operative + Hero in Training,
   the 2-card dedup-bulk leak). The `sos`/`tmt` oracle path is untouched.
3. **Marvel spec (ruling per §4.3).** `msh` (ALL-DEFAULT) ∪ (`mar` filtered to
   `released_at == "2026-06-26"`). Discriminator is `released_at`, **not** `promo_types`
   (the §3 trap). No DFC special-casing needed (all 60 are `layout=normal`).
4. **CLI auto-expand (ruling 2).** `--set msh` expands to the composite pool via `POOL_SPECS`;
   unregistered codes fall through to the single-code oracle path. **No `--pool` flag.**
5. **Provenance tag.** The 60 carry `"source": "bonus_sheet"` on the slim dict;
   `format_cards_for_prompt` **projects to the 5 canonical fields** so the model-facing
   card-block shape is unchanged.

## B. §5 gate — PASS (`tests/test_marvel_pool.py`)

```
Marvel pool (--set msh, auto-expanded):
  [OK ] total == 314 unique nonland -- got 314
  [OK ] msh main (untagged) == 256 -- got 256
  [OK ] bonus_sheet tagged == 58 -- got 58
Exclusion of the 40 Spider-Man Source Material (2025-09-26):
  [OK ] comprehensive guard: total==314 AND bonus==58 (no 2025-09-26 leak)
  [OK ] SPM-exclusive 'Arachnogenesis' / 'Clever Impersonator' / 'Comeuppance' absent
Dual-printed cards (in BOTH sheets; included via the 60, deduped):
  [OK ] 'Counterspell' / 'Path to Exile' / 'Beast Within' / 'Heroic Intervention' present exactly once
Prompt card-block shape:
  [OK ] every card-block = exactly the 5 canonical fields in order (no 'source')
Backward-compat (single-code oracle path, unchanged):
  [OK ] --set sos == 252   [OK ] sos carries no 'source' tag   [OK ] --set tmt == 181
MARVEL POOL SECTION-5 GATE: PASS
```

**Dry-run log (`python -m profiler.run_profiler --set msh --dry-run`):**

```
Loading pool 'msh' (2 slices: default:msh, default:mar)...
Loading default-cards.json ...
  slice default:msh -> 256 nonland
  slice default:mar [bonus_sheet] -> 58 nonland
Pool 'msh': 314 unique nonland (256 main + 58 tagged); 25 lands, 0 tokens, 174 dup prints skipped
  314 cards loaded
[DRY RUN] Would send 152265-char prompt to claude-opus-4-6. Exiting.
```
(174 dup = 172 msh variant prints + 2 Heroic-Intervention; 60 mar prints − 2 = 58 unique.)

**Byte-identity (single-code path vs committed base `b7bb52c`):**

```
sos: new=252 old=252 cards | prompt bytes 86636==86636 | BYTE-IDENTICAL=True
tmt: new=181 old=181 cards | prompt bytes 67397==67397 | BYTE-IDENTICAL=True
```

## C. FLAG — §5 named exclusion witnesses are a mis-spec (loader is correct)

D10c-8 §5 names **Counterspell #9 / Path to Exile #4** as the cards that must be *absent*
to witness exclusion of the 2025-09-26 set. Fresh data shows this is **not a valid witness**:
**4 cards are dual-printed in BOTH source sheets under one `oracle_id`** —

| card | MSH-SM print (IN, 2026-06-26) | SPM-SM print (OUT, 2025-09-26) | oracle_id |
|---|---|---|---|
| Counterspell | mar #52 | mar #9 | cc187110… |
| Path to Exile | mar #47 | mar #4 | d683d985… |
| Beast Within | mar (41–100) | mar (1–40) | 24882fa2… |
| Heroic Intervention | mar (41–100, ×3) | mar (1–40) | 7735eeba… |

The loader handles this **correctly**: the `released_at == 2026-06-26` predicate filters the
2025-09-26 prints out *before* dedup, so each of these 4 enters the pool **only** via its
in-scope MSH-SM print (exactly once). Their *names* are therefore legitimately present — so a
name-absence check on them is a false failure.

- **Real exclusion proof:** `total==314 ∧ bonus==58` (a 2025-09-26 leak would raise both), plus
  all **36 SPM-exclusive** oracle_ids verified absent (0 of 36 in pool; 0 in msh main).
- **Recommendation (Cowork/Anthony to ratify):** update D10c-8 §5 to drop Counterspell/Path
  to Exile as named witnesses and use SPM-exclusive cards (e.g. Arachnogenesis, Clever
  Impersonator) + the count guard. **No loader change.** None of the three brief
  stop-and-report triggers fired (discriminator clean; 0 collision with msh main; in scope).

This gate is data-loading infra — kept **off** the classifier acceptance gate (D10c-4/-5).
