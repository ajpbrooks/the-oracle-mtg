# Phase 10b-B §3 — Investigation Baseline

**Created:** 2026-06-11 (Claude Code, on `phase-10b-b-directional-priors`).
**Purpose:** The mandatory investigation-first deliverable for `phase_10b_B_directional_priors_brief.md` §3 — map the current structural-target machinery (§3a), baseline the anchors under the *current* system before any reframe (§3b), and confirm the new `structural_extreme_flags` function clears all 7 defended decks (§3c). Committed BEFORE the §4 LP/profiler changes.

**Headline:** Hard anchors (`must_include` 43/43, `quality_sum` 6/6) pass today; the only hard failures are the 4 curve `max_bucket_ratio` gate fails the reframe is meant to demote. The new flag function clears all 7 defended decks and each of its five flags fires on a targeted broken deck.

---

## §3a — Current structural-target machinery map

The single most important finding: **the per-pool structural _targets_ live in the validation harness, not the LP.** The LP objective contains only two soft, generic structural terms; the per-pool removal/density/curve _numbers_ are gate thresholds read by `stage3_validate.py` from `stage3_anchor_pools.json`. The brief's "demote the per-pool targets" therefore splits across two files.

### In `stage3_lp.py` (the optimizer) — all SOFT, none hard

| Mechanism | Where | Type | Notes |
|---|---|---|---|
| **Curve penalty** | `CURVE_TARGETS` (per-*lean* bell curves) + `CURVE_PENALTY_WEIGHT = 0.10`; objective lines 450-463 | **Penalty** (subtracted) | Linearized \|deviation\| from a per-lean target curve, summed over CMC buckets 1–7. Weight 0.10 is tiny vs base_quality (~5.5/card), so the LP freely ignores it (Pool_1 LP output stacks 11 two-drops). Generic per-*lean*, NOT per-pool. |
| **Removal role-bonus** | `ROLE_BONUS_SCHEDULE["removal"] = [(1,4.00),(2,2.40),(3,1.60),(4,0.80),(5,0.40)]`; objective lines 427-448 | **Bonus** (added), diminishing | This is the LP's de-facto "removal target." first=4.00 is *large* vs a ~5.5 card — it can flip a card choice (a 4.0 removal beats a 5.5 non-removal once the +4.0 bonus lands). This is the structural prior that most "drags in" cards. |
| Other role bonuses (card_draw/evasion/fixer/finisher) | same schedule | Bonus, diminishing | Already nudge-level (0.05–0.30). Role *coverage*, not a removal/curve/density structural prior — out of the D10b-3 reframe's scope. |
| archetype_premium, lean_modifier, splash_tax | multipliers on `eff_value` | Multiplier | Drive synergy/density *indirectly*. There is **no** explicit density penalty/target in the objective; `archetype_synergy_density` is computed for rationale only. |

**Hard constraints in the LP** (unchanged by this phase): `deck_size == 23`; `splash_cap <= 2`; **`must_include` (sum of a card's vars `>= 1`)**. `quality_sum` is **not** an LP constraint — it is a *validator* check (below) that the built deck's raw base-quality sum matches-or-beats Anthony's deck.

### In `stage3_validate.py` (the harness) — the HARD gates + per-pool numbers

Four structural checks per pool (`_check_structural`), thresholds from each anchor's `expected_structural` in `stage3_anchor_pools.json`:

| Check | Threshold source | Gate behavior |
|---|---|---|
| `max_bucket_ratio <= 2.0` | `expected_structural.max_bucket_ratio` (= 2.0 all pools, D5-B) | **This is "the curve hard floor."** Adjacent occupied-bucket ratio (min(cmc,6) bucketing). The 4 fails. |
| `removal_eq >= min_removal_count` | per-pool {Pool_3=1.5, Pool_5=1.0, others=3} | passes 6/6 today |
| `archetype_density >= min_archetype_density` | per-pool {0.391–0.60} | passes 6/6 today |
| `required_roles satisfied` | per-pool role set | passes 6/6 today |

Aggregate **Gate 3** = "structural fails `<= STRUCTURAL_FAIL_BUDGET (2)` across 24 checks." Gate 1 = `must_include` all-pool (hard). Gate 2 = `quality_sum` all-pool (hard). Gate 4 = Hamming (soft, non-blocking). `OVERALL = Gate1 AND Gate2 AND Gate3`.

**`removal_eq` convention** (authoritative across the project): hard removal = 1.0, pseudo-removal = 0.5, additive. Same rule in the harness, in `validate_a7.py`'s `anthony_removal_eq` anchors, and now in `profiler/structural_flags.py`.

---

## §3b — Anchor before-state under the CURRENT system

`python stage3_validate.py` (committed `stage3_*` on branch tip from master `359c20c`):

| Pool | MI | QS (LP / expected, Δ) | max_bucket_ratio | removal_eq | density | roles | LP curve dist (buckets 1–7) |
|---|---|---|---|---|---|---|---|
| Pool_1 | 7/7 ✓ | 145.02 / 140.93 (+4.09) | **5.5 / 2.0 FAIL** | 5.5 ✓ | 60.87% ✓ | ✓ | {1:4, 2:11, 3:2, 4:4, 5:2, 6:0, 7:0} |
| Pool_2 | 7/7 ✓ | 133.06 / 119.14 (+13.92) | **2.5 / 2.0 FAIL** | 3.0 ✓ | 60.87% ✓ | ✓ | {1:2, 2:6, 3:7, 4:5, 5:2, 6:0, 7:1} |
| Pool_3 | 6/6 ✓ | 134.18 / 128.99 (+5.19) | 1.4 ✓ | 1.5 ✓ | 39.13% ✓ | ✓ | {1:5, 2:7, 3:5, 4:5, 5:0, 6:0, 7:1} |
| Pool_4 | 9/9 ✓ | 151.05 / 146.31 (+4.74) | **3.5 / 2.0 FAIL** | 3.0 ✓ | 52.17% ✓ | ✓ | {1:3, 2:7, 3:8, 4:1, 5:2, 6:0, 7:2} |
| Pool_5 | 7/7 ✓ | 143.09 / 128.93 (+14.16) | 1.75 ✓ | 1.0 ✓ | 43.48% ✓ | ✓ | {1:4, 2:6, 3:6, 4:4, 5:3, 6:0, 7:0} |
| Pool_6 | 7/7 ✓ | 145.08 / 136.74 (+8.34) | **5.0 / 2.0 FAIL** | 3.0 ✓ | 47.83% ✓ | ✓ | {1:4, 2:8, 3:5, 4:1, 5:5, 6:0, 7:0} |

**Aggregate:** Gate 1 `must_include` **6/6 PASS (43/43 cards)**; Gate 2 `quality_sum` **6/6 PASS** (every LP deck beats Anthony's); Gate 3 structural **20/24, 4 fails — all `max_bucket_ratio`** (Pool_1/2/4/6) → exceeds budget 2 → **OVERALL FAIL**. This is exactly the brief's "4/18 curve-hard-floor fails" (the 18 = 6 pools × the 3 tunable axes; the 4 fails are all the curve axis). Gate 4 Hamming: 4 soft flags (context only).

**Two observations the reframe must respect:**
1. The hard anchors (`must_include`, `quality_sum`) already pass with comfortable QS margins (+4 to +14). Demoting the curve gate and the removal bonus can only *raise* QS (the LP optimizes closer to raw quality) and cannot touch the hard `must_include` constraint — so the §5 gate's "hard anchors still hold" is structurally safe.
2. The current LP already produces curves the new single-bucket flag would catch: **Pool_1's LP output has 11 cards at CMC-2** → would trip `curve_single_bucket (>=11)`. That is the intended "surface, don't force" behavior — the *defended* decks stay clear (Anthony's Pool_1 has 8 two-drops), while an over-spiked *LP build* is flagged for edit-pass attention, not hard-failed.

---

## §3c — `structural_extreme_flags` clears all 7 defended decks

New pure module `profiler/structural_flags.py` (single source of truth; zero Oracle-stack imports; the five D10b-3 numbers live only here). Validated by `profiler/validate_structural_flags.py`:

- **SOS decks (Pool_1–6):** metrics computed **live** via the same Stage-1 scoring path the LP uses (`load_card_from_scryfall` → `score_card` → read `cmc/is_creature/is_removal/is_pseudo_removal`), so the flag inputs are production-faithful, not hand-copied.
- **TMNT 7-1:** from the analysis-measured axes directly (its card-level Scryfall data is not committed — `oracle_cards.json` is gitignored).

`python -m profiler.validate_structural_flags` → **OVERALL PASS**:

```
Pool_1  removal_eq=5.5 creatures=12 curve[5/8/4/4/2/0] maxbkt=8  midsum=16 adjratio=3.0  -> CLEAR
Pool_2  removal_eq=3.0 creatures=13 curve[2/6/4/5/4/1] maxbkt=6  midsum=15 adjratio=2.5  -> CLEAR
Pool_3  removal_eq=1.5 creatures=14 curve[4/6/6/5/0/2] maxbkt=6  midsum=17 adjratio=6.0  -> CLEAR
Pool_4  removal_eq=3.0 creatures=13 curve[4/8/8/0/2/1] maxbkt=8  midsum=16 adjratio=9.0  -> CLEAR
Pool_5  removal_eq=1.0 creatures=15 curve[2/9/6/4/2/0] maxbkt=9  midsum=19 adjratio=3.33 -> CLEAR
Pool_6  removal_eq=4.0 creatures=14 curve[4/9/5/1/4/0] maxbkt=9  midsum=15 adjratio=5.0  -> CLEAR
TMNT    removal_eq=3.0 creatures=17 curve[2/6/8/3/2/2] maxbkt=8  midsum=17 adjratio=2.33 -> CLEAR
```

Curve buckets are the analysis's six `[<=1, 2, 3, 4, 5, >=6]`. **No defended deck trips any flag** → the §3c STOP condition (a real anchor tripping) does not fire; cleared to proceed to §4.

**Teeth (each flag must be falsifiable):** five synthetic decks, each engineered to trip exactly one flag, all fire correctly — `0-removal → removal`; `12@cmc2 → curve_single_bucket`; `empty-mid → curve_empty_mid`; `mid-spike (10@CMC3, empty neighbors) → curve_adjacent_ratio`; `9-creatures → creatures`. None bleeds into a second flag.

### Honest caveats (surfaced, not improvised away)

1. **Curve-bucketing divergence (≤1 card, no flag affected).** Live Stage-1 bucketing differs from the analysis's manual `oracle_cards.json` count by one card in an adjacent bucket on Pool_2/4/5 (a CMC-2/3 boundary card; the obvious DFCs were checked and their `cmc` matches). `removal_eq` and creature counts reproduce the analysis **exactly** on all six pools. No flag verdict changes under either bucketing.
2. **Binding adjacent-ratio headroom is thinner than the analysis stated.** Under the production scoring path the binding case is **Pool_4 = 9.0** smoothed (the analysis quoted 8.0), so the `>10.0` floor clears it by ~1.0, not the ~2.0 the analysis implied. Still clears; the locked D10b-3 threshold holds. **Flagged for Cowork/Anthony awareness** (not changed — calibration authority owns the number). A future re-score that nudged Pool_4 past 10.0 would trip it; monitored risk, consistent with the analysis §4 "not proven set-agnostic" caveat.
3. **`base_quality` is irrelevant to the flags** (they use only cmc / creature / removal flags), so the absent `ANTHROPIC_API_KEY` (rules-only scoring, no LLM override) does not affect any flag input; removal_eq still reproduces the authoritative `anthony_removal_eq` anchors.

---

## Readiness for §4

- The demotion surface is now precisely located: **(a)** `stage3_validate.py` curve `max_bucket_ratio` hard gate (and, for consistency, the removal/density structural checks) → directional/surfaced, non-blocking; **(b)** `stage3_lp.py` removal role-bonus (the strong "removal target") → low directional nudge; the curve penalty is already nudge-level. `must_include` (hard constraint) and `quality_sum` (hard validator gate) are untouched.
- `structural_extreme_flags` is ready to be called post-build in `stage3_lp.py` (rationale surface) and wired into the reframed A3 in `validate_acceptance.py`.
- No defended-deck flag tripped → no calibration-authority reconciliation required before touching the LP.
