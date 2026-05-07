"""
The Oracle — Mutagen Classifier Calibration Study.

Two combined passes:

1. TOP-10 QC: force-LLM the top 5 unvalidated revival candidates to validate
   them as real synergy pieces before any proxy testing.

2. TIER CALIBRATION: force-LLM a random 2-card sample from each of S/A/B/C
   and a 2-card sample from noise cards that contain synergy-adjacent
   keywords (false-negative hunt). Produces a regex-vs-LLM agreement matrix.

Output:
  - calibration_report.txt   — formatted findings
  - Console summary with deltas, agreement rate, and false-negative count

Routes everything through hybrid_classify(force_llm=True) so results are
cached and benefit every future sweep.
"""

from __future__ import annotations

import csv
import json
import random
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

# Force UTF-8 console output on Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from role_taxonomy import MUTAGEN_ENGINE
from hybrid_classifier import hybrid_classify
from llm_classifier import SpendCapExceeded, get_session_spend

ORACLE_PATH = Path("oracle_cards.json")
SWEEP_CSV = Path("mutagen_sweep.csv")
REPORT_PATH = Path("calibration_report.txt")
RANDOM_SEED = 1337

# Top-10 cards the user has NOT yet manually validated (Sun-Blessed already
# went through force-LLM; Zameck, Prairie Dog, Case of the Pilfered Proof,
# Malevolent Noble, Dearly Departed already spot-checked by hand).
UNVALIDATED_TOP_10 = [
    "Sheriff of Safe Passage",
    "Sage of the Fang",
    "Mysterious Pathlighter",
    "Unburied Earthcarver",
    "Salivating Gremlins",
]

# Synergy-adjacent keywords for hunting false negatives in the noise tier
NOISE_HUNT_KEYWORDS = re.compile(
    r"\b(?:token|artifact|\+1/\+1 counter|sacrifice|mutagen|proliferate|treasure|clue|food)\b",
    re.IGNORECASE,
)


def get_oracle_text(card):
    MULTI = {"transform", "modal_dfc", "reversible_card", "flip", "split", "adventure", "prepare"}
    if card.get("layout") in MULTI and "card_faces" in card:
        return " | FACE_BREAK | ".join(
            f.get("oracle_text", "")
            for f in card["card_faces"]
            if f.get("oracle_text")
        )
    return card.get("oracle_text", "") or ""


def get_type_line(card):
    if "card_faces" in card:
        return " // ".join(f.get("type_line", "") for f in card["card_faces"])
    return card.get("type_line", "") or ""


def load_sweep_rows():
    rows = []
    with open(SWEEP_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["score"] = float(r["score"]) if r["score"] else 0.0
            rows.append(r)
    return rows


def load_card_index():
    with open(ORACLE_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return {c["oracle_id"]: c for c in data if c.get("oracle_id")}


def run_qc(rows_to_qc, cards_by_oid, label):
    """Force-LLM each row. Returns list of (regex_row, llm_classification, source)."""
    results = []
    for i, row in enumerate(rows_to_qc, 1):
        oid = row["oracle_id"]
        card = cards_by_oid.get(oid)
        if not card:
            print(f"  [{i}] {row['name']:<36} NOT FOUND in oracle bulk")
            continue

        try:
            cls, source = hybrid_classify(
                oid, row["name"],
                get_oracle_text(card), get_type_line(card),
                MUTAGEN_ENGINE,
                force_llm=True,
            )
        except SpendCapExceeded as e:
            print(f"  [{i}] SPEND CAP HIT: {e}")
            break

        regex_score = row["score"]
        llm_score = cls.score
        delta = llm_score - regex_score
        marker = "~" if abs(delta) < 0.3 else ("+" if delta > 0 else "-")
        print(f"  [{i:>2}] [{row['tier']}] {row['name'][:34]:<34} "
              f"regex={regex_score:>5.2f} {marker} llm={llm_score:>5.2f}  "
              f"(Δ{delta:+.2f})  ${get_session_spend():.3f} spent")
        results.append((row, cls, source))
    return results


def main():
    print("=" * 80)
    print("MUTAGEN CALIBRATION STUDY")
    print("=" * 80)

    random.seed(RANDOM_SEED)
    print(f"\nLoading sweep + oracle bulk...")
    rows = load_sweep_rows()
    cards_by_oid = load_card_index()
    rows_by_name = {r["name"]: r for r in rows}
    print(f"  {len(rows)} sweep rows, {len(cards_by_oid)} oracle cards")

    start_spend = get_session_spend()
    print(f"\n  Session spend at start: ${start_spend:.4f}")
    print(f"  Hard cap: $2.00  (available: ${2.00 - start_spend:.4f})")

    # -----------------------------------------------------------------
    # TASK 1: Top-10 QC
    # -----------------------------------------------------------------
    print("\n" + "=" * 80)
    print("TASK 1 — Top-10 QC on unvalidated candidates")
    print("=" * 80)

    top10_rows = []
    for name in UNVALIDATED_TOP_10:
        r = rows_by_name.get(name)
        if r is None:
            print(f"  WARN: '{name}' not in sweep")
            continue
        top10_rows.append(r)
    print(f"  {len(top10_rows)} cards to validate")

    # Task 2 (free): print oracle text for manual spot-check alongside LLM validation
    print("\n--- Oracle text for manual spot-check ---")
    for r in top10_rows:
        card = cards_by_oid.get(r["oracle_id"])
        if not card:
            continue
        tl = get_type_line(card)
        ot = get_oracle_text(card)
        print(f"\n* {r['name']}  [{r['tier']}  score={r['score']:.2f}  price=${r['price_usd'] or '?'}]")
        print(f"    type:  {tl}")
        print(f"    roles: {r['roles_hit'] or '(none)'}")
        print(f"    impl:  {r['implicit_hit'] or '(none)'}")
        print(f"    text:  {ot}")
    print()

    print("\n--- LLM validation ---")
    top10_results = run_qc(top10_rows, cards_by_oid, "top10")

    # -----------------------------------------------------------------
    # TASK 3: Tier calibration — 2 random per tier + 2 noise hunt
    # -----------------------------------------------------------------
    print("\n" + "=" * 80)
    print("TASK 3 — Tier calibration sample")
    print("=" * 80)

    # Build pools excluding anything we already LLM-classified
    already_done_names = {r["name"] for r in top10_rows}
    already_done_names.update({
        "Sun-Blessed Guardian // Furnace-Blessed Guardian",
        "Metallic Mimic", "Olivia, Opulent Outlaw",
        "Zabaz, the Glimmerwasp", "Chatterfang, Squirrel General",
        "Chancellor of the Forge", "Parallel Lives",
    })

    tier_pools: dict[str, list] = defaultdict(list)
    for r in rows:
        if r["name"] in already_done_names:
            continue
        # Skip already-overlaid cache rows
        if r["source"] == "cache":
            continue
        if r["tier"] in ("S", "A", "B", "C"):
            tier_pools[r["tier"]].append(r)

    tier_sample = []
    for tier in ("S", "A", "B", "C"):
        pool = tier_pools[tier]
        n = min(2, len(pool))
        if n > 0:
            tier_sample.extend(random.sample(pool, n))

    # Noise hunt: find noise-tier cards with synergy-adjacent keywords
    noise_hunt_pool = []
    for r in rows:
        if r["tier"] != "noise":
            continue
        if r["name"] in already_done_names:
            continue
        if NOISE_HUNT_KEYWORDS.search(r["oracle_text"] or ""):
            noise_hunt_pool.append(r)
    print(f"  Noise hunt pool: {len(noise_hunt_pool)} noise cards with synergy-adjacent text")
    noise_sample = random.sample(noise_hunt_pool, min(2, len(noise_hunt_pool)))

    tier_qc_plan = tier_sample + noise_sample
    for r in tier_qc_plan:
        print(f"    plan: [{r['tier']}] {r['name']}  (score={r['score']})")
    print()

    tier_results = run_qc(tier_qc_plan, cards_by_oid, "tier_calib")

    # -----------------------------------------------------------------
    # Analysis
    # -----------------------------------------------------------------
    print("\n" + "=" * 80)
    print("ANALYSIS")
    print("=" * 80)

    all_results = [("top10", r, cls, src) for (r, cls, src) in top10_results]
    all_results += [("calib", r, cls, src) for (r, cls, src) in tier_results]

    # Historical QC results from sweep run (hardcoded from prior run output)
    prior_qc = [
        ("Sun-Blessed Guardian // Furnace-Blessed Guardian", "S", 4.77, 9.28),
        ("Metallic Mimic",                                  "S", 4.62, 5.80),
        ("Olivia, Opulent Outlaw",                          "A", 3.61, 4.39),
        ("Zabaz, the Glimmerwasp",                          "A", 3.38, 7.91),
        ("Chatterfang, Squirrel General",                   "B", 2.38, 3.54),
        ("Chancellor of the Forge",                         "B", 1.20, 1.20),
    ]

    # Combine into one per-tier analysis
    per_tier: dict[str, list] = defaultdict(list)
    for name, tier, rscore, lscore in prior_qc:
        per_tier[tier].append((name, rscore, lscore))
    for _, row, cls, _ in all_results:
        per_tier[row["tier"]].append((row["name"], row["score"], cls.score))

    print("\n[Per-tier agreement]  (regex -> llm deltas)")
    print(f"  {'tier':<6} {'n':>3}  {'mean_Δ':>8}  {'max_Δ':>8}  {'agree<0.3':>10}")
    print(f"  {'-'*6} {'-'*3}  {'-'*8}  {'-'*8}  {'-'*10}")
    for tier in ("S", "A", "B", "C", "noise"):
        samples = per_tier.get(tier, [])
        if not samples:
            continue
        deltas = [ls - rs for _, rs, ls in samples]
        mean_d = sum(deltas) / len(deltas)
        max_d = max(deltas, key=abs)
        agree = sum(1 for d in deltas if abs(d) < 0.3)
        print(f"  {tier:<6} {len(samples):>3}  {mean_d:>+8.2f}  {max_d:>+8.2f}  "
              f"{agree}/{len(samples):<8}")

    # False-negative check — noise cards that LLM upgraded out of noise
    print("\n[False-negative hunt]  (noise cards the LLM disagrees with)")
    found_fn = False
    for _, row, cls, _ in all_results:
        if row["tier"] == "noise" and cls.tier != "noise":
            print(f"  FALSE NEG: {row['name']:<34} noise -> {cls.tier} (score {row['score']} -> {cls.score:.2f})")
            found_fn = True
    if not found_fn:
        print(f"  No false negatives detected in noise sample")

    # False-positive check — high-tier cards LLM downgraded
    print("\n[False-positive hunt]  (S/A cards the LLM downgraded significantly)")
    found_fp = False
    for _, row, cls, _ in all_results:
        if row["tier"] in ("S", "A") and cls.score < row["score"] - 1.0:
            print(f"  FALSE POS: {row['name']:<34} {row['tier']} {row['score']} -> {cls.tier} {cls.score:.2f}")
            found_fp = True
    if not found_fp:
        print(f"  No significant false positives in S/A sample")

    final_spend = get_session_spend()
    print(f"\n[Spend]")
    print(f"  This calibration: ${final_spend - start_spend:.4f}")
    print(f"  Session total:    ${final_spend:.4f}")
    print(f"  Cap:              $2.00")
    print(f"  Remaining:        ${2.00 - final_spend:.4f}")

    # Write report
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("MUTAGEN CALIBRATION REPORT\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"Calibration spend: ${final_spend - start_spend:.4f}\n")
        f.write(f"Session total: ${final_spend:.4f}\n\n")
        f.write("TOP-10 QC RESULTS:\n")
        for _, row, cls, _ in [r for r in all_results if r[0] == "top10"]:
            f.write(f"  [{row['tier']}] {row['name']}\n")
            f.write(f"    regex score: {row['score']:.2f}\n")
            f.write(f"    llm score:   {cls.score:.2f}\n")
            f.write(f"    llm roles:   {[r.role_name for r in cls.roles]}\n")
            f.write(f"    llm implicit: {[r.role_name for r in cls.implicit_event_matches]}\n\n")
        f.write("\nTIER CALIBRATION RESULTS:\n")
        for _, row, cls, _ in [r for r in all_results if r[0] == "calib"]:
            f.write(f"  [{row['tier']}] {row['name']}\n")
            f.write(f"    regex score: {row['score']:.2f}\n")
            f.write(f"    llm score:   {cls.score:.2f}\n")
            f.write(f"    delta:       {cls.score - row['score']:+.2f}\n\n")
    print(f"\n  Report written: {REPORT_PATH}")


if __name__ == "__main__":
    main()
