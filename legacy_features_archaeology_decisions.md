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

*This file accumulates across all 5 sessions. Decisions from Sessions 2–5 will be appended here.*
