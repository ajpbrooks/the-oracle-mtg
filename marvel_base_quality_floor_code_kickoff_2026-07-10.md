# Code Kickoff — base-quality floor for strong-but-underscored cards (2026-07-10)

**Why.** The theme-refactor door is closed (`marvel_theme_discrimination_gate` verdict: not a
refactor). This is the surviving CHEAPER partial fix. The pair-atom baseline is 22% engine-capture
because it cuts the human's bomb payoffs. Cowork investigation (committed msh screened profile)
shows why: the cut bombs are **eligible (pass the screen) but under-scored** —

| card | base_quality_score | set median 5.58 | best affinity tier |
|---|---|---|---|
| Baron Strucker, HYDRA Overlord | 4.18 | below | UB Villain Connive **(S)** |
| Construct a Cosmic Cube | 4.25 | below | UB Villain **(S)** |
| Kang, Temporal Tyrant | 5.88 | ~median | UB Villain **(S)** |
| Elektra / Madame Masque | 4.32 / 5.15 | below/median | UB Villain **(A)** |
| Bullseye / The Ruinous Wrecking Crew | 5.54 / 6.40 | median/high | BR Villain **(A)** |

**The disconnect:** the profiler already tags these S/A (premium), but the rules-based
`base_quality_score` rates them mediocre → in a build where their archetype gives no premium, they
rank below role-players and get cut. Fixing base-quality keeps them **in any archetype** — which is
why this is robust and sidesteps the (proven-hard) archetype-discrimination problem.

## §1 — Investigation (report BEFORE §2)
1. **Characterize the disconnect** across all 314 msh cards and specifically the engine cards the
   pair-atom cut on the 7 lived pools (`marvel_capture/sealed_test_1..7.md` ENGINE sections): how
   many cards with an **S/A best-affinity tier** score **below-median** base_quality? Report the
   distribution + the worst offenders.
2. **Root-cause in `card_quality_scorer.py`:** what keyword/pattern floors exist today, and what do
   these bombs LACK that keeps them low (missing keyword? high CMC penalty? no synergy hit?)? Report
   the mechanism.
3. **Propose the floor.** Two candidate mechanisms — recommend one with SOS-safety in mind:
   - (a) **Affinity-tier floor** (data-driven): a card whose best profiler affinity is S/A gets a
     base_quality floor. **Likely SOS-neutral** (SOS builds off authored synergy graphs, not
     profiler affinities) → lower regression risk. Preferred if it holds up.
   - (b) **Keyword-floor expansion** (rules, the documented near-term path): add patterns that credit
     the high-impact abilities these bombs carry. General but touches SOS base_quality → higher
     regression risk.
   **Stop and report §1 + the recommended mechanism before coding.** No per-card hand-tuning.

## §2 — Implement (after sign-off)
The chosen floor in `card_quality_scorer.py` (or the base_quality path), principled + general, no
tuned constants aimed at these 7 pools.

## §3 — Measure + PRE-REGISTERED gate
- **Lift:** re-run `python marvel_capture/measure_pool.py` across the 7 pools; report the new
  pair-atom **engine-capture** vs the 22% baseline (and the 2-color subset vs 20%). Success =
  **materially lifts** (≥ +15pp overall) by keeping the human's S/A engine bombs — NOT by forcing.
- **HARD regression guard (this is the acceptance bar):** `python tests\test_orchestrator.py` GATE
  PASS + SOS snapshot **5/6 unmoved**; `python -m demo.test_smoke` 4/4. Base-quality is global, so
  **if SOS moves, STOP** — narrow the mechanism (prefer (a) affinity-tier, which should not touch
  SOS) or reconsider.
- oracle-validator confirms the SOS table; Anthony runs git; branch off master; do NOT merge until
  the SOS guard + lift both hold.

## Scope
Base-quality only. Not the archetype selector, not a theme refactor, no profiler run. If the fix
reaches into archetype selection or the LP objective, flag/split. The win is measured as baseline
lift with SOS held byte-stable.
