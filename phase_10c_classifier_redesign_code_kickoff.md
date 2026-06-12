# Phase 10c — Claude Code Kickoff: Classifier Instrumentation Redesign

**Cowork → Code handoff (2026-06-12).** Paste the block below into Claude Code (Windows, repo + git access). Authoritative spec: `phase_10c_classifier_instrumentation_redesign_brief.md`. Decisions locked: D10c-1, D10c-2.

---

You are implementing the Phase 10c archetype-type classifier instrumentation redesign. The full spec is `phase_10c_classifier_instrumentation_redesign_brief.md` in the repo root — read it first, then read decision entries D10c-1 and D10c-2 in `phase_10c_decisions.md`. This is a profiler **prompt + output-schema** change plus one validating live run. It does NOT touch Stage 1/2/3 LP code.

**Model:** do the code edits on Sonnet 4.6 extended thinking; run the profiler itself on Opus 4.6 (Sonnet timed out on full-set profiling, D9).

**Step 0 — Pre-start verification (stop if any fails).**
```
git -C C:\dev\the-oracle-mtg log --oneline --merges -4      # expect 9869284 (10b-B), 3e32e20 (10b-A)
git -C C:\dev\the-oracle-mtg status                          # expect clean
python -m profiler.validate_acceptance --committed HEAD      # expect OVERALL: PASS
```
If the merges aren't present, the tree isn't clean, or the gate doesn't PASS, STOP and report — do not start 10c on an unverified base.

**Step 1 — Worktree.** Work in an explicit worktree, not an internal one:
```
git -C C:\dev\the-oracle-mtg worktree add ..\the-oracle-mtg-phase-10c-classifier -b phase-10c-classifier-redesign
```
Do all implementation on branch `phase-10c-classifier-redesign`.

**Step 2 — §3 investigation first (observation before edits).** Per brief §3: open the two committed profiler outputs (`phase_10a_profiler_outputs/sos_*172748Z.json`, `tmt_*181351Z.json`) and confirm at HEAD that (i) no archetype object carries `archetype_type`; (ii) the type appears only in `low_confidence_flags` prose on ceiling-movement; (iii) WB Ninja Sneak shows `removal_density 4.5`, `confidence: high`, no type, no flag. Write the confirmation + the change-site map to `phase_10c_classifier_redesign_findings.md`, each claim citing the committed JSON it was read from. If the artifacts don't match the D4 baseline (2/15 visible), STOP and report.

**Step 3 — Implement the three changes (brief §4). Exactly these — do not expand the taxonomy.**
1. **Structured fields.** Add `archetype_type` (enum `["synergy-payoff","spell-velocity","aggro","control","midrange","combo","novel"]`) and `type_confidence` (enum `["high","medium","low"]`) to the archetype object in `profiler/schema/profiler_output_v1.json`, and add BOTH to that object's `required` array. Mirror the enforcement in `profiler/validate.py`'s fallback structural check (the no-jsonschema path, ~lines 83–85). Update the prompt's assignment list + per-archetype emission spec and all three Worked Examples to emit both fields (Witherbloom → `synergy-payoff` / `high`). Align the Step-1 ceiling-table label "Lifegain / synergy-payoff" to the `synergy-payoff` token (ceiling + anchors unchanged).
2. **Novel branch (W1).** In prompt Step 1 (`profiler/prompts/profiler_prompt_v4.md`, after line 187): add the explicit branch — fits none of the six anchors (or only weakly/ambiguously) → `archetype_type: "novel"`, `type_confidence: "low"`, do not force-fit. Add a `novel` row to the type→ceiling table: **no type-ceiling applied** — use color-prior-with-signals as-is, emit the forced flag. (No conservative cap — D10c-2.)
3. **Decouple the flag (W2).** Add Trigger 7 to the Low-confidence-flags section (~line 236): if `archetype_type == "novel"` OR `type_confidence == "low"`, emit a forced flag **independent of ceiling-movement**. Keep the existing ceiling-movement build-priority flag (Trigger 6) as a separate secondary signal.

**Step 4 — Paired live validation run (TMNT re-run).** This is required, not optional — it is both the §5.2 regression test and the closure of carry-forward #1 (v4 `directional_priors` emission has never run live).
- Requires `ANTHROPIC_API_KEY` set and `oracle_cards.json` present. **If either is missing, STOP and flag — do NOT hand-author priors** (that leaves carry-forward #1 open and the gate un-exercised).
- Run the redesigned v4 profiler over the TMNT card set. Force-add the artifacts per the standing requirement (carry-forward #2): the output JSON, the `*_screened.json`, and `run_audit.log`, all under gitignored `phase_*_profiler_outputs/`:
```
git add -f phase_10a_profiler_outputs/<tmnt_rerun>*.json phase_10a_profiler_outputs/<tmnt_rerun>*_screened.json phase_10a_profiler_outputs/<...>run_audit.log
```

**Step 5 — Validator gate (brief §5; verify COMMITTED artifacts).** Extend `profiler/validate_acceptance.py`'s manifest with these criteria, then prove them on the committed re-run:
1. **Structured-field completeness** — every archetype object carries `archetype_type` ∈ enum AND `type_confidence` ∈ {high,medium,low}. Target N/N (e.g. 10/10 on TMNT). One missing field = FAIL.
2. **WB Ninja Sneak silent path closed** — its entry emits a structured type (`novel`, or another anchor at `type_confidence: low`) AND a Trigger-7 forced flag. Assert the old path (`confidence: high`, no type, no flag) cannot occur.
3. **Artifact discipline** — `run_audit.log` + `*_screened.json` committed (force-added), readable via `--committed <ref>`.
Run `python -m profiler.validate_acceptance --committed <branch-ref>` → OVERALL: PASS. Then invoke the **oracle-validator** subagent to independently confirm the per-criterion table from the committed artifacts — do not self-certify PASS (Phase 10a A6 lesson).

**Step 6 — Report back, do not merge yet.** Report: the §3 findings file, the diff summary, the live-run output path, and the `validate_acceptance` + oracle-validator results. Cowork verifies independently before the `--no-ff` merge.

**Scope discipline:** implement exactly the three changes + the run + the gate. If you hit a defect, mis-spec, or adjacent issue (e.g. the schema version needs a bump, an existing test breaks, the live run trips the adjacent-ratio headroom flag at 9.0 → carry-forward #3), STOP and flag it — do not improvise on scope. Resist adding a 7th "Ninja Sneak" category; the novel branch is the generalization mechanism by design.
