# Liveness Monitor — Setup Runbook (2026-08-28)

**Purpose.** Register the daily tripwires that would have caught the 2026-07-28 snapshotter
death on its second morning instead of its ninth. Implements
`snapshotter_liveness_monitor_code_kickoff_2026-08-27.md`, whose §1 opens were ratified by
Anthony in `steering_2026-08-27_decisions.md` **D-2026-08-27-2**.

**Status as of filing.** Code + P-4 gate are committed. The two setup steps below are
Anthony's — both need an elevated shell, and one needs a credential that must never reach
this repo or this session.

---

## Two things measured on 2026-08-28 that you need to know before scheduling

**1. Run it as SYSTEM, not as your user.** The backup `.gz` files are written by
`OraclePriceBackupLocal` under the SYSTEM account and your interactive user account **cannot
read them** — only the hand-made `..._manual_pre-jsonl-capture.sqlite.gz` is readable. Run
under your own account, and Tripwire B alarms `BACKUP_UNREADABLE` every morning forever.
That is the correct behaviour (a monitor must never report health on files it cannot open),
but it is also alarm fatigue, which is the one failure mode this whole thing exists to avoid.

**2. Email vars must be MACHINE-level.** SYSTEM does not see your user environment. Set them
with `setx /M` from an elevated prompt, or every alarm records `UNDELIVERABLE` and the only
surviving surface is the sentinel file — i.e. back to "a file no one reads", which is exactly
what failed in July.

---

## Step 1 — configure the alarm channel (elevated PowerShell, once)

Use a **dedicated app password**, never your main account password. For Gmail that means a
16-character App Password from a 2FA-enabled account; the equivalent exists for Outlook and
Fastmail. Machine-level environment variables are readable by any local administrator, so
this must be a credential you can revoke without touching anything else.

```
setx /M ORACLE_ALARM_SMTP_HOST "smtp.gmail.com"
setx /M ORACLE_ALARM_SMTP_PORT "587"
setx /M ORACLE_ALARM_SMTP_USER "you@gmail.com"
setx /M ORACLE_ALARM_SMTP_PASSWORD "<app password>"
setx /M ORACLE_ALARM_EMAIL_FROM "you@gmail.com"
setx /M ORACLE_ALARM_EMAIL_TO "ajpbrooks@gmail.com"
```

Then prove the channel end to end **before** trusting it — an untested alarm channel is
indistinguishable from no alarm channel:

```
python C:\dev\the-oracle-mtg\snapshotter_liveness_monitor.py --selftest-email
```

Exit 0 and a message in your inbox means done. Exit 3 prints exactly which variable is
missing or what the relay refused.

> Nothing in this session sends mail, and no credential of yours has been entered anywhere.
> `--selftest-email` is the only thing that sends, and it is yours to run.

## Step 2 — register the scheduled task (elevated PowerShell, once)

```
schtasks /Create /TN "OraclePriceLivenessCheck" /TR "C:\dev\the-oracle-mtg\do_liveness_check.bat" /SC DAILY /ST 09:45 /RU SYSTEM /RL HIGHEST /F
```

09:45 sits after the 09:00 snapshot and the 09:15 / 09:30 backup pair, so on a healthy
morning everything the monitor inspects already exists.

In the task's properties, tick **"Run task as soon as possible after a scheduled start is
missed"**. Without it, a machine that is off or asleep at 09:45 simply skips the day, and
the outage is only reported on the next morning that happens to be up. `HOST_DOWN` is
informational either way, but a same-day catch-up run is what keeps the heartbeat log — and
therefore the `HOST_DOWN` / `JOB_BROKEN` distinction — as accurate as it can be.

Force one run and read the result:

```
schtasks /Run /TN "OraclePriceLivenessCheck"
```

```
type C:\dev\oracle-backups\liveness_runner.log
```

The **first** SYSTEM run will report `NO_BASELINE` if the archive happens to be stale — it
has no heartbeat history yet and says so rather than guessing. That is correct, not a
failure; it resolves as soon as one heartbeat predates the newest snapshot.

---

## What it writes, and where

| File | Meaning |
|---|---|
| `C:\dev\oracle-backups\liveness_state.json` | the heartbeat log — the evidence that separates `HOST_DOWN` from `JOB_BROKEN`. **Do not delete it**; without it the monitor loses its baseline and downgrades to `NO_BASELINE`. |
| `C:\dev\oracle-backups\price_archive_ALARM.txt` | the sentinel. Present **only** while the most recent check found an alarm; cleared automatically on the next healthy run, so its presence always means "right now". |
| `C:\dev\oracle-backups\price_archive_status.json` | full machine-readable verdict, rewritten every run. |
| `C:\dev\oracle-backups\liveness_runner.log` | raw stdout/stderr crash net. |

It writes nothing else. `price_history.sqlite` is opened `?mode=ro` and the backups are only
ever read.

## Reading the verdict

| Exit | Status | What to do |
|---|---|---|
| 0 | OK | nothing |
| 1 | ALARM | you will have an email. Check Task Scheduler's last result for the 09:00 snapshot task, then `backup.log`. |
| 2 | UNKNOWN | `HOST_DOWN` (the host was unavailable — off, asleep, or the tasks disabled; informational, the gap is unrecoverable but nothing is broken), or `NO_BASELINE` / not enough history yet. Never means healthy. |
| 3 | monitor broke | read `liveness_runner.log` |

## Verifying it still has teeth later

```
make verify-liveness
```

Two things, deliberately. The **gate** (114 checks, exit 0) says the monitor works: each
alarm claim is paired with its negative case, and the two tripwire designs the brief
originally specified are shown **silent** on the inputs they were meant to catch before the
real ones are shown alarming (`A4`, `B3`, `B5`). The **mutation harness** (9 mutations, all
caught) says the gate would notice if the monitor stopped working — because a green suite
over a broken implementation is the same failure shape as a backup that faithfully
re-archives a frozen DB.

If `make` is not on your PATH, run the two directly:

```
python C:\dev\the-oracle-mtg\tests\test_snapshotter_liveness_monitor.py
```

```
python C:\dev\the-oracle-mtg\tests\mutation_harness_liveness_monitor.py
```

## Known limits — stated, not papered over

- **This cannot alarm about the machine being off.** When the PC is down the job and the
  monitor are both down; the report arrives on next boot, about a gap with no fix. It is
  scoped to *"machine on, job broken"*, which is what actually happened on 07-28.
- **It fires on the second morning, not the first.** The ratified threshold is
  `staleness > 1 day`, which deliberately tolerates today's job not having run yet. Losing
  one day beats a false alarm every morning; if you want same-morning detection, add
  `--max-staleness-days 0` to the `.bat` — but read the alarm-fatigue argument in
  D-2026-08-27-2 first.
- **Tripwire B has not been exercised against the live backups**, because the account this
  was built under cannot read them. It is proven on fixtures and, on the live directory,
  correctly refuses to claim health. Step 2's forced run is the live proof.
- **The archive gap `07-29 → 08-05` is permanently unrecoverable.** Scryfall serves only the
  current snapshot. Nothing here changes that; it exists so it does not happen again before
  Reality Fracture on Oct 2.
