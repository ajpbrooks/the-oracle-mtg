# Phase 10c — Classifier Redesign: §3 Investigation Findings

**Created:** 2026-06-12 (Claude Code). **Branch:** `phase-10c-classifier-redesign`. **Base commit:** `fc1a38b`.
**Authoritative brief:** `phase_10c_classifier_instrumentation_redesign_brief.md` §3. **Decisions:** D10c-1, D10c-2.
**Method (10b-A standard):** every §3a claim is read from a **git-tracked, committed** artifact. The two profiler outputs are confirmed tracked via `git ls-files phase_10a_profiler_outputs/` and the worktree is clean at `fc1a38b`, so the working-tree read equals the committed content. No edits made before this observation pass.

---

## §3a — Emission-gap re-confirmation at HEAD (`fc1a38b`)

**Sources (committed):**
- `phase_10a_profiler_outputs/sos_claude_opus_4_6_20260528T172748Z.json` (SOS, 5 archetypes)
- `phase_10a_profiler_outputs/tmt_claude_opus_4_6_20260605T181351Z.json` (TMNT, 10 archetypes)

**Per-archetype field census (all 15):**

| Set | Archetype | color_pair | confidence | `archetype_type`? | `type_confidence`? | removal_density |
|---|---|---|---|---|---|---|
| SOS | Silverquill Repartee | WB | high | **absent** | **absent** | 5.0 |
| SOS | Witherbloom Infusion | BG | high | **absent** | **absent** | 2.0 |
| SOS | Prismari Opus | UR | high | **absent** | **absent** | 1.5 |
| SOS | Lorehold Flashback | RW | high | **absent** | **absent** | 4.0 |
| SOS | Quandrix Increment | GU | high | **absent** | **absent** | 1.5 |
| TMNT | WU Blink Value | WU | medium | **absent** | **absent** | 3.5 |
| TMNT | **WB Ninja Sneak** | WB | **high** | **absent** | **absent** | **4.5** |
| TMNT | WR Alliance Go-Wide | WR | high | **absent** | **absent** | 3.5 |
| TMNT | WG Counters | WG | high | **absent** | **absent** | 2.5 |
| TMNT | UB Disappear Control | UB | medium | **absent** | **absent** | 5.0 |
| TMNT | UR Artifacts | UR | high | **absent** | **absent** | 2.0 |
| TMNT | UG Mutagen Counters | UG | high | **absent** | **absent** | 1.5 |
| TMNT | BR Aggro Sacrifice | BR | low | **absent** | **absent** | 4.5 |
| TMNT | BG Disappear Food | BG | high | **absent** | **absent** | 2.5 |
| TMNT | RG Mutant Aggro | RG | medium | **absent** | **absent** | 2.0 |

Archetype object schema in both files is exactly `["name", "color_pair", "mechanic_summary", "anchor_cards", "expected_structural", "confidence"]` — **no per-archetype `low_confidence_flags` key is even emitted** (flags live only at top level; see §3b note).

### Claim (i) — No archetype object carries `archetype_type`. **CONFIRMED.**
0/15 archetype objects contain `archetype_type` or `type_confidence` (table above; both files). The classifier's output is invisible by construction.

### Claim (ii) — The type appears only in `low_confidence_flags` prose, only on ceiling-movement. **CONFIRMED — 2/15 recorded.**
Type text appears **only** in the **top-level** `low_confidence_flags` array, and **only** for the two archetypes whose color-prior ceiling moved the estimate by >1.0 slot (the old Trigger-6 condition):

- **SOS — Witherbloom Infusion** (color-prior 4.5 → ceiling 2.5 → final 2.0):
  - flag[0]: *"Archetype Witherbloom Infusion: observed removal_density 2.0 vs prior 4-5 → Infusion is a lifegain/synergy-payoff archetype requiring heavy density of lifegain enablers and Infusion payoffs, crowding out removal slots"*
  - flag[1]: *"Archetype Witherbloom Infusion: color-prior estimate 4.5, archetype type Lifegain/synergy-payoff, build-priority ceiling 2.5 → final removal_density 2.0"*
- **TMNT — BG Disappear Food** (color-prior 4.5 → ceiling 2.5 → final 2.5):
  - flag[15]: *"Archetype BG Disappear Food: observed removal_density 2.5 vs prior 4-5 → Disappear synergy-payoff classification caps removal density below color prior; BG needs creature/artifact slots for Disappear enablers and payoffs over additional removal"*
  - flag[16]: *"Archetype BG Disappear Food: color-prior estimate 4.5, archetype type Synergy-payoff, build-priority ceiling 2.5 → final removal_density 2.5"*

Exactly **2 of 15** archetypes (Witherbloom Infusion, BG Disappear Food) have any type trace; the other 13 leave none.

### Claim (iii) — WB Ninja Sneak: `removal_density 4.5`, `confidence: high`, no type, no flag. **CONFIRMED (the silent error).**
Full committed object (TMNT):
```json
{
  "name": "WB Ninja Sneak",
  "color_pair": "WB",
  ... ,
  "expected_structural": { "removal_density": 4.5, ... },
  "confidence": "high"
}
```
- `removal_density` = **4.5**, `confidence` = **high**, **no** `archetype_type`/`type_confidence`.
- **No archetype-level flag** surfaces this prior. Of the 17 TMNT top-level flags, the only ones naming "WB Ninja Sneak" are **card-level**, not archetype-prior flags:
  - flag[8] (Trigger 5 — card bridge): Turncoat Kunoichi — WB Ninja Sneak **S**, …
  - flag[9] (Trigger 5): Sally Pride — … WB Ninja Sneak **A** …
  - flag[11] (Trigger 5): Leonardo, Sewer Samurai — WB Ninja Sneak **S**, …
  - flag[13] (Trigger 3 — pseudo-removal): Uneasy Alliance **in** WB Ninja Sneak …
  - **None** is a Trigger-2/4/6 archetype flag. "Sneak" is outside the six anchors → no ceiling fired → no flag fired. A wrong-or-right-but-unaudited high-confidence removal prior (4.5) entered the output with **zero cue for the human to look.**

**§3a verdict: matches the `phase_10b_D4_findings.md` §2 baseline exactly (2/15 visible; WB silent). Proceeding to §4 — no reconciliation required.**

---

## §3b — Change-site map (verified at `fc1a38b`)

> Structural note that governs Changes 1 & 3: **flags are emitted at the top level only.** Although `profiler_output_v1.json` *defines* a per-archetype `low_confidence_flags` property (lines 91–95), no committed run populates it — Triggers 1–6 all write strings that *name* the archetype into the **top-level** `low_confidence_flags` array (e.g. `"Archetype BG Disappear Food: …"`). **Trigger 7 (Change 3) follows that same pattern** — a top-level string naming the archetype — and the §5.2 regression assertion checks the top-level array for a WB-archetype Trigger-7 entry. (We do **not** start populating the per-archetype property; that would be unrequested scope.)

### Change 1 — Emit `archetype_type` + `type_confidence` (structured, mandatory, every archetype)
| File | Site | Edit |
|---|---|---|
| `profiler/schema/profiler_output_v1.json` | archetype `items.properties` (after `confidence`, ~line 86–90) | Add `archetype_type` (enum of 7) + `type_confidence` (enum high/medium/low) property defs |
| `profiler/schema/profiler_output_v1.json` | archetype `items.required` (**line 14**) | `["name","color_pair","expected_structural"]` → append `"archetype_type","type_confidence"` |
| `profiler/validate.py` | fallback required-field loop (**lines 82–85**) | Add `archetype_type`,`type_confidence` to the `for req in (...)` tuple; (recommended) assert enum membership in fallback to mirror Draft7 |
| `profiler/prompts/profiler_prompt_v4.md` | "Your task" item 1 (**line 56**) | Add: every archetype emits `archetype_type` (one of 7 incl. `novel`) + `type_confidence` |
| `profiler/prompts/profiler_prompt_v4.md` | Worked Example 1 entry (**lines 251–273**) | Witherbloom → `archetype_type: "synergy-payoff"`, `type_confidence: "high"` |
| `profiler/prompts/profiler_prompt_v4.md` | Worked Example 2 entry (**lines 340–362**) | Lorehold → `archetype_type: "spell-velocity"`, `type_confidence: "high"` |
| `profiler/prompts/profiler_prompt_v4.md` | Worked Example 3 entry (**lines 418–439**) | Silverquill → `archetype_type: "synergy-payoff"`, `type_confidence: "high"` |

### Change 2 — Novel / none-of-the-anchors branch (W1)
| File | Site | Edit |
|---|---|---|
| `profiler/prompts/profiler_prompt_v4.md` | Step 1, after **line 187** | Add explicit `novel` branch: fits none of the six anchors (or only weakly/ambiguously) → `archetype_type:"novel"`, `type_confidence:"low"`, do not force-fit. Make the seven enum tokens explicit so the model emits the exact lowercase-hyphenated value per category. |
| `profiler/prompts/profiler_prompt_v4.md` | type→ceiling table (**lines 189–196**) | (a) Align first-row label `Lifegain / synergy-payoff` → canonical `synergy-payoff` token (ceiling 1.0–2.5 + pattern anchors unchanged). (b) Add `novel` row: **no type-ceiling applied — use color-prior-with-signals as-is, emit forced flag; do NOT silently cap or inflate** (D10c-2). |

### Change 3 — Decouple the flag from ceiling-movement (W2)
| File | Site | Edit |
|---|---|---|
| `profiler/prompts/profiler_prompt_v4.md` | "Low-confidence flags" section, after Trigger 6 (**line 236**) | Add **Trigger 7 — Archetype-type uncertainty (forced):** if `archetype_type == "novel"` OR `type_confidence == "low"`, emit a top-level flag naming the archetype, independent of ceiling-movement. Keep Trigger 6 (ceiling-movement) as a separate secondary signal. |

### Step 5 (validator) preview — sites to extend (not edited in §3/§4)
- `profiler/validate_acceptance.py` + `profiler/acceptance_manifest.json` — add the three §5 criteria (structured-field completeness N/N; WB silent-path closed; artifact discipline). **Robustness note:** the re-run may name the WB archetype differently than "WB Ninja Sneak"; the WB-silent-path check should key on the **WB color-pair** archetype (+ require `novel`/low type-confidence + a Trigger-7 top-level flag naming it), not a hard-coded name string.

---

## Flagged for the record (no scope change taken)

1. **v1 schema becomes breaking for pre-10c outputs.** Adding `archetype_type`+`type_confidence` to `required` means the OLD SOS/TMNT outputs (which lack the fields) would FAIL full Draft7 validation against the edited `profiler_output_v1.json`. Per the brief §4 this in-place edit is *explicitly directed* (not my improvisation), and validation runs only on **fresh** v4 output (which will comply). I will **verify** during Step 3 that the existing `validate_acceptance.py` A-criteria (which check specific field presence, not whole-schema conformance) and any profiler tests still pass; **if anything breaks, I STOP and flag a version-bump question** rather than improvise (per the scope-discipline note).
2. **Carry-forward #3 watch (live run).** Brief §6 — production adjacent-ratio headroom is 9.0 (vs 8.0 analysis); if the live TMNT re-run trips/nears the smoothed adj-ratio `>10` flag I surface it, not absorb it.
3. **Taxonomy discipline.** No 7th "Ninja Sneak" category added — the `novel` branch is the generalization mechanism (brief §0 / D10c-1).

---

## §4/§5 — Live TMT v4 run + gate disposition (2026-06-12)

**Run.** `claude-opus-4-6`, prompt v4 (10c-edited), schema v1, `--force-refresh`, 182 TMT cards. API 1268.5s (~21 min); input 31,690 / output 67,679 tok. **Schema validation PASS** — proves all 10 archetypes emitted the two newly-required fields (a single miss would have failed the run). Output `tmt_claude_opus_4_6_20260612T143713Z.json`; base_quality screen 181/181 pass. All three artifacts force-added + committed at **`b58471a`** (output JSON + `_screened.json` + `run_audit.log`), readable via `--committed`.

**Census (read from committed `b58471a`):**

| Archetype | archetype_type | type_confidence | id_confidence | removal_density |
|---|---|---|---|---|
| WU Sneak Blink | midrange | medium | medium | 3.0 |
| **WB Ninja Ambush** | **aggro** | **medium** | **high** | **4.5** |
| WR Alliance Aggro | aggro | high | high | 3.5 |
| WG Counter Synergy | synergy-payoff | high | high | 2.0 |
| UB Disappear Value | midrange | medium | high | 5.0 |
| UR Artifact Synergy | synergy-payoff | high | high | 1.5 |
| UG Mutagen Counters | synergy-payoff | high | high | 1.5 |
| BR Disappear Aggro | aggro | medium | medium | 5.0 |
| BG Disappear Midrange | midrange | medium | high | 4.0 |
| RG Stompy Midrange | midrange | medium | medium | 2.5 |

- Type distribution: `midrange 4 / aggro 3 / synergy-payoff 3`. type_confidence: `medium 6 / high 4`. **No `novel`, no `low`, no `control`/`spell-velocity`/`combo`.**
- `directional_priors` emitted for all 10 — **carry-forward #1 CLOSED** (first live v4 emission). No `believed_extreme=true` on any axis — **carry-forward #3 clear**.
- Non-fatal: one Haiku override fell back (`The Last Ronin` — malformed JSON); deterministic score used; 181/181 pass.

**Gate disposition (Cowork-ruled 2026-06-12; Cowork independently verified the committed artifact and confirmed the Code report):**
- **§5.1 structured-field completeness — PASS.** 10/10 emit `archetype_type` + `type_confidence`. The D-4 invisibility defect (2/15) is **closed.** This is the real win and it holds.
- **§5.2 (WB = `novel` + forced Trigger-7 flag) — IN ABEYANCE.** Not failed, **not re-spec'd by Code.** The criterion hard-coded the assumption that WB Ninja Ambush is `novel`; the data doesn't support it — the model classified it `aggro` / `type_confidence: medium`, a defensible read (Anthony ruled the 4.5 WB removal prior defensible in 10a). Failing the run on a possibly-wrong criterion would be as wrong as quietly re-defining it to pass. Held for Anthony's lived-experience labels (Rule 4).
- **§5.3 artifact discipline — satisfied** (`b58471a`). Formal manifest criterion to be added when the gate is finalized.

**The actual finding (record, per Cowork) — NOT "novel under-fired":** the model **parked its uncertainty at `medium`.** 6/10 archetypes are `type_confidence: medium`; it never used `low` or `novel`. Trigger 7 fires on `novel` OR `low`, so it fired **zero times across the six self-flagged-uncertain archetypes.** **The forced-flag safety net is inert in the exact confidence band where the model placed its doubt.** This is the substantive carry-forward, distinct from the WB-label question.

**Ship-vs-tune — gated on Anthony's lived-experience labels (Rule 4), pending:**
- Sneak/Disappear cluster → midrange/aggro ⇒ instrument validated, 0-novel correct, §5.2 was mis-specified ⇒ re-spec §5.2 to "10/10 visibility + type-accuracy ≥ threshold," then merge.
- Sneak/Disappear cluster → synergy-payoff/novel while the model said midrange/aggro at medium ⇒ confirmed force-fit-at-medium ⇒ targeted tune (e.g., extend Trigger 7 to `medium`, or recalibrate the novel branch) before any merge.

**Scope of the validated claim:** *instrument / auditability validated; novelty-detection deferred.* The `novel` branch is **NOT validated by TMNT** — it never fired, and TMNT may contain no genuinely novel type. Its definitive test is the **Marvel** run (~1 week out, fully post-cutoff → maximal novel-type pressure).

**Status:** branch `phase-10c-classifier-redesign` **HELD (not merged).** Code's next action gated on the label comparison → Cowork relays the disposition (the §5.2 re-spec, or a tune brief).
