# Next Cowork Session — Handover Brief: Marvel Onboarding + 10c Close-out

**Created:** 2026-06-12 (Cowork, end of session). **Disposition:** one-time disposable — delete/overwrite once the next session begins.
**Goal of next session (timing-dependent):** Phase 10c classifier work is **shipped + merged + verified**. The next real event is the **Marvel (`msh`) sealed onboarding** — startable as soon as the **full** set is on Scryfall (Anthony estimates **~June 17–19**, ahead of the 26th official release; **don't profile partial spoiler data** — verify the card count first). It's the novel-branch's first genuine test, the N=2 calibration anchor, and the first real runbook run. One small Code task (§5.3 gate hardening) is queued to land before that. Mostly: confirm §5.3 landed → run/verify the Marvel onboarding → open the post-Marvel calibration pass.

## §1 Read first
Auto-loaded on session start: `PROJECT_STATE.md` (refreshed 2026-06-12 — 10c classifier shipped/merged), the `oracle-project` SKILL, `MEMORY.md` if present. Then read:
* `phase_10c_decisions.md` — **D10c-1..6** (the full 10c audit trail: scope, novel-ceiling/enum, ship-with-Change-2b disposition, cache + key bugs, the verification PASS).
* `NEW_SET_ONBOARDING_RUNBOOK.md` — the step-by-step for onboarding a set; **Marvel `msh` is pre-filled** (code, run command, cost/size notes). This is the spine of the Marvel session.
* This brief's §3 (the §5.3 task spec) and §4 (what to elicit).

**Verify before trusting this brief** (a stale handoff bit a prior session — and Cowork itself tripped on a stale worktree read this session; verify the *committed* state):
* `git -C C:\dev\the-oracle-mtg log --oneline --merges -3` → should show the **Phase 10c classifier merge** (`--no-ff`, message "Merge Phase 10c…" / branch `phase-10c-classifier-redesign`, was `aeacfad`).
* `git status` clean; `git worktree list` shows no `phase-*`/`legacy-*` siblings (pruned this session; the `.claude/worktrees/*` internal ones may remain).
* `python -m profiler.validate_acceptance --committed HEAD` → OVERALL: PASS (the hardened gate on master).
If any is off, stop and reconcile before proceeding.

## §2 State at handoff — what closed this session
* **Phase 10c classifier instrumentation redesign — SHIPPED + merged + independently verified.** The three D10b-6 changes (structured `archetype_type`+`type_confidence` for every archetype — 2/15→**10/10 auditable**; novel/none branch; flag decoupled from ceiling-movement → Trigger 7 on classification uncertainty) **plus Change 2b** (Step-1 *define-vs-ride* disambiguation for set-signature mechanics). Result: TMNT type-accuracy **8/10 → 10/10** vs Anthony's locked labels, both former misses fixed (WU/UB→`synergy-payoff`), **BG stayed `midrange`**, zero regressions; Trigger 7 fired on the one low-confidence type. Cowork-verified from the committed artifact (not the report). Merged `--no-ff` to master.
* **Two profiler-infra bugs found + fixed** (Code-flagged, Cowork-ruled, both kept off the classifier gate): **D10c-4** cache keyed on prompt-version not content (silent-stale trap) → content-hash fix, folded into the branch; **D10c-5** `run_profiler` read `os.environ` directly, bypassing `config.py`'s `.env` loader → fixed on master `6fdce1e` (`.env` path now works).
* **New durable docs:** `NEW_SET_ONBOARDING_RUNBOOK.md` (untested end-to-end — Marvel is its first real run); `README.md` rewritten as a stable front-door (delegates status to PROJECT_STATE); `ui_design/` staged (Claude Design React export) + `ui_design/ui_data_contract_read.md`.
* **Carry-forwards cleared:** 10b carry-forward #1 (v4 `directional_priors` emission never run live) — **cleared** by the live TMNT re-run; #3 (adjacent-ratio headroom) clean.
* **Housekeeping done:** merged worktrees pruned, `phase-10c-classifier-redesign` branch deleted, all committed + pushed.
* **Marvel pre-flight:** set **Marvel Super Heroes**, Scryfall code **`msh`**, ~384 cards, release **2026-06-26**, Universes Beyond → **post-cutoff** (genuine novel-type test). Confirm it has a sealed/draftable product.

## §3 The task — recommended sequence

**3a. First — confirm the queued §5.3 Code task landed (or fire it).** Anthony confirmed (2026-06-12) to land it before the full Marvel set drops (~June 17–19). It may already be done by next session; if not, the pasteable Code prompt is:
> **§5.3 gate hardening (small):** In `profiler/validate_acceptance.py`, the §5.3 artifact checks currently verify *presence*, not *freshness* — a stale/wrong-run artifact could pass. Harden it: for the gated output, assert the committed `run_audit.log` contains an entry whose timestamp matches the output's run (and/or the `*_screened.json` corresponds to the same output), so the gate confirms the artifacts are *from the run under test*, not merely that *a* file exists. Keep it a small, self-contained change with its own one-line verification (a deliberately mismatched/old audit log → FAIL; the matching one → PASS). Own commit on master; oracle-validator confirms. This is the pre-existing 10b-A "presence ≠ validity" residual; not driven by any real miss, but Marvel (expensive, novel) is where it matters.

**3b. The Marvel (`msh`) onboarding — the main event (when the FULL set is on Scryfall, likely ~June 17–19, ahead of the 26th release).** **Profile the complete set, not partial spoiler data** — verify the downloaded card count is ~384 first (runbook Step 1 dry-run); a partial pull is for a runbook dry-run only, not the calibration run. Follow `NEW_SET_ONBOARDING_RUNBOOK.md` end-to-end (Code runs the profiler/git; Cowork verifies + maintains state). This is simultaneously: the **first real runbook run** (log every friction point → fix the runbook), the **novel-branch's first genuine test** (a brand-new post-cutoff set *will* bring archetype types outside the six anchors — confirm `novel`/low-confidence + forced Trigger-7 flags actually fire, rather than silent force-fits), and the **N=2 calibration anchor**. Use `--model claude-opus-4-6 --force-refresh`; env var key is set (`.env` also works post-D10c-5). Standing requirement: force-add `run_audit.log` + `*_screened.json`.
* **After the run, Cowork independently verifies the committed output** (the phase norm — read the *committed* artifact). Lock Anthony's lived-experience type labels for Marvel's archetypes (Rule 4) into the manifest's `reference_labels_by_color_pair` (the canonical, name-drift-proof store — the old labeling sheet is retired).

**3c. The post-Marvel calibration pass (opens once Marvel gives N=2).** Deferred per D10c-3, all parked until there are two clean sets: (i) **re-run D-4 to actually *measure* type-accuracy** at N=2 (now possible — types are auditable); (ii) reconsider **Trigger-7-to-`medium`** (rejected on TMNT at 2/6 precision — re-evaluate with Marvel data); (iii) **mechanic-density priors** / **archetype-specific extreme-flag floors** (the D-4/D10b-6 downstream this whole redesign unblocked). (iv) **Grok consult** on whether the six type-families cleanly bucket Marvel's archetypes or one needs its own removal treatment (D10c-2 — Cowork drafts the scoped request).

**3d. Other 10c items — still data/consumer-gated** (do not start without the unblock; see `phase_10b_2_transfer_prior_gate_decision.md` §5): 10b-C multi-archetype §5 (Marvel may supply ≥2 high-conf anchor pools), 10b-2 transfer priors (re-scoped, may be retired), 10b-1 17lands, 10b-3 confidence bands, 10b-4 edit-pass tooling.

## §4 What to elicit / confirm with Anthony
* **Timing:** has Marvel dropped / does he have a sealed pool yet? That sets whether the session is "confirm §5.3 + wait" or "run the Marvel onboarding now."
* **Did §5.3 land?** Confirm before treating the gate as freshness-hardened.
* **Marvel sealed confirmation:** is `msh` actually a sealed/draftable product (some UB sets are Commander-only)?
* **Fresh worktree for the Marvel run + any §5.3 work** (Phase 8 lesson — direct Code to the explicit worktree in the kickoff).
* **Demo/orchestrator:** still parked behind Marvel (Anthony's call, 2026-06-12) — don't pull it forward unless he raises it.

## §5 Strategic framing to carry in
* **Independent artifact-verification is the norm and it pays — but verify the *committed* state, not a worktree/working copy.** This session: it confirmed the 10/10 classifier result; it also generated a *false* "stale audit-log" flag because Cowork read a worktree copy the mount hadn't flushed (D10c-6). Read committed blobs.
* **The classifier is now auditable but only *measured* at N=1 (TMNT).** 10/10 is on one set with no genuine novel types. Marvel is where the novel branch and the type-accuracy actually get tested. Don't over-claim generalization before N=2.
* **Instrument-first, not category-first** still governs: if Marvel brings a weird archetype, the fix is the model flagging "novel," not bolting on a 7th category.
* **"Anchors before formulas"** still governs the deferred tuning: no Trigger-7-to-medium / density priors / archetype-specific floors until N=2 data justifies them.
* **The runbook is unproven.** Treat the Marvel run as its shakedown; expect to fix steps.

## §6 Cowork vs Code split
* **Cowork (next session):** draft any briefs (§5.3 kickoff if not done; Marvel verification; post-Marvel D-4 brief); independent verification of the committed Marvel run; lock Anthony's type labels into the manifest; doc/state maintenance; Grok review-request drafting. Never runs git — provide exact commands.
* **Code:** the §5.3 fix; the Marvel profiler run + screen; running validators; git.
* **oracle-validator subagent:** verifies "passed" claims via `validate_acceptance.py --committed <ref>` + the per-criterion table.

## §7 Discipline reminders
* Cowork doesn't run git — file edits only; provide exact commands (single-line in PowerShell; use `-m` on merges to skip the vim prompt).
* Briefs before code; investigation-first (observation before prescription).
* Every "passed/working" claim → verify the **committed** artifact via `validate_acceptance.py`, not the report (and not a worktree copy).
* Standing requirement: force-add `run_audit.log` + `*_screened.json` with every profiler run.
* `--force-refresh` on every profiler run until the cache content-hash fix is confirmed working end-to-end (D10c-4 landed but its first real exercise is Marvel).
* AskUserQuestion before filling underspecified fields; TaskCreate/TaskUpdate liberally.
* Verify memory/handoff claims against current repo state before acting.

## §8 Pointers
* `PROJECT_STATE.md` — current state (10c shipped; Marvel + §5.3 pending; parked items with unblocks).
* `phase_10c_decisions.md` (D10c-1..6) — full 10c decision/verification audit trail.
* `NEW_SET_ONBOARDING_RUNBOOK.md` — the Marvel onboarding spine (`msh` pre-filled).
* `profiler/prompts/profiler_prompt_v4.md` — the shipped classifier prompt (3 changes + Change 2b).
* `profiler/acceptance_manifest.json` — the §5.2 manifest + `reference_labels_by_color_pair` (the canonical type-label store).
* `profiler/validate_acceptance.py` + `.claude/agents/oracle-validator.md` — the gate + how to invoke it (the §5.3 hardening edits here).
* `phase_10b_2_transfer_prior_gate_decision.md` §5 — the 10c item/unblock table.
* `ui_design/ui_data_contract_read.md` — the parked demo/orchestrator workstream's directional input (mock is look-and-feel, NOT a spec).
