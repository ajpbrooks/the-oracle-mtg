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
