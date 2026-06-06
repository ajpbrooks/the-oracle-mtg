# Stage 3 Calibration Framework — Brief

**Date:** 2026-05-15
**Status:** ⚠️ **PARTIALLY SUPERSEDED — see §0 (v2 Reframe, 2026-05-29).** The original 2026-05-15 framing made `must_include` the primary pass gate. Phase 9 (closed `42fd62d`, 2026-05-21) overturned that: the headline acceptance metric is now **edit-pass-time-to-ship-ready**, and `must_include` recall was reframed as measuring agreement with one subjective baseline, not correctness. §0 states the current operational framing; the 2026-05-15 body below is preserved as historical record with superseded passages marked inline.
**Scope:** Defines what "calibrated Stage 3" means and how it's measured. Does NOT change LP code, anchor data structure, or Stage 1/2. Those are downstream implementation work.

---

## 0. v2 Reframe (2026-05-29) — Current Operational Framing

**Why this section exists.** The four-axis framework below (2026-05-15) was authored before the Phase 9 LLM-profiler viability test. Phase 9's outcome and the Phase 10a brief changed what "calibrated" is measured against and which metric gates. This section records the current framing; §1–§11 are retained as the historical decision record and are annotated where superseded. Per project audit-trail discipline, the body is preserved rather than rewritten.

**Provenance.** Not a new framework decision — this section propagates decisions already made and logged: Phase 9 report §6 (philosophy reframe), `phase_9_report.md` lines 146/150/152, and `phase_10a_profiler_production_brief.md` lines 23/27 + the A1–A7 acceptance table. No Grok consult required; the decisions exist.

### 0.1 What changed

**Headline metric: edit-pass-time-to-ship-ready (≤ 30 min), not `must_include` recall.** Phase 9's primary viability gate was Anthony's wall-clock edit pass on the profiler output (20 min on SOS — decisively inside the <30 min Build threshold). This — not similarity or recall against a reference build — is now the acceptance signal. (Phase 9 report §line 146; brief line 27.)

**`must_include` demoted from primary pass gate → subjective diagnostic.** The 2026-05-15 doc (§3.1, §5 criterion 1) required the LP to include 100% of each pool's `must_include` list or hard-fail. Phase 9 reframed this: `must_include` recall (35.1% overall, 21.4% blind) "measures the wrong question — agreement with one subjective baseline" rather than profiler quality. Anthony's pool-specific `must_include` selections are "one defensible opinion among several, not epistemically privileged over an LLM profiler's archetype-best nominations" (brief line 27). `must_include` is no longer a gate; it is one input the human edit pass refines.

**The pipeline is now three filters, not one similarity check.** Calibrated Stage 3 output is produced by: (1) **LLM profiler nominates** archetype-best candidates broadly (~3× expected count, treated as a nomination list, not near-final decisions); (2) **Stage 1 `base_quality` screen** applies an objective floor — emits a parallel `*_screened.json` with `passes_base_quality_screen: bool` + `base_quality_score` per card, mutating nothing (= acceptance criterion A6, audit-trail integrity); (3) **light human edit pass** resolves the marginal/flagged calls. The "objective floor" idea from the 2026-05-15 doc (the 7.0 `base_quality` threshold in §3.1) *survived and was promoted* into this screen; what was demoted is the must_include-as-gate role.

**Gating moved to the A1–A7 acceptance criteria** (`phase_10a_profiler_production_brief.md` §2). The operative gates are: A1 edit-pass time ≤ 30 min, A2 archetype-ID recall ≥ 4/5, A3 structural-prior alignment ≥ 3/4, A4 no single structural-prior error > 3.0, A5 cost ≤ $500/yr, A6 base_quality-screen audit-trail integrity, A7 removal-density prior calibration (SOS regression, ≥ 5/6 within 1.0 slot). Hard-fail is on A1–A4 or A6 — **not** on `must_include`.

### 0.2 What survived unchanged

- **Structural metrics (§3.2) and the quality-sum "not-worse-than-Anthony" idea (§3.3)** remain sound. Their descendants are the structural-prior gates A3/A4 and the base_quality objective floor. Curve shape, removal count, archetype density, and role coverage are still the structural axes.
- **Hamming distance as context-only, never a gate (§3.4)** — still correct; reinforced, not changed.
- **The §1 diagnosis** — that Anthony's decks are defensible-but-not-optimal and that strong macro choices (colors, archetype, anchors) should be matched while marginal slots are left to discretion — is the root insight the whole v2 architecture is built on. Fully retained.
- **Per-set calibration overlay (§10 item 5)** — still the long-term direction; the §3e color-pair removal-density priors and Phase 11 archetype-type taxonomy are early instances of it.

### 0.3 Net statement of "calibrated" (v2)

Stage 3 / the per-set profiler workflow is **calibrated** when a light human edit pass (≤ 30 min) on the profiler-nominated, base_quality-screened output produces a ship-ready deck, with archetype identification and structural priors within the A2–A4/A7 tolerances and the audit trail (A6) intact. Similarity to, or recall against, any single reference build is diagnostic only.

---

## 0.4 v3 Reframe (2026-06-05) — Structural priors are directional, not gating (D10a-11)

**Why this section exists.** The Phase 10a §5 generalization test (TMNT, post-cutoff) surfaced that the structural-prior *gate* framing in §0.2 (A3 numeric ≤1.0 tolerance, A4 magnitude cap) is too rigid against real sealed pools. The TMNT WB-Ninja-Sneak case: the profiler's 4.5 removal prior vs Anthony's 7-1 deck's 3.0 was **not a miss** — the pool's additional removal was off-color/low-quality and a strong player correctly cut it. Anthony (calibration authority) ruled the 4.5 prior defensible; the apparent A3 "fail" was an artifact of (a) under-counting the deck's pseudo-removal and (b) treating a directional prior as a hard target. Grok-triangulated (`phase_10a_structural_priors_directional_grok_review_request_2026-06-05.md`): three independent sources (Anthony's lived experience, the Phase 8 unvalidated-targets lesson, Grok's sealed-domain read) concur.

**Provenance.** New framework decision, logged as **D10a-11**, Grok-consulted per the framework-change trigger. Anthony tiebreaks (Rule 4).

### What changes
- **All three structural priors — removal density, curve, creature/archetype density — are now soft directional guidance, not near-hard targets.** They shape the build (directional weights) but do not gate it.
- **`must_include` + `quality_sum` remain the hard anchors.** (Consistent with §0.1/§0.2 — must_include is a refinement input, but the LP's hard pins are the confirmed picks + the not-worse-than-Anthony quality floor.)
- **Extreme-flag floors replace numeric tolerances as the objective backstop.** A per-axis flag fires only on genuinely fragile/broken builds (e.g., removal floor ~1.5–2.0, lower for evasive/tempo shells; curve flags on ~10+ at one bucket or zero 2–4 CMC playables; creatures <10 in a non-control deck). These keep the framework falsifiable rather than fully subjective. **Floor *numbers* are anchor-validated** against the 6 SOS decks + TMNT 7-1 before lock (Grok supplied the shapes, not the authority on our numbers).
- **Archetype-specific floors deferred** (e.g., control removal ~4+) until the archetype-TYPE classifier is validated.
- **Acceptance-criteria implication.** The A3 "≥3/4 within 1.0 tolerance" and A4 magnitude-cap framing in §0.2 is **superseded** by "directionally reasonable + no extreme-flag." (Also note the F3 spec defect: A3's "≥3/4 archetypes" was never compatible with single-pool §5 testing; multi-archetype test design is a Phase 10b item.)

### What this does NOT change
- The base_quality objective floor (§0.1 filter #2) is untouched — it remains the hard quality screen.
- `must_include` + `quality_sum` hard anchors (above).
- Hamming as context-only.
- The headline metric (edit-pass-time-to-ship-ready).

Implementation lives in Phase 10b (`phase_10b_kickoff_brief.md` §10b-B), gated on the anchor-validation pass.

---

## 1. The Problem We're Fixing

Phase 5 reported 0/6 on the Hamming-distance pass gate (LP output vs. Anthony's actual deck). At the close of that session, Anthony raised a structural concern: Hamming distance measures *similarity*, not *quality*, and his actual decks aren't an unbiased gold standard. His 4-12 record across the 6 pools is evidence that the builds, while defensible, were probably suboptimal on at least some axes.

His self-assessment confirmed the concern more precisely than the records alone could:

> "All of the builds were correct, or at the very least defensible. Where I may have gotten things wrong is the mix of utility/engine cards. But as far as selecting the colors and high end deck anchor cards, I think that part was strong."

This is a clean structural decomposition. Within each of his 6 decks:

- **Strong choices** (high confidence the LP should match): color pair selection, archetype identification, top-tier anchor cards (bombs, premium removal, archetype payoffs).
- **Uncertain choices** (LP should have discretion): utility cards, role-fillers, engine support, the marginal 23rd slot.

The Hamming-≤-3 pass criterion conflates these. It demands the LP match Anthony on all 23 cards, which forces calibration to the *weak* parts of his builds as well as the strong parts. That's a defective target.

---

## 2. Reframed Calibration Goal

> **⚠️ Superseded by §0.3.** The four-point goal below remains directionally valid, but point 1 ("includes the cards a reasonable player would always include," operationalized as the `must_include` gate) is demoted in v2: must_include is now a diagnostic, not a pass gate. The headline metric is edit-pass-time-to-ship-ready. See §0.

**"Calibrated Stage 3"** means: given a pool and a (colors, archetype) config, the LP produces a 23-card deck that:

1. **Includes the cards a reasonable player would always include** (Anthony's high-confidence choices — the core).
2. **Makes defensible choices on the marginal cards** (utility, engine, role-fillers — where reasonable players legitimately disagree).
3. **Scores at least as well as Anthony's actual deck on quality metrics** (so the LP isn't quietly producing worse builds).
4. **Has structurally sensible composition** (curve is shaped, removal count is reasonable, archetype density is high, role coverage is adequate).

The LP being *similar* to Anthony's deck is no longer the pass criterion. The LP being *as good or better* than Anthony's deck — and including the obvious-includes — is.

---

## 3. Metric Framework — Four Axes

> **⚠️ Partially superseded by §0.** In v2 these are no longer four co-equal axes with must_include as primary. The acceptance gates are the A1–A7 criteria (brief §2); must_include (§3.1) is demoted to a diagnostic input for the human edit pass; the base_quality objective floor (the 7.0 threshold in §3.1) was promoted into the Stage 1 `base_quality` screen (= A6). Structural metrics (§3.2) and quality-sum (§3.3) survive as the structural-prior gates A3/A4; Hamming (§3.4) is unchanged.

### 3.1 Core Inclusions (must_include — ~~primary pass gate~~ → v2: subjective diagnostic, not a gate)

> **⚠️ Superseded by §0.1.** must_include is no longer a pass gate. The 7.0 `base_quality` threshold described here survived as the objective floor in the Stage 1 screen; the must_include-as-100%-required-gate role did not. Retained below as historical record.

For each pool, a `must_include` list captures the cards the LP MUST include. The rule for generating it:

> A card is `must_include` if (a) it is in Anthony's actual deck for that pool, AND (b) its Stage 1 `base_quality` ≥ 7.0, AND (c) Anthony's review confirms the inclusion is non-controversial.

The 7.0 threshold corresponds to "S/A tier" in the Stage 1 quality bands and captures bombs, premium removal, and clear archetype anchors. Anthony reviews each generated list and can:

- Remove an item (if he thinks the LP should be free to skip it)
- Add an item (if a card below the threshold is still a clear obvious-include — e.g., a key archetype enabler at base_quality 6.5)

The review step keeps human judgment on the most consequential calibration decisions, while the threshold prevents tedious card-by-card annotation.

**Pass criterion (per pool):** LP output contains every card in `must_include`.
**Pass criterion (aggregate):** All 6 pools satisfy their `must_include` lists. This is the primary pass gate.

### 3.2 Structural Metrics (must_include's tail check)

For each pool, four absolute structural targets. These don't depend on Anthony's specific build being optimal; they reflect general sealed deck construction principles.

| Metric | Target | Source |
|--------|--------|--------|
| Curve distribution | No CMC bucket exceeds 1.5× the bucket below (i.e., not 11 CMC-2s and 4 CMC-3s) | Stage 3 LP brief §3, sealed format norms |
| Removal count | ≥ 3 removal cards in a 23-card deck | Sealed format norms |
| Archetype density | ≥ 60% of non-utility cards tagged as archetype-relevant | Stage 2 tagger output |
| Role coverage | At least one card in each of {threat, removal, finisher, card_advantage} roles | Brief §3 role taxonomy |

**Pass criterion (per pool):** All four metrics within their bands.
**Pass criterion (aggregate):** Aggregate fail count ≤ 2 across all 6 pools × 4 metrics = 24 total checks. (Allows 8% structural deviation, which absorbs legitimate edge cases like an archetype that's naturally light on one role.)

### 3.3 Quality Sum (the "not-worse-than-Anthony" check)

For each pool, compute:

- `lp_quality_sum` = sum of Stage 1 `base_quality` for the LP's 23-card output
- `anthony_quality_sum` = sum of Stage 1 `base_quality` for Anthony's actual deck

**Pass criterion (per pool):** `lp_quality_sum ≥ anthony_quality_sum`.
**Pass criterion (aggregate):** All 6 pools pass.

This is the structural answer to Anthony's concern. If the LP is producing decks that score worse than Anthony's actual play, the LP is making genuinely bad choices regardless of what Anthony's win rate was. If the LP scores equal or higher, the LP is at least matching Anthony's strong choices and potentially improving on the marginal ones.

### 3.4 Hamming Distance (context only, NOT a pass gate)

Reported for each pool, never gated on. Used for two purposes:

1. **Sanity check:** Hamming > 12 (out of 23) is a red flag — the LP is making radically different choices from any reasonable human play. Surface for human review, do not auto-fail.
2. **Calibration drift detection:** if Hamming changes substantially between LP versions, that's informative about which calibration axis moved.

**No pass criterion.** Hamming is reported in the evaluation output, not enforced.

---

## 4. Per-Anchor Specifics

All 6 anchors get identical structural treatment under this framework. Match records are documented for reference but do NOT weight calibration: too many outside variables (play quality, mulligan luck, matchup variance) confound the signal between deck-build quality and tournament outcome. A perfectly-built deck can be squandered by poor play; a flawed deck can win by variance. Records are not a usable proxy for build correctness.

| Pool | Sheet | Archetype | Record | Confidence in build |
|------|-------|-----------|--------|---------------------|
| Pool_1 | Sheet1 | BW Silverquill Repartee | 0-2 | Macro choices defensible; utility mix may be off |
| Pool_2 | Sheet2 | BW Silverquill Repartee + R splash (Maestro) | 0-2 | Splash decision + macro choices defensible; utility mix may be off |
| Pool_3 | Sheet3 | BG Witherbloom Lifegain | 0-2 | Macro choices defensible; utility mix may be off |
| Pool_4 | Sheet4 | RW Lorehold Flashback | 1-2 | Macro choices defensible; utility mix may be off |
| Pool_5 | Sheet5 | UR Prismari Opus | 1-2 | Macro choices defensible; utility mix may be off |
| Pool_6 | Sheet6 | RW Lorehold Flashback | 2-2 | Macro choices defensible; utility mix may be off |

The 7.0 quality threshold and `must_include` rule apply uniformly to all six.

### 4.1 Pool_2 Splash Handling — Special Case

Pool_2 has a splash (R via Fields of Strife for Molten-Core Maestro). The splash decision is a major macro choice that the LP must respect.

- `must_include` for Pool_2 contains `Molten-Core Maestro` regardless of its Stage 1 quality score, because the splash decision IS the build identity.
- The LP receives `splash_color: R` in its `config_under_test` and must produce a deck that includes at least one R card via the splash dual.

Pool_2 was the case that exposed the 22-card vs. 23-card length asymmetry. Under this framework, Pool_2's `correct_deck` (used only for Hamming context now) keeps its 22-card form; the LP outputs 23 and is allowed to vary on the 24th slot.

---

## 5. Aggregate Pass Criteria — The New Bar

> **⚠️ Superseded by §0.1 (A1–A7 gates).** The criteria below were the 2026-05-15 bar. In v2 the operative pass criteria are the Phase 10a brief's A1–A7. Criterion 1 here ("all 6 pools: must_include 100% satisfied — primary gate") is specifically retired: must_include is no longer a gate. Hard-fail in v2 is on A1–A4 or A6.

Phase 5's "Hamming ≤ 3 on all 6" is retired. New aggregate criteria, in priority order:

1. **All 6 pools: `must_include` 100% satisfied.** Primary gate.
2. **All 6 pools: `lp_quality_sum ≥ anthony_quality_sum`.** Quality gate.
3. **Aggregate structural fail count ≤ 2 across 24 checks.** Structural gate.
4. **No pool with Hamming > 12.** Sanity gate.

If all four pass, Stage 3 is calibrated. If only the first two pass and structural is at 3-4 fails, Stage 3 is "calibrated with known structural gaps" — acceptable to proceed but documented as Phase 6.5 follow-up.

If `must_include` fails on any pool, Stage 3 is NOT calibrated. That's a hard fail; the LP is genuinely missing cards a reasonable build requires.

---

## 6. Schema Changes Required

`stage3_anchor_pools.json` schema bumps to `_schema_version: "1.2"`. Per-anchor additions:

```json
{
  "pool_id": "Pool_3",
  "anchor_type": "hybrid",
  "config_under_test": { ... },
  "correct_deck": [ ... ],           // unchanged, now used for Hamming context only
  "must_include": [ ... ],            // populated per §3.1, was empty in v1.1
  "must_exclude": [ ... ],            // optional, populated for cards the LP should explicitly NOT pick
  "expected_quality_sum": 134.7,      // sum of Stage 1 base_quality for cards in correct_deck
  "expected_structural": {            // targets for §3.2 metrics, computed from correct_deck
    "curve_no_bucket_exceeds_ratio": 1.5,
    "min_removal_count": 3,
    "min_archetype_density": 0.6,
    "required_roles": ["threat", "removal", "finisher", "card_advantage"]
  },
  "notes": "..."
}
```

The `anchor_type` field changes from `"a"` / `"b"` to `"hybrid"` for all 6 anchors. Type `"a"` and `"b"` are still legal for future anchors that need pure-similarity or pure-critique targeting, but the SOS 6 are all hybrid.

The `must_exclude` field is optional. It would capture cards the LP must NOT include — useful for trap cards or anti-synergistic includes. Initial implementation can leave this empty for the SOS 6 and populate later if specific LP failures motivate it.

---

## 7. Workflow Implications

### 7.1 Generating `must_include` lists

This requires actually running Stage 1 quality scoring on each card in each pool's `correct_deck` and filtering for ≥ 7.0. The implementation steps:

1. For each pool's `correct_deck`, score each card via Stage 1's quality scorer.
2. Filter to cards with `base_quality ≥ 7.0`.
3. Present the filtered list to Anthony for per-pool review.
4. Anthony confirms/edits each pool's `must_include`.
5. Write final lists into the updated `stage3_anchor_pools.json`.

For Pool_2, also auto-include Molten-Core Maestro regardless of its quality score (per §4.1).

### 7.2 Computing expected_quality_sum

Straightforward: sum the Stage 1 quality scores for cards in `correct_deck`. Cached value, recomputed if Stage 1 calibration changes.

### 7.3 Computing expected_structural

For each pool, derive the structural targets from Anthony's deck:

- Curve: take Anthony's CMC distribution, set "no bucket exceeds 1.5× any neighbor" as the LP target.
- Removal count: floor at max(3, Anthony's count - 1) — the LP must include at least most of Anthony's removal.
- Archetype density: floor at max(0.6, Anthony's density - 0.1).
- Required roles: union of roles Anthony's deck satisfies (typically all four for non-degenerate decks).

These are *derived* targets, not hardcoded. If Anthony's Pool_3 had 5 removal cards, the LP target is max(3, 4) = 4 for that pool.

### 7.4 Re-running Phase 5 under the new framework

Once the schema is updated and `must_include` lists are generated, re-run `stage3_validate.py` (with the harness updated to enforce the new pass criteria). The current 0/6 Hamming-pass result is expected to be replaced by a meaningful per-axis breakdown.

If the new framework reveals the LP failing on `must_include` (genuinely missing obvious cards), that's serious and needs immediate attention. If it reveals the LP failing on quality_sum or structural but passing must_include, that's the calibration-tuning work we already knew was coming.

---

## 8. What This Framework Does NOT Decide

Explicit out-of-scope to prevent scope creep:

- **LP coefficient values.** Curve penalty weight, archetype premium floor, splash tax magnitude — all left to the implementation brief that follows. The framework defines *what to measure*; implementation defines *how to tune toward the measurements*.
- **Stage 1's `is_removal` extension.** Phase 5 found BG pseudo-removal (End of the Hunt, Knockout Maneuver) being missed by Stage 1's detection. That's a Stage 1 brief, separate from this.
- **Stage 2 tagger fixes.** Phase 4 found Silverquill over-firing across all 6 pools. That's a Stage 2 brief, separate from this.
- **`hamming_distance()` //2 math for unequal-length decks.** Pool_2's 22-card asymmetry — under this framework, Hamming is context only and the //2 issue is reduced in importance. Worth fixing eventually for clean reporting but no longer blocking.
- **Splash key/no-key environment divergence.** Phase 4 found Spectacular Skywhale beating Maestro without an LLM key. Separate triage; not relevant to the framework itself.

These are documented as deferred follow-ups, in priority order, in §10.

---

## 9. Risks and Failure Modes of This Framework

Three things that could go wrong with the framework itself:

**Risk 1: `must_include` threshold of 7.0 is wrong.** Too high → empty must_include lists, no pass gate. Too low → must_include captures cards Anthony's defensive about but other reasonable players might skip; LP forced to include suboptimal picks. Mitigation: Anthony's per-pool review catches both directions; the threshold can be lowered to 6.5 if must_include lists are too thin. Empirically expected list size per pool: 8-14 cards.

**Risk 2: Quality_sum gate is gameable.** The LP could include the highest-quality cards on autopilot without considering curve, role coverage, or synergy. Mitigation: structural metrics (§3.2) catch curve and role failures; archetype density catches synergy disregard. Quality_sum alone is insufficient; the four-axis gate is jointly defensible.

**Risk 3: Structural targets (≥3 removal, ≥60% archetype density) are general principles, not set-specific.** SOS sealed may have different "reasonable" floors than other sets — e.g., if SOS has lots of cheap removal, the floor of 3 might be too low; if SOS archetypes are loose, 60% density might be too tight. Mitigation: derived per-pool floors (§7.3) anchor the targets to Anthony's actual decks. The absolute floors (3, 60%) are minimum sanity bounds, not optimums. A future per-set assessment (§10 item 5) would replace these absolute floors with set-specific calibration.

---

## 10. Deferred Items — Priority Order for Subsequent Briefs

After this framework lands and the new `stage3_anchor_pools.json` is generated, the project's next moves are (in recommended order):

1. **LP coefficient calibration brief** — tune curve_penalty_weight, archetype premium, splash tax against the new framework. Expected: 1-2 sessions of investigation + tuning.
2. **Stage 1 `is_removal` extension** — add BG pseudo-removal patterns. Smaller scope, ~1 session.
3. **Stage 2 Silverquill over-firing fix** — investigate why Silverquill payoffs trigger on so many non-Silverquill cards. Calibration-adjacent.
4. **Mode A orchestrator design** — depends on Stage 3 being calibrated. Real product work after the calibration sequence completes.
5. **Per-set calibration overlay (longer-term direction)** — instead of hardcoded structural targets (≥3 removal, ≥60% archetype density), build a system that profiles each new set's card distribution, mechanics, and inferred power level, then auto-generates set-specific structural targets. Likely architecture: an agent or coordinated agent team that ingests a new set, decomposes it by card type (creatures, instants, artifacts, enchantments, planeswalkers, lands) and mechanic (per-set unique mechanics — for SOS: Repartee, Flashback, Lifegain, Opus, Incremental — plus evergreen mechanics with set-specific prevalence), then emits prescriptions like "this set's removal density is 1.2× standard, so the floor moves from 3 to 4" or "this set has unusually strong colorless artifacts, so archetype density floor relaxes to 50%." This would generalize the framework beyond SOS and reduce the rate at which structural numbers need manual revisitation when new sets release. Connects to the existing roadmap item "two-tier format-overlay architecture for Stage 1." Not next; flagged here so it doesn't get reinvented later.

---

## 11. Definition of Done — This Brief

- Brief committed to master with corrected Stage 3 calibration philosophy.
- `oracle-project-SKILL.md` Phase 6 update references this framework as the canonical Stage 3 calibration target (replacing the stale "Hamming ≤ 3" mention).
- Implementation brief (must_include generation, schema update, harness changes) drafted as the next step.

This brief does NOT modify the anchor JSONs, LP code, or harness code. Those changes follow in subsequent briefs.
