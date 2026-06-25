# Stage 2 Silverquill Over-Fire — Diagnosis (Cowork investigation, 2026-06-25)

**Role:** Cowork diagnostic (investigation-before-fix). Refutes the handover brief's leading hypothesis and redirects the Stage 2 lead. No code changed. Fix is a downstream Code task once Anthony picks a direction.

## Question
The orchestrator snapshot shows 3/6 lived SOS pools mis-picking to **BW(+R) Silverquill Repartee**: Pool_3 (actual Witherbloom), Pool_5 (Prismari), Pool_6 (Lorehold). The handover brief hypothesized Stage 2 **under-weights the archetype signal vs generic quality/removal/curve** (a normalization issue: `avg_top23` 0–10 vs normalized [0,1] terms), and proposed re-weighting the archetype `ALPHA`.

## Method
Decomposed `score_config`'s per-term weighted contributions (`ALPHA_x · term`) for the #1 pick vs the expected-archetype config on each missed pool; then counted per-engine archetype tags and their tier distribution.

## Finding 1 — the brief's hypothesis is REFUTED
Per-term contribution deltas (PICK − EXP):

| Pool | quality Δ | **archetype Δ** | removal Δ | curve Δ | viab gap |
|---|---|---|---|---|---|
| Pool_3 (Witherbloom) | −0.08 | **+0.67** | +0.23 | +0.16 | +0.79 |
| Pool_5 (Prismari) | +0.05 | **+0.19** | +0.35 | +0.00 | +0.33 |
| Pool_6 (Lorehold) | +0.00 | **+0.18** | +0.00 | +0.00 | +0.25 |

**Quality is essentially tied** (Δ ≈ 0) in all three — it is NOT out-voting archetype. The normalized generic terms (removal/fixers/curve) are tiny (each <0.7 max). **The swing term is the archetype premium itself**, and it points the *wrong way*: Silverquill's premium is *higher* on rival pools (6.7–7.0) than the pool's own true archetype (5.5–6.7). ⇒ Bumping `ALPHA_ARCHETYPE_PREM` (the brief's proposed fix) would make Silverquill win **more**. The premium-vs-quality weighting is not the problem.

## Finding 2 — root cause: the Silverquill engine tags ~everything, degenerating its premium into a quality echo
Per-engine tag counts (non-noise classifications), all 6 pools — **Silverquill is the systematic outlier**:

| Pool (expected) | Lorehold | Prismari | Quandrix | **Silverquill** | Witherbloom | nonland |
|---|---|---|---|---|---|---|
| Pool_1 (Silverquill) | 17 | 8 | 5 | **20** | 9 | 76 |
| Pool_2 (Silverquill) | 9 | 8 | 2 | **21** | 9 | 77 |
| Pool_3 (Witherbloom) | 9 | 7 | 6 | **20** | 10 | 74 |
| Pool_4 (Lorehold) | 17 | 10 | 8 | **25** | 10 | 76 |
| Pool_5 (Prismari) | 17 | 13 | 6 | **21** | 11 | 77 |
| Pool_6 (Lorehold) | 17 | 6 | 7 | **23** | 12 | 77 |

`_archetype_premium = avg_quality(tagged cards in top23) × depth_factor`, `depth_factor = min(1, count/TARGET)`. Silverquill tags 20–25 of ~76 nonland cards (≈ all of the top-23 quality cards), so its **depth_factor always saturates** and its **avg_quality ≈ avg_top23**. Its archetype premium therefore degenerates into a **second copy of the raw quality term**. Wherever a strong color pair (esp. BW — SOS's best removal + efficient creatures) has the best cards, Silverquill scores quality *twice* and wins. That is why quality looked "tied" while archetype swung the result — the archetype term had quietly become a quality echo.

## Finding 3 — why tier-thresholding alone won't cleanly fix it (and why this has resisted fixing)
`tag_archetypes` tags on **any non-noise tier**. Tier breakdown (Pool_6 / Pool_3):

| Engine | Pool_6 tiers | Pool_3 tiers |
|---|---|---|
| Lorehold | A=2 B=5 C=11 | A=2 B=3 C=5 |
| Prismari | B=4 C=2 **S=1** | B=4 C=1 **S=2** |
| Quandrix | A=2 B=2 C=5 | A=2 B=3 C=3 |
| **Silverquill** | **B=14 C=12 (no S/A)** | **B=12 C=10 (no S/A)** |
| Witherbloom | A=2 B=4 C=8 | A=2 B=4 C=5 |

The genuine archetypes produce **S/A-tier cores** for their real payoffs; **Silverquill produces ZERO S/A — only B/C** ("playable")-grade, even on Pool_1/2 where it's correct. So:
- Raising the threshold to **A/S-only zeroes Silverquill everywhere**, breaking the two pools where it's the right answer (confirms the brief's "tier-thresholding doesn't rescue, just reshuffles" note — now *explained*).
- There is no clean tier to threshold on because the **Silverquill engine itself never assigns a high tier** — it can't distinguish a real Repartee payoff from a generic playable.

## Recommended fix direction (for a follow-on Code investigation; NOT re-weighting)
1. **Recalibrate the Silverquill `role_taxonomy` engine** so true Repartee enablers/payoffs classify S/A and generic BW goodstuff classifies noise. This is the root fix; it restores a tier to threshold on. (Harder; calibration work.)
2. **Make `_archetype_premium` robust to breadth** so a near-universal low-tier tag set can't masquerade as synergy density — e.g. tier-weight the premium (S/A count heavily, C barely) and/or require a minimum S/A core for an archetype to register. This is general (protects against ANY over-broad engine), testable against all 6 pools, and complements (1).
3. **Gate:** any change must keep the 3 current HITs (Pool_1/2 Silverquill, Pool_4 Lorehold) as HITs while fixing Pool_3/5/6 — the 6/6 target, validated on the lived anchors, with the orchestrator snapshot + oracle-validator as the gate.

## Cross-links
- **Fork A adapter:** the handover brief reported the profiler adapter ALSO over-fires Silverquill (A/B 2/6) and called the disease "engine-source-agnostic / Stage 2 under-weights archetype." This diagnosis **revises that**: the weighting is fine; the issue is archetype-premium **precision/degeneracy**. Worth re-checking whether the profiler's `archetype_affinities` are similarly over-broad for Silverquill, or whether profiler-driven tagging (being quality-screened) is actually *more* discriminating — which would change the adapter calculus.
- **Parked "Stage 2 Silverquill over-firing fix"** (PROJECT_STATE) — this is its investigation.
- **"Base card quality gap"** memory — related: strong cards as noise / quality bleeding into archetype signal.

## Finding 4 — the precise locus: Silverquill's generic "fuel" role (engine internals)
`SOS_SILVERQUILL_REPARTEE_ENGINE` (role_taxonomy.py:5940) has three roles:
- **Role 1 `repartee_payoff` (weight 1.4)** — the distinctive payoff (Repartee keyword + heroic). RARE in any pool → few cards, and this is the only role that *should* signal "this pool is Silverquill."
- **Role 2 `creature_targeting_spell` (weight 1.0)** — matches **every** instant/sorcery that targets a creature: pump tricks, `-X/-X`, `destroy/exile target creature`, `damage to target creature`, bounce, ability-grants. **This is the entire removal + combat-trick suite of any pool.**
- **Role 3 `prepare_spell` (weight 0.9)** — the SOS prepare mechanic.

So the over-tag is **Role 2 counting generic interaction as archetype membership.** Removal and tricks are abundant and generically good, so Silverquill "tags" them everywhere, at one-shot weight → B/C tier. That is the concrete source of the 20–25 tags and the quality-echo premium. **The conceptual error:** a removal spell is Silverquill *fuel* only if the pool actually has Repartee *payoffs*; with no payoffs it's just normal removal, not an archetype signal.

**Sharpened fix:** the "fuel" must be **conditional on payoff presence** (or distinctiveness-weighted), NOT deleted — real Silverquill pools (Pool_1/2) genuinely want that fuel. The fix is conditionality/weighting, not removing Role 2. This is the same disease as the **base-card-quality** gap (generic-good cards bleeding into the archetype signal).

---

## RESOLUTION (2026-06-25) — fix implemented, Cowork-verified, Anthony Rule-4

**Fix (branch `stage2-silverquill-fix`, committed-not-merged, 5 commits; Code).** Cowork's L1+L2 lean, smallest surface:
- **L1** (`tag_archetypes`): a declared engine's non-payoff fuel tags (R2 creature-targeting + R3 set-wide prepare) are dropped when the pool holds `< fuel_payoff_threshold` payoff-anchored cards. Silverquill: `payoff_roles=["repartee_payoff"]`, `fuel_payoff_threshold=2`. Threshold N=2 derived from the Role-1 density gap (true-Silverquill Pool_1=4/Pool_2=2 vs no-payoff Pool_3=1/Pool_6=1; N=3 would break the Pool_2 HIT).
- **L2** (`_archetype_premium`): tagged top-23 cards weighted by distinctiveness (payoff 1.0, fuel 0.5) in both depth and quality-average, so breadth-of-fuel can't saturate depth or echo `avg_top23`. Separates the tied Pool_2/Pool_5 pair (Pool_5's premium rode on generic removal).
- New `EngineTemplate` fields default inert → **other four engines unaffected**.
- Diagnosis refinement: the over-tag is R2 (`creature_targeting_spell`) **+ R3 (`prepare_spell`, a set-wide SOS mechanic)** combined; the fix gates both. (Finding 4 named R2 as the locus; R3 is the second contributor.)

**Result: 3/6 → 5/6.** Pool_5 Prismari + Pool_6 Lorehold FIXED; Pool_1/2 Silverquill + Pool_4 Lorehold HELD; **Pool_3 → RW Lorehold (flagged)**.

**Cowork independent verification — PASS** (ran the *branch* code directly from the worktree, not the report):
- 5/6 reproduced exactly (#1 picks match).
- **No collateral regression confirmed:** Lorehold/Prismari/Quandrix/Witherbloom tag counts **byte-identical to master on all 6 pools**; only Silverquill changes, only on the two L1-gated pools (Pool_3 20→1, Pool_6 23→1).
- oracle-validator (Code) OVERALL PASS/HIGH, re-derived from committed code.
- Caveats on record: **Pool_2 is a knife-edge HOLD** (8.21 vs Prismari 8.10, margin 0.11 — fragility watch-point); 5/6 is **fit-to-SOS** (the calibration set), not generalization.

**Anthony Rule-4 (2026-06-25): ACCEPT 5/6 + MERGE.** Pool_3 is NOT a Silverquill over-fire — after de-degeneration, RW Lorehold *honestly* out-scores BG Witherbloom (+0.22, genuine A-tier core; avg_top23 6.46 vs 5.95, removal 5 vs 1), and Anthony's lived BG Witherbloom on Pool_3 went **0-2**. Forcing Witherbloom would mean recalibrating healthy engines to a losing anchor — rejected (contradicts the ratified multi-modality finding D10c-11/12). **Pool_3 routed to a separate label-review item** (below). Merge approved (Anthony/Code git; Cowork never merges).

### Open follow-up — Pool_3 expected-label review (NEW, low-cost, Anthony-judgment)
Re-examine whether Pool_3's **expected label should be RW Lorehold, not BG Witherbloom.** Evidence it should flip: lived BG Witherbloom went 0-2 (weakest anchor); the optimizer (post-fix) and the stage2 holdout both read it as Lorehold; multi-modality (D10c-11) says a pool can have >1 valid build. If it flips, Pool_3 becomes a 6th HIT **by correcting the ground truth, not the engines** — the principled path. NOT an engine-recalibration. Decide with the Pool_3 pool list + lived context in hand.

---

## CORRECTION (2026-06-25, post-restore) — result is 4/6 not 5/6; Pool_5 is a borderline near-tie; cache theory refuted

Two corrections to the RESOLUTION above, surfaced when Anthony ran the merged code on his deployment machine (Python 3.14):

1. **The honest, reproducible number is 4/6, not 5/6.** On Anthony's machine Pool_5 picks RW Lorehold (a miss vs expected Prismari), **deterministically** — confirmed across both warm-cache AND cache-aside rules-only runs. The "5/6 / Pool_5 Prismari" appeared ONLY in Cowork's sandbox verification, which ran **Python 3.10** vs the deployment **3.14**. The original Cowork "5/6 verified" was an environment artifact, not the deployment truth.
2. **Pool_5 is a borderline Prismari↔Lorehold near-tie** — same shape as Pool_3 (Lorehold↔Witherbloom). The two are close enough that the pick flips between Python versions (almost certainly order-sensitive `set`/`dict` iteration at the margin). Cowork's interim "LLM-cache scoring-regime" hypothesis was **refuted**: a cache-aside rules-only run on Anthony's machine still gave Pool_5 → Lorehold. The cache is NOT the driver.

**What still holds (unchanged):** Silverquill is de-degenerated and Pool_6 Lorehold is genuinely fixed — neither is a close call. Honest deployment scorecard: **4/6 solid** (Pool_1, 2, 4, 6) + **Pool_3 and Pool_5 as borderline near-ties** + **Pool_2 a fragile hold** (8.21 vs 8.10).

**Two follow-ups:** (a) **Determinism fix** (`stage2_pick_determinism_fix_code_kickoff.md`) — pin the order-sensitive iteration so picks don't flip across Python versions (reproducible snapshot + deterministic demo); (b) **Pool_5 folded into the Pool_3 label-review** — both borderline near-ties; re-examine the expected labels rather than force the engines. The recorded test snapshot should be re-baselined to **4/6** under the deployment environment.

---

## POOL_3 LABEL-REVIEW RULING (Anthony Rule-4, 2026-06-25) — FLIP to Lorehold → snapshot 5/6

Anthony ruled to **flip Pool_3's expected label from BG Witherbloom → RW Lorehold.** Evidence converges: lived BG Witherbloom went **0-2** (weakest of the 6 anchors); the post-Silverquill-fix optimizer ranks **RW Lorehold #1 over Witherbloom regime-stably** (+0.22 warm / +0.36 cold — not a coin-flip); the **stage2 holdout** independently ranks Lorehold #1 (Witherbloom → #2); the pool is genuinely **bimodal** (7 RW flashback/recast cards vs 8 BG lifegain). Lorehold's premium is a real A-tier core.

**Consequence:** the SOS snapshot is honestly **5/6** (Pool_1/2/3/4/6 HIT + Pool_5 tolerated coin-flip) — corrected by fixing a weak **ground-truth anchor**, NOT by touching the engines (the principled path, consistent with the D10c-11 multi-modality finding). The lived-BG-Witherbloom-0-2 history is **preserved** in the anchor notes. **Pool_5 stays a tolerated coin-flip** (genuine 0.08 near-tie — not flipped).

**Implementation (tiny, data+test):** `stage2_anchor_pools.json` Pool_3 (`expected_archetype` → SOS Lorehold Flashback, `expected_main_colors` → [R,W], `notes` append the flip + preserved history) + `tests/test_orchestrator.py` Pool_3 framing (documented-miss → HIT; summary 4→5 HITs). All 5 `expected_archetype` consumers (holdout, demo, orchestrator/removal_depth displays) read it consistently → no breakage; gate + holdout re-verified by Code.
