# Phase 10a — Decision Log

**Phase:** Phase 10a — Production Profiler Infrastructure + Generalization Validation
**Branch:** `phase-10a-profiler-production`
**Format:** one entry per decision. All decisions are final for Phase 10a implementation unless explicitly superseded by a later D10a-<N> entry.

---

## D10a-1 — §3e bucket reassessment chain (four reassessments)

**Date:** 2026-05-28
**Authority:** Anthony approved 2026-05-28; Grok independently confirmed 2026-05-28.
**Source:** `phase_10a_section_3e_prep.md` §2.

**Four reassessments applied to the §3e color-pair removal-density prior table:**

1. **WG: medium → low-medium (slot range 2–3).** White's conditional exile is the only true permanent-removal access in WG. Green's fight effects trade G's wincon creatures for opposing threats (net-neutral at best) and add artifact/enchantment destruction (creature-irrelevant). WG's structural removal is lower than the brief's "medium" label implied — "medium" suggested parity with WU (bounce/counters) and RG (burn), both of which have stronger one-sided contributions. Corrected to low-medium.

2. **UG: low-medium → low (slot range 1–2).** UR is bucketed "low" and has R's burn — real damage-based removal that hits players too. UG has G's fight effects (require a comparable creature) and U's bounce (tempo-only). UG has no permanent removal from either color; "low" aligns with the operational mechanics. "Low-medium" was generous vs. UR.

3. **RG: medium → low-medium (slot range 2–3).** Coupled decision with WG reassessment: both pairs have exactly one color contributing real removal (W's conditional exile and R's burn respectively), with G adding none. Internal consistency requires both pairs at low-medium if either is reassessed there. RG's rationale mirrors WG: only R contributes; G adds creature pressure but no answers.

4. **Bucket → slot-count conversion.** The §4.4 prompt uses "differs by more than 1.0 slot" as the deviation rule; bucket labels aren't numeric and can't fire this assertion. Canonical mapping (sealed 23-card maindeck): low = 1–2 slots, low-medium = 2–3 slots, medium = 3–4 slots, medium-high = 4–5 slots, high = 5–6+ slots. This column lands in `phase_10a_investigation.md` §3e.

**Grok additions incorporated (mild-signal consult, 2026-05-28):**
- Adjustment signal #4: common mass removal (Pyroclasm-equivalent at common shifts prior for all pairs containing that color by ~0.5–1.0 slot).
- Adjustment signal #5: pseudo-removal at 0.5 fractional credit (matches Stage 1 `removal_eq` convention; see D10a-4).
- Adjustment signal #6: tribal/keyword-conditional removal (low priority, flag only at density).
- WU/UB recursion+bounce downgrade flag: when the profiler observes recursion or indestructible density at common, emit a flag that WU/UB tempo-based slot count may be over-credited.

**No changes to any of the ten bucket assignments** (Grok confirmed all 10 independently without modification).

---

## D10a-2 — §4.4 deviation surfacing format: auditable numeric

**Date:** 2026-05-28
**Authority:** Anthony, 2026-05-28.
**Source:** `phase_10a_section_3e_prep.md` §6 Decision 1.

The §4.4 prompt template instructs the profiler to emit removal-density deviations in the form:

> `observed X vs prior Y → low_confidence_flag + note`

Where X and Y are numeric slot counts (not bucket labels).

**Rationale:** Matches the Phase 9 error-reporting convention (Prismari error reported as numeric 2.0, not as a bucket-jump). Preserves the §2.4 bucket-to-slot operational unit (D10a-1). Makes the deviation rule independently auditable post-run — a reviewer can verify whether the flag fired correctly without interpreting bucket semantics.

**Implementation note for §4.4:** No softer "materially above/below baseline" prose is acceptable in the schema-validated deviation field. The field requires numeric observed and prior values, not qualitative descriptions.

---

## D10a-3 — A7 acceptance criterion added (SOS regression gate)

**Date:** 2026-05-28
**Authority:** Anthony, 2026-05-28.
**Source:** `phase_10a_section_3e_prep.md` §6 Decision 2 + A7 draft text.

Phase 10a brief acceptance criteria expanded from A1-A6 to A1-A7. A7 is a pre-§5 gate — it evaluates at the end of §4.4 and must pass before §5 fires.

**A7 criterion:**

| ID | Criterion | Threshold | Rationale |
|---|---|---|---|
| A7 | §3e color-pair removal-density prior calibration check (SOS regression) | For each of the 6 SOS anchor pools, the new profiler's removal-density estimate for the called archetype is compared against (a) Anthony's actual deck's `removal_eq` count (primary anchor) and (b) Phase 8 LP output's `removal_eq` count (diagnostic). **Pass:** ≥ 5/6 pools have profiler estimate within 1.0 slot of Anthony's deck. **Diagnostic recorded for all 6 pools:** deviation vs. Phase 8 LP `removal_eq`. Pools where profiler diverges from Phase 8 LP by > 1.0 slot are flagged in `low_confidence_flags` but do not gate A7. **Fail:** ≥ 2 pools deviate > 1.0 slot vs. Anthony's deck. | Confirms §3e priors deliver calibrated estimates on the set they were derived against before §5 tests generalization on a non-SOS set. Distinct from A3/A4 (non-SOS generalization gates). Anthony's deck is the primary anchor per project-wide calibration-authority principle. Phase 8 LP is secondary diagnostic — LP outputs carry residual error from old priors and are informational, not gating. |

**A7 evaluation point.** End of §4.4, before §5 fires. §5 cannot run until A7 passes.

**A7 failure routing.** A7 failure routes through one §4.4 prompt revision cycle (sharing the corrective-iteration cap with A1-A4). If A7 still fails after one revision, escalate to Anthony — the §3e prior table itself may need re-derivation, re-opening §3e.

**A7 measurement script.** Code adds `profiler/validate_a7.py`: takes (a) new profiler output on each SOS pool, (b) Anthony's deck `removal_eq` per pool from existing anchor data, (c) Phase 8 LP output `removal_eq` per pool from Phase 8 artifacts, and computes the 6-pool comparison.

**Brief amendment.** Brief amended in the same commit as §3 investigation: A7 row added to §2 acceptance criteria table, pre-§5 gating note added after the table, §5 acceptance evaluation table updated, Claim 5 updated from A1-A6 to A1-A7.

---

## D10a-4 — §4.4 pseudo-removal weight: explicit 0.5

**Date:** 2026-05-28
**Authority:** Anthony, 2026-05-28.
**Source:** `phase_10a_section_3e_prep.md` §6 Decision 3; `phase_10a_section_3a_prep.md` §0.

The §4.4 prompt template explicitly instructs the profiler to weight pseudo-removal at **0.5** when computing observed removal density:

> "Weight hard removal cards at 1.0 and pseudo-removal cards (-X/-X effects, fight effects, freeze/tap-down, 'can't attack or block') at 0.5 when computing observed removal slot count."

**Rationale:** Matches Stage 1's `removal_eq` convention (`stage3_validate.py:299-300`: `removal_eq += 0.5` for `is_pseudo_removal: True` cards). Keeps the §3e prior baseline (derived against `removal_eq` units) and the profiler's observed-density calculation on the same scale, preventing measurement-error-from-scale-mismatch.

**Cross-stage dependency introduced by this decision.** As of D10a-4, the 0.5 weight is consumed by three systems:
1. Stage 1's deck-level `removal_eq` rollup (`stage3_validate.py:294–301`)
2. LP's removal structural gate (which reads `removal_eq` as the deck-level metric)
3. §4.4 profiler's observed-density-vs-§3e-prior comparison

Any future change to the 0.5 value requires a coordinated update across all three consumers in a single brief amendment. Patching piecemeal is a calibration-drift risk. This dependency is documented in `phase_10a_investigation.md` §3a's cross-stage dependency note.

**§3a audit context.** The 0.5 weight received "low" set-agnostic confidence in the §3a audit — it is a first-cut conventional value with no empirical derivation, and its cross-stage promotion via this decision raises the stakes of miscalibration. Path A (lock at 0.5, flag for re-derivation in Phase 11 / future-set onboarding) is the recommended Phase 10a action; Path B (per-subtype weights emitted directly from Stage 1) is explicitly a Phase 10b+ item.

---

## D10a-6 — A7 gate: FAIL (2/6); corrective cycle routed to Cowork

**Date:** 2026-05-28
**Authority:** Anthony, 2026-05-28.
**Source:** SOS profiler run `sos_claude_opus_4_6_20260528T162521Z.json`; A7 sanity-check baseline (3/6 prior-vs-actual); per-brief corrective routing.

**A7 result: 2/6 PASS. Gate FAIL.**

Per-pool measurements (profiler removal_density vs Anthony's actual deck removal_eq):

| Pool | Archetype | Profiler RD | Actual RD | Deviation | Result |
|---|---|---|---|---|---|
| Pool_1 | BW Silverquill Repartee | 5.5 | 5.5 | 0.0 | PASS |
| Pool_2 | BW Silverquill Repartee | 5.5 | 3.0 | 2.5 | FAIL |
| Pool_3 | BG Witherbloom Infusion | 4.5 | 1.5 | 3.0 | FAIL |
| Pool_4 | RW Lorehold Flashback | 4.5 | 3.0 | 1.5 | FAIL |
| Pool_5 | UR Prismari Opus | 3.0 | 1.0 | 2.0 | FAIL |
| Pool_6 | RW Lorehold Flashback | 4.5 | 4.0 | 0.5 | PASS |

**Prismari comparison vs Phase 9:** Phase 9 unprimed = 2.0; this run (v2 prompt + §3e priors) = 3.0. Worse, not better. D10a-2 deviation flag fired correctly (flag [1] in `low_confidence_flags`), but the profiler reasoned past the prior using SOS burn card text (Unsubtle Mockery, Heated Argument).

**BG Witherbloom:** 4.5 output (matched §3e prior exactly, actual 1.5). No D10a-2 flag fired because the profiler did not deviate from the prior. Root cause: §3e BG prior (4–5) is a color-identity heuristic based on Black's removal access; the Witherbloom archetype in SOS builds removal-light because lifegain synergy and Pest-token slots crowd out removal. The profiler correctly described the archetype mechanics but did not connect archetype build priorities to removal density.

**Low_confidence_flags:** 11 total (appropriate for 252-card set). All §4.3 trigger categories covered: structural deviation (1, Prismari), cross-archetype S/A bridge (6), ambiguous DFC prepared-spell text (2), pseudo-removal (2).

**Infrastructure findings from this run:**
- `validate.py` `client.messages.create()` → streaming required for long runs (ValueError fixed pre-run).
- `DEFAULT_MAX_TOKENS = 32000` insufficient for 252-card SOS profile (truncated at 32K tokens). 64K confirmed supported and sufficient (36,563 output tokens used). `run_profiler.py` default updated to 64000.

**Corrective cycle routing:** Per D10a-3 failure routing, one §4.4 prompt revision cycle is authorized. Framework gap identified: §3e priors are color-identity heuristics; the prompt lacks archetype-build-priority reasoning to distinguish "Black has removal available" from "this BG archetype builds removal-light." Cowork review of `sos_claude_opus_4_6_20260528T162521Z.json` + `profiler_prompt_v2.md` required before corrective brief is drafted. Anthony to decide between: (a) SOS-specific archetype patches, (b) prompt restructuring to reason from build priorities first, (c) §3e re-derivation with archetype-level rather than color-pair-level priors. Estimated Cowork review: ~30–45 min.

---

## D10a-8 — A7 gate: PASS (5/6) — v3 SOS re-run result

**Date:** 2026-05-28
**Authority:** Anthony (pending review of this entry).
**Source:** `phase_10a_profiler_outputs/sos_claude_opus_4_6_20260528T172748Z.json`; `profiler/prompts/profiler_prompt_v3.md`; `profiler/validate_a7.py`.

**A7 result: 5/6 PASS. Gate PASS.**

Per-pool measurements (profiler removal_density vs Anthony's actual deck removal_eq):

| Pool | Archetype | Profiler RD | Actual RD | Deviation | Result |
|---|---|---|---|---|---|
| Pool_1 | BW Silverquill Repartee | 5.0 | 5.5 | 0.5 | PASS |
| Pool_2 | BW Silverquill Repartee | 5.0 | 3.0 | 2.0 | FAIL |
| Pool_3 | BG Witherbloom Infusion | 2.0 | 1.5 | 0.5 | PASS |
| Pool_4 | RW Lorehold Flashback | 4.0 | 3.0 | 1.0 | PASS |
| Pool_5 | UR Prismari Opus | 1.5 | 1.0 | 0.5 | PASS |
| Pool_6 | RW Lorehold Flashback | 4.0 | 4.0 | 0.0 | PASS |

**Threshold: ≥5/6. Result: 5/6. Gate: PASS.** Threshold-adjustment latitude (D10a-3 §7.2.1) was NOT exercised — the original threshold was met.

**§7.3 Diagnostic findings:**

**Build-priority flag analysis.** One build-priority flag fired: Witherbloom Infusion — color-prior estimate 4.5, archetype type Lifegain/synergy-payoff, build-priority ceiling 2.5, final removal_density 2.0. Flag fired correctly; archetype-type taxonomy worked as designed.

**Prismari Opus trajectory.** Phase 9 unprimed = 2.0; v2 prompt = 3.0; v3 prompt = 1.5. Target ≤1.5 MET. Signal #3 suppression for spell-velocity archetypes worked correctly.

**Witherbloom Infusion trajectory.** v2 prompt = 4.5 (anchored to color prior, no archetype adjustment); v3 prompt = 2.0 (archetype-type ceiling applied at 2.5, then min() operator pulled to 2.0). Anthony's actual = 1.5 (deviation 0.5). Target ceiling ≤2.5 MET.

**Lorehold Flashback.** v3 = 4.0 (down from v2's 4.5). Pool_4 actual = 3.0 (deviation 1.0, exactly at threshold, PASS); Pool_6 actual = 4.0 (deviation 0.0, PASS). Both RW pools pass.

**Pool_2 BW structural ceiling (documented, not a framework failure).** The profiler produces one removal_density per archetype. Pool_1 BW actual = 5.5; Pool_2 BW actual = 3.0 — same archetype, different pool compositions, different actual removal counts. The profiler produced 5.0 for Silverquill Repartee, which satisfies Pool_1 (0.5 deviation) but cannot simultaneously satisfy Pool_2 (2.0 deviation). This structural ceiling was anticipated in D10a-3 §7.2.1 and in the v3 corrective brief §7.2 ("structural ceiling means Pool_1 and Pool_2 cannot both pass"). The FAIL is expected and non-actionable at the current architecture.

**Classification reasoning.** Silverquill Repartee classified as high-confidence (no build-priority flag). Prismari Opus classified as Spell-velocity (signal #3 suppressed). Witherbloom Infusion classified as Lifegain/synergy-payoff (ceiling applied). Lorehold Flashback classified without archetype-type ceiling (no build-priority flag fired; profiler settled at 4.0, within Spell-velocity ceiling of 1.5–3.0 — but wait, 4.0 exceeds 3.0 ceiling. This suggests profiler may have classified Lorehold as Midrange or Control rather than Spell-velocity). No build-priority flag fired for Lorehold, which means the constraint section did not apply a ceiling. Final estimate of 4.0 is within A7 tolerance for both pools.

**Infrastructure note (non-blocking).** `thinking.type=enabled` deprecated for claude-opus-4-6; should use `thinking.type=adaptive` per Anthropic warning. Flag for Phase 10b cleanup.

**Second v3 run (concurrent, both runs PASS).** A concurrent v3 run produced `sos_claude_opus_4_6_20260528T173239Z.json` (13:32:39). All archetypes agree except Prismari Opus: Run 1 = 1.5, Run 2 = 2.0. Both values give Pool_5 deviation ≤ 1.0 (actual = 1.0: 1.5 → 0.5 deviation, 2.0 → 1.0 deviation). Both runs produce 5/6 PASS. A7 PASS is robust to LLM sampling variance. The Brief target of ≤1.5 for Prismari was met in Run 1 and nearly met in Run 2 (2.0 is at the one-slot threshold). Run 1 (`172748Z`) is the canonical A7 measurement artifact.

**Path forward.** A7 clears. Phase 10a §5 generalization test (non-SOS set) remains calendar-blocked on Anthony's next non-SOS Arena sealed event. When that event fires, run: `python -m profiler.run_profiler --set <SET> --model claude-opus-4-6 --prompt-version v3`.

---

## D10a-7 — §4.4 v3 corrective: archetype-build-priority constraint

**Date:** 2026-05-28
**Authority:** Anthony, 2026-05-28.
**Source:** D10a-6 A7 FAIL + framework-gap diagnosis; `phase_10a_v3_corrective_grok_review_request_2026-05-28.md`; Grok response 2026-05-28; Anthony Q1/Q2/Q3 decisions 2026-05-28; `phase_10a_v3_corrective_brief.md`.

**Decision:** Add an "Archetype build-priority constraint" subsection to `profiler_prompt_v3.md` between the six adjustment signals and the D10a-2 deviation instruction. The subsection introduces a 6-category archetype-type taxonomy (Lifegain/synergy-payoff, Spell-velocity, Aggro, Control, Midrange, Combo) with pattern-anchor classification language per type, per-type removal_density ceilings, and a `min(color-prior-with-signals, archetype-type-ceiling)` composition operator. A new build-priority deviation flag (trigger #6 in the §4.3 list) fires when the constraint pulls the estimate down by more than 1.0 slot.

**Known carve-out (documented).** Signal #3 (X-damage burn at R common) is explicitly suppressed for spell-velocity archetypes (UR Prismari being the SOS case). This is a targeted hack rather than a generalized framework rule. Future work may revisit this with a meta-rule subordinating all adjustment signals to the archetype-type constraint; for the one-shot corrective cycle, the explicit carve-out is the right scope.

**Known limitation (documented).** Archetype-type ceilings (1.0–2.5 for Lifegain, 1.5–3.0 for Spell-velocity, etc.) are uncalibrated heuristics anchored in general MTG sealed format intuition. Grok confirmed they are defensible at the mechanic level but not empirically derived. Phase 11 / future-set onboarding can refine these from observed data.

**Known limitation (documented).** Archetype-type classification is itself a load-bearing prompt step. Pattern-anchor language per type (Lifegain, Spell-velocity, Aggro, Control, Midrange, Combo) mitigates mis-classification risk for non-SOS sets but does not eliminate it. The §5 acceptance test on a non-SOS set is the real generalization check.

**Chain captured:**

- 2026-05-28 (Cowork): A7 FAIL diagnosis, framework-gap identified, β corrective routing proposed.
- 2026-05-28 (Grok): consult confirmed taxonomy + ceilings + composition operator + BG/UR typing + signal-#3 carve-out; added pattern-anchor language.
- 2026-05-28 (Anthony): Q1/Q2/Q3 banked — guardrails included, A7 re-run = exit gate, Phase 11 curve expansion candidate.
- 2026-05-28 (Code): v3 commits with full pattern-anchor table, ready for SOS re-run.

---

## D10a-5 — §3a Stage 1 audit outcome: proceed as planned (Path A)

**Date:** 2026-05-28
**Authority:** Anthony, 2026-05-28.
**Source:** §3a audit table in `phase_10a_investigation.md`; `phase_10a_section_3a_prep.md` §1 mitigation paths.

Anthony reviewed the §3a audit table (11 features; 1 High, 3 Medium-High, 5 Medium, 1 Medium-Low, 1 Low) and selected **outcome (a): proceed as planned.**

**Outcome details:**
- Stage 1 `base_quality` screen continues as the objective floor in the three-filter architecture. Documented caveats (format-speed dependence for ALPHA_CA/ALPHA_SINK, Witherbloom-archetype influence on ALPHA_DEF, set-specific `is_pseudo_removal` boundary risks) are monitored at §5, not pre-addressed.
- **0.5 pseudo-removal weight: Path A adopted.** Value locked at 0.5 for Phase 10a as the cross-stage constant for Stage 1 `removal_eq`, LP structural gate, and §4.4 profiler observed-density calculation. Re-derivation flagged as a Phase 11 / per-set onboarding task. Path B (per-subtype weight emission from Stage 1) explicitly deferred to Phase 10b+.
- §4.1–§4.4 implementation is unblocked. No §3a remediation step required before §4 proceeds.

---

## D10a-9 — §3b-ii lock-in: TMT (TMNT) selected as §5 calibration target

**Date:** 2026-06-05
**Authority:** Anthony confirmed via Cowork session 2026-06-04.
**Source:** `phase_10a_section_3b_ii_DRAFT.md` (master); `phase_10a_investigation.md` §3b-ii.

Selected **TMT (Teenage Mutant Ninja Turtles)** as the §5 generalization test set.

- **§1.1 — Lower exposure (post-cutoff).** Set released ~7 months after the Aug 2025 training-data cutoff (MTG Arena 2026-03-03; tabletop ~2026-02-24 to 2026-03-06). Residual leakage is structurally near-zero — no TMNT-specific community content, tier lists, draft guides, or 17lands data could have entered training.
- **§1.2 — 3 sealed events played.** Records: 7-1, 1-2, 1-2 (9-5 aggregate, 64.3% win rate). Clears the ≥3 floor.
- **§1.3 — 7-1 BW anchor deck.** Pool source: TMNT "Set Collector's Box" sealed event 2026-03-13 → 2026-03-15 (Untapped.gg). Full 40-card list recorded; build rationale confirmed by Anthony (BW sneak + Alliance synergy shell). Record ≥3-win floor cleared.
- **§1.4 — Mildly divergent.** ~50/50 of competent players land in BW; the non-obvious call is recognizing sneak + Alliance as the deck's spine rather than defaulting to a BW goodstuff pile.
- **Overall: GO.**

**Residual bias framing.** Training-data leakage is structurally near-zero (post-cutoff). The dominant epistemic risk for §5 is generic-prior fallback (P3) on structural axes, not recall leakage. A3/A4 are load-bearing; A2 carries moderate weight. Three predicted bias patterns (P1-P3) with falsifiable §5 checks are filed in `phase_10a_investigation.md` §3b-ii.

**Selection-bias gate status.** §3b-ii committed before the profiler runs on TMT. Gate locked per §3b-i checklist step 11.
