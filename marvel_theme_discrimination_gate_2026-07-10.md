# Theme-Discrimination Gate — before scoping the door-b′ refactor (2026-07-10)

**Why this exists.** The theme experiment cleared its pre-registered bar (2-color engine-capture
20%→100%, +80pp) and validated the *direction* (theme-coordinate beats color-pair). But Cowork
verification found the magnitude is confounded: the builder picked **Villain 6/7** (always colors
BRU), the un-normalized mass metric is **cluster-size biased** (Villain = 2-archetype cluster
UB+BR → unions the most S/A cards), and the "clean" 2-color subset (test_1,5,7) is **all
black/villain pools**. So the experiment shows theme>pair but does NOT show the builder picks the
*right* theme per pool. **This gate decides that one question — cheaply — before anyone commits to
re-keying the pipeline.**

**The question:** does the theme builder genuinely DISCRIMINATE the correct theme per pool, or does
it default to the dominant cluster (Villain) and win only because the test set is villain-heavy?

## Part 1 — Anthony (capture, ~15 min; no new play strictly required)
Add one line to each of the 7 captures: your **honest intended theme** — what you actually built
around (not what the tool said). One token, e.g. `Villain | Prowess | Counters | Hero | Artifacts |
Graveyard | Power-up | Second-Draw`. Put it in META:
```
- intended_theme: Prowess
```
- Tag by what you BUILT, blind to the builder's pick. If a pool genuinely supported two, tag the
  primary and note the second.
- **Diversity is the whole point.** Count how many of the 7 are **non-Villain**. If it's < 3, the
  discrimination test is underpowered → capture 2–3 more pools whose intended theme is non-Villain
  (Prowess / Counters / Hero) when you next play. Everything else can run on the existing 7 now.

## Part 2 — Code (extends the marvel-theme-experiment branch)
1. **Parse `intended_theme`** from the capture META into the results.
2. **Add cluster-size normalization as a toggle** on the theme-mass metric (Q1 was Σ base_quality
   over S/A cards; that favors bigger clusters). Normalized variant = e.g. mass **per member
   archetype**, or per-S/A-card mean — pick one, document it, do NOT tune it to win.
3. **Theme-match metric:** for each pool, `builder_pick == intended_theme` (bool). Report:
   - **theme-match rate** overall, and **restricted to non-Villain pools** (the decisive cut);
   - **Villain-pick frequency**, un-normalized vs normalized (does normalization break the default?);
   - engine-capture split by whether the theme matched (does capture only win when the pick is right?).
4. Run un-normalized vs normalized on the same pools. No new schema; experimental branch; builds
   stay firewalled.

## §3 — PRE-REGISTERED read (set now, before results)
Let `nv` = # non-Villain pools (need `nv ≥ 3` for a verdict; else "underpowered — capture more").
- **DISCRIMINATES → scope door-b′ refactor.** Normalized builder gets **non-Villain theme-match
  ≥ ⌈2·nv/3⌉** (picks the right non-villain theme on ≥ ⅔ of non-villain pools) AND Villain-pick
  frequency falls to roughly the true villain base-rate (no longer ~6/7). The +80pp then reflects
  real per-pool theme identification, not homogeneity.
- **DEFAULTS TO VILLAIN → NOT a refactor; it's an onboarding heuristic.** Normalized builder still
  picks Villain on most non-Villain pools (non-Villain theme-match < ½) → the win was the test set
  + cluster bias. Bank the cheaper finding: "for these pools, playing the dominant Marvel theme
  ≈ best," which is a per-set onboarding note, not a pipeline change.
- **Mixed/underpowered → capture more non-Villain pools, re-run.** No refactor decision on thin data.

## Scope / what this gate is NOT
- Not the refactor. Separately, door-b′ design must still address caveat (1): **colors-match 0/7** —
  the naive builder always plays the theme's designed colors and never reconstructs the human's
  pair; a real refactor needs a **pool-driven 2nd-color chooser**. That's a design requirement for
  b′, independent of this gate's discrimination question.
- No tuned weights (same discipline as the experiment). Normalization is a principled de-bias, not
  a knob dialed to pass.
- Uses only committed profiler numbers. Cowork verifies; Anthony runs git; do NOT merge the
  experimental branch.
