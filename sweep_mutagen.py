"""
The Oracle — Full Mutagen Engine Sweep with Smart Hybrid Escalation.

Three phases:
  Phase A: Regex-only classification of every playable English card.
           No LLM cost. Produces the full tier distribution.
  Phase B: Targeted LLM escalation, strictly budget-capped:
             - up to MAX_AMBIGUOUS_ESCALATIONS cards from the ambiguous band
             - QC_PER_TIER random picks from each of S / A / B (forced LLM)
           Every call routes through hybrid_classify -> permanent cache.
  Phase C: Join Scryfall USD prices, compute PPR = price / (score + 0.1),
           sort, write CSV, print top revival candidates.

Output:
  mutagen_sweep.csv — every playable card with score, tier, PPR, sources.

The spend cap in .env (ORACLE_MAX_SPEND_USD) is the hard stop. This script
also enforces its own soft budget via EST_COST_PER_CALL so it stops before
the SDK has to raise SpendCapExceeded.
"""

from __future__ import annotations

import csv
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

# Force UTF-8 console output on Windows (cp1252 default can't print em-dashes, etc.)
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from role_taxonomy import MUTAGEN_ENGINE, classify_card
from hybrid_classifier import CACHE_DB, hybrid_classify, _deserialize
from llm_classifier import CLASSIFIER_VERSION, SpendCapExceeded, get_session_spend


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

ORACLE_PATH = Path("oracle_cards.json")
OUTPUT_CSV = Path("mutagen_sweep.csv")
RANDOM_SEED = 42

# Budget guardrails (hard spend cap still lives in .env at $1.00)
SPEND_CAP_USD = 1.00
SAFETY_MARGIN_USD = 0.10          # keep at least this much headroom
EST_COST_PER_CALL_USD = 0.045     # conservative — observed $0.027–$0.045

# Escalation sample sizes
MAX_AMBIGUOUS_ESCALATIONS = 10
QC_PER_TIER = 2                   # 2 × {S, A, B} = up to 6 forced-LLM QC calls

# Scryfall card filtering
BAD_LAYOUTS = {
    "token", "double_faced_token", "emblem", "art_series",
    "augment", "host", "planar", "scheme", "vanguard",
}
BAD_SET_TYPES = {"token", "memorabilia", "funny", "minigame"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def is_playable(card: dict) -> bool:
    if card.get("lang") != "en":
        return False
    if card.get("digital"):
        return False
    if card.get("layout") in BAD_LAYOUTS:
        return False
    if card.get("set_type") in BAD_SET_TYPES:
        return False
    if not card.get("oracle_id"):
        return False
    return True


def get_oracle_text(card: dict) -> str:
    """DFC-safe oracle text extraction."""
    MULTI = {"transform", "modal_dfc", "reversible_card", "flip", "split", "adventure", "prepare"}
    if card.get("layout") in MULTI and "card_faces" in card:
        return " | FACE_BREAK | ".join(
            f.get("oracle_text", "")
            for f in card["card_faces"]
            if f.get("oracle_text")
        )
    return card.get("oracle_text", "") or ""


def get_type_line(card: dict) -> str:
    if "card_faces" in card:
        return " // ".join(f.get("type_line", "") for f in card["card_faces"])
    return card.get("type_line", "") or ""


def get_price_usd(card: dict) -> float | None:
    prices = card.get("prices", {}) or {}
    usd = prices.get("usd")
    if usd is None or usd == "":
        return None
    try:
        return float(usd)
    except (TypeError, ValueError):
        return None


def classify_row(card: dict) -> dict:
    """Run regex classifier against a single card, return a flat row dict."""
    name = card.get("name", "")
    oracle = get_oracle_text(card)
    type_line = get_type_line(card)
    cls = classify_card(name, oracle, type_line, MUTAGEN_ENGINE)
    return {
        "oracle_id": card.get("oracle_id", ""),
        "name": name,
        "type_line": type_line,
        "oracle_text": oracle,
        "price_usd": get_price_usd(card),
        "score": cls.score,
        "tier": cls.tier,
        "n_roles": len(cls.roles),
        "n_implicit": len(cls.implicit_event_matches),
        "n_tribal": len(cls.tribal_matches),
        "is_ambiguous": cls.is_ambiguous,
        "source": "regex",
        "flags": ";".join(cls.flags),
        "roles_hit": ",".join(r.role_name for r in cls.roles),
        "implicit_hit": ",".join(r.role_name for r in cls.implicit_event_matches),
        "tribal_hit": ",".join(r.role_name for r in cls.tribal_matches),
    }


def apply_classification_to_row(row: dict, cls, source: str) -> None:
    row["score"] = cls.score
    row["tier"] = cls.tier
    row["n_roles"] = len(cls.roles)
    row["n_implicit"] = len(cls.implicit_event_matches)
    row["n_tribal"] = len(cls.tribal_matches)
    row["is_ambiguous"] = cls.is_ambiguous
    row["source"] = source
    row["flags"] = ";".join(cls.flags)
    row["roles_hit"] = ",".join(r.role_name for r in cls.roles)
    row["implicit_hit"] = ",".join(r.role_name for r in cls.implicit_event_matches)
    row["tribal_hit"] = ",".join(r.role_name for r in cls.tribal_matches)


def overlay_llm_cache(rows: list[dict], engine_name: str) -> int:
    """
    For every row whose oracle_id has a cached LLM classification, replace
    the regex-sourced score/tier/matches with the cached LLM result.

    This is the "free rerun" primitive: after fixing a regex and re-running
    Phase A, call this to preserve previous LLM escalations without
    re-spending. Returns the number of rows overlaid.
    """
    import sqlite3
    conn = sqlite3.connect(CACHE_DB)
    try:
        cached_rows = conn.execute(
            """
            SELECT oracle_id, card_name, score, tier, matches_json
            FROM classifications
            WHERE engine_name=? AND classifier_version=? AND source='llm'
            """,
            (engine_name, CLASSIFIER_VERSION),
        ).fetchall()
    finally:
        conn.close()

    by_oid = {row[0]: row for row in cached_rows}
    n_overlaid = 0
    for r in rows:
        cached = by_oid.get(r["oracle_id"])
        if cached is None:
            continue
        _, name, score, tier, matches_json = cached
        cls = _deserialize(
            name=r["name"],
            oracle_text=r["oracle_text"],
            type_line=r["type_line"],
            score=score, tier=tier, matches_json=matches_json,
        )
        apply_classification_to_row(r, cls, source="cache")
        n_overlaid += 1
    return n_overlaid


def report_distribution(rows: list[dict]) -> tuple[Counter, Counter, list[dict]]:
    tier_counts = Counter(r["tier"] for r in rows)
    impl_counts: Counter = Counter()
    role_counts: Counter = Counter()
    for r in rows:
        if r["implicit_hit"]:
            for n in r["implicit_hit"].split(","):
                impl_counts[n] += 1
        if r["roles_hit"]:
            for n in r["roles_hit"].split(","):
                role_counts[n] += 1
    ambiguous = [r for r in rows if r["is_ambiguous"]]

    total = len(rows)
    print(f"  Total cards: {total}")
    print(f"  Tier distribution:")
    for tier in ("S", "A", "B", "C", "noise"):
        n = tier_counts[tier]
        pct = 100 * n / total if total else 0
        print(f"    {tier:<6} {n:>6}  ({pct:5.2f}%)")
    print(f"  Ambiguous: {len(ambiguous)}")
    print(f"  Primary-role hits: {dict(role_counts)}")
    print(f"  Implicit-event hits: {dict(impl_counts)}")
    return tier_counts, impl_counts, ambiguous


def write_csv(rows: list[dict], path: Path) -> None:
    fields = [
        "tier", "score", "ppr", "price_usd", "name", "type_line",
        "n_roles", "n_implicit", "n_tribal",
        "roles_hit", "implicit_hit", "tribal_hit",
        "is_ambiguous", "source", "flags", "oracle_id", "oracle_text",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 80)
    print("MUTAGEN ENGINE — Full Sweep (regex + targeted escalation)")
    print("=" * 80)

    random.seed(RANDOM_SEED)

    # --- Load ---
    print(f"\n[Load] {ORACLE_PATH}")
    with open(ORACLE_PATH, encoding="utf-8") as f:
        data = json.load(f)
    print(f"  {len(data)} raw cards in bulk")

    cards = [c for c in data if is_playable(c)]
    print(f"  {len(cards)} playable English cards after filter")

    cards_by_oid = {c["oracle_id"]: c for c in cards}
    print(f"  {len(cards_by_oid)} unique oracle_ids")

    # ---------------------------------------------------------------
    # Phase A — regex sweep
    # ---------------------------------------------------------------
    print(f"\n[Phase A] Regex-only sweep...")
    t0 = time.time()
    rows: list[dict] = []
    for i, c in enumerate(cards):
        if i and i % 5000 == 0:
            print(f"  ... {i}/{len(cards)}  ({time.time()-t0:.1f}s elapsed)")
        rows.append(classify_row(c))
    print(f"  Done in {time.time()-t0:.1f}s")

    # Overlay cached LLM results from previous runs (free, preserves past escalations)
    n_overlaid = overlay_llm_cache(rows, MUTAGEN_ENGINE.name)
    print(f"  Overlaid {n_overlaid} rows from LLM cache")

    print(f"\n[Phase A distribution]")
    _, _, ambiguous_rows = report_distribution(rows)

    # ---------------------------------------------------------------
    # Phase B — targeted escalation
    # ---------------------------------------------------------------
    spend_before = get_session_spend()
    budget = SPEND_CAP_USD - spend_before - SAFETY_MARGIN_USD
    max_calls_budget = max(0, int(budget / EST_COST_PER_CALL_USD))

    print(f"\n[Phase B] Targeted escalation")
    print(f"  Session spend before: ${spend_before:.4f}")
    print(f"  Soft budget this phase: ${budget:.4f}  "
          f"(~{max_calls_budget} calls at ${EST_COST_PER_CALL_USD:.3f}/call)")
    print(f"  Hard cap via .env: ${SPEND_CAP_USD:.2f}")

    # Ambiguous sample
    if len(ambiguous_rows) > MAX_AMBIGUOUS_ESCALATIONS:
        amb_sample = random.sample(ambiguous_rows, MAX_AMBIGUOUS_ESCALATIONS)
        print(f"  Ambiguous band: {len(ambiguous_rows)} cards -> "
              f"sampling {MAX_AMBIGUOUS_ESCALATIONS}")
    else:
        amb_sample = list(ambiguous_rows)
        print(f"  Ambiguous band: {len(amb_sample)} cards -> escalating all")

    # QC sample (non-ambiguous S/A/B)
    pools: dict[str, list[dict]] = {"S": [], "A": [], "B": []}
    for r in rows:
        if r["tier"] in pools and not r["is_ambiguous"]:
            pools[r["tier"]].append(r)
    qc_sample: list[dict] = []
    for tier in ("S", "A", "B"):
        n = min(QC_PER_TIER, len(pools[tier]))
        if n > 0:
            qc_sample.extend(random.sample(pools[tier], n))
    print(f"  QC sample: {len(qc_sample)} cards (target {QC_PER_TIER}/tier × 3 tiers)")

    total_planned = len(amb_sample) + len(qc_sample)
    print(f"  Total planned escalations: {total_planned}")
    if total_planned > max_calls_budget:
        print(f"  NOTE: planned ({total_planned}) > soft budget ({max_calls_budget}); "
              f"will stop early if cap approaches")

    # --- Execute ambiguous escalations ---
    print(f"\n  Escalating ambiguous band...")
    amb_results: list[tuple[dict, object, str]] = []
    stopped_early = False
    for i, r in enumerate(amb_sample, 1):
        if get_session_spend() + EST_COST_PER_CALL_USD > SPEND_CAP_USD - SAFETY_MARGIN_USD / 2:
            print(f"    Soft budget reached at {i-1}/{len(amb_sample)}. Stopping ambiguous.")
            stopped_early = True
            break
        card = cards_by_oid[r["oracle_id"]]
        try:
            cls, source = hybrid_classify(
                r["oracle_id"], r["name"],
                get_oracle_text(card), get_type_line(card),
                MUTAGEN_ENGINE,
            )
        except SpendCapExceeded as e:
            print(f"    HARD CAP: {e}")
            stopped_early = True
            break
        amb_results.append((r, cls, source))
        print(f"    [{i:>2}/{len(amb_sample)}] {r['name'][:34]:<34} "
              f"regex={r['score']:>5.2f} -> {source:<5}={cls.score:<5.2f}")

    # --- Execute QC escalations ---
    print(f"\n  Running QC sample (force_llm)...")
    qc_results: list[tuple[dict, object, str]] = []
    for i, r in enumerate(qc_sample, 1):
        if get_session_spend() + EST_COST_PER_CALL_USD > SPEND_CAP_USD - SAFETY_MARGIN_USD / 2:
            print(f"    Soft budget reached at {i-1}/{len(qc_sample)}. Stopping QC.")
            break
        card = cards_by_oid[r["oracle_id"]]
        try:
            cls, source = hybrid_classify(
                r["oracle_id"], r["name"],
                get_oracle_text(card), get_type_line(card),
                MUTAGEN_ENGINE,
                force_llm=True,
            )
        except SpendCapExceeded as e:
            print(f"    HARD CAP: {e}")
            break
        qc_results.append((r, cls, source))
        diff = cls.score - r["score"]
        marker = "~" if abs(diff) < 0.5 else ("+" if diff > 0 else "-")
        print(f"    [{i:>2}/{len(qc_sample)}] [{r['tier']}] {r['name'][:30]:<30} "
              f"regex={r['score']:>5.2f} {marker} llm={cls.score:>5.2f}  (Δ{diff:+.2f})")

    # --- Merge results back into rows ---
    escalated: dict[str, tuple[object, str]] = {}
    for r, cls, source in amb_results + qc_results:
        escalated[r["oracle_id"]] = (cls, source)

    for row in rows:
        if row["oracle_id"] in escalated:
            cls, source = escalated[row["oracle_id"]]
            apply_classification_to_row(row, cls, source)

    print(f"\n[Post-escalation distribution]")
    report_distribution(rows)

    spend_after = get_session_spend()
    print(f"\n  Phase B spent: ${spend_after - spend_before:.4f}  "
          f"(total session: ${spend_after:.4f})")
    print(f"  Escalations executed: ambiguous={len(amb_results)}, qc={len(qc_results)}")

    # ---------------------------------------------------------------
    # Phase C — PPR + sort + write
    # ---------------------------------------------------------------
    print(f"\n[Phase C] PPR layer")
    for r in rows:
        price = r["price_usd"]
        if price is None:
            r["ppr"] = None
        else:
            r["ppr"] = round(price / (r["score"] + 0.1), 3)

    def sort_key(row):
        return (-row["score"], row["ppr"] if row["ppr"] is not None else float("inf"))
    rows.sort(key=sort_key)

    print(f"  Writing {OUTPUT_CSV}...")
    write_csv(rows, OUTPUT_CSV)
    print(f"  Wrote {len(rows)} rows")

    # --- Top revival candidates ---
    print(f"\n[Top 25 revival candidates: priced S/A/B cards, lowest PPR first]")
    candidates = [r for r in rows if r["tier"] in ("S", "A", "B") and r["ppr"] is not None]
    candidates.sort(key=lambda r: (r["ppr"], -r["score"]))
    print(f"  Pool size: {len(candidates)} priced S/A/B cards")
    print()
    print(f"  {'#':<3} {'tier':<5} {'score':<6} {'ppr':<7} {'price':<8} {'src':<6} {'name'}")
    print(f"  {'-'*3} {'-'*5} {'-'*6} {'-'*7} {'-'*8} {'-'*6} {'-'*30}")
    for i, r in enumerate(candidates[:25], 1):
        name = r["name"][:38]
        print(f"  {i:<3} {r['tier']:<5} {r['score']:<6.2f} {r['ppr']:<7.2f} "
              f"${r['price_usd']:<7.2f} {r['source']:<6} {name}")

    print(f"\n  Final session LLM spend: ${get_session_spend():.4f}")
    print(f"  Output CSV: {OUTPUT_CSV.resolve()}")


if __name__ == "__main__":
    main()
