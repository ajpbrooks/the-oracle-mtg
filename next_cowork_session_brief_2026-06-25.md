# Next Cowork Session — Handover Brief (drafted 2026-06-25)

**Disposition:** one-time disposable — overwrite once the next session begins.

**State in one line:** the integration spine turned the corner — **Mode-A demo (b) v1 is live + merged**, the **Stage-2 Silverquill over-fire is fixed (honest 4/6 + Pool_3 label-flip → 5/6)**, the **F3 removal-depth signal is merged**, and the **orchestrator snapshot is now a reproducible hard gate**. All pushed to `origin/master` (HEAD `da2342d`). The forward unlock is **friend feedback on the demo**; the forward build is the **ceilings §4 floor formula** (gated on more lived anchors).

## §1 Read first
Auto-loaded: `PROJECT_STATE.md` + the `oracle-project` SKILL. Then, as relevant:
- `demo_mode_a_thin_slice_spec_2026-06-25.md` — the demo's design + the v1 data contract.
- `stage2_silverquill_overfire_diagnosis_2026-06-25.md` — the full Stage-2 diagnosis + RESOLUTION + CORRECTION + POOL_3 RULING (read the bottom three sections; the 4/6 + Pool_3-flip story is there).
- `phase_10c_color_pair_ceilings_investigation_brief.md` — the ceilings work (F1–F8 + the D10c-12 ratified unit + F7/F8 lived anchors).
- `stage2_snapshot_reproducibility_brief_2026-06-25.md` — the snapshot tolerance decision (Pool_5 coin-flip).

## §2 Verify before trusting (Anthony runs git — Cowork never does)
- `git -C C:\dev\the-oracle-mtg log --oneline -14` → should show this session's chain ending at the **`pool3-label-flip` merge** (after the `da2342d` snapshot merge), incl. the demo merge (`06cbdc7`), the Silverquill merge, the F3 merge, and the Cowork doc commits. All pushed.
- `python tests/test_orchestrator.py` → GATE PASS; section [7] is now a **hard tolerant** assertion (5 deterministic picks + Pool_5 coin-flip). On a warm checkout Pool_5 shows Lorehold; cold shows Prismari — both pass.
- `python -m demo.server` then open `http://127.0.0.1:<port>` → the Mode-A demo should serve; try a SOS preset + a pasted pool.
- Section [7] now reads **5 deterministic HITs (1/2/3/4/6) + Pool_5 coin-flip** — the Pool_3 label-flip (Witherbloom→Lorehold) is applied (branch `pool3-label-flip`); `stage2_holdout_test.py` is 6/6. (If `git log` lacks the `pool3-label-flip` merge, it was committed-not-merged at session end — merge it.)

## §3 What shipped this session (2026-06-25)
1. **Marvel lived ceilings chain (D10c-11..15):** lived N=2 type-label capture (0 clear misses; multi-modality finding); ceiling-unit **ratified (ii) per-type + (c) floor + (d) low-conf suppression** (build-conditional deferred on circularity, Grok-vetted); **F3 broad removal-depth signal built + merged**; **UG + WR lived anchors** (F7/F8) → the pool-variance guardrail (tune §4 to set-depth + appetite, not lived run-counts).
2. **Stage-2 Silverquill over-fire — FIXED + merged.** Diagnosis refuted the handover brief's hypothesis (it's archetype-premium *precision degeneracy* — the engine tags all generic interaction as fuel, echoing quality — not under-weighting). Fix = L1 payoff-conditional fuel + L2 distinctiveness-weighted premium. Honest **4/6** (deployment/warm). **Pool_3 label flipped → 5/6** (Anthony Rule-4; anchor correction, not engine).
3. **Mode-A demo (b) v1 — built + merged.** Paste pool → `run_spine` → view-model → local FastAPI + page. Honest stubs (manabase pip-split, reused reasoning as "why", heuristic confidence). The first friend-playable build tool.
4. **Snapshot reproducibility — merged.** Pool_5 is a 0.08 coin-flip driven by the LLM-cache regime; the snapshot now **tolerates** it and is a hard gate, reproducible warm + cold.
5. **Incident:** a `--no-ff` merge truncated two working-tree files (cloud-sync-class corruption); caught + restored from git; logged in `ai_tool_governance.md`. Post-merge `py_compile` check is now standard.

## §4 Open threads (each with its unblock)
1. **Pool_3 label-flip — DONE this session** (branch `pool3-label-flip`; snapshot 5/6, holdout 6/6). Only possible residual: confirm it merged to master. **The live #1 priority is now thread 2 (demo → friend feedback).** Minor pre-existing item surfaced during the flip: a Pool_2 splash-detection `[PARTIAL]` in `stage2_holdout_test.py` (Thunderdrum Soloist picked over Molten-Core Maestro, cold-regime) — confirmed present on clean master, **not** a regression; it's the parked "splash key/no-key environment divergence." Low priority.
2. **Demo v1 → friend feedback — THE unlock.** Anthony runs it for the 3–4 MTG friends; their reactions drive v2 (Stage-4 manabase, a real rationale layer, Mode-B signals, the React UI). Unblock: none — just do it.
3. **Ceilings §4 floor formula.** The lead ceilings build, still gated: needs the F3 depth signal (merged ✓) + ≥2–3 **lived** anchors validated (have UB-deep, UG-light, WR-pool-starved). Tune to set-depth + appetite, NOT lived run-counts (D10c-15). Unblock: more lived anchors (next sealed pools) + a §4 design brief.
4. **Fork A adapter re-check.** The Silverquill diagnosis revised the "engine-source-agnostic" framing — re-check whether the profiler's `archetype_affinities` over-fire Silverquill the same way, or whether quality-screened profiler tagging is *more* discriminating (would change the adapter calculus). Unblock: a focused Cowork analysis; not urgent.
5. **Marvel optimizer quality.** Lived labels captured (D10c-11); the type classifier is soft on the synergy↔midrange boundary. Post-play refinement; manage expectations.

## §5 Pointers
- `PROJECT_STATE.md` — current state + recent-decisions (D10c-11..15) + active briefs.
- `stage2_silverquill_overfire_diagnosis_2026-06-25.md` — Stage-2 full story (4 findings + RESOLUTION + CORRECTION + POOL_3 RULING).
- `demo/` — the Mode-A demo (server, adapters, page, README).
- `phase_10c_color_pair_ceilings_investigation_brief.md` + `removal_depth.py` — ceilings + the merged depth signal.
- `marvel_lived_label_capture_worksheet.md` + the msh profiler run — the lived Marvel labels.
- `ai_tool_governance.md` — roles + the new merge-integrity discipline.

## §6 Strategic framing to carry
- **Infrastructure → quality → integration: all three advanced today.** The demo exists; the picker is honest; the snapshot is enforced. Don't let it slide back into indefinite subsystem polishing — the next real signal is **friend feedback**.
- **Anchors before formulas kept paying off** — three times this session a leading hypothesis (the brief's Stage-2 theory, the cache-regime theory, the iteration-order theory) was refuted by investigation before it got built into a fix. Trust the investigation-first split.
- **Cowork verifies the committed artifact, not the report** — caught the cache red-herring, the truncation, and the environment-mismatch this session.
