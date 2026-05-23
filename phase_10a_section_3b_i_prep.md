# Phase 10a §3b-i — Generalization-Test Set Methodology and Bias-Assessment Template

**Type:** Cowork-drafted prep content for Phase 10a §3b-i.
**Drafted:** 2026-05-23 (Cowork Session, post-archaeology).
**Source brief:** `phase_10a_profiler_production_brief.md` §3b.
**Disposition:** Claude Code reads this file during the Phase 10a §3b-i execution session and translates the content (modulo any in-session refinement) into `phase_10a_investigation.md` §3b-i in the `phase-10a-profiler-production` worktree. The translation can be a near-verbatim paste with minor framing edits — the content is designed to land as the §3b-i investigation-doc content.

This file is a **drafting aid for Code**, not the canonical §3b-i deliverable. The canonical deliverable lives in `phase_10a_investigation.md` §3b-i. Once §3b-i is committed to the worktree, this file can be deleted or kept as historical reference.

---

## §0 What §3b-i is and isn't

**Is.** A pre-event apparatus that lets us evaluate any non-SOS sealed set Anthony plays as a candidate §5 acceptance-test target — fast, deterministically, with the bias characterization committed *before* the profiler ever runs on the set (per the §3b-ii selection-bias constraint in the parent brief).

**Isn't.** A filter for finding a "bias-free" set. Per R3, training-data exposure on any publicly released set is unavoidable; §3b's job is to *document residual bias* so §5 results are interpreted with the right epistemic weight, not to chase a clean test that doesn't exist.

**Isn't.** A scoring system. The go/no-go signal in §3 below is a minimum-bar check (does this set meet the structural requirements to be a valid §5 anchor?), not a ranking. If Anthony plays multiple non-SOS sets before §5 fires, the first one that meets the bar is the one §5 runs against — we don't wait for a "better" candidate.

**Cross-reference to §3a.** §3a audits Stage 1 `base_quality` for SOS-coefficient bias (the screen's internals). §3b-i/§3b-ii audit the candidate **test set** for training-data bias (the profiler's externals). The two audits are parallel in structure — each documents a known bias vector that §5 results need to be interpreted against — but they operate on different layers of the workflow.

**On the numeric thresholds in §1.2 (≥3 events) and §1.3 (≥3 wins).** Both are pragmatic draft floors, not derived numbers. They're meant to filter the obvious failure modes (one-pool inference; tilt-scooped runs) without being overly restrictive. Anthony validates or tunes these at §3b-i commit time. Treat the current numbers as the conservative starting point a reviewer can argue down, not as load-bearing claims.

---

## §1 Selection criteria for a non-SOS test set

Four criteria. Two are **gating** (§1.2 sealed event volume, §1.3 reference-deck confidence): failing either is a NO-GO. Two are **informational** (§1.1 recency, §1.4 divergence): both are always recorded and shape §5 result interpretation, but neither alone disqualifies a candidate set. The informational/gating split is deliberate — §1.1 and §1.4 are real bias vectors but apply *interpretation weight* rather than *candidacy gates*, because no public set escapes them and disqualifying on them would leave no candidates.

### §1.1 — Recency relative to frontier-model training cutoff

**What this measures.** How much the profiler model (Opus 4.6 at brief commit, per A5) is likely to have ingested set-specific content during training.

**Operational definition.** Compare the set's release date to the model's published training-data cutoff. Two buckets:
- **High exposure.** Set released ≥ 9 months before the model's cutoff. Tier lists, draft guides, Limited Resources coverage, Reddit threads, and 17Lands data have had time to enter training corpora.
- **Lower exposure.** Set released < 9 months before the cutoff, or after the cutoff. Less time for community consensus to crystallize into trainable text.

**Minimum bar.** §1.1 is **informational, not gating** — every public set has some exposure (R3), and a set the model has never seen isn't available to Arena sealed. The bucket assignment annotates the §3b-ii bias assessment (a high-exposure set is expected to leak more profiler "consensus" answers) and shapes §5 result interpretation, but does not gate candidacy. The §3 checklist treats §1.1 as a recording step, not a stop-check.

**What to record in §3b-ii.** Set release date, model training cutoff used for the comparison (with citation), bucket assignment, one-sentence rationale.

**Probe to apply.** "If this set were never released and the model had to guess archetypes from card-by-card oracle text alone, how different would the answer be from what it produces now?" If the answer is "probably very different," exposure is high.

---

### §1.2 — Anthony's sealed event volume

**What this measures.** Whether Anthony has played the set enough to have lived experience with archetype performance, not just one-pool-of-data inference.

**Operational definition.** Count Arena sealed events Anthony has played in this set. Each event has a defined pool and a final record.

**Minimum bar.** **≥ 3 sealed events.** Three is the floor — below three, sample-of-one drift dominates and the reference deck (§1.3) is undermined by Anthony's own limited exposure. Three is not a confidence-interval claim; it's a pragmatic threshold balancing "enough variance seen" against "Arena sealed events are expensive in time and gems."

**What to record in §3b-ii.** Number of events played, individual event records (W-L), any qualitative notes on archetype distribution across the events (e.g., "drafted UW Flying twice, BR Aggro once").

**Probe to apply.** "Has Anthony seen enough pools to know which archetypes show up regularly vs. which are open?" If only one or two events have been played, the answer is likely no.

**Edge case — fewer than 3 events but exceptional clarity.** If Anthony has played only 2 events but feels strongly that the archetype landscape is well-understood from those 2 events (e.g., the pools were very different and showed wide coverage), §3b-ii records the deviation, Anthony explicitly approves the deviation in the decision log, and the assessment proceeds. This is a documented override, not a silent relaxation.

---

### §1.3 — Reference-deck confidence

**What this measures.** Whether Anthony has a defensible, committed-to build for the **specific pool** that will serve as the §5 calibration anchor — not a "this is what I would build now" reconstruction, but the build he actually played.

**Operational definition.** Anthony nominates **one specific pool** from his event history as the §5 calibration anchor. Three sub-checks on that pool:
- **Build is recorded.** Either via Arena replay history, screenshot, or written deck list. Recall-from-memory is not enough.
- **Build is defended.** Anthony can articulate why he chose the archetype, splash colors, and 23rd-card cuts.
- **Record is non-disastrous.** The deck achieved ≥ 3 wins (the Arena sealed event match floor for "this was a real run, not a tilt punt"). A 7-2 build is stronger than a 3-3 build but both clear. A 1-3 build does not clear — the deck either was misbuilt or the metagame punished it severely, either of which makes it a noisy calibration anchor.

**Minimum bar.** All three sub-checks pass on the nominated pool.

**What to record in §3b-ii.** Pool source (event ID or date), deck list, final record, one-paragraph build rationale from Anthony.

**Probe to apply.** "If the profiler disagrees with this deck on archetype call or card inclusion, would Anthony defend his build or update toward the profiler?" If "defend," the deck is a calibration anchor. If "update," it isn't.

---

### §1.4 — Expected divergence from public-consensus builds

**What this measures.** The risk that Anthony's reference deck (§1.3) and the consensus deck the profiler can recall from training are *the same deck*, in which case any §5 agreement is uninformative — the profiler may be regurgitating training data rather than reasoning from card text.

**Operational definition.** Anthony assesses, qualitatively, how idiosyncratic his pool and build were relative to "what tier lists and draft guides would say to build with this pool." Three buckets:
- **Convergent.** The pool had an obvious archetype direction and Anthony's build matches what any reasonable player (or LR/17Lands consensus) would have built. Expected leakage: high.
- **Mildly divergent.** The pool offered a defensible secondary archetype or unusual splash, and Anthony chose the less-obvious build. Expected leakage: moderate.
- **Strongly divergent.** Anthony's build deviates from public consensus on archetype, color pair, or a load-bearing card-inclusion call (e.g., maindecked a sideboard staple, cut a "must-include"). Expected leakage: low.

**Minimum bar.** Any of the three buckets qualifies — convergent builds aren't disqualified. The bucket gates **how §5 results get interpreted**:
- Convergent → A2 (archetype recall) hits that match consensus are weak evidence of generalization; structural-prior alignment (A3, A4) becomes the load-bearing signal.
- Mildly divergent → A2 hits provide moderate evidence; A3/A4 still carry the assessment.
- Strongly divergent → A2 hits on Anthony's idiosyncratic build are strong evidence the profiler is reasoning, not regurgitating.

**What to record in §3b-ii.** Bucket assignment, one-paragraph rationale describing the divergence (or lack of it), and an explicit annotation in the bias-assessment template (§2 below) about how §5 results should be weighted given this bucket.

**Probe to apply.** "If I asked five Arena sealed players to build this pool, would 4 of them produce Anthony's deck?" If yes, convergent. If split roughly 50/50, mildly divergent. If most produce a different deck, strongly divergent.

**Calibration-authority caveat.** The §1.4 weighting framework rests on treating Anthony's build as the calibration anchor for §5 — consistent with his project-wide calibration-authority status. If the profiler disagrees with Anthony on a strongly-divergent pool, the profiler is wrong by definition for §5 purposes. This is a deliberate epistemic choice, not a tautology — Anthony's lived-experience archetype assignment is the operational ground truth the workflow is being validated against.

---

## §2 Bias risk assessment template (fillable in §3b-ii)

The following table is the fillable form §3b-ii completes once Anthony names a candidate set. Every row gets filled; rows that don't apply are explicitly marked "N/A" with a one-sentence reason.

```
### §3b-ii — Bias risk assessment for set <CODE>

#### Set identity
| Field | Value |
|---|---|
| Set code | <CODE> |
| Set name | <NAME> |
| Release date | <YYYY-MM-DD> |
| Profiler model | <e.g., claude-opus-4-6> |
| Model training cutoff | <YYYY-MM-DD or "Not published; estimated <YYYY-MM>"> |
| Set position vs. cutoff | <High exposure / Lower exposure per §1.1> |
| Exposure rationale | <one sentence> |

#### Anthony's experience with the set
| Field | Value |
|---|---|
| Sealed events played | <N> |
| Event records | <list: 5-2, 4-3, 3-3, ...> |
| Aggregate sealed win rate | <%> |
| §1.2 minimum bar clears? | <Yes / No (with Anthony override per §1.2 edge case)> |

#### §5 calibration-anchor pool
| Field | Value |
|---|---|
| Pool source | <event date or ID> |
| Pool record | <W-L> |
| Reference deck list | <attached as separate artifact or inline 40-card list> |
| Build rationale | <one paragraph from Anthony> |
| §1.3 minimum bar clears? | <Yes / No> |

#### Divergence assessment
| Field | Value |
|---|---|
| §1.4 bucket | <Convergent / Mildly divergent / Strongly divergent> |
| Divergence rationale | <one paragraph> |
| Implication for §5 interpretation | <one sentence per §1.4 weighting table> |

#### Predicted bias patterns
List specific predictions about how training-data leakage will manifest in profiler output for this set. Each prediction includes a falsifiable check that §5 results can confirm or deny.

| # | Predicted bias | Falsifiable check at §5 time |
|---|---|---|
| P1 | <e.g., Profiler will name the same top-tier archetype that LR/17Lands declared, regardless of pool contents> | <e.g., Run profiler on pool; if top archetype matches public consensus and Anthony's pool didn't support it, leakage confirmed> |
| P2 | <e.g., Color-pair removal density priors will match public guides rather than card-by-card calculation> | <e.g., Compare profiler's per-color-pair removal estimate to the set's actual common+uncommon removal count> |
| P3 | <as many as relevant> | <...> |

#### Mitigation actions if bias materializes
| Predicted bias # | Mitigation if confirmed at §5 |
|---|---|
| P1 | <e.g., A2 hit on Anthony's archetype call is downweighted as evidence; A3/A4 become primary> |
| P2 | <e.g., §4.4 color-pair priors flagged for re-derivation in 10b> |

#### Go/no-go signal
| Field | Value |
|---|---|
| §1.1 (informational, never gates) | <bucket recorded: High / Lower> |
| §1.2 clears? | <Yes / No (with override note if applicable)> |
| §1.3 clears? | <Yes / No> |
| §1.4 (informational, never gates) | <bucket recorded: Convergent / Mildly divergent / Strongly divergent> |
| **Overall go/no-go** | <GO if §1.2 and §1.3 both clear; otherwise NO-GO> |
| If NO-GO, blocking reason | <one sentence> |
| If GO, residual bias summary | <one paragraph for §5 interpretation> |

#### Decision log entry
- D10a-<N>: Selected <set CODE> as §5 calibration target. §1.1-§1.4 assessments above. Filed <YYYY-MM-DD>, Anthony confirmed via <chat / Cowork session>.
```

**Notes on the template structure.**

- The template's **predicted bias patterns** section (P1, P2, ...) is the load-bearing piece. Without falsifiable predictions filed *before* the profiler runs, §5 results lack a clean baseline to compare against. The §3b-ii constraint in the parent brief ("§3b-ii completes BEFORE the profiler runs on the set in §5") exists to protect exactly this — if predictions are filed after seeing profiler output, hindsight bias dominates.
- The template **does not** require Anthony to predict the profiler's archetype calls. It requires Anthony to predict the **leakage shape** — what types of outputs will reflect training-data exposure vs. card-text reasoning.
- The template intentionally **allows GO with significant divergence between Anthony's build and consensus.** Strong divergence (§1.4) is the most informative case for §5; it's not a disqualifier.

---

## §3 Checklist for §3b-ii execution

When Anthony plays a candidate non-SOS sealed event and wants to evaluate the set as a §5 anchor, run this checklist in order. **Each item is bounded and validator-readable.**

```
### §3b-ii execution checklist

[ ] 1. Anthony confirms intent to evaluate set <CODE> as §5 anchor.
       Output: one-line statement in chat or Cowork session.

[ ] 2. Confirm §3b-i exists in phase_10a_investigation.md.
       Validator check: file present, §3b-i section present, contains §1, §2, §3 from this prep doc.

[ ] 3. Fill §3b-ii "Set identity" table.
       Inputs: set code, release date (from Scryfall or wizards.com), model training cutoff
       (from Anthropic published docs; if unpublished, estimate and annotate).

[ ] 4. Fill §3b-ii "Anthony's experience with the set" table.
       Inputs from Anthony: event count, individual records, aggregate win rate.
       Stop check: if §1.2 fails (events < 3 and no override), mark NO-GO and exit checklist.

[ ] 5. Fill §3b-ii "§5 calibration-anchor pool" table.
       Inputs from Anthony: nominated pool, deck list, record, build rationale.
       Stop check: if §1.3 fails (deck not recorded, not defended, or record < 3 wins), mark NO-GO and exit checklist.

[ ] 6. Fill §3b-ii "Divergence assessment" table.
       Anthony assesses §1.4 bucket. Code documents.

[ ] 7. Fill §3b-ii "Predicted bias patterns" table.
       Minimum: 2 predicted biases (P1, P2). Each with a falsifiable §5 check.
       The "2" is a pragmatic floor, not a derived number — zero predictions leave no baseline
       to compare §5 results against; one prediction can't surface diverse leakage shapes.
       Anthony or Code may file more if the set warrants it.

[ ] 8. Fill §3b-ii "Mitigation actions if bias materializes" table.
       One row per predicted bias from step 7.

[ ] 9. Compute go/no-go.
       If all four §1.x bars clear: GO. Otherwise: NO-GO with documented blocking reason.

[ ] 10. File the §3b-ii decision-log entry in phase_10a_decisions.md with the D10a-<N> identifier.

[ ] 11. Commit phase_10a_investigation.md §3b-ii + phase_10a_decisions.md to the
        phase-10a-profiler-production worktree branch.

[ ] 12. Confirm with Anthony that §5 is now unblocked (or remains blocked pending another event if NO-GO).
```

**Time estimate.** 30-60 minutes wall-clock to run the full checklist, assuming Anthony provides inputs synchronously and the pool's deck list is accessible. Most of the time is in step 7 (predicted biases) — that's the part requiring careful thinking, not just data entry.

**Who runs the checklist.** Either Claude Code (in a kickoff session for §3b-ii, with Anthony providing inputs interactively) or Anthony directly (filling the template in chat with Cowork, then handing the completed §3b-ii to Code for commit). The choice doesn't affect the output — both paths produce the same filled-in §3b-ii.

---

## §4 Validator-readable claims for §3b-i completion

When §3b-i lands in `phase_10a_investigation.md`, the validator subagent (oracle-validator, Opus 4.6, read-only) should be able to verify these claims:

**Claim §3b-i.1 (REQUIRED).** `phase_10a_investigation.md` §3b-i exists and contains three labeled subsections: "Selection criteria" (with four criteria each having operational definition + minimum bar), "Bias risk assessment template" (with all eight table sections from §2 above), and "Execution checklist" (with 12 numbered items from §3 above).

**Claim §3b-i.2 (REQUIRED).** Each of the four selection criteria has: (a) one-paragraph "what this measures" framing, (b) an operational definition, (c) an explicit minimum bar, (d) a "what to record" specification, (e) a probe-to-apply heuristic.

**Claim §3b-i.3 (REQUIRED).** The bias-assessment template's "Predicted bias patterns" section requires ≥ 2 predictions and each prediction pairs with a falsifiable check.

**Claim §3b-i.4 (REQUIRED).** The execution checklist has explicit stop-checks after steps tied to §1.2 and §1.3 minimum-bar failures.

**Claim §3b-i.5 (REQUIRED).** Decision-log integration is specified: §3b-ii filing produces a D10a-<N> entry in `phase_10a_decisions.md`.

---

## §5 Coupling to acceptance criteria

§3b-i feeds §3b-ii feeds §5. The chain:

**Important framing.** All six A1-A6 acceptance criteria remain locked binary per the parent brief §2. §3b-i does **not** modify pass/fail computation for any criterion. What §3b-i changes is the **epistemic weight** carried by each result when §5 is read — i.e., what a PASS or FAIL on each criterion tells us about generalization vs. training-data leakage.

- **A1 (≤30 min edit-pass).** Pass/fail computed from wall-clock. §3b-i bucket doesn't shift this. Interpretation is also bucket-independent — edit-pass time measures workflow efficiency, not profiler accuracy.
- **A2 (archetype recall ≥4/5).** Pass/fail computed from archetype match count. §3b-i §1.4 bucket modulates the **interpretation** of an A2 PASS: a convergent-bucket A2 PASS is weak generalization evidence (the profiler may be recalling consensus); a strongly-divergent A2 PASS is strong generalization evidence (the profiler agreed with Anthony's idiosyncratic build against consensus).
- **A3 (structural-prior alignment ≥3/4).** Pass/fail and interpretation both largely independent of §1.4 bucket — structural priors are computed from card-text features, not archetype-name matching. The §1.1 exposure bucket does annotate A3 interpretation: high-exposure sets may show priors leaked from public guides rather than re-derived from cards (a candidate P2-style prediction in §2).
- **A4 (no individual prior error >3.0).** Pass/fail and interpretation independent of §3b-i. Numerical cap on any single axis.
- **A5 (cost ceiling).** Independent. Set choice doesn't affect API cost.
- **A6 (audit-trail integrity).** Independent. Infrastructure-level claim.

The takeaway: §3b-i is an **interpretation layer**, not a scoring layer. A2-A4 still compute binary verdicts; §3b-i tells us what those verdicts mean when training-data leakage is in play. This is consistent with the parent brief framing ("§3b's bias risk assessment documents the residual leakage so §5 results are interpreted with the right epistemic weight"), and consistent with the parent brief's claim that "structural-prior alignment becomes the load-bearing signal" when leakage is high.

---

## §6 Disposition

When Phase 10a §3b-i lands in `phase_10a_investigation.md`:
- This file becomes redundant as forward-looking input.
- Anthony's call whether to delete, archive, or retain as drafting history. The pattern in the repo (e.g., `phase_10_brief_drafting_context.md` lingering after its successor brief landed) is "retain if cheap"; this file is cheap to retain.
- The canonical §3b-i lives in the worktree investigation doc — that's the load-bearing artifact.

If §3b-i in-session refinement diverges substantively from this draft, **the divergence is recorded in `phase_10a_decisions.md` as a D10a-<N> entry** explaining the change — so the Cowork→Code translation step is auditable.

---

**End of §3b-i prep.**
