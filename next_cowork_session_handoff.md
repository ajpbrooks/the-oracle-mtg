# Next Cowork Session — Handoff

**Created:** 2026-05-22 (end of long consolidation session)
**Purpose:** One-time disposable artifact. Brief for the next Cowork session to pick up seamlessly after a substantial multi-effort session. Designed for a fresh Cowork (different conversation, no prior context beyond what's in the repo + SKILL.md).
**Disposition:** Delete or overwrite this file after the next session begins. Not intended to be a permanent artifact.

---

## Read this first

This document supplements `PROJECT_STATE.md` (canonical state) and `SKILL.md` (project context loaded into Cowork). Read both of those first; this file just adds session-specific recommendations and decision framing.

**State at handoff** (2026-05-22):

The prior Cowork session was a long wrap-up that produced four substantial artifacts:

- **`phase_10a_profiler_production_brief.md`** + **`phase_10b_polish_and_scale_stub.md`** — Phase 10 split into 10a (structural) + 10b (polish-and-scale). Committed at `c7171c1`. Phase 10a engineering is ready for Claude Code; §5 acceptance test calendar-blocked on Anthony's next non-SOS Arena sealed event.
- **`ideas_backlog.md`** — 27 entries consolidated from Cowork Sessions 1-5 + a Grok summary. Forward-looking ideas capture container. Frictionless append; Chat-role vetting before plan inclusion per `ai_tool_governance.md`. Committed at `878ae03`.
- **`legacy_features_archaeology.md`** (1,429 lines) — Deep historical reconstruction of pre-sealed-optimizer prototypes (6 feature tabs in `oracle_app.py`, 5 historical code lineages, 24 archetype engines / 53 pickled graphs). All 6 features Revive-recommended with NONE / LOW / MEDIUM cost framing. Merged at `b61eb2c`.
- **`legacy_cleanup_brief.md`** — Single-Claude-Code-session brief executing the four cleanup decisions from archaeology Session 5 (OI-1 archive `sweep_mutagen.py`, OI-2 archive `role taxonomy/` folder, OI-3 delete corrupted `oracle_engine_v12`, separate Gen1/2/3 pickled graphs from canonical Gen4). May or may not have been executed by the time this session opens — check `git log --oneline master | head` for a `legacy-cleanup` merge.

`PROJECT_STATE.md` reflects all of the above. SKILL.md was updated via the customize-skill UI for the post-archaeology state.

---

## What's likely just-completed (verify on session open)

When this session opens, check `git log --oneline master | head -10` to confirm which of these is true:

- **If `legacy-cleanup` merge appears in log**: Cleanup is complete. Your first job is the §10 post-cleanup follow-up — small `PROJECT_STATE.md` update to remove the executed cleanup items from Parked. Then move to "decide what's next."
- **If `legacy-cleanup` merge does NOT appear**: Cleanup hasn't been executed yet. Anthony may want to run the Claude Code session from `legacy_cleanup_brief.md` §11 first, then proceed to "decide what's next."
- **If neither and Anthony has been doing other work**: Read recent commits to catch up.

---

## What's queued — Cowork-side work

Cowork (Chat-role wearing the brief-drafting hat) has several drafting candidates queued. Listed by qualitative priority — Anthony picks based on appetite.

### 1. Calibration framework v2 brief (small, high-priority for consistency)

**Why it matters:** Phase 10a operates on `precision-with-edit-pass-time` as the headline metric (A1-A4 in `phase_10a_profiler_production_brief.md`). The framework document `calibration_framework_2026-05-15.md` still positions the four-axis framework with must_include recall as parallel orthogonal metrics. The doc lags Phase 10a's operational reality. Future calibration work will inherit the inconsistency if this doesn't get formalized.

**Effort:** ~1 hour of Cowork drafting + Anthony review. Probably 1 Code session to execute (read framework doc, write v2 update, validate consistency with Phase 10a brief).

**What Cowork drafts:** A small brief specifying the framework doc update — precision-with-edit-pass-time as headline metric, must_include recall reframed as corroborating evidence per Phase 9 close, four-axis structural gates retained as inputs to the headline. Could fold alongside Phase 10a closure or stand alone.

### 2. Cheap legacy revival brief — Synergy Finder + Bridge Cards (small, parallel to Phase 10a calendar block)

**Why it matters:** Per archaeology Session 5 + cleanup outcomes: Synergy Finder + Bridge Cards revive at LOW cost via Gen4 pickled graph deployment to runtime paths. Few hours of Claude Code work. Currently genuinely attractive parallel work during Phase 10a's §5 calendar block (Phase 10a engineering can run in parallel; both don't compete for the same engineering attention since they touch different files).

**Effort:** ~1-2 hours of Cowork drafting + Anthony review. Probably 1-2 Code sessions to execute.

**What Cowork drafts:** A revival brief specifying which Gen4 graphs deploy where, runtime path verification, smoke testing of the revived tabs, validator gates for "Synergy Finder + Bridge Cards transition from PARTIAL to PASS post-deployment." Out of scope: PPR Scanner / Card Database / Cross-Engine revival (those depend on sweep CSVs which Phase 10 will produce as byproduct).

### 3. Phase 10a §3b-i methodology / bias-assessment template prep (Cowork support work)

**Why it matters:** Phase 10a §3b is split into §3b-i (methodology + bias-assessment template, executable now) and §3b-ii (specific set + assessment, calendar-blocked). §3b-i deliverables can be drafted by Cowork in advance so Claude Code's Phase 10a kickoff hits the ground running on §3 investigation.

**Effort:** ~1-2 hours of Cowork drafting.

**What Cowork drafts:** The bias-assessment template structure that §3b-ii will fill in once Anthony names the non-SOS test set. Plus a methodology checklist Claude Code runs through at §3b-ii time. Not a full brief — supporting content for Phase 10a's existing brief.

### 4. Strategic vetting pass on ideas_backlog.md (Chat-role work)

**Why it matters:** `ideas_backlog.md` has 27 raw-status entries. None have been Chat-role-vetted for plan inclusion per `ai_tool_governance.md` discipline. Some entries are high-conviction candidates for graduation to PROJECT_STATE.md Parked items or to standalone briefs.

**Effort:** Variable. Could be a quick "vet the top 5" pass (~1 hour) or a comprehensive vetting cycle (~2-3 hours).

**What Cowork drafts:** Vetting notes on selected entries — what would need to be true to graduate, what concerns require resolution, what brief shape the graduated item would take. Status updates from `raw` to `vetted` (or `retired` with rationale).

### 5. Vision doc formalization (bigger Cowork work)

**Why it matters:** `PROJECT_STATE.md` Outstanding Artifacts has listed Vision doc formalization as deferred for a while. With archaeology complete + Phase 10a scoped + 27-entry ideas backlog accumulated, there's now substantial material to draw from. Vision doc would consolidate the product positioning content (currently 11 sub-principles deep in `ideas_backlog.md` Product Positioning entry), the design philosophy items, the "two products one pipeline" thesis, and the "Anthony is the calibration authority" principle.

**Effort:** ~3-5 sessions of strategic writing. Substantial.

**What Cowork drafts:** A standalone `vision.md` (per the deferred decision between SKILL section vs. separate file — separate file likely correct now that there's enough material to bloat SKILL if folded in). Or a Vision doc brief if Anthony wants to scope the work formally first.

---

## What's queued — Code-side work (for context)

Cowork should know what Code has queued so decisions about what to draft are framed correctly:

- **Phase 10a engineering** (3-5 sessions, ready to start, §5 calendar-blocked on Arena event). Highest-impact Code work; brief already exists.
- **Legacy cleanup** (1 session, may already be done — check git log; brief already exists at `legacy_cleanup_brief.md`).
- **Cheap legacy revival** (1-2 sessions, awaits Cowork drafting per option 2 above).
- **Stage 2 Silverquill over-firing fix** (~1 session, no brief yet, may be partially addressed by Phase 10).
- **`role_coverage_bonus` implementation** (Stage 3 v1.1, no brief yet, independent of Phase 10).
- **Calibration framework v2 doc update** (1 session, awaits Cowork brief per option 1 above).

---

## Decisions Anthony will likely face this session

These are recurring decision points that may surface:

1. **Which Cowork drafting to prioritize.** Options 1-5 above. My recommendation (Cold-hard-truth basis): option 1 (framework v2 brief) is the highest leverage — small effort, removes a real inconsistency, blocks no other work. Options 2 (cheap revival) and 3 (Phase 10a §3b-i prep) are the natural parallel-to-Phase-10a-engineering candidates. Option 5 (Vision doc) is the highest-ambition but lowest-urgency. Option 4 (backlog vetting) is good background work but not urgent.

2. **Whether to kick off Phase 10a engineering now or wait.** Phase 10a §3-§4 can run against SOS as smoke-test set immediately. §5 sits behind the Arena calendar dependency. Question: do you want engineering work happening in parallel with the wait, or prefer to wait until §5 is unblocked so the work is contiguous? Either is defensible; depends on whether you want to context-switch.

3. **What to do with the cleanup-blocked items in PROJECT_STATE.md** if cleanup hasn't been executed yet. Either run the cleanup Code session first, or leave the parked items in PROJECT_STATE.md until cleanup is convenient.

4. **Whether the Cowork session is exploratory or focused.** If you're picking up with a specific goal (e.g., "draft the framework v2 brief"), focused execution is the right mode. If you're picking up to assess the situation and decide what to do, exploratory mode with this handoff as the entry point is the right mode.

---

## Recommended first move

If you want a single defensible "start here," I'd pick:

**Draft the calibration framework v2 brief** (Option 1 above). Reasons:

- Small, scoped, completable in the session
- Removes a real inconsistency that will compound if ignored
- Doesn't compete with Phase 10a engineering attention
- Output is a brief that Claude Code can execute in a separate session
- The drafting itself surfaces whether the framework v2 reframing is well-understood or needs more thinking — useful diagnostic

If you'd rather do something more concrete / shippable, **drafting the cheap legacy revival brief** (Option 2) is the next defensible choice. Same scope shape, but the output is closer to user-visible functionality (Synergy Finder + Bridge Cards working).

If you want strategic / generative work, **Vision doc formalization** (Option 5) is the highest-leverage long-term move but the highest-energy.

---

## Pointers

- `PROJECT_STATE.md` — canonical state, read first
- `SKILL.md` — project context, auto-loaded into Cowork via skill trigger
- `phase_10a_profiler_production_brief.md` + `phase_10b_polish_and_scale_stub.md` — Phase 10 active scope
- `ideas_backlog.md` (27 entries) — forward-looking ideas, vetting candidates
- `legacy_features_archaeology.md` — legacy prototype inventory (read for revival decisions)
- `legacy_features_archaeology_decisions.md` — archaeology audit trail
- `legacy_cleanup_brief.md` — cleanup brief (check if executed)
- `calibration_framework_2026-05-15.md` — framework doc that lags Phase 10a operational reality (Option 1 brief target)
- `ai_tool_governance.md` — discipline reference for vetting / brief / decision-log discipline

---

## Discipline reminders for the new session

- **Cowork doesn't run git.** File edits only. Anthony or PowerShell handles commits.
- **Brief artifacts go in the repo** (not Cowork-only scratchpad) so they're recoverable across sessions.
- **AskUserQuestion tool** for clarification before starting work that's underspecified.
- **TaskCreate / TaskUpdate** for multi-step Cowork work (per system instructions, lean toward using these liberally for visibility).
- **Decision-log discipline** if drafting an execution brief — include a §X decision log section even if it's empty at draft time, so future Anthony-via-chat decisions accumulate there.
- **Validator-readable claims** if drafting an execution brief — bounded, numeric where possible, no narrative-only acceptance.

---

**End of handoff.** Delete or overwrite after the next session begins.
