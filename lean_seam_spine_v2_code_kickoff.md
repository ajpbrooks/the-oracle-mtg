# Lean seam (spine v2) — curve-derived lean selection: Claude Code Kickoff

**Cowork → Code handoff (2026-06-19).** Replace the hardcoded `lean="midrange"` in the orchestrator with a **curve-derived lean selection** per config. Authoritative context: `orchestrator.py` + `orchestrator_spine_v1_brief.md` (the v1 spine; this is its v2 increment). **Model:** Sonnet 4.6. No API key needed.

**The decision is already made (Cowork-ratified) — implement it, don't redesign it.** Lean is chosen by matching the config's color-eligible curve to the nearest existing Stage 3 `CURVE_TARGET`. This is a structural heuristic, NOT calibrated precision. Do NOT add per-archetype lean maps (set-specific), do NOT change `CURVE_TARGETS` values or `lean_modifier`, do NOT touch Stage 4/5. If you find yourself wanting to tune which lean a pool "really wants," stop — that's a lived-play/Mode-A question, out of scope.

---

**Step 0 — Worktree (git discipline, `ai_tool_governance.md` → Claude Code → Git discipline).** `git -C C:\dev\the-oracle-mtg worktree add ..\the-oracle-mtg-lean lean-seam-v2` (from main). Commit on branch `lean-seam-v2`; report the commit SHA + `git log --oneline` line. Branch from current master.

**Step 1 — Build a `select_lean(config, scored_pool)` helper** (in `orchestrator.py`, or a small module it imports):
- Gather the config's **color-eligible** cards (color_identity ⊆ config colors incl. splash, screen-passers) — reuse the existing eligibility logic (`stage2_archetype_selector._eligible_cards` / `_top_n_cards`); do NOT reinvent it.
- Compute the curve distribution (CMC buckets) of the **top ~23 by base_quality** — this is **lean-independent** (chosen before any lean is applied), which avoids the circularity of lean→selection→lean.
- Compare that distribution to each lean's target in `stage3_lp.CURVE_TARGETS` via a simple bucket-distance (e.g. sum of absolute per-bucket differences). Return the **nearest** lean; on a tie or near-tie, return `"midrange"` (the safe default).

**Step 2 — Thread it through, backward-compatibly.** In `orchestrator.run_spine` / `_s2_to_s3_config`: change the lean default from the hardcoded `"midrange"` to `"auto"`, where `"auto"` means "call `select_lean` per config." An explicit `lean="aggro"|"midrange"|"defensive"` still **forces** that lean (preserve the override — it's the testing + future Mode-A entry point). Record the selected lean in the build result (the `config` dict already carries audit fields like `_stage2_rank`).

**Step 3 — Validate.**
- **Structural (HARD):** `python tests/test_orchestrator.py` still passes. Note: lean affects Stage 3 *deck contents*, NOT the Stage 2 *archetype pick* — so the test's 6/6 Optimal + 23-spell freeze must hold and the Stage-2 pick snapshot must be **unchanged**. If the snapshot drifts, something is wrong (lean leaked into Stage 2) — stop and flag. If a hard assert breaks, that's a real regression — report, don't paper over.
- **Sanity:** print the derived lean per SOS anchor pool + the curve that drove it. Confirm the result isn't degenerate (not all six → midrange; low-curve pools should lean aggro, top-heavy pools defensive). Report the table.

**Step 4 — Report back; do NOT merge.** Provide: the `select_lean` logic, the backward-compat wiring (auto default + override preserved), the test pass, and the per-pool derived-lean table. Run the **oracle-validator** subagent on the committed result. Cowork independently verifies the test + the lean table before any merge.

**Stop-and-report triggers:** the Stage-2 pick snapshot drifts (lean leaked upstream — bug); reusing the eligibility helpers requires a non-additive refactor of Stage 2/3 (means the seam is wrong — stop); the derived lean is degenerate (all-midrange → the distance metric isn't discriminating — report, don't force variety artificially). Anything past Steps 1–3 → flag, don't fold in.

**Logistics.** Worktree `the-oracle-mtg-lean` (from main), branch `lean-seam-v2`. Own commit(s); report SHA + `git log` line. Cowork blesses → `--no-ff` merge to `master`.
