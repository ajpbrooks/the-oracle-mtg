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

---

## DECISION (Anthony, 2026-06-25) + revised §2 — tolerant assertion (NOT the fixture)

Code's §1 (committed `stage2_snapshot_reproducibility_s1_findings_2026-06-25.md`) pinned it: the flip is driven by **`llm_cache_stage1.sqlite` / a live key alone** (the 201 MB `llm_cache.sqlite` is irrelevant to the Stage-2 pick); **only Pool_5 flips**, a genuine **0.08 coin-flip** (Lorehold 8.86 vs Prismari 8.78); the other 5 picks are regime-stable; **Pool_3 is NOT a near-tie** (Lorehold wins both regimes, 0.22/0.36 → label-review, not this fix). Anthony's earlier cache-aside anomaly is explained: main's `.env` carries a live key that `config.py` loads at import, so a blanked shell var didn't make the run cold — it made live Haiku calls → Lorehold.

**Anthony §5 decisions:**
1. **Canonical regime = warm/LLM-override** (deployment-representative). The product + demo run warm → Pool_5 = Lorehold → **4/6** is what the tool produces.
2. **Fix approach = tolerant assertion (NOT the frozen fixture).** The entire problem is one 0.08 coin-flip pool, so the fixture is overkill (and would pin an arbitrary side); pure re-baseline would lock a partial-cache result. Tolerance is proportionate.

**Revised §2 (Code — small, test-only):**
- In `tests/test_orchestrator.py` [7] snapshot: assert **Pool_5 ∈ {SOS Prismari Opus, SOS Lorehold Flashback}** (tolerated coin-flip — either passes); keep the other 5 as **deterministic** expected #1 picks (Pool_1/2 Silverquill, Pool_4/6 Lorehold = HIT; Pool_3 = Lorehold, a **documented miss** vs the Witherbloom label → label-review).
- Retire the "5/6 / DRIFT" framing. New snapshot reads: **4 deterministic HITs (1,2,4,6) / 1 documented miss (Pool_3, label-review) / 1 tolerated coin-flip (Pool_5, 0.08 margin; warm→Lorehold, cold→Prismari, both accepted).**
- **NO scoring change, no fixture, no API, no engine/ceiling/LP/demo changes.** Test assertion + comments only.
- **Gate:** the snapshot PASSes in BOTH warm (key/cache present) and cold (keyless) regimes; the 5 non-Pool_5 picks assert deterministically; full orchestrator gate PASS. oracle-validator light.

The frozen-fixture §2 above is **WITHDRAWN** (retained as the considered-and-rejected alternative — overkill for a single coin-flip pool).
