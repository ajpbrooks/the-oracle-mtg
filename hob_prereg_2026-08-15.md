# PPR Revival Forward Test — The Hobbit (HOB) Pre-Registration — RE-ANCHORED

**Supersedes:** `hob_prereg_2026-08-06.md` (scaffold, never filled, never committed).
**STATUS: SCAFFOLD — NOT YET LOCKED.** Valid only once every `«FILL»` slot is filled and it is **committed via git**. Cowork drafted; **Anthony/Code fill and commit** (Cowork never runs git).

**Drafted:** 2026-08-15 (Cowork) · **Decision authority:** Anthony (Rule 4).

---

## §0-pre — Why this document exists and what was lost

The 2026-08-06 pre-registration was drafted but never filled or committed. HOB prerelease ran **Aug 7–13**; retail release was **Aug 14**. The original design — "commit before the drop can move old-card prices" — **is no longer achievable for the spoiler/prerelease window.** That property is gone and cannot be recovered by re-dating a document.

**What was NOT lost (verified against `price_history.sqlite`, read-only, 2026-08-15):**

- The archive survived the drop window. Coverage `2026-08-06 → 2026-08-15` is continuous except **2026-08-12** (one missing day, inside the ratified 3-day backward-snap tolerance). Max `snapshot_date` = 2026-08-15, 38,626 rows.
- The **2026-08-06 snapshot exists and is pre-prerelease** — a clean pre-drop price anchor is banked whether or not it is used as `t0`.
- The pre-HOB null windows (`07-16 → 07-28` clean 12d; `07-16 → 08-06` 21d) are intact and usable for threshold derivation.

**What this re-anchor tests instead.** HOB is Standard-legal — the first Tolkien Standard set. Standard-driven repricing of old cards happens as decks settle over **weeks**, not on spoiler day. Measurement (§0-meas) shows the broad wave has **not** happened yet. So a lock dated today is a genuine forward test of the **post-release settling wave**, not a re-labelled hindsight exercise — provided the watchlist is frozen before that wave runs.

**Honesty clause (carry into every readout of this run).** This is a **weaker** test than the original design. It measures the second wave only. The first wave is unmeasured and is treated as contaminated. Any writeup must say so. Hobbit remains the **non-kill-eligible dry run**; **Reality Fracture (Oct 2) is the decisive pre-registered run**, and the value of this run is protocol shakeout under real conditions.

---

## §0-meas — Cowork measurements taken 2026-08-15 (read-only, before any curation)

These were taken **before** any watchlist curation, and are recorded here so the contamination is on the record rather than in someone's head.

**Proxy caveat (important).** These are over *all* paired cards with `usd` non-null and `usd < $3.00` at the start date — **not** the frozen §A universe (which additionally requires eternal-playable, first-paper-printing ≥ 2 years, and in-graph). Treat as order-of-magnitude only. The authoritative grid is the Code power-table run (§D, `«FILL»`).

**M1 — the post-drop wave has not broadly fired.**

| Window | Paired n | Hit rate @ REL≥100% ∧ ABS≥$0.25 |
|---|---|---|
| Pre-HOB 12d (07-16 → 07-28) | 28,620 | 0.077% |
| Pre-HOB **21d** (07-16 → 08-06) | 28,548 | **0.137%** |
| Post-drop 9d (08-06 → 08-15) | 28,688 | 0.087% |

**M2 — the 12-day null understates a 21-day horizon by ~1.8×.** The 08-06 scaffold proposed freezing §D against the *12-day* null (0.082%) while running a *21-day* horizon. That is anti-conservative: it makes the bar look easier to beat than it is. **The null window must match the test horizon.** This is a real defect in the superseded scaffold, caught by measurement.

**M3 — specific cards have already repriced.** 97 cheap non-HOB cards cleared 50% ∧ $0.25 between 08-06 and 08-15; 25 cleared 100% ∧ $0.25. The largest include **Prime Speaker Vannifar** ($2.15 → $18.43, +757%), **Knucklebone Witch** ($2.29 → $11.85, +417%), **Magda, the Hoardmaster** ($1.17 → $2.75, +135%), **Krenko, Mob Boss** ($1.67 → $2.84, +70%), **Quirion Ranger** ($1.47 → $2.50, +70%). Elf / Goblin / Dwarf — HOB's GU / RB / WR guild tribes.

> **Causation is NOT established.** These may be HOB-driven, or driven by bannings, a combo discovery, or an unrelated release. The claim made here is only "already moved," which is sufficient for the exclusion rule below. Do not write them up as confirmed HOB revivals.

**M4 — a `p0` floor makes the test harder, not easier (counterintuitive).** At the primary bar over the 21-day pre-HOB window: no floor → 0.137% (n=28,548); `p0 ≥ $0.50` → 0.406% (n=4,685); `p0 ≥ $1.00` → 0.320% (n=2,503). The joint bar mechanically excludes anything under $0.25 at `t0` (a card cannot double *and* gain $0.25 from below $0.25), so the unfloored pool is diluted with cards that were never eligible. **Decide the floor deliberately in §A rather than inheriting it by accident.**

---

## §0 The claim under test

When HOB's Standard metagame settles, old cards that gain new mechanical support from HOB rise in price more than naive baselines, and the tool flags them ahead of the market. Revival signal only — price-to-**power** stays parked (it inherits the sealed taxonomy ceiling; spec §2/§9).

---

## §A Candidate universe (FROZEN definition)

Per `ppr_backtest_s3_findings.md` §3.5. Rebuild the pool at `t0` — never cache "the" pool.

- **Eternal-playable:** legal in any of commander / legacy / vintage / modern (bulk `legalities`). HOB itself is Standard-legal and `hoc` is Commander/Legacy/Vintage — the *revived old card* must clear the legality filter **in the format where the new support matters**.
- **Cheap:** `usd` < $3.00, non-NULL only. **`usd = 0.5` is a real price, not a sentinel**; only NULL means "no data."
- **Old:** first **paper, non-digital** printing ≥ 2 years — computed from `default-cards.json` `min(released_at)` over paper printings, **NOT** `oracle_cards.json`'s representative-printing date (that trap silently dropped 20 real reprints in Marvel; §3.5 correction).
- **In-graph:** present in a synergy-graph node (24-graph union, via committed `synergy_node_manifest.json`).
- **Join:** on `oracle_id`; report and count every name-fallback use.

**Frozen parameter choices for this run — PROPOSED, Anthony ratify:**

| Parameter | Proposed | Note |
|---|---|---|
| Age cutoff | first paper printing ≤ **2024-08-15** (2 years) | unchanged from scaffold |
| **`t0`** | **2026-08-15** | re-anchor; snapshot confirmed present |
| **`t1`** | **2026-09-05** (t0 + 21 days) | matches the 21-day null window |
| `p0` floor | **`«FILL: none / $0.50 / $1.00»`** | see M4 — this is a real decision, not a default |
| Missing-day tolerance | 3 days, backward-only snap, drop-not-impute | ratified §3.2; note 08-12 gap is behind us |
| Bulk refresh date | 2026-08-06 (`ce4a639`, 38,623 cards) | **`«FILL: re-refresh before t0 pool build? y/n»`** — HOB shows 188 rows in-archive vs ~180 nonland / 193 unique expected; confirm complete, not still-spoiling |

---

## §B Watchlist (LOCKED 2026-08-27 — N=15, UNRANKED)

**Locked:** 2026-08-27 · **N = 15** · all entries `p0` ≥ $0.50, Modern- or Pioneer-legal, single-hook, non-tribal, §D-filtered, not on the 97-card already-moved list.

**Generation (superseding the original note).** `revival_extractor.py` was **not** used — its earned negative (2026-07-18) established it measures connectivity, not revival. Candidates were generated mechanically from HOB oracle text + keyword/type overlap + the synergy graph over the §A pool (15,924 → 1,894 hook matches → 201 tight-filtered → 93 shown), then culled by Anthony against a mandatory mispricing rationale. A second tranche of 71 Equipment/Treasure candidates was generated and culled to **zero valid additions** — see §B-note.

**UNRANKED, deliberately.** The pre-reg originally called for a conviction ranking and precision@5 over the high-conviction head. **Both are dropped.** A ranking produced on 2026-08-27 would be formed with 12 days of post-`t0` price movement visible, making it *more* hindsight-exposed than no ranking at all. Pre-registering an unranked list is the weaker claim and the honest one.

**Consequence for §D:** **precision@5 is retired for this run.** `K = 15` (whole list). Aggregate hit rate against the §A null is the only §B metric.

| # | Old card | oracle_id | HOB support / mechanism | Mispricing rationale (Anthony, Rule 4) | Format | $ @ t0 |
|---|---|---|---|---|---|---|
| 1 | Sorin of House Markov // Sorin, Ravenous Neonate | `84e84532-498b-40ea-9510-46fb2403939b` | Storied | possibly because token created is food and not treasure, HOB set has better synergies with treasure tokens | modern,legacy,vintage | 2.91 |
| 2 | Kroxa, Titan of Death's Hunger | `2cb1c213-b3f2-4433-8f89-6a3b4c3d2795` | Recruit | decent card, but doesn't synergize too great with black red goblins gameplan | modern,pioneer,legacy,vintage | 2.88 |
| 3 | Karn's Bastion | `9fb8cd81-403a-4988-8f1c-b8eccf8abd9c` | Amass | HOB prints zero proliferate, so a land that grows the Goblin Army is a real RB add. Challenge: WAR/ONE already knew Bastion next to Thrummingbird and Inexorable Tide. | modern,pioneer,legacy,vintage | 2.79 |
| 4 | Dreamtide Whale | `ee8c0b4c-03c5-4da5-b4f1-028c845384af` | Amass | 3-mana proliferate is a missing Amass add; blue splash off RB. Challenge: MH3 Thrummingbird / Flux Channeler already priced spell proliferate. | modern,legacy,vintage | 2.51 |
| 5 | Animation Module | `af42079b-a3c0-448c-9bb2-b915252e87a9` | Amass | 1-mana artifact that spits Servos when Amass puts a counter; HOB has no equivalent. Challenge: KLD Modules + Hardened Scales already knew counter-to-token. | modern,pioneer,legacy,vintage | 2.35 |
| 6 | War of the Last Alliance | `e376702a-f56e-4e47-aa8c-3f80384d12a9` | Storied | White Saga that Amasses then dumps two legends; HOB Sagas do not tutor creatures and WR is a legend pile. Challenge: LTR twice-tutor, same job as Captain Sisay. | modern,legacy,vintage | 1.91 |
| 7 | Assault on Osgiliath | `d2aa50d2-d22d-495e-afc9-23a51c8c8f32` | Amass | Printed Amass that pumps Goblins, HOB's Army type; Tidings of War only Amasses. Challenge: LTR already printed this Goblin/Orc pump-Amass. | modern,legacy,vintage | 1.59 |
| 8 | Tekuthal, Inquiry Dominus | `4716ab91-30e6-4c63-8389-a9db8f9414d8` | Amass | Double proliferate is the missing Amass lord; UU is Grixis, not RB. Challenge: ONE proliferate lord next to Vorinclex. | modern,pioneer,legacy,vintage | 1.49 |
| 9 | Widespread Brutality | `3a06f4c1-2af1-495f-914f-1ac4e26f87d4` | Amass | RB spell that Amasses then the Army wraths; Bolg is single-target. Challenge: WAR Amass wrath with Dreadhorde Invasion. | modern,pioneer,legacy,vintage | 1.12 |
| 10 | Witch's Oven | `8fa0fe02-2452-4386-8e0c-165757b0f0a3` | Storied | 1-mana artifact Food clock HOB does not print; Food vs Treasure is the same miss as Sorin. ELD home is Cat-Oven with Cauldron Familiar, not a Storied Treasure clock. | modern,pioneer,legacy,vintage | 1.10 |
| 11 | Drown in Ichor | `e4912bc3-bee9-4a2f-a13e-3a99018f8a65` | Amass | Black removal that proliferates the Army; Azog destroys but does not grow it. Challenge: ONE proliferate removal next to Experimental Augury. | modern,pioneer,legacy,vintage | 1.08 |
| 12 | Dreadhorde Invasion | `01deabbb-af6a-4998-99a7-35b7cfa9ef77` | Amass | Upkeep Amass 1 is the constructed clock; HOB Amass is spell/ETB/attack/death, not a free every-turn trigger. Challenge: WAR Amass clock, Bitterblossom analog. | modern,pioneer,legacy,vintage | 1.07 |
| 13 | Search for Glory | `fab29bc7-1f0a-4df4-b8f1-c008ce5583d2` | Storied | White tutor for a legend or a Saga; Roads Go Ever tutors Plains, not Storied types. Challenge: KHM legend/Saga tutor, same job as Sisay. | modern,pioneer,legacy,vintage | 0.90 |
| 14 | Corpsejack Menace | `ca0cc02b-b106-4eca-9388-d4b48dd3be49` | Amass | Doubling Army counters is a job HOB does not print (The Great Goblin even pays you for it); BG splash off RB. Challenge: Commander Ghave hub; Pioneer had WAR Amass and left it. | modern,pioneer,legacy,vintage | 0.89 |
| 15 | Tinybones Joins Up | `3d2bd4f6-174d-411a-b930-9161aeefd33a` | Storied | 1-mana legend-ETB drain is a job Storied statics do not do; black, and WR wins without draining. Challenge: OTJ 4c Legends drain was already that set's home. | modern,pioneer,legacy,vintage | 0.58 |

### §B-note — the second tranche returned nothing, and that is a finding

71 Equipment/Hone + Treasure candidates were generated at identical filters and culled to **1 keep, which then failed §D** (Chainsaw, `dsk`, first paper printing 2024-09-27 — 43 days inside the 2-year cutoff; `reprint: false`, so no earlier printing exists). **Net: zero.**

The veto reasoning is consistent and worth recording, because it is a constraint on the thesis rather than an absence of effort. The dominant cut was not *"no synergy"* — it was ***"this card already has a home"***: *Commander voltron staple*, *Modern Hammer Time*, *NEO already had this home*, *that set already was the Treasure home*.

**Structural read: Equipment and Treasure are evergreen axes and cannot produce revival.** Revival requires a capability that was **under-supported and is now supported**. Equipment payoffs have been continuously supported for twenty years, so HOB printing twelve Equipment cards revives nothing.

**The axis that did produce keeps is the inverse — a capability HOB's mechanics demand but HOB does not print.** HOB prints **14 Amass cards and zero proliferate**; 8 of the 15 locked entries are proliferate / counter-doubling effects filling that gap. This *supply-gap* principle is Anthony's, not the generator's — the tool matched shared text, which is exactly why it produced 1,894 candidates of which 148 were correctly cut. **Carry it forward as the primary generator for Reality Fracture (Oct 2).**

### §B-excl — Mandatory exclusion rule (new in this re-anchor)

Any card that **already cleared 50% ∧ $0.25 between 2026-08-06 and 2026-08-15** is **barred from the watchlist**. Including one is hindsight, not prediction. Materialised artifact: **`hob_already_moved_2026-08-15.json`** (n = **97**; also n = 25 at 100%∧$0.25 — both reconcile exactly with the §0-meas proxy). Applied mechanically to the candidate pool before curation, not by attestation.

If Anthony believes an already-moved card still has substantial upside left, it goes in **§C B-obvious**, not §B.

---

## §C Frozen baselines / null model — FROZEN 2026-08-27

- **B-reprint (EXCLUDE from watchlist).** HOB cards with a true earlier paper printing, via `min(released_at)` over paper, non-digital printings — **never** the oracle-bulk representative date (the trap that silently missed 20 real reprints in Marvel, 45 → 65). **Artifact still owed by Code (R3).** *It does not block this freeze:* printing history is static pre-`t0` data, uncorruptible by post-`t0` information, so it can be produced at readout. The watchlist is already protected — every candidate printed in `hob` was excluded mechanically at generation.
- **B-obvious — FROZEN.** Seeded with the **97 already-moved cards**, `hob_already_moved_2026-08-15.json` (REL ≥ 50% ∧ ABS ≥ $0.25 between 08-06 and 08-15; also n = 25 at 100%∧$0.25). The watchlist must beat **this** basket, not only `nullHit` — B-random is the floor, B-obvious is the "adds value beyond what the market already knows" bar, and it carries **more** weight in this re-anchored run because the first wave has already happened.
- **B-random — FROZEN.** Matched random draws from the §A pool, deterministic at `t0`. **R = 2000, seed = 20260719, size-K draws, K = 15.** Values as committed in `ppr_backtest.py`.

---

## §D Metrics & go/no-go — FROZEN 2026-08-27, before `t1` exists

**Source of record:** `hob_power_table_21d_v3.{json,txt}`, generated by `ppr_power_table_run.py` on master and gate-verified. Pool **requested 15,793 → measurable 15,745**, **48 dropped for no-`t1`, not imputed**.

**Metric shape (ratified, unchanged):** precision@K vs the `nullHit` base rate. Median uplift is **retained** — v3 shows no cell with a zero required-uplift margin (21.7% of the pool moved exactly 0.00% over 21 days, not the 57%/3-day artifact that killed it on the 4-day archive). Spearman(signal, realized move) is colour only.

**Null grid — §A pool, 21 days, 2026-07-16 → 2026-08-06 (entirely pre-prerelease):**

| Bar (REL ∧ ABS) | no floor | `p0` ≥ $0.50 | `p0` ≥ $1.00 |
|---|---|---|---|
| 25% ∧ $0.10 | 2.3690% | **8.5819%** | 9.4834% |
| **50% ∧ $0.25 — PRIMARY** | 0.5843% | **2.7789%** | 2.6985% |
| 100% ∧ $0.25 | 0.1588% | **0.4904%** | 0.4626% |
| 100% ∧ $0.50 | 0.1080% | 0.4904% | 0.4626% |

Denominators: no floor **15,745** · `p0` ≥ $0.50 **2,447** · `p0` ≥ $1.00 **1,297**.

**A `p0` floor RAISES `nullHit`. That is arithmetic, not a defect.** A joint REL∧ABS bar can only be cleared from `t0` ≥ ABS/REL on a bare-threshold move, so the unfloored pool is diluted with cards priced too low to ever qualify; removing them shrinks the denominator faster than the numerator. **Do not "correct" the sign.**

### The frozen bar (supersedes the earlier `100%∧$0.25` proposal — D-2026-08-27-1)

| | Bar | Null (`p0` ≥ $0.50) | Hits needed, N=15 | Role |
|---|---|---|---|---|
| **PRIMARY** | **`50% ∧ $0.25`** | **2.7789%** | **3** (p = 0.76%) | The verdict bar |
| Secondary | `25% ∧ $0.10` | 8.5819% | 4 (p = 3.43%) | Directional readout. **Never the verdict** |
| Descriptive | `100% ∧ $0.25` | 0.4904% | 2 (p = 0.24%) | **Pre-registered as underpowered.** Reported, no verdict either way |

All entries are `p0` ≥ $0.50 by §B construction, so **the floored column is the correct comparison** — the watchlist is drawn from that sub-pool.

**`100%∧$0.25` was rejected as primary on measured grounds**, not taste: at N=15 it has **5.1% power at a 5× edge and 16.6% at 10×**. It would have returned an uninterpretable null in the overwhelming majority of worlds where the thesis is true. `25%∧$0.10` was rejected as primary on economic grounds — a $0.40 → $0.50 move clears it and is untradeable.

### Power, stated in advance so a null cannot be re-read afterwards

At the primary bar, N = 15:

| Edge | E[hits] | Power |
|---|---|---|
| 3× | 1.25 | 12.4% |
| 5× | 2.08 | **34.7%** |
| 10× | 4.17 | 83.1% |

**This run is underpowered and is pre-registered as such.** N=15 rather than the ~30 the design called for, because the candidate space was exhausted at 15 after two tranches (§B-note). **A null on 2026-09-05 is not evidence against the thesis** — at a realistic 5× edge this watchlist returns fewer than 3 hits about 65% of the time. Only a **positive** result (≥ 3 hits at the primary bar) carries information, and even then across one licensed set with a contaminated first wave.

**Known limitation, from the v3 artifact itself:** null precision@K p95 = 0.0000 in 26 of 40 scored cells — hits are rare enough that a size-K null draw usually contains none. The binomial decision rule above (3 hits) is the operative test; do not read precision@K p95 as a threshold.

### Verdict rule

**HOB go/no-go: NONE. Non-kill-eligible protocol rehearsal.** Record precision@K at all three bars, the sensitivity curve, and performance vs B-obvious. Whatever it returns, it does not bear on **D-2026-08-27-12** — the ratified kill criterion, which requires Reality Fracture (Oct 2) pre-registered on time at **N ≥ 50 with ≥ 80% power**.

**Honesty clause, travels with every readout:** the first wave was contaminated (pre-registration missed, drop already happened); the second wave did not fire market-wide (length-matched 12-day windows ran at 0.97×/1.40×/1.14×/0.66× of null); the watchlist was assembled with 12 days of post-`t0` movement visible; and N=15 is half the designed size. **Reality Fracture is the decisive run.** Require consistency across ≥ 2 in-universe drops before committing heavily.

---

## §E Risks logged for this window

- **Contamination (new, dominant).** The spoiler/prerelease/release wave is already in prices. Mitigated by §B-excl and a B-obvious basket seeded with measured movers — mitigated, not eliminated. Self-attested blindness is not verifiable; the exclusion list is the only enforceable guard.
- Licensed-set collector-demand confounder (the original reason Hobbit is a dry run).
- Penny-stock noise (ABS floor + `p0` floor guard).
- Reprint equity (B-reprint exclusion).
- **Snapshotter silent death.** It has happened once (07-29 → 08-05, 9 days permanently lost, masked by a backup faithfully re-archiving a frozen DB). The liveness monitor is **scoped but NOT BUILT**. If it recurs inside 08-15 → 09-05 this run is destroyed, and if it recurs during Reality Fracture the decisive run is destroyed. **Treat building it as a dependency of this pre-registration, not an optional follow-up.**
- **Window may be too short (new, logged 2026-08-15).** HOB hit Arena 2026-08-11. *Assumption — verify:* secondary sources indicate **no Standard rotation** accompanies HOB, so its cards must displace entrenched decks rather than fill a vacuum, which makes the metagame settle *slower*. A null result at `t1` = 2026-09-05 could therefore be a **timing artifact rather than evidence about the thesis**. Mitigations to decide before lock: extend `t1`, or add a secondary readout at **`t2` = t0 + 45d (2026-09-29)** scored under the same frozen thresholds. Either way the readout must state this. Source: review doc R4.
- Exogenous movers during the window — log here as they occur: `«FILL as they occur»`.
- Small n (~10–15 watchlist).

---

## §F Lock checklist

**Commit 1 — universe + watchlist (do first, today):**

- [ ] Bulk refresh decision made (§A); HOB count recorded.
- [ ] §A parameters frozen, incl. explicit `p0` floor decision.
- [ ] Already-moved exclusion list generated + committed as an artifact.
- [ ] §B watchlist filled + ranked, with §B-excl applied.
- [ ] §C B-reprint and B-obvious lists filled.
- [ ] Committed; SHA + UTC timestamp recorded here: `«FILL»` / `«FILL»`.

**Commit 2 — thresholds (within days, hard deadline before 2026-09-05):**

- [ ] Code power table re-run over the §A pool, window `07-16 → 08-06`, all four bars × `p0` floors.
- [ ] §D grid filled; primary bar + `p0` floor ratified by Anthony.
- [ ] Committed; SHA + UTC timestamp: `«FILL»` / `«FILL»`.

**Post-run:**

- [ ] Liveness monitor built and armed before 2026-09-05.
- [ ] Scoring scheduled for `t1` = 2026-09-05.
