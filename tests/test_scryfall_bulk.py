"""
tests/test_scryfall_bulk.py — P-4 gate for scryfall_bulk.py (the shared Scryfall
                              bulk-data fetch layer).

Scryfall migrated its bulk-data index (observed 2026-08-06): each entry now exposes
`jsonl_download_uri` (a gzipped JSONL file) + `compressed_size` instead of
`download_uri` (a plain JSON array) + `size`. That silent-shaped break froze the price
archive for ~9 days before anyone noticed — exactly the failure class P-4 exists to
catch. So the new fetch layer gets teeth here.

Claims covered:
  S1  new-schema entry parse: jsonl_download_uri / compressed_size are read; the
      absence of the legacy download_uri does NOT break resolution
  S2  entry_download_uri raises a SELF-DESCRIBING error on an old-schema (or otherwise
      keyless) entry — never a bare KeyError that hides the cause (the exact trap the
      old code fell into)
  S3  gzip-JSONL -> JSON *array* materialization: a synthetic .jsonl.gz decodes to a
      valid array whose records round-trip byte-for-content identical to the source
  S4  materialization streams verbatim: unicode + nested structures survive unchanged,
      blank lines are skipped, and the count is exact
  S5  Content-Encoding guard: a payload that is already plain JSONL (not gzip) still
      materializes correctly instead of corrupting on a failed gunzip
  S6  the temp .jsonl.gz is always cleaned up, and the returned count matches

Everything runs offline: the network (_stream_download) is stubbed to hand the real
decode/materialize path a fixture we built in-process.

Usage:
    python tests/test_scryfall_bulk.py
Exit code: 0 = PASS, 1 = FAIL.
"""

import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scryfall_bulk as sb

failures: list[str] = []


def check(label: str, cond: bool, detail: str = "") -> None:
    status = "ok  " if cond else "FAIL"
    print(f"  [{status}] {label}" + (f"  ({detail})" if detail and not cond else ""))
    if not cond:
        failures.append(label)


# A representative 2026-08 oracle_cards index entry (fields we depend on).
NEW_ENTRY = {
    "object": "bulk_data",
    "type": "oracle_cards",
    "updated_at": "2026-08-06T09:02:54.394+00:00",
    "name": "Oracle Cards",
    "jsonl_download_uri": "https://data.scryfall.io/oracle-cards/oracle-cards-20260806.jsonl.gz",
    "compressed_size": 24_493_835,
}

# The legacy pre-migration entry shape — what the code used to expect.
OLD_ENTRY = {
    "type": "oracle_cards",
    "updated_at": "2026-06-13T00:00:00.000+00:00",
    "download_uri": "https://data.scryfall.io/oracle-cards/oracle-cards-20260613.json",
    "size": 176_305_132,
}

# Synthetic JSONL records — include unicode and nesting to prove verbatim streaming.
RECORDS = [
    {"oracle_id": "oid-1", "name": "Æther Vial", "prices": {"usd": "1.25", "usd_foil": None}},
    {"oracle_id": "oid-2", "name": "Lightning, Bolt", "colors": ["R"], "prices": {"usd": None}},
    {"oracle_id": "oid-3", "name": "Ünïcodë 日本語", "prices": {"usd": "0.50"}},
]


def test_s1_new_schema_parse() -> None:
    print("\nS1 — new-schema entry: jsonl_download_uri + compressed_size are read")
    check("entry_download_uri returns the JSONL uri",
          sb.entry_download_uri(NEW_ENTRY) == NEW_ENTRY["jsonl_download_uri"])
    check("entry_size_mb uses compressed_size",
          abs(sb.entry_size_mb(NEW_ENTRY) - 24.493835) < 1e-6,
          f"got {sb.entry_size_mb(NEW_ENTRY)}")

    # resolve_bulk_entry finds the right type, with the network stubbed.
    orig = sb.fetch_bulk_index
    try:
        sb.fetch_bulk_index = lambda headers, timeout=30: [
            {"type": "unique_artwork"}, NEW_ENTRY, {"type": "default_cards"},
        ]
        entry = sb.resolve_bulk_entry("oracle_cards", {"User-Agent": "x"})
        check("resolve_bulk_entry selects by type", entry is NEW_ENTRY)
        raised = False
        try:
            sb.resolve_bulk_entry("no_such_type", {"User-Agent": "x"})
        except RuntimeError:
            raised = True
        check("resolve_bulk_entry raises on an unknown type", raised)
    finally:
        sb.fetch_bulk_index = orig


def test_s2_selfdescribing_on_old_schema() -> None:
    print("\nS2 — an old-schema / keyless entry fails LOUDLY, naming the cause")
    raised_key = False
    msg = ""
    try:
        sb.entry_download_uri(OLD_ENTRY)
    except KeyError as e:
        raised_key = True
        msg = str(e)
    check("entry_download_uri raises on a legacy download_uri-only entry", raised_key)
    check("the error names jsonl_download_uri (self-describing, not a bare key)",
          "jsonl_download_uri" in msg, f"msg={msg!r}")
    # entry_size_mb falls back to the legacy 'size' rather than raising — metadata only.
    check("entry_size_mb falls back to legacy 'size'",
          abs(sb.entry_size_mb(OLD_ENTRY) - 176.305132) < 1e-6,
          f"got {sb.entry_size_mb(OLD_ENTRY)}")


def _write_jsonl_gz(path: Path, records: list[dict], blank_lines: bool = False) -> None:
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")
            if blank_lines:
                fh.write("\n")  # a stray blank line the materializer must skip


def _run_download(entry: dict, dest: Path, fixture: Path) -> dict:
    """Drive download_bulk_as_json_array with the network stubbed to hand over `fixture`."""
    orig = sb._stream_download
    try:
        sb._stream_download = lambda url, gz_tmp, headers, log, retries, timeout: \
            Path(gz_tmp).write_bytes(fixture.read_bytes())
        return sb.download_bulk_as_json_array(entry, dest, {"User-Agent": "x"}, log=lambda *_: None)
    finally:
        sb._stream_download = orig


def test_s3_s4_gzip_jsonl_to_array(tmp: Path) -> None:
    print("\nS3/S4 — gzip-JSONL decodes to a JSON array; records round-trip verbatim")
    fixture = tmp / "bulk.jsonl.gz"
    _write_jsonl_gz(fixture, RECORDS, blank_lines=True)  # blank lines interleaved
    dest = tmp / "oracle_cards.json"

    result = _run_download(NEW_ENTRY, dest, fixture)

    check("dest exists after materialization", dest.exists())
    loaded = json.loads(dest.read_text(encoding="utf-8"))
    check("dest is a JSON array", isinstance(loaded, list))
    check("record count is exact (blank lines skipped)", len(loaded) == len(RECORDS),
          f"got {len(loaded)}")
    check("records round-trip content-identical", loaded == RECORDS)
    check("unicode survives verbatim",
          any(c["name"] == "Ünïcodë 日本語" for c in loaded))
    check("nested structures survive (colors list, nested prices)",
          loaded[1].get("colors") == ["R"] and loaded[1]["prices"] == {"usd": None})
    check("returned count matches the array length", result["count"] == len(RECORDS),
          f"count={result['count']}")
    check("returned updated_at is carried from the entry",
          result["updated_at"] == NEW_ENTRY["updated_at"])


def test_s5_plain_jsonl_fallback(tmp: Path) -> None:
    print("\nS5 — a NON-gzip payload (Content-Encoding surprise) still materializes")
    # A plain JSONL file with the .jsonl.gz name — mimics a server/proxy that already
    # transfer-decoded the body. _is_gzip must detect it and read it as text.
    fixture = tmp / "plain.jsonl.gz"
    with open(fixture, "w", encoding="utf-8") as fh:
        for r in RECORDS:
            fh.write(json.dumps(r) + "\n")
    dest = tmp / "oracle_cards_plain.json"

    result = _run_download(NEW_ENTRY, dest, fixture)
    loaded = json.loads(dest.read_text(encoding="utf-8"))
    check("plain-JSONL fallback produces the same array", loaded == RECORDS)
    check("count correct on the fallback path", result["count"] == len(RECORDS))


def test_s6_tempfile_cleanup(tmp: Path) -> None:
    print("\nS6 — the temp .jsonl.gz is always cleaned up")
    fixture = tmp / "bulk2.jsonl.gz"
    _write_jsonl_gz(fixture, RECORDS)
    dest = tmp / "default-cards.json"
    _run_download(NEW_ENTRY, dest, fixture)
    gz_tmp = dest.with_name(dest.name + ".jsonl.gz")
    check("no leftover temp .jsonl.gz beside dest", not gz_tmp.exists(),
          f"{gz_tmp} still present")


def main() -> int:
    print("SCRYFALL BULK FETCH-LAYER GATE — 2026-08 JSONL migration (P-4)")
    print("Offline: the network is stubbed; the real gunzip + array materialize path runs.")

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_s1_new_schema_parse()
        test_s2_selfdescribing_on_old_schema()
        test_s3_s4_gzip_jsonl_to_array(tmp)
        test_s5_plain_jsonl_fallback(tmp)
        test_s6_tempfile_cleanup(tmp)

    print("\n" + "=" * 70)
    if failures:
        print(f"OVERALL: FAIL — {len(failures)} check(s) failed:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("OVERALL: PASS — new-schema parse, self-describing failure, gzip-JSONL->array,")
    print("               verbatim streaming, plain fallback, and temp cleanup all hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
