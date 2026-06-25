"""
tests/test_orchestrator.py -- Stage 2 -> Stage 3 spine v1 regression + edge-case gate
(orchestrator.py; build brief: orchestrator_spine_v1_brief.md, 2026-06-19).

Hardens the minimal v1 spine. Scope is test coverage of the spine AS SCOPED --
SOS-only, stops at Stage 3. It does NOT exercise Stage 4/5 or the profiler->engine
adapter (fork A): those are out of scope by the kickoff and are only *surfaced*
here, never asserted as correct. The Stage 2 Silverquill over-fire was FIXED
2026-06-25 (L1 payoff-conditional fuel + L2 distinctiveness-weighted premium);
the snapshot (section 7) now records 5/6, with Pool_3 the lone remaining miss
(a flagged out-of-scope healthy-Lorehold-vs-Witherbloom call).

What it checks (HARD = affects exit code):
  1. HARD  Happy path / structural freeze -- all 6 SOS anchor pools build a top deck
           with lp_status == "Optimal", exactly 23 spells, and no result["errors"].
  2. HARD  Config adapter (_s2_to_s3_config) in isolation -- key remapping + the
           multi-splash loss is made VISIBLE in _dropped_splash, not silent.
  3. HARD  must_include -- confirmed names appear in the deck; a name absent from
           eligible candidates is skipped gracefully (no crash; Gate 1 territory).
  4. HARD  LP-infeasible -- a too-shallow pool surfaces a non-Optimal status without
           raising (spine surfaces failure into builds, does not crash).
  5. HARD  goodstuff archetype path builds without error.
  6. HARD  Degenerate inputs -- empty pool -> errors populated, no exception;
           build="all" -> one build per ranked config.
  7. INFO  Stage 2 archetype-pick SNAPSHOT (NON-gating) -- prints the current
           expected-vs-#1 table and flags drift from the recorded baseline (now 5/6
           after the over-fire fix). It is deliberately NOT a pass/fail assert: the
           lone remaining miss (Pool_3) is a flagged out-of-scope calibration call,
           and freezing picks as a hard gate would over-constrain future tuning. The
           drift line surfaces any change for review.

Determinism note (recorded with the baseline below): select_archetypes and the deck
output were verified DETERMINISTIC across repeated runs in the rules-fallback regime.
Stage 1 load_pool() attempts Haiku LLM overrides for low-confidence cards; with no
ANTHROPIC_API_KEY each attempt fails, is caught, and falls back to the rules-based
base_quality (you will see [LLM OVERRIDE FAIL] noise -- muted here, harmless). The
STRUCTURAL invariants (1-6) hold in either regime; the pick/deck SNAPSHOT (7) is
specific to the no-key rules-fallback regime and is informational for that reason.

Usage:
    python tests/test_orchestrator.py
Exit code: 0 = all HARD sections pass, 1 = any HARD section fails. Snapshot drift (7)
prints a warning but does NOT change the exit code.
"""

import contextlib
import json
import os
import sys
from pathlib import Path

# Windows console UTF-8 (mirrors the other tests/ scripts); printed strings are kept
# ASCII-only as a backstop so a cp1252 console never crashes the report.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# repo root on path so this runs standalone from anywhere
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from orchestrator import (  # noqa: E402
    DEFAULT_LEAN,
    _s2_to_s3_config,
    find_anchor_pool,
    load_anchor_pools,
    run_spine,
)
from stage2_archetype_selector import load_pool  # noqa: E402
from stage3_lp import build_deck  # noqa: E402

MUST_INCLUDE_JSON = "must_include_confirmations_2026-05-15.json"
DECK_SIZE = 23

# ---------------------------------------------------------------------------
# Frozen baseline -- updated 2026-06-25 after the Stage 2 Silverquill over-fire fix
# (L1 payoff-conditional fuel + L2 distinctiveness-weighted premium; branch
# stage2-silverquill-fix). Rules-fallback regime (no ANTHROPIC_API_KEY). 6/6
# structural freeze; now 5/6 expected-archetype match (was 3/6).
#   FIXED by the over-fire fix: Pool_5 -> RU Prismari, Pool_6 -> RW Lorehold.
#   HELD: Pool_1/2 -> Silverquill, Pool_4 -> Lorehold.
#   REMAINING MISS: Pool_3. This is NOT a Silverquill over-fire -- once Silverquill
#   is de-degenerated the honest #1 is a HEALTHY RW Lorehold (echo 0.754, A-tier
#   core) that out-scores BG Witherbloom (better top-23 quality + more removal).
#   Flagged out-of-scope (Lorehold-vs-Witherbloom calibration; Pool_3 went 0-2);
#   see stage2_silverquill_fix_outputs/s4_lever_analysis_and_scope_flag.md.
# Compared on (main_colors, splash_colors, archetype); viability floats intentionally
# excluded to keep the snapshot stable.
# ---------------------------------------------------------------------------
EXPECTED_PICK_SNAPSHOT = {
    "Pool_1": (["B", "W"], ["G"], "SOS Silverquill Repartee"),  # HIT (held)
    "Pool_2": (["B", "W"], ["R"], "SOS Silverquill Repartee"),  # HIT (held; knife-edge vs Prismari)
    "Pool_3": (["R", "W"], ["U"], "SOS Lorehold Flashback"),    # miss (exp BG Witherbloom; healthy Lorehold, out-of-scope)
    "Pool_4": (["R", "W"], ["U"], "SOS Lorehold Flashback"),    # HIT (held)
    "Pool_5": (["R", "U"], ["W"], "SOS Prismari Opus"),         # HIT (FIXED -- was BW Silverquill)
    "Pool_6": (["R", "W"], ["B"], "SOS Lorehold Flashback"),    # HIT (FIXED -- was BW Silverquill)
}


def _check(label, cond, detail=""):
    print(f"  [{'OK ' if cond else 'FAIL'}] {label}{(' -- ' + detail) if detail else ''}")
    return bool(cond)


@contextlib.contextmanager
def _quiet():
    """Mute stdout+stderr around spine calls.

    Stage 1 load_pool() prints [LLM OVERRIDE FAIL] to stderr when ANTHROPIC_API_KEY
    is unset (it falls back to rules-based scoring). We assert on the returned dicts,
    not on stdout, so muting the noise only keeps this report readable.
    """
    with open(os.devnull, "w", encoding="utf-8") as devnull:
        with contextlib.redirect_stdout(devnull), contextlib.redirect_stderr(devnull):
            yield


def _front(name):
    """Front-face of a DFC name (deck stores front-face only; must_include uses full)."""
    return name.split(" // ")[0].strip()


def _load_must_include(pool_id):
    data = json.loads(Path(MUST_INCLUDE_JSON).read_text(encoding="utf-8"))
    return data[pool_id]["confirmed"]


# ===========================================================================
# 1. Happy path / structural freeze (HARD) -- the 6/6 invariant
# ===========================================================================

def section_happy_path():
    print("\n[1] HAPPY PATH / STRUCTURAL FREEZE (6/6 SOS anchor pools)")
    ok = True
    pools = load_anchor_pools()
    ok &= _check("anchor file holds 6 SOS pools", len(pools) == 6, f"got {len(pools)}")
    results = {}
    for p in pools:
        pid = p.get("pool_id")
        with _quiet():
            res = run_spine(p["cards"], top_n=3, build="top")
        results[pid] = res
        builds = res["builds"]
        top = builds[0] if builds else None
        ok &= _check(f"{pid}: no errors", res["errors"] == [], str(res["errors"]))
        ok &= _check(f"{pid}: a top build returned", top is not None)
        if top is not None:
            ok &= _check(f"{pid}: lp_status == Optimal", top["lp_status"] == "Optimal",
                         f"got {top['lp_status']}")
            ok &= _check(f"{pid}: exactly {DECK_SIZE} spells", len(top["deck"]) == DECK_SIZE,
                         f"got {len(top['deck'])}")
    return ok, results


# ===========================================================================
# 2. Config adapter in isolation (HARD) -- multi-splash loss must be visible
# ===========================================================================

def section_config_adapter():
    print("\n[2] CONFIG ADAPTER (_s2_to_s3_config) IN ISOLATION")
    ok = True

    # >1 splash color: first kept, rest recorded in _dropped_splash (visible, not silent)
    s2 = {
        "main_colors": ["B", "W"],
        "splash_colors": ["R", "G", "U"],
        "archetype": "SOS Silverquill Repartee",
        "rank": 2,
        "viability_score": 7.5,
    }
    s3 = _s2_to_s3_config(s2)
    ok &= _check("main_colors -> colors", s3["colors"] == ["B", "W"], str(s3["colors"]))
    ok &= _check("splash_colors[0] -> splash_color (first kept)",
                 s3["splash_color"] == "R", str(s3["splash_color"]))
    ok &= _check("multi-splash loss visible in _dropped_splash (the rest)",
                 s3["_dropped_splash"] == ["G", "U"], str(s3["_dropped_splash"]))
    ok &= _check("archetype passed through", s3["archetype"] == "SOS Silverquill Repartee")
    ok &= _check("lean defaults to DEFAULT_LEAN", s3["lean"] == DEFAULT_LEAN,
                 f"got {s3['lean']} (DEFAULT_LEAN={DEFAULT_LEAN})")
    ok &= _check("stage2 rank/viability carried for audit",
                 s3["_stage2_rank"] == 2 and s3["_stage2_viability"] == 7.5)

    # lean override is honored
    s3o = _s2_to_s3_config(s2, lean="aggro")
    ok &= _check("lean override honored", s3o["lean"] == "aggro", str(s3o["lean"]))

    # no splash: splash_color None, nothing dropped
    s3n = _s2_to_s3_config({"main_colors": ["R", "W"], "splash_colors": [],
                            "archetype": "SOS Lorehold Flashback"})
    ok &= _check("no splash -> splash_color is None", s3n["splash_color"] is None)
    ok &= _check("no splash -> _dropped_splash empty", s3n["_dropped_splash"] == [])

    # missing archetype -> goodstuff default (adapter contract)
    s3g = _s2_to_s3_config({"main_colors": ["B"], "splash_colors": []})
    ok &= _check("missing archetype defaults to goodstuff", s3g["archetype"] == "goodstuff",
                 str(s3g["archetype"]))
    return ok


# ===========================================================================
# 3. must_include (HARD) -- present-in-deck + graceful skip of an absent name
# ===========================================================================

def section_must_include():
    print("\n[3] MUST_INCLUDE (Pool_1 -- an F3 HIT pool, so confirmed cards are eligible)")
    ok = True
    p1 = find_anchor_pool("Pool_1")
    confirmed = _load_must_include("Pool_1")
    ok &= _check("loaded a non-empty confirmed list", len(confirmed) > 0, f"{len(confirmed)} names")

    with _quiet():
        res = run_spine(p1["cards"], must_include=confirmed)
    top = res["builds"][0] if res["builds"] else None
    ok &= _check("build returned, Optimal, 23 spells, no errors",
                 top is not None and top["lp_status"] == "Optimal"
                 and len(top["deck"]) == DECK_SIZE and res["errors"] == [])
    if top is not None:
        deck_fronts = {_front(n) for n in top["deck"]}
        missing = [n for n in confirmed if _front(n) not in deck_fronts]
        ok &= _check("every confirmed must_include appears in the deck (front-face match)",
                     not missing, f"missing: {missing}")

    # absent-from-pool name must be skipped gracefully (no crash; Gate 1 catches post-solve)
    absent = "Nonexistent Card ZZZ"
    with _quiet():
        res2 = run_spine(p1["cards"], must_include=confirmed + [absent])
    top2 = res2["builds"][0] if res2["builds"] else None
    ok &= _check("absent must_include name: spine does not crash, still Optimal/23, no errors",
                 top2 is not None and top2["lp_status"] == "Optimal"
                 and len(top2["deck"]) == DECK_SIZE and res2["errors"] == [])
    if top2 is not None:
        ok &= _check("absent name is NOT in the built deck", absent not in top2["deck"])
    return ok


# ===========================================================================
# 4. LP-infeasible fallback (HARD) -- surface non-Optimal, do not raise
# ===========================================================================

def section_infeasible():
    print("\n[4] LP-INFEASIBLE (too-shallow pool -- Stage 3 cannot field 23 eligible)")
    ok = True
    p1 = find_anchor_pool("Pool_1")
    shallow = p1["cards"][:18]  # < DECK_SIZE eligible no matter the config
    raised = False
    res = None
    try:
        with _quiet():
            res = run_spine(shallow)
    except Exception as e:  # noqa: BLE001 -- the whole point is that it must NOT raise
        raised = True
        print(f"  [FAIL] run_spine raised on a too-shallow pool: {e!r}")
    ok &= _check("run_spine does not raise on an unsatisfiable pool", not raised)
    if res is not None:
        # The infeasible build is surfaced into builds (not swallowed); no Optimal deck.
        statuses = [b["lp_status"] for b in res["builds"]]
        any_optimal = any(s == "Optimal" for s in statuses)
        ok &= _check("no Optimal deck produced from an unsatisfiable pool",
                     not any_optimal, f"statuses={statuses}")
        ok &= _check("non-Optimal status surfaced (Infeasible / greedy fallback), not crashed",
                     any(("Infeasible" in s) or ("greedy" in s) for s in statuses)
                     or res["errors"], f"statuses={statuses} errors={res['errors']}")
    return ok


# ===========================================================================
# 5. goodstuff archetype path (HARD)
# ===========================================================================

def section_goodstuff():
    print("\n[5] GOODSTUFF ARCHETYPE PATH (adapter -> Stage 3 build)")
    ok = True
    p1 = find_anchor_pool("Pool_1")
    with _quiet():
        scored = load_pool(p1["cards"])
        cfg = _s2_to_s3_config({"main_colors": ["B", "W"], "splash_colors": [],
                                "archetype": "goodstuff"})
        deck = build_deck(scored, cfg)
    ok &= _check("goodstuff config builds without error (Optimal, 23 spells)",
                 deck["lp_status"] == "Optimal" and len(deck["deck"]) == DECK_SIZE,
                 f"status={deck['lp_status']} spells={len(deck['deck'])}")
    return ok


# ===========================================================================
# 6. Degenerate inputs (HARD)
# ===========================================================================

def section_degenerate():
    print("\n[6] DEGENERATE INPUTS (empty pool; build=all)")
    ok = True

    # empty pool -> errors populated, no exception, no builds
    raised = False
    res = None
    try:
        with _quiet():
            res = run_spine([])
    except Exception as e:  # noqa: BLE001
        raised = True
        print(f"  [FAIL] run_spine([]) raised: {e!r}")
    ok &= _check("empty pool does not raise", not raised)
    if res is not None:
        ok &= _check("empty pool -> 'empty pool' in errors", "empty pool" in res["errors"],
                     str(res["errors"]))
        ok &= _check("empty pool -> no builds", res["builds"] == [])

    # build='all' -> one build per ranked config
    p1 = find_anchor_pool("Pool_1")
    with _quiet():
        res_all = run_spine(p1["cards"], top_n=3, build="all")
    n_cfg = len(res_all["stage2_configs"])
    n_builds = len(res_all["builds"])
    ok &= _check("build=all -> one build per ranked config", n_cfg == n_builds and n_builds > 1,
                 f"configs={n_cfg} builds={n_builds}")
    return ok


# ===========================================================================
# 7. Stage 2 archetype-pick SNAPSHOT (INFORMATIONAL -- non-gating)
# ===========================================================================

def section_pick_snapshot(happy_results):
    print("\n[7] STAGE 2 PICK SNAPSHOT (informational -- does NOT affect exit code)")
    print("    Recorded baseline: 6/6 build Optimal; 5/6 expected-vs-#1 archetype match")
    print("    (after the 2026-06-25 Silverquill over-fire fix). The lone miss is Pool_3,")
    print("    a flagged out-of-scope healthy-Lorehold-vs-Witherbloom call (NOT asserted).")
    anchors = {p["pool_id"]: p for p in load_anchor_pools()}
    drift = []
    n_match = 0
    print(f"    {'pool':<7} {'expected':<28} {'stage2 #1 pick':<30} {'match':<5} snapshot")
    for pid in ["Pool_1", "Pool_2", "Pool_3", "Pool_4", "Pool_5", "Pool_6"]:
        res = happy_results.get(pid)
        if not res or not res["stage2_configs"]:
            drift.append(f"{pid}: no config")
            continue
        c = res["stage2_configs"][0]
        cur = (list(c["main_colors"]), list(c["splash_colors"]), c["archetype"])
        a = anchors[pid]
        exp = "".join(a["expected_main_colors"]) + " " + a["expected_archetype"]
        pick = ("".join(c["main_colors"])
                + ("+" + "".join(c["splash_colors"]) if c["splash_colors"] else "")
                + " " + c["archetype"])
        is_match = (sorted(c["main_colors"]) == sorted(a["expected_main_colors"])
                    and c["archetype"] == a["expected_archetype"])
        n_match += is_match
        base = EXPECTED_PICK_SNAPSHOT.get(pid)
        same = (base is not None
                and cur[0] == base[0] and cur[1] == base[1] and cur[2] == base[2])
        if not same:
            drift.append(f"{pid}: baseline={base} now={cur}")
        print(f"    {pid:<7} {exp:<28} {pick:<30} "
              f"{('HIT' if is_match else 'miss'):<5} {'(baseline)' if same else 'DRIFT'}")

    print(f"\n    expected-vs-#1 match this run: {n_match}/6 (baseline 5/6 post over-fire fix)")
    if drift:
        print("    [SNAPSHOT DRIFT] Stage 2 picks changed from the recorded baseline:")
        for d in drift:
            print(f"      - {d}")
        print("    -> Review intended (e.g. the Silverquill over-fire fix may have landed).")
    else:
        print("    [SNAPSHOT] Stage 2 picks match the recorded baseline (no drift).")
    return drift  # returned for the report; NOT folded into the exit code


# ===========================================================================

def main():
    print("\n" + "=" * 74)
    print("ORCHESTRATOR SPINE v1 -- TEST + EDGE-CASE GATE (Stage 2 -> Stage 3)")
    print("=" * 74)

    if not Path("stage2_anchor_pools.json").exists():
        print("ERROR: run from the repo root (stage2_anchor_pools.json not found).")
        return 1

    ok = True
    happy_ok, happy_results = section_happy_path()
    ok &= happy_ok
    ok &= section_config_adapter()
    ok &= section_must_include()
    ok &= section_infeasible()
    ok &= section_goodstuff()
    ok &= section_degenerate()

    # Informational snapshot -- never changes the exit code.
    drift = section_pick_snapshot(happy_results)

    print("\n" + "=" * 74)
    print(f"ORCHESTRATOR SPINE GATE: {'PASS' if ok else 'FAIL'}"
          f"   (snapshot: {'DRIFT' if drift else 'baseline'}, informational)")
    print("=" * 74 + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
