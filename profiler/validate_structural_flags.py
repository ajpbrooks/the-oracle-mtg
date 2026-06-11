"""
profiler/validate_structural_flags.py — Anchor-clearance + teeth test for the
                                        structural extreme-flags (Phase 10b-B §3c / §5.2).

Two things, deterministically:

  PART 1 — ANCHOR CLEARANCE (brief §3c / validator gate §5.2)
      Runs `structural_extreme_flags` on all 7 DEFENDED decks and asserts ZERO flags trip:
        - The 6 SOS `correct_deck`s, with metrics computed LIVE via Stage 1 scoring of the
          card data in stage2_anchor_pools.json (so the flag function's removal_eq / curve /
          creature counts are produced by the same scoring path the LP harness uses, not
          hand-copied). Each is also cross-checked against the analysis-measured axes in
          phase_10b_B_anchor_validation_analysis.md §1 — divergences are warned, a tripped
          flag is a hard FAIL.
        - The TMNT 7-1, from the analysis-measured axes directly (its card-level Scryfall
          data is not committed — oracle_cards.json is gitignored).
      If ANY defended deck trips ANY flag, this exits non-zero: per §3c, STOP and reconcile
      (a threshold is wrong, or the flag implementation diverges from the analysis).

  PART 2 — TEETH (brief §5 spirit; proves the flags are falsifiable)
      Five synthetic deliberately-broken decks, each engineered to trip exactly one flag,
      confirm every flag actually fires. A flag that never fires is not a backstop.

Usage:
    python -m profiler.validate_structural_flags
Exit code: 0 if all 7 anchors clear AND all five teeth fire; else 1.
"""

import io
import json
import sys
from collections import Counter
from pathlib import Path

# Force UTF-8 on Windows consoles (arrows/checks in output).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from card_quality_scorer import score_card
from stage1_card_loader import load_card_from_scryfall
from profiler.structural_flags import (
    structural_extreme_flags,
    structural_extreme_flags_from_metrics,
    tripped_flag_names,
    CURVE_BUCKETS,
)

STAGE2_ANCHOR_PATH = Path("stage2_anchor_pools.json")
STAGE3_ANCHOR_PATH = Path("stage3_anchor_pools.json")


# ---------------------------------------------------------------------------
# Analysis-measured axes for all 7 defended decks
# (phase_10b_B_anchor_validation_analysis.md §1, D10b-3). Curve order = CURVE_BUCKETS.
# ---------------------------------------------------------------------------

ANALYSIS_AXES = {
    "Pool_1": {"creature_count": 12, "removal_eq": 5.5, "curve": [5, 8, 4, 4, 2, 0]},
    "Pool_2": {"creature_count": 13, "removal_eq": 3.0, "curve": [2, 7, 3, 6, 3, 1]},
    "Pool_3": {"creature_count": 14, "removal_eq": 1.5, "curve": [4, 6, 6, 5, 0, 2]},
    "Pool_4": {"creature_count": 13, "removal_eq": 3.0, "curve": [4, 9, 7, 0, 2, 1]},
    "Pool_5": {"creature_count": 15, "removal_eq": 1.0, "curve": [2, 8, 7, 4, 2, 0]},
    "Pool_6": {"creature_count": 14, "removal_eq": 4.0, "curve": [4, 9, 5, 1, 4, 0]},
    "TMNT":   {"creature_count": 17, "removal_eq": 3.0, "curve": [2, 6, 8, 3, 2, 2]},
}


def _axes_to_metrics(axes: dict) -> dict:
    return {
        "removal_eq": axes["removal_eq"],
        "creature_count": axes["creature_count"],
        "curve": dict(zip(CURVE_BUCKETS, axes["curve"])),
    }


# ---------------------------------------------------------------------------
# Live Stage 1 scoring of the SOS correct_decks (mirrors stage3_validate scoring)
# ---------------------------------------------------------------------------

def _build_name_index(stage2_cards: list) -> dict:
    idx = {}
    for card_dict in stage2_cards:
        name = card_dict.get("name", "")
        if name and name not in idx:
            idx[name] = card_dict
        if "//" in name:
            front = name.split("//")[0].strip()
            if front not in idx:
                idx[front] = card_dict
    return idx


def _score_unique(deck_names: list, name_idx: dict) -> dict:
    """Score each unique card name → normalized card dict for the flag function."""
    scored = {}
    for name in set(deck_names):
        scryfall_dict = name_idx.get(name)
        if scryfall_dict is None and "//" in name:
            scryfall_dict = name_idx.get(name.split("//")[0].strip())
        if scryfall_dict is None:
            continue
        card_obj = load_card_from_scryfall(scryfall_dict)
        if card_obj is None:
            continue
        try:
            score_card(card_obj)  # populates derived flags on the card object
        except Exception:
            continue
        scored[name] = {
            "cmc": card_obj.cmc,
            "is_creature": card_obj.is_creature,
            "is_removal": card_obj.is_removal,
            "is_pseudo_removal": card_obj.is_pseudo_removal,
        }
    return scored


def _deck_cards_live(correct_deck: list, name_idx: dict) -> tuple[list, list]:
    """Expand the (possibly duplicated) correct_deck into per-copy card dicts.
    Returns (card_dicts, unresolved_names)."""
    scored = _score_unique(correct_deck, name_idx)
    cards, unresolved = [], []
    for name in correct_deck:
        rec = scored.get(name)
        if rec is None and "//" in name:
            rec = scored.get(name.split("//")[0].strip())
        if rec is None:
            unresolved.append(name)
            continue
        cards.append(rec)
    return cards, unresolved


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def _curve_str(curve: dict) -> str:
    return "/".join(str(curve.get(b, 0)) for b in CURVE_BUCKETS)


def _print_result(label: str, result: dict, expected_axes: dict | None) -> bool:
    """Print one deck's measured axes + flags. Return True if NO flag tripped."""
    m = result["measured"]
    tripped = tripped_flag_names(result)
    clear = not result["any_flag"]
    status = "CLEAR" if clear else f"FLAGS: {tripped}"
    print(f"  {label:<8} removal_eq={m['removal_eq']:<4} creatures={m['creature_count']:<3} "
          f"curve[{_curve_str(m['curve'])}]  maxbkt={m['max_single_bucket']} "
          f"midsum={m['mid_band_sum']} adjratio={m['max_adjacent_ratio_smoothed']:<5} -> {status}")

    if expected_axes is not None:
        exp_curve = dict(zip(CURVE_BUCKETS, expected_axes["curve"]))
        mism = []
        if round(m["removal_eq"], 1) != round(expected_axes["removal_eq"], 1):
            mism.append(f"removal_eq live={m['removal_eq']} vs analysis={expected_axes['removal_eq']}")
        if m["creature_count"] != expected_axes["creature_count"]:
            mism.append(f"creatures live={m['creature_count']} vs analysis={expected_axes['creature_count']}")
        if m["curve"] != exp_curve:
            mism.append(f"curve live[{_curve_str(m['curve'])}] vs analysis[{_curve_str(exp_curve)}]")
        if mism:
            for x in mism:
                print(f"           [warn] {x}")
    return clear


# ---------------------------------------------------------------------------
# Teeth — synthetic broken decks, each tripping exactly one flag
# ---------------------------------------------------------------------------

def _mk(cmc, n, *, creature=True, removal=False, pseudo=False) -> list:
    return [{"cmc": cmc, "is_creature": creature, "is_removal": removal,
             "is_pseudo_removal": pseudo} for _ in range(n)]


def _teeth_cases() -> list:
    # Each case: (label, deck, expected_single_flag)
    cases = []

    # 1. removal: 23 creatures, zero removal -> removal_eq 0.0 < 1.0. Sane curve otherwise.
    no_removal = _mk(1, 4) + _mk(2, 6) + _mk(3, 5) + _mk(4, 4) + _mk(5, 2) + _mk(6, 2)
    cases.append(("0-removal", no_removal, "removal"))

    # 2. curve_single_bucket: 12 at CMC 2 (>=11). Keep removal/creatures/mid healthy.
    single = (_mk(2, 12) + _mk(3, 5, removal=True) + _mk(4, 3) + _mk(1, 3))
    cases.append(("12@cmc2", single, "curve_single_bucket"))

    # 3. curve_empty_mid: nothing in the 2-4 band. Removal + creatures healthy.
    empty_mid = _mk(1, 8) + _mk(5, 8, removal=True) + _mk(6, 7)
    cases.append(("empty-mid", empty_mid, "curve_empty_mid"))

    # 4. curve_adjacent_ratio: 10 on CMC3 with empty CMC2 & CMC4 neighbors
    #    (smoothed (10,0)->11/1=11 > 10), but max bucket 10 < 11 so single-bucket stays clear.
    spike = _mk(1, 5) + _mk(3, 10, removal=True) + _mk(5, 4) + _mk(6, 4)
    cases.append(("mid-spike", spike, "curve_adjacent_ratio"))

    # 5. creatures: only 9 creatures (<10). 14 non-creatures, sane curve, healthy removal.
    few_creatures = (
        _mk(2, 5, creature=True) + _mk(3, 4, creature=True)            # 9 creatures
        + _mk(2, 4, creature=False, removal=True) + _mk(3, 5, creature=False)
        + _mk(4, 3, creature=False) + _mk(1, 2, creature=False)        # 14 non-creatures
    )
    cases.append(("9-creatures", few_creatures, "creatures"))
    return cases


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    print("=" * 78)
    print("Structural extreme-flags — anchor clearance + teeth (Phase 10b-B §3c)")
    print("  flags: removal<1.0 | bucket>=11 | empty 2-4 band | smoothed adj-ratio>10 | creatures<10")
    print("=" * 78)

    ok = True

    # ----- PART 1a: SOS anchors, live Stage 1 scoring -----
    with open(STAGE2_ANCHOR_PATH, encoding="utf-8") as f:
        stage2 = {p["pool_id"]: p for p in json.load(f)["pools"]}
    with open(STAGE3_ANCHOR_PATH, encoding="utf-8") as f:
        anchors = {a["pool_id"]: a for a in json.load(f)["anchors"]}

    print("\n[Part 1] Defended-deck anchor clearance (zero flags expected on all 7)\n")
    print("  -- 6 SOS correct_decks (metrics computed LIVE via Stage 1 scoring) --")
    for pid in ("Pool_1", "Pool_2", "Pool_3", "Pool_4", "Pool_5", "Pool_6"):
        correct_deck = anchors[pid]["correct_deck"]
        name_idx = _build_name_index(stage2[pid]["cards"])
        cards, unresolved = _deck_cards_live(correct_deck, name_idx)
        if unresolved:
            print(f"  {pid:<8} [FAIL] could not score: {unresolved}")
            ok = False
            continue
        result = structural_extreme_flags(cards)
        clear = _print_result(pid, result, ANALYSIS_AXES[pid])
        ok = ok and clear

    # ----- PART 1b: TMNT from analysis axes (no committed card data) -----
    print("\n  -- TMNT 7-1 (metrics from analysis §1; card-level data not committed) --")
    tmnt_result = structural_extreme_flags_from_metrics(_axes_to_metrics(ANALYSIS_AXES["TMNT"]))
    ok = _print_result("TMNT", tmnt_result, ANALYSIS_AXES["TMNT"]) and ok

    anchors_clear = ok
    print(f"\n  Anchor clearance: {'PASS — all 7 defended decks clear every flag' if anchors_clear else 'FAIL — a defended deck tripped a flag (STOP per §3c)'}")

    # ----- PART 2: teeth -----
    print("\n[Part 2] Teeth — each synthetic broken deck must trip exactly its target flag\n")
    teeth_ok = True
    for label, deck, target in _teeth_cases():
        result = structural_extreme_flags(deck)
        tripped = tripped_flag_names(result)
        good = (tripped == [target])
        teeth_ok = teeth_ok and good
        m = result["measured"]
        print(f"  {label:<12} -> tripped {tripped}  (target [{target}])  "
              f"[removal_eq={m['removal_eq']} creatures={m['creature_count']} "
              f"curve {_curve_str(m['curve'])}]  {'OK' if good else 'WRONG'}")
    print(f"\n  Teeth: {'PASS — all five flags fire in isolation' if teeth_ok else 'FAIL — a flag did not fire as expected'}")

    overall = anchors_clear and teeth_ok
    print("\n" + "=" * 78)
    print(f"OVERALL: {'PASS' if overall else 'FAIL'}")
    print("=" * 78)
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
