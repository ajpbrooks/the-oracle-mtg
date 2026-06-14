# Synthetic Novel-Branch Validation — Brief (2026-06-14)

**Cowork-drafted; Code implements after §3 sign-off.** Closes the "built but never fired" gap on the classifier's `novel` branch (Anthony Q1, D10c-9). **Model:** Opus 4.8 for any code edits; **`claude-opus-4-6`** for the profiler run (per the model convention — per-use API call). Cheap by design (small synthetic pool).

## Goal
Validate the `novel` branch **fires end-to-end** — emits `archetype_type="novel"` + `type_confidence="low"` + a **forced Trigger-7** `low_confidence_flag` — when an archetype fits none of the six type-families. The schema already *permits* novel; the branch is *unit*-tested; but **TMNT and Marvel both returned 0 novel**, so it has never fired on a live true-positive. We validate it on a deliberately contrived input rather than wait for a structurally-novel set.

## The load-bearing design insight (the Marvel lesson — do not skip)
**Type-novelty = a novel STRATEGIC AXIS, not novel flavor or a novel keyword.** Marvel's connive / prowess / power-up / villain-tribal were brand-new *flavor and mechanics* that all reduced cleanly to the six families — which is exactly why 0 novel was *correct* there. So a test input built from "weird-looking cards" or a made-up keyword will still classify as aggro/midrange/etc., produce a **false negative**, and wrongly suggest the branch is broken. The contrived input must implement a **win condition / strategic plan that genuinely sits outside** `{synergy-payoff, spell-velocity, aggro, control, midrange, combo}`.

## §3 — Investigation (design the trigger; REPORT before the run)
1. **Strategic axis = chaos / variance-as-the-plan (LOCKED, Anthony 2026-06-14).** The contrived archetype wins by generating + rewarding random outcomes (coin-flips / dice), with no reliable tempo/value/answer plan. **Known risk to watch:** a tidy "flip-enabler → payoff" shell can read as `synergy-payoff` (flips = enabler, rewards = payoff). Design the cards to foreground **variance-AS-identity** (no consistent game plan; outcomes swing wildly) rather than a clean enabler→payoff engine. **If it still classifies as `synergy-payoff`/`aggro`, that is an informative result, not a failure to force past** — it's evidence the six families are robust and `novel` is a rare safety valve (see §3.3). In that case escalate to a more extreme no-anchor input (e.g. an alt-win-counter race) or document the null finding; do **not** contort the cards just to manufacture a `novel`.
2. **Choose the cheapest faithful harness.** A minimal synthetic card pool (~12–15 made-up cards implementing that axis) under a throwaway set code, run through the **same v4 profiler path** the production classifier uses (so the test is faithful), with a small prompt to keep cost/time low. Avoid a bespoke harness that bypasses the real prompt logic — the point is to exercise the *production* branch.
3. **A null result is itself informative.** If no clean no-anchor input can be constructed, that's evidence the six families are **near-complete for 2-color sealed** and the branch is a rare-but-correct safety valve — document that rather than forcing a contrived pass.

## §4 — Run + acceptance
- Run the profiler (`claude-opus-4-6`, small synthetic pool) on the contrived input.
- **PASS** = at least one archetype emits `archetype_type="novel"` + `type_confidence="low"` + a forced Trigger-7 `low_confidence_flag` naming the classification uncertainty; schema validates. This demonstrates the "high-confidence / no-flag / no-type" silent path is **impossible** for a genuine no-anchor archetype.
- **Negative control (recommended):** include one clearly-anchored archetype (e.g. plain aggro) in the same mini-set and confirm it classifies **non-novel** — so the branch isn't firing indiscriminately.

## §5 — Disposition
Validation artifact, not production. Commit the synthetic pool + run output + a short result note. Decision-log **D10c-10** records whether the branch fired and the input that triggered it (or the documented null finding). **Off the production acceptance gate** (one-off validation). 

## Scope discipline
Read-only validation of *existing* behavior — **do not** touch the production prompt or schema. If the branch **fails to fire** on a genuine no-anchor input, that's a real finding (possible prompt defect) → **stop and flag**, do not patch the prompt to force a pass. Worktree if it pairs with any code; a plain run can be on master.
