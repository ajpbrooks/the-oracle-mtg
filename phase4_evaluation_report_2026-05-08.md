# Phase 4 Evaluation Report
**Date:** 2026-05-08  
**Scope:** Stage 2 re-evaluation against corrected 6-pool anchor set (Phase 3 output)  
**Evaluator:** Claude Code (Sonnet 4.6 with extended thinking)  
**Validator:** oracle-validator (invoked at end of report)

---

## Finding 1 — Hardcoded Pool ID Audit

Grep scope: `--include="*.py" --include="*.md"`, pattern `Pool_[1-6]`.

**Active code files with Pool ID references:**

| File | Reference | Semantic validity |
|------|-----------|-------------------|
| `stage2_holdout_test.py:78,80` | `Pool_2` (splash signal test) | ✅ Still correct — Pool_2 is still the BW+R splash pool |
| `_diag_pool2.py:8` | `Pool_2` | ✅ Still correct |

**Legacy/archived files (expected, no action needed):**

| File | References |
|------|-----------|
| `legacy/diag_2026-05-pre-rebuild/_build_anchor_pools.py:9,10,12,13,14,92,103,117,129,140` | Old Pool_1..Pool_5 with pre-rebuild semantics |
| `legacy/diag_2026-05-pre-rebuild/_diag_pool5.py:9` | Old Pool_5 (was BW Silverquill; was investigating mislabel) |

**Documentation files (historical context, not executable):** `anchor_rebuild_brief_2026-05-08.md`, `anchor_rebuild_inspection_2026-05-08.md`, `COWORK_SESSION_HANDOFF.md`, `oracle-project-SKILL.md` — all reference old pool IDs in historical/explanatory context only.

**Conclusion:** No active code files have Pool ID references with stale semantics. Pool_5's semantic change (BW Silverquill → UR Prismari Opus in the new anchor set) required no code changes — the JSON was the only artifact that held the old mapping. No fixes needed for this finding.

---

## Finding 2 — Stage 2 Pass Rate Against Corrected Anchors

**Harness:** `stage2_holdout_test.py` (verbose mode)  
**Anchor source:** `stage2_anchor_pools.json` (Phase 3 rebuild, 6 real sealed pools)  
**Environment note:** `ANTHROPIC_API_KEY` not set — LLM overrides fell back to rules engine scores. See splash finding below.

### Holdout results (5/6 = 83%)

| Pool | Expected | Ranked | Status |
|------|----------|--------|--------|
| Pool_1 | B/W SOS Silverquill Repartee | **#1** | ✅ PASS |
| Pool_2 | B/W + R splash SOS Silverquill Repartee | **#1** | ✅ PASS |
| Pool_3 | B/G SOS Witherbloom Lifegain | **NOT IN TOP 3** (#5 with corrected name check — see Finding 3) | ❌ FAIL |
| Pool_4 | R/W SOS Lorehold Flashback | **#1** | ✅ PASS |
| Pool_5 | R/U SOS Prismari Opus | **#2** | ✅ PASS |
| Pool_6 | R/W SOS Lorehold Flashback | **#2** | ✅ PASS |

**Overall: 5/6 (83%) — STATUS: PASS (threshold ≥80%)**

### Splash signal test (PARTIAL — not counted in 80% threshold)

Pool_2 splash signal: Fields of Strife correctly identified ✅. Splash *card*: Spectacular Skywhale (7.59) selected instead of expected Molten-Core Maestro (7.17). Both have 1 pip in R; Skywhale wins on score without LLM override. Root cause: same as pre-rebuild (Stage 1 LLM gap for Maestro), not a regression from Phase 3.

### Comparison to prior "4/5 PASS" claim

The pre-rebuild "4/5 PASS" was measured against:
- Pool_1: synthetic UR Prismari Opus (not from Anthony's history)
- Pool_3: 41-card RW Lorehold *deck* (not a sealed pool)
- Pool_4: 42-card BG Witherbloom *deck* (not a sealed pool)

A 40-card deck is maximally synergy-dense — it contains only the archetype's best cards with no off-archetype dilution. Identifying the archetype from a deck is structurally easier than from an 80-card sealed pool. The prior "PASS" for the Witherbloom anchor was against a 42-card deck; Phase 4's "FAIL" for Pool_3 is against a real 80-card sealed pool. These are not comparable measurements. **The prior 4/5 claim has no reliability as a calibration signal.**

---

## Finding 3 — Archetype Name Mismatches

**Single confirmed mismatch:**

| Anchor pool | Anchor `expected_archetype` | Tagger can emit | Match? |
|-------------|----------------------------|-----------------|--------|
| Pool_3 | `"SOS Witherbloom Lifegain"` | `"SOS Witherbloom Infusion"` | ❌ NO |

The Stage 2 tagger's `SOS_ENGINES` dict (`stage2_archetype_selector.py:193-199`) contains exactly these keys:
```
"SOS Lorehold Flashback"
"SOS Prismari Opus"
"SOS Quandrix Increment"
"SOS Silverquill Repartee"
"SOS Witherbloom Infusion"
"goodstuff"
```

`"SOS Witherbloom Lifegain"` is not a valid tagger output. The `_archetype_match()` check in `stage2_holdout_test.py:51-52` is an exact string comparison, so Pool_3 can **never** pass as currently written regardless of scoring.

**However, the name mismatch is secondary for Pool_3.** Expanding to top_n=10 shows BG Witherbloom Infusion ranks **#5** (score=8.11 as `B/G+W | SOS Witherbloom Infusion`), not in the top 2 required for PASS. Even if both sides used "SOS Witherbloom Infusion", Pool_3 would still fail.

**No other name mismatches in active anchor set.** The `"SOS Quandrix Increment"` vs potential future `"SOS Quandrix Mutate"` or `"SOS Quandrix Incremental"` names are latent issues for when a Quandrix anchor is added, but no current pool exercises that path.

---

## Finding 4 — Silverquill Over-Firing Evidence

### Auto-proposal during Phase 3 rebuild (definitive confirmation)

`archetype_confirmations_2026-05-08.json` shows the Stage 2 tagger proposed **"SOS Silverquill Repartee" for all 6 pools**:

| Pool | Proposed | Confirmed | Method |
|------|----------|-----------|--------|
| Pool_1 | SOS Silverquill Repartee | SOS Silverquill Repartee | accepted |
| Pool_2 | SOS Silverquill Repartee | SOS Silverquill Repartee | accepted |
| Pool_3 | SOS Silverquill Repartee | **SOS Witherbloom Lifegain** | **overridden** |
| Pool_4 | SOS Silverquill Repartee | **SOS Lorehold Flashback** | **overridden** |
| Pool_5 | SOS Silverquill Repartee | **SOS Prismari Opus** | **overridden** |
| Pool_6 | SOS Silverquill Repartee | **SOS Lorehold Flashback** | **overridden** |

Tagger correctly proposed the right archetype in 2/6 pools (33%). 4/6 required Anthony override.

### Phase 4 holdout ranking breakdown

For each pool: what did Stage 2 rank #1, #2, #3, and was the expected archetype in the top 3?

**Pool_1 (BW Silverquill — PASS)**
```
#1  B/W+G  SOS Silverquill Repartee  score=9.67  arch_cards=15  ← CORRECT
#2  R/W+B  SOS Lorehold Flashback    score=8.75  arch_cards=16
#3  B/G+W  SOS Silverquill Repartee  score=8.33  arch_cards=15
Expected archetype in top 3: YES (#1)
```

**Pool_2 (BW+R Silverquill — PASS)**
```
#1  B/W+R  SOS Silverquill Repartee  score=8.23  arch_cards=16  ← CORRECT
#2  R/U    SOS Prismari Opus          score=8.10  arch_cards=7
#3  R/W+U  SOS Lorehold Flashback    score=7.95  arch_cards=10
Expected archetype in top 3: YES (#1)
```

**Pool_3 (BG Witherbloom Lifegain — FAIL)**
```
#1  B/W+R  SOS Silverquill Repartee  score=9.20  arch_cards=14  ← WRONG
#2  R/W+U  SOS Lorehold Flashback    score=8.63  arch_cards=9
#3  B/R+W  SOS Silverquill Repartee  score=8.38  arch_cards=14
...
#5  B/G+W  SOS Witherbloom Infusion  score=8.11  arch_cards=10  (name mismatch aside)
Expected archetype in top 3: NO (ranks #5; name mismatch also prevents match)
```

**Pool_4 (RW Lorehold — PASS)**
```
#1  R/W+U  SOS Lorehold Flashback    score=9.26  arch_cards=15  ← CORRECT
#2  B/W+R  SOS Silverquill Repartee  score=9.14  arch_cards=23  ← Silverquill over-fire
#3  G/W+B  SOS Silverquill Repartee  score=8.43  arch_cards=22
Expected archetype in top 3: YES (#1) — Lorehold wins, but Silverquill is unusually strong at #2 (23 arch_cards)
```

**Pool_5 (RU Prismari — PASS)**
```
#1  B/W+R  SOS Silverquill Repartee  score=9.51  arch_cards=14  ← WRONG (over-fire)
#2  R/U+W  SOS Prismari Opus          score=9.50  arch_cards=13  ← CORRECT (0.01 behind)
#3  R/W+B  SOS Lorehold Flashback    score=8.98  arch_cards=12
Expected archetype in top 3: YES (#2) — margin between #1 and #2 is 0.01 points
```

**Pool_6 (RW Lorehold — PASS)**
```
#1  B/W+R  SOS Silverquill Repartee  score=9.25  arch_cards=19  ← WRONG (over-fire)
#2  R/W+B  SOS Lorehold Flashback    score=9.07  arch_cards=15  ← CORRECT
#3  B/R+W  SOS Silverquill Repartee  score=8.29  arch_cards=19
Expected archetype in top 3: YES (#2)
```

### Summary

- Silverquill ranked **#1 in 5/6 pools** (all except Pool_4)
- Silverquill was the **wrong** answer in 3 of those 5 cases (Pool_3, Pool_5, Pool_6)
- In Pool_5, Prismari Opus passes at #2 by a margin of 0.01 points — this is calibration fragility, not robustness
- Pool_3 fails entirely: BG Witherbloom ranks #5, 1.09 points below Silverquill's #1

---

## Finding 5 — Phase 1E Hypothesis

Commits 065a81e, 27dfd79, ba95e11 adjusted Stage 2 coefficients partially in response to what was then called "Pool 5's low synergy density." That Pool_5 was a mislabeled BW pool, not UR Prismari. The calibration response solved a phantom problem.

Evidence from the module docstring's own calibration record:
- **Fix 5:** "Splash quality threshold lowered to 6.0 (Stage 1 LLM gap workaround)" — was responding to what looked like Stage 1 underscoring Opus cards, when the actual cause was wrong pool identity
- **Fix 6:** "Removal normalization changed from /4 to /6 so 6-removal configs earn full credit over 4-removal configs (critical for Pool 2 BW Silverquill)" — explicitly tuned to benefit BW Silverquill high-removal builds

Phase 4 evidence that Fix 6 may be over-rewarding Silverquill generally:
- Pool_3 BW Silverquill config: `removal=6` → earns full credit under /6 normalization
- Pool_3 BG Witherbloom config: `arch_cards=10` vs BW's `arch_cards=14` — the Silverquill engine tags more cards in this BG pool
- Pool_5 BW Silverquill scores 9.51 vs UR Prismari 9.50 — a 0.01-point margin that could easily flip if removal normalization were changed

**Hypothesis:** Fix 6's /6 removal normalization, calibrated to benefit Pool_2 BW Silverquill, creates a systematic advantage for any color pair with 6+ removal cards — which BW Silverquill configurations achieve across almost every pool. This compounds with Silverquill's broad card-tagging reach (the engine tags WB cards more broadly than Witherbloom's BG requirement), producing the observed over-firing.

**Action:** Do NOT revert. Phase 4's 5/6 = 83% passes the 80% threshold, so the coefficients currently work well enough. The hypothesis should inform Phase 5 design (Stage 3 LP calibration), where Witherbloom Lifegain's specific mechanics can be weighted more directly. The Pool_3 failure requires a decision on whether to (a) fix the "SOS Witherbloom Lifegain" name mismatch, (b) tune the Witherbloom engine to score higher for BG pools, or (c) accept Pool_3 as a known failure and re-examine after Phase 5. This is a triage decision for Anthony.

---

## Validator Claims (oracle-validator confirmation below)

The following claims are testable against the actual evaluation output and project files:

1. `stage2_anchor_pools.json` contains exactly 6 pools with `pool_id` values `Pool_1` through `Pool_6`.
2. Stage 2 holdout test ran against all 6 pools; reported `RESULTS: 5/6 passed (83%)` and `STATUS: PASS`.
3. Pool_1 ranked the expected archetype **#1**, Pool_2 ranked it **#1**, Pool_4 ranked it **#1** — three pools with expected archetype at #1.
4. Pool_5 ranked the expected archetype **#2**, Pool_6 ranked it **#2**.
5. Pool_3 expected archetype was **NOT FOUND in top 3** (it ranked #5 when expanded to top_n=10 as `SOS Witherbloom Infusion`).
6. `stage2_archetype_selector.py`'s `SOS_ENGINES` dict does **NOT** contain the key `"SOS Witherbloom Lifegain"` — confirming the name mismatch finding.
7. `archetype_confirmations_2026-05-08.json` shows `proposed = "SOS Silverquill Repartee"` for **all 6 pools**.
8. Silverquill Repartee was ranked **#1** in the Stage 2 output for Pool_1, Pool_2, Pool_3, Pool_5, and Pool_6 (5 of 6 pools).

---

## Phase 4 Status

### oracle-validator results (2026-05-08)

| Claim | Verdict | Confidence | Notes |
|-------|---------|------------|-------|
| 1 — 6 pools in stage2_anchor_pools.json | PASS | HIGH | |
| 2 — Harness reports 5/6 (83%) PASS, correct per-pool ranks | PASS | MEDIUM | Verified by cross-checking supplied stdout against harness logic + anchor ground truth. Can't independently re-run harness, but all internal checks consistent. |
| 3 — Pool_1/2/4 expected configs in anchor | PASS | HIGH | |
| 4 — Pool_5/6 expected configs in anchor | PASS | HIGH | |
| 5 — Pool_3 expected config in anchor | PASS | HIGH | |
| 6 — "SOS Witherbloom Lifegain" absent from SOS_ENGINES | PASS | HIGH | Name mismatch confirmed |
| 7 — All 6 proposals in confirmations file are Silverquill | PASS | HIGH | |
| 8 — Exact-match archetype comparison in holdout harness | PASS | HIGH | |

All claims verified. No FAIL or INCONCLUSIVE verdicts.

---

**Phase 4: COMPLETE — report only, no code changes.**

Open triage items for Anthony before Phase 5:
- [ ] **Name mismatch:** Decide whether `expected_archetype = "SOS Witherbloom Lifegain"` in the anchor should be changed to `"SOS Witherbloom Infusion"` (match the tagger), or whether the tagger should be renamed. Fixing the name alone does NOT fix Pool_3's ranking failure.
- [ ] **Pool_3 ranking failure:** BG Witherbloom ranks #5 with score 8.11, 1.09 points behind Silverquill #1. This is a real calibration miss against a real sealed pool, not an artifact of fake anchors.
- [ ] **Silverquill over-firing:** Ranked #1 in 5/6 pools, wrong in 3 of those. Passes overall 80% threshold, but margin between #1 and #2 is fragile (0.01 points in Pool_5). Calibration remains brittle.
- [ ] **Pool_2 splash PARTIAL:** Spectacular Skywhale (7.59) beats Maestro (7.17) without LLM. Consider whether this is acceptable without the API key, or whether a score floor for Maestro is needed.
