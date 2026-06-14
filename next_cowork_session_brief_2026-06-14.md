# Next Cowork Session — Handover Brief: Post-Marvel Phase 10c

**Created:** 2026-06-14 (end of session). **Disposition:** one-time disposable — delete/overwrite once the next session begins. **State in one line:** Phase 10c's classifier instrument is **fully validated** (types auditable + accurate at N=2; both the forced-flag and novel branches now fire on live inputs); the pre-Marvel chain + the Marvel onboarding are **shipped and merged**. The remaining work is **tuning, not instrumentation** — the lead thread is color-pair-aware removal ceilings, gated on more anchor data + Anthony's lived Marvel play.

---

## §1 Read first
Auto-loaded on session start: `PROJECT_STATE.md` (refreshed 2026-06-14 — Marvel onboarded), the `oracle-project` SKILL. Then read:
- `phase_10c_decisions.md` — **D10c-1..10** (the full 10c audit trail). The session's substance is D10c-7 (Marvel pool), D10c-8 (loader rulings), D10c-9 (Marvel run + UB ceiling ruling + locked labels), D10c-10 (novel-branch validation).
- `phase_10c_color_pair_ceilings_investigation_brief.md` — the **lead open thread** (investigation drafted; implementation deferred).
- `phase_10c_novel_branch_synthetic_test_brief.md` — the now-closed novel test (reference).

**Verify before trusting this brief** (a stale handoff bit a prior session; verify committed state):
- `git -C C:\dev\the-oracle-mtg log --oneline --merges -6` → should show the **Marvel (MSH) onboarding** merge + the multi-code loader (`a703342`) + §5.3 + refresh-tooling merges.
- `git status` clean; `git worktree list` shows no `marvel-onboarding` / `phase-*` siblings.
- `python -m profiler.validate_acceptance --committed HEAD` → **OVERALL: PASS** (MSH-1 + C10c-3→msh + all TMNT/SOS + the by-design SKIPs). If any is off, stop and reconcile.
- Confirm **origin is pushed** (GitHub = cross-machine source of truth).

## §2 State at close — what shipped this session
- **Pre-Marvel chain — MERGED + independently verified:** §5.3 gate freshness-hardening (run_audit.log keyed to the run under test, not presence); refresh-tooling fix (Scryfall **User-Agent** unbreaks `refresh_data.py`; now fetches **both** bulks); **multi-code pool loader** (`a703342` — `--set msh` auto-expands to msh ∪ the 60-card `mar`@2026-06-26 Source Material slice = **314**, excludes the 40 Spider-Man SM). **Model convention:** Code → **Opus 4.8**; profiler stays `claude-opus-4-6`; screen → Haiku; oracle-validator uses the `opus` alias (= latest).
- **Marvel (`msh`) — ONBOARDED + merged + gate-verified** (first real runbook run). Profiler: 10/10 typed, **0 novel** (correct — UB reskins known mechanics), screen 314/314. Gate: MSH-1 (visibility) + C10c-3 (freshness→msh) PASS; MSH-2 stores the 10 ratified labels (accuracy deferred).
- **Classifier instrument — FULLY VALIDATED.** Types auditable + **9/10→all-10 ratified** (Grok-triangulated, D10c-9). **W2** (forced Trigger-7 flag) confirmed on multiple inputs; **W1** (novel emission) confirmed on a synthetic no-anchor axis (D10c-10). The instrument handles all three cases: clear fit → typed; ambiguous → flagged best-guess; true no-anchor → novel.

## §3 Open threads (each with its unblock)
1. **Color-pair / removal-depth-aware ceilings — LEAD item.** Brief drafted; **implementation DEFERRED.** The type→ceiling coupling produces wrong removal numbers when the type is ambiguous or the pair is removal-deep. Proof cases: **UB Villain Connive** (synergy-payoff ceiling cut removal 6.0→2.0 though 12 main-set black removal cards exist) + the **D10c-10 low-confidence-fit** case (a weak anchor match still applies that anchor's ceiling). **Unblock:** ceiling numbers must be anchor-validated across SOS/TMNT/Marvel — *do not tune a formula off the UB N=2 proof case + spoiler labels* (Phase 8 unvalidated-target lesson). Strongest after Anthony plays Marvel sealed.
2. **D-4 N=2 type-accuracy measurement — DEFERRED, READY.** Now has ratified labels (Marvel: manifest `MSH-2.reference_labels_by_color_pair`; TMNT: `C10c-2`). Measures type accuracy at N=2. Caveat: Marvel labels are **spoiler-derived**, so the accuracy claim stays hedged until lived play.
3. **Parked (D10c-3):** Trigger-7-to-`medium` (2/6 precision on TMNT), mechanic-density priors. No unblock yet.
4. **Longer-term:** the per-set workflow ends at a committed profile — **no live consumer yet** (Mode A orchestrator unbuilt; runbook scope note). Also: Stage 2 Silverquill over-fire, `role_coverage_bonus`, legacy revival follow-ons.

## §4 What to elicit / confirm with Anthony
- **Has Anthony played Marvel sealed yet?** Unblocks the ceiling-number anchor-validation and upgrades the N=2 labels from spoiler-derived → lived.
- **Which thread next:** color-pair ceilings (lead, but gated on more anchors) vs the D-4 N=2 accuracy measurement (ready now, hedged) vs something else.
- Confirm state clean + **origin pushed**.

## §5 Strategic framing to carry
- **Instrument validated; formulas not yet tuned.** The wins this session are auditability + a validated safety net (the forced flag is load-bearing; novel is reachable-but-narrow). The ceiling *numbers* are the next work and must be earned from anchors.
- **Anchors before formulas still governs.** Don't let the well-grounded UB *finding* rush an unvalidated ceiling *formula* — N=2 + spoiler labels = wait for evidence.
- **Marvel labels are spoiler-derived.** Keep N=2 accuracy claims hedged until lived play.
- **The classifier reasons structurally** (D10c-10: novel↔synergy-payoff hinged on enabler→payoff structure) — a reassuring signal the type calls aren't merely thematic.

## §6 Cowork vs Code split + discipline reminders
- **Cowork:** briefs, decision-log, state docs, independent verification of committed artifacts, Grok review-request drafting. **Never runs git** — provide exact commands. **Verify the committed artifact, not the report** (and not a stale worktree copy — D10c-6).
- **Code:** implementation, the profiler run, validators, git. **oracle-validator subagent:** verifies "passed" claims via `validate_acceptance.py --committed`.
- **Grok Build note (new this session):** it can read repo files + run code. Keep it **scoped to named files** (not the whole repo) and **lock card facts to our data** (a pool dump), never web-scraping — an unreleased set's web spoilers are a different card universe than our pool.
- AskUserQuestion before filling underspecified fields; TaskCreate/TaskUpdate liberally; briefs before code; investigation-first.

## §7 Pointers
- `PROJECT_STATE.md` — current state (Marvel onboarded; open threads + unblocks).
- `phase_10c_decisions.md` (D10c-1..10) — full 10c audit trail.
- `phase_10c_color_pair_ceilings_investigation_brief.md` — lead thread design landing-pad.
- `phase_10c_novel_branch_synthetic_test_brief.md` + `phase_10c_novel_test/` — the validated novel test + artifacts.
- `NEW_SET_ONBOARDING_RUNBOOK.md` — the onboarding procedure (Marvel was its first real run; corrected to the two-code pool / ~314 / two-bulk refresh).
- `profiler/acceptance_manifest.json` — the gate (MSH-1/2 + C10c-1/2/3 + A-criteria); `reference_labels_by_color_pair` is the canonical label store.
- `marvel_archetype_type_grok_response_2026-06-14.md` — the Grok type-validation record.
