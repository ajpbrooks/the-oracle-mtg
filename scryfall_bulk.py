"""
The Oracle — Scryfall bulk-data fetch layer (shared).

WHY THIS MODULE EXISTS
----------------------
Scryfall migrated its bulk-data index schema (observed 2026-08-06). Each entry
in https://api.scryfall.com/bulk-data now exposes:

    jsonl_download_uri  -> a gzipped JSON-Lines file (.jsonl.gz)   [was: download_uri -> plain .json array]
    compressed_size     -> bytes of the .jsonl.gz                  [was: size -> bytes of the .json]

The old `download_uri` / `size` keys are GONE. Any code doing `entry["download_uri"]`
now raises KeyError. This broke two consumers at once:

  * data_manager.download_bulk / refresh_data  (loud KeyError on --check)
  * price_snapshotter  (silent: the daily scheduled job started failing ~2026-07-28,
    freezing price_history.sqlite)

CONTRACT DECISION (ratified 2026-08-06 scope note §2)
-----------------------------------------------------
Preserve the on-disk *array* contract. Every downstream reader (stage1 loader,
profiler, sweep_engine, price_snapshotter.rows_from_bulk, data_manager sweeps)
consumes `oracle_cards.json` / `default-cards.json` as a JSON *array*. So the fix
lives entirely in this fetch layer: resolve the new key, download the .jsonl.gz,
and MATERIALIZE the same JSON array on disk. Readers are untouched.

Materialization streams the JSONL line-by-line and writes each record VERBATIM
between `[` and `]` (no parse + re-serialize), so memory stays flat regardless of
payload size — default_cards is ~547 MB decompressed — and the array is
content-identical to the legacy download_uri file.
"""
from __future__ import annotations

import gzip
import os
import time
from pathlib import Path

import requests

BULK_INDEX_URL = "https://api.scryfall.com/bulk-data"

# gzip magic number — first two bytes of any RFC 1952 member.
_GZIP_MAGIC = b"\x1f\x8b"


def fetch_bulk_index(headers: dict, timeout: int = 30) -> list[dict]:
    """Fetch Scryfall's bulk-data index (the 'data' list). Raises on network/HTTP error."""
    resp = requests.get(BULK_INDEX_URL, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.json()["data"]


def resolve_bulk_entry(bulk_type: str, headers: dict, timeout: int = 30) -> dict:
    """Return the bulk-data index entry for a type (e.g. 'oracle_cards')."""
    for entry in fetch_bulk_index(headers, timeout=timeout):
        if entry.get("type") == bulk_type:
            return entry
    raise RuntimeError(f"Bulk type {bulk_type!r} not found in Scryfall index")


def entry_download_uri(entry: dict) -> str:
    """
    The URI of the bulk payload under the current (2026-08) JSONL schema.

    Raises a self-describing KeyError if the field is absent, so if Scryfall
    migrates the schema AGAIN the failure names the cause instead of surfacing a
    bare `'jsonl_download_uri'` the way the old code surfaced a bare 'download_uri'.
    """
    uri = entry.get("jsonl_download_uri")
    if not uri:
        raise KeyError(
            "Scryfall bulk entry has no 'jsonl_download_uri' "
            f"(present keys: {sorted(entry)}). This fetch layer expects the 2026-08 "
            "JSONL bulk schema; the index format may have changed again."
        )
    return uri


def entry_size_mb(entry: dict) -> float:
    """Payload size in MB. New schema uses 'compressed_size'; fall back to legacy 'size'."""
    return (entry.get("compressed_size") or entry.get("size") or 0) / 1e6


def _stream_download(url: str, dest_gz: Path, headers: dict, log, retries: int, timeout: int) -> None:
    """Stream the payload to dest_gz, chunked so we never hold it all in memory. Retries on network error."""
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, headers=headers, stream=True, timeout=timeout) as r:
                r.raise_for_status()
                total = 0
                with open(dest_gz, "wb") as fh:
                    for chunk in r.iter_content(chunk_size=1 << 20):  # 1 MB
                        if chunk:
                            fh.write(chunk)
                            total += len(chunk)
            log(f"Downloaded {total / 1e6:.1f} MB -> {dest_gz.name}")
            return
        except requests.RequestException as e:
            log(f"Download attempt {attempt}/{retries} failed: {e}")
            if attempt == retries:
                raise
            time.sleep(3 * attempt)


def _is_gzip(path: Path) -> bool:
    """True if the file starts with the gzip magic number."""
    with open(path, "rb") as fh:
        return fh.read(2) == _GZIP_MAGIC


def _materialize_array(src_path: Path, dest: Path, log) -> int:
    """
    Stream-decompress a Scryfall .jsonl.gz into a JSON *array* file at `dest`.

    Each JSONL line is a complete JSON object; JSONL guarantees no embedded raw
    newlines (they are escaped inside strings), so line iteration is safe. Records
    are written verbatim between `[` and `]` — no re-serialization — so the array
    is content-identical to the legacy download_uri file. Returns the record count.

    If `src_path` is not actually gzip-compressed (e.g. a server that already
    transfer-decoded it, or a test fixture handing us plain JSONL), it is read as
    plain text — so a Content-Encoding surprise can't corrupt the output.
    """
    opener = gzip.open if _is_gzip(src_path) else open
    count = 0
    with opener(src_path, "rt", encoding="utf-8") as src, \
            open(dest, "w", encoding="utf-8", newline="\n") as out:
        out.write("[")
        first = True
        for line in src:
            line = line.strip()
            if not line:
                continue
            out.write(line if first else "," + line)
            first = False
            count += 1
        out.write("]")
    log(f"Materialized {count:,} records -> {dest.name}")
    return count


def download_bulk_as_json_array(
    entry: dict,
    dest: Path,
    headers: dict,
    log=print,
    retries: int = 2,
    timeout: int = 300,
) -> dict:
    """
    Download the bulk payload named by `entry` and materialize a JSON *array* at `dest`.

    Steps: resolve jsonl_download_uri -> stream the .jsonl.gz to a temp file ->
    stream-decompress it into the array at `dest` -> delete the temp .gz.

    Returns {"updated_at", "count", "size_mb"} where size_mb is the materialized
    (decompressed) array size on disk.
    """
    dest = Path(dest)
    url = entry_download_uri(entry)
    gz_tmp = dest.with_name(dest.name + ".jsonl.gz")
    try:
        _stream_download(url, gz_tmp, headers, log, retries=retries, timeout=timeout)
        count = _materialize_array(gz_tmp, dest, log)
    finally:
        try:
            if gz_tmp.exists():
                os.remove(gz_tmp)
        except OSError:
            pass
    return {
        "updated_at": entry.get("updated_at"),
        "count": count,
        "size_mb": round(dest.stat().st_size / 1e6, 1),
    }
