# Phase 10b — Decision Log

Anthony-via-chat decisions during Phase 10b, timestamped for the validator audit trail. Pattern continues `phase_8_decisions.md` / `phase_9_decisions.md` / `phase_10a_decisions.md`.

---

## D10b-1 — Phase 10b sequence + two refinements (2026-06-11, Cowork-recommended, Anthony-confirmed)

Recommended order accepted: **10b-A → 10b-B → (gate) → 10b-2 → [10c: 10b-C / 10b-1] → 10b-3 / 10b-4.** Two refinements over the literal kickoff:
1. **Split 10b-A:** build only criterion-agnostic artifact-integrity machinery in 10b-A; the A3-specific assertion defers to 10b-B (which reframes the A3 criterion). Avoids hardening a check 10b-B rewrites.
2. **10b-2 is gated, not parallel:** the "N=2 unblocks transfer priors" claim is soft (TMNT structural validation N=1; A3 passed on an authority ruling over a marginal 1.5-deviation; 10b-B is mid-reframe of what the coefficients mean). 10b-2 becomes an explicit go/no-go gate, hard-sequenced behind 10b-B locking the coefficient treatment.

**10b/10c split (provisional):** 10b = 10b-A + 10b-B + the 10b-2 viability decision. Data/consumer-gated items (10b-C, 10b-1, 10b-3, 10b-4) → 10c. Formalize when reached.

## D10b-2 — 10b-A design decisions (2026-06-11, Anthony via chat)

On the four §6 decisions of `phase_10b_A_validator_gate_integrity_brief.md`:
- **D-1 = YES** — script + subagent + pre-merge design. Deterministic `profiler/validate_acceptance.py` is the load-bearing fix (checks committed artifacts, exits non-zero on FAIL); oracle-validator invokes it as primary evidence; a pre-merge gate runs it so it can't be forgotten. (Subagent-only is what failed in 10a — its contract was already correct.)
- **D-2 = YES** — scope 10b-A to criterion-agnostic machinery (artifact-exists-in-commit, byte-identical-source, gitignore force-add guard, "each criterion names its artifact"). A3-specific assertion → 10b-B.
- **D-3 = YES** — fresh worktree/branch for 10b-A (`the-oracle-mtg-phase-10b-a` / `phase-10b-a-validator-gate`). Direct Code to the explicit worktree in the kickoff prompt.
- **D-4 = own mini-investigation** — archetype-TYPE classifier verification gets its own investigation brief (blocker for 10b-B archetype-specific floors, which 10b-B defers); 10b-A notes the dependency only, does not absorb it.

## D10b-3 — 10b-B extreme-flag floor numbers (2026-06-11, anchor-validated by Cowork, Anthony-confirmed)

Floors validated against all 7 defended decks (6 SOS + TMNT 7-1); see `phase_10b_B_anchor_validation_analysis.md`. Grok's *shapes* mostly held; two *numbers* corrected against Anthony's actual decks (Phase-8 unvalidated-targets pattern). Locked set:
- **Removal:** flag if `removal_eq < 1.0` (universal). Grok's 1.5–2.0 lowered — Pool_5 Prismari (1.0) + Pool_3 Witherbloom (1.5) are defended builds that trip 1.5–2.0. Archetype-specific higher floors (e.g., control) DEFERRED until the D-4 type classifier is validated.
- **Curve, single bucket:** flag if any CMC bucket ≥ 11 (observed max across decks = 9 → headroom).
- **Curve, empty mid:** flag if the 2–4 CMC band is empty (kept from Grok; safe).
- **Curve, adjacent ratio:** **kept but reformulated** (Anthony's call — don't drop, don't leave a blind spot). Raw ratio can't clear his decks at any threshold (div-by-zero on empty buckets: Pool_4 7@3/0@4, Pool_3 5@4/0@5). Use **smoothed ratio (max+1)/(min+1) > 10.0**. Binding case Pool_4 = 8.00 smoothed → ~25% headroom; all 7 clear. Honest note: at >10 it rarely fires independently of the ≥11 single-bucket flag; its distinct catch is an 8–10-card mid-curve spike with an empty neighbor.
- **Creatures:** flag if creatures < 10 (kept from Grok; min observed = 12 → headroom). "Non-control" qualifier couples to the deferred type classifier; applied universally for now (Pool_5 at 15 clears comfortably).

Hard anchors unchanged: `must_include` + `quality_sum` remain hard LP constraints. These five flags are the falsifiable backstop on the otherwise-directional priors.

## D10b-4 — 10b-B COMPLETE + independently verified (2026-06-11)

Directional structural priors + extreme-flag floors implemented (D10a-11 / D10b-3). Branch `phase-10b-b-directional-priors` (commits `b67c98f` §3, `09de965` §4); merge SHA _[Anthony/Code to fill on `--no-ff`]_.

**Load-bearing §3 finding:** the per-pool structural targets lived in the **validator** (`stage3_validate.py` gates), not the LP objective. So the reframe removed the curve hard floor (`max_bucket_ratio ≤ 2.0`) and retired `STRUCTURAL_FAIL_BUDGET`; validator OVERALL is now `must_include AND quality_sum` only (curve/removal/density reported as directional, non-blocking). LP removal role-bonus demoted `[(1,4.0)…(5,0.4)] → [(1,0.5),(2,0.3),(3,0.15),(4,0.05)]` (directional nudge, breaks ties toward interaction without dragging in a worse card). No QS regression; **Pool_3 QS +2.35** — the LP stopped forcing a 0.5 pseudo-removal piece a strong player cuts (the D10a-11 thesis demonstrated). Five flags live in one pure module `profiler/structural_flags.py` (zero Oracle imports; thresholds nowhere else). A3 reframed: ≤1.0 tolerance retired → `deck_flag_check` (directional_priors present AND no extreme-flag); teeth verified (broken deck → FAIL).

**Cowork independent verification:** ran `structural_flags` directly on the 7 defended decks (all CLEAR) + 5 teeth (each fires its target flag, incl. adjacent-ratio isolated at smoothed 11.0); confirmed thresholds = D10b-3 exactly + single-source/no-duplication; confirmed A3 manifest reframe + LP/validator changes by artifact read. oracle-validator: OVERALL PASS / HIGH (Claim 2 MEDIUM — honest: live Stage-1 curve bucketing differs ≤1 card from analysis; TMNT clears on analysis axes, not live card scoring).

**Carry-forwards (non-blocking):**
1. **Profiler v4 directional_priors *emission* NOT exercised on a live run this phase** (no API key / `oracle_cards.json` in build env → TMNT priors hand-authored, `deck_metrics` = analysis axes). A3 plumbing + teeth verified; generation un-run end-to-end. **Exercise on the next real profiler run.**
2. **Production-path binding adjacent-ratio headroom = 9.0** (vs analysis 8.0; cause: Stage-1 vs raw-cmc bucketing ≤1 card). Still clears the >10.0 flag (~1.0 headroom, not ~2.0). A future spikier deck could trip it → surfaced, non-blocking.
3. **`run_profiler.py` default v2→v4** (a v2 default emits non-directional priors that A3 now rejects) — endorsed, keep.
