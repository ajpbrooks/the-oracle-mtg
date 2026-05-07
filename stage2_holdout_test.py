"""
Stage 2 Holdout Test
=====================
Validates stage2_archetype_selector.select_archetypes() against Anthony's
hand-built deck decisions from real SOS pools.

Usage:
    python stage2_holdout_test.py                  # full test suite
    python stage2_holdout_test.py --splash-only    # Pool 2 splash signal only
    python stage2_holdout_test.py --verbose        # full rankings per pool

Acceptance criteria:
  - Anthony's hand-built choice ranked #1 or #2 in >= 80% of anchor pools
  - Pool 2 splash correctly identifies Molten-Core Maestro + Fields of Strife
  - All pools process in < 10 seconds each

Data source: stage2_anchor_pools.json (built by _build_anchor_pools.py)
"""

import json
import sys
import time
from pathlib import Path

from stage2_archetype_selector import select_archetypes, splash_candidate_for, load_pool

ANCHOR_PATH = Path("stage2_anchor_pools.json")
OC_PATH = Path("C:/Users/ajpbr/OneDrive/Desktop/The Oracle MTG/oracle_cards.json")

VERBOSE = "--verbose" in sys.argv
SPLASH_ONLY = "--splash-only" in sys.argv


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_anchor_pools() -> list:
    if not ANCHOR_PATH.exists():
        print(f"ERROR: {ANCHOR_PATH} not found. Run _build_anchor_pools.py first.")
        sys.exit(1)
    with open(ANCHOR_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return data["pools"]


def _colors_match(result_colors: list, expected: list) -> bool:
    return set(result_colors) == set(expected)


def _archetype_match(result_arch: str, expected: str) -> bool:
    return result_arch == expected


def _config_in_top_n(results: list, expected_colors: list, expected_arch: str, n: int = 2) -> bool:
    for r in results[:n]:
        if _colors_match(r["main_colors"], expected_colors) and _archetype_match(r["archetype"], expected_arch):
            return True
    return False


def _rank_of(results: list, expected_colors: list, expected_arch: str) -> str:
    for r in results:
        if _colors_match(r["main_colors"], expected_colors) and _archetype_match(r["archetype"], expected_arch):
            return f"#{r['rank']}"
    return "NOT FOUND in top 3"


# ---------------------------------------------------------------------------
# Pool 2 splash signal test
# ---------------------------------------------------------------------------

def run_splash_signal_test(anchors: list) -> bool:
    """
    Pool 2 specific: verify splash logic identifies Molten-Core Maestro + Fields of Strife.
    This is the cleanest single signal of whether splash conditions are calibrated correctly.
    """
    pool2 = next((p for p in anchors if p["pool_id"] == "Pool_2"), None)
    if pool2 is None:
        print("  [SKIP] Pool_2 not found in anchor data")
        return True

    expected_splash_card = pool2.get("splash_card", "Molten-Core Maestro")
    expected_dual = pool2.get("splash_dual", "Fields of Strife")
    main_colors = frozenset(pool2["expected_main_colors"])
    splash_colors = pool2.get("expected_splash", [])

    print(f"\n{'='*60}")
    print(f"Pool 2 Splash Signal Test")
    print(f"  Main colors: {sorted(main_colors)}  Splash: {sorted(splash_colors)}")
    print(f"  Expected splash card: {expected_splash_card}")
    print(f"  Expected enabling dual: {expected_dual}")
    print(f"{'='*60}")

    scored_pool = load_pool(pool2["cards"])

    for sc in splash_colors:
        meta = splash_candidate_for(main_colors, sc, scored_pool)
        if meta is None:
            print(f"  [FAIL] No {sc} splash candidate found.")
            print(f"         Conditions: need {sc} card scoring >=7, dual land, <=1 pip")
            # Diagnose
            off_color_cards = [c for c in scored_pool if sc in c.colors and not set(c.colors) <= set(main_colors)]
            print(f"         Off-color {sc} cards in pool: {[(c.name, round(c.base_quality,2), c.pip_count_in_color(sc)) for c in sorted(off_color_cards, key=lambda x: -x.base_quality)[:5]]}")
            dual_candidates = [c for c in scored_pool if "Land" in c.type_line and "Basic" not in c.type_line and sc in c.color_identity]
            print(f"         Dual land candidates: {[(c.name, c.color_identity) for c in dual_candidates]}")
            return False
        else:
            got_card = meta["splash_card"].name
            got_dual = meta["enabling_dual"].name
            card_score = meta["splash_card"].base_quality
            card_ok = got_card == expected_splash_card
            dual_ok = got_dual == expected_dual
            status = "PASS" if (card_ok and dual_ok) else "PARTIAL" if (card_ok or dual_ok) else "FAIL"

            print(f"\n  Splash {sc}: [{status}]")
            print(f"    Splash card: {got_card} (score={card_score:.2f}) -- expected {expected_splash_card}  {'OK' if card_ok else 'WRONG'}")
            print(f"    Dual land:   {got_dual} -- expected {expected_dual}  {'OK' if dual_ok else 'WRONG'}")

            if not card_ok:
                print(f"\n  All eligible {sc} splash cards (score>=7, pip<=1):")
                eligible = [c for c in scored_pool
                            if sc in c.colors
                            and not set(c.colors) <= set(main_colors)
                            and c.base_quality >= 7.0
                            and c.pip_count_in_color(sc) <= 1]
                for c in sorted(eligible, key=lambda x: -x.base_quality):
                    print(f"    {c.name}: score={c.base_quality:.2f}  pips={c.pip_count_in_color(sc)}")

            if status != "PASS":
                return False

    print(f"\n  Splash signal: PASS — {expected_splash_card} + {expected_dual} correctly identified")
    return True


# ---------------------------------------------------------------------------
# Main holdout test
# ---------------------------------------------------------------------------

def run_holdout_tests(anchors: list) -> tuple[bool, list]:
    """Run all anchor pools. Returns (overall_pass, per_pool_results)."""
    passed = 0
    failed = 0
    per_pool = []

    print(f"\n{'='*65}")
    print(f"STAGE 2 HOLDOUT TEST  ({len(anchors)} pools)")
    print(f"{'='*65}")

    for anchor in anchors:
        pool_id = anchor["pool_id"]
        expected_colors = anchor["expected_main_colors"]
        expected_arch = anchor["expected_archetype"]
        expected_splash = anchor.get("expected_splash", [])

        t0 = time.time()
        try:
            results = select_archetypes(anchor["cards"], top_n=3)
        except Exception as e:
            print(f"\n  [{pool_id}] RUNTIME ERROR: {e}")
            failed += 1
            per_pool.append({"pool_id": pool_id, "status": "ERROR"})
            continue
        elapsed = time.time() - t0

        in_top2 = _config_in_top_n(results, expected_colors, expected_arch, n=2)
        in_top1 = _config_in_top_n(results, expected_colors, expected_arch, n=1)
        rank_str = "#1" if in_top1 else "#2" if in_top2 else _rank_of(results, expected_colors, expected_arch)

        status = "PASS" if in_top2 else "FAIL"
        color_str = "/".join(sorted(expected_colors))
        splash_str = f" + {'/'.join(sorted(expected_splash))} splash" if expected_splash else ""
        print(f"\n  [{pool_id}] {status}  Expected: {color_str}{splash_str} {expected_arch}")
        print(f"           Ranked: {rank_str}  ({elapsed:.2f}s)")

        if VERBOSE or not in_top2:
            print(f"           All top 3:")
            for r in results[:3]:
                c = "/".join(r["main_colors"])
                sp = f"+{'/'.join(r['splash_colors'])}" if r["splash_colors"] else ""
                print(f"             #{r['rank']} {c}{sp} | {r['archetype']} | score={r['viability_score']:.2f} | arch_cards={r['archetype_card_count']} | removal={r['removal_density']} | curve={r.get('fixers_available',0)} fixers")
                if VERBOSE:
                    print(f"                  {r['reasoning'][:100]}...")

        if in_top2:
            passed += 1
        else:
            failed += 1

        # Check alternatives: these should NOT outrank Anthony's choice
        for alt in anchor.get("alternatives", []):
            alt_colors = alt["main_colors"]
            alt_arch = alt["archetype"]
            alt_rank = _rank_of(results, alt_colors, alt_arch)
            alt_label = alt.get("label", "/".join(sorted(alt_colors)))
            in_results = any(_colors_match(r["main_colors"], alt_colors) and _archetype_match(r["archetype"], alt_arch) for r in results[:3])
            alt_status = "OK" if not in_results or (in_top1 and not _config_in_top_n(results, alt_colors, alt_arch, n=1)) else "CHECK"
            print(f"           Alt: {alt_label} -> {alt_rank}  [{alt_status}]")

        per_pool.append({
            "pool_id": pool_id,
            "status": status,
            "rank": rank_str,
            "elapsed": round(elapsed, 2),
            "results": results,
        })

    total = len(anchors)
    pct = 100 * passed / total if total > 0 else 0.0
    overall_pass = pct >= 80.0

    print(f"\n{'='*65}")
    print(f"RESULTS: {passed}/{total} passed ({pct:.0f}%)  |  target: >=80%")
    print(f"STATUS:  {'PASS' if overall_pass else 'FAIL — calibration needed'}")
    return overall_pass, per_pool


# ---------------------------------------------------------------------------
# Smoke test (no Scryfall data needed)
# ---------------------------------------------------------------------------

def run_smoke_test() -> bool:
    """Verify edge cases work without real pool data."""
    result = select_archetypes([])
    assert result == [], f"Empty pool should return []; got {result}"

    land_only = [{"name": "Forest", "type_line": "Basic Land — Forest", "mana_cost": "",
                  "oracle_text": "", "colors": [], "color_identity": ["G"], "cmc": 0}]
    result = select_archetypes(land_only)
    assert result == [], f"Land-only pool should return []; got {result}"

    print("Smoke tests: PASS (empty pool + land-only pool)")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    smoke_ok = run_smoke_test()
    anchors = _load_anchor_pools()

    if SPLASH_ONLY:
        splash_ok = run_splash_signal_test(anchors)
        sys.exit(0 if splash_ok else 1)

    splash_ok = run_splash_signal_test(anchors)
    holdout_ok, per_pool = run_holdout_tests(anchors)

    print()
    if smoke_ok and splash_ok and holdout_ok:
        print("All Stage 2 tests passed.")
        sys.exit(0)
    else:
        flags = []
        if not splash_ok:
            flags.append("splash detection wrong")
        if not holdout_ok:
            flags.append("holdout below 80%")
        print(f"Failures: {', '.join(flags)}")
        sys.exit(1)
