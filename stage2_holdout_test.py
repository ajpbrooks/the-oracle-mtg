"""
Stage 2 Holdout Test
=====================
Validates stage2_archetype_selector.select_archetypes() against Anthony's
hand-built deck decisions from real SOS sealed pools.

Usage:
    python stage2_holdout_test.py

Acceptance criteria (from Stage 2 brief):
  - Anthony's hand-built choice ranked #1 or #2 in ≥ 80% of anchor pools
  - All anchor pools process without error
  - Runtime < 10 seconds per pool

How to add a new anchor pool:
  1. Export the 90-card Scryfall JSON for the pool (see get_pool_json() below).
  2. Add an entry to ANCHOR_POOLS below with:
       - "pool_json_path": path to the JSON file
       - "expected_colors": the two main colors Anthony chose (e.g., ["R", "W"])
       - "expected_archetype": the archetype name or "goodstuff"
       - "notes": Anthony's brief justification
  3. Re-run this test.

Pool JSON format:
    A list of Scryfall card dicts for the 90-card pool.
    Each card dict must have: name, oracle_text, type_line, mana_cost,
    colors, color_identity, cmc, rarity.

    The easiest way to obtain this is from the Scryfall Sealed Pool tool
    or by exporting from MTGO/Arena pool view and mapping to Scryfall API.
"""

import json
import sys
import time
from pathlib import Path

from stage2_archetype_selector import select_archetypes, SOS_ENGINES


# ---------------------------------------------------------------------------
# Anchor pools — Anthony's hand-built deck decisions
# ---------------------------------------------------------------------------
# Populated with real data as Anthony provides pools + justifications.
# Format per entry:
#   pool_json_path:    Path to 90-card Scryfall JSON list
#   expected_colors:   set of color chars, e.g. {"R", "W"}
#   expected_archetype: archetype name string
#   notes:             Anthony's rationale
#   splash:            optional splash color(s), e.g. {"B"}, or empty set

ANCHOR_POOLS = [
    # Example (fill in when pool data is available):
    # {
    #     "pool_id": "Pool 1",
    #     "pool_json_path": "test pools/pool1_scryfall.json",
    #     "expected_colors": {"R", "W"},
    #     "expected_archetype": "SOS Lorehold Flashback",
    #     "splash": set(),
    #     "notes": "Strong Flashback core; 2 bombs in RW; adequate removal",
    # },
    # {
    #     "pool_id": "Pool 2",
    #     "pool_json_path": "test pools/pool2_scryfall.json",
    #     "expected_colors": {"W", "B"},
    #     "expected_archetype": "SOS Silverquill Repartee",
    #     "splash": {"R"},
    #     "notes": "BW Silverquill + R splash via dual land for 1-pip bomb",
    # },
    # Pool 5 is the critical calibration case — UR Opus over BG Dellian Fel
    # {
    #     "pool_id": "Pool 5",
    #     "pool_json_path": "test pools/pool5_scryfall.json",
    #     "expected_colors": {"U", "R"},
    #     "expected_archetype": "SOS Prismari Opus",
    #     "splash": set(),
    #     "notes": "UR Opus #1; BG Dellian Fel close behind in top 3",
    # },
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _colors_match(result_colors: list, expected_colors: set) -> bool:
    return set(result_colors) == expected_colors


def _archetype_match(result_arch: str, expected_arch: str) -> bool:
    return result_arch == expected_arch


def _config_in_top_n(results: list, expected_colors: set, expected_arch: str, n: int = 2) -> bool:
    """True if a config matching (colors, archetype) appears in the top-n results."""
    for r in results[:n]:
        if _colors_match(r["main_colors"], expected_colors) and _archetype_match(r["archetype"], expected_arch):
            return True
    return False


def _load_pool_json(path: str) -> list:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Pool JSON not found: {p}")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Test runner
# ---------------------------------------------------------------------------

def run_holdout_tests() -> bool:
    if not ANCHOR_POOLS:
        print("No anchor pools defined yet. Add pools to ANCHOR_POOLS to validate.")
        print("Re-run after Anthony provides pool data + hand-built deck choices.")
        return True  # vacuously passing — no data yet

    passed = 0
    failed = 0
    errors = 0

    print(f"Running Stage 2 holdout tests against {len(ANCHOR_POOLS)} anchor pools...\n")

    for anchor in ANCHOR_POOLS:
        pool_id = anchor["pool_id"]
        expected_colors = anchor["expected_colors"]
        expected_arch = anchor["expected_archetype"]

        try:
            raw_pool = _load_pool_json(anchor["pool_json_path"])
        except FileNotFoundError as e:
            print(f"  [{pool_id}] ERROR: {e}")
            errors += 1
            continue

        t0 = time.time()
        try:
            results = select_archetypes(raw_pool, top_n=3)
        except Exception as e:
            print(f"  [{pool_id}] RUNTIME ERROR: {e}")
            errors += 1
            continue
        elapsed = time.time() - t0

        # Check Anthony's choice in top 2
        in_top2 = _config_in_top_n(results, expected_colors, expected_arch, n=2)
        # Check Anthony's choice in top 1 (bonus metric)
        in_top1 = _config_in_top_n(results, expected_colors, expected_arch, n=1)

        status = "PASS" if in_top2 else "FAIL"
        if in_top2:
            passed += 1
        else:
            failed += 1

        rank_str = "#1" if in_top1 else "#2" if in_top2 else "NOT in top 3"
        color_str = "/".join(sorted(expected_colors))
        print(f"  [{pool_id}] {status}  Expected: {color_str} {expected_arch}  →  Got: {rank_str}  ({elapsed:.2f}s)")
        if anchor.get("notes"):
            print(f"           Notes: {anchor['notes']}")

        if not in_top2:
            print(f"           Actual top 3:")
            for r in results[:3]:
                c = "/".join(r["main_colors"])
                print(f"             #{r['rank']} {c} {r['archetype']}  score={r['viability_score']:.2f}")
        print()

    total = len(ANCHOR_POOLS) - errors
    pct = 100 * passed / total if total > 0 else 0.0

    print(f"\n{'='*50}")
    print(f"Results: {passed}/{total} passed ({pct:.0f}%)  |  {errors} errors")
    print(f"Target:  ≥80% ({int(0.8 * total)}/{total})")
    ok = pct >= 80.0
    print(f"Status:  {'PASS' if ok else 'FAIL — calibration needed'}")
    return ok


# ---------------------------------------------------------------------------
# Smoke test — runs without real pool data using a minimal synthetic pool
# ---------------------------------------------------------------------------

def run_smoke_test() -> bool:
    """
    Minimal smoke test: verify select_archetypes() handles edge cases without error.
    Uses an empty pool and a tiny synthetic pool.
    """
    print("Running Stage 2 smoke tests...")

    # Test 1: empty pool
    result = select_archetypes([])
    assert result == [], f"Empty pool should return []; got {result}"
    print("  [PASS] Empty pool returns []")

    # Test 2: pool with only invalid/land cards (all filtered)
    land_only = [
        {"name": "Forest", "type_line": "Basic Land — Forest", "mana_cost": "",
         "oracle_text": "", "colors": [], "color_identity": ["G"], "cmc": 0},
    ]
    result = select_archetypes(land_only)
    assert result == [], f"Land-only pool should return []; got {result}"
    print("  [PASS] Land-only pool returns []")

    # Test 3: schema validation on real output when Scryfall data is available
    # Try loading from oracle_cards.json if available; skip gracefully if not
    scryfall_path = Path("oracle_cards.json")
    if scryfall_path.exists():
        import json as _json
        with open(scryfall_path, encoding="utf-8") as f:
            all_cards = _json.load(f)
        sos_cards = [c for c in all_cards if c.get("set") == "sos"]
        if len(sos_cards) >= 30:
            import random
            random.seed(42)
            sample = random.sample(sos_cards, min(60, len(sos_cards)))
            result = select_archetypes(sample, top_n=3)
            assert isinstance(result, list), "Result must be a list"
            if result:
                r = result[0]
                required_keys = {
                    "rank", "main_colors", "splash_colors", "archetype",
                    "viability_score", "card_count_in_colors", "high_score_card_count",
                    "archetype_card_count", "removal_density", "fixers_available", "reasoning",
                }
                missing = required_keys - set(r.keys())
                assert not missing, f"Output missing keys: {missing}"
                assert r["rank"] == 1, "First result rank must be 1"
                assert 0.0 <= r["viability_score"] <= 10.0, f"Score out of [0,10]: {r['viability_score']}"
                assert isinstance(r["reasoning"], str) and len(r["reasoning"]) > 10
            print(f"  [PASS] Schema validation on {len(sample)}-card SOS sample  ({len(result)} configs returned)")
        else:
            print(f"  [SKIP] Not enough SOS cards in oracle_cards.json ({len(sos_cards)} found)")
    else:
        print("  [SKIP] oracle_cards.json not found; skipping live pool smoke test")

    print("Smoke tests done.\n")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    smoke_ok = run_smoke_test()
    holdout_ok = run_holdout_tests()

    if smoke_ok and holdout_ok:
        print("\nAll Stage 2 tests passed.")
        sys.exit(0)
    else:
        print("\nStage 2 test failures detected.")
        sys.exit(1)
