# Phase 8 — LP Coefficient Calibration Brief

**Created:** 2026-05-14
**Status:** Draft, awaiting Anthony review before kickoff
**Model recommendation:** Sonnet 4.6 (extended thinking) for implementation; `oracle-validator` subagent (Opus 4.6) for the gate.
**Prerequisite phases:** 6.5 (must_include schema + per-pool lists) and 7 (LP hard constraints + Stage 1 `is_removal` extension) — confirmed on master at `e3f08b7` via PowerShell `git log --oneline -5`.
**Branch:** `phase-8-lp-coefficient-calibration` (worktree)
**Estimated duration:** 1–2 sessions
**New files produced:** `phase_8_investigation.md`, `phase_8_report.md`, `phase_8_decisions.md`

---

## §1 Context

Phase 7 closed two gaps in the calibration framework: hard `must_include` LP constraints and Stage 1 `is_removal` heuristic extension for BG pseudo-removal. Validator outcome: Gate 1 went FAIL→PASS 6/6 (must_include satisfaction now 100%), but Gate 3's removal sub-gate stayed at 3/6 — Pool_3's pseudo_removal classified count moved 0→1.0 yet the LP objective's removal weighting is too weak to actually seat those cards in the build. The Phase 7 validator's Claim 5 FAIL documents this explicitly; it was deferred to this brief by design.

Gate 3's three under-performing sub-gates are now bounded coefficient-tuning problems:

- **Curve:** `max_bucket_ratio` up to 5.5× on some pools; target ≤1.5×. `CURVE_PENALTY_WEIGHT` currently 0.05.
- **Archetype density:** 0.39–0.57 across pools; target ≥0.6. Tier multipliers location and structure TBD by §3a.
- **Removal:** Pool_3 specifically has classified-as-removal cards now (post-Phase 7) but the LP doesn't pick them. Removal weight location TBD by §3a.

The fourth structural sub-gate (role coverage) is **not in scope** for this brief — its direct LP lever (`role_coverage_bonus`) is deferred to v1.1 per the project skill.

---

## §2 Goal

Drive Gate 3 fail count down across the three tunable sub-gates {curve, archetype density, removal} without regressing Gate 1 (must_include 100%) or Gate 2 (quality_sum dual floor). Bounded targets are in §8.

This is a **coefficient-only** phase. Out of scope: schema changes, framework changes, new axes, Stage 1 or Stage 2 modifications, any UI work. The full out-of-scope list is in §9.

---

## §3 Investigation phase (MANDATORY, pre-prescription)

**Discipline note.** Prior briefs in this project have prescribed coefficient changes without first reading the code, producing preflight-caught defects. This brief enforces an investigation-first split: §3a and §3b must be committed before any §4 work begins. If a value in §4 needs to change after §3 is run (because the code looks different than the brief expects), update §4 via a `phase_8_decisions.md` entry, not silently.

### §3a — Coefficient inventory

Read `stage3_lp.py` end-to-end. Produce a coefficient inventory table in `phase_8_investigation.md`:

| Coefficient | File / line | Current value | Term it weights | Physical influence |

Starting list (not exhaustive — enumerate everything tunable):

- `CURVE_PENALTY_WEIGHT`
- Archetype tier multipliers (structure unknown — could be one scalar, S/A/B/C tiers, per-archetype, or other)
- Removal weight (in the objective function)
- Splash tax
- Quality term weighting (needed for §4.1 normalization)
- Any constraint penalty weights (must_include is hard-constraint now per Phase 7, but check for soft penalties elsewhere)
- Any other tunable scalars in the objective or solver setup

**No prescriptions in this step.** Just the table.

### §3b — Baseline measurement

Run `stage3_validate.py` with the four-axis harness on master HEAD (`e3f08b7`), all 6 pools, verbose output. Record in `phase_8_investigation.md`:

**Per pool:**
- Curve `max_bucket_ratio`
- Archetype density (fraction on-archetype)
- Removal count (classified vs. pseudo breakdown if available)
- Role coverage per axis (context only)
- LP output quality_sum
- Anthony's deck quality_sum (for the dual-floor regression check)
- must_include satisfaction (expected 100% post-Phase 7)
- Hamming distance to Anthony's deck (context only)
- Per-pool sub-gate fail count on the 3 tunable axes

**Aggregate:**
- Tunable-axis fail count out of 18 (this is the **baseline** §8 targets are measured against)

If anything in this baseline looks structurally bizarre (e.g., a pool with obvious removal-density issues appearing fine on the metric), pause and write a `phase_8_decisions.md` entry — the harness itself may be the calibration target gone wrong. See §10 risk 5.

---

## §4 Scan methodology — Option B (normalized fractions)

The LP objective sums weighted terms; what matters is *relative* magnitude. Naive 1D scans of raw coefficient values are order-dependent and not interpretable. Option B normalizes against the quality term.

### §4.1 Normalization

From §3a, identify the LP objective's quality term and its current weight `Q_raw`. For all reporting and scanning in this phase, define `Q = 1.0` as the unit and express every other coefficient as a fraction:

```
curve_penalty_frac        = CURVE_PENALTY_WEIGHT / Q_raw
archetype_premium_frac    = <archetype tier weight> / Q_raw
removal_weight_frac       = <removal weight>        / Q_raw
splash_tax_frac           = <splash tax>            / Q_raw
... etc.
```

Document the current normalized values in `phase_8_investigation.md`. This makes statements like "curve penalty is 5% of quality weight" rather than "0.05" — interpretable and order-independent.

Whether to physically refactor `stage3_lp.py` to express coefficients as fractions of a `QUALITY_WEIGHT` constant, or to keep raw values and document the normalization only in the report, is a judgment call. **Recommendation:** physical refactor — makes the report more legible and future tuning easier. Flag dissent in `phase_8_decisions.md` if you prefer to keep raw values.

### §4.2 Scan ranges (starting points)

Starting points only. If a scan terminates at a boundary (best metric at the lowest or highest tested value), expand the range and note the expansion in `phase_8_decisions.md`.

**Curve penalty fraction.** Scan: `{0.05, 0.1, 0.2, 0.5, 1.0, 2.0}` × Q. Target: `max_bucket_ratio ≤ 1.5` on all 6 pools.

**Archetype tier multipliers.** Dimensionality is unknown until §3a. Two conditional sub-options:
- *Single scalar:* scan `{1.0, 1.5, 2.0, 3.0, 5.0}` × Q.
- *Multi-tier (S/A/B/C or similar):* hold tier ratios constant, scale the family. Family multipliers `{1.0×, 1.5×, 2.0×, 3.0×}` of current.

Target: archetype density ≥ 0.6 on all 6 pools. If §3a finds a more complex structure (e.g., per-archetype rather than per-tier), pause and write a `phase_8_decisions.md` entry before scanning — the brief's strategy may need revision.

**Removal weight fraction.** Scan: `{0.1, 0.3, 0.5, 1.0, 2.0, 3.0}` × Q. Target: each pool's LP output picks ≥3 classified-as-removal cards. Pool_3 is the explicit failure case from Phase 7.

**Splash tax and other coefficients.** Leave at current values for this brief unless §3a surfaces something obviously broken. If §3a flags an issue, document in `phase_8_decisions.md`; otherwise defer.

### §4.3 Execution

For each coefficient family in §4.2, in any order:
1. At each scan point, run the harness on all 6 pools.
2. Log per-pool target-metric value and per-pool sub-gate pass/fail.
3. Select the lowest fraction value that:
   - Meets the target metric on the maximum number of pools, AND
   - Doesn't drop must_include satisfaction below 100% on any pool, AND
   - Doesn't violate the quality_sum dual floor on any pool.

If no value meets the target on all 6 pools, select the value that passes the most pools and flag the resistant pools in `phase_8_decisions.md` with a hypothesis (e.g., "Pool_5 archetype density caps at 0.55 because the pool's actual on-archetype card count is bounded by Stage 2 tagging").

---

## §5 Combined re-check (this is the actual pass gate)

After 1D scans select candidate values for curve / archetype / removal, **re-run the harness with all three new values applied simultaneously.** This is what §8 measures.

**Expected risks:**

- *Tighter curve forces lower-quality CMC picks* → quality_sum regression possible.
- *Higher archetype premium pushes removal off-archetype* → removal count regression possible.
- *Higher removal weight over-corrects pools with adequate removal already* → curve regression possible.

**Re-scan rule.** If the combined check regresses exactly one sub-gate, re-scan the regressing axis with the other two fixed at their new values. **One re-scan pass is budgeted.** If a second re-scan would be needed, escalate via `phase_8_decisions.md` — Anthony decides whether to broaden ranges, try a 2D slice, or accept the documented floor.

---

## §6 Files touched

- `stage3_lp.py` — coefficient values updated; optional refactor to express coefficients as fractions of a `QUALITY_WEIGHT` constant.
- `phase_8_investigation.md` — NEW: §3a coefficient inventory + §3b baseline + §4 scan results.
- `phase_8_report.md` — NEW: combined re-check results, validator output, claim-by-claim verdict.
- `phase_8_decisions.md` — NEW: any Anthony-via-chat decisions during the phase, plus pre-locked decisions from §7.

No anchor file changes. No harness changes. No SKILL.md changes during the phase (SKILL update is a separate task documented in §12).

---

## §7 Decision log (locked at brief creation, 2026-05-14)

These were decided in chat between Anthony and Cowork-Claude during brief authorship. Logged here per the project's audit pattern (precedent: Phase 7 Claim 8 INCONCLUSIVE → decision-log entry).

- **Gate 3 target shape.** Stretch: ≤1 fail per pool AND ≤3/18 aggregate. Documented floor: ≤2 fail per pool AND ≤6/18 aggregate. Scope: 3 tunable axes only (curve, archetype density, removal). Role coverage is reported as context, never as a pass gate this brief.
- **Quality_sum regression band.** Dual floor — both must hold per pool: (a) LP quality_sum ≥ Anthony's deck quality_sum (framework hard floor, unchanged), and (b) LP quality_sum ≥ 0.95 × LP quality_sum at master HEAD baseline as measured in §3b (regression tripwire added on top of framework). The banded check ADDS a regression tripwire; it does NOT relax the framework's hard floor.
- **Scan methodology.** Option B — normalize quality term to 1.0; scan all other coefficients as fractions of quality.
- **§3c marginal-contribution instrumentation.** Skipped for this brief. May be revisited if the combined re-check forces multiple re-scans.
- **Phase 7 master state.** Confirmed at `e3f08b7` via PowerShell. Local is 4 commits ahead of `origin/master` (`87bf6b0`) — push before kickoff.

---

## §8 Validator claims

Invoke `oracle-validator` (Opus 4.6, read-only) after the §5 combined re-check passes locally. The validator returns structured CLAIM / EVIDENCE / VERDICT / CONFIDENCE / NOTES output for each claim.

**Claim 1 — Gate 3 floor (REQUIRED).** Aggregate fail count on {curve, archetype density, removal} across 6 pools ≤ 6/18, AND per-pool fail count on those 3 axes ≤ 2 on every pool.
Evidence: `phase_8_report.md` summary table; harness verbose output committed to `phase_8_report.md`.

**Claim 2 — Gate 3 stretch (INFORMATIONAL).** Aggregate fail count ≤ 3/18, AND per-pool fail count ≤ 1.
If Claim 1 PASSES and Claim 2 FAILS, the phase is still passed; Claim 2 only flags stretch achievement.

**Claim 3 — Gate 1 (REQUIRED).** must_include satisfaction = 100% on all 6 pools.

**Claim 4 — Gate 2 dual floor (REQUIRED).** For every pool: LP quality_sum ≥ Anthony's deck quality_sum, AND LP quality_sum ≥ 0.95 × (master-HEAD LP quality_sum from §3b baseline). Both must hold; the binding floor per pool is whichever is higher.

**Claim 5 — Pool_3 removal (REQUIRED).** Pool_3's LP output achieves ≥1.5 removal_eq, requiring both End of the Hunt (hard removal, 1.0 eq) and Knockout Maneuver (pseudo-removal, 0.5 eq) in the deck. Rationale: post-D2-amendment, 1.5 is the physical-maximum removal_eq available in Pool_3; Pool_3 baseline is 1.0/1.5 FAIL and must reach 1.5/1.5 PASS.

**Claim 6 — Hamming context (REQUIRED).** No pool's LP-output-to-Anthony's-deck Hamming distance exceeds 12. Context check; framework's threshold for human review.

**Claim 7 — Audit trail (REQUIRED).** `phase_8_investigation.md` is committed and contains §3a coefficient inventory with file/line refs AND §3b baseline metrics per pool. Without this, scan results aren't reproducible.

**Claim 8 — Re-scan documentation (REQUIRED, expected trivial).** Any §5 re-scan triggered during the phase is documented in `phase_8_decisions.md`. PASS-by-default if no re-scan occurred (validator notes N/A).

**Phase passes if Claims 1, 3, 4, 5, 6, 7, 8 all PASS.** Claim 2 is bonus.

If any required claim FAILs, do not merge to master. Triage via `phase_8_decisions.md` and either re-scope (additional re-scan) or escalate (Anthony decides whether to accept and document, or re-open the brief).

---

## §9 Out of scope

Explicit non-goals:

- `role_coverage_bonus` implementation (deferred to v1.1).
- Stage 2 Silverquill over-firing fix.
- Schema changes (anchor pools or otherwise).
- Pool_2 length asymmetry / `hamming_distance()` `//2` math fix.
- Splash key/no-key environment divergence.
- Adding new axes to the four-axis harness.
- Per-set calibration overlay design.
- Stage 1 `is_removal` further extensions beyond Phase 7.
- UI / Streamlit work.
- Investigation of Pool_3's 0-2 record (record-vs-build is confounded; out of scope by framework).
- Mode A orchestrator design.

If any of these surface as blockers during the phase, write the blocker into `phase_8_decisions.md` and escalate — don't silently expand scope.

---

## §10 Open questions / risks

Honest list of where this brief could break:

1. **Coefficient interaction is the headline risk.** Option B mitigates by giving interpretable scales but doesn't eliminate it. The §5 combined re-check is the real pass gate, not the 1D scan results. Budget for one re-scan; escalate if a second is needed.
2. **Quality_sum dual floor may bind harder than expected.** On a pool where Anthony's quality_sum is close to the current LP baseline, the dual floor leaves little headroom. If this bites multiple pools, document per-pool in `phase_8_decisions.md`; we may need to accept tighter margins or re-scope.
3. **"Best achievable" floor smuggles in subjectivity.** Mitigated by requiring documented hypothesis for resistant sub-gates, but the validator can only check the hypothesis exists, not that it's good. Anthony's review of `phase_8_report.md` is the real quality gate.
4. **Tier multiplier dimensionality is undefined until §3a.** If §3a finds something the brief didn't anticipate (per-archetype rather than per-tier multipliers, or interleaved multipliers), pause and write a decision-log entry before scanning.
5. **The harness itself is the calibration target — if it's wrong, this brief tunes against the wrong target.** Sanity check at §3b: any baseline number that looks structurally bizarre should be flagged before scanning.
6. **Combined re-check may not converge in one pass.** Brief budgets one re-scan. A second re-scan is an escalation; Anthony decides whether to broaden the brief.
7. **LP solver local optima.** Sub-second solves should be near-globally-optimal for this formulation, but log any non-Optimal solver status during scans.
8. **Pool_3 is the trickiest case.** It's been the failure case across Phases 4 and 7. Even with corrected `is_removal` classification, it's possible the pool's underlying card distribution makes ≥3 removal genuinely impossible — in which case Claim 5 fails and the right answer is to escalate and re-scope, not push harder on the coefficient.

---

## §11 Worktree / merge workflow (project convention)

- Create worktree from PowerShell (not Cowork): `git worktree add ../the-oracle-mtg-phase-8 -b phase-8-lp-coefficient-calibration master`
- All implementation, scans, validator gate happen in the worktree.
- Merge to master with `--no-ff` so the phase shows as a visible block in `git log --graph`.
- After merge, push to origin (local is currently 4 commits ahead of origin/master; the Phase 8 merge plus the pre-existing Phase 7 delta should land in one push).
- **Never run git from Cowork.** Hard rule.

---

## §12 Post-phase SKILL.md update (separate Cowork task)

After Phase 8 passes validation and merges, update `oracle-project/SKILL.md`:

- Stage 3 section: new coefficient values, new baseline Gate 3 numbers, Phase 8 entry.
- Next Priorities: remove "LP coefficient calibration" (done). Promote what's next — likely Stage 2 Silverquill over-firing fix, or the queued friend-review document if Stage 3 outputs are now coherent enough to share.
- "Last updated" date stamp.

Note: Phase 6.5 and Phase 7 outcomes are also not yet reflected in SKILL.md as of brief creation (the skill text predates their completion). The post-phase SKILL update should fold all three phases in at once.

---

**End of brief.**
