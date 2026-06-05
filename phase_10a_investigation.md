# Phase 10a — Investigation (§3)

**Branch:** `phase-10a-profiler-production`
**Started:** 2026-05-28
**Status:** §3a, §3b-i, §3b-ii, §3c, §3e, §3f complete. §3d not triggered (§3c verdict below). §4.1 complete (commit 13714ca, 2026-05-28; oracle-validator 10/10 PASS HIGH). §4.2 complete (commit 6b72864, 2026-05-28; oracle-validator 9/9 PASS HIGH). §4.3+§4.4 prompt engineering complete (commit 764fd8b, 2026-05-28). SOS profiler run complete (sos_claude_opus_4_6_20260528T162521Z.json, 2026-05-28; schema PASS, 36563 output tokens, 625s). A7 gate: 2/6 FAIL (D10a-6). Corrective cycle complete: v3 prompt committed (8d907b8). A7 gate: 5/6 PASS (D10a-8). §3b-ii lock-in complete (D10a-9, 2026-06-05; TMNT/TMT GO). §5 unblocked pending Anthony's go-ahead for live run.

---

## §3a — Stage 1 `base_quality` Set-Agnosticism Audit

**Purpose.** Stage 1's `base_quality` score is the objective floor in the three-filter architecture (profiler → screen → edit pass). All eight calibrated coefficients and two classification flags were calibrated against 29 SOS anchor cards. This audit assesses which features encode SOS-specific assumptions and would inherit that bias when applied to a non-SOS set.

**Extended scope (2026-05-28).** Per `phase_10a_section_3a_prep.md` §0, the audit covers eleven features: the eight `base_quality` scoring coefficients from the brief (line 71) plus two Stage 1 boolean classification flags (`is_removal`, `is_pseudo_removal`) and the 0.5 fractional weight applied to `is_pseudo_removal` cards in the deck-level `removal_eq` rollup. The 0.5 weight is newly cross-stage load-bearing as of §3e Decision 3 (D10a-4, filed 2026-05-28) — it is now consumed by Stage 1, the LP, and the §4.4 profiler. See the cross-stage dependency note after the table.

### Audit table

| Feature | Calibration source | Set-agnostic confidence | Mitigation if low |
|---|---|---|---|
| **`ALPHA_CLASS = 1.0`** | 29 SOS anchor cards, calibrated via the §7-C scan (Phase 8 method: normalize Q_raw = 1.0, scan other coefficients as fractions). ALPHA_CLASS is the identity normalization — it means "weight the class-specific rate at full." The actual class-specific rates (`creature_rate`, `removal_rate`, `pseudo_removal_rate`, etc.) encode the CMC-to-value assumptions; ALPHA_CLASS just multiplies them. | **High.** ALPHA_CLASS = 1.0 is the baseline normalization constant — it doesn't favor any particular card type. The class-specific rate functions carry any SOS bias; this multiplier stays neutral across sets. A set with dramatically different card-type distributions doesn't break ALPHA_CLASS. | Flag-only (N/A at high confidence). If a future audit identifies that the rate functions themselves encode SOS-specific CMC-to-stat norms, audit the rate functions directly rather than this multiplier. |
| **`ALPHA_EVASION = 1.1`** | 29 SOS anchor cards. The 1.1 value is a minor premium over ALPHA_CLASS's 1.0 baseline, calibrated during the Phase 8 scan. SOS had strong evasion payoffs — Silverquill's flying synergies, Lorehold's haste-to-attack triggers — which likely supported a positive evasion premium. | **Medium-High.** Evasion is broadly valuable in sealed regardless of set (blocked creatures deal no damage; evasion guarantees consistent combat relevance). The 1.1 premium is directionally stable. Risk: a heavily-walled or pure-ground-combat set might erode the premium slightly; a set with pervasive flying matters or reach enablers might warrant a slightly higher value. The premium is small (1.1 vs 1.0), limiting blast radius of miscalibration. | Flag-only. If a new-set anchor calibration run shows evasion cards consistently over- or under-rated by Stage 1 vs. human raters, re-derive ALPHA_EVASION from new-set anchors using the Phase 8 §7-C scan method. |
| **`ALPHA_CA = 0.4`** | 29 SOS anchor cards. Card advantage (draw, surveil, investigate, loot, extra cards on attack) was valued at 40% of a class-rate point. SOS was a medium-paced format with meaningful late-game card float. | **Medium.** CA value is format-speed dependent. Aggressive short-game sets reduce the premium on drawing cards (games end before the advantage pays off); slow grindy sets increase it. A set dramatically faster or slower than SOS would make 0.4 either too high or too low. | Flag-only for Phase 10a. At §5 time, check whether the Stage 1 screen passes or fails CA cards consistently with Anthony's reference-deck CA inclusions. If systematic misalignment, re-derive ALPHA_CA from new-set anchors. Re-derivation rule: run the Phase 8 coefficient scan on ≥15 new-set anchor cards covering multiple CA strategies; scan ALPHA_CA from 0.2 to 0.6 in 0.1 increments. |
| **`ALPHA_MODAL = 0.3`** | 29 SOS anchor cards. Modal cards (choose one/both modes, MDFCs, adventure format) received a 0.3 flexibility bonus. SOS included MDFCs and learn/lesson mechanics, which have inherent modal flex. | **Medium-High.** The value of options (modal flexibility reduces the cost of being wrong on a card's utility in a specific game state) is broadly stable across formats. 0.3 represents about 30% of a class-rate point per modal option — a reasonable general estimate. Risk: a set with no modal cards at common-uncommon makes ALPHA_MODAL irrelevant; a set where all modal options are equally strong might warrant a higher value. | Flag-only. If a new set has no or very few modal cards at common-uncommon, ALPHA_MODAL's value doesn't matter. If modal cards dominate the set (e.g., a set built around MDFCs), verify that 0.3 doesn't systematically under-rate them. |
| **`ALPHA_SINK = 0.3`** | 29 SOS anchor cards. Mana sink cards (productive activated abilities, X costs, cards that use excess mana in a topdeck game) were valued at 0.3. SOS had specific mana-sink patterns (activated abilities on permanents, Opus mechanics). | **Medium.** Mana sink value depends on format speed and typical mana-float patterns, similar to ALPHA_CA. Fast aggro formats minimize topdeck situations; grindy formats maximize them. A set with no meaningful mana sinks makes ALPHA_SINK neutral; a set with extremely strong mana sinks might warrant a higher value. | Flag-only for Phase 10a. Same re-derivation shape as ALPHA_CA: scan 0.2–0.6 on new-set anchors if systematic misalignment detected at §5. |
| **`ALPHA_DEF = 0.5`** | 29 SOS anchor cards. Defensive value (toughness-dominant creatures, lifegain, damage-prevention effects) was valued at 0.5. Witherbloom Lifegain (BG) was an explicit SOS calibration anchor archetype — the most defensive of the six SOS archetypes — which may have pulled ALPHA_DEF above the cross-set baseline. | **Medium.** Defensive value depends on whether the format rewards blocking and life totals. SOS's prominent lifegain archetype makes this coefficient particularly suspect for cross-set transfer. A set without a dedicated defensive/lifegain archetype might see defensive characteristic over-weighting; a set where lifegain matters even more might be fine. | Flag-only for Phase 10a. Note: if Stage 1 systematically over-rates defensive cards in a non-lifegain set, re-run coefficient scan on new-set anchors. Re-derivation rule: include at least 3 defensive-archetype cards and 3 aggro-archetype cards in the anchor set to triangulate ALPHA_DEF against the set's actual defensive vs. offensive balance. |
| **`PIP_PENALTY = 0.15`** | 29 SOS anchor cards. Each colored pip in the casting cost deducts 0.15 from quality, penalizing color-restrictive cards. SOS had a typical distribution of mono- and two-color costs at common-uncommon; calibration produced 0.15 per pip as the appropriate restrictiveness penalty. | **Medium-High.** The philosophy (more color pips = less flexible in a sealed pool with imperfect mana) is universally valid. The 0.15 value is calibrated against SOS's typical pip distribution. Risk: a set with heavy double-pip requirements at common (e.g., {W}{W} universally at 3-mana) over-penalizes everything; hybrid mana pips ({W/U}) are more flexible and should carry a sub-0.15 penalty — verify `card_quality_scorer.py`'s handling of hybrid pips on any new set that features heavy hybrid mana. | Flag-only for Phase 10a. If a new set has pervasive {W/U}-style hybrid mana at common-uncommon, audit the pip-counting logic in `card_quality_scorer.py` to confirm hybrid pips aren't penalized at the same rate as monocolor pips. |
| **`SMALL_BODY_PENALTY_WEIGHT = 1.0`** | 29 SOS anchor cards. Small body penalty fires when a creature has below-expected stats for its CMC; SMALL_BODY_PENALTY_WEIGHT = 1.0 applies the full computed penalty. The "expected stat" benchmarks embedded in `small_body_penalty()` reflect SOS's creature-stat norms (what a 2-mana 2/2 looks like vs. a 2-mana 1/1 in SOS). | **Medium.** The penalty function's benchmarks encode SOS's CMC-to-stat norms. A set that consistently runs historically small bodies on ability-rich creatures (e.g., a set where 1/1s at 2 mana carry powerful ETB effects) would over-penalize those creatures. Conversely, a set with large bodies everywhere is unlikely to break this coefficient. | Flag-only for Phase 10a. At §5 time, sample the Stage 1 screen's `passes_base_quality_screen` distribution and verify that known ability-rich understatted cards in the new set aren't systematically flagged False when they would be human-rated B or above. Re-derivation rule: audit the `small_body_penalty()` CMC-to-stat benchmarks against the new set's base creature stats at common-uncommon. |
| **`is_removal: bool` (Stage 1 per-card flag)** | Phase 5/6 rule-set calibrated against SOS oracle text templates, plus LLM-override fallback (`stage1_llm_override.py`) for low-confidence cases. Rule-set anchors are SOS-specific patterns: "destroy target creature," "exile target creature," lethal-damage variants, and the BG pseudo-removal extension from Phase 7. | **Medium.** The "what counts as removal" definition is largely color-pie-stable across sets (destroy/exile/lethal damage). But specific oracle-text templates and edge cases ("destroy target attacking creature," "exile target tapped creature," non-standard ETB removal) may need set-specific extensions. The LLM fallback catches some edge cases reactively rather than proactively. | Re-run the classification logic on a new-set card list and audit boundary cases: cards the rule-set marks `False` that a human would mark `True`, and vice versa. Phase 7 established the BG pseudo-removal extension as the precedent for this kind of work. Time estimate: 0.5–1 session. The LLM override handles ambiguous cases, but novel oracle-text patterns (new set mechanics that function as removal) should be surfaced to the rule-set before the §5 run. |
| **`is_pseudo_removal: bool` (Stage 1 per-card flag)** | Phase 7 introduced the flag for BG pseudo-removal cases; rules expanded in subsequent phases. Anchors are SOS examples: -X/-X effects (Witherbloom mechanic), fight effects (BG combat interactions), freeze/tap-down effects, "can't attack or block" auras or enchantments. | **Medium-Low.** The category "pseudo-removal" is conceptually stable (effects that disable a threat without permanently removing it), but the boundary is set-specific. Specific examples vary heavily: -1/-1 counters in one set, -2/-2 effects in another, bounce that functions as removal against non-recursion decks. Edge cases are genuinely judgment calls (e.g., "this creature can't be blocked by creatures with power 2 or greater" — is that pseudo-removal of large blockers?). Cross-stage impact: pseudo-removal misclassification now affects (a) LP's `removal_eq` gate, (b) §4.4 profiler's observed-density vs. §3e prior comparison. Both consume the same flag. | Same re-classification pass as `is_removal` for a new set. Flag any new set's pseudo-removal effects that don't fit the existing rule-set in `card_quality_scorer.py`; decide at audit time whether to extend the rules or accept the omission. Medium-low confidence requires an explicit per-new-set classification audit as part of the per-set onboarding checklist (Phase 10b scope item to formalize). |
| **0.5 pseudo-removal fractional weight** (applied to `is_pseudo_removal: True` cards in `removal_eq` rollup; see `stage3_validate.py:299-300`) | Phase 7 first-cut value. Chosen as a defensible compromise between 0.0 (ignore pseudo-removal) and 1.0 (treat as full removal). No empirical derivation — the 0.5 is conventional. | **Low.** The 0.5 figure is not principled. Sets with strong pseudo-removal (a set pushing -3/-3 effects at common, or one where fight effects are reliably one-sided) may warrant a higher weight; sets with weak pseudo-removal (mostly -1/-1 effects against toughness-3+ creatures) may warrant a lower weight. **Cross-stage promotion via D10a-4 raises the stakes:** before §3e Decision 3, the 0.5 weight was Stage-1-internal (one consumer). As of D10a-4, it is consumed by Stage 1 `removal_eq`, the LP structural gate, and the §4.4 profiler observed-density calculation — three consumers on the same number. A miscalibrated weight now propagates across the full pipeline. | **Two-path mitigation — Anthony's call at §3a review.** Path A (Phase 10a-appropriate): lock 0.5 as the cross-stage value, document the low-confidence assessment here, and flag the weight for empirical re-derivation as a Phase 11 / per-set onboarding task. Path B (heavier, out of Phase 10a scope): redesign Stage 1 to emit actual `removal_eq` weight per card per pseudo-removal subtype (e.g., -3/-3 = 0.7, tap-down = 0.4, -1/-1 = 0.3) rather than a single boolean × fixed weight. Path B is explicitly a Phase 10b+ item. Path A is the recommended Phase 10a action, with Path B enqueued. Re-derivation rule (for Path A's Phase 11 task): for a new set, collect N pseudo-removal cards classified by subtype, evaluate each against Anthony's reference decks, compute the fractional credit that makes `removal_eq` targets match observed deck-building behavior, treating 0.5 as the prior. |

### Cross-stage dependency note

The 0.5 pseudo-removal weight is consumed by three downstream systems: Stage 1's deck-level `removal_eq` rollup (`stage3_validate.py:294–301`), the LP's removal structural gate (which reads `removal_eq` as the deck-level metric), and the §4.4 profiler's observed-density-vs-§3e-prior comparison (per D10a-4). A change to this value cascades across all three. Any §3a outcome that recommends adjusting the 0.5 weight must be coupled with a coordinated update across all three consumers in a single brief amendment — patching piecemeal is a calibration-drift risk. This dependency was introduced by §3e Decision 3 (D10a-4, filed 2026-05-28); before that, the 0.5 weight was Stage-1-internal.

### Reading the result

Per brief line 80: Anthony reviews this table and calls one of three outcomes:
- **(a) Proceed as planned.** The three-filter screen serves as the floor with documented caveats. Phase 10a continues.
- **(b) Remediate.** The audit is a blocker and §3a expands into a coefficient-redesign step before §4 progresses.
- **(c) Rescope the screen's role.** E.g., demote from "objective floor" to "advisory annotation" until N≥2 calibrated sets provide empirical grounding for set-conditional coefficients.

**Audit summary for Anthony's review.** Eleven features audited. High-confidence: ALPHA_CLASS (1). Medium-high: ALPHA_EVASION, ALPHA_MODAL, PIP_PENALTY (3). Medium: ALPHA_CA, ALPHA_SINK, ALPHA_DEF, SMALL_BODY_PENALTY_WEIGHT, is_removal (5). Medium-low: is_pseudo_removal (1). Low: 0.5 pseudo-removal weight (1).

No single high-impact feature scores "low" except the 0.5 weight, which is peripheral enough that Path A (lock-and-defer) is the appropriate Phase 10a response. The medium-confidence coefficients (ALPHA_CA, ALPHA_SINK, ALPHA_DEF) carry format-speed and archetype-distribution dependencies that are inherent to any per-set calibration approach — they would need re-derivation for any set that differs dramatically from SOS's pacing. The flag-only mitigation for each means these dependencies are monitored at §5, not pre-addressed.

**Outcome entry pending.** D10a-5 (§3a outcome) filed after Anthony's verdict.

---

## §3b-i — Generalization-Test Set Methodology and Bias-Assessment Template

**Purpose.** Pre-event apparatus for evaluating any non-SOS set Anthony plays as a §5 acceptance-test target. Committed before the profiler runs on any candidate set (per the §3b-ii selection-bias constraint). §3b-ii fills in the template for a specific set once Anthony plays a non-SOS Arena sealed event.

### What §3b-i is and isn't

**Is.** A filter-and-documentation apparatus: given a candidate non-SOS set, assess whether it meets the structural requirements for a valid §5 anchor and document residual bias so §5 results are interpreted with the right epistemic weight.

**Isn't.** A filter for finding a "bias-free" set. Per R3, training-data exposure on any publicly released set is unavoidable; §3b's job is to *document residual bias*, not eliminate it.

**Isn't.** A scoring system. The go/no-go signal is a minimum-bar check, not a ranking. The first candidate that meets the bar is the §5 anchor — we don't wait for a "better" candidate.

**Cross-reference.** §3a audits Stage 1 `base_quality` for SOS-coefficient bias (the screen's internals). §3b-i/§3b-ii audit the candidate test set for training-data bias (the profiler's externals). Parallel structure; different layers.

---

### Selection criteria

Four criteria. Two are **gating** (§1.2 sealed event volume, §1.3 reference-deck confidence): failing either is NO-GO. Two are **informational** (§1.1 recency, §1.4 divergence): both are always recorded and shape §5 interpretation, but neither alone disqualifies a candidate.

#### §1.1 — Recency relative to frontier-model training cutoff

**What this measures.** How much the profiler model (Opus 4.6 at brief commit) likely ingested set-specific content during training.

**Operational definition.** Compare the set's release date to the model's published training-data cutoff.
- **High exposure.** Set released ≥ 9 months before the model's cutoff. Tier lists, draft guides, Limited Resources coverage, Reddit threads, and 17Lands data have had time to enter training corpora.
- **Lower exposure.** Set released < 9 months before cutoff, or after cutoff.

**Minimum bar.** Informational — never gating. Every public set has some exposure (R3). The bucket annotates §3b-ii and shapes §5 result interpretation; it does not gate candidacy.

**What to record in §3b-ii.** Set release date, model training cutoff used for comparison (with citation), bucket assignment, one-sentence rationale.

**Probe.** "If this set were never released and the model had to guess archetypes from card-by-card oracle text alone, how different would the answer be from what it produces now?" If the answer is "probably very different," exposure is high.

---

#### §1.2 — Anthony's sealed event volume

**What this measures.** Whether Anthony has enough lived experience to have a defensible reference deck.

**Operational definition.** Count Arena sealed events Anthony has played in this set.

**Minimum bar.** **≥ 3 sealed events.** Below three, sample-of-one drift dominates and the reference deck is undermined by limited exposure. Three is a pragmatic floor, not a statistical claim — Anthony can validate or tune it at §3b-i commit time.

**What to record in §3b-ii.** Number of events played, individual event records (W-L), qualitative notes on archetype distribution across events.

**Probe.** "Has Anthony seen enough pools to know which archetypes show up regularly vs. which are open?"

**Edge case.** If Anthony has played only 2 events but feels the archetype landscape is well-understood from those 2 events, §3b-ii records the deviation, Anthony explicitly approves the override in the decision log, and the assessment proceeds. This is a documented override, not a silent relaxation.

---

#### §1.3 — Reference-deck confidence

**What this measures.** Whether Anthony has a defensible, committed-to build for the specific pool serving as the §5 calibration anchor.

**Operational definition.** Three sub-checks on the nominated pool:
- **Build is recorded.** Via Arena replay, screenshot, or written deck list. Recall-from-memory is not enough.
- **Build is defended.** Anthony can articulate why he chose the archetype, splash colors, and 23rd-card cuts.
- **Record is non-disastrous.** Deck achieved ≥ 3 wins (the Arena sealed floor for "this was a real run, not a tilt punt"). 7-2 builds are stronger than 3-3 builds but both clear. 1-3 builds do not.

**Minimum bar.** All three sub-checks pass on the nominated pool.

**What to record in §3b-ii.** Pool source (event ID or date), deck list, final record, one-paragraph build rationale from Anthony.

**Probe.** "If the profiler disagrees with this deck on archetype call or card inclusion, would Anthony defend his build or update toward the profiler?" If "defend," it's a calibration anchor.

---

#### §1.4 — Expected divergence from public-consensus builds

**What this measures.** The risk that Anthony's reference deck and the consensus deck the profiler can recall from training are the same deck — in which case §5 agreement is uninformative.

**Operational definition.** Anthony assesses qualitatively how idiosyncratic his pool and build were.
- **Convergent.** Obvious archetype direction; Anthony's build matches what any reasonable player or LR/17Lands consensus would build. Expected leakage: high.
- **Mildly divergent.** Defensible secondary archetype or unusual splash; Anthony chose the less-obvious build. Expected leakage: moderate.
- **Strongly divergent.** Anthony's build deviates from public consensus on archetype, color pair, or a load-bearing card-inclusion call. Expected leakage: low.

**Minimum bar.** Any bucket qualifies. The bucket gates how §5 results are interpreted:
- Convergent → A2 hits matching consensus are weak generalization evidence; A3/A4 carry the signal.
- Mildly divergent → A2 hits provide moderate evidence; A3/A4 still load-bearing.
- Strongly divergent → A2 hits on Anthony's idiosyncratic build are strong evidence the profiler is reasoning, not regurgitating.

**What to record in §3b-ii.** Bucket assignment, one-paragraph rationale, explicit annotation for §5 interpretation.

**Probe.** "If I asked five Arena sealed players to build this pool, would 4 of them produce Anthony's deck?" If yes: convergent. Split ~50/50: mildly divergent. Most would build differently: strongly divergent.

**Calibration-authority caveat.** Consistent with Anthony's project-wide calibration-authority status: if the profiler disagrees with Anthony on a strongly-divergent pool, the profiler is wrong by definition for §5 purposes.

---

### Bias risk assessment template (fillable in §3b-ii)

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
List specific predictions about how training-data leakage will manifest in profiler output for this set.
Each prediction includes a falsifiable check that §5 results can confirm or deny.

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
- D10a-<N>: Selected <set CODE> as §5 calibration target. §1.1–§1.4 assessments above. Filed <YYYY-MM-DD>, Anthony confirmed via <chat / Cowork session>.
```

**Notes on the template.**

- The **predicted bias patterns** section is the load-bearing piece. Predictions filed before the profiler runs protect against hindsight bias; predictions filed after seeing profiler output do not. The §3b-ii constraint ("§3b-ii completes BEFORE the profiler runs on the set in §5") exists to protect exactly this.
- The template **does not** require Anthony to predict the profiler's archetype calls. It requires predicting the **leakage shape** — what types of outputs will reflect training-data exposure vs. card-text reasoning.
- The template intentionally **allows GO with significant divergence** between Anthony's build and consensus. Strong divergence is the most informative §5 case; it's not a disqualifier.

---

### Execution checklist for §3b-ii

When Anthony plays a candidate non-SOS sealed event and wants to evaluate it as a §5 anchor:

```
[ ] 1. Anthony confirms intent to evaluate set <CODE> as §5 anchor.
       Output: one-line statement in chat or Cowork session.

[ ] 2. Confirm §3b-i exists in phase_10a_investigation.md.
       Validator check: file present, §3b-i section present with selection criteria, template, and checklist.

[ ] 3. Fill §3b-ii "Set identity" table.
       Inputs: set code, release date (from Scryfall or wizards.com), model training cutoff
       (from Anthropic published docs; if unpublished, estimate and annotate).

[ ] 4. Fill §3b-ii "Anthony's experience with the set" table.
       Inputs from Anthony: event count, individual records, aggregate win rate.
       STOP CHECK: if §1.2 fails (events < 3 and no override), mark NO-GO and exit checklist.

[ ] 5. Fill §3b-ii "§5 calibration-anchor pool" table.
       Inputs from Anthony: nominated pool, deck list, record, build rationale.
       STOP CHECK: if §1.3 fails (deck not recorded, not defended, or record < 3 wins), mark NO-GO and exit checklist.

[ ] 6. Fill §3b-ii "Divergence assessment" table.
       Anthony assesses §1.4 bucket. Code documents.

[ ] 7. Fill §3b-ii "Predicted bias patterns" table.
       Minimum: 2 predicted biases (P1, P2). Each paired with a falsifiable §5 check.
       Two is the floor — zero predictions leave no baseline; one can't surface diverse leakage shapes.
       Anthony or Code may add more if the set warrants it.

[ ] 8. Fill §3b-ii "Mitigation actions if bias materializes" table.
       One row per predicted bias from step 7.

[ ] 9. Compute go/no-go.
       GO if §1.2 and §1.3 both clear. Otherwise NO-GO with documented blocking reason.

[ ] 10. File §3b-ii decision-log entry in phase_10a_decisions.md with D10a-<N> identifier.

[ ] 11. Commit phase_10a_investigation.md §3b-ii + phase_10a_decisions.md to the
        phase-10a-profiler-production worktree branch.

[ ] 12. Confirm with Anthony that §5 is now unblocked (or remains blocked pending another event if NO-GO).
```

**Time estimate.** 30–60 minutes wall-clock assuming Anthony provides inputs synchronously and the pool's deck list is accessible. Step 7 (predicted biases) is the most time-intensive part.

**Who runs the checklist.** Either Claude Code (in a kickoff session for §3b-ii, with Anthony providing inputs interactively) or Anthony directly (filling the template in Cowork, then handing §3b-ii to Code for commit).

---

### Coupling to §5 acceptance criteria

All A1-A6 acceptance criteria remain binary. §3b-i does not modify pass/fail computation for any criterion. What it changes is the **epistemic weight** of each result:

- **A1 (edit-pass time).** Independent of §3b-i bucket.
- **A2 (archetype recall ≥4/5).** A2 PASS on a convergent-bucket pool is weak generalization evidence (profiler may be recalling consensus); on a strongly-divergent pool, A2 PASS is strong evidence of reasoning.
- **A3 (structural-prior alignment ≥3/4).** Largely independent of §1.4. §1.1 exposure bucket annotates A3 interpretation: high-exposure sets may show priors leaked from public guides (a candidate P2-style prediction).
- **A4 (no individual error >3.0).** Independent.
- **A5 (cost ceiling).** Independent.
- **A6 (audit-trail integrity).** Independent.

---

## §3b-ii — Bias risk assessment for set TMT

#### Set identity
| Field | Value |
|---|---|
| Set code | TMT |
| Set name | Teenage Mutant Ninja Turtles (Universes Beyond) |
| Release date | 2026-03-03 (MTG Arena launch); tabletop late Feb–early Mar 2026 (sources vary 2026-02-24 to 2026-03-06) |
| Profiler model | claude-opus-4-6 |
| Model training cutoff | 2025-08 (training-data cutoff; reliable knowledge cutoff May 2025) — per Anthropic models overview, platform.claude.com/docs/en/about-claude/models/overview |
| Set position vs. cutoff | **Lower exposure** (per §1.1) — strongest sub-case: released ~7 months *after* the model's training-data cutoff (fully post-cutoff) |
| Exposure rationale | The model cannot have ingested any TMNT-specific community content, tier lists, draft guides, or 17lands data — all of it postdates the Aug 2025 cutoff. Residual training-data exposure is structurally near-zero. |

#### Anthony's experience with the set
| Field | Value |
|---|---|
| Sealed events played | 3 |
| Event records | 7-1, 1-2, 1-2 |
| Aggregate sealed win rate | 9-5 = 64.3% |
| §1.2 minimum bar clears? | **Yes** (3 events ≥ 3 floor) |

#### §5 calibration-anchor pool
| Field | Value |
|---|---|
| Pool source | TMNT "Set Collector's Box" sealed event, **2026-03-13 → 2026-03-15** (Untapped.gg) |
| Pool record | 7-1 |
| Reference deck list | Inline below (40 cards: 23 nonland + 17 land) |
| Build rationale | See paragraph below (Anthony-confirmed) |
| §1.3 minimum bar clears? | **Yes** — build is recorded (full list), defended (rationale below), record 7 wins ≥ 3-win floor |

**Reference deck (40):**
```
// Lands (17)
8 Plains
7 Swamp
1 Foot Headquarters
1 Northampton Farm
// Spells (23)
1 Make Your Move
1 April O'Neil, Kunoichi Trainee
1 Dimensional Exile
1 High-Flying Ace
1 Jennika, Bad Apple Big Sister
1 The Last Ronin's Technique
1 Leonardo, Big Brother
1 Lita, Little Orphan Amphibian
1 Quintessential Katana
1 Turncoat Kunoichi
1 Uneasy Alliance
1 The Cloning of Shredder
1 Dream Beavers
1 Insectoid Exterminator
1 South Wind Avatar
1 Don & Leo, Problem Solvers
1 EPF Point Squad
1 Foot Elite
1 Foot Ninjas
1 Karai, Future of the Foot
2 Mechanized Ninja Cavalry
1 Putrid Pals
```

**Build rationale (Anthony-confirmed):** Black-White, built around the **sneak** and **Alliance** mechanics and their interplay with enters-/leaves-the-battlefield triggers — a synergy/value shell, not a goodstuff midrange pile. Anthony's key read: **sneak and Alliance work well together**, and *Don & Leo, Problem Solvers* was included specifically as support for the Alliance cards. **Foot Mystic (3 copies) was cut for mana-cost / curve-preservation reasons** — at most one copy was ever in contention, and the first cards off the deck to make room would have been *High-Flying Ace* or *April O'Neil, Kunoichi Trainee*. The cut is a curve decision, not a rejection of the synergy.

**Full pool — non-deck cards (sideboard / pool remainder), for §5 archetype-support context:**
```
1 Negate, 1 Escape Tunnel, 2 Bespoke Bō, 1 Buzz Bots, 1 Donatello, Turtle Techie,
1 Fugitive Droid, 1 Kitsune's Technique, 1 Retro-Mutation, 2 Sewer-veillance Cam,
2 Stockman, Mad Fly-entist, 3 Utrom Scientists, 2 Bebop, Warthog Warrior, 3 Foot Mystic,
2 Tunnel Rats, 2 Bot Bashing Time, 2 Jennika's Technique, 1 Manhole Missile,
1 Mutant Town Musicians, 1 Old Hob, Alleycat Blues, 2 Raphael, Tough Turtle,
1 Rock Soldiers, 1 Spicy Oatmeal Pizza, 1 Zog, Triceraton Castaway, 1 Cowabunga!,
2 Frog Butler, 1 Guac & Marshmallow Pizza, 1 Michelangelo, Game Master,
2 Mutant Chain Reaction, 1 Novel Nunchaku, 1 Party Dude, 1 Primordial Pachyderm,
1 Ragamuffin Raptor, 1 Saved by the Shell, 2 Zoo Escapees, 1 Baxter Stockman,
2 Pizza Face, Gastromancer, 1 Slithering Cryptid, 1 Tainted Treats, 1 Omni-Cheese Pizza
```

#### Divergence assessment
| Field | Value |
|---|---|
| §1.4 bucket | **Mildly divergent** |
| Divergence rationale | Anthony's read: handed the same pool, ~50/50 of competent players would land here. The mild divergence is driven by **recognizing the sneak + Alliance synergy** as the deck's spine (and supporting it with cards like *Don & Leo, Problem Solvers*) rather than defaulting to a BW goodstuff pile — a non-obvious construction call, not a different color pair. |
| Implication for §5 interpretation | A2 (archetype recall) hits provide **moderate** generalization evidence; A3/A4 structural-prior alignment remain the **load-bearing** signal. Compounded with §1.1 post-cutoff status, any A2 match is more likely reasoning than recall. |

#### Predicted bias patterns
> **Note on a post-cutoff set:** the usual leakage logic inverts. Because TMNT postdates the training cutoff, expected leakage is near-zero, so these predictions are framed as *confirmations of the near-zero-leakage expectation* — each falsifiable check is designed to catch an unexpected leakage pathway if one exists, and otherwise to confirm reasoning-from-text.

| # | Predicted bias | Falsifiable check at §5 time |
|---|---|---|
| P1 | Profiler will identify archetypes **functionally from card text** (e.g., "BW sacrifice / leaves-the-battlefield") and will **not** use TMNT community shorthand or tier-list meta claims it could only obtain from post-March-2026 content. | Scan profiler output for TMNT-specific community archetype names or meta assertions not derivable from oracle text. Presence → unexpected leakage pathway (investigate before trusting A2). Absence → confirms reasoning-from-text. |
| P2 | Set-keyword comprehension rests **entirely on reminder text**. TMNT keywords (**sneak**, **Alliance**, and the enters-/leaves-the-battlefield trigger theme) were never in training, so expect occasional mis-weighting of a keyword's sealed impact — and, critically, possible failure to recognize the **sneak + Alliance interaction** that anchors the reference deck, since that synergy isn't stated in any single card's text. | Inspect archetype/structural reasoning touching sneak / Alliance / ETB-LTB cards. Does the profiler surface the sneak+Alliance synergy from card text alone? Nuanced power-level claims beyond what reminder text supports → leakage; missing the cross-card synergy → expected post-cutoff reasoning limit (a genuine generalization test of A2). |
| P3 | Per-color-pair **removal-density priors fall back to generic "average sealed"** values rather than TMNT-specific counts — the same failure mode as the Phase 9 Prismari removal error (2.0). | Compare profiler's per-color-pair removal estimate to TMNT's actual common+uncommon removal count (A3/A4 territory). Systematic deviation → generic-prior fallback. |

#### Mitigation actions if bias materializes
| Predicted bias # | Mitigation if confirmed at §5 |
|---|---|
| P1 | If community terminology appears, investigate the leakage pathway (training refresh / tool use) before trusting A2; if absent (expected), A2 proceeds under "mildly divergent + post-cutoff" weighting. |
| P2 | Keyword-comprehension misses logged as profiler-prompt additions for Phase 10b (set-specific keyword priors); downweight any A2/A3 miss attributable purely to keyword novelty. |
| P3 | A3/A4 removal-density errors routed to §4.4 color-pair prior re-derivation in Phase 10b — same routing as the Phase 9 Prismari finding. |

#### Go/no-go signal
| Field | Value |
|---|---|
| §1.1 (informational, never gates) | **Lower exposure** (post-cutoff) |
| §1.2 clears? | **Yes** (3 events) |
| §1.3 clears? | **Yes** (7-1 anchor, recorded + defended) |
| §1.4 (informational, never gates) | **Mildly divergent** |
| **Overall go/no-go** | **GO** |
| If NO-GO, blocking reason | N/A |
| If GO, residual bias summary | TMNT is fully post-cutoff, so training-data leakage is structurally near-zero. The dominant epistemic risk for §5 is **not** leakage but **generic-prior fallback (P3)** on structural axes. A2 carries moderate weight (mild divergence, reinforced by post-cutoff); A3/A4 are load-bearing. This is the cleanest generalization test available to the project — the post-cutoff/volume/confidence alignment that normally cannot be had simultaneously. |

#### Decision log entry
- **D10a-9:** Selected **TMT (Teenage Mutant Ninja Turtles)** as the §5 calibration target. §1.1 Lower-exposure (post-cutoff, ~7 mo after the Aug 2025 training cutoff); §1.2 3 sealed events (7-1, 1-2, 1-2) clears the ≥3 floor; §1.3 7-1 BW sneak/Alliance anchor deck (recorded + defended) clears; §1.4 mildly divergent. Overall **GO**. Filed 2026-06-05, Anthony confirmed via Cowork session 2026-06-04.

---

## §3c — Opus Production Cost and Cadence Estimate

**Purpose.** Confirm that production Opus 4.6 profiler runs fall within the A5 cost ceiling ($500/year) at any reasonable cadence. Determine whether §3d (chunked Sonnet evaluation) triggers.

### Phase 9 baseline run metrics

Phase 9 ran the full 220-card SOS profiler via the `claude` CLI with Opus 4.6 and extended thinking (budget_tokens=12,000 per D6).

| Metric | Value | Notes |
|---|---|---|
| Set size | 220 unique cards | From `phase_9_sos_cards.json` (6 pools, deduped per D5) |
| Wall-clock time | 27.6 min (1,653.5 s) | `claude_opus_4_6_sos_20260521T163320Z.json` `_elapsed_seconds` |
| Input size (prompt + cards) | ~130,581 bytes (14,608 prompt + 115,973 cards) | `phase_9_profiler_prompt.md` + `phase_9_sos_cards.json` file sizes |
| Est. input tokens | ~32,645 | Estimated: 130,581 bytes / 4 chars-per-token |
| Thinking tokens (billed at input rate) | +12,000 | Extended thinking budget from D6 |
| Billed input tokens (total) | ~44,645 | Prompt + card data + thinking |
| Est. output tokens | ~18,368 | Estimated: 73,473-char raw output / 4 chars-per-token |

**Token count caveat.** Phase 9 ran via the `claude` CLI, which does not expose API-level `usage` metadata in the runner output. These are estimates from file sizes / character counts. Actual billing may differ. **Current Anthropic Opus 4.6 pricing should be verified against the Anthropic pricing page before committing final numbers.** The estimates below use $15/1M input, $75/1M output as illustrative pricing.

**Phase 10a prompt inflation.** The Phase 10a v2 prompt will embed the §3e prior table + adjustment heuristics + §3a cross-stage dependency note — approximately 10–20% larger than Phase 9's prompt. Adjusted billed input estimate: ~49,000 tokens. Adjusted per-run total: ~$2.16.

### Cost per run

| Cost line | Calculation | Estimate |
|---|---|---|
| Input (incl. thinking) | 44,645 tokens / 1M × $15 | ~$0.67 |
| Output | 18,368 tokens / 1M × $75 | ~$1.38 |
| Per-run total (Phase 9 prompt) | — | **~$2.05** |
| Per-run total (Phase 10a v2 prompt) | ~10–20% input inflation | **~$2.16** |

### Cadence scenarios

| Cadence | Runs/year | Annual cost (at ~$2.16/run) | Under $500 A5 ceiling? |
|---|---|---|---|
| 1 per Standard set release (~4 sets/year) | 4 | ~$8.64 | **Yes** |
| 1 per all-rarity release (~10/year incl. supplemental) | 10 | ~$21.60 | **Yes** |
| Monthly (12/year) | 12 | ~$25.92 | **Yes** |
| Bi-weekly (26/year) | 26 | ~$56.16 | **Yes** |
| Weekly (52/year) | 52 | ~$112.32 | **Yes** |
| Every new set + acceptance reruns (est. 10–15/year) | 15 | ~$32.40 | **Yes** |

### §3d trigger assessment

**§3d does NOT trigger.** At every reasonable per-set calibration cadence (including weekly), annual cost is well under the $500/year A5 ceiling. Even at a 10× cost estimate error, the most aggressive cadence (~$1,123/year at weekly) would be the only breach — and weekly profiler runs are not a realistic production workflow.

**Recommendation for Anthony's A5 selection.** The §3c table shows cost is not a binding constraint at any realistic cadence. Anthony's A5 selection is confirmed at $500/year (already set at brief commit). No cadence adjustment needed.

---

## §3e — Color-Pair Removal-Density Priors (Deepened)

**Purpose.** Set-agnostic baseline of expected per-color-pair removal density, embedded directly into the §4.4 prompt template as structural priors the profiler reasons against. These are MTG color-identity heuristics, not SOS-specific assumptions.

**Bucket → slot-count mapping (approved D10a-1, 2026-05-28).**

| Bucket | Typical slot range (23-card sealed maindeck) |
|---|---|
| low | 1–2 slots |
| low-medium | 2–3 slots |
| medium | 3–4 slots |
| medium-high | 4–5 slots |
| high | 5–6+ slots |

**Reassessments applied (all four approved by Anthony 2026-05-28, confirmed by Grok 2026-05-28; see D10a-1).** WG: medium → low-medium. UG: low-medium → low. RG: medium → low-medium. Bucket → slot-count conversion added.

### Color-pair removal-density prior table

| Color pair | Bucket | Typical slot range | Deepened rationale |
|---|---|---|---|
| **WU** | medium | 3–4 | White contributes conditional permanent answers — Pacifism/Banishing-Light-style auras and exile effects at common-uncommon, usually with restrictions like "tapped" or "non-Human." Blue contributes bounce (Unsummon-style) and counters, neither of which permanently removes a threat — both are tempo answers that trade card-for-time. Net removal density holds at "medium" only if tempo answers are credited toward the slot count, which they should be (the §4.4 use case is "how many spells in this deck can deal with an opposing threat," not "how many exile-or-destroy"). Adjust downward if the set pushes recursion-heavy or indestructible creatures at common-uncommon (bounce and counters lose value against either); adjust upward if W has unconditional permanent removal at common. |
| **WB** | high | 5–6 | Black contributes destroy effects ("destroy target creature" variants) and -X/-X spells at common-uncommon — the most consistent permanent-removal access of any color. White layers conditional exile that handles threats B can't (indestructible, recursion, planeswalkers in some sets). The styles complement rather than overlap, so WB typically has the densest answer suite in sealed: destroy + exile coverage at both common and uncommon. Adjust downward only if the set actively starves B of common removal, which is rare across sets. |
| **WR** | medium-high | 4–5 | Red contributes burn (damage-based removal, scaling with creature toughness — Lightning-Strike-tier at common in burn-heavy sets, Shock-tier in burn-light sets). White contributes conditional exile. The combination handles small-to-medium threats efficiently but degrades against high-toughness late-game creatures unless R has a Lightning-Strike-equivalent at common. Adjust upward if the set offers X-damage burn at common; adjust downward if R's common removal caps at 2 damage. |
| **WG** | low-medium | 2–3 | White's conditional exile is the only true permanent-removal access in this pairing. Green contributes fight effects (which require G to deploy a comparable creature to win the fight, effectively trading G's wincon creature for the opposing threat) and artifact/enchantment destruction (usually creature-irrelevant). WG removal density is structurally the lowest among W-paired archetypes — the archetype typically wins through combat math, big-creature tempo, lifegain triggers, or +1/+1 counter accumulation rather than attrition through answers. (Bucket reassessed from "medium" — see D10a-1.) Adjust upward if W has unconditional permanent removal at common or G has unconditional fight effects at common; adjust downward if W's removal is locked above common rarity. |
| **UB** | high | 5–6 | Black contributes destroy effects and -X/-X at high density. Blue contributes counters (situational, must be held up at instant speed) and bounce (tempo-only). The combination gives UB the broadest answer suite in sealed: permanent removal from B plus the ability to handle uncounterable/indestructible threats before they hit play through counters. Adjust downward if the set's U commons offer only hard-conditional counters (counter-creature-only, counter-spell-only) that can't reliably hold up mana for. |
| **UR** | low | 1–2 | Red contributes burn; blue contributes neither permanent removal nor reliable tempo answers beyond bounce. UR is structurally the lowest-removal-density allied color pair — Prismari-style archetypes are pressure-based by necessity rather than preference. The archetype typically trades the removal axis for spell-velocity (cantrips, spells-matter triggers, looting), which is why UR commonly leans into "spells-matter" mechanics. **Phase 9's Prismari removal error 2.0** was the profiler over-estimating this prior; this row is the calibration target for §4.4. Adjust upward if the set offers X-damage burn at common or U has an atypical permanent removal common; adjust downward if R's common burn caps at 2 damage. |
| **UG** | low | 1–2 | Green contributes fight effects (toughness-dependent) and artifact/enchantment destruction (usually creature-irrelevant). Blue contributes bounce and counters (tempo-only). Combined, UG removal density is low — both halves contribute conditional or tempo answers rather than permanent removal. The archetype's wincon is typically ramp-into-big-threat or tempo-counter-into-evasion, not attrition through removal. (Bucket reassessed from "low-medium" — see D10a-1.) Adjust upward if G has unconditional fight effects at common or U has permanent removal at common; adjust downward if both colors' answers are locked above common rarity. |
| **BR** | high | 5–6 (often 6+) | Black contributes destroy effects and -X/-X; red contributes burn. Both halves are removal-heavy at common, and the styles complement: B kills high-toughness creatures R can't burn; R answers indestructible at sorcery speed via lethal burn. BR is the textbook densest removal pair in sealed — typically 5–6 slots in a competently-built deck without straining the curve, and 6+ in removal-heavy sets. Adjust downward only if the set pushes BR toward aggression-via-evasion (menace tribal, sacrifice-with-creature-payoff) and shifts removal slots into creature slots. |
| **BG** | medium-high | 4–5 | Black contributes destroy effects and -X/-X at common-uncommon. Green adds creature pressure but contributes essentially no removal beyond fight effects (which compete with green's wincon-creature slots) and artifact/enchantment destruction (usually creature-irrelevant). BG's removal density is approximately B's solo removal density, not summed across two colors — green's contribution to the answer suite is near-zero. The "medium-high" bucket is defensible only because B alone is high-density; reassess to "medium" if the set's B common removal is conditional (sorcery-speed only, or "destroy non-token" style limitations). |
| **RG** | low-medium | 2–3 | Red contributes burn at common (damage-based, capped by creature toughness). Green adds creature pressure and ramp but contributes no permanent removal beyond fight effects. RG's removal density is approximately R's solo removal density. (Bucket reassessed from "medium" — see D10a-1; coupled to WG reassessment to maintain consistency: both pairs have exactly one color contributing removal.) Adjust downward if R is burn-light at common (Shock-tier only); adjust upward if the set pushes R toward X-damage burn or unconditional combat-trick removal at common. |

### Set-agnosticism reminder and adjustment heuristics

These are baseline priors, not claims about any specific set. The §4.4 prompt instructs the profiler to start from these priors and adjust based on observed Scryfall card text.

**Six adjustment signals for the §4.4 prompt template:**

1. **Unusual common removal slot.** If a color carries a removal effect at common that's outside its color-identity baseline (e.g., U with permanent removal at common, G with unconditional creature removal at common), every prior involving that color shifts upward.

2. **Compressed common removal.** If a color's typical removal access is restricted to higher rarities (e.g., B's common removal is "destroy creature with power 2 or less" only), every prior involving that color shifts downward.

3. **X-damage burn at R common.** This single card type meaningfully shifts WR, UR, BR, RG, and mono-R priors upward, because X-damage scales with mana and removes the toughness cap on burn-based removal.

4. **Common mass removal (Grok-sourced, 2026-05-28).** A Pyroclasm-equivalent at common shifts every prior involving that color upward by ~0.5–1.0 slot. The shift is per pair containing that color — not across all colors.

5. **Pseudo-removal density (Grok-sourced, 2026-05-28).** -1/-1 counters, freeze/tap-down effects, "can't attack or block" enchantments, and fight effects credit at **0.5 fractional slot each** when they appear at common/uncommon density. This matches Stage 1's `removal_eq` weighting convention (hard removal 1.0, pseudo-removal 0.5 per D10a-4) and prevents the profiler from either ignoring these effects or double-counting them as full removal.

6. **Tribal/keyword-conditional removal (Grok-sourced, low priority).** "Destroy target creature with menace" etc. only contributes meaningful density if the format has enough matching creatures. Flag only if the profiler observes multiple such cards; a single conditional card doesn't move the prior.

**One downgrade signal (Grok-sourced, 2026-05-28).** Over-crediting tempo answers in pairs with recursion or indestructible themes. WU and UB: their bucket counts assume bounce + counters can functionally handle threats, but recursion ("return target creature card from your graveyard to the battlefield") and indestructible payoffs at common invalidate this assumption. When the profiler observes recursion or indestructible density at common, emit a separate flag: "WU/UB density estimate may be over-counted due to recursion/indestructible mechanics."

All signals are observable from Scryfall oracle text — compatible with R3 (keeping the adjustment process independent of training-data tier lists).

---

## §3f — Profiler Infrastructure Design

**Purpose.** Lock the module structure before §4.1 implementation begins. No production code in §3f — that's §4.1.

### Four properties → concrete design decisions

**Property 1: Programmatic invocation**

Entry point: `profiler/run_profiler.py`

```
CLI: python -m profiler.run_profiler --set <SET_CODE> --model <MODEL_ID>
     [--prompt-version v2] [--output-dir phase_10a_profiler_outputs] [--force-refresh]
```

- Delegates ingest to `stage1_card_loader.py` — no duplicate Scryfall access logic.
- Card data passed to prompt: **slim representation** (name, oracle_text, mana_cost, type_line, rarity only — no quality scores, no is_removal flags). The profiler reasons from raw card text, not Stage 1 scores.
- Output writes to `<output_dir>/<set>_<model>_<timestamp>.json` with run metadata + parsed profiler output.
- `_meta` in output JSON records: prompt_template_version, schema_version, model_id, set_code, generated_at, elapsed_seconds, billed_tokens (if available from API response).

**Property 2: Schema-validated output**

Schema file: `profiler/schema/profiler_output_v1.json` (JSON Schema draft-07).

Schema captures the Phase 9 structure, extended for Phase 10a:
- `archetypes[]`: name, color_pair, tier, expected_structural (removal_density, curve_target, archetype_density, role_notes), low_confidence_flags
- `card_assignments[]`: card_name, archetype_affinities (multi-valued per D1), is_must_include_candidate_for (array), notes
- `_meta`: prompt_template_version, schema_version, model_id, set_code, generated_at, elapsed_seconds

Validation in `profiler/validate.py`: called immediately after API response parse. On failure: one retry (same prompt). If second attempt also fails: write `<output_dir>/<set>_<model>_<timestamp>_SCHEMA_FAIL.txt` and raise `ProfilerSchemaError`.

**Property 3: Retry and error handling**

In `profiler/validate.py::retry_api_call()`:

- Transient errors (rate limit 429, timeout, 5xx): retry up to 2 times with exponential backoff (15s, 30s).
- Hard errors (4xx except 429, empty response after retries): write entry to `<output_dir>/run_audit.log` and raise.
- Token-cost logging: `usage` field from API response (input_tokens, output_tokens, cache_read_input_tokens if applicable) written to `run_audit.log` and embedded in output JSON `_meta._usage`.
- Thinking budget: carry forward Phase 9 D6 value of `budget_tokens=12000` as a configurable parameter (`--thinking-budget`, default 12000).

**Property 4: Versioned + cached + reproducible**

In `profiler/cache.py`:

Cache key components:
- `prompt_template_version` (e.g., "v2") — version string, not full prompt content
- `schema_version` (e.g., "v1")
- `model_id` (e.g., "claude-opus-4-6")
- Sorted card list: `"|".join(sorted(f"{card.name}|{card.oracle_text}" for card in cards))`

Cache key = SHA-256 hex of the joined string.

Cache storage: `<output_dir>/.cache/<first-8-chars-of-key>.json`

Rationale for version-string (not full prompt hash): prompt content can be inspected directly; a prompt version bump (v2 → v3) explicitly invalidates cache without requiring content-level diffing. Re-running identical inputs (same set code + model + prompt version + card text) reads from cache.

### File layout with function signature sketch

```
profiler/
    __init__.py
        # exports: run_profiler (main), build_prompt, validate_output
    
    run_profiler.py
        def main(set_code, model, prompt_version="v2", output_dir="phase_10a_profiler_outputs",
                 thinking_budget=12000, force_refresh=False) -> dict
        def _write_output(output_dict, run_meta, output_dir, set_code, model) -> Path
        def _log_cost(usage, run_meta, output_dir) -> None
    
    prompt_builder.py
        def load_template(version: str) -> str
            # Reads profiler/prompts/profiler_prompt_<version>.md
        def format_cards_for_prompt(cards: list[dict]) -> str
            # Returns slim JSON: [{name, oracle_text, mana_cost, type_line, rarity}, ...]
        def build_prompt(cards: list[dict], template: str) -> str
            # Interpolates formatted card list into template
        def compute_cache_key(set_code, model, prompt_version, schema_version, cards) -> str
            # SHA-256 of (prompt_version + "|" + schema_version + "|" + model + "|" + sorted card text)
    
    validate.py
        def load_schema(version: str = "v1") -> dict
            # Loads profiler/schema/profiler_output_v<version>.json
        def validate_output(output: dict, schema: dict) -> tuple[bool, list[str]]
            # jsonschema validation; returns (is_valid, error_list)
        def retry_api_call(client, prompt, model, thinking_budget, max_retries=2) -> tuple[str, dict]
            # Exponential backoff on transient errors; returns (raw_text, usage_metadata)
            # Raises ProfilerAPIError after max_retries; writes to run_audit.log
    
    cache.py
        def cache_path(cache_key: str, output_dir: str) -> Path
        def cache_hit(cache_key: str, output_dir: str) -> bool
        def read_cache(cache_key: str, output_dir: str) -> dict
        def write_cache(cache_key: str, output: dict, output_dir: str) -> None
    
    schema/
        profiler_output_v1.json     # JSON Schema draft-07 definition
    
    prompts/
        profiler_prompt_v2.md       # v2 prompt with §3e priors embedded (§4.4 deliverable)
```

### Dependency on `stage1_card_loader.py`

`run_profiler.py` calls into `stage1_card_loader.py` to retrieve the set's card list. The profiler uses a slim representation (name, oracle_text, mana_cost, type_line, rarity) — if Stage 1 loader returns full `ScoredCard` objects, `prompt_builder.format_cards_for_prompt()` strips to slim fields. No changes to Stage 1 loader unless its ingest access patterns don't support per-set loading by code (flag as a §4.1 touch if discovered).

### Dependency flow

```
stage1_card_loader.load_set(set_code)
        ↓ card list (full ScoredCard objects)
prompt_builder.format_cards_for_prompt()
        ↓ slim JSON card list
prompt_builder.build_prompt(cards, template)
        ↓ complete prompt string
prompt_builder.compute_cache_key(...)
        ↓ SHA-256 cache key
cache.cache_hit() → YES: cache.read_cache() → return cached output
cache.cache_hit() → NO:
        ↓
validate.retry_api_call(client, prompt, model, thinking_budget)
        ↓ (raw_text, usage_metadata)
json.loads(raw_text)
        ↓ parsed output dict
validate.validate_output(output, schema)
        ↓ (is_valid, errors) → if invalid: retry once; if still invalid: raise
run_profiler._write_output(output, meta, output_dir)
cache.write_cache(cache_key, output, output_dir)
run_profiler._log_cost(usage, meta, output_dir)
        ↓
return output dict
```

### Design decisions locked before §4.1

1. **Prompt template location**: `profiler/prompts/profiler_prompt_v2.md` (distinct from Phase 9's `phase_9_profiler_prompt.md`; Phase 9 prompt is not modified).
2. **Cache invalidation**: version string in key, not full prompt hash. Prompt version bump explicitly invalidates cache.
3. **Thinking budget**: 12,000 tokens (from Phase 9 D6), configurable via CLI parameter.
4. **Slim card format for prompt**: name + oracle_text + mana_cost + type_line + rarity only. No quality scores, no classification flags.
5. **`stage1_card_loader.py` is read-only for §4.1**: if it needs extension for profiler ingest, that's a separate flagged change with its own validator gate, per brief §4.1.

---

*§3b-ii: complete (TMNT/TMT, GO, D10a-9, 2026-06-05). §3d: not triggered per §3c verdict.*
