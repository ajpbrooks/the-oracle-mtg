"""
The Oracle — 3-Synergy Validation Test

Goal: prove the role_taxonomy regex layer can identify three well-known
synergy patterns from raw Scryfall oracle text. This is the first real
validation gate before we build a NetworkX synergy graph on top of the
classifier.

Three patterns tested:
  1. TOKEN DOUBLER — "if one or more tokens would be created..." replacement
     effects should register as token_generation MULTIPLIER.
  2. PROLIFERATE — any card with proliferate should register as
     counter_amplification REPEATED.
  3. ARTIFACT-LEAVES TRIGGER — cards that trigger on artifacts going to
     the graveyard from the battlefield should register on the
     implicit_event 'artifact_leaves_bf'.

Also checks three negative-control cards that should NOT match Mutagen
roles at all (Lightning Bolt, Counterspell, Swords to Plowshares).

Usage:
    python validate_3_synergies.py
"""

import json
from role_taxonomy import MUTAGEN_ENGINE
from hybrid_classifier import hybrid_classify
from llm_classifier import get_session_spend


# ---------------------------------------------------------------------------
# Test fixtures: card names paired with expected matches
# ---------------------------------------------------------------------------

# (card_name, expected_role_name, expected_layer, note)
#   layer ∈ {"roles", "implicit", "tribal"}
POSITIVE_TESTS = [
    # ---- Pattern 1: TOKEN DOUBLERS (should hit token_generation MULTIPLIER) ----
    ("Doubling Season",      "token_generation", "roles", "classic token doubler + counter doubler"),
    ("Parallel Lives",       "token_generation", "roles", "token-only doubler"),
    ("Anointed Procession",  "token_generation", "roles", "white token doubler"),
    ("Academy Manufactor",   "token_generation", "roles", "treasure/clue/food multiplier"),

    # ---- Pattern 2: PROLIFERATE (should hit counter_amplification REPEATED) ----
    ("Inexorable Tide",      "counter_amplification", "roles", "spell-triggered proliferate"),
    ("Flux Channeler",       "counter_amplification", "roles", "noncreature-triggered proliferate"),
    ("Karn's Bastion",       "counter_amplification", "roles", "activated-ability proliferate land"),
    ("Contagion Engine",     "counter_amplification", "roles", "double-proliferate artifact"),

    # ---- Pattern 3: ARTIFACT-LEAVES-BF TRIGGER (implicit event) ----
    ("Scrap Trawler",         "implicit:artifact_leaves_bf", "implicit", "recurs cheaper artifacts on death"),
    ("Marionette Master",     "implicit:artifact_leaves_bf", "implicit", "drains life on artifact death"),
    ("Disciple of the Vault", "implicit:artifact_leaves_bf", "implicit", "drains 1 per artifact death"),
]

# Cards that should NOT register as Mutagen-relevant (tier = noise)
NEGATIVE_TESTS = [
    "Lightning Bolt",
    "Counterspell",
    "Swords to Plowshares",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_index(oracle_path: str) -> dict:
    """Load Scryfall oracle bulk and index by lowercase card name."""
    print(f"Loading {oracle_path}...")
    with open(oracle_path, encoding="utf-8") as f:
        data = json.load(f)
    print(f"  Loaded {len(data)} card objects")

    idx = {}
    for c in data:
        if c.get("lang") != "en":
            continue
        name = c.get("name", "")
        if name:
            idx[name.lower()] = c
    print(f"  Indexed {len(idx)} English cards by name\n")
    return idx


def get_oracle_text(card: dict) -> str:
    """DFC-safe oracle text extraction (per scryfall-data skill)."""
    MULTI = {"transform", "modal_dfc", "reversible_card",
             "double_faced_token", "art_series", "flip", "split", "adventure", "prepare"}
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


def matches_in_layer(classification, layer: str):
    if layer == "roles":
        return classification.roles
    if layer == "implicit":
        return classification.implicit_event_matches
    if layer == "tribal":
        return classification.tribal_matches
    return []


# ---------------------------------------------------------------------------
# Test runner
# ---------------------------------------------------------------------------

def run_positive(idx: dict):
    print("=" * 80)
    print("POSITIVE TESTS — known synergy patterns should be detected")
    print("=" * 80)

    results = {"hit": 0, "miss": 0, "not_found": 0}
    sources = {"cache": 0, "regex": 0, "llm": 0}
    details = []

    for name, expected_role, layer, note in POSITIVE_TESTS:
        card = idx.get(name.lower())
        if not card:
            print(f"  [NOT FOUND] {name}")
            results["not_found"] += 1
            details.append((name, "NOT_FOUND", None, None, note))
            continue

        oracle = get_oracle_text(card)
        type_line = get_type_line(card)
        oracle_id = card.get("oracle_id", "")
        c, source = hybrid_classify(
            oracle_id, name, oracle, type_line, MUTAGEN_ENGINE,
        )
        sources[source] = sources.get(source, 0) + 1

        layer_matches = matches_in_layer(c, layer)
        hit = any(m.role_name == expected_role for m in layer_matches)

        status = "HIT " if hit else "MISS"
        print(f"  [{status}] {name:<25} score={c.score:<6.2f} tier={c.tier:<5} src={source:<5} expected='{expected_role}'")
        if hit:
            m = next(m for m in layer_matches if m.role_name == expected_role)
            print(f"         type={m.role_type.value:<10} conf={m.confidence:.2f}")
            print(f"         evidence: \"{m.evidence[:90]}\"")
            results["hit"] += 1
        else:
            print(f"         ALL MATCHES: roles={[r.role_name for r in c.roles]}")
            print(f"                      implicit={[r.role_name for r in c.implicit_event_matches]}")
            print(f"                      tribal={[r.role_name for r in c.tribal_matches]}")
            print(f"         ORACLE TEXT: {oracle[:200]}")
            results["miss"] += 1
        print()
        details.append((name, status, c.score, c.tier, note))

    return results, details, sources


def run_negative(idx: dict):
    print("=" * 80)
    print("NEGATIVE TESTS — unrelated cards should score as noise")
    print("=" * 80)

    results = {"clean": 0, "polluted": 0, "not_found": 0}

    for name in NEGATIVE_TESTS:
        card = idx.get(name.lower())
        if not card:
            print(f"  [NOT FOUND] {name}")
            results["not_found"] += 1
            continue

        oracle = get_oracle_text(card)
        type_line = get_type_line(card)
        oracle_id = card.get("oracle_id", "")
        c, source = hybrid_classify(
            oracle_id, name, oracle, type_line, MUTAGEN_ENGINE,
        )

        if c.tier == "noise":
            print(f"  [CLEAN]     {name:<25} score={c.score:<6.2f} tier={c.tier} src={source}")
            results["clean"] += 1
        else:
            print(f"  [POLLUTED]  {name:<25} score={c.score:<6.2f} tier={c.tier} src={source}")
            print(f"              matches: roles={[r.role_name for r in c.roles]}")
            print(f"                       implicit={[r.role_name for r in c.implicit_event_matches]}")
            results["polluted"] += 1
    print()
    return results


def main():
    idx = build_index("oracle_cards.json")
    pos, details, sources = run_positive(idx)
    neg = run_negative(idx)

    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    total_pos = len(POSITIVE_TESTS)
    total_neg = len(NEGATIVE_TESTS)
    print(f"  Positive: {pos['hit']}/{total_pos} hit, {pos['miss']} miss, {pos['not_found']} not found")
    print(f"  Negative: {neg['clean']}/{total_neg} clean, {neg['polluted']} polluted, {neg['not_found']} not found")
    print()

    # Per-pattern breakdown
    buckets = {
        "Token doubler":       details[0:4],
        "Proliferate":         details[4:8],
        "Artifact-leaves-bf":  details[8:11],
    }
    print("  Per-pattern hit rate:")
    for pattern, rows in buckets.items():
        hits = sum(1 for r in rows if r[1] == "HIT ")
        print(f"    {pattern:<22} {hits}/{len(rows)}")
    print()
    print(f"  Classification sources (positive): {sources}")
    print(f"  Cumulative session LLM spend: ${get_session_spend():.4f}")


if __name__ == "__main__":
    main()
