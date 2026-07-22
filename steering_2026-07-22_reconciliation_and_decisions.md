# Steering Session — Reconciliation & Decisions Record (2026-07-22)

**Date:** 2026-07-22. **Author:** Cowork (Chat-role vetting → PM filing). **Rulings:** Anthony Rule-4.
**Input vetted:** the "Chat → Cowork Handoff — Steering Session 2026-07-22" (a joint Claude-Chat + Grok session; not committed; summarized decisions D-A..D-E, corrections C-1/C-2, path-forward §5, open numbers §6).
**Canonical state it was vetted against:** `PROJECT_STATE.md` @ 2026-07-20 (In-flight: PPR Workstream 1 SHIPPED `c96b8d5`), `ppr_edge_validation_spec_2026-07-16.md`, `ppr_backtest_s3_findings.md`, `revival_extractor_earned_negative_decision_2026-07-18.md`.
**Evidence verified (read-only, this session):** `price_history.sqlite` schema + coverage (7 daily snapshots 2026-07-16→07-22, ~38k cards/day, full population; only `price` archived — no EDHREC/play-rate/17lands capture anywhere in `.py`); repo-wide grep confirms "EDHREC" appears in **no** canonical doc as a metric.

---

## 1. One line

Most of the steering session's content is **already canonical, and better-specified**, in `PROJECT_STATE.md` @ 2026-07-20. The session appears to have run **without current PROJECT_STATE as first context** (governance Rule 3), re-derived the existing plan, and drifted in four places. This record files the genuinely-new decisions, marks what was already handled, and **explicitly rejects the drift** so it does not enter the plan.

## 2. Root diagnosis (the governance lesson)

The handoff reads as if the PPR pivot is still at the thesis-framing stage ("verify the metric moves," "state what a null result does," "freeze the kill condition"). It is not: the price-instrumentation harness shipped 2026-07-20 (`c96b8d5`), price is the metric, and the live task is concretely **Hobbit pre-registration (~Aug 7)**. The drift below is the cost of vetting an idea-session against memory instead of the committed repo. **Standing fix (already in governance):** paste `PROJECT_STATE.md` as first context into every Chat/Grok session; pin Grok to a pushed commit. This session is the worked example of why.

## 3. Decisions FILED (genuinely new; not already in canonical)

- **D-A — Project purpose ratified.** The sealed pipeline standing as the durable outcome is an **acceptable end state**. A null finance (PPR/revival) result is **information about the project, not the end of the interesting part.** This calibrates the emotional stakes behind the "felt uncertainty" that opened the session and is consistent with the earned-negative discipline (a clean NO-GO is a successful cheap kill). *This framing was not previously explicit in PROJECT_STATE; it is now.*
- **R1 — Primary forward-test metric = PRICE (re-affirms canonical); EDHREC = optional confirmer.** Price is the pre-registered GO/NO-GO outcome (native to Price-to-Power; already archived daily with a live baseline; the entire built harness scores it). **EDHREC-inclusion is admitted only as an optional *secondary* confirmer** — it better isolates durable adoption from speculation, but it is **not instrumented** and, if Anthony wants it, requires a **one-time manual pre-Hobbit snapshot this week** (nothing archives it; it cannot be reconstructed after the drop). It never gates the kill by itself.
- **R2 — Hobbit = non-kill-eligible DRY RUN (re-affirms canonical); Reality Fracture (Oct 2, in-universe) decides.** A bad Hobbit result is instrument shakeout, not a thesis kill — Hobbit is licensed (collector-demand confounder). This also answers the handoff §6 "how do the two tests combine" question: they are **not co-equal** (so neither "both-fail→kill" nor "pooled" applies) — Hobbit informs, Reality Fracture is the single decisive pre-registered run; require consistency across ≥2 in-universe drops before committing heavily (spec §10).
- **C-2 resolution — Invariant 1 restated as a TARGET with a named dependency.** "LLM-free serving path" is **not satisfied today** — the warm/cold Stage-1 cache flips Stage-2 picks (Pool_5 Prismari-cold → Lorehold-warm, ~48 cards; `stage2_determinism_investigation_2026-06-25.md`), so serving is cache-warmth-dependent, not deterministic. Restate Invariant 1 as a *target* whose **enabling dependency is Pipeline Integrity Tier-1** (D-6 determinism regime + a pre-scored, **scorer-version-pinned** complete score table). Do not carry it as an achieved invariant. Not a measurement-sprint blocker.
- **§8 tracking (flagged so they don't drift, not scheduled):**
  - **Expert / creator panel** is the real unblock for the "less Anthony-shaped" ambition and is still a phrase, not a plan. The friend group is already the designated project-wide review board, so scoping is a *conversation*, not engineering: decide (a) how many people, (b) what they are shown, (c) how disagreement resolves. Can run in the background of the finance sprint. Until it exists, "less Anthony-shaped" stays blocked by Anthony's own Invariant 4.
  - **Multi-agent onboarding restructure** stays parked behind a pre-registration that names the specific measured defect in the current generalist profiler, the set it's measured on, and the numeric improvement multi-agent must deliver. Caution of record: **four Claude specialists are not four independent witnesses** — shared base model → correlated agreement → the A6 "agent agreeing with itself" failure mode. Current generalist's record is strong (10/10 archetype ID, 10/10 type accuracy post one prompt edit, ~20-30 min edit pass, gates PASS).

## 4. Already canonical and BETTER — do NOT re-file (pointers)

- **Price metric + B-reprint/B-obvious/B-random baselines + §6 metric framework** — `ppr_edge_validation_spec_2026-07-16.md` §5/§6; harness built `c96b8d5`.
- **Hobbit dry-run / Reality Fracture decisive** — PROJECT_STATE In-flight (2026-07-20) + spec §3/§8.
- **Thresholds chosen off the §4E power table; un-freezable on the current 4-day archive** — In-flight + `ppr_backtest_s3_findings.md` §3.6.
- **Human/Grok-curated watchlist, decoupled from detector-building** — `revival_extractor_earned_negative_decision_2026-07-18.md` §6.
- **Back up the archive (non-regenerable) + refresh Scryfall bulk before Hobbit** — In-flight line + `s3_findings` §3.3.

## 5. Drift REJECTED — would regress canonical if filed literally

- **EDHREC-inclusion as *primary* metric.** Not in any canonical doc; contradicts the price-native thesis and the built instrument; the handoff's own §5.2 doubts it moves inside 21 days. Demoted to optional confirmer (R1). **This also dissolves the handoff's C-1 emergency** — the price baseline is already live and full-population; the only genuinely irreversible items are archive-backup and bulk-refresh, both already canonical.
- **D-B "the kill condition is frozen; the one adjustment is spent."** Incoherent as written — §3 (C-1/C-2) and §6 simultaneously declare the spec *unfinished*, and canonical says the numbers are power-table-gated and cannot be frozen until forward history accrues (§3.6). **The kill condition is NOT frozen.** Thresholds are pre-registered *per drop* off the power table, then locked before that drop. Completing the specification is not "spending an adjustment"; freezing an unmeasurable rule would lock in the C-1 false-null trap.
- **§4.2 "revival IS the synergy graph; PPR's power axis is the same Stage-1 scorer — one instrument, two output surfaces."** Two *different* substrates. Canonical (spec §2/§9) keeps revival **ceiling-independent** (does not depend on `card_quality_scorer`) precisely so a revival verdict isn't contaminated by the 22% taxonomy ceiling, and **parks the price-to-power axis** until the scorer's generalization is separately validated. Spec §2 forbids testing them together ("a confounded result teaches nothing"). Keep separated.
- **§5.3 "hindsight sanity gate" on historical revival price data.** No such local data exists — `price_history` begins 2026-07-16, *after* every past drop; the Marvel retrospective is DEFERRED (needs external MTGJSON `AllPrices` + a per-uuid→per-oracle regime reconciliation; `s3_findings` §3.4). A hindsight check can only be **face-validity on the human/Grok reasoning** (does mechanical-support reasoning retro-rank known revivals above matched controls), not a price-outcome test — and the symbolic ranker that would have run it is a verified earned-negative.

## 6. Live path forward (UNCHANGED from canonical — restated for the returning reader)

1. **Now:** confirm the daily snapshotter keeps firing through Hobbit; **automate a recurring archive backup** (today's is one-off). *Optional:* if pursuing the EDHREC confirmer (R1), take the **one-time manual pre-Hobbit EDHREC-inclusion snapshot** this week for the watchlist + control basket.
2. **Before Hobbit:** **refresh the Scryfall bulk** (`oracle_cards.json`/`default-cards.json` are 2026-06-13; `hob` is priced but absent from bulk → stale candidate/B-reprint/legality universe).
3. **By ~Aug 7:** assemble a ~10-15 old-card Hobbit watchlist (rested revival extractor as candidate *generator* + Anthony/Grok curation); **pre-register (commit, timestamped, locked):** watchlist + frozen §5 baselines + go/no-go thresholds **derived from the power table** (joint REL∧ABS, ABS floors spanning well below $1.00 per §3.6).
4. **Post-settle (~early Sep):** score Hobbit as a caveated dry run.
5. **By ~Sep 25 → verdict late Oct:** pre-register **Reality Fracture (Oct 2)** — the decisive run.

## 7. C-1 disposition (the handoff's "only irreversible item")

Verified: the **price** baseline is already accreting daily across the full population (7 consecutive snapshots as of 2026-07-22). The "miss the window and Hobbit is gone" risk was an artifact of the EDHREC-primary drift. Real irreversible items, both already in canonical: (a) **archive backup automation**, (b) **bulk refresh before Hobbit**. EDHREC is the only un-instrumented signal, and only a one-time manual pull is needed — and only if Anthony elects the confirmer.

---

*Filed by Cowork per governance Rule 3 (PROJECT_STATE is canonical). The steering handoff is disposable input; this record + the PROJECT_STATE Recent-decisions row are the artifacts.*
