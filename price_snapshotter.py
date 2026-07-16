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
Missing / None / unparseable prices are stored as SQL NULL — "no market data on this
date" — never a stand-in number. In a price *history* archive "no data" and "a real low
price" are different facts and must stay distinguishable: substitute any number for
"unknown" and a card that later prints real data at $0.25 looks like it MOVED, which is
precisely the signal the PPR/revival forward test reads. Here, absence is data.

A card genuinely worth $0.50 is fine and common — the rule is "never fabricate a price",
not "distrust some particular value". tests/test_price_snapshotter.py pins both halves.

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

`--limit` therefore REFUSES to write to any db that already holds history — the live
archive included (see `_partial_write_refusal`). A truncated parse is a PARTIAL
snapshot, and because writes are INSERT OR REPLACE keyed on (snapshot_date, oracle_id)
they refresh only the oracle_ids in the current run — a row merge, not a snapshot
replace. A same-date partial run would leave the rest of the day's rows orphaned at
stale values with mixed provenance inside one snapshot_date, and under `default_cards`
would store a truncated min-aggregate as if it were complete. Corrupt, and
indistinguishable from a good snapshot after the fact. Smoke-test against a fresh
throwaway `--db` instead.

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
    python price_snapshotter.py --limit 500 --db smoke.sqlite   # smoke test (PARTIAL; throwaway db required)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import sqlite3
import sys
import tempfile
import time
import traceback
from pathlib import Path

import requests

# Scryfall rejects default HTTP-library User-Agents with HTTP 400, so every call must
# identify the app. Imported rather than re-declared so there is ONE definition to
# update if Scryfall's requirements change — a silently divergent copy here would mean
# the daily job starts 400ing while the rest of the project keeps working.
# (data_manager is stdlib-only at module scope; the import costs ~0.02s.)
from data_manager import SCRYFALL_HEADERS

# --------------------------------------------------------------------------- #
# Constants — aligned with data_manager.py conventions
# --------------------------------------------------------------------------- #

DEFAULT_DB = Path("price_history.sqlite")
BULK_INDEX_URL = "https://api.scryfall.com/bulk-data"

# How long the --limit guard waits for a locked db before giving up and refusing.
# Short on purpose: the guard only runs for --limit (never the daily job), and a lock
# means a snapshot may be committing right now — refusing is the point, not a fallback.
LOCK_TIMEOUT_S = 2.0

# How long the real run waits for a locked archive before giving up. Long on purpose,
# and deliberately the opposite trade-off to LOCK_TIMEOUT_S above: this is the once-a-day
# job, the lock it hits is transient (a --stats run, a backup, a file copy), and a
# skipped day can never be recovered. Waiting half a minute is free; missing a day isn't.
CONNECT_TIMEOUT_S = 30.0

VALID_BULK_TYPES = ("oracle_cards", "default_cards")


# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #

def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


# --------------------------------------------------------------------------- #
# SQLite
# --------------------------------------------------------------------------- #

def init_db(db_path: Path, timeout: float | None = None) -> sqlite3.Connection:
    """Open (creating if needed) the price-history DB and ensure the schema exists.

    Waits out a transient lock rather than dying on SQLite's ~5s default: the caller is
    usually the unattended daily job, and a missed day is unrecoverable. Still raises
    sqlite3.OperationalError if the lock outlasts `timeout` — main() turns that into a
    logged, nonzero, retry-able miss rather than swallowing it into a fake success.

    `timeout=None` resolves CONNECT_TIMEOUT_S at call time, not as a default argument
    bound at import: otherwise the wait would freeze at definition while main()'s "it
    stayed locked for Ns" message read the live global, and the two could disagree.
    """
    conn = sqlite3.connect(str(db_path), timeout=CONNECT_TIMEOUT_S if timeout is None else timeout)
    # connect() is lazy — a lock surfaces on the first execute below, not above — so the
    # schema work is wrapped: failing out must not leave an open handle on the archive.
    try:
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
    except Exception:
        conn.close()
        raise
    return conn


def _to_price(raw) -> float | None:
    """Cast a Scryfall price (string or None) to float, preserving None as None.

    Deliberately does NOT substitute a stand-in number — see the module CORRECTNESS NOTE.
    """
    if raw is None:
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    # float() also accepts "inf"/"nan", which are not prices. NaN would land as NULL
    # anyway (SQLite coerces it), but inf would store as a real infinity and poison any
    # movement arithmetic downstream. Both mean "not a usable price" -> NULL.
    return val if math.isfinite(val) else None


def _is_default_archive(db: Path) -> bool:
    """True if `db` resolves to the live archive the daily job accumulates into.

    Resolved, not compared as strings: the Task Scheduler wrapper passes the archive as
    an absolute path, which must be recognised as the same file as the bare default.

    NOTE this is CWD-relative (DEFAULT_DB is a bare filename), so it is necessary but
    NOT sufficient to protect the archive: given `--db <absolute path to archive>` from
    another CWD, the bare default resolves against that CWD and this returns False.
    `_partial_write_refusal` therefore also checks the target's CONTENT, which is what
    makes the guard CWD-independent — a file's rows do not move when your shell does.
    """
    try:
        return db.resolve() == DEFAULT_DB.resolve()
    except OSError:  # unresolvable path can't be the live archive
        return False


def _partial_write_refusal(db: Path) -> str | None:
    """Reason to refuse a PARTIAL (`--limit`) write to `db`, or None if it is safe.

    Refuses on two independent grounds, because either alone has a hole: the path check
    is CWD-relative so it misses the archive when `--db` names it absolutely from another
    CWD, and the row check would wave through a still-empty archive on day one.

    Takes a path, not a connection, so it can answer BEFORE `init_db` — a refusal should
    leave nothing behind, not create an empty db on its way to saying no.
    """
    if _is_default_archive(db):
        return f"--db is the live archive ({db})"
    if not db.exists():
        return None  # fresh scratch db: no history to merge into
    conn = None
    try:
        # The file exists, so connect does not create it, and a COUNT(*) does not write
        # to it (this archive is journal_mode=delete; no WAL sidecars are involved).
        conn = sqlite3.connect(str(db), timeout=LOCK_TIMEOUT_S)
        existing = conn.execute("SELECT COUNT(*) FROM price_history").fetchone()[0]
    except sqlite3.Error as e:
        # FAIL CLOSED. Anything else — locked (a snapshot may be committing right now),
        # corrupt page, permission denied, I/O error — means we could NOT rule out that
        # this db holds history, and "unknown" must not be read as "empty". The
        # asymmetry decides it: a wrong refusal costs a retry, a wrong allow silently
        # corrupts a non-regenerable archive into something this module's own docstring
        # says is indistinguishable from a good snapshot afterwards.
        #
        # These two are safe to wave through, for different reasons. "no such table"
        # means the schema read fine and our table simply is not there — not our
        # archive. "file is not a database" means SQLite cannot parse the file, so it
        # cannot write it either: if that somehow IS a damaged archive of ours, init_db
        # raises on the very next step and no partial write is reachable. Version drift
        # fails safe — any rewording stops matching and becomes a refusal.
        msg = str(e).lower()
        if "no such table" in msg or "file is not a database" in msg:
            return None
        return (f"--db could not be read to check for existing history ({e}); refusing "
                f"rather than risk merging a partial run into an archive")
    finally:
        if conn is not None:
            conn.close()
    if existing:
        # Not the default path, but it holds history all the same — merging a truncated
        # run into it is the same corruption, so refuse by content rather than by name.
        return (f"--db already holds {existing} snapshot row(s); a partial run would merge "
                f"into that history rather than replace it")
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

    log(f"Parsed {seen} cards with an oracle_id -> {len(agg)} unique oracle_ids")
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
    ap.add_argument("--limit", type=int, default=None,
                    help="Parse only the first N oracle_id-bearing cards (smoke test). Writes a "
                         "PARTIAL snapshot, so it requires a throwaway --db; refused against the live archive.")
    ap.add_argument("--keep-json", action="store_true", help="Keep the downloaded bulk file (debug)")
    ap.add_argument("--stats", action="store_true", help="Print archive coverage and exit (no download)")
    ap.add_argument("--export-csv", type=Path, default=None, help="Export snapshot to CSV and exit")
    args = ap.parse_args()

    # --- F3 guard: a PARTIAL run must never merge into an archive. ------------
    # Checked before init_db, so a refused run creates nothing. Gated on the write path
    # only: --limit is meaningless to the read-only aux modes below, and refusing those
    # would block harmless commands.
    is_write_run = not args.stats and args.export_csv is None
    if args.limit and is_write_run:
        refusal = _partial_write_refusal(args.db)
        if refusal:
            log(f"REFUSING: --limit writes a PARTIAL snapshot and {refusal}.")
            log("  Writes are INSERT OR REPLACE per (snapshot_date, oracle_id), so a truncated run")
            log("  refreshes only the cards it parsed and silently orphans the rest of the day at")
            log("  stale values — a corrupt snapshot that still looks complete.")
            log("  Smoke-test against a fresh throwaway db instead:  --limit N --db smoke.sqlite")
            return 2

    # --- Startup, inside handled error paths. ---------------------------------
    # Every db touch before the download lives here. A lock used to raise straight out
    # of main() as a bare traceback: the exit code was nonzero (Python does that for
    # any uncaught exception), but the log got a stack dump instead of a sentence, and
    # nothing said the day had been missed. Now a failure says so in one line, so the
    # log is readable by whoever finds it and the miss is retry-able rather than a
    # puzzle. Deliberately NOT swallowed into a success: a skipped day must stay visible.
    conn = None
    t_open = time.time()
    try:
        try:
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
        except sqlite3.Error as e:
            # "unavailable", not "could not open": this also covers a db error from the
            # aux modes and the same-date count, which are inside this try too.
            log(f"ERROR: archive unavailable at {args.db}: {e}")
            if "locked" in str(e).lower():
                # Report the wait we MEASURED, not CONNECT_TIMEOUT_S. SQLite's busy
                # handler overshoots the timeout (~1.3x), so printing the constant would
                # quietly understate the real wait in the one log a human reads later.
                log(f"  It stayed locked for {time.time() - t_open:.0f}s (timeout is "
                    f"{CONNECT_TIMEOUT_S:.0f}s). Something else is holding it —")
                log("  a --stats/--export-csv run, a backup, or a file copy.")
            if is_write_run:
                # Only a real run can miss a day. --stats/--export-csv write nothing, so
                # telling their user the snapshot was missed would be a plain untruth in
                # the one log anyone actually reads.
                log("  TODAY'S SNAPSHOT WAS NOT TAKEN. Re-run once it clears; the run is idempotent,")
                log("  so a same-day re-run is safe and will simply refresh the date.")
            return 1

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
    finally:
        # Release the archive on EVERY exit. Harmless when the process is about to end
        # anyway, but it means no run leaves a handle on the file another process may be
        # waiting for -- and it is what lets the gate drive main() in-process at all.
        # Only closes; the inner handlers above still own what each failure MEANS.
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        # Last resort for an unattended task: SystemExit/KeyboardInterrupt aren't
        # Exceptions, so a clean return still passes through untouched. Anything else
        # becomes one plain line, then the traceback — which is kept, not swallowed,
        # because for an unforeseen failure it is the only diagnostic, and a silent
        # exit 1 would just trade one puzzle for another.
        #
        # Says "did not complete", NOT "the snapshot was missed": this runs outside
        # main(), so it cannot know whether this was the daily run or a read-only
        # --stats/--export-csv (a bad --export-csv path reaches here). "Did not
        # complete" is true either way, and for a real run it says the same thing.
        log("FATAL: unhandled error — the run did not complete. Traceback follows.")
        traceback.print_exc()
        sys.exit(1)
