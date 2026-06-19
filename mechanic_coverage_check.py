"""
mechanic_coverage_check.py -- onboarding diagnostic: does the rules layer (Stage 1
base_quality + generic role detection) cover this set's mechanics?

A *_screened.json carries BOTH the profiler's view (archetype_affinities[].tier,
is_must_include_candidate_for, archetypes[].anchor_cards) AND Stage 1's
base_quality_score per card. The disagreement -- a card the PROFILER calls
important that STAGE 1 scores low -- is the candidate signal that a mechanic is
escaping the rules layer (which the Fork A profiler->engine adapter does NOT fix).

PRIMARY signal = the "central tail": profiler load-bearing cards (anchor /
must-include / S-tier) scoring below a hard tail floor (default 4.0). Calibrated
2026-06-19: SOS ~12% (the Stage-1 baseline -- synergy cards are by-design low and
the premium lifts them), TMNT ~11%, Marvel ~8%. So this is a TRIPWIRE, not a gate:
a set materially above ~12% (say >20%) likely introduces a mechanic the rules
layer can't parse -> review role_taxonomy / card_quality. The broader
important-but-below-floor count (~35-40%) is by-design-low A-tier noise, not the headline.

Usage:
    python mechanic_coverage_check.py <screened.json> [--tail-floor 4.0] [--full]
Exit code always 0 (diagnostic, not a gate).
"""
import argparse
import json
import sys
from pathlib import Path

TIER_RANK = {"S": 0, "A": 1, "B": 2, "C": 3, "D": 4}
ANCHOR_FLOOR_DEFAULT = 6.0
A_FLOOR_DEFAULT = 5.0
TAIL_FLOOR_DEFAULT = 4.0
SOS_BASELINE_RATE = 12.0


def _best_tier(affinities):
    best = None
    for a in affinities or []:
        t = (a.get("tier") or "").upper()
        if t in TIER_RANK and (best is None or TIER_RANK[t] < TIER_RANK[best]):
            best = t
    return best


def analyze(path, anchor_floor=ANCHOR_FLOOR_DEFAULT, a_floor=A_FLOOR_DEFAULT,
            tail_floor=TAIL_FLOOR_DEFAULT):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    anchors = set()
    for a in d.get("archetypes", []):
        for n in a.get("anchor_cards", []) or []:
            anchors.add(n)

    flagged, important_n, central_n, central_tail = [], 0, 0, []
    for c in d.get("card_assignments", []):
        name = c.get("name")
        bq = c.get("base_quality_score")
        best = _best_tier(c.get("archetype_affinities"))
        is_mi = bool(c.get("is_must_include_candidate_for"))
        is_anchor = name in anchors

        reasons = []
        if is_anchor:
            reasons.append("anchor")
        if is_mi:
            reasons.append("must-include")
        if best in ("S", "A"):
            reasons.append(best + "-tier")
        if not reasons:
            continue
        important_n += 1

        central = is_anchor or is_mi or best == "S"
        if central:
            central_n += 1
        if bq is None:
            continue

        floor = anchor_floor if central else a_floor
        if bq < floor:
            rec = {
                "name": name, "base_quality": bq, "best_tier": best or "-",
                "reasons": reasons, "floor": floor, "gap": round(floor - bq, 2),
                "central": central,
                "affinities": [str(a.get("archetype")) + ":" + str(a.get("tier"))
                               for a in c.get("archetype_affinities", [])],
            }
            flagged.append(rec)
            if central and bq < tail_floor:
                central_tail.append(rec)

    flagged.sort(key=lambda r: -r["gap"])
    central_tail.sort(key=lambda r: r["base_quality"])
    rate = 100.0 * len(central_tail) / max(central_n, 1)
    return {
        "set_code": d.get("set_code", "?"), "file": str(path),
        "important_n": important_n, "central_n": central_n,
        "central_tail": central_tail, "central_tail_rate": round(rate, 1),
        "flagged": flagged,
    }


def report(res, show_full=False):
    print("\n=== Mechanic-coverage check: %s (%s) ==="
          % (res["set_code"], Path(res["file"]).name))
    ct = res["central_tail"]
    print("PRIMARY SIGNAL - central cards (anchor/must-include/S-tier) in low tail: "
          "%d/%d (%d%%)" % (len(ct), res["central_n"], round(res["central_tail_rate"])))
    print("  Reference: SOS calibration baseline ~%d%%. A set materially above "
          "(~>20%%) likely introduces a mechanic the rules layer can't parse "
          "-> review." % round(SOS_BASELINE_RATE))
    if ct:
        print("  Central cards in the tail (real Stage-1 miss vs. legit low-base "
              "synergy card?):")
        for r in ct:
            print("    %-34s %5.2f  [%s] %s"
                  % (r["name"][:34], r["base_quality"], ",".join(r["reasons"]),
                     " | ".join(r["affinities"])))
    else:
        print("  No central cards in the tail -> rules layer covers this set.")
    print("\n  (context: %d profiler-important cards, %d below floor incl. "
          "by-design-low A-tier synergy cards; --full for all.)"
          % (res["important_n"], len(res["flagged"])))
    if show_full and res["flagged"]:
        print("\n  FULL (important-but-below-floor; noisy):")
        for r in res["flagged"]:
            print("  %-34s %5.2f  floor=%.1f gap=%.2f  [%s]"
                  % (r["name"][:34], r["base_quality"], r["floor"], r["gap"],
                     ",".join(r["reasons"])))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mechanic-coverage onboarding diagnostic")
    ap.add_argument("screened", help="path to a *_screened.json profiler output")
    ap.add_argument("--anchor-floor", type=float, default=ANCHOR_FLOOR_DEFAULT)
    ap.add_argument("--a-floor", type=float, default=A_FLOOR_DEFAULT)
    ap.add_argument("--tail-floor", type=float, default=TAIL_FLOOR_DEFAULT)
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args(argv)
    p = Path(args.screened)
    if not p.exists():
        print("ERROR: %s not found." % p, file=sys.stderr)
        return 2
    report(analyze(p, args.anchor_floor, args.a_floor, args.tail_floor),
           show_full=args.full)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
