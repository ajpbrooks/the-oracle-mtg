# Marvel Framework-Gap Scoping — Phase B findings (2026-07-09)

**Question (Anthony):** the two lived-pool measurements both failed the same way — is that a
tunable engine-quality gap, or a framework-level limit that neither Phase-B door (author vs
profiler-affinity-fix) can reach full strength through?

**Method:** 2 lived pools (WB villains, URG tempo) + structural analysis of the 314-card `msh`
pool and the committed profiler output, with **SOS/TMNT as controls**.

## Finding 1 — Marvel is structurally multimodal; SOS (the set the pipeline fits) is not
Profiler `card_assignments` carry per-card `archetype_affinities`. Share of cards with ≥2
archetype affinities:

| set | multi-archetype cards | avg archetypes/card | # archetypes | design |
|---|---|---|---|---|
| **SOS** | **43%** | 1.45 | 5 | 5 two-color guilds (Strixhaven) |
| **MSH** | **83%** | 2.38 | 10 | 10-pair, mechanic-themed |
| **TMNT** | **88–94%** | ~3.0 | 10 | 10-pair, mechanic-themed |

SOS cards mostly belong to **one** guild → the pipeline's one-archetype-per-color-pair model
*fits* it (and authored SOS is the 5/6 champion). Marvel is 2× as multimodal. It is **not a
SOS-shaped set.**

## Finding 2 — The mechanism: archetypes are mechanic THEMES that span color pairs
Marvel's archetypes are cross-cutting themes (Villain-connive, Prowess, +1/+1 Counters,
Graveyard, Power-up) carried by cards across many colors, **not** siloed per pair. Cross-pair
pull (share of a pair's playable cards whose top affinity is a *different* archetype than the
pair's label) is **55–83% on every pair**. Both lived pools failed exactly here:
- **Pool 1 (WB):** built Villains; the profiler's only WB archetype is "Equipment Valor," and
  Villain lives in its UB/BR archetypes → it cut the villain engine (Baron Strucker, Madame
  Masque, Construct a Cosmic Cube) + bombs, backfilled hero/equipment filler.
- **Pool 2 (URG):** built UR-Prowess; the profiler's UR archetype is "Artifacts," Prowess lives
  in WR → it cut Crimson Operative ×2 + Trickster's Stratagem ×2, backfilled artifacts.

The failure is **the pair→single-archetype schema**, not the affinity numbers.

## Finding 3 — Marvel is splash-friendly; the two-color atom is a separate limit
82% of the 314 are **mono-color** cards (17% two-color, 1% three-color-cost) and the set has a
fixing-land cycle (Anthony played 4 nonbasic fixers in *each* deck). Mono-heavy + fixing =
easy splashes; **Pool 2 was a genuine 3-color deck.** The pipeline hardcodes the two-color atom
(Stage-2 config = 2 colors + one splash; runbook Step 1b: 3-color = STOP, unbuilt). This hits
**authored engines too** (SOS/TMNT engines are all 2-color) → orthogonal to the engine door.

## Conclusion — the Phase B door was mis-framed
The hypothesized door **(b) "fix profiler affinity-data quality" is off the table**: the
profiler's schema emits exactly one archetype per color pair, so it *structurally cannot*
represent theme archetypes that span pairs — no amount of affinity tuning changes that. The gap
is the data **model**, not the data **quality**.

What actually remains for full strength on a multimodal set:
- **Door (a) — author mechanic-theme engines.** The **TMNT precedent**: TMNT (equally multimodal)
  was onboarded with **4 authored theme engines** (Sneak / Alliance / Disappear / Mutagen),
  matched by synergy content, not 10 rigid pairs. This is the *proven* path to full strength for
  a theme set. Cost: manual authoring (reverses the standing "don't hand-author Marvel engines"
  decision); doesn't scale to every future set.
- **Door (b′) — profiler SCHEMA redesign** to emit mechanic-theme archetypes instead of 10 pairs.
  Preserves the scalable vision, but is a real prompt/schema research effort — much larger than
  the "affinity tuning" we had penciled in, and unproven.
- **Plus (c) — multicolor / two-color-atom** support (Stage-2 axis work), needed **regardless of
  the engine door** if splashing is common in Marvel (it is).

**Net:** "full strength on Marvel" is not one engine decision. It is (author theme engines **or**
redesign the profiler schema) **AND** a multicolor fix. Affinity-tuning alone — the thing Phase B
was set up to test — cannot get there. Evidence base: n=2 lived pools + the structural/control
analysis above; the structural numbers, not the two pools, carry the conclusion.

---

## ADDENDUM — TMNT precedent check (2026-07-09, corrects the door-(a) claim above)

The door-(a) bullet called TMNT "the *proven* path to full strength." **That was overstated.**
Ran `engines_for("TMNT")` + the Phase-A spine on a real 89-card TMNT pool:
- **Mechanically sound:** resolves 4 authored theme engines (Mutagen/Sneak/Disappear/Alliance),
  auto-detects a theme (**TMNT Disappear**, BU), builds Optimal 23 end-to-end. Component smoke
  test (`smoke_test_tmnt_engines.py`) separately confirms theme cards tier B+ correctly.
- **Quality UNPROVEN:** there is **no** TMNT end-to-end build-quality validation — no analog to
  SOS's 6/6 anchor gate; the one committed reference (`phase_10b_B_tmnt_anchor_build.json`) is
  metrics-only for a *different* (BW sneak/Alliance) pool; `phase_10b_decisions` §1 states TMNT
  generation was "un-run end-to-end." No reference deck to grade the build I just produced.

**Corrected conclusion:** the ONLY end-to-end full-strength validation anywhere is **SOS — a
LOW-multimodality set** (43%). For high-multimodality sets (Marvel, TMNT) **no door is
quality-proven**, authoring included. Authoring still ranks *above* profiler-affinity-tuning
(authored engines can represent themes; the profiler schema structurally cannot), but "author =
proven full strength" is false. Full-strength on a multimodal set is, as of today, **unproven for
every approach** — which raises the stakes on getting the door choice right.

**Minor finding:** `engines_for("TMT")` raises; the authored engines are tagged `set_tag="TMNT"`
while the loader/runbook use set code `tmt`. Latent code-vs-tag normalization gap (not blocking).

---

## ADDENDUM 2 — CORRECTION after Grok review + clean re-test (2026-07-09)

**Grok's Q1 skepticism was correct; the strong multimodality claim above is largely an artifact.**
Clean test (gold 2-color cards only — mono-color flexibility removed entirely, set-based pair
comparison): **51/53 (96%) of color-locked cards map to their OWN pair's archetype** (only
Scientist Supreme BU→UR, Speedball RU→WR cross). The **55–83% "cross-pair pull" and the 83%/2.38
multimodality headline in Findings 1–2 are inflated** by mono-color cards being color-legal in up
to 5 pairs. **Do not cite those numbers as evidence the pair atom is the wrong coordinate system.**
(Note: an earlier gold re-test showed a spurious 83% due to an alphabetical-vs-canonical pair
sort bug; corrected here to 4% cross via set comparison.)

**Corrected diagnosis (narrower, cheaper).** Gold cards respect pairs; the two lived failures come
from **mono-color-anchored THEMES** (Villain on B, Prowess on U/R) that a player can build with any
second color, while the pair-atom only defines that theme on its 1–2 designed pairs. Pool 1 failed
because there is no "WB-Villain" archetype (WB=Equipment only), not because WB is the wrong
container. The real gap = **"one archetype per pair is too few when a pair admits a second,
color-anchored theme"** — NOT a wholesale coordinate-system failure. The expensive theme-schema
refactor is likely **not** warranted on this evidence.

**Still open / untested:** whether a single pair genuinely hosts 2+ strong archetypes (Grok's
unsupervised-clustering test would settle it; the gold metric doesn't). n=2 remains too small.

**Agreed next step (Grok Q4, endorsed):** gate any change behind a cheap experiment — 6–8 lived
pools scored on **engine-capture rate** (were the human's payoff cards kept or cut?), optionally
vs a naive "allow a 2nd color-anchored archetype per pair" prototype. Cheap (prompt/curation +
metric), no core schema change, and it locates the gap between "onboarding discipline" and
"refactor" before spending either. **Housekeeping:** (a) the archetype-unit convention brief needs
an explicit mechanic-theme-axis case before ratification; (b) don't harden the color-pair ceilings
work around the pair atom until this settles.
