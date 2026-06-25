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

---

## LIVED MARVEL UPDATE (2026-06-25, Cowork — D10c-11)

Anthony played Marvel sealed (6/23–6/25) and filled `marvel_lived_label_capture_worksheet.md` before re-reading the model output. Full adjudication in `phase_10c_decisions.md` D10c-11. Net for this brief:

### F5 — Marvel anchor upgraded: spoiler → LIVED (partial)
The F5 table's "Marvel — none yet (spoiler only)" row is **superseded** for three pairs:
- **UB-synergy 2.0 — LIVED-CONFIRMED.** Lived type = `synergy-payoff`; Anthony's read ("prioritizes enablers and payoffs over pure removal density") matches the model. The proof case for the whole brief now has a lived anchor, not just spoiler text. (Still subject to the F2-CORRECTION caveat: the *magnitude* of UB's removal depth is "6–8 vs the 2.0 cut," to be pinned by the F3 broad depth signal — lived play confirms the *direction* and the type, not a specific depth number.)
- **WU — lived `control`, wants MORE removal** than the model's synergy-payoff/2.5. New consequential nudge (lived wants the ceiling raised).
- **WG — lived `synergy-payoff`, wants LESS removal** than the model's midrange/2.5. New consequential nudge (lived wants the ceiling lowered).

WU↑ and WG↓ point opposite directions — there is **no systematic ceiling bias**, just two pairs to nudge in opposite directions. The other 7 Marvel pairs are lived-aligned or cosmetic (token differs, removal# already matches): WB/BR/BG carry emitted removal 4.5 = Anthony's fair/grindy reads; UG reversed to agree at 2.0; WR/UR are low-removal either way; RG agrees. **Zero clear misses across all 10.**

### F6 — Multi-modality: the ceiling object itself may be mis-specified (Anthony, FLAGGED framework-relevant — NOT yet adopted)
Anthony's lived observation: Marvel deliberately makes all 10 pairs playable AND most pairs support **more than one archetype** depending on the engine/payoff cards opened (BR aggro *or* midrange; WU control *or* value-synergy). Consequence for this brief's design space:
- A **single removal ceiling per color pair is the wrong object — even the type-aware version (option b)** — because a multi-modal pair has no single type, so any per-pair-or-per-type constant is a mode-average that fits no actual build.
- This **elevates option (c)** — compose the type ceiling with a measured floor — and argues the whole bound should be **build-conditional**: derive removal expectation from the engine/payoff cards *actually in the build*, not the pair label. Option (c)'s `clamp(color_prior, floor=f(depth), ceiling=type_ceiling)` is the closest current candidate but `f(depth)` (and arguably the ceiling) should read the build's payoff density, not just pair-level removal depth.
- It also reframes D10c-10 Finding-2 / option (d): a low-confidence *type* fit is often a **multi-modal pair** the classifier can't collapse — so suppressing the type-ceiling (treat like `novel`) is more principled than forcing a mode.

**Discipline:** F6 is a sealed-MTG framework assumption (changes what the ceiling *is*). It is **logged, not adopted** — wants validation and a Chat/Grok pass before it reshapes §4. §4 implementation gate otherwise **UNCHANGED**: build the F3 broad depth signal first, then evaluate (c)+(d) against lived anchors (SOS 6 + TMNT 1 + now Marvel UB/WU/WG lived).

> **F6 RESOLVED 2026-06-25 (D10c-12).** Vetted via `phase_10c_ceilings_multimodality_review_request_2026-06-25.md` (Grok + Cowork triangulation + Anthony Rule-4). Outcome: ceiling unit = **(ii) per-archetype-type + (c) floor + (d) low-conf suppression**; build-conditional **(iii) deferred** on circularity; **F6 informs, does not block** §4. So this brief's §4 plan stands: build the F3 broad depth signal, then evaluate (c)+(d) numbers against lived anchors. New lived anchor incoming: Grok-Q1 removal-count deltas on Anthony's lived **BR + WU** 23s.

---

## F7 — First lived removal-DEPTH anchor: UG (2026-06-25, Cowork; D10c-11/12 follow-up)

Anthony provided his one full lived Marvel decklist (the only one retained). It is **not** a bimodal-pair build — the Grok-Q1 target was BR/WU (no lists available) — it's a **UG green-primary value/counters deck splashing red** (17 land / 23 spell; manabase 6 Forest / 4 Island / 3 Mountain + 4 nonbasics). Anchored by Ant-Man Colony Commander (the model's UG card) + the Pym/power-up package, splashing R for World War Hulk, Crimson Operative, Repulsor Blast. Usable for the (c) depth-floor design; the bimodal-**clip** question (Grok Q1) stays OPEN pending a BR/WU/other multi-modal lived list.

**Removal count (broad F3 definition, type-unrestricted):**
- Repulsor Blast ×2 ({3}{R}, 5 dmg to creature) = **2.0 hard** — *red splash*
- Punishing Punch ({2}{G}, your creature deals 2× power to opp creature / bite) = **1.0 hard** — in-pair
- World War Hulk (Saga ch. III fight, slow) = **0.5 pseudo** — in-pair
- **Total ≈ 3.0–3.5; in-pair (GU) ≈ 1.5; red-splash = 2.0.**

**Splash intent (Anthony Rule-4): the red splash was for the PAYOFFS** (World War Hulk, Crimson Operative), removal incidental → the 2.0 splash removal is NOT evidence of a UG removal deficit. Cleanest read of lived UG removal appetite ≈ **1.5 in-pair**. Anthony also reads the built deck as **midrange goodstuff** (not the synergy-payoff he reversed to in D10c-11) — yet it still ran only ~1.5 in-pair removal, i.e. the type label barely moved the actual count; the pair's removal-light color identity dominated.

**Interpretation — VINDICATES the low UG ceiling + sharpens the depth-dominant thesis:**
- Model UG ceiling 2.0 vs lived in-pair ~1.5 → **correct-to-slightly-high, NOT too low.** GU is a genuinely removal-light pair and lived play confirms it. A `midrange` label would prescribe ≥ that (≈ color_prior), so relabeling wouldn't have produced a lower, more-accurate ceiling — either way lived sits at/below the ceiling. **No upward pressure on UG.**
- **Contrast with UB (lead proof case) brackets the thesis:** UB removal-DEEP → 2.0 ceiling too LOW (lived wants more, floor must raise); UG removal-LIGHT → 2.0 ceiling right (lived ~1.5, floor must hold). ⇒ the ceiling must track **measured pair removal depth** (raise for deep, hold for light), archetype type secondary. Direct support for option (c) as the load-bearing fix, and for keying the floor on **in-pair** depth, NOT deck-total (else splash removal inflates it — exactly what would happen here if the 2.0 splashed Repulsor Blasts were counted toward a UG floor).

**Methodology note (carry to the anchor set):** lived sealed decks are frequently 3-color splashes, which **contaminate clean 2-color-pair removal readings**. Future lived anchors should record splash vs in-pair removal separately. This is a general caution for the F5 anchor methodology.

**Caveats:** N=1, single retained list, 3-color splash, wrong pair vs Grok Q1. Directional support for the (c) depth-floor + in-pair keying; NOT a calibration number. §4 gate unchanged.

---

## CORRECTIONS (2026-06-25, Cowork — post-F3-verification; audit trail, not silent edits)

The F3 depth signal (branch `f3-removal-depth`, Cowork-verified) surfaced factual errors in earlier records here. Conclusions are UNCHANGED or strengthened; the supporting card-level claims are corrected:

1. **F7 — World War Hulk is NOT removal.** Full oracle text ch. III = "double its power and toughness and it gains trample" (a PUMP), not the "ch. III fight" F7 assumed (text was truncated when first read). Correct removal contribution = **0**. ⇒ lived UG **in-pair removal ≈ 1.0** (Punishing Punch only), not 1.5. The UG-vindicates-low-ceiling conclusion **strengthens** (1.0 is further below the 2.0 ceiling).

2. **F2 CORRECTION (2026-06-19) — the "3 phantom cards" claim is RETRACTED.** Massacre Girl, Extinction Event, No Mercy are **real, set=`mar`, mono-black, in the 314-card pool** (msh∪mar, ratified D10c-7/8). The 2026-06-19 Cowork check that called them "not in Marvel" inspected the **256-card msh main set only**, not the full msh∪mar pool — a verification-scope error. M.O.D.O.K. (msh) is connive **and** carries a genuine removal-relevant static (`opponents' creatures get -1/-1`) — a strict↔liberal flip, not a "misread."

3. **The "~13" is NOT discredited — it's the LIBERAL count.** Independent re-derivation (Cowork, own vocab) + Code's signal agree: black-in-CI removal = **16 cards liberal (~14 wt) vs ~8 strict (~7 wt)**; B/G ratio ≈ **2.3×**. So "6–8 strict vs ~13 liberal" is the real strict-vs-liberal spread the F3 signal was built to expose — exactly the operationalization question, now answered with an inspectable per-card audit. The 2026-06-19 "don't trust the 13" instinct was right for the wrong reason (it's a definition band, not a phantom artifact).

**Net:** UB (deep: strict ~7 / liberal ~14) ≫ UG (light: in-pair lived ~1.0, pool depth higher). The depth-dominant thesis + (c)-floor-on-in-pair-depth direction are intact and better-evidenced. The canonical strict-vs-liberal definition is the lead §7 Rule-4 decision.

---

## F8 — Second + third lived anchors (WR; UG recontextualized): lived RUN-counts are pool-variance-confounded (2026-06-25, Cowork)

**WR Boros Hero-aggro deck** (2nd lived Marvel list; 17 land / 23 spell; W+R, lone G splash = Tigra). Lived removal ≈ **1.5 strict / ~3 liberal**, all in-pair (Repulsor Blast strict; Bullseye repeatable 2-dmg ping + Helicarrier Strike combat-conditional = liberal). **Anthony: he WANTED more removal but his sealed pool was removal-starved** ("wanted more, pool-starved").

**Set-level depth scan (Cowork, own vocab over the 314 pool — Code's audited signal is authoritative):** RW strict removal depth ≈ **8** (Path to Exile, Lightning Strike, Repulsor Blast, HULK SMASH!, Truck Toss, Photon Blast Barrage, Murdock's Crusade, Red Guardian; excl. Sword of Fire and Ice per the D10c-14 guard + Ephemerate as a self-blink false-positive) — **higher than UB (5) and UG (5).** So **RW is removal-RICH at set level**; the low lived run was **individual-pool variance**, not RW's profile → it does **NOT** refute the model's WR `spell-velocity` 3.0 prior (RW supports ≥3).

**Recontextualizes UG (F7):** UG set-depth ≈ 5 strict (moderate, NOT light). UG's lived ~1.0 run was **low appetite** (Anthony's synergy/goodstuff mode; removal wasn't the splash motive) — appetite-bound, not availability-bound. So "UG removal-light" describes Anthony's BUILD, not the pair.

**METHODOLOGY GUARDRAIL (the load-bearing finding):** a lived single-deck removal **RUN-count confounds three things** — (1) archetype-mode appetite, (2) set-level availability, (3) individual-pool variance. WR is variance-bound; UG is appetite-bound; **neither cleanly validates a set-level removal prior at N=1.** ⇒ §4 ceiling/floor NUMBERS must be tuned to the **F3 SET-DEPTH signal (availability) + lived APPETITE judgments (worksheet labels), NOT lived run-counts** (sealed noise). This strengthens the ratified (c)-floor-on-measured-depth choice and is a hard caution against the tempting "calibrate ceilings to what Anthony actually ran" path.

**Caveats:** set-depth scan approximate (own vocab; Code's signal authoritative); N=2 lived decks; sealed-pool variance is exactly the confound, not noise to dismiss.
