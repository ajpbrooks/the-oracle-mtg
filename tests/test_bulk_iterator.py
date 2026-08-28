"""
tests/test_bulk_iterator.py — P-4 gate for `scryfall_bulk.iter_bulk_records`, the
                              shared streaming reader for Scryfall bulk files.

WHY THIS GATE EXISTS
--------------------
The 2026-08-06 JSONL migration changed how `default-cards.json` is MATERIALIZED:
`scryfall_bulk._materialize_array` copies each JSONL record verbatim between `[`
and `]`, so the file is now ONE 623 MB LINE with zero newlines. The pre-migration
readers streamed it line-by-line with a whole-file `json.load` fallback. On the
new layout the line pass matches nothing, so:

  * `ppr_power_table_run.load_first_printing` (committed master) handed the whole
    array string to `json.loads` and then called `.get` on the resulting LIST —
    an AttributeError, not a first-printing table.
  * The uncommitted 2026-08-06 edit — and the committed
    `revival_extractor._iter_bulk` whose docstring it cited as the ratified
    migration-robust idiom — always took the `json.load` fallback, allocating the
    entire 623 MB document. OOM on a 4 GB machine.

Both are one defect: the reader inferred the layout from whether a first pass
happened to produce anything, instead of parsing what is actually there.

Claims covered:
  B1  single-line array `[{...},{...}]` -> exact record count, records round-trip
      identical. This is the layout that broke; it is the primary claim.
  B2  legacy layouts still read: the pre-migration array (one compact object per
      line, brackets + commas), a fully indented array, and bare JSON Lines.
  B3  every unparseable / degenerate layout raises ScryfallBulkLayoutError and
      NEVER returns an empty iterator: empty file, whitespace-only, `[]`,
      truncated object, unterminated array, garbage, non-object elements, an
      array of nulls, a top-level scalar, trailing content after `]`, doubled /
      leading / missing separators, and a saved Scryfall API response envelope
      (`{"object":"list","data":[...]}`), which before the guard was yielded as
      if it were a card and degraded into a silent-empty table downstream.
  B4  TEETH — the two shipped legacy idioms, reproduced verbatim, run against the
      SAME single-line fixture the new reader passes. Each is shown to fail there
      and to succeed on the layout it was written for, which pins the regression
      to the layout change rather than to a strawman.
  B5  bounded memory — peak RSS while streaming a large synthetic single-line
      fixture stays under a hard ceiling, measured in a CHILD PROCESS so fixture
      generation cannot be mistaken for the reader's cost. The same child running
      the legacy `json.load` fallback on the same file is measured too, and must
      BREACH that ceiling: a ceiling nothing violates has no teeth.
  B6  UPPER-BOUND wall clock on the same large fixture. Upper bound, never lower —
      a lower-bound assertion passes by waiting longer (the unwired-timeout lesson
      from the 2026-07 snapshotter lock work).
  B7  the call sites, thinly: `ppr_power_table_run.load_first_printing`,
      `ppr_power_table_run.load_legalities` and `revival_extractor.load_bulk`
      each produce correct output from a single-line fixture, and each is wired
      to the SHARED helper rather than a private copy.
  B8  `load_legalities` bounded memory (D-2026-08-27-10, the bulk-reader family
      sweep). It was the LAST whole-file `json.load` on the Commit-2 path: 1,051
      MB peak on the 202 MB `oracle_cards.json`, i.e. the entire memory cost of
      an R2 run. Same measurement shape as B5/B6 -- child process, peak RSS
      against a ceiling the committed-before idiom is shown to BREACH, and an
      UPPER-bound wall clock only.

      Note what B8 does NOT claim: `load_legalities` retains one entry per
      oracle_id by construction, so its floor is O(distinct cards), not O(1).
      The claim is that peak tracks the RETAINED TABLE rather than the whole
      parsed document -- which is the difference between 1,051 MB and the
      measured figure the run prints.

Usage:
    python tests/test_bulk_iterator.py
Exit code: 0 = PASS, 1 = FAIL.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scryfall_bulk as sb
from scryfall_bulk import ScryfallBulkLayoutError, iter_bulk_records


# ---------------------------------------------------------------------------
# Peak-RSS measurement (stdlib only — psutil is not a project dependency)
# ---------------------------------------------------------------------------

def peak_rss_bytes() -> int:
    """
    Peak resident set size of THIS process, in bytes.

    Windows: PeakWorkingSetSize via K32GetProcessMemoryInfo.
    POSIX:   resource.getrusage(RUSAGE_SELF).ru_maxrss (KB on Linux, bytes on macOS).

    Peak, not current: it is monotonic for the life of the process, which is why
    B5 measures inside a child that does nothing but the one thing being measured.
    """
    if sys.platform == "win32":
        import ctypes
        import ctypes.wintypes as wt

        class _PMC(ctypes.Structure):
            _fields_ = [
                ("cb", wt.DWORD),
                ("PageFaultCount", wt.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        fn = ctypes.windll.kernel32.K32GetProcessMemoryInfo
        fn.restype = wt.BOOL
        fn.argtypes = [wt.HANDLE, ctypes.POINTER(_PMC), wt.DWORD]
        counters = _PMC()
        counters.cb = ctypes.sizeof(_PMC)
        if not fn(ctypes.windll.kernel32.GetCurrentProcess(),
                  ctypes.byref(counters), counters.cb):
            raise OSError("K32GetProcessMemoryInfo failed")
        return int(counters.PeakWorkingSetSize)

    import resource
    maxrss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(maxrss) if sys.platform == "darwin" else int(maxrss) * 1024


# ---------------------------------------------------------------------------
# Child mode — the B5/B6 measurement subject. Must dispatch before any scaffolding.
# ---------------------------------------------------------------------------

def _child_main(mode: str, path: str) -> int:
    """
    Do exactly one thing, then print `count peak_rss_bytes wall_seconds`.

    mode 'stream'   — the new reader (the thing under test).
    mode 'jsonload' — the legacy fallback verbatim: whole-file `json.load`. This
                      is what the orphaned 2026-08-06 edit and the committed
                      `revival_extractor._iter_bulk` did on every single-line file.
    mode 'legalities'      — `ppr_power_table_run.load_legalities` AS SHIPPED (B8).
    mode 'legalities_load' — the same function's committed-before body: whole-file
                      `json.load` + dict comprehension. The B8 ceiling's teeth.

    The two `legalities` modes measure the REAL function, not a reimplementation
    of it, so a fix that lands in the test's copy and not in the module cannot
    pass -- the "the function is tested, the caller never calls it" shape that
    has broken this workstream four times.
    """
    t0 = time.perf_counter()
    if mode == "stream":
        count = 0
        for record in iter_bulk_records(path):
            # Touch a field so the record cannot be skipped, but hold no reference
            # to it — the reader's own memory profile is what is being measured.
            if record.get("oracle_id"):
                count += 1
    elif mode == "jsonload":
        with open(path, encoding="utf-8") as fh:
            count = sum(1 for c in json.load(fh) if c.get("oracle_id"))
    elif mode == "legalities":
        import ppr_power_table_run as _pptr
        count = len(_pptr.load_legalities(Path(path)))
    elif mode == "legalities_load":
        with open(path, encoding="utf-8") as fh:
            cards = json.load(fh)
        count = len({c["oracle_id"]: (c.get("legalities") or {})
                     for c in cards if c.get("oracle_id")})
    else:
        print(f"unknown child mode {mode!r}", file=sys.stderr)
        return 2
    wall = time.perf_counter() - t0
    print(f"{count} {peak_rss_bytes()} {wall:.3f}")
    return 0


if len(sys.argv) >= 4 and sys.argv[1] == "--child":
    sys.exit(_child_main(sys.argv[2], sys.argv[3]))


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------

failures: list[str] = []


def check(label: str, cond: bool, detail: str = "") -> None:
    status = "ok  " if cond else "FAIL"
    print(f"  [{status}] {label}" + (f"  ({detail})" if detail else ""))
    if not cond:
        failures.append(label)


def section(title: str) -> None:
    print(f"\n{title}")


def attempt(fn, *args):
    """
    Run a legacy idiom and return (result, error_detail) without letting its
    failure abort the gate — crashing is one of the shapes under test.
    """
    try:
        return fn(*args), None
    except Exception as exc:  # noqa: BLE001 — the crash IS the finding
        return None, f"raised {type(exc).__name__}: {str(exc)[:70]}"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

TMP = Path(tempfile.mkdtemp(prefix="bulk_iter_gate_"))

# Deliberately awkward records: `}` and `],{` inside string values, non-ASCII,
# escaped newlines, nesting. A reader that splits on braces or commas instead of
# parsing JSON mangles these; `raw_decode` does not.
RECORDS = [
    {
        "object": "card",
        "oracle_id": f"oid-{i:04d}",
        "name": f"Ætherling — }} ],{{ #{i}",
        "released_at": f"20{10 + i % 15:02d}-0{1 + i % 9}-1{i % 10}",
        "digital": i % 7 == 0,
        "games": ["paper", "mtgo"] if i % 3 else ["arena"],
        "set": "tst" if i % 2 == 0 else "oth",
        "lang": "en",
        "collector_number": str(i),
        "id": f"sid-{i:04d}",
        "legalities": {"commander": "legal", "modern": "not_legal"},
        "oracle_text": "Sacrifice a creature: draw a card.\nThen « discard ».",
    }
    for i in range(37)
]


def write(name: str, text: str) -> Path:
    path = TMP / name
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


# The post-migration layout: one line, zero newlines.
SINGLE_LINE = write(
    "single_line.json", "[" + ",".join(json.dumps(r) for r in RECORDS) + "]")

# The PRE-migration layout the legacy idiom was written for: brackets and each
# compact object on their own line.
LINE_ARRAY = write(
    "line_array.json",
    "[\n" + ",\n".join(json.dumps(r) for r in RECORDS) + "\n]\n")

# A fully indented array — no object sits on a single line at all. Nothing in this
# project writes it, but a reader that parses instead of guessing handles it.
INDENTED_ARRAY = write("indented_array.json", json.dumps(RECORDS, indent=2))

# Bare JSON Lines, no enclosing brackets — the shape Scryfall now serves.
BARE_JSONL = write("bare.jsonl", "\n".join(json.dumps(r) for r in RECORDS) + "\n")

# If the primary fixture ever grew a newline, the whole gate would go vacuous.
assert SINGLE_LINE.read_text(encoding="utf-8").count("\n") == 0


# ---------------------------------------------------------------------------
# The two shipped legacy idioms, reproduced VERBATIM (B4)
# ---------------------------------------------------------------------------

def legacy_master_idiom(default_cards):
    """
    `ppr_power_table_run.load_first_printing` as committed on master before this
    fix — the pre-migration line-streaming loop, copied exactly.
    """
    first = {}
    with open(default_cards, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip().rstrip(",")
            if not line or line in ("[", "]"):
                continue
            c = json.loads(line)
            oid, ra = c.get("oracle_id"), c.get("released_at")
            if not oid or not ra or c.get("digital"):
                continue
            if "paper" not in (c.get("games") or []):
                continue
            if oid not in first or ra < first[oid]:
                first[oid] = ra
    return first


def legacy_fallback_idiom(path):
    """
    `revival_extractor._iter_bulk` as committed — and the uncommitted 2026-08-06
    `ppr_power_table_run._iter_bulk_cards` edit that cited it — copied exactly:
    a line pass, then a whole-file `json.load` when the line pass yielded nothing.
    """
    ok = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line.startswith("{"):
                continue
            try:
                card = json.loads(line)
            except json.JSONDecodeError:
                continue
            ok = True
            yield card
    if not ok:
        with open(path, encoding="utf-8") as f:
            for card in json.load(f):
                yield card


def legacy_legalities_idiom(oracle_cards):
    """
    `ppr_power_table_run.load_legalities` as committed before the family sweep,
    copied exactly: whole-file `json.load`, then a dict comprehension over the
    fully materialized list.

    It is CORRECT -- and that is the point. Unlike `load_first_printing` it never
    crashed and never returned a wrong answer, so no test could have caught it
    and no user could have noticed until the machine ran out of memory. Its
    defect is measured (B8), not asserted.
    """
    with open(oracle_cards, encoding="utf-8") as fh:
        cards = json.load(fh)
    return {c["oracle_id"]: (c.get("legalities") or {})
            for c in cards if c.get("oracle_id")}


def expected_legalities():
    """What `load_legalities` must produce from RECORDS."""
    return {c["oracle_id"]: (c.get("legalities") or {})
            for c in RECORDS if c.get("oracle_id")}


def expected_first_printings():
    """What `load_first_printing` must produce from RECORDS."""
    first = {}
    for c in RECORDS:
        oid, ra = c.get("oracle_id"), c.get("released_at")
        if not oid or not ra or c.get("digital"):
            continue
        if "paper" not in (c.get("games") or []):
            continue
        if oid not in first or ra < first[oid]:
            first[oid] = ra
    return first


# ---------------------------------------------------------------------------
# B1 — the layout that broke
# ---------------------------------------------------------------------------

section("B1  single-line array (the post-migration layout)")
got = list(iter_bulk_records(SINGLE_LINE))
check("yields the exact record count",
      len(got) == len(RECORDS), f"{len(got)} vs {len(RECORDS)}")
check("records round-trip identical (order, nesting, unicode, embedded braces)",
      got == RECORDS)
check("chunk_size far smaller than one record still streams correctly",
      list(iter_bulk_records(SINGLE_LINE, chunk_size=16)) == RECORDS,
      "buffer refills across object boundaries")


# ---------------------------------------------------------------------------
# B2 — legacy layouts must not regress
# ---------------------------------------------------------------------------

section("B2  legacy layouts")
check("pre-migration array (one compact object per line, brackets + commas)",
      list(iter_bulk_records(LINE_ARRAY)) == RECORDS)
check("fully indented array (no object on a single line)",
      list(iter_bulk_records(INDENTED_ARRAY)) == RECORDS)
check("bare JSON Lines (no enclosing brackets)",
      list(iter_bulk_records(BARE_JSONL)) == RECORDS)


# ---------------------------------------------------------------------------
# B3 — fails loudly, never silently empty
# ---------------------------------------------------------------------------

section("B3  unparseable / degenerate layouts raise, and never return empty")
one = json.dumps(RECORDS[0])
two = json.dumps(RECORDS[1])
BAD = {
    "empty file": "",
    "whitespace only": "   \n\t  \n",
    "empty array []": "[]",
    "truncated object": "[" + one + "," + two[:25],
    "unterminated array (no closing bracket)": "[" + one + "," + two,
    "not JSON at all": "this is not json",
    "array of non-objects": '["a", "b"]',
    "trailing content after the close": "[" + one + "] and then some",
    "doubled separator": "[" + one + ",," + two + "]",
    "leading separator": "[," + one + "]",
    "missing separator": "[" + one + two + "]",
    "empty array with whitespace": "[   ]",
    "array of nulls": "[null, null]",
    "top-level scalar": "42",
    # A saved Scryfall API RESPONSE rather than a bulk payload. Before the guard
    # this yielded the envelope AS IF it were a card: every downstream
    # .get("oracle_id") returned None and the caller got an empty table -- the
    # silent-empty shape by another route. Found by oracle-validator on ae19544.
    "saved API response envelope": json.dumps(
        {"object": "list", "has_more": False, "data": RECORDS[:2]}),
}
for label, text in BAD.items():
    bad_path = write("bad_" + label.replace(" ", "_") + ".json", text)
    try:
        n = len(list(iter_bulk_records(bad_path)))
        check(f"{label} raises", False,
              f"returned {n} record(s) instead of raising")
    except ScryfallBulkLayoutError as exc:
        check(f"{label} raises ScryfallBulkLayoutError", True,
              str(exc).split(": ", 1)[-1][:60] + "...")
    except Exception as exc:  # noqa: BLE001 — a bare crash also fails the claim
        check(f"{label} raises ScryfallBulkLayoutError", False,
              f"raised {type(exc).__name__} instead: {exc}")


# The envelope guard must reject rather than hand back the wrapper as a card.
envelope = write("envelope.json", json.dumps(
    {"object": "list", "has_more": False, "data": RECORDS[:2]}))
try:
    yielded = list(iter_bulk_records(envelope))
    check("API-response envelope is not yielded as if it were a card", False,
          f"yielded {len(yielded)} record(s), first keys={sorted(yielded[0])[:4]}")
except ScryfallBulkLayoutError:
    check("API-response envelope is not yielded as if it were a card", True)


# ---------------------------------------------------------------------------
# B4 — TEETH: the shipped idioms fail on the fixture the new reader passes
# ---------------------------------------------------------------------------

section("B4  teeth: the two shipped legacy idioms on the SAME single-line fixture")

expected = expected_first_printings()
check("the expected first-printing table is non-trivial",
      len(expected) > 10, f"{len(expected)} oracle_ids")

# --- the committed-master idiom ---
result, err = attempt(legacy_master_idiom, SINGLE_LINE)
check("committed-master line idiom FAILS on the single-line layout",
      err is not None or result != expected,
      err or f"returned {len(result)} entries, expected {len(expected)}")
result, err = attempt(legacy_master_idiom, LINE_ARRAY)
check("committed-master line idiom WORKS on the layout it was written for "
      "(so this is a layout regression, not a strawman)",
      err is None and result == expected, err or "")

# --- the orphaned-edit / revival_extractor fallback idiom ---
# On a SMALL fixture the fallback returns the right records: its defect is memory,
# not correctness. That is exactly why "the tests pass" was never going to catch
# it, and why B5 measures rather than asserts.
check("legacy fallback idiom is CORRECT on a small single-line fixture "
      "(its defect is memory — measured in B5)",
      list(legacy_fallback_idiom(SINGLE_LINE)) == RECORDS)
check("legacy fallback idiom returns a SILENTLY EMPTY iterator on []",
      list(legacy_fallback_idiom(write("empty_arr_legacy.json", "[]"))) == [],
      "the silent-empty shape the new reader refuses")

import ppr_power_table_run as pptr  # noqa: E402 — after sys.path setup

check("the new reader is CORRECT on the single-line layout where master crashes",
      pptr.load_first_printing(SINGLE_LINE) == expected)


# ---------------------------------------------------------------------------
# B5 / B6 — bounded memory and an UPPER-BOUND wall clock
# ---------------------------------------------------------------------------

section("B5/B6  bounded memory + upper-bound wall clock on a large fixture")

LARGE = TMP / "large_single_line.json"
TARGET_BYTES = 100_000_000            # ~100 MB, all on one line
RSS_CEILING = 300_000_000             # 300 MB peak working set
WALL_CEILING_S = 120.0                # UPPER bound only — never a lower bound

t_gen = time.perf_counter()
written = 0
n_large = 0
with open(LARGE, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("[")
    while written < TARGET_BYTES:
        record = dict(RECORDS[n_large % len(RECORDS)])
        record["oracle_id"] = f"oid-large-{n_large:07d}"
        record["id"] = f"sid-large-{n_large:07d}"
        blob = json.dumps(record)
        fh.write(blob if n_large == 0 else "," + blob)
        written += len(blob) + 1
        n_large += 1
    fh.write("]")
large_mb = LARGE.stat().st_size / 1e6
print(f"  generated {large_mb:.0f} MB / {n_large:,} records on one line "
      f"({time.perf_counter() - t_gen:.1f}s)")


def count_newlines(path: Path) -> int:
    """Streamed newline count — the fixture is too big to slurp for a check."""
    total = 0
    with open(path, "rb") as fh:
        while chunk := fh.read(1 << 20):
            total += chunk.count(b"\n")
    return total


# If this fixture grew a newline, the memory claim would be measured against the
# wrong layout and B5 would quietly stop meaning anything.
check("large fixture really is a single line", count_newlines(LARGE) == 0)


def run_child(mode: str) -> tuple[int, int, float]:
    """Run one measurement child; returns (count, peak_rss_bytes, wall_seconds)."""
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--child", mode, str(LARGE)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(f"  child '{mode}' exited {proc.returncode}: "
              f"{proc.stderr.strip()[-300:]}")
        return -1, -1, -1.0
    count, peak, wall = proc.stdout.split()
    return int(count), int(peak), float(wall)


stream_count, stream_peak, stream_wall = run_child("stream")
print(f"  stream:   count={stream_count:,} peak_rss={stream_peak / 1e6:.0f} MB "
      f"wall={stream_wall:.1f}s")
check("streaming child read every record",
      stream_count == n_large, f"{stream_count} vs {n_large}")
check(f"B5 peak RSS streaming {large_mb:.0f} MB stays under "
      f"{RSS_CEILING / 1e6:.0f} MB",
      0 < stream_peak < RSS_CEILING, f"peak={stream_peak / 1e6:.0f} MB")
check(f"B6 wall clock UNDER {WALL_CEILING_S:.0f}s (upper bound)",
      0 <= stream_wall < WALL_CEILING_S, f"wall={stream_wall:.1f}s")

# The ceiling only has teeth if something real breaches it. The legacy fallback is
# that something: same file, same child harness, whole-file json.load.
load_count, load_peak, load_wall = run_child("jsonload")
print(f"  jsonload: count={load_count:,} peak_rss={load_peak / 1e6:.0f} MB "
      f"wall={load_wall:.1f}s")
check("legacy whole-file json.load BREACHES the same ceiling on the same file "
      "(so the ceiling is not vacuous)",
      load_peak > RSS_CEILING,
      f"peak={load_peak / 1e6:.0f} MB vs ceiling {RSS_CEILING / 1e6:.0f} MB")
if stream_peak > 0 and load_peak > 0:
    print(f"  peak-RSS ratio legacy/stream = {load_peak / stream_peak:.1f}x "
          f"on a {large_mb:.0f} MB file "
          f"({large_mb / 623.8:.2f}x the real default-cards.json)")


# ---------------------------------------------------------------------------
# B7 — both call sites, thinly
# ---------------------------------------------------------------------------

section("B7  call sites")

check("ppr_power_table_run.load_first_printing on a single-line bulk",
      pptr.load_first_printing(SINGLE_LINE) == expected)
check("ppr_power_table_run.load_first_printing on the pre-migration layout",
      pptr.load_first_printing(LINE_ARRAY) == expected)

import revival_extractor as rv  # noqa: E402 — after sys.path setup

idx = rv.load_bulk(SINGLE_LINE, "tst")
expected_target = {c["oracle_id"] for c in RECORDS if c["set"] == "tst"}
check("revival_extractor.load_bulk on a single-line bulk finds the target set",
      idx.target_oids == expected_target,
      f"{len(idx.target_oids)} vs {len(expected_target)}")
check("revival_extractor.load_bulk indexes every oracle_id",
      set(idx.printings) == {c["oracle_id"] for c in RECORDS})
check("revival_extractor.load_bulk agrees across all three layouts",
      rv.load_bulk(LINE_ARRAY, "tst").target_oids
      == rv.load_bulk(BARE_JSONL, "tst").target_oids
      == idx.target_oids)

# --- load_legalities: the second reader in the same module (D-2026-08-27-10) ---
check("ppr_power_table_run.load_legalities on a single-line bulk",
      pptr.load_legalities(SINGLE_LINE) == expected_legalities())
check("load_legalities agrees across all three layouts",
      pptr.load_legalities(LINE_ARRAY)
      == pptr.load_legalities(BARE_JSONL)
      == pptr.load_legalities(SINGLE_LINE))
# Behaviour parity with the committed-before implementation: the sweep changed
# HOW the file is read, and must not have changed WHAT the function returns.
# `build_b_random_pool` fails a card closed on an empty legalities dict, so the
# absent-key vs empty-dict distinction is load-bearing downstream.
check("load_legalities is byte-for-byte what the committed-before idiom returned",
      pptr.load_legalities(LINE_ARRAY) == legacy_legalities_idiom(LINE_ARRAY))
missing_legalities = write(
    "no_legalities.json",
    "[" + json.dumps({"oracle_id": "bare-oid"}) + ","
    + json.dumps({"oracle_id": "null-oid", "legalities": None}) + ","
    + json.dumps({"name": "no oracle_id at all"}) + "]")
got_missing = pptr.load_legalities(missing_legalities)
check("load_legalities maps absent/null legalities to {} (fails closed "
      "downstream) and drops records with no oracle_id",
      got_missing == {"bare-oid": {}, "null-oid": {}}, str(got_missing))

# The call sites must go through the SHARED helper, not a private copy — that is
# what stops the idiom drifting away from the writer again.
check("ppr_power_table_run is wired to the shared helper",
      pptr.iter_bulk_records is sb.iter_bulk_records)
check("revival_extractor is wired to the shared helper",
      rv.iter_bulk_records is sb.iter_bulk_records)
# ...and specifically that load_legalities uses it, rather than merely living in
# a module that imports it. Structural, because a whole-file json.load inside
# this one function returns the right answer and would pass every check above --
# only the memory measurement in B8 would notice, and only on a fixture large
# enough. Read by AST rather than substring: the function's own docstring names
# `json.load` while explaining why it no longer calls it.
import ast as _ast  # noqa: E402 — after sys.path setup
import inspect  # noqa: E402
import textwrap  # noqa: E402

_leg_tree = _ast.parse(textwrap.dedent(inspect.getsource(pptr.load_legalities)))
_calls = {_ast.unparse(n.func) for n in _ast.walk(_leg_tree)
          if isinstance(n, _ast.Call)}
check("load_legalities CALLS the shared streaming reader",
      "iter_bulk_records" in _calls, str(sorted(_calls)))
check("load_legalities makes no whole-file json.load/json.loads call",
      not {c for c in _calls if c in ("json.load", "json.loads")},
      str(sorted(_calls)))


# ---------------------------------------------------------------------------
# B8 — load_legalities: bounded memory, upper-bound wall clock
# ---------------------------------------------------------------------------

section("B8  load_legalities bounded memory (the last whole-file load on the "
        "Commit-2 path)")

# A separate ceiling from B5's, and deliberately looser: `load_legalities`
# RETAINS a table (oracle_id -> legalities dict) for every card in the file,
# so its floor is O(distinct cards) where the B5 subject holds nothing at all.
# The claim is not "flat" — it is "bounded by the retained table, not by the
# whole parsed document". The run prints both figures so the margin is visible
# rather than asserted.
LEG_RSS_CEILING = 400_000_000        # 400 MB peak working set
LEG_WALL_CEILING_S = 120.0           # UPPER bound only — never a lower bound

leg_count, leg_peak, leg_wall = run_child("legalities")
print(f"  legalities:      count={leg_count:,} peak_rss={leg_peak / 1e6:.0f} MB "
      f"wall={leg_wall:.1f}s")
check("load_legalities read every record on the large single-line fixture",
      leg_count == n_large, f"{leg_count} vs {n_large}")
check(f"B8 peak RSS on {large_mb:.0f} MB stays under "
      f"{LEG_RSS_CEILING / 1e6:.0f} MB",
      0 < leg_peak < LEG_RSS_CEILING, f"peak={leg_peak / 1e6:.0f} MB")
check(f"B8 wall clock UNDER {LEG_WALL_CEILING_S:.0f}s (upper bound)",
      0 <= leg_wall < LEG_WALL_CEILING_S, f"wall={leg_wall:.1f}s")

# Teeth. A ceiling nothing breaches proves nothing — the same lesson as the
# unwired-timeout finding in the 2026-07 snapshotter lock work, where a
# lower-bound-only assertion passed by waiting longer.
legl_count, legl_peak, legl_wall = run_child("legalities_load")
print(f"  legalities_load: count={legl_count:,} peak_rss={legl_peak / 1e6:.0f} MB "
      f"wall={legl_wall:.1f}s")
check("the committed-before whole-file idiom returns the SAME count "
      "(its defect is memory alone)",
      legl_count == leg_count, f"{legl_count} vs {leg_count}")
check("B8 the committed-before whole-file idiom BREACHES the same ceiling on "
      "the same file (so the ceiling is not vacuous)",
      legl_peak > LEG_RSS_CEILING,
      f"peak={legl_peak / 1e6:.0f} MB vs ceiling {LEG_RSS_CEILING / 1e6:.0f} MB")
if leg_peak > 0 and legl_peak > 0:
    print(f"  peak-RSS ratio before/after = {legl_peak / leg_peak:.1f}x on a "
          f"{large_mb:.0f} MB file ({large_mb / 202.8:.2f}x the real "
          f"oracle_cards.json)")


# ---------------------------------------------------------------------------
# Teardown + verdict
# ---------------------------------------------------------------------------

shutil.rmtree(TMP, ignore_errors=True)

print("\n" + "=" * 72)
if failures:
    print(f"FAIL — {len(failures)} claim(s) failed:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print("PASS — all bulk-iterator claims hold")
sys.exit(0)
