"""
tests/test_gitignore_guard.py — Gitignore guard teeth test for validate_acceptance.py

Verifies that when a required artifact exists in the working tree but is gitignored
and not committed, validate_acceptance.py returns FAIL with the 'git add -f' message.

This is §5 gate test (3) from phase_10b_A_validator_gate_integrity_brief.md.

Usage:
    python tests/test_gitignore_guard.py

Exit code: 0 = PASS (guard fired correctly), 1 = FAIL
"""

import json
import os
import subprocess
import sys
from pathlib import Path


FIXTURE_MANIFEST = Path("tests/fixtures/gitignore_guard_manifest.json")
GITIGNORED_ARTIFACT = Path("phase_10a_profiler_outputs/_gitignore_guard_test.json")
GITIGNORED_ARTIFACT_CONTENT = {"_test_marker": "gitignore_guard_test", "card_assignments": []}


def print_section(title, content):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")
    print(content)


def run_checker(extra_args=None):
    """Run validate_acceptance.py and return (returncode, stdout, stderr)."""
    cmd = [sys.executable, "-m", "profiler.validate_acceptance",
           "--manifest", str(FIXTURE_MANIFEST)]
    if extra_args:
        cmd += extra_args
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


def main():
    print("\nGITIGNORE GUARD TEST — Phase 10b-A §5 gate test (3)")
    print("Verifies: gitignored-and-untracked artifact triggers FAIL with 'git add -f'")

    if not FIXTURE_MANIFEST.exists():
        print(f"ERROR: fixture manifest not found: {FIXTURE_MANIFEST}")
        print("Run from the repo root.")
        sys.exit(1)

    # Ensure the artifact directory exists (gitignored, so safe to create content there)
    GITIGNORED_ARTIFACT.parent.mkdir(parents=True, exist_ok=True)

    # Phase 1: confirm artifact does NOT exist yet → should also FAIL (artifact missing + gitignore msg)
    GITIGNORED_ARTIFACT.unlink(missing_ok=True)
    rc, stdout, stderr = run_checker()
    print_section("Phase 1: Artifact ABSENT (missing from gitignored dir)", stdout + stderr)
    if rc == 0:
        print("FAIL: expected non-zero exit when artifact is absent -- got 0")
        sys.exit(1)
    print("  [OK] exit code non-zero (FAIL as expected when artifact absent)")

    # Phase 2: create artifact locally but do NOT git add it -> should FAIL with 'git add -f'
    with open(GITIGNORED_ARTIFACT, "w", encoding="utf-8") as fh:
        json.dump(GITIGNORED_ARTIFACT_CONTENT, fh)
    print(f"\n  Created local (untracked) artifact: {GITIGNORED_ARTIFACT}")

    rc, stdout, stderr = run_checker()
    print_section("Phase 2: Artifact EXISTS locally but gitignored-and-untracked", stdout + stderr)

    if rc == 0:
        print("FAIL: expected non-zero exit when artifact is gitignored-and-untracked -- got 0")
        GITIGNORED_ARTIFACT.unlink(missing_ok=True)
        sys.exit(1)
    print("  [OK] exit code non-zero (FAIL as expected)")

    if "git add -f" not in stdout and "git add -f" not in stderr:
        print("FAIL: 'git add -f' not found in checker output")
        print(f"  stdout: {stdout!r}")
        GITIGNORED_ARTIFACT.unlink(missing_ok=True)
        sys.exit(1)
    print("  [OK] 'git add -f' message present in output (gitignore guard fired correctly)")

    # Phase 3: clean up the temp artifact
    GITIGNORED_ARTIFACT.unlink(missing_ok=True)
    print(f"\n  Cleaned up: {GITIGNORED_ARTIFACT}")

    print("\n" + "=" * 60)
    print("GITIGNORE GUARD TEST: PASS")
    print("=" * 60 + "\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
