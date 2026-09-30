# Steering decisions — 2026-09-30

## D-2026-09-30-1 — The off-site backup leg had never worked on schedule. Root cause found and fixed.

**Finding (verified, not inferred).** `G:\My Drive\oracle-backups` held exactly two files: `2026-07-22` (made by hand at setup) and `2026-09-17` (a one-off manual `--mirror-only` run at 14:04 that day). **The scheduled 09:30 mirror had never succeeded:** it failed `Permission denied` on 67 consecutive days, from 2026-07-23 to 2026-09-30. Before today's recovery copy, the newest off-site copy was 13 days old. The 09:15 task logged `off-site OK` every day because it treats a *disabled* leg as success.

**Root cause (confirmed with `icacls` on the live files).** `backup_price_archive.py` wrote the `.gz` inside a `TemporaryDirectory` and then `shutil.move`d it into `C:\dev\oracle-backups`. On Windows, Python creates temp directories with an explicit creator-only ACL, and a same-volume move keeps a file's ACL. The result:
- Every scheduled backup carried `SYSTEM:(F) / Administrators:(F) / OWNER RIGHTS:(F)` with **no inherited entries**, so the user-account mirror task could not read it.
- The hand-made `…_manual_pre-jsonl-capture` file inherited the folder ACL normally, including `ajpbr:(I)(RX)`.

**Recovery (2026-09-30).** `icacls … /reset` on the existing backups, then a forced run of `OraclePriceBackupMirror`. `price_history_2026-09-30.sqlite.gz` was **confirmed in Google Drive via the Drive API**: 177,396,632 B, identical to the local file.

**Fix.**
- The `.gz` is now compressed straight into the destination folder as `*.part` and renamed in place with `os.replace`, so it inherits the folder ACL.
- The 09:15 log now reads `off-site NOT RUN HERE (disabled in this task…)` instead of `off-site OK`.
- A successful mirror writes `offsite_last_ok.json` into the local backup folder. That gives the SYSTEM monitor something it can check (next item).

**Gate.** New `tests/test_backup_price_archive.py`: K1–K6 plus Z1. **K3 is Windows-only and is the test that matters.** It checks with `icacls` that the new backup carries inherited `(I)` entries, and it reproduces the old move-from-temp pattern on the same machine to show that pattern does not inherit. On other platforms K3 reports SKIP, and the suite says a skip is not sufficient to merge.

**Next (not in this change).** Tripwire E, an alarm when `offsite_last_ok.json` is missing or older than N days. Nothing on the host watched the off-site leg, which is how 67 failures went unseen.

---

## D-2026-09-30-2 — LeylineLedger export now flags stalled windows (Grok's proposal, amended)

**Problem.** `gap_days` only sees missing days. The 09-26..28 stall had normal rows, so the export labeled its tape files clean. Two groups of exports were affected. The files for 09-26, 09-27 and 09-28 had windows that ended on a stalled day, so they really measured 6, 5 and 4 days. The files for 10-03, 10-04 and 10-05 start on a stalled day, so they really measure 8, 9 and 10 days, all labeled "7-day".

**Amendment to Grok's design.** The export **computes** stalls itself, by importing the monitor's `archive_usd_churn`/`score_content`. It does not read `known_stalls`. The export runs at ~09:00 and the monitor at 09:45, so the state file would label the first morning of any new stall clean, and that is the file the bots post from. `known_stalls` and the ratified quarantine list (09-26..28) are unioned in as fallbacks; they are used alone only if computation fails, and `stall_source="fallback"` then says so.

**New fields (additive; every old field is unchanged):**
- `price_snap_latest.json`: `stall_days`, `head_stalled`, `stall_source`.
- `tape_movers_latest.json`: `stall_days`, `stall_source`, `window_stall_days`, `window_contaminated`, `window_start_effective`, `window_end_effective`, `window_days_effective`.
- On every mover row: a `stall` flag when `window_contaminated` is true.

These fields are reported only. No lookup changes, and the files are always written.

**Rule for Grok.** Do not post a "7-day" claim when `window_contaminated` is true; use `window_days_effective` or skip that day. A stall between the two endpoints (as on 09-29) does not contaminate the window, because an endpoint-to-endpoint delta across it is exact.

**Gate.** New `tests/test_leylineledger_export.py`, L1–L6 plus Z1. L1 checks the acceptance cases: 10-03/04/05 are contaminated with effective spans of 8/9/10 days, and 09-29 is clean. L3 is the teeth test: a new stall that is in no list is still flagged. **Live dry-runs (read-only) against the real archive:** as of 09-27, the head is stalled and the effective span is 5 days; 09-29 and 09-30 are clean at 7 days.

**Also found, not fixed:** `LEYLINELEDGER_SETUP.md` still describes the v1 outputs (CSV files, `new_sets.json`, folder `leylineledger_export/`), which the 09-17 spec retired.
