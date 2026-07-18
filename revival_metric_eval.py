#!/usr/bin/env python3
"""
revival_metric_eval.py — Brief C §5 pre-registered evaluation harness.

Runs the extractor on two sets and reports, for each candidate metric:
  * top-20 msh-vs-sos Jaccard overlap (set-invariance) + the overlapping names
  * corr(revival_strength, responsible_new_card_count) (connectivity)
  * the revised top-20 (for Anthony's face-validity review)

FROZEN BARS (agreed 2026-07-18, before any outcome was observed):
  1. Face-validity : revised top-20 >= 60% defensible on Anthony's review
  2. Set-invariance: msh-vs-sos top-20 Jaccard <= 1/2 the current metric's
                     AND <= 0.30; overlapping card names reported
  3. Connectivity  : corr(strength, contributing-card count) <= 0.50
  A miss on ANY leg => STOP and report. Anthony rules (Rule 4).

One `metric=lift` extract per set yields all three rankings: raw_sum_diagnostic
and top_k_edges are computed in stage 1 regardless of the active metric, so the
sum and concentration orderings are derivable from the same rows without
re-scoring. Read-only; writes a JSON report.
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import revival_extractor as rx

TOP_K = 20
BARS = {
    "face_validity_min_defensible_pct": 60,
    "set_invariance_max_ratio_of_current": 0.5,
    "set_invariance_max_absolute": 0.30,
    "max_connectivity_correlation": 0.50,
    "frozen_before_outcomes": True,
}


def rank(rows: list[dict], metric: str, k: int) -> list[dict]:
    """Re-rank already-scored rows by a metric, deterministically."""
    if metric == "sum":
        key = lambda r: (-r["raw_sum_diagnostic"], r["oracle_id"])
        pool = rows
    elif metric == "concentration":
        key = lambda r: (-(r["top_k_edges"][0] if r["top_k_edges"] else 0.0),
                         r["oracle_id"])
        pool = rows
    elif metric == "lift":
        key = lambda r: (-(r["revival_lift"] or 0.0), r["oracle_id"])
        pool = [r for r in rows if r.get("revival_lift") is not None]
    else:
        raise ValueError(metric)
    return sorted(pool, key=key)[:k] if k else sorted(pool, key=key)


def strength_of(r: dict, metric: str) -> float:
    if metric == "sum":
        return r["raw_sum_diagnostic"]
    if metric == "concentration":
        return r["top_k_edges"][0] if r["top_k_edges"] else 0.0
    return r["revival_lift"] or 0.0


def correlation(rows: list[dict], metric: str) -> float | None:
    pool = ([r for r in rows if r.get("revival_lift") is not None]
            if metric == "lift" else rows)
    xs = [strength_of(r, metric) for r in pool]
    ys = [r["responsible_new_card_count"] for r in pool]
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    return statistics.correlation(xs, ys)


def main() -> int:
    data_root = Path(sys.argv[1] if len(sys.argv) > 1 else "C:/dev/the-oracle-mtg")
    snapshot = sys.argv[2] if len(sys.argv) > 2 else "2026-07-18"

    runs = {}
    for set_code in ("msh", "sos"):
        print(f"=== extracting {set_code} ===", file=sys.stderr)
        runs[set_code] = rx.extract(rx.Config(
            target_set=set_code, data_root=data_root, price_snapshot_date=snapshot,
            metric="lift", limit=0, baseline_top_n=0,  # NO truncation
        ))

    current_overlap = rx.top_k_jaccard(
        rank(runs["msh"]["watchlist"], "sum", TOP_K),
        rank(runs["sos"]["watchlist"], "sum", TOP_K), TOP_K)

    report = {
        "frozen_bars": BARS,
        "price_snapshot_date": snapshot,
        "metric_parameters": {
            set_code: runs[set_code]["header"]["metric"] for set_code in runs
        },
        "candidate_pool_sizes": {
            set_code: runs[set_code]["header"]["candidates_after_filter"]
            for set_code in runs
        },
        "population_note": (
            "Baseline is computed for EVERY candidate (baseline_top_n=0), so all "
            "three metrics are ranked and correlated over the identical, complete "
            "population. An earlier run truncated to the top 500 by raw sum; that "
            "window excluded 20 of 20 of the true lift top-20 and made the "
            "reported correlations range-restriction artifacts."
        ),
        "current_metric_overlap": round(current_overlap, 4),
        "derived_bar_half_of_current": round(current_overlap / 2, 4),
        "candidates": {},
    }

    for metric in ("sum", "lift", "concentration"):
        msh_top = rank(runs["msh"]["watchlist"], metric, TOP_K)
        sos_top = rank(runs["sos"]["watchlist"], metric, TOP_K)
        overlap = rx.top_k_jaccard(msh_top, sos_top, TOP_K)
        names = {r["oracle_id"]: r["name"] for r in msh_top}
        shared = sorted(names[o] for o in
                        ({r["oracle_id"] for r in msh_top}
                         & {r["oracle_id"] for r in sos_top}))
        # DEGENERACY DIAGNOSTICS. A low overlap is only meaningful if the
        # metric actually SEPARATES the top-20. If rank 20 and rank 21 are tied,
        # top-20 membership is decided by the oracle_id tie-break rather than by
        # the metric, and the set-invariance result cannot be trusted.
        # Compute per SET, not msh-only: an earlier version looked at msh alone
        # and so could not see that lift's sos ranking is a single 185-card tied
        # plateau — which is what makes its 0.0 set-invariance overlap vacuous.
        deg_by_set = {}
        for set_code in runs:
            v = [strength_of(r, metric)
                 for r in rank(runs[set_code]["watchlist"], metric, 0)]
            if len(v) > 100 and v[0] > 0:
                deg_by_set[set_code] = {
                    "distinct_values_in_top20": len({round(x, 9) for x in v[:20]}),
                    "largest_tied_run_in_top50": max(
                        (sum(1 for y in v[:50] if abs(y - x) < 1e-9) for x in v[:50]),
                        default=0),
                    "size_of_top_value_plateau": sum(
                        1 for x in v if abs(x - v[0]) < 1e-9),
                    "rank20_over_top": round(v[19] / v[0], 4),
                }
        ranked_all = rank(runs["msh"]["watchlist"], metric, 0)
        vals = [strength_of(r, metric) for r in ranked_all]
        deg = {}
        if len(vals) > 100 and vals[0] > 0:
            deg = {
                "top": round(vals[0], 6),
                "rank20": round(vals[19], 6),
                "rank21": round(vals[20], 6),
                "rank100": round(vals[99], 6),
                "rank20_over_top": round(vals[19] / vals[0], 4),
                "rank100_over_top": round(vals[99] / vals[0], 4),
                "gap_rank20_to_rank21": round(vals[19] - vals[20], 6),
                "tied_at_top20_boundary": (vals[19] - vals[20]) < 1e-6,
                "within_5pct_of_top": sum(1 for v in vals if v >= vals[0] * 0.95),
                # QUANTIZATION: how many DISTINCT values does the top-20 span?
                # 1 means the whole top-20 is a single tied plateau and its
                # membership is decided entirely by the oracle_id tie-break.
                "distinct_values_in_top20": len({round(v, 9) for v in vals[:20]}),
                "largest_tied_run_in_top50": max(
                    (sum(1 for x in vals[:50] if abs(x - v) < 1e-9)
                     for v in vals[:50]), default=0),
            }
        corr = correlation(runs["msh"]["watchlist"], metric)
        # POPULATION CONTROL. `lift` only exists for the top-N by raw sum, so
        # its native correlation is over a restricted population while `sum`'s
        # spans all candidates. Comparing those directly would be the same
        # apples-to-oranges trap that made an earlier audit misread the capped
        # evidence list. Recompute every metric over the IDENTICAL population
        # (the rows lift was actually evaluated on) so the comparison is fair.
        common = [r for r in runs["msh"]["watchlist"]
                  if r.get("revival_lift") is not None]
        corr_common = correlation(common, metric)
        report["candidates"][metric] = {
            "top20_overlap_msh_vs_sos": round(overlap, 4),
            "overlapping_cards": shared,
            "connectivity_correlation": round(corr, 4) if corr is not None else None,
            "connectivity_correlation_common_population": (
                round(corr_common, 4) if corr_common is not None else None),
            "degeneracy": deg,
            "degeneracy_by_set": deg_by_set,
            "common_population_size": len(common),
            "native_population_size": len(
                [r for r in runs["msh"]["watchlist"]
                 if metric != "lift" or r.get("revival_lift") is not None]),
            "passes_overlap_ratio_bar": (
                overlap <= current_overlap * BARS["set_invariance_max_ratio_of_current"]),
            "passes_overlap_absolute_bar": overlap <= BARS["set_invariance_max_absolute"],
            "passes_correlation_bar": (
                corr is not None and corr <= BARS["max_connectivity_correlation"]),
            "msh_top20": [
                {"rank": i, "name": r["name"], "oracle_id": r["oracle_id"],
                 "usd": r["usd"], "strength": round(strength_of(r, metric), 4),
                 "raw_sum": r["raw_sum_diagnostic"],
                 "baseline_support": r.get("baseline_support"),
                 "contributing_cards": r["responsible_new_card_count"],
                 "top_driver": (r["responsible_new_cards"][0]["new_card"]
                                if r["responsible_new_cards"] else None)}
                for i, r in enumerate(msh_top, 1)
            ],
        }

    scored_rows = [r for r in runs["msh"]["watchlist"]
                   if r.get("revival_lift") is not None]
    if len(scored_rows) > 3:
        lifts = [r["revival_lift"] for r in scored_rows]
        bases = [r["baseline_support"] for r in scored_rows]
        raws = [r["raw_sum_diagnostic"] for r in scored_rows]
        inv = [1.0 / (b + 1.0) for b in bases]
        min_base_by_set = {}
        for sc in runs:
            bb = [r["baseline_support"] for r in runs[sc]["watchlist"]
                  if r.get("baseline_support") is not None]
            if bb:
                min_base_by_set[sc] = round(min(bb), 4)
        report["lift_composition"] = {
            "corr_lift_vs_inverse_baseline": round(statistics.correlation(lifts, inv), 4),
            "corr_lift_vs_raw_sum": round(statistics.correlation(lifts, raws), 4),
            "corr_raw_sum_vs_baseline": round(statistics.correlation(raws, bases), 4),
            "min_baseline": round(min(bases), 2),
            "min_baseline_by_set": min_base_by_set,
            "note": (
                "If lift tracks 1/baseline far more strongly than it tracks new "
                "support, it is ranking by 'who was least connected before' "
                "rather than 'who gained most' — a degenerate reading of revival. "
                "CORRECTED: the earlier claim that PRIOR 'never binds' was "
                "computed on msh ONLY and is false. See min_baseline_by_set: on "
                "sos the smallest baseline is ~1.0, comparable to PRIOR itself, "
                "and PRIOR is ~20% of the denominator across the whole sos lift "
                "top-20. The guardrail binds materially on the very ranking the "
                "set-invariance leg depends on. It is also conditional on the "
                "min_new_support gate: with the gate off, msh min baseline is "
                "~8.9, where PRIOR is still ~11% of the denominator."
            ),
        }

    for metric, c in report["candidates"].items():
        if metric == "sum":
            continue
        # VERDICT keys off the NATIVE correlation, which is the principled
        # choice. The "common" population (those passing min_new_support) is
        # defined by a LIFT-SPECIFIC guardrail — §3 attaches it to lift and it
        # is applied only in the lift branch. Concentration has no such gate and
        # would rank all candidates in production, so scoring it on the common
        # population would mean borrowing lift's guardrail to pass
        # concentration's bar. Concentration's number is the native one.
        #
        # CORRECTION: an earlier comment here claimed untruncation made native
        # and common coincide. That is true for LIFT ONLY (both 12,418). For sum
        # and concentration native is the full candidate set — see the
        # native_population_size / common_population_size fields.
        c["VERDICT"] = ("PASS (both machine legs; face-validity still Anthony's)"
                        if (c["passes_overlap_ratio_bar"]
                            and c["passes_overlap_absolute_bar"]
                            and c["passes_correlation_bar"])
                        else "FAIL")

    # §3 permits concentration as "the single strongest edge OR the mean of the
    # top-k". Only k=1 was ever measured, leaving the design space unexhausted —
    # which would have made a STOP verdict an untested-alternatives stop rather
    # than an earned negative. Sweep k over the full stored range.
    sweep = {}
    for k in range(1, rx.MAX_CONCENTRATION_K + 1):
        def sk(r, _k=k):
            e = r["top_k_edges"][:_k]
            return sum(e) / len(e) if e else 0.0
        tops = {}
        for sc in runs:
            tops[sc] = sorted(runs[sc]["watchlist"],
                              key=lambda r: (-sk(r), r["oracle_id"]))[:TOP_K]
        xs = [sk(r) for r in runs["msh"]["watchlist"]]
        ys = [r["responsible_new_card_count"] for r in runs["msh"]["watchlist"]]
        c = (statistics.correlation(xs, ys)
             if len(set(xs)) > 1 and len(set(ys)) > 1 else None)
        sweep[k] = {
            "correlation": round(c, 4) if c is not None else None,
            "top20_overlap": round(rx.top_k_jaccard(tops["msh"], tops["sos"], TOP_K), 4),
            "passes_correlation_bar": c is not None and c <= BARS["max_connectivity_correlation"],
        }
    report["concentration_k_sweep"] = {
        "sweep": sweep,
        "any_k_passes_correlation_bar": any(v["passes_correlation_bar"]
                                            for v in sweep.values()),
        "note": ("Exhausts Brief C §3's free parameter for concentration. If no k "
                 "clears the bar, the §3 design space is closed and a STOP is an "
                 "EARNED negative rather than an untested-alternatives stop."),
    }

    out = Path("revival_metric_eval_results.json")
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")

    print(f"\ncurrent (sum) msh-vs-sos top-20 overlap = {current_overlap:.4f}"
          f"  -> half-bar = {current_overlap/2:.4f}, absolute bar = 0.30")
    for metric, c in report["candidates"].items():
        print(f"\n--- {metric} ---")
        print(f"  overlap={c['top20_overlap_msh_vs_sos']:.4f}  "
              f"corr(native,n={c['native_population_size']})={c['connectivity_correlation']}  "
              f"corr(common,n={c['common_population_size']})="
              f"{c['connectivity_correlation_common_population']}  "
              f"{c.get('VERDICT','(baseline)')}")
        print(f"  overlapping: {c['overlapping_cards']}")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
