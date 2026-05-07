"""
The Oracle — Generalized Engine Sweep

Runs a regex-only classification sweep of all playable English cards
against any engine template defined in role_taxonomy.py.

Phases:
  Phase A: Regex classification of every playable English card.
  Phase B: PPR computation, sort, CSV output.

Output:
  {engine_slug}_sweep.csv — every card with score, tier, PPR, role hits.

Usage:
    python sweep_engine.py                        # sweep ALL engines
    python sweep_engine.py --engine Landfall      # sweep one engine
    python sweep_engine.py --engine "+1/+1 Counters" --engine Lifegain
    python sweep_engine.py --list                 # show available engines

For the original Mutagen sweep with LLM escalation, use sweep_mutagen.py.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

# Force UTF-8 console output on Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from role_taxonomy import ALL_ENGINES, EngineTemplate, classify_card


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

ORACLE_PATH = Path("oracle_cards.json")

# Scryfall card filtering (same as sweep_mutagen.py)
BAD_LAYOUTS = {
    "token", "double_faced_token", "emblem", "art_series",
    "augment", "host", "planar", "scheme", "vanguard",
}
BAD_SET_TYPES = {"token", "memorabilia", "funny", "minigame"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def engine_slug(engine: EngineTemplate) -> str:
    """Convert engine name to a filesystem-safe slug for output files."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", engine.name).strip("_").lower()
    return slug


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


def classify_row(card: dict, engine: EngineTemplate) -> dict:
    """Run regex classifier against a single card, return a flat row dict."""
    name = card.get("name", "")
    oracle = get_oracle_text(card)
    type_line = get_type_line(card)
    cls = classify_card(name, oracle, type_line, engine)
    # Format legality — include key formats for filtering
    legalities = card.get("legalities", {})

    # Color identity — stored as sorted comma-joined string (e.g. "G,W" or "")
    ci = card.get("color_identity", [])
    color_identity = ",".join(sorted(ci)) if ci else "C"  # "C" = colorless

    # CMC / mana value
    cmc = card.get("cmc", 0.0)
    try:
        cmc = float(cmc) if cmc is not None else 0.0
    except (TypeError, ValueError):
        cmc = 0.0

    # Rarity
    rarity = card.get("rarity", "common")

    return {
        "oracle_id": card.get("oracle_id", ""),
        "name": name,
        "type_line": type_line,
        "oracle_text": oracle,
        "price_usd": get_price_usd(card),
        "color_identity": color_identity,
        "cmc": cmc,
        "rarity": rarity,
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
        "legal_standard": legalities.get("standard", "not_legal"),
        "legal_pioneer": legalities.get("pioneer", "not_legal"),
        "legal_modern": legalities.get("modern", "not_legal"),
        "legal_commander": legalities.get("commander", "not_legal"),
        "legal_pauper": legalities.get("pauper", "not_legal"),
    }


def report_distribution(rows: list[dict], engine: EngineTemplate) -> None:
    tier_counts = Counter(r["tier"] for r in rows)
    role_counts: Counter = Counter()
    impl_counts: Counter = Counter()
    for r in rows:
        if r["roles_hit"]:
            for n in r["roles_hit"].split(","):
                role_counts[n] += 1
        if r["implicit_hit"]:
            for n in r["implicit_hit"].split(","):
                impl_counts[n] += 1
    ambiguous = sum(1 for r in rows if r["is_ambiguous"])

    total = len(rows)
    scored = sum(1 for r in rows if r["tier"] != "noise")
    print(f"  Total cards: {total}")
    print(f"  Cards with synergy: {scored} ({100*scored/total:.1f}%)")
    print(f"  Tier distribution:")
    for tier in ("S", "A", "B", "C", "noise"):
        n = tier_counts[tier]
        pct = 100 * n / total if total else 0
        print(f"    {tier:<6} {n:>6}  ({pct:5.2f}%)")
    print(f"  Ambiguous (low-confidence matches): {ambiguous}")

    if role_counts:
        print(f"  Primary role hits:")
        for role_name, count in role_counts.most_common():
            print(f"    {role_name:<30} {count:>5}")
    if impl_counts:
        print(f"  Implicit event hits:")
        for event_name, count in impl_counts.most_common():
            print(f"    {event_name:<30} {count:>5}")


def write_csv(rows: list[dict], path: Path) -> None:
    fields = [
        "tier", "score", "ppr", "price_usd", "name", "type_line",
        "color_identity", "cmc", "rarity",
        "n_roles", "n_implicit", "n_tribal",
        "roles_hit", "implicit_hit", "tribal_hit",
        "is_ambiguous", "source", "flags",
        "legal_standard", "legal_pioneer", "legal_modern",
        "legal_commander", "legal_pauper",
        "oracle_id", "oracle_text",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


# ---------------------------------------------------------------------------
# Single-engine sweep
# ---------------------------------------------------------------------------

def sweep_engine(engine: EngineTemplate, cards: list[dict]) -> Path:
    """Run a full regex sweep for one engine. Returns the output CSV path."""
    slug = engine_slug(engine)
    output_path = Path(f"{slug}_sweep.csv")

    print(f"\n{'='*80}")
    print(f"  ENGINE: {engine.name}")
    print(f"  Output: {output_path}")
    print(f"{'='*80}")

    # --- Phase A: Regex sweep ---
    print(f"\n  [Phase A] Regex sweep ({len(cards)} cards)...")
    t0 = time.time()
    rows: list[dict] = []
    for i, c in enumerate(cards):
        if i and i % 5000 == 0:
            elapsed = time.time() - t0
            rate = i / elapsed
            eta = (len(cards) - i) / rate
            print(f"    ... {i:,}/{len(cards):,}  "
                  f"({elapsed:.1f}s elapsed, ~{eta:.0f}s remaining)")
        rows.append(classify_row(c, engine))
    elapsed = time.time() - t0
    print(f"    Done in {elapsed:.1f}s ({len(cards)/elapsed:.0f} cards/sec)")

    print(f"\n  [Distribution]")
    report_distribution(rows, engine)

    # --- Phase B: PPR + sort + write ---
    print(f"\n  [Phase B] PPR computation + CSV output")
    priced = 0
    for r in rows:
        price = r["price_usd"]
        if price is None:
            r["ppr"] = None
        else:
            r["ppr"] = round(price / (r["score"] + 0.1), 3)
            priced += 1
    print(f"    Cards with USD price: {priced:,}/{len(rows):,}")

    # Sort by score desc, then PPR asc
    def sort_key(row):
        return (-row["score"], row["ppr"] if row["ppr"] is not None else float("inf"))
    rows.sort(key=sort_key)

    write_csv(rows, output_path)
    print(f"    Wrote {len(rows):,} rows to {output_path}")

    # --- Top picks ---
    candidates = [r for r in rows if r["tier"] in ("S", "A") and r["ppr"] is not None
                  and r["price_usd"] is not None and 0.10 <= r["price_usd"] <= 10.0]
    candidates.sort(key=lambda r: (r["ppr"], -r["score"]))

    if candidates:
        print(f"\n  [Top 20 Budget Picks: S/A tier, $0.10-$10, lowest PPR]")
        print(f"  {'#':<3} {'tier':<5} {'score':<7} {'ppr':<7} {'price':<8} {'name'}")
        print(f"  {'-'*3} {'-'*5} {'-'*7} {'-'*7} {'-'*8} {'-'*35}")
        for i, r in enumerate(candidates[:20], 1):
            name = r["name"][:35]
            print(f"  {i:<3} {r['tier']:<5} {r['score']:<7.2f} {r['ppr']:<7.3f} "
                  f"${r['price_usd']:<7.2f} {name}")

    return output_path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run synergy sweep for one or more engine templates"
    )
    parser.add_argument(
        "--engine", action="append", default=None,
        help="Engine name(s) to sweep. Omit to sweep ALL engines."
    )
    parser.add_argument(
        "--list", action="store_true",
        help="List available engines and exit"
    )
    parser.add_argument(
        "--oracle-path", type=str, default=str(ORACLE_PATH),
        help=f"Path to oracle_cards.json (default: {ORACLE_PATH})"
    )
    args = parser.parse_args()

    # List mode
    if args.list:
        print("Available engines:")
        for name, eng in ALL_ENGINES.items():
            n_roles = len(eng.roles)
            n_events = len(eng.implicit_events)
            print(f"  {name:<20}  {n_roles} roles, {n_events} implicit events")
        return

    # Determine which engines to run
    if args.engine:
        engines = []
        for name in args.engine:
            if name not in ALL_ENGINES:
                # Try case-insensitive match
                match = next(
                    (k for k in ALL_ENGINES if k.lower() == name.lower()),
                    None
                )
                if match:
                    engines.append(ALL_ENGINES[match])
                else:
                    print(f"ERROR: Unknown engine '{name}'")
                    print(f"Available: {', '.join(ALL_ENGINES.keys())}")
                    sys.exit(1)
            else:
                engines.append(ALL_ENGINES[name])
    else:
        engines = list(ALL_ENGINES.values())

    # Load card data (shared across all engines)
    oracle_path = Path(args.oracle_path)
    print(f"Loading {oracle_path}...")
    t0 = time.time()
    with open(oracle_path, encoding="utf-8") as f:
        data = json.load(f)
    print(f"  {len(data):,} raw cards loaded in {time.time()-t0:.1f}s")

    cards = [c for c in data if is_playable(c)]
    print(f"  {len(cards):,} playable English cards after filter")

    # Sweep each engine
    t_total = time.time()
    outputs = []
    for engine in engines:
        out = sweep_engine(engine, cards)
        outputs.append((engine.name, out))

    # Summary
    elapsed_total = time.time() - t_total
    print(f"\n{'='*80}")
    print(f"  ALL SWEEPS COMPLETE — {elapsed_total:.0f}s total")
    print(f"{'='*80}")
    for name, path in outputs:
        size = path.stat().st_size / 1024
        print(f"  {name:<20} -> {path} ({size:.0f} KB)")


if __name__ == "__main__":
    main()
