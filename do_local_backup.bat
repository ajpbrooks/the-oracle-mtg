@echo off
REM ---------------------------------------------------------------------------
REM do_local_backup.bat  -- LOCAL tier of the price-archive backup (SYSTEM-safe).
REM
REM Makes a consistent, integrity-verified, compressed, rotated copy of
REM price_history.sqlite into C:\dev\oracle-backups. Runs fine under the SYSTEM
REM account, so it works even when no user is logged in. The off-site (Google
REM Drive) leg is a SEPARATE user-account task (mirror_to_gdrive.bat), because
REM SYSTEM cannot see the per-user Google Drive folder.
REM
REM Schedule ~09:15 -- just after the 09:00 price snapshot writes the archive.
REM Raw stdout/stderr goes to backup_runner.log (crash net); the script also
REM writes its own structured log to C:\dev\oracle-backups\backup.log.
REM ---------------------------------------------------------------------------
cd /d C:\dev\the-oracle-mtg
"C:\Users\ajpbr\AppData\Local\Python\bin\python.exe" C:\dev\the-oracle-mtg\backup_price_archive.py --offsite "" >> C:\dev\oracle-backups\backup_runner.log 2>&1
