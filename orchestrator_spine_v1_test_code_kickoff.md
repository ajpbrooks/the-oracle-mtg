# Orchestrator Spine v1 — Test + Edge-Case Hardening: Claude Code Kickoff

**Cowork → Code handoff (2026-06-19).** Cowork built the first end-to-end Stage 2 → Stage 3 spine (`orchestrator.py`) and validated the happy path (6/6 SOS anchor pools build Optimal decks). This kickoff hardens it: a real test in `tests/`, the edge cases the happy path did not exercise, and a regression freeze. Authoritative context: `orchestrator_spine_v1_brief.md` (scope boundaries + findings F1–F3). **Model:** Sonnet 4.6. No profiler run, no API key needed.

**Scope discipline up front — this is a *minimal v1 spine*, do not grow it.** OUT OF SCOPE and explicitly forbidden in this pass: Stage 4/5 work; the profiler→engine adapter (fork A); any fix to the Stage 2 "Silverquill over-fire" (known/parked — see F3); redesigning the hardcoded `lean="midrange"` seam. If you see those, flag — do not implement. The job is test coverage + correctness review of the code *as scoped*, nothing more.

---

**Step 0 — Precondition (Anthony, not Code).** `orchestrator.py` + `orchestrator_spine_v1_brief.md` are **not yet committed**. Anthony commits them to `master` first; Code then branches from that commit. Confirm both files are present and committed before starting.

**Step 1 — Read + review the module.** Read `orchestrator.py` against the brief. Sanity-review, and flag (don't auto-fix) anything genuinely wrong: the `_s2_to_s3_config` adapter mapping, the broad `except` blocks (intentional — the spine surfaces failures into `result["errors"]` rather than swallowing; confirm that's actually what happens), and any silent-failure path. Confirm `pulp` is a declared dependency somewhere (requirements/Makefile/setup) — Stage 3 needs it and it was installed ad-hoc during the build; if it's undeclared, **flag it** (one-line note, don't restructure deps here).

**Step 2 — Write `tests/test_orchestrator.py`, matching existing `tests/` conventions** (use the framework, naming, and fixtures already in `tests/` — do not introduce a new test stack). Exercise, at minimum:
  1. **Happy path / structural invariants (HARD asserts):** all 6 SOS anchor pools run end-to-end; each top build returns `lp_status == "Optimal"`, exactly 23 spells, and no entries in `result["errors"]`. This is the 6/6 freeze.
  2. **Config adapter in isolation:** feed `_s2_to_s3_config` a synthetic Stage 2 config with **>1 splash color**; assert `splash_color` = first, `_dropped_splash` = the rest (the multi-splash loss must be visible, not silent). Also assert the `main_colors→colors` / `splash_colors→splash_color` / default-`lean` mapping.
  3. **`must_include`:** run a pool with a real must-include list (source from `must_include_confirmations_2026-05-15.json` for the matching pool); assert those names appear in the built deck. Then pass a name **absent from eligible candidates** and assert it is skipped gracefully (no crash — per `build_deck` docstring, Gate 1 catches the miss post-solve).
  4. **LP-infeasible fallback:** construct a config Stage 3 can't satisfy (e.g. a color pair with too few eligible cards); assert `run_spine` does not raise and surfaces the non-Optimal status / greedy fallback rather than crashing.
  5. **`goodstuff` path:** a config with `archetype="goodstuff"` builds without error.
  6. **Degenerate inputs:** empty pool → `errors` populated, no exception. `build="all"` → builds all `top_n` configs.

**Step 3 — Regression snapshot (NOT a hard golden).** Record the current Stage 2 archetype-pick table (expected-vs-#1, currently 3/6 match, Silverquill #1 in 5/6). **Do not assert the exact picks as required pass/fail** — that would encode the known Silverquill over-fire as correct behavior. Instead capture it as a snapshot the test prints/compares and flags on change, so that when the over-fire fix eventually lands the diff is surfaced for review. If `select_archetypes` proves non-deterministic across runs (Stage 1 LLM-override cache), freeze only the structural invariants from Step 2.1 and keep the pick table as an informational snapshot.

**Step 4 — Report back; do NOT merge.** Provide: the review notes from Step 1 (incl. the `pulp`-dependency disposition), the new test file + a green run, confirmation of the 6/6 structural freeze, and whether `select_archetypes` was deterministic (drives whether the pick table is asserted or snapshotted). Cowork independently verifies before the `--no-ff` merge (phase norm — don't self-certify).

**Stop-and-report triggers:** the adapter turns out to have a real correctness bug (don't quietly fix mid-test — surface it, we adjudicate); `select_archetypes` is non-deterministic enough to make even structural asserts flaky; a test requires touching `stage2`/`stage3` internals to pass (means the seam is wrong — stop, report). Anything beyond tests + the Step-1 review notes → flag, don't fold in.

**Logistics.** Explicit worktree `the-oracle-mtg-orchestrator-spine-test`, branch `orchestrator-spine-v1-tests`. Own commit; report back with the validation output. Cowork blesses → `--no-ff` merge to `master`.
