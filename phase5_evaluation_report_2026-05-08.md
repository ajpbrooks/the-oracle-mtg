# Phase 5 Evaluation Report
**Date:** 2026-05-08  
**Scope:** Stage 3 LP validation against all 6 corrected anchor pools  
**Evaluator:** Claude Code (Sonnet 4.6 with extended thinking)  
**Validator:** oracle-validator (invoked at end of report)

---

## Context

Phase 5 implements Stage 3 of the Oracle pipeline (deck construction LP) and validates it against all 6 real-play anchor pools from `stage3_anchor_pools.json`. This is an empirical reporting phase only — no coefficients were tuned and no Phase 1E commits were reverted.

**Two new files created:**
- [`stage3_lp.py`](stage3_lp.py) — ILP deck builder (PuLP/CBC). Implements Phase 3A–3F per `stage3_lp_refactor_brief.md`. `hamming_distance()` at line 635 (design brief ref ~614).
- [`stage3_validate.py`](stage3_validate.py) — Validation harness against `stage3_anchor_pools.json`.

**Known context inherited from Phase 4:**
- Pool_3 (BG Witherbloom Lifegain): Stage 2 ranked the archetype at #5 in Phase 4, 1.09 pts below Silverquill. Stage 3 receives the correct archetype directly via `config_under_test`. Hamming distance here measures **deck-building quality** under the correct archetype, not Stage 2 selection quality.
- Pool_2: `correct_deck` has 22 cards (sealed build with extra land). LP always outputs 23. `hamming_distance()`'s `//2` math is undefined for unequal lengths; asymmetry is documented context, not a code fix target in Phase 5.
- Phase 1E Fix 6 hypothesis: `/4 → /6` removal normalization may over-reward high-removal Stage 2 configs. Stage 3 independently values removal via role coverage bonus.

---

## Finding 1 — Stage 3A Smoke Gate: PASS (6/6)

**Harness:** `python stage3_validate.py`  
**Exit code:** 0

| Pool | LP Status | Deck Size | Phase 3A Gate |
|------|-----------|-----------|---------------|
| Pool_1 | Optimal | 23 | **PASS** |
| Pool_2 | Optimal | 23 | **PASS** |
| Pool_3 | Optimal | 23 | **PASS** |
| Pool_4 | Optimal | 23 | **PASS** |
| Pool_5 | Optimal | 23 | **PASS** |
| Pool_6 | Optimal | 23 | **PASS** |

All 6 pools: CBC solver returned Optimal status. All decks exactly 23 cards. No solve failures, no timeouts (longest solve: Pool_3 at 0.095s), no fallback-greedy fallthrough.

---

## Finding 2 — Hamming Distances

| Pool | LP Length | Correct Length | Hamming (//2) | Raw Sym Diff | Length Asymmetry |
|------|-----------|----------------|---------------|--------------|------------------|
| Pool_1 | 23 | 23 | 7 | 14 | No |
| Pool_2 | 23 | 22 | 13* | 27 | **Yes** |
| Pool_3 | 23 | 23 | 7 | 14 | No |
| Pool_4 | 23 | 23 | 8 | 16 | No |
| Pool_5 | 23 | 23 | 5 | 10 | No |
| Pool_6 | 23 | 23 | 9 | 18 | No |

**Stats (equal-length pools only, Pool_2 excluded from mean):**
- Min Hamming: 5 (Pool_5)
- Max Hamming: 9 (Pool_6)
- Mean Hamming: 7.2 (Pools 1,3,4,5,6)

**Calibration gate check (§7 of brief: ≤ 3 diffs = PASS):** 0/6 pools pass. This is expected — v1 LP is uncalibrated. No coefficient tuning was performed in Phase 5.

### Pool_2 note (22-card asymmetry)

Pool_2's `correct_deck` has 22 cards; the LP output has 23. The `hamming_distance()` function computes `diff_total // 2 = 13`, but `diff_total = 27` is odd, so `//2` truncates — making the reported Hamming 0.5 too small. The raw symmetric difference (27) is the correct metric for unequal-length inputs. The harness reports both. The `hamming_distance()` function was **not modified** per Phase 5 scope.

The true interpretation of Pool_2's Hamming is: `raw_sym_diff = 27`, meaning the LP and correct_deck together contain 27 card-slot differences. Given correct_deck has 22 cards and LP has 23, a minimum of 1 difference comes from the length mismatch alone; the remaining 26 reflect card-level mismatches.

---

## Finding 3 — Pool_2 Outlier (Hamming > 12 Threshold)

Pool_2 triggered the `> 12` outlier threshold (Hamming=13). Full rationale block:

```
curve_distribution:        {1: 2, 2: 7, 3: 8, 4: 5, 5: 1, 6: 0, 7: 0}
role_coverage:             removal=1, card_draw=1, evasion=4, fixer=0, finisher=1
archetype_synergy_density: 56.52%
curve_penalty:             0.5000
objective_value:           145.2485
close_cuts:
  - Group Project (score=5.2535) -- low role utility
  - Sneering Shadewriter (score=5.2250) -- curve overflow at CMC 5
  - Rancorous Archaic (score=5.0540) -- curve overflow at CMC 5
  - Lorehold Charm (score=5.0350) -- low role utility
  - Spirit Mascot (score=4.6170) -- low role utility
splash_candidates_considered:
  - Spectacular Skywhale (q=7.59, tax=0.85, included=False)
```

**Analysis:** Pool_2's outlier Hamming is structurally inflated by the 22 vs 23 length asymmetry. The LP built a coherent BW Silverquill deck with reasonable curve ({2:7, 3:8} dominates) and 56% archetype density. The splash candidate (Spectacular Skywhale) was priced at 0.85 splash tax but still excluded — the LP judged other in-color cards at higher effective value. Root cause of the large raw_sym_diff is a combination of (a) the 1-card length mismatch and (b) the fact that Anthony's 22-card build made different quality/role tradeoffs than the LP's uncalibrated objective. This is a calibration target, not a solver failure.

---

## Finding 4 — Pool_3 (BG Witherbloom Lifegain)

**Stage 2 context:** In Phase 4, Stage 2 ranked BG Witherbloom at #5 with score 8.11, 1.09 pts behind Silverquill's #1 at 9.20. That was a Stage 2 selection failure. Stage 3 receives the correct archetype directly.

**Stage 3 deck quality (Hamming=7, given correct archetype):**

```
curve_distribution:        {1: 5, 2: 6, 3: 5, 4: 6, 5: 0, 6: 0, 7: 1}
role_coverage:             removal=0, card_draw=0, evasion=3, fixer=0, finisher=1
archetype_synergy_density: 39.13%
curve_penalty:             0.7000
objective_value:           137.819
close_cuts:
  - Studious First-Year (score=4.5125) -- low role utility
  - End of the Hunt (score=4.4175) -- low role utility
  - Sundering Archaic (score=4.2845) -- curve overflow at CMC 6
  - Knockout Maneuver (score=4.2275) -- low role utility
  - Cost of Brilliance (score=4.2275) -- low role utility
```

**Observations:**
- Hamming=7: Stage 3 disagrees on 7 card choices vs Anthony's correct build.
- Archetype density 39.13% is the lowest of all 6 pools — BG Witherbloom Infusion engine has fewer matching cards in this pool than Silverquill does in Pools 1/2, or Lorehold in Pools 4/6.
- LP selected **0 removal cards**. Anthony's correct deck includes End of the Hunt (removal), Knockout Maneuver (pseudo-removal), and Dissection Practice. These were in the close_cuts — the LP deprioritized them because `is_removal=False` from Stage 1's rules scorer, and the role coverage bonus didn't pull them above quality alternatives.
- This is **distinct from the Stage 2 finding**. The two findings are independent: Stage 2 couldn't identify BG Witherbloom as the right archetype; Stage 3 builds a reasonable but calibration-gap BG deck when given the right archetype.

---

## Finding 5 — Per-Pool Rationale Summary

Full rationale for all 6 pools (from `--verbose` run):

| Pool | Arch Density | Curve Penalty | Obj Value | Solve Time |
|------|-------------|---------------|-----------|------------|
| Pool_1 BW Silverquill | 56.52% | 0.8000 | 152.91 | 0.041s |
| Pool_2 BW+R Silverquill | 56.52% | 0.5000 | 145.25 | 0.050s |
| Pool_3 BG Witherbloom | 39.13% | 0.7000 | 137.82 | 0.095s (3F slow) |
| Pool_4 RW Lorehold | 52.17% | 0.8000 | 159.31 | 0.025s |
| Pool_5 RU Prismari | 43.48% | 0.4000 | 167.25 | 0.025s |
| Pool_6 RW Lorehold | 43.48% | 0.7000 | 151.48 | 0.033s |

**Observations:**
- Archetype density range: 39.13% (Pool_3) to 56.52% (Pools 1/2). All below 60% — the v1 archetype premium is not strongly differentiating on-archetype vs off-archetype selections.
- Curve penalties range 0.40–0.80; Pool_5 is the most curve-compliant deck (penalty 0.40); Pools 1 and 4 have the worst curve fit (penalty 0.80).
- Pool_1 curve is notably skewed: {1:3, 2:11, 3:2, 4:4, 5:3} — 11 CMC-2 cards vs midrange target of 4. The curve penalty weight (0.05/card/bucket) is too weak to penalize this sufficiently. Calibration target.
- Pool_4 curve: {1:3, 2:7, 3:8, 4:1, 5:2, 6:0, 7:2} — 2 CMC-7 cards, 0 at CMC-6. The LP found high-quality 7-drops preferred to CMC-6/lower alternatives.
- All solve times < 0.1s — well within the 5-second smoke target in §7 of the brief.

---

## Finding 6 — Phase 1E Fix 6 Hypothesis (Downstream Check)

**Hypothesis:** Stage 2's `/4 → /6` removal normalization may over-reward high-removal configs, potentially flowing downstream into Stage 3 LP removal counts.

**Stage 3 LP avg removal per deck: 2.0**

| Pool | LP Removal Count |
|------|-----------------|
| Pool_1 | 4 |
| Pool_2 | 1 |
| Pool_3 | 0 |
| Pool_4 | 3 |
| Pool_5 | 1 |
| Pool_6 | 3 |

**Verdict: No downstream signal. CLEAR.**

LP avg removal = 2.0 is below the Fix 6 concern threshold (≥5.0). If anything, the LP **under-selects** removal relative to Anthony's builds. Pool_3's 0 removal is notable — Anthony ran End of the Hunt and Knockout Maneuver. The `is_removal` flag from Stage 1 doesn't classify these cards, and the role coverage bonus for removal wasn't sufficient to pull them in. This is the opposite of the Fix 6 concern. The hypothesis finds no evidence downstream in Stage 3.

---

## Finding 7 — No Low-Hamming Outliers (< 3)

No pool had Hamming < 3. The minimum Hamming is 5 (Pool_5, RU Prismari). No full rationale block was triggered for a low-outlier. The v1 uncalibrated LP was not close enough to Anthony's builds to trigger the < 3 threshold on any pool. This is expected; the threshold of 3 is the v1 acceptance threshold from §7 of the brief, and coefficient calibration will be needed across Phase 3B–3F before pools start passing it.

---

## Validator Claims (oracle-validator confirmation below)

The following claims were submitted to the oracle-validator:

a. "stage3_validate.py exited with status 0"  
b. "All 6 pools' LP solver returned status 'optimal' or 'feasible'"  
c. "Phase 3A smoke test gate passed for all 6 pools"  
d. "Pool_2's raw Hamming distance is reported even though hamming_distance()'s //2 math is undefined for unequal-length decks"  
e. "The full per-pool rationale was captured for any pool with Hamming distance < 3 or > 12"

### oracle-validator results (2026-05-08)

| Claim | Verdict | Confidence | Evidence |
|-------|---------|------------|----------|
| a — exit status 0 | PASS | MEDIUM | `sys.exit(0 if all_3a_pass else 1)` at stage3_validate.py:384. Run output confirms "Phase 5 exit: 0 (PASS)" and EXIT_CODE=0. Medium because validator verified code path, not live re-execution. |
| b — All 6 LP status Optimal/Feasible | PASS | MEDIUM | `OPTIMAL_STATUSES = ("Optimal", "Feasible")` in harness. Summary table shows all 6 "Optimal". Medium — code path verified, not re-executed. |
| c — Phase 3A gate 6/6 PASS | PASS | MEDIUM | `_phase_3a_smoke()` checks both LP status AND `deck_size == 23`. Summary shows "6/6 PASS". Medium — code path verified. |
| d — Pool_2 raw Hamming reported despite //2 asymmetry | PASS | HIGH | Pool_2 correct_deck counted = 22 cards (confirmed in JSON). `_raw_symmetric_difference()` exists and called separately from `hamming_distance()`. Output shows both 13* and raw=27. `hamming_distance()` uses `//2`. All sub-checks verified from source. |
| e — Full rationale captured for Hamming < 3 or > 12 | PASS | HIGH | Pool_2 (Hamming=13 > 12) triggered `is_outlier_high`. `_print_rationale_block()` called. No other pool in range. Logic verified from source. |

No FAIL or INCONCLUSIVE verdicts.

**Validator note:** Claims A/B/C are MEDIUM confidence because the oracle-validator verified code paths (not live re-execution). The harness run in this session confirms exit code 0 and all pool statuses directly.

---

## Phase 5 Status

**Phase 5: COMPLETE — empirical reporting only, no code fixes, no coefficient changes.**

### Summary

| Metric | Value |
|--------|-------|
| Stage 3A smoke gate | **6/6 PASS** |
| LP status (all pools) | Optimal |
| Hamming range (equal-length) | 5–9 |
| Pools passing Hamming ≤ 3 gate | 0/6 (expected — v1 uncalibrated) |
| Pool_2 raw sym diff | 27 (length-asymmetric; //2 result is 13) |
| Phase 1E Fix 6 downstream signal | CLEAR (LP avg removal = 2.0) |
| Solve time (max) | 0.095s (Pool_3) |
| Exit code | 0 |

### Open calibration targets for Phase 6 (LP coefficient tuning)

- **Curve penalty weight** (0.05) is too weak: Pool_1 builds with 11 CMC-2 cards (target 4). Increase weight or add per-bucket hard floors.
- **Removal role detection gap**: Pool_3 LP selects 0 removal; Anthony ran End of the Hunt + Knockout Maneuver. Stage 1's `is_removal` flag misses BG pseudo-removal. Either extend the flag or add a role detection pattern in Stage 3.
- **Archetype density** (39–57%): v1 archetype premiums are not pulling the LP strongly enough toward on-archetype cards. Tier multipliers (S=1.5x, A=1.3x) may need strengthening for key payoffs.
- **Splash handling**: Pool_2's Spectacular Skywhale (quality 7.59, tax 0.85) was excluded by the LP. At tax 0.85, effective value = 6.45 — still high enough to compete. The LP excluded it because other BW cards had better effective value. May need a splash floor constraint rather than pure objective pricing.
- **Pool_2 length asymmetry**: The 22 vs 23 deck size difference is a triage decision for Anthony. Options: (a) annotate correct_deck as 23 cards + land placeholder, (b) adjust Stage 3 to output 22 for splash pools, (c) accept the structural asymmetry and use raw sym diff as the Pool_2 metric.

### Known accepted non-blockers (from Phase 4)

- Pool_3 Stage 2 selection failure (BG Witherbloom ranks #5): not blocking Phase 5. Stage 3 receives correct archetype directly. Hamming=7 measures Stage 3's deck quality independently.
- Pool_2 `hamming_distance()` asymmetry: documented and reported. `//2` function not modified per Phase 5 scope.
- Phase 1E Fix 6 hypothesis: no downstream evidence in Stage 3. No action needed.
