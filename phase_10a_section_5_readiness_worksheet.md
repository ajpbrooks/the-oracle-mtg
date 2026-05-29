# Phase 10a §5 — Readiness Checklist & Candidate-Set Worksheet

**Created:** 2026-05-29 (Cowork)
**Status:** Living worksheet. Fill in the pre-event sections now; complete the §3b-ii and run sections when a non-SOS Arena sealed event lands.
**Purpose:** Make §5 a fill-in-and-execute step instead of a from-scratch scramble. §5 is the make-or-break generalization gate for Phase 10a; A7 has already passed (D10a-8), so §5 evaluates A1–A6 on a non-SOS set.

> ⚠️ **§5 is a one-shot.** The single corrective-iteration cap was consumed by the v3/A7 cycle (D10a-3 made A7 share the A1–A4 cap). A §5 FAIL on A1–A4 routes straight to the workflow-viability escalation (Approach E pivot / §3e re-derivation) — there is no "tune and re-run" left. Choose the test set so an A3/A4 miss reflects the profiler, not a shaky anchor.

> 🔒 **Selection-bias gate.** §3b-ii (Part 2) must be fully locked **before** the profiler runs (Part 3). Picking the set or writing its bias assessment after seeing profiler output invalidates the test.

---

## Part 1 — Pre-event prep (doable NOW, before any event)

### 1a. Candidate-set shortlist

List Standard sets you could realistically play Arena sealed on, and score each against the criteria. Reminder on what gates vs. informs:

- **Sealed volume** — soft gate. Floor is **≥ 3 sealed events** (override to 2 allowed if documented + explicitly approved in the decision log). Below the floor, sample-of-one drift undermines the reference deck.
- **Reference-deck confidence** — the real anchor. You need at least one pool whose build you're confident in; §5 measures the profiler against it.
- **Recency vs. training cutoff** — informational only. A **post-cutoff** set is the strongest possible test (zero training leakage) but you'll likely have the least volume/confidence on it. Note the trade-off, don't let it gate.
- **Divergence from public consensus builds** — informational only. Higher divergence constrains training leakage.

| Set (code) | Release date | Post-cutoff? | # sealed events played | Ref-deck confidence (H/M/L) | Divergence from consensus (H/M/L) | Notes |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |
|  |  |  |  |  |  |  |

**Provisional pick (cold, before any profiler run):** _______________
**Why:** _______________
**Fallback pick:** _______________

> Decide the shortlist cold. Committing a provisional pick now is exactly what the selection-bias constraint wants.

### 1b. Strategy decision

- [ ] **Wait vs. proactively play.** The gating event is the only thing blocking everything downstream (10b, Stage 4-5, paid-product). Decide: wait for a fitting Arena sealed event to appear, or proactively play one to trigger §5. → Choice: _______________
- [ ] Checked what Arena sealed events are currently/soon available and whether any fits the shortlist. → Finding: _______________

### 1c. Dry-run / harness readiness check

- [ ] `python -m profiler.run_profiler --set SOS --model claude-opus-4-6 --prompt-version v3 --dry-run` runs clean (no API spend; confirms wiring).
- [ ] Anthropic API key present and valid in the run environment.
- [ ] Model string `claude-opus-4-6` still valid; confirm `--prompt-version v3` is accepted.
- [ ] Address the D10a-8 infra note: `thinking.type=enabled` is deprecated for claude-opus-4-6 → should be `adaptive`. Confirm whether this needs fixing before the live run (it was non-blocking on SOS but flag it). → Status: _______________
- [ ] Confirm `DEFAULT_MAX_TOKENS = 64000` (set in D10a-6) — sufficient for a ~250-card set; bump if the non-SOS set is larger.
- [ ] Confirm where outputs land: `phase_10a_profiler_outputs/` (gitignored; canonical artifacts force-added per the 2026-05-29 audit resolution — plan to `git add -f` the §5 output too).

---

## Part 2 — §3b-ii lock-in (when the event lands; BEFORE the run)

Fill the bias-assessment template in `phase_10a_investigation.md` §3b-ii. Capture here, then transcribe:

- **Set code:** _______________   **Release date:** _______________
- **Model training cutoff used for comparison (with citation):** _______________
- **Recency bucket + one-sentence rationale:** _______________
- **# sealed events played:** ______   **Per-event records (W-L):** _______________
- **Sealed-volume floor met (≥3)?** ______  (if override to 2, note decision-log approval: _______________)
- **Reference deck (one pool) — pool source / event ID + date:** _______________
- **Reference deck list:** _______________
- **Reference deck record + one-paragraph build rationale:** _______________
- **Divergence-from-consensus bucket + rationale:** _______________
- [ ] §3b-ii written into `phase_10a_investigation.md` and **locked** (committed) before any profiler run.
- [ ] Decision-log entry filed (D10a-N) recording the set selection + any overrides.

---

## Part 3 — The §5 run (after §3b-ii is locked)

```bash
# 1. Profiler run (v3 prompt — the version A7 passed on)
python -m profiler.run_profiler --set <CODE> --model claude-opus-4-6 --prompt-version v3

# 2. Base_quality screen → parallel screened artifact (A6)
python -m profiler.screen <set>_<model>_<timestamp>.json --threshold 5.5
```

- [ ] Profiler run completed; raw output JSON saved.
- [ ] `screen.py` produced `*_screened.json` with per-card `passes_base_quality_screen` + `base_quality_score`, profiler output unmutated.
- [ ] **Human edit pass** performed on the screened output. **Wall-clock timed.** → Time: ______ min
- [ ] Edit-pass output confirmed ship-ready — or blockers documented: _______________
- [ ] Outputs `git add -f`'d into `phase_10a_profiler_outputs/` (dir is gitignored).
- [ ] Measurements recorded in `phase_10a_investigation.md` §5; verdict in `phase_10a_report.md`.

---

## Part 4 — Acceptance evaluation (A1–A6; A7 already passed)

| ID | Criterion | Threshold | Result | Pass? |
|---|---|---|---|---|
| A1 | Edit-pass wall-clock time | ≤ 30 min | ______ | ☐ |
| A2 | Archetype identification recall (profiler vs. your lived-experience archetypes; semantic match OK) | ≥ 4/5 (or ≥ 80% if N≠5) | ______ | ☐ |
| A3 | Structural-prior alignment (removal-density / curve-target / density deltas vs. reference deck) | ≥ 3/4 archetypes within tolerance | ______ | ☐ |
| A4 | Structural-prior error magnitude cap (max absolute error, any single axis) | ≤ 3.0 | ______ | ☐ |
| A5 | Production cost (this run + §4 smoke tests, at intended cadence) | ≤ $500/yr envelope | ______ | ☐ |
| A6 | Base_quality-screen audit-trail integrity (`*_screened.json` exists, per-card annotation, no mutation) | binary | ______ | ☐ |

**Hard-fail conditions:** any of A1–A4 fails, OR A6 fails. A5 over-ceiling routes through §3d (not an outright fail).

---

## Part 5 — Outcome routing

- **Branch A — PASS (all A1–A6).** Phase 10a closes. Next: `phase_10a_report.md` final verdict, merge `phase-10a-profiler-production` → master, draft Phase 10a closeout artifact + Phase 10b scoping kickoff brief. Cowork updates PROJECT_STATE / SKILL.
- **Branch B — FAIL on A1–A4.** Corrective cap exhausted → workflow-viability escalation. Cowork facilitates the Approach E pivot evaluation or the §3e re-derivation decision. Material Phase 10a rescope.
- **Branch C — FAIL on A5 (cost).** §3d chunked-Sonnet evaluation triggers (40% cost-reduction threshold). Cowork reviews the Opus-vs-chunked-Sonnet cost/latency trade-off and recommends a path.

---

## Pointers

- `phase_10a_investigation.md` §3b-i — the methodology + the bias-assessment template this worksheet feeds.
- `phase_10a_profiler_production_brief.md` §2 (A1–A7 table), §3b, §5 procedure.
- `phase_10a_decisions.md` — D10a-3 (A7 + shared corrective cap), D10a-6/D10a-8 (run command, infra notes).
- `phase_10a_d10a_audit_sweep_2026-05-29.md` — F1 resolution (force-add output artifacts).
