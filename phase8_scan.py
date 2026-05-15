"""
Phase 8 §4 — 1D coefficient scans
===================================
Scans three LP coefficient families independently (all other coefficients at
baseline) and reports per-pool target metrics + PASS/FAIL annotations.

Families:
  1. CURVE_PENALTY_WEIGHT   scan: [0.05, 0.10, 0.20, 0.30, 0.50, 1.0, 2.0]
  2. Archetype tier scaling scan: deviation-from-1.0 at [1.0x, 1.5x, 2.0x, 3.0x]
  3. ROLE_BONUS removal     scan: first-tier at [0.50, 1.0, 2.0, 3.0, 4.0]

Baseline LP quality_sums for dual-floor check (§7-B, phase_8_decisions.md):
  Pool_1: 147.04  Pool_2: 134.46  Pool_3: 136.53
  Pool_4: 151.05  Pool_5: 143.09  Pool_6: 145.63
Regression tripwire: 0.95 x baseline.

Per brief §7-C (Option B normalization): Q_raw = 1.0 implicit; coefficients
are expressed as fractions. Numerically identical to raw scan — no rescaling
needed, just interpretive labeling in the report.

Usage:
    python phase8_scan.py              # all three families
    python phase8_scan.py --curve      # curve family only
    python phase8_scan.py --density    # archetype density family only
    python phase8_scan.py --removal    # removal family only
"""

import sys
from copy import deepcopy
from pathlib import Path

import stage3_lp
from stage3_validate import (
    _load_stage2_pools,
    _load_stage3_anchors,
    _build_name_index,
    _score_deck_cards,
    _check_must_include,
    _compute_quality_sum,
    _check_structural,
)
from stage2_archetype_selector import load_pool
from stage3_lp import build_deck

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

STAGE2_PATH = Path("stage2_anchor_pools.json")
STAGE3_PATH = Path("stage3_anchor_pools.json")
POOL_ORDER  = ["Pool_1", "Pool_2", "Pool_3", "Pool_4", "Pool_5", "Pool_6"]

# Dual-floor baselines: post-D2-amendment LP quality_sums from §7.1
BASELINE_LP_QS: dict = {
    "Pool_1": 147.04,
    "Pool_2": 134.46,
    "Pool_3": 136.53,
    "Pool_4": 151.05,
    "Pool_5": 143.09,
    "Pool_6": 145.63,
}
REGRESSION_FACTOR = 0.95

# Baseline tier multipliers (§3a coefficient inventory)
_BASELINE_TIERS: dict = {
    "S":     1.50,
    "A":     1.30,
    "B":     1.15,
    "C":     1.05,
    "noise": 0.95,
}

# Baseline removal schedule (§3a)
_BASELINE_REMOVAL = [(1, 0.50), (2, 0.30), (3, 0.20), (4, 0.10), (5, 0.05)]
# Ratios relative to first tier — preserved across all scan points
_REMOVAL_RATIOS = [b / _BASELINE_REMOVAL[0][1] for _, b in _BASELINE_REMOVAL]


# ---------------------------------------------------------------------------
# Scaling helpers
# ---------------------------------------------------------------------------

def _scale_tiers(scale: float) -> dict:
    """Scale deviations from 1.0 by `scale`. noise deviation stays negative."""
    return {t: round(1.0 + (v - 1.0) * scale, 4) for t, v in _BASELINE_TIERS.items()}


def _scale_removal(first: float) -> list:
    """Return full removal schedule with all tiers scaled proportionally to first."""
    return [(t, round(first * r, 4)) for (t, _), r in zip(_BASELINE_REMOVAL, _REMOVAL_RATIOS)]


def _pf(passed) -> str:
    return "PASS" if passed else "FAIL"


# ---------------------------------------------------------------------------
# Core: run one anchor pool with current module-level constants in stage3_lp
# ---------------------------------------------------------------------------

def _run_one_pool(anchor: dict, stage2_pools: dict) -> dict:
    pool_id   = anchor["pool_id"]
    pool_data = stage2_pools.get(pool_id)
    if pool_data is None:
        return {"pool_id": pool_id, "error": True}

    scored_pool  = load_pool(pool_data["cards"])
    config       = anchor["config_under_test"]
    must_include = anchor.get("must_include", [])
    exp_qs       = anchor.get("expected_quality_sum", 0.0)
    exp_struct   = anchor.get("expected_structural", {})

    result    = build_deck(scored_pool, config, must_include=must_include)
    deck      = result.get("deck", [])
    rationale = result.get("rationale", {})

    name_idx       = _build_name_index(pool_data["cards"])
    scored_by_name = _score_deck_cards(deck, name_idx)

    mi_ok, mi_miss = _check_must_include(deck, must_include)

    lp_qs      = _compute_quality_sum(deck, scored_by_name)
    trip_floor = round(BASELINE_LP_QS.get(pool_id, 0.0) * REGRESSION_FACTOR, 2)
    qs_floor   = max(exp_qs, trip_floor)
    qs_ok      = lp_qs >= qs_floor

    struct = _check_structural(deck, rationale, exp_struct, scored_by_name)

    def _get(name):
        for s in struct:
            if s[0] == name:
                return s[1], s[2], s[3]  # (passed, lp_val, threshold)
        return None, None, None

    c_ok, c_val, c_thr = _get("max_bucket_ratio")
    r_ok, r_val, r_thr = _get("min_removal_count")
    d_ok, d_val, d_thr = _get("min_archetype_density")

    return {
        "pool_id": pool_id,
        "mi_ok":   mi_ok,  "mi_miss": mi_miss,
        "lp_qs":   lp_qs,  "qs_floor": qs_floor, "qs_ok": qs_ok,
        "c_ok":  c_ok,  "c_val":  c_val,  "c_thr":  c_thr,
        "r_ok":  r_ok,  "r_val":  r_val,  "r_thr":  r_thr,
        "d_ok":  d_ok,  "d_val":  d_val,  "d_thr":  d_thr,
    }


def _run_all(anchors: list, stage2_pools: dict) -> list:
    return [_run_one_pool(a, stage2_pools) for a in anchors]


# ---------------------------------------------------------------------------
# Scan families (each restores stage3_lp constants after completion)
# ---------------------------------------------------------------------------

def scan_curve(anchors, stage2_pools, values):
    orig = stage3_lp.CURVE_PENALTY_WEIGHT
    results = {}
    for v in values:
        stage3_lp.CURVE_PENALTY_WEIGHT = v
        results[v] = _run_all(anchors, stage2_pools)
        done = sum(1 for p in POOL_ORDER
                   if any(r["pool_id"] == p for r in results[v]))
        print(f"    curve weight={v}: {done}/6 pools done")
    stage3_lp.CURVE_PENALTY_WEIGHT = orig
    return results


def scan_density(anchors, stage2_pools, scales):
    orig = deepcopy(stage3_lp.ARCHETYPE_TIER_MULTIPLIERS)
    results = {}
    for s in scales:
        stage3_lp.ARCHETYPE_TIER_MULTIPLIERS = _scale_tiers(s)
        results[s] = _run_all(anchors, stage2_pools)
        print(f"    density scale={s}x: 6/6 pools done")
    stage3_lp.ARCHETYPE_TIER_MULTIPLIERS = orig
    return results


def scan_removal(anchors, stage2_pools, firsts):
    orig = list(stage3_lp.ROLE_BONUS_SCHEDULE["removal"])
    results = {}
    for f in firsts:
        stage3_lp.ROLE_BONUS_SCHEDULE["removal"] = _scale_removal(f)
        results[f] = _run_all(anchors, stage2_pools)
        print(f"    removal first={f}: 6/6 pools done")
    stage3_lp.ROLE_BONUS_SCHEDULE["removal"] = orig
    return results


# ---------------------------------------------------------------------------
# Report helpers
# ---------------------------------------------------------------------------

def _pool_res(scan_dict, key, pool_id):
    return next((r for r in scan_dict[key] if r["pool_id"] == pool_id), None)


def _print_mi_qs_section(results, scan_keys, key_label):
    print(f"\nquality_sum dual floor failures (qs < max(anthony_qs, 0.95*baseline)):")
    any_qs = False
    for p in POOL_ORDER:
        for k in scan_keys:
            r = _pool_res(results, k, p)
            if r and not r["qs_ok"]:
                print(f"  {p} {key_label}={k}: lp_qs={r['lp_qs']:.2f} < floor={r['qs_floor']:.2f}")
                any_qs = True
    if not any_qs:
        print("  (none — all pools pass dual floor at every scan point)")

    print(f"\nmust_include failures:")
    any_mi = False
    for p in POOL_ORDER:
        for k in scan_keys:
            r = _pool_res(results, k, p)
            if r and not r["mi_ok"]:
                print(f"  {p} {key_label}={k}: missing {r['mi_miss']}")
                any_mi = True
    if not any_mi:
        print("  (none — 100% satisfied at every scan point)")


# ---------------------------------------------------------------------------
# Report printers
# ---------------------------------------------------------------------------

def print_curve_report(results):
    vals = sorted(results)
    print("\n" + "=" * 78)
    print("SCAN 1: CURVE_PENALTY_WEIGHT")
    print("Target metric: max_bucket_ratio (PASS if <= 1.50)")
    print(f"Baseline: 0.05 | Scan: {vals}")
    print("=" * 78)

    hdr = f"{'Pool':<9}" + "".join(f" {str(v):>9}" for v in vals)
    print(hdr)
    print("-" * len(hdr))
    for p in POOL_ORDER:
        row = f"{p:<9}"
        for v in vals:
            r = _pool_res(results, v, p)
            cell = f"{r['c_val']:.2f}({_pf(r['c_ok'])[0]})" if r else "ERR"
            row += f" {cell:>9}"
        print(row)

    print(f"\nPASS count by scan point (curve sub-gate; 6 pools total):")
    for v in vals:
        n = sum(1 for p in POOL_ORDER
                if (_pool_res(results, v, p) or {}).get("c_ok") is True)
        print(f"  weight={str(v):<5}  {n}/6 PASS")

    _print_mi_qs_section(results, vals, "weight")


def print_density_report(results):
    scales = sorted(results)
    print("\n" + "=" * 78)
    print("SCAN 2: ARCHETYPE_TIER_MULTIPLIERS (deviation scaling)")
    print("Target metric: archetype_synergy_density (PASS if >= 60.0%)")
    print(f"Baseline: 1.0x | Scan: {scales}")
    print("Tier values:")
    for s in scales:
        t = _scale_tiers(s)
        print(f"  {s:.1f}x  S={t['S']:.3f} A={t['A']:.3f} B={t['B']:.3f}"
              f" C={t['C']:.3f} noise={t['noise']:.3f}")
    print("=" * 78)

    hdr = f"{'Pool':<9}" + "".join(f" {str(s)+'x':>12}" for s in scales)
    print(hdr)
    print("-" * len(hdr))
    for p in POOL_ORDER:
        row = f"{p:<9}"
        for s in scales:
            r = _pool_res(results, s, p)
            cell = f"{r['d_val']:.1%}({_pf(r['d_ok'])[0]})" if r else "ERR"
            row += f" {cell:>12}"
        print(row)

    print(f"\nPASS count by scan point (density sub-gate; 6 pools total):")
    for s in scales:
        n = sum(1 for p in POOL_ORDER
                if (_pool_res(results, s, p) or {}).get("d_ok") is True)
        print(f"  scale={s}x  {n}/6 PASS")

    _print_mi_qs_section(results, scales, "scale")


def print_removal_report(results):
    firsts = sorted(results)
    print("\n" + "=" * 78)
    print("SCAN 3: ROLE_BONUS_SCHEDULE['removal'] (first-tier scaling)")
    print("Target metric: removal_eq (PASS if >= pool min_removal_count)")
    print(f"Baseline: 0.50 | Scan: {firsts}")
    print("Schedules:")
    for f in firsts:
        sched = _scale_removal(f)
        print(f"  first={f:.2f}: " + " | ".join(f"t{t}={b}" for t, b in sched))
    print("=" * 78)

    hdr = f"{'Pool':<9} {'target':>7}" + "".join(f" {str(f):>12}" for f in firsts)
    print(hdr)
    print("-" * len(hdr))
    for p in POOL_ORDER:
        thr = None
        for f in firsts:
            r = _pool_res(results, f, p)
            if r and r["r_thr"] is not None:
                thr = r["r_thr"]
                break
        row = f"{p:<9} {str(thr):>7}"
        for f in firsts:
            r = _pool_res(results, f, p)
            cell = f"{r['r_val']:.1f}({_pf(r['r_ok'])[0]})" if r else "ERR"
            row += f" {cell:>12}"
        print(row)

    print(f"\nPASS count by scan point (removal sub-gate; 6 pools total):")
    for f in firsts:
        n = sum(1 for p in POOL_ORDER
                if (_pool_res(results, f, p) or {}).get("r_ok") is True)
        print(f"  first={f:.2f}  {n}/6 PASS")

    _print_mi_qs_section(results, firsts, "first")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    run_curve   = "--density" not in sys.argv and "--removal" not in sys.argv
    run_density = "--curve"   not in sys.argv and "--removal" not in sys.argv
    run_removal = "--curve"   not in sys.argv and "--density" not in sys.argv

    print("Phase 8 §4 — 1D coefficient scans")
    print(f"  Stage2: {STAGE2_PATH}")
    print(f"  Stage3: {STAGE3_PATH}")
    print("Loading anchors...")
    stage2_pools = _load_stage2_pools(STAGE2_PATH)
    anchors      = _load_stage3_anchors(STAGE3_PATH)
    print(f"  {len(anchors)} anchors loaded.\n")

    if run_curve:
        print("Running curve scan (CURVE_PENALTY_WEIGHT)...")
        curve_res = scan_curve(anchors, stage2_pools,
                               [0.05, 0.10, 0.20, 0.30, 0.50, 1.0, 2.0])
        print_curve_report(curve_res)

    if run_density:
        print("\nRunning density scan (ARCHETYPE_TIER_MULTIPLIERS)...")
        density_res = scan_density(anchors, stage2_pools, [1.0, 1.5, 2.0, 3.0])
        print_density_report(density_res)

    if run_removal:
        print("\nRunning removal scan (ROLE_BONUS_SCHEDULE['removal'])...")
        removal_res = scan_removal(anchors, stage2_pools, [0.50, 1.0, 2.0, 3.0, 4.0])
        print_removal_report(removal_res)

    print("\n\n=== DONE ===")


if __name__ == "__main__":
    main()
