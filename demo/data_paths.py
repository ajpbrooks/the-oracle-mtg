"""Locate the data files the demo reads (read-only).

`oracle_cards.json` (176 MB) and `default-cards.json` (547 MB) are git-ignored
(".gitignore": large Scryfall bulk, regenerable via refresh_data.py). They live
ONLY in the main checkout, never in a fresh worktree. `stage2_anchor_pools.json`
IS tracked, so the 6 SOS presets are present everywhere.

Resolution order for any data file (first hit wins):
  1. $ORACLE_DEMO_DATA_DIR  — explicit override (a dir holding the file)
  2. the repo root          — Path(__file__).parent.parent; correct once this
                              demo is merged and run from the main checkout
  3. the git common-dir parent — `git rev-parse --git-common-dir` -> ".../.git",
                              whose parent is the main checkout. Lets the demo run
                              FROM a worktree against the main checkout's bulk data
                              with no multi-hundred-MB copy.

Pure filesystem + one read-only `git rev-parse`. No network.
"""

from __future__ import annotations

import os
import subprocess
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


@lru_cache(maxsize=1)
def _git_common_parent() -> Path | None:
    """The main checkout's root (parent of the common .git), or None if unavailable."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=10,
        )
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip()).parent
    except Exception:  # noqa: BLE001 — best-effort fallback; never fatal here
        pass
    return None


def _candidate_roots() -> list[Path]:
    roots: list[Path] = []
    env = os.environ.get("ORACLE_DEMO_DATA_DIR")
    if env:
        roots.append(Path(env))
    roots.append(REPO_ROOT)
    gp = _git_common_parent()
    if gp is not None and gp != REPO_ROOT:
        roots.append(gp)
    return roots


def find_data_file(filename: str) -> Path:
    """Return the first existing `filename` across the candidate roots, or raise
    FileNotFoundError listing where it looked (so the failure is actionable)."""
    tried: list[str] = []
    for root in _candidate_roots():
        p = root / filename
        tried.append(str(p))
        if p.exists():
            return p
    raise FileNotFoundError(
        f"{filename} not found. Looked in: {tried}. "
        f"If it is the git-ignored Scryfall bulk (regenerable via refresh_data.py), "
        f"run the demo from a checkout that has it, or set ORACLE_DEMO_DATA_DIR to "
        f"the directory containing it."
    )
