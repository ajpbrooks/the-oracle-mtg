# F3 broad removal-depth signal — STOP-AND-REPORT (2026-06-19, Claude Code)

> **⚠ SUPERSEDED 2026-06-25 — see `phase_10c_f3_removal_depth_s4_results.md` (finalized) + `phase_10c_f3_removal_depth_s3_investigation.md`.** This stop-and-report fired against the **"~13" anchor, since discredited** (D10c-11/12; ceilings-brief correction). The "13" is the **liberal-weighted B-in-`ci` (14.0)**; the corrected anchor is the **strict band 6–8**, which the parked build's reading of 6/8 already hit. The signal was near-correct; it "failed" a bad target. The §4 finalize adds the strict/liberal split + per-card audits and shows the reconciliation from data — including that the "missed" cards below are NOT phantom (they are real `mar` bonus-sheet sources; M.O.D.O.K. has a real static anthem). Retained as audit trail; the analysis below reflects the 2026-06-19 understanding, not the current one.

**Status (2026-06-19, historical): built + ran; PRIMARY PROOF NOT MET → stopped per brief, did NOT tune. Awaiting Cowork decision. NOT merged.**

Module `removal_depth.py` (branch `f3-removal-depth`) implements the F3 signal exactly as specified:
adapt the project's existing removal patterns, **drop the instant/sorcery type gate**, keep it conservative,
reuse the pseudo half. Per-pair depth = Σ over screened-pool cards with `color_identity ⊆ {X,Y}`
(colorless incl.) that pass the base_quality screen of {1.0 hard + 0.5 pseudo}. Screen membership is read
from `passes_base_quality_screen` (a field read — no screen recompute, no refactor).

## The miss
F2 anchor: Marvel (msh) UB **black removal ≈ 12–13** broad (vs Stage-1-narrow 3). The faithful
type-gate-drop reproduces the *direction* (narrow→broad) but only **half the magnitude**:

| cut | broad (this signal) | narrow Stage-1 | F2 anchor |
|---|---|---|---|
| mono-black (`ci=={B}`) | **6** (2 creature, 0 other-perm, 4 I/S) | 3 | 13 (7/1/5) |
| B-in-`ci` (incl. gold) | **8** | 3 | ~13 |
| UB pair depth (weighted) | **5.5** | — | — |

Per-pair depth (msh, provisional — all pairs under-read for the same reason):
WB 11.0 · WR 8.5 · WG 8.0 · BG 8.0 · BR 7.5 · WU 6.5 · **UB 5.5** · RG 5.0 · UG 3.5 · UR 3.0.

## Root cause — pattern VOCABULARY, not the type gate
- **Not a data/code bug.** Re-run against `oracle_cards.json` (F2's exact source) ties the marvel file:
  B-in-`ci` broad = 8 both; mono-black = 6 both. The gap is independent of card-data source.
- **Not the type gate.** Dropping it is necessary (3→6/8) but not sufficient.
- The project's `_REMOVAL_PATTERNS` are **tight exact-phrase** matchers (`destroy target … creature|permanent`,
  `destroy all creatures`, `deals N damage to target creature`). They miss the phrasing families that carry
  Marvel's permanent-borne + mass removal. The **genuinely-missed black sources** (full text verified),
  which reconcile 6 → ~13 and so **corroborate F2's recount**:

  | card | ci | family the patterns miss |
  |---|---|---|
  | Massacre Girl | B | mass "each other creature gets -1/-1" sweeper |
  | M.O.D.O.K. | B | static "creatures your opponents control get -1/-1" |
  | Extinction Event | B | mass "exile **each** creature with mana value…" |
  | No Mercy | B | trigger-based, non-targeted "…**destroy it**" |
  | Bullseye, Death Dealer | BR | "deals 2 damage **to any target**" (patterns are creature-only) |
  | The Coming of Galactus | BG | "destroy **up to one** target **nonland permanent**" |
  | Thanos, the Mad Titan | WUBRG | mass "**destroy each** other creature with mana value…" |
  | The Ruinous Wrecking Crew | BR | edict "each player **sacrifices** a creature" (no destroy/exile verb) |

- **Correctly excluded (low false-positive — a feature, not the bug):** graveyard recursion
  (Moonstone, Baron Zemo, Grim Reaper, Winter Soldier), sac-for-value (Kingpin's Enforcers, Deadly Dispute),
  death-triggers (Agents of HYDRA), face-drain (Doom Reigns Supreme), mind-control (Construct a Cosmic Cube),
  and small −2/−2 combat tricks (Widow's Bite — the project's own ≥−3 pseudo convention).

## Recommendation (Cowork decision; out of scope for this implementation pass)
The fix is a **deliberate, reviewable expansion of the removal pattern vocabulary** (mass/`each [other] creature`,
`up to one target`, `nonland permanent`, trigger-`destroy it`, static `−N/−N` anthems, `damage to any target`,
edicts), re-checked against the same F2 anchor. Per the brief ("don't tune to fit; STOP and report"), I did
**not** build that broader vocabulary — it is a pattern-set design change, not a type-gate drop, and carries
false-positive risk. Alternatively, ratify that F2's "13" used a looser definition and re-baseline. Either way
this is the §4-adjacent definition call, gated on Cowork.

## Scope confirmation
Instrumentation only. **Nothing** in the ceiling/prompt path was touched: `profiler/prompts/profiler_prompt_v4.md`
(type→ceiling table), the `min()`/`final_removal` composition, and all ceiling numbers are unchanged. New files
only: `removal_depth.py`, this note.
