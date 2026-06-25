# §5 — Post-fix verification (Stage 2 Silverquill over-fire fix)

Production `select_archetypes` / `tag_archetypes` (no monkeypatching), deterministic rules-fallback regime. Baseline = committed PRE-FIX §3 counts (`s3_premium_decomposition.json`, commit 740c564).


## 5/6 pick table (post-fix)

| Pool | Expected | #1 pick | viab | result |
|---|---|---|---|---|
| Pool_1 | BW Silverquill | BW+G Silverquill | 9.86 | HIT |
| Pool_2 | BW Silverquill | BW+R Silverquill | 8.21 | HIT |
| Pool_3 | BG Witherbloom | RW+U Lorehold | 8.63 | miss (flagged: Pool_3 out-of-scope) |
| Pool_4 | RW Lorehold | RW+U Lorehold | 9.26 | HIT |
| Pool_5 | RU Prismari | RU+W Prismari | 9.50 | HIT |
| Pool_6 | RW Lorehold | RW+B Lorehold | 9.11 | HIT |

**5/6** expected-archetype match (was 3/6). Held: Pool_1/2/4. Fixed: Pool_5/6. Lone miss: Pool_3 (flagged, out of scope).


## No-collateral-regression: per-engine tag counts (baseline → post-fix)

| Pool | Lorehold | Prismari | Quandrix | Silverquill | Witherbloom |
|---|---|---|---|---|---|
| Pool_1 | 17 | 8 | 5 | 20 | 9 |
| Pool_2 | 9 | 8 | 2 | 21 | 9 |
| Pool_3 | 9 | 7 | 6 | 20→1 | 10 |
| Pool_4 | 17 | 10 | 8 | 25 | 10 |
| Pool_5 | 17 | 13 | 6 | 21 | 11 |
| Pool_6 | 17 | 6 | 7 | 23→1 | 12 |

**Only Silverquill changes, and only on the L1-gated low-payoff pools (Pool_3, Pool_6).** Lorehold/Prismari/Quandrix/Witherbloom are identical to baseline on all 6 pools; Silverquill is unchanged on Pool_1/2/4/5.


Other-engine regressions detected: NONE
