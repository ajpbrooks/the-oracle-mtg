"""
Phase 1C-A Test Card Scorer
============================
Scores the 5 targeted test cards from the Phase 1C-A brief to measure
before/after deltas for each mechanic implementation.

Run before and after each mechanic to confirm expected score movement.

Usage:
    python test_1c_cards.py
"""

import json
import sys
from pathlib import Path

from card_quality_scorer import score_card
from stage1_card_loader import load_card_from_scryfall

TARGET_NAMES = {
    "topiary lecturer",
    "tester of the tangential",
    "magmablood archaic",
    "vastlands scavenger",
    "practiced offense",
    # Also check Wildgrowth Archaic (Phase 1B 0/0 Converge, should be stable)
    "wildgrowth archaic",
    # Cheerful Osteomancer (Prepare holdout, should stay in 5.0-5.5)
    "cheerful osteomancer",
}

SCRYFALL_PATH = Path("oracle_cards.json")

def main():
    if not SCRYFALL_PATH.exists():
        print(f"ERROR: {SCRYFALL_PATH} not found.", file=sys.stderr)
        sys.exit(1)

    with open(SCRYFALL_PATH, encoding="utf-8") as f:
        all_cards = json.load(f)

    sos_cards = [c for c in all_cards if c.get("set") == "sos"]
    print(f"Scanning {len(sos_cards)} SOS cards...\n")

    results = []
    for scryfall_dict in sos_cards:
        name = scryfall_dict.get("name", "").lower()
        # DFC names may contain " // "
        base_name = name.split(" // ")[0].strip()
        if base_name not in TARGET_NAMES and name not in TARGET_NAMES:
            continue

        card = load_card_from_scryfall(scryfall_dict)
        if card is None:
            print(f"  [SKIP] {scryfall_dict.get('name')}: load returned None")
            continue

        result = score_card(card)
        result["mana_cost"] = card.mana_cost
        result["type_line"]  = card.type_line
        result["oracle_text"] = card.oracle_text[:120] + "..." if len(card.oracle_text) > 120 else card.oracle_text
        result["power"]      = card.power
        result["toughness"]  = card.toughness
        results.append(result)

    if not results:
        print("No test cards found. Check card names and set code.")
        return

    results.sort(key=lambda r: r["name"])

    print(f"{'Card':<35} {'Score':>6}  {'Rules':>6}  {'Class':>6}  {'CA':>5}  {'Evasion':>7}  {'P/T':<7}  LLM?")
    print("-" * 105)
    for r in results:
        pt = f"{r.get('power',0)}/{r.get('toughness',0)}"
        llm = "[LLM]" if r.get("llm_used") else ""
        print(
            f"{r['name']:<35} {r['base_quality']:>6.2f}  {r['rules_score']:>6.2f}  "
            f"{r['class_rate']:>6.2f}  {r['ca']:>5.2f}  {r['evasion']:>7.2f}  {pt:<7}  {llm}"
        )
        if r.get("oracle_text"):
            print(f"  {r['oracle_text']}")
        print()

if __name__ == "__main__":
    main()
