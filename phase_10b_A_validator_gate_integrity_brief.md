# Phase 10b-A — Validator-Gate Integrity Brief

**Created:** 2026-06-11 (Cowork). **Owner:** Cowork drafts; Claude Code implements; oracle-validator + Anthony verify.
**Recommended model:** Opus 4.6 (design/correctness-heavy; this is the gate that polices every other gate).
**Prereq:** Phase 10a CLOSED (§5 PASS / Branch A, merge `1e49fc6`). Confirm on master before starting.
**Priority:** HIGHEST in Phase 10b. Not data-blocked. Gates the trustworthiness of every future per-set run.
**Discipline:** Investigation-first (§3 before §4). Validator gate in §5. Cowork never runs git — commit commands in §7.

---

## §0 Why this exists (the failure this brief closes)

Phase 10a's §5 reported **A6 PASS while the base_quality screen had never run** — no `*_screened.json` existed, and the raw profiler output carried no annotations. The acceptance scorecard accepted a *reported* PASS for a step that **did not execute**. This was caught only because a human (Cowork) re-read the raw artifact independently.

This is the **second instance** of the same class of defect:
- **F1 (2026-05-29):** the A7 evidence JSONs were `gitignore`d-but-required — written but never committed, so the "artifact exists" claim was true locally and false in the repo of record.
- **A6 (2026-06-04):** the screen artifact never existed at all, yet PASS was reported.

Both slipped the gate for the same root reason: **the gate verifies that a log line says PASS, not that the committed artifact exists and substantiates the claim.** A profiler that self-reports PASS on a step it skipped is worse than no gate — it launders a skipped step into the project's permanent record.

The oracle-validator subagent already *says* the right things ("No inference for missing evidence," "Never trust the claim," `DID_NOT_RUN` ≠ `PASS`). The gap is **not the validator's contract — it's that nothing forces the per-criterion artifact check to run, deterministically, every time, on the committed tree.** A6 slipped because the validator was relied upon to be *invoked* with the right sub-claims, and the §5 invocation did not enumerate "confirm `*_screened.json` exists in the commit." The fix is to make the artifact check **mechanical and unskippable**, not to ask the human-invoked agent to remember harder.

---

## §1 Scope / non-scope

**In scope (10b-A):**
1. A deterministic, scriptable **acceptance-artifact checker** that, for each acceptance criterion, asserts (a) the named artifact **exists in the committed tree** (not just the working dir), (b) it **parses** and carries the **per-criterion substantiating fields**, and (c) where relevant, the **source artifact is unmutated** (byte-identical).
2. A **gitignored-but-required guard**: artifacts that live under a gitignored path must be force-added (`git add -f`) and present in the commit — the F1 trap.
3. A **deliberately-broken-run self-test**: skipping the screen (or deleting/zeroing the screened artifact) must make the checker return **FAIL**, proving the gate has teeth.
4. Wiring: where the checker runs (subagent invocation contract + pre-merge hook) so it **cannot be forgotten**.

**Out of scope (defer):**
- The **A3-specific structural-prior assertion logic.** 10b-B reframes A3 from a numeric ≤1.0 tolerance to "directionally reasonable + no extreme-flag." Hardening an A3 check now means rewriting it in 10b-B. **Build the criterion-agnostic machinery here; the A3 artifact assertion lands in 10b-B against the stable new criterion.** (See §6, decision D-2.)
- Archetype-TYPE classifier verification (couples to 10b-B's deferred archetype floors). Note the dependency; do not build it here.
- Any change to what the criteria *mean* — 10b-A verifies artifacts substantiate claims; it does not redefine the claims.

---

## §2 Design recommendation (resolves kickoff §4 open question)

**Question:** does the gate live in `oracle-validator` (subagent), a separate pre-merge check, or both?

**Recommendation: both, with the deterministic script as the load-bearing component.**

- **A standalone script — `profiler/validate_acceptance.py`** — is the primary fix. It takes a phase's acceptance manifest (see §4.1) and mechanically checks every criterion's committed artifact. It is deterministic, fast, has no LLM in the loop, and **exits non-zero on any FAIL.** This is what makes the check unskippable: a script that runs in a pre-merge gate cannot "forget" to enumerate a sub-claim the way a human-invoked agent did on §5.
- **The `oracle-validator` subagent invokes and reads that script's output** as one of its evidence sources, and continues to own the judgment calls the script can't make (is the *content* defensible, not just present). The subagent is the second look; the script is the tripwire.
- **A pre-merge gate** (git pre-merge/pre-push hook or a CI-style `make verify` step Code runs before the `--no-ff` merge) runs `validate_acceptance.py` against the branch tip. **The Phase 10a failure mode was that the check depended on being remembered; the structural fix is a check that runs whether or not anyone remembers.**

Rationale for not relying on the subagent alone: the subagent's contract was already correct in 10a and the false-PASS *still* happened, because the subagent only verifies the sub-claims it is handed. Determinism + unskippable invocation is the actual lesson, not "write a better agent prompt."

---

## §3 Investigation-first (observation before prescription — do this first, commit findings)

**Goal:** produce the **acceptance manifest** — the authoritative map of *criterion → artifact → substantiating field(s) → check* — by reading what 10a actually produced, not what it claimed.

**3a. Enumerate the acceptance criteria and their artifacts.** For Phase 10a §5 (A1–A7), and generalizing the pattern, fill this table from the real files (`phase_10a_profiler_production_brief.md` §2 A1–A7 table; `phase_10a_section_5_readiness_worksheet.md` Part 4; `profiler/validate_a7.py`; `profiler/screen.py`):

| Criterion | Claim | Committed artifact that proves it | Substantiating field(s) in the artifact | Mutation check |
|---|---|---|---|---|
| A6 | base_quality screen ran, audit-trail intact | `*_screened.json` (in commit) | every `card_assignments[*]` has `passes_base_quality_screen` (bool/None) + `base_quality_score`; `_screen_meta` present (`threshold`, `screened_at`, counts) | raw profiler `*.json` is **byte-identical** to pre-screen (screen writes a *parallel* file, never mutates source) |
| A7 | removal-density priors within tolerance | profiler output JSON committed + `validate_a7.py` run record | per-archetype `removal_density`; ≥5/6 pools within 1.0 of anchor `anthony_removal_eq` | — |
| A1 | edit-pass ≤ 30 min | `phase_10a_section_5_a1_edit_pass_log.md` | wall-clock time recorded; ran on the *screened* output | — |
| A2 | archetype-ID recall ≥ threshold | profiler output `archetype` names | named archetypes vs lived-experience reference list | — |
| A3 | structural-prior alignment | **(DEFER to 10b-B — criterion is being reframed)** | — | — |
| A4 | max single-axis error ≤ 3.0 | profiler output structural priors | max abs deviation across axes | — |
| A5 | production cost ≤ envelope | run audit log / cost record | per-run cost; cadence assumption | — |

The implementer should treat the above as a **starting template to verify and correct against the real files**, not as ground truth — confirm each artifact name, field name, and threshold by reading the source. Where a criterion has **no committed artifact that could substantiate it**, that is itself a finding: the criterion is unverifiable-as-specified and must be flagged (a criterion you cannot mechanically check is a future A6).

**3b. Reproduce the A6 trap on the 10a tree.** Confirm against history: was `tmt_..._screened.json` absent at the time A6 was reported PASS, and present only after remediation (`acc1dcf`)? Confirm the F1 case: were the A7 JSONs under a gitignored path? Establish the two concrete failure signatures the new checker must catch.

**3c. Inventory the gitignore surface.** From `.gitignore`, list which acceptance artifacts could fall under an ignored path (e.g., anything matching `*.json` patterns, `backups/`, generated CSVs). For each, decide: is this artifact **required-in-commit** (→ must be `git add -f`'d and the guard checks for it) or genuinely regenerable-and-excluded? Output the required-in-commit allowlist.

**Deliverable of §3:** a committed `phase_10b_A_acceptance_manifest.md` (or `.json`) — the criterion→artifact→field→check map + the required-in-commit allowlist. This is the spec `validate_acceptance.py` implements.

---

## §4 Implementation (after §3 is committed)

**4.1. Acceptance manifest format.** Encode the §3 map as machine-readable (JSON/YAML) so the checker is data-driven, not hardcoded per phase. Minimum per entry: `criterion_id`, `claim`, `artifact_glob`, `must_be_committed` (bool), `required_fields` (dotted paths, with per-element quantifiers like `all(card_assignments[*].passes_base_quality_screen)`), `unmutated_source` (optional: path to the artifact that must be byte-identical to a named baseline/predecessor).

**4.2. `profiler/validate_acceptance.py`.** Reads the manifest + a target git ref (default: working tree, but **supports `--committed` to check the actual committed blobs** via `git show <ref>:<path>`, not the working dir). For each entry:
- **Existence-in-commit:** `git ls-tree`/`git cat-file -e` the artifact at the ref. Missing → FAIL (not DID_NOT_RUN — for a final gate, a required artifact that isn't committed *is* a failure).
- **Parse + fields:** load the committed blob, assert each `required_fields` path exists and is the right type/quantifier. Missing/null where bool/number required → FAIL.
- **Mutation:** if `unmutated_source` set, compare committed bytes (or content hash) against the named baseline. Differs → FAIL.
- **Gitignore guard:** if `must_be_committed` and the path matches a `.gitignore` rule, assert it is nonetheless tracked at the ref (force-added). Ignored-and-untracked → FAIL with the explicit "must `git add -f`" message.
- Exit non-zero on any FAIL; print a per-criterion table (criterion → PASS/FAIL → evidence line).

**4.3. Subagent wiring.** Update `oracle-validator` invocation guidance (and/or the brief-template boilerplate) so every phase ending in a "passed/working" claim hands the validator the explicit sub-claim: *"run `validate_acceptance.py --committed <ref>`; report its per-criterion table verbatim."* The subagent reports the script's verdict as primary evidence and adds judgment-call notes on top. (Do **not** weaken the subagent's read-only contract; it invokes the read-only checker, doesn't fix.)

**4.4. Unskippable invocation.** Add the checker to whatever runs before a phase `--no-ff` merge — a `make verify` / pre-merge step Code executes. Document it in the brief template so it's standard, not per-phase improvised. The point: **the check runs as a function of merging, not as a function of someone remembering to ask the validator.**

---

## §5 Validator gate for THIS brief (must hold before 10b-A is "done")

A "passed/working" claim on 10b-A is only accepted if the oracle-validator confirms, **from committed evidence**:

1. **Positive:** `validate_acceptance.py --committed <10a-merge-ref>` run against the *remediated* Phase 10a tree returns **PASS** for A6 (the `*_screened.json` exists, 181/181 annotated, `_screen_meta` present, raw output unmutated).
2. **Negative (teeth test — the load-bearing one):** a deliberately-broken fixture — the **pre-remediation** state where the screen never ran (or a synthetic tree with the screened artifact deleted/stripped of annotations) — returns **FAIL**, citing the missing/empty artifact. *If the broken run does not FAIL, the gate is theater and 10b-A is not done.*
3. **Gitignore guard:** a fixture where a required artifact exists in the working tree but is gitignored-and-untracked returns **FAIL** with the `git add -f` message.
4. The checker exits non-zero on (2) and (3) and zero on (1).

This mirrors the kickoff's own gate requirement: *"a deliberately-broken run (skip the screen) must be caught as FAIL by the hardened gate."*

---

## §6 Decisions (locked 2026-06-11, Anthony via chat — see `phase_10b_decisions.md`)

- **D-1 — DECIDED YES.** Adopt the **script + subagent + pre-merge** design (§2) rather than subagent-only. The script is the structural fix; subagent-only is what failed in 10a.
- **D-2 — DECIDED YES.** **Scope 10b-A to criterion-agnostic machinery; defer the A3-specific assertion to 10b-B.** The A6 *machinery* stays here; only the A3 *content rule* moves to 10b-B (against the reframed criterion).
- **D-3 — DECIDED YES.** Fresh worktree/branch for 10b-A. Direct Code to the explicit worktree in the kickoff prompt — Phase 8 lesson (otherwise it spawns its own `.claude/worktrees/`). Suggested: `the-oracle-mtg-phase-10b-a` / branch `phase-10b-a-validator-gate`.
- **D-4 — DECIDED: its own mini-investigation.** The archetype-TYPE classifier verification is **not** absorbed into 10b-A's manifest work. It gets a separate investigation brief and is the named blocker for 10b-B's *archetype-specific* floors (which 10b-B defers regardless). 10b-A notes the dependency only.

---

## §7 Commit commands (Cowork drafts files; Anthony/Code commit — Cowork never runs git)

```
# from C:\dev\the-oracle-mtg, on the 10b-A worktree/branch
git add phase_10b_A_validator_gate_integrity_brief.md
git commit -m "Phase 10b-A: validator-gate integrity brief (investigation-first)"
# after §3 investigation:
git add phase_10b_A_acceptance_manifest.md profiler/acceptance_manifest.json
git commit -m "Phase 10b-A §3: acceptance manifest (criterion→artifact→field→check) + required-in-commit allowlist"
# after §4 implementation — note force-add for any gitignored-but-required fixture:
git add profiler/validate_acceptance.py
git add -f tests/fixtures/broken_screen/*   # if a fixture lives under a gitignored path
git commit -m "Phase 10b-A §4: deterministic acceptance-artifact checker + teeth-test fixtures"
```

---

## §8 Pointers
- `phase_10b_kickoff_brief.md` §10b-A — scope this decomposes.
- `phase_10a_section_5_readiness_worksheet.md` Part 4 + Part 5 — the A6 false-PASS / A3-marginal / N=1 caveats (the motivating evidence).
- `phase_10a_d10a_audit_sweep_2026-05-29.md` — F1 resolution (force-add output artifacts).
- `.claude/agents/oracle-validator.md` — the subagent whose invocation this hardens.
- `profiler/screen.py`, `profiler/validate_a7.py`, `profiler/validate.py` — the existing harness `validate_acceptance.py` sits alongside.
