# Next Cowork Session — Handover Brief (drafted 2026-06-17)

**Disposition:** one-time disposable — delete/overwrite once the next session begins. (Supersedes `next_cowork_session_brief_2026-06-14.md`, which should already be `git rm`'d — confirm in §2.)

**State in one line:** Marvel's profiler/optimizer onboarding is shipped + validated; this session was all **documentation, decision-records, and forward-insurance** (no pipeline code changed). The lead build thread — color-pair removal ceilings — is unchanged and still gated on **Anthony's lived Marvel play (Arena 6/23)**. The next session's real work begins when Marvel reps exist.

---

## §1 Read first
Auto-loaded on session start: `PROJECT_STATE.md` (refreshed this session) + the `oracle-project` SKILL. Then read, in order:
- `marvel_lived_label_capture_worksheet.md` — the gating artifact for the D-4 lived upgrade (fill from play BEFORE reading model output).
- `phase_10c_d4_n2_type_accuracy_2026-06-16.md` — the circularity finding + the confidence-calibration gap (why the N=2 number is not yet real).
- `phase_10c_color_pair_ceilings_investigation_brief.md` — the lead item; §3 FINDINGS (F1–F5) added this session.
- `archetype_unit_convention_brief_2026-06-17.md` — ratified 2-color convention + deferred wedge framework (Grok-reviewed).

## §2 Verify before trusting (Anthony runs git — Cowork never does)
- `git -C C:\dev\the-oracle-mtg log --oneline -15` → should show this session's commits (PROJECT_STATE→D10c-10; ceilings §3; D-4 measurement; feature-refresh menu; Marvel card-data ref; lived-label worksheet; archetype-unit convention + Grok req/resp; governance Grok-connector). `git status` clean; `git push` done (GitHub = source of truth, esp. now that Grok reads it).
- `python -m profiler.validate_acceptance --committed HEAD` → OVERALL: PASS (unchanged — no pipeline code touched this session).
- Confirm the **worktree cleanup bundle** ran (stale `the-oracle-mtg-marvel-pool-loader` sibling + ~11 `.claude/worktrees/claude/*`); if not, the bundle is in this session's history — `git worktree list` to check.
- Confirm `next_cowork_session_brief_2026-06-14.md` is deleted.
- **Anthony-only, not g-related:** the **live Claude-UI SKILL** still needs the one-paragraph Grok-connector governance sync (repo mirrors are updated; the UI copy is hand-maintained).

## §3 State at close — what shipped this session (all docs/decisions, zero pipeline code)
1. **PROJECT_STATE → D10c-10** + backfilled the missing D10c-7..10 decision rows.
2. **Color-pair ceilings §3 homework (F1–F5):** mechanism mapped (`final = min(color_prior, type_ceiling)`, two upper bounds, no floor); **UB proof case independently confirmed** (broad black removal = 13, matches "~12") and the **instant/sorcery-only Stage-1 classifier trap** exposed (it reads UB=3 → a naive depth signal would miss 8/13 permanent-borne removal); operationalization + design space + anchor set recorded. Implementation still DEFERRED.
3. **D-4 N=2 measurement — circularity finding:** "emitted vs ratified" is 20/20 but hollow (labels = model output). Real independent signal: TMNT pre-tune 8/10 + Marvel 9/10 Grok; convergent soft spot = `synergy-payoff↔midrange` on U/B; **confidence-calibration gap** (UB high-conf in both sets, the very call most contested).
4. **Feature-refresh dependency map → decision menu:** 2 root forks (A: author engines? / B: build PPR adapter?), cost/cadence columns, §6 go/no-go checklist, runbook pointer. Marvel default = defer both.
5. **Marvel card-data reference:** `marvel_msh_card_data.json` (314 cards, actual msh/mar printings + `_oracle_screen` enrichment).
6. **Marvel lived-label capture worksheet** (independent N=2 labeling).
7. **Archetype-unit convention RATIFIED (2-color); wedge deferred** — Grok-reviewed (`_grok_review_request_` / `_grok_response_`). All-reachable-configs + `designed`/`coverage` soft-prior tag; per-set `archetype_axis` parameter; `wedge`/`shard`→one `3-color`; type enum unchanged; **runbook Step 1b** added (hard STOP for non-2-color sets).
8. **Governance — Grok GitHub connector + Grok Build terminal** recorded: role unchanged, scoping now **instruction-enforced** (name committed files, no repo crawl, non-planning role inline, freshness pinned to a pushed commit). `ai_tool_governance.md` + `oracle-project-SKILL.md` mirror.

## §4 Open threads (each with its unblock)
1. **Color-pair removal ceilings — LEAD.** Unblock: lived Marvel reps + anchor-validation across SOS/TMNT/Marvel. **Must be written per-archetype, not per-pair** (convention §4). Recommended §4 entry: build the **F3 broad removal-depth signal first** — it's instrumentation, not formula-tuning, so it's buildable *now* (Code), independent of lived play; only the ceiling *numbers* wait for anchors.
2. **D-4 N=2 lived upgrade.** Unblock: Anthony plays Marvel → fills the worksheet **before** reading MSH-2 → compare → converts the circular measurement to real + upgrades MSH-2 spoiler→lived. Ready the moment reps exist.
3. **Confidence-calibration gap (D-4 F4).** UB high-confidence on the soft-spot boundary; obvious patch (Trigger-7-to-`medium`) is 2/6 precision → parked with evidence; revisit with the lived Marvel anchor.
4. **Feature-refresh forks A/B** — deferred for Marvel by recorded decision; re-decide per future set via the §6 checklist.
5. **Wedge/3-color machinery** — Grok-endorsed design, deferred until a non-2-color set is queued (the runbook Step-1b STOP is the trigger).
6. **Two cheap optional touches offered, not yet greenlit:** per-archetype banner on the ceilings brief; a `designed/coverage` column on the lived-label worksheet (lets one fill capture both type labels + the designed tag). Docs-only.
7. **Parked, longer-term:** Mode A orchestrator / live profiler consumer (no end-to-end pool→build yet); Stage 2 Silverquill over-fire; `role_coverage_bonus`; PPR adapter (unblocked but unbuilt, prices noisy on new sets).

## §5 Elicit / confirm with Anthony
- **Has Marvel sealed been played yet?** (Arena 6/23.) This is the master gate for threads 1–3.
- **Which next:** D-4 lived upgrade (ready once played) vs ceilings F3 depth-signal prep (buildable now, Code) vs something else.
- Confirm §2 (state clean + pushed; worktree cleanup ran; Claude-UI SKILL synced; old handover deleted).

## §6 Strategic framing to carry
- **Instrument validated; formulas not yet tuned.** Unchanged. The ceiling numbers are the next real work and must be earned from lived anchors.
- **Anchors before formulas.** Don't tune ceilings off the UB N=2 proof + spoiler labels.
- **The D-4 number is circular until lived labels** — lock your labels before reading the model's output, or it measures nothing.
- **Marvel onboarding = profiler half done; feature half deferred by decision** (not oversight).
- **Grok is now connector-enabled** — when drafting a Grok request, name committed files, say "don't crawl the repo," pin to a pushed commit; lean on direct reads of committed dumps (e.g. `marvel_msh_card_data.json`).
- **Archetype-unit convention ratified for 2-color; wedge work triggers on the next non-2-color set** (runbook Step 1b).

## §7 Pointers
- `PROJECT_STATE.md` — current state (Recent decisions has the 2026-06-17 rows; Outstanding artifacts has the convention).
- `phase_10c_decisions.md` (D10c-1..10) — classifier + Marvel audit trail.
- `phase_10c_color_pair_ceilings_investigation_brief.md` — lead item + §3 findings.
- `phase_10c_d4_n2_type_accuracy_2026-06-16.md` — D-4 circularity + calibration gap.
- `archetype_unit_convention_brief_2026-06-17.md` (+ `_grok_review_request_` / `_grok_response_`) — archetype-unit convention.
- `new_set_feature_refresh_dependency_map.md` — feature-refresh forks + go/no-go.
- `NEW_SET_ONBOARDING_RUNBOOK.md` — onboarding (Step 1b archetype axis; feature-refresh pointer).
- `marvel_lived_label_capture_worksheet.md` — fill on play, before reading MSH-2.
- `ai_tool_governance.md` — Grok connector governance (Information Access → Grok).
