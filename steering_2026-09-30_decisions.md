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
