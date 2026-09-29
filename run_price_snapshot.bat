@echo off
REM ---------------------------------------------------------------------------
REM run_price_snapshot.bat — daily driver for price_snapshotter.py
REM Registered in Windows Task Scheduler (see the schtasks command in chat).
REM Pins absolute paths so it works no matter what CWD the scheduler uses,
REM and appends all output to a log so a failed morning is visible, not silent.
REM ---------------------------------------------------------------------------
cd /d C:\dev\the-oracle-mtg
REM Absolute python path so the task works under the SYSTEM account (minimal PATH,
REM no access to the user's Store alias). SYSTEM can execute this by full path.
"C:\Users\ajpbr\AppData\Local\Python\bin\python.exe" C:\dev\the-oracle-mtg\price_snapshotter.py --db C:\dev\the-oracle-mtg\price_history.sqlite >> C:\dev\the-oracle-mtg\price_snapshot.log 2>&1

REM --- @LeylineLedger content export -----------------------------------------
REM Runs after the snapshot regardless of its exit code, so a snapshot failure
REM still produces a price_snap_latest.json whose gap_days[] tells the content
REM pipeline not to post off bad data, rather than the export silently not
REM running at all and the pipeline reading yesterday's files with no signal
REM anything is wrong. Writes LOCALLY only (SYSTEM has no Drive access) --
REM mirror_leylineledger_to_gdrive.bat (separate, user-context task) ships
REM this to Drive afterward.
"C:\Users\ajpbr\AppData\Local\Python\bin\python.exe" C:\dev\the-oracle-mtg\leylineledger_export.py --db C:\dev\the-oracle-mtg\price_history.sqlite --out-dir C:\dev\the-oracle-mtg\artifacts\ledger >> C:\dev\the-oracle-mtg\leylineledger_export.log 2>&1
