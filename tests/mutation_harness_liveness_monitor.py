"""tests/mutation_harness_liveness_monitor.py — proves the P-4 gate has teeth.

`tests/test_snapshotter_liveness_monitor.py` says the monitor works. This says the gate
would NOTICE if it stopped working, which is the claim that actually matters: a green suite
over a broken implementation is the same class of failure as a backup that faithfully
re-archives a frozen db.

For each mutation below we break ONE property of snapshotter_liveness_monitor.py in a
throwaway copy of the two files, run the gate against it, and record which named checks flip
to FAIL. A mutation the gate sleeps through is a check with no teeth. Three of the mutations
(M1, M2, M3) restore designs that were seriously proposed and measured wrong during the
build, so this doubles as a regression guard against re-simplifying them back in.

Mutations are string replacements against the module source, so a refactor can stop one from
applying. That is reported loudly as HARNESS ERROR and fails the run — it is never silently
counted as a pass. If you hit that, re-target the pattern; do not delete the mutation.

Usage:
    python tests/mutation_harness_liveness_monitor.py            # against this checkout
    python tests/mutation_harness_liveness_monitor.py <path>     # against another worktree
Exit code: 0 = every mutation caught, 1 = a mutation went undetected (or did not apply).
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
MOD = "snapshotter_liveness_monitor.py"
TEST = "tests/test_snapshotter_liveness_monitor.py"


def digest_to_file_hash(s: str) -> str:
    """M1 — implement Tripwire B the way the brief literally wrote it: hash the .gz FILE."""
    return s.replace(
        '    with gzip.open(path, "rb") as fh:\n'
        '        for chunk in iter(lambda: fh.read(1024 * 1024), b""):\n'
        '            h.update(chunk)\n',
        '    with path.open("rb") as fh:\n'
        '        for chunk in iter(lambda: fh.read(1024 * 1024), b""):\n'
        '            h.update(chunk)\n')


def heartbeat_blind(s: str) -> str:
    """M2 — drop the HOST_DOWN mitigation: any stale archive is a loud alarm."""
    return s.replace(
        '    if not covered:\n'
        '        return Finding("A/liveness", "HOST_DOWN", INFO,',
        '    if False:\n'
        '        return Finding("A/liveness", "HOST_DOWN", INFO,')


def no_probe(s: str) -> str:
    """M3 — remove the readability probe, leaving stat()-only checking."""
    return s.replace("        probe_readable(prev_p)\n        probe_readable(new_p)\n",
                     "        pass\n")


def no_row_floor(s: str) -> str:
    """M4 — let a partial write through."""
    return s.replace("    if newest_rows < floor:", "    if False:")


def unknown_is_ok(s: str) -> str:
    """M5 — encode 'could not tell' as 'healthy', the exact failure this replaces."""
    return s.replace('        return "UNKNOWN", 2', '        return "OK", 0')


def writable_db(s: str) -> str:
    """M6 — open the precious archive read-write."""
    return s.replace('sqlite3.connect(f"file:{db}?mode=ro", uri=True)',
                     'sqlite3.connect(f"file:{db}", uri=True)')


def undeliverable_is_quiet(s: str) -> str:
    """M7 — an alarm that could not be delivered downgrades to a quiet morning."""
    return s.replace(
        '            delivery = f"UNDELIVERABLE — email unconfigured '
        '(missing {\', \'.join(cfg.missing())})"',
        '            delivery = "skipped"; status, code = "OK", 0')


def one_day_hair_trigger(s: str) -> str:
    """M8 — tighten the ratified threshold so every overnight shutdown fires."""
    return s.replace("    if staleness <= threshold_days:", "    if staleness <= 0:")


def crashes_on_narrow_codepage(s: str) -> str:
    """M9 - drop the unattended-console hardening; the monitor dies printing its own verdict."""
    return s.replace('            _stream.reconfigure(errors="replace")', "            pass")


def gap_blind(s: str) -> str:
    """M10 — restore the original blind spot: interior holes never reported. This is the exact
    state the monitor shipped in on 2026-08-28, under which 2026-08-12 and 2026-08-26 sat
    undetected in the live archive behind three green tripwires."""
    return s.replace("    if not missing:", "    if True:")


def stall_learns_itself(s: str) -> str:
    """M11 — let stalled days into their own baseline. Measured 2026-09-29: a sustained stall
    then drags the median down and the tripwire goes quiet after day 5 of 10."""
    return s.replace('        if span == 1 and not rec["stall"]:', "        if span == 1:")


def content_blind(s: str) -> str:
    """M12 — Tripwire D never fires: the exact state the monitor was in on 2026-09-26..28,
    when three frozen days sat behind four green tripwires."""
    return s.replace('"stall": changed < floor * med}', '"stall": False}')


MUTATIONS = [
    ("M1 Tripwire B hashes the .gz FILE (the brief's literal design)", digest_to_file_hash),
    ("M2 stale archive always alarms (no HOST_DOWN mitigation)", heartbeat_blind),
    ("M3 no readability probe on the backups", no_probe),
    ("M4 row floor never fires", no_row_floor),
    ("M5 UNKNOWN reported as OK / exit 0", unknown_is_ok),
    ("M6 archive opened read-write", writable_db),
    ("M7 undeliverable alarm downgraded to quiet", undeliverable_is_quiet),
    ("M8 threshold tightened to 0 days (fires every overnight shutdown)", one_day_hair_trigger),
    ("M9 no unattended-console hardening (dies printing its own verdict)", crashes_on_narrow_codepage),
    ("M10 interior gaps never reported (the original blind spot)", gap_blind),
    ("M11 stalled days feed their own baseline (a long stall goes quiet)", stall_learns_itself),
    ("M12 content stall never reported (the 2026-09-26..28 blind spot)", content_blind),
]


def run(label, mutate):
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "tests").mkdir()
        original = (SRC / MOD).read_text(encoding="utf-8")
        mutated = mutate(original)
        if mutated == original:
            print(f"\n{label}\n  HARNESS ERROR: mutation did not apply — pattern not found")
            return False
        (root / MOD).write_text(mutated, encoding="utf-8")
        shutil.copy(SRC / TEST, root / TEST)
        p = subprocess.run([sys.executable, TEST], cwd=root, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        failed = re.findall(r"^  - (.+)$", p.stdout, re.M)
        print(f"\n{label}\n  gate exit = {p.returncode}  ({len(failed)} check(s) flipped to FAIL)")
        for f in failed[:8]:
            print("    FAIL: " + f.encode("ascii", "replace").decode("ascii"))
        if len(failed) > 8:
            print(f"    ... and {len(failed) - 8} more")
        return p.returncode == 1 and bool(failed)


def main():
    for _stream in (sys.stdout, sys.stderr):        # same unattended-console lesson as M9
        try:
            _stream.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass
    print("MUTATION HARNESS — every mutation below MUST make the gate fail.")
    print("A mutation the gate sleeps through is a check with no teeth.\n" + "=" * 78)
    results = [(label, run(label, fn)) for label, fn in MUTATIONS]
    print("\n" + "=" * 78)
    toothless = [l for l, ok in results if not ok]
    for label, ok in results:
        print(f"  [{'CAUGHT' if ok else 'MISSED'}] {label}")
    if toothless:
        print(f"\nHARNESS RESULT: FAIL — {len(toothless)} mutation(s) went undetected")
        return 1
    print(f"\nHARNESS RESULT: PASS — all {len(results)} mutations caught")
    return 0


if __name__ == "__main__":
    sys.exit(main())
