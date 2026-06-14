# Phase 10c — §5.3 Gate Hardening (run-audit freshness): Claude Code Kickoff

**Cowork → Code handoff (2026-06-13).** The last Code-owned item before the Marvel (`msh`) onboarding (~2026-06-19 full set / 2026-06-26 release). Small, self-contained, own commit. Closes the pre-existing 10b-A "presence ≠ validity" residual called out in **D10c-6** ("the §5.3 gate still checks artifact *presence*, not *freshness*"). **Not driven by any actual miss** — but Marvel is the first expensive, novel run, so this is where a stale/wrong-run artifact silently passing actually costs something.

**Authoritative context:** `phase_10c_decisions.md` D10c-6 (residual), `profiler/acceptance_manifest.json` (criterion C10c-3), `profiler/validate_acceptance.py` (the gate). **Model:** Sonnet 4.6 (edits + a small test). No profiler/API run involved.

---

## The gap (verified 2026-06-13)

`validate_acceptance.py` checks, per criterion: committed-artifact presence, field specs, source unmutation, and the deck extreme-flags. It has **no run-correlation check**. The run-audit criterion, **C10c-3**, currently asserts only:

```json
"required_fields": ["contains:2026-06-12T17:26:20"]
```

Two problems:
1. **Presence, not freshness.** A `run_audit.log` that contains *some* entry with that substring passes — even if the committed output JSON under test came from a *different* run. The log isn't tied to the gated output.
2. **Hand-set per run.** The timestamp is hardcoded. For Marvel, someone has to remember to edit the manifest with the new run's timestamp — exactly the kind of manual step that fails silently (it's the same trust-defect class as 10a reported-vs-true and D10c-4's cache trap).

## The correlation key (already present in the artifacts — no new emission needed)

The profiler output's `_meta` already carries everything to tie it to its audit-log entry deterministically:

```
_meta.generated_at = "20260612T172620Z"
_meta._usage       = {"input_tokens": 32003, "output_tokens": 80756, "cache_read_input_tokens": 0}
```

and the matching `run_audit.log` line:

```
{"ts": "2026-06-12T17:26:20.414615+00:00", "attempt": 0, "status": "ok",
 "usage": {"input_tokens": 32003, "output_tokens": 80756, "cache_read_input_tokens": 0}}
```

So the gate can *derive* the expected entry from the output under test and assert the committed log actually records **that** run — keying on both the timestamp (second precision) **and** token usage (the stronger key: usage is written by the same run that wrote the log line, so a swapped/old log fails on usage even if a timestamp coincidentally collides).

---

## The task

### Step 1 — Add a freshness check to `validate_acceptance.py`
Add a function, e.g. `check_run_audit_freshness(audit_blob, output_blob, output_label)`, that:
1. Parses the gated **output** JSON; reads `_meta.generated_at` and `_meta._usage` (FAIL with a clear message if either is missing).
2. Parses the **run_audit.log** line-by-line as JSON (skip blank lines; a non-JSON line is a FAIL with the offending line number).
3. Normalizes `_meta.generated_at` (`"20260612T172620Z"` → `"2026-06-12T17:26:20"`) and matches it against each entry's `ts` at **second precision** (truncate the log `ts` at the seconds field; don't string-compare the fractional/offset tail).
4. **PASS iff** at least one log entry satisfies **both**: timestamp match **and** `usage.input_tokens` + `usage.output_tokens` equal to the output's `_meta._usage`. Otherwise FAIL, printing the expected `(ts, in, out)` triple and what the log actually contained (so a stale log's mismatch is legible).

Wire it into **both** `check_criterion_committed` and `check_criterion_working_tree`, gated on a new optional manifest key (below), mirroring how `deck_flag_check` / `unmutated_source_pattern` are threaded. In committed mode it reads the output blob via `get_committed_blob`; in working-tree mode via the filesystem. Keep all parsing in the existing helper style (`_parse_json`, `_nav_dotted_path`).

### Step 2 — Make the manifest criterion derive the check (generic, not hardcoded)
On **C10c-3**, replace the hardcoded `"contains:2026-06-12T17:26:20"` with a structured key, e.g.:

```json
"run_audit_freshness": {
  "output_glob": "phase_10a_profiler_outputs/tmt_*172620Z.json",
  "_doc": "Assert this run_audit.log records the run that produced the gated output: _meta.generated_at (sec precision) AND _meta._usage match a single committed log entry. Derived from the output, so no hardcoded timestamp."
}
```

The check loads the committed output at `output_glob`, extracts the correlation key, and asserts a matching `run_audit.log` entry exists. This is the load-bearing change: **for Marvel, the criterion needs only a new `output_glob` pointing at the `msh_*` output — no hand-set timestamp.** (Leave A6's `strip_screened` unmutation as-is; the screened↔source correspondence is already covered there, so don't duplicate it.)

> Keep this **off** the classifier criteria (C10c-1/-2). It's a generic gate-integrity hardening, not a classifier check — same separation discipline as D10c-4/-5 kept the cache/`.env` fixes off the classifier gate.

### Step 3 — One-line verification (the deliberately-broken test)
Add a small test (model on `tests/test_a3_extreme_flags.py`) that proves the teeth:
- **Matching** output + log → PASS.
- **Stale/wrong log** (an entry with the right `ts` but different usage, *or* a log missing the output's run entirely) → **FAIL**.

This is the §5.3 analogue of the 10b-A "teeth confirmed" check (`8f6daea`→FAIL / `5d2a3e7`→PASS). Then run the full gate against the current committed master to confirm **no regression** — C10c-3 must still PASS on the real `172620Z` run, and OVERALL must stay PASS:

```
python -m profiler.validate_acceptance --committed HEAD
```

### Step 4 — Commit + report
- **Worktree (Phase 8 lesson — explicit, don't let Code spawn its own):** `the-oracle-mtg-phase-10c-gate-hardening`, branch `phase-10c-s5_3-gate-freshness`. (It's a tiny change, but use the named worktree so the merge is a clean `--no-ff` and nothing lands straight on master un-reviewed.)
- Own commit; **do NOT merge** — report back the diff, the new test's PASS/FAIL output, and the `--committed HEAD` gate table. **Cowork + oracle-validator verify the committed change before the `--no-ff` merge** (phase norm; Phase 10a A6 lesson — no self-certified merge).

---

## Stop-and-report triggers
- The change can't stay small/self-contained (e.g. the manifest schema needs broader refactoring than one optional key) → flag and split, don't improvise.
- The freshness check makes C10c-3 FAIL on the *real* `172620Z` run (a true regression vs an expected one) → stop; the correlation logic is mis-keyed, adjudicate before merging.
- `_meta.generated_at` / `_meta._usage` aren't where this kickoff says on the committed output → stop and report the actual shape (don't guess an alternate key).

## Scope discipline
Implement exactly: the freshness check function + the manifest key swap on C10c-3 + the test. **Do not** touch the classifier criteria, the profiler, or the prompt. Flag anything adjacent rather than folding it in.
