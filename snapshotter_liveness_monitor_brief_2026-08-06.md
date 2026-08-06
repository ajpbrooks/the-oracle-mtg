# Follow-up Brief — Price-Snapshotter Liveness Monitor
**Date:** 2026-08-06 · **Origin:** Scryfall JSONL migration scope-note §7 (`scryfall_bulk_schema_migration_scope_2026-08-06.md`). **Status:** scoped, NOT implemented. **Lane:** Claude Code implementation (ops/harness), gated by P-4 test + oracle-validator. **Priority:** medium — not blocking Hobbit tracks, but closes a real silent-failure class.

---

## 1. What happened (the motivating incident)

Scryfall migrated its bulk-data index schema (~2026-07-28). `price_snapshotter.py` keyed on the removed `download_uri`, so the **daily scheduled snapshot job began failing and wrote nothing for ~9 days** — and *nobody noticed* until the Hobbit run-sheet forced a look on 2026-08-06. The fetch bug is fixed (`8d8b61c` / `9fe6ce8`). This brief addresses the **detection gap**, not the bug.

Two independent silent surfaces failed at once:

1. **The snapshotter died silently.** It runs unattended; a nonzero exit + a log line in a file no one reads is not an alarm. `price_history.sqlite` simply stopped growing at `snapshot_date = 2026-07-28`.
2. **The backup cheerfully masked it.** `OraclePriceBackupLocal` (09:15) + `OraclePriceBackupMirror` (09:30) kept producing daily `.gz` files — but of a **frozen** DB, so Jul 30 → Aug 5 backups were **byte-identical** (34,972,144 B each). A backup that faithfully preserves stale data reads as "healthy" on every dashboard that only checks *"did a backup run today?"*.

The lesson matches the project's standing anti-pattern: **a passing/quiet signal is not the same as a live one.** A frozen archive and a healthy archive are indistinguishable to every check we currently run.

---

## 2. Proposed detections (two thin, independent tripwires)

Both are *external* checks — they do **not** touch the snapshotter's write path (scope guard: no re-plumbing the precious-DB core). Each fails **loud** (nonzero exit + a surfaced alarm), not into a log file.

### Tripwire A — archive liveness (primary)
Alarm if the newest `snapshot_date` in `price_history.sqlite` is **more than 1 day behind today** (UTC, matching the daily cadence — Scryfall regenerates bulk daily, so every calendar day should tick).

```
staleness = today_utc - MAX(snapshot_date)
alarm if staleness > 1 day
```

This is the direct inverse of the failure: it fires the *first* morning a snapshot is missed, not 9 days later. Read-only (`?mode=ro`), so it can run even while the daily job holds the DB.

### Tripwire B — backup non-progress (secondary / defense-in-depth)
Alarm if the newest backup `.gz` is **byte-identical to the previous day's** (source hasn't changed → either the snapshotter is dead or the backup is copying a stale file). Cheap: compare sizes first, then a hash on a size-tie. Catches the exact "7 identical backups" pattern above, and also catches a *backup* that has silently wedged while the archive keeps growing.

The two are independent on purpose: A watches the source, B watches the mirror; either failing alone is caught.

---

## 3. Design questions for Anthony (Rule-4)

- **★ Alarm channel.** A log line is what failed us. Options: (a) nonzero exit from a *new* scheduled "health-check" task so Windows Task Scheduler shows a failed run; (b) a sentinel file (`price_archive_ALARM.txt`) the morning brief / a startup check reads; (c) push/email. Recommend (a)+(b) — visible in two places, no new dependency. Which do you want?
- **Threshold.** 1-day staleness (recommend) vs a 2-day grace for a single transient Scryfall hiccup. 1 day fires sooner but may false-positive on a one-off network blip; the daily job is idempotent so a same-day re-run clears it.
- **Scope.** Liveness only, or also a **row-count sanity floor** (alarm if a snapshot writes < ~30k rows — a partial pull that wrote *something* but not the full universe)? This would extend coverage from "did it run" to "did it run *completely*," but risks false alarms if Scryfall's card universe legitimately dips. Recommend deferring the row-floor to a v2.

## 4. Guardrails (governance)

- **P-4 test with teeth** in the same commit: (a) a fixture archive whose MAX(snapshot_date) is 3 days stale → Tripwire A **alarms**; a fresh one → **silent**. (b) two byte-identical fixture `.gz` → Tripwire B **alarms**; two differing → **silent**. A monitor that can't fail its own test is theater.
- **Read-only against the live archive** — the checker never writes to `price_history.sqlite` (open `?mode=ro`); temp fixtures only for the test.
- **oracle-validator** sign-off on the "working" claim before merge; **branch + `--no-ff`**.
- **No false-positive on first install** — the check must handle a missing sentinel / first run gracefully (absence of alarm ≠ proof of health only once it has a baseline).

## 5. Explicitly out of scope

- Re-plumbing or "hardening" the snapshotter write path (it's correct; the audit history stands).
- Backfilling the Jul 29 → Aug 5 gap — **permanently unrecoverable** (Scryfall bulk is current-snapshot-only).
- A general observability framework. This is two small, testable tripwires, nothing more.

## 6. Handoffs

| Work | Who |
|---|---|
| Implement tripwires + P-4 test, wire the scheduled health-check task, all `git` | Claude Code / PowerShell |
| Alarm-channel / threshold / row-floor decisions | Anthony (Rule-4) |
| "Working" claim ratification | oracle-validator |

**Immediate next action (when picked up):** confirm the §3 Rule-4 choices, then implement Tripwire A + its P-4 test first (highest value, simplest), Tripwire B second.
