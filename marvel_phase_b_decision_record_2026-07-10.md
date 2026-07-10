# Marvel Phase B — Decision Record / Closeout (2026-07-10)

**Goal that opened this:** get the sealed optimizer to *full strength* on Marvel (`msh`).
**Outcome:** Phase A shipped; the quality question is answered with evidence; Marvel rests in a
documented state. No further build justified on current evidence.

## What shipped (on master)
- **Phase A** — the set-agnostic engine seam (`engines_for(set_code)`), real pool ingestion, the
  provisional firewall, `orchestrator --set`. SOS byte-identical (canary held), independently
  reproduced. A Marvel pool now runs end-to-end as a **provisional measurement instrument**.
- **The measurement kit** — `marvel_capture/` (Arena-tolerant, filename-keyed): capture template,
  `validate_capture.py`, `measure_pool.py` (engine-capture metric), 7 lived pools + baseline.

## The investigation arc (each step falsified an attractive hypothesis — cheaply)
1. **Baseline.** Pair-atom instrument vs 7 lived builds: **engine-capture 22%, colors-match 2/7.**
   The tool rebuilds a different deck than the human, keeping ~a fifth of the payoffs.
2. **Framework scoping.** Multimodality first looked structural (83%) — **corrected to a mono-color
   artifact** (gold cards 96% pair-coherent). Real gap = color-anchored *themes* the pair-atom
   can't represent (Villain=B has no WB-Villain archetype).
3. **Theme experiment.** A theme-coordinate builder scored **+80pp** — then the **discrimination
   gate falsified it**: the win was cluster-size bias × a villain-heavy pool set; de-biased, the
   builder discriminates 0/4 on non-Villain pools. **Theme-schema refactor NOT justified.**
4. **Base-quality floor.** Built + SOS-neutral, but **+0pp lift (builds byte-identical)**. The cut
   bombs are off-*archetype*, not under-*scored* — the archetype premium (0.85 noise vs 1.45–1.90
   members) swamps any quality floor. Falsified the kickoff's own premise.

## Terminal finding
**The 22% baseline is bound by one thing: the archetype-premium / one-archetype-per-pair taxonomy.**
Every lever routes back to it — base-quality (falsified), off-pair selection (*is* the archetype
problem), theme refactor (rejected by the gate). **There is no cheap partial fix.** Moving the
baseline requires the expensive/unproven path (a deliberate taxonomy / archetype-selection
overhaul — Rule-4 territory), and the discrimination gate is evidence that path is hard.

## Banked (reusable, survives the branches)
- **Onboarding heuristic:** on lived Marvel pools, the dominant theme (Villain) is usually the best
  deck → "lean the format's dominant theme" is a per-set note, not a pipeline change.
- **Diagnostics:** the multimodality / gold-card / SOS-control recipe (classify a new set as
  SOS-like vs theme-driven); the engine-capture harness; the §1 base-quality disconnect (46% of
  S/A cards score below-median base_quality — real, just not binding).
- **Parked scaffolding:** `floored_base_quality` (branch `marvel-base-quality-floor`, source-gated,
  SOS-neutral) if a future in-scope decision tackles the premium/taxonomy.

## Decisions
- **Do NOT merge** `marvel-theme-experiment` (throwaway) or `marvel-base-quality-floor` (+0pp;
  keep as parked scaffolding). Phase A stays on master.
- **Marvel optimizer = onboarded (Phase A) + quality-bounded by the taxonomy; rests here.**
- Open, unrelated: the archetype-unit convention brief still needs the mechanic-theme-axis case
  before ratification (Grok flag); the color-pair ceilings work should not harden around the pair
  atom.

## Process note
Pre-registered gates + controlled A/Bs caught two attractive dead ends (theme +80pp, base-quality
disconnect) before either became a wasted refactor. Investigation-first paid for itself twice.
