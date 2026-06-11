# Phase 10b-B — Anchor-Validation Analysis (extreme-flag floor numbers)

**Created:** 2026-06-11 (Cowork). **Purpose:** Derive the directional-prior *extreme-flag floor numbers* from Anthony's reference decks per the calibration-authority principle — **if any of Anthony's defended builds trips a proposed floor, the floor is wrong** (D10a-11). This is the anchors-before-formulas dependency for the 10b-B implementation brief. Floor *shapes* came from Grok (2026-06-05, structural-priors-directional consult); the *numbers* are validated/corrected here against real decks.

**Method:** All 7 reference decks (6 SOS `correct_deck`s from `stage3_anchor_pools.json` + the TMNT 7-1 from `phase_10a_section_3b_ii_DRAFT.md`) scored for CMC curve and creature count from local Scryfall `oracle_cards.json` (every card resolved; zero misses). Removal counts are the authoritative `anthony_removal_eq` values from `profiler/validate_a7.py` (D10a-6, Stage 1 scoring of Anthony's decks); TMNT removal = 3.0 (the A3 recount, including Turncoat Kunoichi).

---

## §1 The measured anchors

| Deck (record) | n | creatures | removal_eq | CMC: 1↓ / 2 / 3 / 4 / 5 / 6↑ |
|---|---|---|---|---|
| Pool_1 BW Silverquill (0-2) | 23 | 12 | 5.5 | 5 / 8 / 4 / 4 / 2 / 0 |
| Pool_2 BW+R Silverquill (0-2) | 22 | 13 | 3.0 | 2 / 7 / 3 / 6 / 3 / 1 |
| Pool_3 BG Witherbloom (0-2) | 23 | 14 | 1.5 | 4 / 6 / 6 / 5 / 0 / 2 |
| Pool_4 RW Lorehold (1-2) | 23 | 13 | 3.0 | 4 / 9 / 7 / **0** / 2 / 1 |
| Pool_5 UR Prismari (1-2) | 23 | 15 | **1.0** | 2 / 8 / 7 / 4 / 2 / 0 |
| Pool_6 RW Lorehold (2-2) | 23 | 14 | 4.0 | 4 / 9 / 5 / 1 / 4 / 0 |
| **TMNT BW Sneak (7-1)** | 23 | 17 | 3.0 | 2 / 6 / 8 / 3 / 2 / 2 |

Records shown for context only — per project principle they don't weight calibration. **Note the asymmetry that matters for this analysis:** the 6 SOS decks are defended *reference builds* with mediocre records (0-2 to 2-2); the TMNT 7-1 is the one deck with a *winning* record. The winning deck (TMNT) has a smooth curve and clears every proposed floor. Anthony's *other defended builds are spiky* — and that is where Grok's proposed floors break.

---

## §2 Floor-by-floor validation vs. Grok's proposed shapes

### 2.1 Removal floor — Grok proposed ~1.5–2.0 (lower for evasive/tempo). **VERDICT: too high. Corrected to < 1.0.**

- **Pool_5 (UR Prismari) = 1.0 removal → TRIPS a 1.5 or 2.0 floor.** This is a defended Anthony build, and Prismari is precisely Grok's "evasive/tempo" exception case (a spells/tempo shell that wins on card advantage and evasion, not removal).
- **Pool_3 (BG Witherbloom) = 1.5 → sits exactly on a 1.5 floor** (trips if the test is `≤1.5`). BG is *not* tempo — so the "lower-for-tempo" carve-out wouldn't even protect it.
- A universal removal extreme-flag at 2.0 flags **two of six** SOS reference decks; at 1.5 it flags **one and grazes a second.**

**Because archetype-specific floors are DEFERRED** (they depend on the not-yet-validated archetype-TYPE classifier — D-4), the universal floor can't lean on a "tempo exception" yet. So the universal number must be set low enough that Pool_5's defended 1.0 does **not** trip it. **Recommended universal removal extreme-flag: fires when `removal_eq < 1.0`** — i.e., it catches a genuinely removal-*less* build, not a removal-*light* one. When the type classifier is validated, a higher archetype-specific floor for control-leaning pairs can be layered back (10b deferred item).

> This is the Phase-8 unvalidated-targets anti-pattern recurring: Grok's *shape* (removal matters, less for tempo) is right; the *numbers* (1.5–2.0) are too aggressive against Anthony's actual decks. Anchor-validation catches it exactly as designed.

### 2.2 Curve flags — Grok proposed: (a) ~10+ in one bucket, OR (b) zero 2–4 CMC playables, OR (c) adjacent-bucket ratio > 3.5–4.0. **VERDICT: (a) and (b) hold; (c) must be DROPPED.**

- **(a) "~10+ in one bucket"** — the largest single bucket across all 7 decks is **9** (Pool_4 and Pool_6, both at CMC-2). None reach 10. Safe, but only 1 slot of headroom. **Recommend setting the flag at ≥ 11** (headroom over the observed max) so a legitimately 2-heavy aggro curve doesn't trip.
- **(b) "zero across the entire 2–4 CMC band"** — every deck has 14–18 cards in the 2–4 band; the minimum is well clear. Safe as a true-breakage signal. **Keep.**
- **(c) "adjacent-bucket ratio > 3.5–4.0"** — **AS PROPOSED (raw ratio, threshold 3.5–4.0) THIS TRIPS THREE OF SIX SOS REFERENCE DECKS:**
  - **Pool_4 (1-2):** CMC-3 = 7, CMC-4 = **0** → raw 3→4 ratio is infinite. Flags hard.
  - **Pool_6 (2-2, Anthony's best SOS record):** CMC-3 = 5, CMC-4 = 1 → raw 5.0 > 4.0. Flags.
  - **Pool_3 (0-2):** CMC-4 = 5, CMC-5 = **0** → raw 4→5 ratio infinite. Flags.

  Real sealed curves are *spiky* — a deck legitimately runs zero 4-drops or a single 5-drop because that's what the pool offered. A **raw** ratio can't be salvaged by raising the threshold: the empty-bucket cases (Pool_4, Pool_3) divide by zero and stay infinite at any cutoff.

  **DECISION (Anthony, 2026-06-11): keep the flag, but smooth it.** Use a **smoothed adjacent ratio = (max(a,b)+1)/(min(a,b)+1)** over adjacent buckets, **flag when > 10.0**. Measured smoothed maxima across the 7 defended decks: Pool_4 = **8.00** (binding), Pool_6 = 5.00, Pool_3 = 6.00, all others ≤ 3.00; TMNT = 2.33. A `> 10.0` cutoff clears all seven with ~25% headroom over the binding Pool_4 case. (Tightest-clearing alternative: `> 9.0`, ~1.0 headroom — rejected as too tight against a future spiky-but-valid build.)

  **Honest characterization of what this flag now catches:** at `> 10.0` it rarely fires *independently* of the single-bucket `≥ 11` flag. Its distinct catch is a **mid-curve spike of ~8–10 cards on one CMC with an empty adjacent bucket** (e.g., 9 at CMC-3, 0 at CMC-2 and CMC-4 → smoothed 10.0) — a "all my midrange stacked on exactly one slot" pathology that sits just under the single-bucket threshold. That is a real, narrow backstop; it is not a general curve-smoothness gate, and it is deliberately not one (smoothness is not what wins — three of Anthony's defended builds are spiky and fine).

### 2.3 Creature floor — Grok proposed < 10 in non-control. **VERDICT: holds.**

- Minimum creature count across all 7 decks is **12** (Pool_1); TMNT tops out at 17. A `< 10` flag never fires on any defended build (2 slots of headroom). **Keep `< 10` for non-control.** (The "non-control" qualifier is itself archetype-type-dependent → couples to the deferred classifier; until then apply `< 10` universally, since even the most spell-dense SOS deck, Pool_5 at 15 creatures, clears it comfortably.)

---

## §3 Recommended validated floors (for Anthony to confirm before they enter the 10b-B brief/prompt)

| Axis | Grok proposed | **Anchor-validated recommendation** | Why changed |
|---|---|---|---|
| Removal | floor 1.5–2.0 (lower for tempo) | **flag if `removal_eq < 1.0`** (universal); archetype-specific higher floors deferred to post-classifier | Pool_5 (1.0) + Pool_3 (1.5) are defended builds that trip 1.5–2.0 |
| Curve — single bucket | ~10+ | **flag if any bucket ≥ 11** | observed max is 9 (Pool_4/Pool_6); want headroom |
| Curve — empty mid | zero 2–4 CMC | **keep: flag if 2–4 CMC band is empty** | safe; true-breakage signal |
| Curve — adjacent ratio | raw > 3.5–4.0 | **keep but smooth: flag if (max+1)/(min+1) > 10.0** | raw trips 3/6 (incl. div-by-zero); smoothed >10 clears all 7 w/ headroom |
| Creatures | < 10 non-control | **keep: flag if creatures < 10** | min is 12; 2 slots headroom |

**Net:** of Grok's five proposed flag-shapes, two survive unchanged (empty-mid, creature floor), one is kept with a number bump (single-bucket → ≥11), one number is materially lowered (removal 1.5–2.0 → <1.0), and one is kept but **reformulated** (adjacent-ratio: raw → smoothed, threshold → >10.0). With these settings, **none of Anthony's seven defended decks trips any extreme-flag** — which is the pass condition for the 10b-B validation gate (re-run the anchors under relaxed priors; confirm `must_include` + `quality_sum` still hold and no anchor trips a flag).

---

## §4 Caveats / what this does NOT establish

- **Floor numbers are not proven set-agnostic** (Grok's own carried risk). They're validated against SOS + TMNT only. Extreme-design sets (abundant cheap interaction; format-warping bombs) may need archetype-specific bumps. Monitored risk, not a blocker.
- **Removal-only carve-out for tempo is deferred, not solved.** Setting the universal floor at <1.0 is a *workaround* for the missing archetype-TYPE classifier — it protects Pool_5 by being permissive, at the cost of not catching a removal-light *control* deck that genuinely should have more. That precision returns only when the classifier (D-4 mini-investigation) is validated.
- **Removal_eq provenance:** the SOS values are Stage-1-scored `anthony_removal_eq` (includes pseudo-removal weighting, hence fractional values like 5.5/1.5); the TMNT 3.0 is the A3 recount. Both are the project's authoritative removal metric, not a raw hand-count.
