# Code Kickoff — Marvel theme-builder experiment (the gated door-decision test)

**Cowork → Code (2026-07-09).** Context: `marvel_framework_gap_scoping_2026-07-09.md`
(read **Addendum 2** — the strong multimodality claim was corrected; gold cards are 96%
pair-coherent; the real gap is **color-anchored themes built in off-design pairs**) +
`marvel_framework_gap_grok_review_request_2026-07-09.md` + Grok's response.

**Purpose.** Decide *cheaply and empirically* whether the pair-atom's gap warrants a
schema/framework change or is an onboarding-discipline problem. We do this by running a **naive
color-anchored-theme builder as a parallel SHADOW** to the existing pair-atom instrument on the
same lived pools, scored on **engine-capture rate**. **Do NOT modify core Stage 2/3 schema** —
this is a throwaway experimental builder whose only job is to produce a number.

**Dependency (Anthony):** the experiment needs **6–8 lived MSH pools** with `ENGINE` tags
(intended payoffs). We have 2 (`marvel_capture/sealed_test_1,2.md`); Anthony is capturing 4–6
more. The metric harness already exists: `marvel_capture/measure_pool.py` (engine-capture,
slot-overlap, colors-match, appends `phaseB_results.json`). This kickoff adds the second column.

## §1 — Investigation (report before building)
1. **Theme extraction.** Derive the set's mechanic THEMES from the committed profiler output
   (`phase_10a_profiler_outputs/msh_*screened.json` `archetypes` + per-card `archetype_affinities`)
   and the release notes. A theme = a cluster of the 10 pair-archetypes sharing a mechanic +
   its anchor color(s), e.g. **Villain**={UB Villain Connive, BR Villain Aggro}, anchor B;
   **Prowess/Spells** anchor U/R; **Counters** anchor G; etc. **Report the theme list, which
   archetypes/cards map to each, and the anchor color(s)** — this mapping IS the hypothesis.
   Flag any archetype that doesn't cluster (e.g. WU Second Draw — profiler already flagged it
   incoherent).
2. **Confirm reuse points.** `marvel_ingest.ingest_pool`, `profiler_engine` affinities/tiers,
   `stage3_lp.build_deck` (can it take an arbitrary "engine card set" as the prioritized core?).
   Report what build_deck needs to run a theme's card set as the engine.

## §2 — Build (after §1 sign-off) — the naive theme builder
1. **Theme mass:** for a pool, score each theme by mass+quality of pool cards with an A/S-tier
   affinity to ANY archetype in that theme cluster (color-pair-agnostic). Pick the top theme.
2. **Color substrate:** theme anchor color + the best-supported 2nd (and 3rd, if the fixing
   supports it — this is also where 3-color gets a fair shot) chosen by pool card
   quality/removal/curve among the theme's cards.
3. **Build:** reuse `stage3_lp.build_deck` with the theme's high-affinity cards as the prioritized
   engine core; fill removal/curve as today. Stamp `provisional`/`experimental`.
4. **Harness:** extend `measure_pool.py` (or a sibling) to run BOTH builders on each capture and
   record, side by side in `phaseB_results.json`: `pair_engine_capture`, `theme_engine_capture`,
   slot-overlap, colors, per pool.

## §3 — PRE-REGISTERED success criterion (set now, before seeing results)
Over the 6–8 pools, the theme builder **materially outperforms** iff:
- median **engine-capture** (theme) − (pair) **≥ +2 of ~5 payoffs per pool**, AND
- theme ≥ pair engine-capture on **≥ ⅔ of pools** (no large regressions).
Outcome routing:
- **Meets bar** → the pair-atom is the binding gap → justifies scoping the theme-schema
  refactor (door b′) / theme-based authoring. Real signal, not n=2 speculation.
- **Fails / small delta** → the gap is onboarding-discipline + per-pair authoring/viability
  inside the existing atom → do NOT refactor. Bank the negative result.
Either way we exit with a decision backed by ≥6 pools, not 2.

## Scope / roles
Throwaway experimental builder + harness only — **no core schema change, no engine authoring, no
profiler API run** (uses the committed profile). Cowork drafted; Code implements in a worktree
(`marvel-theme-experiment`); Anthony provides pools + runs git; oracle-validator not required
(no gate touched). Firewall: every theme build stamped experimental, never a recommendation.

## Do NOT
- Do not touch Stage 2/3 schema, the profiler prompt, or engine authoring.
- Do not tune to the 2 pools we have (overfit). Build the mechanism; let the 6–8 decide.

---

## UPDATE 2026-07-10 — read BEFORE §1 (supersedes stale bits above)

Since this was drafted we (a) corrected the diagnosis and (b) captured the full baseline. Build
against THIS.

**Corrected diagnosis (scoping doc Addendum 2).** The strong "83% multimodal / wrong coordinate
system" claim was inflated (mono-color artifact). Gold cards are **96% pair-coherent**. The real,
narrower gap = **color-anchored THEMES** (Villain anchored on B, Prowess on U/R, Hero on W/G) that
a player can build with any second color, while the pair-atom defines each theme only on its 1–2
designed pairs. So theme extraction should treat a theme as **a mechanic + an anchor color**, and
let it be selected in ANY pair sharing that anchor (e.g. Villain=B → selectable in WB/UB/BR/BG).

**The measured pair-atom BASELINE (n=7 lived pools) the theme builder must beat:**
- **Engine-capture 6/27 = 22%** (per-pool: 0/5, 3/5, 1/4, 0/5, 0/3, 0/3, 2/2). **Colors-match 2/7.**
- **Clean subset — the 3 TWO-color pools:** engine **2/10 = 20%**, colors 2/3.
- Multicolor pools (4): engine 4/17, colors **0/4** (the 2-color atom can't represent 3–4c).
- Source: `marvel_capture/phaseB_results.json` (rebuilt, filename-keyed) + the 7 ENGINE-tagged
  captures `marvel_capture/sealed_test_1..7.md`. Harness to extend: `marvel_capture/measure_pool.py`.

**Revised §3 pre-registered success bar (report BOTH, decide on the clean subset):**
Run the theme builder on the SAME 7 pools; add a `theme_engine_capture` column beside the pair
column. Theme builder **materially wins** iff:
1. **On the 2-color subset (the trustworthy read):** theme engine-capture beats pair on ≥ 2 of the
   3 pools AND overall 2-color engine-capture rises by ≥ +15pp (from the 20% floor), with no pool
   regressing by >1 payoff; **AND**
2. **Overall (all 7):** theme ≥ pair on ≥ 5/7 pools.
Rationale for the subset weighting: engine-capture treats the human build as gold, and the
multicolor pools are greedy 3–4c piles that confound it — so the 2-color pools (human+tool agree
on colors) are where the number is honest.
- **Also report colors-match** for the theme builder, incl. whether it correctly goes 3-color on
  the multicolor pools (a place it should be *able* to beat the pair-atom's 0/4).
Outcome routing unchanged: **meets bar → justifies scoping the theme refactor; fails/small → gap
is onboarding-discipline + per-pair authoring/viability, bank the negative result.** Do not overfit
— build the mechanism, let the 7 pools score it.
