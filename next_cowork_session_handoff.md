# Next Cowork Session — Handoff

**Created:** 2026-05-28 (end of substantial session: Phase 10a §3 prep + §4 commit + v3 corrective cycle + high-level paid-product alignment).
**Purpose.** Brief for the next Cowork session to pick up after a full day of Phase 10a engineering + strategic recalibration. Designed for: a fresh Cowork instance with no prior context beyond what's in the repo + auto-memory + SKILL.md.
**Disposition.** One-time disposable artifact. Delete or overwrite after the next session begins.

---

## §1 Read this first

Supplements `PROJECT_STATE.md` (canonical state, auto-loaded into Cowork) and `SKILL.md` (project context, auto-loaded). Auto-memory at `MEMORY.md` was updated 2026-05-28 — four new entries capturing today's work and strategic recalibrations:

- `project_oracle_state_2026-05-28.md` (supersedes 2026-04-15 snapshot)
- `project_arena_platform_constraints.md` (NEW: how Arena's sealed UX shapes the Oracle)
- `project_profiler_caching_architecture.md` (NEW: per-set caching insight, unit economics)
- `project_claude_design_timing.md` (NEW: integrate Claude Design at Stage 4-5 design)

If the new session loads MEMORY.md (it should automatically), the strategic context from today is already in scope.

---

## §2 State at handoff (master)

**Phase 10a §3 + §4 complete on the `phase-10a-profiler-production` worktree branch.** Not yet merged to master — that happens at Phase 10a closeout after §5.

**Key worktree commits (verify with `git log --oneline phase-10a-profiler-production` from main repo):**
- `8d907b8` — profiler_prompt_v3.md with archetype-build-priority constraint
- v3 SOS profiler run → A7 5/6 PASS
- D10a-1 through D10a-8 filed in `phase_10a_decisions.md`
- Brief amended for A1-A7 transition

**Master HEAD state.** Should contain today's Cowork-side artifacts after Anthony's last commit:
- `phase_10a_section_3e_prep.md`
- `phase_10a_section_3e_grok_review_request_2026-05-28.md`
- `phase_10a_section_3a_prep.md`
- `phase_10a_section_3_kickoff_brief.md`
- `phase_10a_v3_corrective_grok_review_request_2026-05-28.md`
- `phase_10a_v3_corrective_brief.md`
- `archive/` subdir with three previously-untracked .md files

Verify master state on session open with `git log --oneline master | head -15` and `git status`.

---

## §3 What changed strategically (from today's alignment conversation)

These are the recalibrations the new session should carry into any future paid-product discussion. All captured in auto-memory; this is a thumbnail.

**Arena platform constraint reshapes Oracle's product identity.** Arena sealed events require manual card drag — no pre-built deck import. The Oracle's Mode A output is a **build guide** for the user to execute manually, not an automation. "Export to Arena" is mostly moot for sealed paid users. Pool input is functionally solved via save-as-deck workaround + Streamlit paste.

**Profiler is a maintainer cost, not a per-user cost.** ~$10/year API spend regardless of user count. Per-user latency is fast (LP only). Unit economics workable. The earlier framing of "28-min profiler runs incompatible with paid usage" was wrong.

**Claude Design integrates at Stage 4-5 design.** Data layer (Phase 10a, Phase 10b, Stages 1-3) is UI-agnostic — safe to keep building without design input. Streamlit is fine as dev tool. Do NOT invest in Streamlit-grade UX layers (will be rebuilt). Stage 4-5 is the inflection point where output format decisions bind to UI rendering.

**Paid-product readiness picture is closer to viable than initial assessment.** Real remaining gaps: per-set onboarding workflow (§5 = make-or-break), Stage 4-5 build (sideboard + output), auth/billing infrastructure, the UX design for "guide me through manual construction." The misframed concerns (latency, pool input UX, export-to-Arena, unit economics) all downgraded.

---

## §4 Work queue for next Cowork sessions

Listed in honest priority order. None are urgent — §5 is the gate, not these.

### §4.1 — Phase 11 candidate note filing (small, ~30 min)

Per the v3 corrective brief §5 and Anthony's Q3 decision, the "archetype-type as multi-output structural signal" forward-work item should be filed in `PROJECT_STATE.md` Outstanding Artifacts (or a similar section). Captures the sequencing: v3 done → curve_target next (Phase 10b or post-§5) → archetype_density softening later. Anthony's detailed sequencing rationale is in the v3 corrective brief.

This is small, completable, doesn't block anything else.

### §4.2 — PROJECT_STATE.md refresh (small, ~30-45 min)

PROJECT_STATE.md is dated 2026-05-23 and pre-dates everything from today (Phase 10a §3+§4 + v3 corrective + strategic recalibration). Refresh to current state. Sections to update:
- "In flight" — Phase 10a §3+§4 complete on worktree, A7 5/6 PASS, §5 calendar-gated.
- "Active briefs" — add v3 corrective brief, kickoff brief, prep docs.
- "Recent decisions" — add D10a-1 through D10a-8 summaries (one-line each).
- "Outstanding artifacts" — add Phase 11 candidate per §4.1 above.
- "Open strategic questions" — refresh based on today's alignment recalibrations.

Per the project pattern, this is typically Code's responsibility post-merge, but with Phase 10a not yet merged, Cowork doing this refresh is reasonable. Verify pattern by checking recent post-merge commits.

### §4.3 — D10a-N audit sweep (~30-45 min)

`validate_a7.py` was specified in D10a-3 but not built until the v3 cycle needed it. Worth a one-pass audit: read D10a-1 through D10a-8, identify any scripts/files/artifacts each specifies, verify they exist. Catches surprises before §5 stress-tests them. Output: short audit memo listing any specified-but-not-built items + recommendation for each.

### §4.4 — Calibration framework v2 doc reframing (~1-2 sessions, low-urgency)

`calibration_framework_2026-05-15.md` doc lags Phase 10a operational reality. Phase 10a uses v2 framing (precision-with-edit-pass-time as headline) but the doc still positions four-axis framework with must_include recall as parallel orthogonal metrics. Reframe the doc to match current operational reality. Anthony's call on whether to do this now during the calendar wait or fold alongside Phase 10a closeout.

### §4.5 — Vision doc formalization (3-5 sessions, low-urgency, exploratory)

`PROJECT_STATE.md` Outstanding Artifacts has listed Vision doc formalization for a while. With Phase 10a §3+§4 complete and the strategic recalibrations from today, there's enough material to formalize a standalone vision.md. Different appetite required — multi-session generative writing. Don't take on if the session has other higher-leverage work available.

### §4.6 — PPR Scanner data adapter (1 session, blocked on §5 PASS preference)

PROJECT_STATE claims "Phase 10 produces sweeps as byproduct" for PPR Scanner / Card Database / Cross-Engine. This overstates it — Phase 10 produces archetype profiles, not engine-keyed sweeps. A small adapter layer is needed. Recommend deferring until §5 PASSES (ensures the profile data is generalization-validated before building consumers on it).

Existing regex-based sweep CSVs in `backups/` are 5 weeks stale (2026-04-23). `sweep_engine.py` can refresh them quickly for an interim PPR Scanner if needed.

---

## §5 Pending decisions Anthony might face

These came out of today's session and may need decisions before §5 fires.

1. **What to prioritize during §5 calendar wait.** §4.1-§4.5 above are all candidates. None are urgent.
2. **Whether to pre-emptively scope Phase 10b** before §5 PASS. Risk: §5 fails and Phase 10b assumptions invalidate. Benefit: continuous progress.
3. **Whether to start surfacing Stage 4-5 design work** (with Claude Design context in mind). This is the actual "make it an optimizer not a profiler" question. Currently nowhere on the active queue.
4. **Whether the Vision doc gets formalized** (§4.5 above) — repeatedly parked.
5. **Whether to pre-commit to a per-set onboarding cadence target** (e.g., "next Standard set, profiler ready within N days of release") — translates the productionization north star into a measurable.

---

## §6 If §5 fires before the next Cowork session

If Anthony plays a non-SOS Arena sealed event before the next Cowork session, §3b-ii + §5 may execute in a Code session and surface results. The next Cowork session would then be heavier on §5 outcome routing than on the calendar-wait work above.

Three §5 outcome branches:

**Branch A — §5 PASS.** Phase 10a closes cleanly. Cowork's next role: PROJECT_STATE refresh (§4.2 above), Phase 10a closeout artifact, Phase 10b scoping kickoff brief.

**Branch B — §5 FAIL on A1-A4 (corrective-iteration cap already exhausted).** Routes to workflow-viability question per the brief. Cowork's next role: facilitate the Approach E pivot evaluation or §3e re-derivation decision. Material Phase 10a rescope.

**Branch C — §5 FAIL on A5 (cost ceiling).** §3d chunked Sonnet evaluation triggers. Cowork's role: review the cost/latency tradeoff and recommend Opus-vs-chunked-Sonnet path.

Each branch has different next-steps. The new session should check `git log --oneline phase-10a-profiler-production` and `phase_10a_decisions.md` for §5 evidence before assuming the calendar-wait queue.

---

## §7 Discipline reminders for the new session

- Cowork doesn't run git. File edits only. Anthony or PowerShell handles commits.
- Brief artifacts go in the repo (not Cowork-only scratchpad) so they're recoverable across sessions.
- AskUserQuestion tool for clarification before starting work that's underspecified.
- TaskCreate / TaskUpdate liberally — improves session visibility.
- Decision-log discipline if drafting an execution brief — include a decision log reference even if empty at draft time.
- Validator-readable claims if drafting an execution brief — bounded, numeric where possible.
- **Verify before recommending from memory.** Memory notes about file paths, function names, or repo state are time-stamped claims; grep / check current state before recommending actions based on them. This bit us in today's session — the §3e prep handoff claimed 7 of 10 color pairs were stubbed when all 10 were actually present in the brief. Verify state before consuming a stale handoff's framing.

---

## §8 Pointers

- `SKILL.md` (in Claude UI) — full project context, auto-loaded.
- `PROJECT_STATE.md` (this repo) — canonical state, read first. Note: dated 2026-05-23 at handoff time; will be refreshed in next session per §4.2 above.
- `MEMORY.md` (auto-memory) — four new entries 2026-05-28 with today's recalibrations.
- `phase_10a_v3_corrective_brief.md` — Cowork→Code handoff for the v3 cycle; contains the final v3 prompt insertion + decision-log entries + threshold-adjustment latitude.
- `phase_10a_section_3_kickoff_brief.md` — Cowork→Code execution manifest for §3 work (now executed).
- `phase_10a_profiler_production_brief.md` + `phase_10b_polish_and_scale_stub.md` — Phase 10 brief + stub.
- `ai_tool_governance.md` — discipline reference for vetting / brief / decision-log discipline.

---

**End of handoff.**
