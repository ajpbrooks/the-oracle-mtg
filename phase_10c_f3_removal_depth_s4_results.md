# F3 Broad Removal-Depth Signal — §4 Results (2026-06-25, Claude Code)

**Status: FINALIZED + ran across SOS / TMNT / Marvel; per-pair tables + per-card audits committed (force-added). UB ≫ UG anchor sanity holds; the "13" reconciliation is shown from data. Measurement-only — nothing in the ceiling/prompt/LP/`archetype_type` path touched.** Supersedes the parked stop-and-report (`phase_10c_f3_removal_depth_FINDING.md`), which fired against the now-discredited "~13" anchor. Reads on the §3 investigation (`phase_10c_f3_removal_depth_s3_investigation.md`). Behind the oracle-validator gate (§5).

## What shipped

`removal_depth.py` — a type-unrestricted color-pair removal-depth signal. All patterns live in **one inspectable place** (the `_REMOVAL_PATTERNS`/`_is_permanent_stat_reduction` import for strict-hard, `_STRICT_PSEUDO` for strict-pseudo, `_LIBERAL` for the 8 extended families) — thresholds nowhere else, mirroring `structural_flags.py` discipline. Per color pair it emits the four kickoff-§2 numbers:

- `hard_depth` (Σ 1.0), `pseudo_depth` (Σ 0.5) — the weight breakdown of the full set;
- `strict_depth` (clean core vocabulary) ≤ `liberal_depth` (= hard + pseudo, incl. the 8 extended families);
- plus a `mar_depth` split (msh main-set vs `mar` bonus-sheet — the second knob from §3.4).

Each run writes `<tag>_removal_depth.json` (pair tables + machine-readable rows) and `<tag>_removal_audit.csv` (one row per removal source: name, set, color_identity, pairs, bucket, weight, tier, matched rule, note, narrow-flag) to `phase_10c_f3_removal_depth_outputs/`. **The audit is the deliverable** — every classification, and every strict↔liberal flip, is inspectable for the Anthony Rule-4 calls (§7).

Run from the **main checkout** so `oracle_cards.json` resolves for TMNT; the `--out` default writes artifacts into the worktree regardless of CWD:
```
python removal_depth.py --set msh --reconcile      # Marvel proof case
python removal_depth.py --set tmt --reconcile
python removal_depth.py --set sos                  # 6 lived SOS pools
```

## Headline numbers

### Marvel (msh 314 = 256 msh + 58 mar), base_quality-screen passers
34 removal sources (25 hard + 9 pseudo; 23 strict / 11 liberal-only). Per-pair (strict | liberal):
WB 11.0|14.0 · BR 7.5|14.5 · BG 8.0|13.0 · WR 8.5|10.5 · WG 8.0|9.0 · **UB 5.5|8.5** · RG 5.0|8.0 · WU 6.5|6.5 · UR 3.0|5.0 · **UG 3.5|4.5**.

**The "13" reconciliation (from data, not assertion):**
| black cut | STRICT | LIBERAL | of which `mar` |
|---|---|---|---|
| mono `{B}` | 5.0 (6 cards) | 8.0 (10 cards) | 3.5 |
| B-in-`ci` | 7.0 (8 cards) | **14.0 (16 cards)** | 3.5 |

→ The discredited **"~13" is the liberal-weighted B-in-`ci` (14.0)**; the corrected **"6–8" is the strict band** (mono 5–6, B-in-`ci` 7–8). The gap is **strict-vs-liberal vocabulary** + the **msh-vs-`mar`** knob — **not** phantom cards (the three alleged "phantoms" are real `mar` mono-black screen-passers; M.O.D.O.K. carries a real static −1/−1 anthem). Full cold-truth correction + flip-list in the §3 doc.

### UB ≫ UG anchor sanity (directional check — NOT a tuning target)
| axis | mono (strict/lib) | in-ci (strict/lib) |
|---|---|---|
| **black** (UB-defining) | 5.0 / 8.0 | 7.0 / 14.0 |
| **green** (UG-defining) | 2.0 / 3.0 | 5.5 / 8.5 |

Black removal depth is ~2–2.7× green on the mono cut and clearly dominant in-ci → **UB DOMINATES UG**, on msh and (independently) on TMNT (black in-ci 5.5/6.5 vs green 3.0/4.0). UG in-pair pool depth (3.5 strict / 5.5 liberal) sits **above** the lived in-pair ~1.5 (F7), exactly as expected — **pool depth ≥ what one deck runs** — so the low UG ceiling is vindicated, not contradicted. (Per F7, the lived UG deck ran Punishing Punch as its one in-pair hard removal; World War Hulk, counted 0.5 there, is a power/toughness-doubling pump and is correctly 0 here.)

### SOS (6 lived pools) — own-pair depth vs the F5 reference
| pool | pair | strict | liberal | F5 emitted (ref) |
|---|---|---|---|---|
| Pool_1 | WB | 4.5 | 4.5 | 5.0 |
| Pool_2 | WB | 3.0 | 4.0 | 5.0 |
| Pool_3 | BG | 2.5 | 2.5 | 2.0 |
| Pool_4 | WR | 3.0 | 4.0 | 4.0 |
| Pool_5 | UR | 1.0 | 2.0 | 1.5 |
| Pool_6 | WR | 3.0 | 3.0 | 4.0 |

The own-pair depths land in the same ballpark as the F5 numbers across all 6 lived pools. **Framed honestly: F5 `removal_density` is a DIFFERENT metric** (a per-deck density) than pool depth (a weighted count over the whole pool), shown side-by-side for plausibility only — the closeness is reassuring, **not** a pass/fail equality test, and depth is not tuned to match it.

## Caveats (flagged, not silently handled)

1. **SOS prepare-DFC back-face removal is undercounted.** `load_card_from_scryfall` returns only the **front face** of SOS prepare-DFCs, so back-face removal (Emeritus of Truce // **Swords to Plowshares**, Maelstrom Artisan // **Rocket Volley**) is not counted (~2 sources across the 6 pools). This is **pre-existing loader behavior** — Stage 1 sees these cards the same way — so using the loader as specified keeps the depth signal **consistent with the rest of the pipeline**; "fixing" DFC back-faces here would expand scope and diverge from how the system counts removal everywhere else. Flagged for a future loader pass; affects **SOS only** (prepare is SOS-specific — Marvel/TMNT unaffected).
2. **Liberal is high-recall, mixed-precision.** It catches premium clean removal that merely sits outside the project's creature-targeted core vocabulary (Lightning Strike, Truck Toss = `deals N damage to any target` burn) **and** genuinely marginal sources (M.O.D.O.K.'s anthem, Massacre Girl's −1/−1). The strict↔liberal axis is about **vocabulary coverage**, not removal quality. The equipment precision-guard correctly excludes Sword of Fire and Ice (an equipment combat-trigger). All catches are in the audit for the §7.1 call.

## §7 — Decisions surfaced for Anthony (Rule-4; Code presents, does not lock)

1. **Canonical strict-vs-liberal + the msh-vs-`mar` knob** — which number the (c) floor reads (strict 7.0 high-precision vs liberal 14.0 high-recall on UB B-in-`ci`), and whether `mar` bonus-sheet removal (3.5 wt) counts. All four numbers + a set-tagged audit are emitted so any definition is reconstructable.
2. **Anthem/deathtouch-on-a-body** (M.O.D.O.K. static −1/−1) — default liberal-pseudo, flagged; or exclude as creature-not-interaction.
3. **Activated/repeatable** (Bullseye, No Mercy, Super-Skrull) — default flat 1.0/0.5 per the profiler convention; audit flags repeatables for a future revisit.
4. **Fight/bite hard-vs-pseudo** — default follows kickoff §3.3 + the F7 lived anchor (immediate fight/bite = 1.0 hard; slow saga = excluded pump). Deviates from the parked "all fight/bite = pseudo" convention — flagged.
5. **Liberal precision guard** — `damage_to_any_target` guards out equipment combat-triggers (Sword of Fire and Ice); other catches (Lightning Strike, Bullseye) are legit burn/pingers. Surfaced for ratification.

## Scope confirmation

Instrumentation/measurement only. `profiler/prompts/profiler_prompt_v4.md` (type→ceiling table), the `min()`/`final_removal` composition, ceiling numbers, the LP, the profiler prompt, and `archetype_type` emission are all **untouched**. No `(c)` floor formula picked or tuned; no ceiling moved; no multi-modality / `multi_modal_flag` inferred (parked per D10c-12). New/changed files only: `removal_depth.py`, this doc, the §3 doc, the superseded banner on the parked FINDING, and the `phase_10c_f3_removal_depth_outputs/` artifacts. **Next: back to Cowork to feed the depths + lived anchors into the §4 (c)-floor design (still gated).**
