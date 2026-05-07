"""
Stage 1 LLM Override
====================
LLM scoring pathway for cards that exceed the rules-based scorer's confidence
threshold (< 0.65). Produces a final score + reasoning grounded in the rubric
and SOS format anchors.

Architecture decisions (Phase 2 brief):
- LLM produces the FINAL score directly, not an adjustment to the rules score.
  Rationale: the override fires when the rules score is unreliable; adjusting
  an unreliable score gives a less-unreliable score, not a reliable one.
- Results are cached in llm_cache_stage1.sqlite — separate from the synergy
  classifier's llm_cache.sqlite to avoid cross-contamination.
- Every non-cached API call is logged to llm_usage_stage1.jsonl for cost
  visibility and auditing.
- Scores are clamped to [0, 10]; any clamp is flagged in the usage log.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from config import get_anthropic_client


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Model selection: override via STAGE1_LLM_MODEL env var.
# Default: Haiku (cheap, fast). Set to "claude-sonnet-4-6" for Phase 2C experiment.
_DEFAULT_MODEL = "claude-haiku-4-5-20251001"
MODEL = os.environ.get("STAGE1_LLM_MODEL", _DEFAULT_MODEL)

CACHE_DB = Path("llm_cache_stage1.sqlite")
USAGE_LOG = Path("llm_usage_stage1.jsonl")

# Prompt version — bump when the prompt text changes. Cache keys embed this.
# Model name is embedded so Haiku and Sonnet results coexist in the same DB
# without collision.
# v1.2: added SCORING FRAMING block — impact-when-played, no cast-probability discounting.
_BASE_VERSION = "v1.2"
_model_family = MODEL.split("-")[1]  # "haiku", "sonnet", "opus", etc.
OVERRIDE_VERSION = f"{_BASE_VERSION}-{_model_family}"

# Cost per 1M tokens, USD
PRICING = {
    "claude-haiku-4-5-20251001": {"input": 1.00, "output":  5.00},
    "claude-haiku-4-5":          {"input": 1.00, "output":  5.00},
    "claude-sonnet-4-6":         {"input": 3.00, "output": 15.00},
    "claude-opus-4-7":           {"input": 5.00, "output": 25.00},
}


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------

class LLMOverrideError(RuntimeError):
    """Raised on any LLM override failure. Caller falls back to the rules score."""
    pass


# ---------------------------------------------------------------------------
# Change 1: Prompt builder
# ---------------------------------------------------------------------------

# The anchors are deliberately hardcoded for SOS sealed. Phase 3 (format-overlay
# architecture) will parameterize these when Standard support is added.
_PROMPT_TEMPLATE = """\
You are scoring a Magic: the Gathering card for Stage 1 of a sealed pool optimizer.
Your job: produce a vacuum-quality score on a 0-10 scale that represents the card's
intrinsic playability in {format_name} sealed, ignoring synergy with other cards in the pool.

RUBRIC SCALE (format-conditional baseline quality):
  9-10: Game-winning bomb. Auto-include in any deck in its colors. Splash target.
  7-8:  Excellent. Always main-decks in its colors. Big game impact.
  5-6:  Solid playable. Makes most decks. Does its job.
  3-4:  Marginal. 22nd-23rd card slot. Often cut.
  0-2:  Junk. Not maindeck-worthy in normal builds.

SCORING FRAMING (read carefully -- this resolves how to score expensive cards):

Score this card assuming it is in your deck and gets cast at typical
timing for its mana cost. Do NOT discount for variance in casting,
mana base inconsistency, or whether the game lasts long enough to
reach the card's mana value. Those factors are handled separately by
the optimizer's downstream deck-building logic (Stage 3 LP, curve
constraints, mana base selection).

Your job is to score the card's IMPACT WHEN PLAYED, not the
probability of getting to play it.

Concrete examples of this framing:
- A 7-mana spell that wins games on resolution scores 9+ regardless
  of how often you reach 7 mana. The optimizer handles whether your
  deck supports it.
- A 1-mana spell that does very little still scores low even though
  it always casts. Cheap cost does not redeem weak impact.
- A card with cost reduction (Affinity, Convoke, Improvise) should
  be scored at its TYPICAL effective cost in its intended shell, not
  its written cost. An 8-mana Affinity-for-creatures card that plays
  for 4 mana in a creature deck should be scored as a 4-mana effect.

ANCHOR CALIBRATION (reference points):
  Stock Bear (2/2 vanilla for 1G): 5.0
  4/4 vanilla for 4 (3G): 5.5
  Hideous End (premium 2-mana removal with rider): 8.2
  Murder (generic 3-mana destroy): 6.8
  5/5 flying for 5 (3WW) with ETB draw: 8.5
  1/8 wall for 4 (3W): 6.2

CARD TO SCORE:
  Name: {name}
  Mana Cost: {mana_cost}
  Type: {type_line}
{optional_lines}  Oracle Text:
  {oracle_text}

RULES-BASED SCORE: {rules_score} (low confidence = {confidence})
The rules-based scorer flagged this card as needing LLM judgment because: {difficulty_reason}

YOUR TASK:
1. Apply the rubric component-by-component for this card.
2. Identify aspects the rubric misses or handles poorly (cost reduction mechanics,
   format-defining synergies, repeatability, etc.).
3. Produce a final score on the 0-10 scale.
4. Estimate your own confidence in this score (0-1).

OUTPUT (strict JSON, no markdown):
{{
  "rubric_assessment": {{
    "class_assessment": "<one sentence>",
    "ability_assessment": "<one sentence>",
    "cost_assessment": "<one sentence>"
  }},
  "blind_spots": ["<thing the rubric misses>", ...],
  "final_score": <float 0-10>,
  "reasoning": "<one paragraph justification>",
  "llm_confidence": <float 0-1>
}}\
"""


def build_prompt(
    card,
    rules_score: float,
    confidence: float,
    difficulty_reason: str,
    format_name: str = "SOS sealed",
) -> str:
    """Render the LLM scoring prompt for a low-confidence card."""
    type_line = card.type_line if card.type_line else (
        "Creature" if card.is_creature else "Spell"
    )
    oracle_text = card.oracle_text.strip() if card.oracle_text else "(no oracle text)"
    mana_cost = card.mana_cost if card.mana_cost else f"({card.cmc} generic)"

    # Include P/T for creatures, starting loyalty for planeswalkers.
    # Empty string when neither applies — no blank line in the rendered prompt.
    optional_lines = ""
    if card.is_creature:
        optional_lines += f"  P/T: {card.power}/{card.toughness}\n"
    if card.starting_loyalty and card.starting_loyalty > 0:
        optional_lines += f"  Starting Loyalty: {int(card.starting_loyalty)}\n"

    return _PROMPT_TEMPLATE.format(
        format_name=format_name,
        name=card.name,
        mana_cost=mana_cost,
        type_line=type_line,
        optional_lines=optional_lines,
        oracle_text=oracle_text,
        rules_score=f"{rules_score:.2f}",
        confidence=f"{confidence:.2f}",
        difficulty_reason=difficulty_reason,
    )


# ---------------------------------------------------------------------------
# Change 3: SQLite cache layer
# ---------------------------------------------------------------------------

def _make_cache_key(card) -> str:
    """SHA-256 of oracle content + OVERRIDE_VERSION.
    Bumping OVERRIDE_VERSION automatically invalidates all cached entries."""
    raw = (
        f"{card.oracle_text or ''}|"
        f"{card.mana_cost or ''}|"
        f"{card.type_line or ''}|"
        f"{OVERRIDE_VERSION}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _init_cache_db() -> None:
    """Create the cache table if it doesn't exist yet."""
    with sqlite3.connect(CACHE_DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS stage1_llm_cache (
                cache_key     TEXT PRIMARY KEY,
                card_name     TEXT,
                response_json TEXT,
                created_at    TEXT
            )
        """)


def get_cached_score(card) -> dict | None:
    """Return cached LLM response dict, or None on cache miss."""
    _init_cache_db()
    key = _make_cache_key(card)
    with sqlite3.connect(CACHE_DB) as conn:
        row = conn.execute(
            "SELECT response_json FROM stage1_llm_cache WHERE cache_key = ?",
            (key,),
        ).fetchone()
    return json.loads(row[0]) if row else None


def store_cached_score(card, response: dict) -> None:
    """Upsert the LLM response into the cache, keyed by content hash + version."""
    _init_cache_db()
    key = _make_cache_key(card)
    with sqlite3.connect(CACHE_DB) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO stage1_llm_cache
                (cache_key, card_name, response_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (key, card.name, json.dumps(response), datetime.now(timezone.utc).isoformat()),
        )


# ---------------------------------------------------------------------------
# Change 6: Usage logging helpers
# ---------------------------------------------------------------------------

def _compute_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost from token counts using per-model pricing."""
    p = PRICING.get(model, PRICING["claude-haiku-4-5-20251001"])
    return (input_tokens * p["input"] + output_tokens * p["output"]) / 1_000_000


def _log_usage(record: dict) -> None:
    """Append a JSONL line to the usage log. Cache hits do NOT call this."""
    with USAGE_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


# ---------------------------------------------------------------------------
# Change 2: LLM call wrapper
# ---------------------------------------------------------------------------

def call_llm_for_score(
    card,
    rules_score: float,
    confidence: float,
    difficulty_reason: str,
) -> dict:
    """
    Call Claude Haiku to produce a final quality score for a low-confidence card.

    Returns a dict with: final_score, reasoning, llm_confidence, rubric_assessment,
    blind_spots.

    On ANY failure (API error, malformed JSON, missing fields): logs the failure
    to llm_usage_stage1.jsonl and raises LLMOverrideError so the caller can fall
    back to the rules-based score.
    """
    prompt = build_prompt(card, rules_score, confidence, difficulty_reason)
    start = time.time()

    # API call — errors are caught below and converted to LLMOverrideError
    try:
        client = get_anthropic_client()
        response = client.messages.create(
            model=MODEL,
            max_tokens=800,
            temperature=0.0,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:
        _log_usage({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "card_name": card.name,
            "rules_score": rules_score,
            "rules_confidence": confidence,
            "model": MODEL,
            "error": str(e),
            "latency_ms": int((time.time() - start) * 1000),
        })
        raise LLMOverrideError(f"API error for '{card.name}': {e}") from e

    latency_ms = int((time.time() - start) * 1000)
    raw_text = response.content[0].text.strip()

    # Extract JSON — handles edge cases where the model wraps in markdown fences
    json_match = re.search(r"\{[\s\S]*\}", raw_text)
    if not json_match:
        _log_usage({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "card_name": card.name,
            "rules_score": rules_score,
            "rules_confidence": confidence,
            "model": MODEL,
            "error": f"No JSON object in response: {raw_text[:300]}",
            "latency_ms": latency_ms,
        })
        raise LLMOverrideError(f"No JSON in LLM response for '{card.name}'")

    try:
        parsed = json.loads(json_match.group())
    except json.JSONDecodeError as e:
        raise LLMOverrideError(f"JSON parse error for '{card.name}': {e}") from e

    if "final_score" not in parsed:
        raise LLMOverrideError(f"Missing 'final_score' in response for '{card.name}'")

    # Clamp to [0, 10] — per brief, this should be rare (<2% of calls).
    # Flag in the usage log so prompt drift can be detected.
    raw_score = float(parsed["final_score"])
    clamped_score = max(0.0, min(10.0, raw_score))
    score_clamped = clamped_score != raw_score

    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    cost = _compute_cost(MODEL, input_tokens, output_tokens)

    _log_usage({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "card_name": card.name,
        "rules_score": rules_score,
        "rules_confidence": confidence,
        "llm_score": round(clamped_score, 2),
        "llm_confidence": parsed.get("llm_confidence"),
        "score_clamped": score_clamped,
        "raw_score_before_clamp": raw_score if score_clamped else None,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(cost, 6),
        "model": MODEL,
        "latency_ms": latency_ms,
    })

    return {
        "final_score": clamped_score,
        "reasoning": parsed.get("reasoning", ""),
        "llm_confidence": parsed.get("llm_confidence"),
        "rubric_assessment": parsed.get("rubric_assessment", {}),
        "blind_spots": parsed.get("blind_spots", []),
    }


# ---------------------------------------------------------------------------
# Orchestrator: cache check → API call → store → return
# ---------------------------------------------------------------------------

def get_or_compute_llm_score(
    card,
    rules_score: float,
    confidence: float,
    difficulty_reason: str,
) -> dict:
    """
    Return LLM score for a low-confidence card. Serves from cache when possible.

    Cache hit  → returns immediately, no API call, no usage log entry.
    Cache miss → calls LLM, stores result, logs usage, returns result.
    """
    cached = get_cached_score(card)
    if cached is not None:
        return cached

    result = call_llm_for_score(card, rules_score, confidence, difficulty_reason)
    store_cached_score(card, result)
    return result
