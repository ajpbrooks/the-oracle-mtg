# Legacy Features Archaeology — Decision Log

**Created:** 2026-05-22 (Session 1)
**Pattern:** Same as `phase_N_decisions.md` from prior phases.
**Purpose:** Track Anthony-via-chat decisions and scope-expansion flags surfaced during the 5-session archaeology effort.

---

## Decisions Table

Decisions locked at brief creation are documented in `legacy_features_archaeology_brief.md §7`. This file tracks decisions made **during execution** — changes, clarifications, and judgment calls that arose from what the code actually revealed.

| # | Session | Date | Decision | Made by | Notes |
|---|---|---|---|---|---|
| — | — | — | — | — | No execution decisions yet — awaiting Session 2 |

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
