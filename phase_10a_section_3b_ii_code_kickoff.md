# Claude Code Kickoff — Phase 10a §3b-ii Lock-In + Dry-Run

**Created:** 2026-06-04 (Cowork). **Surface:** Claude Code (implementation role). **Model:** Opus 4.6 recommended (reasoning-about-correctness + validator gate).

Paste the block below into Claude Code.

---

You are executing the Phase 10a §3b-ii **selection-bias lock-in** and the §5 **dry-run readiness check** for The Oracle. Work in `C:\dev\the-oracle-mtg`. Follow the repo's role discipline: implementation only, stop-and-flag on any scope divergence, do not improvise. **Do NOT run the live profiler (real API spend) — that is gated on Anthony's explicit go-ahead and is out of scope here.**

## Branch / worktree
- All work happens on branch **`phase-10a-profiler-production`** (this is where the profiler package and `phase_10a_investigation.md` live; they are NOT on `master`).
- If a dedicated worktree for this branch already exists, use it; otherwise check out the branch in the main repo. Do not spawn a new internal `.claude/worktrees/` (Phase 8 lesson).
- The source content you'll paste lives on `master` at `phase_10a_section_3b_ii_DRAFT.md`. Read it via `git show master:phase_10a_section_3b_ii_DRAFT.md` (or from Anthony's working copy).

## Task 1 — Lock §3b-ii (must complete before any profiler run)
Pre-commit checks (from the DRAFT header):
1. Confirm `phase_10a_investigation.md` §3b-i exists on this branch and contains the §1 criteria, §2 template, §3 checklist (per `phase_10a_section_3b_i_prep.md` §4 validator claims). If §3b-i is missing, **stop and flag** — the gate can't lock onto a missing §3b-i.
2. Confirm **D10a-9** is the next free decision number in `phase_10a_decisions.md` (D10a-1–8 are taken). If 9 is used, use the next free number and note the change.

Then:
3. Paste the `### §3b-ii — Bias risk assessment for set TMT` block from the DRAFT into `phase_10a_investigation.md` §3b-ii. Near-verbatim; minor framing edits only to fit the doc.
4. File the **D10a-9** decision-log entry (text in the DRAFT's "Decision log entry" section) into `phase_10a_decisions.md`.
5. Commit:
   ```
   git add phase_10a_investigation.md phase_10a_decisions.md
   git commit -m "Phase 10a §3b-ii: lock TMNT bias assessment (D10a-9, GO) — selection-bias gate before §5"
   ```

## Task 2 — Dry-run / harness readiness (no API spend)
6. Run the dry-run to confirm wiring:
   ```
   python -m profiler.run_profiler --set SOS --model claude-opus-4-6 --prompt-version v3 --dry-run
   ```
   Confirm it exits clean and that `--prompt-version v3` is accepted.
7. Confirm an Anthropic API key is present/valid in the run environment (without spending).
8. Address the **D10a-8 infra note**: verify the profiler's request uses `thinking.type=adaptive` (not the deprecated `thinking.type=enabled`) for `claude-opus-4-6`. If it still uses `enabled`, fix it — this is a one-shot post-cutoff §5 run, so a silent thinking-config issue is high-cost. Record before/after.
9. Confirm `DEFAULT_MAX_TOKENS = 64000` is in place (D10a-6). It's sufficient for TMNT (~190 draftable cards < SOS ~220) — no bump needed unless the harness ingests the full ~300-card printing with variants; if so, confirm dedup or bump and flag.

## Task 3 — Validator gate
10. Invoke the **oracle-validator** subagent (read-only, Opus 4.6) to verify: (a) `phase_10a_investigation.md` §3b-ii exists with all eight template table-sections filled and ≥2 predicted-bias rows each with a falsifiable check; (b) the D10a-9 entry is present; (c) the dry-run claim ("runs clean, v3 accepted, thinking.type=adaptive") is substantiated. Resolve any INCONCLUSIVE via a decision-log note, not an autonomous validator ruling.

## Report back to Anthony (for the worksheet, which lives on `master`)
- §3b-ii commit hash + confirmation the gate is locked.
- Dry-run result, API-key status, `thinking.type` before/after, max-tokens confirmation — these fill worksheet §1c checkboxes (`phase_10a_section_5_readiness_worksheet.md` on `master`).
- Validator verdict.
- Explicit statement: **§5 is unblocked pending Anthony's go-ahead for the live run.**

Stop and flag (do not improvise) if: §3b-i is missing, the profiler package isn't on the branch, the dry-run errors, or the `thinking.type` fix touches more than the single API-call config.
