# The Oracle — Per-Set Scalability: External Review Request

**Date:** 2026-05-14
**Reviewer:** Grok
**Requester:** Anthony (project owner) + Claude (in-Cowork project management)
**Feedback style requested:** Direct, critical, realistic. Actively probe for logical holes, weak assumptions, and structural flaws. Cold hard truth over optimism. Supportive in tone, rigorous in analysis.

**Domain note:** This question is product/strategy, not framework-calibration. Phase 8 (the prior consultation cycle) confirmed Grok's value as an independent reviewer; the MTG-domain-expertise claim was not strongly confirmed. Expect triangulation value here, plus MTG-community-data knowledge if it exists.

---

## 1. Project context

The Oracle is an MTG decision and valuation tool for sealed format primarily. Multi-stage pipeline (Stage 1 card quality scoring → Stage 2 color/archetype selection → Stage 3 LP-based deck construction → Stages 4-5 not yet built). The first three stages have just completed extensive calibration against the current MTG set ("SOS" — a five-color college-themed set with archetypes Silverquill Repartee, Lorehold Flashback, Witherbloom Lifegain, Prismari Opus, Quandrix Increment).

Calibration anchored on six real sealed pools Anthony actually played, with his decks as reference baselines. The calibration framework is built around the principle that Anthony's decks are the quality floor — `must_include` (Anthony's strong picks become hard LP constraints), `quality_sum` (LP must match-or-beat his quality), and structural gates (curve, density, removal, role coverage).

Phase 8 just merged: LP coefficient tuning, three structural target re-scopes, a plumbing fix for cross-stage classifier extensions. The phase took multiple sessions of intensive work spanning briefs, investigations, scans, validator gates, and decision-log entries.

---

## 2. The scalability problem

Anthony surfaced a viability concern at the tail end of Phase 8:

> "Each set [taking] this long to tune, we don't really have a feasible product because I will never have the work done at or near set release, especially if determining these tuning aspects for a set demands several live plays with the cards. If there isn't a way to automate this somehow, even if not 100% perfect, then the time required might sink the project."

The math:
- MTG releases ~4 standard sets/year (sealed-format-relevant) plus supplementary sets.
- Sealed format commercial/competitive value is concentrated in the first 4-6 weeks post-release. After that, the format ages, players move on, and the tool's day-12 perfection is worth less than its day-3 80%-quality.
- Phase 8 alone took weeks of work for ONE structural axis of ONE stage of the pipeline, against ONE set. Stages 1 and 2 were also extensive efforts for SOS specifically.
- Anthony plays sealed events to generate his anchor decks. Six pools so far for SOS. Generating that volume of personal-play data requires actual time at LGS events.
- If every new set requires the same calibration arc, The Oracle is perpetually 1-2 sets behind the current format.

The cold-truth diagnosis: The project's current calibration approach **does not scale**. It produced excellent calibration quality for SOS, but the per-set cost is incompatible with the product's release-cadence environment.

---

## 3. What's reusable vs per-set (analysis from Phase 8 + prior phases)

Not all of the calibration work is per-set. Distinguishing the categories is the key analytical move for designing a scalable workflow.

### Reusable framework (won't be redone for next set)
- **Stage 1 hybrid scoring architecture** — rules-based scoring with LLM override for low-confidence cards. The architecture is set-agnostic.
- **Class-specific rate concept** — creatures, walls, removal, planeswalkers, spells, artifacts, counterspells, sagas. Each has its own rate function. The taxonomy is largely stable across MTG sets.
- **LP solver infrastructure** — the optimization engine is set-agnostic.
- **Four-axis calibration framework structure** — must_include, quality_sum, structural gates, Hamming-context. Set-agnostic.
- **Reference-deck-as-baseline philosophy** — must_include and quality_sum are derived from Anthony's actual decks. Set-agnostic; what changes is the decks themselves.
- **Validator subagent + brief discipline + investigation-first methodology** — workflow patterns, fully reusable.
- **Decision log + worktree + merge discipline** — workflow, reusable.

### Per-set work (will be redone for each new set)
- **Archetype identification** — each set has its own archetypes. SOS has 5 college-themed pairs; the next set will be different.
- **Anchor card lists per archetype** — the cards that define each archetype are set-specific.
- **Mechanic-specific scoring tweaks** — SOS has Lifegain payoffs, Flashback synergies, etc. Next set will have different mechanics requiring different scoring extensions.
- **Stage 2 archetype tagger** — the oracle-text patterns that identify each archetype are set-specific.
- **Reference decks** — Anthony's actual sealed decks for the new set, which currently require him to play multiple events.
- **LP coefficient fine-tuning** — Phase 8 set values that may transfer, but per-set composition (curve targets, removal density expectations) likely shifts.

### Partially reusable
- **Card quality coefficients (ALPHA_CLASS, ALPHA_EVASION, etc.)** — should be fairly stable across sets if the framework is right.
- **LP base coefficients** — Phase 8 values may be reasonable defaults for the next set, with fine-tuning needed.
- **Structural target methodology** — once we redesign structural gates to derive from `correct_deck` per pool (post-Phase 8 brief), the methodology transfers but the targets are per-deck.

---

## 4. Candidate approaches to evaluate

Six candidate directions, ranked by automation potential. Each could be standalone or combined.

### Approach A — LLM-driven set profiling
Feed the new set's card list (Scryfall JSON) to a model. Have it:
- Identify archetypes by analyzing card patterns + mechanic tags
- Classify each card by archetype affinity (S/A/B/C/noise tiers)
- Surface anchor cards per archetype
- Suggest scoring tweaks for new mechanics
- Estimate structural targets (removal density, archetype card counts, etc.)

Validate against a small held-out sample of cards Anthony reviews manually. Most of what was authored manually for SOS becomes an LLM first pass that Anthony refines instead of authoring from scratch.

**Pros:** Day-1 viable. Aligns with the "agent or coordinated agent team that profiles a new set" line item already in the project skill roadmap.
**Cons:** LLM may hallucinate archetypes or miss subtle synergies. Quality depends heavily on prompt engineering. Some MTG knowledge edges may be beyond the model.

### Approach B — Community data substitution for personal anchors
Replace or supplement Anthony's 6 personal pools with public sealed data:
- **17lands** — sealed event data with win rates per card and archetype
- **MTGGoldfish** — sealed decklist aggregations
- **MTGO league results** — competitive sealed leagues post-release

These provide ORDERS OF MAGNITUDE more data points than 6 personal pools, available within days of release.

**Pros:** Removes the Anthony-must-play-events bottleneck. Data volume enables statistical rigor.
**Cons:** Less personalized — Anthony's particular play style and risk tolerance don't show up. Community data has its own noise (deck-builder skill variance, format meta drift). 17lands has good data quality but its archetype tagging may not match The Oracle's framework.

### Approach C — Set-feature-based coefficient defaults
Build a small classifier that profiles a new set's macro features:
- Removal density (cards per color that count as removal)
- Evasion density
- Mana fixing density
- Archetype-defining cards per archetype
- Synergy "depth" (linear vs. matrix archetypes)

Map these features to default LP coefficients (curve weight, removal bonus, archetype tier multipliers) tuned for sets with similar profiles. Eliminates most of the Phase 8 coefficient tuning for new sets that resemble known reference sets.

**Pros:** Replaces what was an iterative tuning process with a feature-lookup step. Sub-hour calibration for typical sets.
**Cons:** Only works for sets that resemble existing reference points. Genuinely novel mechanics (e.g., a set with no removal, or one with massive splash incentives) may need manual coefficient work.

### Approach D — Ship-early, refine-later product positioning
Day-1 Oracle is a "70%-quality" recommender using Approaches A+B+C combined as a rough first pass. Over the first 4-6 weeks, calibration refines as:
- Community data flows in
- Anthony plays his own events (his decks become must_include references)
- User feedback flags errors

Users see a confidence label that shifts over time.

**Pros:** Aligns with how MTG community tools actually work (Arena's draft trainers, 17lands' tier lists). Day-1 viability is paramount; perfection is not.
**Cons:** Requires building a versioning/calibration-state system that doesn't currently exist. Users may distrust a "70%" label.

### Approach E — Narrower product scope
Pivot The Oracle away from "ready at set release" use cases. Examples:
- **Post-rotation Standard analysis** — months of data available, no time pressure.
- **Sealed format retrospectives** — analyze sets after the format has matured (3+ months post-release).
- **Cube design / collection valuation / draft archive analysis** — use cases where slow calibration doesn't bite.

**Pros:** Eliminates the scalability problem entirely by sidestepping its constraints. Plays to The Oracle's strengths (deep calibration quality).
**Cons:** Smaller commercial/personal value. May not match Anthony's actual product vision.

### Approach F — Hybrid: A + B + C + D, with Anthony's anchors as long-tail refinement
The pragmatic combination:
- Day-1 to day-7: Approach A (LLM-driven set profile) + Approach C (feature-based coefficient defaults) → ship initial Oracle for new set
- Week 1-3: Approach B (community data) flows in, supplements LLM tagging and surfaces archetype consensus
- Week 3+: Anthony's own plays generate personal anchor decks, refining the calibration for his use case
- All users see a confidence label that updates as data flows in

**Pros:** Achieves day-1 viability without abandoning calibration quality. Different fidelity at different time horizons matches actual format relevance curve.
**Cons:** Most complex. Requires building versioning + confidence-label infrastructure that doesn't currently exist. Coordinating multiple data sources adds engineering surface.

---

## 5. Critical questions for Grok

1. **Time budget.** What's a realistic wall-clock target for "Oracle is usable" after a new set releases? Anthony's gut suggests 4-6 weeks is too late and day-1 is required, but day-3 may be acceptable. Probe this — sealed format players' actual usage curves would inform this.

2. **Community data feasibility.** Are 17lands and similar sources actually rich enough to substitute for personal anchor decks? Their data quality, archetype tagging methodology, and time-to-availability post-set-release are domain knowledge Grok may have better than Claude does. Specifically:
   - How quickly does 17lands get statistically meaningful sealed data after a new set drops?
   - Is MTGGoldfish sealed deck data structured enough to feed a calibration pipeline?
   - Are there community APIs (Scryfall, 17lands public APIs, etc.) usable for automated ingestion?

3. **LLM-driven archetype detection viability.** Is approach A realistic? Specifically, do current frontier models (you, Claude, Gemini, etc.) actually correctly identify sealed archetypes from a set's card list alone, or do they hallucinate / miss real archetypes? If you have direct experience or knowledge here, weigh in.

4. **Product positioning honesty.** Is approach D (ship-early-refine-later with confidence labels) viable for a community where players are sensitive to tool fidelity? Or do players prefer "wait until it's good" over "use it now but it's 70%"?

5. **Are we missing approaches?** What's a sixth or seventh candidate we haven't considered? Particularly: are there MTG community precedents for handling the release-cadence-vs-calibration tension that we should learn from?

6. **Approach evaluation.** Given the candidate set, what's your best ranking? Anthony hasn't weighed in yet — your independent take helps us triangulate.

7. **Critical risk that's underweighted.** What's the biggest hidden risk in this analysis? The Phase 8 cycle exposed three structural target defects that the in-context author (Claude) missed. The pattern suggests there's probably a blind spot here too.

---

## 6. What we're not asking

Not in scope:
- Specific Phase 8 calibration details (Phase 8 is complete and merged).
- Stage 4-5 product features (not built yet).
- The "reference-deck structural derivation" framework redesign brief (deferred until scalability question is resolved).
- Commercial monetization strategy (Anthony's call, not a framework question).
- Specific tech-stack choices (Python, LP solver, etc. — already decided).

In scope:
- The viability and engineering shape of a per-set workflow at scale.
- Whether to pivot product scope (Approach E) vs. solve the scalability problem (Approaches A-D, F).
- Trade-offs between automation, fidelity, and time-to-release.
- Risk identification.

---

## 7. Process

When you respond:
- Anthony will read your response alongside Claude's independent analysis.
- The three of us triangulate.
- Anthony's lived MTG experience is the heaviest vote when AIs disagree or converge on something his gut flags.
- Output: a Phase 9 brief that commits to a path forward.

Take real care on this one. Phase 8 surfaced a pattern: when Claude (or any single author) defines targets in isolation, structural defects accumulate. We're explicitly using triangulation to avoid that here.

---

**End of review request.**
