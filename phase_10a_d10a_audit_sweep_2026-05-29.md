# Phase 10a — D10a-1–8 Artifact Audit Sweep

**Date:** 2026-05-29
**By:** Cowork (per Next-Session handoff §4.3)
**Scope:** Read D10a-1 through D10a-8 in `phase_10a_decisions.md`; identify every script, file, document, and content claim each decision specifies; verify each exists and matches.
**Method:** Verification against the `phase-10a-profiler-production` branch git tree (`d408751`) and `master` (`a07d63a`). Content claims grepped from committed blobs. The sibling worktree working directory (`C:\dev\the-oracle-mtg-phase-10a`) is outside the mounted folder and could not be inspected on disk — findings about uncommitted files are based on git-tree absence.

---

## Bottom line

**1 finding, now a policy question (not a defect).** All decision-specified code, prompts, briefs, and investigation sections exist and are content-correct. The SOS profiler **output JSONs** cited as evidence by D10a-6 and D10a-8 — including the canonical A7 measurement artifact — are **intact on disk** in the `the-oracle-mtg-phase-10a` worktree (confirmed 2026-05-29: valid JSON, correct sizes/timestamps) but are **deliberately gitignored**: `.gitignore` lines 42–43 ignore `phase_10a_profiler_outputs/` with the comment "Phase 10a profiler runtime outputs (raw + screened JSON artifacts)." This is an intentional divergence from Phase 9 (which had no such rule and so committed its outputs). The open question is whether that intent is correct given the A7 audit-trail requirement — see F1.

**Audit-method correction:** an earlier draft of this memo stated the JSONs were "not matched by any .gitignore pattern." That was wrong — it came from running `git check-ignore` against the main repo, where `phase_10a_profiler_outputs/` doesn't exist, producing a false negative. The directory is in fact explicitly ignored in the worktree where it lives.

No other specified-but-not-built items found.

---

## Results

| Decision | Specified artifact / claim | Status |
|---|---|---|
| D10a-1 | §3e bucket→slot mapping + four reassessments land in `phase_10a_investigation.md` §3e | **OK** — §3e present (line 334+), slot mapping table + reassessments verified |
| D10a-1 | Grok adjustment signals #4–6 in prompt | **OK** — present in v3 prompt |
| D10a-2 | §4.4 numeric deviation format (`observed X vs prior Y → flag`) | **OK** — in v3 prompt deviation instruction |
| D10a-3 | A7 row added to brief §2 acceptance table | **OK** — `phase_10a_profiler_production_brief.md` line 56 |
| D10a-3 | Pre-§5 gating note + §5 eval table + Claim 5 updated A1-A6 → A1-A7 | **OK** — lines 58, 60, 62, 260, 331 |
| D10a-3 | `profiler/validate_a7.py` measurement script | **OK** — present on branch |
| D10a-4 | §4.4 prompt pseudo-removal 0.5 weight instruction | **OK** — in v3 prompt |
| D10a-4 | Cross-stage dependency note in `phase_10a_investigation.md` §3a; matches `stage3_validate.py` | **OK** — §3a note present; `removal_eq += 0.5` at `stage3_validate.py:300` (decision cited :299–300) |
| D10a-5 | §3a audit table in `phase_10a_investigation.md`; Path A (0.5 locked) | **OK** — §3a audit table present (line 9+), 0.5 low-confidence row + two-path mitigation verified |
| D10a-6 | `validate.py` streaming fix (`messages.stream`) | **OK** — `client.messages.stream(...)` present |
| D10a-6 | `run_profiler.py` `DEFAULT_MAX_TOKENS = 64000` | **OK** — verified, with explanatory comment |
| D10a-6 | SOS v2 run output `sos_claude_opus_4_6_20260528T162521Z.json` | **MISSING from git** — see finding |
| D10a-7 | `profiler_prompt_v3.md` archetype-build-priority subsection (6-type taxonomy, ceilings, `min()` operator, signal-#3 carve-out) | **OK** — full subsection verified |
| D10a-7 | `phase_10a_v3_corrective_brief.md` + Grok review request | **OK** — both on master |
| D10a-8 | `profiler/prompts/profiler_prompt_v3.md`, `profiler/validate_a7.py` | **OK** — both present |
| D10a-8 | Canonical A7 artifact `sos_claude_opus_4_6_20260528T172748Z.json` | **MISSING from git** — see finding |
| D10a-8 | Second concurrent run `sos_claude_opus_4_6_20260528T173239Z.json` | **MISSING from git** — see finding |

Profiler package on branch (complete): `__init__.py`, `cache.py`, `prompt_builder.py`, `run_profiler.py`, `screen.py`, `validate.py`, `validate_a7.py`, `prompts/profiler_prompt_v2.md`, `prompts/profiler_prompt_v3.md`, `schema/profiler_output_v1.json`.

---

## Finding F1 — A7 evidence is deliberately gitignored; reconcile with the audit-trail requirement (Anthony's call)

**What.** The three SOS profiler output files cited as the evidentiary basis for the A7 gate are present on disk in the `C:\dev\the-oracle-mtg-phase-10a` worktree (`phase_10a_profiler_outputs/`) but are excluded from version control by `.gitignore` lines 42–43:

```
# Phase 10a profiler runtime outputs (raw + screened JSON artifacts)
phase_10a_profiler_outputs/
```

- `sos_claude_opus_4_6_20260528T162521Z.json` (130 KB) — D10a-6 v2 FAIL (2/6) run
- `sos_claude_opus_4_6_20260528T172748Z.json` (119 KB) — **D10a-8 canonical A7 PASS (5/6) measurement artifact**
- `sos_claude_opus_4_6_20260528T173239Z.json` (130 KB) — D10a-8 second concurrent run (robustness check)

Verified on disk 2026-05-29: all three are valid JSON with the expected top-level keys (`_meta`, `set_code`, `archetypes`, `card_assignments`, `low_confidence_flags`) and timestamps matching the decision-log run times.

**The tension.** D10a-8 designates `sos_..._172748Z.json` the "canonical A7 measurement artifact," and Brief A6 makes audit-trail integrity non-negotiable — yet the directory holding that artifact is intentionally ignored. Phase 9 committed its analogous outputs (no ignore rule existed). So calling a file canonical evidence while it lives only as a gitignored local file is an internal inconsistency that should be resolved consciously, not left implicit.

**Mitigating factors (why this is low-stakes either way).** The per-pool numbers behind A7 are fully recorded in the D10a-6 and D10a-8 decision-log tables, so the *conclusion* is durable regardless. And D10a-8 states A7 PASS is robust to LLM sampling variance, so the canonical run is regenerable via `python -m profiler.run_profiler --set SOS --model claude-opus-4-6 --prompt-version v3`.

**Two defensible resolutions — Anthony decides:**

- **Option A — accept the gitignore as intended.** Treat profiler JSONs as regenerable runtime artifacts; rely on the decision-log numbers as the durable record. No action; close F1 as "by design." Cost: the named "canonical artifact" is not in version control, mildly at odds with A6.
- **Option B — durably attach the A7 evidence (force-add).** Commit at least the canonical artifact (optionally all three) as an explicit exception, keeping cache/logs ignored:

  ```powershell
  cd C:\dev\the-oracle-mtg-phase-10a
  git add -f phase_10a_profiler_outputs/sos_claude_opus_4_6_20260528T172748Z.json `
            phase_10a_profiler_outputs/sos_claude_opus_4_6_20260528T173239Z.json `
            phase_10a_profiler_outputs/sos_claude_opus_4_6_20260528T162521Z.json
  git commit -m "Phase 10a: force-add SOS A7 evidence JSONs (D10a-6/D10a-8); dir otherwise gitignored"
  ```

  Optionally add a negation rule so future canonical artifacts are tracked automatically while runtime cruft stays ignored:
  ```
  phase_10a_profiler_outputs/
  !phase_10a_profiler_outputs/sos_*.json
  ```

**Recommendation.** Option B for the canonical artifact specifically (`172748Z`). It's the cheapest way to make "canonical A7 evidence" literally true in version control, costs nothing, and removes the A6 tension; the `.cache/`, `run_audit.log`, and truncation-FAIL `.txt` stay ignored as intended. **Action owner: Anthony / Code (Cowork can't run git or reach the sibling worktree).**

**Resolution (Anthony, 2026-05-29):** Option B — force-add the canonical A7 artifact (`sos_..._172748Z.json`) to version control via `git add -f`; the `phase_10a_profiler_outputs/` directory remains gitignored otherwise. Executed by Anthony in PowerShell from the `the-oracle-mtg-phase-10a` worktree. No `.gitignore` negation rule added (per-artifact force-add chosen over a standing exception). F1 closed.

---

## Secondary note (not a gap)

`phase_10a_report.md` is the brief-designated home for the A7 result (brief line 260: "Record A7 result in `phase_10a_decisions.md` and `phase_10a_report.md` §A7") and for the A1-A6 §5 evaluation (Claim 5). It does not exist yet — correctly, because it is a §5-closeout deliverable. A7's result currently lives in the decision log (D10a-8) only; it should be transcribed into `phase_10a_report.md` §A7 when that report is created at §5 close. Flagging so it isn't forgotten, not as a current gap.
