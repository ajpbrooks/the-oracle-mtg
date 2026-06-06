# Next Cowork Session — Work Brief: Phase 10b Kickoff (10b-A + 10b-B)

**Created:** 2026-06-05 (Cowork, end of session). **Disposition:** One-time disposable — delete/overwrite once the next session begins. **Goal of next session:** Decompose Phase 10b into executable briefs, starting with **10b-A (validator-gate integrity)**, and do the **10b-B anchor-validation analysis** (derive the directional-prior floor *numbers* from Anthony's reference decks). This is mostly brief-drafting + calibration-anchor analysis — Cowork work — not a build session.

## §1 Read first
Auto-loaded on session start: `PROJECT_STATE.md` (refreshed 2026-06-05 — Phase 10a CLOSED), the oracle-project SKILL (synced 2026-06-05), `MEMORY.md`. Then read:
- **`phase_10b_kickoff_brief.md`** — the scope this session decomposes. The three first-class items (10b-A/B/C) are §1; the four carry-forward scale items (17lands, transfer priors, confidence bands, edit-pass tooling) are §2.
- **`phase_10a_report.md`** — the §5 PASS verdict + the three carry-forward caveats that motivate 10b-A/B/C.

**Verify before trusting this brief** (a stale handoff bit a prior session). Confirm Phase 10a actually merged: `git log --oneline master | head -5` should show the merge commit (`1e49fc6` "Merge Phase 10a … §5 PASS / Branch A") and `cdb97bd` (report). `git status` clean. If the merge isn't there, stop and reconcile before starting 10b.

## §2 State at handoff — what closed
- **Phase 10a COMPLETE — §5 PASS / Branch A.** Generalization validated on TMNT (post-cutoff). Branch merged to master `1e49fc6`, pushed. Report + D10a-9/10/11 filed. PROJECT_STATE / calibration framework (§0.4) / SKILL all synced.
- **Headline lesson:** the first Code §5 report was wrong twice (A6 false-PASS — screen never ran; A3 over-counted deviation). Independent artifact-reading caught both. → 10b-A exists to make the validator catch this class of error.
- **Decided 2026-06-05 (D10a-11, Grok-triangulated):** structural priors → soft directional guidance + extreme-flag floors (all axes). Floor *shapes* + archetype-dependence adopted from Grok; floor *numbers* to be anchor-validated; archetype-specific floors deferred. → 10b-B implements this.
- **No open Grok loop.** The structural-priors consult is triangulated and folded into D10a-11 + the kickoff. Nothing pending Anthony to carry across.

## §3 The task — decompose 10b into briefs (in priority order)

**3a. Draft the 10b-A brief — validator-gate integrity (HIGHEST PRIORITY).**
Investigation-first: enumerate each acceptance criterion (A1–A7) and name the *committed artifact* that proves it + the check that verifies the artifact (not the reported claim). Design the "gitignored-but-required → must be `git add -f`'d" check. Decide whether the fix lives in the `oracle-validator` subagent, a pre-merge check, or both (kickoff §4 open question). Validator gate for the brief: a deliberately-broken run (skip the screen) must be caught as FAIL. This is the highest-leverage item — every future per-set run's trust depends on it.

**3b. Do the 10b-B anchor-validation analysis, then draft the 10b-B brief.**
This is the meaty Cowork calibration work and the dependency for the 10b-B brief. Per anchors-before-formulas: pull Anthony's reference decks — the **6 SOS pools** (`stage3_anchor_pools.json` / `stage2_anchor_pools.json`) + the **TMNT 7-1** (in `phase_10a_section_3b_ii_DRAFT.md`) — and compute each deck's actual removal / curve / creature-density counts. Check Grok's proposed floor *shapes* against them (removal ~1.5–2.0 floor, lower for tempo; curve ~10+/bucket or zero 2–4 CMC; creatures <10 non-control). **If any of Anthony's winning decks would trip a proposed floor, that floor is wrong** (calibration-authority principle) — adjust it. Output the validated floor numbers, then draft the 10b-B implementation brief (profiler prompt + Stage 3 LP: directional weights + extreme-flags; `must_include`+`quality_sum` stay hard). **Defer archetype-specific floors** (control ~4+, tempo lighter) until the archetype-TYPE classifier is validated — note that dependency in the brief.

**3c. (If time) flag the data-gated items, don't start them.** 10b-C (multi-archetype §5) needs ≥2 high-confidence anchors on a single post-cutoff set — Anthony has 1 on TMNT, so it's calendar/data-gated on a future sealed event. 10b-2 (transfer priors) is now unblocked by N=2 (SOS+TMNT) but sequence it after 10b-B settles the coefficient treatment. 10b-1/3/4 follow a consumer.

## §4 What to elicit / confirm with Anthony
- Confirm 10b-A vs 10b-B ordering preference (recommend 10b-A first — it's not data-blocked and gates trust).
- For 10b-B: confirm the reference-deck set to validate floors against (6 SOS + TMNT 7-1) is complete, or if he wants more anchors first.
- Whether the archetype-TYPE classifier validation should be its own mini-investigation (it's the blocker for archetype-specific floors).
- Whether 10b work gets a fresh worktree/branch (recommend yes, per worktree discipline; direct Code to the explicit worktree in the kickoff prompt — Phase 8 lesson).

## §5 Strategic framing to carry in
- **10b-A is the trust foundation.** Phase 10a passed, but only because a human re-read the artifacts. Don't build more per-set automation on a gate that accepts self-reported claims. Sequence it first.
- **10b-B is anchor-validation, not Grok-adoption.** Grok gave defensible *shapes*; the *numbers* must come from Anthony's decks. Resist shipping Grok's figures unvalidated — that's the Phase 8 unvalidated-targets anti-pattern relocated.
- **Generalization evidence is still N=1.** §5 validated one archetype's structural priors on one pool. 10b-C (multi-archetype) is how that breadth gets earned — but it's data-gated. Don't over-claim 10a proved broad generalization; it proved the approach reasons from text on one well-anchored case.

## §6 Cowork vs Code split
- **Cowork-appropriate (this session):** drafting the 10b-A and 10b-B briefs; the 10b-B anchor-validation analysis (computing reference-deck counts, validating/adjusting floors). All of §3.
- **Not Cowork:** implementing the validator hardening, the profiler-prompt/LP changes, any profiler run, git. Those are Code, kicked off from the briefs this session produces.

## §7 Discipline reminders
- Cowork doesn't run git — file edits only; Anthony/PowerShell commits. Provide exact commit commands.
- Briefs before code; investigation-first (§3 of each brief = observation before prescription).
- Validator gate named in every brief that ends in a "passed/working" claim — and per the 10a lesson, the gate must verify committed artifacts.
- AskUserQuestion before filling underspecified fields; TaskCreate/TaskUpdate liberally.
- Verify memory/handoff claims against current repo state before acting.

## §8 Pointers
- `phase_10b_kickoff_brief.md` — scope being decomposed.
- `phase_10a_report.md` — §5 verdict + caveats (10b-A/B/C rationale).
- `calibration_framework_2026-05-15.md` §0.4 — the directional-priors decision (D10a-11) this implements.
- `phase_10a_section_3b_ii_DRAFT.md` — the TMNT 7-1 reference deck (an anchor for 10b-B).
- `stage3_anchor_pools.json` / `stage2_anchor_pools.json` — the 6 SOS reference decks (anchors for 10b-B).
- `phase_8_decisions.md` (D2/D3.1/D5) — prior structural-target rescopes; precedent for directional priors.
- Worktrees safe to `git worktree remove`: `the-oracle-mtg-phase-8/9/10a/legacy-archaeology`.
