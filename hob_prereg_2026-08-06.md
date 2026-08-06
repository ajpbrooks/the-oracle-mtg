# PPR Revival Forward Test — The Hobbit (HOB) Pre-Registration

**STATUS: SCAFFOLD — NOT YET LOCKED.** This document is a pre-registration and is only valid once every `«FILL»` slot is filled and it is **committed (timestamped, locked) via git BEFORE the HOB drop can move old-card prices.** Committing before the drop is what separates a real edge from hindsight storytelling. Cowork drafted the scaffold; **Anthony/Code fill and commit it** (Cowork never runs git).

- **Drop:** HOB release Aug 14, 2026 · prerelease Aug 7–13, 2026.
- **Test class:** Hobbit is the **non-kill-eligible DRY RUN** of the protocol (Universes Beyond / licensed → collector-demand confounder). A bad result is instrument shakeout, **not** a thesis kill. **Reality Fracture (Oct 2, in-universe) is the decisive pre-registered run.** No single drop is a verdict; require consistency across ≥2 drops before committing heavily (spec §10).
- **Grounding (do not drift):** `ppr_edge_validation_spec_2026-07-16.md` §4–6; `ppr_backtest_s3_findings.md` §3.3/§3.5/§3.6; harness `ppr_backtest.py` / `ppr_power_table_run.py` (merged `c96b8d5`).
- **Commit hash of this pre-registration (fill on commit):** `«FILL: git SHA»` · **Committed at (UTC):** `«FILL: timestamp»`
- **Bulk refresh confirmed (HOB present):** `«FILL: y/n + loaded HOB count»` — expect **~180 nonland / 193 unique** (NOT 321, which is printings-incl-variants); confirm it's the complete pool, not a still-spoiling partial, before locking.
- **Power-table re-run used for thresholds:** `«FILL: run artifact path + date»`

---

## §0 The claim under test

When HOB drops, old cards that gain new mechanical support from HOB rise in price more than naive baselines, and the tool flags them ahead of the market. (Revival signal only — price-to-*power* stays parked; it inherits the sealed taxonomy ceiling. Spec §2/§9.)

---

## §A Candidate universe (FROZEN definition)

Per `s3_findings` §3.5. Rebuild the pool at the chosen `t0` — never cache "the" pool.

- **Eternal-playable:** legal in any of commander / legacy / vintage / modern (from bulk `legalities`). *Note: HOB is Standard-legal and its `hoc` sibling is Commander/Legacy/Vintage — the revived old cards themselves must clear this legality filter in the format where the new support matters.*
- **Cheap:** `usd` < $3.00 (non-NULL only; **`usd = 0.5` is a real price, not a sentinel**; only NULL = "no data").
- **Old:** first **paper, non-digital** printing ≥ 2 years (≤ 2024-08-06). Compute from `default-cards.json` `min(released_at)` over paper printings — **NOT** `oracle_cards.json`'s representative-printing date (that excludes reprinted staples, the exact revival-candidate class; §3.5 correction).
- **In-graph:** present in a synergy graph node (24-graph union). Pool ≈ **15.8k cards** at this filter.
- **Join:** on `oracle_id`; report + count every name-fallback use.

**Frozen parameter choices for this run (PROPOSED — Anthony ratify):**
- Age cutoff: **2 years** (first paper printing ≤ 2024-08-06) · **t0 anchor: 2026-08-06** (last pre-prerelease snapshot, already captured) · **t1: t0 + 21 days ≈ 2026-08-27**
- Missing-day tolerance: **3 days, backward-only snap, drop-not-impute** (ratified §3.2).

---

## §B Watchlist (RANKED — TO FILL from revival extractor + Anthony/Grok curation)

Generator: `revival_extractor.py` over refreshed HOB oracle text (rested earned-negative → **candidate generator only, not ranker**). Rank by curation. Target **10–15** entries.

| # | Old card | oracle_id | New HOB support card(s) | Synergy-edge rationale | Format(s) support matters | Price @ t0 | Signal strength (curator) |
|---|---|---|---|---|---|---|---|
| 1 | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` |
| 2 | | | | | | | |
| … | | | | | | | |

**K for precision@K:** `«FILL: default 20 — cap at watchlist length»`

---

## §C Frozen baselines / null model (FREEZE before outcome)

- **B-reprint (EXCLUDE from watchlist):** HOB cards with a true earlier paper printing. Compute via `min(released_at)` over paper printings (not representative date — the §3.5 trap silently missed 20 real reprints in Marvel). A signal that surfaces reprints is inverted. List: `«FILL after refresh»`.
- **B-obvious:** old cards WotC obviously/publicly built HOB around (market already knows). The watchlist must beat these to add value. List: `«FILL — Anthony/Grok»`.
- **B-random:** matched random sample of the §A pool (~15.8k), same formats, drawn deterministically at `t0`. Captures general drift/rotation. Bootstrap R = `«FILL: default 2000»` size-K draws.

---

## §D Metrics & go/no-go (FREEZE the numbers BEFORE the run)

**Metric correction (from A1, ratified):** on this cheap sub-$3 / 21-day horizon the **median-uplift path is dead** — most cards move exactly 0%, so `reqMargin` is a flat p95 artifact (+0.04–0.10, K-only). The go/no-go is built on **precision@K vs the `nullHit` base rate**, NOT median uplift. (Spearman(signal, realized move) still reported as color; median-uplift dropped.)

**Reference null: the clean 12-day window `07-16→07-28`.** (The 21-day `07-16→08-06` is caveated — 48 cards drop for no-t1 vs 1 in the clean window; its t1 sits on the schema-migration pull.) `nullHit` = base rate at which a random cheap old card clears both bars:

| Bar (REL ∧ ABS) | nullHit (clean 12d) | pool elig% |
|---|---|---|
| 25% ∧ $0.10 | 1.44% | 20.1% |
| 50% ∧ $0.25 | 0.23% | 15.5% |
| **100% ∧ $0.25 — PROPOSED primary** | **0.082%** | **46.0%** |
| 50% ∧ $1.00 (naive — rejected) | 0.038% | 3.1% |

**PROPOSED frozen bar: `REL ≥ 100% ∧ ABS ≥ $0.25`** — card at least doubles AND gains ≥ $0.25. Why: (a) "doubles" matches revival = real repricing better than +50%; (b) lowest nullHit (0.082%) → beating it is unambiguous; (c) 46% pool eligibility vs the naive $1.00 bar's 3.1% (most cheap cards can't reach a $1.00 gain even doubling); (d) high REL bar is robust to the licensed-set collector-drift confounder. **Report 50%∧$0.25 and 25%∧$0.10 as a sensitivity curve.**

**K:** precision@K over the full watchlist (K = watchlist length, ~10–15) **+ precision@5** for the high-conviction head.

**Beat-the-obvious:** the watchlist must also beat **B-obvious** (§C) — nullHit is only the B-random floor; B-obvious is the real bar for "adds value beyond what the market already knows." Assemble that small basket during curation.

**Hobbit go/no-go: NONE — non-kill-eligible dry run.** Record precision@K at the frozen bar + the curve + vs B-obvious; carry the protocol to **Reality Fracture (Oct 2)**, the decisive run. Require consistency across ≥ 2 in-universe drops before committing heavily.

---

## §E Risks logged for this window

Licensed-set collector-demand confounder (the reason Hobbit is a dry run); penny-stock noise (ABS floor guards); reprint equity (B-reprint exclusion); exogenous movers — **note any bannings/buyouts/rotation during the window here:** `«FILL as they occur»`; small n (~10–15 watchlist).

---

## §F Lock checklist (all must be true before commit)

- [ ] Bulk refreshed; HOB present (count recorded above).
- [ ] Power table re-run on the ~21-day archive; grid recorded.
- [ ] §A parameters frozen; §B watchlist filled + ranked; §C baselines listed; §D thresholds numeric.
- [ ] Committed with timestamp + SHA recorded above, **before HOB price movement.**
- [ ] Post-settle scoring scheduled (~drop + 21 days).
