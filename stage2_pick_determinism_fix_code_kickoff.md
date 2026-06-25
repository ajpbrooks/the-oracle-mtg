# Code Kickoff — Stage 2 Pick Determinism Fix (2026-06-25)

> **⚠ SUPERSEDED 2026-06-25** by `stage2_snapshot_reproducibility_brief_2026-06-25.md`. Code's §1 investigation **refuted this brief's premise**: the Pool_5 flip is driven by the **LLM-override score** of low-confidence cards (cache/regime state), **not** `set`/`dict` iteration order. There is no iteration-order bug to pin. The real fix is a **frozen score fixture** (see the superseding brief). Retained as audit trail.

**Handoff:** Cowork (drafts/owns) → Claude Code (implements). **Model: Opus 4.8.** **Investigation-first: §1 before §2.** Branch: fresh worktree off master named `stage2-determinism` (create explicitly; no internal `.claude/worktrees/`). Git is Code/Anthony — Cowork never runs git.

## Context / symptom
Stage 2's #1 pick for **Pool_5 flips Prismari ↔ Lorehold across Python versions** (Lorehold on the deployment **3.14**, Prismari on a **3.10** sandbox), with identical code, data, and scoring regime — confirmed cache-independent (`stage2_silverquill_overfire_diagnosis_2026-06-25.md` CORRECTION). Pool_5 is a genuine **near-tie** (like Pool_3), so a hair of nondeterminism tips it. This makes the orchestrator snapshot "drift" spuriously and makes the demo's recommendation non-reproducible. **Fix = make the pick deterministic across environments — NOT a scoring/calibration change.**

## §1 — Investigation FIRST (find where order-sensitivity enters; commit before §2)
Locate every place a pick can depend on `set`/`dict` iteration order or an unstable sort tie-break, in `stage2_archetype_selector.py` (+ anything it calls):
- `tag_archetypes` returns **`set`s of card names**; downstream membership/iteration over sets is order-nondeterministic across runs/versions (string hash). Check `_archetype_premium` (iterates tagged cards), `_top_n_cards` / the top-23 selection (ties at the quality cutoff — which card makes the 23 can flip), `enumerate_configs`, and the final `select_archetypes` `filtered.sort(...)` tie-break (`_color_set_key`) + the dedup loop.
- **Reproduce the flip deterministically:** run the 6-pool snapshot under `PYTHONHASHSEED=0` vs `PYTHONHASHSEED=1` (same interpreter) — if Pool_5 flips, it confirms hash-order sensitivity and pinpoints the path. Document the exact locus (which set/sort, which cards swap at Pool_5's margin).

## §2 — Fix (deterministic ordering; NO scoring change)
- Make every pick-affecting iteration **deterministically ordered**: sort sets by a stable key (card name) before iterating; ensure the top-N card selection breaks quality ties by a stable key (e.g. name); ensure `select_archetypes`'s final sort has a **total, stable tie-break** (e.g. `(viability, color_key, archetype_name)`) so equal-viability configs always order the same way.
- **Do NOT change any ALPHA, coefficient, threshold, or the L1/L2 Silverquill logic.** Scores must be byte-identical; only the *resolution of ties / iteration order* becomes fixed. The goal is reproducibility, not moving a pick.
- Whatever Pool_5 (and any near-tie) lands on after pinning is fine — it's a near-tie either way; the **label-review** (PROJECT_STATE) decides whether the expected label should change. This brief only guarantees the answer is the *same everywhere*.

## §3 — Gate
- **Cross-environment reproducibility:** the 6-pool Stage 2 snapshot returns **identical #1 picks** under `PYTHONHASHSEED=0`, `=1`, and (if available) Python 3.10 vs 3.14. Pool_5 no longer flips.
- **No scoring drift:** every pool's `viability_score` for every config is unchanged vs pre-fix (assert equality on the full ranking values, only order of exact-ties may settle).
- **Re-baseline the orchestrator snapshot** in `tests/test_orchestrator.py` to the now-deterministic result (**4/6** on the deployment environment), with Pool_3 + Pool_5 documented as borderline near-ties (not failures).
- Full orchestrator gate PASS; oracle-validator light (this is a determinism/test-hygiene fix, not calibration).

## §4 — Scope guards
- Touch only the iteration/tie-break ordering + the test snapshot. **No** changes to scoring, engines, ceilings, profiler, Stage 1/3, the LP, or the demo.
- Flag-and-stop if removing nondeterminism appears to require a scoring change (it shouldn't).

## Handoff
Commit on the branch (visible to master via `git log`); do NOT self-certify or merge. Report: §1 locus + the PYTHONHASHSEED reproduction, the ordering changes made, the cross-seed/version identical-picks proof, the unchanged-scores proof, and the re-baselined snapshot. Cowork verifies from the committed artifact (ideally across two Python versions); Anthony/Code merges.

**Definition of done:** Pool_5 (and all picks) deterministic across hash seeds / Python versions; scores unchanged; snapshot re-baselined to 4/6; gate PASS; committed on branch.
