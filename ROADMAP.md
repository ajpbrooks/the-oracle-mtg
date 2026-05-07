# The Oracle — Roadmap / Radar

Living list of deferred work. Add items as they come up; check off or remove when shipped.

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
