# PPR / Revival-Signal — Edge Validation Spec

**Status:** Draft spec, awaiting Anthony go-ahead. Cowork-drafted 2026-07-16.
**Purpose:** the *decisive test* for the PPR / synergy "terminal" pivot — does the revival signal actually predict real price movement — run **before** any PPR feature is built, so the pivot rests on evidence, not the Bloomberg-terminal narrative.
**Companion:** `sealed_done_for_now_decision_2026-07-16.md` (why we pivoted), `synergy_bridge_revival_brief.md` (the revival substrate: 24 Gen4 graphs deployed), `legacy_features_archaeology.md` (PPR Scanner lineage).
**Governance:** this is a pre-registration gate in the same discipline that killed the Marvel theme (+80pp) and base-quality hypotheses cheaply — register the prediction and the baselines *before* looking at the outcome.

---

## §0 The claim under test

The revival thesis: **when a new set drops, old cards that gain new mechanical support rise in price, and the tool can flag them ahead of the market.** If true, the synergy/PPR basket has a real, defensible edge (the case for making it the hero feature). If the tool can't beat naive baselines, the "edge" is aspiration and the terminal stays a nice-to-have. This spec is how we find out for the cost of a day of setup + one release cycle — not a Marvel-sized arc.

---

## §1 The reframe forced by data reality (cold truth first)

A retrospective backtest of past set drops (Marvel, SOS, TMNT) is **not feasible** with permissible data:

| Source | Price history? | Usable for backtest? |
|---|---|---|
| Scryfall bulk (current pipeline) | **Current snapshot only**, values as strings | No — zero history; the project has never snapshotted |
| MTGJSON `AllPrices` | **Trailing 90 days only** | Partial — only sets that dropped inside the last ~90 days |
| TCGplayer / MTGGoldfish history | Deep, but scrape-restricted | **Out of bounds** — not retrievable within tooling limits |

**Consequence:** the decisive test cannot be a retrospective backtest of arbitrary past drops — that history is gone. It must be a **pre-registered forward test** (register the watchlist before a drop, measure after), with **one expiring opportunistic retrospective** (Marvel, still inside the 90-day window today).

**Honest cost restatement:** a day stands up the *instrument* and *registers predictions*; the *verdict* arrives on the next-set cadence + a settle window (weeks), not in a day. This is the correction to the earlier "spend a day and get an answer" framing — the data retention wall makes the answer calendar-gated. It is still an order of magnitude cheaper than a taxonomy refactor.

**Do this now regardless of anything below:** start a **daily price snapshot** (Scryfall bulk → local table). It is trivial, and it permanently removes the 90-day dependency — every future test becomes a clean retrospective against your own archive. Not starting it today is the only irreversible mistake available here.

---

## §2 Scope lock — which signal we validate first

**FIRST: revival-detection (synergy-graph "new support" signal).** An old card gains a new synergy edge from a new set's cards (detectable from the deployed synergy graph + the new set's oracle text), is currently cheap, and is playable in an eternal format where the new support matters. **This signal does NOT depend on `card_quality_scorer`** — so it dodges the taxonomy ceiling that bounds sealed. That independence is the whole reason it goes first (carries the guardrail from the done-for-now decision).

**DEFERRED: generic price-to-power (the classic PPR "underpriced-for-power" scan).** Its power axis leans on `card_quality_scorer` — the same substrate that hit the 22% Marvel ceiling. It stays parked until (a) revival-detection proves out here AND (b) a second SOS-like set validates that the power engine generalizes. Do not test both at once; a confounded result teaches nothing.

---

## §3 The calendar-aware test windows (today = 2026-07-16)

MTGJSON's 90-day window currently reaches back to ~April 17, 2026. Three concrete opportunities, in recommended order:

1. **Reality Fracture (Oct 2, 2026) — the clean primary forward test.** The next *in-universe mechanical* set. Licensed sets muddy the revival signal with collector demand; an in-universe set is where "new mechanical support revives old cards" is cleanest. Register the watchlist by ~Sep 25; verdict ~late Oct. **Recommended as the decisive run.**
2. **The Hobbit (Aug 14, 2026) — near-term forward test.** ~29 days out; register by ~Aug 7. Caveat: Universes Beyond / licensed → collector demand is a confounder. Good as a *dry run* of the harness and a first (caveated) data point.
3. **Marvel (June 26, 2026) — opportunistic retrospective, available now, EXPIRING.** ~70 days of pre-drop + ~20 post sit inside the 90-day window today; by ~September the pre-drop baseline rolls off. Run it soon for an early read. Heavy caveats: Marvel is both licensed *and* theme-driven (the ceiling case) — treat as a smoke test of the plumbing and a weak prior, not the verdict.

**Recommendation:** start daily snapshotting today; run the Marvel opportunistic retrospective this week as a plumbing smoke test; pre-register The Hobbit as a dry run; treat **Reality Fracture as the decisive pre-registered test.**

---

## §4 Pre-registration protocol (the discipline that makes the result trustworthy)

Before each drop, the tool emits and **commits (timestamped, locked)**:

1. **The watchlist** — a ranked list of old cards the incoming set "revives," each with: the specific new card(s) creating the support, the synergy-edge rationale, current price snapshot, and format(s) where it's playable.
2. **The prediction** — flagged cards' price change over the settle window materially exceeds the §5 baselines.
3. **The frozen baselines and the go/no-go threshold** (§5, §6) — set *before* any outcome is observed.

Committing the watchlist before the drop is what separates a real edge from hindsight storytelling. Same pattern as the sealed pre-registered gates.

---

## §5 Baselines / null model (must beat these to claim edge)

A rise in the flagged cards is meaningless unless it beats:

- **B-reprint:** cards directly reprinted in the new set (these typically fall — exclude from the watchlist; a signal that surfaces reprints is inverted).
- **B-obvious:** cards WotC obviously and publicly built around (the market already knows; the tool must beat the obvious to add value).
- **B-random:** a matched random sample of cheap old cards in the same formats (captures general market drift / rotation effects).

**Edge claim = flagged-watchlist uplift materially exceeds B-random and B-obvious**, not merely "went up."

---

## §6 Hit criteria, metrics, go/no-go

**Per card:** price change over the settle window (e.g., drop-day → +21 days). Hit = rise ≥ a pre-set relative threshold (e.g., ≥ 50%) **and** ≥ a pre-set absolute floor (e.g., ≥ $1.00) to filter penny-stock noise.

**Aggregate:**
- **precision@K** of the ranked watchlist (K pre-set, e.g., top 20).
- **median uplift** of watchlist vs B-random and B-obvious.
- **rank correlation** between the tool's signal strength and realized price move (does *stronger* signal → *bigger* move, not just directional).

**Pre-committed go/no-go (freeze the numbers before the run):**
- **GO (build PPR):** watchlist median uplift beats B-random by a pre-set margin **and** beats B-obvious, at the pre-set K. The edge is real and not just "the obvious."
- **NO-GO (don't build; terminal is aspiration):** uplift is within noise of B-random, or fails to beat B-obvious. Cheaper to learn this from one release than from a built feature nobody's edge justified.

---

## §7 Data plumbing (allowed sources only)

- **Price snapshotter:** daily Scryfall bulk → SQLite price-history table keyed on `oracle_id` + date (matches the project's existing cache pattern). Start today.
- **90-day multi-provider history:** MTGJSON `AllPrices` for the Marvel opportunistic retrospective only.
- **No scraping** of TCGplayer/MTGGoldfish or any restricted source, by any method.
- **Candidate universe:** eternal-playable old cards (Modern / Pioneer / Commander legal) under a price ceiling (e.g., < $3), intersected with the synergy graph's nodes — this is the pool a revival can move.
- **Revival extractor:** for the incoming set, parse oracle text (see `scryfall-data` skill for the field traps — DFCs, NaN oracle text, string prices) → find new cards that create edges to existing cheap nodes in the synergy graph.

---

## §8 Sequencing & effort

- **Day 1 (now):** stand up the snapshotter; build the candidate universe; wire the revival extractor over a set's oracle text. Run the **Marvel opportunistic retrospective** as a plumbing smoke test (caveated).
- **By ~Aug 7:** pre-register **The Hobbit** watchlist (dry run of the full protocol).
- **By ~Sep 25:** pre-register **Reality Fracture** watchlist (the decisive run).
- **Verdicts:** ~each drop + 21-day settle. Reality Fracture verdict ≈ late Oct.

---

## §9 Guardrail carried from the done-for-now decision

This validates the **revival signal**, which is independent of `card_quality_scorer` — so a positive result is *not* contaminated by the sealed taxonomy ceiling, and a negative result is a clean verdict on revival specifically. The **price-to-power axis stays parked** (it inherits the ceiling) until this proves out and the power engine's generalization is separately validated on a second SOS-like set.

---

## §10 Risks & holes (cold)

- **Licensed-set confounder.** Marvel / Hobbit / Star Trek price moves mix mechanical revival with collector/licensed demand. Reality Fracture (in-universe) is why it's the clean test; weight it above the licensed windows.
- **90-day wall.** If daily snapshotting doesn't start now, you lose the ability to ever cheaply retrospect — the single irreversible item here.
- **Penny-stock noise & survivorship.** Cheap cards swing wildly in percent terms; the absolute-dollar floor (§6) and B-random matching guard against reading noise as edge.
- **Reverse causation / reprint equity.** A card can rise because it was reprinted (supply/demand), not because it was revived — hence B-reprint exclusion.
- **Exogenous price movers.** Bannings, rotation, buyouts move prices independent of the signal; B-random absorbs broad drift but not targeted events — note any during the window.
- **Small n per release.** One set yields a modest watchlist; treat the first GO/NO-GO as directional and plan to confirm across ≥2 drops before committing heavily. The daily archive makes each subsequent test nearly free.

---

*Open decision for Anthony: ratify the signal scope-lock (revival-first, price-to-power deferred), the three-window plan (snapshot now / Marvel smoke test / Hobbit dry-run / Reality Fracture decisive), and the go/no-go margins in §6 — those numbers should be frozen before the first pre-registered run.*
