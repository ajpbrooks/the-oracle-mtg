"""Check scores of key splash candidate cards with LLM enabled."""
import json, sys
sys.path.insert(0, ".")

OC = "C:/Users/ajpbr/OneDrive/Desktop/The Oracle MTG/oracle_cards.json"
with open(OC, encoding="utf-8") as f:
    cards = json.load(f)
ni = {c["name"]: c for c in cards}

from stage2_archetype_selector import load_pool

targets = [
    "Molten-Core Maestro", "Rearing Embermare", "Strife Scholar",
    "Lorehold Charm", "Colossus of the Blood Age", "Burst Lightning",
    "Expressive Firedancer", "Spectacular Skywhale", "Thunderdrum Soloist",
]
test_cards = [ni[t] for t in targets if t in ni]
pool = load_pool(test_cards)
print("Card scores (with LLM fallback):")
for c in sorted(pool, key=lambda x: -x.base_quality):
    print(f"  {c.name}: score={c.base_quality:.2f}  pips_R={c.pip_count_in_color('R')}  colors={c.colors}")
