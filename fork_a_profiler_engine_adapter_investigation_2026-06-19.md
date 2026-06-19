# Fork A — Investigation: author engines vs. profiler→engine adapter (2026-06-19)

**Status:** investigation brief + decision recommendation. Reverses (reframes) the recorded "Marvel = defer both forks" decision. Anthony decides per Rule 4. Companion: `new_set_feature_refresh_dependency_map.md` (the A/B fork framing), `orchestrator_spine_v1_brief.md` (the spine this unblocks for Marvel).

**Why now.** The orchestrator spine is SOS-only because Stage 2/3 are wired to the hand-authored SOS engines; a new set (Marvel/msh) has a validated profiler profile but no engines, so the spine cannot build a Marvel pool. "Fork A — author engines?" was deferred. This investigation finds the deferral was framed around the wrong (expensive) option.

---

## The gap (what Stage 2/3 need vs. what exists for Marvel)

An SOS "engine" is a hand-authored `EngineTemplate` (`role_taxonomy.py`): weighted `EngineRole`s, each with regex `RoleMatcher`s keyed to that set's exact oracle-text phrasings. Two consumers depend on it:

1. **Stage 2 `tag_archetypes`** — runs each engine's `classify_card` over the pool to decide which cards belong to which archetype (membership).
2. **Stage 3 `archetype_premium(card, archetype)`** — calls `classify_card(card, engine)` → tier → a [0.95, 1.50] multiplier. With no engine it returns neutral (1.0) for everything, i.e. **no synergy differentiation**.

What is NOT engine-dependent (works on Marvel today): Stage 3 `_detect_roles` — the generic functional roles (removal/card_draw/evasion/fixer/finisher) come from Stage 1 flags + generic regex, set-independent. So role coverage already generalizes; only archetype membership + archetype premium are blocked.

What the **profiler already emits** (`msh_..._screened.json`): per-archetype `name`, `color_pair`, `mechanic_summary`, `anchor_cards`, `expected_structural` (removal_density, archetype_density, curve_target, role_notes), `directional_priors`; and per-card `card_assignments` with `archetype_affinities`, `is_must_include_candidate_for`, `base_quality_score`. That is precisely the **membership + structural signal** the regex engine is built to produce — just sourced from the LLM profile instead of regex.

## Two options

**Option 1 — Author engines (the deferred "fork A").** Hand-write ~10 Marvel `EngineTemplate`s with regex `RoleMatcher`s, the way the 5 SOS engines were built. Highest fidelity, but it is per-set manual labor — exactly the work the LLM profiler was introduced to replace. Does not scale across sets; contradicts the per-set-automation moat (profiler runs once per set, cached profile serves the optimizer).

**Option 2 — Profiler→engine adapter (RECOMMENDED).** Introduce a `ProfilerEngine` that satisfies the same interface Stage 2/3 already call (`classify_card(card, engine) → tier/membership`), but backed by a lookup over the profiler's `card_assignments` instead of regex matchers:
- Stage 2 tagging ← `archetype_affinities` (which archetypes a card belongs to).
- Stage 3 premium ← a tier derived from affinity strength + `is_must_include_candidate_for`.
- Structural priors ← `expected_structural` / `directional_priors` consumed directly.
`classify_card` becomes polymorphic over engine source: a regex `EngineTemplate` (SOS, authored) OR a `ProfilerEngine` (any set with a profile). One-time plumbing; reusable for **every** future set. This is the productized per-set path, not a Marvel one-off.

## Recommendation

Build **Option 2**. The hand-authored SOS engines were the bootstrap/calibration baseline; the adapter is the path the vision already assumes (profile → cached → drives the optimizer). Authoring engines per set is the thing to retire, not extend.

## The de-risk that makes this buildable pre-Marvel (no lived play needed)

SOS is the one set that has **both** a hand-authored engine AND a profiler output. That is a free A/B harness:

> Run the spine on the 6 SOS anchor pools twice — once via the authored SOS engines (current, the committed 6/6 baseline), once via a `ProfilerEngine` built from the SOS profiler output. Compare archetype tagging, archetype_premium tiers, and final builds.

If the adapter reproduces the authored-engine behavior on SOS within tolerance, the adapter is validated against ground truth and can be trusted to drive Marvel from its profile at release. The existing `tests/test_orchestrator.py` pick-snapshot + the 6/6 freeze are the comparison fixtures. This validation needs **no Marvel reps** — it is buildable now and is the natural first Code task.

## Open questions for the build (to resolve in the kickoff)
- Does profiler `archetype_affinities` carry enough strength signal to map onto the `ARCHETYPE_TIER_MULTIPLIERS` tiers, or does it need a binary member/non-member fallback (premium = tier-1 vs neutral)?
- How are multi-archetype cards handled (a card affine to 2 archetypes) vs. the regex engine's per-engine classification?
- Where does the `ProfilerEngine` load its profile from (the cached `*_screened.json`), and how does Stage 2's `SOS_ENGINES` dict generalize to a per-set engine registry keyed by `set_code`?
- Tolerance for the SOS A/B match — exact, or "same archetype ranking + within-N-card deck overlap"?

## Decision record (proposed — for PROJECT_STATE / decisions doc)
> **Reframe Fork A:** the path to a set-agnostic optimizer is a **profiler→engine adapter** (`ProfilerEngine`), not per-set hand-authored engines. Supersedes the "author engines?" framing of the deferred fork. De-risked pre-Marvel via the SOS authored-vs-profiler A/B (SOS has both). Authored engines remain the SOS calibration baseline and the A/B reference; they are not extended to new sets.

## Scope discipline
This brief recommends the adapter and the SOS A/B validation. It does NOT itself build either, and it does NOT touch Stage 4/5, lean selection (separate seam), or the F3 removal-depth work (separate kickoff). If the SOS A/B fails the tolerance bar, that is the stop-and-reconsider point — fall back to Option 1 for Marvel only, and reassess the adapter.
