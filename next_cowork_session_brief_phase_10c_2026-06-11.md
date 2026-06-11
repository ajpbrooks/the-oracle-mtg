# Next Cowork Session — Handover Brief: Open Phase 10c

**Created:** 2026-06-11 (Cowork, end of session). **Disposition:** One-time disposable — delete/overwrite once the next session begins. **Goal of next session:** Phase 10b is closed; **open Phase 10c.** Recommended first pickup: the **archetype-type classifier instrumentation redesign** (the shared unblock for archetype-specific floors *and* any future type-based transfer). Mostly Cowork brief-drafting → Code implements.

---

## §1 Read first
Auto-loaded on session start: `PROJECT_STATE.md` (refreshed 2026-06-11 — Phase 10b CLOSED), the `oracle-project` SKILL (synced 2026-06-11), `MEMORY.md` if present. Then read:
- **`phase_10b_decisions.md`** — D10b-1..6 (sequence, 10b-A design, floor numbers, 10b-B complete, 10b-2 NO-GO, D-4 NO-GO).
- **`phase_10b_2_transfer_prior_gate_decision.md`** §5 — the formalized **10b/10c split** (the authoritative list of what's in 10c and each item's unblock condition).
- **`phase_10b_D4_findings.md`** — the classifier NO-GO evidence + the **redesign requirements** that the first 10c brief implements.
- **`phase_10b_D4_archetype_type_classifier_brief.md`** — the investigation brief (W1/W2 weakness analysis; reuse its framing for the redesign brief).

**Verify before trusting this brief** (a stale handoff bit a prior session). Confirm the 10b merges landed and the tree is clean:
- `git log --oneline --merges -4` should show `9869284` (Merge Phase 10b-B) and `3e32e20` (Merge Phase 10b-A).
- `git status` clean.
- `python -m profiler.validate_acceptance --committed HEAD` → **OVERALL: PASS** (this is the hardened gate; it should pass on master).
If any of these is off, stop and reconcile before starting 10c.

## §2 State at handoff — what closed
- **Phase 10b CLOSED.** Two shipped + independently-verified builds: **10b-A** validator-gate integrity (`3e32e20`) and **10b-B** directional priors + 5 extreme-flag floors (`9869284`). Two NO-GO decisions: **10b-2** transfer priors (D10b-5 — 10b-B obviated the payload) and **D-4** archetype-type classifier (D10b-6 — non-auditable; only 2/15 types recorded).
- **Discipline win, now standard:** every Code "PASS" this phase was **independently artifact-verified by Cowork** before acceptance, and `profiler/validate_acceptance.py` is now the deterministic pre-merge gate. The Phase-10a false-PASS class of error is structurally closed. **Keep doing this — don't accept a "passed" claim without reading the committed artifact.**
- **Carry-forwards (do NOT sweep):**
  1. **Profiler v4 `directional_priors` emission was never exercised on a live run** (no API key / `oracle_cards.json` in the build env this phase; TMNT A3 priors are hand-authored). The plumbing + A3 teeth are verified, but the *generation* is un-run. **Exercise it on the next real profiler run.**
  2. **Standing artifact-commit requirement:** every profiler run must `git add -f` `run_audit.log` + the `*_screened.json` alongside the output JSON (all under gitignored `phase_*_profiler_outputs/`) so A5 cost stays mechanically gateable.
  3. Production adjacent-ratio extreme-flag headroom is **9.0** (vs the analysis's 8.0; Stage-1 buckets a few cards ≤1 slot differently). Still clears the >10.0 flag; a future spikier deck could trip it (surfaced, non-blocking).

## §3 The task — open Phase 10c (recommended sequence)

**3a. First pickup — archetype-type classifier instrumentation redesign (recommended).**
From D-4/D10b-6. This is the highest-leverage 10c item because it is the **shared unblock** for two downstream items (archetype-specific extreme-flag floors; any archetype-type-based transfer in 10b-2). The redesign is **instrumentation, NOT taxonomy expansion** — the data proved the problem is *invisibility* (13/15 type assignments unrecorded), not a missing TMNT category. Resist "just add a Ninja-Sneak type."

Three changes (draft as a Cowork brief → Code implements):
1. **Emit `archetype_type` + `type_confidence` as structured output fields for every archetype** (not buried in flag prose, not conditional on ceiling-movement). This alone makes the classifier auditable.
2. **Add a "novel / none-of-the-anchors" branch (W1)** the model must select when no anchored type fits — and that **forces a low-confidence flag.**
3. **Decouple the flag from ceiling-movement (W2):** flag on *classification uncertainty*, so a novel type that gets no ceiling still surfaces.

Investigation-first: §3 of the redesign brief re-confirms the current emission gap (the `phase_10b_D4_findings.md` table is the baseline); §4 prescribes the prompt + output-schema change. **Validator gate:** a novel-type input (e.g., a re-run on TMNT, or a synthetic novel archetype) must produce a structured `archetype_type` AND a forced flag — the WB Ninja Sneak silent path must no longer be possible. **Sequencing note:** this is a profiler-prompt + schema change; land it **before the next set's profiler run** so that run is auditable from the start — and that same run is the natural place to clear carry-forward #1 (exercise v4 `directional_priors` live). Consider pairing them.

**3b. Other 10c items — do NOT start without their unblock (see `phase_10b_2_..._decision.md` §5):**
- **10b-C multi-archetype §5** — needs ≥2 high-confidence anchor pools on one post-cutoff set (new sealed volume).
- **10b-2 transfer priors (re-scoped)** — needs (i) payload re-derivation (may *retire* it), (ii) the classifier redesign above, (iii) a 3rd clean calibration set.
- **10b-1 17lands** / **10b-3 confidence bands** (needs a consumer) / **10b-4 edit-pass tooling** (needs a consumer).

## §4 What to elicit / confirm with Anthony
- **Confirm the 10c first pickup:** classifier-instrumentation redesign (recommended), vs a shift if circumstances changed (a new sealed event → 10b-C; a Mode A/tooling consumer surfaced → 10b-3/4).
- **Pair the redesign with a live profiler validation run?** Doing so needs an API key + `oracle_cards.json` on Anthony's machine and would clear carry-forward #1 (exercise v4 `directional_priors` for real) in the same pass.
- **Any new sealed events since TMNT?** Data dependency for both 10b-C and the transfer-prior 3rd-set gate.
- **Fresh worktree/branch for the redesign** (recommend yes; direct Code to the explicit worktree in the kickoff prompt — Phase 8 lesson).

## §5 Strategic framing to carry in
- **Independent artifact-verification is the norm and it pays.** It overturned a wrong Code report in 10a and confirmed two clean ones in 10b. Read the committed artifact, not the report.
- **Classifier redesign is instrument-first, not category-first.** The failure mode is invisibility + false confidence, not a missing type. The fix is making the model *show its type and flag when it doesn't know.*
- **Generalization is still N=1 structural** (one TMNT archetype). 10b-C earns breadth — but it's data-gated. Don't over-claim.
- **"Anchors before formulas" still governs 10b-2:** parked until a transferable payload is *named* and ≥2 *clean* sources exist. NO-GO was the disciplined call, not pessimism.

## §6 Cowork vs Code split
- **Cowork (this session):** draft the classifier-redesign brief (+ its investigation §3); independent verification of any Code report; doc/state maintenance. **Never runs git** — provide exact commands.
- **Code:** the profiler-prompt + output-schema implementation; any profiler run; running validators; git.
- **oracle-validator subagent:** verifies "passed" claims via `validate_acceptance.py --committed <ref>` + reads the per-criterion table.

## §7 Discipline reminders
- Cowork doesn't run git — file edits only; provide exact commit commands.
- Briefs before code; investigation-first (§3 = observation before §4 prescription).
- Validator gate named in every brief ending in a "passed/working" claim — and it must verify **committed artifacts** (`validate_acceptance.py`), not reported claims.
- **Standing requirement:** force-add `run_audit.log` + `*_screened.json` with every profiler run (carry-forward #2).
- AskUserQuestion before filling underspecified fields; TaskCreate/TaskUpdate liberally.
- Verify memory/handoff claims against current repo state before acting.

## §8 Pointers
- `PROJECT_STATE.md` — current state (10b CLOSED; 10c scope with unblocks).
- `phase_10b_decisions.md` (D10b-1..6) — full 10b decision audit trail.
- `phase_10b_2_transfer_prior_gate_decision.md` §5 — the 10b/10c split table.
- `phase_10b_D4_findings.md` + `phase_10b_D4_archetype_type_classifier_brief.md` — the classifier evidence + redesign requirements (the first 10c brief's source material).
- `profiler/prompts/profiler_prompt_v4.md` — the current profiler prompt the redesign edits (the v3 build-priority constraint carried forward; the type-emission gap lives here).
- `profiler/structural_flags.py` — the 5 locked extreme-flag floors (single source of truth; archetype-specific floors get layered here once the classifier is trustworthy).
- `profiler/validate_acceptance.py` + `.claude/agents/oracle-validator.md` — the hardened gate + how to invoke it.
