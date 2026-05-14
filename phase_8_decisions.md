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

---

*Last updated: 2026-05-14 (§3a/§3b investigation complete; D2 pending Anthony decision)*
