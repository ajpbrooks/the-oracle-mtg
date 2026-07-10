# Grok Review Request — Marvel "framework gap" diagnosis (2026-07-09)

**What we want:** an independent, adversarial read. We ran a scoping analysis and reached a
conclusion; we are **deliberately withholding our conclusion and recommendation** so you form
yours from the evidence. Please **try to break the diagnosis** before endorsing it. Two specific
soft links are called out at the end — spend your skepticism there.

## The system (what you're evaluating)
The Oracle is a sealed-deck optimizer for MTG. Its core structural assumption: a set's playable
archetypes = **the 10 two-color pairs, one archetype per pair**. A per-set "profiler" (an LLM)
emits exactly one archetype per color pair (10 total) + per-card `archetype_affinities`. The
optimizer scores a sealed pool → picks the best-fit pair-archetype → builds 40. It also hardcodes
a **two-color atom** (a deck = 2 main colors + optional 1-color splash).

This model was validated **end-to-end on Strixhaven (SOS)**: 6 anchor pools, correct archetype
5–6/6, an authored engine set that is our quality benchmark. We are now onboarding **Marvel
(MSH)** and two lived sealed pools built by our tester diverged sharply from the tool.

## The evidence

**(1) Multimodality — share of pool cards the profiler gave ≥2 archetype affinities:**
| set | multi-archetype cards | avg archetypes/card | #archetypes | design |
|---|---|---|---|---|
| SOS | 43% | 1.45 | 5 | 5 two-color guilds |
| MSH | 83% | 2.38 | 10 | mechanic-themed |
| TMNT | 88–94% | ~3.0 | 10 | mechanic-themed |

**(2) Cross-pair pull (MSH):** for each color pair, the share of cards *playable* in that pair
(color_identity ⊆ pair) whose **top** affinity is a *different* archetype than the pair's label:
**55–83%, on all 10 pairs** (WB 78%, UR 78%, UG 82%, BG 83%).

**(3) Two lived pools, tool vs human build (23 nonland slots each):**
- Pool 1 (WB): human built **Villains** (connive + removal). Tool picked its WB archetype
  "Equipment Valor," shared 15/23, and **cut** the villain engine (Baron Strucker, Madame Masque,
  Construct a Cosmic Cube) + bombs; **added** hero/equipment role-players. (The set's Villain
  archetypes are UB and BR, not WB.)
- Pool 2 (URG, 3 colors): human built **UR-Prowess splashing green**. Tool picked "UR Artifacts,"
  dropped green, shared 12/23, **cut** the prowess payoffs (Crimson Operative ×2, Trickster's
  Stratagem ×2); **added** artifacts. (The set's Prowess archetype is WR, not UR.)

**(4) Multicolor:** 82% of the 314-card pool is mono-color (17% two-color, 1% three-color-cost),
plus a fixing-land cycle; our tester's pool 2 was a genuine 3-color deck.

**(5) Precedent state (important, corrected):** TMNT is equally multimodal and was onboarded with
**authored mechanic-theme engines** (Sneak/Alliance/Disappear/Mutagen). Those engines are
validated at the **component** level (theme cards tier correctly) and **run** end-to-end (produce
a themed 23-card build), but TMNT build **quality was never validated** end-to-end (no anchor-pool
gate like SOS's). So: the *only* end-to-end quality-validated set is SOS, which is *low*
multimodality.

## Questions for you (diagnose independently; disagree freely)
1. **Is the multimodality read over-stated?** The 83% and the 55–83% cross-pull could be inflated
   by (a) mono-color cards being "playable" in five pairs each, and (b) an LLM profiler listing
   secondary affinities generously. Is Marvel genuinely a poor fit for one-archetype-per-pair, or
   are we mistaking card *flexibility* for archetype *multimodality*? How would you test this
   cleanly?
2. **Is one-archetype-per-color-pair the actual failure**, or is the color-pair *viability
   scoring* (which stranded WB-Villains because Villain "lives" in UB/BR) the real culprit — a
   different and possibly smaller fix?
3. **Could an LLM profiler emit mechanic-*theme* archetypes** (Villain, Prowess, Counters) decoupled
   from color pairs, or is per-pair emission fundamental to keeping it well-posed? I.e., is a
   "theme-schema" profiler a modest prompt change or a hard problem?
4. Given no approach is quality-proven on a *multimodal* set, **what would you do** to reach a
   trustworthy Marvel optimizer, and what's the cheapest experiment that would most reduce your
   uncertainty? (n so far = 2 lived pools.)

Please give your own diagnosis first; we'll compare it to ours after.
