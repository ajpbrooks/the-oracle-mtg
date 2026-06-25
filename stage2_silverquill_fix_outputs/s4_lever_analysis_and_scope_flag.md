# §4/§7 — Lever Analysis + SCOPE FLAG (Stage 2 Silverquill Over-Fire)

**Brief:** `stage2_silverquill_overfire_fix_code_kickoff.md` (2026-06-25). Follows the
committed §3 investigation (`s3_investigation_report.md`). Measurement-driven; no
production code changed yet — this records the lever experiments, the recommended
in-scope fix, and a **flag-and-stop** the §3 data forces.

Reproduce: `python stage2_silverquill_experiment.py` (candidate grid + per-engine
regression — includes the **`REC_L1N2_L2w50`** candidate that prints the recommended 5/6
directly), `python _diag_sweep.py` (fine sweep → MAX achievable = 5/6, and "0 settings
reach Pool_3"), `python _diag_pool3_and_tension.py` (Pool_3 echo/tier/removal + Pool_2/5
tension), `python _diag_rankings.py` (full per-pool config rankings, incl. splashed-config
removal). Deterministic rules-fallback regime (no `ANTHROPIC_API_KEY`).

---

## TL;DR

- A **principled, in-scope Silverquill-precision fix exists** and achieves **5/6**:
  **L1 (payoff-conditional fuel, N=2) + L2 (distinctiveness-weighted premium,
  w_fuel=0.5, target=5)**. It holds Pool_1/2/4 (the required HITs) and fixes Pool_5 +
  Pool_6 (genuine over-fires), with **zero collateral regression** to the other four
  engines.
- **The 6/6 gate is NOT achievable by any Silverquill-scoped fix.** A full sweep of the
  lever space finds **0 settings** that deliver **Pool_3 → Witherbloom**. Pool_3 is the
  **sole, irreducible blocker**, and it is **not a Silverquill over-fire**.
- **FLAG-AND-STOP:** Pool_3's labelled archetype (BG Witherbloom) is beaten by an
  **honest, non-degenerate RW Lorehold** (echo 0.754, real A-tier core; better top-23
  quality + more removal). Forcing Witherbloom requires suppressing a healthy Lorehold
  or inflating Witherbloom — a **wider recalibration of other engines**, which §6 of the
  brief puts out of scope ("flag-and-stop if it forces a wider recalibration"). Pool_3
  also went **0-2** in lived play, so its ground-truth label may itself warrant an
  Anthony Rule-4 review.

---

## 1. Lever experiments (coarse grid)

Each lever applied to the REAL `select_archetypes` (monkeypatched seams; undeclared
engines untouched → other engines never regress). `n_hit` = expected-archetype #1 picks.

| Candidate | mechanism | n_hit | which pools HIT |
|---|---|---|---|
| C0 baseline | — | **3/6** | 1, 2, 4 |
| C1 | L1 N=2 | 4/6 | 1, 2, 4, 6 |
| C2 | L1 N=3 | 4/6 | 1, 4, 5, 6 |
| C3 | L2 w=0.20 | 4/6 | 1, 4, 5, 6 |
| C4 | L2 w=0.35 | 4/6 | 1, 4, 5, 6 |
| C5 | L1 N=2 + L2 w=0.20 | 4/6 | 1, 4, 5, 6 |
| C7 | L1 N=3 + L2 w=0.20 | 4/6 | 1, 4, 5, 6 |

Coarse read: levers trade **Pool_2 ↔ Pool_5** (hold Silverquill where R1≥2 vs suppress
it) and **never** reach Pool_3. Two distinct 4/6 basins:
- **L1-only N=2** keeps Pool_2 (R1=2 ungated) but leaves Pool_5 mis-picked.
- **Strong L2** flips Pool_5 → Prismari but crashes Pool_2's knife-edge Silverquill.

## 2. Fine sweep — the true maximum

Sweeping `N∈{None,2,3} × w_fuel∈{None,0.3..0.9} × target∈{5,6,7}`:

- **MAX achievable = 5/6.**
- Achieved by **N=2, w_fuel=0.5, target=5** (and 7 neighbours): **HIT 1, 2, 4, 5, 6**.
- **Settings that reach Pool_3 → Witherbloom: 0.**

So a *gentle* L2 (w=0.5) combined with the L1 N=2 gate threads the Pool_2/Pool_5 pair
that the coarse grid could not. **Pool_3 is unreachable at any setting.**

### Why N=2 + gentle-L2 threads Pool_2 (hold) vs Pool_5 (flip)

Both pools tie on R1 *count* (=2), so L1 alone can't separate them (the §3 "critical
finding"). The separation is **L2's distinctiveness weighting acting on tag *quality
composition***, measured in the BW top-23 (`_diag_pool3_and_tension.py`):

| Pool | Silverquill tags in BW-top23 | payoff (R1) | fuel | premium_raw | note |
|---|---|---|---|---|---|
| Pool_2 (hold) | 10 | 2 (q5.5, q5.0) | 8 | 5.529 | premium evenly spread |
| Pool_5 (flip) | 10 | 1 (q5.0) | 9 | 6.532 | premium rides on **high-quality fuel** |

Pool_5's inflated Silverquill premium is carried by **high-quality *generic removal*
(fuel)**, not payoffs — exactly the degeneracy. Down-weighting fuel (w=0.5) therefore
drops Pool_5 *more* than Pool_2, whose premium is genuinely distributed. This is a
**principled** separation, not a tuned coincidence.

## 3. Recommended in-scope fix — L1 (N=2) + L2 (w=0.5, target=5) → 5/6

| Pool | Expected | baseline #1 (viab) | fixed #1 (viab) | result |
|---|---|---|---|---|
| Pool_1 | BW Silverquill | BW+G Silverquill (9.91) | BW+G Silverquill (9.86) | HIT (held) |
| Pool_2 | BW Silverquill | BW+R Silverquill (8.23) | BW+R Silverquill (8.21) | HIT (held) |
| Pool_3 | BG Witherbloom | BW+R Silverquill (9.35) | **RW+U Lorehold (8.63)** | **miss → see §4** |
| Pool_4 | RW Lorehold | RW+U Lorehold (9.26) | RW+U Lorehold (9.26) | HIT (held) |
| Pool_5 | RU Prismari | BW+R Silverquill (9.67) | **RU+W Prismari (9.50)** | **FIXED** |
| Pool_6 | RW Lorehold | BW+R Silverquill (9.36) | **RW+B Lorehold (9.11)** | **FIXED** |

**Per-engine tag-count regression (this setting vs baseline)** — only Silverquill (`S`)
moves, and only on the L1-gated low-payoff pools; every other engine is unchanged on
every pool:

```
Pool_1: L:17  P:8   Q:5  S:20      W:9
Pool_2: L:9   P:8   Q:2  S:21      W:9
Pool_3: L:9   P:7   Q:6  S:20->1   W:10
Pool_4: L:17  P:10  Q:8  S:25      W:10
Pool_5: L:17  P:13  Q:6  S:21      W:11
Pool_6: L:17  P:6   Q:7  S:23->1   W:12
```

Pool_3/6 (R1=1 < N=2) lose their generic-fuel tags entirely (→1 payoff-anchored tag).
Pool_1/2/4/5 (R1≥2) keep their tag set; L2 only re-shapes their *premium*. Caveat:
**Pool_2 remains a knife-edge** (8.21 vs RU Prismari 8.10 — margin 0.11). It is a HIT,
but a fragile one; it was already the format's fragile anchor (the `/6` removal
normalization in `stage2_archetype_selector.py` was added specifically "for Pool 2").

## 4. SCOPE FLAG — Pool_3 is not a Silverquill over-fire

`_diag_pool3_and_tension.py`, Pool_3, premium echo + tier histograms + color-eligible
removal (all over the **no-splash** color-eligible set, computed by that script):

| Engine (config) | echo (prem/avg23) | tiers | premium_raw | avg_top23 | removal (no-splash) |
|---|---|---|---|---|---|
| **RW Lorehold** | **0.754** | A=2 B=3 C=5 | 4.866 | 6.456 | 5 |
| BG Witherbloom | 0.975 | A=2 B=4 C=5 | 5.800 | 5.947 | 1 |
| BW Silverquill | 1.015 | **A=0** B=12 C=10 | 6.086 | 5.994 | 4 |

(The actual #1 picks carry a splash; the splashed winning configs are RW+U Lorehold
removal **5** vs BG+W Witherbloom removal **4** — `_diag_rankings.py`. Either way Lorehold
has materially more removal than Witherbloom on Pool_3.)

- **Lorehold on Pool_3 is healthy, not degenerate**: echo 0.754 (well below 1.0) with a
  real **A-tier core**. It is exactly the "genuine engine" profile from §3.2.
- Once Silverquill's degenerate premium is removed, the honest ranking is **RW Lorehold
  (8.63) > BG Witherbloom (8.27)** (`_diag_rankings.py`) — Lorehold's top-23 is ~0.5
  higher quality and it has materially more removal (BG is removal-light here, consistent
  with the Phase 8 Pool_3 removal target of 1.5). The model **honestly prefers RW
  Lorehold** as Pool_3's build.
- Therefore **no Silverquill-precision fix can deliver Pool_3 → Witherbloom.** It would
  require down-weighting a *healthy* Lorehold or boosting Witherbloom — recalibrating
  other engines, which is **out of scope** (brief §6; "DO NOT … gut the Silverquill
  engine" generalizes to "don't distort healthy engines to force a label").
- **Lived-play caveat:** Pool_3 went **0-2**. Its labelled build (BG Witherbloom) may not
  have been the pool's strongest line; "RW Lorehold is the better Pool_3 build" is a
  *defensible* model read, not obviously an error. This is an **Anthony Rule-4 calibration
  question**, not a Stage-2 bug.

## 5. §7 lever decisions (recommendation)

1. **Lever choice:** **L1 + L2** (matches Cowork's lean). L1 (payoff-conditional fuel)
   fixes the conceptual error and cleanly resolves the no-payoff pools (Pool_3/6 gating);
   L2 (distinctiveness-weighted premium) de-degenerates the echo and is what separates
   the tied Pool_2/Pool_5 pair. Neither alone reaches 5/6 (L1-only = 4/6 holding Pool_2
   but missing Pool_5; L2-only = 4/6 fixing Pool_5 but dropping Pool_2). **§3 finding:
   a pure R1-count gate is provably insufficient (Pool_2/Pool_5 tie at R1=2).**
2. **L2 scoping:** implement L2 as a **general mechanism keyed on an engine's *declared*
   payoff/fuel roles**, but **declare those roles for Silverquill only** for now. This
   gives the formula-robustness generality the brief wants (any future engine can opt in)
   while guaranteeing **zero regression** to the other four engines today (they stay on
   the baseline premium). A tier-based "require S/A core" variant is **rejected**:
   Silverquill emits no S/A, so it would zero Pool_1/2 (diagnosis Finding 3).
3. **L1 threshold N = 2**, derived from §3: true-Silverquill Pool_1 (R1=4) and Pool_2
   (R1=2) sit at ≥2; the no-payoff misses Pool_3 (R1=1) and Pool_6 (R1=1) sit below. N=2
   is the only cutoff that gates the no-payoff pools **without** gating Pool_2's fuel
   (N=3 would drop Pool_2 and break the HIT). Pool_5 (R1=2) is *not* separable from Pool_2
   by N — it is separated by **L2** (above), not L1.

## 6. Decision needed (for Cowork → Anthony, Rule 4)

The §3/§4 data **refines the brief's premise**: the three baseline misses are **not** all
Silverquill over-fires resolving to the labelled archetype. Pool_5 and Pool_6 are; Pool_3
is a separate, honest **Lorehold-vs-Witherbloom** preference. The 6/6 gate as written is
therefore unreachable in scope. Options:

- **(A) Recommended — ship the 5/6 Silverquill fix; re-spec the gate to 5/6 and route
  Pool_3 to a separate calibration item.** The fix is principled, in-scope, holds all
  required HITs, fixes both genuine over-fires, and regresses nothing. Pool_3 becomes an
  "is RW Lorehold the right Pool_3 build? (0-2 pool)" Rule-4 question / a future
  engine-precision investigation.
- **(B) Widen scope** to investigate Lorehold/Witherbloom on Pool_3 (a new brief). Note
  Lorehold is *healthy* here, so this is calibration, not over-fire removal.
- **(C) Re-examine Pool_3's ground-truth label** given the 0-2 record before forcing it.

**Implementation is paused pending this decision** (per brief §6 flag-and-stop and the
governance Rule-4 tiebreak). The recommended fix is fully specified above and is a small,
localized change (engine role declaration in `role_taxonomy` + a distinctiveness-aware
`_archetype_premium` + a pool-level fuel gate in `tag_archetypes`); it can land within
the hour once the gate is re-specced.
