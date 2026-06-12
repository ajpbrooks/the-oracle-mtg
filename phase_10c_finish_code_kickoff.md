# Phase 10c — Finish + Pre-Marvel Hardening: Claude Code Kickoff

**Cowork → Code handoff (2026-06-12).** The "finish-up" kickoff covering the three remaining Code-owned items before the Marvel (`msh`) release on 2026-06-26: land Change 2b, the D10c-4 cache fix, and the runbook dry-run. Companion to the original `phase_10c_classifier_redesign_code_kickoff.md` (which covered the initial three changes + first live run). Authoritative spec: `phase_10c_classifier_instrumentation_redesign_brief.md` (§4 Change 2b, §5 gate) + `phase_10c_decisions.md` (D10c-3, D10c-4).

---

Master now has the finalized 10c brief (with **Change 2b** + the **§5.2 re-spec**), decisions **D10c-1..4**, the new-set onboarding runbook, and a rewritten README. Continue on branch `phase-10c-classifier-redesign`. **Model:** Sonnet 4.6 for edits; **Opus 4.6** for the profiler run (Sonnet timed out at 220 cards, D9).

**Step 0 — Sync.** Merge current `master` into the branch so you implement against the committed finalized brief, not an earlier copy. Confirm the brief shows Change 2b and the re-spec'd §5.2 before starting.

**Step 1 — Change 2b** (brief §4): the Step-1 define-vs-ride disambiguation for set-signature mechanics — dedicated value engine → `synergy-payoff`; pure combat-tempo → `aggro`; value-grind/incidental rider → `midrange`; worked contrast UB *defines* → synergy-payoff, WB *rides* → aggro, **BG Disappear Midrange stays `midrange`**. Prompt clarity only. **Do NOT** add Trigger-7-to-medium or a mechanic-density prior (rejected, D10c-3); **do NOT** expand the taxonomy.

**Step 2 — Cache fix (D10c-4):** content-hash the profiler cache key so in-place prompt edits auto-invalidate (the version-string trap). Fold into this branch; **if it's larger/riskier than a small change, flag and split it to an immediate follow-up** — but either way use `--force-refresh` on the re-run.

**Step 3 — Re-run TMNT, by following `NEW_SET_ONBOARDING_RUNBOOK.md`** (steps 2–7; data already staged, skip the refresh). This doubles as the **runbook dry-run** — log any step that's unclear, wrong, or missing so we fix the procedure before the real `msh` (Marvel) onboarding on June 26. Force-add the artifacts (output JSON + `*_screened.json` + `run_audit.log`).

**Step 4 — Re-spec the `validate_acceptance` manifest for §5.2:** `archetype_type` matches the locked labels in `phase_10c_tmnt_type_labeling_sheet.md` for **≥9/10**, improving on the 8/10 baseline, **no regression on a previously-correct archetype** (esp. **BG = `midrange`**). §5.1 (10/10 structured visibility) and §5.3 (committed artifacts) stand. Novel branch is **not** asserted on TMNT (its test is Marvel).

**Step 5 — Gate:** `python -m profiler.validate_acceptance --committed <branch-ref>` → then invoke the **oracle-validator** subagent to read the per-criterion table from the committed artifacts.

**Step 6 — REPORT BACK; do NOT merge yet.** Provide: the Change 2b diff, the cache-fix disposition (folded vs split), the committed re-run path, the runbook-friction notes, and the gate + oracle-validator results. **Cowork independently verifies the committed re-run before the `--no-ff` merge** — that's the phase norm (don't self-certify the merge; the Phase 10a A6 lesson).

**Stop-and-report triggers:** a previously-correct archetype flips (real regression vs LLM noise — adjudicate, don't auto-merge); the cache fix balloons; the re-run trips the adjacent-ratio headroom (carry-forward #3); `ANTHROPIC_API_KEY` or `oracle_cards.json` missing (stop — do not hand-author priors). **Scope discipline:** implement exactly Change 2b + the cache fix + the re-run + the manifest re-spec; flag anything else rather than improvising.
