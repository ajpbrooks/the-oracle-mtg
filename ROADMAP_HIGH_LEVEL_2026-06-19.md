# The Oracle — High-Level Roadmap (snapshot 2026-06-19)

A milestone map, not a task list. Status legend: ✅ done · 🟡 built-but-parked (gated) · ⏳ remaining/next · 🔭 future. "Gated" = waiting on lived Marvel play (Arena 6/23, set 6/26) for anchors/calibration.

---

## ✅ Foundations — DONE
- **Stage 0–3 pipeline** (data load → Stage 1 quality scoring → Stage 2 archetype/config selection → Stage 3 ILP deck build). All 24 engines calibrated.
- **LLM set-profiler** (Phase 9/10): per-set profile → base-quality screen → human edit pass (the three-filter architecture). Validated on SOS, TMNT, and Marvel.
- **Per-set onboarding runbook** (Steps 1–7 + go/no-go), incl. the new **mechanic-coverage tripwire** (Step 3b).
- **AI-tool governance** (Cowork / Code / Chat / Grok roles, discipline rules, git-handoff discipline).

## ✅ This session (2026-06-19) — DONE
- **Orchestrator spine v1** — first end-to-end pool→build chain (Stage 2→3), SOS-scoped, stops at Stage 3. Tested (6/6 Optimal freeze) + merged.
- **Lean seam (spine v2)** — curve-derived lean selection replacing the hardcoded constant. Verified + merged.
- **Mechanic-coverage check** — Stage-1 rules-coverage tripwire (`mechanic_coverage_check.py`) + runbook step.
- **Ideas backlog capture** — Chat-role product/strategy session filed (finance, formats, distribution, etc.).

## 🟡 Built-but-parked (sound, awaiting lived Marvel anchors)
- **Profiler→engine adapter (Fork A)** — `ProfilerEngine`, additive, branch `profiler-engine-adapter`. Works, but SOS A/B = 2/6 vs authored 3/6. Parked: not merged. Revisit when the Stage-2 weighting lever (below) lands.
- **F3 removal-depth signal** — `removal_depth.py`, branch `f3-removal-depth`. Built; its calibration anchor (the discredited "~13") needs lived classification. Vocab-expansion deferred.

## ⏳ Next / remaining (the through-line to a usable product)
1. **Stage 2 archetype-signal weighting** — *the current lead.* The adapter A/B diagnosed that generic quality/removal/curve terms out-vote the archetype signal (both authored over-fire and adapter miss are this same disease). Engine-source-agnostic; subsumes the Silverquill over-fire. **Wants lived Marvel reps to tune.**
2. **Integration-design decision** — Mode A first (Mode B deferred); the open piece is the UI↔backend data contract / Stage 4-5 output shape. Deliberately held until Stage 4-5 design + Claude Design context.
3. **Stage 4 (cuts/sideboard) + Stage 5 (output format)** — the "make it an optimizer, not a profiler" layer. The spine stops just short of this on purpose; the v1 build object is what Stage 4-5 gets designed against.
4. **Color-pair removal ceilings (§4)** — the F3 signal's downstream consumer; gated on lived anchors + a re-derived removal definition.
5. **Marvel quality pass** — once played: D-4 lived label upgrade, ceiling anchors, Stage-2 weighting tuning — all the calibration work that wants real reps.

## 🔭 Future (post-spine, directional — see ideas_backlog.md)
- **Live profiler consumer / Mode A orchestrator** (set-agnostic spine, once the adapter clears parity).
- **API → UI → first friend-playable demo** (the "anchor on reaching the first end-to-end demo" milestone).
- **Product/business layer** — finance/speculation paid product (highest-WTP candidate), distribution mechanics, coaching mode.
- **Format/venue expansion** — paper prerelease sealed, draft; Standard de-prioritized, Commander furthest-future.
- **Format-overlay refactor → open-pool / conversational.**

---

## The honest through-line
Infrastructure is largely **done** (pipeline, profiler, onboarding, spine v1+v2). The next real work is **archetype-selection quality** (Stage 2 weighting), which is the lever that makes builds *good*, not just *valid* — and it, plus the parked adapter/F3 items, genuinely wants lived Marvel play to calibrate against. **Headline risk to keep watching:** indefinite subsystem polishing while the integration spine (Stage 4-5 + Mode-A consumer + API/UI) stays parked. Anchor on reaching a first end-to-end, friend-playable demo.
