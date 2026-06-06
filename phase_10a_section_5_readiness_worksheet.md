# Phase 10a §5 — Readiness Checklist & Candidate-Set Worksheet

**Created:** 2026-05-29 (Cowork)
**Status:** **§5 EXECUTED (TMNT). VERDICT REVISED 2026-06-05: PASS → Branch A.** Initial Code report (A3 FAIL / A6 PASS → Branch B) was overturned by Cowork independent verification: A6 was a false PASS (screen never ran — remediated, `acc1dcf`); A3's 2.5 deviation was a mis-count (true 1.5; missed Turncoat Kunoichi) and Anthony ruled A3 PASS (4.5 defensible, Rule 4). Final: A1 PASS (30 min), A2 PASS (strong), A3 PASS (ruling), A4/A5 PASS, A6 remediated. **Phase 10a closes — Branch A.** Carry-forward: validator-gate fix (reported-vs-true), A3-was-marginal + N=1-structural caveats documented in Part 5. **Next: Code writes `phase_10a_report.md`, merges to master; Cowork updates PROJECT_STATE/SKILL + Phase 10b kickoff.**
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
| **TMNT (TMT)** | Arena 2026-03-03 (tabletop Feb–Mar 2026) | **Yes** — after Opus 4.6 *reliable* cutoff (May 2025) **and** *training-data* cutoff (Aug 2025) | **3** (clears ≥3 floor) | **High** — one pool Anthony stands behind as anchor | Medium — UB crossover, lots of public content by now, but model is post-cutoff so leakage is *structurally zero* regardless | **Full pools + decklists in hand** (Untapped one-set-back). Only retrievable non-SOS set. Limited set ~190 cards (< SOS ~220). |
| SOS (Secrets of Strixhaven) | (current Standard) | **No** — in training data; already the §4 smoke-test set | 6 | High | — | **Not a generalization test.** Listed for contrast only — cannot separate recall from reasoning. |
| _(future post-cutoff set)_ | TBD | Yes | 0 now | — | — | Fallback **path**, not an existing set. Only invoked if the TMNT anchor proves insufficient at §3b-ii lock-in. |

**Provisional pick (cold, before any profiler run):** **TMNT (TMT)**
**Why:** It is the only set that is simultaneously (1) **post-cutoff** — the cleanest possible generalization test, which directly resolves the Phase 9 confound that you can't separate the profiler's *recall* from its *reasoning* until you test a set the model couldn't have memorized, and retires the SOS-as-test-case bias risk; (2) **at/above the sealed-volume floor** (3 events); and (3) **High reference-deck confidence with full pools + decklists in hand**. The brief's central tension — post-cutoff sets being exactly the ones you have the least volume/confidence on — **does not bite here.** That alignment is rare and is what makes TMNT a defensible anchor for a one-shot gate.
**Fallback pick:** None as an existing set. The fallback is the **proactive-play path**: play ≥3 sealed events on the next post-cutoff Standard set, invoked only if the TMNT anchor turns out shaky at §3b-ii lock-in (Part 2).

> Decide the shortlist cold. Committing a provisional pick now is exactly what the selection-bias constraint wants.

> 🔎 **Watch-item carried into Part 2 (§3b-ii lock-in).** A2 (archetype-ID recall) is scored against "lived-experience archetypes" — define the TMNT archetype reference list and confirm Anthony's confidence in **all** of it, not only the ~3 archetypes he drafted across his 3 pools, *before* the run. This is an evaluation-N question, not a candidacy question; it does not weaken the pick, but it must be locked pre-run.

### 1b. Strategy decision

- [x] **Wait vs. proactively play.** → Choice: **Neither — use the TMNT data already in hand.** The framing in the parent brief (§5 "calendar-blocked on Anthony's next non-SOS Arena sealed event") is **superseded**: that event already happened. Anthony has 3 post-cutoff TMNT sealed events with a High-confidence anchor and full pools + decklists. The profiler operates on the **set** (all ~190 TMNT cards from Scryfall), not on a live pool, so no new event is needed. §5 is **runnable now** once Part 2 (§3b-ii lock-in) is committed. This effectively lifts the §5 calendar block — the remaining gates are the lock-in and the run itself (Code + API spend + Anthony's go-ahead).
- [x] Checked what Arena sealed events are currently/soon available. → Finding (June 2026): offerings are **SOS Sealed** (Limited Championship qualifier Jun 5–7; Bo1/Bo3 qualifiers Jun 7/12; Qualifier Weekend Jun 13–14) and **Foundations Arena Direct Sealed** (Jun 12–14). **Neither helps the §5 test:** SOS is in-cutoff and already the smoke-test; Foundations released Nov 2024 (pre-cutoff). TMNT sealed has rotated off the calendar, but its data is already captured. **No currently-available event would give a better generalization test than the TMNT data in hand** — which is the affirmative case for "neither / use existing."

### 1c. Dry-run / harness readiness check

> ⚙️ **Routing (decided this session): the `--dry-run` must run in a Code/PowerShell session, not Cowork.** Two compounding reasons found by sandbox inspection: (1) the **profiler package is not on `master`** — `profiler/run_profiler.py`, `screen.py`, and `phase_10a_profiler_outputs/` live on the unmerged branch **`phase-10a-profiler-production`**; the Cowork mount is on `master` (only `phase_9_runner*.py` is here). A Code session must `git checkout phase-10a-profiler-production` first. (2) The Cowork sandbox has **no Anthropic API key and no `anthropic` package**. Items below are marked **[Cowork-resolved]** or **[→ Code]** accordingly.

- [ ] **[→ Code]** `python -m profiler.run_profiler --set SOS --model claude-opus-4-6 --prompt-version v3 --dry-run` runs clean (no API spend; confirms wiring). *Run on the `phase-10a-profiler-production` branch.*
- [ ] **[→ Code]** Anthropic API key present and valid in the run environment. *(Cannot be confirmed from Cowork — not in sandbox env.)*
- [x] **[Cowork-resolved, partial]** Model string `claude-opus-4-6` confirmed extant (Anthropic models list, June 2026). **[→ Code]** `--prompt-version v3` acceptance still to be confirmed via the dry-run (v3 is the version A7 passed on).
- [ ] **[→ Code]** D10a-8 infra note: `thinking.type=enabled` deprecated for claude-opus-4-6 → should be `adaptive`. → **Status: confirm/fix before the live §5 run.** It was non-blocking on SOS, but §5 is a one-shot post-cutoff run — exactly where a silent thinking-config issue is most costly. Recommend Code verify the request uses `adaptive` during the dry-run. (Cowork cannot edit production code per role discipline.)
- [x] **[Cowork-resolved]** `DEFAULT_MAX_TOKENS = 64000` (D10a-6) — **sufficient, no bump needed.** TMNT limited/draftable set is **~190 cards, smaller than SOS's ~220** which 64k already handled. Caveat: if the harness ingests the full ~300-card printing (variants/alt-arts) rather than the deduped draftable universe, confirm dedup or bump.
- [x] **[Cowork-resolved]** Outputs land in `phase_10a_profiler_outputs/` — confirmed this dir is on the `phase-10a-profiler-production` branch (gitignored), consistent with the plan. `git add -f` the §5 output per the 2026-05-29 audit resolution.

---

## Part 2 — §3b-ii lock-in (when the event lands; BEFORE the run)

Fill the bias-assessment template in `phase_10a_investigation.md` §3b-ii. Capture here, then transcribe:

> ✅ **Drafted + Anthony-confirmed 2026-06-04 (Cowork).** Full ready-to-paste §3b-ii block is in **`phase_10a_section_3b_ii_DRAFT.md`** — no open ⚠️ fields. Code pastes it into `phase_10a_investigation.md` §3b-ii on the `phase-10a-profiler-production` branch and files D10a-9, then commits (selection-bias gate — before any profiler run).

- **Set code:** TMT   **Release date:** 2026-03-03 (Arena); tabletop late Feb–early Mar 2026
- **Model training cutoff used for comparison (with citation):** 2025-08 training-data cutoff (reliable knowledge cutoff May 2025) — Anthropic models overview, platform.claude.com/docs/en/about-claude/models/overview
- **Recency bucket + one-sentence rationale:** **Lower exposure (post-cutoff)** — released ~7 months after the Aug 2025 training cutoff, so the model cannot have ingested any TMNT-specific community content; residual leakage structurally near-zero.
- **# sealed events played:** 3   **Per-event records (W-L):** 7-1, 1-2, 1-2 (aggregate 9-5 = 64.3%)
- **Sealed-volume floor met (≥3)?** Yes  (no override needed)
- **Reference deck (one pool) — pool source / event ID + date:** TMNT "Set Collector's Box" sealed event, **2026-03-13 → 2026-03-15** (Untapped.gg)
- **Reference deck list:** Captured in full in `phase_10a_section_3b_ii_DRAFT.md` (40 cards: 23 nonland + 17 land; BW). Full pool remainder also captured there for §5 archetype-support context.
- **Reference deck record + one-paragraph build rationale:** 7-1. BW around the **sneak + Alliance** synergy and ETB/LTB triggers; *Don & Leo, Problem Solvers* included as Alliance support. Cut 3x Foot Mystic to SB for **mana-cost/curve preservation** (at most 1 ever in contention; first cuts to make room would've been High-Flying Ace or April O'Neil).
- **Divergence-from-consensus bucket + rationale:** **Mildly divergent** — ~50/50 of competent players would land here; BW defensible but a real competing direction existed and the synergy angle was non-obvious. Implication: A2 = moderate evidence, A3/A4 load-bearing.
- [ ] §3b-ii written into `phase_10a_investigation.md` and **locked** (committed) before any profiler run. → **[→ Code]** draft ready in `phase_10a_section_3b_ii_DRAFT.md`.
- [ ] Decision-log entry filed (D10a-9) recording the set selection. → **[→ Code]** drafted in the DRAFT file; confirm D10a-9 is next free number.

**Overall §3b-ii go/no-go: GO** (§1.2 + §1.3 both clear; §1.1 post-cutoff and §1.4 mildly-divergent recorded as informational).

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

**Run executed (Code), output committed `8f6daea`. Set = TMNT (TMT), post-cutoff. Verdict recorded 2026-06-04; REVISED to PASS 2026-06-05 after independent verification + recount + Rule-4 A3 ruling (Cowork, canonical).**

> 🔁 **Verdict history (full audit trail):** Code reported A3 FAIL / A6 PASS → Branch B. Cowork independent verification (read-only, from raw output) found the scorecard had **two errors pointing opposite ways**: A6 was a false PASS (screen never ran) and A3's "2.5 deviation" over-counted the miss (under-counted deck removal by omitting Turncoat Kunoichi → true deviation 1.5). A6 remediated; A3 ruled PASS by Anthony (authority, 4.5 defensible). **Net: §5 = PASS → Branch A.**

| ID | Criterion | Threshold | Result | Pass? |
|---|---|---|---|---|
| A1 | Edit-pass wall-clock time | ≤ 30 min | PENDING (clock starts when Anthony opens output) | ⏳ |
| A2 | Archetype identification recall (profiler vs. your lived-experience archetypes; semantic match OK) | ≥ 4/5 (or ≥ 80% if N≠5) | WB identified, anchor cards correct; missed sneak+Alliance cross-synergy (Don & Leo → WU only). P2 confirmed. | ✅ PASS (w/ flag) |
| A3 | Structural-prior alignment (removal-density / curve-target / density deltas vs. reference deck) | ≥ 3/4 archetypes within tolerance | ✅ **PASS by Rule-4 authority ruling (Anthony, 2026-06-05).** Recount via profiler's own per-card weights: Make Your Move 0.5 + Dimensional Exile 1.0 + Turncoat Kunoichi 1.0 + Uneasy Alliance 0.5 = **3.0 removal** → deviation **1.5** (original 2.5 mis-counted; missed Turncoat Kunoichi). Strict ≤1.0 metric = marginal miss, but Anthony judges the 4.5 prior **defensible** (pool ran light on removal) → ruled PASS. *Implication: WB Ninja Sneak correctly NOT synergy-capped → Code's "F1 taxonomy gap" likely a non-issue.* | ✅ **PASS** (authority ruling; strict metric 1.5 — documented call) |
| A4 | Structural-prior error magnitude cap (max absolute error, any single axis) | ≤ 3.0 | 2.5 < 3.0 | ✅ PASS |
| A5 | Production cost (this run + §4 smoke tests, at intended cadence) | ≤ $500/yr envelope | ~$5.86/run; << $500/yr at any realistic cadence | ✅ PASS |
| A6 | Base_quality-screen audit-trail integrity (`*_screened.json` exists, per-card annotation, no mutation) | binary | ❌ **FAIL at run-time** (screen was never run on TMNT; reported PASS erroneously). ✅ **REMEDIATED 2026-06-05** — screen run + committed (`acc1dcf`): `tmt_..._181351Z_screened.json`, **181/181** cards annotated `passes_base_quality_screen` + `base_quality_score` (93 pass), `_screen_meta` present, raw output unmutated (separate file). | ❌ **FAIL (run-time)** / artifact now valid |

**P-check:** P1 **absent** (no community terminology — profiler reasoned from oracle text only ✅). P2 **confirmed** (sneak+Alliance interaction missed — post-cutoff reasoning limit, as filed). P3 **confirmed** (WB removal over-estimated — same failure mode as Phase 9 Prismari). **All three predictions fired as registered.**

**Positive signal (BG):** v3 build-priority mechanism *generalized to the new set* — Disappear Food reduced 4.5 → 2.5 using the same synergy-payoff ceiling that fixed Witherbloom in SOS.

> 🔬 **Independent verification 2026-06-05 (Cowork, read-only from raw output)** — see `phase_10a_section_5_escalation_analysis_2026-06-04.md` §3.1. Key corrections to the reported scorecard: **A2 is stronger than reported** (profiler correctly *named* WB Ninja Sneak w/ accurate mechanic summary; the flag is the narrower sneak+Alliance split). **A3 FAIL verified**: WB `removal_density 4.5` uncapped (vs BG correctly capped to 2.5) → root cause is the missing Ninja-Sneak→synergy-payoff *type* classification, not a profiler reasoning failure. **Viability signal resolved**: WB's wrong prior carried `confidence: high` with **NO `low_confidence_flag`** → the automated safety net failed silently on the novel archetype type. The human-catch question (A1) is now the whole viability test.

**Hard-fail conditions:** any of A1–A4 fails, OR A6 fails. → **After verification + ruling: A1–A4 all PASS; A6 remediated → no hard-fail standing → §5 PASS → Branch A.** (A6 *had* failed at run-time — second hard-fail trigger, now remediated. **Correction 2026-06-05:** I had described the screen as "deterministic, no API spend" — that was **wrong**. The Stage 1 scorer sends low-confidence cards to a Haiku override, so the screen made ~14 cheap Haiku calls (cents; negligible for A5). It is *not* a profiler re-run and does not touch A2/A3/A4. A6 is an audit-trail gap, not a profiler-capability signal — it does NOT add to the viability concern.)

> ✅ **(RESOLVED 2026-06-05)** A1 ran on the remediated screened output → 30 min → PASS. Original note retained for trail: 🛑 A1 was blocked until A6 is resolved. The Phase 10 edit pass is designed to run on the *screened* output (the base_quality filter runs before the human edit pass). With no screened artifact, A1 can't be measured as designed. Sequence: regenerate + commit the screened artifact (Code, no API spend) → then run A1 on it. Open question for Code/validator: did `profiler/screen.py` ever run on TMNT (artifact uncommitted = F1 gitignore-trap repeat), or never run at all? Either way the fix is the same regenerate-and-force-add. Also flags a validator-gate miss — the §3b-ii kickoff explicitly asked the validator to confirm `*_screened.json` exists.

> ⚠️ **Spec defect found (pre-existing, not hindsight).** A3's threshold "≥ 3/4 archetypes" (brief §2 line 52, inherited from Phase 9's N=4 SOS setup) is **incompatible with §5's single-reference-pool design** (brief §3b line 100 + §5 procedure line 252: "vs reference-deck structure **for one pool**"). With one anchor pool, only N=1 archetype is evaluable, so "3/4" is structurally uncomputable. **This does NOT rescue the verdict:** under the corrected single-pool reading ("the 1 tested archetype within tolerance"), WB's 2.5 > 1.0 tol → still 0/1 FAIL. Both readings route to Branch B. What the defect *does* establish: §5 was **under-powered** — we have exactly one archetype's worth of structural-prior generalization evidence (and it's the archetype whose type, "WB Ninja Sneak," was missing from the v3 taxonomy). The FAIL is real; how far it generalizes across other TMNT archetypes is **unknown**.

---

## Part 5 — Outcome routing

- **Branch A — PASS (all A1–A6). → TRIGGERED 2026-06-05** (after verification + A3 Rule-4 ruling). Phase 10a closes. Next: `phase_10a_report.md` final verdict, merge `phase-10a-profiler-production` → master, draft Phase 10a closeout artifact + Phase 10b scoping kickoff brief. Cowork updates PROJECT_STATE / SKILL.
  **Carry-forward caveats (must be recorded in the closeout, not swept):** (1) **A3 PASS was an authority ruling on a marginal 1.5-deviation**, not a clean ≤1.0 metric pass — documented call, legitimate per Rule 4. (2) **A6 was a real run-time process failure** (screen skipped, reported PASS) — remediated, but it exposed that the **validator gate doesn't catch reported-vs-actually-true** (also bit the A7 JSONs on 5/29). Fix the gate before the next set's run. (3) **Structural validation is N=1** — §5 exercised one archetype's priors (WB) against one pool; the "≥3/4 archetypes" threshold was never truly tested (F3 spec defect). Generalization evidence is **positive but narrow**: card-quality/archetype-ID excellent, one structural prior defensible. Don't over-claim breadth.
- **Branch B — FAIL on A1–A4. → TRIGGERED (A3, 2026-06-04).** Corrective cap exhausted → workflow-viability escalation. Cowork facilitates the Approach E pivot evaluation or the §3e re-derivation decision. Material Phase 10a rescope.

  **Escalation framing for Anthony's tiebreak (Rule 4 — roles may disagree on FAIL-vs-rescue; Anthony decides):**
  - **Do NOT auto-route to Phase 10b.** Code's report framed the A3 miss as "diagnostic, not a framework failure" with a "known fix (add Ninja-tribal archetype type), same 10b routing as Prismari." That is an implementation-role overstep into a decision it doesn't own — and "patch the taxonomy → profiler would then pass" **is** the tune-and-re-run path the exhausted cap forbids as a way to claim §5 success. Treating it as routine 10b work would retroactively spend the corrective iteration we locked as gone.
  - **Sub-path 1 — Approach E pivot evaluation.** Question the profiler workflow's viability: on its first true post-cutoff test, the one structural-prior archetype evaluated missed tolerance because its archetype type wasn't in the taxonomy. How many real sets will present archetypes the taxonomy doesn't cover?
  - **Sub-path 2 — §3e re-derivation.** Argue the FAIL is partly a **test-design** failure (A3 ≥3/4 vs single-pool, under-powered N=1) and re-derive §5's A3 methodology to test multiple archetypes properly. **Feasibility constraint:** a valid multi-archetype §5 needs ≥2 high-confidence TMNT anchors; Anthony has one (the 7-1 pool — the other two TMNT events were 1-2, low confidence). A multi-archetype re-run on TMNT may not be possible without new sealed volume.
  - **What both sub-paths must carry honestly:** the *positives are real* (P1 clean → genuine reasoning not recall; BG build-priority generalized; A4/A5/A6 pass; all 3 bias predictions fired as registered → well-characterized system). The *negatives are also real and pre-committed* (A3 failed; the cleanest generalization test the project will get produced a structural-prior miss on its one evaluable archetype). The escalation weighs both — it does not let the positives convert the FAIL into a PASS.
- **Branch C — FAIL on A5 (cost).** §3d chunked-Sonnet evaluation triggers (40% cost-reduction threshold). Cowork reviews the Opus-vs-chunked-Sonnet cost/latency trade-off and recommends a path.

---

## Pointers

- `phase_10a_investigation.md` §3b-i — the methodology + the bias-assessment template this worksheet feeds.
- `phase_10a_profiler_production_brief.md` §2 (A1–A7 table), §3b, §5 procedure.
- `phase_10a_decisions.md` — D10a-3 (A7 + shared corrective cap), D10a-6/D10a-8 (run command, infra notes).
- `phase_10a_d10a_audit_sweep_2026-05-29.md` — F1 resolution (force-add output artifacts).
