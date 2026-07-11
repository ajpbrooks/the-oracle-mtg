# Pipeline Integrity — Investigation → Fix Brief (owned Cowork version)

**Drafted:** 2026-07-10 (Cowork, wearing Chat-role hat — vetted from an external Fable review).
**Owned by:** Cowork (canonical). **Type:** investigation-first → fix (two-gate: §3 stop-check before §4).
**Recommended model:** Opus 4.8 (Code). **Validator gate:** oracle-validator + `validate_acceptance` manifest entries + **oracle-code-auditor** (spec-vs-code) required.
**Standing rules apply:** Cowork never runs git; Code stops-and-flags on scope expansion; §3 completes and returns to Anthony before any §4 work.

---

## §0 Provenance and status

This brief originates from an external (Fable) full-project review dated 2026-07-10. Per AI Tool
Governance Rule 1, an external artifact does not land in the plan un-vetted. Cowork has **independently
verified every claimed defect against source** (see §2 — each row was confirmed by reading the cited
code, and D-1..D-6 were additionally confirmed behaviorally). This document is the owned, de-risked
Cowork brief; the original Fable review is retained as the input audit trail.

**The uncomfortable headline (accept it plainly):** the project's verification discipline —
validator gate, committed-artifact checks, oracle-validator subagent — points at *reported claims and
artifacts*, not at *code correctness*. That is why five real parsing/LP defects survived through Phase
10c. The fix for the gap is procedural (§6 P-4), not just these patches.

**The load-bearing risk:** Phases 7–10 coefficients were calibrated with these defects present. Fixing
D-1/D-3/D-4 perturbs that calibration. This is not a reason to defer — the cost of fixing grows with
every phase tuned on top — but it means the parsing/scoring fixes must be **measured before patched**
(§3b) and **recalibrated deliberately** (§4.5), never blind.

---

## §1 Scope / non-scope

**In scope:** Stage 3 LP constraint integrity; Stage 1 regex/parsing defects; the scoring determinism
regime; demo spend/input safety; a permanent Stage-1 unit-test layer; the policy changes (§6, Anthony
ratification).

**Out of scope:** the archetype-taxonomy overhaul (Marvel Phase B terminal finding — its own Rule-4
fork); the color-pair-aware removal ceilings work (its own drafted 10c brief — but see the D-4
cross-ref in §4.3); doc/branch hygiene; any coefficient re-tuning beyond what the defect fixes force;
profiler prompt changes.

---

## §2 The defects — all verified in source 2026-07-10

Severity = correctness classification, **not** priority. Priority is §3-gated and tiered in §7.

| ID | Defect | Location | Sev | Verification |
|---|---|---|---|---|
| D-1 | **Phantom splash cap.** Candidates admit every card `is_in_colors(main+splash)`, but `splash_card_names` holds only the single best splash bomb. Tax (0.85), `S_MAX=2` cap, and `splash_flags` bind only that one card — other splash-color cards enter untaxed, uncapped, unflagged. The design's "max 2 splash" is not enforced. | `stage3_lp.py` L385, L402, L415, L433-436, L527 | SEV-1 | Read: candidate loop admits `splash_colors`; cap/tax/flags all key on `splash_card_names` (1 card). |
| D-2 | **Greedy fallback drops all constraints.** LP result ≠ 23 → silent `sorted(by base_quality)[:23]`, ignoring `must_include` (the hardest anchor), splash cap, curve, AND archetype premium. Only trace: a status-string suffix. | `stage3_lp.py` L521-524 | SEV-1 | Read: confirmed exact fallback; sorts on `base_quality`, not even `eff_value`. |
| D-3 | **Dead ETB-damage regex.** Pattern expects `,\s*deal \d+ damage`; modern templating is "…enters, **it deals** N damage". Dead across all current sets. The 2.0 bonus has never fired. | `stage1_card_loader.py` L182 | SEV-1* | Ran it: modern "it deals" → miss; only rare imperative "deal" hits. |
| D-4 | **"Any target" burn ≠ removal.** `_REMOVAL_PATTERNS` matches only `damage to target creature`. Burn templated "to any target" is invisible to Stage-2 removal density, the Stage-3 role bonus, and the `removal<1.0` flag. | `stage1_card_loader.py` L79-87 | SEV-1 | Ran it: "deals 3 damage to any target" → invisible; likely material for red pools (Prismari/Lorehold). |
| D-5 | **Uncovered DFC layouts scored as vanilla.** Only `transform/modal_dfc/prepare` handled; `split/adventure/flip/meld` fall through to `oracle_text=""` with no SKIP log. Harmless on current pools; a time bomb for new sets. | `stage1_card_loader.py` L391 | SEV-2 | Read: allowlist confirmed; standard fallthrough yields empty text, silently. |
| D-6 | **Determinism regime.** Score output depends on cwd (relative sqlite cache path), warm/cold cache, and `.env`/key presence; LLM failure falls back to rules scores silently. Same pool → different picks on different machines. Prior mitigation was a tolerant assertion, not a fix. | `stage1_llm_override.py` L42; `card_quality_scorer.py` L745-748; `config.py` | SEV-1 (demo) | Read: `CACHE_DB = Path("...")` relative; `except: log + rules fallback`. |
| D-7 | **Demo safety.** No spend cap in the active `stage1_llm_override` (only legacy `llm_classifier` has one); no upper paste-qty cap (`pool_adapter.py` L102 `max(1, qty)` guards only the floor); `requirements.txt` omits `fastapi`/`uvicorn` (demo/server.py imports both) and leaves `anthropic`/`networkx`/`pydantic` unpinned. | `demo/`, `stage1_llm_override.py`, `pool_adapter.py` L102 | SEV-2 | Read: no cap in active path; README tells the user to `pip install fastapi uvicorn` manually. |
| D-8 | **Secondary (opportunistic; each needs its own micro-check):** cache keys hash `oracle_text` (re-templating → silent partial invalidation); `enumerate_configs` takes first splash color in WUBRG order while the comment claims "best"; `_color_set_key` tie-break no-op → WUBRG enumeration bias on rounded ties; LP "fixer" role bonus can never fire (lands excluded from candidates); stage2↔stage3 import cycle; pool re-scored 2× per `run_spine`; hybrid pip count 0.7 vs comment "1" in an int-typed field. | various | SEV-3 | Plausible; not individually verified. Correctly deprioritized. |

**Also confirmed:** 6 test files exist (`tests/test_a3_extreme_flags.py`, `test_orchestrator.py`,
`test_marvel_*`, etc.) but **none** cover the Stage-1 parsing layer where D-1..D-5 live. The "zero unit
coverage on the parsing layer" claim holds.

**\*D-3 severity is nominal, not actionable-as-written — see the §4.3 warning.** It is dead code; "fix
it" is a scoring change nobody has chosen, and it perturbs calibration for no validated gain. Treat it
as a *decision*, not a patch.

---

## §3 Investigation (mandatory; completes and returns to Anthony before any §4)

- **3a — Failing test first, per defect (D-1..D-5).** A minimal committed test that demonstrates each
  defect against current code (e.g., D-1: a pool where 4 off-color cards enter a BW+R build untaxed;
  D-3: an eligible ETB-damage anchor scores without its bonus). These red tests are the evidence
  artifact; they flip green in §4. No fix lands without its red test committed first.
- **3b — Blast-radius measurement, per defect.** With each fix prototyped behind a toggle, re-run the
  6 SOS anchors + TMNT: diff Stage-2 picks, Stage-3 decks, `quality_sum`. Classify each defect
  **NO-IMPACT / PICK-CHANGE / DECK-CHANGE**. This quantifies how much Phase-8 calibration each fix
  invalidates *before* anything merges. Expected: D-1 may be NO-IMPACT on current anchors (correctness
  hygiene); D-4 likely PICK/DECK-CHANGE on red pools.
- **3c — Full regex corpus audit.** Run every Stage-1 pattern against the full `oracle_cards` corpus +
  the anchor pools. Report: 0-hit (dead) patterns, <5-hit (suspicious) patterns, and a drafted
  golden-card fixture list (≥3 positive + ≥2 negative per pattern), pinned from a **frozen Scryfall
  snapshot committed as a small fixture JSON** — not the 547 MB bulk.
- **3d — Determinism matrix.** Enumerate regimes (cold/warm cache × cwd × `.env` present/absent) on one
  pool; document which regime is canonical. Feeds 4.3.

**Stop-check:** §3 results + the blast-radius classification return to Anthony before §4. Anything
classified PICK-CHANGE or DECK-CHANGE is a Rule-4 decision (it moves calibration).

---

## §4 Fixes (gated on §3, tiered by §7)

### 4.1 LP integrity (Tier 2 — low calibration risk)
- **(a) Splash membership = the set, not the single bomb.** `splash_card_names` (or an equivalent
  membership predicate) must include *all* candidate cards that contain the splash color outside
  `main_colors`. Cap (`S_MAX`), tax (`SPLASH_TAX_DEFAULT`), and `splash_flags` bind that whole set.
- **(b) Fallback per decision D-A (RATIFIED: hard-fail).** A non-23 LP result returns a surfaced,
  typed error (reuse the `_infeasible_result` path), never a silent constraint-violating deck. A build
  that violates `must_include`/the splash cap must never masquerade as a valid build.

### 4.2 Parsing fixes + permanent unit layer
- Fix D-4 (Tier 3): add any-target / "creature or player" / planeswalker burn to `_REMOVAL_PATTERNS`
  at the weight set by decision **D-B (RATIFIED: 0.5 pseudo — see note)**.
- Fix D-5 (Tier 2): explicit layout allowlist + loud `[SKIP]` log for unhandled layouts + test. Cheap
  safety; do it with this pass.
- **D-3 (Tier 3): do NOT reflexively re-enable — execute decision D-E first (see §4.3).**
- Land the golden-card fixture suite from 3c as `tests/test_stage1_parsing.py` — the standing
  regression net against Scryfall re-templating. Fold the D-8 cache-key drift detection here (fixture
  hash vs cache-key hash).

### 4.3 D-3 warning (read before touching the ETB pattern)
D-3 is dead code, correctly flagged — but un-deadening it retroactively boosts every ETB-damage
creature by 2.0, perturbing Stage-1 scores and downstream gates **for no validated gain**, because the
calibration has run without it the entire time. Decision **D-E** governs this: either (i) **delete the
pattern** and accept ETB-damage is not separately scored (zero calibration impact, honest), or (ii)
**fix + fully recalibrate** via §4.5 with a decision-log line justifying the scoring change. Do not let
a red-test/green-test ritual smuggle in option (ii) by default. **Recommended: (i) delete**, unless
§3b shows ETB-damage creatures are being materially mis-ranked on the anchors.

### 4.4 Determinism (Tier 1 — unblocks the friend demo)
- **(a)** Commit a frozen LLM-score fixture for the 6 SOS presets; the demo path reads the fixture,
  never the live API.
- **(b)** Anchor the cache path **absolute** to repo root (kill the cwd dependency).
- **(c)** LLM fallback becomes loud: stderr warning + a `score_source` field on every scored output
  (`fixture | cache | live | rules-fallback`).
- **(d)** Stamp the regime in orchestrator/demo output so any future flip is diagnosable in one read.
- This **supersedes** the tolerant-assertion mitigation (`stage2_snapshot_reproducibility_brief`);
  retire the Pool_5 tolerance once (a) lands.

### 4.5 Demo safety (Tier 1 — unblocks the friend demo)
- Port a spend cap into `stage1_llm_override` (hard per-process + per-request ceiling).
- Paste caps: ≤4 per card name, ≤120 cards total, clean error at the ceiling.
- Pin `requirements.txt`, add `fastapi`/`uvicorn`; keep default bind `127.0.0.1`.

### 4.6 Recalibration pass (Tier 3 — LAST)
With all merged fixes in, re-run every anchor gate. Re-tune **only** coefficients invalidated by
PICK/DECK-CHANGE defects, one decision-log line per coefficient moved. Honest expected outcome: some
gates drift; that drift is the true price of the defects, not a regression this brief introduced.

---

## §5 Acceptance criteria (validator-gated, committed artifacts)

- **A1** — Red-then-green evidence for D-1, D-2, D-4, D-5 (paired commits or test history). *(D-3: see A7.)*
- **A2** — All anchor gates green post-4.6, or each drift explicitly accepted by Anthony in the decision log.
- **A3** — Determinism proof: same pool → byte-identical picks cold AND warm, from two cwds, `.env`
  present and absent (fixture path). Pool_5 tolerant assertion retired.
- **A4** — Spend-cap + paste-cap teeth test: an oversized off-set paste stops at the ceiling with a clean error.
- **A5** — Blast-radius report (3b) committed.
- **A6** — Regex corpus report (3c) committed; the 0-hit list is empty or each entry is justified.
- **A7** — D-3 disposition recorded per D-E (deleted, or fixed-with-recalibration-log). No silent re-enable.
- **A8** — **oracle-code-auditor PASS on the fixed spec claims** (spec-vs-code, not just artifact existence): "splash cap binds on *every* deck-emitting path"; "fallback hard-fails (no constraint-violating deck can be returned)"; "must_include binds on every path"; "the D-4 burn patterns fire on any-target templating"; "no 0-hit pattern remains in Stage-1". EXISTS-not-BINDS and dead-pattern findings must be resolved or explicitly triaged. This is the criterion the pre-existing artifact/gate discipline structurally could not provide (§0 headline).

Add A1–A8 to `profiler/acceptance_manifest.json` so `validate_acceptance` and oracle-validator gate them; invoke **oracle-code-auditor** for A8.

---

## §6 Policy changes (Anthony ratification — alongside, not blocking, the code work)

- **P-1 Parameter freeze.** No new tuned constant and no anchor-label change without a new
  out-of-sample anchor entering the eval set in the same change.
- **P-2 North-star metric.** Adopt engine-capture % (`marvel_capture/measure_pool.py`) as the single
  cross-set quality number; backfill it for the 6 SOS pools + TMNT so SOS/TMNT/MSH are finally comparable.
- **P-3 CI.** GitHub Actions on push: pytest (incl. the new Stage-1 suite) + `validate_acceptance`.
  Removes "did the gate run?" as a question. **Recommended: adopt now (decision D-D).**
- **P-4 Definition of Done.** Any change touching a regex, an LP constraint, or a cross-stage field
  ships with a unit test in the same commit. This is the structural repair for the §0 headline —
  verification energy has pointed at reports and caught every *process* error and zero *code* defects.
- **P-5 Code-auditor at phase close.** The `oracle-code-auditor` subagent (spec-vs-code verification)
  runs at every phase close alongside `oracle-validator`, invoked on the phase's "implemented"/"passed"
  spec claims. `oracle-validator` checks that gates ran and artifacts exist; the code-auditor checks
  that the code matches the spec (EXISTS ≠ BINDS; dead-pattern + constraint-integrity + comment-vs-code
  + cross-stage-constant sweeps). The agent was drafted but never installed while D-1/D-2/D-3 rode
  through every phase — installing **and invoking** it is the standing complement to P-4. Wire it into
  the `Makefile verify` target so "did the code-audit run?" stops being a question.

---

## §7 Prioritization / sequencing

Priority is by **what unblocks Anthony's live thread (the friend demo)**, not by severity label.

**Tier 1 — do now; the only work that gates the friend demo.** D-6 (4.4) + D-7 (4.5). A demo that
gives different picks on a friend's machine directly poisons the co-pilot-vs-autopilot question. Friend
sessions unblock after 4.4 + 4.5 **alone** — they do not wait for recalibration.

**Tier 2 — cheap integrity, low calibration risk.** D-2 (4.1b hard-fail) + D-1 (4.1a splash) + D-5
(4.2 layout allowlist). Remove silent-failure modes. D-1 gated on 3b (likely NO-IMPACT on current anchors).

**Tier 3 — perturbs calibration; gate on §3b then §4.6.** D-4 (worth it — material for red decks) +
D-3 (decide via D-E, don't reflexively fix).

**Tier 4 — policy + secondary.** Ratify P-1/P-4 regardless; P-3 now; defer D-8 to opportunistic.

### Session plan (Code)
1. **Session 1:** §3 only (3a–3d). Stop-check to Anthony.
2. **Session 2:** Tier 1 (4.4 + 4.5) → **friend demo unblocked here.** Then Tier 2 (4.1, 4.2 D-5).
3. **Session 3:** Tier 3 (4.2 D-4, D-3 per D-E) + 4.6 recalibration + full gates + oracle-validator + A1–A7.

---

## §8 Decisions (baked in per Anthony's greenlight; ★ = worth a final MTG-gut check at kickoff)

- **D-A — Fallback: HARD-FAIL.** A constraint-violating deck that looks like a build is worse than a surfaced error.
- **D-B ★ — Burn-as-removal weight: 0.5 (pseudo).** Matches the existing cross-stage pseudo-removal
  convention (D10a-4). Caveat: "any target" burn is closer to true removal than most pseudo-removal —
  if §3b shows red decks are under-served, revisit up toward 1.0. This one is your domain call.
- **D-C ★ — Freeze grandfathering: FLAG for retirement at next anchor.** Existing single-anchor
  coefficients (Tragedy Feaster slope, Cuboid Colony discount, walked `SPLASH_QUALITY_THRESHOLD`) stay
  as labeled expert priors but are marked for retirement when the next out-of-sample anchor arrives,
  rather than silently grandfathered. Flip to permanent-grandfather if you'd rather not churn.
- **D-D — CI: adopt P-3 now.** Cheap; permanently removes "did the gate run?".
- **D-E — D-3 (dead ETB regex): DELETE the pattern** (recommended), unless §3b shows material
  mis-ranking of ETB-damage creatures on the anchors, in which case fix + recalibrate under §4.6 with a
  decision-log line. Never a silent re-enable.

---

## §9 Handoff

This is the owned Cowork brief. Next step is Anthony's confirmation of §8 (in particular ★ D-B / D-C),
after which it hands to Claude Code as a §3-first (investigation-only) kickoff. A separate
`pipeline_integrity_s1_code_kickoff.md` execution manifest will carry the §3 scope to Code once §8 is
locked. Cowork owns; Code implements; Cowork verifies the committed artifacts, not the report.
