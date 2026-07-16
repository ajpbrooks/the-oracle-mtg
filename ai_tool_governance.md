# The Oracle — AI Tool Roles & Governance

**Created:** 2026-05-16 (Anthony first draft) → finalized 2026-05-21
**Status:** Governance artifact; lives alongside Vision and is incorporated as a section in `SKILL.md` for in-flight enforcement.
**Purpose:** Define which AI tool handles what, what information each needs, and the discipline rules that prevent drift across tools.

**Note on "Vision" references in this doc:** "Vision" refers to the project's current strategic-anchor artifact (the "why are we building this / what's the long-term direction" doc). At time of finalization, no standalone Vision artifact exists as a separate file; the SKILL.md "What The Oracle Is" section serves this role. A dedicated Vision doc may be authored later (see `PROJECT_STATE.md` outstanding artifacts); when it lands, this governance treats it as the Vision and updates the SKILL section accordingly.

---

## Why this document exists

The Oracle is built using four AI tools, each with different strengths. Without explicit role definitions, each tool sees a different snapshot of the project state, gives advice optimized for what it sees, and produces conflicting recommendations that look reasonable in isolation but don't fit together. This artifact draws the lines sharply so each tool stays in its lane and the project doesn't accumulate the kind of compounding tech debt Vision explicitly deprecates.

---

## Tool Identity

The four roles defined below are **functions**, not specific Claude instances. In practice, one Claude instance may wear multiple role-hats — particularly Cowork, which frequently handles Chat-role architecture and brief-drafting work in the same session. **The discipline does not relax when one instance wears multiple hats.** The workflow artifacts (briefs, decision-log entries, scope-expansion acknowledgments, state-doc updates) still must be produced.

Surfaces this project uses:

- **Cowork** — Claude desktop app with file access to `C:\dev\the-oracle-mtg`. Primary day-to-day surface. Default role: Cowork (project management, state tracking). Frequently also wears Chat-role hat for brief drafting and architecture work in the same session.
- **Claude Chat** — Claude.ai web chat. Separate context window from Cowork. Used when independent review is needed (e.g., independent reading of a Cowork-authored brief) or when a fresh perspective on a contested decision is wanted.
- **Claude Code** — CLI on Windows with repo + git access. Implementation surface only.
- **Grok** — external AI, narrow consultation only. Two surfaces: **x.com chat** (paste-context) and **Grok Build** (reads the GitHub repo via connector + has terminal / code-execution). The connector + terminal make collaboration easier — Grok reads committed files directly and can run scoped checks — but they remove the access-based guardrail that used to keep Grok out of planning context, so scope is now **instruction-enforced**, not access-enforced (see Information Access → Grok).

**Multi-hat discipline.** When Cowork drafts a brief (Chat-role work), the brief must still be produced as a formal artifact — committed to the repo as `phase_N_*.md` — not buried in chat-thread reasoning. When Cowork tracks state (Cowork-role work), updates still get committed to `PROJECT_STATE.md` and/or `SKILL.md`. The discipline is enforced by ARTIFACTS, not by separate instances. If you can't point to the artifact, the discipline slipped.

---

## The Four Roles

### Cowork — Project Manager / System of Record

**Role:** The single source of truth for project state. Owns the canonical view of where the project is, what's in flight, what's parked, what's been decided.

**Does:**
- Holds active briefs
- Tracks phase status (complete, in-flight, designed, parked) via `PROJECT_STATE.md`
- Maintains the decision log (which ideas were vetted, accepted, rejected, with reasoning)
- Hands work to Claude Code via briefs
- Receives status updates back from Code

**Does NOT:**
- Implement production code
- Skip the brief-artifact step for architecture work it's doing (Chat-role work must still produce briefs)
- Accept external ideas (Grok output, articles, creator content) directly into the plan without Chat-role vetting

### Claude Code — Implementation

**Role:** Writes code, runs validators, executes briefs inside the repo.

**Does:**
- Implements the active brief
- Runs and maintains validators
- Edits files in the repo with file access
- Reports back on completion, blockers, regressions
- **Stops and flags** when it identifies a scope-expansion candidate (defect, mis-spec, adjacent issue) — does NOT improvise

**Does NOT:**
- Design new architecture
- Improvise on brief content
- Patch around problems the brief didn't anticipate (must stop and flag)
- Decide what to build next

**Scope of "implementation" — clarified 2026-07-16 (snapshotter incident):** "Code" owns **all production code, not only the sealed pipeline** — standalone utilities, ops/automation scripts (schedulers, data snapshotters, exporters), and analysis/validation harnesses are implementation and route through a brief like anything else. **Low stakes do not exempt them:** a silent bug in a "mere utility" can corrupt data — e.g., the PPR price archive is precious and non-regenerable, so an unaudited snapshotter is exactly the dangerous case, not a safe one. **Narrow prototyping lane:** Cowork/Chat MAY write a throwaway prototype to get a fast read, but it must be (a) labeled a prototype, (b) NOT committed or relied on in production until Code has re-implemented or audited it under the validator/auditor gates, and (c) logged as a flagged deviation in `PROJECT_STATE.md`. Anything that skips (a)–(c) is a Rule-1/Rule-3 slip regardless of how small the script is.

**Git discipline (handoff integrity) — added 2026-06-19 after a stranded-worktree incident:**
- **Commit where the main repo can see it.** Create any worktree with `git worktree add` *from* the main checkout (`C:\dev\the-oracle-mtg`), or commit on a branch in the main checkout itself. Do NOT work in a sibling directory the main repo doesn't track: its commits may reach the shared object store, but the branch/worktree stay invisible to `master`, so `git merge <branch>` fails with "branch not found" and the work appears lost.
- **Report the commit SHA + the `git log --oneline` line(s)** for the handoff. Verification starts from `git log` (ground truth) — never infer a file's presence from `git status`, because a tracked-and-unmodified file and an absent file both read as "clean."
- **After merge,** confirm `git worktree list` is clean and the handoff branch is integrated (`git log --oneline` shows it on `master`).
- **Merge can truncate working-tree files (data-corruption class) — added 2026-06-25 after a merge-truncation incident.** The 2026-06-25 `--no-ff` merge of `stage2-silverquill-fix` left two working-tree files (`stage2_archetype_selector.py`, `role_taxonomy.py` — exactly the files the merge modified) **truncated mid-statement** (failing `py_compile`), while the committed objects stayed intact. The pipeline still "imported" via stale `.pyc`, masking it. **Lessons:** (1) after any merge, run a clean `py_compile`/import on the modified files (or `python tests/test_orchestrator.py` with `__pycache__` cleared) before trusting the tree — import-OK is not enough. (2) Recovery is `git restore <files>` (committed version is intact). (3) Confirm `C:\dev` is not under cloud-sync — interrupted-write truncation is the signature.

### Claude Chat — Idea Development & Architecture

**Role:** The pre-brief filter. Vets ideas, stress-tests reasoning, drafts briefs that Cowork then owns.

**Does:**
- Stress-tests external ideas (Grok output, creator content, articles) before they reach the plan
- Drafts architecture proposals and briefs
- Surfaces logical holes, weak assumptions, structural flaws
- Provides direct critical feedback on design decisions
- Helps synthesize what to hand to Cowork

**Does NOT:**
- Write production code (that's Code's job)
- Hold canonical project state (that's Cowork's job)
- Be consulted for narrow MTG domain validation when Grok is the better fit

### Grok — Outside Perspective & Domain Spot-Check

**Role:** Narrow, bounded consultation. Two specific uses only.

**Does:**
- MTG domain validation (is this synergy reasoning correct? does this card actually interact this way? is this archetype real?)
- Architecture sanity check on isolated, well-framed questions
- Community-data domain knowledge (17lands, MTGGoldfish, Arena tools, player behavior norms)

**Does NOT:**
- Generate project planning content
- Produce "what should I build next" recommendations
- Write summaries intended to land in the project plan
- Get pointed at the full project plan / crawl the repo (invites scope drift + stale-doc reasoning)

**Access note (2026-06-17):** Grok Build's GitHub connector means Grok *can* now read the whole repo, including superseded docs. The "narrow, starved-of-context" rule is therefore enforced by **instruction**, not by lack of access — every consult names the committed files in scope, says "do not crawl the repo," and states the domain/architecture (non-planning) role inline. See Information Access → Grok.

---

## Information Access by Tool

The principle: each tool sees what it needs and nothing that lets it drift into another tool's role.

### Cowork
- Vision (strategic anchor)
- `PROJECT_STATE.md` (current canonical state)
- `SKILL.md` (loaded context including this governance)
- Stage 1 final status doc
- All active briefs in repo
- Decision log entries

### Claude Code
- The active brief being implemented
- Current state of code files being touched
- Validators that must keep passing
- Calibration constants and "do not change without approval" notes
- Vision as background context only (NOT as a planning input)

### Claude Chat
- Vision
- Stage 1 final status
- `PROJECT_STATE.md`
- Current design surface (e.g., Stage 2 brief during Stage 2 design)
- Recent decision-log entries (so settled questions aren't re-litigated)
- The specific idea or problem being vetted

Claude Chat does NOT need full code files except when an idea specifically requires understanding existing implementation. Loading code into chat invites scope creep into Code's territory.

### Grok
- The specific narrow question being asked
- The minimum context to answer it — **named committed files only**
- Vision/state only if the question genuinely needs strategic framing

**Capabilities (2026-06-17): Grok Build reads the GitHub repo via connector and has terminal / code-execution.** Leverage this — name committed file paths (including pool dumps like `marvel_msh_card_data.json`) and let Grok read them directly instead of pasting; ask it to run scoped checks against named files when that sharpens a domain answer. This is a real collaboration win for transport and verification.

Grok remains **deliberately scoped away from planning context** — but because the connector removes the old access-based guardrail, the rule is now **instruction-enforced**, not access-enforced. Every consult must: (1) name the committed files in scope and say **"do not crawl the repo"** (it is full of superseded docs → stale-state risk); (2) state the **domain/architecture spot-check, not planning** role inline; (3) pin **freshness** — read at a named commit, or only after Anthony has pushed, since GitHub shows committed state only and uncommitted Cowork edits are invisible to Grok (the D10c-6 "verify the committed artifact" discipline, applied to Grok). The principle is unchanged from the access-starved era; only the enforcement mechanism moved from "can't reach it" to "instructed not to."

---

## The Four Discipline Rules

### Rule 1: Single direction of flow for plan changes

Ideas flow **Chat → Cowork → Code**.

- **Code → Cowork is allowed for flag-and-stop only.** When Code identifies a scope-expansion candidate (defect, mis-spec, adjacent issue), Code stops and reports it. Cowork (or Chat-role work) then vets whether it becomes a brief. Code does not patch around the issue or improvise on scope.
- **Grok → Cowork directly is prohibited.** Grok output gets vetted in Chat first, like any external idea. The vetting can happen in Cowork wearing Chat-role hat — but the vetting artifact (a brief, a decision-log entry, or an explicit "rejected after review" note) must exist.
- **Chat → Code via briefs is the normal handoff.** What's prohibited is Chat writing production code directly. Chat produces briefs and pseudocode; Code writes the actual implementation.

This is the rule that prevents external ideas (Grok summaries, articles, creator content) from landing in the plan without the Chat vetting filter.

### Rule 2: Cowork is canonical

If Chat and Cowork disagree about project state, Cowork wins. If Code thinks the brief should be different, Code stops and flags it rather than improvising. This is what gives the project a single source of truth instead of four parallel and drifting views.

### Rule 3: Briefs are the handoff artifact

Chat produces briefs (or notes that become briefs). Cowork owns and tracks them. Code implements them. The brief is the contract between roles. Anything that bypasses the brief (Code patching directly, Cowork picking up a Grok summary, Chat writing code) is a signal that the role discipline has slipped.

### Rule 4: Anthony is the final tiebreaker

When roles disagree about state, scope, direction, or interpretation, Anthony's call is canonical. The AI tools surface analysis, recommendations, and disagreements; Anthony decides. This applies to:
- Chat and Cowork disagreeing on whether a brief is correct
- Grok recommending something Chat disagrees with
- Code reporting a finding that conflicts with the brief
- Validator returning INCONCLUSIVE (Phase 8 D7 example)
- Any scope expansion or framework redesign question

The AI tools never tie-break each other. They surface; Anthony decides.

---

## The State Doc Pattern

`PROJECT_STATE.md` (repo-tracked, at `C:\dev\the-oracle-mtg\PROJECT_STATE.md`) is the thin living document that captures current project state. Not Vision (strategic, stable), but a thinner artifact that says:

- Which phase is in flight
- Which brief is active
- Recent decisions made (last ~30 days)
- What's parked

When starting a Chat session for idea vetting or a Grok session for domain validation, paste this state doc as the first context. Both tools then immediately know what's settled and what's open, and can give advice calibrated to the actual current state rather than their last cached view.

**Update cadence:** at the end of each phase merge, AND when active briefs change. Cowork owns the file; Code does not edit it.

This is the single highest-leverage fix for the disconnect problem.

---

## Anti-Patterns to Watch For

These are the specific failure modes this governance is meant to prevent. If any of these is happening, the discipline has slipped.

1. **Grok producing planning documents.** Grok was asked a narrow question; it returned a summary that reads like it's meant to land in the project plan. Solution: vet in Chat (or Cowork wearing Chat-hat) before any plan change.

2. **Code improvising on a brief.** Code decides the brief should include adjacent fixes; commits them; surfaces them as "while I was in here." Solution: Code stops at brief scope, flags the adjacent issue for Chat-role vetting.

3. **Chat writing production code.** A design discussion produces a complete script that bypasses Code's validator discipline. Solution: Chat produces briefs and pseudocode; Code writes the actual implementation.

4. **Cowork drifting from canonical.** Multiple versions of "the plan" exist across tools. Solution: `PROJECT_STATE.md` is the only source of truth; all other tools consume from it.

5. **External ideas landing directly in the plan.** A YouTube video, creator post, or Grok output gets added to "things to build" without Chat-role vetting. Solution: external ideas always go through Chat-role vetting first; vetting produces an artifact (brief, decision-log entry, or rejection note).

6. **Multi-hat discipline slipping.** Cowork drifts into Chat-mode architecture work without producing the brief artifact, or makes a scope decision without writing the decision-log entry. Solution: the artifact requirement is what enforces discipline, not the instance identity. If you can't point to the artifact, the discipline slipped — produce it before moving on.

7. **Cowork/Chat writing production utilities or ops scripts directly.** A "just a helper" script (a snapshotter, scheduler, exporter, one-off harness) gets authored, self-tested, and committed outside Code's validator/auditor discipline because it felt too small to brief. This happened 2026-07-16 with `price_snapshotter.py` + `run_price_snapshot.bat` (Cowork-authored and self-tested — then routed to Code for retroactive audit via `price_snapshotter_audit_code_kickoff_2026-07-16.md`). Solution: production code of any kind is Code's job (see Code role → "Scope of implementation"); a fast prototype is allowed only if it's labeled, kept out of production until Code audits it, and logged as a deviation. Self-testing your own code is not the independent verification the gate exists to provide.

8. **A brief asserts an ungrounded premise about existing behavior.** A brief states, as fact, how current code or tooling *already* behaves — with no file/line cite and no run — and the claim is wrong, so an unverified premise enters the contract Code builds against. Twice on 2026-07-16: **F1** (a brief claimed the sealed pipeline uses `safe_price(fallback=0.5)` — no such function exists) and the **lock-resilience §1** (claimed an uncaught traceback gives "no clean nonzero exit code" — Python exits 1 and the `.bat`'s `2>&1` already captured it, so Task Scheduler always saw a non-zero Last Result). Both were Cowork-authored, both checkable in under a minute, both caught only by Code's independent re-derivation — the reported-vs-true gap, inside the brief itself. Solution: premises about *existing* behavior must be grounded (cite the file/line, or run it) or explicitly marked **"assumption — Code verify."** **Design intent (what to build) is exempt** — this bites only on claims about what already *is*. The escape hatch is cheap: when unsure, label it unverified rather than asserting it. Distinct from #7 (that governs *who writes code*; this governs *the factual integrity of a brief's premises*).

---

## Quick Reference Card

| Question | Tool |
|---|---|
| "Should we build X?" | Chat (idea vetting) |
| "What's the current state of the project?" | Cowork → `PROJECT_STATE.md` |
| "Implement this brief" | Code |
| "Is this MTG interaction correct?" | Grok |
| "What's the architecture for Stage 3?" | Chat (then Cowork owns the resulting brief) |
| "Did Stage 2 validation pass?" | Cowork (status) → Code (run details) |
| "Is this card actually in the SOS pool?" | Grok |
| "Does this design have logical holes?" | Chat |
| "What should I build next?" | Chat → Cowork (never Grok, never Code) |
| "How does sealed-format usage curve look?" | Grok (community/player behavior) |
| "Roles disagree — what do we do?" | Anthony tiebreaks (Rule 4) |

---

## Worked Example: Phase 8 (LP Coefficient Calibration)

Phase 8 ran from 2026-05-08 brief authoring through 2026-05-14 merge. It exercised every role in the governance and surfaced one productive scope expansion that the discipline handled correctly.

**1. Brief authoring (Chat-role).** Cowork drafted `phase_8_lp_coefficient_calibration_brief.md` based on Phase 7's known gaps. Brief committed to repo as artifact. Five locked decisions documented in §7 of the brief (gate shape, quality_sum band, scan methodology, instrumentation scope, prerequisite state).

**2. Brief handoff to Code (Cowork-role).** Anthony reviewed brief, committed to master, then handed to Claude Code via the `phase-8-lp-coefficient-calibration` worktree.

**3. Investigation phase (Code, mandatory pre-prescription).** §3a coefficient inventory + §3b baseline measurement committed to `phase_8_investigation.md`. No coefficient changes proposed at this stage. Discipline: investigation-first prevented the "prescribe-without-reading-code" failure that produced 4 preflight defects in earlier sessions.

**4. Code surfaces defect (legitimate flag-and-stop, Rule 1 in action).** D4 — Code identified that Phase 7's `is_pseudo_removal` classification was not plumbed through ScoredCard to the LP. The LP was blind to pseudo-removal despite Stage 1 producing the classification. **Code stopped and flagged; did NOT improvise.** Cowork (Chat-role) evaluated, presented Anthony with paths (a) plumb the fix or (b) defer. Anthony chose (a). Scope expansion logged in `phase_8_decisions.md` as D4.

**5. Structural target rescopes (escalations).** D2 (Pool_3/Pool_5 removal targets), D5 (curve metric ≤1.5 → ≤2.0 fix), D3.1 (per-pool density ceilings). Each surfaced by Code during scans, escalated explicitly via labeled "ESCALATION — Anthony decides" sections in `phase_8_decisions.md`, with Anthony's choice recorded as a separate timestamped line.

**6. External consultation (Chat-role + Grok).** Cowork drafted `phase_8_grok_review_request_2026-05-14.md`; Anthony carried across to Grok; Grok response came back; Cowork triangulated with Anthony's own MTG insight (axis-interaction observation) as the heaviest vote. Triangulation produced Path A as the locked choice.

**7. Combined re-check (Code).** §5 application + verification against all eight validator claims. Floor target met (4/18 fails). Phase 8 passed its primary criteria.

**8. Validator gate (Code with oracle-validator subagent).** All claims verified. Claim 6 returned INCONCLUSIVE on metric definition — Anthony ruled via D7 (`hamming_distance() //2` interpretation). Rule 4 in action: validator did not autonomously interpret; Anthony tiebroke.

**9. Merge (Code via PowerShell, NOT Cowork).** Git rule held. Cowork did not run git. Merge sequence executed from Windows side. Final master HEAD: `57b011f`.

Anti-pattern violations: zero. The discipline held throughout.

Items the discipline made easy: surfacing D4 plumbing defect, escalating D5/D3.1/D2 as explicit decisions rather than silent code changes, triangulating Grok input through Cowork (not direct-to-plan), tiebreaking Claim 6 via Anthony rather than autonomous validator ruling.

Items the discipline made harder (worth flagging for future): Cowork wore Chat-role frequently in the same session without explicit acknowledgment of the switch. This didn't cause real harm because the artifacts (briefs, decision-log entries) were all produced — but is a soft anti-pattern (#6) worth being more explicit about going forward.

---

**End of governance doc.**
