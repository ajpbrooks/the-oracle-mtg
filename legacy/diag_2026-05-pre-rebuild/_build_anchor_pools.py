"""
One-time script: build stage2_anchor_pools.json from SOS Sealed Pools.xlsx
+ oracle_cards.json.

Run: python _build_anchor_pools.py
Output: stage2_anchor_pools.json

Pool mapping (from xlsx analysis + design brief):
  Pool_1  4.23.2026       sealed 81-card  Anthony: UR Prismari
  Pool_2  5.1.2026        sealed 80-card  Anthony: BW + R splash
                                            (Molten-Core Maestro / Fields of Strife)
  Pool_3  4.24.2026       smaller pool    Anthony: RW Lorehold
  Pool_4  4.23.2026 2     smaller pool    Anthony: BG Witherbloom
  Pool_5  5.1.2026 2      sealed 82-card  Anthony: UR Prismari Opus (over BG alt)
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

OC_PATH = "C:/Users/ajpbr/OneDrive/Desktop/The Oracle MTG/oracle_cards.json"
XLS_PATH = "test pools/SOS Sealed Pools.xlsx"
OUT_PATH = "stage2_anchor_pools.json"

# ---------------------------------------------------------------------------
# Load oracle_cards.json and build name lookup
# ---------------------------------------------------------------------------
print(f"Loading {OC_PATH}...")
with open(OC_PATH, encoding="utf-8") as f:
    all_cards = json.load(f)

name_idx: dict[str, dict] = {}
for c in all_cards:
    name_idx[c["name"]] = c
    if "card_faces" in c:
        front = c["card_faces"][0]["name"]
        if front not in name_idx:
            name_idx[front] = c
print(f"Loaded {len(all_cards)} oracle cards, {len(name_idx)} name entries")

# ---------------------------------------------------------------------------
# Parse xlsx pools
# ---------------------------------------------------------------------------
xl = pd.ExcelFile(XLS_PATH)

def strip_set_code(s: str) -> str:
    """Remove trailing '(SOS) 12' style set codes."""
    return re.sub(r'\s*\([A-Z]+\)\s*\d+\s*$', '', s).strip()

def parse_cards_col(df, col: int) -> list[str]:
    """Extract card names (with repeats) from a count-prefixed column."""
    cards = []
    for _, row in df.iterrows():
        if col >= len(row.index):
            continue
        val = str(row.iloc[col]).strip()
        if not val or val == "nan":
            continue
        val = strip_set_code(val)
        m = re.match(r'^(\d+)\s+(.+)', val)
        if m:
            cards.extend([m.group(2).strip()] * int(m.group(1)))
    return cards

def lookup_cards(card_names: list[str]) -> tuple[list[dict], list[str]]:
    """
    Look up card names in oracle_cards.json.
    Returns (found_scryfall_dicts, missed_names).
    """
    found = []
    missed = []
    for name in card_names:
        raw = name_idx.get(name)
        if raw is None:
            # Try front face of DFC ("A // B" → try "A")
            front = name.split(" // ")[0].strip()
            raw = name_idx.get(front)
        if raw is not None:
            found.append(raw)
        else:
            missed.append(name)
    return found, missed

# ---------------------------------------------------------------------------
# Pool metadata: sheet → expected deck choice (from xlsx analysis + brief)
# ---------------------------------------------------------------------------
POOL_META = [
    {
        "pool_id": "Pool_1",
        "sheet": "4.23.2026",
        "pool_col": 0,
        "expected_main_colors": ["R", "U"],
        "expected_archetype": "SOS Prismari Opus",
        "expected_splash": [],
        "notes": "81-card sealed pool. Anthony confirmed UR from 7 Islands + 8 Mountains in deck. "
                 "Molten-Core Maestro in deck as 1-pip R card; no splash needed in UR build.",
        "alternatives": [],
    },
    {
        "pool_id": "Pool_2",
        "sheet": "5.1.2026",
        "pool_col": 0,
        "expected_main_colors": ["W", "B"],
        "expected_archetype": "SOS Silverquill Repartee",
        "expected_splash": ["R"],
        "splash_card": "Molten-Core Maestro",
        "splash_dual": "Fields of Strife",
        "notes": "80-card sealed pool. Anthony played BW + R splash via Fields of Strife "
                 "for Molten-Core Maestro (1R, score expected >=7). Splash dual: Fields of Strife "
                 "(color_identity=[R,W]). Pool 2 is the primary splash calibration anchor.",
        "alternatives": [],
    },
    {
        "pool_id": "Pool_3",
        "sheet": "4.24.2026",
        "pool_col": 0,
        "expected_main_colors": ["R", "W"],
        "expected_archetype": "SOS Lorehold Flashback",
        "expected_splash": [],
        "notes": "Pool with Fields of Strife. Anthony played RW with 8 Mountains + 8 Plains. "
                 "Colossus of the Blood Age, Expressive Firedancer, Wilt in the Heat (R); "
                 "Aziza, Owlin Historian, Spirit Mascot, Summoned Dromedary (W).",
        "alternatives": [],
    },
    {
        "pool_id": "Pool_4",
        "sheet": "4.23.2026 2",
        "pool_col": 0,
        "expected_main_colors": ["B", "G"],
        "expected_archetype": "SOS Witherbloom Infusion",
        "expected_splash": [],
        "notes": "BG Witherbloom pool. Anthony played essentially the full pool. "
                 "Postmortem Professor, Grapple with Death, Pest Mascot, Witherbloom Charm.",
        "alternatives": [],
    },
    {
        "pool_id": "Pool_5",
        "sheet": "5.1.2026 2",
        "pool_col": 0,
        "expected_main_colors": ["R", "U"],
        "expected_archetype": "SOS Prismari Opus",
        "expected_splash": [],
        "notes": "82-card sealed pool. Anthony chose UR Prismari Opus over BG alternative. "
                 "Stage 2 must rank UR #1 with BG in top 3 (Pool 5 is the Opus vs Witherbloom decision pressure test).",
        "alternatives": [
            {"main_colors": ["B", "G"], "archetype": "SOS Witherbloom Infusion", "label": "BG Dellian Fel alt"},
        ],
    },
]

# ---------------------------------------------------------------------------
# Build and save
# ---------------------------------------------------------------------------
output = {"pools": []}

for meta in POOL_META:
    sheet = meta["sheet"]
    print(f"\nBuilding {meta['pool_id']} from sheet '{sheet}'...")

    df = xl.parse(sheet, header=None).fillna("")
    pool_names = parse_cards_col(df, meta["pool_col"])
    print(f"  Raw card count: {len(pool_names)}")

    scryfall_dicts, missed = lookup_cards(pool_names)
    print(f"  Found in oracle_cards.json: {len(scryfall_dicts)}  Missed: {len(missed)}")
    if missed:
        print(f"  MISSED: {missed[:10]}")

    entry = {k: v for k, v in meta.items() if k not in ("sheet", "pool_col")}
    entry["cards"] = scryfall_dicts
    entry["pool_size_raw"] = len(pool_names)
    entry["cards_found"] = len(scryfall_dicts)
    entry["cards_missed"] = missed
    output["pools"].append(entry)

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

print(f"\nSaved {OUT_PATH} with {len(output['pools'])} pools.")
