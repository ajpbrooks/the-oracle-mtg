# Phase 9 — LLM Profiler Viability Test (Per-Set Workflow Investigation)

**Created:** 2026-05-21
**Status:** Draft, awaiting Anthony review before kickoff
**Phase type:** Strategic investigation (NOT a build phase)
**Model recommendation:** Sonnet 4.6 (extended thinking) for orchestration; multiple frontier models tested as profiler candidates (see §4)
**Prerequisite phases:** Phase 8 complete (merge `57b011f`); AI tool governance + `PROJECT_STATE.md` established
**Branch:** `phase-9-llm-profiler-viability` (worktree)
**Estimated duration:** 2–3 sessions
**New files produced:** `phase_9_investigation.md`, `phase_9_profiler_outputs/` (raw model outputs), `phase_9_comparison_report.md`, `phase_9_decisions.md`, `phase_9_report.md`

---

## §1 Context

Phase 8 closed Stage 3 LP coefficient calibration for SOS. Total calibration arc across Phases 1-8 took multiple weeks of intensive work. Anthony surfaced a viability concern at the tail end of Phase 8: at the current per-set calibration pace, no new MTG set could be supported within its commercially relevant window (4-6 weeks post-release).

The post-Phase 8 scalability triangulation (Cowork + Grok + Anthony) identified a hybrid approach as the best path forward:

- **LLM set profiler** as centerpiece — input Scryfall data, output archetype assignments + card tiers + structural priors + must_include candidates
- **17lands win-rate priors** (community data) — feed Stage 1 `base_quality` after day 5-7
- **Transfer priors from SOS** (Approach G) — Stage 3 LP coefficients carry over with deltas only for mechanically adjacent sets
- **Ship-early refine-later** with coarse confidence bands

Anthony's strategic direction confirmed (2026-05-21):
- Target: day-3 70% primary, day-1 stretch
- Validation: personal use first, then 3-4 MTG-experienced friends as project-wide review (NOT per-release validation)
- LLM-driven set profiling is the central commitment (Approach E narrower-scope is fallback only)
- Direct schema emission + human edit pass
- Auto-rescope with flag for structural ceilings
- Coarse confidence bands (low/medium/high)

**The headline risk** (per Grok, agreed by Cowork): cascading miscalibration from day-1 LLM tagger drift. If the profiler mis-tags 15-20% of cards (plausible for sets with novel mechanics), the entire downstream pipeline inherits bad density targets and bad must_include lists.

**This phase is the investigation that tests whether the LLM profiler can actually do the job before we commit to building the production infrastructure.**

---

## §2 Goal

Empirically test the LLM set profiler approach against **SOS-as-known-good** as a controlled experiment. Produce a build-or-not decision with empirical basis for Phase 10+.

**Specifically answer:**

1. **Accuracy.** How close does an LLM profiler's output get to The Oracle's manually-built SOS calibration (archetype assignments, card tiers, must_include lists, structural priors, removal classifications)?
2. **Edit cost.** How long does the human edit pass actually take? (Grok claimed 5-30 minutes; Anthony's Phase 8 took hours per axis.)
3. **Failure modes.** Where does the profiler cluster errors? Subtle synergies? Mechanic-novel cards? Cross-archetype bridges (the Silverquill over-firing pattern)?
4. **Model selection.** Which frontier model performs best? (Claude Sonnet 4.6 vs Opus 4.6 vs Grok vs Gemini 2.5, etc.)
5. **Decision gate.** Do the results justify building Phase 10's production infrastructure, or do we need to iterate on the profiler approach, or pivot to a narrower scope?

**This is a coefficient-free, build-light phase.** No new production code shipped. The output is an empirical assessment that informs Phase 10.

---

## §3 Investigation phase (the bulk of this brief)

### §3a — Define the profiler input/output schema

Before any model is queried, lock the schemas.

**Profiler input:** Scryfall JSON for SOS (already in repo via `stage1_card_loader.py`). Include all cards in the set; exclude basics, tokens, and double-faced backsides per existing project convention.

**Profiler output (per-card and per-archetype):**

```json
{
  "set_code": "SOS",
  "model": "<model_id_and_version>",
  "generated_at": "<timestamp>",
  "archetypes": [
    {
      "name": "<canonical_name>",
      "colors": "<color_pair>",
      "mechanic_summary": "<short prose>",
      "anchor_cards": ["<card_name>", ...],
      "expected_structural": {
        "min_archetype_density": <float 0-1>,
        "min_removal_count": <float>,
        "curve_target": {"1": <int>, "2": <int>, ...}
      },
      "confidence": "low|medium|high"
    },
    ...
  ],
  "card_assignments": [
    {
      "name": "<card_name>",
      "archetype_affinities": [
        {"archetype": "<archetype_name>", "tier": "S|A|B|C|noise"}
      ],
      "is_removal": <bool>,
      "is_pseudo_removal": <bool>,
      "is_must_include_candidate_for": ["<archetype_name>", ...],
      "notes": "<short prose flagging unusual cases>"
    },
    ...
  ],
  "low_confidence_flags": [
    {"item": "<card_name_or_archetype>", "reason": "<why low confidence>"}
  ]
}
```

The schema is deliberately close to `stage3_anchor_pools.json` schema 1.2 so direct emission (Anthony's #6 choice) is straightforward. Where it diverges, document the conversion in `phase_9_investigation.md`.

**Schema decisions to lock during §3a:**
- Should `archetype_affinities` allow multi-archetype assignment (Tier-S in archetype A, Tier-B in archetype B)? Probably yes — many cards bridge.
- Should `is_must_include_candidate_for` be the profiler's call or always require human pass? Profiler proposes; human approves. Treat as candidates, not decisions.
- Should `expected_structural.curve_target` reuse The Oracle's existing bell curve, or let the profiler propose alternatives? Profiler proposes; human reconciles. (Phase 8 D5-B taught us curve targets aren't sacred.)

### §3b — Build the profiler prompt

Write a careful prompt that instructs the model to:
- Identify archetypes by analyzing color pairs + mechanic patterns + payoff/enabler structure
- Tier each card S/A/B/C/noise per archetype affinity
- Surface anchor cards (the ones that define each archetype)
- Estimate structural priors per archetype
- Flag low-confidence cases explicitly
- Output strict JSON in the §3a schema

**Few-shot examples are mandatory.** Use 2-3 SOS archetypes Anthony has full calibration data on (e.g., Witherbloom Lifegain, Lorehold Flashback, Prismari Opus) as worked examples in the prompt — show the model what good output looks like.

**Cross-archetype bridge handling.** The prompt must explicitly address the Silverquill over-firing pattern: cards with payoff-adjacent text that AREN'T archetype enablers should be tiered carefully. Show this in a few-shot example if possible.

**Output format strictness.** JSON only, no prose preamble. Use schema validation post-hoc to catch malformed output.

Save the finalized prompt as `phase_9_profiler_prompt.md` in the worktree.

### §3c — Run the profiler against SOS

Execute the profiler on SOS Scryfall data using three frontier models:

- **Claude Sonnet 4.6** (extended thinking)
- **Claude Opus 4.6** (extended thinking)
- **Grok** (current version) — Anthony runs this manually via x.com paste workflow

Gemini and GPT are explicitly excluded — the horsepower between Claude and Grok is sufficient for Phase 9, and reducing the model count cuts edit-pass time (a known cost concern).

Save raw outputs to `phase_9_profiler_outputs/<model_id>_sos_<timestamp>.json`.

**Critical:** the model running the profiler does NOT have access to The Oracle's prior SOS calibration. This is a blind test. Use a clean session with only the Scryfall data + the prompt.

### §3d — Build the comparison harness

Write a comparison tool (Python script) that takes:
- The profiler's output for SOS
- The Oracle's actual SOS calibration (`stage3_anchor_pools.json` + the archetype taggers in `stage2_archetype_selector.py` + Anthony's manual archetype confirmations)

And produces a comparison report covering:

**Archetype-level accuracy:**
- Did the profiler identify the 5 SOS archetypes correctly? (Names may vary; semantic match counts.)
- Did it identify the correct color pairs?
- Did it identify the correct mechanical themes?

**Card-tier accuracy:**
- For each card in SOS, compare profiler's tier assignment against The Oracle's actual tagging.
- Confusion matrix: how often does profiler assign S when ground truth says A, etc.?
- Per-archetype hit rate.

**must_include candidate accuracy:**
- Of the cards the profiler flagged as must_include candidates per archetype, how many overlap with Anthony's actual must_include lists (Phase 6.5 data)?
- False positives (profiler says must_include, Anthony didn't): how many, what kind?
- False negatives (Anthony's must_include, profiler missed): how many, what kind?

**Structural prior accuracy:**
- Compare profiler's estimated structural priors (density, removal count, curve) to The Oracle's final per-pool values from Phase 8.

**Cross-archetype bridge handling:**
- Did the profiler over-fire archetype assignments on flashy-text cards (the Silverquill pattern)?

Output: `phase_9_comparison_report.md` with per-model accuracy breakdowns and a side-by-side ranking.

### §3e — Time the human edit pass

For each model's output, Anthony performs a manual edit pass to convert the profiler's output into something Oracle-ready. Time the pass per model.

**What "edit pass" includes:**
- Fix archetype names to match Oracle conventions
- Correct mis-tiered cards
- Add missing must_include candidates
- Remove false-positive must_include candidates
- Adjust structural priors to plausible values
- Resolve low-confidence flags

**What it does NOT include:**
- Re-running Stage 1/2/3 calibration scans (that's Phase 10+ if we build)
- Generating personal anchor decks (separate, longer-tail work)

Record the wall-clock time per model in `phase_9_investigation.md`. **Targets:**
- < 30 min: Grok's claim validated; build phase 10 with confidence
- 30 min – 2 hr: build phase 10 but expect heavier edit-pass discipline
- 2 hr – 8 hr: marginal; iterate on profiler prompt before committing to build
- > 8 hr: profiler approach insufficient; pivot to Approach E or rethink

### §3f — Document failure modes

For each model, categorize the errors found in §3d and §3e:
- Subtle synergies missed (e.g., Lifegain payoffs that don't say "lifegain")
- Cross-archetype bridges over-fired
- Anchor cards missed
- Mechanic-novel cards (any in SOS? probably less; will matter more for next set)
- Tier confusion (S vs A is fine; S vs C is concerning)
- Structural prior accuracy

Cluster failures by category. This output drives §5 decision gate.

---

## §4 Decision gate (output of Phase 9)

After §3a-§3f complete, write `phase_9_report.md` containing:

1. Per-model accuracy summary table
2. Per-model edit-pass time
3. Failure mode clustering
4. **Recommendation: build, iterate, or pivot**

**Build (Phase 10):** if best-performing model achieves:
- Archetype identification: 4/5 SOS archetypes correctly identified (or 5/5 with minor naming variants)
- Card-tier accuracy: ≥70% of S/A tier cards correctly placed in correct archetype
- must_include candidate accuracy: ≥60% recall of Anthony's actual must_include lists
- Edit-pass time: < 2 hours
- Failure modes are addressable via prompt engineering, not fundamental model limitations

**Iterate (Phase 9.x):** if accuracy is close but specific failure modes suggest prompt-engineering improvements would close the gap. Spend one more session refining the prompt + re-running.

**Pivot (Approach E narrower scope):** if all tested models cluster well below thresholds AND iteration doesn't show a path. Phase 9 closes with a documented pivot to Approach E. Oracle becomes a tool for use cases where slow calibration is acceptable (post-rotation analysis, retrospectives, etc.).

**Anthony makes the call** per AI Tool Governance Rule 4. Cowork triangulates; Grok consult optional for second-opinion on the decision; Anthony tiebreaks.

**Friend-group review at decision gate (best-effort, non-blocking).** Once `phase_9_report.md` is drafted, share the comparison report + recommendation with the 3-4 MTG-experienced friends for asynchronous review. Their feedback informs the final decision but does NOT gate phase closure (they have competing obligations; per Anthony's clarification, they're a project-wide review board, not a per-release validation channel). What to ask them for: gut-check on whether the best-performing model's archetype identification and card-tier assignments look right MTG-wise; flag any failure modes that scream "this would be unusable for actual sealed play." If feedback arrives within ~1 week, fold into final report. If not, Phase 9 closes on Anthony's call alone and friend input lands in a post-merge addendum if it comes in later.

Format for the friend-group ask should be lightweight: paste `phase_9_comparison_report.md` + the relevant `phase_9_profiler_outputs/*.json` for the winning model, with a short framing message. Do NOT design a structured feedback collection process — that's explicitly out of scope per §8.

---

## §5 Files touched

- `phase_9_profiler_prompt.md` (new, in worktree) — finalized profiler prompt
- `phase_9_profiler_outputs/` (new directory in worktree) — raw model outputs
- `phase_9_comparison_harness.py` (new, in worktree) — comparison tool source
- `phase_9_comparison_report.md` (new, in worktree) — comparison output
- `phase_9_investigation.md` (new, in worktree) — investigation log per discipline standard
- `phase_9_decisions.md` (new, in worktree) — Anthony-via-chat decisions during phase
- `phase_9_report.md` (new, in worktree) — final report + recommendation

**No changes to production code in Phase 9.** No Stage 1/2/3 source edits, no `stage3_anchor_pools.json` modifications, no LP coefficient changes. This is investigation, not build.

---

## §6 Decision log (locked at brief creation, 2026-05-21)

Decisions made between Anthony and Cowork (Chat-role) during scalability triangulation (per `per_set_scalability_grok_review_request_2026-05-14.md` cycle):

- **Wall-clock target.** Day-3 70% primary; day-1 stretch. Quality > speed when in tension.
- **Validation surface.** Anthony's personal use first; 3-4 MTG-experienced friends as project-wide review board (NOT per-release validation channel).
- **Scope.** LLM-driven set profiling as central commitment. Approach E (narrower scope) as fallback only.
- **Community data.** 17lands win-rate-per-card only (Anthony confirms archetype tagging is not trustworthy). No MTGGoldfish/MTGO ingestion. Routes to Stage 1 `base_quality` adjustments.
- **Profiler output format.** Direct emission into a schema close to `stage3_anchor_pools.json`, with human edit pass.
- **Structural ceiling tolerance.** Auto-rescope with flag (matches Phase 8 D3.1-A pattern).
- **Confidence bands.** Coarse — low/medium/high. No granular percentages this phase.

---

## §7 Validator claims (specific, bounded)

Invoke `oracle-validator` subagent (Opus 4.6, read-only) after §3 and §4 complete.

**Claim 1 (REQUIRED):** `phase_9_investigation.md` exists and contains:
- Profiler input/output schema (locked from §3a)
- Reference to finalized prompt (§3b)
- List of models tested with raw output file paths (§3c)
- Comparison harness execution evidence (§3d)
- Per-model edit-pass times with timestamps (§3e)
- Failure-mode clustering (§3f)

**Claim 2 (REQUIRED):** `phase_9_comparison_report.md` contains per-model accuracy breakdowns covering archetype identification, card-tier accuracy, must_include candidate recall, and structural prior accuracy. Quantified, not narrative-only.

**Claim 3 (REQUIRED):** Anthony's edit-pass time is recorded per model with wall-clock timestamps. The "expected difficulty" from Grok (5-30 min) is verified or refuted.

**Claim 4 (REQUIRED):** `phase_9_report.md` ends with an explicit Build / Iterate / Pivot recommendation tied to the threshold criteria in §4.

**Claim 5 (REQUIRED, expected trivial):** No production code under `stage1_*.py`, `stage2_*.py`, `stage3_*.py`, or `card_quality_scorer.py` was modified during Phase 9. Investigation-only phase scope respected.

**Claim 6 (REQUIRED, expected trivial):** No changes to `stage3_anchor_pools.json` or other anchor data.

**Phase passes if Claims 1-6 PASS.**

---

## §8 Out of scope

Explicit non-goals for this brief:

- Building production LLM profiler infrastructure (Phase 10+ if we build)
- 17lands API integration (Phase 10+)
- Versioning + confidence-band system (Phase 10+ — and even there, scope carefully)
- Transfer-prior loader for Stage 3 coefficients (Phase 10+)
- Calibrating a real new set (depends on phase 10+ build)
- Personal-anchor-deck generation for any set
- Mode A orchestrator design
- Friend-group feedback collection process design (the friend group is a project-wide review board, not a per-release validation channel; design comes later if needed)
- Vision doc authoring (deferred per PROJECT_STATE.md outstanding artifacts; scalability outcome may shape it)

If anything in this list surfaces as blocking during the phase, write the blocker into `phase_9_decisions.md` and escalate — don't silently expand scope.

---

## §9 Risks

**1. The headline risk — cascading miscalibration we're investigating.** This phase exists to QUANTIFY the risk. If the SOS test shows 15-20% mis-tagging, that confirms Grok's concern and changes the build approach. If it shows 5%, the risk is manageable. We don't know yet; that's the whole point.

**2. SOS-as-test-case bias.** The frontier models we test have probably been trained on data including discussions, decklists, and tier lists about SOS (the set has been out for months). They may "know" SOS in ways they won't know a brand-new set. **Mitigation:** the comparison harness should specifically check whether the model's output reads like it has training-data knowledge (e.g., uses Oracle-specific archetype names exactly) vs reading like it derived the answer from Scryfall data alone. Flag the bias if so. A second test with a brand-new set later validates whether the approach generalizes.

**3. Multi-archetype assignment complexity.** Real cards bridge archetypes. The schema allows multi-archetype affinity, but the comparison harness needs to handle this gracefully. May need fuzzy-match logic rather than strict equality.

**4. Edit-pass time wildly variable.** Different models will have different edit costs. Some may be unusable; some surprising. Anthony's actual time investment may exceed 2 hours per model if errors cluster badly. **Mitigation:** budget a hard timebox of 4 hours total across all model edit-passes; if a single model's pass exceeds 2 hours, stop and document.

**5. Sample-of-one problem.** Testing on SOS alone is a single data point. Even if results look good, generalization to truly novel sets is unproven. **Mitigation:** Phase 10 (if we build) includes a validation test on a real new set as part of its scope. Phase 9 produces a build-decision; Phase 10 includes a generalization test.

**6. The "good enough" threshold is judgment-laden.** 70% / 60% / 2-hour thresholds in §4 are anchors, not laws. Anthony's gut on whether the profiler is genuinely useful is the heavier vote. **Mitigation:** report results in raw numbers and qualitative assessment, not just pass/fail.

**7. Time investment for Phase 9 itself.** Multi-session phase, multi-model edit passes. If Phase 9 alone takes weeks, that's a signal about the workflow's underlying cost. **Mitigation:** strict 2-3 session estimate; if it blows past, that's data about whether per-set calibration at scale is even feasible.

---

## §10 Worktree / merge workflow

- Worktree created from PowerShell (not Cowork): `git worktree add ..\the-oracle-mtg-phase-9 -b phase-9-llm-profiler-viability master`
- All Phase 9 work in the worktree.
- **Direct Claude Code to that path** in the kickoff prompt — last phase Claude Code spawned its own internal worktree. Be explicit.
- Merge to master via `--no-ff` after phase passes validator. Even if Phase 9's output is "pivot," the artifacts (investigation, comparison, report) merge to master as the audit trail.
- Push to origin after merge.
- Never run git from Cowork.

---

## §11 Post-phase actions (regardless of decision outcome)

**If Build:** draft Phase 10 brief covering production infrastructure for LLM profiler + 17lands ingestion + transfer-prior loader + coarse confidence bands. Update SKILL.md.

**If Iterate:** refine `phase_9_profiler_prompt.md`, re-run §3c + §3d for the best-performing model, time-box the iteration to one additional session.

**If Pivot:** update SKILL.md and PROJECT_STATE.md to reflect scope pivot to Approach E. Re-evaluate "What The Oracle Is" section in SKILL — the product's value proposition shifts. May trigger formal Vision doc authoring.

In all three cases: update PROJECT_STATE.md with the decision and its rationale.

---

**End of brief.**
