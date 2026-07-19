# §3 Investigation Findings — PPR Price Instrumentation Harness

**Brief:** `ppr_price_instrumentation_code_kickoff_2026-07-19.md` §3 (investigation-first, mandatory before §4 code).
**Produced:** 2026-07-19, branch `ppr-price-instrumentation`, main checkout.
**Method:** read-only probes against `price_history.sqlite` (`mode=ro` URI), `oracle_cards.json`, `default-cards.json` (streamed), `synergy_graph_*.pkl`, `marvel_msh_card_data.json`. No file in the repo was written by the probes; scratch scripts live outside the repo. No §4 code written yet.

**Two decisions need Anthony's ratification before §4 starts:** §3.2 (missing-day tolerance) and §3.4 (Marvel go/no-go). §3.4 carries a **premise correction** — see the FLAG.

---

## §3.1 Archive shape

Schema is exactly as the brief specifies (`price_history`, PK `(snapshot_date, oracle_id)`, index `idx_price_history_oracle`). No other tables.

| snapshot_date | rows | `usd` NULL | `usd_foil` NULL | distinct oracle_id | distinct set_code |
|---|---|---|---|---|---|
| 2026-07-16 | 38,261 | 6,275 | 15,426 | 38,261 | 570 |
| 2026-07-17 | 38,261 | 6,273 | 15,422 | 38,261 | 570 |
| 2026-07-18 | 38,279 | 6,290 | 15,441 | 38,279 | 571 |
| 2026-07-19 | 38,312 | 6,330 | 15,480 | 38,312 | 573 |

Total 153,113 rows / 38,312 distinct `oracle_id`. **Zero skipped days** — the four snapshot days are consecutive.

**The panel is near-perfectly balanced:** 38,261 oracle_ids appear on all 4 days; 18 appear on 2; 33 on 1 (these are new cards entering as the snapshotter's bulk source refreshes, not dropouts).

**`usd` NULL is structural, not flickering.** Of the 38,261 cards present all 4 days:

| days with NULL `usd` | cards |
|---|---|
| 0 | 31,979 |
| 1 | 9 |
| 2 | 1 |
| 4 | 6,272 |

So 6,272 cards (16.4%) simply have no non-foil market data at all — a permanent property, not a gap — and only **10 cards** actually flicker between priced and NULL. Gap-handling logic must exist for correctness, but on the current archive it will almost never fire. That is a reason to make the policy *strict and loud*, not lenient: leniency buys nothing here and hides real breakage later.

**Price distribution (2026-07-19, non-NULL `usd`, n = 31,982):**

| band | cards |
|---|---|
| < $0.25 | 15,296 |
| $0.25–0.50 | 8,641 |
| $0.50–1.00 | 2,153 |
| $1.00–3.00 | 2,521 |
| $3.00–10.00 | 2,201 |
| $10.00–50.00 | 1,032 |
| ≥ $50.00 | 138 |

The `< $3` cheap band the candidate universe lives in holds **28,611 cards (89.5% of all priced cards)** and is overwhelmingly sub-dollar. This is the single most design-relevant number in this document — see §3.6.

**LANDMINE honoured.** `usd = 0.5` is treated as an ordinary price throughout. It sits inside a smooth distribution (2,153 cards in the $0.50–1.00 band on 2026-07-19; min of that band is exactly 0.50, max 0.99) with no spike.

Reconciling with the 2026-07-16 snapshotter audit's count of **84**: that figure is exact for its date, and the count **drifts daily** — 84 / 90 / 81 / 86 across 07-16 → 07-19. The drift is itself the strongest available evidence that 0.5 is a real market price and not a sentinel: **a fallback constant would be stable or monotonic, not fluctuating by ±9 cards a day** as individual cards cross the fifty-cent line in both directions. **Only `NULL` means "no data."** No code in this workstream will special-case 0.5, and a test asserts that a synthetic 0.5 series is scored as a real price.

---

## §3.2 Missing-day / NULL policy — PROPOSED CONTRACT (needs ratification)

The archive currently contains no missing days, so this policy cannot be calibrated from data. It is proposed from first principles, and deliberately errs toward **dropping a card over mis-measuring it** (brief §3.2: "a silent wrong number is worse than a dropped card").

### Proposed window-delta contract

```
price_at(oracle_id, target_date, tolerance_days) ->
    (price, resolved_date, gap_days) | UNRESOLVED
```

1. **Backward-only snap.** Resolve to the most recent snapshot in the closed interval `[target_date - tolerance_days, target_date]` that has a **non-NULL `usd`**. Never look forward past `target_date`. Forward-snapping at `t0` would leak post-drop information into the pre-drop baseline, and at `t1` would silently lengthen the settle window — both bias the result in the direction that flatters the thesis.
2. **NULL is a gap, not a value.** A present row with `usd IS NULL` is skipped exactly like an absent row. NULL is never coerced to 0, never forward-filled beyond the tolerance, never imputed.
3. **`measurable: False` on any unresolved endpoint.** If either `t0` or `t1` fails to resolve within tolerance, the card is excluded from every metric and recorded in an explicit `dropped` census with a reason code (`no_t0`, `no_t1`, `degenerate_window`, `nonpositive_t0`). Drop counts are reported alongside every metric — a metric computed over a silently shrunken denominator is the exact failure mode this contract exists to prevent.
4. **Degenerate-window guard.** If `t0` and `t1` resolve to the *same* `snapshot_date`, the card is `measurable: False` (`degenerate_window`). Otherwise a card with a long gap could be scored as a guaranteed 0% move.
5. **Non-positive `t0` guard.** `t0_price <= 0` → `measurable: False` (`nonpositive_t0`); percent change is undefined. Never observed in the archive, but the division must not be reachable.
6. **Full disclosure in output.** Every scored row carries `t0_requested`, `t0_resolved`, `t0_gap_days`, `t1_requested`, `t1_resolved`, `t1_gap_days`. A reader can always see how much staleness went into a number.

### Proposed tolerance value: **3 days** (both endpoints)

Rationale: the snapshotter runs daily and has missed nothing in 4/4 observed days, so the tolerance is an outage absorber, not a routine path. Three days absorbs a long-weekend or a machine-off stretch while capping staleness at **3/21 = 14%** of the default settle window. It is also short enough that a genuine multi-day snapshotter failure surfaces as a wall of dropped cards rather than being quietly smoothed over.

**Alternative if you want it tighter:** 2 days (9.5% of the window). I recommend 3; both are defensible, and the parameter is a function argument, not a constant, so ratifying either costs nothing later.

> **RATIFICATION NEEDED (§8.3):** tolerance = 3 days, backward-only snap, drop-not-impute, with gap disclosure.

---

## §3.3 Join-key coverage

**Two bulk artifacts, and they are not interchangeable.** Both are on disk, both dated 2026-06-13: `oracle_cards.json` (176 MB, one representative printing per oracle_id — this is what `price_snapshotter.py` runs on by default) and `default-cards.json` (547 MB, *all* printings — the artifact the brief names). Coverage below is identical between them (both index the same 38,178 oracle_ids), **but their `released_at` semantics differ, and that difference is load-bearing — see the correction in §3.5.**

`oracle_id` joins cleanly. Measured overlaps:

| relation | count |
|---|---|
| archive oracle_ids (2026-07-19) | 38,312 |
| bulk oracle_ids (identical in both artifacts) | 38,178 |
| archive ∩ bulk | **38,178** |
| archive **not** in bulk | **134** |
| bulk not in archive | **0** |
| synergy-graph nodes (24 graphs, union) | 20,757 |
| graph nodes ∩ archive | **20,757 (100%)** |
| graph nodes **not** in archive | **0** |

Every card the scorer could ever be asked about from the graph side is present in the archive. Of the 38,178 archive cards matched to bulk, **100% carry `legalities`, `released_at`, and a `reprint` flag**, so no separate Scryfall call is required. **The legality filter is directly available. The age filter is not** — `released_at` in `oracle_cards.json` is the *representative printing's* date, not the card's first printing, so it cannot be used as an age proxy. §3.5 documents the correction and the true source.

**The 134 unmatched are all newer than the bulk file, not data errors.** By set: `amsh` 54, `hob` 18, `fra` 16, `trk` 16, `hoc` 12, `trc` 10, plus a scatter. `oracle_cards.json` is dated **2026-06-13**; the archive is current to 2026-07-19, so cards printed in the intervening five weeks have prices but no bulk metadata.

> **OPERATIONAL FLAG (not blocking §4):** `hob` (Hobbit) cards are *already in the archive but absent from the local bulk*. The Hobbit drop is one of the pre-registered forward tests. **`oracle_cards.json` / `default-cards.json` must be refreshed before the Hobbit run**, or its B-reprint set and legality filters will be built from a stale universe. Flagging rather than acting: refreshing bulk is outside this brief's scope (and the refresh tooling lives in already-merged code).

**Name-based fallback mapping is viable but not clean:** of 37,685 distinct card names in `oracle_cards.json`, **216 are ambiguous** (map to >1 oracle_id). Measured on the oracle-level artifact; `default-cards.json` will show additional name collisions across printings, so §4 must state which artifact its fallback resolves against. Name+set narrows most of these, but oracle_id-first with a name fallback should count and report every fallback use rather than resolving silently.

---

## §3.4 Marvel path feasibility — **PREMISE CORRECTION, flag-and-stop**

### The mapping is not the problem — it is already solved

The brief anticipated an MTGJSON UUID→`oracle_id` mapping problem. Two findings dissolve it:

1. **`marvel_msh_card_data.json` is Scryfall-shaped and already carries `oracle_id`** on all 314 cards (256 `msh` + 58 `mar`). **314/314 resolve in both the archive and the bulk — a 0% failure rate.** No UUID mapping is needed to *identify* Marvel cards. (Checked first per the brief's "reuse don't refork"; `marvel_ingest.py` needs no changes.)
2. Where MTGJSON *is* needed, its `Identifiers` model exposes **`scryfallOracleId`** directly (confirmed against the MTGJSON v5 data model docs), carried on Card (Set) objects. So a uuid→oracle_id map is a lookup, not an inference.

### The actual blocker: our archive post-dates the drop

**`msh` released 2026-06-26. `price_history.sqlite` begins 2026-07-16 — twenty days later.** There is no pre-drop baseline, no drop-day price, and no settle window in our data. **The Marvel retrospective cannot be run against our archive at all.** This is not a mapping-lossiness question; the brief's §3.4 framing assumed a data source that does not exist locally.

### What running it would actually require

MTGJSON `AllPrices` retains **the past 90 days** (confirmed from MTGJSON's downloads documentation; `Meta.json` reports today's build as `5.3.0+20260719`). 90 days back from 2026-07-19 is ≈ 2026-04-20, which **does** cover a pre-drop baseline through a full 21-day settle for the 2026-06-26 drop. So the data exists — externally. Cost: a **new external data dependency plus a multi-hundred-MB download** (`AllPrices` keyed by uuid, plus `AllIdentifiers`/`AllPrintings` for the oracle map), neither of which is in this brief's scope or present on disk.

### Three caveats that would attach to any number produced this way

1. **Regime mismatch (the serious one).** `AllPrices` is keyed **per printing (uuid)**; our archive is **per `oracle_id`, at Scryfall's representative printing** (`price_snapshotter.py` runs `--bulk oracle_cards` by default). Collapsing per-uuid prices to per-oracle requires a choice (min-over-printings? representative printing? mean?), and *any* choice makes the Marvel series definitionally different from the forward-run series. A null base rate estimated under one regime and applied to drops measured under another is not obviously transferable.
2. **Provider mismatch.** MTGJSON aggregates multiple retailers; the archive stores Scryfall's `usd`. Different sources, different update cadences, different levels.
3. **The pre-existing §3.3 caveats** the brief already names — Marvel is licensed and theme-driven, a weak prior at best.

### Recommendation

> **Note on §8.4's literal trigger.** §8.4 says to stop only if the *mapping* is degenerate. It is not — this investigation proved it clean (314/314). So §8.4's stated trigger is **not** met, and I am not claiming it is. The stop is requested on different grounds than the brief anticipated: a missing data source and a regime mismatch, neither of which §8.4 could have foreseen. That is precisely why it needs your call rather than my defaulting.

**The options are deliberately not labelled (a)/(b), because §8.4's "(a)" is a dangling reference.** §8.4 reads "DEFERRED to Code's §3 findings, **default (a)**" but **the brief never enumerates an (a) or (b) for the Marvel path** — its only lettered list is §1's null-estimator outputs, which is unrelated. From context "(a)" most likely means *ship it labeled-lossy* (that is the sentence immediately following, and it matches your recorded leaning), **but that is my inference, not something the brief states.** Any letter-keyed ratification would therefore be resolving a reference that has no antecedent — which is why the options below are named, not lettered.

> **Minor brief defect for the record:** §8.4's "default (a)" should be given an explicit antecedent when the brief is next touched.

- **Option DEFER — recommended.** Build §4 A–F now against the archive + synthetic fixtures (which is where correctness is proven anyway, per §7), and treat the Marvel retrospective as a separately-scoped follow-on that includes the AllPrices ingest and a regime-reconciliation check. Nothing in §4 depends on Marvel; the §4E null estimator can be exercised on the archive's own pool.
- **Option SHIP-LOSSY — the brief's standing default.** Accept the download, pin one collapse rule, and stamp every output with the regime mismatch. Defensible, and closer to your recorded leaning; it front-loads an ingest project onto a harness brief and produces a number whose transferability is unproven.

The case for DEFER over the standing default rests entirely on the regime mismatch (caveat 1). That is not a labeling problem a loud caveat fixes — it is a different measurement instrument, so the resulting base rate may not transfer to the forward runs it is meant to calibrate. If you judge a non-transferable weak prior still worth having before the September expiry, SHIP-LOSSY is a reasonable call and I will take it.

> **RATIFICATION NEEDED (§8.4):** **DEFER** Marvel to a separate scoped task, or **SHIP-LOSSY** — authorize the AllPrices download + a collapse rule now. **Flag-and-stop per Rule 1: this is a scope expansion (new external dependency) the brief did not authorize, and it rests on a premise the data has corrected.**

**Consequence for §7's Definition of Done:** the "Marvel smoke run committed as a caveated example output" item is *not achievable within this brief's scope as written*. Under Option DEFER it moves to the follow-on task; the §4E null/power table can still be produced and committed, using the archive's own B-random pool (§3.5) as the smoke exercise.

---

## §3.5 Baseline pool sizing

B-random pool built deterministically from the archive + bulk, filtered as §5 describes. "Eternal-playable" = legal in any of commander / legacy / vintage / modern; "old" = **first paper printing** ≤ 2024-07-19, i.e. ≥ 2 years.

### CORRECTION — the age filter needs `default-cards.json`, not `oracle_cards.json`

An earlier revision of this section computed "old" from `oracle_cards.json`'s `released_at`. **That was wrong**, and wrong in a direction that mattered. Scryfall's oracle-cards bulk carries the *representative printing's* release date, so recently-reprinted cards report a recent date:

```
Lightning Bolt   set=msc  released_at=2026-06-26  reprint=True
Path to Exile    set=msc  released_at=2026-06-26  reprint=True
Giant Growth     set=msh  released_at=2026-06-26  reprint=True
```

Filtering on that field excludes a card *because it was reprinted* — and frequently-reprinted eternal staples are exactly the revival-candidate class the thesis is about. The bias ran against the hypothesis's own target population, so the null would have been estimated on a systematically wrong universe.

**Corrected method:** stream `default-cards.json` and take `min(released_at)` per `oracle_id` over **paper, non-digital** printings only (excluding digital-only and non-paper releases from first-printing evidence). 37,100 of 38,178 oracle_ids resolve a paper first-printing date; the 1,078 that do not are digital-only cards, correctly ineligible for a paper-price pool anyway.

*Counting note for §4:* 115,724 printings carry a top-level `oracle_id`; a further 81 (split / reversible cards) carry it on `card_faces` instead, for 115,805 inclusive. Verified immaterial here — the inclusive variant yields identical pool counts at every layer, since those 81 shift no `min(released_at)`. §4 should pick one convention explicitly rather than inherit it. Likewise the age cutoff is a fixed calendar date (2024-07-19), *not* anchor-relative; the @07-16 pool is 15,793 under either convention, so §4 must choose deliberately.

**Effect of the correction — strictly additive:** the 2-year in-graph pool goes **14,745 → 15,793**. **1,048 cards recovered, 0 dropped.** The recovered set is precisely the predicted class — ranked by printing count: Swords to Plowshares (88 printings), Terramorphic Expanse (64), Giant Growth (57), Solemn Simulacrum (54), Cultivate (51), Path to Exile (50), Rampant Growth (49), Mind Stone (43), Swiftfoot Boots (43), Commander's Sphere (43).

All figures below are the corrected, first-printing-based numbers.

**The pool is date-parameterised** — eligibility is evaluated against a chosen `t0`, and membership shifts day to day as prices move and new cards enter. Both anchor dates are therefore reported explicitly:

**Basis note:** the first two rows are archive-wide (38,312 / 38,261 oracle_ids); from "+ eternal-playable" onward the funnel is necessarily restricted to the 38,178 bulk-matched ids, since legality and first-printing date come from the bulk. The 134 bulk-unmatched cards (§3.3) are thus absorbed at the eternal-playable step rather than shown as their own exclusion. Numerically harmless — an unmatched card has no legalities to pass — but the basis does change mid-table, so §4 should either report the join loss as an explicit funnel row or restrict to the joined universe up front.

| filter stage | @ 2026-07-19 (latest) | @ 2026-07-16 (null-probe `t0`) |
|---|---|---|
| priced (non-NULL `usd`) | 31,982 | 31,986 |
| + cheap (`usd` < $3.00) | 28,611 | 28,624 |
| + eternal-playable | 26,667 | 26,684 |
| + old (first printing ≥ 2 years) | 23,440 | 23,453 |
| + present in a synergy graph | **15,788** | **15,793** |

**The B-random pool is ~15.8k cards at either anchor.** That is comfortably large for the §4E bootstrap — drawing R=2000 size-20 watchlists from 15.8k is nowhere near exhausting the pool, so the resampled null will be well-behaved.

**The two anchors are not interchangeable at card level.** Membership shifts as prices move and new cards enter, so a net difference of a few cards understates the churn. §4 must take `t0` as an argument and rebuild the pool per run; it must never cache "the" pool. The null probe below and all of §3.6 are computed on the **15,793-card 2026-07-16 pool**, since that is the `t0` of the movement probe. (The age sweep immediately below reports both anchors; the B-reprint pool is a different regime again — see its own note.)

Sensitivity to the age cutoff (all other filters held, in-graph): @07-16 — 1y → 17,157; 2y → 15,793; 3y → 14,274; 5y → 11,633. @07-19 — 1y → 17,152; 2y → 15,788; 3y → 14,272; 5y → 11,629. Every setting leaves an ample pool, so the age cutoff can be chosen on domain grounds rather than statistical ones.

Within the 2-year @07-16 pool: 14,493 under $1, 1,300 in $1–3.

**B-reprint pool (for §4F), Marvel edition:** **65 of the 314** `msh`/`mar` cards have a true earlier paper printing. (An earlier revision said 45, computed from the same faulty representative-printing date; it silently missed exactly 20 real reprints, including Path to Exile, Chaos Warp, Beast Within and Giant Growth. The four cards previously cited as examples all happened to have old representative printings, which concealed the failure.) Ample for a sanity check *if* the Marvel path proceeds. Note the same 90-day-history dependency applies.

**Null base rate, measured (the §0 payload, first estimate).** Over the corrected 15,793-card pool (all 4/4 measurable — **zero drops**), at the §8.2 provisional thresholds:

| window | REL ≥ 50% ∧ ABS ≥ $1.00 | REL ≥ 50% (no floor) | REL ≥ 25% ∧ $0.50 | REL ≥ 10% ∧ $0.25 |
|---|---|---|---|---|
| 1 day (07-16→17) | 0 (0.000%) | 8 (0.051%) | 2 (0.013%) | 4 (0.025%) |
| 3 days (07-16→19) | 1 (0.006%) | 47 (0.298%) | 10 (0.063%) | 60 (0.380%) |

Percent-move distribution over 3 days: median +0.0000, p90 +0.070, p95 +0.115, p99 +0.278, max +5.06; **57.2% of cards moved exactly 0.00%** over three days (75.4% over one day). Cheap-card prices are extremely sticky at this horizon.

**These are 1–3 day numbers on a 21-day metric and are NOT a null estimate for the real test** — they are a first calibration and a demonstration that the instrument reads. Per §2, no thesis verdict comes out of a 4-day archive.

---

## §3.6 Unrequested finding: the provisional thresholds are near-unsatisfiable as a conjunction

Not asked for by §3, but it falls directly out of §3.1 + §3.5 and bears on §8.2, so it is reported rather than silently encoded.

`hit = (pct ≥ 50%) AND (abs ≥ $1.00)` on a universe capped at $3.00 is a **much** harder test than it reads. A card must be at **$2.00 or more at `t0`** for a bare +50% move to clear a $1.00 floor. In the corrected B-random pool (15,793 cards, `t0` = 2026-07-16):

| ABS_FLOOR | implied min `t0` at REL=50% | pool cards eligible to hit on a bare-threshold move |
|---|---|---|
| $1.00 | $2.00 | **483 / 15,793 = 3.1%** |
| $0.50 | $1.00 | 1,300 / 15,793 = 8.2% |
| $0.25 | $0.50 | 2,453 / 15,793 = 15.5% |

**91.8% of the pool is under $1.00** (t0 median $0.23; p90 $0.82). This conclusion is robust to the §3.5 age correction — the corrected pool is 7% larger yet the percentages are unchanged to within 0.1pp. For those cards the ABS floor, not the REL threshold, is doing all the work — a $0.20 card tripling to $0.60 is a 200% move and scores as a miss. Under the current defaults the metric is close to *"did a $2+ card move,"* which is a different question from the thesis.

This is not a request to change the thresholds — §8.2 correctly says the §4E power table is what revises them, and this finding is precisely the kind of input that table exists to formalize. It is flagged now because (a) it changes what the power-table grid should span (the grid must include ABS floors well below $1.00, and should treat REL∧ABS as a joint constraint rather than sweeping them independently), and (b) if it were discovered after the pre-registered numbers were frozen it would be expensive. No threshold is hard-coded; all are parameters.

---

## Status & what happens next

**§3 is complete. §4 has not been started, per the brief's investigation-first ordering.**

Blocked on two ratifications:

1. **§3.2 missing-day tolerance** — proposed: 3 days, backward-only snap, drop-not-impute, gap disclosure (§3.2 above).
2. **§3.4 Marvel go/no-go** — recommended: **Option DEFER**, on a corrected premise (our archive post-dates the drop by 20 days; the blocker is a missing external data source and a per-printing/per-oracle regime mismatch, not mapping lossiness).

On ratification, §4 A–F plus its unit-test suite ship in a single commit (pipeline-integrity DoD), proven on synthetic temp-SQLite fixtures with known answers — never against the live 4-day archive.
