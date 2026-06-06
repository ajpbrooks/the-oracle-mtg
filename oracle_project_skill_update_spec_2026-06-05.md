# oracle-project SKILL — Update Spec (apply via Settings → Capabilities)

**Created:** 2026-06-05 (Cowork). **Why a spec, not an edit:** the live skill can't be modified from a Cowork session, and the repo copy (`oracle-project-SKILL.md`) is stale vs. the live cache. Apply these changes to the live oracle-project skill yourself.

## 1. Current Architecture table — Per-set workflow row
Change the Phase 10a status from "§5 calendar-blocked" to:

> **Phase 10a COMPLETE — §5 PASS / Branch A (2026-06-05).** Generalization validated on TMNT (post-cutoff): A1–A6 all PASS/remediated. A3 passed by Rule-4 authority ruling (4.5 WB prior defensible; true deviation 1.5 after removal recount). Independent Cowork verification overturned an erroneous Code Branch-B report (A6 false-PASS / A3 over-counted). Branch `phase-10a-profiler-production` ready to merge. Phase 10b promoted (`phase_10b_kickoff_brief.md`).

## 2. Design Philosophy — add a principle
Add:

> **Structural priors are directional, not gating (D10a-11, 2026-06-05).** Removal density, curve, and creature/archetype density shape the build as soft directional guidance with **extreme-flag floors**, not hard targets. `must_include` + `quality_sum` remain the hard anchors. Floor *shapes* + archetype-dependence come from sealed-domain reasoning (Grok-triangulated); floor *numbers* are anchor-validated against Anthony's reference decks before lock. Rationale: pool availability + reasonable-player disagreement mean a forced removal/curve/creature count drags in cards a strong player correctly cuts. Extends the Phase 8 "unvalidated structural targets" lesson.

## 3. Operational Discipline → Validator subagent gate — add
Add:

> **Verify the committed artifact, not the reported claim.** Phase 10a §5 reported A6 PASS while the base_quality screen had never run (and the A7 JSONs were gitignored-not-committed on 5/29). The gate must confirm each acceptance criterion's *committed artifact* exists and substantiates the claim — not accept a "step done" report. (Phase 10b §10b-A hardens this.)

## 4. Next Priorities — replace the Phase 10a line
Phase 10a is done. New top priority: **Phase 10b** per `phase_10b_kickoff_brief.md`, sequenced 10b-A (validator-gate integrity) → 10b-B (directional priors, anchor-validate floors) → 10b-2 (transfer priors, now N=2 with SOS+TMNT) → data/calendar-gated items (10b-C multi-archetype §5, 10b-1 17lands).
