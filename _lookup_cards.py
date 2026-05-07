import json, os, sys

OC_PATH = "C:/Users/ajpbr/OneDrive/Desktop/The Oracle MTG/oracle_cards.json"

with open(OC_PATH, encoding="utf-8") as f:
    all_cards = json.load(f)

sos = [c for c in all_cards if c.get("set") == "sos"]
print(f"SOS cards in oracle_cards.json: {len(sos)}")

name_idx = {}
for c in all_cards:
    name_idx[c["name"]] = c
    # Also index front face of DFC
    if "card_faces" in c:
        front = c["card_faces"][0]["name"]
        if front not in name_idx:
            name_idx[front] = c

targets = [
    "Molten-Core Maestro", "Fields of Strife", "Spectacular Skywhale",
    "Thunderdrum Soloist", "Expressive Firedancer", "Burst Lightning",
    "Abstract Paintmage", "Sanar, Unfinished Genius", "Deluge Virtuoso",
    "Stress Dream", "Homesickness", "Pigment Wrangler", "Run Behind",
    "Rapturous Moment", "Seize the Spoils", "Unsubtle Mockery",
    "Tackle Artist", "Muse's Encouragement", "Spectacle Summit",
    "Spiritcall Enthusiast",
]
print("\nKey card colors:")
for t in targets:
    c = name_idx.get(t)
    if c:
        print(f"  {t}: colors={c.get('colors')} ci={c.get('color_identity')} mana={c.get('mana_cost','')}")
    else:
        print(f"  {t}: NOT FOUND")
