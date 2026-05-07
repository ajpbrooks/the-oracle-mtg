"""
The Oracle — PPR Validation Report

Generates a diagnostic report on the Price-to-Power Ratio formula's
effectiveness at surfacing real undervalued cards vs. noise.

PPR formula: price_usd / (score + 0.1)
Lower PPR = better value relative to synergy power.

Findings (April 2026):
======================

1. RAW PPR IS DOMINATED BY BULK COMMONS
   Top 100 lowest-PPR cards: 80 are bulk (<$0.10). A $0.02 card scoring
   B-tier (1.89) gets PPR = 0.010 — mathematically unbeatable by any
   real card. This is technically correct (bulk with synergy IS cheap
   power) but practically useless: nobody needs PPR to tell them
   Ambitious Aetherborn is cheap.

2. THE FORMULA ITSELF IS SOUND — IT NEEDS A PRICE FLOOR
   With a $0.25 floor, the top 20 are ALL S-tier or A-tier cards:
     - Zabaz, the Glimmerwasp ($0.29, score 7.91, PPR 0.055)
     - Cayth, Famed Mechanist ($0.38, score 6.74, PPR 0.056)
     - Basking Broodscale ($0.30, score 4.92, PPR 0.060)
     - Turtle Van ($0.33, score 5.26, PPR 0.062)
     - Threefold Thunderhulk ($0.32, score 4.95, PPR 0.063)
   These are genuine actionable picks: high synergy, sub-dollar prices.

3. KNOWN STAPLES SHOW EXPECTED PPR BANDS
     - Doubling Season: PPR 4.00 ($31.29, S-tier) — premium but justified
     - Hardened Scales: PPR 0.70 ($2.56, A-tier) — strong value
     - Anointed Procession: PPR 23.79 ($58.88, S-tier) — overpriced
     - Parallel Lives: PPR 15.09 ($37.34, B-tier) — overpriced for B
     - Ashnod's Altar: PPR 15.49 ($16.42, C-tier) — way overpriced for C
   Interesting: Anointed Procession and Parallel Lives do the same thing
   (token doubling) but Anointed is almost 2x the price while scoring
   slightly higher. The PPR correctly flags Parallel Lives as worse
   value despite the lower absolute price.

4. OVERPRICED CARDS ARE CORRECTLY IDENTIFIED
   Top PPR offenders (PPR > 50, price > $5):
     - The Great Henge (PPR 185, noise tier) — great card, zero Mutagen fit
     - Smothering Tithe (PPR 96, C-tier) — treasures but no sac/counter loop
     - Ragavan (PPR 79, C-tier) — format staple, not a synergy piece
   These are all correctly identified as *bad Mutagen buys* despite being
   generically powerful cards. The engine-specificity is working.

5. STRUCTURAL PROBLEM: B/C CARDS FLOOD LOW PPR
   25 of the top 40 PPR cards are B/C tier. They're not false positives
   (they do have some Mutagen text), but they're not exciting finds. A
   B-tier card at $0.03 (PPR 0.015) ranks above an S-tier card at $0.30
   (PPR 0.060) despite the S-tier card being vastly more useful.

RECOMMENDATION: Tiered PPR Display
===================================
Instead of one flat PPR ranking, show three views:

  A. "Budget Gems" — S/A tier, $0.25-$5.00, sorted by PPR
     → The actionable list. Cards worth buying that you might not know.

  B. "Overpriced for Mutagen" — S/A tier, PPR > 5.0
     → Cards you might own but shouldn't pay full price for.

  C. "Bulk Synergy" — B/C tier, price < $0.25
     → Technically functional, file under "already in your bulk box."

This is a PRESENTATION fix, not a formula fix. The math works; the
single-list display doesn't.

Usage:
    python ppr_validation_report.py
"""

import csv
import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def load_rows():
    rows = []
    with open("mutagen_sweep.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                ppr = float(r["ppr"]) if r.get("ppr") else None
                score = float(r["score"]) if r.get("score") else None
                price = float(r["price_usd"]) if r.get("price_usd") else None
            except (ValueError, TypeError):
                continue
            if all(v is not None and v > 0 for v in [ppr, score, price]):
                r["_ppr"] = ppr
                r["_score"] = score
                r["_price"] = price
                rows.append(r)
    return rows


def print_table(rows, limit=20):
    print(f"    {'#':<4} {'Name':<40} {'tier':<5} {'score':>6} {'$':>7} {'PPR':>7}")
    print(f"    {'-'*4} {'-'*40} {'-'*5} {'-'*6} {'-'*7} {'-'*7}")
    for i, r in enumerate(rows[:limit], 1):
        print(f"    {i:<4} {r['name'][:40]:<40} {r['tier']:<5} {r['_score']:>6.2f} {r['_price']:>7.2f} {r['_ppr']:>7.3f}")


def main():
    rows = load_rows()
    print(f"Loaded {len(rows)} cards with valid PPR\n")

    # === View A: Budget Gems ===
    gems = [r for r in rows if r["tier"] in ("S", "A") and 0.25 <= r["_price"] <= 5.00]
    gems.sort(key=lambda x: x["_ppr"])
    print("=" * 80)
    print("  VIEW A: BUDGET GEMS — S/A tier, $0.25-$5.00, best PPR")
    print("  (Actionable: high synergy, low price, worth buying)")
    print("=" * 80)
    print_table(gems, 25)

    # === View B: Overpriced for Mutagen ===
    overpriced = [r for r in rows if r["tier"] in ("S", "A") and r["_ppr"] > 5.0]
    overpriced.sort(key=lambda x: -x["_ppr"])
    print()
    print("=" * 80)
    print("  VIEW B: OVERPRICED FOR MUTAGEN — S/A tier, PPR > 5.0")
    print("  (You want this effect but the price isn't justified)")
    print("=" * 80)
    print_table(overpriced, 15)

    # === View C: Bulk Synergy ===
    bulk = [r for r in rows if r["tier"] in ("B", "C") and r["_price"] < 0.25]
    bulk.sort(key=lambda x: x["_ppr"])
    print()
    print("=" * 80)
    print("  VIEW C: BULK SYNERGY — B/C tier, under $0.25")
    print("  (Functional pieces already in your bulk box)")
    print("=" * 80)
    print_table(bulk, 15)

    # === Summary stats ===
    print()
    print("=" * 80)
    print("  SUMMARY")
    print("=" * 80)
    print(f"    Budget Gems (View A):     {len(gems)} cards")
    print(f"    Overpriced (View B):      {len(overpriced)} cards")
    print(f"    Bulk Synergy (View C):    {len(bulk)} cards")
    print()

    # Validation verdict
    # Check: are the top 10 Budget Gems all real synergy pieces?
    top10_tiers = [r["tier"] for r in gems[:10]]
    s_count = top10_tiers.count("S")
    print(f"    Top 10 Budget Gems tier breakdown: {s_count}S / {10-s_count}A")
    if s_count >= 7:
        print(f"    VERDICT: PASS — PPR with price floor surfaces genuine undervalued cards")
    else:
        print(f"    VERDICT: REVIEW — expected 7+ S-tier in top 10 budget gems")


if __name__ == "__main__":
    main()
