"""
stage2_silverquill_experiment.py — lever experiments grounding the §7 recommendation
(brief: stage2_silverquill_overfire_fix_code_kickoff.md). MEASUREMENT-ONLY: monkeypatches
candidate fixes onto the REAL select_archetypes pipeline (no production code changed) and
reports, for each candidate, the 6/6 pick table + the per-engine tag-count regression.

Levers under test (per §3 / §7):
  L1  payoff-conditional fuel — in tag_archetypes, if a declared engine's pool payoff
      count < N, drop every tag that is NOT payoff-anchored (fuel = R2 creature-targeting
      + R3 prepare + R4/R5 flavor; payoff = R1 repartee_payoff). General mechanism;
      currently only SOS Silverquill declares payoff/fuel roles.
  L2  distinctiveness-weighted premium — in _archetype_premium, weight each tagged
      top-23 card by distinctiveness (payoff-anchored = 1.0, fuel = w_fuel) in BOTH the
      depth term and the quality average, so breadth-of-generic-fuel can no longer
      saturate depth or echo avg_top23. Undeclared engines keep baseline behavior
      (=> zero collateral regression on the other four engines).

Run from the worktree root (deterministic rules-fallback regime):
    python stage2_silverquill_experiment.py
"""

import os
import sys
from pathlib import Path
from statistics import mean

os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import json
import stage2_archetype_selector as s2
from role_taxonomy import classify_card, RoleType

POOLS = json.loads(Path("stage2_anchor_pools.json").read_text(encoding="utf-8"))["pools"]
SILVER = "SOS Silverquill Repartee"

# --- engine payoff/fuel role declaration (general mechanism; Silverquill-only for now) ---
PAYOFF_ROLES = {SILVER: {"repartee_payoff"}}   # distinctive identity roles
# All other (non-payoff) roles that fire for a declared engine are "fuel/flavor".

# Saved originals
_ORIG_TAG = s2.tag_archetypes
_ORIG_PREM = s2._archetype_premium

# Per-pool payoff map, populated by the patched tag fn, read by the patched premium:
#   {(archetype, card_name): payoff_anchored_bool}
_POOL_PAYOFF: dict = {}


def _engine_role_fire(card, engine):
    """Return (tier, payoff_fired, tagged) for a card vs an engine."""
    res = classify_card(card.name, card.oracle_text, card.type_line, engine)
    fired = {m.role_name for m in res.roles if m.role_type != RoleType.NONE}
    return res.tier, fired, res.tier != "noise"


def make_patched_tag(N):
    """Patched tag_archetypes implementing L1 (payoff-conditional fuel) at threshold N.
    N = None disables the gate (baseline tag set), used by L2-only candidates."""
    def tag_archetypes(pool):
        global _POOL_PAYOFF
        _POOL_PAYOFF = {}
        tags = {name: set() for name in s2.SOS_ENGINES}
        payoff_names = {a: set() for a in s2.SOS_ENGINES}
        for card in pool:
            if "Land" in card.type_line:
                continue
            for arch, engine in s2.SOS_ENGINES.items():
                if engine is None:
                    continue
                tier, fired, tagged = _engine_role_fire(card, engine)
                payoff_fired = bool(fired & PAYOFF_ROLES.get(arch, set()))
                if tagged:
                    tags[arch].add(card.name)
                    if payoff_fired:
                        payoff_names[arch].add(card.name)
                _POOL_PAYOFF[(arch, card.name)] = payoff_fired
        # L1 gate: for each declared engine, if payoff count < N, keep only
        # payoff-anchored tags (generic fuel stops counting as membership).
        if N is not None:
            for arch in PAYOFF_ROLES:
                if len(payoff_names[arch]) < N:
                    tags[arch] = {n for n in tags[arch] if n in payoff_names[arch]}
        return tags
    return tag_archetypes


def make_patched_premium(w_fuel, target):
    """Patched _archetype_premium implementing L2 (distinctiveness-weighted premium).
    w_fuel = None disables L2 (baseline premium), used by L1-only candidates."""
    def _archetype_premium(top23, archetype_card_names, archetype, allowed_colors):
        in23 = [
            c for c in top23
            if c.name in archetype_card_names
            and (not c.color_identity or set(c.color_identity).issubset(allowed_colors))
        ]
        if not in23:
            return 0.0
        if w_fuel is None or archetype not in PAYOFF_ROLES:
            # baseline behavior (undeclared engines => no regression)
            count = len(in23)
            avg = mean(c.base_quality for c in in23)
            depth = min(1.0, count / s2.ARCHETYPE_DEPTH_TARGET)
            return avg * depth
        weights = [1.0 if _POOL_PAYOFF.get((archetype, c.name), False) else w_fuel for c in in23]
        wsum = sum(weights)
        wavg = sum(w * c.base_quality for w, c in zip(weights, in23)) / wsum
        depth = min(1.0, wsum / target)
        return wavg * depth
    return _archetype_premium


def run_candidate(name, N, w_fuel, target):
    s2.tag_archetypes = make_patched_tag(N)
    s2._archetype_premium = make_patched_premium(w_fuel, target)
    rows = []
    n_hit = 0
    eng_counts = {}
    for p in POOLS:
        pid = p["pool_id"]
        scored = s2.load_pool(p["cards"])
        tags = s2.tag_archetypes(scored)  # for regression table
        eng_counts[pid] = {a: len(tags[a]) for a in s2.SOS_ENGINES if a != "goodstuff"}
        res = s2.select_archetypes(p["cards"], top_n=3)
        top = res[0]
        hit = (sorted(top["main_colors"]) == sorted(p["expected_main_colors"])
               and top["archetype"] == p["expected_archetype"])
        n_hit += hit
        rows.append({
            "pool": pid,
            "expected": f"{''.join(p['expected_main_colors'])} {p['expected_archetype'].split()[1]}",
            "pick": f"{''.join(top['main_colors'])}"
                    f"{'+' + ''.join(top['splash_colors']) if top['splash_colors'] else ''} "
                    f"{top['archetype'].split()[1]}",
            "viab": top["viability_score"],
            "hit": hit,
        })
    # restore
    s2.tag_archetypes = _ORIG_TAG
    s2._archetype_premium = _ORIG_PREM
    return {"name": name, "N": N, "w_fuel": w_fuel, "target": target,
            "n_hit": n_hit, "rows": rows, "eng_counts": eng_counts}


def print_candidate(c):
    cfg = f"N={c['N']} w_fuel={c['w_fuel']} target={c['target']}"
    print(f"\n{'='*78}\n{c['name']}  ({cfg})  ->  {c['n_hit']}/6\n{'-'*78}")
    print(f"  {'pool':7} {'expected':14} {'#1 pick':18} {'viab':>6}  match")
    for r in c["rows"]:
        print(f"  {r['pool']:7} {r['expected']:14} {r['pick']:18} {r['viab']:6.2f}  "
              f"{'HIT' if r['hit'] else 'miss'}")


def print_regression(baseline, cand):
    """Per-engine tag-count diff: baseline vs candidate (should change ONLY Silverquill)."""
    print(f"\n  per-engine tag-count regression ({cand['name']} vs baseline) "
          f"[L=Lorehold P=Prismari Q=Quandrix S=Silverquill W=Witherbloom]:")
    engs = ["SOS Lorehold Flashback", "SOS Prismari Opus", "SOS Quandrix Increment",
            SILVER, "SOS Witherbloom Lifegain"]
    abbr = {"SOS Lorehold Flashback": "L", "SOS Prismari Opus": "P",
            "SOS Quandrix Increment": "Q", SILVER: "S", "SOS Witherbloom Lifegain": "W"}
    for pid in [p["pool_id"] for p in POOLS]:
        cells = []
        for e in engs:
            b = baseline["eng_counts"][pid][e]
            n = cand["eng_counts"][pid][e]
            mark = f"{abbr[e]}:{b}" if b == n else f"{abbr[e]}:{b}->{n}"
            cells.append(mark)
        print(f"    {pid}: " + "  ".join(cells))


def main():
    candidates = [
        ("C0_baseline",   None, None, None),
        ("C1_L1_N2",      2,    None, None),
        ("C2_L1_N3",      3,    None, None),
        ("C3_L2only_w20", None, 0.20, 5),
        ("C4_L2only_w35", None, 0.35, 5),
        ("C5_L1N2_L2w20", 2,    0.20, 5),
        ("C6_L1N2_L2w35", 2,    0.35, 5),
        ("C7_L1N3_L2w20", 3,    0.20, 5),
        ("REC_L1N2_L2w50", 2,   0.50, 5),   # the recommended 5/6 setting (see _diag_sweep.py)
    ]
    results = [run_candidate(*c) for c in candidates]
    baseline = results[0]
    for c in results:
        print_candidate(c)
        if c["name"] != "C0_baseline":
            print_regression(baseline, c)
    print(f"\n{'='*78}\nSUMMARY (n_hit / 6):")
    for c in results:
        flag = "  <-- 6/6" if c["n_hit"] == 6 else ""
        print(f"  {c['name']:16} N={str(c['N']):4} w_fuel={str(c['w_fuel']):5} "
              f"target={str(c['target']):4} -> {c['n_hit']}/6{flag}")


if __name__ == "__main__":
    main()
