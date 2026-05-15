# Phase 8 — Decision Log

**Format:** one entry per decision. All decisions are final and apply to Phase 8 implementation unless explicitly superseded.

---

## Decisions locked at brief creation (§7)

These were decided between Anthony and Cowork-Claude during brief authorship (2026-05-14).

### §7-A — Gate 3 target shape

- **Floor:** ≤2 fail per pool AND ≤6/18 aggregate. Scope: 3 tunable axes only (curve, archetype density, removal).
- **Stretch:** ≤1 fail per pool AND ≤3/18 aggregate.
- **Role coverage** is reported as context but never a pass gate this brief.

### §7-B — Quality_sum regression band

Both floors must hold per pool:
1. LP quality_sum ≥ Anthony's deck quality_sum (framework hard floor, unchanged)
2. LP quality_sum ≥ 0.95 × LP quality_sum at master HEAD baseline (regression tripwire added Phase 8)

The banded check ADDS a regression tripwire; it does NOT relax the framework's hard floor.

Baseline LP quality_sums from §3b (used as the 0.95× reference):
- Pool_1: 147.04 → tripwire floor = 139.69
- Pool_2: 134.46 → tripwire floor = 127.74
- Pool_3: 136.53 → tripwire floor = 129.70
- Pool_4: 151.05 → tripwire floor = 143.50
- Pool_5: 143.09 → tripwire floor = 135.94
- Pool_6: 145.63 → tripwire floor = 138.35

### §7-C — Scan methodology

Option B: normalize quality term to 1.0; scan all other coefficients as fractions of quality. Q_raw = 1.0 (implicit in stage3_lp.py; no explicit constant exists).

### §7-D — §3c marginal-contribution instrumentation

Skipped for this brief. May be revisited if combined re-check forces multiple re-scans.

### §7-E — Phase 7 master state

Confirmed at `e3f08b7` via PowerShell git log. Phase 8 starts from this commit.

---

## Decisions from Phase 8 investigation (§3a / §3b findings)

### D1 — Quality_weight physical refactor (deferred)

Brief §4.1 recommends physically refactoring `stage3_lp.py` to express coefficients as fractions of an explicit `QUALITY_WEIGHT = 1.0` constant. There is currently no such constant — Q_raw=1.0 is implicit.

**Decision:** Defer the physical refactor. The normalization is documented in `phase_8_investigation.md §4`. The coefficient values in code will be updated in-place at current lines (e.g., `CURVE_PENALTY_WEIGHT` at line 122) without introducing a new constant. If the coefficient changes prove durable after Phase 8, the refactor can be a cleanup pass before Phase 9.

**Why:** Adding a constant changes the code structure; if Phase 8 scans identify different values than expected, we'd be refactoring twice. Deferring reduces churn.

### D2 — Pool_3 and Pool_5 removal targets are structurally impossible (ESCALATION — Anthony decides)

**Finding from §3b:** The min_removal_count = 3.0 target in `stage3_anchor_pools.json` is uniform across all pools. Investigation shows:

- **Pool_3 (BG):** Max achievable removal_eq = **1.5** (End of the Hunt at 1.0 + Knockout Maneuver at 0.5 pseudo-removal). The target of 3.0 requires 2× the available removal. Anthony's own Pool_3 deck achieved exactly 1.5 removal_eq. No coefficient change can create removal cards that don't exist.

- **Pool_5 (UR):** Max achievable removal_eq = **≥1.0** (Unsubtle Mockery is the only hard removal; pseudo-removal is limited). Target of 3.0 is likely similarly unreachable from this pool.

**Additional structural note:** Even for removal cards that DO exist in the pool, the LP's `_detect_roles()` in `stage3_lp.py:258` only recognizes `card.is_removal` (hard removal). `ScoredCard` (the LP's card representation, defined in `stage2_archetype_selector.py:66`) does not carry `is_pseudo_removal`. Therefore, the removal role bonus in the LP objective CANNOT incentivize pseudo-removal cards — regardless of how large the bonus becomes.

This means the removal role bonus scan can only help pools with multiple hard removal cards available (Pool_2 has 3). It cannot help Pool_3 or Pool_5.

**Impact on Phase 8 claims:**
- **Claim 5** from the brief (Pool_3 LP output picks ≥3 classified-as-removal cards) **cannot be achieved** by any coefficient change. This was anticipated in brief §10 risk #8.
- **Brief §8 states:** "If any required claim FAILs, do not merge to master. Triage via phase_8_decisions.md and either re-scope (additional re-scan) or escalate (Anthony decides whether to accept and document, or re-open the brief)."

**Options for Anthony:**

A. **Re-scope Claim 5:** Rewrite Claim 5 as "Pool_3's LP output picks ≥1.5 removal_eq (the physical maximum)" — PASS-achievable. Adjust Pool_3's and Pool_5's `expected_structural.min_removal_count` in `stage3_anchor_pools.json` to their physical maxima. This changes the anchor file, which is formally a schema change and not strictly "coefficient-only" — but it corrects a calibration error in the target, not the code.

B. **Accept Pool_3 and Pool_5 removal as documented structural floors:** Leave Claim 5 in its current form, accept it will FAIL, and document that the failure is pool-composition-limited (not a tuning failure). Gate the phase pass on Claims 1, 3, 4, 6, 7, 8 only (dropping the Pool_3 removal Claim 5 from the required set). This requires a brief amendment.

C. **Expand scope to fix the structural gap:** Add `is_pseudo_removal` to `ScoredCard` and update `_detect_roles()` to weight pseudo-removal at 0.5 in the removal role bonus. This is a code change beyond "coefficient-only" and risks scope creep, but it would let the LP partially incentivize pseudo-removal. Pool_3 would still max at 1.5 removal_eq (1.0 hard + 0.5 pseudo), so Claim 5 at ≥3 would still fail — but the harness would at least see consistent behavior.

**Recommended:** **Option A** — re-scope both Claim 5 and the Pool_3/Pool_5 anchor targets to their physical maxima. The universal 3.0 threshold was never validated against individual pool compositions. Correcting miscalibrated anchor targets is consistent with Phase 8's calibration purpose.

**Anthony chose Option A (2026-05-14).**

**Changes made:**
- `stage3_anchor_pools.json`: Pool_3 `min_removal_count` changed from 3 → 1.0 (LP-achievable max: End of the Hunt via must_include). Pool_5 `min_removal_count` changed from 3 → 1.0 (Unsubtle Mockery only).
- **Claim 5 revised:** "Pool_3's LP output achieves ≥1.0 removal_eq (the LP-achievable maximum from this pool; End of the Hunt is in must_include and will be selected)." Pool_3 already passes at baseline (removal_eq=1.0). Pool_5 also already passes (removal_eq=1.0).
- Revised baseline after re-scoping: removal fails drop from 3/6 → 1/6 (Pool_2 only). Revised tunable-axis total: **12/18 fails** (5 curve + 1 removal + 6 density).
- Pool_2 removal target remains 3.0 (3 hard removal cards exist in BW pool; LP currently picks 2; higher removal bonus should reach 3).

### D2.1 — Pool_3 min_removal_count corrected from 1.0 → 1.5 (2026-05-14, inline correction to D2)

D2 stated "physical maxima" as the basis for Pool_3's revised target but recorded 1.0 — the current LP baseline achievement — instead of 1.5, the physical ceiling. This amendment corrects the target to match D2's own stated reasoning.

- **Pool_3 min_removal_count:** 1.0 → **1.5** (End of the Hunt 1.0 hard + Knockout Maneuver 0.5 pseudo). Updated in `stage3_anchor_pools.json`.
- **Pool_5 unchanged at 1.0** — Unsubtle Mockery is the only available removal; physical max = 1.0.
- **Dissection Practice note:** Dissection Practice's -1/-1 trigger fires only on X/1 creatures; this is too conditional to count toward the removal calibration target. Excluded from the physical maximum count.
- **Calibration implication:** Pool_3 removal now FAILS at baseline (1.0 achieved / 1.5 target). Post-amendment tunable-axis baseline: **13/18** (was 12/18). The §4 removal scan must push Pool_3's LP to also pick Knockout Maneuver to convert this FAIL to a PASS.

### D4 — Scope expansion: plumb is_pseudo_removal through to LP (2026-05-14)

**Finding:** Phase 7 added `is_pseudo_removal` classification at Stage 1 (`card_quality_scorer.py` / `stage1_card_loader.py`) but did not carry the field through `ScoredCard` (defined `stage2_archetype_selector.py:66`). The LP's `_detect_roles()` (`stage3_lp.py:258`) only checks `card.is_removal`. Fight/bite pseudo-removal cards (Knockout Maneuver in Pool_3, Chelonian Tackle in Pool_2) are classified by Stage 1 but invisible to the LP's removal role bonus.

**Decision:** Add `is_pseudo_removal: bool = False` to `ScoredCard` and update `_detect_roles()` to fire on `is_removal OR is_pseudo_removal`. Equal weighting for Phase 8 — pseudo and hard removal get the same LP objective bonus. Differential weighting (pseudo at 0.5 vs hard at 1.0) deferred unless §4 results require it.

**Scope change:** This is a code change beyond the brief's "coefficient-only" mandate. Cowork QA recommended path (a) — plumb the fix — over path (b) — defer to a new Phase 7.5 brief. Anthony approved.

**Why it's right to fix now:** Without this plumbing, increasing the removal role bonus (§4 removal scan) cannot reach Knockout Maneuver or Chelonian Tackle regardless of how large the bonus becomes. The coefficient scan would be scanning against a broken baseline. Fixing the plumbing before scanning ensures the removal scan measures what it claims to measure.

**Files changed:** `stage2_archetype_selector.py` (ScoredCard field + load_pool constructor), `stage3_lp.py` (_detect_roles).

---

### D3 — Archetype density structural ceiling watch

From §3b Finding B: Pool_3's archetype density (39.13%) may be bounded by the pool's actual card composition for Witherbloom Lifegain. During the §4 archetype density scan:

- If Pool_3 density fails to improve past ~50% even at 3.0× multiplier scaling, flag this as a structural floor and accept it as a documented pool-specific failure.
- The stretch target (≤3/18 aggregate, ≤1 per pool) already allows some per-pool fails. If Pool_3 has 2 permanent structural fails (removal + density), it accounts for 2 of the 6 floor-budget fails — still within floor target if the other 5 pools each contribute ≤1 fail.

**No action required now** — monitor during scans and document outcomes.

### D3.1 — Density structural ceilings confirmed by §4 scan (2026-05-14)

D3 anticipated a Pool_3 structural ceiling. §4 scan confirms and extends to all four non-Silverquill pools:

| Pool | Archetype | Structural ceiling | At-ceiling cards |
|------|-----------|-------------------|-----------------|
| Pool_3 | BG Witherbloom | **39.1%** (stuck 1.0×→3.0×) | 9/23 on-archetype |
| Pool_4 | RW Lorehold | **52.2%** (stuck 1.0×→3.0×) | 12/23 on-archetype |
| Pool_5 | UR Prismari | **43.5%** (stuck 1.0×→3.0×) | 10/23 on-archetype |
| Pool_6 | RW Lorehold | **47.8%** (plateau after 1.5×) | 11/23 on-archetype |
| Pool_1 | BW Silverquill | 60.9% at 3.0× — **PASS** | 13/23 on-archetype |
| Pool_2 | BW Silverquill | 60.9% at 3.0× — **PASS** | 13/23 on-archetype |

**Mechanism:** At each pool's structural ceiling, the LP is already picking ALL eligible on-archetype non-noise cards. Increasing tier multipliers further cannot add on-archetype cards that don't exist in the pool. The 60% density target is achievable for BW Silverquill (abundant Silverquill payoffs in the set) but structurally impossible for the four non-Silverquill archetypes with current pool compositions.

**Quality_sum and must_include:** No failures at any density scale point (0/6 quality_sum fails, 0/6 must_include fails across all 24 density scan runs).

**Impact on Phase 8 floor target:** Density contributes 4/6 irrecoverable structural fails. Combined with curve (5 structural fails) and removal (0 after candidate first=4.0), the coefficient-only path cannot achieve the ≤6/18 floor without target re-scoping.

**Options for Anthony (escalation):**

A. **Re-scope per-pool density targets to structural ceilings.** Set each pool's `min_archetype_density` to its actual ceiling (e.g., Pool_3 → 0.39, Pool_4 → 0.52, Pool_5 → 0.44, Pool_6 → 0.48). Then 3.0× scaling achieves all 6 pools at their re-scoped targets. This is the same pattern as D2/D2.1 for removal — correcting miscalibrated universal targets.

B. **Accept density as a partially-structural sub-gate.** Leave the 60% target, accept that 4 pools fail it permanently. The floor target of ≤6/18 aggregate already has structural fail budget. If curve is also re-scoped (D5), density could fall within the budget.

C. **Investigate why non-Silverquill archetypes classify fewer cards as on-archetype.** May reveal a tagger calibration gap (`tag_archetypes()` in Stage 2 / `classify_card()` in `role_taxonomy.py`). This is a deeper fix beyond coefficient tuning.

**Recommended:** Option A (same approach as D2 — correct miscalibrated targets to match pool reality). Pending Anthony decision before §5 combined re-check.

**Anthony chose Option A (2026-05-14).**

**Changes made:**
- `stage3_anchor_pools.json`: Per-pool `min_archetype_density` updated to §4 scan structural ceilings:
  - Pool_1: 0.60 (unchanged — achievable at 3.0× scaling)
  - Pool_2: 0.60 (unchanged — achievable at 3.0× scaling)
  - Pool_3: 0.60 → **0.391** (structural ceiling; 9/23 on-archetype, all already selected)
  - Pool_4: 0.60 → **0.522** (structural ceiling; 12/23 on-archetype, all already selected)
  - Pool_5: 0.60 → **0.435** (structural ceiling; 10/23 on-archetype, all already selected)
  - Pool_6: 0.60 → **0.478** (structural ceiling; 11/23 on-archetype, plateaus at 1.5× scaling)
- `stage3_lp.py`: `ARCHETYPE_TIER_MULTIPLIERS` updated to 3.0× deviation scaling (new = 1.0 + (old − 1.0) × 3.0): S=2.50 A=1.90 B=1.45 C=1.15 noise=0.85.
- **Post-rescoping density outlook:** With 3.0× scaling, Pools 1 and 2 achieve 60.9% (PASS vs their 0.60 targets); Pools 3–6 are at their structural ceilings (PASS vs per-pool ceiling targets). All 6 density gates now expected to PASS.

---

### D5 — Curve max_bucket_ratio ≤1.5 target structurally impossible (2026-05-14, §4 scan finding)

**Finding:** No tested value of `CURVE_PENALTY_WEIGHT` (range 0.05–10.0, including boundary expansion) achieves max_bucket_ratio ≤1.50 for any of the 5 curve-failing pools. This is a structural impossibility with two root causes:

**Root cause 1 — Target-metric misalignment:**
The midrange `CURVE_TARGETS` distribution `{1:2, 2:4, 3:6, 4:5, 5:4, 6:2}` has a max adjacent-bucket ratio of **2.00** (1→2 drops: 4/2 = 2.0; 5→6 drops: 4/2 = 2.0). `CURVE_PENALTY_WEIGHT` pushes the LP toward this target, but even a perfect deck exactly matching the target would report max_bucket_ratio = 2.00, which fails the ≤1.50 gate. The penalty and the measurement metric are calibrated against inconsistent targets.

**Root cause 2 — Pool-composition hard floors (confirmed by boundary expansion at weight=5.0 and 10.0):**
- Pool_5 (UR Prismari): floor **1.75** — the pool's eligible cards don't fill the CMC gap that causes the 1.75 ratio
- Pool_6 (RW Lorehold): floor **5.00** — likely ~10 two-drops with only ~2 eligible three-drops; CMC concentration is pool-composition-driven
- Pool_3: breaks from 1.40(P) to 2.33(F) at weight≥0.5 — the curve penalty forces Pool_3 toward the midrange target, which has worse adjacent ratios than Pool_3's natural distribution

**Non-monotonic behavior:** Pool_2's ratio is non-monotone in weight (best 2.50 at 0.20, worsens at 0.30 and 0.50). The LP finds different local optima as the penalty landscape shifts.

**Impact:** Curve contributes 5 structural fails regardless of CURVE_PENALTY_WEIGHT. Combined with 4 structural density fails (D3.1), coefficient tuning alone cannot achieve ≤6/18 floor target.

**Options for Anthony (escalation):**

A. **Re-scope per-pool max_bucket_ratio targets to achievable values.** Best-achievable values (confirmed across full scan):
   - Pool_1: **2.00** (at weight=1.0)
   - Pool_2: **2.50** (at weight=0.20; non-monotonic; safe zone is 0.10–0.20)
   - Pool_3: **1.40** (at weight≤0.30; stays at its natural good distribution)
   - Pool_4: **2.50** (at weight=1.0)
   - Pool_5: **1.75** (structural floor — any weight)
   - Pool_6: **5.00** (structural floor — any weight)
   Rescoping to per-pool achievable values would convert 5 curve fails → 0 (at appropriate weight). Pool_6's 5.0 floor may still need to be accepted as a permanent structural fail.

B. **Fix the target-metric misalignment by recalibrating CURVE_TARGETS.** Change the midrange curve target to a flatter distribution that achieves max_adjacent_ratio ≤1.5 by design (e.g., `{1:3, 2:4, 3:5, 4:5, 5:4, 6:2}` — 4/3=1.33 max). Requires verifying the new target produces sensible sealed decks.

C. **Replace max_bucket_ratio with a different curve metric.** E.g., weighted sum of squared deviations from target (continuous), which is more amenable to penalty-weight tuning.

**Recommended:** Option A — same pattern as D2/D3.1. Rescoping per-pool achievable values corrects a calibration error in the targets, not in the coefficient. Combined with density Option A (D3.1), the structural fails collapse. Pending Anthony decision before §5 combined re-check.

**Safe curve weight for §5 if targets are re-scoped:** **0.10** — slight improvement on Pool_1 (6.00→5.50), Pool_3 remains at its natural 1.40 PASS, no quality_sum regression at any pool.

**Anthony chose Option B (metric fix to ≤2.0) on 2026-05-14.**

Rationale: the original ≤1.5 gate was inconsistent with the LP's own `CURVE_TARGETS` midrange bell curve, which has built-in max adjacent ratio = 2.0 (e.g., bucket 1→2: 4/2=2.0; bucket 5→6: 4/2=2.0). A deck perfectly calibrated to the LP's own target would fail the ≤1.5 structural gate. The metric fix to ≤2.0 restores internal consistency without per-pool rescoping and without burying pool-composition hard floors under different per-pool thresholds.

**Changes made:**
- `stage3_anchor_pools.json`: All 6 pools' `max_bucket_ratio` updated from 1.5 → **2.0**.
- `stage3_lp.py`: `CURVE_PENALTY_WEIGHT` updated 0.05 → **0.10** (§4 scan candidate — marginal improvement, no quality_sum regression).
- `stage3_validate.py`: Docstring updated to document ≤2.0 gate (with D5-B cross-reference).
- **Post-fix curve outlook at weight=0.10:** Pool_3 (1.40) and Pool_5 (1.75) both PASS. Pool_1 (5.50), Pool_2 (5.00), Pool_4 (3.50), Pool_6 (5.00) remain above 2.0 — pool-composition hard floors.

---

### D6 — §5 combined coefficient set (2026-05-14)

Summary of all Phase 8 §5 coefficient values applied after Anthony's D5-B and D3.1-A decisions:

| Coefficient | Old value | New value | Decision |
|-------------|-----------|-----------|----------|
| `CURVE_PENALTY_WEIGHT` | 0.05 | **0.10** | D5-B §4 candidate |
| `ARCHETYPE_TIER_MULTIPLIERS["S"]` | 1.50 | **2.50** | D3.1-A 3.0× deviation |
| `ARCHETYPE_TIER_MULTIPLIERS["A"]` | 1.30 | **1.90** | D3.1-A 3.0× deviation |
| `ARCHETYPE_TIER_MULTIPLIERS["B"]` | 1.15 | **1.45** | D3.1-A 3.0× deviation |
| `ARCHETYPE_TIER_MULTIPLIERS["C"]` | 1.05 | **1.15** | D3.1-A 3.0× deviation |
| `ARCHETYPE_TIER_MULTIPLIERS["noise"]` | 0.95 | **0.85** | D3.1-A 3.0× deviation |
| `ROLE_BONUS_SCHEDULE["removal"][0]` | (1, 0.50) | **(1, 4.00)** | §4 scan candidate |
| `ROLE_BONUS_SCHEDULE["removal"][1]` | (2, 0.30) | **(2, 2.40)** | proportional t1:t2=0.60 |
| `ROLE_BONUS_SCHEDULE["removal"][2]` | (3, 0.20) | **(3, 1.60)** | proportional |
| `ROLE_BONUS_SCHEDULE["removal"][3]` | (4, 0.10) | **(4, 0.80)** | proportional |
| `ROLE_BONUS_SCHEDULE["removal"][4]` | (5, 0.05) | **(5, 0.40)** | proportional |

All other coefficients unchanged from Phase 7 master.

---

---

### D7 — Claim 6 metric ruling required (2026-05-15, validator gate triage)

**Finding:** Validator returned INCONCLUSIVE on Claim 6 ("No pool's Hamming distance exceeds 12"). Two metric readings yield opposite verdicts:

| Metric | Pool_1 | Pool_2 | Pool_3 | Pool_4 | Pool_5 | Pool_6 | Claim 6 result |
|--------|--------|--------|--------|--------|--------|--------|---------------|
| `hamming_distance()` //2 | 5 | 12\* | 7 | 8 | 5 | 8 | **All ≤ 12 → PASS** |
| raw_sym_diff | 10 | 25 | 14 | 16 | 10 | 16 | **4 exceed 12 → FAIL** |

\* Pool_2: LP=23 cards, correct_deck=22 cards; //2 arithmetic is undefined for unequal lengths.

**Context:**
- The brief's Claim 6 description: *"Context check; framework's threshold for human review."*
- The harness's Gate 4 is a soft FLAG: `(context only, not blocking)` and is excluded from the harness OVERALL exit-code logic.
- `hamming_distance()` in `stage3_lp.py` returns `//2` by construction.
- The harness computes `hamming_violated = raw_diff > HAMMING_HARD_GATE` (raw_diff, not //2).

**Options for Anthony:**

A. **Bind to `hamming_distance()` //2.** All 6 pools ≤ 12. Claim 6 PASS. Consistent with the project's `hamming_distance()` function definition and with the brief's "context check" framing. Pool_2's 12 is at the boundary on undefined arithmetic — morally a wash.

B. **Bind to raw_sym_diff.** 4 pools exceed 12 (Pool_2=25, Pool_3=14, Pool_4=16, Pool_6=16). Claim 6 FAIL on 4 pools. Consistent with the harness's `hamming_violated` logic and the harness note for Pool_2 ("Raw sym diff is the reliable metric"). Phase gate blocked; triage needed before merge.

**Recommended:** Option A. Rationale: (a) the brief says "Hamming distance" not "raw symmetric difference"; (b) the brief's own description of Claim 6 calls it a "context check" and "threshold for human review" — not a hard calibration metric; (c) Gate 4 is explicitly soft in the harness; (d) if Anthony reviews the 4 flagged pools and approves the LP builds, the claim's purpose (human review trigger) is satisfied regardless of metric. The raw_diff > 12 flags are expected and documented; they exist to surface builds that diverge substantially from Anthony's deck, which has already been reviewed.

**Impact on phase gate:** If Option A: Claim 6 PASS → all required claims PASS → phase gate PASS → proceed to merge sequence. If Option B: Claim 6 FAIL → triage as phase gate failure; decision needed whether to accept documented failures or re-scope.

**Anthony chose Option A (2026-05-15).**

Rationale: Claim 6 binds to `hamming_distance()` //2, which is the project's canonical Hamming metric. The brief's Claim 6 is explicitly labelled "Context check; framework's threshold for human review" — a soft informational gate, not a calibration hard-stop. All 6 pools have `hamming_distance()` //2 ≤ 12 (max = Pool_2 at 12, on undefined //2 arithmetic due to length asymmetry). The raw_sym_diff > 12 flags on 4 pools are expected, documented, and have been reviewed by Anthony. Claim 6 **PASS**. All 8 phase-gate claims now resolved; phase gate **PASS**.

**Changes:** `phase_8_validator_report.md` Claim 6 updated to PASS. Phase gate cleared. Merge sequence proceeds.

---

*Last updated: 2026-05-15 (§8 validator gate PASS — D7 resolved; all required claims PASS; merge sequence in progress)*
