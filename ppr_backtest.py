#!/usr/bin/env python3
"""
ppr_backtest.py -- PPR price-instrumentation & scoring harness (Workstream 1, v1).

Brief:    ppr_price_instrumentation_code_kickoff_2026-07-19.md (Anthony-ratified §8)
Findings: ppr_backtest_s3_findings.md (the §3 investigation this is built on)

READ-ONLY INSTRUMENT. This module reads `price_history.sqlite` (always via a
`file:...?mode=ro` URI), Scryfall bulk, and the synergy graphs. It WRITES NOTHING
back to the archive, and it does not import or modify any sealed-pipeline module
(`price_snapshotter.py`, `revival_extractor.py`, `synergy_graph.py` are read as
data sources / not at all -- never mutated).

=============================================================================
WHAT THIS CAN AND CANNOT TELL YOU  (brief §2 -- read before trusting a number)
=============================================================================
The live archive currently holds FOUR consecutive days (2026-07-16 .. 07-19).
**There is no signal in four days.** This module is the instrument; the archive
is what the instrument was built and sanity-checked against. Real reads come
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
    """Share of hits among the top-k RANKED rows. None if the list is empty --
    NOT 0.0, which would read as "we measured, and it was zero"."""
    if not hits:
        return None
    top = list(hits)[:k]
    return sum(1 for h in top if h) / len(top)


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
    pcts, hits, dropped = [], [], []
    for oid in sorted(set(oracle_ids)):
        d = delta(conn, oid, drop_date, window_days, tolerance_days)
        if d["measurable"]:
            pcts.append(d["pct_change"])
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
        "pct_changes": pcts,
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
    """Nearest-rank percentile on an already-sorted sequence. Deterministic and
    interpolation-free, so a percentile is always an observed value."""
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


def power_table(conn: sqlite3.Connection,
                pool: Sequence[str],
                drop_date: str,
                window_days: int = DEFAULT_SETTLE_DAYS,
                ks: Sequence[int] = (10, 20),
                rels: Sequence[float] = POWER_GRID_REL,
                abss: Sequence[float] = POWER_GRID_ABS,
                r: int = DEFAULT_BOOTSTRAP_R,
                seed: int = DEFAULT_SEED,
                tolerance_days: int = DEFAULT_TOLERANCE_DAYS) -> dict[str, Any]:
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

    Price deltas are computed ONCE per card and reused across all cells; only
    the classification changes per cell.
    """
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
                    "null_median_uplift_p50": nb["median_uplift_null"]["p50"],
                    "required_uplift_margin": nb["median_uplift_null"]["p95"],
                })
    return {
        "drop_date": drop_date, "window_days": window_days,
        "tolerance_days": tolerance_days, "seed": seed, "r": r,
        "pool_requested": len(set(pool)), "pool_measurable": len(base),
        "pool_dropped": len(dropped), "drop_census": dict(sorted(census.items())),
        "grid_rel": list(rels), "grid_abs": list(abss), "grid_k": list(ks),
        "cells": cells,
        "caveat": ("Null estimated on the archive's own B-random pool. With a "
                   "4-day archive this calibrates the INSTRUMENT; it is not a "
                   "null estimate for a 21-day metric and supports no verdict."),
    }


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
    median uplift. It is a FLAG, not a verdict: on a 4-day archive with 57% of
    cards moving exactly 0.00% it will fire on noise. Read it as "look here".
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
        "note": ("Flag, not verdict. On a 4-day archive most cards move exactly "
                 "0.00%, so ties are expected and this can fire on noise."),
    }


# ==========================================================================
# Baseline pool construction (§5 / findings §3.5)
# ==========================================================================

def build_b_random_pool(conn: sqlite3.Connection,
                        t0: str,
                        first_printing: dict[str, str],
                        legalities: dict[str, dict[str, str]],
                        graph_nodes: set[str],
                        price_ceiling: float = 3.00,
                        min_age_days: int = 730,
                        formats: Sequence[str] = ("commander", "legacy", "vintage", "modern"),
                        ) -> list[str]:
    """
    Deterministic B-random pool: cheap + eternal-playable + old + in-graph, at `t0`.

    `first_printing` MUST come from `min(released_at)` over paper printings in
    `default-cards.json`. Do NOT pass `oracle_cards.json`'s `released_at`: that
    is the REPRESENTATIVE printing's date, so Lightning Bolt reads as released
    2026-06-26, and filtering on it excludes cards BECAUSE they were reprinted --
    biasing the pool away from the frequently-reprinted eternal staples that are
    the revival-candidate class itself (findings §3.5).

    The pool is rebuilt per `t0` by design -- membership shifts day to day, so
    caching "the" pool across dates would silently mix universes.
    """
    cutoff = (_parse_date(t0) - _dt.timedelta(days=min_age_days)).isoformat()
    out = []
    for oid, usd in conn.execute(
            "SELECT oracle_id, usd FROM price_history WHERE snapshot_date = ? "
            "AND usd IS NOT NULL", (t0,)):
        if usd >= price_ceiling or oid not in graph_nodes:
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
    return "\n".join(L)


# ==========================================================================
# CLI
# ==========================================================================

def _json_default(o: Any) -> Any:
    raise TypeError(f"not JSON-serializable: {type(o)}")


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="PPR price-instrumentation harness (read-only).",
        epilog="The live archive holds 4 days. This calibrates the instrument; "
               "it supports no thesis verdict.")
    p.add_argument("--db", default="price_history.sqlite")
    p.add_argument("--mode", choices=("movers", "watchlist"), default="movers")
    p.add_argument("--t0", required=True, help="start date / drop date YYYY-MM-DD")
    p.add_argument("--window", type=int, default=DEFAULT_SETTLE_DAYS)
    p.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE_DAYS)
    p.add_argument("--watchlist", help="watchlist JSON (mode=watchlist)")
    p.add_argument("--k", type=int, default=DEFAULT_K)
    p.add_argument("--rel", type=float, default=DEFAULT_REL_THRESHOLD)
    p.add_argument("--abs-floor", type=float, default=DEFAULT_ABS_FLOOR)
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--json-out", help="write the machine-readable result here")
    a = p.parse_args(argv)

    conn = connect_readonly(a.db)
    try:
        if a.mode == "watchlist":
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
