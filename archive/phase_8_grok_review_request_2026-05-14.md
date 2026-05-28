# The Oracle — Phase 8 Calibration Issue: External Review Request

**Date:** 2026-05-14
**Reviewer:** Grok
**Requester:** Anthony (project owner) + Claude (in-Cowork brief author / QA)
**Feedback style requested:** Direct, critical, realistic. Actively probe for logical holes, weak assumptions, and structural flaws. Cold hard truth over optimism. Supportive in tone, rigorous in analysis — surface problems clearly, not softly.

---

## 1. Project context

The Oracle is a Magic: The Gathering decision and valuation tool with two product modes that share a multi-stage pipeline:

- **Mode A — Build for me.** Take a sealed pool, return a build (colors, archetype, 23-card deck).
- **Mode B — Show me the signals.** Surface card quality, archetype tension, splash candidates, role coverage — let the human decide.

Pipeline stages:
- **Stage 1:** Card quality scoring (rules + LLM override). Calibrated. Mean error 0.82 across 29 anchors.
- **Stage 2:** Color / archetype selection. Calibrated. 5/6 PASS on real-play anchors.
- **Stage 3:** Deck construction via LP. **Currently in calibration (Phase 8).**
- **Stage 4-5:** Sideboard, output. Not started.

Calibration is anchored on six real-play SOS sealed pools that Anthony actually played, with his actual decks as the reference baseline. Records (4-12 total) are documented but NOT used to weight calibration (too many outside variables confound build-vs-outcome signal).

---

## 2. The four-axis calibration framework

The Stage 3 calibration framework was reframed in May 2026 after a prior version's "Hamming-distance-to-Anthony's-deck" gate produced 0/6 PASS and was determined to be measuring similarity, not quality. The reframed framework has four components:

1. **`must_include` (primary pass gate).** Each pool has a curated list of cards the LP MUST include — generated from Anthony's deck's high-quality cards (Stage 1 base_quality ≥ 7.0) with manual review. Captures Anthony's strong choices without forcing his weak choices. Implemented as HARD LP constraints in Phase 7.

2. **`quality_sum` (quality gate).** LP output's Stage 1 quality_sum must be ≥ Anthony's deck quality_sum per pool. Catches LP making genuinely worse builds. For Phase 8, an additional regression tripwire was added: also ≥ 0.95 × current LP baseline quality_sum (dual floor — both must hold).

3. **Structural gate (four axes):** absolute structural metrics within per-pool derived bands:
   - Curve shape (max_bucket_ratio metric)
   - Removal count (removal_eq metric, weighting hard removal at 1.0 and pseudo-removal at 0.5)
   - Archetype density (% of deck that's on-archetype)
   - Role coverage (out of scope for Phase 8; deferred to v1.1)

4. **Hamming distance** — reported as context, not a pass gate. Hamming > 12 triggers human review.

The framework's central design philosophy is that **Anthony's reference decks are the calibration baseline** for quality_sum and must_include. Universal targets were used for the structural gates in Phase 8 — that's the issue we're escalating to you.

---

## 3. Phase 8 brief overview

**Goal:** Tune three LP coefficient families to drive Gate 3 (structural) fail count down without regressing Gates 1 or 2.

**Coefficients in scope:**
- `CURVE_PENALTY_WEIGHT` (currently 0.05)
- Archetype tier multipliers (S=1.50 through noise=0.95, multi-tier family)
- Removal role bonus schedule (first-tier 0.50, second-tier 0.30, schedule scales proportionally)

**Pass targets:**
- Floor: ≤6/18 fails across 3 tunable axes × 6 pools; ≤2 per pool
- Stretch: ≤3/18; ≤1 per pool
- Role coverage out of scope (no LP lever this brief)

**Methodology:** Investigation-first. §3a coefficient inventory + §3b baseline measurement BEFORE any scans. Option B normalization (express coefficients as fractions of quality term Q, where Q_raw = 1.0 implicit). 1D scans, then combined re-check. One budgeted re-scan on regression.

**Prerequisites achieved:**
- Phase 6.5: must_include schema 1.2 + per-pool lists + four-axis harness. 7/7 validator PASS.
- Phase 7: hard LP must_include constraints + Stage 1 `is_removal` extension for BG pseudo-removal. Gate 1 FAIL→PASS 6/6; Gate 3 removal Claim 5 FAIL (deferred to Phase 8).

---

## 4. Investigation findings (mid-phase, pre-§4)

**§3a coefficient inventory (relevant findings):**
- `CURVE_PENALTY_WEIGHT = 0.05` — value verified at stage3_lp.py:122.
- Archetype tier multipliers form a S/A/B/C/noise family with values from 1.50 down to 0.95 (so the family spans both above and below the 1.0 neutral baseline).
- Removal role bonus: 0.50 for first removal card picked, 0.30 for second, schedule continues.
- **No explicit `QUALITY_WEIGHT` constant** — Q_raw = 1.0 implicit. Option A (raw scans) and Option B (normalized scans) operationally equivalent.

**§3b baseline (pre-rescope):** 3/6 removal fails (Pool_2, Pool_3, Pool_5).

**Decision D2 (Anthony approved):** Re-scope Pool_3 and Pool_5 removal targets from universal 3.0 to physical-max achievable values. Pool_3 has max removal_eq = 1.5 (End of the Hunt 1.0 + Knockout Maneuver 0.5 pseudo). Pool_5 has max ≥1.0 (Unsubtle Mockery only). Cowork QA caught that D2 originally set Pool_3 target at 1.0 (current achievement) rather than 1.5 (physical max); amended to 1.5 in D2.1 to force the LP to also pick Knockout Maneuver.

**Decision D4 (Anthony approved):** Plumb `is_pseudo_removal` field through ScoredCard. Phase 7 added the classification at Stage 1 but it wasn't carried through to the LP's input representation, leaving the LP blind to pseudo-removal even after Phase 7. Fixed in D4 by adding the field to ScoredCard and updating `_detect_roles()` to fire on `(is_removal OR is_pseudo_removal)` with equal weighting. This was a code change beyond the brief's "coefficient-only" mandate; flagged as a scope expansion.

**Authoritative pre-§4 baseline:** 13/18 fails (5 curve + 2 removal + 6 density). Floor target ≤6/18 (need to drop 7 fails); stretch ≤3/18 (need to drop 10).

---

## 5. §4 1D scan results

### Scan 1 — Curve penalty weight

Scan range: {0.05, 0.10, 0.20, 0.30, 0.50, 1.0, 2.0}; boundary-expanded to 10.0.

**No scan value achieves max_bucket_ratio ≤ 1.5 on any failing pool.**

Two root causes confirmed:

**Cause 1 — target/metric internal inconsistency.** The midrange CURVE_TARGETS bell curve `{1:2, 2:4, 3:6, 4:5, 5:4, 6:2}` (what the LP is told to aim for) has built-in max adjacent-bucket ratio = 2.00 (transitions 2↔4 at the low end, 4↔2 at the high end). Even a deck PERFECTLY MATCHING the LP's curve target would fail the harness's ≤1.5 gate. The LP's optimization target and the harness's measurement gate are calibrated against inconsistent distributions.

**Cause 2 — pool composition hard floors.** Pool_5 stuck at 1.75 at any weight. Pool_6 stuck at 5.00. Pool_3 actually WORSENS from 1.40 (PASS) to 2.33 (FAIL) at weight ≥0.5 — the penalty pulls Pool_3 toward the bell-curve target, which has worse adjacent ratios than Pool_3's natural distribution.

Quality_sum: one regression at weight=2.0 for Pool_1. Safe zone: weight ≤1.0.
must_include: 100% throughout.

**Escalation D5 raised** — three options pending Anthony decision:
- D5-A: Per-pool re-scope of curve targets to each pool's best-achievable max_bucket_ratio.
- D5-B: Fix the harness metric from ≤1.5 to ≤2.0 to restore consistency with the LP's curve target.
- D5-C: Drop curve penalty entirely (framework-level change; deferred).

Proposed holding value pending D5: 0.10 (marginal Pool_1 improvement; Pool_3 stays at 1.40 PASS at this weight).

### Scan 2 — Archetype tier family multipliers (deviation scaling)

Deviation scaling means: multipliers scale their deviation from 1.0 baseline, not absolute value. So 2× scaling takes S=1.50 (deviation +0.50) to S=2.00 (deviation +1.00), and noise=0.95 (deviation -0.05) to noise=0.90 (deviation -0.10).

| Scale | Pools passing density ≥60% |
|---|---|
| 1.0× (current) | 0/6 |
| 1.5× | 0/6 |
| 2.0× | 0/6 |
| 3.0× | 2/6 (Pool_1=60.9%, Pool_2=60.9%) |

**Pools 3, 4, 5, 6 are structurally capped below 60%.** The LP is already selecting every available on-archetype card in those pools — no coefficient scaling can add cards that don't exist in the pool. Achievable ceilings: Pool_3=39.1%, Pool_4=52.2%, Pool_5=43.5%, Pool_6=47.8%.

Quality_sum: no failures. must_include: 100%.

**Escalation D3.1 raised** — per-pool re-scope of density targets to achievable ceilings recommended.

Proposed value pending D3.1: 3.0× (only value that achieves any passes).

### Scan 3 — Removal weight first-tier (proportional schedule scaling)

| First-tier value | Pools passing removal target |
|---|---|
| 0.50 (current) | 4/6 |
| 1.00 | 4/6 |
| 2.00 | 5/6 (Pool_2 fixed — third hard removal joins) |
| 3.00 | 5/6 |
| 4.00 | 6/6 (Pool_3 fixed — Knockout Maneuver joins) |

No quality_sum failures at any scan point, including 4.0. must_include 100% throughout. The D4 plumbing fix proved essential: Pool_3 fixes specifically via Knockout Maneuver, which is a pseudo-removal card that was invisible to the bonus pre-plumbing.

**Candidate value: first-tier=4.0** (only clean 6/6 PASS).

### Combined effect (without target re-scoping)

Applying removal=4.0 + density=3.0× + curve=0.10 yields:
- 13/18 → 9/18 fails (5 curve structural + 0 removal + 4 density structural)
- Still above ≤6/18 floor target.

**The floor target is not achievable via coefficient tuning alone.** Hitting ≤6/18 requires resolving D5 (curve) and D3.1 (density) structural escalations.

---

## 6. The pattern under the findings

All three brief structural targets (curve ≤1.5, density ≥60%, removal ≥3) turned out to be partially or fully infeasible:
- Removal: already rescoped per pool in D2/D2.1 to physical maxima (1.5 Pool_3, 1.0 Pool_5, 3.0 others).
- Curve: needs either metric fix (D5-B) or per-pool re-scope (D5-A).
- Density: needs per-pool re-scope (D3.1) or framework change.

**The cold-truth diagnosis:** The brief's universal structural targets were unvalidated assumptions — set based on the brief author's (Claude's) intuition without checking them against (a) the LP's own optimization target shapes or (b) the actual card compositions of each pool. The investigation-first discipline caught all three, but the brief had real authoring defects.

---

## 7. Current proposed path forward

**For D5 (curve):** D5-B (metric fix) preferred over D5-A (per-pool re-scope). The metric/target inconsistency is a framework calibration error and should be fixed at the framework level, not buried under per-pool rescoping. After the metric fix, Pool_3 and Pool_5 would PASS at their natural distributions; Pools 1, 2, 4, 6 would still fail (max_bucket_ratios 6.0, 5.0, 3.5, 5.0 — well above the new 2.0 gate), so curve tuning still does real work. The pool-composition hard floors at 5.0+ for pools 1, 2, 6 likely remain even at the relaxed gate; those might need a secondary per-pool consideration after the metric fix.

**For D3.1 (density):** D3.1-A (per-pool ceiling) is defensible because the pools genuinely lack on-archetype cards. Tautology risk acknowledged: rescoping to current ceilings makes the test trivially passing for those pools and erases the structural gate's ability to detect future improvements. Mitigation: flag the broader framework concern for a follow-up brief.

**For removal:** first-tier=4.0 confirmed.

**Framework-level concern (post-Phase 8):** Universal structural targets weren't validated against pool reality or framework internals. The principled long-term fix may be **benchmarking structural gates against Anthony's reference deck per pool** (curve ≤ Anthony's curve, density ≥ Anthony's density), mirroring how the framework already uses Anthony's deck as the reference for `quality_sum` and `must_include`. The LP would be required to match-or-beat Anthony's structural choices, not arbitrary universal numbers. This is candidate framework redesign work for a post-Phase 8 brief.

---

## 8. Questions for Grok

1. **D5 options.** Are there options for curve we haven't considered beyond A/B/C? Is D5-B (metric fix) the right call, or are we underweighting some consideration? Is the underlying CURVE_TARGETS bell-curve shape itself suspect (do sealed players actually want a 6-card pile at CMC-3 vs. flatter)?

2. **D3.1 tautology risk.** Per-pool density ceilings unblock Phase 8 but make the test trivially passing for the affected pools. Is this acceptable as a pragmatic Phase 8 unblock, or does the tautology risk warrant halting Phase 8 and redesigning the structural framework first?

3. **Anthony's-deck benchmark idea.** Is benchmarking structural gates to Anthony's reference deck per pool a sound framework direction, or are there fundamental issues with treating Anthony's deck as a structural reference? Anthony has explicitly stated his decks have weak utility/engine mixes — this is the reason quality_sum (his deck as floor) and must_include (his strong picks only) are designed conservatively. Does a structural benchmark inherit those weaknesses?

4. **General critique.** What are we missing? What looks structurally wrong about this entire phase? Anthony brought you in for a second opinion specifically because the brief had three structural target defects in a row — we want to know if the path forward is more of the same kind of error or if there's a cleaner reframing we haven't seen.

5. **Anthony's own thoughts.** Anthony will be adding his own perspective separately. Treat his input as a third independent voice.

We'll bring your response back to Anthony, treat it as a peer review, and the three of us (you, me, Anthony) iterate to a path forward.

---

## 9. Reference file list

If you need to dig into specifics, the supporting files are:

- `SKILL.md` (project context)
- `calibration_framework_2026-05-15.md` (four-axis framework)
- `phase_8_lp_coefficient_calibration_brief.md` (Phase 8 brief)
- `phase_8_decisions.md` (D1 through D5)
- `phase_8_investigation.md` (§3a + §3b + §7.1 post-D2 baseline)

Anthony will share these alongside this document.

---

**End of review request.**
