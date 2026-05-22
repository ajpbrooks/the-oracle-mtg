# Legacy Features Archaeology Brief

**Created:** 2026-05-22
**Status:** Draft, awaiting Anthony review before kickoff
**Project type:** Discovery + documentation (NOT a calibration phase; outside the Phase N numbering arc)
**Model recommendation:** Sonnet 4.6 (extended thinking) for execution — file-reading + documentation is well within Sonnet's strengths; not reasoning-heavy. Opus 4.6 for validator subagent at completion.
**Prerequisite phases:** None blocking (parallelizable with Phase 10a engineering work; Phase 10a §5 acceptance test is calendar-blocked anyway)
**Branch:** `legacy-features-archaeology` (worktree)
**Estimated duration:** 4–5 Claude Code sessions
**New files produced:** `legacy_features_archaeology.md` (single consolidated artifact, ~1500-2000 lines anticipated)

---

## §1 Context

Before the sealed optimizer became the focus of Phases 1-10, Anthony built a cluster of prototype features for The Oracle. Cowork-side knowledge of this prior work is thin — SKILL.md "Current Architecture" describes only Stages 0-5 of the sealed pipeline; PROJECT_STATE.md doesn't acknowledge the legacy features at all. The work itself is preserved in the repo (source files + 54+ pickled synergy graphs + a deep `backups/legacy/` folder), but the design rationale, evolution history, and current functional state are undocumented.

**The six legacy features**, wired as tabs in `oracle_app.py` (Streamlit) lines 814-820:
1. Synergy Finder (`tab_synergy`)
2. Bridge Cards (`tab_bridges`)
3. PPR Scanner (`tab_ppr`)
4. Card Database (`tab_database`)
5. Cross-Engine (`tab_compare`)
6. Deck Builder (`tab_deck`)

A seventh tab (`tab_sealed`) is wired to the current Stages 0-5 sealed pipeline; that tab is not in scope for this archaeology — it represents the active focus, not the historical layer.

**Why this work matters now.** Anthony's framing (2026-05-22): "I'm really bummed that we lost any documentation, if there was any, of the other features that we had developed... I want to have as clear of a picture as possible of all the work that has been done. We've spent a lot of time recently specific to the sealed optimizer, but before committing to this as a priority, there was also many hours and costs put into the other features."

The work is therefore parallel-track to Phase 10a (which is calendar-blocked on Anthony's next non-SOS Arena sealed event for §5 acceptance). Engineering throughput available; this is what to spend it on.

**Disposition framing locked at brief commit (2026-05-22).** Anthony chose Option 2: archive + disposition recommendations. Each feature gets a recommendation (revive / archive / salvage-for-future) with rationale, but no revival commitments are made in this effort. Decisions and roadmap follow if/when Anthony chooses to act on the recommendations.

**Migration context.** The project moved from a Google Drive cloud-sync folder to `C:\dev\the-oracle-mtg` at some point (driving the "Never host the project in any cloud-sync folder" discipline rule). The legacy features were last actively developed pre-migration. Anthony believes "all the files and code should still be in the new location" but features that depended on hard-coded paths or expected-but-missing data files are likely broken post-migration. Functional testing (§4) measures this concretely.

---

## §2 Goal and acceptance criteria

**Goal.** Produce `legacy_features_archaeology.md` — a single comprehensive artifact covering (a) per-feature inventory with current functional state, (b) historical evolution of the multi-version files in `backups/legacy/`, (c) pickled synergy graph audit, (d) disposition recommendation per feature with rationale. Recoverable design memory for any future revival, vetting, or scope decision.

**Pre-committed acceptance criteria** (locked at brief creation, evaluated at validator gate):

| # | Criterion | Threshold | Rationale |
|---|---|---|---|
| A1 | Per-feature inventory completeness | All 6 legacy features have full per-feature pages following the §5 template | Anthony's "full picture" requirement |
| A2 | Functional testing coverage | All 6 tabs have documented state (PASS / BROKEN / PARTIAL / UNREACHABLE) with diagnostic detail | Required for disposition recommendations to be grounded |
| A3 | Historical evolution coverage | All multi-version files in `backups/legacy/` have timeline entries: `oracle_engine_v1` through `v12_final` (13 files), `sealed_optimizer_v1` through `v4_2` (6 files), `revival_scorer` lineage (3 files), `sealed_simulator` lineage (2 files), `oracle_engine_v12_final` and others | Historical reconstruction is core to "many hours and costs put into the other features" framing |
| A4 | Pickled graph audit | All ~54 pickled synergy graphs in `backups/` are inventoried; 4 generations (Apr 12, 14, 16, 23) characterized; canonical-vs-superseded status assigned per engine | Substantial preserved artifact volume warrants explicit audit |
| A5 | Disposition recommendations | Every feature has a disposition recommendation (revive / archive / salvage-for-future) + explicit rationale citing functional state and design value | Option 2 framing's defining deliverable |
| A6 | Audit-trail integrity | No existing code modified; no `backups/` files deleted or moved; archaeology is purely additive | This is a documentation effort; modification scope creep is a discipline violation |

**Pass condition.** All six criteria met → archaeology effort closes → file merges to master → PROJECT_STATE.md and SKILL.md updates follow (§12).

**Fail condition.** Any criterion fails → Claude Code stops, surfaces gap, Anthony decides whether to extend scope or accept partial inventory. No corrective-iteration cap because this isn't an empirical-test effort; gaps are addressable by additional discovery, not by re-running.

---

## §3 Discovery scope

§3 is the bulk of the work. Investigation-first discipline applies: discovery before disposition.

### §3a — Per-feature deep dive

For each of the 6 legacy features, Claude Code performs the following discovery:

1. **Identify backend source files.** Start from the Streamlit tab definition in `oracle_app.py`, trace imports, identify the source-of-truth module(s) for that feature. Note line ranges where the tab implementation lives.
2. **Read the module(s) in full.** Capture: docstrings, public functions, expected inputs, returned outputs, data file dependencies, any version markers in comments.
3. **Trace data dependencies.** What CSV / pickled / JSON files does the feature read from? Where are those files expected to live? Are they currently present?
4. **Reconstruct original purpose.** From code structure + docstrings + Streamlit UI labels + any comments, write a 1-2 paragraph "what this feature was supposed to do" description. If intent is genuinely unrecoverable from code alone, flag honestly — do not fabricate.
5. **Map historical layer.** Reference back to `backups/legacy/` files that appear related — does the feature have a clear predecessor (e.g., PPR Scanner derives from which earlier oracle_engine version)?

### §3b — Historical evolution of `backups/legacy/`

The `backups/legacy/` folder is the deepest historical layer. Per the file Glob:

- `oracle_engine.py`, `oracle_engine_v2.py` ... `oracle_engine_v11.py`, `oracle_engine_v12.py`, `oracle_engine_v12_final.py` (13 files)
- `sealed_optimizer.py`, `sealed_optimizer_v1.py` ... `sealed_optimizer_v4.py`, `sealed_optimizer_v4_fixed.py`, `sealed_optimizer_v4_2.py` (7 files)
- `sealed_simulator.py`, `sealed_simulator_v2.py` (2 files)
- `revival_scorer.py`, `revival_scorer_full.py`, `revival_scorer_v2.py` (3 files)
- `synergy_parser.py` (1 file)

For each lineage:

1. **Read each version's header / docstring** to identify what changed vs. predecessor.
2. **Diff key sections between adjacent versions** if docstrings are sparse — focus on what was added, removed, refactored.
3. **Reconstruct the lineage as a timeline**: which version came when, what triggered the next iteration, what was the "lesson learned" that motivated the next version.
4. **Identify the final state** — `oracle_engine_v12_final.py` is presumably the terminal version of that lineage before sealed_optimizer became the focus. `sealed_optimizer_v4_2.py` is presumably the terminal of that lineage. Confirm and document.
5. **Surface dead branches** — if there's evidence of an iteration that was abandoned (e.g., `oracle_engine_v6` exists but `v7` rebuilt from `v5`), document the branch honestly.

### §3c — Pickled synergy graphs audit

`backups/` contains ~54+ pickled synergy graphs with file naming convention `synergy_graph_<engine>_<timestamp>.pkl`. Four generations identified by timestamp clusters: Apr 12, Apr 14, Apr 16, Apr 23 2026.

1. **Inventory per engine.** List all 14+ archetype engines covered: tmnt_mutagen, landfall, lifegain, 1_1_counters, aristocrats, tokens, spellslinger, reanimator, blink, energy, enchantress, mill, voltron, artifacts, infect, superfriends, and the SOS-specific + TMNT-specific variants.
2. **Generation analysis per engine.** Which engines have all 4 generations? Which appeared first in generation 2 (likely the energy + enchantress which appeared in Apr 16)? Which appeared first in generation 4 (SOS-specific + TMNT sub-engines which appeared in Apr 23)?
3. **Canonical-vs-superseded status.** For each engine, which generation is the canonical / most recent? Are older generations safe to archive (move to `backups/archived/` or similar) without losing information?
4. **Load-test attempt.** For each canonical pickled graph, attempt to load it via the current `synergy_graph.load_graph` function. Document load successes and failures. If a graph won't load, capture the error.

### §3d — `role taxonomy/` folder investigation

The repo has a `role taxonomy/` subfolder containing `role_taxonomy.py` AND `oracle_engine_v12.py`. The duplicate `oracle_engine_v12.py` (one in `role taxonomy/`, one in `backups/legacy/`) is interesting — same filename, presumably same lineage. Determine: is this an active version that should be loaded, or a duplicate that should be deduped?

`role_taxonomy.py` is referenced from `oracle_app.py` (current sealed pipeline). Confirm whether this is the active Stage 2 archetype taxonomy or a parallel legacy version.

### §3e — Active-root miscellany inventory

Beyond the 6 legacy features, the repo root has files that may belong to the legacy layer rather than the active sealed pipeline:

- `audit_engine.py` — purpose unclear from name alone
- `sweep_engine.py`, `sweep_mutagen.py` — engine sweep tooling for the legacy PPR Scanner data?
- `calibrate_mutagen.py` — Mutagen-specific calibration
- `smoke_test_engines.py`, `smoke_test_new_engines.py`, `smoke_test_tmnt_engines.py` — test files for which engines?
- `validate_3_synergies.py` — likely legacy synergy validation
- `proxy_test_revival.py` — relates to `revival_scorer` lineage in `backups/legacy/`?
- `mutagen_deck_builder.py` — confirmed Deck Builder backend (per oracle_app.py imports)
- `hybrid_classifier.py`, `llm_classifier.py` — currently presumed Stage 1 classifier infrastructure; confirm whether they're the active hybrid (per `card_quality_scorer.py`) or legacy

For each of these "miscellany" files: identify which layer they belong to (active sealed pipeline / legacy feature / orphaned). Surface candidates for archive.

---

## §4 Functional testing scope

### §4a — Streamlit launch

1. From the worktree, launch the app: `streamlit run oracle_app.py`.
2. Capture launch output (stdout + stderr).
3. If launch fails (import errors, missing files, dependency issues), capture full traceback and stop — document the failure mode, do not attempt to fix.
4. If launch succeeds, note the local URL (e.g., `http://localhost:8501`) and screenshot the initial app state if practical.

### §4b — Per-tab functional walkthrough

For each of the 6 legacy tabs (Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder):

1. **Navigate to the tab.** Document what the tab displays on initial load.
2. **Exercise the primary user flow.** For each tab, attempt the canonical workflow:
   - Synergy Finder: select an engine, search for a card, view synergy partners
   - Bridge Cards: select two roles, request bridges
   - PPR Scanner: select Budget Gems view, observe results
   - Card Database: apply at least one filter (format, color, CMC, rarity)
   - Cross-Engine: select two engines, request comparison
   - Deck Builder: add cards to deck list, export
3. **Document state.** Per tab:
   - **PASS** — tab loads, primary flow produces expected output, no errors
   - **PARTIAL** — tab loads but some functions error or produce empty/invalid output
   - **BROKEN** — tab errors on load or on first interaction
   - **UNREACHABLE** — tab cannot be tested due to Streamlit-level launch failure
4. **Capture error output** for any PARTIAL / BROKEN tab. Full traceback, file paths in errors, missing-file errors should explicitly name the missing file.

### §4c — Diagnostic-only discipline

**Do not fix.** This is the discipline gate: if a hardcoded path needs updating to revive a feature, the brief surfaces that as a finding, not as a fix. Reviving features is out of scope per §9. Even one-line obvious fixes (e.g., `Path("./data.csv")` should be `Path(__file__).parent / "data.csv"`) should be documented as a finding and recommendation, not patched.

---

## §5 Synthesis and deliverable structure

The output of §3 + §4 is consolidated into `legacy_features_archaeology.md` with this structure:

### §5a — Top-level structure

```
# Legacy Features Archaeology

## Executive summary
  - One-paragraph summary of what exists
  - Table: per-feature disposition (revive / archive / salvage-for-future) + one-line rationale
  - Headline findings

## Part 1: Active Legacy Features (the 6 tabs)
  ### Synergy Finder
  ### Bridge Cards
  ### PPR Scanner
  ### Card Database
  ### Cross-Engine
  ### Deck Builder

## Part 2: Historical Evolution
  ### oracle_engine lineage (v1 → v12_final)
  ### sealed_optimizer lineage (v1 → v4_2)
  ### sealed_simulator lineage
  ### revival_scorer lineage
  ### synergy_parser (standalone)

## Part 3: Pickled Synergy Graph Audit
  ### Engine inventory
  ### Generation analysis
  ### Canonical-vs-superseded per engine
  ### Load-test results

## Part 4: Active-root Miscellany
  ### File-by-file disposition

## Part 5: Disposition Recommendations
  ### Per-feature
  ### Per-lineage
  ### Cross-cutting (e.g., "all _diag_pool* legacy scripts can be retired")

## Part 6: Open questions surfaced during archaeology
  ### Items where intent could not be recovered
  ### Items where Anthony's input is needed
```

### §5b — Per-feature page template (used in Part 1)

```
### [Feature name]

**Streamlit tab:** [tab name + line range in oracle_app.py]
**Backend source files:** [list with line ranges]
**Data dependencies:** [files / paths the feature reads]

#### Original purpose
[1-2 paragraphs reconstructed from code + docstrings + UI labels. If unrecoverable, state explicitly.]

#### Backend architecture
[Public interface — functions, classes, expected inputs / outputs. Key implementation details.]

#### Historical layer
[Predecessor versions in backups/legacy/ if any. Approximate development timeframe.]

#### Functional state post-migration (2026-05-22)
**Status:** [PASS / PARTIAL / BROKEN / UNREACHABLE]
**Detail:** [What works, what doesn't, error output if applicable]

#### Migration concerns
[Hardcoded paths, missing data files, schema drift, dependency issues, etc. Listed as findings, not fixed.]

#### Disposition recommendation
**Recommendation:** [revive / archive / salvage-for-future]
**Rationale:** [Why this recommendation. Cite functional state, design value, fit with current direction (Phase 10 per-set workflow, Mode A/B framing, etc.), and effort-to-revive estimate.]
```

### §5c — Lineage page template (used in Part 2)

```
### [Lineage name] (v[N] → v[final])

**Files:** [list]
**Timeframe:** [approximate dates from file timestamps / docstrings]
**Terminal version:** [which file represents the "final" state of this lineage]

#### Timeline
[Per version, one paragraph: what changed vs predecessor, what triggered the iteration, what was the lesson]

#### Lessons identified
[Cross-version patterns, design pivots, abandoned branches, why the lineage ultimately stopped]

#### Disposition
**Recommendation:** [archive (preserve as historical) / retain-final-only (keep terminal version, archive intermediates) / fully archive]
**Rationale:** [reasoning]
```

---

## §6 Files touched / produced

**New files (in worktree, merge to master at completion):**

- `legacy_features_archaeology.md` — the single comprehensive artifact (~1500-2000 lines anticipated)
- `legacy_features_archaeology_decisions.md` — Anthony-via-chat decisions during execution (similar to `phase_N_decisions.md` pattern from prior phases)
- (Optional) `legacy_screenshots/` — screenshots of Streamlit tab states if practical; not required for acceptance

**Modified files:**

**None.** No existing source code or data files are modified. No `backups/` contents are moved or deleted. This is a pure-additive documentation effort.

**Files post-merge (Cowork edits in a follow-up session, NOT part of this brief):**

- `PROJECT_STATE.md` — recent decisions, parked items updated to acknowledge legacy layer
- `SKILL.md` — Current Architecture section updated to acknowledge legacy features (likely a short subsection: "Legacy prototype layer — see legacy_features_archaeology.md")

---

## §7 Decision log (locked at brief creation, 2026-05-22)

Decisions made between Anthony and Cowork (Chat-role) during brief drafting:

- **Disposition framing: Option 2 — archive + disposition recommendations.** Recommendations included per-feature; no revival commitments locked. Roadmap follows if/when Anthony chooses to act.
- **Execution surface: Claude Code.** Per AI Tool Governance, Code handles execution including running Streamlit + reading files. Cowork drafts and reviews.
- **Depth: Deep historical reconstruction.** All 12+ oracle_engine versions, all 4+ sealed_optimizer versions, all 54+ pickled graphs included. Anthony's explicit choice over Light or Medium options.
- **Functional testing: in scope, diagnostic-only.** Each tab tested; nothing fixed.
- **Out of scope: Reviving features, modifying existing code, updating SKILL/PROJECT_STATE during this effort.** Post-effort updates are Cowork follow-up work.
- **Parallel to Phase 10a.** This effort does not block Phase 10a engineering work; Phase 10a's calendar dependency on Anthony's non-SOS Arena sealed event makes parallel-track work attractive.

---

## §8 Validator claims (specific, bounded)

Invoke `oracle-validator` subagent (Opus 4.6, read-only) at completion of §5 synthesis.

**Claim 1 (REQUIRED).** `legacy_features_archaeology.md` exists in worktree root. Top-level structure matches §5a (Executive summary + 6 parts).

**Claim 2 (REQUIRED).** Per-feature pages in Part 1 exist for all 6 features (Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine, Deck Builder). Each page contains every required section from the §5b template (Streamlit tab reference, backend sources, original purpose, backend architecture, historical layer, functional state, migration concerns, disposition recommendation + rationale).

**Claim 3 (REQUIRED).** Functional state for each feature is one of: PASS / PARTIAL / BROKEN / UNREACHABLE. PARTIAL and BROKEN states include error output (traceback or specific error description); UNREACHABLE includes the Streamlit launch failure detail.

**Claim 4 (REQUIRED).** Part 2 historical evolution covers: all 13 `oracle_engine*` files (`oracle_engine.py` through `oracle_engine_v12_final.py`), all 7 `sealed_optimizer*` files, both `sealed_simulator*` files, all 3 `revival_scorer*` files, and `synergy_parser.py`. Each lineage has a timeline and lessons section per §5c template.

**Claim 5 (REQUIRED).** Part 3 pickled graph audit covers all engines represented in `backups/synergy_graph_*.pkl` files. Each engine has a generation breakdown (which timestamps cover which engine) and a canonical-vs-superseded status. Load-test results documented per canonical pickled graph.

**Claim 6 (REQUIRED).** Part 4 miscellany inventory covers the files listed in §3e (audit_engine.py, sweep_engine.py, sweep_mutagen.py, calibrate_mutagen.py, smoke_test_*, validate_3_synergies.py, proxy_test_revival.py, mutagen_deck_builder.py, hybrid_classifier.py, llm_classifier.py) plus any additional active-root files Claude Code identifies as belonging to the legacy layer.

**Claim 7 (REQUIRED).** Part 5 disposition recommendations exist for every feature in Part 1 + every lineage in Part 2 + a cross-cutting section. Each recommendation has explicit rationale.

**Claim 8 (REQUIRED, expected trivial).** No source code files outside the worktree's documentation artifacts were modified. No files in `backups/` were moved, renamed, or deleted. Verified via `git status` showing only additions.

**Claim 9 (REQUIRED).** Part 6 open-questions section exists; lists items where intent could not be recovered or where Anthony's input is needed.

**Phase passes if Claims 1-9 PASS.**

If any claim is INCONCLUSIVE or FAIL, surface in `legacy_features_archaeology_decisions.md` with the specific gap; Anthony decides whether to extend scope or accept partial inventory.

---

## §9 Out of scope

Explicit non-goals for this brief:

- **Reviving any feature.** Functional state is documented; recommendations are made; revival decisions and effort estimates are inputs to a future decision, not part of this work.
- **Modifying any existing code.** Even obvious one-line fixes (hardcoded paths, etc.) are documented as findings, not patched.
- **Modifying `backups/` contents.** No moves, renames, or deletes; preservation is the discipline.
- **Updating SKILL.md or PROJECT_STATE.md.** These follow as Cowork work after the archaeology merges. Inside this brief, they stay untouched.
- **Designing Mode A/B UI revival paths.** Mode A/B design is separately parked; this archaeology informs that future design work but doesn't pre-empt it.
- **Phase 10a engineering work.** Parallel; don't conflate.
- **Stage 2 Silverquill over-firing fix, `role_coverage_bonus`, or any other queued calibration work.** Not in scope.
- **Updating the active sealed pipeline (Stages 0-5) in any way.** Legacy features only.

If Claude Code finds an obvious bug or coverage gap in the active sealed pipeline during archaeology, flag-and-stop per discipline — write the finding into `legacy_features_archaeology_decisions.md` and continue archaeology. Do not fix.

---

## §10 Risks

**R1. Streamlit may not launch at all post-migration.** If `streamlit run oracle_app.py` fails on the worktree, §4 functional testing is degraded to "all 6 tabs UNREACHABLE." Mitigation: even with UNREACHABLE state, code-reading in §3a still produces a useful disposition recommendation. Document the launch failure as a high-priority finding.

**R2. Intent for some legacy code may be genuinely unrecoverable.** Pre-migration design discussions happened in Cowork sessions that aren't in the repo. Some features may have purpose that no surviving artifact captures. Mitigation: §3a step 4 explicitly allows "intent unclear" as an honest finding; Claude Code is instructed not to fabricate. Surface these in Part 6 open questions.

**R3. Multi-version lineages may have undocumented branching.** `oracle_engine_v6.py` might not be a direct ancestor of `v7.py`; there may have been parallel iterations or experimental branches. Mitigation: §3b step 5 explicitly requires documenting branches honestly rather than forcing a clean lineage.

**R4. Pickled graphs may not load post-migration.** Pickle format depends on Python version and library versions; if dependencies have shifted, graphs may fail to unpickle. Mitigation: §3c step 4 captures load-test results; failure is itself a finding, not a blocker.

**R5. Scope balloons beyond 4-5 sessions.** If functional testing surfaces extensive cascading errors (e.g., every tab broken in a different way, each requiring deep diagnosis), §4 alone could expand significantly. Mitigation: hard timebox per tab — if a tab's diagnosis exceeds 1 hour of Claude Code time, document state as "BROKEN, root cause not identified within timebox" and move on.

**R6. Disposition recommendations may surface as politically loaded.** Recommending "archive" on a feature Anthony invested significant work in is the kind of recommendation that benefits from cold-hard-truth framing. Mitigation: recommendations cite functional state + design value + fit-with-current-direction explicitly, so the rationale is auditable. Anthony tiebreaks per Rule 4 if a recommendation conflicts with his judgment.

**R7. Active-root miscellany may have hidden current-pipeline dependencies.** A file Claude Code suspects is legacy may actually be referenced by `oracle_app.py` or one of the Stage 0-5 modules. Mitigation: before recommending archive on any miscellany file, grep-check for incoming references from active code; capture findings if dependencies exist.

**R8. Documentation file size and skimmability.** A single ~1500-2000 line file may be hard to navigate. Mitigation: §5a structure includes a clear top-level outline; per-feature pages follow consistent templates; executive summary table provides skim-level entry point.

---

## §11 Worktree / merge workflow

- Worktree created from PowerShell (not Cowork): `git worktree add ..\the-oracle-mtg-legacy-archaeology -b legacy-features-archaeology master`
- All archaeology work in the worktree.
- **Direct Claude Code to the worktree path explicitly** in the kickoff prompt (Phase 8/9/10a lesson).
- Commits may land directly on `legacy-features-archaeology` branch (Phase 9 pattern).
- Validator subagent invoked at completion of §5 (one gate, not per-section). Use `.claude/agents/oracle-validator.md` config; Opus 4.6.
- Merge to master via `--no-ff` after Claims 1-9 PASS.
- Push to origin after merge.
- **Never run git from Cowork.** Cowork edits files; Claude Code or Anthony (PowerShell) commits.
- Worktree cleanup deferred to convenience (`git worktree remove`).

---

## §12 Post-effort actions (Cowork follow-up, not in scope of this brief)

After the archaeology merges, Cowork performs follow-up housekeeping in a separate session:

1. **Update `PROJECT_STATE.md`:**
   - Recent decisions: add archaeology merge with disposition table summary
   - Parked / not blocking: add the disposition decisions per feature (archive items go to "Parked," salvage-for-future items get specific parking, revive items go to "Open strategic questions")
2. **Update `SKILL.md`:**
   - Current Architecture section: add a brief subsection acknowledging the legacy prototype layer, pointing to `legacy_features_archaeology.md`
   - Held items: update to reflect anything moved to archive vs. still held
3. **Update `ideas_backlog.md`:**
   - "PPR scanner" open question (Product positioning entry) — close as resolved with pointer to archaeology
   - Any new ideas surfaced during archaeology execution that didn't exist as backlog items yet
4. **Loop in friend-group review (informal):** Share the executive summary + disposition table for second-opinion review. Not gating; project-wide review board engagement per PROJECT_STATE.md framing.
5. **Decide on actually acting on revive / salvage recommendations.** Each feature recommended for revive or salvage-for-future is a candidate for a future brief; that's a separate strategic-priority discussion, not an outcome of this archaeology.

---

**End of brief.**
