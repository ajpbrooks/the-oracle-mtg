# Code Kickoff — Snapshotter Lock-Resilience (follow-up)

**Status:** NEW — ACTIVE, ready for Code. Cowork-drafted 2026-07-16.
**Type:** Small robustness fix, `price_snapshotter.py` only. Follow-up to the audit.
**Origin:** Code flagged this via flag-and-stop (Rule 1) during the snapshotter audit — pre-existing, not introduced by the scoped fix. Cowork vetted and accepted it (Rule 1 → brief). This entry is the vetting artifact.

---

## §1 The problem

`init_db()` calls `sqlite3.connect(str(db_path))` with **no timeout**. If the archive is locked when the daily SYSTEM task fires (e.g., a manual `--stats`/`--export-csv` or a backup holding the file), `init_db` raises `sqlite3.OperationalError: database is locked` after SQLite's ~5 s default — and that raise happens **outside `main()`'s try block**, so:

- the task exits on an **uncaught traceback** with no clean nonzero exit code the way `main()`'s handled errors produce; and
- by the module's own logic a **skipped day is unrecoverable** (the archive is the whole point of the track) — and it skips *silently* rather than surfacing as a clean, logged, retry-able failure.

This is the sharpest residual risk to a track whose value depends entirely on the job running unattended, every day.

---

## §2 Scope — STRICT

`price_snapshotter.py` only. No schema change, no behavior change to the happy path, nothing outside this file. Flag-and-stop otherwise.

---

## §3 Fix

1. **Give `init_db` a connect timeout** so a transient lock doesn't instantly kill the run — a modest wait (e.g., 30 s; make it a module constant, not magic). A once-daily job can afford to wait out a brief lock.
2. **Bring startup inside `main()`'s error handling** so *any* failure (locked DB included) exits with a **clean nonzero code + a `log()` line**, never an uncaught traceback. Task Scheduler then records a non-zero Last Result and the log explains it — a visible, retry-able miss instead of a silent one.
3. **On a lock that outlasts the timeout:** log it clearly and exit nonzero. Do **not** swallow it into a success. A missed day must be *visible* (log + Last Result) so it can be re-run manually (the run is idempotent, so a same-day re-run is safe).

---

## §4 Acceptance gate

- A committed test: `init_db` (or `main()`) against a **held-lock** archive surfaces a **handled** failure — nonzero return, a log line, **no uncaught traceback** — and leaves the archive byte-identical. (Mirror the `test_f4_fails_closed` lock-holding pattern already in `tests/test_price_snapshotter.py`.)
- The daily happy path is unchanged (no `--limit`, unlocked DB → same behavior, exit 0).
- `py_compile` clean; `oracle-validator` + `oracle-code-auditor` PASS.
- Report SHA + `git log --oneline`; Cowork verifies the committed test before merge.

---

*Cross-refs: `price_snapshotter_audit_code_kickoff_2026-07-16.md` (parent audit), `price_snapshotter.py` (the file), `run_price_snapshot.bat` (the SYSTEM task whose exit code this makes meaningful).*
