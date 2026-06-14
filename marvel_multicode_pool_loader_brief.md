# Marvel Multi-Code Pool — Loader Extension (Investigation + Implementation): Code Brief

**Cowork → Code handoff (2026-06-13).** A second pre-Marvel Code item alongside §5.3. Decided by Anthony (D10c-7): the Marvel sealed Limited pool spans **two Scryfall codes**, the current loader only does single-code pulls, and we're doing the **proper loader fix** (not a manual merge). **Model:** Opus 4.8 (Code tasks default to Opus 4.8 going forward — spare Code usage). No profiler/API call here beyond a dry-run count, so no per-use billing. **Investigation-first** per project discipline — §3 observation is mandatory and reports back *before* any §4 code.

**Authoritative context:** `phase_10c_decisions.md` D10c-7 (the pool definition + this decision), `NEW_SET_ONBOARDING_RUNBOOK.md` (to be corrected after this lands), `profiler/prompt_builder.py::load_set_cards` (the extension point).

---

## The finding (verified on Scryfall + in code, 2026-06-13)

The Marvel **draftable** Limited environment is two Scryfall sets, not one:

- **`msh` "Marvel Super Heroes"** — the **276-card** main draftable set (453 with variant printings). The existing single-code path already handles this shape.
- **`mar` "Marvel Universe"** — an umbrella holding the **Source Material** bonus-sheet reprints: **60 "Marvel Super Heroes Source Material"** cards **+ 40 "Spider-Man Source Material"** cards (a *different* set's bonus sheet). The 60 appear in MSH Play Boosters (~1-in-24) and are draftable/openable — **in scope**. The 40 Spider-Man cards are **out of scope** and must be excluded.

There is **no `msm` code** — that was a mis-remember; the bonus sheet is the 60-card MSH slice of `mar`.

So the Marvel pool = **`msh` (276) ∪ (the 60 MSH Source Material from `mar`)** ≈ **336 unique cards**.

### The landmine this brief exists to defuse
`load_set_cards` filters **`oracle_cards.json`** with `card.get("set","").lower() == target` — and `oracle_cards.json` is Scryfall's **Oracle dedup bulk** (one entry per unique oracle card, keyed to a *representative* printing). The 60 Source Material cards are **reprints**, so their single oracle entry is almost certainly filed under their **original set**, not `mar`. **A `set=='mar'` filter on `oracle_cards.json` will likely return ~0 of the 60.** This is the core thing to verify and design around — not assume.

---

## §3 — Investigation (mandatory; REPORT BACK before writing §4 code)

After the data refresh (`refresh_data.py --download-only` so `msh`/`mar` are present), determine empirically:

1. **Where do the 60 live in the bulk?** Count `set=='mar'` in `oracle_cards.json` vs in `default-cards.json` (the all-prints bulk, already in the repo). Confirm/refute the hypothesis that the reprints are absent from `oracle_cards.json` under `mar`. Report both counts.
2. **The 60-vs-40 discriminator.** Find a **robust, non-fragile** attribute that isolates the 60 MSH Source Material from the 40 Spider-Man Source Material within `mar` — candidates: collector-number range, `released_at`/spoiled date (Spider-Man Source Material released 2025-09-26; the MSH 60 are 2026), a `frame_effects`/`promo_types`/`set_name` sub-tag, or a Scryfall sub-grouping. **Do NOT hardcode a 60-name allowlist** — that's the patch-not-audit anti-pattern. Report the discriminator you'll key on and why it's stable.
3. **`msh` count + collision check.** Confirm the existing loader logic on `msh` lands near 276 after the land/token skips. Check whether any of the 60 Source Material cards share an oracle identity with an `msh` main-set card (reprint collision) — if so, a dedup policy is needed (report it; don't silently double-count or silently drop).
4. **Source bulk decision.** Recommend which bulk + filter the loader should use to assemble the 60 (likely `default-cards.json` filtered to the `mar` MSH slice, then resolved to oracle text), and how that reconciles with `msh` coming from `oracle_cards.json`.

**Stop and report the §3 findings + your proposed §4 design before implementing.** If the discriminator (2) isn't cleanly available in the data, flag it — don't improvise a fragile filter.

---

## §4 — Implementation — DECIDED post-§3 (D10c-8). Implement exactly this.

> **Dependency:** the refresh-tooling fix (`refresh_tooling_fix_code_kickoff.md`) lands **first** — it's what makes `default-cards.json` fetchable and unbreaks Step 1. Implement §4 against a repo where that's merged (or rebase onto it).

1. **Pool-spec abstraction (Code's §3 proposal, accepted).** `load_set_cards` resolves a **pool = list of slices**, each `(bulk, set_code, predicate)`; union the resulting slim dicts, **dedup by `oracle_id`**, pick a representative print for multi-print cards (e.g. Heroic Intervention ×3). A plain `--set sos` / `--set tmt` = one slice on `oracle_cards.json` → **byte-identical to today** (regression-guarded by 252 / 181).
2. **msh source = ALL-DEFAULT (ruling 1).** Load the **msh main set from `default-cards.json`** (not `oracle_cards.json`), with the same dedup/representative-print machinery — this fixes the 2-card dedup-bulk leak (Crimson Operative, Hero in Training) → **256 nonland**. The whole Marvel pool then resolves from one bulk. Do **not** change the `sos`/`tmt` path.
3. **Marvel spec.** `msh` (full main set, ALL-DEFAULT) ∪ (`mar` filtered to **`released_at == "2026-06-26"`** — the 60 MSH Source Material; the `collector_number` 41–100 split independently confirms it). Do **not** key on `promo_types` (the §3 trap). No DFC handling needed (0 of the 60 are DFC; layout=normal). The 60 self-resolve their `oracle_text`/`mana_cost`/`type_line`/`rarity` from `default-cards.json` (all mythic).
4. **CLI = auto-expand `--set msh` (ruling 2).** A `POOL_SPECS` registry keyed by primary code: `--set msh` → expands to the Marvel pool; unregistered codes fall through to the single-code path. **No `--pool` flag.** Net effect: `--set msh --force-refresh` "just works" and returns the full composite pool — the runbook command doesn't change.
5. **Tag provenance:** mark the 60 with `"source": "bonus_sheet"` on the slim dict; leave the **prompt** card-block shape unchanged.

---

## §5 — Validation gate — DECIDED (D10c-8)
- **Dry-run count ≈ 314 unique nonland** = **256 (msh, ALL-DEFAULT)** + **58 (MSH Source Material; 60 prints − 2 Heroic-Intervention dups)**, deduped by `oracle_id`. (NOT 336 — that double-counted the 20 lands the loader skips.)
- **Exclusion spot-check (corrected):** assert no **`released_at == "2025-09-26"`** `mar` card is in the pool — e.g. **Counterspell #9 / Path to Exile #4** absent. (The 40 are generic reprints, *not* Spider-Man characters; Spider-Gwen/Doc Ock/Venom aren't in `mar` at all, so the old character spot-check passed vacuously.)
- **Backward-compat regression:** `--set sos` → 252, `--set tmt` → 181, unchanged.
- **oracle-validator** confirms the count + the 2025-09-26 exclusion from the committed dry-run log (or a small test). Keep this **off** the classifier gate — data-loading infra (D10c-4/-5 separation).

## Stop-and-report triggers
- The 60-vs-40 discriminator isn't cleanly available → flag, don't hardcode a name list.
- Reprint collision between a Source Material card and an `msh` main card needs a dedup-policy call → stop and report.
- The change reaches beyond the loader (prompt schema, Stage 1, screen) → flag/split, don't fold in.

## Scope + logistics
- **Investigation §3 before code.** Implement exactly the multi-code pool loader + the Marvel pool spec; flag anything adjacent.
- **Explicit worktree (Phase 8 lesson):** `the-oracle-mtg-marvel-pool-loader`, branch `marvel-multicode-pool`. Own commit(s); **report back, do NOT merge** — Cowork + oracle-validator verify before the `--no-ff`.
