"""
The Oracle — Synergy Graph (MVP Feature #1, edge layer)

Purpose
-------
The classifier scores each card against an engine template and produces
(roles, implicit_events, tribal) matches. That's the NODE layer. This
module turns those matches into the EDGE layer: a weighted undirected
NetworkX graph where an edge between two cards encodes their synergy
strength under a specific engine.

Three edge sources:
  1. SHARED_ROLE  -- both cards fill the same engine role (e.g., both are
     token_generation). Weight = role.weight * min(conf_a, conf_b) * 0.4.
     These are "redundancy" edges: the cards do similar things and
     stack the same engine column.
  2. COMPLEMENT   -- cards fill different but pairwise-linked roles
     declared in engine.complementary_pairs (e.g., token_generation ↔
     sacrifice_outlet). Weight = 1.0 * min(conf_a, conf_b) * pair_bonus.
     These are the REAL synergy edges -- they form the engine loop.
  3. IMPLICIT_LINK -- one card produces an implicit event that another
     card consumes. Example: a Mutagen sac outlet produces
     sacrifice_trigger; Marionette Master consumes it. Weight =
     event.weight * min(conf_a, conf_b) * 0.6.

Node set: all cards from mutagen_sweep.csv scoring >= C tier. This keeps
the graph tractable (~3.8k nodes) while including every card with real
engagement. Noise cards are dropped.

Queries:
  - neighbors(card, min_weight, limit) -- top synergy partners
  - cluster(card, depth) -- subgraph of k-hop neighbors
  - bridges(role_a, role_b, top_k) -- cards that fill both roles

Run directly to build, pickle, and smoke-test on Prairie Dog,
Doubling Season, Academy Manufactor, Ashnod's Altar.

Usage:
    python synergy_graph.py build    # build from sweep CSV, save pickle
    python synergy_graph.py query Prairie Dog
    python synergy_graph.py bridges token_generation sacrifice_outlet
"""

from __future__ import annotations

import csv
import json
import pickle
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

# Windows console UTF-8
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import networkx as nx

from role_taxonomy import MUTAGEN_ENGINE, ALL_ENGINES, classify_card, EngineTemplate


# ---------------------------------------------------------------------------
# Engine-specific graph config
# ---------------------------------------------------------------------------

# Complementary role pairs form the "real" synergy edges -- these are the
# loop links that make an engine work. Each pair has a bonus multiplier
# reflecting how tightly-coupled the relationship is.
#
# This map is engine-specific by nature (Storm's "ritual ↔ payoff" pair
# looks nothing like Mutagen's "token_gen ↔ sacrifice_outlet"). Keyed by
# engine name so we can swap engines without rewriting graph logic.
COMPLEMENTARY_PAIRS: dict[str, dict[frozenset, float]] = {
    MUTAGEN_ENGINE.name: {
        frozenset(["token_generation", "sacrifice_outlet"]):      1.0,
        frozenset(["token_generation", "artifact_synergy"]):      0.9,
        frozenset(["sacrifice_outlet", "artifact_synergy"]):      0.8,
        frozenset(["counter_placement", "counter_amplification"]): 1.0,
        frozenset(["counter_placement", "counter_payoff"]):       0.9,
        frozenset(["counter_amplification", "counter_payoff"]):   0.7,
        frozenset(["token_generation", "counter_placement"]):     0.5,
    },

    "Landfall": {
        frozenset(["landfall_payoff", "extra_land_drop"]):   1.0,
        frozenset(["landfall_payoff", "land_bounce"]):       0.9,
        frozenset(["landfall_payoff", "land_ramp"]):         0.8,
        frozenset(["extra_land_drop", "land_bounce"]):       0.8,
        frozenset(["extra_land_drop", "land_ramp"]):         0.7,
        frozenset(["land_bounce", "land_sacrifice"]):        0.7,
        frozenset(["land_ramp", "land_sacrifice"]):          0.5,
    },

    "Lifegain": {
        frozenset(["lifegain_payoff", "lifegain_trigger"]):  1.0,
        frozenset(["lifegain_payoff", "lifegain_doubler"]):  0.9,
        frozenset(["lifegain_payoff", "lifelink_source"]):   0.8,
        frozenset(["lifegain_trigger", "life_converter"]):   0.8,
        frozenset(["lifegain_trigger", "lifegain_doubler"]): 0.7,
        frozenset(["lifegain_payoff", "life_converter"]):    0.7,
        frozenset(["lifelink_source", "lifegain_doubler"]):  0.6,
    },

    "+1/+1 Counters": {
        frozenset(["counter_placement", "counter_payoff"]):        1.0,
        frozenset(["counter_placement", "counter_amplification"]): 1.0,
        frozenset(["counter_payoff", "counter_amplification"]):    0.8,
        frozenset(["counter_placement", "proliferate"]):           0.9,
        frozenset(["counter_amplification", "proliferate"]):       0.8,
        frozenset(["counter_payoff", "proliferate"]):              0.7,
        frozenset(["counter_placement", "counter_mover"]):         0.6,
        frozenset(["counter_payoff", "counter_mover"]):            0.5,
    },

    "Aristocrats": {
        frozenset(["sac_outlet", "death_payoff"]):       1.0,
        frozenset(["sac_outlet", "fodder_generation"]):  1.0,
        frozenset(["death_payoff", "fodder_generation"]): 0.9,
        frozenset(["sac_outlet", "recursion"]):          0.9,
        frozenset(["death_payoff", "recursion"]):        0.8,
        frozenset(["fodder_generation", "recursion"]):   0.7,
        frozenset(["sac_outlet", "drain_finisher"]):     0.8,
        frozenset(["death_payoff", "drain_finisher"]):   0.7,
    },

    "Tokens": {
        frozenset(["token_producer", "anthem"]):         1.0,
        frozenset(["token_producer", "go_wide_payoff"]): 1.0,
        frozenset(["anthem", "go_wide_payoff"]):         0.8,
        frozenset(["token_producer", "token_finisher"]): 0.9,
        frozenset(["anthem", "token_finisher"]):         0.8,
        frozenset(["token_producer", "token_synergy"]):  0.8,
        frozenset(["go_wide_payoff", "token_finisher"]): 0.7,
        frozenset(["token_synergy", "anthem"]):          0.7,
    },

    "Spellslinger": {
        frozenset(["spell_payoff", "spell_copy"]):            1.0,
        frozenset(["spell_payoff", "spell_cost_reduction"]):  1.0,
        frozenset(["spell_payoff", "spell_recursion"]):       0.9,
        frozenset(["spell_copy", "spell_cost_reduction"]):    0.9,
        frozenset(["spell_payoff", "spell_draw"]):            0.8,
        frozenset(["spell_copy", "spell_recursion"]):         0.7,
        frozenset(["spell_cost_reduction", "spell_recursion"]): 0.7,
        frozenset(["spell_draw", "spell_cost_reduction"]):    0.6,
    },

    "Reanimator": {
        frozenset(["reanimation", "self_mill"]):            1.0,
        frozenset(["reanimation", "discard_enabler"]):      1.0,
        frozenset(["reanimation", "reanimate_target"]):     0.9,
        frozenset(["self_mill", "graveyard_payoff"]):       0.8,
        frozenset(["discard_enabler", "graveyard_payoff"]): 0.7,
        frozenset(["reanimation", "graveyard_payoff"]):     0.7,
        frozenset(["self_mill", "discard_enabler"]):        0.5,
        frozenset(["self_mill", "reanimate_target"]):       0.6,
    },

    "Blink": {
        frozenset(["blink_enabler", "etb_payoff"]):      1.0,
        frozenset(["blink_enabler", "etb_multiplier"]):  1.0,
        frozenset(["blink_enabler", "etb_value"]):       0.9,
        frozenset(["etb_payoff", "etb_multiplier"]):     0.9,
        frozenset(["etb_payoff", "etb_value"]):          0.7,
        frozenset(["blink_enabler", "bounce_enabler"]):  0.6,
        frozenset(["bounce_enabler", "etb_payoff"]):     0.7,
        frozenset(["etb_multiplier", "etb_value"]):      0.6,
    },

    "Energy": {
        frozenset(["energy_payoff", "energy_producer"]):     1.0,   # Core loop: fuel + sink
        frozenset(["energy_payoff", "energy_amplifier"]):    1.0,   # Amplifier makes payoffs cheaper/stronger
        frozenset(["energy_producer", "energy_amplifier"]):  0.9,   # More fuel × amplifier = exponential
        frozenset(["energy_payoff", "energy_storage"]):      0.7,   # Banking enables big payoffs
        frozenset(["energy_producer", "energy_storage"]):    0.6,   # Fuel + banking
        frozenset(["energy_amplifier", "energy_synergy"]):   0.8,   # Amplifier + scaling effects
        frozenset(["energy_payoff", "energy_synergy"]):      0.7,   # Payoff + scaling
        frozenset(["energy_producer", "energy_synergy"]):    0.5,   # Fuel + ecosystem
    },

    "Enchantress": {
        frozenset(["enchantress_draw", "constellation_payoff"]):  1.0,  # Draw engine + payoffs
        frozenset(["enchantress_draw", "enchantment_count"]):     0.9,  # Draw fuels density scaling
        frozenset(["constellation_payoff", "enchantment_count"]): 0.8,  # ETB triggers + count matters
        frozenset(["enchantress_draw", "aura_synergy"]):          0.8,  # Auras trigger enchantress draw
        frozenset(["enchantment_recursion", "enchantress_draw"]): 0.7,  # Recursion refuels the draw engine
        frozenset(["enchantment_recursion", "constellation_payoff"]): 0.7,
        frozenset(["aura_synergy", "enchantment_count"]):         0.6,  # Auras are enchantments
        frozenset(["aura_synergy", "constellation_payoff"]):      0.6,
    },

    "Mill": {
        frozenset(["mill_engine", "mill_payoff"]):       1.0,  # Mill action + mill triggers
        frozenset(["mill_engine", "mill_amplifier"]):    1.0,  # Mill + doubler
        frozenset(["mill_payoff", "mill_amplifier"]):    0.9,  # Payoff + more mill = more triggers
        frozenset(["mill_engine", "self_mill"]):         0.6,  # Both mill, different targets
        frozenset(["mill_payoff", "self_mill"]):         0.5,  # Self-mill grows your graveyard too
        frozenset(["mill_engine", "graveyard_hate"]):    0.8,  # Mill + exile = disruption combo
        frozenset(["mill_payoff", "graveyard_hate"]):    0.7,
        frozenset(["mill_amplifier", "graveyard_hate"]): 0.6,
    },

    "Voltron": {
        frozenset(["equipment_synergy", "aura_buff"]):        0.9,  # Equipment + aura strategies combine
        frozenset(["equipment_synergy", "voltron_evasion"]):  1.0,  # Suit up + push through
        frozenset(["equipment_synergy", "voltron_protection"]): 1.0,  # Suit up + protect
        frozenset(["aura_buff", "voltron_evasion"]):          0.9,  # Buff + evasion
        frozenset(["aura_buff", "voltron_protection"]):       0.9,  # Buff + protect
        frozenset(["voltron_evasion", "voltron_protection"]): 0.8,  # Evasion + protection = reliable damage
        frozenset(["equipment_synergy", "attach_payoff"]):    0.8,  # Equip triggers
        frozenset(["aura_buff", "attach_payoff"]):            0.7,
    },

    "Artifacts": {
        frozenset(["artifact_payoff", "artifact_generation"]):       1.0,  # Count matters + token production
        frozenset(["artifact_payoff", "artifact_cost_reduction"]):   1.0,  # Payoff + affinity
        frozenset(["artifact_cost_reduction", "artifact_generation"]): 0.9,  # Cheap spells + more artifacts
        frozenset(["artifact_payoff", "artifact_recursion"]):        0.8,  # Value + recursion loop
        frozenset(["artifact_generation", "artifact_sacrifice"]):    0.9,  # Create + sac for value
        frozenset(["artifact_recursion", "artifact_sacrifice"]):     0.9,  # Sac + return = engine loop
        frozenset(["artifact_payoff", "artifact_sacrifice"]):        0.7,  # ETB triggers + sac
        frozenset(["artifact_cost_reduction", "artifact_recursion"]): 0.6,
    },

    "Infect": {
        frozenset(["poison_delivery", "proliferate"]):      1.0,  # Core loop: poison + proliferate
        frozenset(["poison_delivery", "infect_pump"]):      1.0,  # Delivery + pump = more poison
        frozenset(["poison_delivery", "infect_evasion"]):   0.9,  # Delivery + evasion = connects
        frozenset(["proliferate", "poison_payoff"]):        0.9,  # Proliferate toward corrupted threshold
        frozenset(["poison_delivery", "poison_payoff"]):    0.8,  # Deal poison + benefit from it
        frozenset(["infect_pump", "infect_evasion"]):       0.7,  # Pump + evasion on same creature
        frozenset(["infect_pump", "proliferate"]):          0.6,  # Less direct but still synergy
        frozenset(["poison_payoff", "infect_evasion"]):     0.5,
    },

    "Superfriends": {
        frozenset(["planeswalker_payoff", "loyalty_proliferate"]):  1.0,  # PW matters + proliferate
        frozenset(["planeswalker_payoff", "walker_protection"]):    1.0,  # PW value + protection
        frozenset(["loyalty_proliferate", "walker_protection"]):    0.9,  # Accelerate + protect
        frozenset(["planeswalker_payoff", "walker_recursion"]):     0.8,  # PW value + finding more
        frozenset(["walker_protection", "blocker_generation"]):     0.8,  # Blockers protect walkers
        frozenset(["loyalty_proliferate", "walker_recursion"]):     0.7,  # Accelerate + recursion
        frozenset(["planeswalker_payoff", "blocker_generation"]):   0.6,  # PW count + token blockers
        frozenset(["walker_recursion", "walker_protection"]):       0.6,
    },

    # ---- SOS set-specific engines ----
    "SOS Silverquill Repartee": {
        # Repartee triggers on creature-target spells; pairing payoff + fuel is the core loop
        frozenset(["repartee_payoff", "creature_targeting_spell"]):  1.0,
        frozenset(["repartee_payoff", "prepare_spell"]):             0.9,  # Prepared creatures become repeatable targets
        frozenset(["creature_targeting_spell", "prepare_spell"]):    0.8,
        frozenset(["repartee_payoff", "creature_protection"]):       0.7,  # Keep Repartee engines alive
        frozenset(["repartee_payoff", "inkling_tokens"]):            0.6,  # Bodies to target
        frozenset(["creature_targeting_spell", "creature_protection"]): 0.6,  # Targetable friendlies
    },

    "SOS Prismari Opus": {
        # Opus rewards 5+ mana spells; ramping + triggering is the loop
        frozenset(["opus_payoff", "spellcast_trigger"]):             1.0,  # Every cast doubles up
        frozenset(["opus_payoff", "spell_mana_boost"]):              1.0,  # Reach the 5-mana bonus
        frozenset(["opus_payoff", "x_cost_spell"]):                  0.9,  # X naturally crosses threshold
        frozenset(["spell_mana_boost", "x_cost_spell"]):             0.9,  # Mana -> X scaling
        frozenset(["opus_payoff", "spell_cost_reduction"]):          0.8,  # Cheaper path to threshold
        frozenset(["spellcast_trigger", "x_cost_spell"]):            0.7,
        frozenset(["spell_mana_boost", "spell_cost_reduction"]):     0.6,
    },

    "SOS Witherbloom Infusion": {
        # Infusion needs ANY lifegain event per turn; Pests are the main fuel
        frozenset(["infusion_payoff", "lifegain_event"]):            1.0,  # Core condition
        frozenset(["infusion_payoff", "pest_creator"]):              1.0,  # Pests = reliable lifegain
        frozenset(["lifegain_event", "pest_creator"]):               0.9,
        frozenset(["infusion_payoff", "drain_finisher"]):            0.8,  # Convert to kill
        frozenset(["pest_creator", "sacrifice_outlet"]):             0.8,  # Force pest deaths
        frozenset(["lifegain_event", "drain_finisher"]):             0.7,
        frozenset(["pest_creator", "drain_finisher"]):               0.7,
    },

    "SOS Lorehold Flashback": {
        # Flashback cards fuel GY-leaves triggers on exile
        frozenset(["flashback_card", "graveyard_leaves_payoff"]):    1.0,  # Core loop
        frozenset(["graveyard_filler", "flashback_card"]):           0.9,  # Bin cards to flashback
        frozenset(["graveyard_filler", "graveyard_leaves_payoff"]):  0.8,
        frozenset(["flashback_card", "graveyard_cast"]):             0.8,  # Stacked GY casting
        frozenset(["graveyard_leaves_payoff", "graveyard_cast"]):    0.8,
        frozenset(["graveyard_leaves_payoff", "spirit_tokens"]):     0.6,  # Payoff creates bodies
        frozenset(["flashback_card", "spirit_tokens"]):              0.5,
    },

    "SOS Quandrix Increment": {
        # Increment grows on cast-with-MV-gate; amp and evasion convert to damage
        frozenset(["increment_payoff", "counter_amplification"]):    1.0,  # Double every counter
        frozenset(["increment_payoff", "big_mana_spell"]):           1.0,  # Reliable triggers
        frozenset(["increment_payoff", "evasion_granter"]):          0.9,  # Damage conversion
        frozenset(["counter_amplification", "evasion_granter"]):     0.8,
        frozenset(["increment_payoff", "fractal_tokens"]):           0.8,  # Counter-carrying bodies
        frozenset(["big_mana_spell", "counter_amplification"]):      0.7,
        frozenset(["fractal_tokens", "counter_amplification"]):      0.7,
    },

    # ---- TMNT set-specific engines ----
    # NOTE: All supporting roles were weight-nerfed on 2026-04-18 to prevent
    # generic primitives (flying, token creation, sacrifice) from scoring B+
    # in isolation. The complement pairs below are what restore real synergy
    # signal when those roles appear *together* with a payoff card.

    "TMNT Sneak": {
        # Core loop: attack unblocked → return attacker to hand during blocks →
        # cast a Sneak creature at reduced cost, entering tapped and attacking.
        # Each iteration nets an additional ETB + attack trigger + Sneak creature.
        frozenset(["sneak_payoff", "evasion_attacker"]):  1.0,  # Core: need unblocked attacker to open Sneak window
        frozenset(["sneak_payoff", "bounce_enabler"]):    1.0,  # Core: bounce enabler is what returns attacker to hand
        frozenset(["sneak_payoff", "attack_trigger"]):    0.9,  # Attack trigger value compounds each Sneak iteration
        frozenset(["sneak_payoff", "etb_value"]):         0.8,  # Sneak cards enter attacking, so ETBs fire immediately
        frozenset(["evasion_attacker", "bounce_enabler"]): 0.8, # Evasive attacker + bounce = perfect manual loop setup
        frozenset(["evasion_attacker", "attack_trigger"]): 0.7, # Evasive attacker + attack value = compounding returns
        frozenset(["bounce_enabler", "etb_value"]):       0.6,  # Bounce to replay ETBs (value even outside Sneak)
    },

    "TMNT Disappear": {
        # Core loop: have a permanent leave the battlefield (sacrifice, bounce,
        # blink, or die) → Disappear triggers fire → generate tokens/counters.
        # Key insight: ANY permanent leaving counts — sacrifice is just the
        # most controllable method.
        frozenset(["disappear_payoff", "sacrifice_outlet"]):         1.0,  # Core: sac outlet triggers Disappear on demand
        frozenset(["disappear_payoff", "sacrifice_fodder"]):         1.0,  # Core: fodder to feed the sacrifice loop
        frozenset(["disappear_payoff", "leaves_battlefield_payoff"]): 0.9, # Double-trigger on the same leave event
        frozenset(["disappear_payoff", "self_bounce"]):               0.8,  # Self-bounce = repeatable permanent-leaves loop
        frozenset(["sacrifice_outlet", "sacrifice_fodder"]):         0.9,  # Classic sac synergy (applies regardless of Disappear)
        frozenset(["sacrifice_outlet", "leaves_battlefield_payoff"]): 0.8,  # Sac outlet fires any LTB payoff
        frozenset(["sacrifice_fodder", "leaves_battlefield_payoff"]): 0.7,  # Fodder dying triggers LTB payoffs
    },

    "TMNT Alliance": {
        # Core loop: play multiple creatures per turn → each entry triggers
        # Alliance → second trigger per turn escalates effect → go-wide board
        # generates compounding value. Token generators are the most reliable
        # way to hit the second trigger cheaply.
        frozenset(["alliance_payoff", "token_generator"]):       1.0,  # Core: tokens entering directly fire Alliance
        frozenset(["alliance_payoff", "mass_entry"]):            1.0,  # Core: mass entry creates multiple triggers per turn
        frozenset(["alliance_payoff", "creature_entry_trigger"]): 0.9, # Double-triggers on same creature ETB
        frozenset(["alliance_payoff", "board_buff"]):            0.8,  # Alliance builds wide; anthem converts it to damage
        frozenset(["token_generator", "creature_entry_trigger"]): 0.9, # Each token created fires entry triggers
        frozenset(["mass_entry", "creature_entry_trigger"]):     0.9,  # Mass entry fires entry triggers multiple times
        frozenset(["token_generator", "board_buff"]):            0.7,  # Standard go-wide: create tokens + buff them
        frozenset(["mass_entry", "board_buff"]):                 0.7,  # Mass entry + anthem = combat threat
        frozenset(["token_generator", "mass_entry"]):            0.6,  # Both fuel the Alliance trigger requirement
    },
}

# Role weights come from the engine itself (already declared on EngineRole).
# Shared-role edges are intentionally weak: "both create tokens" is
# similarity, not synergy. They mostly exist to break ties when two cards
# already have a complement link.
SHARED_ROLE_WEIGHT = 0.25
IMPLICIT_LINK_WEIGHT = 0.6

# Shared-role edges are only created if BOTH cards hit the role with
# confidence >= this floor. Prevents every low-conf one-shot from flooding
# the graph with weak similarity edges.
SHARED_ROLE_MIN_CONF = 0.60

# Edge pruning threshold. Complement edges are computed on-demand at query
# time (see neighbors()), so the precomputed graph only stores shared-role,
# implicit-link, and tribal edges — all of which are much sparser.
MIN_EDGE_WEIGHT = 0.3

# Cap on reasons stored per edge -- dedupes and caps to keep pickle size
# sane. We don't need every shared-role pairing, just the strongest
# few.
MAX_REASONS_PER_EDGE = 4


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class NodeData:
    """Per-card attributes attached to each NetworkX node."""
    oracle_id: str
    name: str
    score: float
    tier: str
    price_usd: float
    ppr: float
    roles: dict[str, float]                      # role_name -> max confidence
    implicit_events: dict[str, float]            # event_name -> max confidence
    tribal: list[str]                            # tribal match names
    type_line: str
    cmc: float
    set: str
    rarity: str
    color_identity: str = "C"                    # e.g. "G,W" or "C" for colorless


# ---------------------------------------------------------------------------
# Source loading
# ---------------------------------------------------------------------------

def load_sweep_rows(sweep_path: Path) -> list[dict]:
    """Read mutagen_sweep.csv into memory."""
    rows = []
    with open(sweep_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows


def reclassify_rows(
    rows: list[dict], oracle_path: Path, engine: EngineTemplate,
) -> list[tuple[dict, object]]:
    """
    Re-classify the cards in-place (no LLM) to recover the full match
    objects -- the sweep CSV only stores role_name strings, but we need
    confidences and implicit-event matches to build edges.
    """
    print(f"Loading {oracle_path} for reclassification...")
    with open(oracle_path, encoding="utf-8") as f:
        data = json.load(f)
    by_oid = {c["oracle_id"]: c for c in data if c.get("oracle_id")}
    print(f"  Indexed {len(by_oid)} cards by oracle_id")

    MULTI = {"transform", "modal_dfc", "reversible_card", "flip", "split", "adventure", "prepare"}

    def get_oracle_text(c):
        if c.get("layout") in MULTI and "card_faces" in c:
            return " | FACE_BREAK | ".join(
                f.get("oracle_text", "")
                for f in c["card_faces"]
                if f.get("oracle_text")
            )
        return c.get("oracle_text", "") or ""

    def get_type_line(c):
        if "card_faces" in c:
            return " // ".join(f.get("type_line", "") for f in c["card_faces"])
        return c.get("type_line", "") or ""

    out = []
    for row in rows:
        card = by_oid.get(row.get("oracle_id", ""))
        if not card:
            continue
        cls = classify_card(
            row.get("name", ""),
            get_oracle_text(card),
            get_type_line(card),
            engine,
        )
        out.append((row, cls))
    return out


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_graph(
    classified: list[tuple[dict, object]],
    engine: EngineTemplate,
    min_tier: str = "C",
) -> nx.Graph:
    """
    Build the weighted synergy graph. One pass to create nodes, then
    inverted indices (role -> [cards], event -> [cards], tribal -> [cards])
    so we can generate edges without an O(n²) card-pair loop.
    """
    tier_rank = {"noise": 0, "C": 1, "B": 2, "A": 3, "S": 4, "": 0}
    floor = tier_rank[min_tier]
    pair_map = COMPLEMENTARY_PAIRS.get(engine.name, {})
    role_weight_map = {r.name: r.weight for r in engine.roles}
    event_weight_map = {e.name: e.weight for e in engine.implicit_events}

    G = nx.Graph()

    # --- Nodes ---
    node_count = 0
    role_index: dict[str, list[tuple[str, float]]] = defaultdict(list)
    event_index: dict[str, list[tuple[str, float]]] = defaultdict(list)
    tribal_index: dict[str, list[str]] = defaultdict(list)

    for row, cls in classified:
        if tier_rank.get(cls.tier, 0) < floor:
            continue

        oid = row.get("oracle_id", "")
        if not oid or oid in G:
            continue

        # Collapse multi-match per role into max confidence per role_name
        role_conf: dict[str, float] = {}
        for m in cls.roles:
            cur = role_conf.get(m.role_name, 0.0)
            if m.confidence > cur:
                role_conf[m.role_name] = m.confidence

        event_conf: dict[str, float] = {}
        for m in cls.implicit_event_matches:
            key = m.role_name.replace("implicit:", "")
            cur = event_conf.get(key, 0.0)
            if m.confidence > cur:
                event_conf[key] = m.confidence

        tribal_names = [m.role_name for m in cls.tribal_matches]

        def _f(key, default=0.0):
            v = row.get(key, "")
            try:
                return float(v) if v != "" else default
            except (TypeError, ValueError):
                return default

        node = NodeData(
            oracle_id=oid,
            name=row.get("name", ""),
            score=_f("score"),
            tier=cls.tier,
            price_usd=_f("price_usd"),
            ppr=_f("ppr"),
            roles=role_conf,
            implicit_events=event_conf,
            tribal=tribal_names,
            type_line=row.get("type_line", ""),
            cmc=_f("cmc"),
            set=row.get("set", ""),
            rarity=row.get("rarity", ""),
            color_identity=row.get("color_identity", "C"),
        )
        G.add_node(oid, data=node)
        node_count += 1

        # Populate inverted indices
        for rname, rconf in role_conf.items():
            role_index[rname].append((oid, rconf))
        for ename, econf in event_conf.items():
            event_index[ename].append((oid, econf))
        for tname in tribal_names:
            tribal_index[tname].append(oid)

    print(f"Nodes added: {node_count}")
    for rname, lst in sorted(role_index.items(), key=lambda x: -len(x[1])):
        print(f"  role '{rname}': {len(lst)} cards")

    # --- Edges ---
    #
    # Pattern: we never iterate all card-pairs. Instead, for each role we
    # form edges among the cards that fill it (SHARED_ROLE); for each
    # complementary pair we form edges between the two role columns
    # (COMPLEMENT); for each implicit event we link producers to
    # consumers. Edges are accumulated into a dict so multiple evidence
    # sources sum into one weighted edge.
    edge_accum: dict[tuple[str, str], dict] = {}

    def _add_edge(a: str, b: str, weight: float, reason: str):
        if a == b:
            return
        key = (a, b) if a < b else (b, a)
        rec = edge_accum.get(key)
        if rec is None:
            edge_accum[key] = {"weight": weight, "reasons": [reason]}
        else:
            rec["weight"] += weight
            rec["reasons"].append(reason)

    # 1. SHARED_ROLE edges
    # Only link cards where BOTH confidences clear the floor. Without this
    # gate, every 0.3-confidence one-shot becomes a hub node because it
    # shares a role with thousands of other low-confidence cards.
    #
    # For large roles (>500 members), we dynamically raise the confidence
    # floor to prevent O(n²) explosion. A role with 2000 low-conf members
    # would create ~2M edges; raising the floor to 0.75 or 0.80 keeps
    # only the strongest matches and limits to ~100K edges or fewer.
    shared_skipped = 0
    for rname, members in role_index.items():
        w_role = role_weight_map.get(rname, 0.5)
        # Dynamic confidence floor based on role size
        n = len(members)
        if n > 1000:
            floor = 0.80  # Very large role: only top-confidence cards
        elif n > 500:
            floor = 0.70  # Large role: moderately strict
        else:
            floor = SHARED_ROLE_MIN_CONF  # Normal: 0.60
        qualified = [(oid, c) for oid, c in members if c >= floor]
        shared_skipped += len(members) - len(qualified)
        if n > 500:
            print(f"  SHARED_ROLE [{rname}]: {n} members, floor={floor:.2f}, qualified={len(qualified)}")
        for (a_oid, a_conf), (b_oid, b_conf) in combinations(qualified, 2):
            w = w_role * min(a_conf, b_conf) * SHARED_ROLE_WEIGHT
            _add_edge(a_oid, b_oid, w, f"shared:{rname}")
    print(f"SHARED_ROLE: skipped {shared_skipped} low-conf role memberships")

    # 2. COMPLEMENT edges -- COMPUTED ON-DEMAND at query time.
    #
    # Complement pairs create O(|role_a| × |role_b|) candidate edges.
    # For Mutagen, token_gen(1835) × sac_outlet(831) = 1.5M pairs from
    # just ONE of 7 complement pairs. Precomputing these is untenable.
    # Instead, neighbors() computes complement scores at query time by
    # iterating all nodes (~3,829) for each of the seed card's roles —
    # ~27K ops per query, instant.
    #
    # This is architecturally correct: complement edges are a COMPUTED
    # PROPERTY of role overlap, not a DISCOVERED relationship.

    # 3. IMPLICIT_LINK edges (producer -> consumer)
    # Producers are cards filling primary roles. Consumers are cards
    # matching implicit events. To avoid near-complete subgraphs, we
    # restrict implicit edges to cases where the producer fills a role
    # that is COMPLEMENTARY to one of the consumer's roles. This ensures
    # the implicit link adds genuine synergy information beyond what
    # shared-role and complement edges already provide.
    #
    # If the consumer has NO primary roles (pure implicit-event card),
    # we link it to producers that fill key engine roles (the first N
    # roles by weight, capped at 3) to keep the graph useful but sparse.
    #
    # This replaces the old "skip if identical role sets" heuristic which
    # was too weak: it only blocked edges between cards with EXACTLY the
    # same roles, allowing 500K+ edges in Aristocrats and Counters.

    # Build a set of all complement-linked roles for quick lookup
    complement_neighbors: dict[str, set[str]] = defaultdict(set)
    for pair in pair_map:
        roles = list(pair)
        if len(roles) == 2:
            complement_neighbors[roles[0]].add(roles[1])
            complement_neighbors[roles[1]].add(roles[0])

    # Key engine roles (top 3 by weight) as fallback for pure-implicit consumers
    key_roles = sorted(role_weight_map, key=lambda r: -role_weight_map[r])[:3]
    key_role_producers: set[str] = set()
    for kr in key_roles:
        for oid, _ in role_index.get(kr, []):
            key_role_producers.add(oid)

    # Build producer-by-role index for efficient lookup
    role_to_producers: dict[str, set[str]] = defaultdict(set)
    for rname, members in role_index.items():
        for oid, _ in members:
            role_to_producers[rname].add(oid)

    # Cap implicit edges per consumer to prevent hub explosion. When a
    # consumer is eligible for 4000+ producers (e.g., Aristocrats
    # creature_death consumers linking to all sac_outlet + fodder +
    # recursion cards), we only keep the top producers by score.
    IMPLICIT_MAX_PER_CONSUMER = 100

    implicit_created = 0
    implicit_capped = 0
    for event_name, consumers in event_index.items():
        w_event = event_weight_map.get(event_name, 0.5)
        for c_oid, c_conf in consumers:
            c_roles = set(G.nodes[c_oid]["data"].roles.keys()) if c_oid in G else set()

            # Determine which producers this consumer should link to
            if c_roles:
                # Consumer has primary roles — only link to producers in
                # complementary roles
                eligible_producers: set[str] = set()
                for cr in c_roles:
                    for comp_role in complement_neighbors.get(cr, set()):
                        eligible_producers |= role_to_producers.get(comp_role, set())
            else:
                # Pure implicit consumer (no primary roles) — link to key
                # engine role producers only
                eligible_producers = key_role_producers

            eligible_producers.discard(c_oid)

            # Cap: if too many eligible producers, keep only the highest-scoring
            if len(eligible_producers) > IMPLICIT_MAX_PER_CONSUMER:
                scored = []
                for p_oid in eligible_producers:
                    p_score = G.nodes[p_oid]["data"].score if p_oid in G else 0
                    scored.append((p_score, p_oid))
                scored.sort(reverse=True)
                eligible_producers = {oid for _, oid in scored[:IMPLICIT_MAX_PER_CONSUMER]}
                implicit_capped += 1

            for p_oid in eligible_producers:
                w = w_event * c_conf * IMPLICIT_LINK_WEIGHT
                _add_edge(p_oid, c_oid, w, f"implicit:{event_name}")
                implicit_created += 1

    print(f"IMPLICIT_LINK: {implicit_created:,} edges created ({implicit_capped} consumers capped at {IMPLICIT_MAX_PER_CONSUMER})")

    # 4. Optional tribal edges -- same creature type caring/being
    # (lighter weight -- "is a Turtle" is a flavor connection, not a
    # loop link, but worth tracking for Mutagen-era TMNT builds)
    for tname, oids in tribal_index.items():
        if len(oids) < 2:
            continue
        for a_oid, b_oid in combinations(oids, 2):
            _add_edge(a_oid, b_oid, 0.15, f"tribal:{tname}")

    # --- Materialize edges with pruning ---
    # Two-stage filter: (a) drop edges whose summed weight fails the
    # minimum floor, (b) dedupe reasons and cap at MAX_REASONS_PER_EDGE
    # so one edge isn't carrying 50 near-identical 'shared:xxx' tags.
    total_candidates = len(edge_accum)
    kept = 0
    for (a, b), rec in edge_accum.items():
        if rec["weight"] < MIN_EDGE_WEIGHT:
            continue
        seen: list[str] = []
        for r in rec["reasons"]:
            if r in seen:
                continue
            seen.append(r)
            if len(seen) >= MAX_REASONS_PER_EDGE:
                break
        G.add_edge(a, b, weight=round(rec["weight"], 4), reasons=seen)
        kept += 1

    print(f"Candidate edges: {total_candidates:,}  kept (weight >= {MIN_EDGE_WEIGHT}): {kept:,}")
    print(f"Graph: |V|={G.number_of_nodes()} |E|={G.number_of_edges()}")
    if G.number_of_nodes():
        degs = [d for _, d in G.degree()]
        print(f"Degree: min={min(degs)} max={max(degs)} mean={sum(degs)/len(degs):.1f}")
    return G


# ---------------------------------------------------------------------------
# Query API
# ---------------------------------------------------------------------------

def _resolve_name(G: nx.Graph, query: str) -> str | None:
    """Case-insensitive partial match on card name. Returns oracle_id."""
    q = query.lower().strip()
    exact = None
    partial = []
    for oid, attrs in G.nodes(data=True):
        name = attrs["data"].name.lower()
        if name == q:
            exact = oid
            break
        if q in name:
            partial.append((oid, attrs["data"].name))
    if exact:
        return exact
    if len(partial) == 1:
        return partial[0][0]
    if len(partial) > 1:
        print(f"Multiple matches for '{query}':")
        for oid, name in partial[:10]:
            print(f"  - {name}")
        return None
    return None


def neighbors(
    G: nx.Graph, query: str, min_weight: float = 0.5, limit: int = 20,
    engine: EngineTemplate = MUTAGEN_ENGINE, quiet: bool = False,
) -> list[tuple[str, float, list[str]]]:
    """
    Top synergy partners for a card, sorted by total weight descending.

    Merges three score sources:
      1. Precomputed graph edges (shared-role, implicit-link, tribal)
      2. On-demand COMPLEMENT scores — computed by iterating all nodes
         and checking whether the neighbor fills a complementary role.
         This avoids the O(n²) bipartite-product storage problem.

    The complement computation is ~3,800 node iterations × seed's role
    count, which is instantaneous.
    """
    oid = _resolve_name(G, query)
    if oid is None:
        print(f"No match for '{query}'")
        return []
    seed = G.nodes[oid]["data"]
    if not quiet:
        print(f"\n=== Synergies for: {seed.name} (tier {seed.tier}, score {seed.score:.2f}, ${seed.price_usd:.2f}) ===")
        print(f"    Roles:   {sorted(seed.roles.keys())}")
        print(f"    Events:  {sorted(seed.implicit_events.keys())}")
        print(f"    Tribal:  {seed.tribal}")
        print()

    # Step 1: start with precomputed graph edges
    scores: dict[str, dict] = {}
    for nb in G.neighbors(oid):
        w = G[oid][nb]["weight"]
        scores[nb] = {"weight": w, "reasons": list(G[oid][nb]["reasons"])}

    # Step 2: on-demand complement edges
    pair_map = COMPLEMENTARY_PAIRS.get(engine.name, {})
    for pair, bonus in pair_map.items():
        roles = list(pair)
        for i, my_role in enumerate(roles):
            if my_role not in seed.roles:
                continue
            partner_role = roles[1 - i]
            my_conf = seed.roles[my_role]
            reason_tag = f"complement:{my_role}+{partner_role}"
            for nb_oid, nb_attrs in G.nodes(data=True):
                if nb_oid == oid:
                    continue
                nb_data = nb_attrs["data"]
                if partner_role not in nb_data.roles:
                    continue
                w = bonus * min(my_conf, nb_data.roles[partner_role])
                rec = scores.get(nb_oid)
                if rec:
                    # Avoid double-counting if seed fills BOTH roles in
                    # the same pair (like Chatterfang with token+sac)
                    if reason_tag not in rec["reasons"]:
                        rec["weight"] += w
                        rec["reasons"].append(reason_tag)
                else:
                    scores[nb_oid] = {"weight": w, "reasons": [reason_tag]}

    # Step 3: filter, sort, display
    edges = [
        (nb, rec["weight"], rec["reasons"])
        for nb, rec in scores.items()
        if rec["weight"] >= min_weight
    ]
    edges.sort(key=lambda x: -x[1])

    if not quiet:
        print(f"{'Neighbor':<40}  {'tier':<5}  {'score':>6}  {'$':>6}  {'weight':>6}  reasons")
        print("-" * 130)
        for nb_oid, w, reasons in edges[:limit]:
            nb = G.nodes[nb_oid]["data"]
            seen = []
            for r in reasons:
                if r not in seen:
                    seen.append(r)
                if len(seen) >= MAX_REASONS_PER_EDGE:
                    break
            r_str = ", ".join(seen)[:70]
            print(f"  {nb.name[:38]:<40}  {nb.tier:<5}  {nb.score:>6.2f}  {nb.price_usd:>6.2f}  {w:>6.2f}  {r_str}")
    return edges[:limit]


# ---------------------------------------------------------------------------
# Human-friendly role labels for display
# ---------------------------------------------------------------------------

ROLE_LABELS: dict[str, str] = {
    # Mutagen
    "token_generation":      "Token Generation",
    "sacrifice_outlet":      "Sacrifice Outlets",
    "counter_placement":     "Counter Placement",
    "counter_amplification": "Counter Amplification",
    "counter_payoff":        "Counter Payoffs",
    "artifact_synergy":      "Artifact Synergy",
    # Landfall
    "landfall_payoff":       "Landfall Payoffs",
    "extra_land_drop":       "Extra Land Drops",
    "land_ramp":             "Land Ramp",
    "land_bounce":           "Land Bounce / Replay",
    "land_sacrifice":        "Land Sacrifice",
    # Lifegain
    "lifegain_payoff":       "Lifegain Payoffs",
    "lifegain_trigger":      "Lifegain Triggers",
    "lifelink_source":       "Lifelink Sources",
    "lifegain_doubler":      "Lifegain Doublers",
    "life_converter":        "Life Converters",
    # +1/+1 Counters
    "proliferate":           "Proliferate",
    "counter_mover":         "Counter Movers",
    # Aristocrats
    "sac_outlet":            "Sacrifice Outlets",
    "death_payoff":          "Death Payoffs",
    "fodder_generation":     "Fodder Generation",
    "recursion":             "Recursion",
    "drain_finisher":        "Drain / Finisher",
    # Tokens
    "token_producer":        "Token Producers",
    "anthem":                "Anthems / Buffs",
    "go_wide_payoff":        "Go-Wide Payoffs",
    "token_finisher":        "Token Finishers",
    "token_synergy":         "Token Synergy",
    # Spellslinger
    "spell_payoff":          "Spell Payoffs",
    "spell_copy":            "Spell Copy",
    "spell_cost_reduction":  "Cost Reduction",
    "spell_recursion":       "Spell Recursion",
    "spell_draw":            "Spell Draw / Selection",
    # Reanimator
    "reanimation":           "Reanimation",
    "self_mill":             "Self-Mill",
    "discard_enabler":       "Discard Enablers",
    "reanimate_target":      "Reanimate Targets",
    "graveyard_payoff":      "Graveyard Payoffs",
    # Blink
    "blink_enabler":         "Blink Enablers",
    "etb_payoff":            "ETB Payoffs",
    "etb_multiplier":        "ETB Multipliers",
    "bounce_enabler":        "Bounce / Self-Bounce",
    "etb_value":             "ETB Value Engines",
    # Energy
    "energy_payoff":         "Energy Payoffs",
    "energy_producer":       "Energy Producers",
    "energy_amplifier":      "Energy Amplifiers",
    "energy_storage":        "Energy Storage",
    "energy_synergy":        "Energy Synergy",
    # Enchantress
    "enchantress_draw":      "Enchantress Draw",
    "constellation_payoff":  "Constellation Payoffs",
    "enchantment_count":     "Enchantment Count",
    "enchantment_recursion": "Enchantment Recursion",
    "aura_synergy":          "Aura Synergy",
    # Mill
    "mill_engine":           "Mill Engines",
    "mill_payoff":           "Mill Payoffs",
    "mill_amplifier":        "Mill Amplifiers",
    "self_mill":             "Self-Mill",
    "graveyard_hate":        "Graveyard Hate",
    # Voltron
    "equipment_synergy":     "Equipment Synergy",
    "aura_buff":             "Aura Buffs",
    "voltron_protection":    "Voltron Protection",
    "voltron_evasion":       "Voltron Evasion",
    "attach_payoff":         "Attach Payoffs",
    # Artifacts
    "artifact_payoff":       "Artifact Payoffs",
    "artifact_cost_reduction": "Artifact Cost Reduction",
    "artifact_generation":   "Artifact Token Generation",
    "artifact_recursion":    "Artifact Recursion",
    "artifact_sacrifice":    "Artifact Sacrifice",
    # Infect
    "poison_delivery":       "Poison Delivery",
    "infect_pump":           "Infect Pump",
    "poison_payoff":         "Poison Payoffs",
    "infect_evasion":        "Infect Evasion",
    # Superfriends
    "planeswalker_payoff":   "Planeswalker Payoffs",
    "loyalty_proliferate":   "Loyalty Proliferate",
    "walker_protection":     "Walker Protection",
    "walker_recursion":      "Walker Recursion",
    "blocker_generation":    "Blocker Generation",
    # SOS Silverquill Repartee
    "repartee_payoff":         "Repartee Payoff",
    "creature_targeting_spell":"Creature-Targeting Spell",
    "prepare_spell":           "Prepare Spell",
    "inkling_tokens":          "Inkling Tokens",
    "creature_protection":     "Creature Protection",
    # SOS Prismari Opus
    "opus_payoff":             "Opus Payoff",
    "spellcast_trigger":       "Spellcast Trigger",
    "spell_mana_boost":        "Spell Mana Boost",
    "x_cost_spell":            "X-Cost Spell",
    "spell_cost_reduction":    "Spell Cost Reduction",
    # SOS Witherbloom Infusion
    "infusion_payoff":         "Infusion Payoff",
    "lifegain_event":          "Lifegain Event",
    "pest_creator":            "Pest Creator",
    # "drain_finisher" already labeled in Aristocrats above
    # "sacrifice_outlet" already labeled in Aristocrats above
    # SOS Lorehold Flashback
    "graveyard_leaves_payoff": "Graveyard Leaves Payoff",
    "flashback_card":          "Flashback Card",
    "graveyard_filler":        "Graveyard Filler",
    "graveyard_cast":          "Graveyard Cast",
    "spirit_tokens":           "Spirit Tokens",
    # SOS Quandrix Increment
    "increment_payoff":        "Increment Payoff",
    # "counter_amplification" already labeled above
    "evasion_granter":         "Evasion Granter",
    "big_mana_spell":          "Big Mana Spell",
    "fractal_tokens":          "Fractal Tokens",
}


def _label(role: str) -> str:
    return ROLE_LABELS.get(role, role.replace("_", " ").title())


# ---------------------------------------------------------------------------
# Grouped neighbors — hub-node-friendly presentation
# ---------------------------------------------------------------------------

def grouped_neighbors(
    G: nx.Graph, query: str,
    per_group: int = 8,
    engine: EngineTemplate = MUTAGEN_ENGINE,
) -> dict[str, list]:
    """
    Synergy partners grouped by relationship type.

    Instead of one flat list where Ashnod's Altar is rank 1,326 behind
    Chatterfang's 2,600 complement edges, this returns categorized groups:

      1. COMPLEMENT groups — one per complement pair the seed participates
         in. "Best Sacrifice Outlets for your Token Generation" surfaces
         Ashnod's Altar at rank 1 within its group.
      2. LOOP TRIGGERS — cards whose implicit-event matches fire when the
         seed card's roles produce engine loop events.
      3. STACKS WITH — shared-role cards that do the same thing (redundancy).
      4. BRIDGE CARDS — cards that fill the seed's role AND a complementary
         role (the glue pieces).

    Returns dict of { group_label: [(name, tier, score, price, weight, conf), ...] }
    and also prints a formatted report.
    """
    oid = _resolve_name(G, query)
    if oid is None:
        print(f"No match for '{query}'")
        return {}
    seed = G.nodes[oid]["data"]

    pair_map = COMPLEMENTARY_PAIRS.get(engine.name, {})

    # =====================================================================
    # Collect per-category neighbor lists
    # =====================================================================
    # Each category maps to: { oracle_id: (weight, confidence) }
    complement_groups: dict[str, dict[str, tuple[float, float]]] = {}
    shared_groups: dict[str, dict[str, tuple[float, float]]] = {}
    implicit_group: dict[str, tuple[float, float]] = {}  # oid -> (weight, conf)
    tribal_group: dict[str, float] = {}  # oid -> weight
    bridge_cards: dict[str, dict] = {}   # oid -> { roles, confs, score }

    # --- Complement groups ---
    # Keyed by partner_role (not by pair) so that when the seed fills
    # multiple roles that complement the same partner role, we merge
    # into one group using the highest-scoring edge per neighbor.
    # E.g., if seed fills both token_gen and artifact_synergy, and both
    # complement sacrifice_outlet, we show one "Best Sacrifice Outlets"
    # group, not two near-identical ones.
    for pair, bonus in pair_map.items():
        roles = list(pair)
        for i, my_role in enumerate(roles):
            if my_role not in seed.roles:
                continue
            partner_role = roles[1 - i]
            group_key = f"Best {_label(partner_role)} to complement your build"
            my_conf = seed.roles[my_role]

            for nb_oid, nb_attrs in G.nodes(data=True):
                if nb_oid == oid:
                    continue
                nb_data = nb_attrs["data"]
                if partner_role not in nb_data.roles:
                    continue
                nb_conf = nb_data.roles[partner_role]
                w = bonus * min(my_conf, nb_conf)

                grp = complement_groups.setdefault(group_key, {})
                existing = grp.get(nb_oid)
                if existing is None or w > existing[0]:
                    grp[nb_oid] = (w, nb_conf, nb_data.score)

                # Also check if this neighbor is a BRIDGE (fills seed's
                # role AND the partner role)
                if my_role in nb_data.roles:
                    bridge_cards.setdefault(nb_oid, {
                        "roles": set(), "max_conf": 0.0,
                    })
                    bridge_cards[nb_oid]["roles"].add(my_role)
                    bridge_cards[nb_oid]["roles"].add(partner_role)
                    bridge_cards[nb_oid]["max_conf"] = max(
                        bridge_cards[nb_oid]["max_conf"], nb_conf,
                    )

    # --- Shared-role groups (from precomputed graph edges) ---
    for nb in G.neighbors(oid):
        reasons = G[oid][nb].get("reasons", [])
        w = G[oid][nb]["weight"]
        nb_data = G.nodes[nb]["data"]
        for reason in reasons:
            if reason.startswith("shared:"):
                rname = reason.split(":", 1)[1]
                group_key = f"Also does {_label(rname)}"
                grp = shared_groups.setdefault(group_key, {})
                nb_conf = nb_data.roles.get(rname, 0.0)
                existing = grp.get(nb)
                if existing is None or w > existing[0]:
                    grp[nb] = (w, nb_conf, nb_data.score)
            elif reason.startswith("implicit:"):
                ename = reason.split(":", 1)[1]
                nb_conf = nb_data.implicit_events.get(ename, 0.0)
                existing = implicit_group.get(nb)
                if existing is None or w > existing[0]:
                    implicit_group[nb] = (w, nb_conf, nb_data.score)
            elif reason.startswith("tribal:"):
                existing = tribal_group.get(nb)
                if existing is None or w > existing[0]:
                    tribal_group[nb] = (w, nb_data.score)

    # =====================================================================
    # Format and print
    # =====================================================================
    def _fmt_row(nb_oid, w, conf=None, _score=None):
        d = G.nodes[nb_oid]["data"]
        conf_str = f"{conf:.2f}" if conf is not None else "  —"
        ppr_str = f"{d.ppr:.2f}" if d.ppr and d.ppr > 0 else "  —"
        return (d.name, d.tier, d.score, d.price_usd, ppr_str, w, conf_str)

    def _print_table(rows, show_conf=True):
        if show_conf:
            print(f"    {'Name':<36} {'tier':<5} {'score':>6} {'$':>7} {'PPR':>7} {'weight':>7} {'conf':>5}")
            print(f"    {'-'*36} {'-'*5} {'-'*6} {'-'*7} {'-'*7} {'-'*7} {'-'*5}")
        else:
            print(f"    {'Name':<36} {'tier':<5} {'score':>6} {'$':>7} {'PPR':>7} {'weight':>7}")
            print(f"    {'-'*36} {'-'*5} {'-'*6} {'-'*7} {'-'*7} {'-'*7}")
        for name, tier, score, price, ppr, w, conf_s in rows:
            if show_conf:
                print(f"    {name[:36]:<36} {tier:<5} {score:>6.2f} {price:>7.2f} {ppr:>7} {w:>7.2f} {conf_s:>5}")
            else:
                print(f"    {name[:36]:<36} {tier:<5} {score:>6.2f} {price:>7.2f} {ppr:>7} {w:>7.2f}")

    result = {}

    # Header
    print()
    print("=" * 90)
    print(f"  SYNERGY REPORT: {seed.name}")
    print(f"  Tier {seed.tier}  |  Score {seed.score:.2f}  |  ${seed.price_usd:.2f}  |  Roles: {', '.join(_label(r) for r in sorted(seed.roles))}")
    print("=" * 90)

    # --- Bridge cards first (most actionable for deckbuilding) ---
    if bridge_cards:
        print(f"\n  BRIDGE CARDS — fill your role AND a complementary role")
        print(f"  (These are the glue pieces that make the engine work)")
        rows = []
        for nb_oid, info in bridge_cards.items():
            d = G.nodes[nb_oid]["data"]
            # Weight = sum of complement weights for all pairs this card bridges
            total_w = 0.0
            for pair, bonus in pair_map.items():
                proles = list(pair)
                if proles[0] in info["roles"] and proles[1] in info["roles"]:
                    confs = [d.roles.get(r, 0) for r in proles]
                    total_w += bonus * min(confs)
            ppr_str = f"{d.ppr:.2f}" if d.ppr and d.ppr > 0 else "  —"
            role_str = " + ".join(_label(r) for r in sorted(info["roles"]))
            rows.append((d.name, d.tier, d.score, d.price_usd, ppr_str,
                         total_w, role_str))
        rows.sort(key=lambda x: -x[5])
        rows = rows[:per_group]
        print(f"    {'Name':<36} {'tier':<5} {'score':>6} {'$':>7} {'PPR':>7} {'weight':>7}  fills")
        print(f"    {'-'*36} {'-'*5} {'-'*6} {'-'*7} {'-'*7} {'-'*7}  {'-'*45}")
        for name, tier, score, price, ppr, w, role_str in rows:
            print(f"    {name[:36]:<36} {tier:<5} {score:>6.2f} {price:>7.2f} {ppr:>7} {w:>7.2f}  {role_str}")
        result["bridges"] = rows

    # --- Complement groups ---
    for group_key in sorted(complement_groups.keys()):
        grp = complement_groups[group_key]
        # Sort by weight desc, then score desc to break ties
        sorted_items = sorted(grp.items(), key=lambda x: (-x[1][0], -x[1][2]))[:per_group]
        print(f"\n  {group_key}")
        rows = [_fmt_row(oid, w, conf) for oid, (w, conf, _sc) in sorted_items]
        _print_table(rows)
        result[group_key] = rows

    # --- Implicit event (loop trigger) group ---
    if implicit_group:
        sorted_impl = sorted(implicit_group.items(), key=lambda x: (-x[1][0], -x[1][2]))[:per_group]
        print(f"\n  LOOP TRIGGERS — cards that fire when your engine cycles")
        rows = [_fmt_row(oid, w, conf) for oid, (w, conf, _sc) in sorted_impl]
        _print_table(rows)
        result["loop_triggers"] = rows

    # --- Shared-role groups ---
    for group_key in sorted(shared_groups.keys()):
        grp = shared_groups[group_key]
        sorted_items = sorted(grp.items(), key=lambda x: (-x[1][0], -x[1][2]))[:per_group]
        print(f"\n  {group_key}  (redundancy — stacks the same column)")
        rows = [_fmt_row(oid, w, conf) for oid, (w, conf, _sc) in sorted_items]
        _print_table(rows)
        result[group_key] = rows

    # --- Tribal ---
    if tribal_group:
        sorted_trib = sorted(tribal_group.items(), key=lambda x: (-x[1][0], -x[1][1]))[:per_group]
        print(f"\n  TRIBAL — shared creature type")
        rows = [_fmt_row(oid, w) for oid, (w, _sc) in sorted_trib]
        _print_table(rows, show_conf=False)
        result["tribal"] = rows

    print()
    return result


def bridges(
    G: nx.Graph, role_a: str, role_b: str, top_k: int = 20,
) -> list[tuple[str, float]]:
    """Cards that fill BOTH roles -- the glue pieces of an engine."""
    results = []
    for oid, attrs in G.nodes(data=True):
        d = attrs["data"]
        if role_a in d.roles and role_b in d.roles:
            results.append((d.name, d.score, d.tier, d.price_usd, d.ppr,
                            d.roles[role_a], d.roles[role_b]))
    results.sort(key=lambda x: -x[1])
    print(f"\n=== Bridge cards (fill both '{role_a}' AND '{role_b}') ===")
    print(f"{'Name':<40}  {'tier':<5}  {'score':>6}  {'$':>6}  {'PPR':>6}  conf_a  conf_b")
    print("-" * 95)
    for r in results[:top_k]:
        print(f"  {r[0][:38]:<40}  {r[2]:<5}  {r[1]:>6.2f}  {r[3]:>6.2f}  {r[4]:>6.2f}  {r[5]:.2f}    {r[6]:.2f}")
    return results[:top_k]


def cluster(G: nx.Graph, query: str, depth: int = 1, min_weight: float = 1.0) -> nx.Graph:
    """Return k-hop subgraph around a seed card, pruning weak edges."""
    oid = _resolve_name(G, query)
    if oid is None:
        return nx.Graph()
    nodes = {oid}
    frontier = {oid}
    for _ in range(depth):
        next_frontier = set()
        for n in frontier:
            for nb in G.neighbors(n):
                if G[n][nb]["weight"] < min_weight:
                    continue
                if nb not in nodes:
                    next_frontier.add(nb)
        nodes.update(next_frontier)
        frontier = next_frontier
    H = G.subgraph(nodes).copy()
    # Prune edges under min_weight
    to_drop = [(a, b) for a, b in H.edges() if H[a][b]["weight"] < min_weight]
    H.remove_edges_from(to_drop)
    return H


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

GRAPH_PATH = Path("synergy_graph_mutagen.pkl")


def graph_path_for(engine: EngineTemplate) -> Path:
    """Return the pickle path for a given engine's synergy graph."""
    import re
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", engine.name).strip("_").lower()
    return Path(f"synergy_graph_{slug}.pkl")


def sweep_path_for(engine: EngineTemplate) -> Path:
    """Return the sweep CSV path for a given engine."""
    import re
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", engine.name).strip("_").lower()
    path = Path(f"{slug}_sweep.csv")
    # Backward compat for Mutagen
    if not path.exists() and engine.name == "TMNT Mutagen":
        legacy = Path("mutagen_sweep.csv")
        if legacy.exists():
            return legacy
    return path


def save_graph(G: nx.Graph, path: Path = GRAPH_PATH):
    with open(path, "wb") as f:
        pickle.dump(G, f)
    print(f"Saved graph -> {path} ({path.stat().st_size:,} bytes)")


class _RemapMainUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if module == "__main__":
            module = "synergy_graph"
        return super().find_class(module, name)


def load_graph(path: Path = GRAPH_PATH) -> nx.Graph:
    with open(path, "rb") as f:
        return _RemapMainUnpickler(f).load()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_build(engine: EngineTemplate = MUTAGEN_ENGINE):
    """Build the synergy graph for one engine."""
    sweep = sweep_path_for(engine)
    out_path = graph_path_for(engine)

    if not sweep.exists():
        print(f"ERROR: {sweep} not found. Run sweep_engine.py --engine \"{engine.name}\" first.")
        sys.exit(1)

    print(f"\n{'='*80}")
    print(f"  Building graph for: {engine.name}")
    print(f"  Sweep: {sweep}  ->  Graph: {out_path}")
    print(f"{'='*80}")

    print(f"Loading sweep rows from {sweep}...")
    rows = load_sweep_rows(sweep)
    print(f"  {len(rows):,} rows loaded")

    # Filter to scored cards before reclassifying -- saves a lot of time
    rows = [r for r in rows if r.get("tier", "") in ("S", "A", "B", "C")]
    print(f"  {len(rows):,} rows with tier C or better")

    classified = reclassify_rows(rows, Path("oracle_cards.json"), engine)
    print(f"  {len(classified):,} rows reclassified")

    G = build_graph(classified, engine, min_tier="C")
    save_graph(G, out_path)
    return G


def cmd_build_all():
    """Build synergy graphs for all registered engines."""
    for name, engine in ALL_ENGINES.items():
        sweep = sweep_path_for(engine)
        if not sweep.exists():
            print(f"\nSKIPPING {name}: no sweep file at {sweep}")
            continue
        cmd_build(engine)


def cmd_query(name: str, engine: EngineTemplate = MUTAGEN_ENGINE):
    path = graph_path_for(engine)
    G = load_graph(path)
    grouped_neighbors(G, name, engine=engine)


def cmd_bridges_cli(role_a: str, role_b: str, engine: EngineTemplate = MUTAGEN_ENGINE):
    path = graph_path_for(engine)
    G = load_graph(path)
    bridges(G, role_a, role_b)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        print("\nCommands:")
        print("  build [engine_name]     Build graph for one engine (default: TMNT Mutagen)")
        print("  build-all               Build graphs for ALL engines with sweep files")
        print("  query <card_name>       Query synergy partners")
        print("  bridges <role_a> <role_b>  Find bridge cards")
        print(f"\nAvailable engines: {', '.join(ALL_ENGINES.keys())}")
        return

    cmd = argv[1]

    if cmd == "build":
        engine_name = " ".join(argv[2:]) if len(argv) > 2 else MUTAGEN_ENGINE.name
        engine = ALL_ENGINES.get(engine_name)
        if engine is None:
            # Case-insensitive match
            engine = next(
                (e for k, e in ALL_ENGINES.items() if k.lower() == engine_name.lower()),
                None,
            )
        if engine is None:
            print(f"Unknown engine: {engine_name}")
            print(f"Available: {', '.join(ALL_ENGINES.keys())}")
            sys.exit(1)
        G = cmd_build(engine)
    elif cmd == "build-all":
        cmd_build_all()
    elif cmd == "query":
        cmd_query(" ".join(argv[2:]))
    elif cmd == "bridges":
        cmd_bridges_cli(argv[2], argv[3])
    else:
        print(f"Unknown command: {cmd}")
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
