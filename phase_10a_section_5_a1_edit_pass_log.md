# Phase 10a §5 — A1 Edit-Pass Log (TMNT)

**Created:** 2026-06-04 (Cowork). **Editor:** Anthony. **Output under review:** `phase_10a_profiler_outputs/<tmt>_*_screened.json` (branch `phase-10a-profiler-production`, commit `8f6daea`). **Reference deck:** 7-1 WB sneak/Alliance anchor (§3b-ii).

**A1 gate:** edit-pass wall-clock ≤ 30 min = PASS. Finer bands (Phase 9 §3e) for the viability discussion: 30 min–2 hr = workable w/ heavier discipline; 2–8 hr = marginal; >8 hr = pivot signal. **Hard stop at 2 hr** — document blocker, don't burn more time.

> **Contamination note.** Anthony has already seen the §5 verdict (F1 missing Ninja-Sneak archetype; F2 removal over-est). This pass is therefore a *time-to-fix* measure, not a blind-discovery test. The blind-discovery question is answered separately and contamination-proof by the **low_confidence_flag check** in the post-clock section.

---

## Setup (clock NOT running)
- [ ] Screened output accessible (+ raw pre-screen JSON to see what the base_quality screen dropped).
- [ ] 7-1 WB anchor deck open (structural-prior yardstick).
- [ ] TMNT pool / Scryfall handy (tier sanity).
- [ ] "Ship-ready" defined: output you'd hand to Stage 3 LP as the TMNT calibration.

---

## Timed pass

**Start time:** ______   **End time:** ______   **Wall-clock duration:** ______

### Archetype layer
- [ ] Archetype identification correct? Y/N — if N: ___
- [ ] Color pairs correct? Y/N — if N: ___
- [ ] Mechanic summaries accurate? Y/N — notes: ___
- [ ] **WB Ninja-Sneak archetype present?** Y/N — if N, added as: ___

### Card tier fixes
Egregious (S↔C, S↔noise):
- _(card)_: profiler said ___, correct ___, archetype ___

Minor (adjacent tiers):
- _(card)_: profiler said ___, correct ___

### must_include-style accuracy (vs your 7-1 build judgment)
False negatives (your includes, profiler missed):
- _(card)_ in archetype ___

False positives (profiler proposed, not actually a must-include):
- _(card)_ in archetype ___

### Structural prior accuracy (vs 7-1 WB deck)
| Archetype | Profiler density | Actual | Profiler removal | Actual | Notes |
|---|---|---|---|---|---|
| WB (sneak/Alliance) | | | | (your deck) | F2 lives here |
| _(other nominated archetypes)_ | | | | | |

---

## Post-clock — viability data (untimed)

**low_confidence_flag check (contamination-proof catch signal) — ALREADY ANSWERED 2026-06-05 (Cowork, from raw output):**
- **No flag fired on WB removal.** WB Ninja Sneak `removal_density 4.5` was emitted at `confidence: high` with no `low_confidence_flag`. The only removal/build-priority flags were on BG Disappear Food (the success case). → **Silent failure on the novel archetype type confirmed.** A fresh editor would NOT be pointed at the miss by the flag system.
- **Consequence for A1:** the automated catch demonstrably failed, so A1 now measures purely whether the *human* edit pass catches the silent WB over-pricing within ≤30 min. That human-catch result is the load-bearing viability input.

**Fresh-editor judgment:** given the flag result + how obvious the hole was, would a blind editor have caught F1 (missing archetype) and F2 (removal prior)? Honest read: ___

**Qualitative notes** (training-leakage signals, surprises, low_confidence_flags you can speak to — Phase 9 style):
___

---

## A1 verdict
- **Duration:** ______  → **A1: PASS / FAIL** (≤30 min)
- **Viability read from this pass:** ___ (feeds the §5 escalation decision: option (a) continue vs (b) Approach E)
- **Transcribe to:** `phase_10a_investigation.md` §5 (Code) + worksheet Part 4 A1 row.
