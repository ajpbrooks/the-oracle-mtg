# PPR Revival Forward Test — The Hobbit (HOB) Pre-Registration — RE-ANCHORED

**Supersedes:** `hob_prereg_2026-08-06.md` (scaffold, never filled, never committed).
**STATUS: SCAFFOLD — NOT YET LOCKED.** Valid only once every `«FILL»` slot is filled and it is **committed via git**. Cowork drafted; **Anthony/Code fill and commit** (Cowork never runs git).

**Drafted:** 2026-08-15 (Cowork) · **Decision authority:** Anthony (Rule 4).

---

## §0-pre — Why this document exists and what was lost

The 2026-08-06 pre-registration was drafted but never filled or committed. HOB prerelease ran **Aug 7–13**; retail release was **Aug 14**. The original design — "commit before the drop can move old-card prices" — **is no longer achievable for the spoiler/prerelease window.** That property is gone and cannot be recovered by re-dating a document.

**What was NOT lost (verified against `price_history.sqlite`, read-only, 2026-08-15):**

- The archive survived the drop window. Coverage `2026-08-06 → 2026-08-15` is continuous except **2026-08-12** (one missing day, inside the ratified 3-day backward-snap tolerance). Max `snapshot_date` = 2026-08-15, 38,626 rows.
- The **2026-08-06 snapshot exists and is pre-prerelease** — a clean pre-drop price anchor is banked whether or not it is used as `t0`.
- The pre-HOB null windows (`07-16 → 07-28` clean 12d; `07-16 → 08-06` 21d) are intact and usable for threshold derivation.

**What this re-anchor tests instead.** HOB is Standard-legal — the first Tolkien Standard set. Standard-driven repricing of old cards happens as decks settle over **weeks**, not on spoiler day. Measurement (§0-meas) shows the broad wave has **not** happened yet. So a lock dated today is a genuine forward test of the **post-release settling wave**, not a re-labelled hindsight exercise — provided the watchlist is frozen before that wave runs.

**Honesty clause (carry into every readout of this run).** This is a **weaker** test than the original design. It measures the second wave only. The first wave is unmeasured and is treated as contaminated. Any writeup must say so. Hobbit remains the **non-kill-eligible dry run**; **Reality Fracture (Oct 2) is the decisive pre-registered run**, and the value of this run is protocol shakeout under real conditions.

---

## §0-meas — Cowork measurements taken 2026-08-15 (read-only, before any curation)

These were taken **before** any watchlist curation, and are recorded here so the contamination is on the record rather than in someone's head.

**Proxy caveat (important).** These are over *all* paired cards with `usd` non-null and `usd < $3.00` at the start date — **not** the frozen §A universe (which additionally requires eternal-playable, first-paper-printing ≥ 2 years, and in-graph). Treat as order-of-magnitude only. The authoritative grid is the Code power-table run (§D, `«FILL»`).

**M1 — the post-drop wave has not broadly fired.**

| Window | Paired n | Hit rate @ REL≥100% ∧ ABS≥$0.25 |
|---|---|---|
| Pre-HOB 12d (07-16 → 07-28) | 28,620 | 0.077% |
| Pre-HOB **21d** (07-16 → 08-06) | 28,548 | **0.137%** |
| Post-drop 9d (08-06 → 08-15) | 28,688 | 0.087% |

**M2 — the 12-day null understates a 21-day horizon by ~1.8×.** The 08-06 scaffold proposed freezing §D against the *12-day* null (0.082%) while running a *21-day* horizon. That is anti-conservative: it makes the bar look easier to beat than it is. **The null window must match the test horizon.** This is a real defect in the superseded scaffold, caught by measurement.

**M3 — specific cards have already repriced.** 97 cheap non-HOB cards cleared 50% ∧ $0.25 between 08-06 and 08-15; 25 cleared 100% ∧ $0.25. The largest include **Prime Speaker Vannifar** ($2.15 → $18.43, +757%), **Knucklebone Witch** ($2.29 → $11.85, +417%), **Magda, the Hoardmaster** ($1.17 → $2.75, +135%), **Krenko, Mob Boss** ($1.67 → $2.84, +70%), **Quirion Ranger** ($1.47 → $2.50, +70%). Elf / Goblin / Dwarf — HOB's GU / RB / WR guild tribes.

> **Causation is NOT established.** These may be HOB-driven, or driven by bannings, a combo discovery, or an unrelated release. The claim made here is only "already moved," which is sufficient for the exclusion rule below. Do not write them up as confirmed HOB revivals.

**M4 — a `p0` floor makes the test harder, not easier (counterintuitive).** At the primary bar over the 21-day pre-HOB window: no floor → 0.137% (n=28,548); `p0 ≥ $0.50` → 0.406% (n=4,685); `p0 ≥ $1.00` → 0.320% (n=2,503). The joint bar mechanically excludes anything under $0.25 at `t0` (a card cannot double *and* gain $0.25 from below $0.25), so the unfloored pool is diluted with cards that were never eligible. **Decide the floor deliberately in §A rather than inheriting it by accident.**

---

## §0 The claim under test

When HOB's Standard metagame settles, old cards that gain new mechanical support from HOB rise in price more than naive baselines, and the tool flags them ahead of the market. Revival signal only — price-to-**power** stays parked (it inherits the sealed taxonomy ceiling; spec §2/§9).

---

## §A Candidate universe (FROZEN definition)

Per `ppr_backtest_s3_findings.md` §3.5. Rebuild the pool at `t0` — never cache "the" pool.

- **Eternal-playable:** legal in any of commander / legacy / vintage / modern (bulk `legalities`). HOB itself is Standard-legal and `hoc` is Commander/Legacy/Vintage — the *revived old card* must clear the legality filter **in the format where the new support matters**.
- **Cheap:** `usd` < $3.00, non-NULL only. **`usd = 0.5` is a real price, not a sentinel**; only NULL means "no data."
- **Old:** first **paper, non-digital** printing ≥ 2 years — computed from `default-cards.json` `min(released_at)` over paper printings, **NOT** `oracle_cards.json`'s representative-printing date (that trap silently dropped 20 real reprints in Marvel; §3.5 correction).
- **In-graph:** present in a synergy-graph node (24-graph union, via committed `synergy_node_manifest.json`).
- **Join:** on `oracle_id`; report and count every name-fallback use.

**Frozen parameter choices for this run — PROPOSED, Anthony ratify:**

| Parameter | Proposed | Note |
|---|---|---|
| Age cutoff | first paper printing ≤ **2024-08-15** (2 years) | unchanged from scaffold |
| **`t0`** | **2026-08-15** | re-anchor; snapshot confirmed present |
| **`t1`** | **2026-09-05** (t0 + 21 days) | matches the 21-day null window |
| `p0` floor | **`«FILL: none / $0.50 / $1.00»`** | see M4 — this is a real decision, not a default |
| Missing-day tolerance | 3 days, backward-only snap, drop-not-impute | ratified §3.2; note 08-12 gap is behind us |
| Bulk refresh date | 2026-08-06 (`ce4a639`, 38,623 cards) | **`«FILL: re-refresh before t0 pool build? y/n»`** — HOB shows 188 rows in-archive vs ~180 nonland / 193 unique expected; confirm complete, not still-spoiling |

---

## §B Watchlist (RANKED — fill from `hob_watchlist_curation_worksheet_2026-08-15.md`)

Target **10–15** entries. Generator: `revival_extractor.py` over refreshed HOB oracle text — **candidate generator only, not ranker** (earned negative, 2026-07-18). Ranking is Anthony (lived HOB draft/sealed read, Rule 4) + Grok domain pass.

| # | Old card | oracle_id | HOB support card(s) | Synergy rationale | Format where support matters | Price @ t0 | Conviction |
|---|---|---|---|---|---|---|---|
| 1 | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` | `«FILL»` |
| … | | | | | | | |

**K for precision@K:** `«FILL: watchlist length»` · **plus precision@5** for the high-conviction head.

### §B-excl — Mandatory exclusion rule (new in this re-anchor)

Any card that **already cleared 50% ∧ $0.25 between 2026-08-06 and 2026-08-15** is **barred from the watchlist**. Including one is hindsight, not prediction. The 97-card list is generated by the §0-meas query and must be materialised as a committed artifact before locking: `«FILL: artifact path»`.

If Anthony believes an already-moved card still has substantial upside left, it goes in **§C B-obvious**, not §B — it is by definition something the market has already noticed.

---

## §C Frozen baselines / null model (FREEZE before outcome)

- **B-reprint (EXCLUDE from watchlist):** HOB cards with a true earlier paper printing, via `min(released_at)` over paper printings. A signal that surfaces reprints is inverted. List: `«FILL after refresh»`.
- **B-obvious:** old cards the market has *already* repriced or that WotC obviously built HOB around. **Seed it with the 97 already-moved cards from §B-excl**, plus Anthony/Grok additions. The watchlist must beat this basket — `nullHit` is only the B-random floor; B-obvious is the real "adds value beyond what the market already knows" bar. In this re-anchored run B-obvious carries **more** weight than originally designed, because the first wave has already happened.
- **B-random:** matched random sample of the §A pool, same formats, drawn deterministically at `t0`. Bootstrap R = `«FILL: default 2000»` size-K draws.

---

## §D Metrics & go/no-go (FREEZE the numbers BEFORE `t1` exists)

**Metric shape (unchanged, ratified):** the go/no-go is **precision@K vs the `nullHit` base rate**. Median uplift is dead on this cheap / short-horizon regime (most cards move exactly 0%, making `reqMargin` a flat p95 artifact). Spearman(signal, realized move) is reported as colour only.

**Reference null — must be the 21-day window, not the 12-day one (M2).** Authoritative grid to come from the Code power-table re-run over the **§A-filtered** pool across `07-16 → 08-06`:

| Bar (REL ∧ ABS) | nullHit (21d, §A pool) | pool elig% |
|---|---|---|
| 25% ∧ $0.10 | `«FILL»` | `«FILL»` |
| 50% ∧ $0.25 | `«FILL»` | `«FILL»` |
| **100% ∧ $0.25 — proposed primary** | `«FILL»` | `«FILL»` |
| 100% ∧ $0.50 | `«FILL»` | `«FILL»` |

Cowork's unfiltered proxy for the same bars/window is in §0-meas M1/M4 — **for sanity-checking the Code output only, not for freezing.**

**PROPOSED frozen bar:** `REL ≥ 100% ∧ ABS ≥ $0.25`, with `p0` floor per §A. Rationale unchanged: "doubles" matches revival better than +50%; lowest nullHit; high REL bar is robust to the licensed-set collector confounder. **Report 50%∧$0.25 and 25%∧$0.10 as a sensitivity curve.**

**Sequencing note (this is what makes the lock legitimate).** The corruptible artifact is the **watchlist**, because it is the thing hindsight rewrites. Thresholds are not corruptible in the same way as long as they are derived from **pre-`t0` data** and frozen **before `t1` (2026-09-05) exists**. Therefore:

1. **Lock §A + §B + §C now** — one commit, today or as close to it as possible.
2. **Lock §D within days**, from the Code 21-day grid — a second commit, and in any case before 2026-09-05.

Do not let step 2 delay step 1. Every day §B stays open, it absorbs more market information.

**Hobbit go/no-go: NONE — non-kill-eligible dry run**, and now additionally weakened per §0-pre. Record precision@K at the frozen bar, the sensitivity curve, and performance vs B-obvious. Carry the protocol to Reality Fracture (Oct 2). Require consistency across ≥ 2 in-universe drops before committing heavily.

---

## §E Risks logged for this window

- **Contamination (new, dominant).** The spoiler/prerelease/release wave is already in prices. Mitigated by §B-excl and a B-obvious basket seeded with measured movers — mitigated, not eliminated. Self-attested blindness is not verifiable; the exclusion list is the only enforceable guard.
- Licensed-set collector-demand confounder (the original reason Hobbit is a dry run).
- Penny-stock noise (ABS floor + `p0` floor guard).
- Reprint equity (B-reprint exclusion).
- **Snapshotter silent death.** It has happened once (07-29 → 08-05, 9 days permanently lost, masked by a backup faithfully re-archiving a frozen DB). The liveness monitor is **scoped but NOT BUILT**. If it recurs inside 08-15 → 09-05 this run is destroyed, and if it recurs during Reality Fracture the decisive run is destroyed. **Treat building it as a dependency of this pre-registration, not an optional follow-up.**
- **Window may be too short (new, logged 2026-08-15).** HOB hit Arena 2026-08-11. *Assumption — verify:* secondary sources indicate **no Standard rotation** accompanies HOB, so its cards must displace entrenched decks rather than fill a vacuum, which makes the metagame settle *slower*. A null result at `t1` = 2026-09-05 could therefore be a **timing artifact rather than evidence about the thesis**. Mitigations to decide before lock: extend `t1`, or add a secondary readout at **`t2` = t0 + 45d (2026-09-29)** scored under the same frozen thresholds. Either way the readout must state this. Source: review doc R4.
- Exogenous movers during the window — log here as they occur: `«FILL as they occur»`.
- Small n (~10–15 watchlist).

---

## §F Lock checklist

**Commit 1 — universe + watchlist (do first, today):**

- [ ] Bulk refresh decision made (§A); HOB count recorded.
- [ ] §A parameters frozen, incl. explicit `p0` floor decision.
- [ ] Already-moved exclusion list generated + committed as an artifact.
- [ ] §B watchlist filled + ranked, with §B-excl applied.
- [ ] §C B-reprint and B-obvious lists filled.
- [ ] Committed; SHA + UTC timestamp recorded here: `«FILL»` / `«FILL»`.

**Commit 2 — thresholds (within days, hard deadline before 2026-09-05):**

- [ ] Code power table re-run over the §A pool, window `07-16 → 08-06`, all four bars × `p0` floors.
- [ ] §D grid filled; primary bar + `p0` floor ratified by Anthony.
- [ ] Committed; SHA + UTC timestamp: `«FILL»` / `«FILL»`.

**Post-run:**

- [ ] Liveness monitor built and armed before 2026-09-05.
- [ ] Scoring scheduled for `t1` = 2026-09-05.
