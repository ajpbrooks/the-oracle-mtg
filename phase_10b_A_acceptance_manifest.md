# Phase 10b-A — Acceptance Manifest
## Criterion → Artifact → Field → Check Map

**Created:** 2026-06-11 (Claude Code, investigation-first per §3 of brief)
**Phase under study:** Phase 10a §5 TMNT generalization test
**Purpose:** Authoritative map from acceptance criterion to committed artifact to
substantiating fields to mechanical check. This is the spec `validate_acceptance.py`
implements. Machine-readable version: `profiler/acceptance_manifest.json`.

---

## §3a — Criterion Inventory (from real Phase 10a artifacts)

| Criterion | Claim | Committed artifact that proves it | Substantiating fields | Mutation check |
|---|---|---|---|---|
| **A6** | base_quality screen ran; audit-trail intact | `phase_10a_profiler_outputs/tmt_*_screened.json` (force-added at `acc1dcf`) | every `card_assignments[*]` has `passes_base_quality_screen` (bool/None) + `base_quality_score` (float/None); `_screen_meta` present with `threshold`, `screened_at`, `total_unique_cards`, `passes`, `fails`, `null_unscored` | source profiler `*.json` is **byte-field-clean**: does NOT contain `_screen_meta` or `passes_base_quality_screen` in card_assignments (screen writes a parallel file, never mutates source) |
| **A7** | removal-density priors within tolerance (SOS regression gate) | `phase_10a_profiler_outputs/sos_*_172748Z.json` (force-added) | `archetypes[*].name` + `archetypes[*].expected_structural.removal_density`; threshold measured by `profiler/validate_a7.py` (>=5/6 within 1.0) | — |
| **A1** | edit-pass ≤ 30 min | `phase_10a_section_5_a1_edit_pass_log.md` (committed) | `Wall-clock duration` text field present; `Start time` + `End time` fields present; actual timing requires human/agent parsing | — |
| **A2** | archetype-ID recall ≥ 4/5 | `phase_10a_profiler_outputs/tmt_*Z.json` (raw, not screened) | `archetypes[*].name` + `archetypes[*].color_pair` present; recall comparison vs. reference list requires human/agent review | — |
| **A4** | max single-axis error ≤ 3.0 | `phase_10a_profiler_outputs/tmt_*Z.json` (raw, not screened) | `archetypes[*].expected_structural.removal_density`, `.archetype_density`, `.curve_target` all present; threshold comparison requires reference deck data | — |
| **A5** | cost ≤ $500/yr | **⚠ FINDING: NO committed artifact** | `run_audit.log` in `phase_10a_profiler_outputs/` was generated but never force-added (gitignored + untracked) | — |
| **A3** | structural-prior alignment | **DEFERRED to 10b-B** (criterion reframing in flight) | — | — |

---

## §3b — A6 False-PASS Reconstruction (the failure this brief closes)

**Commit history reconstructed:**

| Commit | What happened | A6 status |
|---|---|---|
| `8f6daea` | Raw TMNT profiler output force-added (`tmt_..._20260605T181351Z.json`) | Screen never ran; NO screened file |
| `3c3d2a3` | Branch B verdict + escalation analysis committed | A6 **reported as PASS** in Code's scorecard — FALSE (no screened file existed) |
| `acc1dcf` | A6 fix: screen run + screened file force-added (`tmt_..._181351Z_screened.json`) | A6 actually passes — artifact now exists |
| `5d2a3e7` | Phase 10a --no-ff merge to master | Both files committed; remediation included |

**Why the gate missed it:** The oracle-validator was invoked with the sub-claim "A6 passed" based on Code's self-report. Nothing forced a check of "does `*_screened.json` actually exist in the commit tree?" The gate needs a mechanical check, not a human-remembered sub-claim.

**F1 (2026-05-29, separate incident):** A7 evidence JSONs were also in `phase_10a_profiler_outputs/` — gitignored and written locally, then forgotten. Caught during the 2026-05-29 audit sweep (`phase_10a_d10a_audit_sweep_2026-05-29.md`). Same root cause: gitignored path requires `git add -f`.

---

## §3c — Gitignore Surface Inventory

From `.gitignore` line 44:
```
# Phase 10a profiler runtime outputs (raw + screened JSON artifacts)
phase_10a_profiler_outputs/
```

**The ENTIRE directory is gitignored.** Every file in it requires `git add -f` to commit.

| Artifact | Required-in-commit? | Currently committed? | Notes |
|---|---|---|---|
| `phase_10a_profiler_outputs/sos_*.json` | YES (A7) | ✓ yes (force-added) | Canonical SOS run |
| `phase_10a_profiler_outputs/tmt_*.json` | YES (A2, A4, A6 source) | ✓ yes (force-added `8f6daea`) | Raw TMNT profiler output |
| `phase_10a_profiler_outputs/tmt_*_screened.json` | YES (A6) | ✓ yes (force-added `acc1dcf`) | Screened TMNT output (A6 fix) |
| `phase_10a_profiler_outputs/run_audit.log` | YES (A5) | ⚠ NO — missing | **A5 gap: cost evidence lost** |

**Required-in-commit allowlist (for `validate_acceptance.py`):**
- `phase_10a_profiler_outputs/*.json` → force-add required
- `phase_10a_profiler_outputs/run_audit.log` → force-add required (A5 gap, not yet done)

---

## §3d — Mutation Check Evidence

Confirmed via `git show` + SHA256 hash:

```
SHA256 of tmt_..._20260605T181351Z.json at commit 8f6daea:
  4da714b249e420db1b25f1d10ee6ea307346b4f90da65e376b33fed129ecb244 (125645 bytes)

SHA256 of same file at commit acc1dcf (after screen ran):
  4da714b249e420db1b25f1d10ee6ea307346b4f90da65e376b33fed129ecb244 (125645 bytes)
```

**Byte-identical.** The screen wrote a parallel file; the source was not touched.

Semantic check (fallback): source JSON at `8f6daea` does NOT contain `_screen_meta` or
`passes_base_quality_screen` in card_assignments. This is the check `validate_acceptance.py`
implements (semantic rather than byte-level, since the semantic signal is more meaningful
and stable across minor JSON-formatting variations).

---

## §3e — Findings for Future Phases

These are gaps discovered during this investigation that should be addressed in future phase
manifests:

1. **A5 gap:** Include `run_audit.log` in the force-add list for every phase. Embed cost summary
   in the profiler JSON's `_meta` block so it's part of the committed profiler output.

2. **A2 reference list:** Commit a `reference_archetypes.json` alongside each phase's profiler
   output. This enables automated recall checking instead of relying on human/agent review.

3. **A4 axis anchors:** Add committed reference deck values for all structural priors (not just
   removal_density) so A4 threshold comparison can be automated.

---

## §3f — Teeth Test Evidence

The deliberately-broken pre-remediation state is preserved in git history.

**Positive test ref:** `5d2a3e7` (Phase 10a merge — screened file IS committed)
**Negative test ref:** `8f6daea` (raw profiler only — screened file NOT committed)

Running `validate_acceptance.py --committed 8f6daea` against the phase_10a manifest:
- A6 artifact glob `phase_10a_profiler_outputs/tmt_*_screened.json` → NOT FOUND at `8f6daea`
- Directory `phase_10a_profiler_outputs/` IS gitignored
- → FAIL with "git add -f" guidance message

This is the teeth test: a broken state that MUST return FAIL, proving the gate catches what it's designed to catch.

---

## Pointers

- Machine-readable manifest: `profiler/acceptance_manifest.json`
- Checker implementation: `profiler/validate_acceptance.py` (§4 deliverable)
- Gitignore guard test: `tests/test_gitignore_guard.py`
- Brief: `phase_10b_A_validator_gate_integrity_brief.md`
- Decisions: `phase_10b_decisions.md` (D10b-1, D10b-2)
- A6 false-PASS history: `phase_10a_section_5_readiness_worksheet.md` Part 4
- F1 gitignore trap: `phase_10a_d10a_audit_sweep_2026-05-29.md`
