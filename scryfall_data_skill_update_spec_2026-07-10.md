# scryfall-data SKILL — Update Spec (apply via Settings → Capabilities)

**Created:** 2026-07-10 (Cowork). **Why a spec:** the installed skill can't be edited from Cowork, and
there is no repo source copy for scryfall-data. Apply these additions to the installed skill yourself.

**Source:** durable parsing lessons banked from the Pipeline Integrity review (2026-07-10), which found
Stage-1 `stage1_card_loader.py` defects that are generic Scryfall-parsing traps, not Oracle-specific.

---

## Add a section: "Templating & layout traps (verified 2026-07-10)"

> **Verify every regex against REAL Scryfall templating, not assumed phrasing.** Two live defects came
> from patterns matching a guessed string:
> - **ETB triggers use "enters, *it deals* N damage"** (modern) — a pattern expecting "enters, *deal* N
>   damage" is dead on all current sets. Wizards updated ETB templating to the "it deals" subject form.
> - **Burn removal is frequently "deals N damage to *any target*"**, not "to target creature". A removal
>   detector matching only "damage to target creature" is blind to most burn — it undercounts removal
>   density for red pools and misses the removal role bonus.
> Pin **golden-card fixtures** (≥3 positive + ≥2 negative per pattern) from a **frozen Scryfall snapshot
> committed as a small fixture JSON** (never the ~550 MB bulk), and run every pattern against the full
> `oracle_cards` corpus to flag 0-hit (dead) and <5-hit (suspicious) patterns.

> **DFC / multi-face layouts need an explicit allowlist + a loud SKIP.** Handling only
> `transform / modal_dfc / prepare` and letting everything else fall through to the standard extractor
> silently scores `split / adventure / flip / meld` cards as **textless vanilla** (`oracle_text=""`),
> with no log. Harmless if the current pool has none, but a **time bomb** for any new set. Use an
> explicit layout allowlist and emit a loud `[SKIP]` (or raise) for any unhandled layout so it is
> visible, not silent.

> **Cache keys that hash `oracle_text` silently invalidate on re-templating.** When Scryfall re-words a
> card's Oracle text, the hash changes and the cached score/classification silently misses (re-scored,
> no signal). Add a drift-detection check (fixture hash vs cache-key hash) so re-templating is
> observable rather than a silent regime flip.

**Cross-ref:** `pipeline_integrity_brief_2026-07-10.md` (§2 D-3/D-4/D-5, §3c corpus audit, §4.2 fixture suite).
