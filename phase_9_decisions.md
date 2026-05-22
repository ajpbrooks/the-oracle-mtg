# Phase 9 — Decision Log

**Phase:** Phase 9 — LLM Profiler Viability Test
**Branch:** `phase-9-llm-profiler-viability`
**Started:** 2026-05-21

---

## D1 — Schema decision: multi-archetype affinities (§3a)

**Date:** 2026-05-21
**Context:** Brief §3a asks whether `archetype_affinities` should allow multi-archetype assignment.
**Decision:** YES. Cards frequently bridge archetypes in SOS (e.g., creature-targeting removal spells are core Silverquill fuel AND playable in Lorehold). The `archetype_affinities` array is multi-valued: a card can have S-tier affinity for one archetype and B-tier for another. The comparison harness uses the primary (highest-tier) assignment for confusion-matrix accuracy but records all affinities for bridge-card analysis.
**Why:** Single-archetype assignment would force the profiler to pick a lane for true bridge cards, introducing artificial errors. Multi-assignment is closer to the ground truth used in stage2_archetype_selector.py (which scores cards against all configs and picks the top-N).

---

## D2 — Schema decision: must_include_candidate_for is profiler proposal only (§3a)

**Date:** 2026-05-21
**Context:** Brief §3a asks whether `is_must_include_candidate_for` is the profiler's call or always requires human pass.
**Decision:** Profiler proposes; human approves. The field is named `is_must_include_candidate_for` (candidates, not decisions). The comparison harness evaluates recall (how many of Anthony's actual must_include cards were proposed) and precision (how many proposed candidates turned out to be correct). False negatives (Anthony's cards the profiler missed) are the more critical metric — a false negative means the LLM workflow misses a build-defining card.
**Why:** Consistent with Phase 8's "anchors before formulas" principle — profiler output is a starting point, not a binding decision.

---

## D3 — Schema decision: curve_target lets profiler propose; human reconciles (§3a)

**Date:** 2026-05-21
**Context:** Brief §3a asks whether `expected_structural.curve_target` reuses The Oracle's existing bell curve or lets the profiler propose alternatives.
**Decision:** Profiler proposes from Scryfall data analysis. Human reconciles against The Oracle's per-pool actual curves in the comparison pass. Phase 8 D5-B taught us that universal curve targets (e.g., ≤1.5 bucket ratio) are unvalidated assumptions — the per-pool targets in stage3_anchor_pools.json are the authoritative baseline.
**Comparison harness note:** Structural prior accuracy is scored against Phase 8's final per-pool targets, not a universal reference.

---

## D4 — Few-shot archetypes: Witherbloom + Lorehold shown; Silverquill + Prismari + Quandrix are blind test (§3b)

**Date:** 2026-05-21
**Context:** Brief §3b says to use 2-3 archetypes as worked examples. Need to pick which ones.
**Decision:** Witherbloom Lifegain (BG) and Lorehold Flashback (RW) are the two worked examples shown in the profiler prompt. Silverquill Repartee (BW), Prismari Opus (UR), and Quandrix Increment (GU) are the blind-test archetypes — the profiler must discover them from card data alone.
**Why:** These two archetypes have the clearest mechanic signals (Infusion keyword + pest tokens for Witherbloom; Flashback + graveyard-leaves triggers for Lorehold). They demonstrate format and reasoning without giving away the complete set of archetypes. The three blind archetypes each have their own distinct keywords (Repartee, Opus, Increment), making them derivable from the card data.
**Accuracy reporting:** Comparison harness tracks which cards appeared in few-shot examples; accuracy stats are reported both all-cards and blind-archetypes-only.

---

## D5 — SOS card input: use unique cards from stage2_anchor_pools.json (§3c)

**Date:** 2026-05-21
**Context:** Brief says "Include all cards in the set." Need to decide whether to fetch from Scryfall API or use local data.
**Decision:** Use 220 unique non-basic, non-token cards extracted from stage2_anchor_pools.json via phase_9_sos_extract.py. This covers all 6 pools (491 total card slots, 220 unique after deduplication). Full Scryfall bulk download avoided — the anchor pool cards are the ones where we have ground truth for comparison anyway.
**Coverage note:** The 6 pools together cover a good cross-section of the SOS card pool. Colorless: 18, mono-color: 150, multi-color: 52. The comparison harness can only evaluate cards present in the anchor pools, so additional cards from a full set download would not improve the comparison (only enlarge the profiler's output without oracle ground truth).

---

## D6 — Blind profiler invocation via fresh Claude API calls (§3c)

**Date:** 2026-05-21
**Context:** Brief says "the model running the profiler does NOT have access to The Oracle's prior SOS calibration." This session (Claude Code) has seen the full project context via oracle-project skill. Cannot be a blind profiler in this session.
**Decision:** Run profiler via fresh Claude API calls (zero-shot from the model's perspective) using phase_9_runner.py. Each API call gets only: the profiler prompt + the slim SOS card data. No project context, no anchor pool data, no stage3 calibration injected. This satisfies the blind test requirement.
**Model calls planned:** claude-sonnet-4-6 (extended thinking, budget_tokens=8000), claude-opus-4-6 (extended thinking, budget_tokens=12000). Grok: Anthony runs manually via x.com paste workflow.

---

## D7 — Grok run is Anthony-only (§3c)

**Date:** 2026-05-21
**Context:** Brief §3c lists Grok as a profiler candidate; Claude Code cannot access x.com.
**Decision:** Claude Code prepares the Grok input package (profiler prompt + formatted card list suitable for paste workflow). Anthony runs Grok manually and pastes the raw output into phase_9_profiler_outputs/grok_sos_<timestamp>.json. Claude Code then processes Grok output through the same comparison harness.
**Output location:** `phase_9_profiler_outputs/grok_sos_PENDING.json` — placeholder until Anthony completes the run.

---

## D9 — Full 220-card profiler call exceeds practical time limits (§3c key finding)

**Date:** 2026-05-21
**Context:** Two attempts at running the full 220-card SOS profiler in a single CLI call both timed out:
- Attempt 1 (--effort max, 10 min timeout): 0 bytes output — thinking budget consumed all time before any tokens generated
- Attempt 2 (no --effort, 30 min timeout): 0 bytes output — 220-card tiering exceeds 30 min for Sonnet 4.6 via claude CLI
**Decision:** Switch to targeted 59-card test subset for §3c profiler runs. Full-set run impracticality is itself a finding documented in §3f failure modes. In production (Phase 10), would use streaming API or batched calls.
**Why documented:** This directly bears on the viability question — if a 220-card single call is impractical, the production profiler must use a different approach (streaming, batching, or Haiku-speed model). Brief §9 Risk 7 anticipated this pattern.
**Targeted subset:** 59 cards — all Phase 8 must_include cards + archetype anchor cards + B/C sample. Input: 29K chars (~7.3K tokens). Expected output: ~9K tokens. Expected runtime: 3-5 minutes.

---

## D8 — Edit-pass timing: Anthony times his own pass (§3e)

**Date:** 2026-05-21
**Context:** §3e requires wall-clock timing of the human edit pass per model. Claude Code cannot time Anthony.
**Decision:** Claude Code produces a template edit-pass worksheet (phase_9_edit_pass_log.md) with start/end timestamp fields and a per-category checklist. Anthony fills it in for each model's output. If Anthony's pass exceeds 2 hours for any single model, he stops and documents the blocker per brief §9 Risk 4.

---

## D10 — Harness alias table gap: "Witherbloom Infusion" unmapped (§3d.1)

**Date:** 2026-05-21
**Context:** Cowork QA identified that ARCHETYPE_ALIASES in phase_9_comparison_harness.py did not map `"witherbloom infusion"` to `"SOS Witherbloom Lifegain"`. The Opus 4.6 profiler named the BG archetype "Witherbloom Infusion" throughout its output (in `archetypes[].name`, `is_must_include_candidate_for[]`, and `archetype_affinities[]`). The `canonical_archetype()` function returned `None` for this name, silently dropping Witherbloom must_include candidates from recall computation, Witherbloom cards from tier accuracy, and the Witherbloom archetype from structural prior comparison. This artificially produced 0.0 Witherbloom recall and suppressed overall recall to 32.4%.
**Decision:** Audit-driven fix: enumerate every profiler-emitted archetype name string from the saved output and add all missing aliases. Fix scope is audit-driven (not just patching the single known case) to prevent similar gaps for future profiler runs or other model outputs that may use other name variants. Confirmed via full audit: only "Witherbloom Infusion" was unmapped; all other 4 archetype names resolved correctly via existing aliases.
**Aliases added:** `"witherbloom infusion"` → `"SOS Witherbloom Lifegain"` (and symmetrically `"sos witherbloom infusion"` as a forward-compat entry).
**Why:** The "Infusion" name is technically accurate — Infusion IS the BG keyword that gates lifegain effects. The Oracle's canonical name "Witherbloom Lifegain" was chosen to be player-facing (describing the game plan, not the keyword label). Neither name is wrong; the alias table must cover both.

---

## D11 — Grok profiler run skipped (phase closure)

**Date:** 2026-05-21
**Context:** Phase 9 Grok run was pending (D7, grok_sos_PENDING.json). Anthony's Opus 4.6 edit pass completed at 20 minutes — decisively inside the <30 min "Build with high confidence" threshold from the investigation brief §3e.
**Decision:** Grok run skipped. Per Cowork QA guidance, Grok adds marginal value at this decision threshold. Cross-validation value does not justify the manual x.com paste workflow time. Anthony approved skip.
**Why:** At 20 minutes the decision threshold (Build with high confidence) is clearly passed without Grok cross-validation. Phase 10 may still benchmark Grok against Opus during production profiler model selection.
