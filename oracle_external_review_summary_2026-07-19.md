# The Oracle — Architecture, Features & Roadmap
### A summary for outside review (2026-07-19)

*Audience: technically literate MTG players. This is a candid internal picture shared to get high-level steering feedback — on the paths we've chosen, the bets we're making, and anything we haven't thought of. It is honest about what's validated, what we've shelved, and what's only a sketch. Nothing here is marketing; if something is unproven, it says so.*

---

## 0. What The Oracle is

The Oracle is a decision and valuation tool for Magic, built first around **sealed** and around **card valuation**. It is two product modes sharing one pipeline:

- **Mode A — "Build for me."** Give it a sealed pool; it returns a build (colors, archetype, 23-card deck) with the reasoning.
- **Mode B — "Show me the signals."** Surface card quality, archetype tension, splash candidates, role coverage — and let the human decide.

The design bar is *"outputs clearly better than what an average player/collector would produce alone, while staying fun and practical."* The engineering philosophy is **anchors before formulas, formulas before code**: no coefficient gets tuned without a numeric target derived from real reference decks, and ratings are expressed as **bands** (S/A/B/C tiers, High/Med/Low) rather than false-precision percentages. Math is used where math is honest (linear programming for deckbuilding, graph structure for synergy); everywhere else the tool is explicit about uncertainty with confidence flags.

**Maturity legend used throughout:**
🟢 built & validated · 🟡 built, partial/uncalibrated · 🟠 **tabled** (built or explored, then deliberately shelved with a reason) · ⚪ conceived only (spoken/jotted, not built)

The single most useful thing you can do with this doc is push on **§9 (the open forks)** — that's where we most want to be told we're wrong.

---

## 1. The core pipeline (Stages 0–5)

Everything runs through a staged pipeline. Stages 0–3 are the calibrated core; 4–5 are scoped but not built.

| Stage | Job | State |
|---|---|---|
| 0 | Pool ingest — Scryfall lookup, normalize (incl. double-faced cards) | 🟢 |
| 1 | Card quality scoring (rules + LLM override) | 🟢 calibrated v1 |
| 2 | Color / archetype selection (top-3 configs) | 🟢 calibrated v1 |
| 3 | Deck construction (linear program: curve, roles, synergy) | 🟢 calibrated v1 (Phase 8) |
| 4 | Sideboard, splash justification | ⚪ not started |
| 5 | Output (build sheet for Mode A; signal panel for Mode B) | ⚪ not started |

### 1.1 Stage 1 — Card quality scorer 🟢

Hybrid by design. A **deterministic rules layer** parses each card's Oracle text and type line into a base score plus a confidence. Roles and signals are weighted by calibrated coefficients — class/keyword presence, evasion, card advantage, modality, mana sinks, defensive stats — with penalties for heavy color commitment (pip penalty) and undersized bodies. Cards the rules layer scores with **low confidence (~<0.65)** are escalated to an **LLM override** (a cheap model, Haiku-class) that returns a calibrated score; everything is cached in a version-keyed SQLite store so scoring is reproducible and cheap on re-runs.

Calibration: mean absolute error **0.82 across 29 hand-anchored cards**, with a tight regression threshold on an "original 10" set so tuning can't silently drift.

Known blind spots (we've characterized these precisely — see §8): the rules scorer credits generic combat/tempo/card-advantage signals but has **no model of archetype build-around value**. Engine payoff enchantments fall through to a flat fallback score; payoff creatures whose value is a static anthem or a "whenever a [tribe]…" trigger get scored as vanilla bodies; and removal detection keys on instants/sorceries, so a creature with an ETB "destroy" reads as a plain body.

### 1.2 Stage 2 — Archetype selector 🟢

Given a scored pool, this picks the color pair and archetype. Mechanically: `tag_archetypes` derives archetype tags from Oracle text and types; `enumerate_configs` builds (colors, archetype) candidates; `score_config` runs a **7-axis heuristic**; `splash_candidate_for` finds third-color bombs; `select_archetypes` returns the **top-3 configs** (not one — the human sees the alternatives). Calibrated against six real SOS sealed pools Anthony played. A known failure mode was one archetype over-firing (Silverquill) on pools that were really something else — since fixed by re-weighting the payoff-vs-fuel signals.

### 1.3 Stage 3 — Deck construction (the sealed optimizer walkthrough) 🟢

This is the part most people ask about: **how does it actually land on a 23-card deck?** It's a **linear program** (PuLP). Here's the full path from scored pool to build:

1. **Eligibility.** Given the chosen colors/archetype from Stage 2, filter the pool to castable cards (pip-level color fit, not just identity overlap — this matters; a Dimir card doesn't sneak into a B/G build on a shared black pip).

2. **The objective function.** The LP maximizes a weighted sum over card-inclusion decision variables:
   - **Card quality** (Stage 1 score) — the base term.
   - **Archetype premium** — cards that fit the chosen archetype get a multiplier by tier: **S ×2.50, A ×1.90, B ×1.45, C ×1.15, noise ×0.85**, with deviations scaled 3×. A bomb that's on-archetype outweighs a filler that isn't.
   - **Role bonuses with diminishing returns** — the classic sealed truth that removal is king but the *fifth* piece matters less than the first. Removal bonus schedule: **1st = 4.00, 2nd = 2.40, 3rd = 1.60, 4th = 0.80, 5th = 0.40.**
   - **Curve penalty** — a soft cost (weight 0.10) for mana-curve deviation from a per-pool target.

3. **Hard constraints (the anchors).**
   - **`must_include`** — cards Anthony marked as his strongest picks become **hard LP constraints**: the deck *must* contain them. This is how we bake real human judgment into the optimizer rather than hoping the objective reproduces it.
   - **`quality_sum` dual floor** — the LP's total quality must **match or beat** the quality of Anthony's own reference build for that pool. The optimizer isn't allowed to return something a strong player would consider a downgrade.
   - Deck-shape constraints: 23 nonland cards, a color-balanced manabase (per-color land ratio capped so you don't get an 11/5 split), bomb protection (rare/mythic bombs cost the LP >2 filler cards to displace).

4. **Structural priors — directional, not gating.** Curve, removal density, creature count, and archetype density used to be near-hard targets; we deliberately **demoted them to soft directional guidance with extreme-flag floors** (five flags: removal < 1.0, a single CMC bucket ≥ 11, empty 2–4 drops, a runaway adjacency ratio, creatures < 10). Rationale learned the hard way: forcing a removal or curve *count* drags in cards a strong player correctly cuts. The hard anchors stay `must_include` + `quality_sum`; everything structural is a nudge.

5. **Solve → build.** The LP returns the card set; a manabase is fitted; the result is validated against the structural flags and the quality floor. Output is the 23 + lands with per-card rationale.

**Why an LP and not a heuristic or a simulator?** Sealed deckbuilding is a genuine constrained-optimization problem (maximize quality/synergy subject to count, color, and curve constraints), which is exactly what LP solves optimally and fast. We considered game-simulation for evaluation and rejected it as the primary loop — the calibration signal we trust most is *Anthony's actual reference decks and real play records*, not simulated win-rates against an unknown metagame.

**Honest state:** calibrated to 6 SOS pools + one post-cutoff generalization set (TMNT). Known gaps: `role_coverage_bonus` isn't in the objective yet; axis interactions (high-CMC decks needing more removal) aren't modeled — each axis is currently ~independent.

---

## 2. Per-set calibration workflow (the LLM profiler) 🟢

A tool that only works on sets we hand-calibrate is worthless the week a new set drops. So the biggest strategic question we answered was: **can an LLM profile a brand-new set fast enough to matter?** The workflow is three filters in series:

1. **LLM profiler** (Opus-class, ~28 min/run, ~$5–6) reads the new set's Oracle text and nominates archetype-best candidates per archetype — fast, broad, set-aware.
2. **Stage 1 base_quality screen** (deterministic + cheap LLM) drops anything below an objective quality floor — the "regression to mediocre" guard.
3. **Human edit pass** (~20–30 min) intervenes only at the genuinely subjective margins that survive both filters.

**Validated on TMNT**, a set released *after* the model's training cutoff (zero leakage): archetypes identified 10/10 from Oracle text, ship-ready in a 30-minute edit pass. The headline metric is deliberately **edit-pass-time-to-ship-ready**, not recall against one person's picks — because we concluded (after measuring it) that `must_include` selection is inherently subjective: two strong players disagree on filler-vs-include, and neither is "right." The profiler's nominations and a human's picks are both defensible; the framework screens the former through an objective floor and accepts human judgment at the margin.

---

## 3. Synergy graph 🟢 / Revival detection 🟠 (tabled — an instructive failure)

### 3.1 The synergy substrate 🟢

24 archetype-specific synergy graphs (NetworkX), nodes keyed by Scryfall Oracle ID, edges weighted and *typed* with reasons: `shared:{role}`, `implicit:{event}` (a producer→consumer link over complementary roles, e.g. a token-maker into a sacrifice payoff), `complement`, and `tribal:{tribe}`. The graphs feed Stage 3's synergy awareness and the legacy Mode-B feature tabs.

A known structural limit: `COMPLEMENTARY_PAIRS` (the declaration of which role pairs generate edges) wasn't extended for some set-specific roles, so a couple of SOS engines produce sparse graphs (edge:node ratios ~0.03 vs 10–100× for older engines). The taxonomy classifies the cards correctly; the graph just doesn't link them. Fixable by extending the declaration or deriving pairs from the taxonomy.

### 3.2 Old-card revival detection 🟠 — why we shelved it, honestly

The dream feature: when a new set drops, automatically flag **old cards that gain meaningful new synergy support** (and are cheap and eternal-playable) — cards poised to jump in price and playability. We built a symbolic extractor over the synergy graphs and put it through a **pre-registered kill gate** (metrics and thresholds frozen *before* looking at results).

It failed cleanly, and the reason is worth stating because it generalizes: the synergy graph encodes **undirected, pairwise synergy**, which is intrinsically a *connectivity/popularity* property. "Revival" is a **directional, marginal, counterfactual** notion — *this specific new card gives this specific old card support it lacked before.* Our revival score correlated **0.948 with the number of new cards touching a node** — i.e. it was measuring graph hub-ness, not revival. Re-weighting (sum → max → baseline-normalized lift) all failed for the same root cause: **you can't recover a directional-marginal signal from an undirected-aggregate one.** The design space for symbolic aggregations is exhausted.

**Crucial distinction:** we killed a *detector*, not the *thesis*. The thesis — "new mechanical support makes old cards rise" — was never tested here; we just never got a trustworthy watchlist out of the symbolic approach. A real revival detector would need a substrate that encodes directional *enabling* and a counterfactual baseline (LLM reasoning over the specific new→old pair, or a directional/temporal graph) — a much bigger build we've deferred until the thesis itself is validated cheaply (see §4).

---

## 4. The price edge — PPR / revival thesis ⚪🟡 (our differentiated bet, told in full)

This is the part we most want scrutinized, because it's the one genuinely differentiated play and it's **unproven**.

### 4.1 The thesis

**When a new set drops, old cards that gain new mechanical support rise in price, and the tool can flag them ahead of the market.** If true, the synergy/price basket has a real, defensible edge and becomes the hero feature. If the tool can't beat naive baselines, the "edge" is aspiration and the terminal stays a nice-to-have. Everything below is built to find out which — for the cost of a day of setup plus one release cycle, not a big arc.

### 4.2 The one proprietary asset: the price archive 🟡

We run a **daily snapshot of Scryfall bulk prices → local SQLite**, keyed on `(snapshot_date, oracle_id)`. This matters because *price history is otherwise gone*: Scryfall bulk is current-snapshot-only, MTGJSON gives a trailing 90 days, and scraping deeper sources is out of bounds. Every day we don't snapshot is history we can never recover. The archive is small today (days, not months) and non-regenerable — which is exactly why it's the moat: in a few months it's a clean, private retrospective dataset nobody else has for these cards. (It's freshly integrity-checked and backed up off-machine.)

### 4.3 How we intend to prove (or kill) the edge — pre-registered forward test

Because there's no deep history to backtest, the decisive test is a **pre-registered forward test**, run with the same discipline that cheaply killed several other hypotheses:

- **Before a set drops**, we commit (timestamped, locked): a **ranked watchlist** of old cards we predict the set revives, each with the specific new card(s) creating the support, current price, and the formats where it's playable — plus the **frozen baselines and go/no-go thresholds**.
- **Baselines it must beat** (a rise is meaningless otherwise): **B-reprint** (cards reprinted in the set — these usually *fall*; a signal that surfaces reprints is inverted), **B-obvious** (cards WotC publicly built around — the market already knows), and **B-random** (matched cheap old cards in the same formats — captures general drift).
- **Metrics** over a settle window (drop-day → +21d): per-card hit = price rise ≥ a relative threshold **and** ≥ an absolute dollar floor (to filter penny-stock noise); aggregate **precision@K**, **median uplift vs baselines**, and **rank-correlation** between signal strength and realized move.
- **A power/null step (the part we're proudest of methodologically):** we bootstrap the B-random pool to estimate what "noise" looks like at our sample size, so the go/no-go **thresholds are frozen from data, not guessed** — and no single set is treated as "decisive." Small-n is the real risk (a ~10–15 card watchlist on one drop is nearly one event); we require consistency across drops.
- **Calendar:** a caveated Marvel retrospective now (licensed + theme-driven → weak prior), a **Hobbit dry-run (Aug 14)**, and an in-universe **Reality Fracture run (Oct 2)** as the cleanest test. A GO justifies building the LLM/directional revival detector; a NO-GO rests the whole price-edge pivot.

**Decoupling that makes this cheap:** the forward test needs *a watchlist*, not a working detector. So the watchlist is **human/Grok-curated** (Anthony + a domain friend pick the ~10–15 old cards they think the set revives) and scored against the archive. We validate "is the thesis true" *before* spending on "can we automate it." That ordering is deliberate.

### 4.4 Where the price product could go (fully conceived, unbuilt) ⚪

If the thesis validates, the roadmap is a **finance/speculation layer** — generalized price-to-power scanning plus revival detection — potentially as the first *paid* surface, since that's the one place willingness-to-pay clearly exists (comp: Quiet Speculation has run a paid MTG-finance sub since 2009). The conceived feature set: per-card "fundamentals" pages; price charts with event overlays (reprint/ban/rotation/PT-win markers); a card screener; relative-value comps (revival logic as comparables); spoiler-driven signal alerts ("a card you hold was just enabled"); portfolio analytics with reprint/rotation risk; and — the credibility feature — **public backtesting of the signal**, which turns the validation gate into a track record. The honest read: **the data pipeline is the moat and the hard part; the terminal UI is the easy part** (and the pipeline plays to a data/ETL background, not a Python-heavy one).

---

## 5. Ratings, cheat sheets, legacy Mode-B tabs

- **Dual ratings — Raw Power + Meta Resistance** ⚪ — planned, expressed strictly as bands (High/Med/Low). Meta Resistance is band-only *on purpose*: exact win-% prediction is noise, and false precision there would be dishonest.
- **General cheat sheets** ⚪ — mulligan rules, game plans, key sequencing. Scoped, not built.
- **Legacy Mode-B feature tabs** 🟡 (Streamlit prototype layer): Synergy Finder and Bridge Cards (revived, working), a Deck Builder (works, set-agnostic), and PPR Scanner / Card Database / Cross-Engine (present but need a small adapter over the new profiler data). These are the seeds of Mode B; the current Streamlit shell is a placeholder, not the intended vehicle.

---

## 6. A design principle worth surfacing: claim strength

The tool takes **weak claims** (suggestions the human should verify — e.g. `must_include` nominations), **medium claims** (defaults that stand unless overridden — archetype tiers), and **strong claims** (mechanically-derived assertions — Stage 1 base_quality). This is deliberate honesty: the framework only asserts confidence where it's earned, and defers to the human (lived MTG experience is the heaviest vote) everywhere subjective. It's why ratings are banded and why the profiler's output is screened rather than trusted wholesale.

---

## 7. Conceived-but-unbuilt (the backlog, grouped) ⚪

A curated view of what's been spoken about or jotted down but not built. Included because you asked to see the whole idea space, and because some of these are where alternative-solution feedback would help most.

**Mode B, in depth.** Mode B has slogan-level framing but no committed design. The core unresolved fork: **"3 paths, pick one" (prescriptive)** vs **"7 signals, build your own conclusion" (information-dense)** — very different products. It's currently *deferred* on an explicit argument: a rich, transparent **Mode A rationale panel delivers ~80% of Mode B's value** without the interactive multi-step flow. Trigger to un-defer: if users routinely override Mode A's auto-picks, or the user base grows past one. The intended UI is a **Bloomberg-terminal aesthetic** (dark, dense, tabular, color-coded signals, command bar, a live valuation "ticker") — which is also why Streamlit (rerun-everything state model) is the wrong long-term vehicle; FastAPI+React or similar is floated.

**Stage-3 calibration extensions.** (a) **Axis-interaction modeling** — compensation dynamics are real (high-CMC decks need more removal; aggro needs less removal, more evasion) but the LP currently treats axes as independent; candidate mechanisms are conditional gates, joint thresholds, or archetype-specific target families. (b) **Per-archetype lean axes** — the global aggro/midrange/control axis breaks down for cases like graveyard-Lorehold vs midrange-Lorehold. (c) **Multi-home cards** — ~58% of a set's cards carry multi-archetype affinity in profiler output; how Stage 2/3 should split their contribution is unresolved. (d) **Statistical/learned curve targets** to eventually replace hand anchors (gated on having ≥2 calibrated sets — a live tension with "anchors before formulas").

**Card-scoring refinements** — an `effect_scope` dimension (buff-all vs buff-one), tighter strong-vs-weak regex tiers, a stat-efficiency (P+T vs CMC) term, a rarity floor to stop "your bomb is noise-tier" outputs, and mana/activation-cost awareness (a free recursion loop should outscore a mana-gated one).

**Bigger architecture bets** — a **directed** synergy graph with cycle detection (real loop modeling, which also would have helped revival detection); a graph database if/when cross-set queries get heavy; a **multi-agent profiler team** (specialists per axis emitting calibration *prescriptions* like "this set's removal density is 1.2× standard"); and a formal **cross-stage contract framework** (a lesson from a plumbing bug where a Stage-1 classifier extension did nothing downstream until explicitly wired).

**New modes and formats** — a **coaching/trainer mode** (quiz the user's pick/cut decisions, grade against the engine) whose value notably *doesn't decay between sets*; **draft** support (blend our structural, day-one, pool-conditional signal with 17Lands' aggregate/lagging data rather than opposing it); **paper prerelease sealed** (same engine, camera-based pool input); and, furthest out, **Commander** (the biggest prize but the hardest, because "table-appropriate power level" is a subjective, non-computable objective).

**Distribution & product** — shareable terminal-style build reports (each use is marketing), a **contributory results-data loop** (users contribute play results — the moat free incumbents lack, and how 17Lands won its category), a **creator-tier** selling the 24-hour day-one calibration edge, and the **"Evolving Oracle"** framing (the same set's analysis visibly sharpens from day-1 to day-30 as data flows in — the confidence label moves low→high). A first-pass revenue sizing puts this realistically at solo/lifestyle scale (~$50–200k/yr), with the honest conclusion that **~90% of revenue variance is distribution and market norms, not engine quality** — and a corollary we'd like challenged: **widen along the money axis (finance) before the format axis (more formats).**

---

## 8. Known limitations & ceilings (stated plainly)

- **The taxonomy ceiling.** On a theme-driven set (Marvel), engine-capture baselined at **22%**, bounded by a one-archetype-per-pair taxonomy. Two cheap fixes were falsified under pre-registered gates (a theme-coordinate refactor's apparent +80pp was a cluster-size confound; a base-quality floor added +0pp). The expensive fix — a taxonomy/archetype-selection overhaul — is real but not currently justified, so **sealed is deliberately "done-for-now."** SOS-calibrated instrument, mapped ceiling on theme-driven sets, one open generalization question (a second SOS-like set).
- **Card-scorer blind spots** — enumerated in §1.1; they're intrinsic to a rules scorer and are precisely why a "just add a base-quality floor" patch didn't move results (the cut bombs were mostly *color-ineligible*, i.e. an archetype-selection problem, not a scoring one).
- **N=1-ish calibration** — six SOS pools plus one post-cutoff generalization set. Real, but not broad.
- **Price edge is unproven and small-n** — see §4; the whole point of the forward test is to not fool ourselves.
- **Reproducibility footgun we found** — a warm vs cold LLM-score cache can flip a pipeline output; we now pin the scoring regime. Mentioned because it's the kind of thing outside eyes catch.

---

## 9. Where we most want steering (the open forks)

If you read nothing else, react to these:

1. **Is the price-timed revival/undervaluation edge worth pursuing at all?** The archive is the only real moat and the thesis is unproven. Is the forward-test design sound, or is single-set small-n fatal? Are there signals or data sources we're not considering?
2. **Revival substrate.** We showed an undirected synergy graph can't express directional-marginal revival. Is a directional/temporal-graph or LLM-pair-reasoning rebuild worth it — or is a human-curated watchlist + price validation the honest ceiling?
3. **Sealed's taxonomy ceiling.** Is the one-archetype-per-pair → multi-archetype/theme-aware overhaul worth the investment, or is resting sealed the right call?
4. **Mode A vs Mode B.** Is "a transparent Mode A rationale panel ≈ 80% of Mode B's value" right, or is the signals-explorer actually the product?
5. **Money axis before format axis.** Is productizing the finance/speculation layer the right next expansion, ahead of draft / paper-prerelease?
6. **Scoring architecture.** Rules-first with LLM override vs moving card scoring to an embedding/LLM-native approach given the blind spots — worth the change, or is the hybrid correct?
7. **Calibration.** With ~1–2 calibrated sets, when do statistical/learned targets earn primacy over hand anchors? Is 17Lands the right external ground-truth to fold in, and how?

*Anything we've framed as settled that you'd reopen is exactly the feedback we want.*
