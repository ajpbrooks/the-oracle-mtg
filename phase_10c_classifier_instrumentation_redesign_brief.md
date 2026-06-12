# Phase 10c — Archetype-TYPE Classifier Instrumentation Redesign

**Created:** 2026-06-12 (Cowork). **Type:** Build brief — profiler **prompt + output-schema** change (no Stage 1/2/3 LP code). Opens Phase 10c.
**Owner:** Cowork drafts; **Claude Code** implements (prompt edit + schema edit + validator extension + the live validation run); **oracle-validator** + Anthony verify.
**Recommended model:** Code on Sonnet 4.6 (extended thinking) for the edits; **Opus 4.6** for the profiler run itself (LLM-as-component — Sonnet timed out on full-set profiling, D9) and for the oracle-validator gate.
**Prereq:** Phase 10b CLOSED (10b-A `3e32e20`, 10b-B `9869284` merged; `validate_acceptance --committed HEAD` = PASS on master). **Confirm before starting** (see §8 verification).
**Gates (what this unblocks):** archetype-specific extreme-flag floors (D10b-6, deferred until the classifier is auditable) **and** any archetype-type-based transfer in re-scoped 10b-2. This is the shared upstream unblock — hence the recommended first 10c pickup (D10b-6, `phase_10b_2_transfer_prior_gate_decision.md` §5).
**Discipline:** Investigation-first — §3 (observation) before §4 (prescription). Every "passed/working" claim verified against the **committed artifact** via `validate_acceptance.py`, not a reported claim (Phase 10a A6 lesson). Cowork never runs git — exact commands in §9.

---

## §0 Why this exists

D-4 returned **NO-GO** on archetype-specific floors (D10b-6, `phase_10b_D4_findings.md`). The decisive evidence was not a missing category — it was **invisibility + false confidence**:

- The archetype TYPE is **not a structured output field.** It appears only inside build-priority flag *prose*, and only when a ceiling fired and moved the estimate >1.0 slot. Across the two committed profiler runs (15 archetypes), **only 2/15 type assignments are recorded** — the other 13 leave no trace. You cannot audit a classification the output never emits.
- The **WB Ninja Sneak silent error** is artifact-confirmed: `removal_density 4.5`, `confidence: high`, **no flag, no recorded type.** "Sneak" is outside the six anchors, so no ceiling fired, so no flag fired — a wrong high-confidence prior entered the output silently. A classifier that says "high confidence" while skipping a type it has never seen is worse than one that says "I don't know," because it removes the human's cue to look.

This is the **same trust-defect class 10b-A closed for artifacts** (reported-PASS vs actually-true), one level up: **reported-confidence vs actual-reliability.** The fix is instrumentation, not taxonomy.

**The whack-a-mole trap to avoid (state explicitly):** the tempting fix is to add a 7th "Ninja Sneak" category. The data proves that wrong — the problem is that 13/15 type assignments are invisible, not that one TMNT category is missing. The next set brings an 8th type, a 9th. Per the audit-driven-not-patch-driven lesson (D10): fix the **failure mode** (make the model show its type and flag when it doesn't know), not the single missing instance. **Resist "just add a Ninja-Sneak type."**

---

## §1 Scope / non-scope

**In scope — exactly three changes (D10b-6 §5):**
1. **Emit `archetype_type` + `type_confidence` as structured fields for EVERY archetype** — not buried in flag prose, not conditional on ceiling-movement. This alone makes the classifier auditable (15/15, not 2/15) and is the prerequisite for any future accuracy scoring.
2. **Add a "novel / none-of-the-anchors" branch (W1)** the model must select when no anchored type fits — and that **forces a low-confidence flag** regardless of ceiling movement.
3. **Decouple the flag from ceiling-movement (W2):** flag on **classification uncertainty** (`type == novel` OR `type_confidence == low`), so a novel type that gets no ceiling still surfaces.

**Plus (this session only, by Anthony's call):** pair the change with a **live profiler validation run** that also clears **carry-forward #1** (v4 `directional_priors` emission has never been exercised end-to-end). One run does both — see §6.

**Out of scope (do NOT do here):**
- **Building** archetype-specific floors. This brief makes the classifier *auditable*; it does **not** re-run D-4's accuracy measurement or unlock the floors. Those follow once a clean post-redesign run exists (§7 "what comes after").
- **Expanding the taxonomy.** No 7th category. The "novel" branch is the generalization mechanism; a longer hard-coded list is not.
- Changing the **universal** extreme-flag floors (D10b-3 locked) or any Stage 1/2/3 LP coefficient. The `min(color-prior, type-ceiling)` removal composition stays; for a `novel` type, **no ceiling is applied** (use color-prior-with-signals) **but a flag is forced** — that is precisely the WB fix.

---

## §2 What the classifier is now (grounded)

It is **not a code module** — it is an in-context reasoning procedure in `profiler/prompts/profiler_prompt_v4.md`, "Archetype build-priority constraint" (lines ~159–238, carried from v3 D10a-7):

- **Step 1 (lines 166–187)** — identify the archetype type from observable oracle-text patterns, into one of **six categories**: Lifegain/synergy-payoff, Spell-velocity, Aggro, Control, Midrange, Combo. *No "novel/none" branch exists.*
- **Step 2 (lines 198–201)** — apply the per-type `removal_density` ceiling via `min(color-prior-with-signals, type-ceiling)`.
- **Step 3 (lines 203–206)** — emit a build-priority flag **only if the ceiling moved the estimate by >1.0 slot.** Also wired into "Low-confidence flags" as **Trigger 6** (line 236).

**Output schema** (`profiler/schema/profiler_output_v1.json`): each archetype object's `required` = `["name", "color_pair", "expected_structural"]`. `confidence` (enum high/medium/low) and `directional_priors` exist but are **optional**. **There is no `archetype_type` and no `type_confidence` field anywhere.** Fallback structural validation in `profiler/validate.py` (lines ~75–90) re-checks the same required list when `jsonschema` isn't installed.

**The two weaknesses (the §3 hypotheses):**
- **(W1) Closed taxonomy, open world.** Six categories anchored to known patterns; a novel set brings novel types by construction (TMNT → "sneak"). No "none-of-these" branch → behavior on an unanchored type is undefined → on WB it defaulted to *no ceiling + high confidence.*
- **(W2) The flag fires on the wrong event.** Step 3 / Trigger 6 fire on *ceiling-movement*, not on *classification uncertainty*. A novel type that gets no ceiling produces no flag — the silent path.

---

## §3 Investigation (observation — do BEFORE §4)

This is **fast** — most is Cowork artifact re-confirmation over already-committed outputs; the baseline is the `phase_10b_D4_findings.md` §2 table. The point is to re-anchor on the exact current emission gap at the target commit before changing anything, so the change is provably a fix and not a guess.

**3a. Re-confirm the emission gap at HEAD.** Open the two committed profiler outputs (`phase_10a_profiler_outputs/sos_*172748Z.json`, `tmt_*181351Z.json`). Confirm, at the current commit, that (i) no archetype object carries an `archetype_type` key; (ii) the type appears only in `low_confidence_flags` prose and only on ceiling-movement; (iii) the WB Ninja Sneak entry still shows `removal_density 4.5`, `confidence: high`, no type, no flag. Expected: matches the D4 baseline exactly (2/15 visible). If it does **not** match, stop and reconcile — the artifacts changed since D4.

**3b. Map each of the three changes to its exact edit site.** Produce a one-page change-site map before editing:
- Change 1 (structured fields) → `profiler/schema/profiler_output_v1.json` archetype `properties` **and** `required`; `profiler/validate.py` fallback required-list; the prompt's output-contract (§"Your assignment" list ~line 56 + the JSON shape) and Worked Examples 1–3 (must now show the two new fields).
- Change 2 (novel branch) → prompt Step 1 (lines 166–187) + the type→ceiling table (lines 189–196: add a `novel` row).
- Change 3 (decouple) → prompt Step 3 (lines 203–206) + Low-confidence-flags section (new trigger or rewired Trigger 6, ~line 236).

**Deliverable of §3:** a short `phase_10c_classifier_redesign_findings.md` (or an appendix appended to this brief) with the 3a confirmation (each claim citing the committed JSON it was read from, per the 10b-A standard) and the 3b change-site map. This is the dogfood of `validate_acceptance.py`: the findings cite committed artifacts.

---

## §4 Prescription — the three changes (precise)

### Change 1 — Emit `archetype_type` + `type_confidence` as structured fields (every archetype)

**Schema** (`profiler/schema/profiler_output_v1.json`), on the archetype `items` object:
```json
"archetype_type": {
  "type": "string",
  "enum": ["synergy-payoff", "spell-velocity", "aggro", "control", "midrange", "combo", "novel"],
  "description": "Step-1 archetype-type classification (D10c-2). 'synergy-payoff' = build-around payoff engine that wants its slots for enablers/payoffs over removal (lifegain/Infusion/+1+1-counter synergy is the SOS instance; the token is generalized so it does not mis-anchor on future sets). 'novel' = fits none of the six anchored types (W1 branch). Structured + mandatory so every assignment is auditable (D10b-6)."
},
"type_confidence": {
  "type": "string",
  "enum": ["high", "medium", "low"],
  "description": "Confidence in the archetype_type assignment, distinct from `confidence` (which is identification confidence). 'low' or type=='novel' forces a low_confidence_flag (W2 decouple)."
}
```
Add **both** to the archetype object's `required` array → `["name", "color_pair", "expected_structural", "archetype_type", "type_confidence"]`. This is the load-bearing instrumentation: mandatory ⇒ 15/15 recorded, not 2/15.

**Fallback validator** (`profiler/validate.py`, the structural-check loop ~lines 83–85): add `archetype_type` and `type_confidence` to the per-archetype required-field check so enforcement holds even without `jsonschema`. (Optional but recommended: assert `archetype_type` ∈ the enum and `type_confidence` ∈ {high,medium,low} in the fallback too — the schema path already does this via Draft7Validator.)

**Prompt** (`profiler_prompt_v4.md`): in the assignment list (~line 56) and in the per-archetype emission spec, instruct: *"For every archetype, emit `archetype_type` (one of the seven values, including `novel`) and `type_confidence`."* Update **all three Worked Examples** to carry the two new fields (e.g., Witherbloom → `archetype_type: "synergy-payoff"`, `type_confidence: "high"`). The Step-1 pattern descriptions (lifegain language, Pest, Infusion, +1/+1 synergy) are unchanged — they all map to the `synergy-payoff` token.

### Change 2 — "novel / none-of-the-anchors" branch (W1)

Prompt **Step 1** (after line 187): add an explicit branch —
> *If the archetype's dominant game plan fits none of the six anchored types (or fits only weakly/ambiguously), set `archetype_type: "novel"` and `type_confidence: "low"`. Do not force-fit a novel archetype into the nearest anchor. A brand-new set is expected to contain novel types by construction.*

Type→ceiling table (lines 189–196): add a row —
| Type | Typical removal_density |
|---|---|
| **novel** | **No type-ceiling applied — use the color-prior-with-signals estimate as-is, and emit the forced novelty flag (below). Do NOT silently cap or inflate.** |

This is the exact WB fix: novel → no silent ceiling, color-prior preserved, **but the human is cued.** (Also align the existing table's first-row label — "Lifegain / synergy-payoff" — to the locked `synergy-payoff` token; the row's ceiling and pattern anchors are unchanged.)

### Change 2b — Step-1 boundary clarity for set-signature mechanics (D10c-3)

Added after the TMNT re-run: type accuracy was 8/10 against Anthony's locked labels, both misses being `synergy-payoff` read as `midrange` in the Sneak/Disappear value-engine cluster (WU Sneak Blink, UB Disappear Value), both at `medium` confidence. The model swept the whole signature-mechanic cluster coarsely. Add to **Step 1** a define-vs-ride disambiguation:

> *A set-signature mechanic (e.g. TMNT's Sneak / Disappear) appears across archetypes of different types — classify by whether the mechanic **defines** the game plan or merely **rides** it:*
> - *Dedicated **value engine** built ON the mechanic (repeated ETB re-triggers, token / Disappear / blink payoff loops as the win condition) → **`synergy-payoff`**.*
> - *Pure **combat-tempo** deck using the mechanic for evasion/value incidentally (e.g. a Ninja tribal aggro deck) → **`aggro`**.*
> - *A **value-grind** deck where the mechanic is one of several engines, not the dedicated core (lifegain / Food / removal alongside) → **`midrange`**.*
> *Worked contrast (TMNT): UB Disappear Value (Krang & Shredder token-and-free-spell engine) **defines** → synergy-payoff; WB Ninja Ambush (Ninja combat tempo) **rides** → aggro; BG Disappear Midrange (Food/lifegain value grind) → midrange.*

This is a **prompt-clarity** edit, not a coefficient/heuristic tune — it sharpens existing Step-1 guidance with a worked contrast. Heavier options (Trigger-7-to-medium, mechanic-density priors) were **rejected for now** (D10c-3): Trigger-7-to-medium fires at 2/6 precision on this run (alarm fatigue), and a density prior is N=1 calibration. Those are deferred to a post-Marvel pass with N=2.

### Change 3 — Decouple the flag from ceiling-movement (W2)

In the **Low-confidence flags** section (~line 236), add a new trigger (keep the existing ceiling-movement build-priority flag as a *separate, secondary* signal — it still has value when a real ceiling fires):

> **Trigger 7 — Archetype-type uncertainty (forced).** If `archetype_type == "novel"` OR `type_confidence == "low"`, emit: `"Archetype [NAME] — type classified as [TYPE] at [type_confidence] confidence; removal_density [Z] uses the color-prior with NO type-ceiling — verify archetype type and removal target by hand."` This trigger fires **independently of ceiling-movement** — it is the safety net that the old Trigger 6 was not.

Net effect on the WB regression case: type = `novel`, `type_confidence` = `low`, removal stays 4.5 (color-prior, honest), **and Trigger 7 forces a flag.** The silent high-confidence path is structurally impossible.

---

## §5 Validator gate (named — verifies COMMITTED artifacts)

A brief ending in a "working" claim must name its gate (discipline §7). This gate has three parts, all over committed artifacts via `profiler/validate_acceptance.py` (extend its manifest with these criteria):

1. **Structured-field completeness.** Every archetype object in the post-redesign run carries `archetype_type` ∈ enum **and** `type_confidence` ∈ {high,medium,low}. Target: **N/N archetypes** (e.g., 10/10 on a TMNT re-run), vs the old 2/15. A single archetype missing either field = FAIL.
2. **Type-accuracy vs locked labels (RE-SPEC, D10c-3).** The original "WB = `novel` + forced flag" criterion was built on a **false premise** — ground truth (Anthony, Rule 4) is that WB Ninja Ambush is `aggro`, and TMNT contains **no genuinely novel type** (0/10 by lived-experience labels in `phase_10c_tmnt_type_labeling_sheet.md`). Replaced with: on the **post-edit (Change 2b) TMNT re-run**, `archetype_type` matches Anthony's locked labels for **≥ 9/10** archetypes, improving on the pre-edit **8/10** baseline, with **no regression** on a previously-correct archetype — specifically **BG Disappear Midrange must stay `midrange`** (the over-correction risk the edit is worded to avoid). If a previously-correct archetype flips, Code **stops and reports** for adjudication rather than auto-merging (LLM-noise vs real regression). The **novel branch is NOT asserted here** — it never fires on TMNT by construction; its real validation is the **Marvel** run (§7).
3. **Artifact discipline (carry-forward #2).** The run force-adds `run_audit.log` + the `*_screened.json` alongside the output JSON (all under gitignored `phase_*_profiler_outputs/`) so the gate is mechanically checkable. `validate_acceptance --committed <ref>` must read these from the commit, not the working tree.

The **oracle-validator** subagent runs `validate_acceptance.py --committed <merge-ref>` and reads the per-criterion table as the evidence source. Do not accept a Code "PASS" report without it (Phase 10a A6 lesson).

---

## §6 The live run — clears carry-forward #1 in the same pass

Anthony's call: **pair the redesign with a live profiler validation run.** The natural choice is a **TMNT re-run** through the redesigned v4, because it simultaneously:
- serves as the **§5.2 regression test** (TMNT carries the actual WB Ninja Sneak failure case), and
- **clears carry-forward #1** — v4 `directional_priors` *emission* has never run end-to-end (TMNT priors in 10b-B were hand-authored; no API key / `oracle_cards.json` in that build env). A live TMNT run exercises generation for real, with `deck_metrics` from live Stage-1 card scoring rather than analysis axes.

**Environment requirement (Code, on Anthony's machine):** `ANTHROPIC_API_KEY` set + `oracle_cards.json` present. If either is missing, Code stops and flags — do not hand-author priors to fake the run (that would leave carry-forward #1 open and the gate un-exercised).

**Note on directional_priors when carry-forward #1 closes:** watch the production-path adjacent-ratio headroom (carry-forward #3: 9.0 live vs 8.0 analysis). Non-blocking, but if the live TMNT run trips or nears the smoothed adj-ratio >10 flag, surface it — don't silently absorb.

---

## §7 Sequencing — land BEFORE the Marvel set's first run (~1 week out)

A new **Marvel** set releases in ~1 week (Anthony, 2026-06-12). This is a hard sequencing constraint, not a nicety:

- **Land the redesign + the validating TMNT re-run this week, before Marvel drops.** Then Marvel's **first** profiler run is auditable from the start (every archetype emits a structured type; novel Marvel archetypes force flags) — instead of producing another batch of invisible/silent classifications we'd have to retro-audit.
- **Marvel is the first real post-redesign novel-type validation.** A brand-new IP set, fully post-cutoff, will contain novel archetype types by construction (even more so than TMNT). It is the ideal forward test of the W1 "novel" branch: if the branch works, Marvel's genuinely-novel archetypes land as `novel` + forced flag rather than silent force-fits.
- **What comes after (not this brief):** once a clean post-redesign run exists (Marvel, or the TMNT re-run + Marvel as N=2), **re-run D-4 to actually measure Condition A (type accuracy)** against Anthony's lived-experience labels. Only then can archetype-specific floors (D10b-6) and any archetype-type transfer (10b-2) be reconsidered. This brief delivers the instrument; the measurement is the next step.

---

## §8 Pre-start verification (Anthony / Code — Cowork never runs git)

Confirm the 10b base is clean before branching (a stale handoff bit a prior session):
```
git -C C:\dev\the-oracle-mtg log --oneline --merges -4      # expect 9869284 (10b-B), 3e32e20 (10b-A)
git -C C:\dev\the-oracle-mtg status                          # expect clean
python -m profiler.validate_acceptance --committed HEAD      # expect OVERALL: PASS
```
If any is off, stop and reconcile before opening 10c.

---

## §9 Worktree + commit commands (Cowork drafts; Anthony/Code run git)

Fresh worktree (Anthony's call; Phase 8 lesson — direct Code to the explicit worktree in the kickoff prompt so it doesn't spawn its own `.claude/worktrees/`):
```
git -C C:\dev\the-oracle-mtg worktree add ..\the-oracle-mtg-phase-10c-classifier -b phase-10c-classifier-redesign
```
Commit the brief on master (investigation/brief docs are fine on master):
```
git -C C:\dev\the-oracle-mtg add phase_10c_classifier_instrumentation_redesign_brief.md
git -C C:\dev\the-oracle-mtg commit -m "Phase 10c: archetype-type classifier instrumentation redesign brief (emit type as structured field + novel branch + decouple flag)"
```
Implementation commits land on the worktree branch; the live-run artifacts force-add per §5.3:
```
git add -f phase_10a_profiler_outputs/<tmnt_rerun>*.json phase_10a_profiler_outputs/<tmnt_rerun>*_screened.json phase_10a_profiler_outputs/<...>run_audit.log
```
Merge `--no-ff` after the §5 gate passes.

---

## §10 Decisions — RESOLVED (D10c-2, 2026-06-12)
- **Novel-branch ceiling: NO ceiling.** `novel` applies no type-ceiling — color-prior-with-signals preserved, `type_confidence: low`, Trigger-7 forced flag. A conservative novel cap was **rejected**: the WB failure was false-confidence-without-a-flag, not a wrong number (the 4.5 prior was Rule-4-defensible), and an unvalidated cap on a type we admit we don't recognize reintroduces silent error. The forced flag is the safety mechanism, not a cap.
- **Enum labels LOCKED:** `synergy-payoff, spell-velocity, aggro, control, midrange, combo, novel` (lowercase-hyphenated). One change from the first draft: `lifegain-synergy → synergy-payoff` so the token doesn't mis-anchor on non-lifegain synergy engines in future sets (generalization). These are the permanent output contract + the future D-4 accuracy-scoring key. **No Grok consult now** — the six families were already Grok-confirmed at D10a-7; the novel branch is the design's hedge against incompleteness; the rename is a labeling call. Grok's high-value moment is the post-redesign D-4 accuracy re-run on Marvel families (Cowork drafts the scoped request then).
- **Ground-truth type labels: deferred, not blocking.** The §5 gate checks the silent path is closed (forced flag), not label correctness, so the instrument ships without labels. Anthony locks lived-experience type labels per archetype when the TMNT re-run output lands (and per Marvel after seeing the set), ahead of the accuracy re-run. One label worth pinning early: Anthony's read on WB Ninja Sneak (expected `novel`) sharpens the §5.2 regression assertion — confirm at re-run time.

> Note (non-uniqueness of the uncertainty path): `novel` is not the only way uncertainty surfaces. An archetype that fits a recognized anchor *ambiguously* emits its best-guess label at `type_confidence: low`; Trigger 7 fires on low confidence regardless of `novel`, so that case is covered without an "ambiguous" enum value.

## §11 Pointers
- `profiler/prompts/profiler_prompt_v4.md` — the classifier (Step 1/2/3, lines ~159–238) + Low-confidence-flags triggers (~line 222).
- `profiler/schema/profiler_output_v1.json` — archetype object schema (the structured-field edit site).
- `profiler/validate.py` — fallback structural check (the no-jsonschema enforcement path).
- `profiler/validate_acceptance.py` + `.claude/agents/oracle-validator.md` — the committed-artifact gate + how to invoke it.
- `phase_10b_D4_findings.md` — the baseline evidence table (2/15 visible; WB silent error); §5 the redesign requirements this brief implements.
- `phase_10b_D4_archetype_type_classifier_brief.md` — the investigation framing reused here (W1/W2).
- `phase_10b_2_transfer_prior_gate_decision.md` §5 — the 10c split table (what this unblocks downstream).
- `phase_10b_decisions.md` D10b-6 — the NO-GO + redesign mandate.
