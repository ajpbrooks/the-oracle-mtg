"""
tests/test_run_audit_freshness.py — §5.3 run-audit FRESHNESS teeth test for
                                    validate_acceptance.py (Phase 10c §5.3 / D10c-6 residual).

Verifies the run_audit_freshness check has teeth — it must distinguish a log that
records the gated run from one that merely contains the right timestamp substring:

  - MATCH    log carries the gated run's (ts, in, out)              -> OVERALL PASS
  - STALE    entry has the RIGHT ts but WRONG usage                 -> OVERALL FAIL
             (this is exactly the case the retired 'contains:ts' check passed)
  - MISSING  log records only a different run; gated run is absent  -> OVERALL FAIL

This is the §5.3 analogue of the 10b-A "teeth confirmed" check: if the stale/missing
logs did NOT fail, the freshness check would be cosmetic — back to presence, not
freshness. The correlation key (generated_at + _usage) is derived from the gated
output, so no hardcoded timestamp lives in the manifest.

Usage:
    python tests/test_run_audit_freshness.py
Exit code: 0 = PASS (match passes AND both stale/missing fail by name), 1 = FAIL.
"""

import subprocess
import sys
from pathlib import Path

MATCH_MANIFEST = Path("tests/fixtures/freshness_match_manifest.json")
STALE_MANIFEST = Path("tests/fixtures/freshness_stale_manifest.json")
MISSING_MANIFEST = Path("tests/fixtures/freshness_missing_manifest.json")

MATCH_LINE = "log records the gated run"
FAIL_LINE = "no log entry records the gated run"


def run_checker(manifest):
    cmd = [sys.executable, "-m", "profiler.validate_acceptance", "--manifest", str(manifest)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    print("\nRUN-AUDIT FRESHNESS TEETH TEST — Phase 10c §5.3")
    print("Verifies: matching log -> PASS; stale (right ts/wrong usage) -> FAIL; "
          "missing run -> FAIL\n")

    for m in (MATCH_MANIFEST, STALE_MANIFEST, MISSING_MANIFEST):
        if not m.exists():
            print(f"ERROR: fixture manifest not found: {m} (run from repo root)")
            return 1

    ok = True

    # 1. Matching log -> PASS
    rc, out = run_checker(MATCH_MANIFEST)
    print("=" * 60)
    print("  Matching log (expect OVERALL PASS, exit 0)")
    print("=" * 60)
    print(out)
    if rc != 0:
        print(f"  [FAIL] matching log returned exit {rc}, expected 0")
        ok = False
    elif MATCH_LINE not in out:
        print(f"  [FAIL] matching run did not report '{MATCH_LINE}'")
        ok = False
    else:
        print("  [OK] matching log passed and reported the gated run")

    # 2. Stale log (right ts, wrong usage) -> FAIL.
    #    This is the case a naive 'contains:<ts>' check would have passed.
    rc, out = run_checker(STALE_MANIFEST)
    print("\n" + "=" * 60)
    print("  Stale log: right ts, WRONG usage (expect OVERALL FAIL, exit 1)")
    print("=" * 60)
    print(out)
    if rc == 0:
        print("  [FAIL] stale log returned exit 0, expected non-zero")
        ok = False
    elif FAIL_LINE not in out:
        print(f"  [FAIL] stale run did not surface '{FAIL_LINE}'")
        ok = False
    else:
        print("  [OK] stale log failed — usage mismatch caught (presence-only check defeated)")

    # 3. Missing run (log records a different run only) -> FAIL
    rc, out = run_checker(MISSING_MANIFEST)
    print("\n" + "=" * 60)
    print("  Missing run: gated run absent from log (expect OVERALL FAIL, exit 1)")
    print("=" * 60)
    print(out)
    if rc == 0:
        print("  [FAIL] missing-run log returned exit 0, expected non-zero")
        ok = False
    elif FAIL_LINE not in out:
        print(f"  [FAIL] missing-run did not surface '{FAIL_LINE}'")
        ok = False
    else:
        print("  [OK] missing-run log failed — swapped/old log caught")

    print("\n" + "=" * 60)
    print(f"RUN-AUDIT FRESHNESS TEETH TEST: {'PASS' if ok else 'FAIL'}")
    print("=" * 60 + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
