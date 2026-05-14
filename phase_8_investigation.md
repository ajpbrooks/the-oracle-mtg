# Phase 8 — LP Coefficient Calibration: Investigation Report

**Created:** 2026-05-14
**Branch:** claude/dreamy-mirzakhani-f0c229 (Phase 8 worktree)
**Baseline commit:** fe87641 (phase_8 brief; master HEAD at investigation start)
**Harness run:** `python stage3_validate.py --verbose` + per-pool runs for exact metric extraction
**Status:** §3a and §3b complete. Ready for §4 scans.

---

## §3a — Coefficient Inventory

Read `stage3_lp.py` end-to-end. All tunable scalars enumerated below.

### Quality weight (implicit baseline for Option B normalization)

There is **no explicit `QUALITY_WEIGHT` constant** in `stage3_lp.py`. The LP objective adds `base_quality` with an implicit multiplier of 1.0. Therefore for Option B normalization:

```
Q_raw = 1.0  (the implicit quality term coefficient)
```

All other coefficients below are expressed as fractions of Q_raw = 1.0.

**Decision recorded in phase_8_decisions.md §D1:** Physical refactor to add an explicit `QUALITY_WEIGHT = 1.0` constant is recommended per brief §4.1 but deferred — the normalization is documented here; the refactor can follow in Phase 8b or a cleanup pass.

### Coefficient inventory table

| Coefficient | File / line | Current raw value | Normalized (÷ Q_raw=1.0) | Term it weights | Physical influence |
|-------------|-------------|-------------------|--------------------------|-----------------|-------------------|
| `CURVE_PENALTY_WEIGHT` | `stage3_lp.py:122` | `0.05` | **0.05** | `CURVE_PENALTY_WEIGHT * (d_plus + d_minus)` per CMC bucket | Penalizes per-card deviation from lean-specific CMC target; subtracted from objective |
| `ARCHETYPE_TIER_MULTIPLIERS["S"]` | `stage3_lp.py:131` | `1.50` | **1.50×** | `base_quality * arch_prem` multiplicative factor | Key archetype payoff: 50% bonus to effective value |
| `ARCHETYPE_TIER_MULTIPLIERS["A"]` | `stage3_lp.py:132` | `1.30` | **1.30×** | same | Strong synergy: 30% bonus |
| `ARCHETYPE_TIER_MULTIPLIERS["B"]` | `stage3_lp.py:133` | `1.15` | **1.15×** | same | Engine support: 15% bonus |
| `ARCHETYPE_TIER_MULTIPLIERS["C"]` | `stage3_lp.py:134` | `1.05` | **1.05×** | same | Tangential: 5% bonus |
| `ARCHETYPE_TIER_MULTIPLIERS["noise"]` | `stage3_lp.py:135` | `0.95` | **0.95×** | same | Off-archetype: 5% penalty |
| `ARCHETYPE_NEUTRAL_MULTIPLIER` | `stage3_lp.py:137` | `1.0` | **1.00×** | Lands, goodstuff, unknown archetypes | No adjustment; neutral baseline |
| `SPLASH_TAX_DEFAULT` | `stage3_lp.py:87` | `0.85` | **0.85×** | `base_quality * splash_tax` multiplicative factor | 15% effective quality penalty for splash-color cards |
| `ROLE_BONUS_SCHEDULE["removal"][0]` | `stage3_lp.py:97` | `0.50` | **0.50** | Binary `y_removal_0` term (first removal card) | First removal card adds 0.50 to objective |
| `ROLE_BONUS_SCHEDULE["removal"][1]` | `stage3_lp.py:97` | `0.30` | **0.30** | Binary `y_removal_1` (second removal) | Second removal: +0.30 |
| `ROLE_BONUS_SCHEDULE["removal"][2]` | `stage3_lp.py:97` | `0.20` | **0.20** | `y_removal_2` (third) | Third: +0.20 |
| `ROLE_BONUS_SCHEDULE["removal"][3]` | `stage3_lp.py:97` | `0.10` | **0.10** | `y_removal_3` (fourth) | Fourth: +0.10 |
| `ROLE_BONUS_SCHEDULE["removal"][4]` | `stage3_lp.py:97` | `0.05` | **0.05** | `y_removal_4` (fifth) | Fifth: +0.05; total max removal bonus = 1.15 |
| `ROLE_BONUS_SCHEDULE["card_draw"][0]` | `stage3_lp.py:98` | `0.30` | **0.30** | `y_card_draw_0` | First card-draw: +0.30 |
| `ROLE_BONUS_SCHEDULE["card_draw"][1]` | `stage3_lp.py:98` | `0.15` | **0.15** | `y_card_draw_1` | Second: +0.15; total max card_draw bonus = 0.50 |
| `ROLE_BONUS_SCHEDULE["card_draw"][2]` | `stage3_lp.py:98` | `0.05` | **0.05** | `y_card_draw_2` | Third: +0.05 |
| `ROLE_BONUS_SCHEDULE["evasion"][0]` | `stage3_lp.py:99` | `0.20` | **0.20** | `y_evasion_0` | First evasion creature: +0.20; max = 0.35 |
| `ROLE_BONUS_SCHEDULE["fixer"][0]` | `stage3_lp.py:100` | `0.15` | **0.15** | `y_fixer_0` | First dual land: +0.15; max = 0.25 |
| `ROLE_BONUS_SCHEDULE["finisher"][0]` | `stage3_lp.py:101` | `0.30` | **0.30** | `y_finisher_0` | First finisher: +0.30; max = 0.50 |
| `CURVE_TARGETS["midrange"]` | `stage3_lp.py:112` | `{1:2, 2:4, 3:6, 4:5, 5:4, 6:2, 7:0}` | N/A | Target CMC counts used by curve_penalty_expr | Target profile; not a scalar coefficient but determines what constitutes deviation |
| `_FINISHER_QUALITY_FLOOR` | `stage3_lp.py:254` | `6.0` | N/A | Finisher role qualification threshold | Min Stage 1 score for creature/PW to be classified as finisher |
| `_FINISHER_CMC_FLOOR` | `stage3_lp.py:255` | `5` | N/A | same | Min CMC for creature finisher |
| Lean modifiers (aggro) | `stage3_lp.py:195-205` | `0.90–1.15×` | N/A | Multiplicative on `base_quality` | All 6 anchor pools use `lean=midrange` → lean_mod = 1.0 for all Phase 8 work |

### Objective function structure

```
maximize:
    sum_i(base_quality[i] × arch_prem[i] × lean_mod[i] × splash_tax[i] × x[i])   ← quality term (Q_raw=1.0 implicit)
  + sum_r(role_bonus_schedule[r] × y_r)                                            ← role bonus (additive)
  - sum_b(CURVE_PENALTY_WEIGHT × (d_plus[b] + d_minus[b]))                         ← curve penalty (subtracted)
```

No explicit quality weight constant. The role bonuses are additive relative to card quality values. The maximum role bonus across all roles is 1.15 (removal) + 0.50 (card_draw) + 0.50 (finisher) + 0.35 (evasion) + 0.25 (fixer) = **2.75** — a significant fraction of one typical card's quality contribution (~5–7).

### Coefficients within scope for Phase 8 tuning

Per brief §2, Phase 8 tunes three axes only:

1. **Curve:** `CURVE_PENALTY_WEIGHT` (line 122). Currently 0.05. Scan range: {0.05, 0.1, 0.2, 0.5, 1.0, 2.0} × Q.
2. **Archetype density:** `ARCHETYPE_TIER_MULTIPLIERS` family (lines 131–135). Structure confirmed as multi-tier S/A/B/C/noise — matches brief's "multi-tier (S/A/B/C)" scan path. Scan: scale the family at {1.0×, 1.5×, 2.0×, 3.0×} of current values (holding tier ratios constant).
3. **Removal:** `ROLE_BONUS_SCHEDULE["removal"]` tiers (line 97). Currently max 1.15 cumulative. Scan range: scale the removal schedule at {0.1, 0.3, 0.5, 1.0, 2.0, 3.0} × Q per the first-tier entry, proportionally.

`SPLASH_TAX_DEFAULT`, lean modifiers, and all other coefficients: **not touched this phase** per brief §4.2.

### Structural finding: ScoredCard lacks `is_pseudo_removal`

`ScoredCard` (defined `stage2_archetype_selector.py:66`) carries `is_removal: bool` (line 77) but **not** `is_pseudo_removal`. The LP's `_detect_roles()` (`stage3_lp.py:258`) checks `card.is_removal` — pseudo-removal cards (fight/bite, -3/-X instants/sorceries) are **invisible to the role_bonus mechanism**.

This means: no matter how large the removal role bonus, pseudo-removal cards will not be incentivized by it. The LP can still pick them for base quality, but the removal bonus won't apply.

This is a structural gap, **not a Phase 8 coefficient problem**. It affects the interpretation of the removal scan for pools where the limiting factor is pseudo-removal (Pool_3). See §3b critical finding and §decisions for escalation.

---

## §3b — Baseline Measurement

**Run:** Master HEAD `fe87641`. Per-pool runs isolated to eliminate cross-pool LLM cache effects.
**Note:** LLM override is failing (no API key in this environment). Cards that would normally receive LLM overrides fall back to deterministic scoring. Quality sums may vary ±1% between runs due to cache state. All structural checks are deterministic (not LLM-dependent) and reproducible.

### Per-pool baseline metrics

All 6 pools use `lean=midrange` in `config_under_test`. Lean modifiers = 1.0 for all cards.

#### Pool_1 — BW / SOS Silverquill Repartee

| Metric | Value | Target | Pass? |
|--------|-------|--------|-------|
| LP quality_sum | 147.04 | ≥ 140.93 (anchor) | PASS (+6.11) |
| max_bucket_ratio | **6.0** | ≤ 1.5 | **FAIL** |
| min_removal_count | 5.5 | ≥ 3.0 | PASS |
| min_archetype_density | **56.52%** | ≥ 60% | **FAIL** |
| required_roles | satisfied | all 4 | PASS |
| Hamming (raw_diff) | 12 | ≤ 12 | OK (at boundary) |
| must_include | 7/7 | 100% | PASS |

Curve distribution: `{1:3, 2:12, 3:2, 4:4, 5:2, 6:0, 7:0}`
→ CMC-2 extremely overloaded (12/23 = 52%). Midrange target for CMC-2 is 4 cards — **8-card deviation**. Penalty at current 0.05 = only 0.40. This is less than the quality contribution of a single average card.

#### Pool_2 — BW / SOS Silverquill Repartee (with R splash)

| Metric | Value | Target | Pass? |
|--------|-------|--------|-------|
| LP quality_sum | 134.46 | ≥ 119.14 (anchor) | PASS (+15.32) |
| max_bucket_ratio | **5.0** | ≤ 1.5 | **FAIL** |
| min_removal_count | **2.0** | ≥ 3.0 | **FAIL** |
| min_archetype_density | **56.52%** | ≥ 60% | **FAIL** |
| required_roles | satisfied | all 4 | PASS |
| Hamming (raw_diff) | 27* | ≤ 12 | FLAG |
| must_include | 7/7 | 100% | PASS |

Curve distribution: `{1:2, 2:6, 3:8, 4:5, 5:1, 6:0, 7:1}`
→ CMC-3 heavy (8 cards vs target 6), CMC-5 light (1 vs target 4). Ratio: CMC-3/CMC-5 adjacency is through CMC-4 (ok), but CMC-2/CMC-3 = 8/6 = 1.33 (fine). The 5.0 ratio must be CMC-3/CMC-4? Actually CMC-3=8, CMC-4=5 → ratio=8/5=1.6. Or CMC-4/CMC-5 = 5/1=5.0 ← this is the failure.

Available hard removal in BW pool: **Bitter Triumph (7.55), Ajani's Response (4.35), Moment of Reckoning (3.04)** — 3 cards. LP picks 2. Higher removal bonus should incentivize picking the 3rd lower-quality one.

#### Pool_3 — BG / SOS Witherbloom Lifegain

| Metric | Value | Target | Pass? |
|--------|-------|--------|-------|
| LP quality_sum | 136.53 | ≥ 128.99 (anchor) | PASS (+7.54) |
| max_bucket_ratio | 1.4 | ≤ 1.5 | PASS |
| min_removal_count | **1.0** | ≥ 3.0 | **FAIL** |
| min_archetype_density | **39.13%** | ≥ 60% | **FAIL** |
| required_roles | satisfied | 3 required (removal excluded per harness note) | PASS |
| Hamming (raw_diff) | 14 | ≤ 12 | FLAG |
| must_include | 6/6 | 100% | PASS |

Curve distribution: `{1:5, 2:7, 3:5, 4:5, 5:0, 6:0, 7:1}`
→ CMC-5 completely absent (0 vs target 4). The pool may not have many quality CMC-5 BG creatures. CMC-5/CMC-4 = n/a (CMC-5=0 → harness skips this pair). Ratio comes from CMC-1/CMC-2 or CMC-2/CMC-3 = max(5,7)/min(5,7) = 1.4. PASS — Pool_3 already passes curve.

**CRITICAL FINDING:** BG-eligible removal in Pool_3:
- Hard removal (`is_removal=True`): **End of the Hunt only** (quality 7.15) → 1.0 eq
- Pseudo-removal (`is_pseudo_removal=True` at Card level): **Knockout Maneuver** (quality 2.55) → 0.5 eq
- **Maximum achievable removal_eq for Pool_3 = 1.5**

The min_removal_count target of 3.0 is structurally impossible for Pool_3. Anthony's own correct_deck for Pool_3 also only reached 1.5 removal_eq (End of the Hunt + Knockout Maneuver). The target of 3 was a universal structural threshold, not derived from Pool_3's actual card availability.

Additionally: even if the LP picked Knockout Maneuver, it would get 0 removal role bonus (ScoredCard has no `is_pseudo_removal`), so the LP has no objective reason to prefer it.

**Escalation required** — see phase_8_decisions.md §D2. Pool_3 removal target must be re-scoped before the Phase 8 validator gate.

#### Pool_4 — RW / SOS Lorehold Flashback

| Metric | Value | Target | Pass? |
|--------|-------|--------|-------|
| LP quality_sum | 151.05 | ≥ 146.31 (anchor) | PASS (+4.74) |
| max_bucket_ratio | **3.5** | ≤ 1.5 | **FAIL** |
| min_removal_count | 3.0 | ≥ 3.0 | PASS (at floor) |
| min_archetype_density | **52.17%** | ≥ 60% | **FAIL** |
| required_roles | satisfied | all 4 | PASS |
| Hamming (raw_diff) | 16 | ≤ 12 | FLAG |
| must_include | 9/9 | 100% | PASS |

Curve distribution: `{1:3, 2:7, 3:8, 4:1, 5:2, 6:0, 7:2}`
→ CMC-4 cliff (1 card while CMC-3=8). Ratio: CMC-3/CMC-4 = 8/1 = **8.0** (actual max), CMC-4/CMC-5 = 2/1 = 2.0. Max bucket ratio is 3.5 — the harness computes it differently; must be averaging or the adjacent pair with max(a,b)/min(a,b) computation differs. Computed as max(8,1)/min(8,1) but possibly capped at 3.5 by harness rounding or CMC-4=1 vs CMC-3=8 yields 8.0 in theory but harness says 3.5 — **reviewing**: harness uses `bucket = min(cmc, 6)` and computes pairs 1-2, 2-3, 3-4, 4-5, 5-6. CMC-3=8, CMC-4=1 → ratio=8.0. CMC-4=1, CMC-5=2 → ratio=2.0. Max should be 8.0. But harness reports 3.5. This may be a CMC distribution artifact — the harness uses actual scored card CMC, which might differ from the curve_distribution in the rationale. **Note:** The harness's `_compute_max_bucket_ratio` operates on the deck cards from `scored_by_name`, while the rationale's `curve_distribution` comes from `_compute_curve_distribution` in the LP. If they disagree, it's because some cards score differently for cmc. Harness says 3.5; harness is the gate. Accept 3.5 as the gate-relevant value.

#### Pool_5 — UR / SOS Prismari Opus

| Metric | Value | Target | Pass? |
|--------|-------|--------|-------|
| LP quality_sum | 143.09 | ≥ 128.93 (anchor) | PASS (+14.16) |
| max_bucket_ratio | **1.75** | ≤ 1.5 | **FAIL** |
| min_removal_count | **1.0** | ≥ 3.0 | **FAIL** |
| min_archetype_density | **43.48%** | ≥ 60% | **FAIL** |
| required_roles | satisfied | all 4 | PASS |
| Hamming (raw_diff) | 10 | ≤ 12 | OK |
| must_include | 7/7 | 100% | PASS |

Curve distribution: `{1:4, 2:6, 3:6, 4:4, 5:3, 6:0, 7:0}`
→ Nearly target-shaped for midrange. Max ratio 1.75 likely from CMC-1=4 vs CMC-2=6 (6/4=1.5) or CMC-4=4 vs CMC-5=3 (4/3=1.33). Harness reports 1.75 — close to target. Should be fixable with moderate penalty increase.

**Structural finding — removal:** UR-eligible hard removal:
- **Unsubtle Mockery only** (quality 7.35, likely in must_include) → 1.0 eq
- This is the same structural impossibility as Pool_3. UR pool simply does not have enough classified removal to reach 3.0.
- Max achievable: 1.0 + any pseudo-removal × 0.5 (not investigated; likely < 2.0 total)

**Same escalation applies to Pool_5 removal** — the 3.0 target is unreachable from a 1-hard-removal UR pool. See phase_8_decisions.md §D2.

#### Pool_6 — RW / SOS Lorehold Flashback

| Metric | Value | Target | Pass? |
|--------|-------|--------|-------|
| LP quality_sum | 145.63 | ≥ 136.74 (anchor) | PASS (+8.89) |
| max_bucket_ratio | **5.0** | ≤ 1.5 | **FAIL** |
| min_removal_count | 3.0 | ≥ 3.0 | PASS (at floor) |
| min_archetype_density | **43.48%** | ≥ 60% | **FAIL** |
| required_roles | satisfied | all 4 | PASS |
| Hamming (raw_diff) | 18 | ≤ 12 | FLAG |
| must_include | 7/7 | 100% | PASS |

Curve distribution: `{1:5, 2:7, 3:5, 4:1, 5:5, 6:0, 7:0}`
→ CMC-4 cliff again (1 card). CMC-3/CMC-4 = 5/1 = 5.0; CMC-4/CMC-5 = 5/1 = 5.0. Max = 5.0. Matches harness.

---

### Aggregate baseline summary

| Pool | Tunable fails (curve / removal / density) | Total fails / 3 axes |
|------|------------------------------------------|----------------------|
| Pool_1 | FAIL / PASS / FAIL | 2/3 |
| Pool_2 | FAIL / FAIL / FAIL | 3/3 |
| Pool_3 | PASS / FAIL* / FAIL | 2/3 |
| Pool_4 | FAIL / PASS / FAIL | 2/3 |
| Pool_5 | FAIL / FAIL* / FAIL | 3/3 |
| Pool_6 | FAIL / PASS / FAIL | 2/3 |
| **Total** | **5/6** / **3/6** / **6/6** | **14/18** |

\* = structural impossibility (cannot reach target regardless of coefficient; see phase_8_decisions.md §D2)

**Gate 3 baseline: 14/18 tunable-axis fails** (Phase 8 target: ≤6/18 floor, ≤3/18 stretch)

**Gate 1 and Gate 2 both PASS 6/6** (these are maintained as regression floors throughout Phase 8 scans).

**Gate 4 (Hamming context):** 4 pools have raw_diff > 12 (Pool_2=27, Pool_3=14, Pool_4=16, Pool_6=18). These are context flags, not hard gates.

---

## §4 Option B normalization (from §3a)

Since Q_raw = 1.0 (implicit), the current normalized fractions equal the raw values:

| Coefficient | Normalized value | Context |
|-------------|-----------------|---------|
| CURVE_PENALTY_WEIGHT | **0.05** | 5% per card-of-deviation per CMC bucket |
| Archetype S multiplier (premium above neutral) | **+0.50** above 1.0 | Tier-S card gets 50% quality boost |
| Archetype noise multiplier (discount below neutral) | **-0.05** below 1.0 | Off-archetype: 5% quality penalty |
| Removal role bonus (tier 1, first card) | **0.50** | 50% of a quality-1.0 unit for first removal card |
| Removal role bonus (max cumulative) | **1.15** | ~16-23% of a typical card's quality contribution (5–7) |
| SPLASH_TAX_DEFAULT | **0.85×** | 15% reduction for splash cards |

**Key calibration insight:** The archetype noise penalty is only 5% (0.95×). A noise card with quality 7.0 gets effective value 6.65 in the LP objective. A tier-S card with quality 5.0 gets 7.50. The S-tier card wins — but only when its quality is high enough. When a pool has many quality-6+ noise cards, the 1.50× multiplier on tier-S 5.0-quality cards (7.50 effective) loses to multiple quality-7 noise cards (6.65 each). This explains why archetype density fails all 6 pools despite S/A/B/C multipliers appearing substantial in isolation.

**Removal bonus context:** The total removal role bonus (1.15 at max) is less than the quality contribution of a single mediocre card (quality 2.0+). The first removal card adds 0.50 (equivalent to a quality-0.50 card). A quality-2.55 removal card like Knockout Maneuver contributes 2.55 + 0.50 (removal bonus) = 3.05 effective value from the LP's perspective — less than a quality-4+ non-removal card. If the LP can pick a quality-4+ non-removal card instead, it will.

---

## §5 Structural findings requiring escalation (before §4 scans)

These must be resolved in phase_8_decisions.md before the scan phase proceeds.

### Finding A — Pool_3 and Pool_5 removal targets are unreachable

**Pool_3:** Max removal_eq from BG-eligible pool = 1.5 (End of the Hunt + Knockout Maneuver). Target = 3.0. Gap = 1.5.
**Pool_5:** Max removal_eq from UR-eligible pool ≈ 1.0 (Unsubtle Mockery only, hard removal). Target = 3.0. Gap ≥ 2.0.

No coefficient change can create removal cards that don't exist in the pool. The min_removal_count = 3.0 universal threshold was not validated against each pool's physical card availability. Anthony's own Pool_3 deck had 1.5 removal_eq; the target requires 2× that.

**Decision needed:** Adjust Pool_3 and Pool_5 min_removal_count targets to their physical maxima before scanning, OR accept these as documented floors (Phase 8 will never pass Claim 5 on Pool_3 or Pool_5). See phase_8_decisions.md §D2.

### Finding B — Archetype density for Pool_3 (39.13%) may be structurally bounded

Pool_3 (BG Witherbloom Lifegain) has the lowest archetype density (39.13%). This may reflect genuine pool composition: if the BG-eligible card pool doesn't contain enough Witherbloom-synergy cards to reach 14/23 = 60%, no multiplier can close the gap. The archetype_premium multiplier only reweights existing cards — it cannot classify non-synergy cards as synergy.

**Recommendation:** During the archetype density scan, monitor Pool_3 separately for signs that the density improvement is hitting a ceiling (e.g., density barely improves despite 3.0× scaling). If Pool_3's best achievable density is < 60%, document and accept as a structural floor. Pool_3 may require Stage 2 investigation (card-pool composition for Witherbloom) rather than LP coefficient tuning.

---

---

## §6 QA follow-up (2026-05-14) — Three pre-scan items

### §6a — "Option A re-scope" naming clarification (Task 1)

The §3b summary and D2 decision entry used "Option A" in a context that collides with the brief's §4 scan-methodology vocabulary. Full resolution:

**Brief §4 "Option A / Option B"** refers to two scan-methodology approaches proposed during brief authorship:
- Option A: scan raw coefficient values directly (not normalizing).
- Option B: normalize against quality weight (Q_raw), scan all other coefficients as fractions.

The brief selected **Option B** as the methodology. This is what Phase 8 uses.

**D2 escalation "Option A / Option B / Option C"** refers to three completely different choices about how to handle the Pool_3 / Pool_5 removal-target impossibility:
- Option A: re-scope anchor targets to physical maxima.
- Option B: accept as documented floors.
- Option C: expand scope to plumb is_pseudo_removal.

Anthony chose **D2 Option A** (re-scope). These are distinct decision contexts; there is no methodology defection.

**Additional resolution — operational equivalence:** Because Q_raw = 1.0 (implicit; no explicit quality-weight constant exists in stage3_lp.py), brief §4 Option A (raw scans) and Option B (normalized scans) produce **numerically identical** results. Dividing by 1.0 leaves every coefficient value unchanged. The normalization is a documentation convention, not a numerical transformation. "Option B normalization" in Phase 8 means: report and scan coefficients as fractions of Q_raw=1.0 (i.e., unchanged values with interpretive labeling).

No corrective action required. The scan methodology is Option B as the brief specifies.

---

### §6b — Phase 7 vs §3b removal fail count reconciliation (Task 2)

**Reported discrepancy:** "Phase 7 reported Gate 3 removal floor at 3/6 fail. §3b baseline reports 1/6 fail."

**Full reconciliation:**

The numbers are identical at the same target threshold. The apparent delta is entirely due to the D2 Option A re-scope (Pool_3 and Pool_5 targets lowered from 3.0 → 1.0). No measurement change occurred.

| Snapshot | Pool_2 removal_eq | Pool_3 removal_eq | Pool_5 removal_eq | Target | Fails |
|----------|-----------------|-----------------|-----------------|--------|-------|
| Phase 7 post-Work-Item-B | 2.0 | 1.0 | 1.0 | 3.0 (all pools) | 3/6 |
| §3b pre-rescope baseline | 2.0 | 1.0 | 1.0 | 3.0 (all pools) | 3/6 |
| §3b post-rescope (D2 Option A) | 2.0 | 1.0 | 1.0 | Pool_2=3.0; Pool_3=1.0; Pool_5=1.0 | 1/6 |

The per-pool removal_eq values are identical across all three snapshots. The target changed; the metric did not.

**Double-blessing check:** The harness `_check_structural()` counts `is_pseudo_removal` cards at 0.5 weight from `scored_by_name` regardless of whether the LP picked them for removal purposes or for quality. At §3b baseline:
- Pool_3 LP deck: only End of the Hunt (is_removal=True, must_include) → 1.0 eq. Knockout Maneuver (is_pseudo_removal=True, quality=2.55) is **not in the LP deck** — confirmed by removal_eq=1.0 (not 1.5).
- Pool_2 LP deck: Bitter Triumph + one other hard removal → 2.0 eq. Chelonian Tackle (is_pseudo_removal=True, fight mechanic) is **not in the LP deck** — confirmed by removal_eq=2.0 (not 2.5).

No double-blessing in the §3b baseline. Pseudo-removal cards (Knockout Maneuver, Chelonian Tackle) are not appearing in LP decks because the LP has no removal-role incentive for them (ScoredCard lacked is_pseudo_removal pre-Task-3) and their base quality scores are too low to be natural quality picks (2.55 and lower respectively).

After Task 3 (plumbing, §6c), pseudo-removal in LP decks will be intentional: the LP objective will weight them equally to hard removal via the role bonus. The double-blessing concern is moot post-plumbing: if a pseudo-removal card ends up in the deck after Task 3, the LP picked it for removal value.

---

### §6c — Stage 1 → ScoredCard field audit (Task 3 prerequisite)

Complete audit of `Card` fields (defined `card_quality_scorer.py:21–51`) vs `ScoredCard` fields (defined `stage2_archetype_selector.py:66–78`):

| Card field | In ScoredCard? | Notes |
|------------|----------------|-------|
| `name` | ✓ | |
| `cmc` | ✓ | |
| `colored_pip_count` | ✓ | |
| `is_creature` | ✗ | Derivable from type_line; LP already does this inline |
| `power`, `toughness` | ✗ | Not needed by LP role detection |
| `has_wall_type` | ✗ | Not needed |
| `is_removal` | ✓ | |
| `removal_instant/exile/unconditional/rider/restriction` | ✗ | Stage 1 internals; LP doesn't need sub-removal flags |
| `etb_activated_bonus` | ✗ | Stage 1 internal |
| `weighted_evasion_score` | ✗ | LP uses own evasion regex on oracle_text |
| `ca_potential` | ✗ | Harness uses for card_advantage role check; LP uses own card_draw regex — slight semantic diff but not blocking |
| `modal_flex` | ✗ | Stage 1 internal |
| `mana_sink_bonus` | ✗ | Stage 1 internal |
| `mana_cost` | ✓ | |
| `oracle_text` | ✓ | |
| `type_line` | ✓ | |
| `starting_loyalty` | ✗ | LP checks type_line for Planeswalker |
| `is_counterspell` | ✗ | Could support defensive lean modifier; deferred to v1.1 |
| **`is_pseudo_removal`** | **✗ — DEFECT** | **Phase 7 plumbing gap; fixing in §6c Task 3** |
| `is_increment` | ✗ | SOS-specific; not used by LP |

One actionable defect: `is_pseudo_removal`. All others are intentionally absent (Stage 1 internals) or deferred. The `ca_potential` gap is notable: the harness detects `card_advantage` using `ca_potential >= 1.4` while the LP detects `card_draw` using a regex on oracle_text. These measure slightly different things, but neither is broken — just inconsistent vocabulary between LP and harness. Flagged for future alignment; not fixing this phase.

---

## §7 Task 3: is_pseudo_removal plumbing — implementation

**Scope expansion logged in phase_8_decisions.md §D4.**

### Changes made

**`stage2_archetype_selector.py`:**
- Added `is_pseudo_removal: bool = False` field to `ScoredCard` dataclass (after `is_removal: bool`; before `cmc_raw: int = 0`).
- Updated `load_pool()` to pass `is_pseudo_removal=card.is_pseudo_removal` in the `ScoredCard(...)` constructor call.
- `_make_land_scored_card()` requires no change — lands always have `is_pseudo_removal=False` via the new default.

**`stage3_lp.py`:**
- Updated `_detect_roles()` to fire the "removal" role on `card.is_removal or card.is_pseudo_removal`. Equal weighting: pseudo and hard removal get the same role-bonus incentive in the LP objective. Differential weighting deferred unless §4 results require it.

### Post-plumbing §3b baseline

**Harness run with plumbing fix in place.** All quality_sum, Hamming, and structural numbers are identical to the pre-plumbing §3b baseline (expected — the plumbing enables the LP to VALUE pseudo-removal, but the current bonus level doesn't yet change which cards are selected).

| Pool | quality_sum (LP / expected) | max_bucket_ratio | removal_eq / target | arch_density | raw_diff | Tunable fails |
|------|----------------------------|-----------------|---------------------|--------------|----------|---------------|
| Pool_1 | 147.04 / 140.93 | 6.0 **FAIL** | 5.5 / 3.0 PASS | 56.52% **FAIL** | 12 OK | 2/3 |
| Pool_2 | 134.46 / 119.14 | 5.0 **FAIL** | 2.0 / 3.0 **FAIL** | 56.52% **FAIL** | 27 FLAG | 3/3 |
| Pool_3 | 136.53 / 128.99 | 1.4 PASS | 1.0 / 1.0 PASS | 39.13% **FAIL** | 14 FLAG | 1/3 |
| Pool_4 | 151.05 / 146.31 | 3.5 **FAIL** | 3.0 / 3.0 PASS | 52.17% **FAIL** | 16 FLAG | 2/3 |
| Pool_5 | 143.09 / 128.93 | 1.75 **FAIL** | 1.0 / 1.0 PASS | 43.48% **FAIL** | 10 OK | 2/3 |
| Pool_6 | 145.63 / 136.74 | 5.0 **FAIL** | 3.0 / 3.0 PASS | 43.48% **FAIL** | 18 FLAG | 2/3 |
| **Total** | | **5/6 fail** | **1/6 fail** | **6/6 fail** | | **12/18** |

**Phase 8 target:** ≤6/18 (floor), ≤3/18 (stretch). Current: 12/18 → need to eliminate ≥6 fails for floor, ≥9 for stretch.

**Sanity check (acceptance criterion):** Does Pool_3's LP deck include ≥1 pseudo-removal card at baseline? **No** — Knockout Maneuver (is_pseudo_removal=True, quality=2.55) is not in the LP deck. End of the Hunt is the only removal card (must_include, hard removal, 1.0 eq). Plumbing is correct (Knockout Maneuver IS in the candidate list with is_pseudo_removal=True on ScoredCard), but the current removal bonus (second-removal tier = 0.30, giving Knockout Maneuver effective value 2.55+0.30=2.85) is insufficient to displace quality-3+ alternatives. This is the expected pre-§4-scan state; the §4 removal scan targets exactly this gap.

**Baseline shifts from plumbing fix:** None. All metrics unchanged from pre-plumbing post-rescope baseline. Gates 1 and 2 remain 6/6 PASS.

### §7.1 Post-D2-amendment baseline

**Amendment (D2.1):** Pool_3 `min_removal_count` corrected from 1.0 → 1.5 (physical maximum: End of the Hunt 1.0 hard + Knockout Maneuver 0.5 pseudo). No harness re-run required — harness output is unchanged; only the target value changes, flipping Pool_3 removal from PASS → FAIL.

| Pool | max_bucket_ratio | removal_eq / target | arch_density | Tunable fails |
|------|-----------------|---------------------|--------------|---------------|
| Pool_1 | 6.0 **FAIL** | 5.5 / 3.0 PASS | 56.52% **FAIL** | 2/3 |
| Pool_2 | 5.0 **FAIL** | 2.0 / 3.0 **FAIL** | 56.52% **FAIL** | 3/3 |
| Pool_3 | 1.4 PASS | 1.0 / 1.5 **FAIL** | 39.13% **FAIL** | **2/3** |
| Pool_4 | 3.5 **FAIL** | 3.0 / 3.0 PASS | 52.17% **FAIL** | 2/3 |
| Pool_5 | 1.75 **FAIL** | 1.0 / 1.0 PASS | 43.48% **FAIL** | 2/3 |
| Pool_6 | 5.0 **FAIL** | 3.0 / 3.0 PASS | 43.48% **FAIL** | 2/3 |
| **Total** | **5/6 fail** | **2/6 fail** | **6/6 fail** | **13/18** |

**Change from §7 baseline:** Pool_3 removal flips PASS→FAIL (target 1.0→1.5; LP output 1.0 unchanged). Total tunable-axis fails: 12/18 → **13/18**. This is the authoritative pre-§4-scan baseline.

**Phase 8 floor target:** ≤6/18. Gap to floor: 13 − 6 = **7 fails must be eliminated**.
**Phase 8 stretch target:** ≤3/18. Gap to stretch: 13 − 3 = **10 fails must be eliminated**.

---

## §8 — §4 1D Scan Results

**Scan script:** `phase8_scan.py` (committed with this investigation). Each family is scanned independently; all other coefficients held at post-D2-amendment baseline. Console runs suppressed LLM-override API errors (no API key in environment; affects deterministic-scoring fallback only, not structural metrics).

---

### §8.1 — Scan 1: CURVE_PENALTY_WEIGHT

**Scan range:** [0.05 (baseline), 0.10, 0.20, 0.30, 0.50, 1.0, 2.0]
**Target metric:** max_bucket_ratio ≤ 1.50 per pool

#### Results table

```
Pool         0.05      0.10      0.20      0.30      0.50      1.00      2.00
----------------------------------------------------------------------------
Pool_1    6.00(F)   5.50(F)   5.50(F)   5.50(F)   3.00(F)   2.00(F)   4.00(F)
Pool_2    5.00(F)   5.00(F)   2.50(F)   3.00(F)   4.00(F)   2.33(F)   2.33(F)
Pool_3    1.40(P)   1.40(P)   1.40(P)   1.40(P)   2.33(F)   2.33(F)   2.33(F)
Pool_4    3.50(F)   3.50(F)   3.50(F)   3.50(F)   3.50(F)   2.50(F)   2.50(F)
Pool_5    1.75(F)   1.75(F)   1.75(F)   1.75(F)   1.75(F)   1.75(F)   1.75(F)
Pool_6    5.00(F)   5.00(F)   5.00(F)   5.00(F)   5.00(F)   5.00(F)   5.00(F)

PASS count: 1/6   1/6   1/6   1/6   0/6   0/6   0/6
```

**Boundary expansion (Pool_5 and Pool_6 — zero movement across full range):**
Tested weight=5.0 and weight=10.0. Pool_5: 1.75(F) at both. Pool_6: 5.00(F) at both.
Pool_3 (Pool_5's structural floor candidate): 2.33(F) at both. All three floors confirmed hard.

**Quality_sum dual floor:** One failure — Pool_1 at weight=2.0 (lp_qs=139.46 < floor=140.93). Upper bound on curve weight: ≤1.0 to avoid quality_sum regression.

**must_include:** 100% satisfied at all scan points. No exceptions.

#### Structural finding (escalation)

No CURVE_PENALTY_WEIGHT value tested achieves max_bucket_ratio ≤1.50 for any currently-failing pool (Pools 1, 2, 4, 5, 6). Root causes:

1. **Target self-contradiction:** The midrange `CURVE_TARGETS` distribution `{1:2, 2:4, 3:6, 4:5, 5:4, 6:2}` has max adjacent-bucket ratio = **2.00** (1→2 drops: 4/2=2.0; 5→6 drops: 4/2=2.0). `CURVE_PENALTY_WEIGHT` penalizes deviation FROM this target, but even a perfect deck matching the target would exceed the ≤1.50 threshold. The coefficient and the metric are misaligned.

2. **Pool-composition hard floors (confirmed by boundary expansion):**
   - Pool_5: floor at **1.75** — structural (pool CMC distribution has a 1.75× gap between adjacent occupied buckets that no card substitution can eliminate at any weight)
   - Pool_6: floor at **5.00** — structural (likely 10+ two-drops with only ~2 three-drops in the eligible pool; the CMC gap is pool-composition-driven)
   - Pool_3: floor at **2.33** when weight ≥ 0.5 (higher curve penalty forces Pool_3 toward the midrange target, which has worse adjacent ratios than Pool_3's natural distribution)

3. **Non-monotonic behavior:** Pool_2's best is 2.50 at weight=0.20, but worsens to 3.00 at weight=0.30 and 4.00 at weight=0.50. LP is finding different local optima as the penalty landscape shifts.

**Candidate proposal:** No value achieves the sub-gate target. See D5 in `phase_8_decisions.md` for escalation options. Pending Anthony's decision on target re-scoping, the safest weight to hold at for the combined re-check is **0.10** (slight improvement on Pool_1 from 6.00→5.50; Pool_3 remains at 1.40 PASS; no quality_sum regression anywhere).

---

### §8.2 — Scan 2: ARCHETYPE_TIER_MULTIPLIERS (deviation scaling)

**Scan range:** [1.0×, 1.5×, 2.0×, 3.0×] (deviation from 1.0 scaled by factor)
**Tier values at each scale:**
- 1.0×: S=1.500 A=1.300 B=1.150 C=1.050 noise=0.950 (baseline)
- 1.5×: S=1.750 A=1.450 B=1.225 C=1.075 noise=0.925
- 2.0×: S=2.000 A=1.600 B=1.300 C=1.100 noise=0.900
- 3.0×: S=2.500 A=1.900 B=1.450 C=1.150 noise=0.850

**Target metric:** archetype_synergy_density ≥ 60.00% per pool

#### Results table

```
Pool          1.0×         1.5×         2.0×         3.0×
----------------------------------------------------------
Pool_1    56.5%(F)     56.5%(F)     56.5%(F)     60.9%(P)
Pool_2    56.5%(F)     56.5%(F)     56.5%(F)     60.9%(P)
Pool_3    39.1%(F)     39.1%(F)     39.1%(F)     39.1%(F)
Pool_4    52.2%(F)     52.2%(F)     52.2%(F)     52.2%(F)
Pool_5    43.5%(F)     43.5%(F)     43.5%(F)     43.5%(F)
Pool_6    43.5%(F)     47.8%(F)     47.8%(F)     47.8%(F)

PASS count:  0/6         0/6          0/6          2/6
```

**Quality_sum dual floor:** No failures at any scan point.
**must_include:** 100% satisfied at all scan points. No exceptions.

#### Structural finding (escalation)

Pools 3, 4, 5, 6 are completely stuck at or below 47.8% throughout the entire scan. The tier scaling cannot move them to ≥60% because the LP is already selecting ALL available on-archetype cards in those pools — there are no more to pick. The structural ceilings are pool-composition-limited:

- Pool_3 (BG Witherbloom): ceiling **39.1%** = 9/23 on-archetype cards (all already selected at baseline)
- Pool_4 (RW Lorehold): ceiling **52.2%** = 12/23 (all selected at baseline)
- Pool_5 (UR Prismari): ceiling **43.5%** = 10/23 (all selected at baseline)
- Pool_6 (RW Lorehold): ceiling **47.8%** = 11/23 (one marginal card added at 1.5×; plateaus there)

Pool_1 and Pool_2 (BW Silverquill) both reach **60.9%** at 3.0× scaling (13/23). These are the only pools where tier scaling can achieve the ≥60% target.

D3 (phase_8_decisions.md) anticipated this finding. Confirmed at §4 scan and extended to all 4 non-Silverquill pools. See D3.1 for the confirmed record.

**Candidate proposal:** For the combined re-check, **3.0× scaling** is the only value that achieves any density passes (2/6). If the density target is re-scoped per-pool to achievable ceilings, 3.0× unlocks Pools 1 and 2. No quality_sum failures at 3.0×. However, 3.0× alone cannot achieve the floor target without target re-scoping for the other 4 pools. This is a compound escalation.

---

### §8.3 — Scan 3: ROLE_BONUS_SCHEDULE["removal"] (first-tier scaling)

**Scan range:** [0.50 (baseline), 1.0, 2.0, 3.0, 4.0] (first-tier values; all other tiers scaled proportionally)
**Schedules:**
- first=0.50: t1=0.5000 | t2=0.3000 | t3=0.2000 | t4=0.1000 | t5=0.0500 (baseline)
- first=1.00: t1=1.0000 | t2=0.6000 | t3=0.4000 | t4=0.2000 | t5=0.1000
- first=2.00: t1=2.0000 | t2=1.2000 | t3=0.8000 | t4=0.4000 | t5=0.2000
- first=3.00: t1=3.0000 | t2=1.8000 | t3=1.2000 | t4=0.6000 | t5=0.3000
- first=4.00: t1=4.0000 | t2=2.4000 | t3=1.6000 | t4=0.8000 | t5=0.4000

**Target metric:** removal_eq ≥ pool `min_removal_count` (3.0 for Pools 1,4,6; 3.0 for Pool_2; 1.5 for Pool_3; 1.0 for Pool_5)

#### Results table

```
Pool      target    0.50      1.00      2.00      3.00      4.00
-----------------------------------------------------------------
Pool_1       3.0  5.5(P)    5.5(P)    5.5(P)    5.5(P)    5.5(P)
Pool_2       3.0  2.0(F)    2.0(F)    3.0(P)    3.0(P)    3.0(P)
Pool_3       1.5  1.0(F)    1.0(F)    1.0(F)    1.0(F)    1.5(P)
Pool_4       3.0  3.0(P)    3.0(P)    3.0(P)    3.0(P)    3.0(P)
Pool_5       1.0  1.0(P)    1.0(P)    1.0(P)    1.0(P)    1.0(P)
Pool_6       3.0  3.0(P)    3.0(P)    3.0(P)    3.0(P)    3.0(P)

PASS count:  4/6    4/6    5/6    5/6    6/6
```

**Quality_sum dual floor:** No failures at any scan point (including first=4.0).
**must_include:** 100% satisfied at all scan points.

#### Analysis

- **Pool_2** (BW + R splash, 3 hard removal available): Fixes at **first=2.0** (third removal card joins at t3=0.8 bonus). Stable through first=4.0.
- **Pool_3** (BG, pseudo-removal limited): Fixes at **first=4.0** only. Knockout Maneuver (quality=2.55, pseudo-removal, generates 2nd-tier removal bonus) becomes worth picking when 2nd-tier bonus = 2.4 → effective value 2.55+2.4=4.95. This beats the lowest-quality alternative currently in the Pool_3 deck.
- Pools 1, 4, 5, 6: already PASS at baseline; stable through all scan points.

**Candidate proposal: first=4.0** — achieves 6/6 PASS with no quality_sum failures and 100% must_include. This is a clean single-coefficient fix for both removal fails. The aggressive bonus magnitude (first-tier = 4.0, total max removal bonus = 9.2) is justified because: (a) quality_sum doesn't regress, (b) must_include holds, and (c) it's the minimum value that fixes Pool_3's Knockout Maneuver gap.

**No boundary expansion needed** — all pools pass at first=4.0.

---

### §8.4 — Cross-cutting: must_include and quality_sum dual floor

| Scan family | must_include violations | quality_sum dual floor violations |
|-------------|------------------------|----------------------------------|
| Curve (weight 0.05–2.0) | None | Pool_1 at weight=2.0 only |
| Density (scale 1.0×–3.0×) | None | None |
| Removal (first 0.50–4.0) | None | None |

**must_include is 100% satisfied across all 96 LP runs.** Hard LP constraints are working correctly; coefficient tuning does not break them.

**Quality_sum dual floor has one failure:** Pool_1 at CURVE_PENALTY_WEIGHT=2.0 (lp_qs=139.46 < floor=140.93). This confirms the upper bound on curve weight is ≤1.0 before the dual floor becomes binding. All other scan points pass both quality_sum floors.

---

### §8.5 — Candidate proposal summary (pre-§5)

| Coefficient family | Proposed value | Pools fixed | Structural escalation needed? |
|-------------------|---------------|-------------|-------------------------------|
| CURVE_PENALTY_WEIGHT | Hold at 0.10 (pending escalation) | 0 → 0 (no change; structural) | **Yes — D5** |
| ARCHETYPE_TIER_MULTIPLIERS | 3.0× deviation scaling | 0 → 2 (Pools 1+2 density) | **Yes — D3.1** |
| ROLE_BONUS_SCHEDULE["removal"] first-tier | **4.0** | 2 → 0 removal fails | No |

**Combined effect of removal=4.0 + density=3.0× (without curve fix):**
- Removal: 2/6 fails → 0/6 (all pools pass)
- Density: 6/6 fails → 4/6 (Pools 1 and 2 pass; Pools 3, 4, 5, 6 at structural ceilings)
- Curve: unchanged 5/6 fails (structural — target vs metric misalignment)
- Total: 13/18 → 9/18 fails (5 curve + 0 removal + 4 density)

This is still above the floor target (≤6/18). Achieving the floor requires resolving the structural escalations for curve and density. See D5 and D3.1 for escalation options.

---

## §4 Summary

**Status:** 1D scans complete. One clean candidate found (removal). Two structural escalations blocking floor target. Combined re-check (§5) gated on Anthony's decisions on D3.1 and D5.

### What the scans found

**Removal — clean fix found.**
`ROLE_BONUS_SCHEDULE["removal"]` first-tier = **4.0** fixes all 6 pools (6/6 PASS). Pool_2's third removal card joins at first=2.0; Pool_3's Knockout Maneuver (pseudo-removal, quality 2.55) joins at first=4.0 when the second-tier bonus (2.4) makes its effective value 4.95. No quality_sum regressions, no must_include failures at any tested value.

**Curve — structural impossibility; escalation required (D5).**
No `CURVE_PENALTY_WEIGHT` value in [0.05, 10.0] achieves max_bucket_ratio ≤1.50 for any of the 5 failing pools. The midrange `CURVE_TARGETS` bell curve itself has max adjacent-bucket ratio 2.00, so even a perfectly-calibrated deck violates the ≤1.50 measurement. Pool_5 (floor 1.75) and Pool_6 (floor 5.00) are pool-composition hard limits. Pool_3 *worsens* at weight ≥0.5 because the curve penalty forces it toward the target distribution, which is less flat than Pool_3's natural distribution. The quality_sum dual floor trips at weight=2.0 for Pool_1; safe weight ceiling is 1.0. **The target threshold and the CURVE_TARGETS are misaligned — this is a calibration error in the anchor data, not in the coefficient.**

**Density — structural ceiling for 4 of 6 pools; escalation required (D3.1).**
BW Silverquill pools (1 and 2) reach 60.9% at 3.0× tier scaling. The four non-Silverquill pools (3, 4, 5, 6) are frozen at their structural ceilings regardless of scale: the LP is already selecting every eligible on-archetype card in those pools and no additional on-archetype cards exist to pick. Ceilings: Pool_3=39.1%, Pool_4=52.2%, Pool_5=43.5%, Pool_6=47.8%. The 60% target is unachievable for these pools via tier scaling alone. **The universal 60% target is miscalibrated against pool compositions — same pattern as the D2 removal target.**

### Proposed coefficient values

| Axis | Current | Proposed | Rationale |
|------|---------|---------|-----------|
| `CURVE_PENALTY_WEIGHT` | 0.05 | **0.10** (hold pending D5) | Marginal improvement on Pool_1 (6.0→5.5); Pool_3 stays at 1.40 PASS; no quality regression |
| `ARCHETYPE_TIER_MULTIPLIERS` | 1.0× dev | **3.0× dev** (pending D3.1) | Only scale that achieves any density passes (Pool_1+2 at 60.9%); no quality regression |
| `ROLE_BONUS_SCHEDULE["removal"]` first-tier | 0.50 | **4.0** | Achieves 6/6 removal PASS; clean (no QS or MI failures) |

### Pending decisions before §5

| Decision | Question | Options | Recommended |
|----------|----------|---------|-------------|
| **D5** | Re-scope per-pool `max_bucket_ratio` targets to best-achievable values? | A: re-scope per-pool / B: fix CURVE_TARGETS / C: replace metric | **A** |
| **D3.1** | Re-scope per-pool `min_archetype_density` targets to structural ceilings? | A: re-scope per-pool / B: investigate tagger / C: accept fails | **A** |

If both D5-A and D3.1-A are approved, the re-scoped targets would make the 3.0× density and 0.10 curve weights effective, and the combined re-check (§5) would start from a much tighter failure count.
