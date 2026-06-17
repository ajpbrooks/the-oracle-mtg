# Grok Response Record — Archetype-Tracking Unit & 3-Color Handling (2026-06-17)

**Source:** Grok (MTG sealed-domain consult), responding to `archetype_unit_convention_grok_review_request_2026-06-17.md`. Carried by Anthony.
**Governance:** Grok input **vets through Cowork → Anthony tiebreaks**; this is a record + Cowork vetting note, not an auto-adopt.

---

## Grok's verdicts (faithful summary)

- **Q1 — Sealed substrate.** All 10 pairs + designed tag is the right atom. Sealed is pool-constrained, not design-constrained; restricting to designed pairs blinds Stage 2/3 to legal high-EV builds. Fixed-pair model is fine because **splash logic already lives downstream** (Stage 2 splash-candidate scoring + Stage 3 LP splash tax) — no need to change the atom to "base + splash"; just keep the substrate complete. A base+splash atom would add complexity for little gain.
- **Q2 — Wedge/shard.** The "5 trios primary + 10 pairs substrate (~15 units)" asymmetry is correct. True 3-color manabases are fragile in limited. Grok's sealed deck-shape estimate for wedge sets: **true 3-color 25–35%, 2-color + 1–2 splash 45–55%, strict 2-color 15–25%.** Trios should be the profiler's first identification target (deep engines + calibrated density live there); the optimizer must stay free to build any pair the pool actually supports.
- **Q3 — Axis enum.** `{2-color-guild, 3-color-wedge, shard, other}` is a strong start; **add `4-color/domain` and `artifact/colorless-centric`** as first-class. "Mono/devotion" and "no-fixed-archetype/good-stuff" can live under `other` + a free-text note (escape hatch) until a set ships that way.
- **Q4 — Type enum under 3-color.** Survives intact; the 7 tokens are build-plan-focused, not color-count-focused. Wedges manifest as "greedy midrange" / "splash-enabled control" — already covered. The 3-color nuance belongs in the **per-archetype removal-density priors (the phase_10c ceilings work), not in exploding the enum.** Extend only if a clan introduces a genuinely new removal-priority pattern.
- **Q5 — Tag-anchoring risk.** Real but manageable; "designed = soft prior" is the key win. Main failure mode = leakage (profiler emits only designed, or LP/ceilings quietly penalize coverage pairs). Mitigations: tag routes engine effort + density calibration only, never a hard filter; identification step always scans all reachable units; ceilings written unit-agnostic; explicit doc in prompt + runbook; **leakage would show up in the must_include / quality_sum gates during calibration** (built-in observability).

## Grok's next-step questions
1. For wedge sets, should profiler identification attempt **trio detection first** (bias toward the 5 designed trios) before the pair substrate, or treat all ~15 units symmetrically?
2. In the phase_10c ceilings work, model **splash depth / fixing quality** as a modifier on the removal ceiling for coverage pairs played as splashes?
3. Want Grok to draft the exact "determine axis → enumerate units → tag" runbook step (incl. how to parse the official overview)?

---

## Cowork vetting (governance: external input vets here)

**Concur on all five verdicts** — they match our provisional model and the reasoning is sealed-sound. Three caveats / refinements, none blocking:

1. **The Q2 ratios are Grok's domain *estimate*, not measured data.** Treat 25–35 / 45–55 / 15–25 as a directional prior, **not** a number to hardcode anywhere (anchors-before-formulas). Their *structural* implication is the durable part: since 2-color+splash is the **modal** wedge-sealed shape (~half), the pair substrate is not a fallback — it's the most common deck shape, which directly answers next-step Q1 (you can never skip the pair scan).
2. **`wedge` and `shard` can collapse to one `3-color` axis value.** The allied-vs-enemy distinction changes *which* trios exist, not the *handling* (3 designed trios + pair substrate, identical pipeline). Carrying two enum values for identical behavior is a future-confusion risk. Recommend one `3-color` value with an optional `allied|enemy` sub-note.
3. **Q4's verdict reinforces our F5 finding** (the UB type was right; the ceiling was the bug). Same shape here: keep the type layer stable, let the per-archetype density priors carry the texture. Consistent — adopt.

**Recommendations on the three next-step questions** (design-record level; all gated behind a wedge set actually being queued — no build now):

- **NSQ1 — trio-first for *tagging*, full substrate *always* for enumeration.** Not symmetric, not trio-only. Identify trios first to assign the `designed` tag + route engine effort; but always enumerate all pairs because (Grok's own ratio) the modal deck is a 2-color+splash, so pairs are never skippable. This is just our provisional model stated precisely; full ~15-unit enumeration always, trio-first is reasoning order only.
- **NSQ2 — DEFER the splash/fixing ceiling modifier.** It's a real idea but it's premature: we have not yet validated the *base* per-archetype removal ceiling on lived anchors (that's the current lead item, gated on lived Marvel). Adding a splash-depth + fixing-quality modifier now is exactly the unvalidated-complexity trap. Record as a candidate extension, gated behind (a) base ceiling validated, and (b) a wedge set queued.
- **NSQ3 — Cowork drafts the runbook step, not Grok.** It's our procedure doc (governance: Cowork owns state/procedure docs), and the confirmed 2-color path can graduate **now**. We fold Grok's confirmed framework in; we don't outsource the doc. (Done in this session — see runbook update.)

**Disposition:** convention **RATIFIED for the 2-color default** (effective now; Marvel/TMNT conform). Wedge/shard framework **Grok-endorsed, implementation deferred** until a 3-color set is queued. Type enum unchanged. Axis enum extended (+`4-color/domain`, +`artifact/colorless-centric`; `wedge`/`shard`→ one `3-color`). NSQ1 answered (trio-first tag / full enumeration); NSQ2 deferred; NSQ3 Cowork-drafted into the runbook.
