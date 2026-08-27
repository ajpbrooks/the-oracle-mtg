# Code Kickoff — Price-Snapshotter Liveness Monitor

**Drafted:** 2026-08-27 (Cowork, PM role) · **Implements:** `snapshotter_liveness_monitor_brief_2026-08-06.md` (§2 tripwires, §3 Rule-4 opens)
**Recommended model:** Opus 4.8 · **Gate:** oracle-validator on the "working" claim · **Merge:** branch + `--no-ff`
**Worktree:** fresh worktree via `git worktree add` from `C:\dev\the-oracle-mtg` — **not** a sibling dir the main repo doesn't track (2026-06-19 stranded-worktree lesson). Report the commit SHA + `git log --oneline` line.
**Data-path gotcha:** `price_history.sqlite` and the backup `.gz` set live in the MAIN checkout / `C:\dev\oracle-backups`. Pass explicit `--db` / `--backup-dir` pointers when running from a worktree.

**BLOCKED ON:** Anthony's one-line ratification of §1. Do not start until that lands.

---

## 0. Why this is being promoted from "medium / non-blocking"

The snapshotter died silently on ~2026-07-28 and wrote nothing for nine days. Those nine days are **permanently unrecoverable** — Scryfall bulk is current-snapshot-only. It was found only because the Hobbit run-sheet forced someone to look, and the automated backup *actively masked* it by faithfully re-archiving a frozen DB.

That failure has already cost one pre-registration window. If it recurs between now and **Reality Fracture (Oct 2)** it destroys the decisive run. Cost to build: a few hours. Cost of not building it: one whole test window, already paid once.

---

## 1. Rule-4 opens — Cowork recommendations, awaiting Anthony's ratification

| Open | Recommendation | Reasoning |
|---|---|---|
| **Alarm channel** | **Email-on-alarm as primary**, sentinel file as secondary | A Task-Scheduler exit code or a sentinel file repeats the exact must-go-look flaw that just failed. The alarm has to arrive somewhere Anthony already reads. Sentinel stays as a second surface, not the only one. |
| **Staleness threshold** | **1 day** | Asymmetric payoff: a false alarm is trivial, a lost day is unrecoverable. |
| **Row-count floor** | **Relative** — today < 90% of the trailing-7-day median | Never a brittle hard constant; row counts drift upward with every set. Promoted from the brief's "defer to v2" — it is three lines once the query is already open, and it closes "ran but wrote a partial universe." |

---

## 2. A design hole today's data exposed — read before implementing

Measured this morning: the archive holds **33 distinct days**, latest **2026-08-27**, with missing days `07-29 → 08-05` (the incident), `08-12`, and **`08-26` — Anthony's PC was simply off**.

Two consequences the brief did not account for:

1. **A monitor on this host cannot alarm about this host being down.** When the machine is off, the job and the monitor are both off; the alarm fires late, on next boot, about a gap that has no fix. The failure mode the monitor genuinely addresses is **"machine on, job broken"** — which *is* what happened on 07-28. Scope it to that honestly rather than implying full coverage.
2. **A 1-day threshold will fire every time the machine is off overnight.** That is the alarm-fatigue path, and alarm fatigue is exactly how this fails a second time — a monitor Anthony learns to dismiss is worse than none, because it converts a silent failure into an ignored one.

**Required mitigation (in scope):** the alarm message must *distinguish the two cases* and say which it is.

- Record a heartbeat (last successful monitor run, UTC) alongside the archive check.
- If the gap in `snapshot_date` is covered by a matching gap in monitor heartbeats → classify **`HOST_DOWN`**: informational, single line, no escalation.
- If heartbeats are continuous across the gap → classify **`JOB_BROKEN`**: this is the real alarm, and it is the one that must be loud.

A monitor that cries wolf on every long weekend does not survive to October.

---

## 3. Scope — two independent tripwires, external to the write path

Neither touches the snapshotter's write path (scope guard: no re-plumbing the precious-DB core). Both open the archive `?mode=ro` so they run safely alongside the daily job.

**Tripwire A — archive liveness (primary).** Alarm if `today_utc - MAX(snapshot_date) > 1 day`, classified per §2. Plus the relative row-count floor: alarm if the newest day's row count < 90% of the trailing-7-day median.

**Tripwire B — backup non-progress (secondary).** Alarm if the newest backup `.gz` is byte-identical to the previous day's (compare size first, hash on a size-tie). This is what would have caught the byte-identical Jul 30 → Aug 5 masking, and it independently catches a wedged *backup* while the archive keeps growing.

A watches the source, B watches the mirror; either failing alone is caught.

---

## 4. Definition of Done (P-4 — tests in the same commit)

- Fixture archive 3 days stale with continuous heartbeats → A alarms **`JOB_BROKEN`**. Fresh → silent.
- Fixture archive 3 days stale with a matching heartbeat gap → A classifies **`HOST_DOWN`**, does **not** escalate.
- Fixture newest-day row count at 80% of trailing median → row-floor alarms; at 98% → silent.
- Two byte-identical fixture `.gz` → B alarms; two differing → silent.
- **Upper-bound timing assertion, not a lower-bound one** (a lower bound passes by waiting longer — the unwired-timeout lesson).
- First-install path: missing sentinel / no heartbeat history must not false-alarm, and must not silently report health before it has a baseline.
- Read-only against the live archive; temp fixtures only in tests.

**A monitor that cannot fail its own test is theater.** Each teeth-test must be shown failing before the fix and passing after.

---

## 5. Explicitly out of scope

Re-plumbing or "hardening" the snapshotter write path (it is correct; the audit history stands). Backfilling `07-29 → 08-05` (permanently unrecoverable). Any general observability framework.

---

## 6. Reporting back

What ran, artifact paths, committed SHA, validator verdict, and the teeth-test evidence for each bullet in §4. **Verify the committed artifact, not the reported claim** — that gate has caught a false PASS before.
