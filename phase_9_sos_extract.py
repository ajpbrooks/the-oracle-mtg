"""
Phase 9 — SOS Card Extraction
==============================
Extracts unique SOS cards from stage2_anchor_pools.json for use as
profiler input. Outputs a slim Scryfall representation with only the
fields the profiler needs: name, mana_cost, cmc, type_line, oracle_text,
colors, color_identity, keywords, power, toughness.

Excludes: basic lands, tokens (no oracle_id), DFC backsides.
"""

import json
import sys
from pathlib import Path

ANCHOR_FILE = Path("stage2_anchor_pools.json")
OUTPUT_FILE = Path("phase_9_sos_cards.json")

SLIM_FIELDS = [
    "name", "mana_cost", "cmc", "type_line", "oracle_text",
    "colors", "color_identity", "keywords", "power", "toughness",
    "layout",
]


def is_basic_land(card: dict) -> bool:
    tl = card.get("type_line", "")
    return "Basic Land" in tl


def is_token(card: dict) -> bool:
    # Tokens have no oracle_id in Scryfall format
    return not card.get("oracle_id")


def is_dfc_backside(card: dict) -> bool:
    # DFC backsides appear in card_faces but NOT as top-level cards in pool
    # stage2_anchor_pools stores top-level cards (front face canonical name)
    # so this check is a safety net
    layout = card.get("layout", "normal")
    return layout in ("transform", "modal_dfc") and "//" not in card.get("name", "")


def slim_card(card: dict) -> dict:
    """Return slim representation with just the profiler-needed fields."""
    result = {}
    for field in SLIM_FIELDS:
        val = card.get(field)
        if val is not None:
            result[field] = val

    # For DFC cards, merge front-face oracle_text if missing at top level
    if "oracle_text" not in result and "card_faces" in card:
        faces = card["card_faces"]
        oracle_parts = [f.get("oracle_text", "") for f in faces if f.get("oracle_text")]
        if oracle_parts:
            result["oracle_text"] = " // ".join(oracle_parts)
        # Merge colors too
        if "colors" not in result and faces:
            colors = set()
            for f in faces:
                colors.update(f.get("colors", []))
            result["colors"] = sorted(colors)
        if "mana_cost" not in result and faces:
            result["mana_cost"] = faces[0].get("mana_cost", "")

    return result


def main():
    print(f"Reading {ANCHOR_FILE}...")
    with open(ANCHOR_FILE, encoding="utf-8") as f:
        data = json.load(f)

    seen_names = set()
    unique_cards = []
    total_card_slots = 0

    for pool in data["pools"]:
        for card in pool["cards"]:
            total_card_slots += 1
            name = card.get("name", "")
            if name in seen_names:
                continue
            if is_basic_land(card):
                continue
            if is_token(card):
                continue
            seen_names.add(name)
            unique_cards.append(slim_card(card))

    # Sort alphabetically for stable ordering
    unique_cards.sort(key=lambda c: c.get("name", ""))

    output = {
        "_description": "Unique non-basic, non-token SOS cards extracted from stage2_anchor_pools.json for Phase 9 profiler input.",
        "_source": "stage2_anchor_pools.json",
        "_pool_count": len(data["pools"]),
        "_total_card_slots": total_card_slots,
        "_unique_card_count": len(unique_cards),
        "cards": unique_cards,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Total card slots across all pools: {total_card_slots}")
    print(f"Unique non-basic cards: {len(unique_cards)}")
    print(f"Written to {OUTPUT_FILE}")

    # Print color distribution
    from collections import Counter
    color_counter = Counter()
    for c in unique_cards:
        colors = tuple(sorted(c.get("colors", [])))
        color_counter[colors] += 1
    print("\nColor distribution:")
    for colors, count in sorted(color_counter.items(), key=lambda x: -x[1]):
        label = "".join(colors) if colors else "colorless"
        print(f"  {label:10s}: {count}")

    return unique_cards


if __name__ == "__main__":
    main()
