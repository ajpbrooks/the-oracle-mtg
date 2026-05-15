# Phase 8 — Validator Gate Report

**Date:** 2026-05-15
**Validator:** oracle-validator subagent (Opus 4.6, read-only)
**Branch:** claude/dreamy-mirzakhani-f0c229
**HEAD at validation:** 3863207
**Harness:** stage3_validate.py run independently by validator (twice; results byte-identical)
**LLM override:** Not available (no API key); harness falls back to deterministic scoring. Structural axes are deterministic and LLM-independent (confirmed `phase_8_investigation.md:89`).

---

## Validator methodology note

The validator re-ran the harness independently rather than relying on `phase_8_report.md`. All structural metrics, quality_sums, must_include counts, and Hamming distances were verified against live code output. Coefficient values in `stage3_lp.py` were read directly (lines 97, 122, 130–138) and confirmed against the D6 table in `phase_8_decisions.md`.

---

## Claim-by-claim verdicts

---

**CLAIM 1 (REQUIRED): Gate 3 floor — aggregate tunable-axis fails ≤6/18 AND per-pool ≤2 on {max_bucket_ratio, min_archetype_density, min_removal_count}.**

EVIDENCE: Validator independently ran harness. Tunable-axis fails: Pool_1=1 (max_bucket_ratio 5.5 > 2.0), Pool_2=1 (max_bucket_ratio 2.5 > 2.0), Pool_3=0, Pool_4=1 (max_bucket_ratio 3.5 > 2.0), Pool_5=0, Pool_6=1 (max_bucket_ratio 5.0 > 2.0). Aggregate = 4/18; per-pool max = 1. Removal axis 0/6 fails. Density axis 0/6 fails. Brief §8 Claim 1 criterion is ≤6/18 aggregate and ≤2/pool — both met. Harness native `STRUCTURAL_FAIL_BUDGET=2` (Phase 6.5 constant) is a different criterion and does not govern Phase 8 phase gate.

VERDICT: **PASS**
CONFIDENCE: **HIGH**
NOTES: The harness OVERALL output says FAIL because of the Phase 6.5 `STRUCTURAL_FAIL_BUDGET=2`. This is expected and documented in `phase_8_report.md §8`. Phase 8 brief §8 Claim 1 uses a different criterion (≤6/18) and is unambiguously met at 4/18.

---

**CLAIM 2 (INFORMATIONAL): Gate 3 stretch — aggregate ≤3/18 AND per-pool ≤1.**

EVIDENCE: Aggregate = 4/18 (> 3/18). Per-pool max = 1 (≤ 1, met). Aggregate condition not met; per-pool condition met.

VERDICT: **FAIL** (informational; non-blocking per brief §8 and phase pass criterion)
CONFIDENCE: **HIGH**
NOTES: The 4 remaining curve failures are pool-composition hard floors confirmed by §4 boundary expansion at weight=5.0 and 10.0. Stretch miss is expected and documented.

---

**CLAIM 3 (REQUIRED): must_include = 100% on all 6 pools.**

EVIDENCE: Validator run Gate 1: `[Gate 1] must_include all-pool: 6/6 -- PASS`. Per-pool: Pool_1 7/7, Pool_2 7/7, Pool_3 6/6, Pool_4 9/9, Pool_5 7/7, Pool_6 7/7. Total: 43/43.

VERDICT: **PASS**
CONFIDENCE: **HIGH**

---

**CLAIM 4 (REQUIRED): Gate 2 dual floor — LP quality_sum ≥ Anthony floor AND ≥ 0.95 × §3b baseline for every pool.**

EVIDENCE: Validator verified all 6 pools against both floors using §3b baseline values from `phase_8_investigation.md:99,114,131,157,172,194` and Anthony floors from `stage3_anchor_pools.json`:

| Pool | LP qs | Anthony floor | Pass? | 0.95× tripwire | Pass? |
|------|-------|--------------|-------|---------------|-------|
| Pool_1 | 145.02 | 140.93 | +4.09 ✓ | 139.69 | +5.33 ✓ |
| Pool_2 | 133.06 | 119.14 | +13.92 ✓ | 127.74 | +5.32 ✓ |
| Pool_3 | 134.18 | 128.99 | +5.19 ✓ | 129.70 | +4.48 ✓ |
| Pool_4 | 151.05 | 146.31 | +4.74 ✓ | 143.50 | +7.55 ✓ |
| Pool_5 | 143.09 | 128.93 | +14.16 ✓ | 135.94 | +7.15 ✓ |
| Pool_6 | 145.08 | 136.74 | +8.34 ✓ | 138.35 | +6.73 ✓ |

Both floors hold on all 6 pools. Tightest margins: Pool_1 +5.33 over tripwire, Pool_2 +5.32 over tripwire.

VERDICT: **PASS**
CONFIDENCE: **HIGH**
NOTES: Assumes §3b baseline values as documented are the correct master-HEAD reference. The LP qs values were independently re-generated.

---

**CLAIM 5 (REQUIRED): Pool_3 LP output achieves ≥1.5 removal_eq; specifically, End of the Hunt AND Knockout Maneuver both in the deck.**

EVIDENCE: Validator extracted Pool_3 deck via harness API. Both "End of the Hunt" (is_removal=True, 1.0 eq) and "Knockout Maneuver" (is_pseudo_removal=True, 0.5 eq) confirmed in Pool_3 deck. Combined removal_eq = 1.5. Harness reports `min_removal_count 1.5 / min 1.5 -- PASS`. LP role_coverage shows `removal: 2` (both cards counted via the D4 plumbing of is_pseudo_removal through ScoredCard).

VERDICT: **PASS**
CONFIDENCE: **HIGH**

---

**CLAIM 6 (REQUIRED): No pool's LP-output-to-Anthony's-deck Hamming distance exceeds 12.**

EVIDENCE: Two distinct metrics in the harness give different answers:

| Pool | hamming_distance() //2 | raw_sym_diff | harness Gate 4 |
|------|----------------------|-------------|----------------|
| Pool_1 | 5 | 10 | OK |
| Pool_2 | 12* | 25 | FLAG |
| Pool_3 | 7 | 14 | FLAG |
| Pool_4 | 8 | 16 | FLAG |
| Pool_5 | 5 | 10 | OK |
| Pool_6 | 8 | 16 | FLAG |

*Pool_2: LP=23 cards, correct_deck=22 cards; harness notes "//2 math undefined; Raw sym diff (25) is the reliable metric."

Under `hamming_distance()` //2: all 6 pools ≤ 12 → claim satisfied.
Under raw_sym_diff: 4 pools (2/3/4/6) exceed 12 → claim not satisfied.

Harness Gate 4 uses `raw_diff > HAMMING_HARD_GATE` and reports FLAG on 4 pools — but explicitly marks this as "context only, not blocking" and does not include Gate 4 in the overall exit-code logic.

VERDICT: **INCONCLUSIVE** — metric definition determines verdict
CONFIDENCE: **MEDIUM**
NOTES: This is the single blocking ambiguity. The claim uses the term "Hamming distance" which in the project's `hamming_distance()` function refers to the //2 value (all ≤12 → PASS). The harness's own Gate 4 uses raw_sym_diff and flags 4 pools, but marks the gate as "(context only, not blocking)" and excludes it from the OVERALL pass criterion. The brief's own Claim 6 description reads: "Context check; framework's threshold for human review" — suggesting it was intended as a soft informational gate, not a hard blocking criterion. However, the brief also marks Claim 6 as REQUIRED in the phase pass criterion, creating tension. **Requires explicit human ruling on which metric the "12" threshold binds to.** See §D7 triage entry in `phase_8_decisions.md`.

---

**CLAIM 7 (REQUIRED): phase_8_investigation.md committed with §3a coefficient inventory (file/line refs) AND §3b per-pool baseline metrics.**

EVIDENCE: File is tracked and clean at HEAD 3863207 (confirmed via git status). §3a "Coefficient Inventory" table (starting line 11) lists every tunable scalar with `file:line` references: `stage3_lp.py:122` (CURVE_PENALTY_WEIGHT), `:131-135` (ARCHETYPE_TIER_MULTIPLIERS S/A/B/C/noise), `:97` (ROLE_BONUS_SCHEDULE removal tiers), plus 15+ additional entries. §3b "Baseline Measurement" section (line 86) has per-pool metric tables for all 6 pools (quality_sum, max_bucket_ratio, min_removal_count, min_archetype_density, required_roles, Hamming, must_include) and an aggregate summary at line 209.

VERDICT: **PASS**
CONFIDENCE: **HIGH**

---

**CLAIM 8 (REQUIRED, expected N/A): Any §5 re-scan documented in phase_8_decisions.md; N/A if no re-scan occurred.**

EVIDENCE: `phase_8_report.md §6` explicitly states "None. No Case B re-scan rule was triggered." `phase_8_decisions.md` documents D1–D6 including the §5 combined coefficient set (D6). Brief §7-D notes marginal-contribution re-scan instrumentation was skipped. The density-target precision fix (0.522→0.521, 0.435→0.434) is documented as a data-calibration fix in both the commit message (df3b315) and the report §6, explicitly distinguished from a coefficient re-scan.

VERDICT: **N/A** (counts as PASS per brief §8 and phase pass criterion)
CONFIDENCE: **HIGH**

---

## Aggregate phase gate

| Claim | Status | Verdict | Confidence |
|-------|--------|---------|------------|
| 1 — Gate 3 floor | REQUIRED | **PASS** | HIGH |
| 2 — Gate 3 stretch | INFORMATIONAL | FAIL (non-blocking) | HIGH |
| 3 — must_include | REQUIRED | **PASS** | HIGH |
| 4 — quality_sum dual floor | REQUIRED | **PASS** | HIGH |
| 5 — Pool_3 removal | REQUIRED | **PASS** | HIGH |
| 6 — Hamming ≤12 | REQUIRED | **INCONCLUSIVE** | MEDIUM |
| 7 — audit trail | REQUIRED | **PASS** | HIGH |
| 8 — re-scan doc | REQUIRED | **N/A (=PASS)** | HIGH |

**OVERALL: INCONCLUSIVE — blocked by Claim 6.**

7 of 8 gate-bearing claims pass cleanly with HIGH confidence on independently regenerated evidence. The gate does not automatically clear because Claim 6 is INCONCLUSIVE pending a metric ruling.

---

## Triage required

**Decision D7** has been logged in `phase_8_decisions.md`. The specific question for Cowork QA / Anthony:

> **Does Claim 6's "Hamming distance ≤ 12" threshold bind to:**
> - **`hamming_distance()` //2 values** (5, 12, 7, 8, 5, 8 — all ≤ 12 → Claim 6 PASS)?
> - **raw symmetric difference** (10, 25, 14, 16, 10, 16 — 4 pools exceed 12 → Claim 6 FAIL)?

Context for the ruling: the brief's Claim 6 description says "Context check; framework's threshold for human review" and the harness marks Gate 4 "(context only, not blocking)." If the intent was always a soft informational threshold, the //2 reading yields PASS with all values ≤ 12 and is consistent with the project's `hamming_distance()` function definition. The raw_diff > 12 flags are expected and documented; they flag pools for human review, not for automatic fail.
