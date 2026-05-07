import pandas as pd
import json
from collections import Counter

# Load data
df = pd.read_csv('tmnt_cards.csv')
with open('synergy_scores.json', 'r') as f:
    scores = json.load(f)
with open('synergy_graph.json', 'r') as f:
    synergy_graph = json.load(f)

df['synergy_score'] = df['name'].map(scores).fillna(0)
df['price_usd'] = pd.to_numeric(df['price_usd'], errors='coerce').fillna(0.01)
df['ppr'] = df['price_usd'] / df['synergy_score'].replace(0, 0.01)   # Ensure ppr exists on main df

def get_color_identity(colors_str):
    if pd.isna(colors_str) or colors_str == '':
        return []
    return [c.strip().upper() for c in str(colors_str).split(';') if c.strip()]

df['color_id'] = df['colors'].apply(get_color_identity)

def curve_bonus(cmc):
    if cmc <= 1: return 1.6
    elif cmc == 2: return 1.9
    elif cmc == 3: return 1.7
    elif cmc == 4: return 1.3
    else: return 0.7

df['curve_bonus'] = df['cmc'].apply(curve_bonus)

# Main colors (G/U dominant)
color_counts = Counter()
non_lands_df = df[~df['type_line'].str.contains('Land', na=False)]
for _, row in non_lands_df.sort_values('synergy_score', ascending=False).head(40).iterrows():
    for c in row['color_id']:
        color_counts[c] += row['synergy_score']

main_colors = [c for c, _ in color_counts.most_common(2)]
print(f"Detected main colors: {main_colors}")

# Color penalty
def color_penalty(color_id, main_colors):
    if not color_id: return 1.0
    matching = len(set(color_id) & set(main_colors))
    if matching == len(color_id): return 1.0
    elif matching >= 1: return 0.65
    else: return 0.20

non_lands = non_lands_df.copy()
non_lands['color_penalty'] = non_lands.apply(lambda row: color_penalty(row['color_id'], main_colors), axis=1)
non_lands['final_score'] = (non_lands['synergy_score'] * non_lands['curve_bonus'] * 
                           non_lands['color_penalty'] * (5 / (non_lands['ppr'] + 0.1)))

# Build non-lands with realistic multiples
decklist = []
remaining = 23
candidates = non_lands.sort_values('final_score', ascending=False)

for _, card in candidates.iterrows():
    if remaining <= 0: break
    name = card['name']
    max_copies = 3 if (card['price_usd'] < 0.20 and card['synergy_score'] > 7) else \
                 2 if (card['price_usd'] < 0.40 and card['synergy_score'] > 5) else 1
    copies = min(max_copies, remaining)
    for _ in range(copies):
        decklist.append({
            'name': name,
            'cmc': card['cmc'],
            'synergy_score': card['synergy_score'],
            'final_score': card['final_score'],
            'mechanics': synergy_graph.get(name, []),
            'color_id': card['color_id']
        })
    remaining -= copies

# LAND FIX: Basics first, then good fixing
lands_df = df[df['type_line'].str.contains('Land', na=False)].copy()

basic_map = {'G': 'Forest', 'U': 'Island', 'B': 'Swamp', 'R': 'Mountain', 'W': 'Plains'}
basics_needed = [basic_map[c] for c in main_colors if c in basic_map]
basics = lands_df[lands_df['name'].isin(basics_needed)].head(12)

# Good fixing (prefer untapped)
def is_tapped_land(text):
    text = str(text).lower()
    return 'enters tapped' in text or 'enters the battlefield tapped' in text

lands_df['is_tapped'] = lands_df['oracle_text'].apply(is_tapped_land)
good_fixing = lands_df[~lands_df['is_tapped']].sort_values('price_usd').head(8)

selected_lands_df = pd.concat([basics, good_fixing]).head(17)
if len(selected_lands_df) < 17:
    extra_basics = lands_df[lands_df['name'].str.contains('Forest|Island', na=False)].head(17 - len(selected_lands_df))
    selected_lands_df = pd.concat([selected_lands_df, extra_basics])

selected_lands = selected_lands_df.to_dict('records')

# Output
print("\n=== ORACLE MUTAGEN ENGINE v6.1 — FIXED G/U SEALED DECK ===")
print(f"Main colors: {main_colors}\n")

print("=== MAIN DECK ===")
counts = Counter(item['name'] for item in decklist)
for name, count in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
    sample = next(item for item in decklist if item['name'] == name)
    print(f"{count}x {name} (CMC {sample['cmc']}) — Score {sample['final_score']:.1f} | {sample['mechanics']}")

print("\n=== LANDS (exactly 17) ===")
land_counts = Counter(item['name'] for item in selected_lands)
for name, count in sorted(land_counts.items(), key=lambda x: (-x[1], x[0])):
    print(f"{count}x {name}")

print("\n=== MANA CURVE ===")
curve = Counter(item['cmc'] for item in decklist)
for cmc in sorted(curve.keys()):
    print(f"CMC {int(cmc)}: {curve[cmc]} cards")

print("\nFixed: ppr column restored + stronger basic land priority.")