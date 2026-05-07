import pandas as pd
import json

# Load TMNT (existing)
tmnt = pd.read_csv('tmnt_cards.csv')
print(f"TMNT cards loaded: {len(tmnt)}")

# Load full MTG Default Cards (Scryfall bulk)
with open('default-cards.json', encoding='utf-8') as f:
    full_data = json.load(f)

full_df = pd.DataFrame(full_data)
print(f"Full MTG cards loaded: {len(full_df)}")

# Keep only useful columns (matches our TMNT structure)
full_df = full_df[['name', 'oracle_text', 'keywords', 'mana_cost', 'cmc', 'type_line', 'power', 'toughness', 'colors', 'set', 'set_name', 'rarity']]

# Quick preview of old cards that might love Mutagen/Counter
print("\n=== SAMPLE OLD CARDS (for revival testing) ===")
sample = full_df[full_df['oracle_text'].str.contains('counter|token|enters', na=False, case=False)].head(10)
print(sample[['name', 'oracle_text']].to_string())

print("\nFull MTG data ready for synergy graph, revival scoring, and PPR on the entire history of Magic.")