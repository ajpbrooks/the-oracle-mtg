"""
The Oracle — Data Freshness Manager

Central module for checking, downloading, and rebuilding Oracle data.
Imported by both refresh_data.py (CLI) and oracle_app.py (Streamlit UI).

Metadata is persisted in oracle_meta.json alongside the card data files.
The `log` parameter on every function accepts any callable so the same
code drives both terminal output (refresh_data.py) and Streamlit status
boxes (oracle_app.py).

Usage (CLI via refresh_data.py):
    python refresh_data.py              # full refresh
    python refresh_data.py --check      # just check if update available
    python refresh_data.py --skip-download   # sweep + graphs only

Usage (programmatic):
    from data_manager import check_freshness, full_refresh
    status = check_freshness()
    if status["update_available"]:
        full_refresh()
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------

ORACLE_PATH  = Path("oracle_cards.json")
DEFAULT_PATH = Path("default-cards.json")
META_FILE    = Path("oracle_meta.json")
BACKUP_DIR   = Path("backups")
BULK_TYPE         = "oracle_cards"    # Scryfall dedup bulk (one entry per oracle_id)
DEFAULT_BULK_TYPE = "default_cards"   # Scryfall all-prints bulk (one entry per print)

# Scryfall now rejects requests that send a default HTTP-library User-Agent with
# HTTP 400, so every Scryfall call must identify the app. See their API docs:
# https://scryfall.com/docs/api
SCRYFALL_HEADERS = {
    "User-Agent": "the-oracle-mtg/1.0 (https://github.com/ajpbrooks/the-oracle-mtg)",
    "Accept": "application/json",
}

# Days without a refresh before the UI flags data as stale
STALE_DAYS  = 7


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_dt(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------

def get_local_meta() -> dict:
    """
    Read oracle_meta.json.  Returns safe defaults if the file is missing or
    corrupt — never raises.
    """
    if META_FILE.exists():
        try:
            with open(META_FILE, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {
        "scryfall_updated_at":      None,  # timestamp from Scryfall at last download
        "last_refresh_utc":         None,  # when we last ran a full refresh
        "card_count":               None,
        "oracle_cards_mb":          None,
        "default_cards_mb":         None,
        "default_cards_count":      None,
        "default_cards_updated_at": None,
        "engines_swept":            [],
        "graphs_built":             [],
    }


def save_local_meta(meta: dict) -> None:
    with open(META_FILE, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)


def local_data_age_days() -> int | None:
    """
    Days since last successful refresh.
    Falls back to oracle_cards.json mtime if metadata not yet written.
    """
    meta = get_local_meta()
    dt   = _parse_dt(meta.get("last_refresh_utc"))
    if dt is None:
        # Fallback: file modification time
        if ORACLE_PATH.exists():
            mtime = datetime.fromtimestamp(
                ORACLE_PATH.stat().st_mtime, tz=timezone.utc
            )
            return (datetime.now(timezone.utc) - mtime).days
        return None
    return (datetime.now(timezone.utc) - dt).days


# ---------------------------------------------------------------------------
# Scryfall freshness check
# ---------------------------------------------------------------------------

def get_scryfall_bulk_info() -> dict:
    """
    Hit https://api.scryfall.com/bulk-data and return metadata for the
    oracle_cards bulk file.  Raises on network or HTTP error.
    """
    import requests
    resp = requests.get(
        "https://api.scryfall.com/bulk-data", timeout=15, headers=SCRYFALL_HEADERS
    )
    resp.raise_for_status()
    entry = next(
        e for e in resp.json()["data"] if e["type"] == BULK_TYPE
    )
    return {
        "updated_at":    entry["updated_at"],
        "download_uri":  entry["download_uri"],
        "size_mb":       round(entry.get("size", 0) / 1e6, 1),
        "name":          entry.get("name", "Oracle Cards"),
    }


def check_freshness() -> dict:
    """
    Compare our local snapshot against Scryfall's current oracle_cards file.

    Returns:
        scryfall_updated_at  str | None   ISO timestamp from Scryfall
        local_updated_at     str | None   timestamp we downloaded at
        update_available     bool | None  True = Scryfall is newer
                                          None = couldn't reach Scryfall
        days_since_refresh   int | None
        is_stale             bool         True if age > STALE_DAYS
        size_mb              float | None
        download_uri         str | None
        error                str | None   set if API call failed
    """
    meta = get_local_meta()
    age  = local_data_age_days()

    try:
        scryfall = get_scryfall_bulk_info()
    except Exception as exc:
        return {
            "scryfall_updated_at": None,
            "local_updated_at":    meta.get("scryfall_updated_at"),
            "update_available":    None,
            "days_since_refresh":  age,
            "is_stale":            age is not None and age > STALE_DAYS,
            "size_mb":             None,
            "download_uri":        None,
            "error":               str(exc),
        }

    local_ts = meta.get("scryfall_updated_at")
    update_available = True  # default: assume update needed if no local stamp
    if local_ts:
        scryfall_dt = _parse_dt(scryfall["updated_at"])
        local_dt    = _parse_dt(local_ts)
        if scryfall_dt and local_dt:
            update_available = scryfall_dt > local_dt

    return {
        "scryfall_updated_at": scryfall["updated_at"],
        "local_updated_at":    local_ts,
        "update_available":    update_available,
        "days_since_refresh":  age,
        "is_stale":            age is not None and age > STALE_DAYS,
        "size_mb":             scryfall["size_mb"],
        "download_uri":        scryfall["download_uri"],
        "error":               None,
    }


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------

def _fetch_bulk_index(log=print) -> list[dict]:
    """Fetch Scryfall's bulk-data index (the 'data' list), with a proper UA."""
    import requests
    log("Fetching Scryfall bulk-data index...")
    resp = requests.get(
        "https://api.scryfall.com/bulk-data", timeout=30, headers=SCRYFALL_HEADERS
    )
    resp.raise_for_status()
    return resp.json()["data"]


def _download_one_bulk(index: list[dict], bulk_type: str, dest: Path, log=print) -> dict:
    """
    Download a single Scryfall bulk file (selected by type) to dest.

    Backs up any existing dest, streams the download with a proper User-Agent,
    and validates the card count. Returns {updated_at, size_mb, count}.
    """
    import requests
    entry = next(e for e in index if e["type"] == bulk_type)

    if dest.exists():
        BACKUP_DIR.mkdir(exist_ok=True)
        ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = BACKUP_DIR / f"{dest.stem}_{ts}.json"
        shutil.copy2(dest, backup)
        log(f"Backed up existing {dest.name} → backups/{backup.name}")

    updated_at = entry["updated_at"]
    size_mb    = entry.get("size", 0) / 1e6
    log(f"Downloading {bulk_type}: {size_mb:.0f} MB  "
        f"(Scryfall updated {updated_at[:10]})...")

    t0 = time.time()
    r  = requests.get(
        entry["download_uri"], stream=True, timeout=300, headers=SCRYFALL_HEADERS
    )
    r.raise_for_status()

    downloaded = 0
    with open(dest, "wb") as f:
        for chunk in r.iter_content(chunk_size=65_536):
            f.write(chunk)
            downloaded += len(chunk)
            # Progress tick every 20 MB
            if downloaded % (20 * 1024 * 1024) < 65_536:
                log(f"  {downloaded / 1e6:.0f} / {size_mb:.0f} MB...")

    elapsed  = time.time() - t0
    final_mb = dest.stat().st_size / 1e6
    log(f"Download complete: {dest.name} {final_mb:.0f} MB in {elapsed:.1f}s")

    # Validate the file parses and count its entries
    with open(dest, encoding="utf-8") as f:
        data = json.load(f)
    count = len(data)
    log(f"Validated: {count:,} cards in {dest.name}")

    return {"updated_at": updated_at, "size_mb": round(final_mb, 1), "count": count}


def download_bulk(log=print) -> None:
    """
    Download Scryfall bulk data to the repo root.

    Fetches BOTH bulks in one pass:
      - oracle_cards  → oracle_cards.json   (dedup bulk; the Stage 1 / profiler
                        loaders read this — one entry per oracle_id)
      - default_cards → default-cards.json  (all-prints bulk; the Marvel
                        multi-code pool loader reads this — one entry per print)

    Backs up existing files, streams each download, validates card counts, and
    updates oracle_meta.json. oracle_cards stays the freshness anchor;
    default_cards size/count/timestamp are recorded alongside it.
    """
    index = _fetch_bulk_index(log=log)

    oracle  = _download_one_bulk(index, BULK_TYPE,         ORACLE_PATH,  log=log)
    default = _download_one_bulk(index, DEFAULT_BULK_TYPE, DEFAULT_PATH, log=log)

    # Persist metadata (oracle_cards remains the freshness anchor)
    local_meta = get_local_meta()
    local_meta["scryfall_updated_at"]      = oracle["updated_at"]
    local_meta["last_refresh_utc"]         = _now_utc()
    local_meta["card_count"]               = oracle["count"]
    local_meta["oracle_cards_mb"]          = oracle["size_mb"]
    local_meta["default_cards_mb"]         = default["size_mb"]
    local_meta["default_cards_count"]      = default["count"]
    local_meta["default_cards_updated_at"] = default["updated_at"]
    save_local_meta(local_meta)
    log(f"Metadata saved → {META_FILE}")


# ---------------------------------------------------------------------------
# Sweep all engines
# ---------------------------------------------------------------------------

def run_sweeps(
    engine_names: list[str] | None = None,
    log=print,
) -> list[str]:
    """
    Re-run the regex sweep for all engines (or a named subset).
    Loads oracle_cards.json once, then classifies against each engine.
    Returns the list of engine names successfully swept.
    """
    import sweep_engine as _se
    from role_taxonomy import ALL_ENGINES

    if not ORACLE_PATH.exists():
        raise FileNotFoundError(
            f"{ORACLE_PATH} not found. Run download_bulk() first."
        )

    log("Loading oracle_cards.json...")
    t0 = time.time()
    with open(ORACLE_PATH, encoding="utf-8") as f:
        all_cards = json.load(f)
    playable = [c for c in all_cards if _se.is_playable(c)]
    log(f"Loaded {len(playable):,} playable cards in {time.time()-t0:.1f}s")

    targets = {
        name: eng
        for name, eng in ALL_ENGINES.items()
        if engine_names is None or name in engine_names
    }

    swept: list[str] = []
    for eng_name, engine in targets.items():
        log(f"Sweeping: {eng_name}...")
        t1 = time.time()

        # Back up existing sweep CSV
        slug      = _se.engine_slug(engine)
        old_sweep = Path(f"{slug}_sweep.csv")
        if old_sweep.exists():
            BACKUP_DIR.mkdir(exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            shutil.copy2(old_sweep, BACKUP_DIR / f"{slug}_sweep_{ts}.csv")

        # Suppress sweep's internal print chatter; caller gets our log messages
        _buf = io.StringIO()
        with contextlib.redirect_stdout(_buf):
            _se.sweep_engine(engine, playable)

        log(f"  ✓ {eng_name} swept in {time.time()-t1:.1f}s")
        swept.append(eng_name)

    # Persist which engines were swept
    local_meta = get_local_meta()
    local_meta["engines_swept"]    = swept
    local_meta["last_refresh_utc"] = _now_utc()
    save_local_meta(local_meta)

    return swept


# ---------------------------------------------------------------------------
# Rebuild synergy graphs
# ---------------------------------------------------------------------------

def rebuild_graphs(
    engine_names: list[str] | None = None,
    log=print,
) -> list[str]:
    """
    Rebuild the NetworkX synergy graphs for all engines (or a named subset).
    Skips any engine whose sweep CSV is missing.
    Returns the list of engine names whose graphs were successfully rebuilt.
    """
    from synergy_graph import cmd_build, graph_path_for, sweep_path_for
    from role_taxonomy import ALL_ENGINES

    targets = {
        name: eng
        for name, eng in ALL_ENGINES.items()
        if engine_names is None or name in engine_names
    }

    built: list[str] = []
    for eng_name, engine in targets.items():
        sweep = sweep_path_for(engine)
        if not sweep.exists():
            log(f"Skipping {eng_name}: no sweep CSV found")
            continue

        log(f"Building graph: {eng_name}...")
        t1 = time.time()

        # Back up existing graph
        old_graph = graph_path_for(engine)
        if old_graph.exists():
            BACKUP_DIR.mkdir(exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            shutil.copy2(old_graph, BACKUP_DIR / f"{old_graph.stem}_{ts}.pkl")

        # Suppress graph builder's print output
        _buf = io.StringIO()
        with contextlib.redirect_stdout(_buf):
            cmd_build(engine)

        log(f"  ✓ {eng_name} graph built in {time.time()-t1:.1f}s")
        built.append(eng_name)

    # Persist which graphs were built
    local_meta = get_local_meta()
    local_meta["graphs_built"]     = built
    local_meta["last_refresh_utc"] = _now_utc()
    save_local_meta(local_meta)

    return built


# ---------------------------------------------------------------------------
# Full refresh orchestration
# ---------------------------------------------------------------------------

def full_refresh(
    skip_download:  bool = False,
    engine_names:   list[str] | None = None,
    log=print,
) -> dict:
    """
    Full pipeline: download → sweep all engines → rebuild all graphs.

    Args:
        skip_download:  True = re-sweep + rebuild without downloading new data
        engine_names:   Limit to a subset of engines (None = all 9)
        log:            Progress callback — any callable(str)

    Returns summary dict with keys:
        download     "ok" | "skipped" | None
        swept        list[str]  engine names swept
        built        list[str]  engine names with rebuilt graphs
        errors       list[str]  any error messages
        total_seconds int
    """
    t_total = time.time()
    summary: dict = {
        "download": None, "swept": [], "built": [], "errors": [],
    }

    # ---- Step 1: Download ----
    if not skip_download:
        log("=" * 58)
        log("STEP 1/3 — Download oracle_cards.json from Scryfall")
        log("=" * 58)
        try:
            download_bulk(log=log)
            summary["download"] = "ok"
        except Exception as exc:
            msg = f"Download failed: {exc}"
            log(f"ERROR: {msg}")
            summary["errors"].append(msg)
            return summary  # can't sweep without card data
    else:
        log("Download skipped (--skip-download)")
        summary["download"] = "skipped"

    # ---- Step 2: Sweeps ----
    log("")
    log("=" * 58)
    log("STEP 2/3 — Sweep all engines")
    log("=" * 58)
    try:
        swept = run_sweeps(engine_names=engine_names, log=log)
        summary["swept"] = swept
        log(f"Sweeps complete: {len(swept)}/9 engines")
    except Exception as exc:
        msg = f"Sweep failed: {exc}"
        log(f"ERROR: {msg}")
        summary["errors"].append(msg)
        # Continue to graphs — existing sweep CSVs may still work

    # ---- Step 3: Graphs ----
    log("")
    log("=" * 58)
    log("STEP 3/3 — Rebuild synergy graphs")
    log("=" * 58)
    try:
        built = rebuild_graphs(engine_names=engine_names, log=log)
        summary["built"] = built
        log(f"Graphs complete: {len(built)}/9 engines")
    except Exception as exc:
        msg = f"Graph build failed: {exc}"
        log(f"ERROR: {msg}")
        summary["errors"].append(msg)

    summary["total_seconds"] = round(time.time() - t_total)
    log("")
    log(f"{'=' * 58}")
    log(f"Refresh complete in {summary['total_seconds']}s")
    log(f"  Swept:  {len(summary['swept'])} engines")
    log(f"  Graphs: {len(summary['built'])} engines")
    if summary["errors"]:
        log(f"  Errors: {summary['errors']}")
    log(f"{'=' * 58}")

    return summary
