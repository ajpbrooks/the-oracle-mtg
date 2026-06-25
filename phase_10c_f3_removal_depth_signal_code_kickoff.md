# Code Kickoff — F3 Broad Removal-Depth Signal (finalize the parked build) (2026-06-25)

**Handoff:** Cowork (drafts/owns) → Claude Code (implements). **Model: Opus 4.8** (code convention 2026-06-13). **Validator gate: REQUIRED** (oracle-validator on the "working" claim — read-only, from committed artifacts). **Briefs before code; anchors before formulas; investigation-first (§3 before §4).**

**Branch:** continue the parked **`f3-removal-depth` @ ea0c252** (`removal_depth.py` already exists there and reads broad black ≈ 6). Do NOT strand it — rebase/extend that branch in a named worktree; don't spawn an internal `.claude/worktrees/`. Confirm the worktree in the kickoff. (Git is Code/Anthony — Cowork never runs git.)

---

## §1 — Why now (the unblock)

D10c-12 ratified the ceiling-unit direction: **(ii) per-archetype-type + (c) color-pair removal FLOOR + (d) low-confidence suppression.** The **(c) floor needs a removal-DEPTH measurement per color pair** — and the §4 ceiling-*number* tuning is gated behind exactly that signal existing and being anchor-validated. Building the depth signal is the one ceilings task that is **NOT gated** (it is measurement, independently verifiable, not formula-tuning — ceilings brief §4 explicitly carves it out as the pre-gate step).

Two lived anchors now bracket what the signal must reproduce (D10c-11/12, ceilings brief F7):
- **UB — removal-DEEP** black pair: broad black removal ≈ 6–8; the flat 2.0 type-ceiling is too low (the proof case).
- **UG — removal-LIGHT** GU pair: lived in-pair removal ≈ 1.5; the 2.0 ceiling is correct-to-slightly-high.

The signal must rank UB ≫ UG. If it doesn't, it's wrong.

## §2 — Deliverable

A documented, **auditable** function that, given a set's screened pool, emits **per-color-pair removal depth** under a **broad, type-unrestricted** definition + the profiler's **1.0 hard / 0.5 pseudo** weighting convention — explicitly NOT Stage 1's instant/sorcery-gated `_detect_removal`.

Output per color pair `{X,Y}` (over pool cards whose `color_identity ⊆ {X,Y}` that pass the base_quality screen):
- `hard_depth` (Σ 1.0), `pseudo_depth` (Σ 0.5), `strict_depth` (clean unconditional only), `liberal_depth` (incl. conditional/marginal).
- A **per-card audit** (card name, the pair(s) it counts toward, bucket = hard/pseudo/excluded, weight, the matched pattern/keyword, strict-vs-liberal flag). The audit is the point: it makes the strict-vs-liberal boundary **inspectable**, not buried in a number.

## §3 — Investigation FIRST (mandatory; commit before §4)

1. **Map the parked build exactly.** Document what `removal_depth.py` @ `ea0c252` currently detects (its pattern set, weighting, how it reads the pool), and where the prior "black ≈ 6 broad" came from. State precisely what it does NOT yet catch.
2. **Reproduce the F2 trap as a guard.** Confirm Stage 1 `_detect_removal` is instant/sorcery-gated (returns False off-type) and therefore unusable for depth (it read UB black = 3, missing 8 permanent-borne sources). The depth classifier MUST be type-unrestricted; reuse `card_quality_scorer.pseudo_removal_rate` for the pseudo half.
3. **Enumerate the candidate pattern taxonomy with real pool examples**, split into:
   - **Hard, type-unrestricted:** destroy/exile target creature; deals N damage to target creature (incl. creature-borne, e.g. Repulsor Blast); −X/−X; fight/bite (e.g. Punishing Punch); edict/sacrifice-a-creature.
   - **Pseudo (0.5):** tap-down/freeze; can't-block; temporary shrink; slow/delayed (e.g. World War Hulk Saga ch. III fight); deathtouch-on-a-body (decide: count or exclude — flag it).
   - **Excluded:** combat tricks (Giant Growth), evasion, counters/draw.
4. **Surface the boundary cases for an Anthony ruling — do NOT silently lock them.** The discredited "~13" black-removal number was a **strict-vs-liberal definition** artifact (3 phantom cards + M.O.D.O.K. misread; true clean ≈ 6–8). Emit BOTH counts and list every card that flips between strict and liberal so the boundary is settled by inspection against lived play, not by Code's default.

## §4 — Implementation (after §3 committed)

- Finalize the type-unrestricted classifier (hard + pseudo) with the enumerated taxonomy; keep the pattern set in **one inspectable place** (single module, thresholds nowhere else — mirror `structural_flags.py` discipline).
- Compute per-pair depth (hard/pseudo/strict/liberal) by `color_identity ⊆ pair` over the base_quality-screen passers; recompute oracle_text/type_line/color_identity from the pool loader (the screened JSON carries `base_quality_score` but **no per-card removal flag or oracle text**).
- Run across the three calibrated sets and emit the per-pair tables + per-card audits: **SOS (6 pools), TMNT, Marvel (msh 314).**

## §5 — Validation

- **Anchor sanity (NOT tuning targets — directional checks):** Marvel **UB hard+pseudo depth ≫ UG depth**; UB lands ≈ 6–8 broad (reconciling the discredited 13 — show the delta is strict-vs-liberal, and that the 3 phantom cards are absent from `msh`/`mar` and M.O.D.O.K. is connive); UG GU depth is low (≈ lived in-pair ~1.5 as a *floor*, since pool depth ≥ what one deck runs — do not expect exact equality). If UB does not dominate UG, stop and report.
- **oracle-validator gate** on any "working"/"passes" claim — verify the **committed** audit artifact substantiates the per-pair numbers (force-add the output + audit alongside the run; they live under gitignored output dirs).
- **The strict-vs-liberal default stays an Anthony Rule-4 call** — Code presents both + the flip-list; it does not pick the canonical definition.

## §6 — Scope / OUT OF SCOPE (hard boundaries)

- **Measurement only.** Do **not** pick or tune the (c) floor formula, do **not** move any ceiling number, do **not** touch the LP, the profiler prompt, or `archetype_type` emission. Those are §4-numbers / gated.
- Do **not** reuse the i/s-gated `_detect_removal` for depth (the F2 trap).
- Do **not** infer multi-modality or emit any `multi_modal_flag` (Grok-Q3, parked/unvetted — D10c-12).
- Flag-and-stop on any scope-expansion candidate (Code role); don't improvise past this brief.

## §7 — Decisions surfaced for Anthony (fill during/after §3)

1. **Strict-vs-liberal canonical definition** — which becomes the depth number the (c) floor will read (or keep both, with the floor reading one). Ruled by inspection on the flip-list + lived play.
2. **Deathtouch-on-a-body** — counts as 0.5 pseudo-removal depth, or excluded (it's a creature, not interaction)? (Affects UG/BG-type pairs.)
3. **Activated/repeatable removal** (e.g. a tapper, a pinger) — flat 1.0/0.5, or weighted up for repeatability? (Default: flat, matching the profiler convention; flag if a card argues otherwise.)

---

**Definition of done:** §3 investigation committed; type-unrestricted depth classifier in one module; per-pair (hard/pseudo/strict/liberal) tables + per-card audits for SOS/TMNT/Marvel committed (force-added); UB ≫ UG sanity holds and the "13" reconciliation shown; oracle-validator PASS on the committed artifacts; §7 boundary cases surfaced (not silently locked). Then back to Cowork to feed the depths + lived anchors into the §4 (c)-floor design (still gated).
