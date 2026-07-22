# Price-Archive Backup — Setup Runbook (2026-07-22)

**Purpose.** Automate a recurring, off-machine backup of `price_history.sqlite` — the
load-bearing, **non-regenerable** asset behind the PPR/revival price-edge thesis (Scryfall
serves no price history, so a lost archive cannot be rebuilt). The 2026-07-18 handoff named
archive loss "the one irreversible risk"; this closes it.

**Status as of filing:** a first real backup already exists on disk —
`C:\dev\oracle-backups\price_history_2026-07-22.sqlite.gz` (18.9 MB, 268,071 rows,
integrity `ok`, dates 07-16..07-22), made with `backup_price_archive.py` and verified.
What remains is registering the two scheduled tasks below.

---

## What got installed
- `backup_price_archive.py` — the engine. Consistent copy via SQLite's online-backup API
  (safe to run *while* the snapshotter writes — never a raw file copy), `PRAGMA
  integrity_check` on every copy (a bad copy is discarded, never kept), gzip (~3.5x:
  67 MB → 19 MB), timestamped filenames, tiered retention, structured logging. Validated
  against a synthetic archive (dry-run / verify / corrupt-detection / retention / prune).
- `do_local_backup.bat` — SYSTEM-safe local backup wrapper (Task A).
- `mirror_to_gdrive.bat` — user-account Google Drive mirror wrapper (Task B). **Edit its
  Drive path before use.**

**Nothing about your existing 09:00 snapshot task was changed.** These are two new,
independent tasks.

## Why two tasks (the account split)
Your snapshot task runs as **SYSTEM**, which can write local disk fine but **cannot see a
per-user Google Drive folder**. So:
- **Task A (local, SYSTEM, ~09:15):** consistent verified backup to `C:\dev\oracle-backups`.
  Runs even when you're logged off. Protects against DB corruption + repo-dir loss.
- **Task B (mirror, YOUR user, ~09:30):** copies the newest local backup to Google Drive
  for true off-machine durability. Runs when you're logged in; skips loudly otherwise and
  catches up next run.

`C:\dev\oracle-backups` is deliberately **outside** the repo and **not** a cloud-synced
folder — the cloud-sync corruption rule is about hosting the live repo/DB mid-write, which
we never do; only finished, complete `.gz` files are copied into Drive.

## Retention (tiered, so a silently-corrupt day doesn't wipe good history)
Keep the last **7 daily** + **8 weekly** (Mondays) + **12 monthly** (1st of month); prune
the rest. At ~19 MB/backup that is well under a few GB steady-state. Change the `N_DAILY /
N_WEEKLY / N_MONTHLY` constants at the top of the script to taste.

---

## Setup steps (one time, ~5 minutes)

**1. Find your Google Drive path and set it in `mirror_to_gdrive.bat`.**
Open Google Drive in File Explorer, note the drive letter (Drive for Desktop usually mounts
as `G:`), and set the `--offsite` path in `mirror_to_gdrive.bat` accordingly, e.g.
`"G:\My Drive\oracle-backups"`. The `oracle-backups` subfolder is created automatically.

**2. Register Task A — local backup (SYSTEM, daily 09:15).** In an **elevated** PowerShell:
```
schtasks /Create /TN "OraclePriceBackupLocal" /TR "C:\dev\the-oracle-mtg\do_local_backup.bat" /SC DAILY /ST 09:15 /RU SYSTEM /RL HIGHEST /F
```

**3. Register Task B — Drive mirror (your user, daily 09:30).**
```
schtasks /Create /TN "OraclePriceBackupMirror" /TR "C:\dev\the-oracle-mtg\mirror_to_gdrive.bat" /SC DAILY /ST 09:30 /RU ajpbr /RP * /F
```
`/RP *` prompts for your password (needed so it runs whether or not you're logged on). If
your login is a Microsoft account, use the local user name (`ajpbr`) — that's what the task
subsystem expects.

**4. Smoke-test both, now, without waiting for tomorrow:**
```
C:\dev\the-oracle-mtg\do_local_backup.bat
C:\dev\the-oracle-mtg\mirror_to_gdrive.bat
type C:\dev\oracle-backups\backup.log
```
Confirm a `price_history_YYYY-MM-DD.sqlite.gz` appears in both `C:\dev\oracle-backups` and
your Google Drive `oracle-backups` folder. (Running Task A twice the same day just replaces
that day's file.)

**5. Delete the leftover temp folder** from the first setup attempt:
`C:\dev\oracle-backups\_to_delete\` — safe to remove.

---

## Verify / restore drill (do this once so you trust it)

**Verify any backup without restoring:**
```
python C:\dev\the-oracle-mtg\backup_price_archive.py --verify-only "C:\dev\oracle-backups\price_history_2026-07-22.sqlite.gz"
```
Prints `OK ... integrity=ok, rows=..., dates ...` or `BAD ...`.

**Restore a backup** (decompress the `.gz` back to a usable `.sqlite`):
```
python -c "import gzip,shutil; shutil.copyfileobj(gzip.open(r'C:\dev\oracle-backups\price_history_2026-07-22.sqlite.gz','rb'), open(r'C:\dev\the-oracle-mtg\price_history_restored.sqlite','wb'))"
```
Inspect `price_history_restored.sqlite`, and only if good, stop the snapshotter, replace the
live DB, and restart. Never overwrite the live DB blind.

## Manual one-off backup (any time)
```
python C:\dev\the-oracle-mtg\backup_price_archive.py --offsite "G:\My Drive\oracle-backups"
```
Does the whole thing — consistent copy, verify, compress, local + off-site, prune.

---

## Operational notes
- **Failures are visible, not silent:** every run appends to `backup.log` (structured) and
  `backup_runner.log` (raw crash net). A morning with no new line = task didn't fire; check
  Task Scheduler history.
- **A bad copy never overwrites good history** — `integrity_check` gates every write, and a
  failed off-site copy leaves the local backup intact (exit stays 0, but the log says so).
- **Not git-tracked on purpose:** backups live outside the repo. The three code files
  (`backup_price_archive.py`, the two `.bat`s) and this runbook do belong in the repo.
- **Graduation:** once proven over a few days, fold a one-line pointer to this into
  `NEW_SET_ONBOARDING_RUNBOOK.md` / ops docs so future-you knows the archive is protected.
