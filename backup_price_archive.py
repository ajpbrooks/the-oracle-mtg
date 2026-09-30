#!/usr/bin/env python3
"""
backup_price_archive.py — consistent, verified, rotated backups of price_history.sqlite

WHY THIS EXISTS
  price_history.sqlite is the load-bearing, NON-REGENERABLE asset behind the entire
  PPR / revival price-edge thesis. Scryfall does not serve historical prices, so a lost
  or corrupted archive cannot be rebuilt — every day of history is gone for good. The
  2026-07-18 handoff named archive loss "the one irreversible risk." This script removes it.

WHAT IT DOES (per run)
  1. Makes a *consistent* copy of the live DB via SQLite's online backup API
     (sqlite3.Connection.backup). This is safe to run WHILE the daily snapshotter writes —
     it takes a transactionally-consistent snapshot. A raw file copy (copy/robocopy/shutil)
     can catch the DB mid-write and produce a subtly corrupt backup; we never do that.
  2. Verifies the copy: PRAGMA integrity_check (must be 'ok') + a row-count / date-range
     sanity check against the live source. A copy that fails verification is DELETED,
     never kept — a bad copy can never overwrite good history (fail loud, not silent).
  3. Compresses the verified copy to .sqlite.gz (~5-10x smaller — matters at ~10 MB/day).
  4. Names it  price_history_YYYY-MM-DD.sqlite.gz  in LOCAL_BACKUP_DIR, and (if OFFSITE_DIR
     is set) mirrors the newest file there — e.g. a Google Drive for Desktop synced folder,
     which gives off-machine durability without hosting the LIVE db in cloud-sync.
  5. Rotates with TIERED retention so a corruption noticed days later still has clean older
     copies: keep the last N_DAILY dailies + N_WEEKLY weeklies (Mondays) + N_MONTHLY
     monthlies (1st of month). Everything else is pruned. Off-site copies rotate the same way.
  6. Logs every step to BACKUP_LOG so a failed night is visible, not silent (mirrors the
     snapshotter's logging discipline).

USAGE
  python backup_price_archive.py                       # back up the default DB
  python backup_price_archive.py --db PATH             # explicit source DB
  python backup_price_archive.py --dest DIR            # override local backup dir
  python backup_price_archive.py --offsite DIR         # override / enable the off-machine dir
  python backup_price_archive.py --dry-run             # show what would happen, touch nothing
  python backup_price_archive.py --verify-only FILE    # integrity-check an existing .sqlite.gz and exit

EXIT CODES
  0 = backup written + verified (and mirrored, if OFFSITE_DIR set and reachable)
  1 = failure (source missing, verification failed, etc.) — surfaces in the log + Task Scheduler

VALIDATE-THIS (flagged for Anthony)
  - Confirm LOCAL_BACKUP_DIR and OFFSITE_DIR below for your machine (OFFSITE_DIR = your
    Google Drive for Desktop path, e.g. r"G:\\My Drive\\oracle-backups").
  - The daily snapshot task runs as SYSTEM. SYSTEM can write the LOCAL tier fine, but it
    CANNOT see your per-user Google Drive folder. Run the OFF-SITE leg from a task under
    YOUR user account (the .bat / schtasks notes shipped alongside this cover it).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

# ----------------------------------------------------------------------------------------
# CONFIG  — edit these for your machine. Everything below the block is generic.
# ----------------------------------------------------------------------------------------
SRC_DB          = Path(r"C:\dev\the-oracle-mtg\price_history.sqlite")
LOCAL_BACKUP_DIR = Path(r"C:\dev\oracle-backups")        # SYSTEM-writable, NOT cloud-synced, outside the repo
OFFSITE_DIR      = ""                                     # e.g. r"G:\My Drive\oracle-backups"; "" disables the off-site leg
BACKUP_LOG       = Path(r"C:\dev\oracle-backups\backup.log")

# Tiered retention (how many of each to keep). A silent corruption caught within a week
# still leaves clean weeklies/monthlies behind it.
N_DAILY   = 7     # last 7 calendar-day backups
N_WEEKLY  = 8     # last 8 Monday backups
N_MONTHLY = 12    # last 12 first-of-month backups

TABLE = "price_history"                                   # the one table we assert on
FILE_PREFIX = "price_history_"                            # -> price_history_YYYY-MM-DD.sqlite.gz
FILE_SUFFIX = ".sqlite.gz"
# ----------------------------------------------------------------------------------------


def log(msg: str, logfile: Path | None) -> None:
    """Timestamped line to stdout AND the backup log (best-effort on the file)."""
    line = f"[{_dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line)
    if logfile is not None:
        try:
            logfile.parent.mkdir(parents=True, exist_ok=True)
            with logfile.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass  # never let logging failure abort a backup


def offsite_or_none(value) -> Path | None:
    """Normalize an off-site path. Returns None (== 'disabled') for empty/blank/'.'.

    WHY: Python's Path("") is Path('.') — the current directory, which is truthy and
    exists. So a naive `if not offsite` disable-check FAILS and the off-site copy lands in
    the CWD (which, run from the repo dir, drops a backup into the working tree). We
    normalize the sentinel here so "" / " " / "." all mean 'off-site leg disabled'.
    """
    s = str(value).strip() if value is not None else ""
    if s in ("", "."):
        return None
    return Path(s)


def source_stats(src: Path) -> tuple[int, str | None]:
    """Read-only (rows, max_snapshot_date) from the live DB, without locking writers out."""
    conn = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    try:
        rows = conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]
        maxd = conn.execute(f"SELECT MAX(snapshot_date) FROM {TABLE}").fetchone()[0]
        return rows, maxd
    finally:
        conn.close()


def consistent_copy(src: Path, dst: Path) -> None:
    """Online-backup the live DB to `dst`. Consistent even while the snapshotter writes."""
    src_conn = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    dst_conn = sqlite3.connect(str(dst))
    try:
        with dst_conn:
            src_conn.backup(dst_conn)      # SQLite Online Backup API — transactionally consistent
    finally:
        src_conn.close()
        dst_conn.close()


def verify_copy(copy_path: Path, expect_rows: int, expect_maxdate: str | None) -> list[str]:
    """Return a list of problems with `copy_path`. Empty list == verified good."""
    problems: list[str] = []
    try:
        conn = sqlite3.connect(f"file:{copy_path}?mode=ro", uri=True)
    except sqlite3.Error as e:
        return [f"cannot open copy: {e}"]
    try:
        try:
            ic = conn.execute("PRAGMA integrity_check").fetchone()
        except sqlite3.DatabaseError as e:
            return [f"copy is not a valid SQLite database ({e})"]
        if not ic or ic[0] != "ok":
            problems.append(f"integrity_check = {ic[0] if ic else 'NULL'} (expected 'ok')")

        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if TABLE not in names:
            problems.append(f"table '{TABLE}' missing from copy")
            return problems  # nothing else is checkable

        rows = conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]
        maxd = conn.execute(f"SELECT MAX(snapshot_date) FROM {TABLE}").fetchone()[0]
        # The copy is a consistent snapshot taken >= the moment we read source stats, so it
        # must have at least as many rows, and a max date no older than the source's.
        if rows < expect_rows:
            problems.append(f"copy has {rows} rows < source {expect_rows} (lost data)")
        if expect_maxdate is not None and (maxd is None or maxd < expect_maxdate):
            problems.append(f"copy max_date {maxd} < source {expect_maxdate}")
        if rows == 0:
            problems.append("copy is empty")
    finally:
        conn.close()
    return problems


def gzip_file(src: Path, dst_gz: Path) -> None:
    """Compress `src` -> `dst_gz` (streamed, so large DBs don't blow up memory)."""
    with src.open("rb") as f_in, gzip.open(dst_gz, "wb", compresslevel=6) as f_out:
        shutil.copyfileobj(f_in, f_out, length=1024 * 1024)


def _date_from_name(p: Path) -> _dt.date | None:
    """Parse YYYY-MM-DD out of price_history_YYYY-MM-DD.sqlite.gz; None if it doesn't match."""
    name = p.name
    if not (name.startswith(FILE_PREFIX) and name.endswith(FILE_SUFFIX)):
        return None
    stamp = name[len(FILE_PREFIX):-len(FILE_SUFFIX)]
    try:
        return _dt.date.fromisoformat(stamp)
    except ValueError:
        return None


def select_retained(dates: list[_dt.date]) -> set[_dt.date]:
    """Given the dates present, return the set to KEEP under tiered retention."""
    keep: set[_dt.date] = set()
    ordered = sorted(set(dates), reverse=True)                       # newest first
    keep.update(ordered[:N_DAILY])                                  # last N daily
    mondays = [d for d in ordered if d.weekday() == 0]              # Monday == 0
    keep.update(mondays[:N_WEEKLY])                                 # last N weekly
    firsts = [d for d in ordered if d.day == 1]
    keep.update(firsts[:N_MONTHLY])                                 # last N monthly
    return keep


def prune(dir_: Path, logfile: Path | None, dry_run: bool) -> None:
    """Apply tiered retention to `dir_`. Only touches files matching our name pattern."""
    if not dir_.exists():
        return
    dated = [(p, d) for p in dir_.glob(f"{FILE_PREFIX}*{FILE_SUFFIX}") if (d := _date_from_name(p))]
    if not dated:
        return
    keep = select_retained([d for _, d in dated])
    for p, d in sorted(dated, key=lambda t: t[1]):
        if d not in keep:
            log(f"  prune {'(dry-run) ' if dry_run else ''}{dir_.name}/{p.name}", logfile)
            if not dry_run:
                try:
                    p.unlink()
                except OSError as e:
                    log(f"  WARN could not delete {p.name}: {e}", logfile)


def mirror_offsite(local_gz: Path, offsite: Path | None, logfile: Path | None, dry_run: bool) -> bool:
    """Copy today's backup to the off-site dir and prune it the same way. Returns success."""
    if offsite is None:
        return True  # off-site leg disabled — not a failure
    if not offsite.exists():
        # Create the target subfolder if its parent (the Drive root) is reachable. If the
        # whole path is unreachable — Google Drive not mounted / not running — skip loudly.
        try:
            if not dry_run:
                offsite.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            log(f"  OFF-SITE SKIPPED: {offsite} unreachable ({e}) — is Google Drive for Desktop running / the path correct?", logfile)
            return False
    dst = offsite / local_gz.name
    log(f"  off-site {'(dry-run) ' if dry_run else ''}-> {dst}", logfile)
    if not dry_run:
        try:
            shutil.copy2(local_gz, dst)
        except OSError as e:
            log(f"  OFF-SITE FAILED: {e}", logfile)
            return False
        log(f"  off-site OK: {dst.name} ({dst.stat().st_size:,} B)", logfile)
        write_offsite_marker(local_gz.parent, dst, logfile)
        prune(offsite, logfile, dry_run)
    return True


OFFSITE_MARKER = "offsite_last_ok.json"


def write_offsite_marker(local_dir: Path, dst: Path, logfile: Path | None) -> None:
    """Record the last SUCCESSFUL off-site copy next to the local backups.

    Written by the user-account mirror task into the local backup dir, where the SYSTEM
    liveness monitor can read it. The monitor cannot see Google Drive itself, so without
    this marker nothing on the host can tell a working off-site leg from one that has
    failed for two months -- which is exactly what happened (2026-07-23 .. 09-30).
    A marker that cannot be written is logged, never fatal: the copy itself succeeded.
    """
    payload = {"file": dst.name, "bytes": dst.stat().st_size, "offsite_dir": str(dst.parent),
               "copied_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        (local_dir / OFFSITE_MARKER).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except OSError as e:
        log(f"  WARN could not write {OFFSITE_MARKER}: {e}", logfile)


def mirror_only(dest: Path, offsite: Path, logfile: Path | None, dry_run: bool) -> int:
    """Ship the newest existing local backup to OFFSITE_DIR (no new DB copy made).

    This is the off-machine leg, split into its own task so it can run under the USER
    account (which can see Google Drive) while the consistent-copy step runs under SYSTEM.
    """
    if offsite is None:
        log("mirror-only: no off-site dir configured (nothing to do).", logfile)
        return 0
    candidates = sorted(
        (p for p in dest.glob(f"{FILE_PREFIX}*{FILE_SUFFIX}") if _date_from_name(p)),
        key=lambda p: _date_from_name(p),
    )
    if not candidates:
        log(f"mirror-only: no local backups found in {dest}", logfile)
        return 1
    newest = candidates[-1]
    log(f"mirror-only: newest local = {newest.name}", logfile)
    ok = mirror_offsite(newest, offsite, logfile, dry_run)
    return 0 if ok else 1


def verify_only(gz_path: Path) -> int:
    """Decompress a .sqlite.gz to a temp file and integrity-check it. CLI entry.

    Returns 1 (not a crash) for every failure mode a real backup can have: missing file,
    truncated/bad gzip, or a decompressed blob that isn't a valid SQLite database.
    """
    if not gz_path.exists():
        print(f"no such file: {gz_path}")
        return 1
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "restore_check.sqlite"
        try:
            with gzip.open(gz_path, "rb") as f_in, tmp.open("wb") as f_out:
                shutil.copyfileobj(f_in, f_out, length=1024 * 1024)
        except (OSError, EOFError, gzip.BadGzipFile) as e:
            print(f"BAD  {gz_path.name}: cannot decompress ({e})")
            return 1
        conn = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True)
        try:
            ic = conn.execute("PRAGMA integrity_check").fetchone()[0]
            rows = conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]
            lo, hi = conn.execute(f"SELECT MIN(snapshot_date), MAX(snapshot_date) FROM {TABLE}").fetchone()
        except sqlite3.DatabaseError as e:
            print(f"BAD  {gz_path.name}: not a valid SQLite archive ({e})")
            return 1
        finally:
            conn.close()
        ok = ic == "ok" and rows > 0
        print(f"{'OK ' if ok else 'BAD'}  {gz_path.name}: integrity={ic}, rows={rows}, dates {lo}..{hi}")
        return 0 if ok else 1


def run_backup(src: Path, dest: Path, offsite: Path | None, logfile: Path | None, dry_run: bool) -> int:
    if not src.exists():
        log(f"FATAL: source DB not found: {src}", logfile)
        return 1

    today = _dt.date.today().isoformat()
    final_gz = dest / f"{FILE_PREFIX}{today}{FILE_SUFFIX}"
    log(f"backup start: {src}  ->  {final_gz}" + (" [DRY-RUN]" if dry_run else ""), logfile)

    rows, maxd = source_stats(src)
    log(f"  source: {rows:,} rows, latest snapshot {maxd}, {src.stat().st_size / 1e6:.1f} MB", logfile)
    if dry_run:
        log(f"  would write {final_gz} and mirror to {offsite or '(off-site disabled)'}", logfile)
        prune(dest, logfile, dry_run=True)
        return 0

    dest.mkdir(parents=True, exist_ok=True)
    # Work in a temp dir so a half-made backup is never visible under the real name.
    with tempfile.TemporaryDirectory(dir=str(dest)) as td:
        raw = Path(td) / "copy.sqlite"
        consistent_copy(src, raw)
        problems = verify_copy(raw, expect_rows=rows, expect_maxdate=maxd)
        if problems:
            for pr in problems:
                log(f"  VERIFY FAILED: {pr}", logfile)
            log("  backup ABORTED — bad copy discarded, good history untouched.", logfile)
            return 1
        log(f"  verified OK (integrity_check ok; {rows:,} rows).", logfile)

        # Compress straight into DEST under a temporary name, then rename in place.
        #
        # NOT gzip-into-the-temp-dir-then-move, which is what this did until 2026-09-30.
        # Python's TemporaryDirectory on Windows is created with an explicit ACL restricted
        # to its creator (SYSTEM, Administrators, OWNER RIGHTS -- the CVE-2024-4030
        # hardening), and a same-volume move KEEPS a file's security descriptor. Every
        # scheduled backup therefore landed in DEST readable only by SYSTEM, the
        # user-account mirror task got "Permission denied" on 67 consecutive days
        # (2026-07-23 .. 09-30), and no off-site copy was made. A file CREATED in DEST
        # inherits DEST's ACL instead; os.replace within one directory preserves it.
        # The ".part" suffix keeps a half-written file out of the rotation glob.
        part_gz = dest / (final_gz.name + ".part")
        try:
            gzip_file(raw, part_gz)
            os.replace(part_gz, final_gz)
        finally:
            if part_gz.exists():
                try:
                    part_gz.unlink()
                except OSError:
                    pass
    log(f"  wrote {final_gz.name}  ({final_gz.stat().st_size / 1e6:.1f} MB compressed)", logfile)

    offsite_ok = mirror_offsite(final_gz, offsite, logfile, dry_run=False)
    prune(dest, logfile, dry_run=False)

    # Say what actually happened. This line read "off-site OK" every day for 67 days while
    # the leg was DISABLED in this task and failing in the mirror task -- a disabled leg is
    # not a successful one.
    if offsite is None:
        offsite_msg = "NOT RUN HERE (disabled in this task; the user-account mirror task ships it)"
    else:
        offsite_msg = "OK" if offsite_ok else "NOT DONE (see above)"
    log(f"backup done: local OK, off-site {offsite_msg}.", logfile)
    # Off-site failure is a real problem for durability but the local backup succeeded,
    # so exit 0 if local is good; the log line makes an off-site miss visible.
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Consistent, verified, rotated backups of the price archive.")
    ap.add_argument("--db", type=Path, default=SRC_DB, help="source SQLite DB (default: config SRC_DB)")
    ap.add_argument("--dest", type=Path, default=LOCAL_BACKUP_DIR, help="local backup dir")
    ap.add_argument("--offsite", type=str, default=OFFSITE_DIR, help="off-machine dir (e.g. Google Drive); empty or '.' disables")
    ap.add_argument("--log", type=Path, default=BACKUP_LOG, help="log file")
    ap.add_argument("--dry-run", action="store_true", help="show actions, change nothing")
    ap.add_argument("--verify-only", type=Path, default=None, help="integrity-check an existing .sqlite.gz and exit")
    ap.add_argument("--mirror-only", action="store_true", help="only ship the newest local backup to --offsite (user-account leg)")
    args = ap.parse_args(argv)

    if args.verify_only is not None:
        return verify_only(args.verify_only)
    offsite = offsite_or_none(args.offsite)   # "" / "." / blank => disabled (Path("") is ".", so normalize explicitly)
    if args.mirror_only:
        return mirror_only(args.dest, offsite, args.log, args.dry_run)
    return run_backup(args.db, args.dest, offsite, args.log, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
