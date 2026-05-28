# Phase 10a §3 — Cowork → Code Handoff Brief

**Type:** Execution manifest for Claude Code's next Phase 10a session(s).
**Drafted:** 2026-05-28 (Cowork Session, post-§3e Grok consult + Anthony decisions).
**Purpose.** Tell Code exactly what's queued: which §3 subsections have Cowork prep ready, which need Code-direct investigation, what order to take them in, what decision-log entries to file, what brief amendments to apply, and what validator gates to hit.
**Disposition.** This brief is **transitional, not canonical**. Once §3 investigation lands and the four D10a-<N> entries are filed in the worktree, this file can be archived or deleted. The canonical artifacts are `phase_10a_investigation.md` §3a-§3f in the worktree.

---

## §1 State at handoff

**Master.** All Cowork-side §3 prep landed in two commits on 2026-05-28:

- §3e prep + Grok review request (commit landed earlier this session) — `phase_10a_section_3e_prep.md`, `phase_10a_section_3e_grok_review_request_2026-05-28.md`
- §3a prep + Code handoff (this brief, current commit) — `phase_10a_section_3a_prep.md`, `phase_10a_section_3_kickoff_brief.md`
- Plus prior session's §3b-i prep at `phase_10a_section_3b_i_prep.md` (landed 2026-05-23, untouched this session)

**Worktree.** `phase-10a-profiler-production` at `C:\dev\the-oracle-mtg-phase-10a` (commit `c7171c1` per last `git worktree list`). No §3 work has landed there yet. The worktree branch was prepped during brief drafting but the actual §3 investigation work is what Code's session(s) execute.

**No active engineering in flight on master.** Clean state for Code to pick up.

---

## §2 Work queue for Code's next session(s), ordered

§3 subsections in execution order. Each item names its input artifact (Cowork prep where applicable), output (where it lands in the worktree), and validator gate.

### §2.1 — Read this brief + the three prep docs (one read pass, ~15 min)

Before any code or investigation work, Code reads:
1. This brief (`phase_10a_section_3_kickoff_brief.md`) for the execution manifest.
2. `phase_10a_section_3a_prep.md` for Stage 1 audit scope extension.
3. `phase_10a_section_3b_i_prep.md` for §3b-i methodology and template content.
4. `phase_10a_section_3e_prep.md` for §3e priors + decisions + A7 draft text.
5. Parent brief `phase_10a_profiler_production_brief.md` §2 (acceptance criteria) and §3 (per-subsection deliverables) for canonical scope.

### §2.2 — §3a Stage 1 audit (Code's first investigation)

**Input.** `phase_10a_section_3a_prep.md` (scope extension) + brief §3a (line 69-80).
**Scope.** Brief's eight `base_quality` coefficients + prep's three additional rows (`is_removal` flag, `is_pseudo_removal` flag, 0.5 weight).
**Output.** `phase_10a_investigation.md` §3a — audit table with all eleven feature rows + the cross-stage dependency note from prep §2.
**Validator gate.** Brief's §3a has no enumerated numeric claims (judgment-based outcome). Prep §3 adds one validator-readable claim: the table includes the three additional rows from the prep. Use that as the gate.
**Anthony review checkpoint.** After §3a table lands, surface the audit to Anthony for the proceed/remediate/rescope outcome decision per brief line 80. Anthony's call routes the next step.

### §2.3 — §3b-i methodology + template + checklist

**Input.** `phase_10a_section_3b_i_prep.md` (landed 2026-05-23 prior session) + brief §3b-i (line 90-95).
**Scope.** Translate the prep doc's §1, §2, §3 sections near-verbatim into `phase_10a_investigation.md` §3b-i.
**Output.** `phase_10a_investigation.md` §3b-i with the selection criteria, bias-assessment template, and 12-step execution checklist.
**Validator gate.** Prep §4 enumerates five validator-readable claims (§3b-i.1 through §3b-i.5). Run them.
**Anthony interaction.** None needed for §3b-i itself. §3b-ii fills in for a specific set when Anthony plays a non-SOS sealed event; that's gated on the calendar event, not on Code's queue.

### §2.4 — §3c Opus cost / cadence calculation (Code-direct, no Cowork prep)

**Input.** Brief §3c. Phase 9 token counts. Current Anthropic Opus 4.6 pricing.
**Scope.** Calculate per-run cost from Phase 9 token counts × current pricing. Generate cadence-scenario table (e.g., 1 run per new set, 1 run per quarter, 4 runs per year). Anthony picks the A5 ceiling from the table at brief commit (line 122).
**Output.** `phase_10a_investigation.md` §3c with the cost calculation + cadence table.
**Anthony interaction.** Anthony picks the A5 ceiling number after seeing the table. Surface for decision.
**Trigger for §3d.** If §3c shows any reasonable cadence breaches Anthony's chosen A5 ceiling, §3d (chunked Sonnet evaluation) fires per brief line 126.

### §2.5 — §3d chunked Sonnet evaluation (contingent)

**Triggers only if** §3c estimate at Anthony's chosen cadence breaches A5 ceiling.
**Bounded effort.** Half a day of Code work per brief line 135. 40% cost-reduction threshold or abandon and stay on Opus.
**Skip entirely** if §3c clears A5 ceiling at Anthony's chosen cadence.

### §2.6 — §3e color-pair removal-density priors

**Input.** `phase_10a_section_3e_prep.md` — fully approved + Grok-confirmed + Anthony-decisions-resolved.
**Scope.** Translate prep §1 (10-pair priors table) + §2 (reassessment chain for D10a entry context) + §3 (six adjustment heuristics + recursion+bounce downgrade flag) near-verbatim into `phase_10a_investigation.md` §3e.
**Output.** `phase_10a_investigation.md` §3e with the deepened table + adjustment heuristics. The four D10a-<N> entries from prep §6 land in `phase_10a_decisions.md` (see §3 of this brief for the list).
**Validator gate.** Prep §4 enumerates five validator-readable claims (§3e.1 through §3e.5). Run them.

### §2.7 — §3f profiler infrastructure design (Code-direct)

**Input.** Brief §3f (line 160-169).
**Scope.** Sketch the four-property module structure (programmatic invocation, schema-validated output, retry/error handling, versioned/cached/reproducible). File layout per brief line 181-188.
**Output.** `phase_10a_investigation.md` §3f with module structure design. No code in §3f — that's §4.1.
**Anthony review checkpoint.** Lock the design before §4.1 starts per brief line 169.

### §2.8 — End of §3, before §4 kickoff

**Order constraint.** §3a-§3f can execute in parallel up to a point, but the brief's "lock §3f before §4.1" gate is real. §3 commits (one or many) end with all six subsections landed in `phase_10a_investigation.md` and all D10a-<N> entries in `phase_10a_decisions.md`.

**Phase-internal review checkpoint.** Anthony reviews §3 end-to-end before §4 kicks off. This is the natural surface for the §3a proceed/remediate/rescope decision + the §3c A5 ceiling decision + any §3e tweaks that surface in translation.

---

## §3 D10a-<N> decision-log entries to file in `phase_10a_decisions.md`

Code files these as §3 lands. Sequence numbers assigned at file-time based on whatever D10a-<N> entries already exist in the worktree.

### From §3e prep (four entries)

Source: `phase_10a_section_3e_prep.md` §6.

1. **§3e bucket reassessment chain.** Cowork drafted four reassessments (WG: medium→low-medium, UG: low-medium→low, RG: medium→low-medium, bucket→slot-count conversion). Anthony approved 2026-05-28. Grok independently confirmed all four on 2026-05-28 and added two adjustment heuristics + a recursion+bounce downgrade flag.

2. **§4.4 deviation surfacing format = auditable numeric.** Profiler emits deviations as `observed X vs prior Y → low_confidence_flag + note`. Authority: Anthony 2026-05-28.

3. **A7 acceptance criterion added (pre-§5 SOS regression gate).** Phase 10a brief expands A1-A6 → A1-A7. A7 evaluates at end of §4.4, before §5. Authority: Anthony 2026-05-28.

4. **§4.4 pseudo-removal weight = explicit 0.5.** Matches Stage 1's `removal_eq` convention. Authority: Anthony 2026-05-28.

### From §3a prep (one entry, conditional on Anthony's §3a outcome)

5. **§3a Stage 1 audit scope extension — outcome.** Anthony's call after seeing the audit table: proceed / remediate / rescope per brief line 80. If "proceed," entry documents the audit-table outcome + the 0.5 weight cross-stage acceptance with Path A (lock-and-defer-redesign) as the Phase 10a action. If "remediate" or "rescope," entry documents the routing.

### Bundling option

The §3e prep noted (post-self-critique) that Decisions 2-4 are all §4.4-related and could plausibly bundle into one entry. Code's call at file-time. Erring toward auditability (four separate entries) is the prep's recommendation; bundling is acceptable if §4.4's prompt-content decisions are kept atomically referenced.

---

## §4 Brief amendments to apply

The Phase 10a brief at `phase_10a_profiler_production_brief.md` lives on master. Code amends it as part of §3 work. **Single commit alongside §3 investigation lands** keeps the brief and the investigation in lockstep.

### Amendment 1: §2 acceptance criteria table

Add a row for A7 between A6 and the fail-condition paragraph. Use the draft text from `phase_10a_section_3e_prep.md` §6 ("Decision 2 — A7 acceptance criterion draft text").

Also add one sentence after A7's row clarifying its pre-§5 gating role: "A7 evaluates at the end of §4.4, before §5 fires. §5 cannot run until A7 passes. A7 failure routes through one §4.4 prompt revision cycle (sharing the corrective-iteration cap from brief line 300); if A7 still fails after one revision, escalate to Anthony for §3e re-derivation."

### Amendment 2: §2 fail condition paragraph (line 59)

Current: "Any one of A1-A4 fails OR A6 fails (audit-trail integrity is non-negotiable). A5 failing routes through §3d/§3c before judging the phase."

Updated: leave the §5 fail condition unchanged ("A1-A4 OR A6"). Add a separate sentence: "A7 is a pre-§5 gate evaluated at the end of §4.4; §5 acceptance evaluation cannot fire until A7 passes."

### Amendment 3: §2.6 acceptance evaluation table (line 250)

Add an A7 row to the evaluation table at brief line 250-256 with measurement methodology from prep §6 ("A7 measurement script" paragraph).

### Amendment 4: validator gate Claim 5 (line 326)

Current: "evaluates each acceptance criterion A1-A6 with numeric evidence."
Updated: "evaluates each acceptance criterion A1-A7 with numeric evidence" (or split into A1-A6 evaluated at §5 + A7 evaluated at §4.4 close).

### Don't forget

- Brief amendments + §3 investigation + D10a-<N> entries land **in the same commit** so the audit trail is contiguous.
- PROJECT_STATE.md refresh happens in a follow-up commit per the project pattern (Code's responsibility).

---

## §5 Validator gates expected at §3 phase exit

The brief's §3 doesn't define a phase-exit validator gate (only per-subsection gates exist). Cowork's recommendation for Code to add one explicit phase-exit gate before §4 kicks off:

**Claim §3.exit (RECOMMENDED).** `phase_10a_investigation.md` contains §3a, §3b-i, §3c, §3e, §3f sections all landed (and §3d if it triggered). Each section has its per-subsection validator gate satisfied. `phase_10a_decisions.md` contains the D10a-<N> entries for §3e Decisions 1-4 + the §3a outcome decision. `phase_10a_profiler_production_brief.md` reflects the A1-A7 amendment.

This gate makes "is §3 done?" mechanically checkable, not vibes-checkable.

---

## §6 Adjacencies, dependencies, risk notes

### Order-of-operations dependency: §3e → §4.4

§4.4 prompt template depends on §3e priors + §3e Decisions 1, 3, 4. Don't draft §4.4 prompt template until §3e has landed in the investigation doc. Brief §4.4 (line 220-228) already enumerates the dependencies; this is a reminder.

### Order-of-operations dependency: §3a → A7 measurement

A7 measures profiler removal-density vs. Anthony's deck `removal_eq` per pool. If §3a's audit outcome is "rescope" (e.g., demote the screen, change the 0.5 weight), A7's measurement methodology may need adjustment to use the corrected weight. Code coordinates §3a outcome with A7 measurement before §4.4 runs.

### Cross-stage dependency: 0.5 weight

Three consumers: Stage 1 `removal_eq` rollup, LP structural gate, §4.4 profiler observed_density. §3a prep §2 spells this out. Any future change to 0.5 needs coordinated update across all three consumers — patched piecemeal is a calibration-drift risk.

### Schedule risk: §3b-ii calendar dependency unchanged

§3b-i delivers a fillable template. §3b-ii fills it for a specific non-SOS set after Anthony plays a sealed event with that set. This dependency is unchanged from brief commit (2026-05-22). §5 acceptance test is calendar-gated on §3b-ii landing.

### Risk: A7 threshold calibration

A7's "≥ 5/6 pools within 1.0 slot of Anthony's deck" threshold is calibrated by analogy to A2's structure, not by empirical analysis of expected variance. Recommendation surfaced in §3e prep: Code sanity-checks by reading Phase 8 LP outputs against Anthony's decks to see the existing baseline deviation before A7 commits. If the existing baseline already deviates from Anthony's decks by > 1.0 slot frequently, the threshold is too strict.

---

## §7 Disposition

When Phase 10a §3 lands end-to-end:
- This brief becomes redundant.
- Anthony's call whether to delete, archive (`archive/` subdir at repo root), or retain as historical reference. Recommendation: archive — the file has limited reference value once §3 lives in the worktree investigation doc.
- The three prep docs (`phase_10a_section_3a_prep.md`, `phase_10a_section_3b_i_prep.md`, `phase_10a_section_3e_prep.md`) follow the same "retain if cheap" pattern.

If Code's §3 execution diverges substantively from this brief, **the divergence is recorded in `phase_10a_decisions.md` as a D10a-<N> entry** with rationale.

---

**End of §3 kickoff brief.**
