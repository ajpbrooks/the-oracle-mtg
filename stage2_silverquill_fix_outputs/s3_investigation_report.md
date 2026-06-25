# §3 Investigation — Stage 2 Silverquill Over-Fire

**Brief:** `stage2_silverquill_overfire_fix_code_kickoff.md` (2026-06-25). Measurement-only; no production code changed.

**Regime:** rules-fallback (no `ANTHROPIC_API_KEY`) — matches the committed orchestrator snapshot baseline. Deterministic.


## Baseline Stage 2 picks (production `select_archetypes`)

| Pool | Expected | #1 pick | Match |
|---|---|---|---|
| Pool_1 | BW SOS Silverquill Repartee | BW+G SOS Silverquill Repartee | HIT |
| Pool_2 | BW SOS Silverquill Repartee | BW+R SOS Silverquill Repartee | HIT |
| Pool_3 | BG SOS Witherbloom Lifegain | BW+R SOS Silverquill Repartee | miss |
| Pool_4 | RW SOS Lorehold Flashback | RW+U SOS Lorehold Flashback | HIT |
| Pool_5 | RU SOS Prismari Opus | BW+R SOS Silverquill Repartee | miss |
| Pool_6 | RW SOS Lorehold Flashback | BW+R SOS Silverquill Repartee | miss |

**3/6** expected-archetype match (confirms the 3/6 baseline; Pool_3/5/6 mis-pick to BW Silverquill).


## Cross-check: per-engine non-noise tag counts (diagnosis Finding 2)

| Pool (expected) | Lorehold | Prismari | Quandrix | Silverquill | Witherbloom | nonland |
|---|---|---|---|---|---|---|
| Pool_1 (Silverquill) | 17 | 8 | 5 | 20 | 9 | 76 |
| Pool_2 (Silverquill) | 9 | 8 | 2 | 21 | 9 | 77 |
| Pool_3 (Witherbloom) | 9 | 7 | 6 | 20 | 10 | 74 |
| Pool_4 (Lorehold) | 17 | 10 | 8 | 25 | 10 | 76 |
| Pool_5 (Prismari) | 17 | 13 | 6 | 21 | 11 | 77 |
| Pool_6 (Lorehold) | 17 | 6 | 7 | 23 | 12 | 77 |

_Silverquill is the systematic outlier (2–3× any other engine), as the diagnosis reported._


## Cross-check: Silverquill tier histogram (diagnosis Finding 3)

| Pool | S | A | B | C | noise |
|---|---|---|---|---|---|
| Pool_1 | 0 | 1 | 9 | 11 | 55 |
| Pool_2 | 0 | 0 | 18 | 9 | 50 |
| Pool_3 | 0 | 0 | 12 | 10 | 52 |
| Pool_4 | 0 | 1 | 19 | 10 | 46 |
| Pool_5 | 0 | 0 | 9 | 13 | 55 |
| Pool_6 | 0 | 0 | 14 | 12 | 51 |

_Silverquill emits **zero S/A** on every pool — only B/C — confirming a bare tier-raise to A/S-only would zero it everywhere (incl. the HIT pools)._


## §3.1 — Role decomposition of Silverquill's tagged cards

For each pool, every Silverquill-tagged (tier≠noise) card bucketed by which role(s) fired. `R1`=repartee_payoff (distinctive payoff), `R2`=creature_targeting_spell (generic fuel — the over-tag locus).

| Pool | tagged | tag w/ R1 | tag R2-only | tag R2+(R3-5) | tag other | R1 fired (any) | R2 fired (any tag) |
|---|---|---|---|---|---|---|---|
| Pool_1 | 21 | 4 | 10 | 0 | 7 | 4 | 10 |
| Pool_2 | 27 | 2 | 8 | 2 | 15 | 2 | 10 |
| Pool_3 | 22 | 1 | 11 | 0 | 10 | 1 | 11 |
| Pool_4 | 30 | 7 | 9 | 2 | 12 | 7 | 11 |
| Pool_5 | 22 | 2 | 10 | 0 | 10 | 2 | 10 |
| Pool_6 | 26 | 1 | 12 | 1 | 12 | 1 | 13 |

**Read:** the overwhelming majority of Silverquill tags are generic fuel (R2 + R3); only a handful carry the distinctive R1 payoff.


### Tag-source by role (how many TAGGED cards fire each role)

A card can fire >1 role, so rows need not sum to `tagged`. Exposes that **R3 `prepare_spell` is a co-equal over-tag source with R2** — refining the diagnosis, which named R2 as the sole locus. `prepare` is a SET-WIDE SOS mechanic (creatures of every color enter prepared), so it tags broadly, not just Silverquill cards.

| Pool | tagged | R1 payoff | R2 targeting | R3 prepare | R4 inkling | R5 protect |
|---|---|---|---|---|---|---|
| Pool_1 | 21 | 4 | 10 | 6 | 2 | 0 |
| Pool_2 | 27 | 2 | 10 | 14 | 0 | 2 |
| Pool_3 | 22 | 1 | 11 | 10 | 0 | 0 |
| Pool_4 | 30 | 7 | 11 | 10 | 2 | 2 |
| Pool_5 | 22 | 2 | 10 | 7 | 1 | 1 |
| Pool_6 | 26 | 1 | 13 | 11 | 0 | 2 |

**Read:** the over-tag = **R2 (creature-targeting spells) + R3 (prepare creatures)** combined. Any payoff-conditional-fuel lever (L1) must gate BOTH R2 and R3 (generic fuel), not R2 alone.


### Role-1 payoff density (the L1 threshold derivation input)

| Pool | Expected archetype | R1 payoff cards | (is true-Silverquill?) |
|---|---|---|---|
| Pool_1 | SOS Silverquill Repartee | 4 | YES |
| Pool_2 | SOS Silverquill Repartee | 2 | YES |
| Pool_3 | SOS Witherbloom Lifegain | 1 | no |
| Pool_4 | SOS Lorehold Flashback | 7 | no |
| Pool_5 | SOS Prismari Opus | 2 | no |
| Pool_6 | SOS Lorehold Flashback | 1 | no |

**R1 payoff card lists (names + match evidence):**

- **Pool_1** (SOS Silverquill Repartee): Informed Inkwright, Lecturing Scornmage, Melancholic Poet, Inkling Mascot
- **Pool_2** (SOS Silverquill Repartee): Melancholic Poet, Scolding Administrator
- **Pool_3** (SOS Witherbloom Lifegain): Inkshape Demonstrator
- **Pool_4** (SOS Lorehold Flashback): Melancholic Poet, Inkling Mascot, Inkling Mascot, Snooping Page, Rehearsed Debater, Rehearsed Debater, Stirring Hopesinger
- **Pool_5** (SOS Prismari Opus): Lecturing Scornmage, Melancholic Poet
- **Pool_6** (SOS Lorehold Flashback): Scolding Administrator

**CRITICAL FINDING — a pure R1-count threshold cannot separate the pools.** True-Silverquill **Pool_2 has R1=2**, but miss **Pool_5 (Prismari) also has R1=2** — they TIE. And Lorehold **Pool_4 has R1=7** (the highest). So no single cutoff N puts both Silverquill HIT pools above all three miss pools: N≥3 drops Pool_2's fuel (a HIT); N≤2 keeps Pool_5's fuel (a miss). Sealed pools share Repartee commons, so payoff *presence* is near-universal; payoff *count* alone is not the discriminator. **Implication (for §7):** L1 (gate fuel on payoffs) is the correct conceptual move but is NOT sufficient alone at any single N — it must be paired with a premium that no longer echoes quality (L2), so that once Silverquill stops inflating BW, the genuine on-color archetype (Prismari on Pool_5, Witherbloom on Pool_3, Lorehold on Pool_6) wins on its own merits while Pool_1/2's rivals stay off-color-penalized.


## §3.2 — Degeneracy: premium ≈ avg_top23 (the quality echo)

Silverquill on the **BW** config (no splash) for every pool. `premium_raw` = `avg_quality_tagged × depth_factor`. When depth saturates (count≥7 → factor 1.0) and the tag set ≈ the whole top-23, `premium_raw → avg_top23`.

| Pool | avg_top23 | tagged_in_top23 | avg_quality_tagged | depth_factor | premium_raw | echo = premium/avg_top23 |
|---|---|---|---|---|---|---|
| Pool_1 | 6.407 | 12 | 6.846 | 1.0 | 6.846 | 1.068 |
| Pool_2 | 5.358 | 10 | 5.529 | 1.0 | 5.529 | 1.032 |
| Pool_3 | 5.994 | 7 | 6.086 | 1.0 | 6.086 | 1.015 |
| Pool_4 | 6.452 | 17 | 6.608 | 1.0 | 6.608 | 1.024 |
| Pool_5 | 6.05 | 10 | 6.532 | 1.0 | 6.532 | 1.08 |
| Pool_6 | 6.308 | 13 | 6.462 | 1.0 | 6.462 | 1.024 |

_Echo ratio ≈ 1.0 = the premium has degenerated into a second copy of the quality term._


### Healthy contrast: Lorehold on the RW config

| Pool | avg_top23 | tagged_in_top23 | avg_quality_tagged | depth_factor | premium_raw | echo = premium/avg_top23 |
|---|---|---|---|---|---|---|
| Pool_1 | 6.234 | 10 | 6.134 | 1.0 | 6.134 | 0.984 |
| Pool_2 | 5.693 | 5 | 5.752 | 0.714 | 4.109 | 0.722 |
| Pool_3 | 6.456 | 5 | 6.812 | 0.714 | 4.866 | 0.754 |
| Pool_4 | 6.622 | 10 | 6.406 | 1.0 | 6.406 | 0.967 |
| Pool_5 | 6.39 | 10 | 6.059 | 1.0 | 6.059 | 0.948 |
| Pool_6 | 6.336 | 9 | 6.142 | 1.0 | 6.142 | 0.969 |

_A genuine engine's premium sits **below** avg_top23 (echo < 1.0): it tags a real, smaller core, so depth and avg pull the premium down — it is not a quality echo._


### Expected-config premium (each pool's true archetype, for context)

| Pool | config | avg_top23 | tagged_in_top23 | premium_raw | echo |
|---|---|---|---|---|---|
| Pool_1 | BW SOS Silverquill Repartee | 6.407 | 12 | 6.846 | 1.068 |
| Pool_2 | BW SOS Silverquill Repartee | 5.358 | 10 | 5.529 | 1.032 |
| Pool_3 | BG SOS Witherbloom Lifegain | 5.947 | 8 | 5.8 | 0.975 |
| Pool_4 | RW SOS Lorehold Flashback | 6.622 | 10 | 6.406 | 0.967 |
| Pool_5 | RU SOS Prismari Opus | 6.365 | 7 | 7.486 | 1.176 |
| Pool_6 | RW SOS Lorehold Flashback | 6.336 | 9 | 6.142 | 0.969 |

---
_Artifacts: `s3_premium_decomposition.json` (structured), `s3_silverquill_per_card_audit.csv` (per-card)._