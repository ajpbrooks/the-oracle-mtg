import pandas as pd
import json

with open('synergy_graph.json', 'r') as f:
    synergy_graph = json.load(f)

# Load card data and synergy scores
df = pd.read_csv('tmnt_cards.csv')
with open('synergy_scores.json', 'r') as f:
    scores = json.load(f)

# Add synergy score to the dataframe
df['synergy_score'] = df['name'].map(scores).fillna(0)

# Calculate Price-to-Power Ratio (PPR)
# Use price_usd; fall back to 0.01 if missing or zero to avoid division issues
df['price_usd'] = pd.to_numeric(df['price_usd'], errors='coerce').fillna(0.01)
df['ppr'] = df['price_usd'] / df['synergy_score'].replace(0, 0.01)

# Sort by best value (lowest PPR) — only cards with meaningful synergy score
valuable = df[df['synergy_score'] > 2].sort_values('ppr').head(20)

print("=== ORACLE PPR SCANNER — BEST VALUE CARDS (Low Price / High Synergy) ===")
print("Rank | Card | Price (USD) | Synergy Score | PPR | Key Mechanics")
print("-" * 90)
for rank, row in enumerate(valuable.itertuples(), 1):
    card = row.name
    price = row.price_usd
    score = row.synergy_score
    ppr = round(row.ppr, 2)
    mechs = synergy_graph.get(card, []) if 'synergy_graph' in globals() else "N/A"
    print(f"{rank:2d}   | {card} | ${price:.2f} | {score:.1f} | {ppr} | {mechs}")

# Also show a couple high-price / high-synergy for comparison
print("\n=== HIGH SYNERGY BUT EXPENSIVE (watch these) ===")
expensive_high = df[df['synergy_score'] > 6].sort_values('price_usd', ascending=False).head(5)
for row in expensive_high.itertuples():
    print(f"{row.name} — ${row.price_usd:.2f} | Score {row.synergy_score:.1f}")

print("\nPPR data ready for further filtering or export.")