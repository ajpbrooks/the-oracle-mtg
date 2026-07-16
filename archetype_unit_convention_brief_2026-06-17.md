# Archetype-Tracking Unit — Convention & Per-Set Axis Parameter

**Status:** **RATIFIED for the 2-color default** (Cowork-drafted, Grok-reviewed + concurred, Anthony-confirmed 2026-06-17). Wedge/shard framework **Grok-endorsed, implementation deferred** until a 3-color set is queued. Grok consult recorded in `archetype_unit_convention_grok_response_2026-06-17.md`; review request in `archetype_unit_convention_grok_review_request_2026-06-17.md`.
**Amendment (2026-07-16, pre-full-ratification — Grok flag):** the original axis enum captures *color structure* only and silently assumes archetypes are **guild-mapped** (one designed archetype per color unit). Marvel Phase B proved that assumption is the binding constraint on **theme-driven** sets. A second, orthogonal `archetype_binding` parameter is added in **§3a**; the top-level convention is not fully ratified until it can express the theme-driven case. Design-record only — no code now (consistent with `sealed_done_for_now_decision_2026-07-16.md`).
**Trigger:** Anthony's question (2026-06-17) — SOS was tracked as the 5 designed colleges; TMNT/Marvel as all 10 two-color pairs. Which is right, and how do 3-color sets (Tarkir: Dragonstorm) fit?
**Scope:** the archetype *atom* the profiler/optimizer reasons in. Touches the profiler prompt, the `color_pair` schema, the removal-density prior table, and the color-pair ceilings work — so it is framework-level, not cosmetic.

---

## 1. The finding that prompted this — a silent convention drift

| Set | Archetypes tracked | How |
|---|---|---|
| SOS (Strixhaven) | **5** — WB, BG, UR, RW, GU (the designed colleges) | matched the official 5-archetype design |
| TMNT | **10** — all two-color pairs | profiler prompt went generic ("identify the 2-color guild archetypes") |
| Marvel (MSH) | **10** — all two-color pairs | same |

**No explicit decision was ever made** to move from "designed subset" (5) to "all pairs" (10). It rode along with the prompt becoming generic. This brief ratifies the convention deliberately so it stops being implicit.

**Two grounded facts (verified 2026-06-17):**
- `profiler/prompts/profiler_prompt_v4.md` **hardcodes** "Identify the 2-color guild archetypes," and the schema atom is `color_pair`; the removal-density prior table and the color-pair ceilings investigation are all keyed on color pairs.
- There is **zero** 3-color / wedge / shard handling anywhere in the code.

→ The 2-color assumption is baked deep. For a wedge set it is a **latent bug**, not a preference (see §4).

---

## 2. Provisional convention (default = 2-color sets)

**Track all sealed-reachable color configurations at the set's designed granularity, and tag each unit `designed` or `coverage`.**

For a standard 2-color set (Marvel, TMNT): **all 10 two-color pairs**, with the set's designed pairs tagged `designed` and the rest `coverage`. (SOS retroactively = 5 `designed` + 5 `coverage`, reconciling the drift.)

> **Caveat added 2026-07-16:** this convention treats the color unit *as* the archetype unit. That identity holds only for **guild-mapped** sets (SOS). For **theme-driven** sets (Marvel), the designed archetypes are cross-cutting mechanical themes, not one-per-pair — see **§3a**, which must be read alongside this section.

**Rationale:**
1. **The optimizer is pool-constrained.** In sealed you play the colors your bombs/removal land in, whether or not WotC blessed the pair. Restricting to the designed subset blinds the optimizer to legal builds a pool pushes you toward. Full coverage is a correctness requirement, not a nicety.
2. **All-units is safe because the instrument degrades gracefully.** An unsupported pair returns `midrange`/`aggro` at low `type_confidence` — flagged, not hallucinated as a synergy engine. The type/confidence layer is what makes tracking every unit honest.
3. **The official set overview is repurposed, not discarded.** It is a *cheap prior*, not ground truth. It cheaply yields two things expensive to derive from cards: the set's archetype **axis** (§3) and **which configs are designed**. The `designed` tag then earns its keep: it routes engine-authoring effort (Fork A — only author engines for designed archetypes), calibrates synergy-density expectations, and feeds the Synergy Finder layer. The tag is a **soft prior, never a constraint** on the optimizer.

---

## 3. The set's archetype axis becomes a per-set onboarding parameter

The unit set is **not** universally "10 two-color pairs." It is determined by the set's **archetype axis**, read from the official set overview during onboarding:

`archetype_axis ∈ { 2-color-guild | 3-color | 4-color-domain | artifact-colorless | other }`  *(Grok-reviewed; `wedge`/`shard` collapsed to one `3-color` value — see below)*

- **2-color-guild** (default): 10 two-color pairs. **(RATIFIED, effective now.)**
- **3-color** (Tarkir wedge, Alara shard): the designed trios as primary archetypes **plus** the 2-color pairs as the sealed-reachable substrate, because sealed rarely supports clean three-color. ≈ 5 trios + 10 pairs ≈ 15 units. Grok-endorsed (sealed deck-shape estimate: true-3-color ~25–35%, **2-color+splash ~45–55% — the modal shape**, strict 2-color ~15–25%; these are domain *estimates*, directional priors only, not values to hardcode). `wedge` vs `shard` (enemy- vs allied-colored trios) changes *which* trios exist, not the *handling* → one `3-color` value with an optional `allied|enemy` sub-note, not two enum values. **(Grok-endorsed; implementation deferred until a 3-color set is queued.)**
- **4-color-domain** / **artifact-colorless**: first-class per Grok (4-color payoffs/domain scaling; artifact/colorless-spine sets). `mono/devotion` and `no-fixed-archetype/good-stuff` live under **other** + a free-text onboarding note (escape hatch) until a set actually ships that way.

Add "determine archetype axis → enumerate units → tag designed/coverage" as an explicit **Step** in `NEW_SET_ONBOARDING_RUNBOOK.md`, sourced from the official overview.

---

## 3a. The second axis: archetype *binding* (guild-mapped vs theme-driven) — added 2026-07-16

**Why this was missing.** §3's `archetype_axis` enum answers "how do the colors combine" (2-color, 3-color, …). It never states a prior assumption it fully depends on: that archetypes **map onto color units at all**. SOS's five colleges do — each designed archetype ≅ a color pair (**guild-mapped**). Marvel (MSH) does **not**: its designed archetypes are cross-cutting **mechanical themes** (the Villain line and its siblings) that span and subdivide the color pairs rather than sitting one-per-pair. The §2 convention — "track all sealed-reachable color configs, tag designed/coverage" — silently treats the color unit *as* the archetype unit. For a theme-driven set that identity is simply false, and nothing in the original brief could say so.

**This is not cosmetic — it is the Marvel ceiling, named.** Marvel Phase B's terminal finding (`marvel_phase_b_decision_record_2026-07-10.md`, PROJECT_STATE) is that the **22% engine-capture baseline is bound by the one-archetype-per-pair taxonomy** — every lever routed back to it. That is exactly what forcing a theme-driven set through a guild-mapped atom produces. So this brief, as ratified 2026-06-17, carried a **latent guild-mapped assumption** that Marvel later proved is the binding constraint on an entire class of sets. The Grok flag is correct: the convention cannot be treated as fully ratified until it can *express* the theme-driven case — even with zero code change.

**The parameter.** Archetype binding is **orthogonal** to the color-structure axis. Add, as a per-set onboarding parameter read alongside `archetype_axis`:

`archetype_binding ∈ { guild-mapped | theme-driven }`

- **guild-mapped** (default; SOS, and the working assumption for TMNT): designed archetypes correspond to color units. §2 applies as written; the pair *is* the archetype atom.
- **theme-driven** (Marvel/MSH): designed archetypes are cross-cutting mechanical themes. The color-pair atom is a **provisional instrument with a known ceiling**, not a faithful archetype unit. Onboarding still (a) enumerates the pairs as the sealed-reachable substrate, but (b) records that pick-quality is **capped** (expect the Marvel ~22% ceiling), and (c) falls back to the banked per-set heuristic — **"lean the format's dominant theme"** (Villain is usually the best Marvel deck) — rather than promising full-strength archetype selection.

**It is already discoverable at onboarding — no new tooling.** The **set-classification recipe** banked from Marvel (multimodality + gold-card signal + SOS-control) *is* the SOS-like-vs-theme-driven discriminator. It runs before calibration effort is spent and sets this parameter: `guild-mapped` → proceed normally; `theme-driven` → expect the ceiling, don't fund a full guild-style calibration, apply the dominant-theme heuristic. This operationalizes the classification recipe that `NEW_SET_ONBOARDING_RUNBOOK.md` and `sealed_done_for_now_decision_2026-07-16.md` both already reference.

**Interaction with the color-structure axis.** The two axes are independent: a set can be 2-color *and* theme-driven (Marvel), 2-color *and* guild-mapped (SOS), and in principle a 3-color set could be either. So `archetype_binding` is **not** a third value on `archetype_axis` — it is a separate parameter. The §4 unit-agnostic requirement on the ceilings work extends accordingly: ceilings are keyed on the **archetype**, where "archetype" may be a pair (guild-mapped) or a theme (theme-driven) — never hardcoded to either.

**Timing — no code now, consistent with the shelf state.** Same philosophy as the rest of this brief: record the parameter and its discriminator now (cheap; stops the guild-mapped assumption from silently re-riding), and build theme-driven machinery only if a theme-driven set is deliberately funded for full strength — which `sealed_done_for_now_decision_2026-07-16.md` has explicitly parked (the taxonomy overhaul is Rule-4, not justified now). For the current shelf state, `theme-driven` means exactly: onboard as a provisional instrument, apply the dominant-theme heuristic, expect the ceiling.

---

## 4. Implications (recorded, mostly not actionable until a non-2-color set is onboarded)

- **Profiler prompt** hardcodes "2-color guild" → must take the axis parameter when a non-2-color set is onboarded. Not now (Marvel is 2-color).
- **Schema** atom `color_pair` → generalize to an `archetype_id` / `colors[]` that can hold a trio. A migration, not a patch.
- **Color-pair ceilings work (the current lead item):** its design must be written **unit-agnostic** — "removal depth / ceiling **per archetype**," archetype ∈ {pair, wedge} — *not* hardcoded to pairs. Otherwise the ceiling fix is built and immediately owes a rewrite the first wedge set. (Cross-ref: `phase_10c_color_pair_ceilings_investigation_brief.md`.)
- **Cost scaling:** profiler reasons per archetype, so a ~15-unit wedge set is a real cost/latency increase to size.
- **Archetype-type enum:** open whether the 7-token taxonomy (`synergy-payoff`…`novel`) holds for 3-color archetypes or whether wedges introduce considerations it doesn't cover (§5, Grok).

**Timing:** none of this bites now — Marvel is 2-color. Record the convention + the axis-parameter requirement now (cheap; stops re-drift); build the 3-color machinery only when a wedge set is genuinely next on the queue.

---

## 5. Grok consult — resolved (see `archetype_unit_convention_grok_response_2026-06-17.md`)
Grok concurred on all five questions (all-pairs+tag substrate; trios-primary+pairs-substrate for 3-color; axis enum extended; 7-token type enum survives 3-color; tag stays a soft prior). Cowork vetted + adopted with the refinements folded into §3 above (enum additions; `wedge`/`shard`→`3-color`; ratios as estimates only).

**Grok's three next-step questions — decisions (design-record level; all gated behind a 3-color set being queued — no build now):**
- **NSQ1 — identification order:** **trio-first for *tagging*, full ~15-unit substrate *always* for enumeration.** Not symmetric, not trio-only. Identify trios first to assign the `designed` tag + route engine effort, but always enumerate all pairs — the modal wedge-sealed deck is a 2-color+splash (Grok ~45–55%), so the pair scan is never skippable.
- **NSQ2 — splash/fixing-quality ceiling modifier:** **DEFERRED.** Real idea, but premature: the *base* per-archetype removal ceiling is not yet validated on lived anchors (the current lead item, gated on lived Marvel). A splash-depth + fixing-quality modifier now is the unvalidated-complexity trap. Recorded as a candidate extension to the ceilings work, gated behind (a) base ceiling validated + (b) a 3-color set queued.
- **NSQ3 — runbook step authoring:** **Cowork drafts it** (our procedure doc), folding Grok's confirmed framework. Confirmed 2-color path graduated into `NEW_SET_ONBOARDING_RUNBOOK.md` this session; 3-color branch recorded as provisional there.

---

## 6. Disposition
**Convention RATIFIED for the 2-color default** (effective now — Marvel/TMNT conform). **Wedge/shard (`3-color`) framework Grok-endorsed, implementation deferred** until a 3-color set is queued. Type enum unchanged. Axis enum extended (+`4-color-domain`, +`artifact-colorless`; `wedge`/`shard`→ one `3-color`). The confirmed 2-color archetype-axis step has graduated into the onboarding runbook. **No code changes now** — the profiler prompt's "2-color guild" wording is *correct* for the current 2-color sets and only needs the axis parameter when a non-2-color set is actually onboarded; same for the `color_pair` schema atom and the unit-agnostic requirement on the ceilings work.

**Amendment disposition (2026-07-16 — §3a):** the second axis `archetype_binding ∈ { guild-mapped | theme-driven }` is **recorded as a per-set onboarding parameter**, set by the Marvel-banked classification recipe. `guild-mapped` is the ratified default (SOS/TMNT/Marvel-color-structure conform); **`theme-driven` is a first-class case, not an edge exception** — Marvel is the worked example and the reason the 2-color default alone was insufficient. No code now: for a theme-driven set, onboard the pair atom as a provisional instrument, expect the ~22% ceiling, and apply the dominant-theme heuristic. Full theme-driven machinery is gated behind a deliberate taxonomy investment (parked, Rule-4, per the sealed done-for-now decision). With §3a added, the convention can now *express* every set class it has actually encountered — the precondition the Grok flag required before full ratification.
