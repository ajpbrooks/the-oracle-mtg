"""
tests/test_backup_price_archive.py — gate for the 2026-09-30 backup ACL fix (D-2026-09-30-1).

THE FAILURE THIS GUARDS. From 2026-07-23 to 2026-09-30 every scheduled backup landed in
C:\\dev\\oracle-backups readable ONLY by SYSTEM, so the user-account mirror task failed with
"Permission denied" on 67 consecutive days and no off-site copy was made. Meanwhile the
SYSTEM task logged "off-site OK" every morning. Root cause, confirmed with icacls on the
live files: the .gz was written inside a TemporaryDirectory (explicit creator-only ACL on
Windows) and then MOVED into the backup dir, and a same-volume move keeps the ACL.

Covered:
  K1  end-to-end: a real backup is written, verifies, and leaves no .part behind
  K2  the final file is CREATED in dest, never moved out of the temp dir
      (shutil.move is made to explode; the backup must not care)
  K3  WINDOWS ONLY, TEETH: icacls shows the new backup INHERITS the folder ACL -- and the
      old move-from-temp pattern is shown NOT to, on this same machine and Python.
      On other platforms this reports SKIP, never PASS.
  K4  the disabled off-site leg no longer logs "off-site OK"
  K5  a successful mirror writes offsite_last_ok.json; a failed one does not touch it
  K6  a crash mid-compress leaves neither a .part nor a final file
  Z1  the live archive, live backup dir and live log are untouched by the whole suite

Usage:  python tests/test_backup_price_archive.py      Exit: 0 PASS, 1 FAIL.
"""
import contextlib
import gzip
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import backup_price_archive as bpa

failures: list[str] = []
skips: list[str] = []


def check(label, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(label)


def skip(label, why):
    print(f"  [SKIP] {label} — {why}")
    skips.append(label)


LIVE = (bpa.SRC_DB, bpa.LOCAL_BACKUP_DIR, bpa.BACKUP_LOG)


def fingerprint(paths=LIVE):
    out = {}
    for p in paths:
        try:
            if not p.exists():
                out[str(p)] = ("absent",)
            else:
                st = p.stat()
                out[str(p)] = ("present", st.st_mtime_ns, st.st_size if p.is_file() else None)
        except OSError as e:
            out[str(p)] = ("unstattable", e.__class__.__name__)
    return out


BEFORE = fingerprint()


@contextlib.contextmanager
def patched(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


def make_src(path: Path) -> Path:
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE price_history (snapshot_date TEXT, oracle_id TEXT, usd REAL, "
                 "PRIMARY KEY (snapshot_date, oracle_id))")
    conn.executemany("INSERT INTO price_history VALUES (?,?,?)",
                     [("2026-09-30", f"oid-{i}", 1.0 + i / 100) for i in range(500)])
    conn.commit()
    conn.close()
    return path


def backups_in(d: Path):
    return sorted(p for p in d.glob(f"{bpa.FILE_PREFIX}*{bpa.FILE_SUFFIX}") if bpa._date_from_name(p))


def test_k1_end_to_end(tmp: Path):
    print("\nK1 - a real backup is written, verifies, and leaves nothing half-made")
    src, dest = make_src(tmp / "k1.sqlite"), tmp / "k1_dest"
    code = bpa.run_backup(src, dest, None, tmp / "k1.log", dry_run=False)
    got = backups_in(dest)
    check("K1 exit 0", code == 0, f"exit {code}")
    check("K1 exactly one backup", len(got) == 1, str(got))
    check("K1 it verifies", got and bpa.verify_only(got[0]) == 0)
    check("K1 no .part left behind", not list(dest.glob("*.part")), str(list(dest.glob("*.part"))))


def test_k2_never_moved_from_temp(tmp: Path):
    print("\nK2 - the final file is created in dest, never moved out of the temp dir")
    src, dest = make_src(tmp / "k2.sqlite"), tmp / "k2_dest"

    def boom(*a, **k):
        raise AssertionError("shutil.move called -- the move-from-temp pattern is back")

    try:
        with patched(bpa.shutil, "move", boom):
            code = bpa.run_backup(src, dest, None, tmp / "k2.log", dry_run=False)
        check("K2 backup succeeds without shutil.move", code == 0 and len(backups_in(dest)) == 1)
    except AssertionError as e:
        check("K2 backup succeeds without shutil.move", False, str(e))


def _icacls(path: Path) -> str:
    return subprocess.run(["icacls", str(path)], capture_output=True, text=True,
                          errors="replace").stdout


def test_k3_windows_acl_inherits(tmp: Path):
    print("\nK3 - WINDOWS: the new backup inherits the folder ACL (the actual bug)")
    if os.name != "nt":
        skip("K3 inherited ACL", "not Windows; this is the check that matters -- run the gate there")
        return
    # Must be a folder that is NOT itself a creator-only temp dir, like the real backup dir.
    base = Path(os.environ.get("ORACLE_ACL_TEST_DIR", r"C:\dev"))
    dest = base / f"_acl_gate_{os.getpid()}"
    src = make_src(tmp / "k3.sqlite")
    try:
        dest.mkdir()
        code = bpa.run_backup(src, dest, None, tmp / "k3.log", dry_run=False)
        new = backups_in(dest)
        acl = _icacls(new[0]) if new else ""
        check("K3 backup written", code == 0 and bool(new))
        check("K3 new backup carries INHERITED entries '(I)'", "(I)" in acl, acl.strip())

        # TEETH: the old pattern on the same machine, same Python, same folder.
        with tempfile.TemporaryDirectory(dir=str(dest)) as td:
            f = Path(td) / "old_pattern.gz"
            f.write_bytes(b"x")
            moved = dest / "old_pattern.gz"
            shutil.move(str(f), str(moved))
        old_acl = _icacls(moved)
        check("K3 TEETH: move-from-temp does NOT inherit (the bug reproduces here)",
              "(I)" not in old_acl, old_acl.strip())
    finally:
        shutil.rmtree(dest, ignore_errors=True)


def test_k4_disabled_leg_is_not_ok(tmp: Path):
    print("\nK4 - a disabled off-site leg is not logged as 'off-site OK'")
    src, dest, logf = make_src(tmp / "k4.sqlite"), tmp / "k4_dest", tmp / "k4.log"
    bpa.run_backup(src, dest, None, logf, dry_run=False)
    text = logf.read_text(encoding="utf-8")
    check("K4 says NOT RUN HERE", "off-site NOT RUN HERE" in text, text.splitlines()[-1])
    check("K4 never says off-site OK", "off-site OK" not in text)


def test_k5_marker(tmp: Path):
    print("\nK5 - only a SUCCESSFUL mirror writes offsite_last_ok.json")
    src, dest = make_src(tmp / "k5.sqlite"), tmp / "k5_dest"
    bpa.run_backup(src, dest, None, tmp / "k5.log", dry_run=False)
    off = tmp / "k5_offsite"
    rc = bpa.mirror_only(dest, off, tmp / "k5.log", dry_run=False)
    marker = dest / bpa.OFFSITE_MARKER
    data = json.loads(marker.read_text(encoding="utf-8")) if marker.exists() else {}
    newest = backups_in(dest)[-1]
    check("K5 mirror succeeded", rc == 0 and (off / newest.name).exists())
    check("K5 marker names the copied file and its size",
          data.get("file") == newest.name and data.get("bytes") == newest.stat().st_size, str(data))

    before = marker.read_text(encoding="utf-8")
    ok = bpa.mirror_offsite(dest / "no_such_file.sqlite.gz", off, tmp / "k5.log", dry_run=False)
    check("K5 failed copy returns False", ok is False)
    check("K5 failed copy leaves the marker untouched", marker.read_text(encoding="utf-8") == before)


def test_k6_crash_mid_compress(tmp: Path):
    print("\nK6 - a crash while compressing leaves no .part and no final file")
    src, dest = make_src(tmp / "k6.sqlite"), tmp / "k6_dest"

    def half_then_die(s, d):
        Path(d).write_bytes(b"partial")
        raise OSError("disk full (simulated)")

    try:
        with patched(bpa, "gzip_file", half_then_die):
            bpa.run_backup(src, dest, None, tmp / "k6.log", dry_run=False)
    except OSError:
        pass
    check("K6 no .part left", not list(dest.glob("*.part")), str(list(dest.glob("*"))))
    check("K6 no final backup from a failed compress", not backups_in(dest))


def test_z1_live_untouched():
    print("\nZ1 - no live path was touched by the whole suite")
    after = fingerprint()
    for p, b in BEFORE.items():
        # The live backup DIR's mtime legitimately changes when the real 09:15 task runs;
        # this suite is seconds long, so any change during it is ours.
        check(f"unchanged: {p}", after.get(p) == b, f"before={b} after={after.get(p)}")


def main():
    print("BACKUP ACL FIX — GATE (D-2026-09-30-1)")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_k1_end_to_end(tmp)
        test_k2_never_moved_from_temp(tmp)
        test_k3_windows_acl_inherits(tmp)
        test_k4_disabled_leg_is_not_ok(tmp)
        test_k5_marker(tmp)
        test_k6_crash_mid_compress(tmp)
    test_z1_live_untouched()
    print("\n" + "=" * 78)
    if failures:
        print(f"OVERALL: FAIL — {len(failures)} check(s):")
        for f in failures:
            print("  - " + f)
        return 1
    if skips:
        print(f"OVERALL: PASS with {len(skips)} SKIP ({', '.join(skips)}) — "
              "NOT sufficient to merge; run on Windows.")
        return 0
    print("OVERALL: PASS — including the Windows ACL check and its shown negative.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
