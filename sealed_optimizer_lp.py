"""
The Oracle — Sealed Optimizer (LP-based)

Given a sealed pool (CSV/JSON/text list), finds the optimal 40-card deck
using PuLP linear programming.

Objective: maximize total synergy score with bonuses for hub/complement
pairs present in the deck, weighted by user-tunable knobs.

Constraints:
  - Exactly 23 non-land spells + 17 lands (configurable)
  - Mana curve soft penalties (via objective, not hard constraints)
  - Color source coverage (basics + fixing from pool)
  - At most N copies of any card (per pool availability)
  - Engine-aware: extra weight for cards matching active engine roles

Reuses:
  - Sweep CSVs (card scores, tiers, prices, roles)
  - NetworkX synergy graphs (pairwise synergy weights)
  - EngineTemplate from role_taxonomy.py

Usage:
    from sealed_optimizer_lp import optimize_sealed_pool
    result = optimize_sealed_pool(pool_df, engine_name="TMNT Mutagen")
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import networkx as nx
import pandas as pd
import pulp

from role_taxonomy import ALL_ENGINES, EngineTemplate, classify_card, engines_for_set
from synergy_graph import (
    COMPLEMENTARY_PAIRS,
    graph_path_for,
    load_graph,
)


# ---------------------------------------------------------------------------
# Cross-engine synergy graph merging
# ---------------------------------------------------------------------------
#
# A sealed pool rarely fits one engine cleanly. When auto-detect scores
# Silverquill Aggro top but Witherbloom second, the Witherbloom graph holds
# pairwise edges the LP otherwise can't see — e.g. a splashable green bomb
# that reinforces three other cards already in the build.
#
# The fix: merge graphs from the top-N detected engines before computing
# pairwise synergy. LP objective, constraints, role tiers all stay identical
# — only the pair-bonus input gets wider visibility.
#
# Because engines build their graphs from different heuristics, raw edge
# weight scales vary. A naive max-weight merge would let the loudest graph
# dominate every pair it touches. We normalize each graph's edges to the
# same median before merging, so no archetype gets a structural advantage.

def _normalize_graph_edges(G: nx.Graph, target_median: float = 1.0) -> None:
    """Rescale all edge weights in-place so their median equals target_median.

    Mutates the input graph. Silently no-ops on empty graphs or non-positive
    medians. Preserves relative ordering within the graph — only the absolute
    scale changes, so cross-graph comparisons become meaningful.
    """
    weights = [float(d.get("weight", 0.0)) for _, _, d in G.edges(data=True)]
    if not weights:
        return
    # np.median would be cleaner but avoid the numpy dependency here
    sorted_w = sorted(weights)
    n = len(sorted_w)
    med = sorted_w[n // 2] if n % 2 else 0.5 * (sorted_w[n // 2 - 1] + sorted_w[n // 2])
    if med <= 0:
        return
    scale = target_median / med
    for _, _, d in G.edges(data=True):
        d["weight"] = float(d.get("weight", 0.0)) * scale


def _load_merged_graph(
    engine_names: list[str],
    max_graphs: int = 3,
    normalize: bool = True,
) -> nx.Graph | None:
    """Load and merge synergy graphs from the given engines (primary first).

    Each graph's edges are median-normalized before merging so no engine's
    weight scale dominates. When two graphs share an edge, keep the max
    weight (stronger signal wins).

    Returns None if no graphs could be loaded.
    """
    merged = nx.Graph()
    loaded = 0

    for name in engine_names:
        if loaded >= max_graphs:
            break
        eng = ALL_ENGINES.get(name)
        if eng is None:
            continue
        gpath = graph_path_for(eng)
        if not gpath.exists():
            continue
        try:
            G = load_graph(gpath)
        except Exception:
            continue
        # Work on a copy so we don't mutate cached graphs
        G = G.copy()
        if normalize:
            _normalize_graph_edges(G)
        # Merge nodes first (preserve node data for name/role lookup downstream)
        for node, attrs in G.nodes(data=True):
            if node not in merged:
                merged.add_node(node, **attrs)
        # Merge edges, keeping max weight on collision
        for u, v, data in G.edges(data=True):
            w = float(data.get("weight", 0.0))
            if merged.has_edge(u, v):
                existing = float(merged[u][v].get("weight", 0.0))
                if w > existing:
                    merged[u][v]["weight"] = w
            else:
                merged.add_edge(u, v, **data)
        loaded += 1

    return merged if merged.number_of_edges() > 0 else None


# ---------------------------------------------------------------------------
# Oracle card data — mana_cost enrichment
# ---------------------------------------------------------------------------

def _load_mana_cost_map() -> dict[str, str]:
    """
    Load name -> mana_cost from oracle_cards.json (cached at module level).
    Sweep CSVs don't include mana_cost, so we join it in at optimizer time
    to enable hybrid-pip castability checks.
    """
    p = Path(__file__).parent / "oracle_cards.json"
    if not p.exists():
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        return {
            card["name"]: card.get("mana_cost", "") or ""
            for card in data
            if "name" in card
        }
    except Exception:
        return {}


_MANA_COST_MAP: dict[str, str] = {}  # populated lazily on first use

# Layouts where oracle_text lives in card_faces, not at the top level
_MULTI_LAYOUTS = {"transform", "modal_dfc", "reversible_card", "flip", "split", "adventure", "prepare"}

_ORACLE_TEXT_MAP: dict[str, str] = {}  # populated lazily on first use
_TYPE_LINE_MAP: dict[str, str] = {}   # populated lazily on first use


def _load_type_line_map() -> dict[str, str]:
    """
    Load name -> type_line from oracle_cards.json (cached at module level).
    Used to backfill type_line for cards whose sweep CSV row has it empty,
    which would otherwise cause dual lands to slip into the nonland pool.
    """
    p = Path(__file__).parent / "oracle_cards.json"
    if not p.exists():
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        return {
            card["name"]: card.get("type_line", "") or ""
            for card in data
            if "name" in card
        }
    except Exception:
        return {}


def _load_oracle_text_map() -> dict[str, str]:
    """
    Load name -> oracle_text from oracle_cards.json (cached at module level).
    For multi-faced cards (prepare, adventure, etc.) oracle_text is None at
    the top level; this joins both faces so stale sweep CSVs can be patched
    at optimizer time without requiring a full sweep regeneration.
    """
    p = Path(__file__).parent / "oracle_cards.json"
    if not p.exists():
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        result = {}
        for card in data:
            if "name" not in card:
                continue
            if card.get("layout") in _MULTI_LAYOUTS and "card_faces" in card:
                text = " | FACE_BREAK | ".join(
                    f.get("oracle_text", "") or ""
                    for f in card["card_faces"]
                    if f.get("oracle_text")
                )
            else:
                text = card.get("oracle_text", "") or ""
            result[card["name"]] = text
        return result
    except Exception:
        return {}


def _patch_multiface_cards(df: pd.DataFrame, engine: EngineTemplate | None = None) -> pd.DataFrame:
    """
    Backfill oracle_text from oracle_cards.json for rows where it is empty,
    then re-score those rows if they also scored 0.

    Targets prepare/adventure cards in stale sweep CSVs that were generated
    before card_faces extraction was added to the sweep pipeline. Only rows
    that were actually patched (empty → non-empty) get re-scored, so
    legitimately zero-scoring cards aren't inflated.
    """
    global _ORACLE_TEXT_MAP
    if "oracle_text" not in df.columns:
        return df

    missing = df["oracle_text"].isna() | (df["oracle_text"].fillna("").str.strip() == "")
    if not missing.any():
        return df

    if not _ORACLE_TEXT_MAP:
        _ORACLE_TEXT_MAP = _load_oracle_text_map()
    if not _ORACLE_TEXT_MAP:
        return df

    df = df.copy()
    patched = pd.Series(False, index=df.index)
    for idx in df.index[missing]:
        name = str(df.at[idx, "name"])
        text = _ORACLE_TEXT_MAP.get(name, "")
        if text:
            df.at[idx, "oracle_text"] = text
            patched[idx] = True

    # Re-score ALL patched cards — not just score=0 ones.  A prepare card whose
    # oracle_text was empty may have scored non-zero from type_line alone, but
    # filling in both faces can add substantial role signal that the scorer missed.
    if engine is not None and "score" in df.columns:
        needs_rescore = patched
        for idx in df.index[needs_rescore]:
            row = df.loc[idx]
            cls = classify_card(
                str(row.get("name", "")),
                str(row.get("oracle_text", "") or ""),
                str(row.get("type_line", "") or ""),
                engine,
            )
            if cls.score > 0:
                df.at[idx, "score"] = cls.score
                df.at[idx, "tier"] = cls.tier
                df.at[idx, "roles_hit"] = ",".join(r.role_name for r in cls.roles)

    return df


def enrich_mana_cost(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add a mana_cost column to a pool DataFrame if it's missing or empty,
    by joining from oracle_cards.json. Returns df with mana_cost populated.
    """
    global _MANA_COST_MAP
    if "mana_cost" in df.columns and df["mana_cost"].notna().any():
        return df  # already present
    if not _MANA_COST_MAP:
        _MANA_COST_MAP = _load_mana_cost_map()
    if not _MANA_COST_MAP:
        return df  # oracle_cards.json unavailable — degrade gracefully
    df = df.copy()
    df["mana_cost"] = df["name"].map(_MANA_COST_MAP).fillna("")
    return df


# ---------------------------------------------------------------------------
# Keyword power floor — prevents premium sealed cards from scoring as noise
# ---------------------------------------------------------------------------
#
# The engine model scores by role fit, not raw card power. A Doom Blade in an
# Affinity deck and a vanilla 1/1 both score 0.0 — the LP can't tell them apart.
# These floors set a minimum score for demonstrably high standalone power:
# board wipes, hard removal, burn, flying+deathtouch, cantrips.
# Only raises scores — never lowers them.

_FLOOR_BOARD_WIPE = re.compile(
    r"(?:destroy|exile)\s+all\s+(?:creatures|nonland\s+permanents|permanents)",
    re.IGNORECASE,
)
_FLOOR_HARD_REMOVAL = re.compile(
    r"(?:destroy|exile)\s+target(?:\s+\w+)?\s+(?:creature|nonland\s+permanent|permanent)(?!\s+card)",
    re.IGNORECASE,
)
_FLOOR_BURN_REMOVAL = re.compile(
    r"deals?\s+\d+\s+damage\s+to\s+(?:any\s+target|target\s+creature)",
    re.IGNORECASE,
)
_FLOOR_CANTRIP = re.compile(
    r"(?:when\s+(?:this|\w+)\s+enters(?:\s+the\s+battlefield)?|when\s+you\s+cast\s+this\s+spell)"
    r"[^.]*draw\s+a\s+card",
    re.IGNORECASE,
)

_FLOOR_TIER_MAP = [(2.2, "A"), (1.0, "B"), (0.3, "C")]


def _keyword_floor(oracle: str, type_line: str) -> float:
    """Return the highest applicable power floor for a single card."""
    floor = 0.0
    if _FLOOR_BOARD_WIPE.search(oracle):
        floor = max(floor, 2.5)
    if _FLOOR_HARD_REMOVAL.search(oracle):
        floor = max(floor, 1.5)
    if _FLOOR_BURN_REMOVAL.search(oracle):
        floor = max(floor, 1.0)
    if _FLOOR_CANTRIP.search(oracle):
        floor = max(floor, 0.6)
    if "creature" in type_line.lower():
        has_flying = bool(re.search(r"\bflying\b", oracle, re.IGNORECASE))
        has_dtouch = bool(re.search(r"\bdeathtouch\b", oracle, re.IGNORECASE))
        if has_flying and has_dtouch:
            floor = max(floor, 1.5)
        elif has_flying:
            floor = max(floor, 0.5)
        elif has_dtouch:
            floor = max(floor, 0.4)
    return floor


def apply_keyword_power_floor(pool_df: pd.DataFrame) -> pd.DataFrame:
    """
    Raise scores for cards with premium keywords that engine role-scoring
    undervalues: board wipes, hard removal, burn, flying+deathtouch, cantrips.
    Only raises scores — never lowers them. Updates tier column to match.
    """
    if "oracle_text" not in pool_df.columns or "score" not in pool_df.columns:
        return pool_df
    pool_df = pool_df.copy()
    has_tier = "tier" in pool_df.columns
    for idx, row in pool_df.iterrows():
        floor = _keyword_floor(
            str(row.get("oracle_text", "") or ""),
            str(row.get("type_line", "") or ""),
        )
        if floor <= 0:
            continue
        current = float(row.get("score", 0) or 0)
        if current < floor:
            pool_df.at[idx, "score"] = floor
            if has_tier:
                new_tier = next(
                    (t for thresh, t in _FLOOR_TIER_MAP if floor >= thresh), "noise"
                )
                pool_df.at[idx, "tier"] = new_tier
    return pool_df


# ---------------------------------------------------------------------------
# Modifier object — stacked constraints (gameplan + colors + format + budget)
# ---------------------------------------------------------------------------

@dataclass
class ModifierSet:
    """
    Stacked deck-building modifiers applied to the LP solver.

    Designed so new modifiers are additive, not structural. The solver accepts
    this object even when most fields are unused — future modifiers (e.g.,
    "Aggro + Golgari + Pioneer + $30 budget") plug in without signature changes.

    Fields:
        gameplan:         "aggro" | "midrange" | "control" | "combo" | "ramp"
                          | "go_wide" | "go_tall" | None.
                          Translates to LP constraint adjustments (curve shape,
                          creature floor, land count). NOT YET IMPLEMENTED.
        colors:           List of colors the deck is allowed to use (e.g.,
                          ["B", "G"] for Golgari). Overrides auto-detection.
                          Hard pre-filter on the card pool.
        format:           "pioneer" | "modern" | "standard" | "commander" | None.
                          Pre-filters pool by legality. NOT YET IMPLEMENTED
                          (requires legality data on sweep rows).
        budget_per_card:  Max USD price per single card. None = no ceiling.
                          Pre-filter.
        budget_total:     Max total USD price of non-land cards. None = no
                          ceiling. Hard LP constraint when set.
        must_include:     Card names that must appear at least once (hard LP
                          constraint x[i] >= 1). Anchor cards.
    """
    gameplan:        str | None = None
    colors:          list[str] = field(default_factory=list)
    format:          str | None = None
    budget_per_card: float | None = None
    budget_total:    float | None = None
    must_include:    list[str] = field(default_factory=list)
    # Splash mechanic: allow a small number of high-scoring off-color cards when
    # the pool has fixing for their colors. See detect_fixing() and the
    # splash-eligibility block in optimize_sealed_pool for the wiring.
    allow_splash:      bool  = False
    splash_threshold:  float = 3.5
    max_splash_cards:  int   = 2


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

# Auto-detect fitness below this triggers a low-fit warning in the UI.
LOW_FIT_WARNING_THRESHOLD = 0.25

@dataclass
class SealedResult:
    """Output of the sealed optimizer."""
    deck_df: pd.DataFrame          # 40-card decklist with scores, roles, etc.
    lands: list[str]               # Land names (basics + nonbasics from pool)
    nonland_df: pd.DataFrame       # The 23 non-land cards selected
    total_synergy: float           # Objective value
    baseline_synergy: float        # Average random-build synergy estimate
    mana_curve: dict[str, int]     # CMC bucket -> count
    color_summary: dict[str, int]  # Color -> pip count
    optimal_lines: list[str]       # 2-3 bullet point play lines
    risks: list[str]               # Warnings / alternatives
    proxy_cost: float              # Total price of cards < $0.50
    total_cost: float              # Total price of all non-land cards
    engine_name: str
    arena_export: str              # Copy-pasteable Arena decklist
    notable_exclusions: pd.DataFrame = field(default_factory=pd.DataFrame)
    # Columns: name, score, cmc, rarity, color_identity, reason
    # Populated for cards the user might expect to see — same-color rares/mythics/
    # uncommons, off-color high-scoring cards, curve-capped bombs. Surfaced in UI
    # so users understand why a notable card was left out.
    fitness_score: float = 0.0       # Top auto-detect fitness score; 0 for explicit-engine runs
    low_fit_warning: bool = False    # True when fitness_score < LOW_FIT_WARNING_THRESHOLD
    # Splash output (only populated when modifiers.allow_splash and a splash card
    # was actually selected). splash_colors lists the off-colors used; fixing_sources
    # maps every off-color to its detected source count (sub-threshold colors included
    # so the UI can explain why a splash was skipped).
    splash_colors:  list[str] = field(default_factory=list)
    fixing_sources: dict[str, float] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Curve targets & scoring
# ---------------------------------------------------------------------------

# Ideal sealed curve: how many cards at each CMC bucket
CURVE_TARGETS = {
    1: 2, 2: 5, 3: 5, 4: 4, 5: 3, 6: 2, 7: 2,
}  # sums to 23

def curve_penalty(cmc: float, style: float = 0.5) -> float:
    """
    Soft curve bonus/penalty applied to the objective.
    style: 0.0 = aggressive (prefer low CMC), 1.0 = safe (prefer mid-high).
    Returns a multiplier in [0.5, 1.4].
    """
    c = int(min(cmc, 8))
    # Base preference: 2-3 drops are king in sealed
    base = {0: 0.8, 1: 1.1, 2: 1.3, 3: 1.3, 4: 1.15, 5: 1.0, 6: 0.85, 7: 0.7, 8: 0.6}
    b = base.get(c, 0.6)
    # Style adjustment: aggressive pushes low CMC higher, safe pushes 4-5 higher
    if style < 0.5:
        aggro_boost = {0: 0.1, 1: 0.2, 2: 0.15, 3: 0.05, 4: -0.05, 5: -0.1, 6: -0.15, 7: -0.2, 8: -0.2}
        b += aggro_boost.get(c, -0.2) * (0.5 - style) * 2
    else:
        safe_boost = {0: -0.1, 1: -0.05, 2: 0.0, 3: 0.05, 4: 0.15, 5: 0.1, 6: 0.05, 7: 0.0, 8: 0.0}
        b += safe_boost.get(c, 0.0) * (style - 0.5) * 2
    return max(0.5, min(1.4, b))


# ---------------------------------------------------------------------------
# Pool parsing
# ---------------------------------------------------------------------------

def parse_pool_text(text: str) -> list[str]:
    """
    Parse a pasted card list. Supports formats:
      1x Card Name
      1 Card Name
      Card Name
      1 Card Name (SET) 123       <- Arena export format
    Returns list of card names (with duplicates for qty > 1).
    """
    # Strips Arena's trailing " (SET) 123" collector annotation
    _arena_suffix = re.compile(r"\s*\([A-Z0-9]+\)\s*\d+\s*$", re.IGNORECASE)

    lines = text.strip().splitlines()
    cards = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        # Try "Nx Card" or "N Card" format
        m = re.match(r"^(\d+)\s*[xX]?\s+(.+)$", line)
        if m:
            qty = int(m.group(1))
            name = _arena_suffix.sub("", m.group(2)).strip()
            cards.extend([name] * qty)
        else:
            name = _arena_suffix.sub("", line).strip()
            cards.append(name)
    return cards


def pool_from_names(
    card_names: list[str],
    sweep_df: pd.DataFrame,
) -> tuple[pd.DataFrame, list[str]]:
    """
    Match a list of card names against the sweep CSV to build a pool DataFrame.

    Returns (pool_df, unmatched_names):
      pool_df         — one row per copy, with all sweep metadata attached.
      unmatched_names — card names that had no match in sweep_df (preserves
                        duplicates so qty is visible to the caller).
    """
    # Build case-insensitive exact lookup
    sweep_lower = sweep_df.copy()
    sweep_lower["_name_lower"] = sweep_lower["name"].str.lower()
    lookup = sweep_lower.set_index("_name_lower")

    # Secondary lookup: front face of DFC cards ("Front // Back" → row).
    # Arena and most card exporters emit only the front-face name, but sweep
    # CSVs store the full double-faced name. Index by the front face so both
    # formats match without requiring a data refresh.
    dfc_mask = sweep_lower["name"].str.contains(" // ", na=False)
    dfc_front_lookup = (
        sweep_lower[dfc_mask]
        .assign(_front_lower=lambda d: d["name"].str.split(" // ").str[0].str.strip().str.lower())
        .set_index("_front_lower")
    )

    rows: list[dict] = []
    unmatched: list[str] = []
    for name in card_names:
        key = name.strip().lower()
        if key in lookup.index:
            match = lookup.loc[key]
            if isinstance(match, pd.DataFrame):
                rows.append(match.iloc[0].to_dict())
            else:
                rows.append(match.to_dict())
        elif key in dfc_front_lookup.index:
            # Front-face-only name for a DFC card (e.g. "Grave Researcher" for
            # "Grave Researcher // Reanimate") — use the full row so scores and
            # metadata are correct.
            match = dfc_front_lookup.loc[key]
            if isinstance(match, pd.DataFrame):
                rows.append(match.iloc[0].to_dict())
            else:
                rows.append(match.to_dict())
        else:
            unmatched.append(name.strip())

    if not rows:
        return pd.DataFrame(), unmatched

    result = pd.DataFrame(rows)
    if "_name_lower" in result.columns:
        result = result.drop(columns=["_name_lower"])
    return result, unmatched


# ---------------------------------------------------------------------------
# Synergy pair scoring (from graph)
# ---------------------------------------------------------------------------

def compute_pairwise_synergy(
    pool_df: pd.DataFrame,
    G: nx.Graph | None,
    engine: EngineTemplate,
) -> dict[tuple[str, str], float]:
    """
    For each pair of cards in the pool, compute their synergy weight
    from the graph edges + complement bonuses. Returns {(name_a, name_b): weight}.
    Only includes pairs with weight > 0.
    """
    if G is None:
        return {}

    # Map card names to graph oracle_ids
    name_to_oid: dict[str, str] = {}
    for oid, attrs in G.nodes(data=True):
        name_to_oid[attrs["data"].name] = oid

    pool_names = set(pool_df["name"].unique())
    pool_oids = {name: name_to_oid[name] for name in pool_names if name in name_to_oid}

    synergies: dict[tuple[str, str], float] = {}
    oid_list = list(pool_oids.items())

    for i, (name_a, oid_a) in enumerate(oid_list):
        for name_b, oid_b in oid_list[i + 1:]:
            w = 0.0
            # Graph edge weight
            if G.has_edge(oid_a, oid_b):
                w += G[oid_a][oid_b]["weight"]

            # Complement bonus (on-demand, same as synergy_graph.neighbors)
            pair_map = COMPLEMENTARY_PAIRS.get(engine.name, {})
            node_a = G.nodes[oid_a]["data"]
            node_b = G.nodes[oid_b]["data"]
            for pair, bonus in pair_map.items():
                roles = list(pair)
                for idx_r, role in enumerate(roles):
                    partner_role = roles[1 - idx_r]
                    if role in node_a.roles and partner_role in node_b.roles:
                        w += bonus * min(node_a.roles[role], node_b.roles[partner_role])

            if w > 0:
                key = tuple(sorted([name_a, name_b]))
                synergies[key] = synergies.get(key, 0) + w

    return synergies


# ---------------------------------------------------------------------------
# Color detection & land selection
# ---------------------------------------------------------------------------

def score_pool_for_engine(pool_df: pd.DataFrame, engine: EngineTemplate) -> float:
    """
    Fast pool-fitness heuristic for one engine. Does NOT run the LP — just
    counts role coverage and weighted score mass to rank candidates.

    When the engine has preferred_colors set (set-specific archetypes), a
    color-pair match bonus is blended in — pools whose dominant colors align
    with the archetype's expected pair score higher before LP runs.

    Returns a float: higher = better fit. Used by auto_detect_engine to
    short-list top candidates before running full LP optimization.
    """
    engine_role_names = {r.name for r in engine.roles}

    if "score" not in pool_df.columns:
        return 0.0

    role_hits: set[str] = set()
    total_score = 0.0
    synergy_score = 0.0
    card_count = 0

    for _, row in pool_df.iterrows():
        raw_roles = row.get("roles", "") or ""
        card_roles = {r.strip() for r in str(raw_roles).split(",") if r.strip()}
        matched = card_roles & engine_role_names
        score = float(row.get("score", 0) or 0)

        role_hits |= matched
        total_score += score
        if matched:
            synergy_score += score * (1 + 0.1 * len(matched))
            card_count += 1

    if not engine_role_names:
        return 0.0

    # Coverage = fraction of engine roles represented in pool
    coverage = len(role_hits) / len(engine_role_names)
    # Density = cards with any engine role / total pool size
    density = card_count / max(len(pool_df), 1)
    # Weighted score mass for on-engine cards
    score_mass = synergy_score / max(total_score, 1)

    base = coverage * 0.5 + density * 0.25 + score_mass * 0.25

    # ---- Color-pair match bonus (set-specific engines only) ----
    # For engines with preferred_colors, measure how well the pool's score
    # mass aligns with those colors. Full match → +15% boost; no overlap → 0.
    if engine.preferred_colors:
        pref = set(engine.preferred_colors)
        color_score_in_pref = 0.0
        color_score_total = 0.0
        for _, row in pool_df.iterrows():
            ci = str(row.get("color_identity", "") or "")
            score = float(row.get("score", 0) or 0)
            if ci in ("C", "", "nan") or not ci:
                continue
            card_colors = {c.strip() for c in ci.split(",") if c.strip()}
            color_score_total += score
            # Card contributes proportionally to how many of its colors are preferred
            overlap = len(card_colors & pref) / len(card_colors)
            color_score_in_pref += score * overlap
        if color_score_total > 0:
            color_match = color_score_in_pref / color_score_total  # 0.0 – 1.0
            base += 0.15 * color_match

    return base


def auto_detect_engine(
    pool_df: pd.DataFrame,
    set_tag: str | None = None,
    top_n: int = 3,
    candidate_engines: list[str] | None = None,
) -> list[tuple[str, float]]:
    """
    Return engine candidates for LP evaluation.

    When set_tag is provided, returns all engines tagged for that set WITHOUT
    running the heuristic — LP runs exhaustively on all of them. This eliminates
    heuristic mis-ranking and guarantees the correct best archetype is found.

    When set_tag is None, falls back to the heuristic pre-screen: scores every
    engine (or the candidate_engines subset) and returns the top_n by fitness.

    Args:
        pool_df:           The sealed pool DataFrame.
        set_tag:           Set identifier (e.g. "SOS", "TMNT"). When provided,
                           skips heuristic and returns all engines for this set.
        top_n:             Heuristic fallback only — number of candidates to
                           return when no set_tag is given.
        candidate_engines: Heuristic fallback only — restrict search to these
                           engine names. Defaults to all ALL_ENGINES.

    Returns:
        List of (engine_name, fitness_score) tuples. fitness_score is 0.0 for
        set-scoped runs (LP determines the winner); heuristic score otherwise.
    """
    if set_tag:
        # Exhaustive set-scoped path: no heuristic, LP picks the winner.
        return [(name, 0.0) for name, eng in ALL_ENGINES.items() if eng.set_tag == set_tag]

    # Heuristic fallback for untagged / cross-set pools.
    engines_to_check = (
        {k: v for k, v in ALL_ENGINES.items() if k in candidate_engines}
        if candidate_engines
        else ALL_ENGINES
    )
    scores = [
        (name, score_pool_for_engine(pool_df, engine))
        for name, engine in engines_to_check.items()
    ]
    scores.sort(key=lambda x: -x[1])
    return scores[:top_n]


def detect_main_colors(pool_df: pd.DataFrame, top_n: int = 2) -> list[str]:
    """Pick the top N colors by weighted score from the pool."""
    color_scores: dict[str, float] = {"W": 0, "U": 0, "B": 0, "R": 0, "G": 0}
    for _, row in pool_df.iterrows():
        ci = str(row.get("color_identity", "C"))
        score = float(row.get("score", 0) or 0)
        if ci == "C" or pd.isna(ci):
            continue
        for c in ci.split(","):
            c = c.strip()
            if c in color_scores:
                color_scores[c] += score
    sorted_colors = sorted(color_scores.items(), key=lambda x: -x[1])
    return [c for c, s in sorted_colors[:top_n] if s > 0]


def count_color_pips(cards_df: pd.DataFrame) -> Counter:
    """Count mana pips in the selected cards' mana costs."""
    pip_counts: Counter = Counter()
    color_symbols = {"W", "U", "B", "R", "G"}
    for _, row in cards_df.iterrows():
        mana_cost = str(row.get("mana_cost", ""))
        if not mana_cost or mana_cost == "nan":
            # Try oracle_text for mana symbols as fallback
            continue
        symbols = re.findall(r"\{([^}]+)\}", mana_cost)
        for sym in symbols:
            if "/" in sym:
                parts = [p.strip() for p in sym.split("/")]
                for p in parts:
                    if p in color_symbols:
                        pip_counts[p] += 0.5
            elif sym in color_symbols:
                pip_counts[sym] += 1
    return pip_counts


_LAND_TYPE_COLORS = {"forest": "G", "island": "U", "mountain": "R", "plains": "W", "swamp": "B"}
_LAND_UTILITY_KEYWORDS = ["surveil", "scry", "draw a card", "cycling", "channel"]
# Matches real fetch lands (Polluted Delta etc.) that can find non-basic duals.
_FETCH_RE = re.compile(
    r"search your library for .{0,50}(land|forest|island|mountain|plains|swamp)",
    re.IGNORECASE,
)
# Matches basic-land-only fetchers (Terramorphic Expanse, Evolving Wilds).
# These only fix within the deck's existing colors — no better than a basic in
# a 2-color deck and strictly worse in a mono-color deck.
_BASIC_FETCH_RE = re.compile(r"search your library for a basic land", re.IGNORECASE)
_ENTERS_TAPPED_RE = re.compile(r"enters tapped", re.IGNORECASE)


def _nonbasic_land_score(land: pd.Series, main_set: set[str]) -> float | None:
    """
    Score a nonbasic land for inclusion. Returns None to exclude, otherwise a
    float where higher = better quality fixing. Caller sorts descending and
    takes up to the nonbasic cap.

    Inclusion rules (in priority order):
      - Fetch lands: always include (real fixing for any fetchable color)
      - "Any color" lands: always include
      - All produced colors are main colors (perfect dual/triome): always include
      - Produces 2+ main colors (triome with one dead color): include
      - Produces exactly 1 main color + has utility (surveil/scry/etc): include
      - Produces exactly 1 main color, no utility: exclude (basic is strictly better)
    """
    tl = str(land.get("type_line", "") or "").lower()
    oracle = str(land.get("oracle_text", "") or "")
    oracle_lower = oracle.lower()

    # Basic-land-only fetchers (Terramorphic Expanse, Evolving Wilds): only useful
    # in 3+ color decks where the flexibility to choose any basic has real value.
    # In a 2-color deck they are strictly worse than a basic (tapped, costs an
    # activation to sacrifice), so exclude them there.
    if _BASIC_FETCH_RE.search(oracle):
        return 0.6 if len(main_set) >= 3 else None

    # Real fetch lands (Polluted Delta, Flooded Strand, etc.) that can find
    # specific dual lands — always valuable fixing.
    if _FETCH_RE.search(oracle):
        return 2.0

    if "any color" in oracle_lower:
        return 1.8

    land_colors: set[str] = set()
    for land_type, color in _LAND_TYPE_COLORS.items():
        if land_type in tl:
            land_colors.add(color)
    for color in ["W", "U", "B", "R", "G"]:
        if "{" + color + "}" in oracle.upper():
            land_colors.add(color)

    if not land_colors:
        return None

    relevant = land_colors & main_set
    if not relevant:
        return None

    color_coverage = len(relevant) / len(land_colors)
    has_utility = any(kw in oracle_lower for kw in _LAND_UTILITY_KEYWORDS)

    # A dual that only contributes one main color produces dead mana for every
    # other land type it has. A basic is strictly better: same color production,
    # no wasted mana pip. Utility keywords (scry, surveil) don't compensate —
    # a tapped UB dual in a UR deck is still worse than a basic Island.
    if len(relevant) == 1 and color_coverage < 1.0:
        return None

    score = color_coverage
    if len(relevant) >= 2:
        score += 0.5
    if has_utility:
        score += 0.3
    if _ENTERS_TAPPED_RE.search(oracle):
        score -= 0.2
    return score


# ---------------------------------------------------------------------------
# Fixing detection (for splash mechanic)
# ---------------------------------------------------------------------------
#
# Off-color cards are normally excluded by the hard color filter. The splash
# mechanic relaxes that for a small number of high-scoring cards, but only when
# the pool actually contains fixing for their colors.
#
# A "source" here is conservative — half-credit for fetch lands (enter tapped,
# basics-only) and full credit per produced color on duals/triomes. A color
# needs >= 0.5 reliable sources to be eligible for splashing, which is roughly
# "at least one fetch or one dual" — the bar real sealed players use.

FIXING_LANDS = {
    "Terramorphic Expanse": 0.5,
    "Evolving Wilds":        0.5,
    "Prismatic Vista":       0.5,
    "Fabled Passage":        0.5,
}


def detect_fixing(pool_df: pd.DataFrame, main_colors: list[str]) -> dict[str, float]:
    """
    Count reliable fixing sources for each off-color in the pool.

    Returns {color: sources} for every color outside main_colors, regardless of
    whether the threshold is met — callers use the dict to surface "almost
    splashable" colors in the UI too. Only off-colors are reported.

    Sources:
      - Fetch lands (Terramorphic Expanse, Evolving Wilds, Prismatic Vista,
        Fabled Passage): 0.5 to every off-color (half-credit because they enter
        tapped and only fetch basics).
      - Lands matching the broader "search your library for a basic" pattern:
        also 0.5 to every off-color.
      - Dual/triome lands: 1.0 per off-color the land can produce, detected
        from type_line basic-types and {C} symbols in oracle_text.
    """
    main_set = {c.upper() for c in (main_colors or [])}
    off_colors = {c for c in ("W", "U", "B", "R", "G") if c not in main_set}
    fixing: dict[str, float] = {c: 0.0 for c in off_colors}
    if not off_colors or "type_line" not in pool_df.columns:
        return fixing

    lands = pool_df[pool_df["type_line"].fillna("").str.contains("Land", na=False)]
    seen_names: set[str] = set()  # avoid double-counting duplicate copies of the same land

    for _, land in lands.iterrows():
        name = str(land.get("name", ""))
        if name in seen_names:
            continue
        seen_names.add(name)

        oracle = str(land.get("oracle_text", "") or "")
        tl_lower = str(land.get("type_line", "") or "").lower()

        # Fetch lands — half-credit to all off-colors
        named_fetch = FIXING_LANDS.get(name)
        is_fetch = named_fetch is not None or bool(_FETCH_RE.search(oracle))
        if is_fetch:
            credit = named_fetch if named_fetch is not None else 0.5
            for c in off_colors:
                fixing[c] += credit
            continue

        # Skip basic lands themselves (they're in main colors by construction
        # and don't fix off-colors)
        if "basic" in tl_lower:
            continue

        # Dual/triome — produced colors from type_line + oracle text
        produced: set[str] = set()
        for land_type, color in _LAND_TYPE_COLORS.items():
            if land_type in tl_lower:
                produced.add(color)
        for color in ("W", "U", "B", "R", "G"):
            if "{" + color + "}" in oracle.upper():
                produced.add(color)

        # "Any color" lands (e.g. mana confluence-like effects) → all off-colors
        if "any color" in oracle.lower():
            for c in off_colors:
                fixing[c] += 1.0
            continue

        for c in produced & off_colors:
            fixing[c] += 1.0

    return fixing


def select_lands(
    main_colors: list[str],
    selected_nonlands: pd.DataFrame,
    pool_df: pd.DataFrame,
    num_lands: int = 17,
    splash_colors: list[str] | None = None,
) -> list[str]:
    """
    Select lands: use nonbasic fixing from pool first, fill remainder
    with basics proportional to pip counts.
    """
    basic_names = {"G": "Forest", "U": "Island", "R": "Mountain", "W": "Plains", "B": "Swamp"}
    if not main_colors:
        return ["Forest"] * 9 + ["Island"] * 8

    splash_set = {c.upper() for c in (splash_colors or [])}
    fixing_set = set(main_colors) | splash_set  # nonbasics that fix splash colors stay in

    selected_lands: list[str] = []
    if "type_line" in pool_df.columns:
        pool_lands = pool_df[pool_df["type_line"].str.contains("Land", na=False)].copy()
        pool_nonbasics = pool_lands[~pool_lands["type_line"].str.contains("Basic Land", na=False)]

        scored = []
        for _, land in pool_nonbasics.iterrows():
            s = _nonbasic_land_score(land, fixing_set)
            if s is not None:
                scored.append((s, land["name"]))
        scored.sort(key=lambda x: -x[0])
        selected_lands = [name for _, name in scored[: num_lands - 6]]

    # Reserve one basic per splash color so fetch lands have something to fetch
    # and the deck can actually cast its splashed cards.
    for sc in splash_set:
        bn = basic_names.get(sc)
        if bn and len(selected_lands) < num_lands:
            selected_lands.append(bn)

    # Fill remaining with basics proportional to pip counts
    remaining = num_lands - len(selected_lands)
    if remaining <= 0:
        return selected_lands[:num_lands]

    pip_counts = count_color_pips(selected_nonlands)
    main_pips = {c: pip_counts.get(c, 1) for c in main_colors}  # floor of 1 to avoid 0-division
    total_pips = sum(main_pips.values())

    # Cap per-color ratio for two-color decks to prevent extreme splits (11/5).
    # Real sealed decks almost never need fewer than 5 or more than 11 of a color
    # in a 16-basic build.  For 3+ color decks allow the raw pip ratio since
    # proportionality matters more there.
    raw_ratios = {c: main_pips[c] / total_pips for c in main_colors}
    if len(main_colors) == 2:
        MIN_RATIO, MAX_RATIO = 0.30, 0.70
        capped = {c: max(MIN_RATIO, min(MAX_RATIO, raw_ratios[c])) for c in main_colors}
        cap_sum = sum(capped.values())
        final_ratios = {c: capped[c] / cap_sum for c in main_colors}
    else:
        final_ratios = raw_ratios

    counts = {}
    for color in main_colors:
        counts[color] = round(remaining * final_ratios[color])

    # Correct rounding drift so total equals `remaining`
    drift = remaining - sum(counts.values())
    if drift != 0:
        counts[main_colors[0]] = max(0, counts[main_colors[0]] + drift)

    for color in main_colors:
        selected_lands.extend([basic_names[color]] * counts[color])

    # Belt-and-suspenders: pad if still short (edge case with no pips detected)
    while len(selected_lands) < num_lands:
        selected_lands.append(basic_names[main_colors[0]])
    return selected_lands[:num_lands]


# ---------------------------------------------------------------------------
# Optimal line detection
# ---------------------------------------------------------------------------

def detect_optimal_lines(deck_df: pd.DataFrame, engine: EngineTemplate) -> list[str]:
    """
    Generate 2-3 bullet points describing the deck's best play sequences.
    Uses role presence to identify engine loops.
    """
    lines: list[str] = []
    roles_col = "roles_hit"
    if roles_col not in deck_df.columns:
        return ["No role data available for line detection."]

    all_roles = set()
    for _, row in deck_df.iterrows():
        r = str(row.get(roles_col, ""))
        if r and r != "nan":
            all_roles.update(r.split(","))

    engine_role_names = {r.name for r in engine.roles}
    covered = all_roles & engine_role_names
    coverage_pct = len(covered) / max(len(engine_role_names), 1)

    if coverage_pct >= 0.8:
        lines.append(f"Full engine coverage ({len(covered)}/{len(engine_role_names)} roles) — "
                      f"the {engine.name} loop is online.")
    elif coverage_pct >= 0.5:
        missing = engine_role_names - covered
        lines.append(f"Partial engine ({len(covered)}/{len(engine_role_names)} roles). "
                      f"Missing: {', '.join(sorted(missing))}.")
    else:
        lines.append(f"Weak engine presence ({len(covered)}/{len(engine_role_names)} roles). "
                      "Consider a different archetype.")

    # Curve-based line
    low_drops = len(deck_df[deck_df["cmc"] <= 2]) if "cmc" in deck_df.columns else 0
    if low_drops >= 8:
        lines.append(f"Strong early game: {low_drops} cards at CMC ≤ 2 — pressure from turn 1-2.")
    elif low_drops <= 3:
        lines.append(f"Slow start: only {low_drops} cards at CMC ≤ 2 — lean on removal to survive.")

    # Bomb detection (S/A tier high-CMC cards)
    if "tier" in deck_df.columns and "cmc" in deck_df.columns:
        bombs = deck_df[(deck_df["tier"].isin(["S", "A"])) & (deck_df["cmc"] >= 4)]
        if not bombs.empty:
            bomb_names = bombs["name"].head(3).tolist()
            lines.append(f"Bombs: {', '.join(bomb_names)} — build to survive until these land.")

    return lines[:3]


def detect_risks(deck_df: pd.DataFrame, main_colors: list[str]) -> list[str]:
    """Flag potential problems with the build."""
    risks: list[str] = []

    if "cmc" in deck_df.columns:
        avg_cmc = deck_df["cmc"].mean()
        if avg_cmc > 3.5:
            risks.append(f"Average CMC is {avg_cmc:.1f} — deck is top-heavy. "
                         "Consider cutting a 5+ drop for a 2-drop.")
        high_end = len(deck_df[deck_df["cmc"] >= 5])
        if high_end >= 8:
            risks.append(f"{high_end} cards at CMC 5+ — risk of flooding out. "
                         "May need to mulligan aggressively.")

    if "type_line" in deck_df.columns:
        creatures = len(deck_df[deck_df["type_line"].str.contains("Creature", na=False)])
        if creatures < 12:
            risks.append(f"Only {creatures} creatures — vulnerable to early aggro. "
                         "Look for creature-token generators in sideboard.")
        if creatures > 18:
            risks.append(f"{creatures} creatures — light on removal/tricks. "
                         "Keep combat tricks to compensate.")

    if len(main_colors) >= 3:
        risks.append("3+ colors: mana consistency risk. Prioritize color fixing.")

    if not risks:
        risks.append("Build looks solid — no major structural risks detected.")

    return risks


# ---------------------------------------------------------------------------
# Removal detection
# ---------------------------------------------------------------------------
#
# Removal is a universal deck requirement that engine roles don't capture.
# A burn spell in Prismari Opus scores near zero on engine metrics even though
# it's one of the strongest cards in the pool.  Tag removal at parse time so
# the LP can enforce a minimum count via a soft penalty, independent of score.

_REMOVAL_PATTERNS = [
    r"(?:destroy|exile)\s+target\s+(?:creature|permanent|artifact|enchantment|planeswalker)",
    r"target\s+creature\s+gets?\s+-\d+/-\d+",               # shrink/kill
    r"deals?\s+\d+\s+damage\s+to\s+(?:target|any\s+target)",  # burn
    r"return\s+target\s+(?:creature|permanent|nonland)\s+to\s+(?:its|their)\s+owner",  # bounce
    r"(?:counter|exile)\s+target\s+spell",                    # counterspells
    r"fights?\s+target\s+creature",                           # fight-based removal
    r"(?:destroy|sacrifice)\s+(?:all|each)\s+(?:creature|nonland\s+permanent)",  # board wipes
]

_REMOVAL_RE = re.compile(
    "|".join(f"(?:{p})" for p in _REMOVAL_PATTERNS),
    re.IGNORECASE,
)


def _is_removal(oracle_text: str) -> bool:
    """Return True if the oracle text describes a removal spell."""
    if not isinstance(oracle_text, str):
        return False
    return bool(_REMOVAL_RE.search(oracle_text))


# ---------------------------------------------------------------------------
# Arena export
# ---------------------------------------------------------------------------

def build_arena_export(deck_df: pd.DataFrame, lands: list[str]) -> str:
    """Build Arena-importable decklist string."""
    lines: list[str] = []

    # Non-lands grouped by type
    if "type_line" in deck_df.columns:
        creatures = deck_df[deck_df["type_line"].str.contains("Creature", na=False)]
        others = deck_df[~deck_df["type_line"].str.contains("Creature", na=False)]
    else:
        creatures = deck_df
        others = pd.DataFrame()

    for _, row in creatures.sort_values("name").iterrows():
        qty = int(row.get("qty", 1))
        lines.append(f"{qty} {row['name']}")

    if not creatures.empty and not others.empty:
        lines.append("")

    for _, row in others.sort_values("name").iterrows():
        qty = int(row.get("qty", 1))
        lines.append(f"{qty} {row['name']}")

    # Lands
    if lines and lands:
        lines.append("")
    land_counts = Counter(lands)
    for land_name, count in sorted(land_counts.items()):
        lines.append(f"{count} {land_name}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Exclusion-reasoning classifier
# ---------------------------------------------------------------------------

# Score threshold for "notable" exclusions (anything tier B or better, roughly).
# Cards below this floor don't get explained unless they're rare+ rarity.
NOTABLE_SCORE_FLOOR = 0.30
NOTABLE_RARITIES = {"uncommon", "rare", "mythic"}


def classify_exclusions(
    card_info: pd.DataFrame,
    selected_names: set[str],
    main_colors: list[str],
    cmc_bucket_fill: dict[int, int],
    cmc_bucket_cap: dict[int, int],
    high_cmc_used: int,
    high_cmc_cap: int,
    engine_role_names: frozenset[str] = frozenset(),
) -> pd.DataFrame:
    """
    For each pool card NOT in the final deck, decide if it's "notable" (worth
    explaining) and generate a one-line reason.

    Notable = same-color-adjacent OR rare/mythic/uncommon OR score >= floor.

    Reasons (priority order):
      1. "Off-color — needs [X] source, deck is [Y]/[Z]"
      2. "Curve-capped — 5+ CMC slots full (N/M used)"
      3. "Low engine synergy — no matched roles, value card in synergy build"
      4. "Displaced — outranked at CMC N by [selected alternatives]"

    Priority tiers (lower = shown first):
      1 = on-color + fills an engine role (any rarity)
      2 = on-color + rare/mythic (no engine role)
      3 = off-color + rare/mythic
      4 = everything else
    """
    ms = set(main_colors)
    rows = []

    for _, card in card_info.iterrows():
        name = card["name"]
        if name in selected_names:
            continue

        score = float(card.get("score", 0) or 0)
        rarity = str(card.get("rarity", "")).lower()
        ci_str = str(card.get("color_identity", "") or "")
        cmc = int(float(card.get("cmc", 0) or 0))

        # Notability filter — same-color, rarity, or decent score
        card_colors = {c.strip() for c in ci_str.split(",") if c.strip() and c.strip() != "C"}
        shares_color = bool(card_colors & ms) or not card_colors
        rarity_notable = rarity in NOTABLE_RARITIES
        score_notable = score >= NOTABLE_SCORE_FLOOR

        if not (rarity_notable or score_notable or (shares_color and score > 0)):
            continue

        # Check engine role overlap (roles_hit column populated by classifier)
        card_roles_str = str(card.get("roles_hit", "") or card.get("roles", "") or "")
        card_roles = {r.strip() for r in card_roles_str.split(",") if r.strip()}
        has_engine_role = bool(card_roles & engine_role_names) if engine_role_names else False
        matched_roles = card_roles & engine_role_names if engine_role_names else set()

        # Determine reason (priority order)
        is_on_color = bool(card.get("on_color", True))
        if not is_on_color:
            off_colors = sorted(card_colors - ms)
            deck_colors = "/".join(sorted(ms)) if ms else "colorless"
            reason = f"Off-color — needs {'/'.join(off_colors)} source, deck is {deck_colors}"
        elif cmc >= 5 and high_cmc_used >= high_cmc_cap:
            reason = f"Curve-capped — 5+ CMC slots full ({high_cmc_used}/{high_cmc_cap} used)"
        elif score == 0:
            reason = "No engine signal — zero synergy score, filler tier"
        else:
            reason = f"Displaced — outranked by higher-synergy picks at CMC {cmc}"

        if has_engine_role and is_on_color:
            role_label = ", ".join(sorted(matched_roles)[:2])  # cap at 2 roles for readability
            reason += f" (fills {role_label} role)"

        # Priority tiers (lower = shown first):
        # 1 = on-color + engine role  2 = on-color rare/mythic  3 = off-color rare/mythic  4 = rest
        if is_on_color and has_engine_role:
            priority = 1
        elif is_on_color and rarity in ("rare", "mythic"):
            priority = 2
        elif not is_on_color and rarity in ("rare", "mythic"):
            priority = 3
        else:
            priority = 4

        rows.append({
            "name": name,
            "score": round(score, 2),
            "cmc": cmc,
            "rarity": rarity or "common",
            "color_identity": ci_str or "C",
            "priority": priority,
            "reason": reason,
        })

    if not rows:
        return pd.DataFrame(columns=["name", "score", "cmc", "rarity", "color_identity", "priority", "reason"])

    df = pd.DataFrame(rows)
    df = df.sort_values(["priority", "score", "name"], ascending=[True, False, True]).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# Main optimizer
# ---------------------------------------------------------------------------

def optimize_sealed_pool(
    pool_df: pd.DataFrame,
    engine_name: str = "auto",
    num_nonlands: int = 23,
    num_lands: int = 17,
    curve_style: float = 0.5,
    synergy_weight: float = 0.6,
    consistency_weight: float = 0.4,
    min_creatures: int = 13,
    modifiers: ModifierSet | None = None,
    role_coverage_target: int = 2,
    role_coverage_weight: float = 1.5,
    role_tier_weight: float = 0.5,
    graph_override: nx.Graph | None = None,
    removal_target: int = 3,
    removal_weight: float = 4.0,
    set_tag: str | None = None,
) -> SealedResult:
    """
    Run the PuLP optimizer on a sealed pool.

    Args:
        pool_df:            DataFrame with sweep-CSV columns (name, score, tier, etc.)
        engine_name:        Which engine template to use for synergy bonuses.
                            Pass "auto" (default) to auto-detect the best archetype.
                            When set_tag is provided, LP runs exhaustively on every
                            engine for that set and returns the highest-scoring result.
                            Without set_tag, a heuristic pre-screens to top 3 first.
        num_nonlands:       Non-land slots (default 23)
        num_lands:          Land slots (default 17)
        curve_style:        0.0 = aggressive, 1.0 = safe (affects curve penalties)
        synergy_weight:     Weight on synergy score in objective (0-1)
        consistency_weight: Weight on curve/color consistency (0-1)
        min_creatures:      Minimum creature count (hard constraint)
        role_coverage_target: Target card count per engine role. Falling short
                              triggers a soft penalty (see role_coverage_weight).
                              Default 2 — forces the deck to have at least two
                              cards hitting each engine role when the pool allows.
        role_coverage_weight: Penalty per unit of role-coverage shortfall.
                              Default 1.5 — calibrated so a fully uncovered role
                              (shortfall=target=2) costs ~3 objective points,
                              equivalent to omitting a B-tier card.
        role_tier_weight:     Reward scalar for each role-coverage tier reached.
                              Tier k earns role_tier_weight * TIER_WEIGHTS[k-1].
                              Defaults: 0.5 × [1.0, 0.5, 0.25] = [0.5, 0.25, 0.125]
                              cumulative per role. Works with role_coverage_weight
                              to produce a smooth penalty-to-reward curve (0→3 copies).

    Returns:
        SealedResult with optimized deck, stats, and export data.
    """
    set_engines = (engines_for_set(set_tag) or ALL_ENGINES) if set_tag else ALL_ENGINES

    # ---- Auto-detect: LP all set-tagged engines (or heuristic top-3 fallback) ----
    if engine_name == "auto":
        # When set_tag is known, auto_detect_engine skips the heuristic and
        # returns every engine for that set — LP determines the winner exactly.
        # Without set_tag, it falls back to heuristic top-3 pre-screening.
        candidates = auto_detect_engine(pool_df, set_tag=set_tag)
        # Build merged synergy graph once. Each recursive LP run reuses it via
        # graph_override, paying the merge cost exactly once.
        merged_graph = _load_merged_graph([name for name, _ in candidates])
        best_result: SealedResult | None = None
        best_score = -1.0
        for cand_name, _ in candidates:
            try:
                result = optimize_sealed_pool(
                    pool_df,
                    engine_name=cand_name,
                    num_nonlands=num_nonlands,
                    num_lands=num_lands,
                    curve_style=curve_style,
                    synergy_weight=synergy_weight,
                    consistency_weight=consistency_weight,
                    min_creatures=min_creatures,
                    modifiers=modifiers,
                    role_coverage_target=role_coverage_target,
                    role_coverage_weight=role_coverage_weight,
                    role_tier_weight=role_tier_weight,
                    graph_override=merged_graph,
                )
                deck_score = float(result.nonland_df["score"].sum()) if not result.nonland_df.empty else 0.0
                if best_result is None or deck_score > best_score:
                    best_result = result
                    best_score = deck_score
            except Exception:
                continue
        if best_result is not None:
            if set_tag:
                # Exhaustive LP over all set engines — best result is definitively
                # correct; heuristic fitness is irrelevant, no low-fit warning needed.
                best_result.fitness_score = best_score
                best_result.low_fit_warning = False
            else:
                # Heuristic path: fitness is the heuristic score of the top candidate.
                top_fitness = candidates[0][1] if candidates else 0.0
                best_result.fitness_score = top_fitness
                best_result.low_fit_warning = top_fitness < LOW_FIT_WARNING_THRESHOLD
            return best_result
        # All candidates failed — fall through to first engine as safety net
        engine_name = list(set_engines.keys())[0]

    engine = set_engines.get(engine_name) or ALL_ENGINES.get(engine_name)
    if engine is None:
        engine = list(set_engines.values())[0]
        engine_name = engine.name

    # Normalize modifiers — stubbed fields are ignored, wired fields take effect
    mods = modifiers or ModifierSet()

    # ---- Enrich with mana_cost if missing (sweep CSVs omit it) ----
    pool_df = enrich_mana_cost(pool_df)
    # ---- Raise scores for premium keywords the engine model undervalues ----
    pool_df = apply_keyword_power_floor(pool_df)

    # ---- Patch prepare/adventure cards from stale sweep CSVs ----
    # These layouts have oracle_text: None at the top level; text lives in
    # card_faces. Old sweep CSVs recorded empty oracle_text and score=0.
    # Backfill from oracle_cards.json and re-score so the LP evaluates them
    # fairly instead of silently cutting them as noise.
    pool_df = _patch_multiface_cards(pool_df, engine)

    # ---- Backfill missing type_line from oracle_cards.json ----
    # Dual lands (e.g. Deathcap Glade) with an empty type_line in a stale sweep
    # CSV would pass the land filter and be treated as a nonland spell, causing
    # them to appear in the decklist display instead of the Lands row.
    global _TYPE_LINE_MAP
    if "type_line" in pool_df.columns:
        missing_tl = pool_df["type_line"].fillna("").str.strip() == ""
        if missing_tl.any():
            if not _TYPE_LINE_MAP:
                _TYPE_LINE_MAP = _load_type_line_map()
            if _TYPE_LINE_MAP:
                pool_df = pool_df.copy()
                for idx in pool_df.index[missing_tl]:
                    name = str(pool_df.at[idx, "name"])
                    tl = _TYPE_LINE_MAP.get(name, "")
                    if tl:
                        pool_df.at[idx, "type_line"] = tl

    # ---- Pre-filter: budget_per_card ----
    if mods.budget_per_card is not None and "price_usd" in pool_df.columns:
        price_series = pd.to_numeric(pool_df["price_usd"], errors="coerce").fillna(0)
        # Keep basic lands + cards under the per-card ceiling
        is_basic = pool_df["type_line"].fillna("").str.contains("Basic Land", na=False) \
            if "type_line" in pool_df.columns else False
        pool_df = pool_df[is_basic | (price_series <= mods.budget_per_card)].copy()

    # ---- Separate lands from non-lands ----
    if "type_line" not in pool_df.columns:
        pool_df["type_line"] = ""
    # fillna("") so NaN type_line doesn't silently pass Land filters (na=False returns False for NaN)
    pool_df["type_line"] = pool_df["type_line"].fillna("")
    nonland_pool = pool_df[~pool_df["type_line"].str.contains("Basic Land", na=False)].copy()
    nonland_pool = nonland_pool[~((nonland_pool["type_line"].str.contains("Land", na=False)) &
                                   (~nonland_pool["type_line"].str.contains("Creature", na=False)))].copy()

    # Ensure numeric columns
    for col in ["score", "price_usd", "cmc"]:
        if col in nonland_pool.columns:
            nonland_pool[col] = pd.to_numeric(nonland_pool[col], errors="coerce").fillna(0)

    # Detect main colors — precedence: user modifier → engine preferred → heuristic.
    # engine.preferred_colors is the authoritative source for set-specific archetypes
    # (e.g. SOS Lorehold = R/W).  Without this, a contaminated or thin pool can
    # skew the heuristic toward the wrong pair — producing Mountains where Plains
    # were expected, or Swamps in a W/R deck.
    if mods.colors:
        main_colors = [c.upper() for c in mods.colors if c]
    elif engine.preferred_colors:
        main_colors = [c.upper() for c in engine.preferred_colors]
    else:
        main_colors = detect_main_colors(nonland_pool)

    # ---- Deduplicate: group by name, track available copies ----
    card_groups = nonland_pool.groupby("name", as_index=False).agg({
        "score": "first",
        "tier": "first",
        "price_usd": "first",
        "cmc": "first",
        "type_line": "first",
        "color_identity": "first",
        "name": "size",  # count copies
    })
    # Fix: groupby renames 'name' to count, need to handle this
    # Redo properly
    copy_counts = nonland_pool.groupby("name").size().reset_index(name="copies")
    card_info = nonland_pool.drop_duplicates(subset="name").copy()
    card_info = card_info.merge(copy_counts, on="name", how="left")
    card_info["copies"] = card_info["copies"].fillna(1).astype(int)

    # ---- Removal tagging ----
    # Tag cards that answer threats via oracle text regex.  The tag is engine-
    # agnostic: a burn spell is removal whether the engine cares about it or not.
    if "oracle_text" in card_info.columns:
        card_info["is_removal"] = card_info["oracle_text"].apply(
            lambda t: _is_removal(str(t)) if pd.notna(t) else False
        )
    else:
        card_info["is_removal"] = False

    # ---- Color filtering: per-pip castability (hybrid-aware) ----
    # A colored mana pip is satisfiable if at least one of its options is in
    # main_colors. Hybrid pips like {R/W} are satisfied by either R OR W, so a
    # card costing {1}{R/W}{R/W} is fully castable in a U/W deck via W.
    # Phyrexian ({W/P}) is always castable (pay 2 life), so we treat it as any-color.
    _color_symbols = {"W", "U", "B", "R", "G"}
    main_set = set(main_colors) if main_colors else set()

    def _ability_pips(oracle_text: str) -> list[list[str]]:
        """Extract colored pip options from activated/triggered ability costs in
        oracle text. Returns a list of pip-options (each pip is a list of the
        colors that can satisfy it — >1 entry means hybrid).

        Heuristic:
          - Strip parenthetical reminder text (often contains non-cost symbols).
          - Skip symbols that appear as "Add {X}" (produced mana, not a cost).
          - Everything else counts as a potential color requirement.
        This over-flags rarely and under-flags rarely; the penalty is soft so
        borderline cases still get picked if their score is high enough.
        """
        if not oracle_text or not isinstance(oracle_text, str):
            return []
        text = re.sub(r"\([^)]*\)", "", oracle_text)  # drop reminder text
        pips: list[list[str]] = []
        for m in re.finditer(r"\{([^}]+)\}", text):
            sym = m.group(1)
            # Is this an "Add {X}" (produced mana)? Check ~6 chars before.
            preceding = text[max(0, m.start() - 6):m.start()].lower()
            if "add " in preceding or "add\n" in preceding:
                continue
            parts = [p.strip() for p in sym.split("/")]
            colored = [p for p in parts if p in _color_symbols]
            if not colored:
                continue
            if "P" in parts:  # phyrexian always payable
                continue
            pips.append(colored)
        return pips

    def _castability(row) -> tuple[bool, float]:
        """Return (is_on_color, color_fit).

        Cast-cost pips determine on_color (hard constraint). Ability-cost pips
        in oracle text apply a soft color_fit penalty when they can't be paid
        with main_colors — the card is still castable, but its ability is dead,
        so scoring should disfavor it.
        """
        ci_str = row.get("color_identity", "")
        mana_cost = str(row.get("mana_cost", "") or "")
        oracle_text = row.get("oracle_text", "") or ""

        # Colorless / no identity — always fits
        if pd.isna(ci_str) or ci_str == "C" or not str(ci_str).strip():
            return True, 1.0
        if not main_set:
            return True, 1.0

        # ---- Cast cost check (hard) ----
        cast_on_color = True
        cast_fit = 1.0
        if mana_cost and mana_cost != "nan":
            pips_total = 0
            pips_satisfied = 0
            for sym in re.findall(r"\{([^}]+)\}", mana_cost):
                parts = [p.strip() for p in sym.split("/")]
                colored = [p for p in parts if p in _color_symbols]
                if not colored:
                    continue
                if "P" in parts:
                    pips_total += 1
                    pips_satisfied += 1
                    continue
                pips_total += 1
                if any(p in main_set for p in colored):
                    pips_satisfied += 1
                else:
                    cast_on_color = False
            if pips_total > 0 and not cast_on_color:
                overlap = pips_satisfied / pips_total
                cast_fit = 0.3 + 0.7 * overlap
        else:
            # No mana cost — fall back to identity subset check (e.g. lands)
            card_colors = {c.strip() for c in str(ci_str).split(",") if c.strip()}
            if not card_colors.issubset(main_set):
                cast_on_color = False
                overlap = len(card_colors & main_set) / len(card_colors) if card_colors else 0
                cast_fit = 0.3 + 0.7 * overlap

        # ---- Ability cost check (soft penalty) ----
        ability_fit = 1.0
        if cast_on_color:
            ability_pips = _ability_pips(oracle_text)
            if ability_pips:
                satisfied = sum(1 for opts in ability_pips if any(p in main_set for p in opts))
                total = len(ability_pips)
                if satisfied < total:
                    # Each unpayable pip reduces fit. Floor at 0.4 so a card with
                    # only an ability-color mismatch isn't as penalized as one
                    # with an unpayable cast cost.
                    ratio = satisfied / total
                    ability_fit = 0.4 + 0.6 * ratio

        return cast_on_color, min(cast_fit, ability_fit)

    _cast = card_info.apply(_castability, axis=1)
    card_info["on_color"] = _cast.apply(lambda t: t[0])
    card_info["color_fit"] = _cast.apply(lambda t: t[1])

    # ---- Feasibility pre-check: relax color constraint if pool is too thin ----
    # Hard color filter can starve the LP when a set filter produces a narrow pool.
    # If we can't hit 23 on-color cards OR min_creatures on-color creatures, fall
    # back to soft color fit (off-color cards take a penalty via color_fit but can
    # still be picked). Downstream the user sees them with a risk warning.
    on_color_copies = int(card_info.loc[card_info["on_color"], "copies"].sum())
    creature_mask = card_info["type_line"].str.contains("Creature", na=False)
    on_color_creatures = int(card_info.loc[card_info["on_color"] & creature_mask, "copies"].sum())
    relaxed_color = False
    if on_color_copies < num_nonlands or on_color_creatures < min_creatures:
        # Pool too thin for a strict on-color filter — relax to allow splash
        # candidates.  We reuse the color_fit already computed by _castability
        # (which checks actual mana-cost pips, not just color_identity) so the
        # criterion is consistent and pip-accurate.
        #
        # Threshold: color_fit >= 0.5 → at least half the card's colored pips are
        # payable by main_colors.  This lets legitimate splashes through while
        # hard-blocking pure off-color cards (color_fit = 0.3 when zero pips match).
        # The original identity-overlap check ("any color in common") was too broad
        # and let Dimir cards into B/G builds via the shared-B overlap.
        if main_set:
            card_info["on_color"] = card_info["color_fit"] >= 0.5
        else:
            card_info["on_color"] = True  # no color data at all — allow everything
        relaxed_color = True

    # ---- Splash eligibility (off-color cards backed by pool fixing) ----
    # When mods.allow_splash is on, off-color cards scoring at or above the
    # threshold become eligible if every off-color in their identity has at
    # least 0.5 reliable fixing sources in the pool. The LP further caps the
    # total splash card count via mods.max_splash_cards. See detect_fixing()
    # for what counts as a source.
    fixing_by_color: dict[str, float] = {}
    if mods.allow_splash and main_set:
        fixing_by_color = detect_fixing(pool_df, list(main_set))

    def _splash_eligibility(row) -> tuple[bool, tuple[str, ...]]:
        if not mods.allow_splash or not main_set:
            return False, ()
        if bool(row.get("on_color", False)):
            return False, ()
        score_val = float(row.get("score", 0) or 0)
        if score_val < mods.splash_threshold:
            return False, ()

        ci_str = str(row.get("color_identity", "") or "")
        card_colors = {
            c.strip() for c in ci_str.split(",")
            if c.strip() and c.strip() in _color_symbols
        }
        off_used = card_colors - main_set
        if not off_used:
            return False, ()

        # Every off-color must have at least minimal fixing
        for c in off_used:
            if fixing_by_color.get(c, 0.0) < 0.5:
                return False, ()

        # Reject double off-color pips of the same color (e.g. {W}{W})
        mana_cost = str(row.get("mana_cost", "") or "")
        if mana_cost and mana_cost != "nan":
            off_pip_counts: dict[str, int] = {c: 0 for c in off_used}
            for sym in re.findall(r"\{([^}]+)\}", mana_cost):
                parts = [p.strip() for p in sym.split("/")]
                colored = [p for p in parts if p in _color_symbols]
                if not colored or "P" in parts:
                    continue
                # Hybrid pip with a main-color option is payable on-color, skip
                if any(p in main_set for p in colored):
                    continue
                for c in colored:
                    if c in off_pip_counts:
                        off_pip_counts[c] += 1
            if any(v >= 2 for v in off_pip_counts.values()):
                return False, ()

        return True, tuple(sorted(off_used))

    _splash_eval = card_info.apply(_splash_eligibility, axis=1)
    card_info["splash_eligible"] = _splash_eval.apply(lambda t: t[0])
    card_info["splash_off_colors"] = _splash_eval.apply(lambda t: list(t[1]))

    # ---- Load synergy graph for pairwise bonuses ----
    # Three paths, in priority order:
    #   1. graph_override passed in (auto frame already merged top-3)
    #   2. Explicit-engine mode — run auto-detect here to get runner-ups and
    #      merge their graphs, so cross-engine synergy benefits explicit mode
    #      too (important for A/B testing and debugging workflows).
    #   3. Fallback: single-engine graph load (if auto-detect fails or merge
    #      returns nothing).
    G: nx.Graph | None = None
    if graph_override is not None:
        G = graph_override
    else:
        try:
            runner_ups = auto_detect_engine(pool_df, top_n=3, candidate_engines=list(set_engines.keys()))
            engine_list = [engine_name] + [n for n, _ in runner_ups if n != engine_name]
            G = _load_merged_graph(engine_list[:3])
        except Exception:
            G = None
        if G is None:
            gpath = graph_path_for(engine)
            if gpath.exists():
                G = load_graph(gpath)

    pairwise = compute_pairwise_synergy(card_info, G, engine)

    # ---- Layer 1: Filter same-role redundancy from pair bonuses (#1 fix) ----
    # Without this, N copies of the same-role effect (e.g. 5 token doublers)
    # generate C(N,2) mutual pair bonuses, which rewards hoarding redundant
    # pieces. Real sealed deck-building treats the 4th and 5th copies as dead
    # draws, not synergy multipliers.
    #
    # Strategy: strict role-set equality (ra == rb). Two cards that share *some*
    # roles but each bring something unique (ra ≠ rb) keep their cross-role pair
    # bonus — that's where real synergy lives. Start strict; only loosen to
    # subset-inclusion if post-validation shows residual explosion.
    #
    # Cards with empty roles_hit bypass the filter (no role info → can't call
    # them redundant; better to leave the bonus intact than delete signal).
    if "roles_hit" in card_info.columns:
        def _roles_of(name: str) -> frozenset[str]:
            hits = card_info.loc[card_info["name"] == name, "roles_hit"]
            if hits.empty:
                return frozenset()
            raw = str(hits.iloc[0] or "")
            return frozenset(r.strip() for r in raw.split(",") if r.strip())

        filtered_pairwise: dict[tuple[str, str], float] = {}
        for (name_a, name_b), w in pairwise.items():
            ra, rb = _roles_of(name_a), _roles_of(name_b)
            if ra and rb and ra == rb:
                continue  # identical role sets — drop the pair bonus
            filtered_pairwise[(name_a, name_b)] = w
        pairwise = filtered_pairwise

    # ---- Build LP ----
    prob = pulp.LpProblem("SealedOptimizer", pulp.LpMaximize)

    cards = card_info["name"].tolist()
    card_idx = {name: i for i, name in enumerate(cards)}

    # Decision variables: x[i] = number of copies of card i to include
    # Off-color cards have upBound forced to 0 (hard color constraint), unless
    # they're splash-eligible — those keep their pool copies and are bounded
    # globally by max_splash_cards below.
    x = {}
    for i, name in enumerate(cards):
        row = card_info.iloc[i]
        max_copies = int(row["copies"])
        if not bool(row["on_color"]) and not bool(row.get("splash_eligible", False)):
            max_copies = 0  # cannot cast without off-color mana source
        x[i] = pulp.LpVariable(f"x_{i}", lowBound=0, upBound=max_copies, cat="Integer")

    # ---- Pre-compute role membership (shared by card_values, role slacks, tier vars) ----
    # One scan of card_info here avoids three separate scans later.
    engine_role_names: set[str] = {r.name for r in engine.roles}
    # role_indices[role_name] = indices into `cards` list whose roles_hit contains that role
    role_indices: dict[str, list[int]] = {}
    if "roles_hit" in card_info.columns:
        for role_name in engine_role_names:
            members: list[int] = []
            for i in range(len(cards)):
                roles_str = str(card_info.iloc[i].get("roles_hit", "") or "")
                if not roles_str or roles_str == "nan":
                    continue
                if role_name in {r.strip() for r in roles_str.split(",") if r.strip()}:
                    members.append(i)
            if members:
                role_indices[role_name] = members

    # Pair variables: y[i,j] = 1 iff both card i and card j are in the deck
    # (at least one copy each). Because x[i] is integer (0..max_copies), not
    # binary, we introduce indicator b[i] = 1 iff x[i] >= 1, then express
    # y[i,j] = AND(b[i], b[j]) via the standard linearization:
    #     y <= b[i]
    #     y <= b[j]
    #     y >= b[i] + b[j] - 1     (tight bound — forces y=1 when both present)
    # The tight bound is required for correctness once the objective carries
    # any negative coefficients (anti-synergy, role-coverage slack penalties).
    # Without it the LP would be free to set y=0 even when both cards are in
    # the deck, silently zeroing out the pair bonus.
    #
    # We only create b[i] for cards that actually appear in some pair; cards
    # with no graph edges don't need an indicator.
    cards_in_pairs: set[int] = set()
    for (name_a, name_b) in pairwise.keys():
        if name_a in card_idx and name_b in card_idx:
            cards_in_pairs.add(card_idx[name_a])
            cards_in_pairs.add(card_idx[name_b])

    b: dict[int, pulp.LpVariable] = {}
    for i in cards_in_pairs:
        max_copies = int(card_info.iloc[i]["copies"])
        if (not bool(card_info.iloc[i]["on_color"])
                and not bool(card_info.iloc[i].get("splash_eligible", False))):
            max_copies = 0  # off-color → x=0 already forced; b must be 0 too
        b[i] = pulp.LpVariable(f"b_{i}", cat="Binary")
        # Link b[i] to x[i]:
        #   x[i] <= max_copies * b[i]  → if b=0 then x=0
        #   x[i] >= b[i]               → if b=1 then x>=1 (x is integer)
        prob += x[i] <= max_copies * b[i]
        prob += x[i] >= b[i]

    pair_vars = {}
    for (name_a, name_b), w in pairwise.items():
        if name_a in card_idx and name_b in card_idx:
            i_a, i_b = card_idx[name_a], card_idx[name_b]
            key = (i_a, i_b)
            y = pulp.LpVariable(f"y_{i_a}_{i_b}", cat="Binary")
            pair_vars[key] = (y, w)
            prob += y <= b[i_a]
            prob += y <= b[i_b]
            prob += y >= b[i_a] + b[i_b] - 1   # tight bound (#3)

    # ---- Objective ----
    # Component 1: Individual card value (score * curve_bonus * color_fit)
    card_values = []
    for i, name in enumerate(cards):
        row = card_info.iloc[i]
        base_score = float(row["score"])
        cmc_val = float(row["cmc"])
        c_fit = float(row["color_fit"])
        c_bonus = curve_penalty(cmc_val, curve_style)

        # Engine role bonus: extra weight if card fills engine roles
        # engine_role_names pre-computed above the LP block.
        engine_bonus = 1.0
        if "roles_hit" in row.index:
            roles = str(row.get("roles_hit", ""))
            if roles and roles != "nan":
                matched = {r.strip() for r in roles.split(",") if r.strip()} & engine_role_names
                engine_bonus = 1.0 + 0.15 * len(matched)

        value = base_score * c_bonus * c_fit * engine_bonus

        # Removal floor: prevent interaction spells from scoring near zero when
        # the engine assigns them no role.  2.5 ≈ solid B-tier with curve bonus
        # (~3.25 at CMC 2-3) — competitive enough to land without fighting the
        # objective.  The slack constraint below enforces the count guarantee on
        # top of this, so removal actually makes the cut every time.
        if bool(card_info.iloc[i].get("is_removal", False)):
            removal_floor = 2.5 * c_bonus * c_fit
            value = max(value, removal_floor)

        # Bomb protection: a rare/mythic scoring A-tier (≥2.5) or better
        # shouldn't get squeezed out by volume of medium-synergy filler.
        # The 1.25× multiplier raises an A-tier rare from ~3.25 to ~4.1,
        # which costs the LP more than 2 average filler cards to displace.
        rarity_str = str(card_info.iloc[i].get("rarity", "")).lower()
        if rarity_str in {"rare", "mythic"} and base_score >= 2.5:
            value *= 1.25

        card_values.append(value)

    # Weighted objective
    obj = pulp.lpSum(
        consistency_weight * card_values[i] * x[i]
        for i in range(len(cards))
    )

    # Component 2: Pairwise synergy bonuses
    obj += pulp.lpSum(
        synergy_weight * w * y
        for (i_a, i_b), (y, w) in pair_vars.items()
    )

    # Component 3: Role-coverage slack penalty (#5)
    # For each engine role with pool presence, continuous slack s_r >= 0 where
    # s_r >= target - sum(x_i for role members). Penalizing s_r in the objective
    # pushes the LP to cover every role with at least `role_coverage_target` cards.
    # Roles absent from the pool are skipped (slack would be a constant — no effect).
    #
    # This is the negative objective term that makes the tight y-bound (#3) load-
    # bearing: without it the LP could set y=0 on present pairs to avoid paying the
    # slack, silently over-reporting the optimum.
    #
    # role_indices pre-computed above the LP block; no re-scan needed here.
    role_slacks: dict[str, pulp.LpVariable] = {}
    for role_name, members in role_indices.items():
        s_r = pulp.LpVariable(f"slack_{role_name}", lowBound=0, cat="Continuous")
        role_slacks[role_name] = s_r
        # s_r + Σ x_i >= target  ↔  s_r >= target - covered
        prob += s_r + pulp.lpSum(x[i] for i in members) >= role_coverage_target

    if role_slacks:
        obj -= pulp.lpSum(role_coverage_weight * s for s in role_slacks.values())

    # Component 4: Role-coverage tier bonuses with diminishing returns (#1 Layer 2)
    # Explicitly models that the 1st copy of a role is worth more than the 2nd,
    # which is worth more than the 3rd. This replaces the indirect reward that
    # used to come from pair bonuses between same-role cards (now filtered by
    # Layer 1) with a direct, correctly-shaped incentive curve.
    #
    # For each role with pool presence, binary z_{role}_{k} = 1 when the deck
    # contains at least k cards with that role. Monotonicity (z_k <= z_{k-1})
    # and coverage (sum(x) >= k * z_k) constraints keep the model honest.
    # Because all tier weights are positive and we're maximizing, the LP
    # naturally sets z_k=1 whenever feasible — no tight-bound needed here.
    #
    # TIER_WEIGHTS: reward for *each additional* tier reached (not cumulative).
    # Total reward for k tiers = role_tier_weight * sum(TIER_WEIGHTS[0..k-1]).
    TIER_WEIGHTS = [1.0, 0.5, 0.25]   # diminishing by ~50% each step; tune if needed
    TIER_TARGET = 3                    # max tiers per role; beyond this, no further reward

    role_tier_vars: dict[tuple[str, int], pulp.LpVariable] = {}
    for role_name, members in role_indices.items():
        prev_z = None
        for k in range(1, TIER_TARGET + 1):
            z = pulp.LpVariable(f"z_{role_name}_{k}", cat="Binary")
            role_tier_vars[(role_name, k)] = z
            # Monotonicity: can only reach tier k if tier k-1 was reached
            if prev_z is not None:
                prob += z <= prev_z
            # Coverage: tier k requires at least k copies of this role in deck
            # If z=1 → sum(x for members) >= k. If z=0 → constraint is slack.
            prob += pulp.lpSum(x[i] for i in members) >= k * z
            prev_z = z

    if role_tier_vars:
        obj += pulp.lpSum(
            role_tier_weight * TIER_WEIGHTS[k - 1] * z
            for (role_name, k), z in role_tier_vars.items()
        )

    # Component 5: Removal floor (soft constraint via slack penalty)
    # Sealed decks need interaction regardless of archetype.  If the pool has
    # good removal the LP includes it to avoid this penalty; if the only removal
    # is overcosted junk the LP eats the penalty and takes synergy pieces instead.
    # Same slack-penalty pattern as role-coverage (#5).
    removal_indices = [i for i in range(len(cards))
                       if bool(card_info.iloc[i].get("is_removal", False))]
    removal_slack: pulp.LpVariable | None = None
    if removal_indices:
        removal_slack = pulp.LpVariable("removal_slack", lowBound=0, cat="Continuous")
        prob += removal_slack >= removal_target - pulp.lpSum(x[i] for i in removal_indices)
        obj -= removal_weight * removal_slack

    prob += obj

    # ---- Constraints ----

    # Exactly num_nonlands cards
    prob += pulp.lpSum(x[i] for i in range(len(cards))) == num_nonlands

    # Minimum creatures
    if "type_line" in card_info.columns:
        creature_mask = card_info["type_line"].str.contains("Creature", na=False)
        creature_indices = [i for i, is_c in enumerate(creature_mask) if is_c]
        if creature_indices:
            prob += pulp.lpSum(x[i] for i in creature_indices) >= min_creatures

    # Curve constraints (soft — via penalty in objective already, but add guard rails)
    # At least 6 cards at CMC <= 3
    low_cmc = [i for i, name in enumerate(cards) if float(card_info.iloc[i]["cmc"]) <= 3]
    if low_cmc:
        prob += pulp.lpSum(x[i] for i in low_cmc) >= 6

    # At most 8 cards at CMC >= 5
    high_cmc = [i for i, name in enumerate(cards) if float(card_info.iloc[i]["cmc"]) >= 5]
    if high_cmc:
        prob += pulp.lpSum(x[i] for i in high_cmc) <= 8

    # ---- Modifier constraints ----

    # Splash cap: limit total copies of off-color splash-eligible cards
    if mods.allow_splash:
        splash_indices = [
            i for i in range(len(cards))
            if bool(card_info.iloc[i].get("splash_eligible", False))
        ]
        if splash_indices:
            prob += pulp.lpSum(x[i] for i in splash_indices) <= mods.max_splash_cards

    # Must-include anchor cards: force at least 1 copy
    for must_name in mods.must_include:
        if must_name in card_idx:
            prob += x[card_idx[must_name]] >= 1

    # Budget total: sum(price * qty) <= budget
    if mods.budget_total is not None and "price_usd" in card_info.columns:
        prob += pulp.lpSum(
            float(card_info.iloc[i].get("price_usd", 0) or 0) * x[i]
            for i in range(len(cards))
        ) <= mods.budget_total

    # NOTE: gameplan and format modifiers are accepted but not yet implemented.
    # Future work:
    #   - gameplan: adjust CURVE_TARGETS, min_creatures, num_lands per archetype
    #   - format: pre-filter pool_df by legality before LP runs

    # ---- Solve ----
    # Solver selection: prefer HiGHS (pure-Python library, no subprocess) over
    # CBC (subprocess). CBC's subprocess.Popen call fails under
    # Python 3.14 + Streamlit on Windows — an env regression we can't work
    # around in PuLP. HiGHS is an in-process solver and sidesteps the bug.
    # CBC remains as a fallback for environments without highspy installed.
    import tempfile as _tf, os as _os

    def _make_solver():
        # PuLP caches HiGHS availability at class-definition time (the import of
        # `highspy` happens once, inside the class body of pulp.apis.highs_api).
        # If the Streamlit worker imported pulp before highspy was installed,
        # HiGHS().available() is permanently False for this process. Force a
        # reload so the class body re-runs and sees highspy now on sys.path.
        try:
            import highspy  # noqa: F401  — confirm it's installed
            import importlib, sys
            if not pulp.HiGHS().available():
                import pulp.apis.highs_api as _highs_mod
                importlib.reload(_highs_mod)
                # Re-bind on the pulp namespace
                pulp.HiGHS = _highs_mod.HiGHS
            solver = pulp.HiGHS(msg=False)
            if solver.available():
                return solver
        except Exception:
            pass
        _cbc_log = _os.path.join(_tf.gettempdir(), "oracle_cbc.log")
        return pulp.PULP_CBC_CMD(msg=1, logPath=_cbc_log)

    try:
        prob.solve(_make_solver())
        status = pulp.LpStatus.get(prob.status, "Unknown")
    except Exception as _solver_exc:
        status = "Infeasible"
        # Log the actual CBC error AND dump the LP file so we can inspect what
        # CBC choked on. Re-run CBC with msg=True and capture stderr.
        try:
            from datetime import datetime as _dt
            import io as _io, contextlib as _ctx
            log_ts = _dt.now().strftime("%Y%m%d_%H%M%S")
            lp_path = f"sealed_failing_lp_{log_ts}.lp"
            prob.writeLP(lp_path)

            # Re-run with verbose output captured (logPath variant)
            verbose_buf = _io.StringIO()
            _verbose_log = _os.path.join(_tf.gettempdir(), "oracle_cbc_verbose.log")
            try:
                prob.solve(_make_solver())
                verbose_buf.write(f"[retry succeeded with {type(_make_solver()).__name__}]\n")
                if _os.path.exists(_verbose_log):
                    with open(_verbose_log, encoding="utf-8", errors="replace") as _vf:
                        verbose_buf.write(_vf.read())
            except Exception as _verbose_exc:
                verbose_buf.write(f"\n[retry exception] {type(_verbose_exc).__name__}: {_verbose_exc}\n")

            with open("sealed_solver_errors.log", "a", encoding="utf-8") as _lf:
                _lf.write(f"\n[{_dt.now().isoformat()}] "
                          f"LP solve failed: {type(_solver_exc).__name__}: {_solver_exc}\n")
                _lf.write(f"  cards={len(cards)} pairs={len(pair_vars)} "
                          f"on_color_copies={on_color_copies} "
                          f"on_color_creatures={on_color_creatures}\n")
                _lf.write(f"  LP dumped to: {lp_path}\n")
                _lf.write("  --- CBC verbose output ---\n")
                _lf.write(verbose_buf.getvalue())
                _lf.write("  --- end CBC output ---\n")
        except Exception as _log_exc:
            # Never let logging itself crash the solver path
            try:
                with open("sealed_solver_errors.log", "a", encoding="utf-8") as _lf:
                    _lf.write(f"  [logging error] {type(_log_exc).__name__}: {_log_exc}\n")
            except Exception:
                pass

    if status != "Optimal":
        prob2 = pulp.LpProblem("SealedOptimizerRelaxed", pulp.LpMaximize)
        x2 = {i: pulp.LpVariable(f"x_{i}", lowBound=0,
                                  upBound=int(card_info.iloc[i]["copies"]),
                                  cat="Integer")
              for i in range(len(cards))}
        prob2 += pulp.lpSum(card_values[i] * x2[i] for i in range(len(cards)))
        prob2 += pulp.lpSum(x2[i] for i in range(len(cards))) == num_nonlands
        try:
            prob2.solve(_make_solver())
            status = pulp.LpStatus.get(prob2.status, "Unknown")
        except Exception:
            status = "SolverCrashed"
        if status == "Optimal":
            prob = prob2
            x = x2
            relaxed_color = True

    # Pure Python greedy fallback — runs when CBC is unavailable or both LPs fail.
    # Picks top-N by card_value, respecting copy limits. No pair-synergy bonus,
    # but guarantees a valid 23-card selection so the UI never crashes.
    greedy_picks: dict[int, int] | None = None
    if status != "Optimal":
        ranked = sorted(range(len(cards)), key=lambda i: -card_values[i])
        greedy_picks = {i: 0 for i in range(len(cards))}
        remaining = num_nonlands
        for i in ranked:
            cap = int(card_info.iloc[i]["copies"])
            if cap <= 0:
                continue
            take = min(cap, remaining)
            greedy_picks[i] = take
            remaining -= take
            if remaining <= 0:
                break
        relaxed_color = True

    # ---- Extract solution ----
    # Quantity source: greedy_picks dict if we fell back, otherwise LP variables.
    def _qty_for(i: int) -> int:
        if greedy_picks is not None:
            return int(greedy_picks.get(i, 0))
        try:
            return int(pulp.value(x[i]) or 0)
        except Exception:
            return 0

    selected_rows = []
    for i, name in enumerate(cards):
        qty = _qty_for(i)
        if qty > 0:
            row_data = card_info.iloc[i].to_dict()
            row_data["qty"] = qty
            row_data["synergy_contribution"] = card_values[i] * qty
            # Splash tag: any selected card whose color identity sits outside
            # main_colors. We tag based on actual color identity rather than the
            # splash_eligible flag so the relaxed_color fallback path also gets
            # tagged (those cards bypassed the splash gate via thin-pool relaxation).
            ci_str = str(row_data.get("color_identity", "") or "")
            card_colors = {
                c.strip() for c in ci_str.split(",")
                if c.strip() and c.strip() in _color_symbols
            }
            off_used = sorted(card_colors - main_set) if main_set else []
            if off_used:
                row_data["splash"] = True
                row_data["splash_note"] = f"Splash — needs {'/'.join(off_used)} source"
            else:
                row_data["splash"] = False
                row_data["splash_note"] = ""
            selected_rows.append(row_data)

    if not selected_rows:
        # Fallback: take top 23 by score
        fallback = card_info.nlargest(num_nonlands, "score")
        for _, row in fallback.iterrows():
            rd = row.to_dict()
            rd["qty"] = 1
            rd["synergy_contribution"] = float(row["score"])
            selected_rows.append(rd)

    nonland_result = pd.DataFrame(selected_rows)

    # Guard: belt-and-suspenders to catch any land that slipped through the filter
    # (e.g. DFC with type_line "Creature // Land" that passed the Creature exclusion)
    if "type_line" in nonland_result.columns:
        nonland_result = nonland_result[
            ~(nonland_result["type_line"].str.contains("Land", na=False) &
              ~nonland_result["type_line"].str.contains("Creature", na=False))
        ].copy()

    # ---- Splash colors (off-colors actually used by selected cards) ----
    splash_colors_used: list[str] = []
    if main_set:
        seen: set[str] = set()
        for r in selected_rows:
            if not r.get("splash"):
                continue
            ci_str = str(r.get("color_identity", "") or "")
            for c in ci_str.split(","):
                c = c.strip()
                if c and c in _color_symbols and c not in main_set and c not in seen:
                    seen.add(c)
                    splash_colors_used.append(c)

    # ---- Lands ----
    lands = select_lands(main_colors, nonland_result, pool_df, num_lands,
                         splash_colors=splash_colors_used)

    # ---- Build full deck DataFrame ----
    deck_df = nonland_result.copy()

    # ---- Mana curve ----
    mana_curve: dict[str, int] = {}
    if "cmc" in deck_df.columns:
        for _, row in deck_df.iterrows():
            cmc_val = int(row["cmc"]) if row["cmc"] <= 7 else 8
            bucket = str(cmc_val) if cmc_val <= 7 else "8+"
            mana_curve[bucket] = mana_curve.get(bucket, 0) + int(row.get("qty", 1))

    # ---- Synergy totals ----
    # Always compute total_synergy as raw score sum so LP and baseline are
    # on the same scale and directly comparable in the UI.
    # (The LP objective uses weighted card_values internally for optimization,
    # but displaying that value next to a raw-score baseline was misleading.)
    total_synergy = sum(
        float(r.get("score", 0) or 0) * int(r.get("qty", 1))
        for r in selected_rows
    )

    # Baseline: average of all pool card scores * 23 (random pick)
    avg_score = float(nonland_pool["score"].mean()) if not nonland_pool.empty else 0
    baseline_synergy = avg_score * num_nonlands * 0.7  # 0.7 = no curve/color optimization

    # ---- Costs ----
    total_cost = 0.0
    proxy_cost = 0.0
    if "price_usd" in deck_df.columns:
        for _, row in deck_df.iterrows():
            price = float(row.get("price_usd", 0) or 0)
            qty = int(row.get("qty", 1))
            total_cost += price * qty
            if price <= 0.50:
                proxy_cost += price * qty

    # ---- Optimal lines & risks ----
    optimal_lines = detect_optimal_lines(deck_df, engine)
    risks = detect_risks(deck_df, main_colors)

    # Removal count risk: flag decks light on interaction
    if "is_removal" in card_info.columns:
        removal_count = sum(
            int(r.get("qty", 1)) for r in selected_rows
            if bool(
                card_info.loc[card_info["name"] == r["name"], "is_removal"]
                .iloc[0] if (card_info["name"] == r["name"]).any() else False
            )
        )
        if removal_count < removal_target:
            risks.append(
                f"Low interaction: {removal_count} removal spell(s) "
                f"(target: {removal_target}). Pool may lack answers to bombs."
            )

    if greedy_picks is not None:
        risks.insert(0,
            "⚠️ LP solver unavailable — used pure-Python greedy fallback. "
            "Synergy-pair bonuses were not applied. Deck is valid but may be "
            "suboptimal vs. full LP output."
        )
    elif relaxed_color:
        risks.insert(0,
            "⚠️ Pool too thin for hard color filter — off-color cards allowed. "
            "Mana base may need splash sources to cast every spell."
        )

    # ---- Color summary ----
    color_summary = dict(count_color_pips(nonland_result))

    # ---- Arena export ----
    arena_export = build_arena_export(deck_df, lands)

    # ---- Notable exclusions ----
    selected_names: set[str] = {r["name"] for r in selected_rows}
    high_cmc_used = int(sum(int(r.get("qty", 1)) for r in selected_rows
                            if float(r.get("cmc", 0) or 0) >= 5))
    notable_exclusions = classify_exclusions(
        card_info=card_info,
        selected_names=selected_names,
        main_colors=main_colors,
        cmc_bucket_fill={},   # reserved for future per-bucket caps
        cmc_bucket_cap={},
        high_cmc_used=high_cmc_used,
        high_cmc_cap=8,
        engine_role_names=frozenset(engine_role_names),
    )

    return SealedResult(
        deck_df=deck_df,
        lands=lands,
        nonland_df=nonland_result,
        total_synergy=round(total_synergy, 2),
        baseline_synergy=round(baseline_synergy, 2),
        mana_curve=mana_curve,
        color_summary=color_summary,
        optimal_lines=optimal_lines,
        risks=risks,
        proxy_cost=round(proxy_cost, 2),
        total_cost=round(total_cost, 2),
        engine_name=engine_name,
        arena_export=arena_export,
        notable_exclusions=notable_exclusions,
        splash_colors=splash_colors_used,
        fixing_sources=fixing_by_color,
    )


# ---------------------------------------------------------------------------
# Greedy baseline builder ("Average Human" build)
# ---------------------------------------------------------------------------

def greedy_baseline_build(
    pool_df: pd.DataFrame,
    engine_name: str = "TMNT Mutagen",
    num_nonlands: int = 23,
    num_lands: int = 17,
    min_creatures: int = 13,
    modifiers: ModifierSet | None = None,
    set_tag: str | None = None,
) -> SealedResult:
    """
    Build a deck the way a competent-but-not-optimizing human would:
    pick the best 2 colors, sort by score with a curve bonus, grab top 23
    non-lands respecting creature minimum, add basics. No synergy pairing,
    no LP — pure greedy.
    """
    _set_engines = (engines_for_set(set_tag) or ALL_ENGINES) if set_tag else ALL_ENGINES
    engine = _set_engines.get(engine_name) or ALL_ENGINES.get(engine_name) or list(_set_engines.values())[0]

    # Modifiers — baseline honors colors + budget_per_card for a fair comparison.
    # must_include / budget_total / gameplan / format are LP-specific; ignored here.
    mods = modifiers or ModifierSet()

    # Enrich with mana_cost so hybrid color checks work in baseline too
    pool_df = enrich_mana_cost(pool_df)
    pool_df = apply_keyword_power_floor(pool_df)
    pool_df = _patch_multiface_cards(pool_df, engine)

    if mods.budget_per_card is not None and "price_usd" in pool_df.columns:
        price_series = pd.to_numeric(pool_df["price_usd"], errors="coerce").fillna(0)
        is_basic = pool_df["type_line"].fillna("").str.contains("Basic Land", na=False) \
            if "type_line" in pool_df.columns else False
        pool_df = pool_df[is_basic | (price_series <= mods.budget_per_card)].copy()

    if "type_line" not in pool_df.columns:
        pool_df = pool_df.copy()
        pool_df["type_line"] = ""
    pool_df["type_line"] = pool_df["type_line"].fillna("")

    nonland_pool = pool_df[~pool_df["type_line"].str.contains("Basic Land", na=False)].copy()
    nonland_pool = nonland_pool[~(
        (nonland_pool["type_line"].str.contains("Land", na=False))
        & (~nonland_pool["type_line"].str.contains("Creature", na=False))
    )].copy()

    for col in ["score", "price_usd", "cmc"]:
        if col in nonland_pool.columns:
            nonland_pool[col] = pd.to_numeric(nonland_pool[col], errors="coerce").fillna(0)

    if mods.colors:
        main_colors = [c.upper() for c in mods.colors if c]
    else:
        main_colors = detect_main_colors(nonland_pool)

    # Hybrid-aware on-color check (mirrors LP logic — mana_cost takes priority
    # over color_identity subset so hybrid cards like {R/W} are handled correctly)
    main_set = set(main_colors)
    _color_symbols_g = {"W", "U", "B", "R", "G"}

    def on_color(row) -> bool:
        ci_str = row.get("color_identity", "") if hasattr(row, "get") else row
        mana_cost = str(row.get("mana_cost", "") or "") if hasattr(row, "get") else ""
        if pd.isna(ci_str) or str(ci_str) in ("C", "", "nan"):
            return True
        if mana_cost and mana_cost != "nan":
            for sym in re.findall(r"\{([^}]+)\}", mana_cost):
                parts = [p.strip() for p in sym.split("/")]
                colored = [p for p in parts if p in _color_symbols_g]
                if not colored or "P" in parts:
                    continue
                if not any(p in main_set for p in colored):
                    return False
            return True
        return set(str(ci_str).split(",")).issubset(main_set)

    nonland_pool = nonland_pool.copy()
    nonland_pool["on_color"] = nonland_pool.apply(on_color, axis=1)
    candidates = nonland_pool[nonland_pool["on_color"]].copy()

    # Count copies available per card BEFORE deduplication (pool may have 2x of a common/uncommon)
    copy_counts = candidates.groupby("name").size().to_dict()
    candidates = candidates.drop_duplicates(subset="name").copy()

    # Simple curve bonus (no style tuning)
    cmc_bonus = {0: 0.8, 1: 1.1, 2: 1.3, 3: 1.3, 4: 1.15, 5: 1.0, 6: 0.85, 7: 0.7}
    candidates["greedy_val"] = candidates.apply(
        lambda r: float(r["score"]) * cmc_bonus.get(int(min(r["cmc"], 7)), 0.6),
        axis=1,
    )
    candidates = candidates.sort_values("greedy_val", ascending=False)

    # Pick creatures first up to minimum, then fill.
    # A real player runs 2x of a good common/uncommon — track copies used
    # per card and allow up to however many are in the pool.
    creatures = candidates[candidates["type_line"].str.contains("Creature", na=False)]

    copies_used: dict[str, int] = {}  # name -> copies already selected
    selected: list[dict] = []

    def _slots_used() -> int:
        return sum(d["qty"] for d in selected)

    def _creature_count() -> int:
        return sum(d["qty"] for d in selected if "Creature" in str(d.get("type_line", "")))

    def _try_add(row, max_copies: int | None = None) -> bool:
        """Add one copy of this card if slots and copy limits allow. Returns True if added."""
        name = row["name"]
        pool_copies = copy_counts.get(name, 1)
        used = copies_used.get(name, 0)
        limit = min(pool_copies, max_copies) if max_copies else pool_copies
        if used >= limit or _slots_used() >= num_nonlands:
            return False
        if used == 0:
            # First copy — create new entry
            d = row.to_dict()
            d["qty"] = 1
            d["synergy_contribution"] = float(row["greedy_val"])
            selected.append(d)
        else:
            # Additional copy — increment qty on existing entry
            for d in selected:
                if d["name"] == name:
                    d["qty"] += 1
                    d["synergy_contribution"] = float(row["greedy_val"]) * d["qty"]
                    break
        copies_used[name] = used + 1
        return True

    # Pass 1: grab creatures up to minimum (one copy each first, then seconds)
    for _, row in creatures.iterrows():
        if _creature_count() >= min_creatures or _slots_used() >= num_nonlands:
            break
        _try_add(row, max_copies=1)  # first copy only in this pass

    # Pass 2: fill remaining slots from all candidates, allowing 2nd copies of
    # high-value cards (score >= median of selected) — mirrors how a human
    # would prioritize running their best commons/uncommons as 2-ofs
    if selected:
        median_score = sorted(float(d.get("score", 0)) for d in selected)[len(selected) // 2]
    else:
        median_score = 0.0

    for _, row in candidates.sort_values("greedy_val", ascending=False).iterrows():
        if _slots_used() >= num_nonlands:
            break
        name = row["name"]
        used = copies_used.get(name, 0)
        pool_avail = copy_counts.get(name, 1)
        if used == 0:
            _try_add(row)
        elif used < pool_avail and float(row.get("score", 0)) >= median_score:
            # Second copy only if card is above-median quality
            _try_add(row)

    # Pass 3: pad with any remaining cards if pool is thin
    if _slots_used() < num_nonlands:
        all_candidates = candidates.sort_values("greedy_val", ascending=False)
        for _, row in all_candidates.iterrows():
            if _slots_used() >= num_nonlands:
                break
            name = row["name"]
            while copies_used.get(name, 0) < copy_counts.get(name, 1) and _slots_used() < num_nonlands:
                _try_add(row)

    selected_names: set[str] = {d["name"] for d in selected}

    nonland_result = pd.DataFrame(selected)

    # Guard: catch any land that slipped through the nonland filter
    if "type_line" in nonland_result.columns:
        nonland_result = nonland_result[
            ~(nonland_result["type_line"].str.contains("Land", na=False) &
              ~nonland_result["type_line"].str.contains("Creature", na=False))
        ].copy()

    lands = select_lands(main_colors, nonland_result, pool_df, num_lands)
    deck_df = nonland_result.copy()

    # Mana curve
    mana_curve: dict[str, int] = {}
    if "cmc" in deck_df.columns:
        for _, row in deck_df.iterrows():
            cmc_val = int(row["cmc"]) if row["cmc"] <= 7 else 8
            bucket = str(cmc_val) if cmc_val <= 7 else "8+"
            mana_curve[bucket] = mana_curve.get(bucket, 0) + int(row.get("qty", 1))

    # Raw score sum — consistent with LP total_synergy so the two are comparable
    total_synergy = sum(float(r.get("score", 0) or 0) * int(r.get("qty", 1)) for r in selected)
    baseline_synergy = total_synergy

    total_cost = 0.0
    proxy_cost = 0.0
    if "price_usd" in deck_df.columns:
        for _, row in deck_df.iterrows():
            price = float(row.get("price_usd", 0) or 0)
            qty = int(row.get("qty", 1))
            total_cost += price * qty
            if price <= 0.50:
                proxy_cost += price * qty

    optimal_lines = detect_optimal_lines(deck_df, engine)
    risks = detect_risks(deck_df, main_colors)
    arena_export = build_arena_export(deck_df, lands)

    high_cmc_used = sum(1 for s in selected if float(s.get("cmc", 0) or 0) >= 5)
    greedy_engine_role_names = frozenset(r.name for r in engine.roles)
    notable_exclusions = classify_exclusions(
        card_info=nonland_pool,
        selected_names=selected_names,
        main_colors=main_colors,
        cmc_bucket_fill={},
        cmc_bucket_cap={},
        high_cmc_used=high_cmc_used,
        high_cmc_cap=8,
        engine_role_names=greedy_engine_role_names,
    )

    return SealedResult(
        deck_df=deck_df,
        lands=lands,
        nonland_df=nonland_result,
        total_synergy=round(total_synergy, 2),
        baseline_synergy=round(baseline_synergy, 2),
        mana_curve=mana_curve,
        color_summary=dict(count_color_pips(nonland_result)),
        optimal_lines=optimal_lines,
        risks=risks,
        proxy_cost=round(proxy_cost, 2),
        total_cost=round(total_cost, 2),
        engine_name=engine_name,
        arena_export=arena_export,
        notable_exclusions=notable_exclusions,
    )


# ---------------------------------------------------------------------------
# Multi-engine batch optimizer — returns ALL results for tabbed display
# ---------------------------------------------------------------------------

def optimize_all_engines(
    pool_df: pd.DataFrame,
    set_tag: str | None = None,
    modifiers: ModifierSet | None = None,
    curve_style: float = 0.5,
    synergy_weight: float = 0.6,
    consistency_weight: float = 0.4,
) -> list[SealedResult]:
    """
    Run LP optimization for every engine matching set_tag.

    Unlike optimize_sealed_pool(engine_name="auto"), this returns ALL results
    rather than only the best one, so the caller can display them in tabs.

    Args:
        pool_df:             Sweep-enriched pool DataFrame (same as optimize_sealed_pool).
        set_tag:             Set code (e.g. "SOS"). When provided, only engines whose
                             set_tag matches are run. None = run all engines.
        modifiers:           Color/anchor constraints forwarded to each LP run.
        curve_style:         Forwarded to each LP run (0 = aggro, 1 = safe).
        synergy_weight:      Objective weight on synergy score.
        consistency_weight:  Objective weight on curve/color consistency.

    Returns:
        List of SealedResult sorted by total_synergy descending. Engine failures
        are silently skipped — callers should guard against an empty list.
    """
    _tag_upper = set_tag.upper() if set_tag else None
    candidate_names = [
        name for name, eng in ALL_ENGINES.items()
        if _tag_upper is None or (eng.set_tag or "").upper() == _tag_upper
    ]
    if not candidate_names:
        return []

    results: list[SealedResult] = []
    for engine_name in candidate_names:
        try:
            result = optimize_sealed_pool(
                pool_df=pool_df,
                engine_name=engine_name,
                curve_style=curve_style,
                synergy_weight=synergy_weight,
                consistency_weight=consistency_weight,
                modifiers=modifiers,
                # Pass set_tag=None so the inner call uses engine_name as given
                # rather than re-running auto-detect logic.
                set_tag=None,
            )
            results.append(result)
        except Exception:
            continue

    return sorted(results, key=lambda r: r.total_synergy, reverse=True)


# ---------------------------------------------------------------------------
# Sealed pool simulator (for Practice Mode)
# ---------------------------------------------------------------------------

def simulate_sealed_pool(
    sweep_df: pd.DataFrame,
    num_packs: int = 6,
    seed: int | None = None,
) -> pd.DataFrame:
    """
    Simulate opening sealed packs from the sweep card pool.

    Pack structure (approximating typical sealed):
      - 10 commons, 3 uncommons, 1 rare/mythic (7:1 rare:mythic odds)
      = 14 cards/pack × 6 packs = 84 cards, then add 6 basics = 90 total.

    Deduplication: max 3 copies of any common, 2 uncommon, 1 rare/mythic.
    """
    rng = random.Random(seed)

    commons = sweep_df[sweep_df["rarity"] == "common"]
    uncommons = sweep_df[sweep_df["rarity"] == "uncommon"]
    rares = sweep_df[sweep_df["rarity"] == "rare"]
    mythics = sweep_df[sweep_df["rarity"] == "mythic"]

    pool_rows: list[dict] = []

    for _ in range(num_packs):
        # 10 commons
        if len(commons) >= 10:
            pack_c = commons.sample(n=10, random_state=rng.randint(0, 999999))
            pool_rows.extend(pack_c.to_dict("records"))
        # 3 uncommons
        if len(uncommons) >= 3:
            pack_u = uncommons.sample(n=3, random_state=rng.randint(0, 999999))
            pool_rows.extend(pack_u.to_dict("records"))
        # 1 rare or mythic (approx 7:1)
        if rng.random() < 1 / 8 and len(mythics) >= 1:
            pack_r = mythics.sample(n=1, random_state=rng.randint(0, 999999))
        elif len(rares) >= 1:
            pack_r = rares.sample(n=1, random_state=rng.randint(0, 999999))
        else:
            pack_r = pd.DataFrame()
        if not pack_r.empty:
            pool_rows.extend(pack_r.to_dict("records"))

    pool_df = pd.DataFrame(pool_rows)

    # Deduplicate per rarity caps
    rarity_caps = {"common": 3, "uncommon": 2, "rare": 1, "mythic": 1, "special": 1}
    seen: Counter = Counter()
    keep_idx: list[int] = []
    for idx, row in pool_df.iterrows():
        name = row["name"]
        rar = str(row.get("rarity", "common")).lower()
        cap = rarity_caps.get(rar, 3)
        if seen[name] < cap:
            seen[name] += 1
            keep_idx.append(idx)
    pool_df = pool_df.loc[keep_idx].reset_index(drop=True)

    # Add 6 basic lands (1 of each + 1 random)
    basics = [
        {"name": "Plains", "type_line": "Basic Land — Plains", "cmc": 0, "score": 0,
         "tier": "noise", "rarity": "common", "color_identity": "W", "price_usd": 0},
        {"name": "Island", "type_line": "Basic Land — Island", "cmc": 0, "score": 0,
         "tier": "noise", "rarity": "common", "color_identity": "U", "price_usd": 0},
        {"name": "Swamp", "type_line": "Basic Land — Swamp", "cmc": 0, "score": 0,
         "tier": "noise", "rarity": "common", "color_identity": "B", "price_usd": 0},
        {"name": "Mountain", "type_line": "Basic Land — Mountain", "cmc": 0, "score": 0,
         "tier": "noise", "rarity": "common", "color_identity": "R", "price_usd": 0},
        {"name": "Forest", "type_line": "Basic Land — Forest", "cmc": 0, "score": 0,
         "tier": "noise", "rarity": "common", "color_identity": "G", "price_usd": 0},
    ]
    extra = rng.choice(basics).copy()
    basics.append(extra)
    basics_df = pd.DataFrame(basics)

    # Align columns
    for col in pool_df.columns:
        if col not in basics_df.columns:
            basics_df[col] = "" if pool_df[col].dtype == object else 0

    pool_df = pd.concat([pool_df, basics_df[pool_df.columns]], ignore_index=True)
    return pool_df


# ---------------------------------------------------------------------------
# Batch test result
# ---------------------------------------------------------------------------

@dataclass
class BatchPoolResult:
    """Result for a single pool in a batch test run."""
    pool_id: int
    pool_df: pd.DataFrame
    optimized: SealedResult
    baseline: SealedResult
    synergy_delta: float
    cost_delta: float
    surprise_picks: list[str]  # Cards in optimized but not in baseline (low PPR revival gems)

    def curve_diff(self) -> dict[str, tuple[int, int]]:
        """CMC bucket -> (optimized_count, baseline_count)."""
        all_buckets = sorted(
            set(list(self.optimized.mana_curve.keys()) + list(self.baseline.mana_curve.keys())),
            key=lambda k: int(k) if k != "8+" else 9,
        )
        return {
            b: (self.optimized.mana_curve.get(b, 0), self.baseline.mana_curve.get(b, 0))
            for b in all_buckets
        }


def run_batch_test(
    sweep_df: pd.DataFrame,
    engine_name: str = "TMNT Mutagen",
    num_pools: int = 10,
    curve_style: float = 0.5,
    synergy_weight: float = 0.6,
    base_seed: int = 42,
) -> list[BatchPoolResult]:
    """
    Generate N sealed pools, run both the LP optimizer and greedy baseline
    on each, and return comparative results.
    """
    results: list[BatchPoolResult] = []

    for i in range(num_pools):
        pool = simulate_sealed_pool(sweep_df, seed=base_seed + i)

        optimized = optimize_sealed_pool(
            pool, engine_name=engine_name,
            curve_style=curve_style,
            synergy_weight=synergy_weight,
            consistency_weight=1.0 - synergy_weight,
        )

        baseline = greedy_baseline_build(pool, engine_name=engine_name)

        # Surprise picks: cards the optimizer chose that the greedy build missed,
        # especially low-PPR ones (revival gems)
        opt_names = set(optimized.deck_df["name"])
        base_names = set(baseline.deck_df["name"])
        unique_to_opt = opt_names - base_names

        surprises: list[str] = []
        for name in unique_to_opt:
            card_row = optimized.deck_df[optimized.deck_df["name"] == name]
            if not card_row.empty:
                price = float(card_row.iloc[0].get("price_usd", 0) or 0)
                score = float(card_row.iloc[0].get("score", 0) or 0)
                if price <= 0.50 and score > 0.5:
                    surprises.append(name)

        results.append(BatchPoolResult(
            pool_id=i + 1,
            pool_df=pool,
            optimized=optimized,
            baseline=baseline,
            synergy_delta=round(optimized.total_synergy - baseline.total_synergy, 2),
            cost_delta=round(optimized.total_cost - baseline.total_cost, 2),
            surprise_picks=surprises,
        ))

    return results


def export_batch_results(results: list[BatchPoolResult]) -> str:
    """Export batch test results as JSON for review and annotation."""
    export = []
    for r in results:
        opt_cards = r.optimized.deck_df[["name", "qty", "tier", "score", "cmc"]].to_dict("records") \
            if not r.optimized.deck_df.empty else []
        base_cards = r.baseline.deck_df[["name", "qty", "tier", "score", "cmc"]].to_dict("records") \
            if not r.baseline.deck_df.empty else []

        export.append({
            "pool_id": r.pool_id,
            "pool_size": len(r.pool_df),
            "optimized": {
                "total_synergy": r.optimized.total_synergy,
                "total_cost": r.optimized.total_cost,
                "mana_curve": r.optimized.mana_curve,
                "optimal_lines": r.optimized.optimal_lines,
                "risks": r.optimized.risks,
                "cards": opt_cards,
                "lands": r.optimized.lands,
            },
            "baseline": {
                "total_synergy": r.baseline.total_synergy,
                "total_cost": r.baseline.total_cost,
                "mana_curve": r.baseline.mana_curve,
                "cards": base_cards,
                "lands": r.baseline.lands,
            },
            "synergy_delta": r.synergy_delta,
            "cost_delta": r.cost_delta,
            "surprise_picks": r.surprise_picks,
            "curve_diff": r.curve_diff(),
            "human_notes": "",  # Empty field for Anthony to annotate
        })
    return json.dumps(export, indent=2, default=str)
