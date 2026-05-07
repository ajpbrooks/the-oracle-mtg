import pandas as pd
import json
from role_taxonomy import classify_batch, MUTAGEN_ENGINE   # ← Claude's module

class OracleEngine:
    """OracleEngine v12 – Clean orchestrator using Claude's role-taxonomy classifier."""

    def __init__(self):
        self.tmnt_df = None
        self.full_df = None
        self.revival_candidates = None
        print("OracleEngine v12 initialized – using Claude's role-taxonomy classifier.")

    def load_data(self, tmnt_path='tmnt_cards.csv', full_mtg_path='default-cards.json'):
        print("Loading TMNT data...")
        self.tmnt_df = pd.read_csv(tmnt_path)
        print(f"TMNT cards: {len(self.tmnt_df)}")
        
        print("Loading full MTG data...")
        with open(full_mtg_path, encoding='utf-8') as f:
            full_data = json.load(f)
        self.full_df = pd.DataFrame(full_data)
        self.full_df = self.full_df[['name', 'oracle_text', 'keywords', 'mana_cost', 'cmc', 
                                     'type_line', 'colors', 'set', 'set_name', 'rarity']]
        self.full_df['price_usd'] = 0.5  # placeholder
        print(f"Full MTG cards loaded: {len(self.full_df)}\n")

    def score_revival(self, min_score=6.0):
        print("Scoring revival with role-taxonomy classifier...")
        cards = self.full_df.to_dict('records')
        
        results = classify_batch(
            cards,
            MUTAGEN_ENGINE,
            min_tier="B",          # adjust to "C" if you want more candidates
            name_key="name",
            oracle_key="oracle_text",
            type_key="type_line"
        )
        
        # Add PPR
        revival_list = []
        for c in results:
            price = 0.5  # placeholder
            ppr = round(price / (c.score + 0.1), 2) if c.score > 0 else 999
            revival_list.append({
                'name': c.card_name,
                'score': c.score,
                'ppr': ppr,
                'tier': c.tier,
                'roles': [r.role_name for r in c.roles],
                'flags': c.flags,
                'snippet': c.oracle_text[:150]
            })
        
        self.revival_candidates = pd.DataFrame(revival_list)
        self.revival_candidates = self.revival_candidates.sort_values('score', ascending=False)
        
        print(f"Found {len(self.revival_candidates)} revival candidates.")
        return self.revival_candidates.head(12)

    def quick_summary(self):
        print("\n=== ORACLE ENGINE v12 STATUS ===")
        print(f"TMNT cards: {len(self.tmnt_df) if self.tmnt_df is not None else 0}")
        print(f"Full MTG cards: {len(self.full_df) if self.full_df is not None else 0}")
        if self.revival_candidates is not None:
            print(f"Revival candidates: {len(self.revival_candidates)}")
        print("Role-taxonomy classifier (Claude) active.")

# === RUN IT ===
if __name__ == "__main__":
    engine = OracleEngine()
    engine.load_data()
    top_revivals = engine.score_revival(min_score=6.0)
    engine.quick_summary()
    
    print("\n=== TOP 12 REVIVAL CANDIDATES (v12 role-taxonomy) ===")
    print(top_revivals[['name', 'score', 'ppr', 'tier', 'roles', 'flags']].to_string(index=False))