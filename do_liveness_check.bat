@echo off
REM ---------------------------------------------------------------------------
REM do_liveness_check.bat -- daily tripwires on the price archive.
REM
REM Runs snapshotter_liveness_monitor.py: archive staleness + relative row floor
REM (Tripwire A) and backup non-progress (Tripwire B). Read-only against
REM price_history.sqlite and against the .gz backups; the only things it writes
REM are its own heartbeat state, the alarm sentinel and a status JSON, all in
REM C:\dev\oracle-backups.
REM
REM RUN AS SYSTEM. The backup task (OraclePriceBackupLocal) runs as SYSTEM and
REM its .gz files are NOT readable by the interactive user account -- verified
REM 2026-08-28. Under a user account this monitor correctly refuses to claim
REM health and alarms BACKUP_UNREADABLE every single day, which is honest but
REM useless. As SYSTEM it can actually read what it is checking.
REM
REM Schedule ~09:45 -- after the 09:00 snapshot and the 09:15 / 09:30 backups,
REM so a healthy morning has already produced everything this looks at.
REM
REM Email settings must be MACHINE-level environment variables (setx /M), not
REM user ones, or SYSTEM will not see them and every alarm lands UNDELIVERABLE.
REM See snapshotter_liveness_monitor_setup_2026-08-28.md.
REM
REM Exit codes: 0 healthy | 1 ALARM (email sent) | 2 unknown / host was down
REM             | 3 the monitor itself broke
REM ---------------------------------------------------------------------------
cd /d C:\dev\the-oracle-mtg
"C:\Users\ajpbr\AppData\Local\Python\bin\python.exe" C:\dev\the-oracle-mtg\snapshotter_liveness_monitor.py >> C:\dev\oracle-backups\liveness_runner.log 2>&1
