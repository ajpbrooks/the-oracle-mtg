# Phase 10a — Production Profiler Infrastructure + Generalization Validation

**Created:** 2026-05-22
**Status:** Draft, awaiting Anthony review before kickoff
**Phase type:** Build (with investigation-first §3 discipline)
**Model recommendation:** Sonnet 4.6 (extended thinking) for implementation; Opus 4.6 as the production profiler runtime (locked per Phase 9 D9); validator subagent runs Opus 4.6
**Prerequisite phases:** Phase 9 complete (merge `42fd62d`); AI tool governance + `PROJECT_STATE.md` established
**Branch:** `phase-10a-profiler-production` (worktree)
**Estimated duration:** 3–5 sessions of Claude Code implementation work (§3 + §4) executable immediately using SOS as smoke-test set. §5 acceptance gate is calendar-blocked on Anthony playing a non-SOS Arena sealed event (no candidate set today as of brief commit). Phase merges to master only after §5 completes — engineering work and acceptance test are decoupled in scheduling, not in scope.
**New files produced:** see §6

---

## §1 Context

Phase 9 (LLM Profiler Viability Test) closed 2026-05-21 at merge `42fd62d`. Outcome: **Build.** Anthony's manual edit pass on the Opus 4.6 profiler output for SOS took 20 minutes — decisively inside the <30 min Build threshold the brief committed to. Phase 10 operationalizes the per-set workflow that Phase 9 validated.

Two principles locked at Phase 9 close shape this brief:

**Three-filter architecture.** Per-set calibration runs three filters in series:
1. **LLM profiler** nominates archetype-best candidates per archetype (fast, broad, set-aware).
2. **Stage 1 `base_quality` screen** drops nominations below threshold (objective, automatic — this is the "regression to mediocre" mitigation).
3. **Human edit pass** intervenes on the edge cases that survive both filters (light, subjective, ~20 min based on Phase 9).

This preserves objective quality grounding (Stage 1 remains the floor) while accepting LLM judgment at the margins where ambiguity is genuine.

**`must_include` subjectivity philosophy.** Anthony's pool-specific `must_include` selections are one defensible opinion among several, not epistemically privileged over an LLM profiler's archetype-best nominations. The success metric is **edit-pass-time-to-ship-ready**, not recall against any single subjective baseline. Phase 9's 35.1% recall against Anthony's GT was reframed as measuring agreement, not correctness.

**Why Phase 10 splits into 10a / 10b.** Several scope items from Phase 9 §6 have hidden dependencies that block immediate execution:

- **17lands ingestion** depends on 17lands data, which does not exist at set release and accumulates over weeks. The day-3-after-release workflow has to ship without it.
- **Transfer-prior loader for Stage 3 LP coefficients** requires N≥2 calibrated sets to derive transferable deltas. With only SOS calibrated (N=1), the loader is necessarily a stub. Implementing it now creates the kind of unvalidated structural target Phase 8 D2/D3.1/D5 taught us to stop building.
- **Coarse confidence-band emission** has no Phase 10a consumer; Mode A UI is future work. Emission without consumption is a write-only field.
- **Edit-pass tooling** is premature optimization before the §5 generalization test surfaces what common edit patterns actually look like.

Phase 10a's central question is therefore narrower than the full Phase 9 §6 scope: **does the LLM-profiler-driven workflow generalize from SOS (a set frontier models know) to a non-SOS set Anthony has played sealed with?** The structural pieces required to answer that question land in 10a. The polish-and-scale items land in 10b (see `phase_10b_polish_and_scale_stub.md` and §9 below).

**The headline risk from Phase 9** (Grok-flagged, agreed by Cowork): cascading miscalibration on genuinely-novel sets. SOS-as-test-case had unavoidable training-data bias — frontier models have seen SOS decklists, discussions, and tier lists during training. Phase 10a's generalization test is the empirical answer to whether the workflow survives that bias evaporating.

---

## §2 Goal and acceptance criteria

**Goal.** Ship a production-grade LLM profiler infrastructure, a Stage 1 `base_quality` screen layered between profiler nominations and ship-ready output, low-confidence flagging discipline, and color-pair-aware prompt engineering. End-to-end validate the workflow on a non-SOS set Anthony has played sealed with.

**Pre-committed acceptance criteria** (locked at brief creation, evaluated at §5 acceptance gate):

| # | Criterion | Threshold | Rationale |
|---|---|---|---|
| A1 | Edit-pass wall-clock time on the non-SOS set | ≤ 30 min | Preserves the <30 min Build threshold from Phase 9. Allowing slippage on a less-known set dilutes the contract. |
| A2 | Archetype identification recall | ≥ 4/5 archetypes (or ≥ 80% if N≠5) correctly identified per Anthony's lived-experience archetype assignment | Phase 9 hit 5/5 on SOS post-D10 fix. Allow one miss on a less-known set. "Correctly identified" means the profiler's named archetype matches Anthony's call after natural language matching (e.g., "Reanimator" ≈ "Graveyard"). |
| A3 | Structural-prior alignment | ≥ 3/4 archetypes pass structural-prior alignment | Matches Phase 9 result (3/4 with Prismari removal as the miss). |
| A4 | Structural-prior error magnitude cap | No individual structural-prior error exceeds 3.0 on any single axis | Phase 9 Prismari removal error was 2.0. Catches the failure mode where one prior is wildly off even if the count of misses stays low. |
| A5 | Production cost ceiling | Annual API spend envelope ≤ **$500/year** at the cadence Anthony selects from the §3c table | Anthony-set at brief commit (2026-05-22). Applied to the cadence Anthony chooses in §3c; if any reasonable cadence breaches $500/year, §3d chunked-Sonnet evaluation triggers. |
| A6 | Stage 1 `base_quality` screen audit-trail integrity | Screen produces a parallel `*_screened.json` artifact with `passes_base_quality_screen: bool` per card; no profiler output is silently mutated | Audit-trail requirement. Anthony can always see what the profiler nominated independent of what survived the screen. |
| A7 | §3e color-pair removal-density prior calibration check (SOS regression) | For each of the 6 SOS anchor pools, profiler's removal-density estimate for the called archetype is within 1.0 slot of Anthony's actual deck's `removal_eq` count for ≥ 5/6 pools. Diagnostic (non-gating): deviation vs. Phase 8 LP `removal_eq` recorded for all 6 pools. **Fail:** ≥ 2 pools deviate > 1.0 slot vs. Anthony's deck. | Confirms §3e priors deliver calibrated estimates on the derivation set before §5 tests generalization on a non-SOS set. Anthony's deck is the primary anchor per project-wide calibration-authority principle. Phase 8 LP is secondary diagnostic. Distinct from A3/A4 (non-SOS generalization gates). Authority: D10a-3, 2026-05-28. |

**A7 is a pre-§5 gate, evaluated at end of §4.4.** §5 cannot run until A7 passes. A7 failure routes through one §4.4 prompt revision cycle (sharing the corrective-iteration cap); if A7 still fails after one revision, escalate to Anthony for §3e re-derivation.

**Pass condition.** All seven criteria met → 10a passes → close phase, draft Phase 10b brief. (A7 evaluated at §4.4 close; A1-A6 evaluated at §5.)

**Fail condition.** Any one of A1-A4 fails OR A6 fails (audit-trail integrity is non-negotiable). A5 failing routes through §3d/§3c before judging the phase. A7 is a pre-§5 gate — §5 acceptance evaluation cannot fire until A7 passes.

**Corrective-iteration cap.** If the §5 acceptance gate fails, route into **one** Phase 10a.1 corrective brief scoped to the specific failure mode (e.g., if the new set's UR archetype recurs the Prismari removal-density issue, the corrective brief adjusts color-pair priors only — not a generic redesign). If 10a.1 also fails, escalate to "is the LLM-profiler-driven workflow viable for this set type?" — that escalation is the Approach E fallback decision point. **The cap is hard.** No 10a.2.

---

## §3 Investigation phase (pre-build)

Investigation-first discipline (Phase 8/9 standard): §3 is mandatory observation and design before §4 prescriptive build. The §3 outputs land in `phase_10a_investigation.md` in the worktree.

### §3a — Stage 1 `base_quality` set-agnosticism audit

The three-filter architecture treats Stage 1 `base_quality` as the objective floor between profiler nomination and ship-ready output. But Stage 1's coefficients (`ALPHA_CLASS`, `ALPHA_EVASION`, `ALPHA_CA`, `ALPHA_MODAL`, `ALPHA_SINK`, `ALPHA_DEF`, `PIP_PENALTY`, `SMALL_BODY_PENALTY_WEIGHT`) were calibrated against 29 SOS anchors. The audit's job is to identify any feature that encodes SOS-specific assumptions and would inherit that bias when applied to a non-SOS set.

**Deliverable.** Table in `phase_10a_investigation.md` §3a, one row per Stage 1 feature, columns:

| Feature | Calibration source | Set-agnostic confidence (high/medium/low) | Mitigation if low |
|---|---|---|---|

Each feature gets a one-sentence rationale. For features marked low confidence, propose either (a) flag-only — annotate as a known bias to monitor in §5, or (b) re-derivation rule — describe how a new-set version of the coefficient would be computed from new-set anchors.

**Reading the result.** Anthony reviews the audit table and calls one of three outcomes: (a) proceed as planned — screen serves as the floor with documented caveats, (b) remediate — the audit becomes a blocker and §3a expands into a coefficient-redesign step before §4 progresses, or (c) rescope the screen's role — e.g., demote the screen from "objective floor" to "advisory annotation" until N≥2 calibrated sets give us empirical grounding for set-conditional coefficients. The threshold for which outcome fires is intentionally judgment-based, not numeric — the audit is qualitative and the right response depends on which features specifically land low-confidence (a low-confidence flag on a peripheral feature is very different from one on `ALPHA_CLASS`).

### §3b — Generalization-test set selection

The §5 acceptance test runs against a non-SOS set Anthony has played sealed with. Frontier-model training-data bias on any publicly released set is unavoidable; the mitigation is to choose a set where Anthony's reference deck differs enough from any "popular consensus build" that profiler leakage from training data is constrained.

**Known calendar constraint at brief commit (2026-05-22).** Anthony has only recently played SOS sealed. No non-SOS candidate exists today. Anthony will play an Arena sealed event from another set when an opportunity arises. The §5 acceptance test executes after that sealed event lands. **This is a known active constraint, not a hypothetical** — see R5.

Because the set candidate isn't named at brief commit, §3b splits into two stages:

**§3b-i — Methodology and bias-assessment template (executable now, before any non-SOS set is named).** Land in `phase_10a_investigation.md` §3b-i:
- The selection criteria for an acceptable non-SOS test set (recency from a frontier-model training cutoff perspective; Anthony's sealed event volume; reference-deck confidence; degree of expected divergence from publicly-discussed builds)
- The bias risk assessment template that §3b-ii will fill in for the specific set when it's named
- An explicit checklist Claude Code or Anthony will run through at §3b-ii time

This stage can execute alongside §3a, §3c, §3e, §3f and the §4 implementation work without waiting for the calendar event.

**§3b-ii — Specific set selection and bias risk assessment (executes after Anthony's non-SOS sealed event).** Land in `phase_10a_investigation.md` §3b-ii:
- Set code and release date
- Anthony's sealed event history with the set (number of pools played, deck records)
- Anthony's reference deck for one pool (the calibration anchor for §5)
- Filled-in bias risk assessment per the §3b-i template

**Constraint.** §3b-ii completes BEFORE the profiler runs on the set in §5. Picking the set or characterizing the bias after seeing profiler output would introduce selection bias.

**Phase progression while §3b-ii is pending.** §3a, §3c, §3d (if triggered), §3e, §3f, and all of §4 (§4.1-§4.4) can execute using SOS as the smoke-test set per the per-subsection validator gates. §5 is the only blocked step. 10a's wall-clock completion is calendar-dependent on the non-SOS sealed event, but Claude Code's engineering work is not blocked from making progress.

### §3c — Opus production cost and cadence estimate

Phase 9 measured ~28 minutes Opus runtime for the SOS 220-card profiler run. §3c extrapolates that into a production cost envelope under several cadence scenarios.

**Deliverable.** Table in `phase_10a_investigation.md` §3c:

| Cadence scenario | Runs per year | Per-run cost estimate | Annual envelope | Latency to ship |
|---|---|---|---|---|
| One profile per Standard set release (4 sets/yr) | 4 | $? | $? | ~28 min |
| Above + one post-edit re-profile per set | 8 | $? | $? | ~28 min |
| Above + per-major-patch refresh (assume 2/set) | 16 | $? | $? | ~28 min |
| On-demand only (manual trigger, no schedule) | ad hoc | $? | $? variable | ~28 min |

**Per-run cost estimate methodology.** Use Phase 9 Opus run token counts from the API receipts in `phase_9_profiler_outputs/` if available, or re-derive from input size (Scryfall JSON for set) + expected output size (estimate from Phase 9 SOS output). Apply current Opus 4.6 pricing. Show the calculation, not just the number.

**Output.** Anthony reviews the table, picks a ceiling value, and fills it into A5 above. If the ceiling is breached by any operational scenario Anthony wants to support, §3d triggers.

### §3d — Chunked Sonnet evaluation (contingent on §3c)

**Triggers only if** §3c estimate at Anthony's intended cadence exceeds the A5 ceiling.

**Question.** Can Sonnet 4.6 emit a 220-card profile across 5 chunked calls of ~50 cards each (instead of timing out trying to emit all 220 in one shot, which was D9's failure mode)? Cost would be lower per token; latency higher due to multiple round trips; complexity higher due to chunking and stitching.

**Deliverable if triggered.** `phase_10a_investigation.md` §3d:
- One small-scale test: chunked Sonnet run on SOS (we have the Phase 9 Opus output as ground truth)
- Compare chunked Sonnet vs single-shot Opus on: accuracy (vs Phase 9 results), per-run cost, total latency, error rate (chunk boundary issues like duplicate cards, missing archetypes spread across chunks, etc.)
- Recommendation: stay on Opus, or switch production runtime to chunked Sonnet

**Bounded effort.** Half a day of Claude Code work. If chunked Sonnet doesn't show ≥40% cost reduction with acceptable accuracy retention, abandon and stay on Opus. Don't iterate further in 10a.

### §3e — Color-pair removal-density priors

Phase 9 Prismari removal error 2.0 is the concrete failure mode we're prompt-engineering against in 10a. The profiler over-estimated removal needs for the UR archetype; UR is historically removal-light because Prismari's threat pressure is high and UR has historically slim removal options at common/uncommon.

**Deliverable.** `phase_10a_investigation.md` §3e contains a color-pair removal-density prior table drawn from generic sealed-format domain knowledge (NOT SOS-specific — the priors should generalize):

| Color pair | Typical removal slot count (sealed) | Rationale |
|---|---|---|
| WU | medium | White provides exile removal; blue provides bounce. |
| WB | high | Black removal + white removal stack. |
| WR | medium-high | Red burn + white exile. |
| WG | medium | Limited removal access; relies on combat math. |
| UB | high | Black removal + counterspells/bounce. |
| UR | low | Historically thin removal in both colors; pressure-based archetypes. |
| UG | low-medium | Both colors light on direct removal; relies on tempo and counters. |
| BR | high | Strongest combined removal in sealed. |
| BG | medium-high | Black removal + green creatures; G doesn't add removal but pressure helps. |
| RG | medium | Red burn; green doesn't add removal. |

This becomes prompt-template content in §4.4. Grok consult optional here — color-pair removal-density priors are exactly the kind of sealed-MTG domain question Grok is strongest on. Recommend Grok pings to confirm the table before §4.4 lands.

**Set-agnosticism note.** These are baseline priors. Some sets push specific color pairs harder than the baseline (a set with strong blue removal cards moves UR to medium). The prompt template should ask the profiler to start from these priors and adjust based on observed card text in the input Scryfall data.

### §3f — Profiler infrastructure design

"Production-grade" disambiguates as four concrete properties:

1. **Programmatic invocation.** A Python script (e.g., `profiler/run_profiler.py`) takes a set code as input, loads the set's Scryfall JSON via existing `stage1_card_loader.py` machinery, constructs the prompt from the §4.4 template, calls the Anthropic API, and writes structured output. No manual console paste.
2. **Schema-validated output.** The script validates profiler JSON output against the locked schema (close to `stage3_anchor_pools.json` schema 1.2, with profiler-specific extensions for `confidence` band and `low_confidence_flags`). Validation failures retry once, then surface as errors. Schema source-of-truth: `profiler/schema/profiler_output_v1.json` (new).
3. **Retry and error handling.** Two retries on transient API errors with exponential backoff. Hard fail with audit-log entry after that. Token-cost logging per run.
4. **Versioned + cached + reproducible.** Each run gets a content-addressed cache key (hash of prompt + Scryfall set data + model version). Re-running with identical inputs reads from cache. Versioning: prompt template version + schema version + model version recorded in output JSON for audit trail.

**Deliverable.** `phase_10a_investigation.md` §3f sketches the module structure (file layout, function signatures, dependency on `stage1_card_loader.py` for Scryfall ingest). No code in §3f — that's §4.1. But the design must be locked before §4.1 starts so we don't reinvent during implementation.

---

## §4 Implementation chunks

§4 builds the production code with §3 findings baked in. Each subsection is roughly one Claude Code session.

### §4.1 — Production profiler infrastructure

Build the four properties from §3f. Files:

- `profiler/__init__.py`
- `profiler/run_profiler.py` (entry point)
- `profiler/prompt_builder.py` (composes the prompt from template + Scryfall data)
- `profiler/schema/profiler_output_v1.json` (JSON schema definition)
- `profiler/validate.py` (schema validator + retry shim)
- `profiler/cache.py` (content-addressed cache layer)

Existing `stage1_card_loader.py` should be reused for Scryfall ingest — DO NOT duplicate ingest logic. If Stage 1 loader needs extension for profiler use, surface the extension as a separate change with its own validator gate.

**Validator gate at end of §4.1.** Claim: running `python -m profiler.run_profiler --set SOS --model claude-opus-4-6` reproduces Phase 9's Opus output (modulo timestamp + temperature noise) and validates against the locked schema. Smoke test only; full §5 acceptance test runs against the non-SOS set later.

### §4.2 — Stage 1 `base_quality` screen as objective floor

Layer between profiler output and ship-ready. Files:

- `profiler/screen.py` — takes profiler JSON output + Stage 1 `base_quality` scores (computed via existing `card_quality_scorer.py`) and produces a parallel `*_screened.json` artifact.
- Each card in the screened output carries `passes_base_quality_screen: bool` + `base_quality_score: float`. No profiler nomination is silently dropped; cards below threshold are annotated, and the edit-pass workflow decides whether to override.

**Threshold.** Default `base_quality` threshold for the screen is **0.60** (placeholder pending §3a audit; if audit lands "low set-agnostic confidence" for multiple features, threshold may need set-conditional behavior). Anthony confirms or adjusts at §3a close.

**Override path.** The screen does not modify profiler output. Override happens during human edit pass — the editor sees the annotation and decides. The screen's contract is "objective floor + audit trail," not "automatic gatekeeper."

**Validator gate at end of §4.2.** Claim: running screen on SOS profiler output produces `*_screened.json` matching expected schema, with documented `passes_base_quality_screen` distribution. Spot-check: any card flagged `False` is genuinely below the threshold (verify against `card_quality_scorer.py` output).

### §4.3 — Low-confidence flagging discipline

The profiler output schema already includes `low_confidence_flags` (carried forward from Phase 9 §3a). §4.3 enforces that the flagging fires on at least the following triggers during a real profiler run:

- Cards the profiler tiers but explicitly notes ambiguity for in the `notes` field
- Archetypes where the profiler's structural-prior confidence is `low` per its own self-assessment
- Cards the profiler flags as `is_pseudo_removal: True` but where the rationale is non-obvious (BG-style)
- Cards the profiler flags as multi-archetype-affinity (Tier-S in A, Tier-A in B, etc.) — these are the cross-archetype-bridge cases that produced Phase 9's Silverquill over-firing concern

**Implementation.** Prompt template (§4.4) instructs the model to emit `low_confidence_flags` per these triggers. `profiler/validate.py` (§4.1) checks the flag count is non-zero for any reasonable set — a 220-card profile with zero flags is suspicious and the validator emits a warning.

**Edit-pass coupling.** Low-confidence flags are the natural inputs to the human edit pass. The §5 acceptance test measures edit-pass time, and the flag list directs the editor's attention. This is the band consumer in 10a (instead of a separate confidence-band UI which is parked to 10b).

**Validator gate at end of §4.3.** Claim: running profiler on SOS reproduces a `low_confidence_flags` list with non-zero count covering the four trigger categories above.

### §4.4 — Set-feature-based prompt engineering

Evolve the Phase 9 `phase_9_profiler_prompt.md` into `profiler/prompts/profiler_prompt_v2.md`. Changes:

- Embed the §3e color-pair removal-density prior table directly in the prompt
- Add an explicit instruction to the model: "Start from these priors and adjust based on the cards you observe in the input Scryfall data. If observed removal density in a color pair differs from the baseline prior by more than 1.0 slot, emit a `low_confidence_flag` for the structural prior on that archetype."
- Retain Phase 9's few-shot examples (Witherbloom Lifegain, Lorehold Flashback, Prismari Opus)
- Add a few-shot example for the cross-archetype bridge case that produced Phase 9's Silverquill over-firing concern
- Tighten JSON-only output instruction; reject prose preamble

**Validator gate at end of §4.4.** Claim: re-running profiler on SOS with v2 prompt produces a structural prior for Prismari with removal-density error ≤ 1.0 (vs Phase 9's 2.0). This is the SOS-controlled improvement test; the real generalization test is §5.

---

## §5 Integration and acceptance test on non-SOS set

End-to-end test of the workflow on the set selected in §3b.

**Procedure** (in order):

1. Run `profiler/run_profiler.py --set <CODE> --model claude-opus-4-6` against the §3b selected set.
2. Run `profiler/screen.py` to produce the screened artifact.
3. Anthony performs the human edit pass on the screened output. Time the wall-clock pass.
4. Anthony confirms the edit-pass output is ship-ready (or documents what would prevent it from being ship-ready).
5. Compare results against the six acceptance criteria in §2.

**Acceptance evaluation.**

| Criterion | Measurement |
|---|---|
| A1 Edit-pass time | Wall-clock per Anthony's timestamps, recorded in `phase_10a_investigation.md` §5 |
| A2 Archetype ID | Anthony compares profiler-named archetypes against his lived-experience archetypes for the set; semantic-match acceptable |
| A3 Structural-prior alignment | Compute removal-density / curve-target / density deltas vs Anthony's reference-deck structure for one pool; count archetypes within tolerance |
| A4 Error magnitude cap | Max absolute structural-prior error across all archetypes; verify ≤ 3.0 |
| A5 Cost ceiling | Sum API spend for the §5 run + §4 smoke tests; verify ≤ A5 ceiling at expected cadence |
| A6 Audit-trail integrity | Verify `*_screened.json` exists, contains per-card `passes_base_quality_screen` annotation, and no profiler output was mutated |

**Note on A7.** A7 is evaluated at end of §4.4 (before §5), not here. See §4.4 validator gate. Record A7 result in `phase_10a_decisions.md` and `phase_10a_report.md` §A7 for audit trail.

**Fail-routing.** As described in §2: one corrective iteration max via Phase 10a.1 corrective brief.

**Validator gate at end of §5.** Claim: each of A1-A6 is evaluated with numeric evidence in `phase_10a_report.md`. Overall verdict: PASS / FAIL / FAIL-with-corrective-route.

---

## §6 Files touched / produced

**New files (in worktree, merge to master at phase close):**

- `profiler/__init__.py`
- `profiler/run_profiler.py`
- `profiler/prompt_builder.py`
- `profiler/screen.py`
- `profiler/validate.py`
- `profiler/cache.py`
- `profiler/schema/profiler_output_v1.json`
- `profiler/prompts/profiler_prompt_v2.md`
- `phase_10a_investigation.md` — §3a–§3f write-ups; §5 measurements
- `phase_10a_decisions.md` — D10a-N entries during execution
- `phase_10a_report.md` — final §5 acceptance evaluation + validator-readable summary
- `phase_10a_profiler_outputs/<set>_<model>_<timestamp>.json` — raw profiler outputs for SOS smoke tests + non-SOS acceptance test
- `phase_10a_profiler_outputs/<set>_<model>_<timestamp>_screened.json` — parallel screened artifacts

**Possibly modified (only if §3a audit requires; surface as separate change with own validator):**

- `card_quality_scorer.py` — if Stage 1 features need set-conditional behavior
- `stage1_card_loader.py` — if profiler ingest needs different access patterns

**Modified post-merge (Cowork edits, not in worktree):**

- `PROJECT_STATE.md` — in-flight, recent decisions, parked items
- `SKILL.md` — Per-Set Calibration Workflow section update + Stage 1 section if `base_quality` screen lands

**No changes to:** `stage2_archetype_selector.py`, `stage3_lp.py`, `stage3_validate.py`, `stage3_anchor_pools.json`, `oracle_app.py`. Stage 2 Silverquill over-firing fix and Stage 3 `role_coverage_bonus` are explicitly out of scope (see §9).

---

## §7 Decision log (locked at brief creation, 2026-05-22)

Decisions made between Anthony and Cowork (Chat-role) during scope-structure proposal and brief drafting:

- **Phase 10 splits into 10a / 10b.** 10a handles structural infrastructure + generalization validation; 10b handles polish and scale. 10b stub committed alongside this brief.
- **Acceptance criteria pre-committed and numeric** (§2 table). Hard cap of one corrective iteration via Phase 10a.1 brief before escalating to workflow-viability question (Approach E fallback decision point).
- **Stage 1 `base_quality` screen integration shape: parallel `*_screened.json` artifact.** Per-card `passes_base_quality_screen: bool` annotation. Screen does not mutate profiler output. Override happens at human edit pass.
- **Generalization-test set selection split into §3b-i (methodology, executable now) and §3b-ii (specific set + bias assessment, executes after Anthony's non-SOS Arena sealed event).** No candidate set exists today (Anthony only recently played SOS); §5 acceptance test is calendar-blocked but §3 + §4 engineering work proceeds against SOS as the smoke-test set.
- **A5 production cost ceiling: $500/year** at the cadence Anthony selects from the §3c table. Set at brief commit. If §3c estimate exceeds $500/year at any reasonable cadence, §3d chunked-Sonnet evaluation triggers with a 40% cost-reduction threshold.
- **§3a Stage 1 set-agnosticism audit reading is judgment-based**, not numeric. Anthony reviews the audit table and calls proceed / remediate / rescope based on which specific features land low-confidence — a low-confidence flag on `ALPHA_CLASS` is structurally different from one on a peripheral feature.
- **17lands ingestion, transfer-prior loader, coarse confidence-band emission, edit-pass tooling: all deferred to Phase 10b.** Reasoning in §9 and `phase_10b_polish_and_scale_stub.md`.
- **Production cost ceiling (A5): Anthony fills in post §3c.** Cowork drafts the cadence-scenario table; Anthony picks the ceiling.
- **Chunked Sonnet evaluation (§3d): contingent on §3c.** Triggers only if Opus cost at Anthony's intended cadence breaches A5 ceiling. Bounded to half a day of work.
- **Low-confidence flags serve as the in-phase consumer for confidence signal.** Coarse confidence-band emission deferred to 10b alongside the Mode A consumer.
- **Stage 1 `base_quality` set-agnosticism audit (§3a) is mandatory pre-build.** If audit lands 3+ features at low set-agnostic confidence, §3a expands into a remediation step and §4 is gated on its outcome.
- **Structural ceiling tolerance carries forward from Phase 8 D3.1-A pattern.** Profiler structural priors that turn out infeasible for a real pool (e.g., removal-density target exceeds physical card count in pool) auto-rescope to the achievable maximum with a flag. The behavior lives in Stage 3 LP (post-Phase 8); 10a does not modify it but is aware its outputs feed into a downstream system with this behavior.

---

## §8 Validator claims (specific, bounded)

Invoke `oracle-validator` subagent (Opus 4.6, read-only) after §3, §4, and §5 complete. Validator gates §4.1, §4.2, §4.3, §4.4 individually per the per-subsection validator gates above. The full-phase claims below are evaluated at §5 close.

**Claim 1 (REQUIRED).** `phase_10a_investigation.md` exists and contains §3a-§3f deliverables: Stage 1 set-agnosticism audit table, generalization-test set selection + bias risk assessment, Opus cost/cadence table with numeric estimates, color-pair removal-density prior table, profiler infrastructure design sketch, and (if triggered) chunked Sonnet evaluation results.

**Claim 2 (REQUIRED).** `profiler/` package exists with all files listed in §6. Running `python -m profiler.run_profiler --set SOS --model claude-opus-4-6` succeeds, validates against `profiler/schema/profiler_output_v1.json`, and produces output that reproduces Phase 9 SOS results within tolerance: (a) all 5 archetypes correctly identified post-D10 alias resolution, (b) card-tier agreement ≥ 90% against Phase 9 Opus output for the same cards, (c) structural-prior values per archetype within ±1.0 of Phase 9 values for non-Prismari archetypes (Prismari is the §4.4 improvement target, evaluated under Claim 4).

**Claim 3 (REQUIRED).** Running `profiler/screen.py` on the SOS profiler output produces a parallel `*_screened.json` artifact with per-card `passes_base_quality_screen` annotation. Profiler output JSON is unmutated (byte-equivalent before and after screen invocation).

**Claim 4 (REQUIRED).** Profiler output for SOS under v2 prompt includes `low_confidence_flags` entries covering at least three of the four trigger categories in §4.3. SOS Prismari removal-density error is ≤ 1.0 (improvement over Phase 9's 2.0).

**Claim 5 (REQUIRED).** `phase_10a_report.md` exists and evaluates each acceptance criterion A1-A7 with numeric evidence (A7 evaluated at §4.4 close; A1-A6 evaluated at §5). Overall verdict is explicit: PASS / FAIL / FAIL-with-corrective-route. The non-SOS set used for §5 is named.

**Claim 6 (REQUIRED, expected trivial).** No changes to `stage2_archetype_selector.py`, `stage3_lp.py`, `stage3_validate.py`, `stage3_anchor_pools.json`, or `oracle_app.py` (modulo files explicitly named in §6 as possibly modified, which require their own change-justification entries in `phase_10a_decisions.md`).

**Phase passes if Claims 1-6 PASS AND §5 acceptance gate is PASS.**

If §5 is FAIL-with-corrective-route: phase does NOT close. Phase 10a.1 brief is drafted, executed, and re-validated. If 10a.1 also fails: phase closes as FAIL and escalates to workflow-viability discussion per §2 corrective-iteration cap.

---

## §9 Out of scope

Explicit non-goals for Phase 10a. Most items below have separate parking in `phase_10b_polish_and_scale_stub.md`.

- **17lands ingestion for Stage 1 `base_quality` priors.** Phase 10b. Reason: data doesn't exist at set release; accumulates over weeks; day-3 workflow ships without it.
- **Transfer-prior loader for Stage 3 LP coefficients (Approach G).** Phase 10b. Reason: requires N≥2 calibrated sets; SOS is N=1.
- **Coarse confidence-band emission and downstream consumer.** Phase 10b (paired with Mode A UI). Phase 10a uses `low_confidence_flags` as the in-phase consumer.
- **Edit-pass tooling (CLI / GUI).** Phase 10b. Reason: ethnography of common edit patterns happens during §5; tooling designed after that.
- **Mode A orchestrator design.** Future phase. Depends on 10a + 10b complete.
- **Stage 2 Silverquill over-firing fix.** Separate ~1 session brief; queued; may be partially addressed by profiler-driven archetype assignment but not a 10a deliverable.
- **`role_coverage_bonus` implementation (Stage 3 v1.1).** Separate brief; queued; independent of 10.
- **Friend-group structured feedback collection process.** Per PROJECT_STATE.md, friends are a project-wide review board, not a per-release validation channel. Loop in informally on §5 results if convenient.
- **Vision doc authoring.** Deferred per PROJECT_STATE.md outstanding artifacts.
- **Re-litigating Phase 9 locked decisions.** Profiler output format, Opus baseline, coarse confidence bands, day-3 70% target, friend-group role, etc. — all locked. New information can re-open them via `phase_10a_decisions.md`, not silent drift.

If anything in this list surfaces as blocking during execution, write the blocker into `phase_10a_decisions.md` and escalate — do not silently expand scope.

---

## §10 Risks

**R1. Cascading miscalibration on a genuinely-novel set.** The headline risk Phase 9 surfaced and Phase 10a is designed to test. Mitigation: §5 acceptance test against a non-SOS set (§3b selection), with the A4 error-magnitude cap catching the failure mode where one structural prior is wildly off. If R1 materializes, corrective-iteration cap routes us cleanly into the workflow-viability discussion.

**R2. Stage 1 `base_quality` set-agnostic assumption may be wrong.** §3a audit mitigates by surfacing low-confidence features before they cause silent screen errors. If 3+ features land low-confidence, the audit blocks §4 progression until remediation is designed. Worst case: the screen's "objective floor" framing turns out incorrect and we redesign the three-filter architecture in a future phase. Acceptable cost — the failure mode is visible.

**R3. Generalization-test set selection bias.** Frontier models have training-data exposure on all publicly released sets. §3b's bias risk assessment documents the residual leakage so §5 results are interpreted with the right epistemic weight. The truly clean test (set the model has never seen) is not achievable for public sets; we accept the bias and document.

**R4. Opus cost envelope breaches A5 ceiling.** §3c estimate + Anthony's ceiling decision drive this. If breached, §3d chunked-Sonnet evaluation runs with bounded effort. If chunked Sonnet doesn't recover, A5 fails and we either (a) accept the cost, (b) reduce the cadence, or (c) explore non-Opus alternatives in 10b. All three are escalation paths, not silent failures.

**R5. §3b generalization-test set selection is calendar-blocked at brief commit.** Confirmed active constraint, not hypothetical: Anthony has only recently played SOS and no non-SOS candidate exists today. The §3b-i / §3b-ii split lets engineering work proceed; the §5 acceptance test sits behind Anthony's next non-SOS Arena sealed event. Mitigation: §4 implementation work proceeds in parallel using SOS as the smoke-test set; 10a closes (with merge to master) only after §5 completes; phase wall-clock duration is therefore calendar-bounded by Anthony's Arena sealed event opportunity, not by engineering throughput. If the wait stretches beyond a reasonable window, Anthony surfaces a decision on the relative priority of 10a vs other queued work (Stage 2 Silverquill fix, `role_coverage_bonus`, Mode A orchestrator design) and may reorder rather than block on the calendar.

**R6. Prompt-engineering for Prismari-style removal-density doesn't transfer.** §4.4 builds set-agnostic color-pair priors, but the underlying domain knowledge is sealed-format generalization, not formal. The §5 generalization test surfaces whether color-pair priors hold outside SOS. If they don't, the corrective iteration likely re-derives priors with broader domain input (possible Grok consult).

**R7. Corrective-iteration cap exhausted.** If 10a fails AND 10a.1 fails, we escalate to the workflow-viability question. This is the Approach E fallback decision point. Risk is real but the cap is the correct discipline — we don't want indefinite iteration. Mitigation: Phase 9-style decision-gate framing in the workflow-viability escalation if it comes to it.

**R8. Phase 10a sessions blow past the 3-5 session estimate.** Phase 9 was 2-3 sessions estimated; the actual investigation surfaced D9/D10 within scope. If 10a sessions exceed the estimate substantially, that's signal that the per-set workflow's underlying engineering cost is higher than scalability triangulation modeled. Mitigation: surface session-count drift via `phase_10a_decisions.md` and reassess scope mid-phase if needed.

---

## §11 Worktree / merge workflow

- Worktree created from PowerShell (not Cowork): `git worktree add ..\the-oracle-mtg-phase-10a -b phase-10a-profiler-production master`
- All Phase 10a work in the worktree.
- **Direct Claude Code to the worktree path explicitly** in the kickoff prompt — Phase 8/9 lesson reinforces this.
- Commits may land directly on `phase-10a-profiler-production` branch (Phase 9 pattern; D9 decision-log entry covers the rationale).
- Validator subagent invoked at each §4 subsection close and at §5 close. Use `.claude/agents/oracle-validator.md` config; Opus 4.6.
- Merge to master via `--no-ff` after Claims 1-6 PASS and §5 acceptance gate PASS.
- Push to origin after merge.
- **Never run git from Cowork.** Cowork edits files; Claude Code (or Anthony from PowerShell) commits.
- Worktree cleanup deferred to convenience (`git worktree remove`).

---

## §12 Post-phase actions

**If PASS:** Update `PROJECT_STATE.md` with 10a closure (merge hash, decisions, parked items shift). Update `SKILL.md` Per-Set Calibration Workflow section with production profiler infrastructure summary, screen integration, and the validated workflow shape. Draft Phase 10b brief from the stub. Loop in friends informally on §5 results.

**If FAIL with corrective route:** Draft Phase 10a.1 corrective brief scoped narrowly to the failed criterion. Re-execute. If 10a.1 passes, treat as 10a PASS and follow the PASS path above.

**If FAIL after 10a.1 (corrective cap exhausted):** Escalate to workflow-viability discussion. Update `PROJECT_STATE.md` with the escalation. Cowork drafts a strategic-decision brief comparing (a) continue iterating on LLM-profiler approach with broader scope changes, (b) pivot to Approach E narrower-scope product, (c) other paths Anthony surfaces. Grok consult appropriate here per the framework-level-question trigger. Anthony tiebreaks per Rule 4.

In all paths: `phase_10a_decisions.md` carries the audit trail of decisions made during execution. Validator-readable.

---

**End of brief.**
