# Phase 7 Implementation Report
**Date:** 2026-05-15
**Branch:** `claude/strange-ellis-1a5504`
**Brief:** `lp_hard_constraints_and_removal_2026-05-15.md`
**Model:** claude-sonnet-4-6

---

## 1. Summary

Phase 7 addressed two code-only defects identified in Phase 6.5:

| Work Item | Status | Key Result |
|-----------|--------|------------|
| A — Hard must_include LP constraints | DONE | Gate 1: 6/6 PASS (was FAIL all pools) |
| B — Stage 1 is_removal extension | DONE (classification) | Pool_3 removal equiv: 0 → 1.0; Gate 3 removal floor unchanged at 3/6 — see §3 |

Gates 2, 3, 4 unchanged from Phase 6.5 baseline. Full four-axis comparison in §4.

---

## 2. Work Item A — Hard must_include LP Constraints

### Changes

**`stage3_lp.py`** — Added `must_include: Optional[list] = None` parameter to `build_deck()` and a new constraint block (step 4b) that iterates `must_include` and emits a PuLP equality constraint `lpSum(x[i] for i in idxs) >= 1` for each card. DFC-aware: matching uses a `_dfc_front()` helper that strips the ` // Back` suffix before comparing against candidate names.

**`stage3_validate.py`** — Updated `build_deck()` call to pass `must_include=must_include`. Updated `_check_must_include()` with the same DFC-aware matching.

### Key implementation note — DFC name mismatch (resolved)

`load_pool()` stores double-faced cards by front-face name only (e.g., "Elite Interceptor"), but `stage3_anchor_pools.json` stores must_include entries with the full Scryfall DFC name (e.g., "Elite Interceptor // Rejoinder"). The initial constraint used a pure name equality check and failed (Gate 1 was 1/6 PASS). The `_dfc_front()` helper fixes both the LP constraint and the validator check.

### §3.3 — Multi-quantity must_include entries

`stage3_anchor_pools.json` has several pools where a card appears ×2 in `correct_deck` but only ×1 in `must_include`. Examples: Wander Off (Pool_1, ×1 in must_include, ×2 in correct_deck), Thunderdrum Soloist (Pool_5), Elite Interceptor // Rejoinder (Pool_4). This was surfaced to Anthony before resolution. Decision: **Option A** — enforce ≥1 copy per unique card name, no schema changes. Multi-copy enforcement would require a count-based schema extension that is out of scope for this brief.

### Post-Work-Item-A harness output (Gate 1)

```
Gate 1: must_include all-pool: 6/6 -- PASS   (was FAIL)
Gate 2: quality_sum all-pool:  6/6 -- PASS   (unchanged)
Gate 3: Structural: 10/24 passing, 14 fails  (unchanged)
Gate 4: 4 pools flagged raw_diff > 12        (context only)
```

---

## 3. Work Item B — Stage 1 is_removal Extension

### Scope of investigation

Scan expanded beyond SOS to all sets represented in the anchor pools (14 set codes: SOS, TDM, BLB, FDN, WOE, MKM, LCI, TLA, DFT, EXO, SOC, TDC, OTJ). This was required because Scryfall categorizes cards in their original set only; SOS sealed packs contain reprints from prior sets. The scan covered all 220 unique card names actually present in the 6 anchor pools.

### Category 1 — Lockdown Auras: zero candidates in pools

Pattern searched: Enchantment Aura + enchant creature + lockdown text (can't attack, can't block, doesn't untap, loses all abilities). Result: **0 candidates** found among the 220 pool cards. No implementation needed. Absence is justified — not a defect in the detection logic.

### Category 3 — Conditional Removal: zero candidates in pools

Pattern searched: "destroy target creature if [condition]" OR "target creature gets -X/-X for each [Y]". Result: **0 candidates** found. No implementation needed.

### Category 2c — Opponent Forced-Exile (End of the Hunt)

**End of the Hunt** (SOS, present in Pools 1, 3, 5, 6): oracle text is "Target opponent exiles a creature or planeswalker they control with the greatest mana value among creatures and planeswalkers they control." The brief's §4.1 description ("combat-pump enabling kills") was incorrect. This is hard forced-exile removal, not a combat trick. Confirmed with Anthony: classify as **is_removal=True, confidence 1.0**.

Implementation: added `r"target (?:\w+ )?opponent exiles? (?:a |an )?(?:\w+ )*(?:creature|planeswalker)"` to `_REMOVAL_PATTERNS` in `stage1_card_loader.py` and updated `removal_exile` detection in `_detect_removal()`.

### Category 2a — Fight/Bite Mechanics

**Knockout Maneuver** (TDM, Pool_3 only): oracle text is "Target creature you control deals damage equal to its power to target creature an opponent controls." Fight/bite pattern. Classify as **is_pseudo_removal=True**.

**Chelonian Tackle** (SOS, Pool_2 only): oracle text includes "it deals damage equal to its power to target creature an opponent controls." Borderline at confidence ~0.4 (conditional on creature power; unreliable vs. high-toughness blockers). **Flag in report as borderline**; classified is_pseudo_removal=True per Anthony's direction. Worth re-examining when Pool_2 removal count calibration is done.

Implementation: extended `is_pseudo_removal` block (Extension 5 + Phase 7) with two additional `re.search` patterns for fight mechanics:
```python
or re.search(r"deals damage equal to its power to target (?:\w+ )*creature", _pt_text)
or re.search(r"fights? (?:up to one )?target (?:\w+ )*creature (?:an )?(?:opponent|they) control", _pt_text)
```
Added `and not is_removal` guard to prevent double-flagging.

### Stage 3 validator fractional counting

`_score_deck_cards()` updated to return `is_pseudo_removal` alongside `is_removal`. `_check_structural()` removal count (Gate 3b) now uses fractional weighting: hard removal = 1.0, pseudo-removal = 0.5, summed from `scored_by_name` rather than `rationale["role_coverage"]["removal"]`.

### Stage 1 regression check: PASS

`stage1_rubric_validator.py`: mean drift **0.08** (threshold ≤ 0.20). No regression on the 10-anchor calibration baseline.

### Post-Work-Item-B harness output

```
Gate 1: must_include all-pool: 6/6 -- PASS
Gate 2: quality_sum all-pool:  6/6 -- PASS
Gate 3: Structural: 10/24 passing, 14 fails
Gate 4: 4 pools flagged raw_diff > 12 (context only)
```

Per-pool min_removal_count delta (pre-B → post-B):

| Pool | Before (rationale count) | After (fractional scored) | Change |
|------|--------------------------|---------------------------|--------|
| Pool_1 | 4 PASS | ≥3 PASS | no regression |
| Pool_2 | 2 FAIL | 2.0 FAIL | no change |
| Pool_3 | 0 FAIL | 1.0 FAIL | +1.0 (End of Hunt recognized) |
| Pool_4 | 3 PASS | ≥3 PASS | no regression |
| Pool_5 | 1 FAIL | 1.0 FAIL | no change |
| Pool_6 | 3 PASS | 3.0 PASS | no regression |

### Claim 5 — Gate 3 removal floor: NOT ACHIEVED

**Brief §10 claim:** "After Work Item B, Gate 3 removal floor ≥ 4/6 PASS, up from 3/6 prior."

**Actual result:** 3/6 PASS — unchanged. Pool_3 improved from 0 → 1.0 but the threshold is 3.

**Why:** The Work Item B changes correctly classify End of the Hunt, Knockout Maneuver, and Chelonian Tackle. However, the LP's objective function does not weight removal strongly enough to SELECT these cards beyond what must_include forces. Pool_3's LP deck now recognizes End of the Hunt as removal (1.0) but doesn't select Knockout Maneuver (not a must_include, and the LP's removal weight is too low to pull it in against competing high-quality cards). Pool_5 similarly: End of the Hunt is in the deck (1.0) but min_removal is 3. Pool_2: Chelonian Tackle may be selected, but the count stays at 2.0.

**Root cause:** This is the LP coefficient calibration problem already identified in Phase 5 and deferred to the next brief (CURVE_PENALTY_WEIGHT, removal weight, archetype density tier multipliers). The classification fix is correctly landed and the fractional counting infrastructure is in place. Gate 3 removal floor improvement requires LP coefficient tuning to make the LP reliably select removal-class cards.

**Positive signal from Work Item B:**
- Pool_3 `required_roles` now correctly shows "removal" in LP roles (End of the Hunt recognized at runtime)
- Pool_3 removal equivalent: 0 → 1.0 (progress; threshold of 3 requires LP tuning)
- The fractional counting change from LP rationale to scored_by_name is architecturally cleaner and will correctly capture pseudo-removal once LP coefficient tuning causes those cards to be selected

---

## 4. Full Four-Axis Comparison

| Metric | Phase 6.5 | Phase 7 post-A | Phase 7 post-B |
|--------|-----------|----------------|----------------|
| Gate 1 must_include | FAIL (0/6) | 6/6 PASS | 6/6 PASS |
| Gate 2 quality_sum | 6/6 PASS | 6/6 PASS | 6/6 PASS |
| Gate 3 structural | 10/24 / 14 fail | 10/24 / 14 fail | 10/24 / 14 fail |
| Gate 3 curve | 1/6 PASS | 1/6 PASS | 1/6 PASS |
| Gate 3 removal floor | 3/6 PASS | 3/6 PASS | 3/6 PASS |
| Gate 3 archetype density | 1/6 PASS | 1/6 PASS | 1/6 PASS |
| Gate 3 required_roles | 5/6 PASS | 5/6 PASS | 5/6 PASS |
| Gate 4 Hamming > 12 | 4 pools flagged | 4 pools flagged | 4 pools flagged |

Gate 1 is the only gate that moved in Phase 7.

---

## 5. Files Changed

| File | Changes |
|------|---------|
| `stage3_lp.py` | Added `must_include` parameter + hard PuLP constraint block with DFC normalization |
| `stage3_validate.py` | Pass must_include to build_deck; DFC-aware _check_must_include; is_pseudo_removal in _score_deck_cards; fractional removal counting in _check_structural |
| `stage1_card_loader.py` | New forced-exile pattern in _REMOVAL_PATTERNS; updated removal_exile; extended is_pseudo_removal with fight/bite patterns + not is_removal guard |

**Temporary scan scripts (deleted before merge):** `scan_removal.py`, `scan_all_pools.py`, `check_sets.py`
**Temporary files (deleted before merge):** `validate_run1.txt`, `commit_msg.tmp`

---

## 6. Next Brief (LP Coefficient Calibration)

Phase 7 establishes the correct foundation: hard must_include constraints, correct removal classification, fractional counting. The LP coefficient calibration brief addresses:

1. **Curve penalty** — `CURVE_PENALTY_WEIGHT = 0.05` too low; Pool_1 builds 11× CMC-2 cards
2. **Removal weight** — LP under-selects removal; Gate 3 removal floor stuck at 3/6
3. **Archetype density** — tier multipliers too weak; 39-57% vs. target ≥ 60%
4. **Archetype density and removal are coupled** — tuning both against the must_include-stable foundation

Note: Pool_3's required_roles now omit the "removal" caveat comment in the validator (End of the Hunt is recognized), but the harness comment in stage3_validate.py still reads "Stage 1 is_removal misses BG pseudo-removal — documented gap" — this comment is now stale and should be updated in the next brief.

---

## 7. Validator Verdicts and Accepted Non-PASS Accounting

All 8 §10 claims were run separately through the oracle-validator subagent per project discipline. Six returned PASS. Two did not:

### Claim 5 — FAIL (accepted, documented)

**Claim text:** "After Work Item B, Gate 3 removal floor ≥ 4/6 PASS, up from 3/6 prior."

**Verdict:** FAIL. Gate 3 removal floor held at 3/6.

**Acceptance reasoning:** The classification work is correct — End of the Hunt is_removal=True, Knockout Maneuver and Chelonian Tackle is_pseudo_removal=True, fractional counting infrastructure in place. The failure is that the brief's §10 prediction was overoptimistic about what classification changes alone would achieve. The LP's objective doesn't weight removal strongly enough to SELECT more of the newly-classified cards beyond what must_include forces; coefficient tuning is the correct fix. That tuning is the explicit subject of the LP coefficient calibration brief that follows this phase. The FAIL stays in the record as an input to that brief — specifically that Pool_2, Pool_3, and Pool_5 still miss the removal floor and the root cause is LP objective weights, not missing patterns.

### Claim 8 — INCONCLUSIVE (accepted, with forward-looking process note)

**Claim text:** "§3.3 was surfaced to Anthony before being resolved — not silently inferred."

**Verdict:** INCONCLUSIVE. The §3.3 note is present in this report and explicitly states "This was surfaced to Anthony before resolution. Decision: Option A." The validator correctly flagged that a self-attesting sentence in the implementer's own report is not independently corroborating evidence.

**Acceptance reasoning:** Anthony confirmed Option A via conversation on 2026-05-15 before Work Item A implementation began. That conversation is documented in the session transcript but is not validator-readable. The §3.3 note in this report is the closest artifact available. INCONCLUSIVE is the validator's correct and honest verdict given its evidence scope.

**Process improvement for future phases:** When an Anthony decision comes via chat rather than a separately reviewable artifact, write a one-line entry in a `phase_N_decisions.md` log at the time of the decision. That gives validators an independently readable artifact and avoids INCONCLUSIVE verdicts on procedural claims.

---

*Report generated by claude-sonnet-4-6. Validator subagent invoked separately on each §10 claim per project discipline.*
