# Next Cowork Session — Handover Brief (drafted 2026-06-19)

Disposition: one-time disposable — overwrite once the next session begins. Supersedes `next_cowork_session_brief_2026-06-17.md` (git rm that one — confirm in §2).

**State in one line:** The pre-Marvel **build window is done** — orchestrator spine v1 + v2 (lean) and the mechanic-coverage tripwire are shipped/merged; the profiler→engine adapter (Fork A) and the F3 removal signal are **built but parked on lived Marvel play**; the lead forward item is **Stage 2 archetype-signal weighting**, which the adapter A/B diagnosed and which wants lived reps to tune. The real next work begins after Anthony plays Marvel (Arena 6/23, set 6/26).

## §1 Read first
Auto-loaded: `PROJECT_STATE.md` (refreshed — Recent-decisions has six 2026-06-19 rows) + the `oracle-project` SKILL. Then:
- `ROADMAP_HIGH_LEVEL_2026-06-19.md` — the milestone map (done / parked / next / future).
- `fork_a_profiler_engine_adapter_investigation_2026-06-19.md` — why the adapter is the right infra + the SOS A/B design.
- `phase_10c_color_pair_ceilings_investigation_brief.md` — **read the 2026-06-19 CORRECTION on F2** (the "~13" anchor is discredited).
- `orchestrator_spine_v1_brief.md` — the spine's scope boundaries (stops at Stage 3).

## §2 Verify before trusting (Anthony runs git — Cowork never does)
- `git -C C:\dev\the-oracle-mtg log --oneline -15` → should show this session's commits: ideas_backlog capture; spine v1 + tests; lean-seam-v2 `--no-ff` merge; mechanic-coverage + runbook 3b; deps/requirements; governance git-discipline; Fork A reframe/outcome + F3 park + lean records.
- **Parked branches preserved on origin:** `git branch -r` should show `origin/profiler-engine-adapter` and `origin/f3-removal-depth` (push them if missing — don't let parked work strand).
- `git worktree list` → only the main checkout (the `-fork-a`, `-f3`, `-lean` worktrees removed after use).
- `python tests/test_orchestrator.py` → GATE PASS (6/6 Optimal, snapshot baseline no-drift).
- Confirm `next_cowork_session_brief_2026-06-17.md` is deleted.

## §3 What shipped this session (2026-06-19)
1. **Ideas backlog** — Chat-role product/strategy session captured (finance product, format/venue verdicts, distribution, commercial sizing, calibration methodology, hooks, simulation, branding, roadmap).
2. **Orchestrator spine v1** — first end-to-end Stage 2→3 chain (SOS-only, stops at Stage 3) + test gate. MERGED.
3. **Lean seam (spine v2)** — curve-derived lean selection (`select_lean`) replacing the hardcoded midrange. Cowork-verified not aggro-biased. MERGED.
4. **Mechanic-coverage check** — `mechanic_coverage_check.py` + runbook Step 3b (Stage-1 rules-coverage tripwire; SOS12/TMNT11/MSH8%, not a Marvel blocker). MERGED.
5. **Fork A adapter** — `ProfilerEngine`, additive, branch `profiler-engine-adapter`. PARKED (A/B 2/6 < 3/6 authored).
6. **F3 removal-depth signal** — `removal_depth.py`, branch `f3-removal-depth`. PARKED; **the "~13" anchor was discredited** (phantom cards + M.O.D.O.K. misread; true clean black removal ≈ 6–8).
7. **Governance** — Code git-handoff discipline added (commit where main can see it; verify via `git log` not `git status`) after a stranded-worktree incident. `requirements.txt` added.

## §4 Open threads (each with its unblock)
1. **Stage 2 archetype-signal weighting — LEAD.** The adapter A/B showed generic quality/removal/curve terms out-vote the archetype signal (both the authored Silverquill over-fire and the adapter's 2/6 are this same disease; engine-source-agnostic). *Unblock:* lived Marvel reps to tune against. *Method hint (validate, don't assume):* re-weight the archetype term vs. the generic terms in Stage 2 viability. Subsumes the parked Silverquill over-fire.
2. **Fork A adapter** — parked, sound infra below parity; revisit *after* the Stage-2 weighting lever lands (it lifts both authored + adapter paths). Branch preserved.
3. **F3 removal signal + ceilings §4** — parked. *Unblock:* a re-derived removal definition (strict-vs-liberal) + lived classification; do NOT trust the "~13". Vocab-expansion to a lived target is warranted.
4. **D-4 lived label upgrade** — ready the moment Marvel is played. Fill `marvel_lived_label_capture_worksheet.md` BEFORE reading model output (preserves the measurement).
5. **Stage 4-5 + integration-design decision** — held until Stage 4-5 design + Claude Design context (Mode A first; Mode B deferred). The spine's v1 build object is what Stage 4-5 gets designed against.
6. **Marvel optimizer at release** — the profile is done, but archetype-selection quality is soft (~2-3/6 both engines). Manage expectations: Marvel won't have a great optimizer at 6/26 under any cheap path; the quality work is post-play.

## §5 Elicit / confirm with Anthony
- **Has Marvel sealed been played yet?** (Arena 6/23.) Master gate for threads 1–4.
- Which next: Stage 2 weighting (post-play) vs. something buildable now? (Pre-Marvel buildable items are largely exhausted — spine v1/v2, mechanic-check all shipped.)
- Confirm §2 (clean + pushed; parked branches on origin; worktrees clean; old brief deleted).

## §6 Strategic framing to carry
- **Infrastructure is done; quality is next, and quality wants lived play.** Spine v1+v2, profiler, onboarding all shipped; the lever that makes builds *good* (Stage 2 weighting) is post-Marvel.
- **Anchors before formulas.** This session twice proved its worth: the adapter A/B and the F3 "13" both surfaced that prior targets were soft/wrong before they got tuned into formulas.
- **Don't trust the "~13" removal anchor** — re-derive it from lived play.
- **Headline risk:** indefinite subsystem polishing while the integration spine (Stage 4-5 + Mode-A consumer + API/UI) stays parked. Anchor on a first end-to-end, friend-playable demo.

## §7 Pointers
- `PROJECT_STATE.md` — current state + the six 2026-06-19 decision rows.
- `ROADMAP_HIGH_LEVEL_2026-06-19.md` — milestone map.
- `orchestrator.py` (+ `tests/test_orchestrator.py`) — the spine v1+v2.
- `fork_a_profiler_engine_adapter_*` — adapter investigation + kickoff.
- `phase_10c_color_pair_ceilings_investigation_brief.md` — ceilings + the F2 correction.
- `mechanic_coverage_check.py` + `NEW_SET_ONBOARDING_RUNBOOK.md` Step 3b.
- `ai_tool_governance.md` — roles + the new git-handoff discipline.
