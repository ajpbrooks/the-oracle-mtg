# Brief — Stage 2 Snapshot Reproducibility (frozen score fixture) (2026-06-25)

**Supersedes** `stage2_pick_determinism_fix_code_kickoff.md` — whose premise (iteration-order nondeterminism) was **refuted by Code's §1**: the Pool_5 flip tracks the **LLM-override score** of low-confidence cards (cache/regime state), not `set`/`dict` iteration order. There is no iteration-order bug to pin; the variance is genuine Stage-1 *score* variance.

**Role:** Cowork-owned investigation + an Anthony regime decision, then a Code implementation. **Model (Code): Opus 4.8.** Investigation-first. Branch (when implementing): fresh worktree off master `stage2-snapshot-fixture`.

## Problem (precise)
The orchestrator Stage-2 pick snapshot is **not reproducible across environments** because **Pool_5 is a near-tie (Prismari ↔ Lorehold)** whose winner depends on the Stage-1 scoring regime:
- **Warm cache / LLM-override scores** (Anthony's deployment main checkout): Pool_5 → **Lorehold**, snapshot **4/6**.
- **Cold / rules-only** (Code's fresh worktree; Cowork's Python-3.10 sandbox; the *committed* baseline): Pool_5 → **Prismari**, snapshot **5/6**.

So the recorded "5/6" is the **cold/rules-only** regime; deployment runs **warm/LLM** = **4/6**. Neither is reproducible from a fresh clone *as deployment behaves* (the warm cache is a 200 MB gitignored regenerable binary). **The snapshot tests a different regime than deployment, and its result depends on cache presence.**

> **Unresolved contradiction to reconcile in §1:** Anthony's cache-aside experiment gave Lorehold (4/6), not the cold Prismari (5/6) Code reports — likely because that run *recreated* `llm_cache_stage1.sqlite` mid-run (the rename collision), so it wasn't cleanly cold. §1 must pin this before the regime is locked.

## §1 — Investigation FIRST (pin the mechanism + the regime; commit before §2)
1. **Controlled cache toggle, hash seed fixed.** With `PYTHONHASHSEED=0`, run the 6-pool Stage-2 snapshot in four states — (a) both caches present, (b) only `llm_cache.sqlite`, (c) only `llm_cache_stage1.sqlite`, (d) neither — **each from a clean start (no mid-run recreation; set the key blank so no live calls, and delete any cache the run recreates between trials)**. Record Pool_5's #1 pick + the **#1-vs-#2 viability margin** in each state. Output: *which* cache drives the flip, and confirmation that Anthony's anomaly was the mid-run recreation.
2. **Confirm Pool_5 (and Pool_3) are genuine near-ties** — report the margins (expect small, <~0.2). This justifies treating them as coin-flips, not failures.
3. **Confirm the canonical regime = warm/LLM-override** (the calibrated, intended Stage-1 pipeline; rules-only is the *degraded* fallback). Surface for Anthony sign-off (§5).

## §2 — Implementation: a frozen score fixture (after §1 + Anthony's regime call)
- **Capture** the canonical (warm/LLM-override) Stage-1 scored output for the **6 SOS anchor pools** into a small **committed JSON fixture** (`tests/fixtures/sos_stage1_scores.json` or similar) — per card: the fields Stage-2 consumes (`base_quality`, the role/removal flags, cmc, colors). This freezes deployment-representative scores once.
- **Wire the snapshot test** (`tests/test_orchestrator.py`) to build Stage-2 inputs **from the fixture**, bypassing live Stage-1 LLM scoring. The test becomes **hermetic**: reproducible from a fresh clone, no 200 MB cache, no API, deterministic.
- The fixture is **captured, not recomputed** — it does NOT change any scoring logic. Regenerating it later (new model/calibration) is a deliberate, reviewed step, with a documented `make`/script to rebuild it.

## §3 — Re-baseline + gate
- **Re-baseline** the snapshot to the fixture-derived result — the deployment-true **4/6** (if warm is ratified) — with **Pool_3 and Pool_5 documented as borderline near-ties**, not failures.
- **Gate:** the snapshot returns **identical picks** across `PYTHONHASHSEED` 0/1, across Python 3.10/3.14 if available, and **from a fresh clone with no cache present** (because it reads the fixture, not live scores). Full orchestrator gate PASS. oracle-validator light (test-infra, not calibration).

## §4 — Scope guards
- **No scoring change.** The fixture captures existing scores; engines/ALPHAs/ceilings/LP/profiler/demo untouched. Flag-and-stop if reproducibility appears to need a scoring change (it shouldn't).
- Touch only: the new fixture file, its capture script, and the snapshot test's input path.
- Do **not** track the 200 MB `llm_cache.sqlite` (anti-pattern) — the fixture replaces the need for it in the test.

## §5 — Decisions for Anthony
1. **Canonical regime = warm/LLM-override (deployment-representative)?** Cowork recommends **yes** — it's the intended pipeline; rules-only is the degraded fallback. (If "cold rules-only" were chosen instead, the snapshot would test a regime the product doesn't use.)
2. **Fixture vs. lighter alternative.** Cowork recommends the **fixture** (restores the snapshot's signal value — drift then means something). Lighter option if you'd rather not build it: just **re-baseline to 4/6 and accept informational drift** on cold environments (the snapshot is non-gating, so this is cosmetic) — cheaper, but the snapshot stays environment-sensitive and a real future drift could hide in the noise.
3. **Pool_5 + Pool_3 near-tie label-review** — already queued (PROJECT_STATE); independent of this brief.

## Demo note
The Mode-A demo (b) runs **warm** on the main checkout = deployment standard. A *fresh-clone* demo would be cold (rules-only) until the cache regenerates — a known caveat to document, not a blocker; the same fixture could later seed a demo "offline mode" if wanted.

**Definition of done:** §1 committed (mechanism pinned, margins reported, contradiction reconciled, regime ratified by Anthony); fixture captured + committed; snapshot reads the fixture and is reproducible from a fresh clone (no cache/API) across hash seeds/Python versions; re-baselined to 4/6 with Pool_3/Pool_5 as documented near-ties; gate PASS.
