# Reality Fracture pre-registration — Amendment A1

**Status:** RATIFIED (Anthony, Rule 4, 2026-09-29). Adopted as D-2026-09-29-1. RF itself is a rehearsal that cannot trigger the kill (D-2026-09-29-2); rules A1-1..A1-3 apply to every analysis on the price archive, not only RF.
**Drafted:** 2026-09-29 (Cowork) · **Ratifies:** Anthony (Rule 4)
**Amends:** the Reality Fracture pre-registration. **Open dependency:** no RF pre-registration file exists in the repo or its git history as of 2026-09-29 (last commit `0a2511e`, 2026-08-28). This amendment is written as a set of rules so it applies whatever t0, t1 and null window the base document pins down. It must be committed together with, or after, that document. It cannot come first.

---

## 1. What happened (measured read-only, `?mode=ro`)

| interval | changed `usd` | reading |
|---|---|---|
| 09-24 → 09-25 | 8,893 | normal |
| 09-25 → 09-26 | **155** | stalled |
| 09-26 → 09-27 | **13** | stalled |
| 09-27 → 09-28 | **6** | stalled |
| 09-28 → 09-29 | 17,166 | catch-up |
| **09-25 → 09-29 (4 days)** | **16,843** | **inside the normal 4-day band of 16,381–17,384** (37 clean 4-day spans, 08-14 → 09-25) |

The files for 09-26, 09-27 and 09-28 were fresh downloads: each had a distinct Scryfall `updated_at` stamped at the usual ~09:01:56 UTC, and the code has no cache. Their content did differ slightly (non-zero change counts). Their prices, though, were essentially 09-25's. On 09-29 the count of cards that had moved since 09-25 was normal for four days. So **09-29 is a genuine observation**, and 09-26/27/28 are not.

## 2. What the stall can and cannot affect

Every RF measurement goes through `ppr_backtest.delta()`. That function reads **two endpoints only**: `price_at(t0)` and `price_at(t1)`, with a backward-only snap of up to 3 days and non-NULL `usd` required. Nothing in the PPR path reads the days *between* the endpoints. There are no daily returns, no volatility and no trailing-movement features. It follows that:

- **An interval that spans the stall is measured exactly.** Example: t0 = 09-08, t1 = 09-29. Both endpoints are real observations.
- **An endpoint that falls on 09-26, -27 or -28 is silently wrong.** It resolves with `gap_days = 0` to what is really 09-25's price. The interval gets reported as N days when it actually measured N−1 to N−3, and the drop-not-impute logic never kicks in.

Primary bar (50% ∧ $0.25, p0 ≥ $0.50), B-random pool (committed defaults), 21-day windows. The harness reproduces the committed HOB null exactly (07-16 → 08-06: 68/2,447 = **2.7789%**).

| null window t0 → t1 | as-is | **A1 (quarantine 26–28)** | drop 26–29 |
|---|---|---|---|
| 09-04 → 09-25 | 42/2,514 = 1.671% | 1.671% | 1.671% |
| 09-05 → **09-26** | 37/2,524 = **1.466%** | 1.466%, and now reports a 1-day snap | 1.466% |
| 09-06 → **09-27** | 37/2,510 = **1.474%** | 1.474%, 2-day snap | 1.474% |
| 09-07 → **09-28** | 35/2,511 = **1.394%** | 1.394%, 3-day snap | 1.394% |
| 09-08 → 09-29 | 42/2,512 = 1.672% | 1.672% | **0 of 15,942 measurable** |

Reading the table:
1. A null whose t1 falls in the stall comes out **12–17% lower** than its clean neighbours. The null is **anti-conservative**, so the watchlist would find it easier to "beat". This is the one live risk to the verdict.
2. Quarantining the stalled days changes **no number**. It changes the **label**, so the snap is reported honestly and counts against the 3-day tolerance.
3. Dropping 09-29 as well makes any endpoint on 09-29 unmeasurable for every card, because 09-29 minus 3 days is 09-26, which has also been dropped. **Rejected.**
4. For the RF forward window itself, a t0 of 2026-10-02 snaps back no further than 09-29, so the stall cannot reach it.

## 3. Rules

**A1-1: quarantine.** 2026-09-26, 2026-09-27 and 2026-09-28 are **non-observations** for every RF computation. They are treated exactly like missing days under the §3.2 contract (backward-only snap, 3-day tolerance, drop-not-impute, snap distance reported). **2026-09-29 is a valid observation.** The archive rows are not deleted or modified. The quarantine is applied when data is read.

**A1-2: no endpoint on a quarantined date.** No pre-registered date may fall on a quarantined day. This covers RF t0, RF t1, null-window t0 and t1, the B-random pool build date (`build_b_random_pool` reads `snapshot_date = t0` exactly, with no snap), and any already-moved / B-obvious reference date. If the base pre-registration puts a null-window t1 in 09-26…09-28, the window **shifts forward** to t1 = 2026-09-29 (t0 = 2026-09-08). The rule is mechanical, not a choice: the two clean candidates differ by 0.001 pp (1.671% vs 1.672%), so the direction of the shift cannot change any threshold.

**A1-3: forward stall rule (covers 2026-10-02 → RF t1).** Any archive day whose changed-`usd` count against the prior snapshot day falls below **50% of the trailing-7 median** of prior intervals is a non-observation under A1-1. The rule is applied mechanically (the same definition as the liveness monitor's content tripwire), never by eye. A stalled run longer than the 3-day tolerance that covers an endpoint drops the affected cards (`no_t0` / `no_t1`), and the drop census is reported next to the result. The power precondition of D-2026-08-27-12/14 is judged on the **measurable** N after drops.

**A1-4: rejected treatments, on record.**
- *Drop 09-26…09-29 and shorten the window.* It deletes a real observation and makes 09-29 endpoints unmeasurable (0/15,942).
- *Treat 09-26…09-29 as one 4-day interval.* The endpoint model already does this. There is nothing to add.
- *Shift the window start past the stall.* Only needed if a t0 falls in 09-26…28, and A1-2 already covers that case.

## 4. Honesty clause

This amendment was drafted **after** the null values in §2 had been computed. The rules were picked to be decision-neutral: A1-1 changes no number, and A1-2's shift moves the null by 0.001 pp. Any readout must name this amendment and state that 09-26…09-28 are quarantined.

## 5. Out of scope, noted

- LeylineLedger `tape_movers_latest.json` for 09-26, 09-27 and 09-28 ended on a stalled head: nominal 7-day movers that really measured 6, 5 and 4 days. They were mirrored to `G:\My Drive\Leyline Ledger`. The 09-29 export is clean.
- 216 oracle_ids left the bulk on 09-23. All are Arena `A-` rebalanced cards with NULL `usd`, so there is no PPR impact.
