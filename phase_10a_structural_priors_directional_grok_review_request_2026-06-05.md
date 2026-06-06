# The Oracle — Structural Priors as Directional Guidance: External Review Request

**Date:** 2026-06-05
**Reviewer:** Grok
**Requester:** Anthony (project owner) + Claude (in-Cowork drafter / QA)
**Feedback style requested:** Direct, critical, realistic. Actively probe for logical holes, weak assumptions, and structural flaws. Cold hard truth over optimism. Supportive in tone, rigorous in analysis — surface problems clearly, not softly.

**Domain note.** This is a sealed-format / player-behavior question, which is your strongest zone. We are deliberately **not** asking you to design our optimizer or our acceptance math — we want your lived-sealed-experience read on whether a modeling assumption is true across sets. Push back hardest on the domain claims in §3–§4.

---

## 1. Bounded context (only what you need)

The Oracle builds sealed decks. Part of the pipeline estimates, per archetype, three **structural priors**:
- **Removal density** — expected number of removal slots in a competently built 23-card maindeck.
- **Curve** — expected mana-curve shape (counts per CMC bucket).
- **Creature/archetype density** — roughly how many creatures / on-plan cards.

Until now these have been treated as **near-hard targets**: the deck builder is penalized for missing them, and an acceptance test flagged a build as a miss if its removal deviated from the prior by more than ~1 slot.

We are considering reframing **all three** from hard targets to **soft directional guidance with an extreme-flag floor** — i.e., the priors *shape* the build but don't gate it, and we only hard-flag genuinely broken extremes. We want your read on whether that's correct sealed-domain modeling before we commit.

---

## 2. The empirical trigger

We ran the estimator on a recent set and compared one archetype against a real, high-performing sealed deck (7-1 record):

- Archetype: a WB tempo/synergy deck (Ninja "sneak" + sacrifice/leaves-the-battlefield payoffs).
- Estimator's removal-density prior: **4.5 slots.**
- The actual 7-1 deck ran **~3.0** removal (counting pseudo-removal: a destroy-conditional, an exile aura, a sneak-gated exile creature, and a "can't attack/block" aura at 0.5).
- The deck's pilot (project owner, strong sealed player) judges **4.5 to be a defensible prior** — the deck simply ran a bit light because the pool's *additional* removal was off-color or low-quality and didn't earn a slot over the synergy cards.

So the "miss" (4.5 vs 3.0) wasn't a modeling error — it was the gap between an abstract "what this archetype wants" number and what a correct build does given a specific pool.

---

## 3. The proposed reframe (what we'd commit to)

**All structural priors become directional, not gating.** Rationale:
1. **Pool availability dominates.** You can only run removal/curve-fixers/creatures that exist in your pool at playable quality. Forcing a build to hit a removal count can drag in off-color or weak removal that a good player correctly cuts.
2. **Reasonable players disagree.** Whether to cut two synergy cards for one more removal spell is a judgment call, not a solved number.
3. **Hard structural targets have already burned us once** — universal curve/density targets turned out infeasible against real pools in an earlier phase.

We keep **must-include cards** and a **card-quality floor** as the hard anchors, and we keep a **per-axis "extreme flag"** that fires only when a build is genuinely fragile/broken (not merely off-target).

---

## 4. Critical questions for you

### 4.1 Is the directional reframe right — per axis?
For each of removal, curve, and creature density: is it genuinely a soft/judgment axis in sealed, or are there cases where a **hard floor is real** and we'd be wrong to soften it? Be specific about where a floor genuinely exists.

### 4.2 Where are the real floors? (the extreme-flag thresholds)
We want to flag genuinely broken builds, not off-target ones. From your sealed experience, what are the honest "this deck is fragile/non-functional" thresholds — e.g.:
- Removal: is there a floor below which a sealed deck is structurally cooked (≤1? ≤2?), and does it depend on archetype (aggro vs control)?
- Curve: what curve shapes are genuinely unplayable vs merely suboptimal (too many 5+? too few 2s?)?
- Creature count: is there a hard creature floor for a non-dedicated-control sealed deck (e.g., <13–14)?

### 4.3 Archetype-dependence
Does the "floor vs directional" answer change by archetype? Our intuition: control wants a genuine removal floor; aggro/tempo wants a creature/curve floor and is fine light on removal. Is that the right cut, or too crude?

### 4.4 Cross-set generalization (the load-bearing one)
The whole point of this system is to work on **new sets** at release. Do removal/curve/density behave **consistently enough across sealed sets** that set-agnostic directional priors + floors will hold — or do set mechanics shift these enough that per-set recalibration of even the *floors* is needed? Where would set design most break a set-agnostic floor?

### 4.5 The trigger case specifically
Was 4.5-vs-3.0 removal on a WB tempo/sneak deck a real over-estimate, a defensible prior, or noise? Does your read support the owner's "defensible, the pool just didn't justify more" call?

---

## 5. What we are NOT asking
- Don't design our optimizer weights or acceptance-criteria math.
- Don't opine on our pipeline architecture.
- We don't need set-specific tier-list knowledge — this is about general sealed structure across sets.

## 6. Output we'd find most useful
Per-axis verdicts (directional vs floored, with the floor value where one exists), the archetype-dependence cut, and your single biggest "you're about to be wrong about X" flag. Bullet-level is fine; depth over polish.
