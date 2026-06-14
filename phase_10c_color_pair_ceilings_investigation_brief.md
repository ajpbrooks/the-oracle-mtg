# Color-Pair-Aware Removal Ceilings — Investigation Brief (2026-06-14)

**Status: INVESTIGATION-ONLY this round (Anthony 2026-06-14).** Capture the finding + design space; **implementation is deferred** until the ceiling numbers can be anchor-validated across SOS / TMNT / Marvel (ideally after Anthony has played Marvel sealed). This is the **lead post-Marvel item** (D10c-9) and un-defers the archetype-specific-floor work (D-4 / D10b-6) that was gated on N=2 data.

## The finding (D10c-9, triangulated)
The classifier assigns an archetype **type**, and the type imposes a removal-density **build-priority ceiling** (synergy-payoff ≈ 2.5), composed with the color-prior as roughly `final_removal = min(color_prior, type_ceiling)`. On Marvel, **UB Villain Connive** classified `synergy-payoff` — and that type is **correct** (the connive engine is real; Anthony Rule-4 + Grok agree). But the uniform ceiling cut its removal from a **6.0 color-prior to 2.0**. Cowork + Grok + the data converge: UB has **12 main-set black removal cards** (no bonus-sheet crutch) → a UB deck wants **3–4 removal AND the payoffs**. **The bug is the color-blind ceiling, not the type.** Secondary signal: WG midrange at 2.5 removal also looks low. → the ceiling should be **color-pair / removal-depth aware**, not a single per-type constant.

## §3 — Investigation (observation before any formula)
1. **Map the current mechanism exactly.** Locate the type→ceiling table in `profiler/prompts/profiler_prompt_v4.md` and the `min()` composition with the color-prior. Document precisely how `final_removal` is produced and where a flat per-type constant enters.
2. **Define "removal depth" per color pair, from data.** A measurable signal off the screened pool (cards already carry `base_quality`): the count / quality of removal available to the pair. UB = 12 main-set removal is the kind of number this must read. Decide the operationalization (what counts as removal; quality threshold).
3. **Design space (enumerate; do NOT pick a formula yet):** (a) a removal-depth term that *raises* the ceiling when the pair is removal-rich; (b) per-color-pair ceiling priors; (c) keep the type ceiling but compose it with a **color-pair removal floor** so a removal-deep pair is never cut below what it actually has. Each must respect **anchors-before-formulas**.
4. **Assemble the anchor set for eventual validation:** SOS (6 pools, lived) + TMNT (lived) + Marvel (spoiler — strengthens once Anthony plays it). The UB finding **motivates** the change; the **numbers** require ≥2–3 clean anchors per the Phase 8 "unvalidated structural targets" lesson.

## §4 — Implementation: DEFERRED (gate before building)
Do **not** tune a color-pair-aware ceiling formula off the UB N=2 proof case alone — that is the Phase 8 unvalidated-target anti-pattern, compounded by Marvel's spoiler-derived (not lived) labels. **Implementation gate:** a validated removal-depth signal + ceiling numbers checked against the SOS / TMNT / Marvel anchors (ideally post Anthony's lived Marvel play). When that clears, this becomes a normal investigation→fix Code phase with its own validator gate.

## Scope / discipline
Investigation landing-pad only this round. The finding is recorded (D10c-9); this brief holds the design space so it isn't re-derived later. **Briefs before code; anchors before formulas; cold truth over optimism** — the UB finding is real and well-grounded, but N=2 + spoiler labels mean the *formula* waits for evidence.
