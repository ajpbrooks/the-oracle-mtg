# Phase 10b-2 — Transfer-Prior Go/No-Go Gate + 10b/10c Split

**Created:** 2026-06-11 (Cowork). **Type:** Scope decision (go/no-go), not a build brief. **Decides:** whether to build the transfer-prior loader (Approach G) now, and formalizes the Phase 10b vs 10c split. **Tiebreak:** Anthony (Rule 4) — this reverses the kickoff/SKILL's "10b-2 now unblocked by N=2" framing, so it needs his call.

---

## §0 The question — and why it's the wrong question

The kickoff and SKILL frame the gate as: *"Is TMNT a clean enough second calibration to seed 10b-2 transfer priors, given its structural validation was N=1?"* That framing assumes the only obstacle is **data quantity/quality.** It isn't. After 10b-B, the more decisive obstacle is **architectural: does Approach G still have a payload to transfer at all?**

So this gate answers two independent tests. 10b-2 is GO only if **both** pass. My read: **both fail** — the architecture test decisively.

---

## §1 What Approach G was designed to do (from the stub, §10b-2)

Transfer **Stage 3 LP coefficient deltas** between calibrated sets, to warm-start a new set instead of cold-calibrating it. Concretely (stub scope sketch): extract set-features (color-pair removal density, avg CMC, payoff-card density per archetype); compute set-to-set similarity; above a threshold, load `SOS baseline + delta_for(set)` into `stage3_lp.py` as a coefficient shim; learn "which LP coefficients drifted between sets, by how much, and what set-features predicted the drift." **The payload is per-set Stage 3 LP structural coefficients.**

This was conceived in the **Phase 8 world**, where per-set structural targets (removal/density/curve per pool) were near-hard LP coefficients worth warm-starting.

---

## §2 Test 1 — Architecture: does the payload still exist after 10b-B? (DECISIVE — FAILS)

10b-B (just merged) did three things that gut Approach G's premise:

1. **It removed per-set structural targets from the LP as hard coefficients.** The per-pool removal/density/curve targets that lived in `stage3_validate.py` are now **directional and non-blocking**; the curve hard floor and `STRUCTURAL_FAIL_BUDGET` are retired. There is no longer a per-set hard LP structural coefficient to warm-start — that is precisely what Approach G was going to transfer.

2. **The structural LP coefficients that remain are universal, not per-set.** Curve penalty weight (0.10), tier multipliers, the (now-demoted) role-bonus schedule — these are **global constants**, identical across SOS and TMNT, and §5 validated they generalize as-is. A "transfer loader" for a constant that doesn't vary by set has nothing to do. There is no `delta_for(set)` to compute.

3. **The per-set priors that DO vary by set are now produced by the profiler, not an LP coefficient table.** Color-pair removal density — Approach G's headline set-feature — is now emitted per-set as a **directional prior by the profiler** (the v4 `directional_priors` block). The profiler *is* the per-set prior mechanism, and it is set-aware (reads the actual card pool). A transfer loader would be a **second, redundant, and worse source** for the same quantity: a static cross-set average vs. the profiler's set-specific read.

**Conclusion:** Approach G's payload — per-set Stage 3 LP structural coefficient deltas — **largely no longer exists.** What varies by set is now profiler-generated and directional; what's in the LP is now universal. The transfer loader was a solution for the Phase 8 hard-target regime, and 10b-B retired that regime. **Building it now would be building a loader for a payload that isn't there.**

## §3 Test 2 — Data: is TMNT a clean second source? (ALSO FAILS)

Even if a payload existed, TMNT is not a clean N=2:

- **N=1 structural.** §5 evaluated **one** archetype's structural prior on **one** pool (F3 spec defect). "SOS + TMNT = N=2 calibrated sets" treats 6 anchored pools and 1 high-confidence pool as equivalent. TMNT is closer to N=1.2.
- **The one structural data point it produced was *wrong*.** The WB Ninja Sneak removal prior was 4.5 vs a defensible ~3.0 — uncapped because the archetype type was outside the classifier's taxonomy, carried `high` confidence with **no flag**. Approach G learns "coefficient drift" from cross-set deltas; the single TMNT delta available is a **known classifier error**, not signal. Learning drift from a contaminated point is worse than cold-start.
- **A3 passed on an authority ruling over a marginal 1.5-deviation**, not a clean metric — so even the "pass" isn't a clean calibration anchor.

## §4 Recommendation — NO-GO for 10b; 10b-2 → 10c, RE-SCOPED (not merely delayed)

Build nothing now. But the right disposition is **stronger than "wait for a third set"** — the kickoff's data-gating understates it. Move 10b-2 to 10c gated behind **three** conditions, the first of which may retire it:

1. **Payload re-derivation (do this first, it's cheap).** Before any loader, answer: *under the post-10b-B directional regime, what per-set quantity is there to transfer, if any?* If the answer is "the profiler already generates per-set directional priors and the LP coefficients are universal," then **Approach G is retired, not delayed** — and that's a legitimate, money-saving outcome. Don't build a mechanism whose job 10b-B eliminated.
2. **D-4 resolution.** The only plausible surviving transfer candidate is the archetype-type ceilings (D10a-7, currently uncalibrated heuristics) — but those are applied in the *profiler prompt*, not Stage 3 LP, and the classifier that assigns them is unvalidated (D-4). Any cross-set refinement of them routes through D-4 first.
3. **≥1 more genuinely clean calibration set.** So any learned drift has ≥2 *clean* sources, not 1 clean (SOS) + 1 contaminated/thin (TMNT). Calendar/data-gated on Anthony's sealed events.

**The honest headline:** the kickoff asked "is TMNT clean enough to seed transfer priors." The real answer is "the question is moot until we confirm transfer priors still have a job — and 10b-B suggests they may not." This is the Phase-8 unvalidated-targets discipline applied one level up: *don't build the formula-transfer mechanism until you can name the thing it transfers and show it varies per-set in a way the profiler doesn't already capture.*

---

## §5 The 10b/10c split — formalized

**Phase 10b — CLOSING (build work done):**
- **10b-A** validator-gate integrity — ✅ complete, merged, independently verified.
- **10b-B** directional priors + extreme-flag floors — ✅ complete, merged, independently verified.
- **10b-2** transfer-prior gate — ✅ **decided: NO-GO** (this doc) → 10c, re-scoped.
- **D-4** archetype-type-classifier investigation — brief drafted; **recommend running it as the closing 10b investigation** (cheap, Cowork-led over already-committed profiler outputs; only the novel-type stress cases need a Code run). Its *output* — archetype-specific floors — is 10c regardless.

→ 10b closes as **two shipped builds + two decisions/investigations.** Clean boundary.

**Phase 10c — Scale & Refine (each item carries its explicit unblock condition):**
| Item | Unblock condition |
|---|---|
| 10b-C multi-archetype §5 | ≥2 high-confidence anchor pools on one post-cutoff set (needs new sealed volume) — calendar-gated |
| Archetype-specific extreme-flag floors | D-4 returns GO (classifier reliable + flags-when-uncertain) |
| 10b-2 transfer priors (re-scoped) | (1) payload re-derivation confirms a target exists post-10b-B; (2) D-4 resolved; (3) ≥1 more clean calibration set. **May be retired.** |
| 10b-1 17lands ingestion | decide cadence/shape; post-release refinement, low priority, not hard-blocked |
| 10b-3 confidence bands | a real consumer (Mode A UI or 10b-4 tooling) — still no consumer |
| 10b-4 edit-pass tooling | a consumer / design input (TMNT §5 edit-pass log is the input on hand) |

---

## §6 Decision for Anthony
- **Confirm 10b-2 disposition:** NO-GO + re-scope to 10c (recommended), vs build-the-stub-now, vs something else.
- **Confirm D-4 timing:** run it as the closing 10b investigation now, or hold to 10c.
- **Stale-doc cleanup:** the repo `oracle-project-SKILL.md` (and the loaded skill) still say "10b-2 — now unblocked: N=2." That line is now wrong — it should read "10b-2 → 10c, re-scoped per `phase_10b_2_transfer_prior_gate_decision.md`; may be retired post-10b-B." Cowork can edit the repo `oracle-project-SKILL.md`; the loaded-skill cache is updated separately (Settings / skill-update spec).

## §7 Commit (Cowork drafts; Anthony/Code commit)
```
git add phase_10b_2_transfer_prior_gate_decision.md
git commit -m "Phase 10b-2: transfer-prior go/no-go = NO-GO (re-scope to 10c) + 10b/10c split formalized"
```
