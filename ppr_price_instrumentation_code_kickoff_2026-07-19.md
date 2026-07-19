# Code Kickoff — PPR Price Instrumentation & Scoring Harness (v1)

> **▶ Point Code at:** main checkout `C:\dev\the-oracle-mtg` — create and work on branch `ppr-price-instrumentation` (`git checkout -b ppr-price-instrumentation`). **NO worktree** — this task reads gitignored bulk data (`price_history.sqlite`, `default-cards.json`) that lives only in the main checkout, which a worktree would not carry.

**Status:** READY FOR CODE — Anthony-ratified §8 (Rule-4) 2026-07-19; Cowork-drafted + owned. Grounded against the committed archive (`price_history.sqlite`, verified 2026-07-19: table `price_history`, 153,113 rows, 4 snapshot days 2026-07-16→07-19; `PRAGMA integrity_check: ok`; off-machine backup taken 2026-07-19).
**Type:** New standalone read-only module on the PPR/synergy track. **Not** sealed-pipeline code. Sibling to `revival_extractor.py` (the watchlist *producer*); this is the watchlist *scorer* + the general price-movement instrument.
**Implements:** Workstream 1 of the price-instrumentation + thesis-test direction (Anthony-aligned 2026-07-18). It is the "backtest harness" named in `sealed_done_for_now_decision_2026-07-16.md` §6 and the scoring engine `ppr_edge_validation_spec_2026-07-16.md` §5–§6 pre-registers against.
**Governance note:** production module → Code's job (correct brief→Code path). Cowork drafted this brief and will independently verify the committed artifact + tests before trusting any metric.
**Recommended model:** Opus 4.8 (code default per the 2026-06-13 convention).
**Branch:** new branch off `master` (e.g. `ppr-price-instrumentation`). Reads the local gitignored `price_history.sqlite` directly; does not depend on the `revival-extractor` branch (it consumes a watchlist JSON, not extractor code).

---

## §0 Why this exists (the gap it closes)

The PPR spec's go/no-go numbers (§6: "≥50%", "≥$1.00", "top-20", "a pre-set margin") are still **placeholders**, and §6 vs §10 are in tension — §6 calls Reality Fracture "decisive," §10 says treat any single drop as directional and confirm across ≥2. With a ~10–15 card watchlist scored on one set event, that tension is the whole ballgame: **the threshold choice decides whether the test can detect anything at all.** A margin set by vibe either can't reject the null (too strict for n≈15) or rubber-stamps noise (too loose).

So this harness does not merely *apply* thresholds. Its core job is to **estimate the null distribution** — how often cheap old cards move ≥X% / ≥$Y in a W-day window around a drop — so the §6 numbers are frozen **from data**, and every "edge" claim is expressed as *"beats the resampled B-random null at the pre-registered percentile,"* not *"went up."* This is the EV-disciplined ordering: measure what noise looks like before declaring signal.

---

## §1 Goal & what it produces

Three capabilities, one read-only module (suggested `ppr_backtest.py`):

1. **Movers report** — for any (start_date, window) over the archive, per-`oracle_id` absolute and percent price change, ranked; with NULL/missing-day handling made explicit and correct.
2. **Watchlist scorer** — given a pre-registered watchlist JSON (the artifact `revival_extractor.py` / human curation emits) + a drop date + settle window, compute the PPR-spec §6 metrics: per-card hits, precision@K, median uplift vs baselines, and rank-correlation between signal strength and realized move.
3. **Null-distribution / power estimator** — bootstrap/permutation over the B-random pool to produce (a) the null hit-rate and null distributions of precision@K and median-uplift, and (b) a small **power table** showing what GO margin is distinguishable from noise at the planned K and n. This is what turns §6's placeholders into frozen, pre-registered numbers.

The **Marvel (`msh`) opportunistic retrospective** (PPR spec §3.3, expiring ~September) is the first real exercise of all three — a plumbing smoke test **and** the first empirical estimate of the null base rate — heavily caveated (Marvel is licensed + theme-driven; a weak prior, not a verdict).

---

## §2 Scope — STRICT

- **New read-only module** + a committed test suite. Reads the archive, Scryfall bulk, and (Marvel path only) MTGJSON AllPrices. **Writes nothing back** to the archive.
- **Touches NO sealed-pipeline code** and **does not modify** `price_snapshotter.py`, `revival_extractor.py`, or `synergy_graph.py`. If a metric genuinely needs something only those modules expose, **stop and flag** (Rule 1) — do not reach into their internals.
- **No LLM in v1.** Pure numeric/statistical work over prices.
- Watchlist and baseline lists are **inputs** (JSON), not things this module curates. B-obvious is a human-supplied list (see §5); the module does not decide what is "obvious."
- Do **not** attempt to produce a thesis verdict from the current 4-day archive — there is no signal in 4 days. The archive is for building/validating the instrument against; real reads come from Marvel (now) and the forward drops (Aug/Oct). State this in the module header.

---

## §3 Investigation-first (MANDATORY — inventory + baseline before any prescriptive code, per brief discipline)

Produce a short findings file (`ppr_backtest_s3_findings.md`) answering these **before** writing §4 logic. Several are genuine unknowns that change the design:

1. **Archive shape.** Confirm schema (below), NULL rate on `usd` per day, how many distinct `oracle_id`s carry a non-NULL `usd` on a given day, and the price distribution (esp. the density of the `< $3` "cheap" band the candidate universe lives in). Verified schema to build against:
   ```sql
   CREATE TABLE price_history (
       snapshot_date TEXT NOT NULL,  -- YYYY-MM-DD (UTC)
       oracle_id     TEXT NOT NULL,
       name          TEXT,
       usd           REAL,           -- non-foil; NULL = no market data that day
       usd_foil      REAL,
       usd_etched    REAL,
       set_code      TEXT,
       scryfall_updated_at TEXT,
       PRIMARY KEY (snapshot_date, oracle_id)
   );
   CREATE INDEX idx_price_history_oracle ON price_history(oracle_id, snapshot_date);
   ```
2. **Missing-day / NULL policy — DECIDE AND DOCUMENT before coding the window function.** Snapshots may skip days; `usd` may be NULL on a present day (`NULL` = no market data that day, confirmed by the snapshotter audit). Define the window-delta contract explicitly: does t0/t0+W snap to nearest-prior available snapshot within a tolerance? What is the max gap tolerated before a card is dropped as "unmeasurable" rather than silently mis-measured? (This is a correctness trap of exactly the kind the pipeline-integrity review caught — a silent wrong number is worse than a dropped card.)
   - **LANDMINE (from the 2026-07-16 snapshotter audit, do not re-introduce):** `usd = 0.5` is a **real price** — 84 rows are genuine fifty-cent cards (e.g. Renegade Doppelganger, Shrieking Mogg). It is **NOT** a fallback/sentinel. The "0.5 = fallback price" belief was a false premise that leaked out of the `scryfall-data` skill's example into a docstring; there is no `safe_price(0.5)` in the pipeline. Treat only `NULL` as "no data." Any code that special-cases 0.5 is wrong.
3. **Join-key coverage.** `oracle_id` is the shared key across `price_history`, the synergy-graph nodes, and `default-cards.json`. Measure the actual overlap. The scorer needs legality + reprint status from Scryfall (`price_history` has no `legalities`/`oracle_text`) — confirm the join is clean and quantify unmatched rows.
4. **Marvel path feasibility — the biggest unknown.** MTGJSON `AllPrices` is keyed by MTGJSON UUID/set, **not** `oracle_id`. Investigate the UUID→`oracle_id` (or name+set→`oracle_id`) mapping and its failure rate **before** building the Marvel retrospective. If the mapping is lossy enough to bias the null estimate, **flag it** — a caveated smoke test is fine, a silently biased base rate is not. (`marvel_ingest.py` / `marvel_msh_card_data.json` may already carry part of this mapping — check first, reuse don't refork.)
5. **Baseline pool sizing.** How large is the eligible B-random universe (cheap, eternal-playable, old, in the graph) once §3.1/§3.3 filters apply? The bootstrap's usefulness depends on it; report the count.

---

## §4 Approach (v1) — build after §3 lands

**A — Price-series accessor.** A clean per-`oracle_id` time-series read using the `(oracle_id, snapshot_date)` index, applying the §3.2 missing-day/NULL policy. One well-tested function; everything else composes on it.

**B — Movers.** `delta(oracle_id, t0, window) -> {abs, pct, t0_price, t1_price, measurable: bool}`; a ranked movers report over a candidate set. Percent change guards against tiny denominators (the penny-stock trap, PPR spec §10) — report abs alongside pct always.

**C — Hit classifier.** `hit = (pct >= REL_THRESHOLD) and (abs >= ABS_FLOOR)`, both parameters (defaults are §8 Anthony-frozen, not hard-coded magic).

**D — Watchlist scorer.** Input: watchlist JSON (ranked, each row ≥ `oracle_id`, `signal_strength`; the `revival_extractor` output already carries these) + drop_date + settle window. Output: per-card measured move + hit; **precision@K**; **median uplift** of watchlist vs B-random and vs B-obvious; **Spearman rank correlation** between `signal_strength` and realized pct move (does *stronger* signal → *bigger* move, not just directional). Emit machine JSON + a readable table.

**E — Null-distribution / power estimator (the §0 payload).**
- Draw R (e.g. 2000, seeded) random size-K watchlists from the B-random pool; compute the null distribution of precision@K and median-uplift.
- Report the null hit-rate (base rate of a ≥threshold move) and the observed-watchlist percentile against the null.
- Emit a **power table**: for a grid of (REL_THRESHOLD, ABS_FLOOR, K), the null hit-rate and the median-uplift margin at the 95th null percentile — i.e. *"to claim GO at this K and n, the watchlist must beat B-random median uplift by ≥ M."* This is the artifact Anthony uses to freeze §6.
- **Grid span — AMENDED 2026-07-19 (Anthony), per §3.6.** The grid **must** span ABS floors well below $1.00 — e.g. $0.10 / $0.25 / $0.50 / $0.75 / $1.00 — against REL e.g. 25% / 50% / 100% / 200%. Each cell is evaluated as the **joint `REL ∧ ABS` constraint**, not as two independently swept axes: on a sub-$3 universe the two interact (a $0.20 card tripling is +200% and $0.40, clearing REL but not a $1.00 floor), so an independent sweep would misreport the achievable region. §3.6 measured that at REL=50% ∧ ABS=$1.00 only **3.1%** of the B-random pool can hit on a bare-threshold move, and 91.8% of the pool is sub-$1 — i.e. the ABS floor, not REL, is doing the work. **The provisional 50% / $1.00 is one grid point, not the operating threshold.**
- Determinism: fixed RNG seed → byte-identical bootstrap output. (Note: workflow scripts forbid `Math.random`; this is ordinary seeded Python `random`/`numpy` — fine, just pin the seed.)

**F — B-reprint sanity check.** Score the reprint set too and confirm it behaves as the spec predicts (typically falls) — an inverted signal (watchlist ≈ reprints) is a red flag surfaced here, cheaply.

---

## §5 Baselines (PPR spec §5 — this module consumes them, does not invent them)

- **B-random:** matched random sample of cheap, eternal-playable, old cards in the same formats — module builds this pool from Scryfall filters + the archive (deterministic, seeded). Captures general drift/rotation.
- **B-obvious:** cards WotC publicly built around — **human-supplied JSON input** (Anthony + domain friend). The module scores it; it must not try to infer "obvious."
- **B-reprint:** cards reprinted in the incoming set — excluded from any watchlist, scored only for the §4F sanity check.

Edge claim (per spec §6): watchlist median uplift **materially exceeds B-random and B-obvious** at the pre-registered K — where "materially" is now the data-frozen §4E margin, not an adjective.

---

## §6 Metrics (PPR spec §6, made concrete)

Per card: abs + pct change over settle window (default drop-day → +21d). Hit = `pct ≥ REL_THRESHOLD AND abs ≥ ABS_FLOOR`.
Aggregate: precision@K; median uplift vs B-random and B-obvious; Spearman(signal_strength, realized_pct).
Verdict framing (carry into the pre-registration doc, not hard-coded): **no single drop is "decisive"** — reconcile spec §6↔§10 toward a small evidence stack (Marvel weak prior + Hobbit dry-run + Reality Fracture), requiring *consistency across drops* rather than one clean win. The power table (§4E) is what makes each individual drop's result interpretable instead of over-read.

---

## §7 Acceptance gate (pre-registered) & Definition of Done

- **§3 findings file committed** before §4 code — including the §3.2 missing-day policy decision and the §3.4 Marvel-mapping feasibility call.
- **Unit tests in the same commit as the metric code** (pipeline-integrity Definition of Done). Synthetic temp SQLite DB with hand-authored series proving: window-delta math (including NULL day, missing day, gap-beyond-tolerance → `measurable: False`); hit classification at boundaries; precision@K; median-uplift; Spearman on a known-monotone and a known-flat series; bootstrap reproducibility under a fixed seed. **Do not validate metrics against the live 4-day archive — it has no signal;** correctness is proven on synthetic fixtures with known answers.
- ~~**Marvel smoke run** committed as a caveated example output~~ — **REMOVED 2026-07-19 (Anthony)**, superseded by the §8.4 amendment: Marvel is deferred, so this item is not achievable in this brief's scope. **Replaced by: §4E null/power table computed and committed on the archive's own B-random pool** (~15.8k cards, §3 findings §3.5). Carries the same "no thesis verdict from a 4-day archive" caveat (§2).
- **Read-only guard** — a check that no sealed-pipeline / snapshotter / extractor file changed; sealed smoke still passes.
- **Determinism** — same inputs + seed → byte-identical outputs.
- **`oracle-validator` + `oracle-code-auditor` PASS.** Report commit SHA + `git log --oneline` per git discipline. Cowork independently verifies committed metrics + tests before any number is trusted.

---

## §8 Decisions — RATIFIED by Anthony 2026-07-19 (Rule-4)

1. **Module scope-lock — RATIFIED.** Read-only movers + watchlist scorer + null/power estimator; watchlist & B-obvious are inputs, not curated by the module (§2). The module writes nothing to the archive.
2. **§6 thresholds — RATIFIED as provisional + freeze-later.** Starting defaults for the Marvel smoke run only: REL_THRESHOLD 50% / ABS_FLOOR $1.00 / K=20 / settle 21d. These are **provisional and non-binding**; the §4E power table is the instrument that *revises* them, and the final numbers are frozen off that table **before** the first pre-registered (Hobbit/Reality Fracture) run — not now. Do not treat the defaults as the go/no-go line.
3. **Missing-day tolerance (§3.2) — RATIFIED 2026-07-19: 3 days.** *(Was: deferred to Code's §3 findings.)* The window-delta contract in `ppr_backtest_s3_findings.md` §3.2 is ratified as proposed: **tolerance = 3 days on both endpoints, backward-only snap** (never resolve forward past the requested date), **drop-not-impute** (unresolved endpoint → `measurable: False` into a reason-coded census, never imputed or zero-filled), plus the degenerate-window and non-positive-`t0` guards, with **per-endpoint gap disclosure** (`t0_resolved` / `t0_gap_days` / `t1_resolved` / `t1_gap_days`) on every scored row. Tolerance remains a parameter, not a constant.
4. **Marvel path (§3.4) — RESOLVED 2026-07-19: DEFER.** *(Superseded text, kept for the audit trail: "DEFERRED to Code's §3 findings, default (a). If the MTGJSON→`oracle_id` mapping is too lossy, ship Marvel as a labeled-lossy smoke test with a loud caveat (Anthony's leaning), rather than skipping it — unless §3.4 finds the mapping so degenerate the null estimate would be misleading, in which case flag-and-stop for an Anthony call.")*
   - **Dangling-reference fix.** The original "default (a)" had **no antecedent** — this brief never enumerated an (a)/(b) for the Marvel path (§1's `(a)`/`(b)` is the unrelated null-estimator output list). For the record, the intended antecedent was: **(a) = ship Marvel as a labeled-lossy smoke test; (b) = skip it.** The default was (a).
   - **The premise is corrected and the default is overridden.** §3.4 of `ppr_backtest_s3_findings.md` established that the mapping is **not** lossy — `marvel_msh_card_data.json` already carries `oracle_id`, 314/314 resolving in both archive and bulk, and MTGJSON exposes `scryfallOracleId` directly. The blocker is different and was not foreseen here: **`msh` dropped 2026-06-26 while `price_history.sqlite` begins 2026-07-16**, so the retrospective cannot run on our archive at all. Sourcing it externally (MTGJSON `AllPrices`, 90-day retention) is a new dependency *and* introduces a **per-uuid vs per-oracle regime mismatch** — a different measurement instrument, not a labeling problem a caveat can fix.
   - **Decision: neither (a) nor (b) — DEFER.** The Marvel retrospective moves to a **separately-scoped follow-on** that includes the AllPrices ingest and a regime-reconciliation check. It is not skipped and not shipped lossy here. §7's DoD is amended accordingly (see §7).

*Ratification recorded in chat 2026-07-19; this section is the audit trail for the PPR-track (non-numbered-phase) decision. Items 3 and 4 resolved 2026-07-19 after the §3 findings landed: §3.2 tolerance ratified at **3 days** (backward-only snap, drop-not-impute, gap disclosure); §3.4 resolved to **DEFER**; §4E grid span amended per §3.6.*

---

*Cross-refs: `ppr_edge_validation_spec_2026-07-16.md` (the pre-registration + go/no-go this scores), `revival_extractor_earned_negative_decision_2026-07-18.md` §6 (why watchlist curation is decoupled from detector-building), `revival_extractor_code_kickoff_2026-07-16.md` (the watchlist producer this consumes), `price_snapshotter.py` (the archive source, do-not-touch), `sealed_done_for_now_decision_2026-07-16.md` §6 (the "backtest harness" this fulfils), `ai_tool_governance.md` (brief→Code handoff + Definition-of-Done test rule).*
