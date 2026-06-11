"""
tests/test_a3_extreme_flags.py — A3 reframe teeth test for validate_acceptance.py
                                 (Phase 10b-B §4d / validator gate §5.4).

Verifies the reframed A3 criterion's extreme-flag check (deck_flag_check) has teeth:
  - a STRUCTURALLY SANE deck  -> OVERALL PASS (no extreme-flag tripped)
  - a DELIBERATELY-BROKEN deck (0-removal) -> OVERALL FAIL, and the failure names the
    `removal` flag (i.e. the deck is surfaced as a fragile build, not silently passed).

This is the falsifiable backstop for the directional-priors reframe: if the broken deck
did NOT fail, the A3 check would be cosmetic. Thresholds are owned by
profiler/structural_flags.py (single source of truth); this test only checks wiring.

Usage:
    python tests/test_a3_extreme_flags.py
Exit code: 0 = PASS (clean passes AND broken fails with the removal flag), 1 = FAIL.
"""

import subprocess
import sys
from pathlib import Path

CLEAN_MANIFEST = Path("tests/fixtures/a3_flags_clean_manifest.json")
BROKEN_MANIFEST = Path("tests/fixtures/a3_flags_broken_manifest.json")


def run_checker(manifest):
    cmd = [sys.executable, "-m", "profiler.validate_acceptance", "--manifest", str(manifest)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    print("\nA3 EXTREME-FLAG TEETH TEST — Phase 10b-B §5.4")
    print("Verifies: clean deck -> PASS; 0-removal deck -> FAIL naming the removal flag\n")

    for m in (CLEAN_MANIFEST, BROKEN_MANIFEST):
        if not m.exists():
            print(f"ERROR: fixture manifest not found: {m} (run from repo root)")
            return 1

    ok = True

    # 1. Clean deck -> PASS
    rc, out = run_checker(CLEAN_MANIFEST)
    print("=" * 60)
    print("  Clean deck (expect OVERALL PASS, exit 0)")
    print("=" * 60)
    print(out)
    if rc != 0:
        print(f"  [FAIL] clean deck returned exit {rc}, expected 0")
        ok = False
    elif "no extreme-flag tripped" not in out:
        print("  [FAIL] clean run did not report 'no extreme-flag tripped'")
        ok = False
    else:
        print("  [OK] clean deck passed with no extreme-flag")

    # 2. Broken (0-removal) deck -> FAIL naming the removal flag
    rc, out = run_checker(BROKEN_MANIFEST)
    print("\n" + "=" * 60)
    print("  Broken 0-removal deck (expect OVERALL FAIL, exit 1)")
    print("=" * 60)
    print(out)
    if rc == 0:
        print(f"  [FAIL] broken deck returned exit 0, expected non-zero")
        ok = False
    elif "EXTREME-FLAG" not in out or "removal" not in out:
        print("  [FAIL] broken run did not surface the removal extreme-flag")
        ok = False
    else:
        print("  [OK] broken deck failed and named the removal flag")

    print("\n" + "=" * 60)
    print(f"A3 EXTREME-FLAG TEETH TEST: {'PASS' if ok else 'FAIL'}")
    print("=" * 60 + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
