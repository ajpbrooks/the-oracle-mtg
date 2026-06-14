"""
The Oracle — Data Refresh CLI

Thin CLI wrapper around data_manager.py.  All orchestration logic lives
there so the same code can be called from the Streamlit UI.

Usage:
    python refresh_data.py                    # full refresh (download + sweep + graphs)
    python refresh_data.py --check            # check if Scryfall has newer data, then exit
    python refresh_data.py --skip-download    # re-sweep + rebuild without new download
    python refresh_data.py --download-only    # fetch fresh oracle + default bulks, skip sweep/graphs
    python refresh_data.py --engine Landfall  # full refresh for one engine only
    python refresh_data.py --engine Landfall --engine "+1/+1 Counters"  # multiple engines

Scryfall's oracle_cards (~176 MB) and default_cards (~547 MB) bulk files are
regenerated daily; a download fetches BOTH to the repo root (oracle_cards.json
and default-cards.json).
The --check flag is useful in scheduled tasks: exit code 0 = up to date,
exit code 2 = update available (pipe into a conditional refresh).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Windows console UTF-8
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure we run from the project directory
import os
os.chdir(Path(__file__).parent)

from data_manager import (
    STALE_DAYS,
    check_freshness,
    download_bulk,
    full_refresh,
    get_local_meta,
    local_data_age_days,
    rebuild_graphs,
    run_sweeps,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fmt_ts(ts: str | None) -> str:
    """Format an ISO timestamp for human display."""
    if not ts:
        return "unknown"
    try:
        from datetime import datetime, timezone
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return ts[:19]


def cmd_check() -> int:
    """
    Check Scryfall freshness and print a summary.
    Exit code: 0 = up to date, 1 = error, 2 = update available.
    """
    print("Checking data freshness...")
    status = check_freshness()

    if status["error"]:
        print(f"  ERROR: {status['error']}")
        return 1

    age  = status["days_since_refresh"]
    age_str = f"{age}d ago" if age is not None else "never"

    print(f"  Local data:    {_fmt_ts(status['local_updated_at'])} ({age_str})")
    print(f"  Scryfall:      {_fmt_ts(status['scryfall_updated_at'])}")
    print(f"  Size:          {status['size_mb']:.0f} MB")

    if status["update_available"]:
        print("  ⚠  Update available — run without --check to refresh")
        return 2
    else:
        print("  ✓  Local data is current")
        if status["is_stale"]:
            print(f"  (Note: data is >{STALE_DAYS} days old — consider refreshing)")
        return 0


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Refresh The Oracle's card data from Scryfall",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--check", action="store_true",
        help="Check freshness only; exit 0=current, 2=update available",
    )
    parser.add_argument(
        "--skip-download", action="store_true",
        help="Skip download; re-sweep and rebuild graphs from existing data",
    )
    parser.add_argument(
        "--download-only", action="store_true",
        help="Download oracle + default bulks only; do not sweep or rebuild graphs",
    )
    parser.add_argument(
        "--engine", action="append", dest="engines", default=None,
        metavar="ENGINE_NAME",
        help="Limit sweep/graph build to this engine (repeatable). "
             "Omit for all 9 engines.",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="With --check: run full refresh even if data appears current",
    )
    args = parser.parse_args()

    # -- Check only --
    if args.check and not args.force:
        sys.exit(cmd_check())

    # -- Show current state before starting --
    age = local_data_age_days()
    meta = get_local_meta()
    print("=" * 60)
    print("The Oracle — Data Refresh")
    print("=" * 60)
    if meta.get("last_refresh_utc"):
        print(f"  Last refresh:  {_fmt_ts(meta['last_refresh_utc'])}")
        print(f"  Data age:      {age}d")
        print(f"  Cards:         {meta.get('card_count', 'unknown'):,}"
              if meta.get("card_count") else "  Cards:         unknown")
    else:
        print("  No local metadata found — this may be a first run.")
    print()

    # -- Download only --
    if args.download_only:
        download_bulk()
        return

    # -- Full refresh --
    summary = full_refresh(
        skip_download=args.skip_download,
        engine_names=args.engines,    # None = all engines
    )

    if summary["errors"]:
        print(f"\nCompleted with {len(summary['errors'])} error(s).")
        sys.exit(1)


if __name__ == "__main__":
    main()
