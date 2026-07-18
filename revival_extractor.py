#!/usr/bin/env python3
"""
revival_extractor.py — v1 revival watchlist generator (PPR/synergy track).

Given a NEW SET, emit a ranked watchlist of cheap, eternal-playable OLD cards
that gain meaningful new synergy support from that set — each row carrying the
new card(s) responsible, the edge reasons, a FRESH price, and a revival-strength
score.

READ-ONLY. Touches no sealed-pipeline code. Imports `synergy_graph` and
`role_taxonomy` for their constants and the generic classifier; does not modify
them and does not depend on `build_graph` being refactored.

-----------------------------------------------------------------------------
WHY THIS RE-IMPLEMENTS THE EDGE RULES (grounding addendum §1)
-----------------------------------------------------------------------------
The synergy signal is NOT fully contained in the stored graph edges. The pickled
graphs store only SHARED_ROLE, IMPLICIT_LINK and TRIBAL edges. COMPLEMENT edges
— `token_generation <-> sacrifice_outlet` and friends, i.e. the project's own
headline revival relationships — are never stored; they are computed on demand
inside `synergy_graph.neighbors()` (synergy_graph.py:793-820, and the build_graph
comment at :606-612 explaining why precomputing them is untenable).

Two consequences drive this module's design:

  1. A "shared roles / shared events" proxy would flag similarity (two token
     makers) and MISS every complement revival — the actual signal. So we
     replicate all three real rules explicitly, with each engine's own weights
     and floors.

  2. We do NOT inject a temp node into `neighbors()` and call it as-is:
     neighbors() Step 1 reads STORED edges (:787-791), which a freshly injected
     node has none of. That path would capture complements only and silently
     drop shared-role and implicit.

Replicated rules (line cites reconciled against the committed synergy_graph.py):
  * SHARED_ROLE   :572-599   w = role_weight * min(c_a, c_b) * SHARED_ROLE_WEIGHT
                             (:597), with the dynamic confidence floor by role
                             size (:584-591).
  * IMPLICIT_LINK :613-693   producer -> consumer, restricted to COMPLEMENTARY
                             roles (eligibility :663-676).  w = event_weight *
                             consumer_conf * IMPLICIT_LINK_WEIGHT (:689).
                             (The weight uses the CONSUMER's confidence only.)
                             Per-consumer cap IMPLICIT_MAX_PER_CONSUMER (:654),
                             applied :678-686 with scored.sort(reverse=True)
                             at :684.
  * TRIBAL        :695-702   flat 0.15 per shared tribal name.
  * COMPLEMENT    :793-820   w = bonus * min(my_conf, partner_conf) (:809),
                             deduped per reason tag exactly as neighbors() does.

Composition mirrors the pipeline: the three BUILD rules accumulate and are pruned
at MIN_EDGE_WEIGHT (as build_graph does at :711-712, in the :704-712 block);
COMPLEMENT is then added on
top (as neighbors() does at query time); the total is filtered at --min-weight.

-----------------------------------------------------------------------------
RATIFIED DEVIATIONS FROM THE PIPELINE (Brief A §6 — intentional, not drift)
-----------------------------------------------------------------------------
  1. DIRECTION-B CAP = SATURATION SUPPRESSION. build_graph caps a consumer at
     its top-100 producers BY NODE SCORE (:678-686). In Direction B the new card
     is a candidate producer, and classify_card yields an engine-fit score on a
     different scale from the stored node `score`, so an exact top-100 cutoff is
     not computable. We instead suppress the Direction-B edge when the consumer
     already has >= IMPLICIT_MAX_PER_CONSUMER eligible producers. A consumer
     served by 100+ producers is not meaningfully revived by one more.
     Deliberately conservative: slightly stricter than build_graph's exact cut,
     which would keep a new producer beating the 100th-ranked. Precision-
     favouring, which is what a top-20 signal wants. (Direction A — where the
     new card is the CONSUMER and the producers are real scored nodes — applies
     the exact cap and the exact tie-break instead.)
  2. NO ALIASING MUTATION. synergy_graph.py:674 assigns
     `eligible_producers = key_role_producers` (an ALIAS) and :676 discards into
     it, permanently shrinking the shared set for every later pure-implicit
     consumer. We copy instead. The module is deliberately MORE correct than the
     code it replicates; the upstream bug is Brief B's. [defect (a)]
  3. SORTED FROZENSET ITERATION. COMPLEMENTARY_PAIRS keys are frozensets, so
     list(pair) leaks PYTHONHASHSEED into emitted reason order. We use
     sorted(pair). Required for byte-identical reruns. [defect (c)]

DEFERRED, NOT FIXED — known inflation caveat on the v1 read [defect (b)]:
  We reproduce neighbors()' both-roles dedupe guard (:812-818) including its
  defect. A card filling BOTH roles of a complementary pair emits
  `complement:A+B` and `complement:B+A`; these are different tags, so the
  `reason_tag not in reasons` guard never fires for that case and the weight is
  counted twice. This inflates dual-role cards (Chatterfang-like) in BOTH the
  pipeline and this module. Deliberately NOT fixed here: it spans both, so
  fixing it in isolation would create a divergence Brief B must reconcile.

-----------------------------------------------------------------------------
KNOWN v1 LIMITATIONS (also emitted in the output header)
-----------------------------------------------------------------------------
  * RECALL CEILING: bounded to the 24 archetype themes. A revival in an
    uncovered archetype is invisible to v1. Known ceiling, not a bug.
  * Symbolic only — no LLM. Multi-step and thematic synergies are missed.
  * Node `price_usd`/`ppr` are STALE (April Gen4) and are ignored entirely;
    every candidate is re-priced from the price_history archive (column `usd`).
  * IMPLICIT_LINK cap: applied in BOTH directions — exactly in Direction A, as
    saturation suppression in Direction B. See RATIFIED DEVIATIONS (1) above.
  * Dual-role complement double-count [defect (b)] is reproduced, not fixed.
    See the DEFERRED note above.
  * Revival strength is the unscaled aggregate of new-edge weight (kickoff §4B's
    "optionally scaled by the new card's score" is deliberately NOT taken in v1 —
    it would add an untuned knob).
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import role_taxonomy as rt
import synergy_graph as sg

# --------------------------------------------------------------------------
# Constants reused from the pipeline (never redefined — imported by reference)
# --------------------------------------------------------------------------
SHARED_ROLE_WEIGHT = sg.SHARED_ROLE_WEIGHT          # 0.25
IMPLICIT_LINK_WEIGHT = sg.IMPLICIT_LINK_WEIGHT      # 0.6
SHARED_ROLE_MIN_CONF = sg.SHARED_ROLE_MIN_CONF      # 0.60
MIN_EDGE_WEIGHT = sg.MIN_EDGE_WEIGHT                # 0.3
COMPLEMENTARY_PAIRS = sg.COMPLEMENTARY_PAIRS
TRIBAL_EDGE_WEIGHT = 0.15                           # synergy_graph.py:702
IMPLICIT_MAX_PER_CONSUMER = 100                     # synergy_graph.py:654

ETERNAL_FORMATS = ("modern", "pioneer", "commander")

# Evidence rows kept per watchlist entry. Emission size only — every source is
# summed into revival_strength regardless, and the full count is reported as
# `responsible_new_card_count`.
MAX_SOURCES_PER_ROW = 10

# Largest --concentration-k we retain per-edge weights for.
MAX_CONCENTRATION_K = 10

METRICS = ("sum", "lift", "concentration")


def _push_top_k(heap: list, value: float, k: int) -> None:
    """Maintain the k largest values seen, as a sorted-descending list."""
    if len(heap) < k:
        heap.append(value)
        heap.sort(reverse=True)
    elif value > heap[-1]:
        heap[-1] = value
        heap.sort(reverse=True)


def top_k_jaccard(rows_a: list[dict], rows_b: list[dict], k: int = 20) -> float:
    """
    Jaccard overlap of two watchlists' top-k oracle_ids (Brief C §5 test 2).

    A hubness metric ranks intrinsic connectivity, so its top-k is largely the
    same whichever set you call "new" -> high overlap. A genuine revival metric
    is set-specific -> low overlap.
    """
    a = {r["oracle_id"] for r in rows_a[:k]}
    b = {r["oracle_id"] for r in rows_b[:k]}
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)

# Same tier ladder / floor build_graph applies to nodes (synergy_graph.py:475-476,
# applied at :490)
TIER_RANK = {"noise": 0, "C": 1, "B": 2, "A": 3, "S": 4, "": 0}

# Canonical DFC-safe layouts, per the scryfall-data skill. The nested copies in
# synergy_graph.py:432/441, sweep_engine.py, validate_3_synergies.py and
# calibrate_mutagen.py are duplicated and narrower; we deliberately do not import
# them (grounding addendum §3).
MULTI_FACE_LAYOUTS = {
    "transform", "modal_dfc", "reversible_card", "double_faced_token",
    "art_series", "flip", "split", "adventure", "prepare",
}


def get_oracle_text(card: dict) -> str:
    """DFC-safe oracle text (scryfall-data skill canonical version)."""
    if card.get("layout") in MULTI_FACE_LAYOUTS and "card_faces" in card:
        return " | FACE_BREAK | ".join(
            face.get("oracle_text", "")
            for face in card["card_faces"]
            if face.get("oracle_text")
        )
    return card.get("oracle_text", "") or ""


def get_type_line(card: dict) -> str:
    """DFC-safe type line (scryfall-data skill canonical version)."""
    if "card_faces" in card:
        return " // ".join(face.get("type_line", "") for face in card["card_faces"])
    return card.get("type_line", "") or ""


# --------------------------------------------------------------------------
# Config
# --------------------------------------------------------------------------
@dataclass
class Config:
    target_set: str
    data_root: Path
    price_ceiling: float = 3.0
    price_snapshot_date: str | None = None
    min_weight: float = 0.5
    min_tier: str = "C"
    top_k: int = 20
    limit: int = 200
    exclude_target_set_nodes: bool = True
    # --- Brief C metric knobs -------------------------------------------
    metric: str = "sum"
    prior: float = 1.0            # lift denominator floor (ratio guardrail)
    min_new_support: float = 5.0  # lift: minimum absolute new support to qualify
    baseline_top_n: int = 0       # lift: two-stage budget; 0 = no truncation (default)
    concentration_k: int = 1      # concentration: mean of the top-k edges


# --------------------------------------------------------------------------
# Bulk card data (streaming — default-cards.json is ~550MB)
# --------------------------------------------------------------------------
@dataclass
class BulkIndex:
    """Oracle-level view of the all-prints bulk."""
    printings: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    legalities: dict[str, dict] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    target_cards: list[dict] = field(default_factory=list)   # printings in target set
    target_oids: set[str] = field(default_factory=set)


def _iter_bulk(path: Path):
    """
    Yield card objects from a Scryfall bulk file.

    The bulk is a pretty-printed JSON array (one object per line), so we stream
    it line-by-line to avoid holding ~550MB of parsed JSON in memory. Falls back
    to a whole-file json.load if the layout isn't one-object-per-line.
    """
    ok = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line.startswith("{"):
                continue
            try:
                card = json.loads(line)
            except json.JSONDecodeError:
                continue
            ok = True
            yield card
    if not ok:
        with open(path, encoding="utf-8") as f:
            for card in json.load(f):
                yield card


def load_bulk(path: Path, target_set: str) -> BulkIndex:
    idx = BulkIndex()
    target_set = target_set.lower()
    for card in _iter_bulk(path):
        oid = card.get("oracle_id")
        if not oid:
            continue
        set_code = (card.get("set") or "").lower()
        idx.printings[oid].add(set_code)
        if oid not in idx.legalities:
            # Legalities are oracle-level in Scryfall (identical across
            # printings); first occurrence is sufficient and deterministic
            # because the bulk file is a fixed input.
            idx.legalities[oid] = card.get("legalities", {}) or {}
            idx.names[oid] = card.get("name", "")
        if set_code == target_set:
            idx.target_oids.add(oid)
            if card.get("lang", "en") == "en" and not card.get("digital", False):
                idx.target_cards.append(card)
    return idx


def dedupe_target_cards(cards: list[dict]) -> list[dict]:
    """
    One representative printing per oracle_id, deterministically chosen
    (lowest collector-number-then-scryfall-id), so reruns are byte-identical.
    """
    best: dict[str, dict] = {}
    for c in cards:
        oid = c["oracle_id"]
        key = (str(c.get("collector_number", "")).zfill(6), c.get("id", ""))
        cur = best.get(oid)
        if cur is None or key < cur[0]:
            best[oid] = (key, c)
    return [c for _, (_, c) in sorted(best.items())]


# --------------------------------------------------------------------------
# Fresh prices (grounding addendum §3 — the column is `usd`, NOT `price_usd`)
# --------------------------------------------------------------------------
def load_fresh_prices(db_path: Path,
                      snapshot_date: str | None = None) -> tuple[str, dict[str, float]]:
    """
    Return (snapshot_date, {oracle_id: usd}) for non-null usd only.

    `snapshot_date` pins the snapshot so byte-identical reruns are a STANDING
    gate rather than a same-day coincidence (Brief A §4). Default: the latest
    snapshot in the archive, which changes as the snapshotter runs.
    """
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        if snapshot_date:
            row = con.execute(
                "SELECT 1 FROM price_history WHERE snapshot_date = ? LIMIT 1",
                (snapshot_date,)).fetchone()
            if not row:
                raise SystemExit(
                    f"no rows for --price-snapshot-date {snapshot_date} in "
                    f"{db_path}. Available: " + ", ".join(
                        r[0] for r in con.execute(
                            "SELECT DISTINCT snapshot_date FROM price_history "
                            "ORDER BY snapshot_date DESC LIMIT 10")))
            snapshot = snapshot_date
        else:
            row = con.execute("SELECT MAX(snapshot_date) FROM price_history").fetchone()
            if not row or not row[0]:
                raise RuntimeError(f"price archive {db_path} has no snapshots")
            snapshot = row[0]
        prices = {
            oid: float(usd)
            for oid, usd in con.execute(
                "SELECT oracle_id, usd FROM price_history "
                "WHERE snapshot_date = ? AND usd IS NOT NULL",
                (snapshot,),
            )
        }
    finally:
        con.close()
    return snapshot, prices


# --------------------------------------------------------------------------
# Theme index — the graph's node membership, re-derived after exclusion
# --------------------------------------------------------------------------
@dataclass
class ThemeIndex:
    """
    Everything the three edge rules need, derived from the FILTERED node set.

    All indices are rebuilt from node membership rather than read off the pickle,
    so an exclusion (see `exclude_set`) propagates to the dynamic SHARED_ROLE
    confidence floors, the implicit event/producer indices, the key-role fallback
    set and the tribal index alike — nothing downstream sees an excluded node.
    """
    engine_name: str
    nodes: dict[str, object]
    role_weight: dict[str, float]
    event_weight: dict[str, float]
    pair_map: dict
    role_index: dict[str, list[tuple[str, float]]]
    role_floor: dict[str, float]
    event_index: dict[str, list[tuple[str, float]]]
    tribal_index: dict[str, list[str]]
    role_to_producers: dict[str, set[str]]
    complement_neighbors: dict[str, set[str]]
    key_role_producers: set[str]
    key_roles: list[str]
    excluded: int
    # Direction-B saturation (Brief A §2): consumers already served by
    # >= IMPLICIT_MAX_PER_CONSUMER eligible producers. A new producer cannot
    # meaningfully revive these, and we have no node-comparable score to prove
    # it would displace one of the existing 100+, so we suppress the edge.
    saturated_consumers: set[str] = field(default_factory=set)


def _shared_role_floor(n_members: int) -> float:
    """Dynamic confidence floor by role size (synergy_graph.py:583-590)."""
    if n_members > 1000:
        return 0.80
    if n_members > 500:
        return 0.70
    return SHARED_ROLE_MIN_CONF


def build_theme_index(G, engine, exclude_oids: set[str] | None = None) -> ThemeIndex:
    """
    Build the per-theme index from the graph's nodes, dropping `exclude_oids`
    up front so every derived structure is computed as if those nodes had never
    been ingested.
    """
    exclude_oids = exclude_oids or set()
    nodes: dict[str, object] = {}
    excluded = 0
    for oid, attrs in G.nodes(data=True):
        if oid in exclude_oids:
            excluded += 1
            continue
        nodes[oid] = attrs["data"]

    role_weight = {r.name: r.weight for r in engine.roles}
    event_weight = {e.name: e.weight for e in engine.implicit_events}
    pair_map = COMPLEMENTARY_PAIRS.get(engine.name, {})

    role_index: dict[str, list[tuple[str, float]]] = defaultdict(list)
    event_index: dict[str, list[tuple[str, float]]] = defaultdict(list)
    tribal_index: dict[str, list[str]] = defaultdict(list)
    for oid in sorted(nodes):
        data = nodes[oid]
        for rname, conf in sorted(data.roles.items()):
            role_index[rname].append((oid, conf))
        for ename, conf in sorted(data.implicit_events.items()):
            event_index[ename].append((oid, conf))
        for tname in sorted(set(data.tribal)):
            tribal_index[tname].append(oid)

    role_floor = {r: _shared_role_floor(len(m)) for r, m in role_index.items()}

    role_to_producers: dict[str, set[str]] = defaultdict(set)
    for rname, members in role_index.items():
        for oid, _ in members:
            role_to_producers[rname].add(oid)

    complement_neighbors: dict[str, set[str]] = defaultdict(set)
    for pair in sorted(pair_map, key=lambda p: sorted(p)):
        roles = sorted(pair)   # see score_new_card: frozenset order is unstable
        if len(roles) == 2:
            complement_neighbors[roles[0]].add(roles[1])
            complement_neighbors[roles[1]].add(roles[0])

    # Same expression build_graph uses (:638); Python's stable sort makes the
    # tie-break match engine.roles declaration order exactly.
    key_roles = sorted(role_weight, key=lambda r: -role_weight[r])[:3]
    key_role_producers: set[str] = set()
    for kr in key_roles:
        for oid, _ in role_index.get(kr, []):
            key_role_producers.add(oid)

    # --- Direction-B saturation counts (Brief A §2) -----------------------
    # For each consumer C, count its eligible producers exactly as build_graph
    # does (synergy_graph.py:663-676): the union of role_to_producers over the
    # roles COMPLEMENTARY to C's own roles, or key_role_producers when C is a
    # pure-implicit consumer, minus C itself.
    #
    # Two deliberate differences from the pipeline, both ratified (see the
    # module docstring): we never mutate a shared set (synergy_graph.py:674
    # aliases key_role_producers and :676 discards into it, permanently
    # shrinking it for later consumers — defect (a)), and we memoise by role
    # signature since many consumers share one.
    saturated: set[str] = set()
    pool_by_sig: dict[frozenset, set[str]] = {}
    for c_oid in sorted(oid for oid in nodes if nodes[oid].implicit_events):
        sig = frozenset(nodes[c_oid].roles)
        pool = pool_by_sig.get(sig)
        if pool is None:
            if sig:
                pool = set()
                for cr in sig:
                    for comp_role in complement_neighbors.get(cr, set()):
                        pool |= role_to_producers.get(comp_role, set())
            else:
                pool = set(key_role_producers)   # copy, never alias
            pool_by_sig[sig] = pool
        # build_graph discards the consumer from its OWN eligible set; we do it
        # per consumer so the memoised pool stays shared and unmutated.
        count = len(pool) - (1 if c_oid in pool else 0)
        if count >= IMPLICIT_MAX_PER_CONSUMER:
            saturated.add(c_oid)

    return ThemeIndex(
        engine_name=engine.name, nodes=nodes, role_weight=role_weight,
        event_weight=event_weight, pair_map=pair_map, role_index=dict(role_index),
        role_floor=role_floor, event_index=dict(event_index),
        tribal_index=dict(tribal_index), role_to_producers=dict(role_to_producers),
        complement_neighbors=dict(complement_neighbors),
        key_role_producers=key_role_producers, key_roles=key_roles,
        excluded=excluded, saturated_consumers=saturated,
    )


# --------------------------------------------------------------------------
# The scorer — all three real rules, replicated
# --------------------------------------------------------------------------
def _collapse(matches, strip_prefix: str = "") -> dict[str, float]:
    """Collapse multi-match per role into max confidence (synergy_graph.py:497-509)."""
    out: dict[str, float] = {}
    for m in matches:
        key = m.role_name
        if strip_prefix and key.startswith(strip_prefix):
            key = key[len(strip_prefix):]
        if m.confidence > out.get(key, 0.0):
            out[key] = m.confidence
    return out


def score_new_card(cls, theme: ThemeIndex,
                   exclude_oid: str | None = None) -> dict[str, dict]:
    """
    Score one classified new card against every node in `theme`.

    Returns {node_oracle_id: {"weight": float, "reasons": [str, ...]}} — the
    weight a new-card->node edge WOULD carry, composed exactly as the pipeline
    composes it (build rules pruned at MIN_EDGE_WEIGHT, then complement added).

    `exclude_oid` removes one node from the scoring universe entirely (from
    eligibility sets as well as from the result). It exists for baseline
    computation (Brief C §4), where an EXISTING node Y is re-scored against its
    own theme and must not form an edge to itself — mirroring build_graph's
    `_add_edge` self-edge guard (synergy_graph.py:562-563) and its
    `eligible_producers.discard(c_oid)` (:676).
    """
    new_roles = _collapse(cls.roles)
    new_events = _collapse(cls.implicit_event_matches, "implicit:")
    new_tribal = sorted({m.role_name for m in cls.tribal_matches})

    build: dict[str, dict] = {}

    def add_build(oid: str, w: float, reason: str):
        rec = build.get(oid)
        if rec is None:
            build[oid] = {"weight": w, "reasons": [reason]}
        else:
            rec["weight"] += w
            rec["reasons"].append(reason)

    # --- Rule 1: SHARED_ROLE (synergy_graph.py:573-600) -------------------
    for rname in sorted(new_roles):
        new_conf = new_roles[rname]
        members = theme.role_index.get(rname)
        if not members:
            continue
        floor = theme.role_floor[rname]
        if new_conf < floor:
            continue
        w_role = theme.role_weight.get(rname, 0.5)
        for oid, conf in members:
            if conf < floor or oid == exclude_oid:
                continue
            add_build(oid, w_role * min(new_conf, conf) * SHARED_ROLE_WEIGHT,
                      f"shared:{rname}")

    # --- Rule 2: IMPLICIT_LINK (synergy_graph.py:615-692) -----------------
    # Direction A — the NEW card is the consumer, nodes are the producers.
    # Weight uses the consumer's (= new card's) confidence.
    for ename in sorted(new_events):
        w_event = theme.event_weight.get(ename, 0.5)
        c_conf = new_events[ename]
        if new_roles:
            eligible: set[str] = set()
            for cr in new_roles:
                for comp_role in theme.complement_neighbors.get(cr, set()):
                    eligible |= theme.role_to_producers.get(comp_role, set())
        else:
            eligible = set(theme.key_role_producers)
        eligible.discard(exclude_oid)
        # Cap faithfully replicated here: the producers are real nodes with a
        # comparable `score`. Tie-break matches build_graph exactly — it sorts
        # (score, oid) tuples with reverse=True (synergy_graph.py:684), i.e.
        # score DESCENDING and oid DESCENDING on score ties (Brief A §3).
        if len(eligible) > IMPLICIT_MAX_PER_CONSUMER:
            ranked = sorted(eligible, key=lambda o: (theme.nodes[o].score, o),
                            reverse=True)
            eligible = set(ranked[:IMPLICIT_MAX_PER_CONSUMER])
        for oid in sorted(eligible):
            add_build(oid, w_event * c_conf * IMPLICIT_LINK_WEIGHT,
                      f"implicit:{ename}")

    # Direction B — a NODE is the consumer, the new card is the producer.
    # Weight uses the consumer node's confidence.
    #
    # The per-consumer cap is applied here as SATURATION SUPPRESSION (Brief A
    # §2): build_graph keeps a consumer's top-100 producers by node `score`,
    # but the new card has no node-comparable score to rank against them, so an
    # exact top-100 cutoff is not computable. Instead we suppress the edge when
    # the consumer is already served by >= IMPLICIT_MAX_PER_CONSUMER eligible
    # producers — a consumer with 100+ producers is not meaningfully revived by
    # one more. Ratified as a deliberate, precision-favoring approximation:
    # slightly stricter than build_graph's exact cut (which would keep a new
    # producer that beats the 100th-ranked one).
    if new_roles:
        for ename in sorted(theme.event_index):
            w_event = theme.event_weight.get(ename, 0.5)
            for c_oid, c_conf in theme.event_index[ename]:
                if c_oid == exclude_oid or c_oid in theme.saturated_consumers:
                    continue
                c_roles = theme.nodes[c_oid].roles
                if c_roles:
                    linked = any(
                        nr in theme.complement_neighbors.get(cr, set())
                        for cr in c_roles for nr in new_roles
                    )
                else:
                    # Pure-implicit consumer: links only to key-role producers.
                    linked = any(nr in theme.key_roles for nr in new_roles)
                if linked:
                    add_build(c_oid, w_event * c_conf * IMPLICIT_LINK_WEIGHT,
                              f"implicit:{ename}")

    # --- Rule 3: TRIBAL (synergy_graph.py:697-702) ------------------------
    for tname in new_tribal:
        for oid in theme.tribal_index.get(tname, []):
            if oid == exclude_oid:
                continue
            add_build(oid, TRIBAL_EDGE_WEIGHT, f"tribal:{tname}")

    # --- Build-edge pruning, exactly as build_graph does (:711-712) -------
    scores: dict[str, dict] = {}
    for oid, rec in build.items():
        if rec["weight"] < MIN_EDGE_WEIGHT:
            continue
        seen: list[str] = []
        for r in rec["reasons"]:
            if r not in seen:
                seen.append(r)
            if len(seen) >= sg.MAX_REASONS_PER_EDGE:
                break
        scores[oid] = {"weight": rec["weight"], "reasons": seen}

    # --- Rule 4: COMPLEMENT, added on top exactly as neighbors() does -----
    # (synergy_graph.py:800-820, including the both-roles dedupe guard.)
    for pair in sorted(theme.pair_map, key=lambda p: sorted(p)):
        bonus = theme.pair_map[pair]
        # sorted(), NOT list(): COMPLEMENTARY_PAIRS keys are frozensets, so
        # list(pair) order varies with PYTHONHASHSEED. When a card fills BOTH
        # roles of a pair, that leaks hash randomisation into the emitted
        # reason order and breaks byte-identical reruns.
        roles = sorted(pair)
        if len(roles) != 2:
            continue
        for i, my_role in enumerate(roles):
            if my_role not in new_roles:
                continue
            partner_role = roles[1 - i]
            my_conf = new_roles[my_role]
            reason_tag = f"complement:{my_role}+{partner_role}"
            for oid, partner_conf in theme.role_index.get(partner_role, []):
                if oid == exclude_oid:
                    continue
                w = bonus * min(my_conf, partner_conf)
                rec = scores.get(oid)
                if rec:
                    if reason_tag not in rec["reasons"]:
                        rec["weight"] += w
                        rec["reasons"].append(reason_tag)
                else:
                    scores[oid] = {"weight": w, "reasons": [reason_tag]}

    return scores


def _strength_limitation(metric: str) -> str:
    """
    The strength caveat is metric-specific. Emitting the raw-sum text under
    --metric lift/concentration would ship a false self-description in the
    artifact header — the same defect class as the stale cap disclaimer fixed
    in 74de233, so it is pinned by a test.
    """
    if metric == "lift":
        return ("Revival strength is baseline-relative lift, new_support / "
                "(baseline_support + PRIOR). MEASURED CAVEAT: lift is heavily "
                "QUANTIZED — numerator and denominator collapse onto a small set "
                "of role/complement configurations, so scores form discrete "
                "plateaus and top-20 membership can be decided by the oracle_id "
                "tie-break rather than by the metric. Inspect top_k_edges and "
                "raw_sum_diagnostic before trusting a lift ordering.")
    if metric == "concentration":
        return ("Revival strength is the mean of the top-k strongest individual "
                "(new card -> this card) edges. It deliberately ignores how MANY "
                "new cards contribute, so it rewards one specific strong enabler "
                "over many diffuse touches. Measured correlation with contributing"
                "-card count is ~0.58 over the full candidate set.")
    return ("Revival strength is unscaled aggregate new-edge weight, and is ~0.95 "
            "correlated with the number of contributing new cards — it substantially "
            "measures connectivity, not revival. Complement is ~98.6% of emitted "
            "evidence, so the ranking is complement-driven.")


def _apply_metric(rows: list[dict], cfg: "Config",
                  theme_by_name: dict[str, ThemeIndex]) -> tuple[list[dict], dict]:
    """
    Set `revival_strength` per the selected metric (Brief C §3).

    `raw_sum_diagnostic` is always retained so the ranking shift stays auditable
    and the set-invariance comparison against the old metric is reproducible
    (§6). Rows are not dropped by the metric — a disqualified row (below the
    min-new-support gate) gets strength 0.0 and sinks, rather than vanishing.
    """
    meta = {"metric": cfg.metric}

    if cfg.metric == "sum":
        for r in rows:
            r["revival_strength"] = r["raw_sum_diagnostic"]
        return rows, meta

    if cfg.metric == "concentration":
        k = max(1, min(cfg.concentration_k, MAX_CONCENTRATION_K))
        meta["concentration_k"] = k
        for r in rows:
            edges = r["top_k_edges"][:k]
            r["revival_strength"] = round(sum(edges) / len(edges), 6) if edges else 0.0
        return rows, meta

    # --- lift ------------------------------------------------------------
    # Optional two-stage (§7). MEASURED, correcting this comment's original
    # claim that full-population baseline was "far too heavy": it costs ~15ms
    # per card, ~80s for the whole gated population. Truncation is therefore
    # NOT needed and is off by default, because it cuts by raw sum — the very
    # quantity lift exists to correct for. At the previously-shipped N=500,
    # 0 of the true full-population lift top-20 survived the window.
    #
    # The min-new-support gate is applied BEFORE truncation so the N budget is
    # spent on cards that could actually qualify.
    gated = [r for r in rows if r["raw_sum_diagnostic"] >= cfg.min_new_support]
    gated.sort(key=lambda r: (-r["raw_sum_diagnostic"], r["oracle_id"]))
    scored = gated[:cfg.baseline_top_n] if cfg.baseline_top_n else gated

    print(f"[4/5] lift: baseline for {len(scored)} of {len(rows)} candidates "
          f"({len(gated)} passed the min-new-support gate)", file=sys.stderr)

    chosen = {r["oracle_id"] for r in scored}
    for i, r in enumerate(scored):
        if i and i % 100 == 0:
            print(f"      baseline {i}/{len(scored)}", file=sys.stderr)
        base = 0.0
        for t in r["themes_strengthened"]:
            theme = theme_by_name.get(t["theme"])
            if theme is not None:
                base += baseline_support(r["oracle_id"], theme, cfg.min_weight)
        r["baseline_support"] = round(base, 6)
        r["revival_lift"] = round(
            r["raw_sum_diagnostic"] / (base + cfg.prior), 6)
        r["revival_strength"] = r["revival_lift"]

    for r in rows:
        if r["oracle_id"] not in chosen:
            # Not evaluated: below the gate, or outside the top-N budget.
            r["baseline_support"] = None
            r["revival_lift"] = None
            r["revival_strength"] = 0.0

    meta.update({
        "prior": cfg.prior,
        "min_new_support": cfg.min_new_support,
        "baseline_top_n": cfg.baseline_top_n,
        "passed_min_new_support_gate": len(gated),
        "baseline_evaluated": len(scored),
        "baseline_truncated": bool(cfg.baseline_top_n and len(gated) > cfg.baseline_top_n),
        "truncation_note": (
            f"No truncation: baseline+lift computed for all {len(scored)} "
            f"candidates passing the min-new-support gate."
            if not (cfg.baseline_top_n and len(gated) > cfg.baseline_top_n) else
            f"Baseline+lift computed for the top {len(scored)} candidates by raw "
            f"sum (of {len(gated)} passing the min-new-support gate, {len(rows)} "
            f"total). Cards outside that budget carry revival_strength 0.0 and "
            f"are NOT ranked. This truncation is by RAW SUM, the very quantity "
            f"lift is meant to correct for, so a low-sum/low-baseline card with "
            f"genuinely high lift can be pre-truncated — a known bias of the "
            f"two-stage approach (Brief C §7)."
        ),
    })
    return rows, meta


# --------------------------------------------------------------------------
# Baseline support (Brief C §4) — same-scale, via the SAME three-rule scorer
# --------------------------------------------------------------------------
class _Match:
    """Minimal RoleMatch stand-in (score_new_card reads name + confidence)."""
    __slots__ = ("role_name", "confidence")

    def __init__(self, role_name: str, confidence: float):
        self.role_name = role_name
        self.confidence = confidence


class NodeAsCandidate:
    """
    Adapt an existing NodeData into the duck-typed shape `score_new_card`
    expects, so a node can be re-scored against its own theme with the exact
    same rules, weights and floors used for new cards.

    This is what makes `baseline_support` and `new_support` commensurable
    (Brief C §4): both are sums of edge weights incident to Y, produced by one
    scorer. We deliberately do NOT read Y's stored pkl edges — those were built
    pre-neutralisation and include target-set nodes.
    """
    __slots__ = ("roles", "implicit_event_matches", "tribal_matches", "tier")

    def __init__(self, data):
        self.roles = [_Match(r, c) for r, c in sorted(data.roles.items())]
        self.implicit_event_matches = [
            _Match(f"implicit:{e}", c)
            for e, c in sorted(data.implicit_events.items())
        ]
        self.tribal_matches = [_Match(t, 1.0) for t in sorted(set(data.tribal))]
        self.tier = data.tier


def baseline_support(oid: str, theme: ThemeIndex, min_weight: float) -> float:
    """
    Y's synergy connectivity to the EXISTING neutralised graph, on the same
    scale as new_support: the summed weight of the edges Y would form to the
    other nodes of `theme`, under the identical scorer, excluding Y itself and
    applying the same --min-weight edge filter used for new support.
    """
    node = theme.nodes.get(oid)
    if node is None:
        return 0.0
    scores = score_new_card(NodeAsCandidate(node), theme, exclude_oid=oid)
    return sum(rec["weight"] for rec in scores.values()
               if rec["weight"] >= min_weight)


# --------------------------------------------------------------------------
# Engine / graph discovery
# --------------------------------------------------------------------------
def discover_themes(data_root: Path) -> list[tuple[object, Path]]:
    """
    Invert `graph_path_for` over ALL_ENGINES to map each pkl back to its engine
    (grounding addendum §3). Returns [(engine, path)] for graphs present on disk,
    sorted by engine name for determinism.
    """
    found = []
    for _, engine in sorted(rt.ALL_ENGINES.items(), key=lambda kv: kv[1].name):
        path = data_root / sg.graph_path_for(engine).name
        if path.exists():
            found.append((engine, path))
    return found


# --------------------------------------------------------------------------
# Main extraction
# --------------------------------------------------------------------------
def extract(cfg: Config) -> dict:
    bulk_path = cfg.data_root / "default-cards.json"
    price_path = cfg.data_root / "price_history.sqlite"
    for p in (bulk_path, price_path):
        if not p.exists():
            raise SystemExit(
                f"missing required input: {p}\n"
                f"Pass --data-root pointing at the checkout holding the "
                f"gitignored artifacts (pkls, bulk, price archive)."
            )

    themes = discover_themes(cfg.data_root)
    if not themes:
        raise SystemExit(f"no synergy_graph_*.pkl found under {cfg.data_root}")

    print(f"[1/5] loading bulk {bulk_path.name} (streaming)...", file=sys.stderr)
    bulk = load_bulk(bulk_path, cfg.target_set)
    new_cards = dedupe_target_cards(bulk.target_cards)
    if not new_cards:
        raise SystemExit(
            f"no cards with set == '{cfg.target_set}' in {bulk_path.name}. "
            f"The bulk may predate the set — refresh it before running."
        )
    print(f"      target set '{cfg.target_set}': {len(new_cards)} unique oracle_ids",
          file=sys.stderr)

    print(f"[2/5] reading fresh prices from {price_path.name}...", file=sys.stderr)
    snapshot_date, prices = load_fresh_prices(price_path, cfg.price_snapshot_date)
    print(f"      snapshot {snapshot_date}: {len(prices)} priced oracle_ids",
          file=sys.stderr)

    exclude = bulk.target_oids if cfg.exclude_target_set_nodes else set()

    # oid -> aggregated record
    agg: dict[str, dict] = {}
    theme_meta: list[dict] = []
    contaminated_total = 0

    theme_by_name: dict[str, ThemeIndex] = {}
    for engine, path in themes:
        G = sg.load_graph(path)
        theme = build_theme_index(G, engine, exclude)
        # Keep the index (not the nx graph) resident: the baseline stage
        # re-scores candidate nodes against these same neutralised indices.
        theme_by_name[engine.name] = theme
        del G
        contaminated_total += theme.excluded
        theme_meta.append({
            "theme": engine.name,
            "graph": path.name,
            "nodes_after_exclusion": len(theme.nodes),
            "target_set_nodes_removed": theme.excluded,
            "has_complement_block": bool(theme.pair_map),
            "complement_pairs": len(theme.pair_map),
        })
        print(f"[3/5] {engine.name:42s} nodes={len(theme.nodes):6d} "
              f"removed={theme.excluded:3d} pairs={len(theme.pair_map)}",
              file=sys.stderr)

        floor = TIER_RANK[cfg.min_tier]
        for card in new_cards:
            cls = rt.classify_card(
                card.get("name", ""), get_oracle_text(card),
                get_type_line(card), engine,
            )
            if TIER_RANK.get(cls.tier, 0) < floor:
                continue
            for oid, rec in score_new_card(cls, theme).items():
                if rec["weight"] < cfg.min_weight:
                    continue
                slot = agg.setdefault(
                    oid, {"weight": 0.0, "themes": {}, "sources": {}, "edges": []})
                slot["weight"] += rec["weight"]
                # Bounded top-k of INDIVIDUAL (new_card -> Y) edge weights, for
                # the concentration metric. One entry per (new card, theme) —
                # i.e. a real edge, not a per-card sum across themes.
                _push_top_k(slot["edges"], rec["weight"], MAX_CONCENTRATION_K)
                slot["themes"][engine.name] = round(
                    slot["themes"].get(engine.name, 0.0) + rec["weight"], 6)
                key = card.get("name", "")
                src = slot["sources"].setdefault(
                    key, {"new_card": key, "theme": engine.name,
                          "weight": 0.0, "reasons": []})
                src["weight"] = round(src["weight"] + rec["weight"], 6)
                for r in rec["reasons"]:
                    if r not in src["reasons"]:
                        src["reasons"].append(r)

    # --- Candidate filter (kickoff §4C, with the redundant reprint bullet
    # --- collapsed into the single "no printing in the target set" predicate)
    print(f"[4/5] filtering {len(agg)} touched nodes...", file=sys.stderr)
    rejects = defaultdict(int)
    rows = []
    for oid, slot in agg.items():
        if cfg.target_set.lower() in bulk.printings.get(oid, set()):
            rejects["printed_in_target_set"] += 1
            continue
        legal = bulk.legalities.get(oid, {})
        formats = sorted(f for f in ETERNAL_FORMATS if legal.get(f) == "legal")
        if not formats:
            rejects["not_eternal_playable"] += 1
            continue
        usd = prices.get(oid)
        if usd is None:
            rejects["no_fresh_price"] += 1
            continue
        if usd >= cfg.price_ceiling:
            rejects["above_price_ceiling"] += 1
            continue
        sources = sorted(slot["sources"].values(),
                         key=lambda s: (-s["weight"], s["new_card"], s["theme"]))
        # Emission cap on the evidence list (output size only — the full set is
        # already summed into revival_strength). The count is kept so a reader
        # can see how many new cards contributed.
        n_sources = len(sources)
        sources = sources[:MAX_SOURCES_PER_ROW]
        rows.append({
            "oracle_id": oid,
            "name": bulk.names.get(oid, ""),
            # Placeholder: set by the metric stage below. Always accompanied by
            # raw_sum_diagnostic so a ranking shift is auditable (Brief C §6).
            "revival_strength": round(slot["weight"], 6),
            "raw_sum_diagnostic": round(slot["weight"], 6),
            "strongest_edge": round(slot["edges"][0], 6) if slot["edges"] else 0.0,
            "top_k_edges": [round(e, 6) for e in slot["edges"]],
            "themes_strengthened": [
                {"theme": t, "weight": w}
                for t, w in sorted(slot["themes"].items(), key=lambda kv: (-kv[1], kv[0]))
            ],
            "responsible_new_cards": sources,
            "responsible_new_card_count": n_sources,
            "usd": usd,
            "snapshot_date": snapshot_date,
            "formats": formats,
        })

    # --- Metric stage (Brief C §3) ---------------------------------------
    rows, metric_meta = _apply_metric(rows, cfg, theme_by_name)

    # Deterministic: descending strength, ties broken by oracle_id.
    rows.sort(key=lambda r: (-r["revival_strength"], r["oracle_id"]))

    no_complement = [m["theme"] for m in theme_meta if not m["has_complement_block"]]
    header = {
        "generated_by": "revival_extractor.py v1",
        "target_set": cfg.target_set,
        "price_snapshot_date": snapshot_date,
        "price_snapshot_pinned": bool(cfg.price_snapshot_date),
        "metric": metric_meta,
        "price_ceiling_usd": cfg.price_ceiling,
        "min_edge_weight": cfg.min_weight,
        "min_tier": cfg.min_tier,
        "themes_scored": len(theme_meta),
        "recall_ceiling": (
            f"Recall is bounded to the {len(theme_meta)} archetype themes on disk. "
            "A revival in an uncovered archetype is invisible to v1. "
            "Known ceiling, not a bug."
        ),
        "themes_without_complement_block": no_complement,
        "complement_note": (
            "All themes have a COMPLEMENTARY_PAIRS block."
            if not no_complement else
            "Themes listed in themes_without_complement_block yield "
            "shared-role + implicit edges only."
        ),
        "target_set_node_exclusion": {
            "enabled": cfg.exclude_target_set_nodes,
            "nodes_removed": contaminated_total,
            "note": (
                f"{contaminated_total} '{cfg.target_set}' nodes removed from the "
                "scoring universe; role/event/tribal/producer indices and the "
                "dynamic SHARED_ROLE confidence floors were recomputed from the "
                f"filtered node set, so the graphs are scored as pre-{cfg.target_set}. "
                "Removal and recompute are deterministic."
            ),
        },
        "price_source": (
            "price_history.sqlite column `usd` at the latest snapshot_date. "
            "Node price_usd/ppr are stale April Gen4 values and are ignored."
        ),
        "limitations": [
            "Symbolic only (no LLM); multi-step and thematic synergies are missed.",
            "IMPLICIT_LINK per-consumer cap IS applied in both directions: exactly "
            "when the new card is the consumer, and as saturation suppression "
            "(consumer already has >= 100 eligible producers) when the new card is "
            "the producer, since it has no node-comparable score to rank against "
            "them. Ratified, deliberately stricter than build_graph's exact top-100 "
            "cut. NOTE: on the current graphs ~99.6% of consumers are saturated, so "
            "Direction-B implicit edges are near-eliminated rather than merely "
            "capped; the pipeline would still create 100 per consumer.",
            "KNOWN INFLATION, deferred: a card filling BOTH roles of a complementary "
            "pair is counted twice (tags 'complement:A+B' and 'complement:B+A' both "
            "pass the dedupe guard). Reproduced from neighbors() rather than fixed, "
            "so pipeline and module stay consistent; scoped to Brief B.",
            _strength_limitation(cfg.metric),
        ],
        "candidates_before_filter": len(agg),
        "candidates_after_filter": len(rows),
        "filter_rejections": dict(sorted(rejects.items())),
        # Emission cap: output size only. Ranking, scoring and the filter are
        # computed over the FULL candidate set above; this truncates what is
        # written. Disclosed so a truncated artifact is never mistaken for the
        # full candidate count.
        "emitted_rows": min(cfg.limit, len(rows)) if cfg.limit else len(rows),
        "emission_truncated": bool(cfg.limit and len(rows) > cfg.limit),
    }
    if cfg.limit:
        rows = rows[:cfg.limit]
    return {"header": header, "themes": theme_meta, "watchlist": rows}


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------
def render_table(result: dict, top_k: int) -> str:
    h = result["header"]
    out = []
    out.append("=" * 100)
    out.append(f"REVIVAL WATCHLIST — target set '{h['target_set']}'")
    out.append("=" * 100)
    out.append(f"prices: {h['price_source']}")
    out.append(f"        snapshot {h['price_snapshot_date']}, ceiling "
               f"${h['price_ceiling_usd']:.2f}")
    out.append(f"RECALL CEILING: {h['recall_ceiling']}")
    out.append(f"complement blocks: {h['complement_note']}")
    if h["themes_without_complement_block"]:
        out.append(f"  NO COMPLEMENT BLOCK: {h['themes_without_complement_block']}")
    ex = h["target_set_node_exclusion"]
    out.append(f"exclusion: {ex['note']}")
    for lim in h["limitations"]:
        out.append(f"  limitation: {lim}")
    out.append(f"candidates: {h['candidates_before_filter']} touched -> "
               f"{h['candidates_after_filter']} after filter "
               f"({h['filter_rejections']})")
    if h.get("emission_truncated"):
        out.append(f"NOTE: JSON truncated to the top {h['emitted_rows']} of "
                   f"{h['candidates_after_filter']} candidates (--limit); "
                   f"ranking and filtering ran over all of them.")
    out.append("-" * 100)
    out.append(f"{'#':>3}  {'card':<34} {'$':>6}  {'str':>8}  {'formats':<28} themes")
    out.append("-" * 100)
    for i, r in enumerate(result["watchlist"][:top_k], 1):
        themes = ",".join(t["theme"] for t in r["themes_strengthened"][:2])
        out.append(f"{i:>3}  {r['name'][:34]:<34} {r['usd']:>6.2f}  "
                   f"{r['revival_strength']:>8.2f}  "
                   f"{','.join(r['formats'])[:28]:<28} {themes}")
        for s in r["responsible_new_cards"][:3]:
            out.append(f"       <- {s['new_card'][:40]:<40} "
                       f"[{s['theme']}] {','.join(s['reasons'][:3])}")
    out.append("-" * 100)
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="v1 revival watchlist generator")
    ap.add_argument("--set", dest="target_set", required=True,
                    help="target (new) set code, e.g. msh")
    ap.add_argument("--data-root", default=".", type=Path,
                    help="directory holding synergy_graph_*.pkl, default-cards.json, "
                         "price_history.sqlite (default: cwd)")
    ap.add_argument("--metric", default="sum", choices=METRICS,
                    help="ranking metric: sum (raw, v1), lift (baseline-relative), "
                         "concentration (strongest enabler). Default sum.")
    ap.add_argument("--prior", type=float, default=1.0,
                    help="lift: baseline floor in the denominator (ratio guardrail)")
    ap.add_argument("--min-new-support", type=float, default=5.0,
                    help="lift: minimum absolute new support to qualify")
    ap.add_argument("--baseline-top-n", type=int, default=0,
                    help="lift: compute baseline for only the top N by raw sum "
                         "(0 = all, the default). Truncating is NOT recommended: "
                         "it cuts by raw sum, the very quantity lift corrects for, "
                         "and at N=500 it removed 20/20 of the true lift top-20.")
    ap.add_argument("--concentration-k", type=int, default=1,
                    help="concentration: mean of the top-k strongest edges (default 1)")
    ap.add_argument("--price-ceiling", type=float, default=3.0)
    ap.add_argument("--price-snapshot-date", default=None,
                    help="pin the price snapshot (YYYY-MM-DD) so byte-identical "
                         "reruns are a standing gate; default: latest in archive")
    ap.add_argument("--min-weight", type=float, default=0.5)
    ap.add_argument("--min-tier", default="C", choices=sorted(TIER_RANK))
    ap.add_argument("--top-k", type=int, default=20,
                    help="rows shown in the readable table (default 20)")
    ap.add_argument("--limit", type=int, default=200,
                    help="max rows written to the JSON watchlist; 0 = all. "
                         "Output size only — ranking and filtering always run "
                         "over the full candidate set (default 200)")
    ap.add_argument("--no-exclude-target-set-nodes", action="store_true",
                    help="do NOT remove target-set cards already present as graph "
                         "nodes (leaves the gate contaminated; see --help notes)")
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--table-out", type=Path, default=None)
    args = ap.parse_args(argv)

    cfg = Config(
        target_set=args.target_set.lower(),
        data_root=args.data_root,
        price_ceiling=args.price_ceiling,
        price_snapshot_date=args.price_snapshot_date,
        metric=args.metric,
        prior=args.prior,
        min_new_support=args.min_new_support,
        baseline_top_n=args.baseline_top_n,
        concentration_k=args.concentration_k,
        min_weight=args.min_weight,
        min_tier=args.min_tier,
        top_k=args.top_k,
        limit=args.limit,
        exclude_target_set_nodes=not args.no_exclude_target_set_nodes,
    )
    result = extract(cfg)
    print("[5/5] writing output...", file=sys.stderr)

    payload = json.dumps(result, indent=2, sort_keys=False, ensure_ascii=False)
    table = render_table(result, cfg.top_k)
    if args.json_out:
        args.json_out.write_text(payload + "\n", encoding="utf-8", newline="\n")
    if args.table_out:
        args.table_out.write_text(table + "\n", encoding="utf-8", newline="\n")
    if not args.json_out and not args.table_out:
        print(payload)
    print(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
