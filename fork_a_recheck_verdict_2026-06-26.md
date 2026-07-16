# Fork A re-check — verdict (2026-06-26, Cowork analysis)

**One line:** The profiler engine is **not** the blocker. The parked 2/6 substantially reflects an **engine-source-agnostic Stage-2 weighting flaw** (the archetype-membership term is out-voted by removal/quality), not profiler quality. Reviving the adapter should be **gated on the Stage-2 archetype-term re-weight** — the standing PROJECT_STATE lead — not on improving the profiler.

Method note: analysis only. No core pipeline file or the parked `profiler-engine-adapter` branch was modified. The profiler engine was loaded read-only via the branch's `profiler_engine.py` (`git show`) against current `role_taxonomy`; the authored selector was run on current post-fix master.

## What was (and wasn't) reproducible
- Parked A/B (`fork_a_sos_ab_results.json`, pre-fix, old labels): **authored 3/6, profiler 2/6**.
- The exact **post-fix** A/B could not be re-run without porting: the harness drives the profiler arm via `run_spine(..., engine_set=...)`, a seam that exists **only on the branch**. Current master's `run_spine`/`select_archetypes` are hardcoded to `SOS_ENGINES`. Porting that seam is the "revive the adapter" work itself.

## Finding 1 — the profiler's SOS affinities are well-calibrated (not the weak link)
- Global membership is balanced across the 5 archetypes (Silverquill 69, Witherbloom 73, Prismari 81, Lorehold 72, Quandrix 70) — **no global Silverquill over-assignment.**
- In **both** pools where the parked profiler wrongly picked Silverquill, the profiler's own membership favors the **correct** archetype by a clear margin:
  - Pool_5 (exp. Prismari): Prismari **28 members / tier-wt 54** vs Silverquill 15 / 26.
  - Pool_6 (exp. Lorehold): Lorehold **27 / 52** vs Silverquill 21 / 40.
- So the profiler points at the right archetype; the wrong pick came from downstream scoring, not the profiler data.

## Finding 2 — the over-fire is in the Stage-2 selector, and it's engine-agnostic
Current **post-fix authored** selector on Pool_5 (the Silverquill over-fire is gone — Silverquill is now #4):

| rank | archetype | arch cards | avg top-23 | removal | viab |
|---|---|---|---|---|---|
| #1 | Lorehold (RW) | 12 | 6.6 | 6 | **8.86** |
| #2 | **Prismari (RU) — EXPECTED** | **13** | 6.5 | 3 | 8.78 |

Prismari is the **deeper** archetype (13 tagged vs 12) at **equal quality** (6.5 vs 6.6) and still loses by 0.08. Decomposition: removal term is `ALPHA_REMOVAL(0.70) × min(1, removal/6)` → Lorehold **0.700** vs Prismari **0.350**. That **+0.35 removal swing alone exceeds the 0.08 gap.** The single extra archetype-tagged card barely moves `arch_prem` (`ALPHA_ARCHETYPE_PREM 0.55`, depth-saturating + quality-weighted), so archetype depth cannot overcome removal.

**Answer to the open "weight or scale?" question: both** — the archetype term is neither weighted above the generic terms (0.55 vs removal 0.70) nor scaled to differentiate depth, while removal (0.70, the top coefficient) and raw quality reward removal/power-dense archetypes (Lorehold/Silverquill) over deep-but-low-removal ones (Prismari Opus). Feeding the profiler's correct Prismari membership changes nothing — it enters the same weak `arch_prem` term.

## Finding 3 — the Silverquill L1/L2 fix does not transfer, and didn't fix the root
- L1/L2 was a **membership-side** patch to the *authored* engine (de-tag generic fuel, distinctiveness-weight the premium). The profiler doesn't carry payoff/fuel role metadata, so the fix can't apply — but it also **doesn't need it** (its membership is already clean).
- More important: the fix treated the Silverquill-specific *symptom*. The underlying selector under-weighting **remains** — it now manifests as **Lorehold-over-Prismari on Pool_5** (your known 0.08 coin-flip) instead of Silverquill-over-everything.

## Verdict
1. **Profiler viability is answered for SOS: good enough.** Its membership is arguably cleaner than the pre-fix authored engine. The parked 2/6 is stale and understates it.
2. **The shared blocker is the Stage-2 viability formula**, specifically the archetype-membership term being out-voted by removal + generic quality. Engine-source-agnostic.
3. **Gate the adapter revival on the Stage-2 archetype-term re-weight**, not on profiler work. That re-weight is higher-leverage: it lifts the authored ceiling (the Pool_5 Prismari miss) **and** unblocks the profiler / set-agnostic path at once.

## Recommended sequence (if pursued — real engineering, do in a worktree, not the live checkout)
1. **Stage-2 archetype re-weight investigation first.** Raise `ALPHA_ARCHETYPE_PREM` and/or rescale `arch_prem` so archetype depth can overcome the removal term; re-run all 6 SOS anchors; guard against regressing the pools that currently pass (esp. the removal-heavy correct picks). This is the PROJECT_STATE lead, now numerically motivated.
2. **Then** port the `engine_set` seam onto post-fix master and re-run the profiler A/B. **Prediction:** the profiler clears ≥3/6 once the selector weights archetype properly.

## Honesty / limits
- The "profiler is fine, selector is the blocker" conclusion is **inferred** from (a) the profiler's correct membership and (b) the demonstrated engine-agnostic selector flaw — it is **not** a post-fix profiler A/B run (that needs the port). Strong inference; the port is what would confirm the number.
- Pool_5 is a genuine 0.08 coin-flip; part of this is marginal. Any re-weight must be validated for regressions.
- Single set (SOS). Profiler calibration on Marvel/TMNT — and the noted type-classifier softness — is a separate question.

---

## ADDENDUM — engine_set port experiment (2026-06-26, same day; CORRECTS the verdict above)

Ran the profiler engine through the **current post-fix selector** via a faithful runtime injection (no committed change). The **authored path reproduced 5/6 @ removal 0.70 and 6/6 @ 0.45 exactly through the same harness** → plumbing validated. Then, feeding profiler membership:

- **Naive injection = 0/6**, invariant to removal weight. Cause: `ARCHETYPE_DEPTH_TARGET = 7`, but the profiler tags **15–28 cards/archetype** (all ≫ 7) → `depth_factor` saturates to 1.0 for every archetype → `_archetype_premium` collapses to non-discriminating avg-quality. The profiler's correct **count ordering is thrown away** (Pool_5 Prismari 28 > Silverquill 15 both → depth 1.0). The authored engine works precisely because it tags *sparsely* (6–21, near the target).
- **Shaped membership (S/A tier-gate → ≈6 members ≈ target) = 3/6** — clears the *original* ≥3/6 parity bar, but no higher; misses Pool_2/3/5. **Lags the post-fix authored 5/6.**
- **Removal re-weight does NOT lift the profiler** — stuck at 3/6 across 0.45–0.70 (0.30 → 2/6). The profiler's ceiling is the premium structure, not the coefficient.

**Corrected conclusion (supersedes "profiler is fine; a removal re-weight unblocks it"):** the profiler's card-level ordering is sensible at the *count* level, but it is **not plug-compatible** with the post-fix premium (depth saturation), and shaping it only reaches **parity with the OLD 3/6 bar — below the current authored 5/6**. The removal lever is irrelevant to the profiler. Reviving the adapter is **premium-redesign R&D** (make the premium exploit the profiler's tier *gradient* — e.g. tier-weighted depth / a breadth-aware depth target — rather than binary S/A membership), with an uncertain payoff (3/6 demonstrated, 5/6 not). It is NOT a coefficient tweak, and it is gated on real engineering + lived validation, not on the Stage-2 re-weight.

**Net for the set-agnostic / Marvel vision:** more expensive than the optimistic verdict implied. The profiler is a viable *parity-with-old-bar* path, not a drop-in win. Whether that's worth the premium-redesign R&D is an Anthony Rule-4 call — and the honest near-term answer is the authored SOS engine (5/6) remains the better optimizer, while set-agnosticism stays a genuine research investment.
