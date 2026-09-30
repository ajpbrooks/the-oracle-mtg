# @LeylineLedger Content Export — Setup Runbook

**Revised 2026-09-30.** The 2026-09-17 version described the v1 outputs (`manifest.json`, CSV files, `new_sets.json`, a `leylineledger_export/` folder). Those were retired by the ratified 09-17 spec and never shipped. This version matches the code on master.

**Purpose.** This stages daily price-movement data where the @LeylineLedger content pipeline, running on its own cloud machine, can read it. The export and the mirror are two separate steps:
- The daily snapshot task runs as SYSTEM, and SYSTEM cannot see a per-user Google Drive folder.
- So the export writes locally under SYSTEM, and a user-account task copies the files to Drive.

## What runs, and when

| Time | Task (account) | What it does |
|---|---|---|
| 09:00 | `OraclePriceSnapshot` (SYSTEM) | `run_price_snapshot.bat` takes the snapshot, then runs `leylineledger_export.py`, which writes two JSON files to `C:\dev\the-oracle-mtg\artifacts\ledger\` |
| 09:10 | `LeylineLedgerMirror` (user `ajpbr`) | `mirror_leylineledger_to_gdrive.bat` copies `artifacts\ledger\` to `G:\My Drive\Leyline Ledger` with `robocopy /MIR` |

`leylineledger_export.py` opens the archive read-only (`mode=ro`). It cannot write to `price_history.sqlite`.

## The two files (fixed names, overwritten daily, always written)

**`price_snap_latest.json`.** Liveness only; it contains no card data. **Read this first.**

| Field | Meaning |
|---|---|
| `snapshot_date`, `generated_at`, `row_count`, `source` | What the files were built from |
| `gap_days` | Dates with **no rows** in the last 14 days |
| `stall_days` | Dates with rows but **frozen prices** in the last 14 days (added 2026-09-30) |
| `head_stalled` | **If true, today's snapshot is itself stale. Post nothing from today's files.** |
| `stall_source` | `computed` (normal) or `fallback` (detection failed; only known-stall lists were used) |

**`tape_movers_latest.json`.** The movers feed. It has four lists (`gainers_rel`, `losers_rel`, `gainers_abs`, `losers_abs`, top 15 each). Each list compares the latest snapshot against the nearest date at or before 7 days earlier. Eligibility floors and per-row flags (`sub_dollar`, `gap`, `stall`, `foil`, `ub`) are defined in the script docstring.

| Stall field | Meaning |
|---|---|
| `window_contaminated` | **True if `window_start` or `window_end` is a stalled day. Do not call it a "7-day" move.** |
| `window_start_effective`, `window_end_effective` | The last clean snapshot at or before each endpoint |
| `window_days_effective` | The real span of the comparison. Use this in the wording, or skip the day. |
| `window_stall_days` | Stalled days inside the window. These are harmless if `window_contaminated` is false, because only the endpoints are compared. |

**Rules for the bot layer:**
1. If `head_stalled` is true, post nothing from that day's files.
2. If `window_contaminated` is true, use `window_days_effective` in the wording or skip the day.
3. Caveat or skip when `gap_days` is non-empty.
4. `gap_days` never catches a stall, so check both.

## Setup (already done 2026-09-17; for reference or a rebuild)

1. **Drive path.** The `DST` line in `mirror_leylineledger_to_gdrive.bat` is `G:\My Drive\Leyline Ledger`.
2. **Export.** No task to register: it is wired into `run_price_snapshot.bat`.
3. **Mirror task.** Register it from an elevated PowerShell. `/RP *` prompts for your password, so the task runs whether or not you are logged on.
   ```
   schtasks /Create /TN "LeylineLedgerMirror" /TR "C:\dev\the-oracle-mtg\mirror_leylineledger_to_gdrive.bat" /SC DAILY /ST 09:10 /RU ajpbr /RP * /F
   ```
4. **Smoke test.** Run these from a normal PowerShell:
   ```
   & "C:\Users\ajpbr\AppData\Local\Python\bin\python.exe" C:\dev\the-oracle-mtg\leylineledger_export.py --db C:\dev\the-oracle-mtg\price_history.sqlite --out-dir C:\dev\the-oracle-mtg\artifacts\ledger
   C:\dev\the-oracle-mtg\mirror_leylineledger_to_gdrive.bat
   ```
   Confirm that both JSON files appear in `G:\My Drive\Leyline Ledger` and that `price_snap_latest.json` contains `head_stalled`.

## Operational notes
- **Robocopy exit codes.** Exit codes 0–7 mean success; 8 and above is a failure.
- **Gate.** The stall fields are covered by `tests/test_leylineledger_export.py` (D-2026-09-30-2).
- **Drive access scope.** The bot layer only needs the `Leyline Ledger` folder. It should never have access to `G:\My Drive\oracle-backups`, which holds the only off-site copies of the non-regenerable price archive.
