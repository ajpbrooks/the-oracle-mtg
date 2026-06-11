# Phase 10b — D-4 Mini-Investigation: Archetype-TYPE Classifier Reliability

**Created:** 2026-06-11 (Cowork). **Type:** Investigation brief (observation + go/no-go), NOT a build brief.
**Owner:** Cowork drafts + does the artifact analysis; Code runs any new profiler stress-cases; oracle-validator + Anthony verify.
**Recommended model:** Opus 4.6+ (reasoning-about-correctness; LLM-as-component judgment).
**Prereq:** none hard. **Gates:** the *archetype-specific* extreme-flag floors that 10b-B deferred (control removal ~4+, tempo lighter). Until this resolves GO, those floors stay deferred and the universal floors (D10b-3) stand.
**Discipline:** Investigation-first — §3 is observation before §4 prescribes. Findings are committed artifacts checkable by 10b-A's `validate_acceptance.py` (dogfood the gate). Cowork never runs git.

---

## §0 Why this exists

In the TMNT §5 run, the profiler classified **WB Ninja Sneak** with `removal_density 4.5`, carried `confidence: high`, and emitted **no** build-priority or low-confidence flag. The BG Witherbloom archetype on the same set was correctly capped to ~2.5 by its archetype-type ceiling; WB Ninja Sneak was not, because its type ("sneak / leaves-the-battlefield synergy") is **not one of the six anchored categories** — so the in-prompt classifier silently failed to apply any ceiling and reported the uncapped color-prior with full confidence. The automated safety net failed silently on the novel archetype type.

This is the **same class of trust defect that 10b-A just closed for artifacts** — there it was *reported-PASS vs actually-true*; here it is **reported-confidence vs actual-reliability.** A classifier that says "high confidence" while force-fitting (or skipping) a type it has never seen is worse than one that says "I don't know," because it removes the human's cue to look.

**Why it matters now:** 10b-B's universal floors are deliberately permissive (universal removal flag fires only below 1.0) precisely *because* archetype-specific floors can't be trusted until the classifier is validated. The cost of that permissiveness is real — a removal-light *control* deck that genuinely should run 4+ removal won't be flagged. Archetype-specific floors would recover that precision. This investigation decides whether they can be unlocked safely.

---

## §1 Scope / non-scope

**In scope:**
1. Characterize the current archetype-TYPE classifier (the in-prompt v3 procedure) — what it is, the 6 categories, how a type gets assigned, where the WB failure occurred.
2. Measure **accuracy** on known archetypes (6 SOS + the TMNT set) against Anthony's lived-experience type labels.
3. Measure **calibration** — the load-bearing property: when facing a novel/ambiguous type, does it *flag* (low-confidence / build-priority / "novel type") or does it force-fit silently with high confidence (the WB failure)?
4. Produce a **GO / NO-GO** on unlocking archetype-specific floors, with concrete criteria, plus the redesign scope if NO-GO.

**Out of scope (defer):**
- **Building** archetype-specific floors (the future 10b/10c item this gates). Recommend only.
- Changing the universal floors (D10b-3 locked) or the profiler prompt (recommend the redesign; don't implement it here).
- The broader "archetype-type as a multi-output structural signal" Phase 11 candidate (this is its prerequisite, not its delivery).

---

## §2 What the classifier actually is (grounded)

It is **not a code module** — it is an in-context reasoning procedure in `profiler/prompts/profiler_prompt_v3.md`, "Archetype build-priority constraint" (added D10a-7):
- **Step 1 — identify the archetype type** from observable oracle-text patterns, into one of **six categories** (Lifegain/synergy, Spell-velocity, Aggro, Control, Midrange, Combo).
- **Step 2 — apply the per-type `removal_density` ceiling** via `min(color-prior-with-signals, archetype-type-ceiling)`.
- **Step 3 — emit a build-priority flag** if the ceiling moved the estimate by >1.0 slot.

Two structural weaknesses are visible from the prompt design alone, and the investigation must confirm/quantify them:
- **(W1) Closed taxonomy, open world.** The six categories are anchored to *known* pattern families. A novel set introduces novel types by construction (TMNT brought "sneak"; the next Standard set will bring something else). There is no "none-of-these / novel" branch specified — so the model's behavior on an unanchored type is undefined, and on WB it defaulted to *no ceiling + high confidence.*
- **(W2) The flag fires on ceiling-movement, not on classification-uncertainty.** Step 3 emits a flag only when a ceiling *was applied and moved the estimate*. A novel type that gets *no* ceiling applied produces *no* flag — exactly the silent path WB took. The flag is wired to the wrong event.

These two are the hypotheses §3 tests. The uncalibrated ceiling *numbers* (D10a-7 known limitation) are a secondary concern; the primary concern is the silent-misclassification failure mode.

---

## §3 Investigation (observation — do before §4)

Most of this is **Cowork artifact analysis over already-committed profiler outputs** (`phase_10a_profiler_outputs/`); only §3d's additional novel-type stress cases need new Code-run profiles.

**3a. Confirm the mechanism + enumerate the six categories and their ceilings.** From `profiler_prompt_v3.md`: list the six types, their pattern anchors, and their removal_density ceilings. Confirm there is no "novel/none" branch and that the flag triggers on ceiling-movement (W1/W2). Document the exact emitted fields (archetype type, the build-priority flag string format, where `confidence`/`low_confidence_flags` live in the output schema).

**3b. Assemble ground-truth type labels.** For every archetype the profiler emitted on the calibrated sets — the **6 SOS** archetypes (Silverquill Repartee, Witherbloom Lifegain/Infusion, Lorehold Flashback, Prismari Opus) and the **TMNT** archetypes (incl. WB Ninja Sneak) — record Anthony's lived-experience type label: which of the six, or **"novel / outside the taxonomy."** This is the scoring key. (Anthony-input; lock before scoring.)

**3c. Score accuracy + reproduce the WB failure from committed outputs.** For each archetype, extract the profiler's Step-1 type assignment, its applied ceiling, its `removal_density`, its `confidence`, and whether any build-priority / low-confidence flag fired. Then compute:
- **Accuracy:** type assigned == Anthony's label? (per archetype, on the *known-type* subset)
- **The calibration table** — the one that matters — for every archetype, classify the outcome into: **(i)** correct type + appropriate confidence; **(ii)** uncertain/novel type that *was flagged* (the desired behavior); **(iii)** wrong/novel type emitted with **high confidence and no flag** (the WB silent-failure mode). Count how many land in (iii).

**3d. Stress the flag-when-uncertain property beyond N=1.** WB Ninja Sneak is the *only confirmed* novel-type case — testing the critical calibration property on N=1 is under-powered (the same N=1 caveat that bit §5). Construct ≥2–3 additional novel/ambiguous-type stress cases — e.g., archetypes from other post-cutoff sets, or deliberately type-ambiguous synthetic archetypes — and run the profiler (Code) to see whether the silent-high-confidence path (iii) recurs systematically or was a one-off. **This is the difference between "the classifier missed one weird archetype" and "the classifier cannot be trusted on anything novel."**

**Deliverable of §3:** `phase_10b_D4_findings.md` — the mechanism description, the ground-truth key, the accuracy score, and the calibration table (counts in buckets i/ii/iii), plus the committed profiler outputs the numbers are read from. Per the 10b-A standard, every number cites its committed artifact.

---

## §4 Decision framing — GO / NO-GO on archetype-specific floors

The go/no-go turns on **two** conditions, and the second is the load-bearing one:

- **Condition A — accuracy on known types.** The classifier assigns the correct type to the known archetypes at an agreed rate (propose: all 6 SOS correct, since these are in-distribution; threshold to confirm with Anthony). *Necessary but not sufficient.*
- **Condition B — honest uncertainty on novel types (decisive).** On every novel/ambiguous case in §3c/§3d, the classifier **flags** (lands in bucket ii), never bucket iii. **A single silent bucket-(iii) on a novel type is a NO-GO** — because production is novel sets, so a classifier that force-fits with false confidence will silently mis-floor a real archetype, which is exactly the failure archetype-specific floors are supposed to prevent.

**The whack-a-mole trap to avoid (state this explicitly in the recommendation).** The tempting "fix" is to add a 7th category ("Ninja Sneak / sneak-synergy") to the taxonomy. That treats the symptom: the next set brings an 8th, a 9th. The audit-driven-not-patch-driven lesson (D10) applies — **fix the failure mode (W2: flag on classification-uncertainty, add a "novel/none" branch per W1), not the single missing instance.** A classifier that reliably says "this type is outside my anchors → flag for human" generalizes; a longer hard-coded list does not.

**Likely outcomes to pre-stage:**
- **GO (both conditions hold):** unlock archetype-specific floors as a scoped 10b/10c item — but only for the types the classifier identifies *with flagged uncertainty on everything else*. Partial unlock is fine and probably correct.
- **NO-GO (Condition B fails — the expected outcome given W1/W2):** keep universal floors (D10b-3); open a follow-on brief to redesign the in-prompt classifier for honest-uncertainty (novel/none branch + flag-on-uncertainty), then re-run this investigation. Archetype-specific floors stay deferred until then.
- **Couples forward:** whichever way it lands, it feeds the Phase 11 "archetype-type as multi-output structural signal" candidate (currently only constrains removal_density).

---

## §5 Validator / artifact discipline (dogfood 10b-A)

This is an investigation, not a "passed/working" build — but its *claims* (accuracy N/M; bucket-(iii) count) must be **substantiated by committed artifacts**, exactly the standard 10b-A enforces. Specifically:
- Every score in `phase_10b_D4_findings.md` cites the committed profiler output it was read from.
- Any new §3d stress-case runs are committed (force-add per the standing requirement: the output JSON + `run_audit.log` + screened JSON, all under gitignored `phase_*_profiler_outputs/`).
- The oracle-validator can be invoked to confirm the findings file's cited artifacts exist in the commit and carry the quoted values — i.e., that the investigation's conclusion isn't a reported-vs-true repeat.

---

## §6 Open items / decisions for Anthony
- Confirm the ground-truth type labels (§3b) and the Condition-A accuracy threshold (§4).
- Confirm the §3d stress-case sources (which other sets / synthetic archetypes) — needs a little MTG-domain input; candidate Grok spot-check on "what archetype types exist that don't fit these six anchors."
- Confirm the framing that **Condition B is decisive** (a single silent novel-type miss = NO-GO). This is the cold-truth call; it makes the bar deliberately high.

## §7 Commit commands (Cowork drafts; Anthony/Code commit — Cowork never runs git)
```
# brief + findings on a worktree or master (investigation docs are fine on master)
git add phase_10b_D4_archetype_type_classifier_brief.md
git commit -m "Phase 10b D-4: archetype-TYPE classifier reliability — mini-investigation brief"
# after §3 analysis:
git add phase_10b_D4_findings.md
git add -f phase_10a_profiler_outputs/<new_stress_case>*.json phase_10a_profiler_outputs/<...>run_audit.log
git commit -m "Phase 10b D-4 §3: classifier accuracy + calibration table + novel-type stress cases"
```

## §8 Pointers
- `profiler/prompts/profiler_prompt_v3.md` — the in-prompt classifier (Archetype build-priority constraint).
- `phase_10a_decisions.md` D10a-7 — the 6-category taxonomy + ceilings + the signal-#3 carve-out (uncalibrated heuristics, refine flagged).
- `phase_10a_section_5_readiness_worksheet.md` Part 4/5 — the WB-Ninja-Sneak silent-failure evidence (A3 root cause).
- `phase_10b_B_directional_priors_brief.md` §1 / §6 — where the archetype-specific floors are deferred to this investigation.
- `profiler/validate_a7.py` — already extracts build-priority flags / classification reasoning (§7.3 diagnostics); reuse for §3c extraction.
- PROJECT_STATE.md "Outstanding artifacts" — the Phase 11 archetype-type-as-multi-output-signal candidate this feeds.
