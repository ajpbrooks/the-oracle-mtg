# Grok Review Request — Archetype-Tracking Unit & 3-Color Set Handling (2026-06-17)

**For:** Grok (MTG sealed-domain consult, per AI-tool governance — framework-level structural decision).
**Role:** domain reviewer. We want your sealed-limited expertise on the *shape* of archetype tracking, not card-by-card calls.
**Companion doc:** `archetype_unit_convention_brief_2026-06-17.md` (our provisional decision — please read first; push back on it).

---

## Data & scope discipline (please honor)
- **Lock all card facts to our data.** If you reference specific cards, use our committed pool dumps (`marvel_msh_card_data.json` for Marvel; the `phase_10a_profiler_outputs/*_screened.json` files for SOS/TMNT). **Do not web-scrape** card lists.
- **Scoped files** (read these, not the whole repo): `archetype_unit_convention_brief_2026-06-17.md`, the archetype-identification + `archetype_type` enum sections of `profiler/prompts/profiler_prompt_v4.md`, and any one of the `*_screened.json` outputs as an example of what we currently emit.
- For released wedge sets (e.g., Tarkir: Dragonstorm) reason **structurally** (the five three-color clans as designed archetypes) — we are not asking you to enumerate that set's cards.

## Context in one paragraph
The Oracle is a sealed deckbuilding/valuation tool. Per set, an LLM profiler emits archetypes, each with a color identity, structural priors (notably `removal_density`), and an `archetype_type` (one of: `synergy-payoff, spell-velocity, aggro, control, midrange, combo, novel`). We tracked Strixhaven (SOS) as its 5 designed two-color colleges, but TMNT and Marvel as **all 10 two-color pairs** — a convention that drifted unexamined. Our provisional decision: **track all sealed-reachable configs at the set's designed granularity, tag each `designed` vs `coverage`, and make the set's archetype "axis" a per-set parameter** read from the official set overview. Everything (prompt, schema, the in-progress color-pair removal ceilings) currently hardcodes a 2-color atom.

---

## Questions (sealed-limited framing)

**Q1 — Sealed substrate.** For a *sealed* optimizer that must handle whatever colors a pool forces, is "track all 10 two-color pairs (designed-tagged)" the right substrate? Or does sealed reality argue for a different atom — e.g., reasoning in terms of a **2-color base + optional splash** rather than fixed pairs? Where does the fixed-pair model mislead in sealed?

**Q2 — Wedge/shard sets (the core question).** For a 3-color-designed set (wedge like Tarkir, or shard), what is the right archetype unit *for sealed specifically*? Our provisional model is "5 designed trios as primary archetypes + the 10 two-color pairs as sealed substrate (~15 units)." Critique it. Concretely: in a 3-color-designed sealed format, roughly what share of competitive sealed decks are **true three-color** vs **two-color + light splash** vs **strictly two-color**? That ratio should drive whether trios or pairs are the primary unit.

**Q3 — Axis enumeration completeness.** We want a per-set `archetype_axis` parameter. Is `{2-color-guild, 3-color-wedge, shard, other}` complete for the kinds of archetype structure you've seen drive *sealed* environments? What else should be first-class (4-color/domain, mono-color-matters, artifact/colorless-centric, "no fixed archetype" / good-stuff sets)? We'd rather parameterize the real categories than discover them mid-onboarding.

**Q4 — Type enum under 3-color.** Does our 7-token `archetype_type` taxonomy survive three-color archetypes, or do wedges/shards introduce build-plan types or removal-priority behaviors the current enum doesn't capture? (The type drives a removal-density ceiling, so a missing type = a wrong ceiling.)

**Q5 — Tag-anchoring risk.** The `designed` tag is meant as a soft prior (routes engine effort, calibrates synergy expectations) and **never** a hard constraint on the optimizer. Do you see a failure mode where a `designed`/`coverage` split nonetheless biases the build away from a pool's genuinely-best "undesigned" pair? How would you keep the tag soft?

## What we're NOT asking
- Not asking for a card-level archetype list for any set.
- Not asking whether to build 3-color machinery now (we won't until a wedge set is queued) — only whether the *design/convention* is sound so we record it correctly.

## What a useful response looks like
A short verdict on each Q with sealed-domain reasoning; explicit disagreement where our provisional model is off; and — for Q2/Q3 — the rough empirical ratios / category list that would let us set the parameter rather than guess. We tiebreak via Cowork→Anthony per governance; your input vets the framework, it doesn't auto-adopt.
