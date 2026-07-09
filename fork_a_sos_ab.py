"""
fork_a_sos_ab.py — SOS authored-engine vs. profiler-engine A/B validation
=========================================================================

The de-risk harness for the Fork A profiler→engine adapter (see
`fork_a_profiler_engine_adapter_code_kickoff.md`). SOS is the one set with BOTH
a hand-authored regex engine AND a profiler output, so it is a free A/B bench:
run the Stage 2 → Stage 3 spine on the 6 SOS anchor pools twice —

    A) authored : the calibration-baseline regex `SOS_ENGINES` (current spine)
    B) profiler : a `ProfilerEngine` EngineSet built from the SOS screened profile

— and compare each arm's #1 pick against each pool's **expected** archetype
(`expected_main_colors` + `expected_archetype` in `stage2_anchor_pools.json`),
NOT against the authored engine's picks. The authored engine carries the known
F3 Silverquill over-fire (3/6 expected-match); a profiler pick that diverges
*toward* the expected archetype is an improvement, not a failure.

Acceptance bar (kickoff Step 4):
  (a) all 6 pools build an Optimal 23-card deck through the ProfilerEngine, and
  (b) the ProfilerEngine matches the expected archetype on >= 3/6 (parity with
      the authored baseline). Higher is a win (it means the profiler dodges the
      over-fire). Divergences are adjudicated in the printed table, not auto-failed.

Naming join: the authored engines name archetypes "SOS Silverquill Repartee"
(and "SOS Witherbloom Lifegain"), while the profiler names them "Silverquill
Repartee" / "Witherbloom Infusion". Each SOS archetype has a unique color pair,
so picks are reconciled to the authored/expected name space by color pair — a
robust 1:1 join that avoids hardcoding the Infusion↔Lifegain rename.

Determinism: run in the rules-fallback regime (no ANTHROPIC_API_KEY), the same
regime as `tests/test_orchestrator.py` and the recorded 6/6 baseline; Stage 1
LLM-override attempts then fail-and-fall-back deterministically.

CLI:
    python fork_a_sos_ab.py                     # print the A/B table + verdict
    python fork_a_sos_ab.py --json out.json     # also dump structured results
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from orchestrator import run_spine, load_anchor_pools  # noqa: E402
from stage2_archetype_selector import SOS_ENGINE_SET  # noqa: E402
import profiler_engine as pe  # noqa: E402

SOS_PROFILE = "phase_10a_profiler_outputs/sos_claude_opus_4_6_20260528T172748Z_screened.json"
DECK_SIZE = 23
PARITY_BAR = 3  # >=3/6 expected-match clears the bar (authored baseline parity)


@contextlib.contextmanager
def _quiet():
    """Mute the [LLM OVERRIDE FAIL] stderr noise from the no-key rules fallback."""
    with open(os.devnull, "w", encoding="utf-8") as devnull:
        with contextlib.redirect_stderr(devnull):
            yield


def _build_name_join(profiler_set: pe.EngineSet, authored_set) -> dict:
    """
    Map each archetype name (authored OR profiler) to a canonical key = its
    natural color pair (frozenset). Picks are compared to the expected archetype
    on this key, so the two naming schemes reconcile without hardcoding renames.
    Returns {archetype_name: frozenset(colors)} merged across both sets.
    """
    join = {}
    for name, cols in authored_set.colors.items():
        join[name] = cols
    for name, cols in profiler_set.colors.items():
        join[name] = cols
    return join


def _pick_of(result: dict):
    """(#1 main_colors sorted, splash_colors sorted, archetype) from a spine result."""
    if not result.get("stage2_configs"):
        return (None, None, None)
    c = result["stage2_configs"][0]
    return (sorted(c["main_colors"]), sorted(c["splash_colors"]), c["archetype"])


def _top_build(result: dict):
    return result["builds"][0] if result.get("builds") else None


def _matches_expected(pick, name_to_colors, exp_colors, exp_archetype) -> bool:
    """
    Expected-match = same main colors AND same archetype identity. Archetype
    identity is compared by natural color pair (the naming join), so a profiler
    "Silverquill Repartee" matches an expected "SOS Silverquill Repartee".
    """
    main_cols, _splash, archetype = pick
    if main_cols is None:
        return False
    if sorted(main_cols) != sorted(exp_colors):
        return False
    pick_key = name_to_colors.get(archetype)
    exp_key = name_to_colors.get(exp_archetype)
    # Fall back to exact-name compare if either side lacks a color key (goodstuff).
    if pick_key is None or exp_key is None or not pick_key or not exp_key:
        return archetype == exp_archetype
    return pick_key == exp_key


def run_ab(profile_path: str = SOS_PROFILE) -> dict:
    pools = load_anchor_pools()
    profiler_set = pe.build_profiler_engine_set(profile_path)
    name_to_colors = _build_name_join(profiler_set, SOS_ENGINE_SET)

    rows = []
    for p in pools:
        pid = p.get("pool_id")
        exp_colors = p.get("expected_main_colors", [])
        exp_arch = p.get("expected_archetype", "?")

        with _quiet():
            auth = run_spine(p["cards"], top_n=3, build="top")               # arm A
            prof = run_spine(p["cards"], top_n=3, build="top",
                             engine_set=profiler_set)                         # arm B

        auth_pick = _pick_of(auth)
        prof_pick = _pick_of(prof)
        auth_top = _top_build(auth)
        prof_top = _top_build(prof)

        auth_deck = set(auth_top["deck"]) if auth_top else set()
        prof_deck = set(prof_top["deck"]) if prof_top else set()
        overlap = len(auth_deck & prof_deck)

        rows.append({
            "pool_id": pid,
            "expected_main_colors": exp_colors,
            "expected_archetype": exp_arch,
            "authored": {
                "pick_main_colors": auth_pick[0],
                "pick_splash_colors": auth_pick[1],
                "pick_archetype": auth_pick[2],
                "lp_status": auth_top["lp_status"] if auth_top else None,
                "deck_size": len(auth_top["deck"]) if auth_top else 0,
                "errors": auth.get("errors", []),
                "matches_expected": _matches_expected(auth_pick, name_to_colors,
                                                       exp_colors, exp_arch),
            },
            "profiler": {
                "pick_main_colors": prof_pick[0],
                "pick_splash_colors": prof_pick[1],
                "pick_archetype": prof_pick[2],
                "lp_status": prof_top["lp_status"] if prof_top else None,
                "deck_size": len(prof_top["deck"]) if prof_top else 0,
                "errors": prof.get("errors", []),
                "matches_expected": _matches_expected(prof_pick, name_to_colors,
                                                       exp_colors, exp_arch),
            },
            "deck_overlap_vs_authored": overlap,
        })

    auth_match = sum(1 for r in rows if r["authored"]["matches_expected"])
    prof_match = sum(1 for r in rows if r["profiler"]["matches_expected"])
    prof_all_optimal = all(
        r["profiler"]["lp_status"] == "Optimal" and r["profiler"]["deck_size"] == DECK_SIZE
        for r in rows
    )
    auth_all_optimal = all(
        r["authored"]["lp_status"] == "Optimal" and r["authored"]["deck_size"] == DECK_SIZE
        for r in rows
    )
    return {
        "profile": profile_path,
        "rows": rows,
        "authored_expected_match": auth_match,
        "profiler_expected_match": prof_match,
        "authored_all_optimal": auth_all_optimal,
        "profiler_all_optimal": prof_all_optimal,
        "parity_bar": PARITY_BAR,
        "passes_bar": prof_all_optimal and prof_match >= PARITY_BAR,
    }


def _fmt_pick(d) -> str:
    mc = "".join(d["pick_main_colors"]) if d["pick_main_colors"] else "??"
    sp = "+" + "".join(d["pick_splash_colors"]) if d["pick_splash_colors"] else ""
    # strip the "SOS " / profiler prefixes down to the archetype word for width
    arch = (d["pick_archetype"] or "?").replace("SOS ", "")
    return f"{mc}{sp} {arch}"


def print_report(res: dict) -> None:
    print("\n" + "=" * 92)
    print("FORK A — SOS A/B: authored regex engines  vs.  profiler→engine adapter")
    print("profile:", res["profile"])
    print("=" * 92)
    print(f"{'pool':<7} {'expected':<26} {'authored #1':<26} {'profiler #1':<26} "
          f"{'A':<3} {'P':<3} {'ov':>3}")
    print("-" * 92)
    for r in res["rows"]:
        exp = "".join(r["expected_main_colors"]) + " " + r["expected_archetype"].replace("SOS ", "")
        a = r["authored"]
        p = r["profiler"]
        a_hit = "HIT" if a["matches_expected"] else "—"
        p_hit = "HIT" if p["matches_expected"] else "—"
        # surface any non-Optimal status inline
        a_pick = _fmt_pick(a) + ("" if a["lp_status"] == "Optimal" else f" [{a['lp_status']}]")
        p_pick = _fmt_pick(p) + ("" if p["lp_status"] == "Optimal" else f" [{p['lp_status']}]")
        print(f"{r['pool_id']:<7} {exp:<26} {a_pick:<26} {p_pick:<26} "
              f"{a_hit:<3} {p_hit:<3} {r['deck_overlap_vs_authored']:>3}")
    print("-" * 92)
    print(f"authored expected-match: {res['authored_expected_match']}/6   "
          f"(baseline 3/6; carries the F3 Silverquill over-fire)")
    print(f"profiler expected-match: {res['profiler_expected_match']}/6   "
          f"(bar: >= {res['parity_bar']}/6; higher = avoids the over-fire)")
    print(f"all 6 build Optimal 23-card decks —  authored: {res['authored_all_optimal']}   "
          f"profiler: {res['profiler_all_optimal']}")
    print(f"'ov' = deck cards shared with the authored build (of {DECK_SIZE})")
    print("=" * 92)
    verdict = "PASS — adapter clears the bar" if res["passes_bar"] else "BELOW BAR — stop-and-report"
    print(f"ACCEPTANCE: {verdict}  "
          f"(profiler all-Optimal={res['profiler_all_optimal']}, "
          f"expected-match {res['profiler_expected_match']}/6 vs bar {res['parity_bar']}/6)")
    print("=" * 92 + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="SOS authored-vs-profiler A/B validation")
    ap.add_argument("--profile", default=SOS_PROFILE, help="SOS profiler JSON path")
    ap.add_argument("--json", dest="json_out", help="dump structured results to this path")
    args = ap.parse_args(argv)

    if not Path("stage2_anchor_pools.json").exists():
        print("ERROR: run from the repo root (stage2_anchor_pools.json not found).",
              file=sys.stderr)
        return 1
    if not Path(args.profile).exists():
        print(f"ERROR: profile not found: {args.profile}", file=sys.stderr)
        return 1

    res = run_ab(args.profile)
    print_report(res)

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
        print(f"Structured results written: {args.json_out}")

    # Exit non-zero only if the profiler fails to build all-Optimal OR drops below
    # the parity bar — the kickoff's stop-and-report triggers.
    return 0 if res["passes_bar"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
