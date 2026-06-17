# Archetype-Tracking Unit — Convention & Per-Set Axis Parameter

**Status:** **RATIFIED for the 2-color default** (Cowork-drafted, Grok-reviewed + concurred, Anthony-confirmed 2026-06-17). Wedge/shard framework **Grok-endorsed, implementation deferred** until a 3-color set is queued. Grok consult recorded in `archetype_unit_convention_grok_response_2026-06-17.md`; review request in `archetype_unit_convention_grok_review_request_2026-06-17.md`.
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
