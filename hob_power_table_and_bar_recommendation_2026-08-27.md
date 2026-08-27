# HOB Pre-Reg — R2 Power Table + Go/No-Go Bar Recommendation

**Run:** 2026-08-27 · **By:** Cowork (read-only verification run) · **Feeds:** `hob_prereg_2026-08-15.md` §D (Commit 2)
**Status:** **cross-check, not the artifact of record.** R2 under the validator gate is still owed by Code. Every number here is reproducible from `price_history.sqlite`, `default-cards.json` and the committed `synergy_node_manifest.json`.

---

## 0. Defect found while running this — flag and stop

`ppr_power_table_run.py` **cannot run on the post-JSONL-migration bulk on a memory-constrained machine.** `_iter_bulk_cards` line-streams first and falls back to a whole-file `json.load`; post-migration `default-cards.json` is a **single 623 MB line**, so the line path yields zero objects and the fallback tries to allocate the whole document. It was OOM-killed. `revival_extractor._iter_bulk` shares the idiom and has the same exposure.

This is the *second* defect caused by the same migration, and it is the same class as the first: a fallback that silently does the wrong thing instead of failing loudly.

**Not fixed here** — a fix touches production code and belongs to Code with a unit test in the same commit (P-4). Suggested test: assert the iterator yields > 0 objects on a single-line array fixture, and assert peak RSS stays bounded. The workaround used for this run was a field-level regex projection over object blobs (whole pass: **3.2 s**, vs. an OOM on the current path).

**Validation that the workaround is faithful:** it recovers **193 HOB oracle_ids** (PROJECT_STATE expects ~193 unique) and a **§A pool of 15,795** at `t0` = 2026-07-16 (the committed 07-20 run recorded **15,793**). R1 reconciles **exactly**: n = **97** at 50%∧$0.25 and n = **25** at 100%∧$0.25, matching the kickoff's proxy figures.

---

## 1. The 21-day null — §A universe, 2026-07-16 → 2026-08-06 (entirely pre-prerelease)

§A = eternal-playable ∧ first paper printing ≥ 730 d ∧ `usd` < $3.00 non-NULL @ `t0` ∧ in-graph.
Pool **15,795** → paired @ `t1` **15,747** (**48 dropped for no-`t1`**, as the kickoff anticipated at the schema-restore boundary; **not imputed**).

| Bar | no floor | `p0` ≥ $0.50 | `p0` ≥ $1.00 |
|---|---|---|---|
| 25% ∧ $0.10 | **2.369%** (373) | 8.575% (210) | 9.469% (123) |
| 50% ∧ $0.25 | **0.584%** (92) | 2.777% (68) | 2.694% (35) |
| 100% ∧ $0.25 | **0.159%** (25) | 0.490% (12) | 0.462% (6) |
| 100% ∧ $0.50 | 0.108% (17) | 0.490% (12) | 0.462% (6) |
| 200% ∧ $0.25 | 0.064% (10) | 0.163% (4) | 0.308% (4) |

**The `p0`-floor inversion is confirmed and it is large** — at 100%∧$0.25 a $0.50 floor *triples* the base rate. It is mechanical, not a market fact: a joint REL∧ABS bar excludes anything too cheap to clear the ABS leg, so the unfloored pool is diluted with never-eligible cards. Consequence for curation, and it is a hard one: **a $0.12 card must more than triple to clear 50%∧$0.25. Sub-$0.50 candidates are close to unscoreable at any defensible bar** and should be excluded from the watchlist by rule, not by taste.

---

## 2. The finding that should change the plan — the second wave is not firing

Length-matched 12-day windows on the same §A pool. This is the apples-to-apples comparison the 08-15 steering session could not yet make:

| Bar | null 07-16→07-28 | live 08-15→08-27 | lift | z |
|---|---|---|---|---|
| 25% ∧ $0.10 | 1.437% (227) | 1.392% (222) | 0.97× | −0.49 |
| 50% ∧ $0.25 | 0.228% (36) | 0.320% (51) | 1.40× | **+2.43** |
| 100% ∧ $0.25 | 0.082% (13) | 0.094% (15) | 1.14× | +0.52 |
| 200% ∧ $0.25 | 0.038% (6) | 0.025% (4) | 0.66× | −0.84 |

**12 of the 21 test days are gone and the market-wide post-release wave has not arrived.** One of four cells is nominally positive at z = 2.43; across four correlated comparisons that survives no multiplicity correction. The broad-wave read from 08-15 (0.087% over 9 d vs 0.137% over the pre-HOB 21 d) is confirmed and sharpened on the correctly filtered pool.

**What this does and does not mean.** It does **not** falsify the thesis — the thesis is that a *curated watchlist* beats the base rate, not that the base rate rises. But it removes the tailwind: any signal on 09-05 must come entirely from curation quality, with no rising tide behind it. It also means a null result on 09-05 will be doubly uninformative, because we will not be able to separate "curation has no edge" from "this set produced no second wave at all."

---

## 3. The run as specified cannot return a verdict

Power at the planned **N = 15**, 21-day horizon, §A null, no floor:

| Bar | null @21d | hits needed for p<0.05 | P(zero hits) @5× | @10× | @20× |
|---|---|---|---|---|---|
| 25% ∧ $0.10 | 2.369% | 2 | 15.1% | 1.7% | 0.0% |
| 50% ∧ $0.25 | 0.584% | 2 | 64.1% | 40.5% | 15.5% |
| 100% ∧ $0.25 | 0.159% | 1 | 88.7% | 78.7% | 61.6% |
| 200% ∧ $0.25 | 0.064% | 1 | 95.3% | 90.9% | 82.6% |

**At the provisional 100%∧$0.25 bar, a watchlist with a genuine 20× edge returns zero hits 62% of the time.** The modal outcome of the 09-05 readout is a null that means nothing — and the standing temptation will be to read it as a falsification, which it would not be.

Note the trap in the "hits needed" column: bars where a *single* hit is significant look attractive and are the worst choice, because you will almost never get that hit even when the effect is real.

Watchlist size for **80% power**:

| Bar | 5× lift | 10× lift | 20× lift |
|---|---|---|---|
| 25% ∧ $0.10 | N=13 | N=6 | N=3 |
| 50% ∧ $0.25 | N=55 | N=27 | N=13 |
| 100% ∧ $0.25 | N=202 | N=101 | N=50 |
| 200% ∧ $0.25 | N=507 | N=253 | N=126 |

---

## 4. Recommendation — raise N, don't lower the bar

The instinct is to drop to 25%∧$0.10 because it is the only bar with resolution at N=15. **Resist it.** A card moving $0.40 → $0.50 clears 25%∧$0.10 and is economically meaningless; buying a statistically clean result by measuring something nobody would trade on is how a project fools itself. The bar that can be measured at N=15 is not the bar that matters.

The binding constraint is **N**, and N is cheap: Section C generation is mechanical (`hob_section_c_candidates_2026-08-27.md` already yields 93 filtered candidates from a 15,924-card §D pool). Curating 40–55 is a different exercise from agonising over 15 — it is culling, not divination, and it is the exercise the worksheet's own division of labour was designed for.

**Proposed §D re-spec for Commit 2:**

| | Bar | N | Role |
|---|---|---|---|
| **Primary** | **50% ∧ $0.25**, `p0` ≥ $0.50 | **N ≈ 50** | The verdict bar. 80% power at ~5× lift. Economically non-trivial. |
| Secondary | 25% ∧ $0.10 | same list | High-resolution directional readout. Reported, never the verdict. |
| Descriptive | 100% ∧ $0.25 | same list | The economically meaningful bar. **Pre-register it as underpowered and report it descriptively only** — no verdict attaches either way. |

**Selection rules to add to §B (all mechanical, all enforceable):** `p0` ≥ $0.50 (§1); Modern/Pioneer-legal preferred over Commander-only (isolates mechanical signal from licensed-set collector demand); single-hook preferred over multi-hook (the hub trap the revival extractor's earned negative already established).

**Honesty clause, updated and travelling with every readout:** this was already a weaker test than designed (second wave only, first wave contaminated). It is now weaker still — 12 of 21 days elapsed with no market-wide wave, and the watchlist will have been assembled with 12 days of post-`t0` movement visible. **HOB is not kill-eligible and cannot produce a verdict in either direction. Reality Fracture (Oct 2) is the decisive run**, and the single most valuable output of the HOB exercise is a *correctly powered protocol* to run on it.

---

## 5. What Code still owes (unchanged, gate-required)

R1 exclusion artifact · R2 power table · R3 B-reprint list via `min(released_at)` over paper printings · R4 liveness monitor. Everything above is a Cowork cross-check that reconciles with the kickoff's proxy figures; none of it is committed evidence under the validator gate.

**Added to the queue by this run:** the `_iter_bulk_cards` OOM defect (§0), with a unit test in the same commit.
