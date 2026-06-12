# Phase 10c — Decision Log

Anthony-via-chat decisions during Phase 10c, timestamped for the validator audit trail. Continues `phase_8/9/10a/10b_decisions.md`.

---

## D10c-1 — Open Phase 10c; first pickup + scope confirmations (2026-06-12, Cowork-recommended, Anthony-confirmed)

Phase 10b CLOSED (D10b-1..6). Phase 10c opened. Four scope decisions confirmed via Cowork:

1. **First pickup = archetype-type classifier instrumentation redesign** (recommended; D10b-6 §5). It is the shared upstream unblock for both archetype-specific extreme-flag floors and any archetype-type-based transfer in re-scoped 10b-2 — highest leverage. Brief: `phase_10c_classifier_instrumentation_redesign_brief.md`. Instrument-first, NOT taxonomy-first — no 7th "Ninja Sneak" category; the fix is the three changes (structured-field emission + novel/none branch + decouple flag).

2. **Pair the redesign with a live profiler validation run = YES.** A TMNT re-run through the redesigned v4 simultaneously (a) serves as the WB-Ninja-Sneak regression test and (b) clears carry-forward #1 (v4 `directional_priors` *emission* never exercised live — 10b-B hand-authored TMNT priors). Environment requirement on Anthony's machine: `ANTHROPIC_API_KEY` + `oracle_cards.json`; if absent, Code stops and flags rather than hand-authoring priors.

3. **No new sealed pools since TMNT** — only SOS + TMNT pools exist. A new **Marvel** set releases in ~1 week (Anthony). Consequence: **land the redesign + validating run before Marvel drops** so Marvel's first profiler run is auditable from the start, and Marvel becomes the first real post-redesign novel-type validation (post-cutoff, brand-new IP → maximal novel-type pressure). 10b-C multi-archetype and the transfer-prior 3rd-clean-set gate remain calendar-gated (Marvel may supply the data).

4. **Fresh worktree/branch = YES** — `the-oracle-mtg-phase-10c-classifier` / `phase-10c-classifier-redesign` (Phase 8 lesson: direct Code to the explicit worktree in the kickoff prompt).

**Validator gate named in the brief (§5):** structured-field completeness (every archetype emits `archetype_type`∈enum + `type_confidence`); WB-Ninja-Sneak silent path closed (TMNT re-run: `novel`/low-confidence type + forced Trigger-7 flag; the old high-confidence-no-flag-no-type path impossible); force-add `run_audit.log` + `*_screened.json` (carry-forward #2). Verified via `validate_acceptance.py --committed <ref>` + oracle-validator, not a reported claim.

**Open items deferred to implementation (brief §10):** confirm the novel branch applies *no* type-ceiling (color-prior preserved + forced flag) over a conservative-cap alternative; confirm the `archetype_type` enum labels; lock lived-experience ground-truth type labels before the eventual post-redesign D-4 accuracy re-run (not needed to ship the instrument). → all resolved in D10c-2.

## D10c-2 — Classifier-redesign §10 decisions: novel ceiling, enum labels, label timing (2026-06-12, Cowork-recommended, Anthony-confirmed)

Resolves the three brief §10 open items.

1. **Novel branch applies NO removal ceiling.** `archetype_type: "novel"` → no type-ceiling; color-prior-with-signals stands, `type_confidence: "low"`, Trigger-7 forced flag. Conservative-cap alternative **rejected**: the WB Ninja Sneak failure was false-confidence-without-a-flag, not a wrong number (Anthony's 10a Rule-4 ruling held the 4.5 prior defensible); an unvalidated cap on an unrecognized type reintroduces the silent-shift failure mode (Phase-8 unvalidated-targets anti-pattern at its worst). The forced flag — not a cap — is the safety mechanism. Corollary: an *ambiguously-recognized* type emits its best-guess anchor at `type_confidence: low` (Trigger 7 fires on low confidence regardless of `novel`), so no "ambiguous" enum value is needed.

2. **Enum labels LOCKED:** `synergy-payoff, spell-velocity, aggro, control, midrange, combo, novel` (lowercase-hyphenated). One revision from the first draft — `lifegain-synergy → synergy-payoff` — so the canonical token reflects the category's defining feature (a build-around payoff engine that wants its slots for enablers over removal; lifegain is the SOS instance) rather than mis-anchoring the model on future non-lifegain synergy sets. These become the permanent structured-output contract + the future D-4 accuracy-scoring key.

3. **Grok consult on the enum = NOT NOW.** The six families were already Cowork-drafted / Grok-confirmed / Anthony-confirmed at D10a-7; the novel branch is the design's hedge against taxonomy incompleteness; the rename is a labeling/generalization judgment, not a sealed-MTG assumption that flips on Grok's input. The high-value Grok moment is the **post-redesign D-4 accuracy re-run on Marvel archetype families** ("do these six cleanly bucket Marvel, or does it bring a family needing its own removal treatment?") — a real domain question with a real consumer. Cowork drafts the scoped request at that point per the consultation discipline.

4. **Ground-truth type labels: deferred, non-blocking.** The §5 gate validates the silent-path closure (forced flag), not label correctness, so the instrument ships without labels. Anthony locks lived-experience type labels per archetype when the TMNT re-run output lands (and per Marvel after seeing the set), ahead of the accuracy re-run. WB Ninja Sneak's expected label (`novel`) to be confirmed at re-run time to sharpen the §5.2 assertion.
