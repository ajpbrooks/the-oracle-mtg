# Stage-2 profiler-premium redesign — Claude Code kickoff

**Cowork → Code handoff (2026-06-26).** Make Stage 2's archetype premium able to exploit a **profiler's tier gradient** so a broad-membership `ProfilerEngine` discriminates archetypes — recovering the SOS profiler A/B above the parked **3/6** toward the authored **5/6** — **without** regressing the authored path. **Authoritative spec / evidence:** `fork_a_recheck_verdict_2026-06-26.md` (read the ADDENDUM first) and PROJECT_STATE **D10c-16/17/18**. **Model:** Opus 4.8. The SOS A/B runs in the rules-fallback regime (no `ANTHROPIC_API_KEY`), same as `tests/test_orchestrator.py`.

## Why (the wall this clears)
Cowork ran the engine_set port at runtime (authored control reproduced 5/6@rem.70, 6/6@rem.45 exactly, so the selector plumbing is faithful). Feeding profiler membership in:
- **Naive profiler = 0/6**, invariant to `ALPHA_REMOVAL`. Root cause: `_archetype_premium` baseline uses `depth_factor = min(1.0, count / ARCHETYPE_DEPTH_TARGET)` with `ARCHETYPE_DEPTH_TARGET = 7`, but the profiler tags **15–28 cards/archetype** (all ≫ 7) → depth saturates to 1.0 for every archetype → premium collapses to non-discriminating avg `base_quality`, **discarding the profiler's correct count ordering** (e.g. Pool_5 Prismari 28 > Silverquill 15, both → depth 1.0). The authored engine works because it tags *sparsely* (6–21, near the target).
- **S/A tier-gated profiler ≈ 6 members → 3/6** (the old parity bar), S/A/B → 1/6, S → 2/6. Removal weight does NOT move any of these.

So the profiler signal is real but **not plug-compatible** with the depth-normalized premium. This is premium-redesign work, not a coefficient tweak.

## Goal (one line)
A premium that consumes the profiler's per-card **tier gradient** (S/A/B/C) so broad low-tier "fuel" can't saturate depth, lifting the SOS profiler A/B to **≥4/6 (target ≥5/6)** with all 6 building Optimal — and the **authored path byte-identical** (still 5/6; orchestrator snapshot gate unchanged).

## Steps
**Step 0 — Worktree** (apply `ai_tool_governance.md` → Git discipline). `git -C C:\dev\the-oracle-mtg worktree add ..\the-oracle-mtg-premium <branch>` off current `master`/HEAD (post-fix, post-Pool_3-flip). New branch e.g. `stage2-profiler-premium`. Report SHA + `git log --oneline` so Cowork verifies from the log.

**Step 1 — Port the engine_set seam forward.** The parked branch `profiler-engine-adapter` @ `d86c935` has `profiler_engine.py` (the `ProfilerEngine`/`EngineSet` adapter), the threaded `run_spine(..., engine_set=...)` / `select_archetypes` polymorphism, and `fork_a_sos_ab.py`. It was built on **pre-fix** master. Port those four artifacts onto post-fix master, **reconciling with the L1/L2 fix** now in `tag_archetypes` + `_archetype_premium` (`fuel_payoff_threshold`, `is_payoff_anchored`, `fuel_distinctiveness_weight`, `ARCHETYPE_DISTINCT_TARGET`). Keep additive; authored path unchanged.

**Step 2 — Redesign the premium to use the tier gradient.** The lead hypothesis (mirror the authored L2 machinery, don't invent a parallel one): give `ProfilerEngine` a **tier-distinctiveness weight** so its cards flow through the existing L2 path in `_archetype_premium` — S = 1.0, descending for A/B/C — so depth and the quality average are **tier-weighted**, not flat-count. Equivalent levers to evaluate, pick the most principled (NOT a magic constant grid):
  - (a) tier-weighted depth + quality (S/A heavy, B/C light) via the L2 seam — preferred;
  - (b) a breadth-aware / per-engine `depth_target` (profiler target scaled to its tagging breadth);
  - (c) tier-gating as preprocessing (S/A only) — known floor (3/6), acceptable only as a fallback.
Resolve: does the profiler's `archetype_affinities` tier map cleanly onto a distinctiveness weight, and does it flow through L2 without touching the authored L2 behavior?

**Step 3 — SOS A/B (committed harness).** Build a post-fix `fork_a_sos_ab.py` equivalent: run the 6 SOS anchors through (A) authored and (B) the redesigned ProfilerEngine, compare #1 vs each pool's **expected** archetype (`stage2_anchor_pools.json`, current labels incl. Pool_3 = RW Lorehold). Report a per-pool table: expected | authored #1 | profiler #1 | match | lp_status | deck overlap. Profile source: `phase_10a_profiler_outputs/sos_claude_opus_4_6_20260528T172748Z_screened.json`. Reproduce these reference points as sanity anchors: authored 5/6@rem.70; naive (flat-membership) profiler 0/6; S/A-gated profiler 3/6.

**Step 4 — Acceptance + adjudication.** Viable if: (a) all 6 pools build Optimal 23-card decks through the ProfilerEngine; (b) profiler expected-match **≥4/6** (beats the 3/6 floor; ≥5/6 is the win); AND (c) **no authored regression** — authored still 5/6@rem.70 AND `python tests/test_orchestrator.py` GATE PASS unchanged (the snapshot is authored-driven). Invoke the **oracle-validator** subagent on the committed A/B. Divergences toward the *expected* archetype are improvements; adjudicate, don't auto-fail.

**Step 5 — Report; do NOT merge, do NOT wire Marvel.** Provide: the premium change (esp. the tier→distinctiveness decision + why), the additive port, the SOS A/B table, validator verdict, and a recommendation (clears ≥4/6 cleanly → candidate for Cowork verification + a separate Marvel-wiring kickoff; or capped at 3/6 without authored regression → report that the profiler premium is structurally capped, a real stop result).

## Scope discipline — what this is NOT
- Do **not** modify the authored SOS engines or any authored behavior. The committed authored 5/6 + the `tests/test_orchestrator.py` snapshot must stay byte-identical (Step 4c is a hard gate).
- Do **not** wire Marvel/TMNT into the live spine (separate kickoff, gated on this A/B).
- Do **not** touch Stage 4/5, the lean seam, the `demo/` slice, or F3.
- Do **not** hand-tune constants to pass the 6 anchors. Prefer one principled mechanism (the L2 tier-weighting). 6 SOS pools is a tiny sample — state explicitly that cross-set (Marvel/TMNT) + lived validation is still required before trusting the redesign beyond SOS.

## Stop-and-report triggers
- The profiler `archetype_affinities` tier can't map onto a usable distinctiveness weight (→ premium can't be tier-driven; report).
- The additive port can't preserve the authored 5/6 + snapshot gate (refactor is deeper than additive → stop).
- The redesign can't beat 3/6 without authored regression (→ the profiler premium is capped; that's a legitimate stop result, report it — do not patch around it).

## Logistics
Worktree `the-oracle-mtg-premium` off post-fix master; branch `stage2-profiler-premium`; own commit(s); report SHA + `git log` line. Cowork verifies the committed A/B independently before any merge. Marvel wiring is a separate kickoff gated on this clearing ≥4/6.
