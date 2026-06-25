# F3 Broad Removal-Depth Signal — §3 Investigation (2026-06-25, Claude Code)

**Status: §3 investigation COMMITTED before §4 (mandatory ordering per kickoff). Measurement-only; nothing in the ceiling/prompt path touched.** Branch `f3-removal-depth` (rebased onto master `4a75f63`, carrying the corrected ceilings brief + F7 + D10c-11/12). Model: Opus 4.8. Validator gate runs on the §4 "working" claim, not this doc.

This document maps the parked build (§3.1), reproduces the F2 trap as a guard (§3.2), enumerates the pattern taxonomy with **verified** pool examples (§3.3), and surfaces the strict-vs-liberal boundary + the "13" reconciliation for an Anthony Rule-4 call (§3.4). Every number below is recomputed from the committed 314-card msh pool (`msh_*150313Z_screened.json` joined to `marvel_msh_card_data.json`), base_quality-screen passers only — not carried over from any prior claim.

---

## §3.1 — The parked build, mapped exactly

`removal_depth.py` @ parked HEAD computes per-color-pair removal depth from a screened pool using a **broad, type-unrestricted** removal definition that reuses the project's own patterns and **drops only the instant/sorcery type gate**.

**What it detects (the STRICT/core vocabulary):**
- **Hard (1.0)** = `stage1_card_loader._REMOVAL_PATTERNS` + `_is_permanent_stat_reduction`, with the type gate removed and the self-target guard kept:
  - `destroy target [adj]* creature|permanent`
  - `exile target [adj]* creature|permanent`
  - `destroy all creatures` / `exile all creatures`
  - `deals N damage to target creature` / `deals X damage to target creature`
  - opponent forced-exile (`target opponent exiles … creature|planeswalker`, e.g. End of the Hunt)
  - permanent `target … creature gets -X/-Y` (no "until end of turn" in trailing 80 chars)
- **Pseudo (0.5)** = the loader's `is_pseudo_removal` pattern block (type gate dropped): big temp debuff `target … creature gets -[3-9]/-N until end of turn`, bite `deals damage equal to its power to target … creature`, fight `fights … target … creature an opponent/they control`.
- **Self-target guard** kept verbatim (`exile|destroy|deal N damage to target … creature you control` → not removal).
- Hard wins on overlap (no double-count).

**How it reads the pool:** screen passers come from the `passes_base_quality_screen` flag (a field read — no screen recompute). For each passer it recomputes `oracle_text`/`type_line`/`color_identity` via `load_card_from_scryfall` (the screened JSON carries `base_quality_score` but **no per-card removal flag or oracle text**). Per-pair depth = Σ weight over cards with `color_identity ⊆ {X,Y}` (colorless included).

**Where "black ≈ 6 broad" came from** — the 6 mono-black (`ci=={B}`) strict sources, verified present + screen-passing:

| card | set | bucket | clause matched |
|---|---|---|---|
| Elektra, Daughter of the Hand | msh | hard | ETB "destroy target creature an opponent controls" |
| Cruel Alliance | msh | hard | "Exile target creature with mana value 3 or less" |
| Final Act | **mar** | hard | "Destroy all creatures" (modal wipe) |
| Hour of Defeat | msh | hard | "Destroy target creature. Surveil 1." |
| Dark Deed | msh | pseudo | "Target creature gets -4/-4 until end of turn" |
| Ronin, Shadow Stalker | msh | pseudo | creature-borne temp debuff |

= **6 cards / 5.0 weight**. B-in-`ci` (incl. gold) strict adds Killmonger + Super-Skrull = **8 cards / 7.0 weight**. These land squarely in the corrected **6–8** band (§3.4).

**What it does NOT catch** (the vocabulary gap — all verified present in-pool): mass `each [other] creature gets -N/-N` (Massacre Girl), static opponent anthem `creatures your opponents control get -N/-N` (M.O.D.O.K.), mass `exile/destroy each creature …` (Extinction Event, Thanos), `destroy up to one target … permanent` (The Coming of Galactus), `deals N damage to any target` (Bullseye), edict `each player sacrifices a creature` (The Ruinous Wrecking Crew), repeatable trigger `… deals damage to you, destroy it` (No Mercy), and the bite **twice**-power variant `deals damage equal to twice its power …` (Punishing Punch — the core bite pattern hard-codes "its power", so "twice its power" slips through). These are the **liberal** families (§3.3/§3.4).

**One artifact to fix in §4:** the parked report hard-codes a `11 ≤ broad_count ≤ 14` "F2 anchor MATCH" band and prints `OUT OF BAND → investigate` for the (correct) reading of 6. That band encodes the **now-discredited "~13"** and must be replaced with the corrected strict 6–8 band + side-by-side liberal count.

---

## §3.2 — F2 trap reproduced as a guard

**Stage 1 `_detect_removal` is instant/sorcery-gated by design** — `stage1_card_loader.py:118-119` returns all-False for any card whose `type_line` lacks "Instant"/"Sorcery". On msh it reads mono-black removal = **3** (vs broad 6) and SOS mono-black = **4** (vs broad 5). It therefore cannot see the permanent-borne removal (creature ETB/activated, enchantments, artifacts, sagas) that dominates a Marvel-style set. **A depth signal built on `is_removal` would read removal-DEEP pairs as removal-SHALLOW and fail to measure the very ceiling bug §4 targets.**

**The pseudo half is gated too.** The loader's `is_pseudo_removal` block (`stage1_card_loader.py:676`) opens with `("Instant" in type_line or "Sorcery" in type_line)` — same gate. The depth signal drops it on both halves (hard and pseudo).

**Note on "reuse `card_quality_scorer.pseudo_removal_rate`":** `pseudo_removal_rate` (`card_quality_scorer.py:562`) is a **quality rate** function (returns ~3–10), not a detector — it presupposes `card.is_pseudo_removal` was already set by the loader's pattern block. The correct reuse for *depth counting* is the loader's `is_pseudo_removal` **patterns**, which the parked build copies verbatim. Confirmed faithful.

**Guard for §4:** the depth classifier MUST stay type-unrestricted. The module imports `_detect_removal` only to print the narrow count side-by-side as the F2 contrast (never to gate depth).

---

## §3.3 — Pattern taxonomy, with verified pool examples

Two detection tiers (vocabulary), orthogonal weight (hard 1.0 / pseudo 0.5). Every example verified present in the screened msh pool; `set` tagged because the msh-vs-`mar` split is load-bearing (§3.4).

### HARD (1.0) — reliably removes a creature/permanent

| family | tier | example (set) | note |
|---|---|---|---|
| `destroy/exile target … creature\|permanent` | strict | Elektra (msh), Hour of Defeat (msh), Killmonger (msh) | Killmonger gates behind "sac another creature" — clean clause, conditional card |
| `destroy all/exile all creatures` | strict | Final Act (mar) | modal board wipe |
| `deals N damage to target creature` | strict | Super-Skrull (msh, activated) | |
| permanent `target … creature gets -X/-Y` | strict | (none clean in msh black) | temp -X/-Y is pseudo |
| `exile/destroy each creature …` (partial/mass wipe) | **liberal** | Extinction Event (mar), Thanos (msh) | conditional on mana value; Thanos = 6-mana activated |
| `destroy up to one target … permanent` | **liberal** | The Coming of Galactus (msh) | "up to one" → may hit nothing; saga-gated |
| `deals N damage to any target` | **liberal** | Bullseye (msh) | repeatable pinger — **precision risk, see §7.5** |
| edict `each player/opponent sacrifices a creature` | **liberal** | The Ruinous Wrecking Crew (msh) | opponent chooses; anchored to edict phrasing to avoid sac-**cost** false positives |
| repeatable trigger `… damage to you, destroy it` | **liberal** | No Mercy (mar) | reactive/repeatable enchantment |
| bite **twice**-power `deals damage equal to twice its power to target creature` | **liberal** | Punishing Punch (msh) | one-sided fight; brief + F7 count it 1.0 hard (see §7.4) |

### PSEUDO (0.5) — soft / temporary / conditional removal

| family | tier | example (set) | note |
|---|---|---|---|
| big temp debuff `target … creature gets -[3-9]/-N until EOT` | strict | Dark Deed (msh, -4/-4) | |
| bite/fight (immediate, `equal to its power` / `fights …`) | strict | Ronin (msh), Epic Fight (msh), Go Nuts! (msh) | **parked convention = pseudo; see §7.4** |
| mass temp `each [other] creature gets -N/-N until EOT` | **liberal** | Massacre Girl (mar, -1/-1 + death-chain) | mass but small base; flag hard-vs-pseudo |
| static opponent anthem `creatures your opponents control get -N/-N` | **liberal** | M.O.D.O.K. (msh, -1/-1) | anthem-on-a-body — count or exclude? **§7.2** |

### EXCLUDED (weight 0) — not interaction (low false-positive is the feature)

Combat tricks (Giant Growth-style temp pump), evasion grants, counterspells, card draw, **pump/finishers** (World War Hulk — its saga is cost-reduction → +1/+1 counters → double-power+trample; **no removal**, despite the brief/F7 calling it a "ch. III fight" — see §7.4), graveyard recursion (Moonstone, Winter Soldier), sac-for-value (Deadly Dispute), death-triggers, face-drain (Doom Reigns Supreme), mind-control, small -2/-2 tricks (Widow's Bite — below the project's ≥-3 pseudo convention). These match no removal pattern and are correctly absent.

---

## §3.4 — Strict-vs-liberal boundary + the "13" reconciliation (surface for Anthony; do NOT lock)

### The reconciliation, from data (not assertion)

| cut | STRICT (core vocab) | LIBERAL (+8 extended families) | of which `mar` bonus-sheet |
|---|---|---|---|
| mono-black `ci=={B}` | 6 cards / **5.0 wt** | 10 cards / **8.0 wt** | 3.5 wt |
| B-in-`ci` (incl. gold) | 8 cards / **7.0 wt** | 16 cards / **14.0 wt** | 3.5 wt |

**The discredited "~13" = the liberal-weighted B-in-`ci` (14.0).** The corrected **"6–8" = the strict band** (mono 5–6, B-in-`ci` 7–8). The 6→13 gap is **strict-vs-liberal vocabulary**, with a **second knob: msh main-set vs `mar` bonus-sheet inclusion**.

### ⚠ Cold-truth correction to the "phantom" framing (Rule-4 flag)

The ceilings-brief correction (2026-06-19) and this kickoff state the "13" was inflated by **"3 phantom cards … not in Marvel (Massacre Girl, Extinction Event, No Mercy)"** + **"M.O.D.O.K. misread (it's connive)."** **The data does not support the "phantom" mechanism:**

- **Massacre Girl, Extinction Event, No Mercy are all present** in the 314-card pool — `set=mar`, mono-black `['B']`, **screen-passing**. They are absent only from the 256-card `msh` **main set**; they live in the 58-card **`mar` bonus sheet**. So "absent from msh" is true, "absent from msh/mar" is **false** — they are real liberal-tier sources, not phantoms.
- **M.O.D.O.K. is connive AND removal-ish.** Its text carries `Designed Only for Killing — Creatures your opponents control get -1/-1` — a real static mass debuff (Massacre-Wurm-shaped). It is a genuine **strict-vs-liberal flip** (excluded under strict vocabulary, included as liberal pseudo), not a clean misread.

So the right mental model is **3 knobs**, all inspectable in the audit: **(a) vocabulary** strict↔liberal (dominant: B-in-`ci` 8→16), **(b) set** msh↔`mar` (3.5 wt of black depth is bonus-sheet), **(c) weight** hard↔pseudo. The "phantom" story would have wrongly implied the liberal cards don't exist; they do, and both knobs (a) and (b) are live design choices for the (c)-floor. **The canonical definition stays an Anthony Rule-4 call (§7.1) — Code presents both counts + every flip; it does not pick.**

### The flip-list — every card that enters between strict and liberal (B-in-`ci`)

| card | set | bucket | liberal family | conditionality |
|---|---|---|---|---|
| Extinction Event | mar | hard | mass exile-each | choose odd/even (partial wipe) |
| Massacre Girl | mar | pseudo | mass each-creature -N/-N | -1/-1 base; death-chain can snowball |
| No Mercy | mar | hard | trigger destroy-it | reactive, repeatable |
| M.O.D.O.K. | msh | pseudo | static opp-anthem | anthem-on-a-body (§7.2) |
| Bullseye, Death Dealer | msh | hard | damage-to-any-target | activated, needs fuel (§7.3); precision (§7.5) |
| Thanos, the Mad Titan | msh | hard | mass destroy-each | 6-mana power-up, once |
| The Coming of Galactus | msh | hard | up-to-one destroy | saga-gated, may whiff |
| The Ruinous Wrecking Crew | msh | hard | edict | opponent chooses; modal X |

### UB ≫ UG holds on every cut (directional anchor sanity, not a tuning target)

| axis | mono | in-ci | UG in-pair (`ci ⊆ {U,G}`) |
|---|---|---|---|
| **black** (UB-defining) | strict 5.0 / liberal 8.0 | strict 7.0 / liberal 14.0 | — |
| **green** (UG-defining) | strict 2.0 / liberal 3.0 | strict 5.5 / liberal 8.5 | strict 3.5 / liberal 5.5 |

Black removal depth is ~2–2.5× green on the mono and in-ci cuts; UB ≫ UG confirmed. (UG in-pair pool depth 3.5–5.5 sits **above** the lived in-pair ~1.5, exactly as expected: pool depth ≥ one deck, and the lived deck ran only Punishing Punch + the red-splash Repulsor Blasts — see F7. World War Hulk, counted 0.5 in F7, is a pump and contributes 0 here.)

---

## §7 — Decisions surfaced for Anthony (Rule-4; not locked by Code)

1. **Canonical strict-vs-liberal definition** *(and the new msh-vs-`mar` knob)* — which number the (c) floor reads: strict (B-in-`ci` 7.0, conservative/high-precision) or liberal (14.0, high-recall/lower-precision), and whether `mar` bonus-sheet removal (3.5 wt) counts toward a pair's pool depth (it is in sealed packs, like a Mystical-Archive slice — a sealed-format domain question). Ruled by inspecting the flip-list + lived play. **§4 emits all four numbers (hard/pseudo/strict/liberal) + a per-card audit tagged by set, so any of the four definitions is reconstructable.**
2. **Deathtouch/anthem-on-a-body** — does M.O.D.O.K.'s static `-1/-1` anthem (and, by analogy, a deathtouch body) count as 0.5 pseudo depth, or excluded as a creature-not-interaction? Default proposed: **liberal-pseudo, flagged** (it really does shrink/kill opposing X/1s). Affects UB/BG/mono-black.
3. **Activated/repeatable removal** (Bullseye pinger, No Mercy, Super-Skrull, M.O.D.O.K.) — flat 1.0/0.5 per the profiler convention, or weighted up for repeatability? Default: **flat** (matches the convention; the audit flags repeatables so a future pass can revisit).
4. **(NEW) fight/bite hard-vs-pseudo** — the parked build follows the loader convention (**all fight/bite = pseudo 0.5**); the kickoff §3.3 Hard list and the **F7 lived anchor** count immediate fight/bite (Punishing Punch) as **1.0 hard** and only the slow saga as pseudo. These disagree by 0.5 per fight/bite and materially move the UG anchor (in-pair 1.0 vs 1.5). **§4 default: follow the kickoff + lived anchor — immediate fight/bite = hard, slow saga = excluded-pump (World War Hulk).** Flagged because it deviates from the parked convention. Also note: the brief/F7 mis-describe World War Hulk as a "ch. III fight"; it is a power/toughness-doubling pump → **0 removal** here.
5. **(NEW) liberal precision — `damage_to_any_target`** catches the legit Bullseye pinger **and** Sword of Fire and Ice (a colorless `mar` equipment whose combat-damage trigger deals 2 to any target — incidental, inflates *every* pair by 1.0). **§4 default: guard the family to exclude equipment combat-damage triggers ("whenever equipped creature … deals … damage"), and flag remaining catches in the audit.** Surfaced as the concrete instance of the parked FINDING's "vocabulary expansion carries false-positive risk."

---

## Scope confirmation

Investigation only. Nothing in the ceiling/prompt path was read-for-write or touched: `profiler/prompts/profiler_prompt_v4.md` (type→ceiling table), the `min()`/`final_removal` composition, ceiling numbers, the LP, the profiler prompt, and `archetype_type` emission are all untouched. No multi-modality / `multi_modal_flag` inferred (Grok-Q3, parked per D10c-12). §4 (the finalized classifier + per-set tables/audits) follows in a separate commit, behind the oracle-validator gate.
