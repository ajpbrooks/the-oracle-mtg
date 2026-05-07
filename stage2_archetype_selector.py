"""
Stage 2 — Color/Archetype Selector
====================================
Takes a scored sealed pool (list of Scryfall card dicts) and returns the top-N
(color combo, archetype, splash) configurations ranked by viability score.

Entry point:
    select_archetypes(pool, top_n=3) -> list[dict]

Where pool is a list of raw Scryfall card dicts for the 90-card sealed pool.
Each dict is passed through Stage 1 (load + score) internally.

Output schema: see select_archetypes() docstring.

Design brief: 2026-05-01 / 2026-05-07
"""

import re
import sys
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

from card_quality_scorer import score_card
from stage1_card_loader import load_card_from_scryfall
from role_taxonomy import (
    classify_card,
    SOS_LOREHOLD_FLASHBACK_ENGINE,
    SOS_PRISMARI_OPUS_ENGINE,
    SOS_QUANDRIX_INCREMENT_ENGINE,
    SOS_SILVERQUILL_REPARTEE_ENGINE,
    SOS_WITHERBLOOM_INFUSION_ENGINE,
)


# ---------------------------------------------------------------------------
# Component 1 — ScoredCard: enriched card container for Stage 2
# ---------------------------------------------------------------------------

@dataclass
class ScoredCard:
    """Card with Stage 1 score and Scryfall color metadata attached."""
    name: str
    mana_cost: str
    oracle_text: str
    type_line: str
    colors: list          # e.g. ["R", "W"] — from Scryfall
    color_identity: list  # may include off-color pips — from Scryfall
    base_quality: float   # Stage 1 final score
    cmc: int
    colored_pip_count: float
    is_removal: bool
    cmc_raw: int = 0      # un-adjusted CMC for curve counting

    def pip_count_in_color(self, color: str) -> int:
        """Count pure (non-hybrid) pips of a specific color in mana_cost."""
        count = 0
        for token in re.findall(r'\{([^}]+)\}', self.mana_cost):
            if token == color:
                count += 1
        return count

    def is_colorless(self) -> bool:
        return not self.colors

    def is_in_colors(self, main_colors: frozenset, splash_colors: frozenset = frozenset()) -> bool:
        """True if all of this card's colors are covered by main+splash colors."""
        if not self.colors:
            return True  # colorless always playable
        card_color_set = set(self.colors)
        allowed = main_colors | splash_colors
        return card_color_set <= allowed


def load_pool(scryfall_dicts: list) -> list:
    """
    Stage 1 pipeline over a raw Scryfall pool.
    Returns list[ScoredCard], skipping lands/tokens/unscorable cards.
    """
    scored = []
    for raw in scryfall_dicts:
        # Skip basic lands explicitly (Stage 1 loader returns None for lands
        # but some proxies/custom dicts may slip through)
        type_line = raw.get("type_line", "")
        if "Basic Land" in type_line:
            continue

        card = load_card_from_scryfall(raw)
        if card is None:
            continue

        try:
            score_dict = score_card(card)
        except Exception as e:
            print(f"[STAGE2 SCORE ERROR] {raw.get('name', '?')}: {e}", file=sys.stderr)
            continue

        # Pull colors from Scryfall dict; default to [] for colorless
        colors = raw.get("colors") or []
        color_identity = raw.get("color_identity") or colors

        # DFC: colors may live in card_faces[0]
        if not colors and "card_faces" in raw:
            face = raw["card_faces"][0]
            colors = face.get("colors") or []
            color_identity = raw.get("color_identity") or colors

        # Raw CMC for curve (before Stage 1 adjustments)
        cmc_raw = int(raw.get("cmc", card.cmc))

        scored.append(ScoredCard(
            name=card.name,
            mana_cost=card.mana_cost,
            oracle_text=card.oracle_text,
            type_line=card.type_line,
            colors=colors,
            color_identity=color_identity,
            base_quality=score_dict["base_quality"],
            cmc=card.cmc,
            colored_pip_count=card.colored_pip_count,
            is_removal=card.is_removal,
            cmc_raw=cmc_raw,
        ))
    return scored


# ---------------------------------------------------------------------------
# Component 2 — Archetype detection via role_taxonomy
# ---------------------------------------------------------------------------

SOS_ENGINES = {
    "SOS Lorehold Flashback":   SOS_LOREHOLD_FLASHBACK_ENGINE,
    "SOS Prismari Opus":        SOS_PRISMARI_OPUS_ENGINE,
    "SOS Quandrix Increment":   SOS_QUANDRIX_INCREMENT_ENGINE,
    "SOS Silverquill Repartee": SOS_SILVERQUILL_REPARTEE_ENGINE,
    "SOS Witherbloom Infusion": SOS_WITHERBLOOM_INFUSION_ENGINE,
    "goodstuff":                None,  # fallback; no engine
}

# Natural color pairs for each SOS archetype (guides pruning but not hard gates)
ARCHETYPE_COLORS = {
    "SOS Lorehold Flashback":   frozenset(["R", "W"]),
    "SOS Prismari Opus":        frozenset(["U", "R"]),
    "SOS Quandrix Increment":   frozenset(["G", "U"]),
    "SOS Silverquill Repartee": frozenset(["W", "B"]),
    "SOS Witherbloom Infusion": frozenset(["B", "G"]),
    "goodstuff":                frozenset(),
}


def tag_archetypes(pool: list) -> dict:
    """
    For each SOS engine, find which pool cards have a non-noise classification.
    Returns: {archetype_name: set_of_card_names}
    """
    tags = {name: set() for name in SOS_ENGINES}

    for card in pool:
        for archetype, engine in SOS_ENGINES.items():
            if engine is None:
                continue  # goodstuff: no tagging
            result = classify_card(
                name=card.name,
                oracle_text=card.oracle_text,
                type_line=card.type_line,
                engine=engine,
            )
            if result.tier != "noise":
                tags[archetype].add(card.name)

    return tags


# ---------------------------------------------------------------------------
# Component 3 — Configuration enumeration
# ---------------------------------------------------------------------------

ALL_COLORS = list("WUBRG")
TWO_COLOR_COMBOS = [frozenset(pair) for pair in combinations(ALL_COLORS, 2)]
ARCHETYPE_NAMES = list(SOS_ENGINES.keys())


def enumerate_configs(pool: list, archetype_tags: dict) -> list:
    """
    Generate (main_colors, splash_colors, archetype) tuples to evaluate.
    Returns list of (frozenset, frozenset, str) triples.

    Pruning rules:
    - Enumerate all 10 two-color combos × 6 archetypes = 60 base configs
    - Add splash configs only when splash_candidate_for() returns non-None
    """
    configs = []
    for combo in TWO_COLOR_COMBOS:
        for archetype in ARCHETYPE_NAMES:
            configs.append((combo, frozenset(), archetype))

        # Enumerate splash candidates
        for splash_color in ALL_COLORS:
            if splash_color in combo:
                continue
            splash_meta = splash_candidate_for(combo, splash_color, pool)
            if splash_meta is not None:
                for archetype in ARCHETYPE_NAMES:
                    configs.append((combo, frozenset([splash_color]), archetype))
                break  # at most one splash per combo (best candidate only)

    return configs


# ---------------------------------------------------------------------------
# Component 5 — Splash logic (defined before Component 4 uses it)
# ---------------------------------------------------------------------------

def _is_dual_land(card: ScoredCard, main_colors: frozenset, splash_color: str) -> bool:
    """
    True if a land can produce at least one main color AND the splash color.
    Detection: parse oracle_text for "{T}: Add {X} or {Y}" patterns and
    check that the land's colors span main+splash.
    """
    if "Land" not in card.type_line:
        return False

    text = card.oracle_text.lower()

    # Scryfall color_identity encodes what colors a land can produce
    ci = set(card.color_identity)
    has_splash = splash_color in ci
    has_main = bool(ci & main_colors)
    if has_splash and has_main and len(ci) >= 2:
        return True

    # Fallback: parse "add {X}" patterns from oracle text
    add_pattern = re.findall(r'add \{([wubrg])\}', text)
    produced = set(c.upper() for c in add_pattern)
    return splash_color in produced and bool(produced & main_colors)


def splash_candidate_for(main_colors: frozenset, splash_color: str, pool: list):
    """
    Returns splash metadata dict if all three Anthony conditions are met, else None.

    Conditions:
    1. Off-color has a high-impact card (base_quality ≥ 7) that isn't primarily
       a main-color card (its colors are not a subset of main_colors).
    2. A specific dual land exists in pool producing (main_color + splash_color).
    3. The splash card has ≤ 1 pip of the splash color.
    """
    # Condition 1: high-impact card in splash color, not already in main colors
    splash_cards = [
        c for c in pool
        if splash_color in c.colors
        and not set(c.colors) <= set(main_colors)
        and c.base_quality >= 7.0
    ]
    if not splash_cards:
        return None

    # Condition 3: ≤ 1 pip of splash color (check before dual land — cheaper)
    eligible = [c for c in splash_cards if c.pip_count_in_color(splash_color) <= 1]
    if not eligible:
        return None

    # Condition 2: specific dual land in pool
    dual = next(
        (c for c in pool if _is_dual_land(c, main_colors, splash_color)),
        None
    )
    if dual is None:
        return None

    best_splash_card = max(eligible, key=lambda c: c.base_quality)
    return {
        "splash_color": splash_color,
        "splash_card": best_splash_card,
        "enabling_dual": dual,
    }


# ---------------------------------------------------------------------------
# Component 4 — Viability scoring formula
# ---------------------------------------------------------------------------

# Calibration coefficients — tune against Anthony's hand-built decks
ALPHA_QUALITY          = 1.0
ALPHA_ARCHETYPE_PREM   = 0.8
ALPHA_REMOVAL          = 0.8
ALPHA_FIXERS           = 0.4
ALPHA_CURVE            = 0.6
ALPHA_SPLASH_BOMB      = 0.5
ALPHA_THIN             = 1.0

# Thinness threshold: fewer than this many eligible non-land cards = penalized
THIN_THRESHOLD = 23
# High-score threshold for "high_score_card_count" metric
HIGH_SCORE_THRESHOLD = 7.0


def _eligible_cards(pool: list, main_colors: frozenset, splash_colors: frozenset) -> list:
    """Cards whose color identity fits within main+splash colors."""
    return [c for c in pool if c.is_in_colors(main_colors, splash_colors)]


def _top_n_cards(eligible: list, n: int = 23) -> list:
    """Top N eligible cards by base_quality (descending)."""
    return sorted(eligible, key=lambda c: c.base_quality, reverse=True)[:n]


def _archetype_premium(top23: list, archetype_card_names: set) -> float:
    """
    Average quality of archetype-tagged cards in the top 23.
    Returns 0.0 if no archetype-tagged cards present.
    """
    archetype_in_top23 = [c for c in top23 if c.name in archetype_card_names]
    if not archetype_in_top23:
        return 0.0
    return sum(c.base_quality for c in archetype_in_top23) / len(archetype_in_top23)


def _removal_density(eligible: list) -> int:
    """Count of removal cards in eligible pool."""
    return sum(1 for c in eligible if c.is_removal)


def _fixers_available(pool: list, main_colors: frozenset, splash_colors: frozenset) -> int:
    """Count mana-fixing lands/spells in the pool relevant to main+splash colors."""
    count = 0
    all_colors = main_colors | splash_colors
    for c in pool:
        if "Land" not in c.type_line:
            continue
        if "Basic Land" in c.type_line:
            continue
        ci = set(c.color_identity)
        # A fixer is any non-basic land whose color identity overlaps the needed colors
        # and can produce at least 2 colors (dual/tri land, not mono-colored utility land)
        if len(ci) >= 2 and ci & all_colors:
            count += 1
    return count


def _curve_coverage(top23: list) -> float:
    """
    Fraction of CMC slots 1-6 covered by at least one playable card (score ≥ 4).
    Slot 7+ treated as a single bucket.
    """
    slots = {1: False, 2: False, 3: False, 4: False, 5: False, 6: False, 7: False}
    for c in top23:
        cmc = min(c.cmc_raw, 7)
        if cmc >= 1 and c.base_quality >= 4.0:
            slots[cmc] = True
    return sum(slots.values()) / len(slots)


def _thinness_penalty(eligible: list) -> float:
    """Penalty when fewer than THIN_THRESHOLD eligible cards exist."""
    n = len(eligible)
    if n >= THIN_THRESHOLD:
        return 0.0
    return (THIN_THRESHOLD - n) / THIN_THRESHOLD


def _splash_bomb_value(splash_meta) -> float:
    """
    Normalized value of the best splash card.
    Score-10 card → 1.0; score-7 card → 0.0; score below 7 → 0.0 (splash never fires
    unless score ≥ 7, so this is always ≥ 0).
    """
    if splash_meta is None:
        return 0.0
    score = splash_meta["splash_card"].base_quality
    return max(0.0, (score - 7.0) / 3.0)


def score_config(
    main_colors: frozenset,
    splash_colors: frozenset,
    archetype: str,
    pool: list,
    archetype_tags: dict,
) -> dict:
    """
    Compute viability score for a (main_colors, splash_colors, archetype) config.
    Returns a dict with viability_score and all component breakdowns.
    """
    eligible = _eligible_cards(pool, main_colors, splash_colors)
    top23 = _top_n_cards(eligible)

    avg_top23 = (sum(c.base_quality for c in top23) / len(top23)) if top23 else 0.0
    archetype_card_names = archetype_tags.get(archetype, set())
    arch_prem = _archetype_premium(top23, archetype_card_names)
    removal = _removal_density(eligible)
    fixers = _fixers_available(pool, main_colors, splash_colors)
    curve = _curve_coverage(top23)
    thin = _thinness_penalty(eligible)

    splash_meta = None
    for sc in splash_colors:
        splash_meta = splash_candidate_for(main_colors, sc, pool)
        if splash_meta:
            break
    splash_bomb = _splash_bomb_value(splash_meta)

    raw_score = (
        ALPHA_QUALITY        * avg_top23
      + ALPHA_ARCHETYPE_PREM * arch_prem
      + ALPHA_REMOVAL        * min(1.0, removal / 4)
      + ALPHA_FIXERS         * min(1.0, fixers / 2)
      + ALPHA_CURVE          * curve
      + ALPHA_SPLASH_BOMB    * splash_bomb
      - ALPHA_THIN           * thin
    )
    viability = max(0.0, min(10.0, raw_score))

    high_score_count = sum(1 for c in eligible if c.base_quality >= HIGH_SCORE_THRESHOLD)
    archetype_count = sum(1 for c in eligible if c.name in archetype_card_names)

    return {
        "viability_score":        round(viability, 2),
        "raw_score":              round(raw_score, 2),
        "avg_top23":              round(avg_top23, 2),
        "archetype_premium":      round(arch_prem, 2),
        "removal_density":        removal,
        "fixers_available":       fixers,
        "curve_coverage":         round(curve, 2),
        "thinness_penalty":       round(thin, 2),
        "splash_bomb_value":      round(splash_bomb, 2),
        "card_count_in_colors":   len(eligible),
        "high_score_card_count":  high_score_count,
        "archetype_card_count":   archetype_count,
        "splash_meta":            splash_meta,
        "top23":                  top23,
        "eligible":               eligible,
    }


# ---------------------------------------------------------------------------
# Component 4b — Reasoning text generator
# ---------------------------------------------------------------------------

def _build_reasoning(main_colors, splash_colors, archetype, metrics, rank) -> str:
    """Generate human-readable explanation for why this config was chosen."""
    color_str = "/".join(sorted(main_colors))
    splash_str = f" + {'/'.join(sorted(splash_colors))} splash" if splash_colors else ""
    arch_str = archetype if archetype != "goodstuff" else "off-archetype goodstuff"

    parts = []

    # Quality assessment
    avg = metrics["avg_top23"]
    if avg >= 7.0:
        parts.append(f"Strong card quality (avg top-23: {avg:.1f})")
    elif avg >= 5.5:
        parts.append(f"Solid card quality (avg top-23: {avg:.1f})")
    else:
        parts.append(f"Moderate card quality (avg top-23: {avg:.1f})")

    # Archetype synergy
    if archetype != "goodstuff" and metrics["archetype_card_count"] > 0:
        prem = metrics["archetype_premium"]
        count = metrics["archetype_card_count"]
        if prem >= 7.0:
            parts.append(f"Strong {arch_str} core ({count} tagged cards, avg quality {prem:.1f})")
        elif prem >= 5.5:
            parts.append(f"Moderate {arch_str} synergy ({count} tagged cards)")
        else:
            parts.append(f"Light {arch_str} support ({count} tagged cards)")
    elif archetype == "goodstuff":
        parts.append("Playing best cards in colors, no archetype engine")

    # Removal
    removal = metrics["removal_density"]
    if removal >= 4:
        parts.append(f"Good removal ({removal} spells)")
    elif removal >= 2:
        parts.append(f"Adequate removal ({removal} spells)")
    else:
        parts.append(f"Light on removal ({removal} spells)")

    # Curve
    curve = metrics["curve_coverage"]
    if curve >= 0.85:
        parts.append("Good curve coverage")
    elif curve < 0.5:
        parts.append("Weak curve coverage")

    # Splash
    splash_meta = metrics["splash_meta"]
    if splash_meta:
        sc = splash_meta["splash_card"]
        dual = splash_meta["enabling_dual"]
        parts.append(
            f"Splash {splash_str.strip()} for {sc.name} ({sc.base_quality:.1f}) "
            f"enabled by {dual.name}"
        )
    elif splash_colors:
        parts.append(f"Splash {splash_str.strip()} considered but marginal")

    # Thinness warning
    thin = metrics["thinness_penalty"]
    if thin > 0.2:
        parts.append(
            f"WARNING: only {metrics['card_count_in_colors']} eligible cards "
            f"(target ≥ {THIN_THRESHOLD})"
        )

    return ". ".join(parts) + "."


# ---------------------------------------------------------------------------
# Component 6 — Ranking + top-N output
# ---------------------------------------------------------------------------

def _should_include_goodstuff(configs_with_scores: list) -> bool:
    """
    Include goodstuff only when no archetype scores above a meaningful threshold.
    Threshold: best non-goodstuff config viability < 6.0.
    """
    best_arch = max(
        (s["viability_score"] for _, _, arch, s in configs_with_scores if arch != "goodstuff"),
        default=0.0,
    )
    return best_arch < 6.0


def _color_set_key(main_colors: frozenset) -> int:
    """Tiebreaker: prefer fewer distinct color pips (simpler mana base)."""
    return len(main_colors)


def select_archetypes(pool: list, top_n: int = 3) -> list:
    """
    Main entry point for Stage 2.

    Args:
        pool: list of Scryfall card dicts (raw 90-card sealed pool)
        top_n: number of configurations to return (default 3)

    Returns:
        list of dicts with keys:
            rank, main_colors, splash_colors, archetype, viability_score,
            card_count_in_colors, high_score_card_count, archetype_card_count,
            removal_density, fixers_available, reasoning
    """
    if not pool:
        return []

    # --- Component 1: load & score pool ---
    scored_pool = load_pool(pool)
    if not scored_pool:
        return []

    # --- Component 2: tag archetypes ---
    archetype_tags = tag_archetypes(scored_pool)

    # --- Component 3: enumerate configurations ---
    configs = enumerate_configs(scored_pool, archetype_tags)

    # --- Components 4+5: score every config ---
    configs_with_scores = []
    for main_colors, splash_colors, archetype in configs:
        metrics = score_config(main_colors, splash_colors, archetype, scored_pool, archetype_tags)
        configs_with_scores.append((main_colors, splash_colors, archetype, metrics))

    # Filter: remove goodstuff unless no archetype scores well
    include_gs = _should_include_goodstuff(configs_with_scores)
    filtered = [
        entry for entry in configs_with_scores
        if entry[2] != "goodstuff" or include_gs
    ]

    # Sort by viability_score desc, tiebreak by simpler mana base
    filtered.sort(
        key=lambda x: (x[3]["viability_score"], -_color_set_key(x[0])),
        reverse=True,
    )

    # Deduplicate: skip configs that are just the same color combo + archetype
    # with a different (worse) splash
    seen_combo_arch = set()
    deduped = []
    for main_colors, splash_colors, archetype, metrics in filtered:
        key = (frozenset(main_colors), archetype)
        if key not in seen_combo_arch:
            seen_combo_arch.add(key)
            deduped.append((main_colors, splash_colors, archetype, metrics))

    top = deduped[:top_n]

    results = []
    for rank, (main_colors, splash_colors, archetype, metrics) in enumerate(top, start=1):
        reasoning = _build_reasoning(main_colors, splash_colors, archetype, metrics, rank)
        results.append({
            "rank":                   rank,
            "main_colors":            sorted(main_colors),
            "splash_colors":          sorted(splash_colors),
            "archetype":              archetype,
            "viability_score":        metrics["viability_score"],
            "card_count_in_colors":   metrics["card_count_in_colors"],
            "high_score_card_count":  metrics["high_score_card_count"],
            "archetype_card_count":   metrics["archetype_card_count"],
            "removal_density":        metrics["removal_density"],
            "fixers_available":       metrics["fixers_available"],
            "reasoning":              reasoning,
        })

    return results


# ---------------------------------------------------------------------------
# CLI: run on a JSON pool file for manual testing
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    if len(sys.argv) < 2:
        print("Usage: python stage2_archetype_selector.py <scryfall_pool.json>")
        print("  where scryfall_pool.json is a list of Scryfall card dicts (90 cards)")
        sys.exit(1)

    pool_path = Path(sys.argv[1])
    if not pool_path.exists():
        print(f"ERROR: {pool_path} not found", file=sys.stderr)
        sys.exit(1)

    with open(pool_path, encoding="utf-8") as f:
        raw_pool = json.load(f)

    print(f"Loaded {len(raw_pool)} cards from {pool_path.name}")
    results = select_archetypes(raw_pool, top_n=3)

    if not results:
        print("No viable configurations found.")
        sys.exit(0)

    print(f"\n{'='*60}")
    print(f"TOP {len(results)} CONFIGURATIONS")
    print(f"{'='*60}")
    for r in results:
        colors = "/".join(r["main_colors"])
        splash = f" + {'/'.join(r['splash_colors'])} splash" if r["splash_colors"] else ""
        print(f"\n#{r['rank']}  {colors}{splash}  —  {r['archetype']}")
        print(f"    Viability: {r['viability_score']:.2f}")
        print(f"    Cards in colors: {r['card_count_in_colors']}")
        print(f"    High-score cards (≥7): {r['high_score_card_count']}")
        print(f"    Archetype cards: {r['archetype_card_count']}")
        print(f"    Removal: {r['removal_density']}  |  Fixers: {r['fixers_available']}")
        print(f"    {r['reasoning']}")
