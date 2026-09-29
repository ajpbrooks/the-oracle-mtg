# Liveness Monitor — Email Alarm Setup Addendum (2026-09-17)

**Supersedes:** Step 1 of `snapshotter_liveness_monitor_setup_2026-08-28.md` ("configure
the alarm channel"), which was never completed. That doc's Step 2 (the scheduled task)
**was** completed and has been running correctly every day since 2026-08-28 — confirmed
from `C:\dev\oracle-backups\liveness_runner.log` and `price_archive_status.json`.

## Status check (what I found before writing this)

The monitor is working exactly as designed. It correctly alarmed on:
- **2026-08-29**, `GAP_RUN_EXCEEDS_TOLERANCE` — the 6-day 07-31..08-05 gap.
- **2026-09-10**, `GAP_JOB_MISS` — the 2026-09-09 miss (the machine was up; the job
  itself didn't run or didn't write).

Both alarms, and every routine "OK" run in between, logged `email: UNDELIVERABLE —
email unconfigured (missing ORACLE_ALARM_SMTP_HOST, ORACLE_ALARM_EMAIL_FROM (or
_SMTP_USER), ORACLE_ALARM_EMAIL_TO)`. The monitor has been correctly detecting misses
for three weeks; nobody has been told. Closing that is the entire point of this
addendum.

Today's status (`price_archive_status.json`, 2026-09-17T13:45:02Z) is clean: `OK`,
0 days stale, row count in line with trailing median. No open alarm right now — this is
just wiring the channel so the *next* one reaches an inbox instead of a log file.

## What changes from the original Step 1

Only the destination and, optionally, the sending account. **`ORACLE_ALARM_EMAIL_TO`
changes from `ajpbrooks@gmail.com` to `leylineledger@gmail.com`** — a dedicated inbox
instead of your personal one, which was the original objection to finishing this step.

You have two options for `ORACLE_ALARM_SMTP_USER` / `ORACLE_ALARM_EMAIL_FROM` (the
account that *sends* the mail — separate from who receives it):

- **Send from `leylineledger@gmail.com` to itself.** Fully isolates the credential
  from your personal account — nothing about your main Gmail is ever touched.
  Requires that account to have 2FA turned on (Gmail requires this before it will
  issue an App Password) and its own App Password generated.
- **Send from your existing `ajpbrooks@gmail.com` (if you already have an App
  Password set up for it) to `leylineledger@gmail.com`.** Less setup if you already
  have that credential from something else, and your personal account still never
  *receives* anything — it's sender-only.

Either is fine; pick whichever account already has (or is easier to get) 2FA + an App
Password. The commands below assume the first option — swap the `_USER`/`_FROM`/
`_PASSWORD` values if you pick the second.

## Setup (elevated PowerShell, once)

```
setx /M ORACLE_ALARM_SMTP_HOST "smtp.gmail.com"
setx /M ORACLE_ALARM_SMTP_PORT "587"
setx /M ORACLE_ALARM_SMTP_USER "leylineledger@gmail.com"
setx /M ORACLE_ALARM_SMTP_PASSWORD "<16-char App Password — generate at myaccount.google.com/apppasswords, requires 2FA on first>"
setx /M ORACLE_ALARM_EMAIL_FROM "leylineledger@gmail.com"
setx /M ORACLE_ALARM_EMAIL_TO "leylineledger@gmail.com"
```

`setx /M` (machine-level) is required, not a plain `setx` — the monitor runs as SYSTEM,
which does not see your user environment variables. Same reasoning as the original doc.

**Prove it before trusting it:**
```
python C:\dev\the-oracle-mtg\snapshotter_liveness_monitor.py --selftest-email
```
Exit 0 and a message in `leylineledger@gmail.com`'s inbox means done. Exit 3 prints
exactly which variable is missing or what the relay refused.

Nothing in this session sends mail and no credential of yours has been entered
anywhere here — `--selftest-email` is the only thing that sends, and it's yours to run.

**No task changes needed.** `OraclePriceLivenessCheck` is already registered and
running at 09:45 daily; it will start emailing on its next alarm-worthy run the moment
the environment variables above exist, with no re-registration.

## One more thing worth doing while you're in there

Since the last "OK" run already shows 2 gap days in the trailing 30 (2026-08-26,
2026-09-09) — both correctly classified as already-known / unrecoverable, not new — you
won't get a test alarm from real conditions today. `--selftest-email` is a synthetic
send, so use that to confirm delivery rather than waiting for a real miss to prove the
channel works.
