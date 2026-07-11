# oracle-project SKILL — Update Spec (apply via Settings → Capabilities)

**Created:** 2026-07-10 (Cowork). **Why a spec, not a direct edit:** the live/installed skill cannot be
modified from a Cowork session. Apply these changes to the installed oracle-project skill yourself.

**Context:** the installed skill is at the **2026-06-11 (Phase 10b CLOSED)** state — it is missing all
of Phase 10c, the Marvel arc, and this Pipeline Integrity work. The repo source
`oracle-project-SKILL.md` has now been brought current on the durable points below.

**Simplest path (recommended):** re-sync the installed skill body from the updated repo copy
`oracle-project-SKILL.md` (it is the most-current source). If you prefer a targeted diff instead, apply
the four changes below — they are exactly the edits made to the repo copy.

---

## 1. Header — replace the "Last updated" block
Replace the `**Last updated: 2026-06-11** (...)` line with:

> **Last updated: 2026-07-10.** *This skill is durable orientation; `PROJECT_STATE.md` is canonical for
> live phase status — read it first.* (Current state: Phase 10c shipped the archetype-type classifier
> instrumentation + onboarded Marvel (10/10 typed). **Marvel Phase B CLOSED (2026-07-10):** Phase A
> set-agnostic engine seam shipped on master (SOS byte-identical); the 22% engine-capture baseline is
> bound by the **one-archetype-per-pair taxonomy**; theme-refactor (+80pp confound) and
> base-quality-floor (+0pp) both falsified by pre-registered gates → Marvel rests. **In flight:** the
> **Pipeline Integrity** brief — an external (Fable) review, Cowork-verified, surfaced verified
> LP/parsing correctness defects + a determinism regime + demo-safety gaps + zero Stage-1 parsing test
> coverage; Tier 1 (determinism + demo safety) unblocks the friend demo; parsing fixes are
> §3b-blast-radius-gated because Phases 7-10 were calibrated with the defects present.)

## 2. Design Philosophy — add two principles
After the "**Validate relentlessly … verify the committed artifact**" bullet, add:

> - **Verify code correctness, not only reports and artifacts** (Pipeline Integrity lesson, 2026-07-10).
>   The validator/committed-artifact discipline gates *what was claimed*, not *whether the code is
>   right* — an external review found 4 verified LP/parsing defects (phantom splash cap,
>   constraint-dropping fallback, dead ETB regex, any-target burn invisible to removal) that survived
>   every calibration phase because nothing unit-tested the parsing layer. **Definition of Done: any
>   change touching a regex, an LP constraint, or a cross-stage field ships with a unit test in the
>   same commit.** A standing Stage-1 golden-card fixture suite is the regression net against Scryfall
>   re-templating.
> - **A dead-code defect is a decision, not an auto-fix.** When a bonus/pattern has been dead through
>   calibration (e.g. the ETB-damage regex), "fixing" it is a scoring change nobody chose and perturbs
>   gates for no validated gain. Decide delete-vs-fix-and-recalibrate deliberately; never let a
>   red/green test ritual smuggle it in.

## 3. Next Priorities — replace item 1; update item 3
Replace the "Phase 10b — CLOSED / Next is Phase 10c" item with:

> 1. **Pipeline Integrity (NEAR-TERM, in flight).** `pipeline_integrity_brief_2026-07-10.md`. Tier 1
>    (determinism D-6 + demo safety D-7) unblocks the friend demo and is the only work that gates it.
>    Tier 2 LP integrity (D-1 splash cap, D-2 hard-fail fallback, D-5 layout allowlist). Tier 3 parsing
>    (D-4 burn-as-removal; D-3 dead ETB = decide-don't-patch) is §3b-blast-radius-gated then
>    recalibrated. Ratify policies P-1 (parameter freeze), P-2 (engine-capture north-star), P-3 (CI),
>    P-4 (test-with-every-change). Awaiting Anthony §8 confirm → §3-only Code kickoff.

Update item 3 (Silverquill) to note it **MERGED (2026-06-25, 4/6)**, and that the standing lead is the
**Stage-2 archetype-signal re-weight** (D10c-16).

## 4. Operational Discipline — add a "Code-auditor gate" subsection
After the "Validator subagent gate" bullets (the "Verify the committed artifact…" bullet), add a new
subsection:

> ### Code-auditor gate — spec-vs-code (standing, from 2026-07-10)
> - **`oracle-code-auditor` (`.claude/agents/oracle-code-auditor.md`) runs at every phase close
>   alongside `oracle-validator`.** Complementary: the validator verifies gates RAN + artifacts EXIST;
>   the code-auditor verifies the CODE MATCHES THE SPEC (EXISTS ≠ BINDS; dead-pattern,
>   constraint-integrity, comment-vs-code, cross-stage-constant sweeps). Read-only, Opus.
> - **Why standing:** the verification culture caught every *process* error and zero *code* defects;
>   the Pipeline Integrity review (2026-07-10) found 4 verified LP/parsing defects that survived every
>   phase because nothing audited code-vs-spec — the auditor was drafted but left uninstalled.
> - **Make it fire, don't just install it.** Subagents don't self-trigger — name it in each brief's
>   acceptance section + wire it into the `Makefile verify` target.

## 5. (Optional) Current Architecture table
The architecture table still describes the Phase-10b-era state. Low priority for a durable orientation
doc (the new header defers live status to `PROJECT_STATE.md`), but if syncing wholesale from the repo
copy, note that even the repo copy's table interior was not rewritten for 10c — `PROJECT_STATE.md`
remains canonical for stage-by-stage status.
