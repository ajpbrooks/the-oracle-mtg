# Marvel Multi-Code Pool — Loader Extension (Investigation + Implementation): Code Brief

**Cowork → Code handoff (2026-06-13).** A second pre-Marvel Code item alongside §5.3. Decided by Anthony (D10c-7): the Marvel sealed Limited pool spans **two Scryfall codes**, the current loader only does single-code pulls, and we're doing the **proper loader fix** (not a manual merge). **Model:** Sonnet 4.6; no API run except a dry-run count. **Investigation-first** per project discipline — §3 observation is mandatory and reports back *before* any §4 code.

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

## §4 — Implementation (after §3 sign-off)

1. **Generalize the pool spec.** `load_set_cards` should resolve a **pool specification** — a primary set plus zero or more additional "source slices," each a `(set_code, filter)` — and **union** the resulting slim dicts, **deduped by oracle identity** (`oracle_id` / name). **Backward-compatible:** a plain `--set sos` / `--set tmt` still behaves exactly as today (single-code, single-bulk).
2. **Register the Marvel pool:** `msh` (full main set via existing logic) ∪ (`mar` filtered to the 60 MSH Source Material via the §3 discriminator). Resolve each Source Material card to correct `oracle_text`/`mana_cost`/`type_line`/`rarity`; use the **front face** for the `//` DFC-styled entries (several Source Material cards render as `Name //` in the gallery), mirroring the existing DFC handling.
3. **Surface:** keep it declarative and reusable for the next bonus-sheet set — e.g. a small registered pool definition expanded by `--set msh` (or an explicit `--pool marvel`). **Flag the CLI/config choice in your report**; don't build a heavy config framework.
4. **Tag provenance:** mark Source Material cards on the slim dict (e.g. `"source": "bonus_sheet"`) so downstream can distinguish them. Only change the **prompt** card-block format if that's a deliberate, called-out choice — default to leaving the prompt shape unchanged.

---

## §5 — Validation gate
- **Dry-run count:** the assembled Marvel pool logs **≈ 276 (msh) + 60 (MSH Source Material) = 336 unique** (± documented land/token/DFC handling). Assert the **40 Spider-Man Source Material are excluded** — spot-check a Spider-Man-only card (e.g. Spider-Gwen / Doc Ock / Venom) is **absent** from the pool.
- **Backward-compat regression:** `--set tmt` and `--set sos` return the same pools as before this change.
- **oracle-validator** confirms the count + the Spider-Man exclusion from the committed dry-run log (or a small test). Keep this **off** the classifier gate — it's data-loading infra (same separation as D10c-4/-5).

## Stop-and-report triggers
- The 60-vs-40 discriminator isn't cleanly available → flag, don't hardcode a name list.
- Reprint collision between a Source Material card and an `msh` main card needs a dedup-policy call → stop and report.
- The change reaches beyond the loader (prompt schema, Stage 1, screen) → flag/split, don't fold in.

## Scope + logistics
- **Investigation §3 before code.** Implement exactly the multi-code pool loader + the Marvel pool spec; flag anything adjacent.
- **Explicit worktree (Phase 8 lesson):** `the-oracle-mtg-marvel-pool-loader`, branch `marvel-multicode-pool`. Own commit(s); **report back, do NOT merge** — Cowork + oracle-validator verify before the `--no-ff`.
