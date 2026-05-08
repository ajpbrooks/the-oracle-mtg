# The Oracle — Roadmap / Radar

Living list of deferred work. Add items as they come up; check off or remove when shipped.

---

## Deferred — Product Modes

### Mode B — "Show me the signals" interactive walkthrough
**Status:** Deferred from v1 (decision: 2026-05-08).

The original product vision included two operating modes:
- **Mode A (build for me):** auto-pick `(colors, archetype)`, build the deck, return result with rationale panel. **This is v1.**
- **Mode B (show me the signals):** interactive walkthrough where the user picks the configuration after seeing data-backed tradeoffs ("BR has good synergy and a bomb, BG has stronger utility, splash X is on the table given your fixing"), then optionally picks splash inclusion.

We deferred Mode B from v1 because:
- Audience is currently N=1 — the interactive flow's value is hard to justify against the UX investment.
- Mode B is UX work, not algorithm work; the Oracle's core value is in Stages 1–4.
- A rich Mode A rationale panel (configs considered, signals justifying the pick, runners-up) delivers most of Mode B's transparency without the interactive plumbing.
- Streamlit's rerun-everything state model fights multi-step interactive flows; building Mode B properly likely requires migrating to a real frontend framework.
- Stage 2 calibration debt — Mode B requires presentation-quality signals; Stage 2 is at 4/5 PASS with one documented honest exception, not yet at the level needed to drive choice presentations.

**Pick this up when:**
- Mode A is end-to-end calibrated and validated on real-play pools.
- Anthony finds himself routinely disagreeing with Mode A's auto-picks (real signal that human-in-the-loop adds value).
- Streamlit is being replaced or supplemented with a real frontend.
- User base expands beyond N=1.

**Architectural notes for the future (so we don't relitigate):**
- Stage 3's LP stays atomic single-config — Mode B's choice point lives in the orchestrator *above* the LP, not inside it.
- Recommended signal framework: Tier 1 (2–3 path summaries) + Tier 2 (per-config signals: bomb count, removal density, curve health, splash readiness, role coverage holes) + Tier 3 (raw inspector, build only if needed).
- One user checkpoint after Stage 2 (pick config, possibly lean) — post-Stage-3 card swaps are a v3 concern.
- Short-circuit the LP (don't run LP-per-branch); enrich Stage 2 signals if they're insufficient for choice presentation.
- Stage 5 stays mode-agnostic upstream — different rendering, same data.
- Five open Mode B design questions (signals scope, consultation points, short-circuit vs branch-LP, presentation model, Stage 5 code paths) were partially explored 2026-05-08; revisit those notes when picking this up.

---

## Deferred — Sealed Optimizer

### ModifierSet UI (waiting for Constructed mode)
**Status:** Solver plumbing complete, UI intentionally deferred.

`sealed_optimizer_lp.py::ModifierSet` is wired into both `optimize_sealed_pool`
and `greedy_baseline_build` as an optional `modifiers=` parameter. Four fields
are live (`colors`, `budget_per_card`, `budget_total`, `must_include`); two are
stubbed (`gameplan`, `format`).

We decided **not** to surface it in the Streamlit UI yet because:
- Sealed doesn't need `budget_*` (you play what you open) or `format` (single set).
- Shipping dropdowns for stubbed fields (`gameplan`, `format`) would erode trust.
- The real payoff is Constructed mode, where all six fields become meaningful.

**Pick this up when:** we start building Constructed deck-building from a
collection (Pioneer/Modern/Commander). That's when the UI investment pays off —
archetype picker + format dropdown + budget sliders + must-include multi-select
become the centerpiece of the Constructed tab.

**Cheap interim win (optional):** surface `must_include` alone as a sealed
multi-select above the Optimize button — "lock in the bomb" is useful and
requires no stubs. ~20 LOC. Only do this if users ask.

**Future work inside the solver:**
- `gameplan`: translate aggro/midrange/control/combo/ramp/go_wide/go_tall into
  `CURVE_TARGETS`, `min_creatures`, `num_lands` adjustments.
- `format`: pre-filter pool by legality (needs legality columns on sweep rows —
  upstream `sweep_engine` change required).
