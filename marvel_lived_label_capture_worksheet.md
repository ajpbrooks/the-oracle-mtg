# Marvel (MSH) — Lived Type-Label Capture Worksheet

**Purpose:** record YOUR independent archetype-type call for each Marvel color pair **before** reading the model's output (`MSH-2.reference_labels_by_color_pair`). This is what converts the D-4 N=2 measurement from circular (labels = model output) to a real held-out accuracy test, and upgrades MSH-2 from spoiler-derived → lived.

**Discipline — do NOT skip:**
1. Fill this in from **your own lived Marvel sealed play** (6/23 Arena onward), based on how each archetype actually wants to be built.
2. **Do not look at the profiler's `archetype_type` / `type_confidence` for any pair until this sheet is fully filled and saved.** Glancing first contaminates the whole exercise.
3. Type must be exactly one of the 7 locked enum tokens: `synergy-payoff`, `spell-velocity`, `aggro`, `control`, `midrange`, `combo`, `novel`.
4. When done, hand to Cowork → compare against MSH-2 → that's the lived N=2 result.

**Enum quick-reference (so you're not reaching for definitions mid-fill):**
- `synergy-payoff` — a build-around payoff engine that wants its slots for enablers over removal.
- `spell-velocity` — noncreature-spell / tempo engine; removal is a ceiling not a target.
- `aggro` — proactive beatdown; removal typically below color prior.
- `control` — grindy; removal at or above color prior.
- `midrange` — fair value; removal ≈ color prior.
- `combo` — assembles a specific win; removal incidental.
- `novel` — none of the above fit; a genuine no-anchor strategic axis.

---

## Capture table (fill the two right columns from lived play only)

| Color pair | Your archetype-type call | Your one-line reason (what the deck's plan is) |
|---|---|---|
| WU | control | Hero support and card draw/Power-up engines. Wants to stablize and protect key pieces, and grind with value and flash-speed spells |
| WB | midrange | Strongest Villain connive and Plan engines paired with white Hero/value and removal. Balanced mix of interaction, connive payoffs, and fair threats |
| WR | aggro | Hero beatdown with first strike, vigilance, and damage spells. Plus some teamwork upgrade potential. Proactive pressure and curve-out focused. |
| WG | synergy-payoff | Heavy +1/+1 counter theme and landfall plan payoffs. Wants enablers (counters, landfall) and big payoff creatures/effects. |
| UB | synergy-payoff | Classic connive and draw and power-up engine on creatures (Bold Biochemist, A.I.M. Scientists, etc.). Prioritizes enablers and payoffs over pure removal density. |
| UR | spell-velocity | Prowess (Crimson Operative), spell copying (Fin Fang Foom), and non creature spell synergies. Tempo plan that is supported by instants/sorceries and power-up mechanic. |
| UG | midrange | Ramp/value creatures and connive and counter synergies. Fair to powerful midrange that builds through +1/+1 counters and draw engines. |
| BR | midrange | Villain synergies (connive, Crossbones, Baron Strucker) and removal and direct damage. Grindy or sacrifice centered midrange rather than pure aggro. |
| RG | midrange | Big creatures, fight, enrage (Hulk), reach/trample, and power-up potential. Value midrange with power and some reach. |
| BG | control | Villain Plan engines (Construct a Cosmic Cube, Doom Reigns Supreme) and attrition and recursion. Slow and grindy control plan that wins with big plan payoffs. |

*(10 guild archetypes; pairs listed in the run's order. If your lived experience says a pair's real archetype differs from the guild theme, label what you actually played.)*

---

## After filling — handoff note for Cowork
- Compare each lived call to `MSH-2.reference_labels_by_color_pair` (the model output) → lived N=2 accuracy.
- Any lived≠model pair is a genuine independent miss — feed it into the synergy-payoff↔midrange boundary analysis (`phase_10c_d4_n2_type_accuracy_2026-06-16.md` F3/F4) and the color-pair ceilings investigation.
- Pay special attention to **UB**: it's `synergy-payoff`/high-confidence in the model and the contested call across both prior sets — your lived read on whether UB wants its slots for the connive payoff vs. for removal is the single most informative data point.
- On agreement, MSH-2 graduates from spoiler-derived → lived; on disagreement, that's the first real accuracy signal the classifier has had.
