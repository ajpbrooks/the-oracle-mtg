# Code Kickoff — Snapshotter Lock-Resilience (follow-up)

**Status:** NEW — ACTIVE, ready for Code. Cowork-drafted 2026-07-16.
**Type:** Small robustness fix, `price_snapshotter.py` only. Follow-up to the audit.
**Origin:** Code flagged this via flag-and-stop (Rule 1) during the snapshotter audit — pre-existing, not introduced by the scoped fix. Cowork vetted and accepted it (Rule 1 → brief). This entry is the vetting artifact.

---

## §1 The problem

`init_db()` calls `sqlite3.connect(str(db_path))` with **no timeout**. If the archive is locked when the daily SYSTEM task fires (a manual `--stats`/`--export-csv`, a backup, a file copy), `init_db` raises `sqlite3.OperationalError: database is locked` after SQLite's ~5 s default, outside `main()`'s try block. The genuine gaps:

- **it gives up after ~5 s** — no wait for a transient lock, on a once-a-day job where a missed day is unrecoverable; and
- **the miss is illegible** — the run ends in a bare stderr stack dump with empty stdout, so what reaches the operator is a traceback, not "today's snapshot was skipped, re-run it."

**Correction (2026-07-16, per Code's verify against the parent commit):** an earlier draft of this §1 also claimed the uncaught traceback gave *"no clean nonzero exit code."* That was false — Python exits 1 on any uncaught exception and the `.bat`'s `2>&1` already routed it, so Task Scheduler always recorded a non-zero Last Result. The exit code was never the problem; the give-up timing and the illegible failure were. This is the **second brief premise (after F1)** to assert a mechanism claim about existing behavior without grounding it — logged as a pattern to fix in how briefs are written (ground behavior claims or mark them "assumption, Code verify"), not just a one-off.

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
