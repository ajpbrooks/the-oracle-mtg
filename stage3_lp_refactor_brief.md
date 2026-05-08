# Stage 3 LP Refactor — Design Brief

**Status:** Design phase. Drafted 2026-05-08.
**Predecessor stages:** Stage 1 (calibrated v1, mean error 0.82 across 29 anchors), Stage 2 (calibrated v1, 4/5 PASS on real-play pools).
**Successor stages:** Stage 4 (mana base, splash validation), Stage 5 (rationale panel rendering).
**Related:** Mode A orchestrator (separate brief, not yet drafted). Mode B deferred per `ROADMAP.md`.

---

## 1. Goal & Non-Goals

### Goal
Stage 3 takes a single archetype configuration and a lean parameter, builds the strongest 23-spell deck under that configuration using a linear program, and emits structured rationale data for downstream consumption. The LP is atomic, deterministic, and stateless.

### Non-Goals (explicitly out of scope)
- **Mode B interactive walkthrough.** Deferred to a future iteration per `ROADMAP.md`.
- **Stage 4 mana base construction.** Stage 3 produces a 23-spell list assuming optimal mana; Stage 4 builds the 17-land base around it.
- **Stage 4 splash validation.** Stage 3 prices splash candidates with a fixing-tax discount; Stage 4 validates whether the mana base can actually support the splash and emits a substitution request if it can't.
- **Stage 5 rendering / rationale panel UX.** Stage 3 emits structured data; Stage 5 owns presentation.
- **Mode A orchestrator.** The layer above Stage 3 that runs the LP under Stage 2's top-N configurations and picks the winner with confidence gating. Separate brief.
- **Format-overlay architecture.** TaskList #12, separate brief.
- **Multi-format support.** SOS sealed only in v1.

---

## 2. Architectural Framing

### Inputs
- `colors`: tuple of 1–2 colors (primary deck colors from Stage 2).
- `archetype`: archetype tag (e.g. `WITHERBLOOM_INFUSION`, `LOREHOLD_FLASHBACK`).
- `lean`: one of `aggro` | `midrange` | `defensive`. v1 single global axis. Calibration debt around archetype-specific lean axes is accepted; see §8.
- `pool`: list of `ScoredCard` objects from Stage 1.
- `splash_candidates`: optional list of cross-color cards from Stage 2's `splash_candidate_for`. May be empty.

### Outputs
- `deck`: list of 23 cards (selected spells).
- `splash_flags`: which cards in the deck are tentative splashes (for Stage 4 validation).
- `rationale`: structured dict of decision data — role coverage, curve distribution, close cuts, archetype synergy density, runners-up, etc. See §5 for the shape.

### Position in Pipeline
Stage 3 is called by an orchestrator (separate brief) under Mode A. The orchestrator is responsible for evaluating Stage 2's top-N configurations with confidence gating and selecting the winner. Stage 3 itself is atomic — one config in, one deck out, no internal branching across configs.

### Why Atomic
- Keeps Stage 3 testable in isolation.
- Mode B (deferred) would have invoked Stage 3 multiple times at user direction; atomic-LP design preserves that future option without baking Mode B plumbing into v1.
- Cross-config comparison (the orchestrator's job) needs care because raw LP objective values are not commensurable across configurations — different archetype premia, different lean modifiers, different effective utility scales. The orchestrator's comparison metric is a separate design problem.

---

## 3. LP Formulation

### Decision Variables
- `x_i ∈ {0, 1}` for each card `i` in pool: included or not.

### Hard Constraints
- `sum(x_i) == 23` — exactly 23 spells.
- For each card `i`: `x_i ≤ copies_available_i` — sealed pool inventory constraint.
- For each card `i` not in `colors` and not in `splash_candidates`: `x_i = 0` — color identity.
- `sum(x_i for i in splash_candidates) ≤ S_max` — splash count limit. Default `S_max = 2` for v1; treat as a tunable.

### Soft Constraints (penalty terms in objective)
- **Curve shape penalty.** Generic v1 target (bell distribution centered around CMC 3, with hard floor on 2-drops and a soft ceiling on 6+-drops). Penalty proportional to absolute deviation from target counts per CMC bucket. Archetype-specific curve targets are deferred (see §8).

### Objective Function
Maximize:

```
sum over included cards i of [
    Stage1_quality(i)
    × archetype_premium(i, archetype)
    × lean_modifier(i, lean)
    × splash_tax(i, splash_candidates)
]
+ role_coverage_bonus(deck)
- curve_penalty(deck)
```

Where:

- **`Stage1_quality(i)`** — raw Stage 1 score (1–10). Direct passthrough; no rebanding.
- **`archetype_premium(i, archetype)`** — multiplier in roughly `[0.8, 1.5]` based on how on-archetype the card is. `1.0` neutral; up to `1.5` for key payoffs (e.g., a Witherbloom sacrifice payoff in a Witherbloom Infusion deck); below `1.0` for anti-synergy. Range and specific values to be calibrated against anchors.
- **`lean_modifier(i, lean)`** — multiplier based on lean and the card's role tags. E.g., a 4-power 3-drop is boosted in `aggro`; a counterspell is boosted in `defensive`. Range ~ `[0.85, 1.2]`. Calibration TBD.
- **`splash_tax(i, splash_candidates)`** — multiplier `< 1.0` for cards in `splash_candidates`, encoding the implicit cost of fixing burden + mana inconsistency. v1 default eyeballed in the `0.80–0.90` range; calibration target listed in §8.
- **`role_coverage_bonus`** — tiered weight per role with diminishing returns. Roles include: removal, card draw, evasion, fixers, finishers. First card in a role gets the largest bonus; subsequent cards in the same role get progressively smaller bonuses. No hard minimums (per design discussion — the LP decides depth based on relative value vs. alternatives).
- **`curve_penalty`** — sum over CMC buckets of `weight × |actual_count − target_count|`.

### Why This Shape
- The C(n,2) pair-bonus explosion in legacy `sealed_optimizer_lp.py` is the dominant structural flaw (modeled too many irrelevant pairs, inflated solve time, unclear contribution to final pick quality). Replaced with role-weighted + archetype-premium objective. Synergy is now expressed through the archetype premium, not pairwise.
- Curve as soft constraint (not implicit through role weights) — Q3 design call. Role weights can't distinguish a good 2-drop from a good 5-drop, but the curve impact is very different.
- Splash as objective discount (not as a separate decision-variable layer) — Q4 design call. Stage 3 prices the splash; Stage 4 owns whether it's actually supportable.
- Pure objective weighting on utility roles (no necessity constraints) — Q2 design call. Hard "≥4 removal" minimums break on shallow pools.

---

## 4. Migration Plan from `sealed_optimizer_lp.py`

### What survives
- PuLP scaffolding (problem setup, solver invocation, result extraction patterns).
- Pool ingest helpers (CSV/JSON loaders, color-identity classification).
- The `must_include` modifier — keep as an escape hatch for v1 testing (force-include a card to validate LP behavior under known constraints).

### What's rewritten
- The pair-bonus dictionary generation — replaced entirely by role weighting + archetype premium.
- `CURVE_TARGETS` — replaced by the explicit curve constraint described in §3.
- The `gameplan` stub — implemented as the `lean` parameter.
- The objective function — fundamentally restructured per §3.

### What's deleted
- The C(n,2) pair-bonus generation code.
- Any `format` legacy hooks (Stage 1 format-overlay handles this, separate brief).

### Approach
Branch a worktree. Write `stage3_lp.py` from scratch using legacy as reference, not as a base for incremental edits. Run anchor validation against both. Swap to new module once validated. Legacy LP stays in tree for reference until Stage 3 is calibrated; deletion is a separate cleanup.

---

## 5. Output Shape

Stage 3 returns a structured dict shaped for both v1 templated rationale rendering AND v2 LLM consumption. **Key principle: emit structured data, not formatted strings.** Stage 5 v1 (templated) renders panels from this data; Stage 5 v2 (LLM polish) consumes the same dict and produces prose. No upstream changes when v2 ships.

```python
{
    "deck": [Card, ...],            # 23 cards selected
    "splash_flags": [card_name, ...],  # cards Stage 4 must validate mana for
    "rationale": {
        "config": {
            "colors": ("B", "G"),
            "archetype": "WITHERBLOOM_INFUSION",
            "lean": "midrange",
        },
        "objective_value": <float>,           # raw LP objective
        "stage2_input_score": <float>,        # for orchestrator cross-config comparison
        "role_coverage": {
            "removal": <int>,
            "card_draw": <int>,
            "evasion": <int>,
            "fixers": <int>,
            "finishers": <int>,
            ...
        },
        "curve_distribution": {1: <int>, 2: <int>, ..., 7: <int>},
        "curve_penalty": <float>,
        "archetype_synergy_density": <float>,    # fraction of deck on-archetype
        "selected_with_reasoning": [
            {
                "card": <card_name>,
                "stage1_quality": <float>,
                "archetype_premium": <float>,
                "lean_modifier": <float>,
                "splash_tax": <float>,
                "role_tags": [...],
                "selection_reason": <enum: "bomb" | "core_synergy" | "role_filler" | ...>
            },
            ... (23 entries)
        ],
        "close_cuts": [
            {
                "card": <card_name>,
                "score_with_modifiers": <float>,
                "reason_cut": <str>,    # e.g. "curve overflow at CMC 4", "narrow synergy"
            },
            ... (next ~3-5 cards considered)
        ],
        "splash_candidates_considered": [
            {
                "card": <card_name>,
                "stage1_quality": <float>,
                "splash_tax_applied": <float>,
                "included": <bool>,
                "rationale": <str>,
            },
            ...
        ],
    }
}
```

The orchestrator (separate brief) consumes `objective_value`, `archetype_synergy_density`, `role_coverage`, and `curve_penalty` for cross-config comparison. Stage 5 v1 templated panel renders `selected_with_reasoning`, `close_cuts`, `role_coverage`, `curve_distribution`. Stage 5 v2 LLM consumes the same dict.

---

## 6. Anchor Collection Plan

### What is a Stage 3 anchor?
A real-play sealed pool paired with EITHER:
- (a) A "correct" 23-card deck Anthony actually built for that pool, OR
- (b) A list of "must-include" and "must-exclude" cards (subset critique).

Type (a) is the gold standard. Type (b) is the relief valve when Anthony's actual build had questionable choices on individual cards but the overall direction was right.

### Existing leverage
The 5 Stage 2 anchor pools each have Anthony's actual build. They are the starting Stage 3 anchor set. **Honest caveat:** Anthony's tournament record across these pools was 4-12. Some actual builds were almost certainly suboptimal. Use these as starting anchors but expect annotations like "this pool's actual build was wrong, here's the corrected deck/critique."

### Target count for v1
- **Minimum (v1 launch):** 5 anchors (existing pools, with annotated correct builds or subset critiques). *(Amended from 6: stage2_anchor_pools.json has always contained 5 pools — verified against full git history. There is no 6th pool to recover.)*
- **Target by v1 freeze:** 10–12 anchors.
- New anchors come from real sealed events Anthony plays during the v1 build window, with deliberate annotation.

### Anchor file structure
Fork existing anchor pool data into `stage3_anchor_pools.json`:

```json
{
    "pool_id": "<slug>",
    "pool_cards": [...],
    "config_under_test": {"colors": [...], "archetype": "...", "lean": "..."},
    "correct_deck": [card_name, ... (23)],     // type (a)
    "must_include": [...],                       // type (b)
    "must_exclude": [...],                       // type (b)
    "notes": "<free-form annotation, e.g. 'actual build cut Beaming Defiance, that was wrong'>",
    "anthony_actual_record": "0-2"               // descriptive, not used in calibration
}
```

### What's explicitly NOT collected
- **Synthetic anchors.** Per design discussion — too easy to overfit on artificial scenarios that don't reflect real pool composition. Real-play only.
- **Pools from other formats.** Until format-overlay brief exists.
- **Pools with disputed correct answers.** Better to have fewer high-quality anchors than many ambiguous ones.

---

## 7. Validation Strategy

### Match metric
**Hamming distance** between Stage 3's deck and `correct_deck`: count cards that differ. v1 acceptance threshold: ≤3 different cards out of 23 (≥87% match) is "passing." Threshold to be tuned empirically as anchors accumulate.

### Regression gate
Original 5 anchor pools must produce decks within the Hamming threshold. Any change to LP coefficients that regresses average Hamming distance by more than 1 card across the 5 fails the gate.

### Held-out test
New anchors collected during v1 calibration are held out from coefficient tuning. After v1 freeze, run held-out test and report match rate without further tuning.

### Play-the-deck comparison
Qualitative pass: for each anchor, Anthony reviews Stage 3's build vs. his actual build (or vs. the correct annotated build), notes specific disagreements. If Stage 3 makes the same mistake repeatedly (e.g., over-cutting 2-drops), that's a calibration target — not necessarily a coefficient change, possibly a new role tag or constraint.

### Smoke tests
- LP terminates within ~5 seconds on a standard SOS pool (~250 cards). Slower than this likely means a formulation problem.
- All hard constraints respected (23 cards, color identity, splash limit).
- Output dict matches schema in §5.

---

## 8. Calibration Debts (Acknowledged v2 Work)

| Debt | Reason | Trigger to address |
|------|--------|--------------------|
| `splash_tax` coefficient (v1 ~`0.80–0.90`, eyeballed) | Too few splash anchors in current pool set | When 5+ splash-bearing anchors are collected |
| Archetype-specific curve targets | Need archetype-anchored curve calibration | When 3+ anchors per archetype are collected |
| Lean axis (single global `aggro`/`midrange`/`defensive`) | Some archetypes have orthogonal axes (e.g., Lorehold Flashback "graveyard-heavy" vs. "midrange beats") | After v1 calibration if real pools show the axis is too coarse |
| Rationale panel: templated → LLM polish | Sequencing: ship templated v1 first | After Mode A is end-to-end functional and templated panel is in use |
| `archetype_premium` coefficient ranges | Need anchored signal for each archetype's premium spread | First calibration pass once 3–4 archetypes have anchor coverage |
| Hamming distance acceptance threshold (v1 = 3) | Empirical, will tune as anchors accumulate | After v1 anchor target (10–12) is reached |
| `S_max` splash count cap (v1 = 2) | Currently fixed; should it scale with pool depth or fixing density? | If anchors show 3-card splashes are right in deep-fixing pools |

---

## 9. Implementation Phasing (within Stage 3)

Phases are ordered to allow regression testing at each gate. Each phase ends with a validation pass against the existing 5 anchors.

### Phase 3A — LP scaffolding
Build new file `stage3_lp.py` with:
- PuLP problem setup, hard constraints (23 cards, color identity, copies).
- Basic objective: Stage 1 quality only, no archetype premium, no lean, no splash tax.

**Gate:** smoke test passes, LP solves any pool, returns 23 valid cards.

### Phase 3B — Archetype premium
Add `archetype_premium(card, archetype)` function. Calibrate against existing 5 anchors.

**Gate:** Hamming distance does not worsen vs. Phase 3A on the regression set; ideally improves.

### Phase 3C — Curve constraint
Add curve penalty term with generic v1 target. Calibrate weight against anchors.

**Gate:** curve distributions improve in problem cases (e.g., the Pool 3 build that historically had too many 5-drops); deck quality holds.

### Phase 3D — Lean modifier
Add `lean_modifier(card, lean)`. Calibrate `aggro`/`midrange`/`defensive` multipliers.

**Gate:** same pool builds visibly different (and sensible) decks under different leans.

### Phase 3E — Splash candidate handling
Add `splash_tax` discount and `splash_flags` output. Use eyeballed v1 coefficient.

**Gate:** anchor #2 (BW + R via Fields of Strife) is correctly handled — splash card is included, regular cards are flagged for Stage 4 validation.

### Phase 3F — Rationale output
Build full output dict per §5 schema. Validate against templated rendering downstream.

**Gate:** schema-conformant output; downstream stages can consume.

### Phase 3G — Validation pass
- Run regression gate on all 5 anchors.
- Hold out 2–3 newer anchors for blind test once collected from real-play events.
- Document calibration state.

**Gate:** v1 ships when match rate ≥ 4/5 anchors pass Hamming threshold.

---

## 10. Open Questions (intentional debt for v2 or for the orchestrator brief)

- **Cross-config comparison metric.** When the orchestrator runs Stage 3 under multiple Stage 2 configs, what's the comparison metric? Raw `objective_value` is not commensurable across configs. Probably a weighted blend of Stage 1 quality sum, archetype synergy density, role coverage, and curve health. Deferred to the orchestrator brief.
- **Hamming distance threshold tuning.** Start at 3, tune as anchors accumulate.
- **What if no `correct_deck` exists for an anchor (only must-include / must-exclude)?** Validation must support partial-spec anchors. Implementation detail in §6's loader.
- **`archetype_premium` boundary cases.** Cards that span two archetypes (e.g., a 2-drop creature playable in both Witherbloom and Lorehold) — does premium come from the deck's chosen archetype or the card's strongest archetype? Probably the deck's, but worth a calibration anchor.

---

## Summary

Stage 3 v1 is a structured LP that takes one configuration and one lean, builds 23 spells, and emits structured rationale data. It's deliberately atomic — orchestration logic, mode logic, mana base logic, and rendering all live elsewhere. The brief locks in the architectural choices around objective weighting, soft curve constraints, and splash-as-discount, but leaves coefficient calibration to anchor-driven phases. Mode B and the rationale-LLM polish are explicitly punted to v2 with the data shape designed for forward compatibility.
