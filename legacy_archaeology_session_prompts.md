# Legacy Archaeology — Claude Code Session Prompts

**Companion to:** `legacy_features_archaeology_brief.md`
**Purpose:** Copy-paste-ready prompts for each of the 5 Claude Code sessions that execute the legacy-features archaeology brief.
**Pre-requisites:** Brief + this file committed to master; worktree created at `C:\dev\the-oracle-mtg-legacy-archaeology` via `git worktree add ..\the-oracle-mtg-legacy-archaeology -b legacy-features-archaeology master`.

**Important caveat:** Sessions 2-5 may need scope adjustment based on findings from earlier sessions (e.g., if Session 2 discovers all tabs broken in similar ways, Session 3's lineage work might compress). Anthony should review each subsequent prompt before kickoff and adjust if prior-session findings warrant.

**Model recommendation across all sessions:** Sonnet 4.6 with extended thinking. Opus 4.6 only for validator subagent invocation in Session 5.

---

## Session 1 — Active Layer Discovery

Scope: §3a (per-feature deep dive), §3d (role taxonomy folder), §3e (active-root miscellany). Produces Part 1 per-feature pages (excluding functional state) + Part 4 miscellany inventory.

```
Working directory: C:\dev\the-oracle-mtg-legacy-archaeology (the worktree from the legacy-features-archaeology branch, NOT the main repo at C:\dev\the-oracle-mtg). All edits land in this worktree.

Read legacy_features_archaeology_brief.md first — it is the canonical scope for this work. The full brief is in this worktree's root.

This session executes §3a (per-feature deep dive), §3d (role taxonomy folder investigation), and §3e (active-root miscellany inventory). The outputs:

1. Create legacy_features_archaeology.md in worktree root. Scaffold the §5a top-level structure with placeholder headers for all 6 parts (Executive summary, Part 1 Active Legacy Features, Part 2 Historical Evolution, Part 3 Pickled Synergy Graph Audit, Part 4 Active-root Miscellany, Part 5 Disposition Recommendations, Part 6 Open questions). Subsequent sessions will fill the other parts.

2. Populate Part 1 with full per-feature pages following the §5b template for all 6 legacy features: Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder. Each page must include: Streamlit tab name + line range in oracle_app.py, backend source files with line ranges, data dependencies (files/paths the feature reads), original purpose reconstructed from code+docstrings+UI labels (1-2 paragraphs; if intent is genuinely unrecoverable, flag explicitly — DO NOT fabricate), backend architecture (public interface, key implementation details), historical layer reference to backups/legacy/ if applicable, migration concerns (hardcoded paths, missing data files, schema drift, dependency issues), and a placeholder Functional state stub: "TBD — Session 2 §4 functional testing pending." Leave the Disposition recommendation section as a stub too: "TBD — Session 5 synthesis." Sessions 2 and 5 fill these in.

3. Populate Part 4 with active-root miscellany inventory. Cover the 10 files listed in §3e (audit_engine.py, sweep_engine.py, sweep_mutagen.py, calibrate_mutagen.py, smoke_test_engines.py, smoke_test_new_engines.py, smoke_test_tmnt_engines.py, validate_3_synergies.py, proxy_test_revival.py, mutagen_deck_builder.py, hybrid_classifier.py, llm_classifier.py) plus any additional active-root files identified during discovery that belong to the legacy layer. For each: file path, layer classification (active sealed pipeline / legacy feature / orphaned), purpose, recommended disposition (stub for Session 5 to formalize). Before recommending archive on any file, grep-check for incoming references from the active sealed pipeline (stage1_*, stage2_*, stage3_*, card_quality_scorer.py, oracle_app.py); capture findings if dependencies exist (R7 in brief §10).

4. Add §3d findings to Part 4 as a subsection: investigate the role taxonomy/ folder — confirm whether role_taxonomy.py is the active Stage 2 taxonomy or a parallel legacy version; investigate the duplicate oracle_engine_v12.py (one in role taxonomy/, one in backups/legacy/) — determine if same content or branched.

5. Create legacy_features_archaeology_decisions.md in worktree root. Even if no Anthony-via-chat decisions accumulate this session, the file should exist with an empty decisions table ready for accumulation across all 5 sessions.

Discipline reminders:
- No source code or data file modifications. Pure documentation effort.
- If file intent is genuinely unrecoverable, flag honestly. Do not fabricate purpose.
- If discovery surfaces scope-expansion candidates (previously-unknown legacy files, dependencies between active pipeline and legacy layer, etc.), stop-and-flag in legacy_features_archaeology_decisions.md and continue. Do not silently expand scope.
- DO NOT attempt to fix any code issues discovered. Document as findings.
- DO NOT invoke validator subagent yet — that's Session 5.

Stop condition: All 6 per-feature pages in Part 1 are complete (excluding functional state and disposition, which are Session 2 and Session 5 respectively). Part 4 miscellany inventory covers all 10 listed files plus role taxonomy/ subsection. legacy_features_archaeology.md exists with scaffolded top-level structure. legacy_features_archaeology_decisions.md exists.

When complete, commit work to the legacy-features-archaeology branch with a commit message summarizing what was added. Do not push yet (or push if desired; merge to master only happens after Session 5 validator passes).

Use Sonnet 4.6 with extended thinking.
```

---

## Session 2 — Functional Testing

Scope: §4 (Streamlit launch + per-tab walkthrough). Updates Part 1 per-feature pages with Functional state.

```
Working directory: C:\dev\the-oracle-mtg-legacy-archaeology. Continue from Session 1 commit.

Read legacy_features_archaeology_brief.md §4 (functional testing scope) for canonical scope.

This session executes §4 in full:

1. §4a Streamlit launch. From the worktree root, run: streamlit run oracle_app.py. Capture launch output (stdout + stderr). If launch fails (import errors, missing files, dependency issues), capture the full traceback. Do NOT attempt to fix. Document the failure mode in Part 1's introductory section.

2. §4b Per-tab functional walkthrough. For each of the 6 legacy tabs (Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder):
   - Navigate to the tab in the running Streamlit app
   - Exercise the primary user flow per §4b step 2 in the brief (per-tab canonical workflow specified there)
   - Document state: PASS / PARTIAL / BROKEN / UNREACHABLE
   - For PARTIAL or BROKEN, capture error output: full traceback, file paths in errors, missing-file errors should name the missing file
   - Update the per-feature page's "Functional state post-migration" section in legacy_features_archaeology.md with this information

3. If Streamlit cannot be launched at all (R1 in brief §10), mark all 6 tabs as UNREACHABLE in their per-feature pages and document the Streamlit-level failure in Part 1's introductory section. The code-reading discovery from Session 1 still produces useful disposition input even with UNREACHABLE state.

4. Update Migration concerns sections in each per-feature page if functional testing reveals migration issues not visible from code-reading alone (e.g., a hardcoded path that exists in code but only errored when actually exercised).

Discipline reminders:
- Diagnostic-only. DO NOT fix anything. Even one-line obvious fixes (hardcoded paths, etc.) are documented as findings, not patched.
- Hard timebox per tab: if a single tab's diagnosis exceeds ~1 hour of investigation, document state as "BROKEN, root cause not identified within timebox" and move on (R5 in brief §10).
- Capture errors with enough detail that disposition recommendations in Session 5 can cite specific failure modes.
- If anything in scope blocks (e.g., Streamlit dependency is not installed in the workspace), log to legacy_features_archaeology_decisions.md and surface to Anthony before proceeding.

Stop condition: All 6 tabs have Functional state documented (PASS / PARTIAL / BROKEN / UNREACHABLE) with error detail where applicable. Streamlit launch state documented in Part 1 intro.

Commit to the legacy-features-archaeology branch with a commit message summarizing functional findings.

Use Sonnet 4.6 with extended thinking.
```

---

## Session 3 — Historical Evolution

Scope: §3b (all four lineages + synergy_parser). Populates Part 2.

```
Working directory: C:\dev\the-oracle-mtg-legacy-archaeology. Continue from Session 2 commit.

Read legacy_features_archaeology_brief.md §3b (historical evolution) and §5c (lineage page template) for canonical scope and format.

This session executes §3b in full and populates Part 2 of legacy_features_archaeology.md:

Lineages to cover (located in backups/legacy/):

1. oracle_engine lineage: oracle_engine.py, oracle_engine_v2.py, oracle_engine_v3.py, oracle_engine_v4.py, oracle_engine_v5.py, oracle_engine_v6.py, oracle_engine_v7.py, oracle_engine_v8.py, oracle_engine_v9.py, oracle_engine_v10.py, oracle_engine_v11.py, oracle_engine_v12.py, oracle_engine_v12_final.py (13 files total)

2. sealed_optimizer lineage: sealed_optimizer.py, sealed_optimizer_v1.py, sealed_optimizer_v2.py, sealed_optimizer_v3.py, sealed_optimizer_v4.py, sealed_optimizer_v4_fixed.py, sealed_optimizer_v4_2.py (7 files total)

3. sealed_simulator lineage: sealed_simulator.py, sealed_simulator_v2.py (2 files total)

4. revival_scorer lineage: revival_scorer.py, revival_scorer_full.py, revival_scorer_v2.py (3 files total)

5. synergy_parser (standalone): synergy_parser.py (1 file)

For each lineage, produce a Part 2 subsection following the §5c template:
- Files (list with paths)
- Timeframe (approximate dates from file timestamps and any date markers in docstrings/comments)
- Terminal version (identify which file represents the "final" state)
- Timeline (per version: one paragraph covering what changed vs predecessor, what triggered the iteration, what was the lesson learned)
- Lessons identified (cross-version patterns, design pivots, abandoned branches, why the lineage ultimately stopped)
- Disposition stub (Session 5 will formalize; Session 3 can suggest preliminary)

§3b step 5 requirement: if there's evidence of abandoned/dead branches (e.g., v6 exists but v7 rebuilt from v5), document the branch honestly. Do NOT force a clean lineage if the evidence shows otherwise (R3 in brief §10).

Discipline reminders:
- Read each version's header / docstring first. If docstrings are sparse, diff key sections between adjacent versions (focus on what was added, removed, refactored).
- If intent for any version is genuinely unrecoverable, flag in Part 6 (Session 5 will consolidate Part 6, but Session 3 can append findings as discovered).
- Lessons across the lineage are valuable project memory — capture them substantively, not as one-line summaries.
- DO NOT modify any backups/legacy/ files. Read-only.

Stop condition: All 5 lineages (oracle_engine, sealed_optimizer, sealed_simulator, revival_scorer, synergy_parser) have Part 2 subsections per the §5c template. Timeline + lessons documented for each.

Commit to the legacy-features-archaeology branch.

Use Sonnet 4.6 with extended thinking.
```

---

## Session 4 — Pickled Synergy Graph Audit

Scope: §3c (engine inventory + generation analysis + canonical-vs-superseded + load testing). Populates Part 3.

```
Working directory: C:\dev\the-oracle-mtg-legacy-archaeology. Continue from Session 3 commit.

Read legacy_features_archaeology_brief.md §3c for canonical scope.

This session executes §3c in full and populates Part 3 of legacy_features_archaeology.md:

1. Engine inventory. Glob backups/synergy_graph_*.pkl and list all distinct engine names from the filename pattern synergy_graph_<engine>_<timestamp>.pkl. Expected engines (non-exhaustive — confirm via glob): tmnt_mutagen, landfall, lifegain, 1_1_counters, aristocrats, tokens, spellslinger, reanimator, blink, energy, enchantress, mill, voltron, artifacts, infect, superfriends, sos_silverquill_repartee, sos_prismari_opus, sos_witherbloom_infusion, sos_lorehold_flashback, sos_quandrix_increment, tmnt_sneak, tmnt_disappear, tmnt_alliance.

2. Generation analysis. Identify the timestamp clusters (Apr 12 2026, Apr 14 2026, Apr 16 2026, Apr 23 2026 expected). For each engine, document which generations exist for it. Note which engines first appeared in later generations (e.g., energy + enchantress in generation 3 / Apr 16; SOS-specific + TMNT-specific sub-engines in generation 4 / Apr 23).

3. Canonical-vs-superseded status per engine. The most recent generation should be canonical; older generations are superseded backups. Document this status per engine. Identify any anomalies (engine where multiple generations have the same timestamp, engine that appears only in a non-final generation, etc.).

4. Load test each canonical pickled graph. Use synergy_graph.load_graph (from the active synergy_graph.py module). Document load results: PASS (loaded successfully) / FAIL (capture error). If a load fails, capture the full error including any pickle-format or dependency-version errors (R4 in brief §10).

5. Produce Part 3 with:
   - Engine inventory table (engine name | generations present | canonical generation | load test result)
   - Generation analysis prose (when each generation occurred, what engines were added per generation, overall pattern)
   - Canonical-vs-superseded summary
   - Load-test results section with any failures characterized

Discipline reminders:
- Read-only. DO NOT modify any pickled graphs or move them.
- If load tests reveal a broken graph, do not regenerate or fix. Document the failure as a finding for Session 5 disposition recommendations.
- If glob discovery surfaces engines or generations not anticipated above, include them with notation that they were discovered during execution.
- If any pickled graph cannot be inventoried due to filename corruption or similar, flag in legacy_features_archaeology_decisions.md.

Stop condition: Part 3 contains the engine inventory table, generation analysis prose, canonical-vs-superseded summary, and load-test results for all canonical graphs.

Commit to the legacy-features-archaeology branch.

Use Sonnet 4.6 with extended thinking.
```

---

## Session 5 — Synthesis, Disposition, Validator Gate

Scope: Executive Summary + Part 5 disposition recommendations + Part 6 open questions + validator subagent invocation. Closes the archaeology effort.

```
Working directory: C:\dev\the-oracle-mtg-legacy-archaeology. Continue from Session 4 commit.

Read legacy_features_archaeology_brief.md §2 (acceptance criteria) and §8 (validator claims) for the gating contract.

This session synthesizes findings from Sessions 1-4 into the closing artifacts and runs the validator gate.

1. Executive Summary. Write the top-level executive summary section at the top of legacy_features_archaeology.md (after the title, before Part 1). Include:
   - One-paragraph summary of what exists in the legacy layer
   - Table: per-feature disposition (revive / archive / salvage-for-future) with one-line rationale
   - Headline findings (the 3-5 most important observations from the archaeology — e.g., "Streamlit launch failed at migration; all 6 tabs UNREACHABLE without path fixes" or "PPR Scanner is functionally intact and ships with substantial accompanying data; revival cost low")

2. Part 5 Disposition Recommendations. Populate with three subsections:
   - Per-feature recommendations (revive / archive / salvage-for-future) for each of the 6 legacy features, with explicit rationale citing functional state (from Session 2), design value, fit with current direction (Phase 10 per-set workflow, Mode A/B framing per SKILL.md and ideas_backlog.md), and effort-to-revive estimate (high / medium / low qualitative).
   - Per-lineage recommendations for each of the 5 lineages from Session 3 (oracle_engine, sealed_optimizer, sealed_simulator, revival_scorer, synergy_parser). Likely "archive — preserve historical" or "retain-final-only" with rationale.
   - Cross-cutting recommendations (e.g., "all _diag_pool* scripts in repo root can be archived to backups/legacy/diag_2026-05-pre-rebuild/ alongside existing archived diags," or "pickled graphs from generations 1-3 can be archived since generation 4 is canonical for all engines").

3. Part 6 Open Questions. Consolidate any items where intent could not be recovered from code alone (flagged in Sessions 1 and 3) plus any items where Anthony's input is needed before disposition can be finalized. Each item should be specific and actionable (not "this seems unclear" but "is X feature meant to do Y or Z?").

4. Back-fill per-feature page Disposition recommendations in Part 1. Each per-feature page's Disposition recommendation section (stubbed in Session 1) gets filled with the recommendation + rationale that Part 5 also references.

5. Final consistency pass on the whole legacy_features_archaeology.md document. Check that the Executive summary table matches the per-feature Disposition recommendations in Part 1 + Part 5. Cross-references between Parts work.

6. Invoke the oracle-validator subagent (Opus 4.6, read-only) with the brief's §8 validator claims as the gating contract. Use the .claude/agents/oracle-validator.md config. The validator should check Claims 1-9 from the brief §8. Capture the validator's CLAIM / EVIDENCE / VERDICT / CONFIDENCE / NOTES output and append to legacy_features_archaeology_decisions.md as the final entry.

7. If validator passes (Claims 1-9 PASS), the archaeology effort is complete. Commit final state to the legacy-features-archaeology branch with commit message indicating validator-passed status. The merge to master happens AFTER Anthony reviews — do NOT merge from Claude Code. Anthony or PowerShell handles the merge per discipline.

8. If validator returns INCONCLUSIVE or FAIL on any claim, do NOT attempt to fix without flagging. Surface the specific gap in legacy_features_archaeology_decisions.md and stop. Anthony decides whether to extend scope, accept partial inventory, or rerun specific sections.

Discipline reminders:
- Disposition recommendations should be honest, not soft. Anthony's user preferences explicitly call for "cold hard truth over optimism." If a feature should be archived because functional state is broken and revival cost exceeds value, recommend archive and say so directly.
- Effort-to-revive estimates are qualitative (high / medium / low). Do not fabricate precise time estimates.
- Cross-cutting recommendations may surface scope-expansion candidates (e.g., "this archaeology revealed that the active sealed pipeline has a bug Y" — flag, do not fix; that's a separate brief).
- Do NOT modify SKILL.md or PROJECT_STATE.md in this session. Those updates are §12 post-effort Cowork work.

Stop condition: All Part 5 + Part 6 + Executive summary content is present; Part 1 disposition stubs are back-filled; validator subagent has been invoked and its output is captured in the decisions log; commit is made; ready for Anthony to review and merge.

Use Sonnet 4.6 with extended thinking for synthesis. Opus 4.6 only for the validator subagent invocation.
```

---

## After all 5 sessions complete

1. Anthony reviews `legacy_features_archaeology.md` and validator output.
2. Anthony (or PowerShell) merges the `legacy-features-archaeology` branch to master via `--no-ff`.
3. Push to origin.
4. Cowork performs §12 post-effort actions in a separate session: update PROJECT_STATE.md, SKILL.md, ideas_backlog.md per the brief.
5. Optionally clean up the worktree: `git worktree remove ..\the-oracle-mtg-legacy-archaeology`.

---

**End of session prompts file.**
