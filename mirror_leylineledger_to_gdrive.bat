@echo off
REM ---------------------------------------------------------------------------
REM mirror_leylineledger_to_gdrive.bat -- ships the local artifacts\ledger\
REM folder (price_snap_latest.json, tape_movers_latest.json) to Google Drive
REM so the @LeylineLedger content pipeline (running on its own cloud machine)
REM can read it.
REM
REM Same account split as mirror_to_gdrive.bat / the price-archive backup:
REM MUST run under YOUR user account, NOT SYSTEM -- SYSTEM cannot see the
REM per-user Google Drive for Desktop folder. The 09:00 snapshot task (which
REM also runs leylineledger_export.py locally, see run_price_snapshot.bat) is
REM SYSTEM; this is a separate task under your login, scheduled after it.
REM
REM  >>> EDIT the Drive path below if your Drive-for-Desktop mounts somewhere
REM      other than G:, or if you rename the "Leyline Ledger" folder in Drive. <<<
REM
REM Uses robocopy /MIR (built into Windows) rather than a Python script --
REM the export folder is a handful of small CSV/JSON files, not something
REM that needs integrity-checking like the sqlite backup does.
REM ---------------------------------------------------------------------------
set SRC=C:\dev\the-oracle-mtg\artifacts\ledger
set DST=G:\My Drive\Leyline Ledger
set LOG=C:\dev\the-oracle-mtg\leylineledger_mirror.log

if not exist "%SRC%" (
    echo [%date% %time%] SKIP: %SRC% does not exist yet -- has leylineledger_export.py run? >> "%LOG%"
    exit /b 0
)

REM /MIR mirrors (adds+updates+deletes) so a stale file from a prior run never
REM lingers. /R:2 /W:5 = retry twice, 5s apart, on a locked file (Drive sync
REM briefly holding one) rather than failing the whole task over a transient.
robocopy "%SRC%" "%DST%" /MIR /R:2 /W:5 /NFL /NDL /LOG+:"%LOG%" /TEE
REM robocopy's "success" exit codes are 0-7, not just 0 -- treat 8+ as a real failure.
if %ERRORLEVEL% GEQ 8 (
    echo [%date% %time%] MIRROR FAILED, robocopy exit %ERRORLEVEL% >> "%LOG%"
    exit /b 1
)
echo [%date% %time%] Mirrored %SRC% -^> %DST% >> "%LOG%"
exit /b 0
