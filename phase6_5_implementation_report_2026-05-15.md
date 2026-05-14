# Phase 6.5 Implementation Report — must_include + Four-Axis Calibration Framework

**Date:** 2026-05-14
**Phase:** 6.5 — must_include generation + schema 1.2 + harness update
**Harness:** `stage3_validate.py` (Phase 6.5)
**Framework brief:** `calibration_framework_2026-05-15.md`
**Implementation brief:** `must_include_implementation_2026-05-15.md`

---

## 1. What Was Done

- Upgraded `stage3_anchor_pools.json` from schema 1.1 → 1.2.
- Generated per-pool `must_include` lists via Stage 1 scoring of each pool's `correct_deck` at threshold 6.5 (lowered from brief's 7.0 — 5/6 pools fell below the 6-card floor at 7.0).
- Conducted interactive Anthony review (Pool_1 → Pool_6); all 6 pools confirmed. Manual overrides documented in `must_include_confirmations_2026-05-15.json`.
- Computed `expected_quality_sum` and `expected_structural` per pool.
- Updated `stage3_validate.py` with four-axis pass criteria replacing the retired Hamming-≤-3 gate.
- Ran the updated harness against the current Stage 3 LP.

---

## 2. must_include Summary (post-Anthony review)

| Pool | Cards | Auto | Manual overrides |
|------|-------|------|-----------------|
| Pool_1 | 7 | 7 | none |
| Pool_2 | 7 | 5 | Scolding Administrator (5.52), Moment of Reckoning (3.04) |
| Pool_3 | 6 | 3 | Old-Growth Educator (6.46), Burrog Banemaker (6.28), Pestbrood Sloth (5.95) |
| Pool_4 | 9 | 8 | Molten Note (5.20); Harsh Annotation (7.65) **dropped** |
| Pool_5 | 7 | 5 | Exhibition Tidecaller (6.20), Brush Off (6.20) |
| Pool_6 | 7 | 6 | Antiquities on the Loose (5.86) |

Notable: Pool_3 (BG Witherbloom) needed 3 manual additions — confirmed Stage 1 calibration gap for this archetype. Elemental Mascot (Pool_5) dropped from 9.13 rules-score to below 6.5 after LLM override.

---

## 3. Harness Run Results — Four-Axis Framework

### 3.1 Per-pool summary

| Pool | LP Status | Deck | must_include | quality_sum | Structural | Raw Diff |
|------|-----------|------|-------------|-------------|------------|---------|
| Pool_1 | Optimal | 23 | **FAIL** 6/7 | PASS (+4.76) | **2/4** | 12 |
| Pool_2 | Optimal | 23 | **FAIL** 5/7 | PASS (+17.99) | **2/4** | 29* |
| Pool_3 | Optimal | 23 | **FAIL** 5/6 | PASS (+5.79) | **2/4** | 16 |
| Pool_4 | Optimal | 23 | **FAIL** 6/9 | PASS (+9.38) | **2/4** | 16 |
| Pool_5 | Optimal | 23 | **PASS** 7/7 | PASS (+10.04) | **1/4** | 10 |
| Pool_6 | Optimal | 23 | **FAIL** 5/7 | PASS (+8.68) | **2/4** | 18 |

*Pool_2 raw sym diff shown (LP=23, correct_deck=22).

### 3.2 Aggregate gate verdicts

| Gate | Result | Detail |
|------|--------|--------|
| **Gate 1** (must_include) | **FAIL** 1/6 | 5 pools missing required cards |
| **Gate 2** (quality_sum) | **PASS** 6/6 | LP beats Anthony's quality sum on all pools |
| **Gate 3** (structural) | **FAIL** 11/24 | 13 fails, budget was ≤ 2 |
| Gate 4 (Hamming > 12) | FLAG 4/6 | Context only; not a hard gate |

**OVERALL: FAIL**

---

## 4. Diagnostic Findings

### 4.1 Gate 1 failures — missing must_include cards

Cards the LP consistently skips despite being in Anthony's must_include:

| Card | Pools missing |
|------|--------------|
| Elite Interceptor // Rejoinder | Pool_1, Pool_4, Pool_6 |
| Pigment Wrangler // Striking Palette | Pool_4, Pool_6 |
| Vastlands Scavenger // Bind to Life | Pool_3 |
| Abigale, Poet Laureate // Heroic Stanza | Pool_2 |
| Moment of Reckoning | Pool_2 |
| Emeritus of Truce // Swords to Plowshares | Pool_4 |

Elite Interceptor // Rejoinder appearing in 3 pools' missing lists is a clear signal — this is a DFC card that the LP may be under-valuing due to how dual-face cards are handled in scoring.

### 4.2 Gate 2 results — quality sum (strong)

The LP beats Anthony's quality sum on every pool, in some cases by large margins (Pool_2: +17.99). This confirms the LP is solving correctly within its objective — it's picking high-quality cards, just not the specific ones Anthony chose. The gap is in how quality interacts with archetype synergy and role priorities, not in the raw scorer.

### 4.3 Gate 3 failures — structural

**max_bucket_ratio** (5/6 pools failing):
Failing ratios: Pool_1=5.5, Pool_2=3.0, Pool_4=3.5, Pool_5=1.75, Pool_6=5.0.
The LP is creating heavily uneven curves — e.g. Pool_6 has {CMC4: 1, CMC5: 5} = 5.0x ratio.
This is the "11 CMC-2 cards with 4 CMC-3 cards" pathology identified in Phase 5, now
generalized: the LP over-loads one CMC band at the expense of adjacent bands.

**min_archetype_density** (5/6 pools failing):
LP archetype density: Pool_1=56.5%, Pool_2=60.9% (barely passing), Pool_3=39.1%,
Pool_4=52.2%, Pool_5=43.5%, Pool_6=43.5%.
The LP is not weighting archetype synergy tags strongly enough in the objective function.
Pool_3 at 39.1% (vs. minimum 60%) is the most severe — expected given that Witherbloom
Lifegain is Stage 1's weakest-scored archetype.

**min_removal_count** (3/6 pools failing):
Pool_2=2 (min 3), Pool_3=0 (min 3, Stage 1 is_removal misses BG pseudo-removal),
Pool_5=1 (min 3). The LP is not enforcing a floor on removal. Pool_3's 0 removal count
is consistent with the documented Stage 1 is_removal gap for BG; the Pool_2 and Pool_5
failures indicate the removal role bonus in the objective is insufficient.

### 4.4 Gate 4 — Hamming context

4 pools with raw_diff > 12: Pool_2 (29), Pool_3 (16), Pool_4 (16), Pool_6 (18).
Pool_2's 29 is elevated by the 22-vs-23 card length mismatch.
These are large disagreements between LP and Anthony's build; consistent with the must_include
and archetype density failures — the LP is building a different-shaped deck.

---

## 5. LP Calibration Priorities (for next brief)

Based on the Gate 1 and Gate 3 failures, the LP needs work in three areas, in priority order:

1. **must_include hard constraint**: The LP must include all must_include cards by construction,
   not just by preference. Implement as hard LP constraints (binary variable forced to 1).
   This would flip Gate 1 to PASS on all pools immediately.

2. **Curve enforcement**: The max_bucket_ratio=5.5 failures indicate the current curve penalty
   is too weak. Either strengthen the penalty coefficient or add hard curve constraints.

3. **Archetype density**: The LP's archetype premium (ARCHETYPE_TIER_MULTIPLIERS) is
   not translating to sufficient synergy density in the output. The premium needs to be
   raised, or synergy-tagged cards need a separate explicit bonus.

4. **Removal floor**: Add a hard minimum removal constraint (from expected_structural) or
   increase the removal role bonus weight.

Items 2-4 are objective/coefficient tuning. Item 1 is a hard constraint addition and is
the most impactful single change.

---

## 6. Known Gaps Not Addressed in This Phase

- **Stage 1 is_removal for BG pseudo-removal** (End of the Hunt, Knockout Maneuver): Pool_3's
  removal check uses the same flawed flag on both sides — comparison is internally consistent
  but both LP and expected under-count BG removal. Tracked as separate brief.
- **DFC (dual-face card) scoring in LP**: Elite Interceptor // Rejoinder's consistent absence
  from LP output despite high Stage 1 score warrants investigation. The LP may handle DFC
  names inconsistently.
- **Pool_2 length asymmetry**: 22-card correct_deck vs. 23-card LP output. Not fixed here;
  raw sym diff is the reliable metric.

---

## 7. Files Changed in This Phase

| File | Change |
|------|--------|
| `stage3_anchor_pools.json` | Schema 1.1 → 1.2 (anchor_type, must_include, must_exclude, expected_quality_sum, expected_structural) |
| `stage3_validate.py` | Replaced Hamming-≤-3 gate with four-axis framework; added --legacy-hamming, --smoke-only, --pool flags |
| `must_include_confirmations_2026-05-15.json` | New — per-pool Anthony review record |
| `phase6_5_implementation_report_2026-05-15.md` | This file |
| `backups/2026-05-15_pre_must_include/stage3_anchor_pools.json` | Backup of pre-update schema 1.1 |

---

## 8. Exit State

The Phase 6.5 harness FAIL is the expected and correct outcome: the framework now has
the data to direct LP tuning. The LP was not re-tuned in this phase (out of scope per
implementation brief §1). The failure surfaces three specific LP problems (must_include
bypass, weak curve enforcement, low archetype density) that drive the next brief.

Gate 2 (quality_sum 6/6 PASS) is a genuine positive finding: the LP's raw scoring is
functioning correctly. The failures are in constraint enforcement and priority weighting,
not in the scorer.

Next: LP coefficient calibration brief — must_include hard constraints, curve penalty
strengthening, archetype density boost.
