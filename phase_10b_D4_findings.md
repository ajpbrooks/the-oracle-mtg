# Phase 10b — D-4 Findings: Archetype-TYPE Classifier Reliability (§3)

**Created:** 2026-06-11 (Cowork). **Source:** §3 analysis over the two committed profiler outputs on master — `phase_10a_profiler_outputs/sos_..._172748Z.json` (5 archetypes) + `tmt_..._181351Z.json` (10 archetypes). **Method:** extracted each archetype's emitted `removal_density`, `confidence`, and any build-priority/type flag from `low_confidence_flags`. **Status:** §3a–§3c complete (artifact analysis); §3d (novel-type stress cases) needs a Code/API profiler run — not runnable in this env.

---

## §1 Mechanism — confirmed, and worse than hypothesized

The archetype **type is not a structured output field.** Each archetype object carries `name, color_pair, mechanic_summary, anchor_cards, expected_structural, confidence` — **no `archetype_type`.** The type appears *only* in the prose of a `low_confidence_flags` entry, and *only* when the build-priority ceiling fired and moved the estimate >1.0 slot (v3 Trigger 6, weakness W2). When no ceiling fires, the type the classifier assigned is **never recorded anywhere.**

Consequence: **the classifier's Step-1 type assignment is invisible for the majority of archetypes.** You cannot audit what it decided. This is a stronger failure than W1/W2 predicted — it's not just that novel types go unflagged; it's that *most* type assignments (novel or not) leave no trace in the output.

## §2 The data — 15 archetypes, 2 visible classifications

| Set | Archetype | removal | conf | Type recorded? | Bucket |
|---|---|---|---|---|---|
| SOS | Silverquill Repartee | 5.0 | high | — none | unauditable |
| SOS | **Witherbloom Infusion** | 2.0 | high | **Lifegain/synergy-payoff, ceiling 2.5** | **(i) visible+correct** |
| SOS | Prismari Opus | 1.5 | high | — none (spell-velocity per v3, but no flag) | unauditable |
| SOS | Lorehold Flashback | 4.0 | high | — none | unauditable |
| SOS | Quandrix Increment | 1.5 | high | — none | unauditable |
| TMNT | WU Blink Value | 3.5 | medium | — none | unauditable |
| TMNT | **WB Ninja Sneak** | **4.5** | **high** | **— none** | **(iii) SILENT ERROR** |
| TMNT | WR Alliance Go-Wide | 3.5 | high | — none | unauditable |
| TMNT | WG Counters | 2.5 | high | — none | unauditable |
| TMNT | UB Disappear Control | **5.0** | medium | — none | **likely silent inconsistency** |
| TMNT | UR Artifacts | 2.0 | high | — none | unauditable |
| TMNT | UG Mutagen Counters | 1.5 | high | — none | unauditable |
| TMNT | BR Aggro Sacrifice | 4.5 | low | — none (flagged weak identity, not type) | unauditable |
| TMNT | **BG Disappear Food** | 2.5 | high | **Synergy-payoff, ceiling 2.5** | **(i) visible+correct** |
| TMNT | RG Mutant Aggro | 2.0 | medium | — none | unauditable |

**Calibration buckets:** (i) visible + correct type/cap = **2** (Witherbloom, BG Disappear). (ii) novel/ambiguous *flagged* = **0**. (iii) confirmed silent high-confidence error = **1** (WB Ninja Sneak — 4.5 uncapped, vs the §5-defensible ~3.0). Unauditable (type unrecorded) = **12**.

## §3 Two damning specifics

1. **WB Ninja Sneak reproduced exactly (bucket iii).** removal 4.5, `confidence: high`, no build-priority flag, no recorded type. The novel "sneak" archetype type isn't in the six anchors → no ceiling → no flag → a wrong high-confidence prior entered the output silently. The §0 failure is real and artifact-confirmed.

2. **The two "Disappear" archetypes got opposite treatment with no recorded reason.** BG Disappear Food was capped to 2.5 (Synergy-payoff, flag fired). UB Disappear Control was left at **5.0, uncapped, no flag.** Either UB is legitimately a Control type (removal-heavy is fine) **or** it's a second silent inconsistency — and **you cannot tell which, because the type isn't recorded.** That ambiguity is itself the finding: the instrument can't be audited.

## §4 Verdict — NO-GO on archetype-specific floors (decisive)

- **Condition A (accuracy on known types): UNMEASURABLE.** The type is recorded for only 2/15 archetypes. You cannot score classification accuracy on an output that doesn't emit the classification. The 2 visible cases are both correct — but n=2, both cases where a cap happened to fire.
- **Condition B (honest uncertainty on novel types): FAILS.** Zero novelty flags fired across 15 archetypes. One confirmed silent high-confidence error (WB) and one likely silent inconsistency (UB vs BG Disappear). The safety net does not exist — the flag is wired to ceiling-movement (W2), not to classification uncertainty.

Per the brief's decisive rule — *a single silent high-confidence miss on a novel type is a NO-GO* — this is a NO-GO with margin. **Archetype-specific extreme-flag floors stay deferred** (the universal D10b-3 floors stand). And the corollary holds: **10b-2 transfer priors cannot lean on the archetype-type ceilings either**, because those ceilings are assigned by an uninstrumented, unauditable classifier.

## §5 Redesign requirements (the fix is instrumentation + honest-uncertainty, NOT more categories)

The whack-a-mole trap (add a 7th "Ninja Sneak" category) is confirmed wrong by the data — the problem isn't the missing TMNT category, it's that **13/15 type assignments are invisible.** The redesign:

1. **Emit `archetype_type` + `type_confidence` as structured fields for EVERY archetype** (not buried in flag prose, not conditional on ceiling-movement). This alone makes the classifier auditable and is the prerequisite for *any* future accuracy scoring.
2. **Add a "novel / none-of-the-anchors" branch (W1)** that the model must select when the archetype fits no anchored type — and that **forces a low-confidence flag** regardless of ceiling movement.
3. **Decouple the flag from ceiling-movement (W2):** flag on *classification uncertainty*, so a novel type that gets no ceiling still surfaces.

Only after (1)–(3) ship can D-4 be re-run to actually *measure* Condition A, and only then can archetype-specific floors (and any archetype-type transfer in 10b-2) be reconsidered.

## §6 Remaining work / caveats
- **§3d novel-type stress cases NOT run** — they need a Code/API profiler run (no API key / `oracle_cards.json` in this env). But the core verdict does **not** depend on them: the non-auditability (2/15 visible) + the confirmed WB silent error are established from committed artifacts. Stress cases would add breadth to an already-decisive NO-GO.
- **§3b ground-truth type labels (Anthony) not strictly needed for the verdict** — you can't be wrong about accuracy on a classification that isn't emitted. They'd matter for the *post-redesign* re-run.
- This is **N=2 sets / 15 archetypes** from two committed runs; both runs are the v3 prompt lineage. The redesign (instrumentation) should land before the next set's run so that run is auditable from the start.

## §7 Commit (Cowork drafts; Anthony/Code commit)
```
git add phase_10b_D4_findings.md
git commit -m "Phase 10b D-4 §3: classifier is non-auditable (2/15 types recorded) + WB silent error confirmed -> NO-GO on archetype floors; redesign = instrument + novel-branch + decouple flag"
```
