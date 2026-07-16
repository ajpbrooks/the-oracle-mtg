#!/usr/bin/env python3
"""
price_snapshotter.py — daily Scryfall price archiver for the PPR / revival-signal track.

WHY THIS EXISTS
---------------
Scryfall bulk carries only *current* prices; MTGJSON keeps only 90 days of history.
Neither lets you retrospect an arbitrary past set drop. The only way to get a clean,
owned price history is to start snapshotting NOW and let it accumulate. Running this
once per day builds the archive the `ppr_edge_validation_spec_2026-07-16.md` forward
test depends on. Every day skipped is a day of history you can never recover.

WHAT IT DOES
------------
1. Hits Scryfall's bulk-data index, resolves the timestamped `download_uri` for the
   chosen bulk type (default `oracle_cards` = one representative printing per oracle_id).
2. Streams the bulk file down, parses it.
3. Writes one row per oracle_id per snapshot date into a SQLite `price_history` table,
   idempotently (re-running on the same day overwrites, never duplicates).

CORRECTNESS NOTE (read before touching the price parse)
-------------------------------------------------------
The sealed pipeline uses `safe_price(..., fallback=0.5)` so a card always has *a* number.
That is WRONG for a price-history archive: storing 0.5 for "no market data" would make a
card that later gets real data at $0.25 look like it fell in price. Here, missing/None
prices are stored as SQL NULL, meaning "no data on this date" — never a fake number.

REPRESENTATIVE vs CHEAPEST PRINTING
-----------------------------------
`oracle_cards` (default) gives Scryfall's one representative printing price per oracle_id
— a clean, consistent daily series, which is what movement detection needs. If you later
want the true cheapest-to-acquire price, switch to `--bulk default_cards` (all printings),
which aggregates min(usd) across printings per oracle_id (heavier: the file is ~1GB).

DURABILITY WARNING
------------------
The SQLite DB is PRECIOUS and NON-REGENERABLE — it is the accumulating history itself.
It is .gitignored (a daily-growing binary does not belong in git). Back it up (cloud
folder / periodic `--export-csv`). Losing this file loses the history it took months to build.

SCHEDULING
----------
Run daily. Windows Task Scheduler:  python C:\\dev\\the-oracle-mtg\\price_snapshotter.py
cron:                                0 9 * * *  python /path/price_snapshotter.py

USAGE
-----
    python price_snapshotter.py                    # snapshot today (oracle_cards) into price_history.sqlite
    python price_snapshotter.py --bulk default_cards   # cheapest-printing prices (heavy)
    python price_snapshotter.py --stats            # show archive coverage, no download
    python price_snapshotter.py --export-csv out.csv --date 2026-07-16   # dump one snapshot for backup
    python price_snapshotter.py --limit 500        # parse only first 500 cards (smoke test)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

import requests

# --------------------------------------------------------------------------- #
# Constants — aligned with data_manager.py conventions
# --------------------------------------------------------------------------- #

DEFAULT_DB = Path("price_history.sqlite")
BULK_INDEX_URL = "https://api.scryfall.com/bulk-data"

# Scryfall rejects default HTTP-library User-Agents with HTTP 400, so identify the app.
# (Same header the rest of the project uses — see data_manager.SCRYFALL_HEADERS.)
SCRYFALL_HEADERS = {
    "User-Agent": "the-oracle-mtg/1.0 (https://github.com/ajpbrooks/the-oracle-mtg)",
    "Accept": "application/json",
}

VALID_BULK_TYPES = ("oracle_cards", "default_cards")


# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #

def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


# --------------------------------------------------------------------------- #
# SQLite
# --------------------------------------------------------------------------- #

def init_db(db_path: Path) -> sqlite3.Connection:
    """Open (creating if needed) the price-history DB and ensure the schema exists."""
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS price_history (
            snapshot_date        TEXT NOT NULL,   -- YYYY-MM-DD (UTC)
            oracle_id            TEXT NOT NULL,
            name                 TEXT,
            usd                  REAL,            -- non-foil; NULL = no market data that day
            usd_foil             REAL,
            usd_etched           REAL,
            set_code             TEXT,            -- representative printing's set
            scryfall_updated_at  TEXT,            -- provenance: Scryfall bulk timestamp
            PRIMARY KEY (snapshot_date, oracle_id)
        )
        """
    )
    # Index to make per-card time-series queries fast as the archive grows.
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_price_history_oracle ON price_history(oracle_id, snapshot_date)"
    )
    conn.commit()
    return conn


def _to_price(raw) -> float | None:
    """Cast a Scryfall price (string or None) to float, preserving None as None.

    Deliberately does NOT fall back to 0.5 — see the module CORRECTNESS NOTE.
    """
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- #
# Scryfall bulk fetch
# --------------------------------------------------------------------------- #

def resolve_bulk_entry(bulk_type: str) -> dict:
    """Return the bulk-data index entry (download_uri, updated_at, size) for a type."""
    resp = requests.get(BULK_INDEX_URL, headers=SCRYFALL_HEADERS, timeout=30)
    resp.raise_for_status()
    for entry in resp.json()["data"]:
        if entry["type"] == bulk_type:
            return entry
    raise RuntimeError(f"Bulk type {bulk_type!r} not found in Scryfall index")


def download_bulk(download_uri: str, dest: Path, retries: int = 2) -> None:
    """Stream the bulk file to `dest`, chunked so we never hold it all in memory."""
    for attempt in range(1, retries + 1):
        try:
            with requests.get(download_uri, headers=SCRYFALL_HEADERS, stream=True, timeout=120) as r:
                r.raise_for_status()
                total = 0
                with open(dest, "wb") as fh:
                    for chunk in r.iter_content(chunk_size=1 << 20):  # 1 MB
                        if chunk:
                            fh.write(chunk)
                            total += len(chunk)
            log(f"Downloaded {total / 1e6:.1f} MB -> {dest.name}")
            return
        except requests.RequestException as e:
            log(f"Download attempt {attempt}/{retries} failed: {e}")
            if attempt == retries:
                raise
            time.sleep(3 * attempt)


# --------------------------------------------------------------------------- #
# Parse + aggregate
# --------------------------------------------------------------------------- #

def rows_from_bulk(path: Path, bulk_type: str, limit: int | None = None) -> dict[str, dict]:
    """Parse the bulk JSON into {oracle_id: {name, usd, usd_foil, usd_etched, set_code}}.

    For `default_cards` (all printings), aggregate to the CHEAPEST non-foil usd per
    oracle_id (min over printings); foil/etched follow the chosen printing's row.
    """
    log(f"Parsing {path.name} ...")
    with open(path, "r", encoding="utf-8") as fh:
        cards = json.load(fh)  # oracle_cards ~170MB loads fine; default_cards is heavier

    agg: dict[str, dict] = {}
    seen = 0
    for card in cards:
        oid = card.get("oracle_id")
        if not oid:
            continue  # tokens / art-series / some special objects have no oracle_id
        prices = card.get("prices") or {}
        usd = _to_price(prices.get("usd"))
        row = {
            "name": card.get("name"),
            "usd": usd,
            "usd_foil": _to_price(prices.get("usd_foil")),
            "usd_etched": _to_price(prices.get("usd_etched")),
            "set_code": card.get("set"),
        }

        if bulk_type == "default_cards" and oid in agg:
            # Keep the cheapest non-foil printing; a None usd never beats a real number.
            prev = agg[oid]
            prev_usd = prev["usd"]
            if usd is not None and (prev_usd is None or usd < prev_usd):
                agg[oid] = row
            elif prev_usd is None and usd is None:
                pass  # both unknown; keep first
        else:
            agg[oid] = row

        seen += 1
        if limit and seen >= limit:
            break

    log(f"Parsed {seen} card objects -> {len(agg)} unique oracle_ids")
    return agg


# --------------------------------------------------------------------------- #
# Write snapshot
# --------------------------------------------------------------------------- #

def write_snapshot(
    conn: sqlite3.Connection,
    snapshot_date: str,
    rows: dict[str, dict],
    scryfall_updated_at: str | None,
) -> int:
    """INSERT OR REPLACE one row per oracle_id for this date. Returns rows written."""
    payload = [
        (
            snapshot_date,
            oid,
            r["name"],
            r["usd"],
            r["usd_foil"],
            r["usd_etched"],
            r["set_code"],
            scryfall_updated_at,
        )
        for oid, r in rows.items()
    ]
    with conn:  # transaction
        conn.executemany(
            """
            INSERT OR REPLACE INTO price_history
                (snapshot_date, oracle_id, name, usd, usd_foil, usd_etched, set_code, scryfall_updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            payload,
        )
    return len(payload)


# --------------------------------------------------------------------------- #
# Aux commands
# --------------------------------------------------------------------------- #

def print_stats(conn: sqlite3.Connection) -> None:
    """Show archive coverage so you can confirm the daily job is actually running."""
    cur = conn.execute(
        """
        SELECT snapshot_date,
               COUNT(*)                          AS rows,
               SUM(CASE WHEN usd IS NOT NULL THEN 1 ELSE 0 END) AS with_usd
        FROM price_history
        GROUP BY snapshot_date
        ORDER BY snapshot_date
        """
    )
    ranges = cur.fetchall()
    if not ranges:
        log("Archive is empty — no snapshots yet.")
        return
    log(f"Archive spans {ranges[0][0]} .. {ranges[-1][0]}  ({len(ranges)} snapshot days)")
    for date, rows, with_usd in ranges[-14:]:  # last two weeks
        log(f"  {date}: {rows:>7} rows, {with_usd:>7} with usd price")


def export_csv(conn: sqlite3.Connection, out: Path, snapshot_date: str | None) -> None:
    """Dump a snapshot (or the whole archive) to CSV for backup / portability."""
    if snapshot_date:
        cur = conn.execute(
            "SELECT * FROM price_history WHERE snapshot_date = ? ORDER BY name", (snapshot_date,)
        )
    else:
        cur = conn.execute("SELECT * FROM price_history ORDER BY snapshot_date, name")
    cols = [d[0] for d in cur.description]
    n = 0
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for row in cur:
            w.writerow(row)
            n += 1
    log(f"Exported {n} rows -> {out}")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def main() -> int:
    ap = argparse.ArgumentParser(description="Daily Scryfall price snapshotter (PPR/revival archive)")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB, help=f"SQLite path (default {DEFAULT_DB})")
    ap.add_argument("--bulk", choices=VALID_BULK_TYPES, default="oracle_cards",
                    help="oracle_cards = representative price (default); default_cards = cheapest printing (heavy)")
    ap.add_argument("--date", default=None, help="Snapshot date YYYY-MM-DD (default: today UTC)")
    ap.add_argument("--limit", type=int, default=None, help="Parse only first N card objects (smoke test)")
    ap.add_argument("--keep-json", action="store_true", help="Keep the downloaded bulk file (debug)")
    ap.add_argument("--stats", action="store_true", help="Print archive coverage and exit (no download)")
    ap.add_argument("--export-csv", type=Path, default=None, help="Export snapshot to CSV and exit")
    args = ap.parse_args()

    conn = init_db(args.db)

    # Aux modes: no network needed.
    if args.stats:
        print_stats(conn)
        return 0
    if args.export_csv is not None:
        export_csv(conn, args.export_csv, args.date)
        return 0

    snapshot_date = args.date or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    log(f"Snapshot date: {snapshot_date}  |  bulk: {args.bulk}  |  db: {args.db}")

    # Guard: if this date already has data, note it (INSERT OR REPLACE will refresh it).
    existing = conn.execute(
        "SELECT COUNT(*) FROM price_history WHERE snapshot_date = ?", (snapshot_date,)
    ).fetchone()[0]
    if existing:
        log(f"NOTE: {existing} rows already exist for {snapshot_date} — they will be refreshed (idempotent).")

    t0 = time.time()
    try:
        entry = resolve_bulk_entry(args.bulk)
    except Exception as e:
        log(f"ERROR resolving bulk index: {e}")
        return 1
    log(f"Scryfall {args.bulk} updated_at={entry.get('updated_at')} size={entry.get('size', 0)/1e6:.0f}MB")

    tmp_dir = Path(tempfile.gettempdir())
    tmp_json = tmp_dir / f"scryfall_{args.bulk}_{snapshot_date}.json"
    try:
        download_bulk(entry["download_uri"], tmp_json)
        rows = rows_from_bulk(tmp_json, args.bulk, limit=args.limit)
        written = write_snapshot(conn, snapshot_date, rows, entry.get("updated_at"))
        with_usd = sum(1 for r in rows.values() if r["usd"] is not None)
        log(f"WROTE {written} rows for {snapshot_date}  ({with_usd} with a usd price)  "
            f"in {time.time() - t0:.0f}s")
    except Exception as e:
        log(f"ERROR during snapshot: {e}")
        return 1
    finally:
        if tmp_json.exists() and not args.keep_json:
            try:
                os.remove(tmp_json)
            except OSError:
                pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
