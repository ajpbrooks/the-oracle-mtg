#!/usr/bin/env python3
"""
ppr_backtest.py -- PPR price-instrumentation & scoring harness (Workstream 1, v1).

Brief:    ppr_price_instrumentation_code_kickoff_2026-07-19.md (Anthony-ratified §8)
Findings: ppr_backtest_s3_findings.md (the §3 investigation this is built on)

READ-ONLY INSTRUMENT. This module reads exactly two things: `price_history.sqlite`
(always via a `file:...?mode=ro` URI) and a watchlist JSON. It does NOT read
Scryfall bulk or the synergy graphs -- baseline pools arrive as plain lists of
oracle_id, which is what keeps this module pure and unit-testable. The bulk/graph
loading lives in `ppr_power_table_run.py`. Nothing is written back to the archive,
and no sealed-pipeline module is imported or modified.

=============================================================================
WHAT THIS CAN AND CANNOT TELL YOU  (brief §2 -- read before trusting a number)
=============================================================================
THE ARCHIVE'S EXTENT IS MEASURED, NOT STATED HERE. This banner used to name a
date range and a day count; it was written when the archive held four days and
was still asserting that when it held forty-two. Every emitted artifact now
derives its own coverage sentence from the archive's actual MIN/MAX snapshot
range (`archive_coverage_note`), including whether the requested window fits
inside it. Read the caveat in the artifact.

Short windows are a separate matter from short archives, and the two were
conflated by the sentence this replaced: a window can sit entirely inside the
archive and STILL have no resolution, because most cards move exactly 0.00%
over a few days. `power_table`'s `interpretation` block measures that
separately. This module is the instrument; the archive is what the instrument
was built and sanity-checked against. Real reads come
from the forward drops (Hobbit, Reality Fracture). Do NOT produce a thesis
verdict from the current archive -- §4E exists precisely so that any future
"edge" claim is stated as *"beats the resampled B-random null at the
pre-registered percentile,"* never as *"it went up."*

Correctness is proven in `tests/test_ppr_backtest.py` on SYNTHETIC temp-SQLite
fixtures with hand-computed answers -- never against the live archive.

=============================================================================
TWO LANDMINES (do not re-introduce)
=============================================================================
1. `usd = 0.5` IS A REAL PRICE, not a sentinel. 84-90 rows/day are genuine
   fifty-cent cards (the count drifts daily, which a fallback constant would
   not). ONLY `NULL` means "no data". Nothing here special-cases 0.5.
2. SCORING REGIME. Anything that reads pipeline scores must pin the regime --
   a warm vs cold `llm_cache_stage1.sqlite` changes pipeline output. v1 is pure
   price arithmetic and reads NO pipeline scores, so it is regime-independent
   BY CONSTRUCTION; `signal_strength` arrives as data in the watchlist JSON.
   If a future version reads pipeline scores, it must record the regime.

=============================================================================
§3.2 WINDOW-DELTA CONTRACT (Anthony-ratified 2026-07-19)
=============================================================================
tolerance = 3 days, BOTH endpoints. Resolution is BACKWARD-ONLY: the most
recent snapshot with a non-NULL `usd` in `[target - tolerance, target]`.
Never forward -- forward-snapping at t0 leaks post-drop information into the
pre-drop baseline, and at t1 silently lengthens the settle window; both bias
toward flattering the thesis. NULL is a gap, never a value, never zero-filled,
never imputed. An unresolved endpoint DROPS the card (`measurable=False`) into
a reason-coded census that is reported alongside every metric -- a metric over
a silently shrunken denominator is the failure mode this contract prevents.

Determinism: all sampling is seeded (`random.Random(seed)`); iteration order is
sorted everywhere. Same inputs + seed -> byte-identical output.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import random
import sqlite3
import statistics
import sys
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

# --------------------------------------------------------------------------
# Defaults. §8.2: PROVISIONAL and NON-BINDING -- starting points only. The §4E
# power table is the instrument that REVISES them; the operating thresholds get
# frozen off that table before the first pre-registered run. These are one grid
# point, not the go/no-go line. Every one is a parameter, never a magic constant.
# --------------------------------------------------------------------------
DEFAULT_REL_THRESHOLD = 0.50    # +50%
DEFAULT_ABS_FLOOR = 1.00        # $1.00
DEFAULT_K = 20
DEFAULT_SETTLE_DAYS = 21
DEFAULT_TOLERANCE_DAYS = 3      # §3.2, Anthony-ratified
DEFAULT_SEED = 20260719
DEFAULT_BOOTSTRAP_R = 2000

# §4E grid span -- brief amendment 2026-07-19 per findings §3.6. ABS floors MUST
# reach well below $1.00: on a sub-$3 universe the ABS floor, not REL, does the
# work (91.8% of the pool is sub-$1), so a $1.00-only grid would report a
# near-empty achievable region and hide it behind a plausible-looking number.
POWER_GRID_ABS = (0.10, 0.25, 0.50, 0.75, 1.00)
POWER_GRID_REL = (0.25, 0.50, 1.00, 2.00)

# The `p0`-FLOOR dimension (R2 reproducibility brief §1a, 2026-08-27). The same
# joint bar re-evaluated on the sub-pool priced at or above a floor at t0.
#
# WHY IT IS COMMITTED CODE AND NOT A HELPER SCRIPT. Both R2 runs -- Cowork's
# cross-check and Code's -- computed these columns OUT OF BAND with uncommitted
# helpers. The pre-registration's primary bar (50% ^ $0.25 with p0 >= $0.50) is
# frozen off a null that lives in that grid, so as it stood Commit 2 would
# pre-register a threshold against a figure nobody could regenerate from the
# repo. On readout day "where did that number come from?" must not answer "a
# script that no longer exists" (D-2026-08-27-8).
#
# `None` = no floor, and it is FIRST on purpose: the unfloored row is what the
# floored rows have to be read against.
POWER_GRID_P0_FLOORS: tuple[float | None, ...] = (None, 0.50, 1.00)

# The four bars the pre-registration actually names. A SUBSET of the full
# REL x ABS grid, deliberately -- crossing the floor dimension with all 20 cells
# would triple the table and bury the four that carry a decision.
POWER_GRID_FLOOR_BARS = ((0.25, 0.10), (0.50, 0.25), (1.00, 0.25), (1.00, 0.50))

# Drop reasons (§3.2 clause 3). Stable strings -- tests and reports key on them.
REASON_NO_T0 = "no_t0"
REASON_NO_T1 = "no_t1"
REASON_DEGENERATE = "degenerate_window"
REASON_NONPOSITIVE_T0 = "nonpositive_t0"


# ==========================================================================
# §4A -- Price-series accessor
# ==========================================================================

def connect_readonly(db_path: str | Path) -> sqlite3.Connection:
    """Open the archive READ-ONLY. Any write attempt raises, by construction."""
    uri = f"file:{Path(db_path).as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _parse_date(d: str) -> _dt.date:
    return _dt.date.fromisoformat(d)


def price_at(conn: sqlite3.Connection,
             oracle_id: str,
             target_date: str,
             tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
    """
    §3.2 contract. Resolve `oracle_id`'s price AT OR BEFORE `target_date`, within
    `tolerance_days`, requiring a non-NULL `usd`.

    Returns {"resolved": bool, "price": float|None, "resolved_date": str|None,
             "gap_days": int|None}.

    BACKWARD-ONLY by construction: the SQL upper bound is `target_date` itself,
    so no future row can ever be selected. `usd IS NOT NULL` is what makes NULL a
    gap rather than a value -- a present-but-NULL row is skipped exactly like an
    absent one, and is never coerced to 0.
    """
    if tolerance_days < 0:
        raise ValueError("tolerance_days must be >= 0")
    lo = (_parse_date(target_date) - _dt.timedelta(days=tolerance_days)).isoformat()
    row = conn.execute(
        "SELECT snapshot_date, usd FROM price_history "
        "WHERE oracle_id = ? AND usd IS NOT NULL "
        "AND snapshot_date <= ? AND snapshot_date >= ? "
        "ORDER BY snapshot_date DESC LIMIT 1",
        (oracle_id, target_date, lo),
    ).fetchone()
    if row is None:
        return {"resolved": False, "price": None, "resolved_date": None, "gap_days": None}
    resolved_date, usd = row
    gap = (_parse_date(target_date) - _parse_date(resolved_date)).days
    return {"resolved": True, "price": float(usd),
            "resolved_date": resolved_date, "gap_days": gap}


def price_series(conn: sqlite3.Connection, oracle_id: str) -> list[tuple[str, float | None]]:
    """Full ordered (snapshot_date, usd) series for one card. NULLs preserved as
    None -- callers must not read them as zero."""
    return [(d, None if u is None else float(u)) for d, u in conn.execute(
        "SELECT snapshot_date, usd FROM price_history WHERE oracle_id = ? "
        "ORDER BY snapshot_date", (oracle_id,))]


def archive_span(conn: sqlite3.Connection) -> dict[str, Any]:
    """
    What the archive ACTUALLY holds: first and last `snapshot_date`, the span
    between them in days, and how many distinct snapshot dates fall inside it.

    EXISTS BECAUSE A HARDCODED `4` OUTLIVED THE FACT IT DESCRIBED. `power_table`'s
    caveat and `ppr_power_table_run`'s provenance both carried the literal `4`,
    written when the archive held four days. The archive now spans 42, and the
    committed R2 artifact -- the one the pre-registration's primary bar is frozen
    off -- was disclaiming itself into meaninglessness with a false statement,
    which a reader (future Anthony, the validator, Grok on a review pass) could
    quote verbatim and correctly conclude the table supports nothing
    (D-2026-08-27-9).

    `span_days` is MAX - MIN, so a single-snapshot archive reports 0, not 1.
    `snapshot_count` is reported ALONGSIDE it because the two are different
    facts: a 42-day span holding 33 snapshots has gaps, and a caveat quoting
    only the span would hide them.

    Returns None endpoints on an empty archive rather than inventing dates --
    the caller must be able to tell "no snapshots" from "a zero-length span".
    """
    row = conn.execute(
        "SELECT MIN(snapshot_date), MAX(snapshot_date), "
        "COUNT(DISTINCT snapshot_date) FROM price_history").fetchone()
    lo, hi, n = row if row else (None, None, 0)
    if not lo or not hi:
        return {"first_snapshot": None, "last_snapshot": None,
                "span_days": None, "snapshot_count": 0}
    return {"first_snapshot": lo, "last_snapshot": hi,
            "span_days": (_parse_date(hi) - _parse_date(lo)).days,
            "snapshot_count": int(n or 0)}


def archive_coverage_note(span: dict[str, Any], drop_date: str,
                          window_days: int) -> str:
    """
    One DERIVED sentence: does the archive actually cover [t0, t0 + window]?

    Shared by every note that describes the archive to a reader. FOUR places in
    this module asserted a four-day archive: the power table's caveat (the one
    D-2026-08-27-9 ruled on, and the one that reached the committed R2
    artifact), `compare_to_null`'s note, `reprint_sanity_check`'s note, and
    `main`'s --help epilog. All four were written against the same four-day
    archive and all four were false once it spanned 42 days. Fixing one and
    leaving three would have left the identical false statement reachable
    through a different artifact, so the three that CAN be derived now share
    this function -- one place to go stale instead of three. (The epilog cannot:
    argparse builds it before any database is open, so it asserts no span at
    all and points the reader at the artifact.)

    The distinction that matters is COVERAGE, not length: if the requested
    interval lies inside the snapshot range, both endpoints are real
    observations. This deliberately says nothing about whether the HORIZON has
    RESOLUTION -- a separate property, reported separately in the power table's
    `interpretation` block. Conflating the two is how the old sentence managed
    to be wrong and reassuring at once.
    """
    t1 = (_parse_date(drop_date) + _dt.timedelta(days=window_days)).isoformat()
    lo, hi = span.get("first_snapshot"), span.get("last_snapshot")
    if not lo or not hi:
        return "The archive holds NO snapshots at all, so this describes nothing."
    where = (f"The archive spans {span['span_days']} days "
             f"({lo} .. {hi}, {span['snapshot_count']} snapshots)")
    if lo <= drop_date and t1 <= hi:
        return (where + f" and the {window_days}-day window {drop_date} -> {t1} "
                "lies INSIDE it, so both endpoints are real observations rather "
                "than an extrapolation.")
    return (where + f", which does NOT cover the {window_days}-day window "
            f"{drop_date} -> {t1}, so this is instrument calibration and "
            "supports no verdict.")


def power_table_caveat(span: dict[str, Any], drop_date: str,
                       window_days: int) -> str:
    """
    The power table's self-description, DERIVED from what the archive holds.

    Never a hardcoded sentence. The one this replaced ("With a 4-day archive
    ... supports no verdict") survived the archive growing to 42 days and
    shipped inside the committed R2 artifact -- the provenance defect ruled in
    D-2026-08-27-9. `ppr_power_table_run`'s own comment already said a hardcoded
    provenance string "would lie precisely when it mattered most"; this is what
    makes that comment true.

    The distinction that matters is COVERAGE, not length: does the requested
    [t0, t0 + window] interval lie inside the archive's snapshot range? If it
    does, both endpoints are real observations and the null is a real
    window-length null. If it does not, the table calibrates the instrument and
    nothing more. Note this deliberately says nothing about whether the HORIZON
    has resolution -- that is a separate property, reported separately in
    `interpretation`, and conflating the two is how the old caveat managed to be
    both wrong and reassuring at once.
    """
    note = archive_coverage_note(span, drop_date, window_days)
    head = "Null estimated on the archive's own B-random pool. "
    if "INSIDE" not in note:
        return head + note
    return (head + note + " It remains a null over THIS archive's universe -- "
            "a base rate for this pool over this window, not a general market "
            "null.")


# ==========================================================================
# §4B -- Movers
# ==========================================================================

def delta(conn: sqlite3.Connection,
          oracle_id: str,
          t0: str,
          window_days: int = DEFAULT_SETTLE_DAYS,
          tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
    """
    Price change for one card over [t0, t0 + window_days], under the §3.2 contract.

    Always reports `abs_change` ALONGSIDE `pct_change` -- never pct alone. On a
    universe where the median card is $0.23, percent change on a tiny denominator
    is the penny-stock trap (brief §10): a $0.02 -> $0.06 move is +200% and four
    cents. The pair is the honest unit; the ABS floor (§4C) is what disarms it.

    `measurable=False` carries a `reason` and NEVER a number -- pct/abs stay None
    so an unmeasurable card cannot be silently averaged in as a zero move.
    """
    if window_days <= 0:
        raise ValueError("window_days must be > 0")
    t1 = (_parse_date(t0) + _dt.timedelta(days=window_days)).isoformat()
    a = price_at(conn, oracle_id, t0, tolerance_days)
    b = price_at(conn, oracle_id, t1, tolerance_days)

    out: dict[str, Any] = {
        "oracle_id": oracle_id,
        "t0_requested": t0, "t0_resolved": a["resolved_date"], "t0_gap_days": a["gap_days"],
        "t1_requested": t1, "t1_resolved": b["resolved_date"], "t1_gap_days": b["gap_days"],
        "t0_price": a["price"], "t1_price": b["price"],
        "abs_change": None, "pct_change": None,
        "measurable": False, "reason": None,
    }
    if not a["resolved"]:
        out["reason"] = REASON_NO_T0
        return out
    if not b["resolved"]:
        out["reason"] = REASON_NO_T1
        return out
    # Clause 4: both endpoints snapping to the same row would score a guaranteed
    # 0.00% move -- a fabricated data point, not a measurement.
    if a["resolved_date"] == b["resolved_date"]:
        out["reason"] = REASON_DEGENERATE
        return out
    # Clause 5: pct is undefined at t0 <= 0. Unreachable on today's archive
    # (min usd = 0.01), but the division must not be reachable regardless.
    if a["price"] <= 0:
        out["reason"] = REASON_NONPOSITIVE_T0
        return out

    out["abs_change"] = b["price"] - a["price"]
    out["pct_change"] = (b["price"] - a["price"]) / a["price"]
    out["measurable"] = True
    return out


def movers_report(conn: sqlite3.Connection,
                  oracle_ids: Iterable[str],
                  t0: str,
                  window_days: int = DEFAULT_SETTLE_DAYS,
                  tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
    """
    Ranked movers over a candidate set, plus the drop census.

    Ranking is by pct DESC with `oracle_id` as the tiebreak, so equal-percent
    cards order deterministically rather than by dict/DB iteration accident.
    """
    rows, dropped = [], []
    for oid in sorted(set(oracle_ids)):
        d = delta(conn, oid, t0, window_days, tolerance_days)
        (rows if d["measurable"] else dropped).append(d)
    rows.sort(key=lambda r: (-r["pct_change"], r["oracle_id"]))

    census: dict[str, int] = {}
    for d in dropped:
        census[d["reason"]] = census.get(d["reason"], 0) + 1
    return {
        "t0": t0, "window_days": window_days, "tolerance_days": tolerance_days,
        "n_requested": len(set(oracle_ids)),
        "n_measurable": len(rows), "n_dropped": len(dropped),
        "drop_census": dict(sorted(census.items())),
        "movers": rows, "dropped": dropped,
    }


# ==========================================================================
# §4C -- Hit classifier
# ==========================================================================

def is_hit(pct_change: float | None,
           abs_change: float | None,
           rel_threshold: float = DEFAULT_REL_THRESHOLD,
           abs_floor: float = DEFAULT_ABS_FLOOR) -> bool:
    """
    `hit = pct >= REL_THRESHOLD AND abs >= ABS_FLOOR` -- the JOINT constraint.

    Boundaries are INCLUSIVE on both arms (>=), so a card landing exactly on a
    threshold hits. Unmeasurable (None) is never a hit -- and never an error
    either; it is simply excluded upstream by `measurable`.
    """
    if pct_change is None or abs_change is None:
        return False
    return pct_change >= rel_threshold and abs_change >= abs_floor


# ==========================================================================
# Aggregate metrics (§6)
# ==========================================================================

def precision_at_k(hits: Sequence[bool], k: int) -> float | None:
    """
    Share of hits among the top-k RANKED rows. None if the list is empty --
    NOT 0.0, which would read as "we measured, and it was zero".

    NOTE the denominator is `len(top)`, i.e. min(k, len(hits)) -- a watchlist
    with fewer than k measurable cards is scored over what it actually has.
    That makes it NOT directly comparable to a null drawn at a fixed k. Use
    `effective_k()` and pass the result to the bootstrap, which is what
    `compare_to_null` does; never compare a short watchlist to a k-sized null.
    """
    if not hits:
        return None
    top = list(hits)[:k]
    return sum(1 for h in top if h) / len(top)


def effective_k(n_measurable: int, k: int) -> int:
    """The k actually used by `precision_at_k` = min(k, n). The null MUST be
    drawn at this k or the two statistics are different quantities."""
    return min(k, n_measurable)


def median_uplift(pct_changes: Sequence[float]) -> float | None:
    """Median realized pct move. None on empty (see `precision_at_k`)."""
    return statistics.median(pct_changes) if pct_changes else None


def _rank_with_ties(xs: Sequence[float]) -> list[float]:
    """Average ranks (1-based), ties share their mean rank -- the correction
    Spearman needs when a watchlist has equal signal strengths."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for t in range(i, j + 1):
            ranks[order[t]] = avg
        i = j + 1
    return ranks


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """
    Spearman rank correlation, tie-corrected (Pearson on average ranks).

    Hand-rolled because scipy is not a dependency of this project. Returns None
    when undefined -- fewer than 2 points, or either side constant (a flat
    series has zero rank variance, so correlation is undefined, NOT 0.0).
    """
    if len(xs) != len(ys):
        raise ValueError("spearman: length mismatch")
    n = len(xs)
    if n < 2:
        return None
    rx, ry = _rank_with_ties(xs), _rank_with_ties(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    dx = sum((r - mx) ** 2 for r in rx)
    dy = sum((r - my) ** 2 for r in ry)
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy) ** 0.5


# ==========================================================================
# §4D -- Watchlist scorer
# ==========================================================================

def load_watchlist(path: str | Path,
                   signal_field: str | None = None) -> list[dict[str, Any]]:
    """
    Load a watchlist JSON: either `{"watchlist": [...]}` (the `revival_extractor`
    artifact) or a bare list. Each row needs `oracle_id` + a signal field.

    The brief calls the field `signal_strength`; the extractor actually emits
    `revival_strength`. Rather than guess, both are accepted -- and if a row
    carries NEITHER, that is an error, not a silent 0.0 (a zeroed signal would
    quietly destroy the Spearman result).
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data["watchlist"] if isinstance(data, dict) else data
    candidates = [signal_field] if signal_field else ["signal_strength", "revival_strength"]
    out = []
    for i, r in enumerate(rows):
        if "oracle_id" not in r:
            raise ValueError(f"watchlist row {i} has no oracle_id")
        for f in candidates:
            if f and f in r:
                out.append({"oracle_id": r["oracle_id"], "name": r.get("name"),
                            "signal_strength": float(r[f])})
                break
        else:
            raise ValueError(
                f"watchlist row {i} ({r.get('name')}) has no signal field; "
                f"tried {candidates}")
    return out


def load_oracle_id_list(path: str | Path) -> list[str]:
    """
    Load a human-supplied baseline list (B-obvious per §5, or B-reprint).

    Accepts a bare JSON list of oracle_id strings, a list of objects carrying
    `oracle_id`, or {"oracle_ids": [...]} / {"cards": [...]}. §5 is explicit
    that the module SCORES B-obvious and must not try to infer what is
    "obvious" -- so this is a loader with no selection logic of any kind.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        # RAISE on an unrecognized shape rather than defaulting to []. A silent
        # empty list surfaces downstream as "no measurable B-random cards",
        # misattributing a malformed-input error to an empty archive -- the same
        # silent-empty conflation this module fixes elsewhere.
        for key in ("oracle_ids", "cards"):
            if key in data:
                data = data[key]
                break
        else:
            raise ValueError(
                f"{path}: object has no 'oracle_ids' or 'cards' key (found "
                f"{sorted(data)[:6]}); pass a list, or an object with one of "
                f"those keys")
    out = []
    for i, row in enumerate(data):
        if isinstance(row, str):
            out.append(row)
        elif isinstance(row, dict) and "oracle_id" in row:
            out.append(row["oracle_id"])
        else:
            raise ValueError(f"row {i} has no oracle_id: {row!r}")
    return out


def score_watchlist(conn: sqlite3.Connection,
                    watchlist: Sequence[dict[str, Any]],
                    drop_date: str,
                    window_days: int = DEFAULT_SETTLE_DAYS,
                    k: int = DEFAULT_K,
                    rel_threshold: float = DEFAULT_REL_THRESHOLD,
                    abs_floor: float = DEFAULT_ABS_FLOOR,
                    tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
    """
    Score a pre-registered watchlist (§6): per-card move + hit, precision@K,
    median uplift, and Spearman(signal_strength, realized pct).

    Watchlist ORDER IS PRESERVED as given -- it is a pre-registered ranking, and
    re-sorting it here would silently redefine precision@K into a different
    (and flattering) quantity.
    """
    scored, dropped = [], []
    for row in watchlist:
        d = delta(conn, row["oracle_id"], drop_date, window_days, tolerance_days)
        d["name"] = row.get("name")
        d["signal_strength"] = row["signal_strength"]
        if d["measurable"]:
            d["hit"] = is_hit(d["pct_change"], d["abs_change"], rel_threshold, abs_floor)
            scored.append(d)
        else:
            dropped.append(d)

    census: dict[str, int] = {}
    for d in dropped:
        census[d["reason"]] = census.get(d["reason"], 0) + 1
    pcts = [d["pct_change"] for d in scored]
    return {
        "drop_date": drop_date, "window_days": window_days, "k": k,
        "rel_threshold": rel_threshold, "abs_floor": abs_floor,
        "tolerance_days": tolerance_days,
        "n_watchlist": len(watchlist), "n_measurable": len(scored),
        "n_dropped": len(dropped), "drop_census": dict(sorted(census.items())),
        "precision_at_k": precision_at_k([d["hit"] for d in scored], k),
        "median_uplift": median_uplift(pcts),
        "hit_rate": (sum(1 for d in scored if d["hit"]) / len(scored)) if scored else None,
        "spearman_signal_vs_move": spearman(
            [d["signal_strength"] for d in scored], pcts),
        "cards": scored, "dropped": dropped,
    }


def score_pool(conn: sqlite3.Connection,
               oracle_ids: Sequence[str],
               drop_date: str,
               window_days: int = DEFAULT_SETTLE_DAYS,
               rel_threshold: float = DEFAULT_REL_THRESHOLD,
               abs_floor: float = DEFAULT_ABS_FLOOR,
               tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
    """Baseline scorer (B-random / B-obvious / B-reprint) -- no ranking, so no
    precision@K; median uplift + hit rate + the drop census."""
    pcts, abss, hits, dropped = [], [], [], []
    for oid in sorted(set(oracle_ids)):
        d = delta(conn, oid, drop_date, window_days, tolerance_days)
        if d["measurable"]:
            pcts.append(d["pct_change"])
            abss.append(d["abs_change"])
            hits.append(is_hit(d["pct_change"], d["abs_change"], rel_threshold, abs_floor))
        else:
            dropped.append(d)
    census: dict[str, int] = {}
    for d in dropped:
        census[d["reason"]] = census.get(d["reason"], 0) + 1
    return {
        "n_requested": len(set(oracle_ids)), "n_measurable": len(pcts),
        "n_dropped": len(dropped), "drop_census": dict(sorted(census.items())),
        "median_uplift": median_uplift(pcts),
        "hit_rate": (sum(hits) / len(hits)) if hits else None,
        # Both series are returned so a caller can re-classify at a different
        # (REL, ABS) without re-reading the archive -- and so the JOINT
        # constraint can be re-applied, which needs abs as well as pct.
        "pct_changes": pcts,
        "abs_changes": abss,
    }


# ==========================================================================
# §4E -- Null distribution / power estimator  (the §0 payload)
# ==========================================================================

def bootstrap_null(pool_pcts: Sequence[float],
                   pool_hits: Sequence[bool],
                   k: int = DEFAULT_K,
                   r: int = DEFAULT_BOOTSTRAP_R,
                   seed: int = DEFAULT_SEED) -> dict[str, Any]:
    """
    Resample R size-k watchlists from the B-random pool WITHOUT replacement
    within a draw (a real watchlist cannot list the same card twice), to get the
    null distributions of precision@k and median uplift.

    This is the whole point of the module (§0): it turns "it went up" into
    "it beat the resampled null at percentile P". Seeded -> byte-identical.
    """
    if len(pool_pcts) != len(pool_hits):
        raise ValueError("bootstrap_null: pool length mismatch")
    n = len(pool_pcts)
    if n == 0:
        raise ValueError("bootstrap_null: empty pool")
    if k > n:
        raise ValueError(f"bootstrap_null: k={k} exceeds pool size {n}")
    rng = random.Random(seed)
    idx = list(range(n))
    precs, ups = [], []
    for _ in range(r):
        draw = rng.sample(idx, k)
        precs.append(sum(1 for i in draw if pool_hits[i]) / k)
        ups.append(statistics.median([pool_pcts[i] for i in draw]))
    precs.sort()
    ups.sort()
    return {
        "k": k, "r": r, "seed": seed, "pool_size": n,
        "null_hit_rate": sum(1 for h in pool_hits if h) / n,
        "precision_at_k_null": _dist(precs),
        "median_uplift_null": _dist(ups),
        "_precisions": precs, "_uplifts": ups,
    }


def _dist(sorted_xs: Sequence[float]) -> dict[str, float]:
    return {"mean": sum(sorted_xs) / len(sorted_xs),
            "p50": _pctl(sorted_xs, 50), "p90": _pctl(sorted_xs, 90),
            "p95": _pctl(sorted_xs, 95), "p99": _pctl(sorted_xs, 99),
            "max": sorted_xs[-1]}


def _pctl(sorted_xs: Sequence[float], p: float) -> float:
    """
    Index-rounding percentile on an already-sorted sequence: the value at
    index round(p/100 * (n-1)). Deterministic and interpolation-free, so a
    percentile is always an OBSERVED value, never a synthetic average.

    This is numpy's `method="nearest"`, NOT textbook nearest-rank
    (`ceil(p/100 * n)`). They diverge by one at even n: at p50, n=20 this
    returns 0-indexed position 10, while textbook nearest-rank gives 1-indexed
    rank 10 == 0-indexed position 9. Named accurately so nobody assumes the
    textbook definition when reconciling against another tool. Note also that
    Python's `round` is banker's rounding, so a .5 index ties to even: at n=22,
    p50 gives index 10, not 11.
    """
    if not sorted_xs:
        raise ValueError("_pctl: empty")
    i = int(round((p / 100.0) * (len(sorted_xs) - 1)))
    return sorted_xs[min(max(i, 0), len(sorted_xs) - 1)]


def percentile_of(sorted_xs: Sequence[float], value: float) -> float:
    """Share of the null at or below `value` -- where an observed result lands.
    This is the number an edge claim is expressed in."""
    if not sorted_xs:
        raise ValueError("percentile_of: empty")
    return sum(1 for x in sorted_xs if x <= value) / len(sorted_xs) * 100.0


# The floor inversion, stated once. Referenced by `p0_floor_grid`, carried on
# the returned dict, and rendered into the emitted .txt -- because the brief is
# right that a reader meeting it cold reads it as a sign error and reaches for a
# fix. It has to travel WITH the numbers, not live only in a docstring.
P0_FLOOR_INVERSION_NOTE = (
    "A p0 floor RAISES nullHit, and that is arithmetic, not a bug. A joint REL AND ABS bar can only be cleared from t0 >= ABS/REL on a bare-threshold move, so the UNFLOORED pool is diluted with cards priced too low to ever qualify. Removing them shrinks the denominator faster than the numerator and the base rate goes UP. Do not 'correct' the sign."
)


def p0_floor_grid(base: Sequence[dict[str, Any]],
                  bars: Sequence[tuple[float, float]] = POWER_GRID_FLOOR_BARS,
                  floors: Sequence[float | None] = POWER_GRID_P0_FLOORS,
                  ) -> list[dict[str, Any]]:
    """
    The `p0`-floor dimension: each joint (REL, ABS) bar re-evaluated on the
    sub-pool priced at or above a `p0` floor at t0.

    PURE. Takes the ALREADY-COMPUTED measurable deltas as plain data, so it adds
    no archive I/O to `power_table` (the deltas are computed once per card and
    reused, exactly as the cell grid does) and is unit-testable with no sqlite
    at all.

    Per cell: `pool_n` (measurable cards at or above the floor), `hits`, and
    `null_hit_rate = hits / pool_n`. A floor that empties the pool reports
    `pool_n = 0` and `null_hit_rate = None` -- never 0.0, which would read as
    "we measured, and nothing hit" (the same empty-vs-zero distinction
    `precision_at_k` makes).

    The floor is applied INCLUSIVELY (`t0_price >= floor`), matching `is_hit`'s
    inclusive boundaries and `structurally_eligible`'s `>= need_t0`, so a card
    sitting exactly on $0.50 is inside the $0.50 floor.

    !! A p0 floor RAISES nullHit, and that is arithmetic, not a bug. A joint REL AND ABS bar can only be cleared from t0 >= ABS/REL on a bare-threshold move, so the UNFLOORED pool is diluted with cards priced too low to ever qualify. Removing them shrinks the denominator faster than the numerator and the base rate goes UP. Do not 'correct' the sign.
    """
    out: list[dict[str, Any]] = []
    for floor in floors:
        sub = [d for d in base if floor is None or d["t0_price"] >= floor]
        for rel, absf in bars:
            hits = sum(1 for d in sub
                       if is_hit(d["pct_change"], d["abs_change"], rel, absf))
            out.append({
                "p0_floor": floor,
                "rel_threshold": rel,
                "abs_floor": absf,
                "pool_n": len(sub),
                "hits": hits,
                "null_hit_rate": (hits / len(sub)) if sub else None,
                "min_t0_for_bare_threshold_hit": (absf / rel) if rel > 0
                                                 else float("inf"),
            })
    return out


def power_table(conn: sqlite3.Connection,
                pool: Sequence[str],
                drop_date: str,
                window_days: int = DEFAULT_SETTLE_DAYS,
                ks: Sequence[int] = (10, 20),
                rels: Sequence[float] = POWER_GRID_REL,
                abss: Sequence[float] = POWER_GRID_ABS,
                r: int = DEFAULT_BOOTSTRAP_R,
                seed: int = DEFAULT_SEED,
                tolerance_days: int = DEFAULT_TOLERANCE_DAYS,
                floor_bars: Sequence[tuple[float, float]] = POWER_GRID_FLOOR_BARS,
                p0_floors: Sequence[float | None] = POWER_GRID_P0_FLOORS,
                ) -> dict[str, Any]:
    """
    §4E power table -- the artifact the §6 go/no-go numbers get frozen off.

    For each (REL, ABS, K) cell: the null hit-rate, the null precision@K and
    median-uplift distributions, and `required_uplift_margin` = the 95th-null-
    percentile median uplift. Read it as: *"to claim GO at this K and n, the
    watchlist must beat B-random median uplift by at least M."*

    Each cell applies the JOINT `REL ∧ ABS` constraint (brief §4E as amended
    2026-07-19). They are NOT independent axes: on a sub-$3 universe a $0.20
    card tripling clears +200% but not a $1.00 floor, so sweeping them
    separately would overstate the achievable region. `structurally_eligible`
    makes that visible per cell -- the share of the pool that COULD hit on a
    bare-threshold move (t0 >= ABS/REL). When that share is tiny, the cell is
    measuring "did an expensive card move", not the thesis.

    IMPORTANT ASYMMETRY -- the two null statistics do not depend on the same
    things, and conflating them misleads a threshold choice:
      * the null PRECISION@K distribution depends on (REL, ABS, K), because
        thresholds decide what counts as a hit;
      * the null MEDIAN-UPLIFT distribution depends on K ALONE. Median uplift
        is computed from realized pct moves, which no threshold touches. So
        `required_uplift_margin` is CONSTANT across every (REL, ABS) at a given
        K, and a reader must not select a threshold cell by comparing it.
    It is therefore computed ONCE PER K and reported both in a separate
    `uplift_null_by_k` block and (for convenience) on each cell, flagged as
    K-only. NOTE this does not reduce the number of bootstrap runs -- the
    per-cell precision null still runs once per cell, and the by-K loop ADDS
    one run per K (40 -> 42 on the committed grid). What it removes is the
    redundant CONSUMPTION of a distribution, and the false impression that
    the margin varies by threshold.

    Price deltas are computed ONCE per card and reused across all cells; only
    the classification changes per cell. Every cell uses the SAME seed, so the
    resampled index sets are identical across cells -- a deliberate paired
    comparison, not an oversight.

    TWO BLOCKS ADDED 2026-08-27 (R2 reproducibility brief §1a/§1b):

      * `p0_floor_grid` -- the floor dimension the pre-registration's primary
        bar depends on. It rides on the SAME delta pass, which is why it lives
        here rather than in a second function that would re-walk the archive.
      * `archive` + a DERIVED `caveat` -- the table now states what the archive
        actually holds instead of a literal `4` written when it held four days.

    Neither touches a single existing cell value: `cells`, `uplift_null_by_k`
    and every number in them are computed exactly as before. That invariance is
    the point -- the R2 numbers of record must not move because a provenance
    string got fixed -- and it is pinned by the `--window 3` reproduction canary.
    """
    span = archive_span(conn)
    base, dropped = [], []
    for oid in sorted(set(pool)):
        d = delta(conn, oid, drop_date, window_days, tolerance_days)
        (base if d["measurable"] else dropped).append(d)
    if not base:
        raise ValueError("power_table: no measurable cards in pool")

    census: dict[str, int] = {}
    for d in dropped:
        census[d["reason"]] = census.get(d["reason"], 0) + 1

    pcts = [d["pct_change"] for d in base]
    t0s = [d["t0_price"] for d in base]

    # Descriptive only -- neither value enters a cell, a null or a threshold.
    # They exist because `ppr_power_table_run`'s `interpretation` warnings used
    # to ASSERT them ("~57% of cards move exactly 0.00% over 3 days"), which was
    # measured once on a 3-day run and then emitted verbatim into the 21-day R2
    # artifact of record. Same defect as the archive span: a number that was true
    # when written, printed long after it stopped being (D-2026-08-27-9).
    n_flat = sum(1 for p in pcts if p == 0.0)

    # Median-uplift null: K-ONLY (see the asymmetry note above). Computed once
    # per K with a threshold-independent hit vector, then reused.
    # The hit vector passed here is a required argument but IRRELEVANT to the
    # result: bootstrap_null derives median uplift from `pcts` alone. Any hit
    # vector gives the same distribution, which is precisely WHY the margin is
    # threshold-independent. (Mutating this vector, or reverting to the old
    # per-cell thresholded call, are therefore EQUIVALENT mutants -- they change
    # no value. Recorded so a future reader does not mistake that for a test gap.)
    uplift_by_k: dict[int, dict[str, Any]] = {}
    for k in ks:
        if k > len(base):
            continue
        nb_k = bootstrap_null(pcts, [False] * len(pcts), k=k, r=r, seed=seed)
        uplift_by_k[k] = nb_k["median_uplift_null"]

    cells = []
    for rel in rels:
        for absf in abss:
            hits = [is_hit(d["pct_change"], d["abs_change"], rel, absf) for d in base]
            need_t0 = absf / rel if rel > 0 else float("inf")
            elig = sum(1 for p in t0s if p >= need_t0)
            for k in ks:
                if k > len(base):
                    cells.append({
                        "rel_threshold": rel, "abs_floor": absf, "k": k,
                        "skipped": f"k exceeds measurable pool ({len(base)})"})
                    continue
                nb = bootstrap_null(pcts, hits, k=k, r=r, seed=seed)
                cells.append({
                    "rel_threshold": rel, "abs_floor": absf, "k": k,
                    "null_hit_rate": nb["null_hit_rate"],
                    "min_t0_for_bare_threshold_hit": need_t0,
                    "structurally_eligible": elig,
                    "structurally_eligible_share": elig / len(base),
                    "null_precision_at_k_p95": nb["precision_at_k_null"]["p95"],
                    # K-only quantities, repeated per cell for convenience.
                    # DO NOT select a (REL, ABS) cell by comparing these.
                    "null_median_uplift_p50": uplift_by_k[k]["p50"],
                    "required_uplift_margin": uplift_by_k[k]["p95"],
                    "required_uplift_margin_depends_on": "k_only",
                })
    return {
        "drop_date": drop_date, "window_days": window_days,
        "tolerance_days": tolerance_days, "seed": seed, "r": r,
        "pool_requested": len(set(pool)), "pool_measurable": len(base),
        "pool_dropped": len(dropped), "drop_census": dict(sorted(census.items())),
        # MEASURED, for the interpretation warnings to quote rather than recall.
        "pool_flat_count": n_flat,
        "pool_flat_share": n_flat / len(base),
        "grid_rel": list(rels), "grid_abs": list(abss), "grid_k": list(ks),
        "uplift_null_by_k": {str(k): v for k, v in sorted(uplift_by_k.items())},
        "uplift_null_note": ("The median-uplift null depends on K ALONE -- no "
                             "threshold enters it. required_uplift_margin is "
                             "therefore identical across every (REL, ABS) at a "
                             "given K; do not choose a threshold cell by it."),
        "seed_note": ("The same seed is used for every cell, so all cells "
                      "resample identical index sets -- a deliberate paired "
                      "comparison across the grid."),
        "cells": cells,
        # The floor dimension, off the same delta pass. `bars` is echoed so the
        # artifact records WHICH four bars were crossed with the floors rather
        # than leaving a reader to infer it from the rows present.
        "p0_floor_grid": p0_floor_grid(base, bars=floor_bars, floors=p0_floors),
        "p0_floor_grid_bars": [list(b) for b in floor_bars],
        "p0_floor_grid_floors": list(p0_floors),
        "p0_floor_grid_note": P0_FLOOR_INVERSION_NOTE,
        # What the archive actually holds, and a caveat DERIVED from it.
        "archive": span,
        "caveat": power_table_caveat(span, drop_date, window_days),
    }


# ==========================================================================
# §4D/§4E composition -- the edge claim, assembled
# ==========================================================================

def compare_to_null(conn: sqlite3.Connection,
                    watchlist_result: dict[str, Any],
                    b_random: Sequence[str],
                    drop_date: str,
                    b_obvious: Sequence[str] | None = None,
                    window_days: int = DEFAULT_SETTLE_DAYS,
                    r: int = DEFAULT_BOOTSTRAP_R,
                    seed: int = DEFAULT_SEED,
                    tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
    """
    THE EDGE CLAIM, assembled end to end (brief §4D + §4E + §5 + §6).

    This is the function the module exists for. Everything else produces one
    half of a comparison; this joins them, so a result is stated as
    *"beat the resampled B-random null at percentile P"* rather than
    *"went up"*. Without it a caller has to hand-assemble the number, which
    is exactly how an un-nulled "it went up" claim gets made by accident.

    Produces:
      - the observed watchlist precision@K and median uplift;
      - median-uplift DELTAS vs B-random and (if supplied) vs B-obvious --
        §4D/§6 ask for uplift *vs* the baselines, not the watchlist's own
        uplift in isolation, which is uninterpretable on its own;
      - the null distributions, and the observed values' PERCENTILE against
        them, which is the pre-registered form of the claim.

    SAMPLE-SIZE MATCHING (correctness trap, and it bites the two statistics at
    DIFFERENT sizes -- getting this half-right is worse than not doing it):
      * precision@K is computed over the top `effective_k` = min(k, n) rows, so
        its null must be drawn at `effective_k`. A watchlist with 12 measurable
        cards scored "precision@20" is really precision@12, and comparing that
        to a 20-card null compares two different statistics.
      * median uplift is computed over ALL n measurable cards, not the top k.
        Its null must therefore be drawn at `n_measurable`. Drawing it at k
        would compare an n-sample median against a distribution of k-sample
        medians -- different spread, so the percentile would be wrong in a way
        that looks perfectly reasonable.
    The drop census makes short watchlists routine, so neither is a corner case.
    """
    obs_hits = [c["hit"] for c in watchlist_result["cards"]]
    k_req = watchlist_result["k"]
    k_eff = effective_k(len(obs_hits), k_req)
    rel = watchlist_result["rel_threshold"]
    absf = watchlist_result["abs_floor"]

    rnd = score_pool(conn, b_random, drop_date, window_days, rel, absf, tolerance_days)
    # `None` means "not supplied"; an EMPTY list means "supplied but empty",
    # which is a different situation and must not silently read the same.
    obv = (score_pool(conn, b_obvious, drop_date, window_days, rel, absf,
                      tolerance_days) if b_obvious else None)
    if b_obvious is not None and len(b_obvious) == 0:
        out_b_obvious_note = "b_obvious supplied but empty"
    else:
        out_b_obvious_note = None

    out: dict[str, Any] = {
        "drop_date": drop_date, "window_days": window_days,
        "k_requested": k_req, "k_effective": k_eff,
        "rel_threshold": rel, "abs_floor": absf, "seed": seed, "r": r,
        "observed": {
            "precision_at_k": watchlist_result["precision_at_k"],
            "median_uplift": watchlist_result["median_uplift"],
            "hit_rate": watchlist_result["hit_rate"],
            "n_measurable": watchlist_result["n_measurable"],
            "n_dropped": watchlist_result["n_dropped"],
        },
        "baselines": {
            "b_random": {"median_uplift": rnd["median_uplift"],
                         "hit_rate": rnd["hit_rate"],
                         "n_measurable": rnd["n_measurable"],
                         "n_dropped": rnd["n_dropped"]},
        },
    }
    if out_b_obvious_note:
        out["b_obvious_note"] = out_b_obvious_note
    if obv is not None:
        out["baselines"]["b_obvious"] = {
            "median_uplift": obv["median_uplift"], "hit_rate": obv["hit_rate"],
            "n_measurable": obv["n_measurable"], "n_dropped": obv["n_dropped"]}

    # §4D/§6: uplift VS the baselines. None-safe -- a missing side yields None,
    # never a silent 0.0 that would read as "no difference measured".
    w_up = watchlist_result["median_uplift"]
    out["median_uplift_vs_b_random"] = (
        None if (w_up is None or rnd["median_uplift"] is None)
        else w_up - rnd["median_uplift"])
    out["median_uplift_vs_b_obvious"] = (
        None if (obv is None or w_up is None or obv["median_uplift"] is None)
        else w_up - obv["median_uplift"])

    # Two nulls at two sample sizes -- see the SAMPLE-SIZE MATCHING note above.
    n_obs = len(obs_hits)
    out["n_for_uplift_null"] = n_obs
    if rnd["n_measurable"] == 0 or k_eff == 0:
        out["null"] = None
        out["unavailable_reason"] = "no measurable B-random cards, or k_effective == 0"
        return out
    if k_eff > rnd["n_measurable"] or n_obs > rnd["n_measurable"]:
        out["null"] = None
        out["unavailable_reason"] = (
            f"B-random pool ({rnd['n_measurable']} measurable) is smaller than "
            f"the draw needed: k_effective={k_eff}, n_for_uplift_null={n_obs}")
        return out

    pool_hits = [is_hit(p, a, rel, absf)
                 for p, a in zip(rnd["pct_changes"], rnd["abs_changes"])]
    # Precision null at k_effective.
    nb_p = bootstrap_null(rnd["pct_changes"], pool_hits, k=k_eff, r=r, seed=seed)
    # Uplift null at n_measurable. Reuses the same draw when the two sizes
    # coincide, so nothing is recomputed in the common short-watchlist case.
    nb_u = (nb_p if n_obs == k_eff
            else bootstrap_null(rnd["pct_changes"], pool_hits, k=n_obs, r=r,
                                seed=seed))
    out["null"] = {
        "k_for_precision": k_eff, "n_for_uplift": n_obs,
        "r": r, "seed": seed, "pool_size": nb_p["pool_size"],
        "null_hit_rate": nb_p["null_hit_rate"],
        "precision_at_k_null": nb_p["precision_at_k_null"],
        "median_uplift_null": nb_u["median_uplift_null"],
    }
    out["percentile_vs_null"] = {
        "precision_at_k": (None if watchlist_result["precision_at_k"] is None
                           else percentile_of(nb_p["_precisions"],
                                              watchlist_result["precision_at_k"])),
        "median_uplift": (None if w_up is None
                          else percentile_of(nb_u["_uplifts"], w_up)),
    }
    # DERIVED, for the same reason power_table's caveat is: this note used to
    # end "On a 4-day archive this is instrument calibration and supports no
    # verdict", which stopped being true the moment the archive outgrew four
    # days -- and it is emitted into the edge-claim artifact, where a reader
    # would quote it (D-2026-08-27-9, same defect, second instance).
    out["note"] = ("Percentiles are the share of the resampled null at or below "
                   "the observed value. An edge claim is a percentile, not a "
                   "direction. "
                   + archive_coverage_note(archive_span(conn), drop_date,
                                           window_days))
    return out


# ==========================================================================
# §4F -- B-reprint sanity check
# ==========================================================================

def reprint_sanity_check(conn: sqlite3.Connection,
                         reprint_ids: Sequence[str],
                         watchlist_result: dict[str, Any],
                         drop_date: str,
                         window_days: int = DEFAULT_SETTLE_DAYS,
                         rel_threshold: float = DEFAULT_REL_THRESHOLD,
                         abs_floor: float = DEFAULT_ABS_FLOOR,
                         tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
    """
    §4F: score the reprint set and check it behaves as the spec predicts.

    Reprints typically FALL (supply increases). If the watchlist looks like the
    reprint set, the "signal" is probably tracking set-membership or general
    drift rather than revival -- a cheap, early red flag.

    `inverted_signal_flag` is raised when watchlist median uplift <= reprint
    median uplift. It is a FLAG, not a verdict: wherever most cards move exactly
    0.00% over the window -- which is what a short horizon looks like -- ties are
    the norm and this will fire on noise. Read it as "look here".

    The emitted `note` reports the archive's ACTUAL coverage of the window
    rather than the hardcoded "on a 4-day archive" it used to carry: the third
    of four instances of the D-2026-08-27-9 provenance defect in this module.
    """
    rep = score_pool(conn, reprint_ids, drop_date, window_days,
                     rel_threshold, abs_floor, tolerance_days)
    w_up = watchlist_result.get("median_uplift")
    r_up = rep.get("median_uplift")
    inverted = (w_up is not None and r_up is not None and w_up <= r_up)
    return {
        "reprint": rep,
        "watchlist_median_uplift": w_up,
        "reprint_median_uplift": r_up,
        "reprints_fell_as_predicted": (r_up < 0) if r_up is not None else None,
        "inverted_signal_flag": inverted,
        "note": ("Flag, not verdict. "
                 + archive_coverage_note(archive_span(conn), drop_date,
                                         window_days)
                 + " Ties are the norm wherever most cards move exactly "
                 "0.00% over the window, so this can fire on noise."),
    }


# ==========================================================================
# Baseline pool construction (§5 / findings §3.5)
# ==========================================================================

def build_b_random_pool(conn: sqlite3.Connection,
                        t0: str,
                        first_printing: dict[str, str],
                        legalities: dict[str, dict[str, str]],
                        graph_nodes: set[str] | None,
                        price_ceiling: float = 3.00,
                        min_age_days: int = 730,
                        formats: Sequence[str] = ("commander", "legacy", "vintage", "modern"),
                        graph_filter: bool = True,
                        ) -> list[str]:
    """
    Deterministic B-random pool: cheap + eternal-playable + old (+ in-graph), at `t0`.

    `first_printing` MUST come from `min(released_at)` over paper printings in
    `default-cards.json`. Do NOT pass `oracle_cards.json`'s `released_at`: that
    is the REPRESENTATIVE printing's date, so Lightning Bolt reads as released
    2026-06-26, and filtering on it excludes cards BECAUSE they were reprinted --
    biasing the pool away from the frequently-reprinted eternal staples that are
    the revival-candidate class itself (findings §3.5).

    `graph_nodes` is a plain set of oracle_ids -- since 2026-07-20 it comes from
    the committed `synergy_node_manifest.json`, NOT from unpickling sealed
    graphs. This module imports nothing from the sealed substrate.

    `graph_filter` (default True = the historical behaviour) toggles the
    in-graph restriction. Turning it OFF matters going forward: the watchlist is
    now human/Grok-curated rather than graph-derived, so when a real watchlist
    is scored the null must be drawn from the watchlist's ACTUAL universe. A
    graph-restricted null against a non-graph-derived watchlist would compare
    two different populations. Default-on preserves today's numbers.

    With `graph_filter=True`, `graph_nodes` MUST be a non-empty set -- passing
    None or an empty set raises rather than silently yielding an empty pool,
    which would make every downstream null a null over nothing.

    The pool is rebuilt per `t0` by design -- membership shifts day to day, so
    caching "the" pool across dates would silently mix universes.
    """
    if graph_filter and not graph_nodes:
        raise ValueError(
            "build_b_random_pool: graph_filter=True requires a non-empty "
            "graph_nodes set (load it from synergy_node_manifest.json via "
            "export_synergy_node_manifest.load_manifest), or pass "
            "graph_filter=False to build the pool without the graph restriction")
    cutoff = (_parse_date(t0) - _dt.timedelta(days=min_age_days)).isoformat()
    out = []
    for oid, usd in conn.execute(
            "SELECT oracle_id, usd FROM price_history WHERE snapshot_date = ? "
            "AND usd IS NOT NULL", (t0,)):
        if usd >= price_ceiling:
            continue
        if graph_filter and oid not in graph_nodes:
            continue
        leg = legalities.get(oid)
        if not leg or not any(leg.get(f) == "legal" for f in formats):
            continue
        fp = first_printing.get(oid)
        if not fp or fp > cutoff:
            continue
        out.append(oid)
    return sorted(out)


# ==========================================================================
# Reporting
# ==========================================================================

def format_movers_table(report: dict[str, Any], limit: int = 25) -> str:
    L = [f"MOVERS  t0={report['t0']}  window={report['window_days']}d  "
         f"tolerance={report['tolerance_days']}d",
         f"  requested={report['n_requested']}  measurable={report['n_measurable']}  "
         f"dropped={report['n_dropped']}  census={report['drop_census'] or '{}'}",
         "",
         f"  {'name':<34} {'t0':>8} {'t1':>8} {'abs':>8} {'pct':>9}  gaps"]
    for r in report["movers"][:limit]:
        L.append(f"  {(r.get('name') or r['oracle_id'][:8]):<34} "
                 f"{r['t0_price']:>8.2f} {r['t1_price']:>8.2f} "
                 f"{r['abs_change']:>+8.2f} {r['pct_change']:>+8.1%}  "
                 f"{r['t0_gap_days']}/{r['t1_gap_days']}")
    if len(report["movers"]) > limit:
        L.append(f"  ... {len(report['movers']) - limit} more")
    return "\n".join(L)


def format_watchlist_table(res: dict[str, Any], limit: int = 30) -> str:
    def f(x, spec=".4f"):
        return "n/a" if x is None else format(x, spec)
    L = [f"WATCHLIST SCORE  drop={res['drop_date']}  window={res['window_days']}d  "
         f"K={res['k']}",
         f"  thresholds: pct>={res['rel_threshold']:.0%} AND abs>=${res['abs_floor']:.2f} "
         f"(PROVISIONAL -- see the power table)",
         f"  n={res['n_watchlist']}  measurable={res['n_measurable']}  "
         f"dropped={res['n_dropped']}  census={res['drop_census'] or '{}'}",
         f"  precision@{res['k']} = {f(res['precision_at_k'])}   "
         f"hit_rate = {f(res['hit_rate'])}",
         f"  median_uplift = {f(res['median_uplift'])}   "
         f"spearman(signal, move) = {f(res['spearman_signal_vs_move'])}",
         "",
         f"  {'#':>3} {'name':<32} {'signal':>10} {'t0':>7} {'t1':>7} "
         f"{'abs':>8} {'pct':>9} hit"]
    for i, c in enumerate(res["cards"][:limit], 1):
        L.append(f"  {i:>3} {(c.get('name') or c['oracle_id'][:8]):<32} "
                 f"{c['signal_strength']:>10.3f} {c['t0_price']:>7.2f} "
                 f"{c['t1_price']:>7.2f} {c['abs_change']:>+8.2f} "
                 f"{c['pct_change']:>+8.1%} {'YES' if c['hit'] else '.'}")
    return "\n".join(L)


def format_edge_claim(res: dict[str, Any]) -> str:
    """Render the composed §4D/§4E claim. Percentiles first -- they ARE the
    claim; the raw observed numbers alone are what §0 warns against."""
    def f(x, spec=".4f"):
        return "n/a" if x is None else format(x, spec)
    o = res["observed"]
    L = [f"EDGE CLAIM  drop={res['drop_date']}  window={res['window_days']}d",
         f"  thresholds: pct>={res['rel_threshold']:.0%} AND "
         f"abs>=${res['abs_floor']:.2f}   seed={res['seed']}  R={res['r']}",
         f"  watchlist: measurable={o['n_measurable']} dropped={o['n_dropped']}"
         f"  k_requested={res['k_requested']} k_effective={res['k_effective']}",
         ""]
    def _tail(lines):
        # Baseline deltas and the b_obvious note are valid on EVERY path,
        # including the null-unavailable one -- they are computed before the
        # null is attempted. Rendering them only on the happy path would repeat
        # the exists-but-does-not-bind-on-all-paths shape this fix was for.
        lines += [f"  median uplift vs B-random: "
                  f"{f(res['median_uplift_vs_b_random'], '+.4f')}",
                  f"  median uplift vs B-obvious: "
                  f"{f(res['median_uplift_vs_b_obvious'], '+.4f')}"]
        if res.get("b_obvious_note"):
            lines.append(f"  !! {res['b_obvious_note']}")
        return lines

    if res.get("null") is None:
        L.append(f"  NULL UNAVAILABLE: {res.get('unavailable_reason')}")
        return "\n".join(_tail(L))
    n = res["null"]
    p = res["percentile_vs_null"]
    L += [f"  {'statistic':<22} {'observed':>10} {'null p50':>10} "
          f"{'null p95':>10} {'percentile':>11}",
          f"  {'precision@k':<22} {f(o['precision_at_k']):>10} "
          f"{f(n['precision_at_k_null']['p50']):>10} "
          f"{f(n['precision_at_k_null']['p95']):>10} "
          f"{f(p['precision_at_k'], '.1f'):>10}%",
          f"  {'median uplift':<22} {f(o['median_uplift']):>10} "
          f"{f(n['median_uplift_null']['p50']):>10} "
          f"{f(n['median_uplift_null']['p95']):>10} "
          f"{f(p['median_uplift'], '.1f'):>10}%",
          "",
          f"  null hit rate: {f(n['null_hit_rate'])}   "
          f"pool: {n['pool_size']}   "
          f"draws: precision@{n['k_for_precision']}, uplift@{n['n_for_uplift']}",
          ]
    L = _tail(L)
    L += ["", f"  !! {res['note']}"]
    return "\n".join(L)


def format_power_table(pt: dict[str, Any]) -> str:
    L = [f"POWER TABLE  drop={pt['drop_date']}  window={pt['window_days']}d  "
         f"seed={pt['seed']}  R={pt['r']}",
         f"  pool: requested={pt['pool_requested']} measurable={pt['pool_measurable']} "
         f"dropped={pt['pool_dropped']}  census={pt['drop_census'] or '{}'}",
         f"  !! {pt['caveat']}",
         "",
         f"  {'REL':>6} {'ABS':>7} {'K':>4} {'nullHit':>9} {'minT0':>7} "
         f"{'elig%':>7} {'nullP@K.p95':>12} {'reqMargin':>11}"]
    for c in pt["cells"]:
        if "skipped" in c:
            L.append(f"  {c['rel_threshold']:>5.0%} {c['abs_floor']:>7.2f} "
                     f"{c['k']:>4}  SKIPPED: {c['skipped']}")
            continue
        L.append(f"  {c['rel_threshold']:>5.0%} {c['abs_floor']:>7.2f} {c['k']:>4} "
                 f"{c['null_hit_rate']:>9.4%} {c['min_t0_for_bare_threshold_hit']:>7.2f} "
                 f"{c['structurally_eligible_share']:>7.1%} "
                 f"{c['null_precision_at_k_p95']:>12.4f} "
                 f"{c['required_uplift_margin']:>+11.4f}")
    L += _format_p0_floor_grid(pt)
    return "\n".join(L)


def _format_p0_floor_grid(pt: dict[str, Any]) -> list[str]:
    """
    Render the `p0`-floor block, one row per (floor, bar), with the inversion
    note attached BELOW the numbers where a reader meets it in the same glance.

    Returns [] when the block is absent, so a power table serialized before
    2026-08-27 still renders. Printing a heading over nothing would read as "the
    grid was computed and came back empty" -- the silent-empty shape this
    project keeps having to design against.
    """
    grid = pt.get("p0_floor_grid")
    if not grid:
        return []
    L = ["", "",
         "  p0-FLOOR GRID -- the pre-registration's bars x a t0 price floor",
         f"  {'p0floor':>8} {'REL':>6} {'ABS':>7} {'poolN':>8} {'hits':>6} "
         f"{'nullHit':>9}"]
    for c in grid:
        floor = "none" if c["p0_floor"] is None else f"${c['p0_floor']:.2f}"
        rate = ("      n/a" if c["null_hit_rate"] is None
                else f"{c['null_hit_rate']:>9.4%}")
        L.append(f"  {floor:>8} {c['rel_threshold']:>5.0%} "
                 f"{c['abs_floor']:>7.2f} {c['pool_n']:>8} {c['hits']:>6} "
                 f"{rate}")
    L += ["",
          "  poolN      measurable cards priced >= the floor at t0 -- the DENOMINATOR.",
          "  hits       cards in that sub-pool clearing this joint (REL AND ABS).",
          "  nullHit    hits / poolN. 'n/a' means the floor emptied the pool, which is",
          "             NOT the same as a measured zero.",
          "",
          f"  !! {P0_FLOOR_INVERSION_NOTE}"]
    return L


# ==========================================================================
# CLI
# ==========================================================================

def _json_default(o: Any) -> Any:
    raise TypeError(f"not JSON-serializable: {type(o)}")


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="PPR price-instrumentation harness (read-only).",
        # Fourth and last instance of the stale-span defect: this epilog read
        # "The live archive holds 4 days" and printed it at every --help long
        # after the archive spanned 42 (D-2026-08-27-9). It cannot be DERIVED --
        # argparse builds the epilog before any database is open -- so it now
        # asserts no span at all and points at the artifact, which measures one.
        # The old sentence is quoted here in a COMMENT, never in a literal, so
        # T22's AST guard stays meaningful.
        epilog="Every emitted artifact states the archive's ACTUAL snapshot "
               "range and whether it covers the requested window; read the "
               "caveat there. This help text deliberately asserts no span.")
    p.add_argument("--db", default="price_history.sqlite")
    p.add_argument("--mode", choices=("movers", "watchlist", "edge"),
                   default="movers",
                   help="edge = the composed §4D/§4E claim (watchlist scored "
                        "AND its percentile against the resampled null)")
    p.add_argument("--t0", required=True, help="start date / drop date YYYY-MM-DD")
    p.add_argument("--window", type=int, default=DEFAULT_SETTLE_DAYS)
    p.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE_DAYS)
    p.add_argument("--watchlist", help="watchlist JSON (mode=watchlist)")
    p.add_argument("--k", type=int, default=DEFAULT_K)
    p.add_argument("--rel", type=float, default=DEFAULT_REL_THRESHOLD)
    p.add_argument("--abs-floor", type=float, default=DEFAULT_ABS_FLOOR)
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--b-random", help="JSON list of B-random oracle_ids "
                                      "(mode=edge)")
    p.add_argument("--b-obvious", help="JSON list of B-obvious oracle_ids "
                                       "(mode=edge, optional)")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--r", type=int, default=DEFAULT_BOOTSTRAP_R)
    p.add_argument("--json-out", help="write the machine-readable result here")
    a = p.parse_args(argv)

    conn = connect_readonly(a.db)
    try:
        if a.mode == "edge":
            if not (a.watchlist and a.b_random):
                p.error("--watchlist and --b-random are required for mode=edge")
            wl = load_watchlist(a.watchlist)
            wres = score_watchlist(conn, wl, a.t0, a.window, a.k,
                                   a.rel, a.abs_floor, a.tolerance)
            res = compare_to_null(
                conn, wres, load_oracle_id_list(a.b_random), a.t0,
                b_obvious=(load_oracle_id_list(a.b_obvious) if a.b_obvious
                           else None),
                window_days=a.window, r=a.r, seed=a.seed,
                tolerance_days=a.tolerance)
            print(format_watchlist_table(wres, a.limit))
            print()
            print(format_edge_claim(res))
            # Persist the per-card rows and drop census too -- mode=watchlist
            # captures them via --json-out, and edge mode must not lose them.
            res = {"edge": res, "watchlist": wres}
        elif a.mode == "watchlist":
            if not a.watchlist:
                p.error("--watchlist is required for mode=watchlist")
            wl = load_watchlist(a.watchlist)
            res = score_watchlist(conn, wl, a.t0, a.window, a.k,
                                  a.rel, a.abs_floor, a.tolerance)
            print(format_watchlist_table(res, a.limit))
        else:
            ids = [r[0] for r in conn.execute(
                "SELECT DISTINCT oracle_id FROM price_history")]
            res = movers_report(conn, ids, a.t0, a.window, a.tolerance)
            print(format_movers_table(res, a.limit))
        if a.json_out:
            Path(a.json_out).write_text(
                json.dumps(res, indent=2, sort_keys=True, default=_json_default),
                encoding="utf-8")
            print(f"\nwrote {a.json_out}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
