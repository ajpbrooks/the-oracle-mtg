"""
The Oracle — Hybrid Regex + LLM Classifier.

Regex-first with LLM fallback. Results are cached permanently in SQLite
keyed on (oracle_id, engine_name, classifier_version), so classification
is paid-for once and shared across all future users. This is the structural
advantage that makes the SaaS unit economics work: classification is a
deterministic function of (card, engine, version), so the cache is safely
cross-user and one classification serves every user forever.

Escalation rules — a card goes to the LLM only if:
  1. regex score == 0 AND oracle text contains replacement-effect markers, OR
  2. regex flagged the result as ambiguous (all matches low-confidence)

Every escalation is logged with its reason so you can audit why the LLM
was invoked and spot bugs where we're escalating unnecessarily.

DO NOT make the cache user-scoped. Ever.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Optional

from role_taxonomy import (
    CardClassification,
    EngineTemplate,
    RoleMatch,
    RoleType,
    _assign_tier,
    _compute_score,
    classify_card,
)
from llm_classifier import CLASSIFIER_VERSION, classify_card_llm


CACHE_DB = Path("llm_cache.sqlite")


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

def _init_cache() -> sqlite3.Connection:
    conn = sqlite3.connect(CACHE_DB)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS classifications (
            oracle_id TEXT NOT NULL,
            engine_name TEXT NOT NULL,
            classifier_version TEXT NOT NULL,
            card_name TEXT NOT NULL,
            source TEXT NOT NULL,  -- 'regex' | 'llm'
            score REAL NOT NULL,
            tier TEXT NOT NULL,
            matches_json TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (oracle_id, engine_name, classifier_version)
        )
        """
    )
    conn.commit()
    return conn


def _rm_to_dict(rm: RoleMatch) -> dict:
    return {
        "role_name": rm.role_name,
        "role_type": rm.role_type.value,
        "confidence": rm.confidence,
        "evidence": rm.evidence,
        "explanation": rm.explanation,
    }


def _dict_to_rm(d: dict) -> RoleMatch:
    return RoleMatch(
        role_name=d["role_name"],
        role_type=RoleType(d["role_type"]),
        confidence=d["confidence"],
        evidence=d["evidence"],
        explanation=d["explanation"],
    )


def _serialize(c: CardClassification) -> str:
    return json.dumps(
        {
            "roles": [_rm_to_dict(r) for r in c.roles],
            "implicit": [_rm_to_dict(r) for r in c.implicit_event_matches],
            "tribal": [_rm_to_dict(r) for r in c.tribal_matches],
            "flags": c.flags,
        }
    )


def _deserialize(
    name: str, oracle_text: str, type_line: str,
    score: float, tier: str, matches_json: str,
) -> CardClassification:
    data = json.loads(matches_json)
    c = CardClassification(card_name=name, oracle_text=oracle_text, type_line=type_line)
    c.score = score
    c.tier = tier
    c.flags = data.get("flags", [])
    c.roles = [_dict_to_rm(d) for d in data["roles"]]
    c.implicit_event_matches = [_dict_to_rm(d) for d in data["implicit"]]
    c.tribal_matches = [_dict_to_rm(d) for d in data["tribal"]]
    return c


def _cache_get(
    oracle_id: str, engine_name: str,
    name: str, oracle_text: str, type_line: str,
) -> Optional[CardClassification]:
    conn = _init_cache()
    try:
        row = conn.execute(
            """
            SELECT score, tier, matches_json FROM classifications
            WHERE oracle_id=? AND engine_name=? AND classifier_version=?
            """,
            (oracle_id, engine_name, CLASSIFIER_VERSION),
        ).fetchone()
        return _deserialize(name, oracle_text, type_line, *row) if row else None
    finally:
        conn.close()


def _cache_put(
    oracle_id: str, engine_name: str, source: str, c: CardClassification,
) -> None:
    conn = _init_cache()
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO classifications
              (oracle_id, engine_name, classifier_version, card_name,
               source, score, tier, matches_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                oracle_id, engine_name, CLASSIFIER_VERSION, c.card_name,
                source, c.score, c.tier, _serialize(c),
            ),
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Escalation decision
# ---------------------------------------------------------------------------

def should_escalate(
    regex_result: CardClassification,
    oracle_text: str,
    engine: EngineTemplate,
) -> tuple[bool, str]:
    """
    Return (should_escalate, reason).

    Escalation rules (per-engine):
      1. regex score == 0 AND oracle text matches any of the engine's
         escalation_markers — the engine is telling us "this is a pattern
         we know our regex layer misses". Always escalate.
      2. regex flagged the result as ambiguous (all matches low-confidence)
         AND the card scored at C tier or above. Noise-tier ambiguous cards
         aren't worth LLM spend — the regex found something but it's weak
         AND the card barely registers, so the LLM is unlikely to promote it
         to a meaningful tier.
    """
    text = oracle_text or ""
    if regex_result.score == 0:
        for marker in engine.escalation_markers:
            if marker.search(text):
                return True, f"regex_missed:{marker.pattern[:40]}"
    if regex_result.is_ambiguous:
        c_min = engine.tier_thresholds[3]  # C tier minimum score
        if regex_result.score >= c_min:
            return True, "regex_ambiguous"
    return False, ""


# ---------------------------------------------------------------------------
# Merge: LLM wins on conflicts, regex keeps non-overlapping finds
# ---------------------------------------------------------------------------

def _merge_results(
    regex: CardClassification, llm: CardClassification, engine: EngineTemplate,
) -> CardClassification:
    merged = CardClassification(
        card_name=llm.card_name,
        oracle_text=llm.oracle_text,
        type_line=llm.type_line,
    )
    llm_roles = {r.role_name for r in llm.roles}
    llm_impl = {r.role_name for r in llm.implicit_event_matches}
    llm_trib = {r.role_name for r in llm.tribal_matches}

    merged.roles = llm.roles + [r for r in regex.roles if r.role_name not in llm_roles]
    merged.implicit_event_matches = (
        llm.implicit_event_matches
        + [r for r in regex.implicit_event_matches if r.role_name not in llm_impl]
    )
    merged.tribal_matches = (
        llm.tribal_matches
        + [r for r in regex.tribal_matches if r.role_name not in llm_trib]
    )
    merged.flags = sorted(set(regex.flags + llm.flags + ["hybrid"]))
    merged.score = _compute_score(merged, engine)
    merged.tier = _assign_tier(merged.score, engine)
    return merged


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def hybrid_classify_batch(
    cards: list[dict],
    engine: EngineTemplate,
    min_tier: str = "C",
    name_key: str = "name",
    oracle_key: str = "oracle_text",
    type_key: str = "type_line",
    id_key: str = "oracle_id",
    use_cache: bool = True,
    dry_run: bool = False,
) -> tuple[list[CardClassification], dict]:
    """
    Drop-in replacement for role_taxonomy.classify_batch() that routes
    each card through hybrid_classify (regex-first, LLM fallback, cached).

    Returns (results, stats) where stats summarizes source counts:
        {"total": N, "cache": N, "regex": N, "llm": N, "skipped": N}
    """
    tier_order = {"S": 4, "A": 3, "B": 2, "C": 1, "noise": 0}
    min_rank = tier_order.get(min_tier, 0)
    stats = {"total": 0, "cache": 0, "regex": 0, "llm": 0, "skipped": 0}

    errors = []
    results = []
    for i, card in enumerate(cards):
        name = card.get(name_key, "Unknown")
        oracle_raw = card.get(oracle_key)
        if not isinstance(oracle_raw, str) and "card_faces" in card:
            # prepare/adventure: oracle_text is None at top level; text lives in faces
            oracle = " | FACE_BREAK | ".join(
                f.get(oracle_key, "") or ""
                for f in card["card_faces"]
                if f.get(oracle_key)
            )
        else:
            oracle = oracle_raw if isinstance(oracle_raw, str) else ""
        tl_raw = card.get(type_key)
        tl = tl_raw if isinstance(tl_raw, str) else ""
        oid = card.get(id_key, "")

        if not oid:
            # No oracle_id — fall back to regex-only (can't cache without a stable key)
            c = classify_card(name, oracle, tl, engine)
            source = "regex"
            stats["skipped"] += 1
        else:
            try:
                c, source = hybrid_classify(oid, name, oracle, tl, engine, use_cache, dry_run)
            except Exception as e:
                # LLM call failed after retries — fall back to regex, log the error
                c = classify_card(name, oracle, tl, engine)
                source = "regex"
                errors.append(f"{name}: {type(e).__name__}: {e}")
                print(f"  [ERROR] LLM failed for {name!r}, falling back to regex — {e}")

        stats["total"] += 1
        stats[source] = stats.get(source, 0) + 1

        if tier_order.get(c.tier, 0) >= min_rank:
            results.append(c)

        # Progress logging every 5000 cards
        if (i + 1) % 5000 == 0:
            print(f"  [{i+1}/{len(cards)}] classified — {stats}", flush=True)

    results.sort(key=lambda x: x.score, reverse=True)
    if errors:
        stats["llm_errors"] = len(errors)
    print(f"  Hybrid batch complete: {stats}", flush=True)
    return results, stats


def hybrid_classify(
    oracle_id: str,
    name: str,
    oracle_text: str,
    type_line: str,
    engine: EngineTemplate,
    use_cache: bool = True,
    dry_run: bool = False,
    force_llm: bool = False,
) -> tuple[CardClassification, str]:
    """
    Returns (classification, source) where source ∈ {"cache", "regex", "llm"}.

    force_llm: bypass both the cache read AND the escalation check. Always
    call the LLM and re-cache the merged result. Used for QC sampling on
    S/A/B tier hits to validate regex confidence against the LLM.
    """
    if use_cache and not force_llm:
        cached = _cache_get(oracle_id, engine.name, name, oracle_text, type_line)
        if cached is not None:
            return cached, "cache"

    regex_result = classify_card(name, oracle_text, type_line, engine)

    if force_llm:
        escalate, reason = True, "forced_qc"
    else:
        escalate, reason = should_escalate(regex_result, oracle_text, engine)

    if not escalate:
        if use_cache:
            _cache_put(oracle_id, engine.name, "regex", regex_result)
        return regex_result, "regex"

    if dry_run:
        print(f"[DRY RUN] Would escalate {name!r} — reason: {reason}")
        return regex_result, "regex"

    llm_result, _usage = classify_card_llm(name, oracle_text, type_line, engine)
    merged = _merge_results(regex_result, llm_result, engine)

    if use_cache:
        _cache_put(oracle_id, engine.name, "llm", merged)
    return merged, "llm"
