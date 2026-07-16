# Stage-2 re-weight — sweep findings (2026-06-26, Cowork, runtime-only)

**Method:** runtime coefficient overrides on the 6 SOS authored anchors (`select_archetypes`, cold/no-key regime). **No committed pipeline change.** Working tree has the Pool_3→RW-Lorehold flip, so expected labels are current.

**Baseline (current coeffs):** **5/6.** Lone miss = Pool_5, the known **0.08 Lorehold/Prismari coin-flip**.

## Finding 1 — the standing lead ("raise the archetype term") is the WRONG lever
Sweeping `ALPHA_ARCHETYPE_PREM` (0.55 baseline) **strictly worsens** results:

| ALPHA_ARCHETYPE_PREM | SOS match |
|---|---|
| 0.55 (base) | 5/6 |
| 0.70 | 4/6 (Silverquill over-fire **re-triggers** on Pool_4) |
| 0.85 | 4/6 |
| 1.0 | 2/6 |
| 1.5–2.0 | 0/6 |

It **never fixes Pool_5**: scaling `arch_prem` scales Lorehold's (≥ Prismari's) just as much, and re-amplifies Silverquill's degenerate premium (the B/C-only double-count the L1/L2 fix had tamed). The literal "re-weight archetype up" prescription in PROJECT_STATE/memory is refuted by experiment.

## Finding 2 — removal is the lever (confirms the decomposition)
Lowering `ALPHA_REMOVAL` (0.70 baseline, the highest coefficient):

| ALPHA_REMOVAL | SOS match |
|---|---|
| 0.70 (base) | 5/6 |
| 0.55 | 5/6 |
| **0.45** | **6/6 (Pool_5 → Prismari)** |
| 0.35 → 0.0 | 6/6 (holds, no regressions) |

Crossover is sharp (0.55 Lorehold 8.86 vs 0.45 Prismari 8.66 > Lorehold 8.61). At 0.45 there are **no new misses** and other pools' #1→#2 margins hold (shrink modestly).

## The honest read — do NOT lock a coefficient off this
1. **It wins a single 0.08 coin-flip** by detuning removal — arguably the most important signal in sealed — from the top coefficient (0.70) to below quality (0.45). The 6 anchors cannot tell us what that does to the thousands of non-anchor pools or to real build quality. Classic **Phase-8 unvalidated-target** setup.
2. **Pool_5 stays marginal** (+0.05 after the flip): the near-tie is nudged, not resolved. A regime change (warm LLM vs cold) could flip it back.
3. **The authored engine is already ~at its ceiling** (5/6, lone coin-flip miss). Chasing 6/6 here is low standalone value.
4. **The real payoff is unverified.** The Fork-A reason to touch Stage-2 weighting was to unblock the **profiler** (2/6), not to win an authored coin-flip. Whether lower removal lifts the profiler is untested (needs the `engine_set` port).

## Reframed recommendation (updates the verdict's sequence)
Decide the removal weight **against the profiler** (its actual target), not against a 6-anchor authored coin-flip. So:

1. **Port the `engine_set` seam onto post-fix master first** (worktree), and run the profiler SOS A/B under `ALPHA_REMOVAL ∈ {0.70, 0.45}`. If lower removal lifts the profiler toward ≥3/6 *with* the authored path staying ≥5/6, that's a real, dual-validated reason to change the coefficient.
2. Only then consider committing a coefficient — validated against the profiler payoff, not just the authored anchors.
3. Do **not** change the live coefficient for the authored path alone; the demo/pipeline gain is a coin-flip and the global-removal-detune risk is real.

**Net:** the sweep clarified the mechanism (removal, not archetype, is the lever) and refuted the standing "raise archetype" lead. But it argues for doing the **profiler port before** any coefficient lock-in — the reverse of the verdict's tentative order.
