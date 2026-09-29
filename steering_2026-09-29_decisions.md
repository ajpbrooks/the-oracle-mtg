# Steering decisions — 2026-09-29

**Status:** D-1..D-4 RATIFIED (Anthony, Rule 4, 2026-09-29), including the guard against a third deferral in D-2.

**Context:** a price-archive stall (09-26 to 09-28) was found three days before the Reality Fracture (RF) lock. Investigating it led to a larger finding about when revival repricing happens. Evidence: `reality_fracture_prereg_amendment_A1_2026-09-29.md` (window treatment) and §1 below. All archive reads were read-only (`?mode=ro`).

---

## D-2026-09-29-1 — Price-archive window: quarantine 09-26…09-28, keep 09-29 (adopts Amendment A1)

**Decision (Anthony, Rule 4).** 2026-09-26, -27 and -28 are non-observations. Treat them as missing days under the §3.2 contract. 2026-09-29 is a real observation. The full rules and evidence are in Amendment A1.

**Cause, on record.** The stall happened on Scryfall's side. Scryfall regenerated the bulk file every day with a fresh `updated_at`, but the prices inside were frozen. Our code was not at fault: it downloads fresh each day and keeps no cache. The failure on our side was that the monitor had no way to detect a content stall. Scryfall's `updated_at` records when the file was generated, not when prices last changed, so it cannot be used to detect stale prices.

**Standing rule (applies to every analysis, not only RF).** A day on which the changed-`usd` count falls below 50% of the trailing-7 median is a non-observation. The rule is applied mechanically, using the definition in the liveness monitor's content tripwire.

---

## D-2026-09-29-2 — Reality Fracture DOWNGRADED to a rehearsal that cannot trigger the kill. Amends D-2026-08-27-12 and -14.

**Finding.** Revival repricing of old cards happens at **reveal**, not at release. The RF main card list appeared in the archive 09-10 → 09-19; prerelease was 09-25. Two of Anthony's three expected RF beneficiaries had already made their move before the 10-02 lock:

| Card | Before reveals (09-09) | 09-29 | Move | Timing |
|---|---|---|---|---|
| Jace, Cunning Castaway | $1.09 | $7.44 | +583% | +26% on 09-10; the main move was 09-21 → 09-23 |
| Ichormoon Gauntlet | $5.41 | $22.74 (peak $26.06 on 09-22) | +320% | steady rise from 09-10; $10.28 → $23.83 over 09-17 → 09-19 |
| Jace, Mirror Mage | $0.49 | $0.52 | +6% | no reaction |

For comparison, the primary-bar 21-day null (50% ∧ $0.25, p0 ≥ $0.50) runs about 1.67%.

**Why RF cannot be decisive as designed:**
1. The effect being tested largely happened before t0, so the run cannot score it in either direction.
2. The HOB exclusion rule for already-moved cards would remove the strongest candidates. The watchlist that remains is selected against the thesis.
3. A window starting 10-02 measures whether gains **persist or revert**. That is a different hypothesis from the one D-12 names. A kill on it would falsify something that was never stated.

This is the HOB first-wave failure again, at larger scale.

**Decision (Anthony, Rule 4).** RF runs as a protocol rehearsal that cannot trigger the kill, like HOB. **Neither trigger in D-12 or D-14 fires on RF**: not a powered null, and not failing to assemble N ≥ 50. Both triggers carry over unchanged, including the N ≥ 50 bar, the same bar and mispricing standard, and the no-padding guard, to the **next in-universe Magic set** (a licensed Universes Beyond set does not qualify). That set is the decisive run.

**Rejected alternative, on record.** Re-specifying RF as a test of whether revival gains persist (option b). It would create a new hypothesis after seeing the data, which is the re-scoping D-12 exists to prevent.

**Honesty clause, travels with every RF readout:** the reveal wave happened before the lock. The run can say nothing about the revival thesis, only about whether the protocol runs.

**Guard against a third deferral.** This amendment moves the decisive run forward exactly once. If the next in-universe set's lock date is missed, **that is itself the verdict** under the logic of D-14: a thesis that cannot be tested on the project's operating cadence is not a usable edge.

---

## D-2026-09-29-3 — Protocol timing re-anchored to the reveal calendar

**Decision (Anthony, Rule 4).** For the decisive run and every pre-registered run after it:

- **Lock** = watchlist, baselines and thresholds **committed to git** about **4 weeks before prerelease**, and in all cases before the first official reveal. The commit timestamp is what proves the order. Files that are not committed do not count as a pre-registration.
- **t0** = the lock date.
- **t1** = after the market settles: **14–21 days after release**. The exact figure is frozen at lock. This mirrors the shop practice of not buying a new set until the market has settled.
- The **null** is drawn over the **same** t0 → t1 window, so market-wide set-release effects are in the baseline.
- The **lock date goes on a calendar-anchored scheduled task** as soon as the set's dates are announced, not waiting for a session to happen. Both previous misses happened because the lock depended on a session.

## D-2026-09-29-4 — New-set prices are unsettled until 14 days after release

Early prices on newly revealed cards look like preorder listings, not trades. Examples: Konstrari Charm and Primal Witchstalker sat at $1.99 on every snapshot from 09-19 to 09-24; Simulacrum Shaper sat at $9.95 from 09-17 to 09-22. After that they fell steeply (Primal Witchstalker $1.99 → $0.37).

**Rule.** Cards printed in the set under test are excluded from every watchlist, null pool and baseline until **14 days after release**. Old-card revival candidates are unaffected.

---

## Open items

1. ~~Commit the uncommitted monitor work from 08-28 and 09-17~~ Done in `1af626c`. This file and Amendment A1 go in the next commit.
2. P1: content tripwire (`D/content`) in `snapshotter_liveness_monitor.py`.
3. P2: verify the off-site backup in `G:\My Drive\oracle-backups`. The `mirror-only` job has failed with `Permission denied` since 07-23.
4. Identify the next in-universe set, its reveal and prerelease dates, and schedule the lock-date task.
5. LeylineLedger: the tape-mover files for 09-26 to 09-28 were built on stalled prices and were mirrored to Drive. Nothing needs doing unless they were posted.
