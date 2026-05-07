"""Inspect key SOS cards for calibration."""
import json
from card_quality_scorer import score_card
from stage1_card_loader import load_card_from_scryfall

OC = "C:/Users/ajpbr/OneDrive/Desktop/The Oracle MTG/oracle_cards.json"
with open(OC, encoding="utf-8") as f:
    cards = json.load(f)
ni = {c["name"]: c for c in cards}

targets = [
    "Molten-Core Maestro",
    "Rearing Embermare",
    "Expressive Firedancer",
    "Spectacular Skywhale",
    "Abstract Paintmage",
    "Sanar, Unfinished Genius",
]

for name in targets:
    raw = ni.get(name)
    if raw is None:
        print(f"{name}: NOT FOUND")
        continue
    card = load_card_from_scryfall(raw)
    if card is None:
        print(f"{name}: load returned None")
        continue
    s = score_card(card)
    print(f"\n{name}")
    print(f"  type:  {raw.get('type_line','')}")
    print(f"  mana:  {raw.get('mana_cost','')}")
    print(f"  text:  {raw.get('oracle_text','')[:120]}")
    print(f"  rules_score={s['rules_score']:.2f}  base_quality={s['base_quality']:.2f}  llm_used={s['llm_used']}  confidence={s['confidence']:.2f}")
