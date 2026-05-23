# Legacy Features Archaeology — Decision Log

**Created:** 2026-05-22 (Session 1)
**Pattern:** Same as `phase_N_decisions.md` from prior phases.
**Purpose:** Track Anthony-via-chat decisions and scope-expansion flags surfaced during the 5-session archaeology effort.

---

## Decisions Table

Decisions locked at brief creation are documented in `legacy_features_archaeology_brief.md §7`. This file tracks decisions made **during execution** — changes, clarifications, and judgment calls that arose from what the code actually revealed.

| # | Session | Date | Decision | Made by | Notes |
|---|---|---|---|---|---|
| D1 | Session 2 | 2026-05-22 | Streamlit launched on port 8502 (8501 occupied by existing process) | Claude Code | Functional testing completed successfully on 8502. No scope impact. |
| D2 | Session 2 | 2026-05-22 | All 6 tabs classified as PARTIAL except Deck Builder (PASS). No BROKEN or UNREACHABLE states. | Claude Code | Shared infrastructure intact; all PARTIAL states are data-availability failures (gitignored runtime artifacts), not code failures. |
| D3 | Session 2 | 2026-05-22 | R7 shared-infrastructure risk confirmed NOT materialized. `data_manager.py → sweep_engine.py` import chain intact. | Claude Code | Streamlit launched without errors; active pipeline unaffected by legacy data absence. |

---

## Scope Expansion Flags

Items surfaced during discovery that were not in the original §3e scope list. Per brief discipline: flag and continue; do not silently expand scope.

### SEF-1: `smoke_test_sos_engines.py` not in §3e list

**Flagged:** Session 1, 2026-05-22
**File:** `smoke_test_sos_engines.py`
**Finding:** During active-root inventory (§3e), `smoke_test_sos_engines.py` was discovered in the repo root. It tests the 5 SOS (Secrets of Strixhaven) set-specific engines — analogous to `smoke_test_tmnt_engines.py` and `smoke_test_new_engines.py`. The brief's §3e list does not mention this file.

**Layer assessment:** Active QA tooling for SOS engines. Not legacy. Added to Part 4 miscellany inventory as an unlisted discovery.

**Anthony decision needed?** No — the file has been inventoried above in Part 4 with a "Retain" disposition stub. No action needed unless Anthony wants it formally added to the §3e scope list before Session 5 validator runs.

---

## Migration Findings Surfaced by Functional Testing (Session 2)

These findings were not visible from code-reading alone — only surfaced during live Streamlit exercise.

### MF-1: `use_container_width` deprecation — future-breaking risk

**Surfaced:** Session 2, 2026-05-22
**Streamlit stderr:**
```
Please replace `use_container_width` with `width`.
`use_container_width` will be removed after 2025-12-31.
For `use_container_width=True`, use `width='stretch'`.
```
**Impact:** Multiple `use_container_width=True` calls in oracle_app.py (at least 2, for chart/table rendering). As of Streamlit 1.56.0, these still work despite the deadline having passed. If Streamlit is upgraded, these will break. Documented as Migration concern in Part 1 (Deck Builder, but applies app-wide).

**Anthony decision needed?** No — document-only finding, no code change scope.

---

### MF-2: "all 9 archetypes" stale string in Cross-Engine tab

**Surfaced:** Session 2, 2026-05-22
**Location:** oracle_app.py line 1379 (Cross-Engine description text)
**Finding:** The description text says "all 9 archetypes at once" but `ALL_ENGINES` in root `role_taxonomy.py` has 14+ engines. This string predates the multi-engine expansion and is now stale.
**Impact:** Documentation/UX mismatch only. Cross-Engine iterates ALL actual engines regardless of this string.

**Anthony decision needed?** No — documented as Migration concern. Session 5 disposition can note as a "quick fix if revived."

---

## Active Pipeline Dependency Findings (R7)

Per brief §10 Risk R7: "Before recommending archive on any miscellany file, grep-check for incoming references from active code."

Grep results for `import` references from `oracle_app.py`, `data_manager.py`, `stage*.py`, `card_quality_scorer.py`:

| File | Referenced by active pipeline? | Reference detail |
|---|---|---|
| `audit_engine.py` | No | Not imported by oracle_app.py, data_manager.py, stage*.py |
| `sweep_engine.py` | **YES** | `data_manager.py` line 263: `import sweep_engine as _se` — core sweep pathway |
| `sweep_mutagen.py` | No | Not imported by oracle_app.py, data_manager.py, stage*.py |
| `calibrate_mutagen.py` | No | Not imported by oracle_app.py, data_manager.py, stage*.py |
| `smoke_test_engines.py` | No | Standalone tool |
| `smoke_test_new_engines.py` | No | Standalone tool |
| `smoke_test_tmnt_engines.py` | No | Standalone tool |
| `smoke_test_sos_engines.py` | No | Standalone tool |
| `validate_3_synergies.py` | No | Standalone tool |
| `proxy_test_revival.py` | No | Standalone tool |
| `mutagen_deck_builder.py` | No | Not imported by oracle_app.py |
| `hybrid_classifier.py` | Indirect | Imported by sweep_mutagen.py, audit_engine.py, calibrate_mutagen.py, validate_3_synergies.py — but none of these are themselves imported by oracle_app.py/data_manager.py/stage*.py |
| `llm_classifier.py` | Indirect | Same indirect chain as hybrid_classifier.py |

**Key finding:** `sweep_engine.py` is the only "miscellany" file with a direct import from the active Streamlit UI path (`data_manager.py → sweep_engine.py`). It must be retained. All other miscellany files are standalone tools with no active-pipeline import dependency.

---

## Open Issues Pending Anthony Input

| # | Issue | Urgency |
|---|---|---|
| OI-1 | `sweep_mutagen.py` definitive archive vs. retain decision | Session 5 (before validator) |
| OI-2 | `role taxonomy/` folder cleanup approach | Session 5 |
| OI-3 | `oracle_engine_v12` (no extension, encoding-corrupted) — keep or discard? | Session 5 |

---

---

## Session 5 Decisions (2026-05-22)

| # | Session | Date | Decision | Made by | Notes |
|---|---|---|---|---|---|
| D4 | Session 5 | 2026-05-22 | Executive Summary written; per-feature disposition stubs back-filled in Part 1; Part 5 and Part 6 fully written. Document is 1,429 lines. | Claude Code | Recommendations: Revive for all 6 features. OI-1/OI-2/OI-3 carry Archive/Move/Discard recommendations pending Anthony ratification. |
| D5 | Session 5 | 2026-05-22 | Validator gate invoked (oracle-validator, Opus 4.6, read-only). OVERALL PASS — all 9 claims PASS. | oracle-validator | Claim 5 confidence noted MEDIUM on load-test reproduction; all other claims HIGH. Full report appended below. |

---

## Validator Gate Report — Session 5 (2026-05-22)

**Invoked:** oracle-validator subagent (Opus 4.6, read-only)
**Claims verified:** §8 Claims 1–9 from `legacy_features_archaeology_brief.md`
**Overall verdict:** **PASS — all 9 claims PASS**

---

**CLAIM 1:** File exists; top-level structure matches §5a (Executive Summary + Parts 1–6).
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: 1,429-line file present. Heading scan confirms exact structure: `## Executive Summary` (L11, with Overview / Disposition Table / Headline Findings) → `## Part 1` (L42) → `## Part 2` (L521) → `## Part 3` (L799) → `## Part 4` (L997) → `## Part 5` (L1255) → `## Part 6` (L1352). All 6 parts in correct order.

---

**CLAIM 2:** Per-feature pages for all 6 features; each contains every required §5b template section.
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: All 6 features present: Synergy Finder (L103), Bridge Cards (L173), PPR Scanner (L235), Card Database (L311), Cross-Engine (L374), Deck Builder (L435). Each contains all 8 required sub-headers: Streamlit tab reference + line range, backend source files, original purpose, backend architecture, historical layer, functional state with Status label, migration concerns, disposition recommendation + rationale.

---

**CLAIM 3:** Functional state is one of PASS/PARTIAL/BROKEN/UNREACHABLE; PARTIAL states include specific error output; expect 1 PASS + 5 PARTIAL.
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: Status labels confirmed: Synergy Finder PARTIAL (L148), Bridge Cards PARTIAL (L211), PPR Scanner PARTIAL (L285), Card Database PARTIAL (verified), Cross-Engine PARTIAL (L409), Deck Builder PASS (L482). All 5 PARTIAL states quote specific graceful-degradation messages (e.g., `"No synergy graph found for TMNT Mutagen..."`, `"No sweep data available for TMNT Mutagen..."`). Each notes "No crash, no exception, no Python traceback."

---

**CLAIM 4:** Part 2 covers all oracle_engine files (≥13), all sealed_optimizer (7), both sealed_simulator, all 3 revival_scorer, and synergy_parser; each lineage has Timeline + Lessons identified.
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: Five lineage sections, each with `#### Timeline`, `#### Lessons identified`, `#### Disposition`. oracle_engine: 13 .py files + OI-3 artifact individually narrated. sealed_optimizer: 7 files (proto + v1–v4_2). sealed_simulator: both files. revival_scorer: all 3. synergy_parser: single file. Independently verified against `backups/legacy/*.py` file inventory — 26 .py files + 1 no-extension artifact; document coverage matches ground truth.
NOTES: Brief §2/A3 listed "6 sealed_optimizer files" (excluding proto); document documents 7, which is more complete than A3's count and matches the actual inventory.

---

**CLAIM 5:** Part 3 covers all pkl engines with generation breakdown + canonical-vs-superseded; load-test results documented; 24/24 canonical PASS stated.
VERDICT: **PASS** | CONFIDENCE: MEDIUM
EVIDENCE: Inventory table lists 24 distinct engine slugs with generation columns. Independently globbed `C:\dev\the-oracle-mtg\backups\synergy_graph_*.pkl`: 53 files, 24 unique engine slugs — exact match. Generation analysis table (L849) covers all 4 generations with per-engine byte sizes. Canonical-vs-superseded section (L911) assigns Gen4 canonical for all 24. Load-test table (L948) shows all 24 rows as PASS; document states "Result: 24/24 PASS — no failures." (L954).
NOTES: MEDIUM confidence solely because the 24/24 PASS outcome rests on the document's recorded test run, not a re-execution by the validator. Completeness of the pkl inventory is independently confirmed HIGH. A re-run of `synergy_graph.load_graph` against all 24 Gen4 files would raise this to HIGH.

---

**CLAIM 6:** Part 4 covers all §3e files plus discoveries (expect smoke_test_sos_engines.py / SEF-1).
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: All 10 §3e files have `#### ` entries in Part 4: audit_engine.py, sweep_engine.py, sweep_mutagen.py, calibrate_mutagen.py, smoke_test_engines.py, validate_3_synergies.py, proxy_test_revival.py, mutagen_deck_builder.py, hybrid_classifier.py, llm_classifier.py. Additional discoveries: smoke_test_new_engines.py, smoke_test_tmnt_engines.py, smoke_test_sos_engines.py (SEF-1, explicitly flagged as not in §3e). Role taxonomy/ folder investigation also in Part 4.

---

**CLAIM 7:** Part 5 §5.1 covers all 6 features; §5.2 covers all 5 lineages; §5.3 has ≥3 cross-cutting recommendations.
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: §5.1: 6 feature blocks, each with explicit Revive recommendation + rationale citing functional state, design value, Phase 10 fit, effort estimate. §5.2: consolidated table for all 5 lineages with recommendation + rationale. §5.3: 5 cross-cutting recommendations (CC-1 through CC-5), exceeding ≥3 threshold.

---

**CLAIM 8:** No source code modified; git status shows only .md changes, no .py or backups/ modifications.
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: `git status --porcelain` in worktree shows single line: ` M legacy_features_archaeology.md`. No .py files, no backups/ contents, no JSON/CSV modified, added, or deleted.
NOTES: File shows as "modified" (tracked file updated) rather than "added" (new file) because it was committed in earlier sessions. This is consistent with Claim 8's intent.

---

**CLAIM 9:** Part 6 contains OI-1/OI-2/OI-3 with recommendations + Anthony-input notes; SF-1 as documented finding (not a question).
VERDICT: **PASS** | CONFIDENCE: HIGH
EVIDENCE: OI-1 (L1358): "Disposition recommendation: Archive"; "Anthony input needed: Ratify archive recommendation, OR override." OI-2 (L1375): "Disposition recommendation: Move folder contents to backups/legacy/"; "Anthony input needed." OI-3 (L1390): "Disposition recommendation: Discard (preferred)"; "Anthony input needed." SF-1 (L1407): Status "Closed — documented architectural limitation; no action required." SEF-1 (L1425): Status "Closed." All 3 OI items have both a recommendation and an explicit Anthony-input note.

---

**OVERALL: PASS** — Claims 1–9 all PASS. 8 of 9 at HIGH confidence; Claim 5 at MEDIUM (load-test reproduction). No discrepancies found between document claims and ground-truth file inventories. The archaeology effort meets all pre-committed acceptance criteria (§2 / §8).

*Report generated by oracle-validator subagent, Opus 4.6, 2026-05-22. Read-only verification only — no files modified by validator.*
