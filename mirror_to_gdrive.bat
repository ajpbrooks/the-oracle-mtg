@echo off
REM ---------------------------------------------------------------------------
REM mirror_to_gdrive.bat  -- OFF-MACHINE tier of the price-archive backup.
REM
REM Ships the newest LOCAL backup (made by do_local_backup.bat) to Google Drive.
REM MUST run under YOUR user account, NOT SYSTEM -- SYSTEM cannot see the
REM per-user Google Drive for Desktop folder. Schedule ~09:30 (after the local
REM backup at 09:15). If you're logged off at that time the drive isn't mounted
REM and this leg simply skips (logged loudly); the next run catches up.
REM
REM  >>> EDIT the Drive path below to your real Google Drive for Desktop folder. <<<
REM      Find it: open Google Drive in File Explorer and note the drive letter
REM      (Google Drive for Desktop usually mounts as G:). The "oracle-backups"
REM      subfolder is created automatically on first run.
REM ---------------------------------------------------------------------------
cd /d C:\dev\the-oracle-mtg
"C:\Users\ajpbr\AppData\Local\Python\bin\python.exe" C:\dev\the-oracle-mtg\backup_price_archive.py --mirror-only --offsite "G:\My Drive\oracle-backups" >> C:\dev\oracle-backups\backup_runner.log 2>&1
