# Next Cowork Session — Work Brief: §5 Readiness Worksheet (Part 1)

**Created:** 2026-05-29 (Cowork, end of session)
**Disposition:** One-time disposable. Delete/overwrite once the next session begins.
**Goal of next session:** Fill in Part 1 of `phase_10a_section_5_readiness_worksheet.md` — the candidate-set shortlist, the wait-vs-proactively-play decision, and the dry-run readiness checks. This is mostly an **elicitation + reasoning** session (pulling Anthony's real sealed history and thinking through trade-offs), not a build session.

---

## §1 Read first

Auto-loaded: `PROJECT_STATE.md` (refreshed 2026-05-29, current), `SKILL.md`, `MEMORY.md`. The one artifact this session centers on:

- **`phase_10a_section_5_readiness_worksheet.md`** — the living worksheet to fill. Part 1 is the target.

**Verify before trusting this brief.** Per the standing discipline (a stale handoff bit a prior session), confirm state on open: `git log --oneline master | head -5` and `git status`. Check the §1 commits below actually landed.

---

## §2 State at handoff — what this session did

All §4.x calendar-wait queue items are now drained. This session completed:

1. **PROJECT_STATE.md refresh** (handoff §4.2) — Phase 10a §3+§4 complete, A7 PASS 5/6, D10a-1–8 filed, strategic recalibrations folded in. **Committed.**
2. **D10a-1–8 audit sweep** (handoff §4.3) — `phase_10a_d10a_audit_sweep_2026-05-29.md`. All specified artifacts present/correct. Lone finding F1 (the A7 evidence JSONs were gitignored, not committed) **resolved**: Anthony force-added the canonical artifact (`sos_..._172748Z.json`). **Committed** (worksheet + memo).
3. **Calibration framework v2 reframe** (handoff §4.4) — applied in-place to `calibration_framework_2026-05-15.md` via a §0 v2-reframe section + inline superseded markers (body preserved). PROJECT_STATE synced. **Committed.**
4. **§5 readiness worksheet** — `phase_10a_section_5_readiness_worksheet.md` created. **Commit may be pending** — verify with `git status`; if untracked, commit it first thing.

**Remaining queue:** only §4.5 (Vision doc, deliberately deferred until §5 resolves). After Part 1 of the worksheet, the doable-now work is essentially exhausted and the project waits on the §5 calendar event.

---

## §3 The task — fill worksheet Part 1

Three sub-parts, in order of leverage:

**1a. Candidate-set shortlist.** This needs Anthony's real data (see §4 below). Score each candidate set on the table. Remember the criteria weighting: **sealed volume (≥3 floor) + reference-deck confidence are the binding criteria**; recency-vs-cutoff and divergence-from-consensus are *informational only* (they shape result interpretation, not candidacy). Land a provisional cold pick + fallback.

**1b. Strategy decision.** Wait for a fitting Arena sealed event vs. proactively play one to trigger §5. This is the single highest-leverage thing Anthony controls — it unblocks 10b, Stage 4-5, and any paid-product motion. Help him decide; check what Arena sealed events are currently available.

**1c. Dry-run readiness check.** See §6 for who-runs-what. The `--dry-run` harness check, API-key/model-string confirmation, and the `thinking.type=adaptive` deprecation (D10a-8) are the items.

---

## §4 What you need to elicit from Anthony

Part 1a can't be filled without his actual MTG history. Ask (AskUserQuestion or direct):

- Which Standard sets has he played **Arena sealed** on, besides SOS?
- For each: roughly how many sealed events (the ≥3 floor matters), and rough records.
- For each: how confident is he in at least one pool's build (the §5 calibration anchor)?
- Does any candidate post-date Opus 4.6's training cutoff? (Post-cutoff = strongest test; see §5.)
- His appetite for proactively playing an event vs. waiting.

Don't fill the shortlist from assumptions — this is exactly the kind of data that must come from him.

---

## §5 Strategic framing to carry in

Three things that should shape the reasoning, all already in the worksheet's warning banners:

- **§5 is a one-shot.** The corrective-iteration cap is exhausted (the v3/A7 cycle consumed it; D10a-3 made A7 share the A1–A4 cap). A FAIL on A1–A4 routes straight to workflow-viability escalation (Approach E pivot / §3e re-derivation), not another fix cycle. → Argues for a strong-anchor set, and against rushing a marginal candidate.
- **The core tension.** Post-cutoff sets give the cleanest generalization test (zero training leakage — Phase 9 flagged you can't separate recall from reasoning until you test one) but are exactly the sets Anthony has the *least* sealed volume / reference-deck confidence on. The shortlist reasoning is fundamentally about navigating this trade-off. Don't paper over it.
- **Selection-bias gate.** Whatever set is chosen, §3b-ii (set characterization + reference deck + bias assessment) must be locked **before** the profiler ever runs. The cold provisional pick in 1a is the right-shaped move; just make sure the eventual lock-in happens pre-run.

---

## §6 Cowork vs. Code split for this session

- **Cowork-appropriate:** all of 1a (shortlist reasoning), 1b (strategy decision), and filling the worksheet. This is the bulk of the session.
- **Possibly Cowork, possibly Code:** 1c dry-run. The harness `--dry-run` does no API spend, but needs the profiler package + a valid API key in the run environment. If the Cowork bash sandbox has the key and repo wired, it can run; otherwise route the dry-run to a Code/PowerShell session and just record the result in the worksheet. Don't block the session on it.
- **Not Cowork:** any actual profiler run (API spend, needs Anthony's go-ahead) and all git commits.

---

## §7 Discipline reminders

- Cowork doesn't run git. File edits only; Anthony/PowerShell commits. Provide exact commit commands.
- Worksheet + brief artifacts live in the repo (not scratchpad) for cross-session recovery.
- AskUserQuestion before filling underspecified fields.
- TaskCreate/TaskUpdate liberally for visibility.
- Verify memory/handoff claims against current repo state before acting on them.

---

## §8 Pointers

- `phase_10a_section_5_readiness_worksheet.md` — the target doc.
- `phase_10a_investigation.md` §3b-i — methodology + bias-assessment template the worksheet feeds (already landed).
- `phase_10a_profiler_production_brief.md` §2 (A1–A7), §3b, §5 procedure.
- `phase_10a_decisions.md` — D10a-3 (A7 + shared cap), D10a-6/8 (run command, infra notes).
- `phase_10a_d10a_audit_sweep_2026-05-29.md` — F1 resolution (force-add outputs).
