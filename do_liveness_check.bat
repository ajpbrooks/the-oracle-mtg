@echo off
REM ---------------------------------------------------------------------------
REM do_liveness_check.bat -- daily tripwires on the price archive.
REM
REM Runs snapshotter_liveness_monitor.py: A archive staleness + relative row floor,
REM B backup non-progress, C interior gaps, D price-content stall (added
REM 2026-09-29, D-2026-09-29-5 -- rows present but prices frozen). Read-only against
REM price_history.sqlite and against the .gz backups; the only things it writes
REM are its own heartbeat state, the alarm sentinel and a status JSON, all in
REM C:\dev\oracle-backups.
REM
REM RUN AS SYSTEM. Until 2026-09-30 the SYSTEM backup task wrote .gz files that
REM were NOT readable by the interactive user account (temp-dir ACL bug, fixed in
REM D-2026-09-30-1 -- new backups now inherit the folder ACL). Keep this task on
REM SYSTEM anyway: SYSTEM can read every file it checks, including any older or
REM hand-locked one. While that bug was live (verified 2026-08-28), a user-account
REM run alarmed BACKUP_UNREADABLE every day -- honest, but useless.
REM
REM Schedule ~09:45 -- after the 09:00 snapshot and the 09:15 / 09:30 backups,
REM so a healthy morning has already produced everything this looks at.
REM
REM Email settings must be MACHINE-level environment variables (setx /M), not
REM user ones, or SYSTEM will not see them and every alarm lands UNDELIVERABLE.
REM Configured 2026-09-17 (liveness_monitor_email_setup_addendum_2026-09-17.md);
REM alarms go to leylineledger@gmail.com.
REM
REM Exit codes: 0 healthy | 1 ALARM (email sent) | 2 unknown / host was down
REM             | 3 the monitor itself broke
REM ---------------------------------------------------------------------------
cd /d C:\dev\the-oracle-mtg
"C:\Users\ajpbr\AppData\Local\Python\bin\python.exe" C:\dev\the-oracle-mtg\snapshotter_liveness_monitor.py >> C:\dev\oracle-backups\liveness_runner.log 2>&1
