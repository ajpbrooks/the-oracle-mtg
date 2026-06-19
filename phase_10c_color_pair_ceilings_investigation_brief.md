# Color-Pair-Aware Removal Ceilings — Investigation Brief (2026-06-14)

**Status: INVESTIGATION-ONLY this round (Anthony 2026-06-14).** Capture the finding + design space; **implementation is deferred** until the ceiling numbers can be anchor-validated across SOS / TMNT / Marvel (ideally after Anthony has played Marvel sealed). This is the **lead post-Marvel item** (D10c-9) and un-defers the archetype-specific-floor work (D-4 / D10b-6) that was gated on N=2 data.

## The finding (D10c-9, triangulated)
The classifier assigns an archetype **type**, and the type imposes a removal-density **build-priority ceiling** (synergy-payoff ≈ 2.5), composed with the color-prior as roughly `final_removal = min(color_prior, type_ceiling)`. On Marvel, **UB Villain Connive** classified `synergy-payoff` — and that type is **correct** (the connive engine is real; Anthony Rule-4 + Grok agree). But the uniform ceiling cut its removal from a **6.0 color-prior to 2.0**. Cowork + Grok + the data converge: UB has **12 main-set black removal cards** (no bonus-sheet crutch) → a UB deck wants **3–4 removal AND the payoffs**. **The bug is the color-blind ceiling, not the type.** Secondary signal: WG midrange at 2.5 removal also looks low. → the ceiling should be **color-pair / removal-depth aware**, not a single per-type constant.

## §3 — Investigation (observation before any formula)
1. **Map the current mechanism exactly.** Locate the type→ceiling table in `profiler/prompts/profiler_prompt_v4.md` and the `min()` composition with the color-prior. Document precisely how `final_removal` is produced and where a flat per-type constant enters.
2. **Define "removal depth" per color pair, from data.** A measurable signal off the screened pool (cards already carry `base_quality`): the count / quality of removal available to the pair. UB = 12 main-set removal is the kind of number this must read. Decide the operationalization (what counts as removal; quality threshold).
3. **Design space (enumerate; do NOT pick a formula yet):** (a) a removal-depth term that *raises* the ceiling when the pair is removal-rich; (b) per-color-pair ceiling priors; (c) keep the type ceiling but compose it with a **color-pair removal floor** so a removal-deep pair is never cut below what it actually has; (d) **[from D10c-10]** treat a **low-confidence type-fit** like `novel` — *suppress* the type-ceiling (revert to the color-prior) rather than apply the weakly-matched anchor's cap. (Evidence: the synthetic chaos Run-1 force-fit applied synergy-payoff's low-removal ceiling to a non-synergy deck — wrong-by-default, flagged. A low-confidence fit is, by definition, a weak anchor match.) Each must respect **anchors-before-formulas**.
4. **Assemble the anchor set for eventual validation:** SOS (6 pools, lived) + TMNT (lived) + Marvel (spoiler — strengthens once Anthony plays it). The UB finding **motivates** the change; the **numbers** require ≥2–3 clean anchors per the Phase 8 "unvalidated structural targets" lesson.

## §4 — Implementation: DEFERRED (gate before building)
Do **not** tune a color-pair-aware ceiling formula off the UB N=2 proof case alone — that is the Phase 8 unvalidated-target anti-pattern, compounded by Marvel's spoiler-derived (not lived) labels. **Implementation gate:** a validated removal-depth signal + ceiling numbers checked against the SOS / TMNT / Marvel anchors (ideally post Anthony's lived Marvel play). When that clears, this becomes a normal investigation→fix Code phase with its own validator gate.

## Scope / discipline
Investigation landing-pad only this round. The finding is recorded (D10c-9); this brief holds the design space so it isn't re-derived later. **Briefs before code; anchors before formulas; cold truth over optimism** — the UB finding is real and well-grounded, but N=2 + spoiler labels mean the *formula* waits for evidence.

---

## §3 FINDINGS — Cowork investigation homework (2026-06-16, non-gated half)

Executed the §3 investigation steps that do **not** require lived Marvel play. No formula picked; §4 stays gated.

### F1 — Mechanism mapped exactly (`profiler/prompts/profiler_prompt_v4.md`)
The "Archetype build-priority constraint" section composes two upper bounds:
- The **color-prior-with-signals** estimate is itself an UPPER BOUND (prompt: "The color prior is an UPPER BOUND").
- The **type→ceiling table** (prompt rows): `synergy-payoff` 1.0–2.5 *regardless of color prior*; `spell-velocity` 1.5–3.0; `aggro` color-prior−1.0; `control` color-prior or higher; `midrange` match color-prior; `combo` 1.0–2.0; `novel` **no ceiling**.
- **Composition (Step 2):** `final_removal = min(color_prior_estimate, type_ceiling)`. So `final` is the **minimum of two upper bounds**, with no floor anywhere. For a removal-deep pair that classifies to a low-ceiling type, the `min()` silently discards the pair's actual removal access. This is the exact bug locus: the ceiling is a flat per-type constant with **no color-pair / removal-depth input**.

### F2 — UB proof case independently CONFIRMED + the operationalization trap exposed
Independent recount over the committed 314-card screened pool (`msh_*150313Z_screened.json`), joined to `oracle_cards.json`, base_quality-screen passers only:
- **Stage 1 `_detect_removal` (the existing classifier): Black = 3.** Reason: `_detect_removal` returns False for any card whose type_line lacks "Instant"/"Sorcery" (verified in `stage1_card_loader.py`). It is an **instant/sorcery-only** flag by design.
- **Broad definition (removal patterns on *any* card type + pseudo-removal): Black = 13** — 7 creature-borne, 1 other-permanent, 5 instant/sorcery. This **matches D10c-9's "~12 main-set black removal"** (13 includes the `mar` slice; main-set-only ≈ 12) — independent confirmation, not contradiction.
- **Load-bearing consequence:** **8 of UB's 13 black removal sources sit on permanents** the Stage 1 flag ignores. A removal-depth signal that naively reused `is_removal` would read UB as removal-*shallow* (3) and **fail to fix the very bug it targets.** → The depth signal MUST use a broad removal definition (permanent-borne + activated + pseudo), NOT Stage 1 `is_removal`. The pseudo half already exists (`card_quality_scorer.pseudo_removal_rate`); the creature/permanent-borne half needs a (small) pattern set, type-unrestricted.

> **⚠ CORRECTION (2026-06-19, Cowork — supersedes the "~13" number above).** The F3 build (`removal_depth.py`, branch `f3-removal-depth`) read UB/Marvel black ≈ **6** broad, not ~13. Cowork verification: the "~13" is NOT a clean anchor — a reconciliation attempt cited 3 cards that are **not in Marvel** (Massacre Girl, Extinction Event, No Mercy) and one misread (M.O.D.O.K. is connive). Independent full-pool scan: **genuine clean black removal ≈ 6–8** (Dark Deed, Hour of Defeat, Killmonger, The Coming of Galactus, Thanos + conditional/marginal). The 6-vs-13 gap is a **strict-vs-liberal definition** choice (whether conditional/marginal sources count) — the very operationalization F3/§4 must pin down, and it wants **lived Marvel anchors**, not spoiler text. Real missed *families* (mass / up-to-one destroy / sac-then-destroy / damage-to-any) are legit and warrant vocab expansion **to a lived-validated target, not the discredited 13.** Treat the UB ceiling-bug magnitude as "6–8 vs the 2.0 cut" (still likely too aggressive), not "13 vs 2.0", until lived play settles it.

### F3 — Operationalization decision (proposed, for §4)
**Removal depth of a color pair {X,Y}** = Σ over pool cards with `color_identity ⊆ {X,Y}` that pass the base_quality screen of { 1.0 per hard-removal source, 0.5 per pseudo-removal source }, where "removal source" is detected **type-unrestricted** (the broad F2 definition), so it shares the profiler's own 1.0/0.5 counting convention but not its instant/sorcery gate. Recompute from the pool via the loader — the screened profiler JSON carries `base_quality_score` but **no per-card removal flag**, so depth cannot be read off the profiler output.

### F4 — Design-space assessment (the brief's 4 options, against F1–F3)
- **(a) depth term that *raises* the ceiling when removal-rich** — viable; directly addresses F1's no-floor problem. Needs the F2-broad depth signal or it under-reads.
- **(b) per-color-pair ceiling priors** — higher maintenance (10 pairs × per-set); redundant with (a) if depth is measured rather than hand-set. Lower priority.
- **(c) keep type ceiling but compose with a color-pair removal *floor*** — strongest structurally: `final = clamp(color_prior_estimate, floor=f(depth), ceiling=type_ceiling)` so a removal-deep pair is never cut below what it actually has. Converts the F1 "min of two upper bounds, no floor" into a bounded interval. **Recommended primary candidate** for §4 (numbers still gated).
- **(d) low-confidence fit → suppress the type-ceiling (treat like `novel`)** — orthogonal and cheap; addresses D10c-10 Finding-2 (a weak anchor match still applies that anchor's cap). Pairs well with (c): (d) handles ambiguous *type*, (c) handles removal-deep *pair*. Can ship independently.

### F5 — Anchor set assembled (emitted `removal_density` baseline; lived-actual = the validation target)
| Set | Pairs w/ lived ground truth | Emitted removal_density (by pair) |
|---|---|---|
| SOS | **6 lived decks** (gold anchor) | WB 5.0 / BG 2.0 / UR 1.5 / RW 4.0 / GU 1.5 (v2/v3-era output, no `archetype_type` field) |
| TMNT | **7-1 WB sneak deck lived** + pools | WB-aggro 4.5, WG/UB/UR-synergy 2.0, UG 1.5, BG/RG-mid 4.5/2.5, WU-synergy 2.5, WR-aggro 3.5, BR-aggro 4.5 |
| Marvel | **none yet (spoiler only)** — upgrades post 6/19–6/23 | UB-synergy 2.0 (the proof case), WG-mid 2.5 (secondary low flag), rest per `msh_*150313Z` |

§4 gate is unchanged: do not fit ceiling numbers until the F3 depth signal is built and checked against ≥2–3 clean **lived** anchors. SOS (6) + TMNT (1) give a real start now; Marvel becomes a true anchor only after lived play. Recommended §4 entry when pulled: build the F3 broad depth signal first (independently verifiable, not formula-tuning), then evaluate candidate (c)+(d) against the lived anchors.
