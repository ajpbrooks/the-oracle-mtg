# Pipeline Integrity Investigation Brief — verified defects, determinism, calibration validity

**Drafted:** 2026-07-10 (Cowork, from the full-project review). **Type:** investigation-first → fix (two-gate).
**Recommended model:** Opus 4.8 (Code). **Validator gate:** oracle-validator + `validate_acceptance` manifest entries required.
**Standing rules apply:** Cowork never runs git; Code stops-and-flags on scope expansion; §3 completes before any §4 work.

## §0 Why this brief exists

The 2026-07-10 review found four verified correctness defects in the live pipeline, a determinism
regime that was worked around rather than fixed, demo-safety gaps, and zero unit coverage on the
Stage-1 parsing layer where the defects live. The dangerous property: **Phases 7–10 coefficients were
calibrated with these defects present**, so fixing them perturbs the calibration. That is not a reason
to defer — the cost of fixing grows with every phase tuned on top — but it means fixes and
recalibration must be sequenced deliberately, with blast radius measured before anything is patched.

## §1 Scope / non-scope

**In scope:** Stage 3 LP constraint integrity; Stage 1 regex/parsing defects; the scoring determinism
regime; demo spend/input safety; a permanent Stage-1 unit-test layer; the parameter-freeze and
north-star-metric policies (§6, Anthony ratification).
**Out of scope:** the archetype-taxonomy overhaul (Marvel Phase B terminal finding — its own Rule-4
fork); doc/branch hygiene (companion checklist, separate session); any coefficient re-tuning beyond
what the defect fixes force; profiler prompt changes.

## §2 The defects (verified in source 2026-07-10)

| ID | Defect | Location | Severity |
|---|---|---|---|
| D-1 | **Splash cap is phantom.** Candidates admit every card legal in `main+splash`, but `splash_card_names` holds only the single best splash card — S_MAX=2 cap, 0.85 tax, and `splash_flags` bind only that one card. Arbitrary untaxed/unflagged splash cards can fill the deck. The design brief's "max 2 splash" hard constraint is not implemented. | `stage3_lp.py` ~L381–436, L527 | SEV-1 |
| D-2 | **Greedy fallback drops all constraints.** LP result ≠23 cards → silent top-23-by-quality fallback that ignores `must_include` (the project's hardest anchor), splash cap, and curve. Only trace: a status-string suffix. | `stage3_lp.py` ~L522–524 | SEV-1 |
| D-3 | **Dead ETB-damage regex.** Pattern requires "deal" immediately after the comma; real templating is "…enters, it deals N damage". 0 hits across all 6 anchor pools; the 2.0 bonus has been dead through every calibration phase. | `stage1_card_loader.py` L182 | SEV-1 |
| D-4 | **"Any target" burn is not removal.** `_REMOVAL_PATTERNS` matches only `damage to target creature`. Burn-based removal is invisible to Stage-2 removal density, the Stage-3 role bonus, and the `removal<1.0` extreme flag. | `stage1_card_loader.py` L79–87 | SEV-1 |
| D-5 | **Uncovered DFC layouts scored as textless vanilla.** Only `transform/modal_dfc/prepare` handled; `split/adventure/flip/meld` fall through to `oracle_text=""` with no SKIP log. Harmless on current pools; a time bomb for new sets. | `stage1_card_loader.py` ~L391 | SEV-2 |
| D-6 | **Determinism regime.** Score output depends on cwd (relative sqlite cache path), presence of a warm cache, and ambient `.env`; LLM failure falls back to rules scores silently. Proven consequence: Pool_5 pick flips warm↔cold. Shipped mitigation was a tolerant test assertion — the demo still gives different picks on different machines. | `stage1_llm_override.py` L42–43; `card_quality_scorer.py` L732–748; `config.py` L41 | SEV-1 for demo |
| D-7 | **Demo safety.** No spend cap in `stage1_llm_override` (cap exists only in legacy `llm_classifier.py`); no paste quantity cap (`pool_adapter.py` L102, `max(1, qty)`); `requirements.txt` missing `fastapi`/`uvicorn`, three deps unpinned "(verify)". | demo/, stage1_llm_override.py | SEV-2 |
| D-8 | **Secondary (fix opportunistically, each needs its own micro-check):** cache keys hash `oracle_text` (Scryfall re-templating → silent partial cache invalidation → regime flip, no detection); `enumerate_configs` takes first splash color in WUBRG order while the comment claims "best"; `_color_set_key` tie-break is a no-op (always 2) → WUBRG enumeration bias on rounded ties; LP "fixer" role bonus can never fire (lands excluded from candidates, fixer only assigned to lands); stage2↔stage3 import cycle; pool re-scored 2× per `run_spine`; hybrid pip count 0.7 vs comment "1" landing in an `int`-typed field. | various | SEV-3 |

## §3 Investigation (mandatory, completes before §4; artifacts committed)

- **3a — Failing test first, per defect.** For D-1..D-5: a minimal committed test that demonstrates the
  defect against current code (e.g., D-1: construct a pool where 4 off-color cards enter a BW+R build
  untaxed; D-3: the eligible anchor card scores without its ETB bonus). These tests are the evidence
  artifact; they flip green in §4. No fix lands without its red test committed first.
- **3b — Blast-radius measurement, per defect.** With each fix prototyped behind a toggle, re-run the
  6 SOS anchors + TMNT: diff Stage-2 picks, Stage-3 decks, quality_sum. Classify each defect
  NO-IMPACT / PICK-CHANGE / DECK-CHANGE. This tells us how much of the Phase-8 calibration the fixes
  invalidate **before** anything merges.
- **3c — Full regex corpus audit.** Run every Stage-1 pattern against the full `oracle_cards` corpus
  and the anchor pools. Report: 0-hit patterns (dead), <5-hit patterns (suspicious), and a drafted
  golden-card fixture list (≥3 positive + ≥2 negative cards per pattern, pinned from a frozen
  Scryfall snapshot committed as a small fixture JSON — not the 176MB bulk).
- **3d — Determinism matrix.** Enumerate regimes (cold/warm cache × cwd × `.env` present/absent) on
  one pool; document which regime is canonical. Output feeds 4.3.

**Stop-check:** §3 results + blast-radius classification go to Anthony before §4 begins (Rule 4 on
anything PICK-CHANGE or DECK-CHANGE).

## §4 Fixes (gated on §3)

- **4.1 LP integrity.** (a) Splash membership = *all* candidate cards containing the splash color
  outside `main_colors`; cap, tax, and flags bind the set. (b) Fallback behavior per decision **D-A**
  (recommended: hard-fail with surfaced error — a constraint-violating deck must never look like a
  build; alternative: constrained greedy that force-includes `must_include` and respects the cap).
- **4.2 Parsing fixes + permanent unit layer.** Fix D-3 pattern; add any-target/player-or-planeswalker
  burn to removal at weight per decision **D-B**; D-5: explicit layout allowlist + loud `[SKIP]` log +
  test. Land the golden-card fixture suite from 3c as `tests/test_stage1_parsing.py` — it becomes the
  standing regression net against Scryfall re-templating (D-8 cache-key drift gets a detection check
  here too: fixture hash vs cache-key hash).
- **4.3 Determinism.** (a) Commit a frozen LLM-score fixture for the 6 SOS presets; the demo path
  reads the fixture, never the live API. (b) Cache path anchored absolute to repo root. (c) LLM
  fallback becomes loud: stderr + a `score_source` field in every scored output (`fixture | cache |
  live | rules-fallback`). (d) The regime stamp appears in orchestrator/demo output so any future
  flip is diagnosable in one read. This supersedes the tolerant-assertion mitigation.
- **4.4 Demo safety.** Port the spend cap into `stage1_llm_override` (hard ceiling per process +
  per-request); paste caps (≤4 per name, ≤120 cards total); pin `requirements.txt` incl.
  fastapi/uvicorn; keep default bind 127.0.0.1.
- **4.5 Recalibration pass (last).** With all fixes merged, re-run every anchor gate. Re-tune **only**
  coefficients invalidated by PICK/DECK-CHANGE defects, one decision-log line per coefficient moved.
  Expected honest outcome: some gates drift; that drift is the true price of the defects, not a
  regression introduced by this brief.

## §5 Acceptance criteria (validator-gated, committed artifacts)

- **A1** — Red-then-green test evidence for D-1..D-5 (test file history or paired commits).
- **A2** — All anchor gates green post-4.5, or drift explicitly accepted by Anthony in the decision log.
- **A3** — Determinism proof: same pool → byte-identical picks cold AND warm, from two different
  cwds, `.env` present and absent (fixture path). Pool_5 tolerant assertion retired.
- **A4** — Spend-cap teeth test: an oversized off-set paste stops at the ceiling with a clean error.
- **A5** — Blast-radius report (3b) committed.
- **A6** — Regex corpus report (3c) committed; 0-hit pattern list empty or each entry justified.

## §6 Policy changes (Anthony ratification, alongside — not blocking — the code work)

- **P-1 Parameter freeze.** No new tuned constant, and no anchor-label change, without a new
  out-of-sample anchor entering the evaluation set in the same change.
- **P-2 North-star metric.** Adopt engine-capture % (from `measure_pool.py`) as the single cross-set
  quality number; backfill it for the 6 SOS pools + TMNT so SOS/TMNT/MSH are finally comparable.
- **P-3 CI.** GitHub Actions on push: pytest (incl. the new Stage-1 suite) + `validate_acceptance`.
  Removes "did the gate run?" as a question. (Repo is already on GitHub; free tier suffices.)
- **P-4 Definition of Done.** Any change touching a regex, an LP constraint, or a cross-stage field
  ships with a unit test in the same commit. The review's core lesson: verification energy pointed at
  reports and artifacts caught every process error and zero code defects — this rebalances it.

## §7 Sequencing

1. **Session 1 (Code):** §3 only. Stop-check to Anthony.
2. **Session 2 (Code):** 4.1–4.4. Friend demo sessions are unblocked after **4.3 + 4.4 alone** —
   they do not wait for recalibration.
3. **Session 3 (Code):** 4.5 + full gates + oracle-validator + A1–A6.

## §8 Decision points for Anthony

- **D-A** — Fallback behavior: hard-fail (recommended) vs constrained greedy.
- **D-B** — Burn-as-removal weight: 1.0 (hard removal) vs 0.5 (pseudo). Note the existing 0.5
  cross-stage constant convention (D10a-4).
- **D-C** — Freeze grandfathering: do existing single-anchor coefficients (Tragedy Feaster slope,
  Cuboid Colony discount, walked `SPLASH_QUALITY_THRESHOLD`) stay as expert priors, or get flagged
  for retirement at the next out-of-sample anchor?
- **D-D** — Adopt P-3 CI now or defer to post-recalibration.
