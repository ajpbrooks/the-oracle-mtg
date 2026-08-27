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
import json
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


# ---------------------------------------------------------------------------
# Reading a materialized bulk file back (shared, 2026-08-27)
# ---------------------------------------------------------------------------
#
# WHY THIS LIVES HERE
# -------------------
# `_materialize_array` above writes the array as a SINGLE LINE — every record
# concatenated between `[` and `]` with no newlines, because it copies each JSONL
# record verbatim and JSONL records contain no raw newlines. That is correct and
# deliberate. But two readers (`ppr_power_table_run`, `revival_extractor`) were
# written against the PRE-migration layout, which was pretty-printed one-object-
# per-line, and both used the same line-streaming idiom with a whole-file
# `json.load` fallback. On the single-line layout the line pass yields nothing,
# so the fallback always fires and allocates the entire 623 MB document — an OOM
# on a 4 GB machine, and a silent wrong answer in the older variant.
#
# The writer and the reader of this layout now live in one module, so the idiom
# cannot drift away from the format again.
#
# CONTRACT
# --------
#   * Streams a single-line `[{...},{...}]` array in bounded memory.
#   * Also handles the legacy layouts: pretty-printed array (one object per line)
#     and bare JSONL (no enclosing brackets).
#   * FAILS LOUDLY on anything it cannot parse, and NEVER returns an empty
#     iterator for a file that has content. Silent-empty is the root cause of
#     both the original migration incident (frozen price archive) and this one.

_WHITESPACE = " \t\r\n"

# Refuse to grow the buffer past this for a single record. A malformed file would
# otherwise be re-parsed against an ever-larger buffer all the way to EOF (O(n^2)
# on a 623 MB file). Counted in characters, not bytes -- the distinction does not
# matter at this magnitude: no Scryfall card object comes within three orders of
# magnitude of it.
_MAX_RECORD_CHARS = 1 << 26  # 64 M chars


class ScryfallBulkLayoutError(ValueError):
    """A bulk file could not be parsed as a Scryfall bulk payload."""


def iter_bulk_records(path, chunk_size: int = 1 << 20):
    """
    Yield the card objects of a Scryfall bulk file, streaming, in bounded memory.

    Accepts every layout this project has shipped:

      * single-line JSON array   `[{...},{...},...]`   <- what `_materialize_array`
        writes, and what `default-cards.json` has been since 2026-08-06
      * pretty-printed JSON array (one object per line, trailing commas)
        <- the pre-migration `download_uri` payload
      * bare JSON Lines (one object per line, no enclosing brackets)

    Memory is bounded by `chunk_size` plus one record, NOT by file size: the file
    is read in chunks and objects are pulled off the front of the buffer with
    `JSONDecoder.raw_decode`, discarding what has been consumed. The layout is
    detected from the first non-whitespace character, not guessed from whether a
    first pass happened to produce anything.

    Raises `ScryfallBulkLayoutError` — never returns quietly — when the file is
    empty or whitespace-only, when the array is unterminated (a truncated
    download), when a top-level element is not a JSON object, when there is
    trailing content after the closing `]`, or when zero records were produced.
    """
    path = Path(path)
    decoder = json.JSONDecoder()
    buf = ""
    pos = 0
    at_eof = False
    count = 0

    with open(path, "r", encoding="utf-8") as fh:

        def refill() -> bool:
            """Drop the consumed prefix, append the next chunk. False at EOF."""
            nonlocal buf, pos, at_eof
            if at_eof:
                return False
            chunk = fh.read(chunk_size)
            if not chunk:
                at_eof = True
                return False
            buf = buf[pos:] + chunk
            pos = 0
            return True

        def skip_whitespace() -> bool:
            """Advance to the next non-whitespace char. False if the file ends first."""
            nonlocal pos
            while True:
                while pos < len(buf) and buf[pos] in _WHITESPACE:
                    pos += 1
                if pos < len(buf):
                    return True
                if not refill():
                    return False

        def fail(what: str) -> "ScryfallBulkLayoutError":
            near = buf[pos:pos + 80].replace("\n", "\n")
            return ScryfallBulkLayoutError(
                f"{path}: {what} (record #{count + 1}, near: {near!r}). "
                "Expected a Scryfall bulk payload: a JSON array of card objects "
                "(single-line or pretty-printed) or bare JSON Lines."
            )

        def decode_record():
            """raw_decode one object off the buffer, refilling on truncation."""
            nonlocal pos
            while True:
                try:
                    obj, end = decoder.raw_decode(buf, pos)
                except ValueError:
                    if len(buf) - pos > _MAX_RECORD_CHARS:
                        raise fail(
                            f"no complete JSON object within {_MAX_RECORD_CHARS:,} characters"
                        ) from None
                    if not refill():
                        raise fail("truncated or malformed JSON object") from None
                    continue
                pos = end
                return obj

        if not skip_whitespace():
            raise ScryfallBulkLayoutError(
                f"{path}: file is empty or whitespace-only — refusing to return an "
                "empty iterator, which is how the 2026-07 price-archive freeze "
                "went unnoticed for nine days."
            )

        array_mode = buf[pos] == "["
        if array_mode:
            pos += 1
        closed = not array_mode  # bare JSONL needs no terminator
        need_separator = False

        while True:
            if not skip_whitespace():
                break
            if array_mode and buf[pos] == "]":
                pos += 1
                closed = True
                if skip_whitespace():
                    raise fail("trailing content after the closing ']'")
                break
            if array_mode and need_separator:
                if buf[pos] != ",":
                    raise fail("expected ',' or ']' between array elements")
                pos += 1
                if not skip_whitespace():
                    raise fail("array ends after ',' — truncated")
            if buf[pos] != "{":
                raise fail("expected a JSON object '{'")
            record = decode_record()
            if not isinstance(record, dict):
                raise fail(f"top-level element is {type(record).__name__}, not an object")
            if count == 0 and isinstance(record.get("data"), list):
                # A saved Scryfall API RESPONSE, not a bulk payload: the envelope
                # is `{"object":"list","data":[...]}`. No card object has a
                # list-valued `data` key, so this is unambiguous. Without the
                # guard the envelope is yielded as if it were a card, every
                # `.get("oracle_id")` downstream returns None, and the caller ends
                # up with an empty table -- the silent-empty shape by another
                # route. Checked on the first record only.
                raise fail(
                    "this looks like a saved Scryfall API response "
                    "({\"object\":\"list\",\"data\":[...]}), not a bulk payload; "
                    "pass the bulk file itself"
                )
            need_separator = True
            count += 1
            yield record

    if not closed:
        raise ScryfallBulkLayoutError(
            f"{path}: JSON array is unterminated after {count:,} record(s) — the "
            "file is truncated. Re-download the bulk payload."
        )
    if count == 0:
        raise ScryfallBulkLayoutError(
            f"{path}: parsed successfully but produced ZERO records. Refusing to "
            "return an empty iterator for a non-empty file — a silently empty "
            "bulk read is the failure mode this reader exists to prevent."
        )
