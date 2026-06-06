> ⛔ **SUPERSEDED 2026-06-05 — Branch B did not stand.** Independent verification (§3.1) + an A3 recount (deck removal 3.0 → deviation 1.5, not 2.5) + Anthony's Rule-4 ruling (4.5 prior defensible) flipped §5 to **PASS → Branch A**. This escalation analysis is retained for the audit trail only; do not action it. The validator-gate / reported-vs-true finding in §3.1 remains live and carries forward to Phase 10b. See `phase_10a_section_5_readiness_worksheet.md` Parts 4–5 for the canonical verdict.

# Phase 10a §5 — Workflow-Viability Escalation Analysis (Branch B)

**Created:** 2026-06-04 (Cowork). **Trigger:** §5 FAIL on A3 (TMNT, output `8f6daea`). **Role:** Cowork facilitation per AI-governance §workflow-viability escalation; **Anthony tiebreaks (Rule 4).** This doc does not decide — it frames the decision rigorously and recommends a sequence.

**Discipline note up front.** §5's verdict is **FAIL (Branch B)** and is not reopened by this analysis. Nothing below converts the FAIL into a PASS. The escalation asks a *different* question than the gate did: not "did §5 pass?" (no) but "is the LLM-profiler-driven per-set workflow viable enough to keep investing in?" Keep the two separate.

---

## §1 The verdict, restated canonically

| | |
|---|---|
| §5 result | **Branch B — FAIL on A3.** A2 PASS-w/flag, A4/A5/A6 PASS, A1 **PENDING**. |
| A3 detail | WB removal-density deviation **2.5 > 1.0 tol**; only **1 archetype evaluable** → 0/1. |
| Corrective cap | **Exhausted** (v3/A7 cycle consumed the single 10a.1 iteration; D10a-3 shared cap). No sanctioned "tune and re-run" remains. |
| Predictions | P1 absent (no leakage — genuine reasoning), P2 confirmed (synergy missed), P3 confirmed (removal over-est). **All fired as registered.** |
| Positive | BG build-priority mechanism generalized to the new set (Disappear Food 4.5→2.5). |

> **Verification flag:** D10a-3's exact "shared-cap" wording lives in `phase_10a_decisions.md` on the `phase-10a-profiler-production` branch (not Cowork-readable from master). The cap-exhaustion routing is corroborated by the locked §5 banner, the prior handoff, and the D10a audit sweep — but if the escalation hinges on it, Code/validator should confirm D10a-3 verbatim.

---

## §2 "A3 FAIL" is three distinct failures — disentangle them

Bundling them hides where the viability signal actually is. They differ in ownership, fixability, and whether fixing them spends the (exhausted) cap.

| # | Failure | Owner | Nature | Fixing it = corrective iteration? |
|---|---|---|---|---|
| F1 | **Taxonomy coverage gap.** "WB Ninja Sneak" archetype type absent from the v3 taxonomy → the build-priority ceiling never fired. | Workflow/engineering | Capability gap | **Yes** — adding archetype types so the profiler passes is the forbidden tune-and-re-run. |
| F2 | **Removal-density prior miss.** WB removal over-estimated by 2.5 — same failure mode as Phase 9 Prismari (P3). This is **R6 materializing** (§3e priors didn't generalize). | Workflow/domain-knowledge | Capability gap | **Yes** — re-deriving priors to pass is corrective iteration. |
| F3 | **Test-design defect.** A3 threshold "≥3/4 archetypes" (inherited from Phase 9's N=4 SOS setup) is incompatible with §5's **single-reference-pool** design (brief §3b line 100, §5 procedure line 252). One pool → N=1 → "3/4" uncomputable. | **Ours (spec)** | Methodology defect, pre-existing | **No** — this is fixing our own mis-specified test, not tuning the profiler. Free to acknowledge. |

**Why this matters:** F3 means the §5 we ran was **under-powered** — one archetype's worth of structural-prior evidence, and it happened to be the archetype hit by F1. So we cannot conclude the profiler is *broadly* mis-calibrated on TMNT; we have a single, adversarially-selected data point. The FAIL is real (even the charitable single-pool reading fails: 2.5 > 1.0). Its **generalization is unknown.**

---

## §3 The viability question, sharply posed

The escalation is really about F1, not F2. F2 (removal priors) is a known, bounded, prompt-engineerable issue — and the **A4 safety net held** (2.5 < 3.0): the failure mode R1 was built to catch (one prior wildly off) stayed inside tolerance. That's the safety architecture working.

F1 is the worrying one. **"Ninja Sneak" is a marquee TMNT mechanic, and the taxonomy didn't have it.** The questions that decide viability:

1. **Is per-set taxonomy extension unbounded manual labor?** If every new set needs hand-added archetype types before the profiler works, that undercuts the entire value proposition (the workflow exists to *reduce* per-set manual calibration). One missing entry on a flagship mechanic is a bad omen for that.
2. **Can the system self-detect the gap?** It couldn't here — it silently profiled WB without the Ninja-Sneak ceiling. A workflow that fails silently on unknown archetypes is more dangerous than one that flags "I don't have a type for this."
3. **Does the human edit pass catch it?** This is the crux — and it's **A1, which is still PENDING.** The three-filter architecture's whole premise is that the human edit pass catches exactly this class of gap in ≤30 min. If, when Anthony opens `8f6daea`, the edit pass surfaces the missing Ninja-Sneak archetype and corrects the removal prior inside the time budget, then **the architecture worked as designed** and F1 is a caught gap, not a silent failure. If the edit pass misses it or blows the budget, *that* is the real viability failure.

> **Therefore: do not render the viability verdict while A1 is pending.** Measuring the edit pass is the single most decision-relevant remaining data point, and it's free (output already committed). This is not reopening the FAIL — A3 stays failed — it's gathering the criterion that disambiguates "framework broken" from "framework's human filter caught the gap as intended."

---

## §3.1 Independent verification (2026-06-05, Cowork — read-only, from raw output)

The A6 finding (reported PASS, screen never ran) prompted a direct read of `tmt_..._181351Z.json` rather than trusting the reported scorecard. Results:

- **A2 is stronger than reported.** The profiler correctly named all 10 archetypes including **"WB Ninja Sneak"** with an accurate mechanic summary (caught sneak→Disappear payoffs). Code's "archetype type not in taxonomy" referred to the *type classification*, not the *name*. The real A2 flag is narrower: Alliance was put in WR, sneak in WB, missing Anthony's sneak+Alliance combination (the mildly-divergent angle; P2).
- **A3 FAIL verified and correctly diagnosed.** WB Ninja Sneak `removal_density = 4.5` (the raw color prior, **uncapped**), vs Anthony's ~2.0 actual → 2.5 deviation. BG Disappear Food `removal_density = 2.5` (correctly capped from 4.5 by the Synergy-payoff build-priority ceiling). The build-priority mechanism **fired for the archetype type the taxonomy knew (Disappear) and silently did not for the one it didn't (Ninja Sneak tempo).** The two "2.5"s (WB *deviation*, BG *density*) are different quantities — no conflation. *(Exact actual-removal count in the 7-1 deck to be confirmed by validator; direction + magnitude are sound.)*
- **The viability "catch" signal is answered — and it's the bad answer.** WB's wrong prior was emitted at **`confidence: high` with NO `low_confidence_flag`.** The automated safety net stayed silent on the miss. The only removal/build-priority flags that fired were on BG (the success case). So a fresh editor would **not** be pointed at the WB error by the flag system. This is contamination-proof — it does not depend on Anthony's prior knowledge of the verdict.

**Reframed viability finding (sharper than the original verdict):** the failure is not "a prior was off by 2.5." It is **"on a post-cutoff set the profiler encountered a novel archetype type (Ninja Sneak tempo), had no taxonomy entry to apply the build-priority removal cap, and produced a confident wrong prior with no flag."** The flag/ceiling safety net only protects archetype types already in the taxonomy. A1 (does the *human* catch it in ≤30 min) is now the entire viability question — the automation provably will not.

**Process finding:** the §5 run reported A6 PASS while the screen never ran, and reported the A3 cause in a way that understated A2 and mis-located the taxonomy issue. Two reported-PASS criteria this phase (A6 now; the A7-JSON gitignore trap on 5/29) rested on unverified/absent artifacts. **The validator gate is not catching "reported vs. actually-true." That needs fixing before any future run is trusted.**

---

## §4 What the positives establish — and what they don't

**Do establish:** P1 absent on a genuinely post-cutoff set is the headline win the whole test existed to get — the profiler reasoned color pairs and tiers from oracle text with zero community-terminology leakage. That's real evidence the approach isn't just recall. BG generalization + all-three-predictions-firing show a well-characterized system that understands its own failure modes.

**Do not establish:** that the workflow ships a usable per-set calibration without manual taxonomy work (F1 unresolved), or that structural priors generalize (F2 confirmed they partly don't; F3 means we only tested one archetype anyway). The positives are the case for *option (a)* below; they are not a case that §5 passed.

---

## §5 The decision menu (brief §execution line 395, canonical)

Because the cap is exhausted, **every option except (b)-as-stop is a conscious over-cap scope expansion** and should produce a scope-expansion acknowledgment artifact per governance.

- **(a) Continue iterating on the LLM-profiler approach with broader scope changes.** Concretely: fix F3 (redesign §5 A3 for multi-archetype testing), F1 (taxonomy self-detection / per-set extension protocol), F2 (broader removal-prior derivation, possibly Grok-assisted). This is "the approach is sound, the test was under-powered and two gaps are addressable." **Cost:** re-opens Phase 10a beyond its locked envelope; needs a new corrective brief; a *valid* multi-archetype §5 re-run needs ≥2 high-confidence TMNT anchors — **Anthony has 1** (the 7-1 pool; the other two TMNT events were 1-2). So a proper re-test may require new sealed volume on a post-cutoff set.
- **(b) Pivot to Approach E — narrower product scope.** Abandon "ready at set release"; target use cases where slow/manual calibration is acceptable (post-rotation retrospective analysis, etc. — cluster parked in `ideas_backlog.md` §"Approach E fallback product scopes"). This is "the per-set day-of automation isn't viable; build the product that doesn't need it." Hard to reverse; the most expensive concession.
- **(c) Other paths Anthony surfaces.**

**Grok consult is sanctioned here** (brief line 395 + R7) for the framework-level domain question: is per-set taxonomy/prior extension an inherent cost of this approach, or a one-time gap? That question most directly separates (a) from (b).

---

## §6 Cowork recommendation (for Anthony's Rule-4 tiebreak — not a ruling)

A sequence, not a snap verdict:

1. **Measure A1 first.** Open `8f6daea`, run the edit pass, wall-clock it. This is pending, free, and the most viability-relevant signal (see §3). Record in the worksheet §5 + Part 4.
2. **Acknowledge and fix F3 regardless of path.** It's our spec defect and costs nothing to own. Any future generalization test must be multi-archetype. (This also means: don't over-update on a single-archetype FAIL.)
3. **Then decide (a) vs (b)**, informed by A1:
   - If the edit pass **cleanly caught** F1+F2 in ≤30 min → tilts toward **(a)**: the human filter worked, the failures are addressable, the approach's core (P1 reasoning) is sound. Survivable over-cap scope expansion.
   - If the edit pass **missed** the Ninja-Sneak gap or **blew the budget** → tilts toward **(b)**: silent failure on a marquee mechanic + a per-set taxonomy burden is the viability problem Approach E exists for.
4. **Before committing to (b), run the Grok consult** on the generalization question — (b) is the expensive, hard-to-reverse pivot and deserves the outside domain check the brief sanctions.

**Cold weighting:** I lean (a)-*if-A1-passes*, but I am not discounting the real downside. F1 landing on a flagship mechanic is a legitimate "this workflow needs per-set hand-holding that undercuts its value" signal. If A1 is ugly, (b) is the honest call and the positives (P1, cost) do not rescue it. Hold the line: the test we most wanted to pass, we failed — on the axis we flagged going in.

---

## §7 Open / verification items

- [ ] **A1 edit-pass measurement** (Anthony) — gates the §6 decision.
- [ ] **Confirm D10a-3 cap-sharing wording** verbatim on the branch (Code/validator) — the routing's load-bearing premise.
- [ ] **Multi-archetype §5 feasibility** — no 2nd high-confidence TMNT anchor exists; option (a)'s re-test may need new post-cutoff sealed volume.
- [ ] **Scope-expansion acknowledgment artifact** required if (a) or any continuation is chosen (governance, over-cap).
- [ ] **Grok review request** — draft if leaning toward (b) or undecided on the generalization question.

---

## Next actions
- **Anthony:** run the A1 edit pass on `8f6daea`; come back with time + whether it caught the Ninja-Sneak gap.
- **Cowork (on your signal):** update the worksheet with A1; draft either the (a) corrective/scope brief or the (b) Approach E evaluation + Grok request, per your call.
- **Not now:** any profiler re-run (cap exhausted, needs explicit authorization + new anchor); any git (Code/PowerShell).
