# D-4 N=2 Type-Accuracy Measurement (2026-06-16, Cowork)

**Scope:** the deferred D-4 measurement (D10b-6 → D10c-9 agenda item 3), now that ratified labels exist for two sets. Measures profiler `archetype_type` accuracy at N=2 (TMNT + Marvel). **Disposition: do NOT bank a headline accuracy number — the measurement as constituted is largely circular. Its real value is diagnostic.** Cold-truth findings below.

## Inputs
- **Emitted types:** canonical committed runs — TMNT `tmt_*172620Z.json` (post-Change-2b), Marvel `msh_*150313Z.json`.
- **Ratified labels:** `acceptance_manifest.json` → `C10c-2.reference_labels_by_color_pair` (TMNT) + `MSH-2.reference_labels_by_color_pair` (Marvel).
- **Independent baselines:** TMNT pre-tune run `tmt_*143713Z.json`; `C10c-2.baseline_by_color_pair`; Marvel Grok triangulation (D10c-9).

## F1 — The naive measurement is circular (20/20 is hollow)
Canonical emitted vs ratified labels: **TMNT 10/10, Marvel 10/10.** But a programmatic identity check shows **the ratified labels ARE the canonical model output** (`emitted == ref` is `True` for both sets). That is by construction:
- **TMNT** was tuned *to* the labels — Change 2b (D10c-6) was a prompt edit on exactly the synergy-payoff↔midrange "define-vs-ride" boundary that moved the run from 8/10 to 10/10 vs the locked labels.
- **Marvel** labels were ratified *from* the emissions — D10c-9: all 10 = the model's output, Anthony Rule-4 accepted (Grok agreed on 9).

So "emitted vs ratified" measures **self-consistency, not accuracy.** 20/20 certifies nothing about correctness.

## F2 — The only genuinely independent signals
| Signal | Result | Independence caveat |
|---|---|---|
| TMNT pre-tune (`143713Z`) vs locked labels | **8/10** | Then *fit* to 10/10 via Change 2b → TMNT is no longer a held-out test |
| Marvel emitted vs Grok triangulation (D10c-9) | **9/10 agree** | Grok is another LLM, not lived play; cards are pre-release/spoiler |

Net genuinely-independent evidence ≈ **one fit set + one same-model-family cross-check.** Honestly this is closer to **N≈1** of independent accuracy data than N=2.

## F3 — Convergent failure mode (the useful diagnostic)
Every independent miss/dispute lands on the **same boundary: `synergy-payoff` ↔ `midrange`, on U/B value-engine shells.**
- TMNT pre-tune misses: **WU** + **UB** (both synergy-payoff read as midrange).
- Marvel lone Grok dispute: **UB** Villain Connive (synergy-payoff, Grok leaned otherwise; Anthony ruled type correct).

Positive read: one localized soft spot, **no hidden second failure mode** across 20 calls. Negative read: because both sets stress the *same* boundary, the "N=2" gives less novelty coverage than the count implies — Marvel did not exercise a new failure region.

## F4 — Confidence calibration gap (sharpest weakness)
`type_confidence` does **not** track the boundary risk:

| Call | Type | type_confidence | Status |
|---|---|---|---|
| TMNT UB | synergy-payoff | **high** | pre-tune MISS (was midrange) |
| Marvel UB | synergy-payoff | **high** | Grok-contested |
| TMNT WU | synergy-payoff | medium | pre-tune MISS |
| Marvel WG | midrange | high | Grok flagged removal-low |

UB is **high-confidence in both sets** yet is the single most-contested / formerly-wrong call. So **Trigger 7 (forces a flag on `novel` OR low confidence) would not fire on the classifier's actual soft spot.** The safety net validated in D10c-10 is real, but it does not cover the synergy-payoff↔midrange boundary — that risk is currently silent (high-confidence). Confidence distribution overall: TMNT 7 high / 2 med / 1 low; Marvel 9 high / 1 med.

## F5 — Cross-link to the lead item
UB being **high-confidence, correct-type `synergy-payoff`** is exactly why the removal ceiling fired hard (6.0→2.0) and why the fix is the **ceiling, not the type** (D10c-9, and the §3 ceilings homework 2026-06-16). The type classifier is confident and right on UB; the bug is downstream. Consistent across both analyses.

## Disposition & recommendations
1. **Do not report a type-accuracy rate from this pass.** The defensible statements are narrow: pre-tune TMNT was 8/10; Marvel agreed with Grok 9/10; no second failure mode surfaced; the residual risk is the synergy-payoff↔midrange boundary on value-engine shells.
2. **A real N=2 number needs a held-out anchor.** When Anthony plays Marvel (6/19 prerelease / 6/23 Arena), **lock lived type labels BEFORE re-reading the model output**, then compare — that yields the first genuinely independent label set and upgrades MSH-2 from spoiler-derived to lived.
3. **Confidence-calibration gap (F4) is the actionable weakness, but the obvious patch is low-precision.** Forcing a flag on the synergy-payoff↔midrange boundary is the parked "Trigger-7-to-`medium`" idea (D10c-3), which fired at **2/6 precision** on TMNT (alarm fatigue). So: gap is real, clean fix is not yet in hand → keep parked, revisit with the lived Marvel anchor. Anchors before formulas.

## Method note
Comparison script joined committed artifacts to the manifest label stores by `color_pair`; identity check (`emitted == ref`) is what exposed F1. Reproducible from the committed runs + manifest; no pipeline mutation.

---

## LIVED UPDATE (2026-06-25, Cowork — recommendation #2 executed)

Recommendation #2 above (lock lived Marvel type labels **before** re-reading model output) is now **done** — Anthony played Marvel sealed 6/23–6/25 and filled `marvel_lived_label_capture_worksheet.md` blind to the model output, then Cowork compared to `MSH-2`. Full record: `phase_10c_decisions.md` **D10c-11**.

**Outcome (consistent with this doc's F1 disposition — no headline rate banked):**
- Raw token agreement 2/10 (UB, RG) — but token-match is the wrong yardstick; adjudicated against emitted `removal_density` + mechanic_summary.
- **Zero clear misses.** All 10 model type calls correctly identify the mechanics/anchors; every disagreement is a defensible alternate mode on the synergy-payoff↔midrange↔control spectrum (this doc's F3 boundary, exactly).
- After Anthony's Rule-4 weigh-in: only **WU** (lived control, ↑removal) and **WG** (lived synergy-payoff, ↓removal) remain genuinely consequential, and they point opposite ways → **no systematic bias.** UG reversed to agree (synergy-payoff/2.0).
- **F4 update (the confidence-calibration weakness):** UB was lived-confirmed `synergy-payoff` — so UB's high-confidence is now *correct* on lived play, not "high-confidence but wrong." The F4 worry was about TMNT-UB being a pre-tune miss; the Marvel-UB high-confidence call holds up lived. The residual F4 risk (synergy-payoff↔midrange high-confidence on value shells) is **not refuted** but is one notch less alarming on the UB exemplar.
- **Independence caveat (honest):** still NOT a clean held-out test — Anthony ratified these labels on 6/14 (D10c-9). Divergence-despite-exposure (8/10 tokens) makes the lived reads credibly his own, but the appropriate framing remains "lived re-derivation," not "blind accuracy." Net independent evidence is still ≈ N≈1, as F2 warned.
- **Canonical labels unchanged** (Anthony Rule-4): MSH-2 stays; lived sheet recorded as signal, not ground truth.
- **New finding routed out:** Anthony's multi-modality observation (a pair supports multiple archetypes → a single per-pair type/ceiling is mis-specified) → `phase_10c_color_pair_ceilings_investigation_brief.md` F6, flagged framework-relevant.
