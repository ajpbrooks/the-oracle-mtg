"""
The Oracle — LLM Classifier (Claude API wrapper).

Classifies MTG cards against an engine template using Claude with structured
outputs. Integrates with role_taxonomy.py's data model — the LLM returns
RoleMatch-compatible records that merge cleanly into CardClassification.

Design notes:
- Prompt caching: engine definition sits in the system prompt with ephemeral
  cache_control. Note: Opus 4.6 requires a ~4096 token prefix to cache;
  our engine prompt is ~700 tokens, so caching silently won't fire on Opus.
  It WILL fire on Sonnet 4.6 (1024 min) — which is what we'll use for any
  bulk/full-corpus run. For today's 11-card validation, cache-miss pricing
  is fine (~$0.30 total).
- Adaptive thinking: the model decides how much to think per card.
- Structured output: Pydantic schema mirrors RoleMatch/CardClassification.
- Spend cap: every call checks cumulative session spend before proceeding.
- Usage logging: every call appends to llm_usage.jsonl for cost visibility
  and as the future billing/metering feed in the SaaS tier.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from config import get_anthropic_client, get_max_spend_usd
from role_taxonomy import (
    CardClassification,
    EngineTemplate,
    RoleMatch,
    RoleType,
    _assign_tier,
    _compute_score,
)


# ---------------------------------------------------------------------------
# Pricing (per 1M tokens, USD) — keep in sync with the claude-api skill table
# ---------------------------------------------------------------------------

PRICING = {
    "claude-opus-4-6":   {"input": 5.00, "output": 25.00, "cache_read": 0.50, "cache_write_5m": 6.25},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00, "cache_read": 0.30, "cache_write_5m": 3.75},
    "claude-haiku-4-5":  {"input": 1.00, "output":  5.00, "cache_read": 0.10, "cache_write_5m": 1.25},
}

DEFAULT_MODEL = "claude-sonnet-4-6"
CLASSIFIER_VERSION = "v1.0"  # bump when prompt or schema changes — invalidates cache
USAGE_LOG = Path("llm_usage.jsonl")


# ---------------------------------------------------------------------------
# Pydantic schema for structured output
# ---------------------------------------------------------------------------

RoleTypeLiteral = Literal["multiplier", "repeated", "one_shot", "none"]
LayerLiteral = Literal["primary", "implicit", "tribal"]


class LLMRoleMatch(BaseModel):
    role_name: str = Field(
        description=(
            "Role name. Primary roles use the engine's exact role name. "
            "Implicit events are prefixed 'implicit:' (e.g. 'implicit:artifact_leaves_bf'). "
            "Tribal uses 'tribal:caring' or 'tribal:being'."
        )
    )
    layer: LayerLiteral = Field(description="Which matching layer this belongs to")
    role_type: RoleTypeLiteral = Field(description="How the card fills this role")
    confidence: float = Field(ge=0.0, le=1.0, description="0-1 confidence")
    evidence: str = Field(description="Specific oracle text snippet justifying the match")
    explanation: str = Field(description="One-line why")


class LLMClassification(BaseModel):
    matches: list[LLMRoleMatch] = Field(
        description="All engine roles, implicit events, and tribal links this card fills. Empty if no synergy."
    )
    reasoning: str = Field(description="One-paragraph overall reasoning")


# ---------------------------------------------------------------------------
# System prompt builder
# ---------------------------------------------------------------------------

def build_system_prompt(engine: EngineTemplate) -> str:
    lines = [
        "You are an expert Magic: The Gathering rules and synergy classifier.",
        "",
        f"You classify cards against the {engine.name} engine.",
        f"Engine loop: {engine.loop_description}",
        "",
        "=== PRIMARY ROLES ===",
        "A card fills a primary role if its oracle text directly performs the role's function.",
        "",
    ]
    for role in engine.roles:
        lines.append(f"- {role.name} (weight {role.weight})")
        lines.append(f"    {role.description}")

    lines += [
        "",
        "=== IMPLICIT EVENTS ===",
        "A card triggers an implicit event if its oracle text has a trigger that",
        "fires on a side effect the engine produces every cycle.",
        "",
    ]
    for event in engine.implicit_events:
        lines.append(f"- implicit:{event.name} (weight {event.weight})")
        lines.append(f"    {event.description}")

    if engine.tribal:
        lines += [
            "",
            "=== TRIBAL ===",
            f"Relevant types: {', '.join(engine.tribal.relevant_types)}",
            "Use 'tribal:caring' if the card's text references these types.",
            "Use 'tribal:being' if the card's type_line contains one of these types.",
        ]

    lines += [
        "",
        "=== ROLE TYPE RULES ===",
        "- 'multiplier': Replacement effects or 'if X would happen, Y instead' that scale",
        "  with the loop. Examples of real Scryfall templating:",
        "    * 'If an effect would create one or more tokens under your control,",
        "       it creates twice that many of those tokens instead.' (Doubling Season)",
        "    * 'If you would create a Clue, Food, or Treasure token,",
        "       instead create one of each.' (Academy Manufactor)",
        "    * 'If one or more +1/+1 counters would be put on a creature, that many",
        "       plus one +1/+1 counters are put on that creature instead.'",
        "- 'repeated': Triggered or activated ability that can fire multiple times per game.",
        "- 'one_shot': ETB or single-activation effect.",
        "",
        "=== CONFIDENCE RULES ===",
        "- 0.90-1.00: Oracle text matches the role definition exactly",
        "- 0.70-0.89: Strong match with minor interpretation",
        "- 0.50-0.69: Partial match — card fills the role imperfectly",
        "- Below 0.50: Do NOT include the match",
        "",
        "Return an empty matches list if the card has no meaningful synergy.",
        "Do NOT invent roles that aren't in the engine definition above.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Usage tracking + spend cap
# ---------------------------------------------------------------------------

def _compute_cost(model: str, usage) -> float:
    p = PRICING.get(model, PRICING[DEFAULT_MODEL])
    cost = 0.0
    cost += (usage.input_tokens or 0) * p["input"] / 1_000_000
    cost += (usage.output_tokens or 0) * p["output"] / 1_000_000
    cost += (getattr(usage, "cache_read_input_tokens", 0) or 0) * p["cache_read"] / 1_000_000
    cost += (getattr(usage, "cache_creation_input_tokens", 0) or 0) * p["cache_write_5m"] / 1_000_000
    return cost


def get_session_spend() -> float:
    """Sum of all logged costs. In a multi-process setting this is a process-local view."""
    if not USAGE_LOG.exists():
        return 0.0
    total = 0.0
    for line in USAGE_LOG.read_text(encoding="utf-8").splitlines():
        try:
            total += json.loads(line).get("cost_usd", 0.0)
        except json.JSONDecodeError:
            continue
    return total


def _log_usage(record: dict) -> None:
    with USAGE_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


class SpendCapExceeded(RuntimeError):
    pass


def _check_spend_cap(estimated_cost: float = 0.05) -> None:
    current = get_session_spend()
    cap = get_max_spend_usd()
    if current + estimated_cost > cap:
        raise SpendCapExceeded(
            f"Spend cap ${cap:.2f} would be exceeded. "
            f"Current logged spend: ${current:.4f}. "
            f"Raise ORACLE_MAX_SPEND_USD in .env or env var to continue."
        )


# ---------------------------------------------------------------------------
# Main classifier
# ---------------------------------------------------------------------------

def classify_card_llm(
    name: str,
    oracle_text: str,
    type_line: str,
    engine: EngineTemplate,
    model: str = DEFAULT_MODEL,
    dry_run: bool = False,
) -> tuple[CardClassification, dict]:
    """
    Classify a single card via Claude. Returns (CardClassification, usage_record).
    """
    if dry_run:
        print(f"[DRY RUN] Would classify: {name}")
        return (
            CardClassification(card_name=name, oracle_text=oracle_text, type_line=type_line),
            {"dry_run": True},
        )

    _check_spend_cap()

    client = get_anthropic_client()
    system = [
        {
            "type": "text",
            "text": build_system_prompt(engine),
            "cache_control": {"type": "ephemeral"},
        }
    ]
    user_content = (
        f"Card: {name}\n"
        f"Type: {type_line}\n"
        f"Oracle text: {oracle_text}"
    )

    start = time.time()
    last_err = None
    for attempt in range(3):
        try:
            response = client.messages.parse(
                model=model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": user_content}],
                output_format=LLMClassification,
                thinking={"type": "adaptive"},
            )
            break
        except Exception as e:
            last_err = e
            if attempt < 2:
                time.sleep(2 ** attempt)  # 1s, 2s backoff
                continue
            raise last_err
    latency_ms = int((time.time() - start) * 1000)

    llm_result: LLMClassification = response.parsed_output
    usage = response.usage
    cost = _compute_cost(model, usage)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "card_name": name,
        "model": model,
        "classifier_version": CLASSIFIER_VERSION,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0),
        "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", 0),
        "cost_usd": round(cost, 6),
        "latency_ms": latency_ms,
    }
    _log_usage(record)

    classification = _llm_to_classification(name, oracle_text, type_line, llm_result, engine)
    return classification, record


# ---------------------------------------------------------------------------
# LLM output -> CardClassification conversion
# ---------------------------------------------------------------------------

_ROLE_TYPE_MAP = {
    "multiplier": RoleType.MULTIPLIER,
    "repeated":   RoleType.REPEATED,
    "one_shot":   RoleType.ONE_SHOT,
    "none":       RoleType.NONE,
}


def _llm_to_classification(
    name: str,
    oracle_text: str,
    type_line: str,
    llm: LLMClassification,
    engine: EngineTemplate,
) -> CardClassification:
    result = CardClassification(card_name=name, oracle_text=oracle_text, type_line=type_line)

    for m in llm.matches:
        rm = RoleMatch(
            role_name=m.role_name,
            role_type=_ROLE_TYPE_MAP.get(m.role_type, RoleType.NONE),
            confidence=m.confidence,
            evidence=m.evidence[:120],
            explanation=m.explanation,
        )
        if m.layer == "primary":
            result.roles.append(rm)
        elif m.layer == "implicit":
            result.implicit_event_matches.append(rm)
        elif m.layer == "tribal":
            result.tribal_matches.append(rm)

    result.score = _compute_score(result, engine)
    result.tier = _assign_tier(result.score, engine)
    result.flags.append("llm_classified")
    return result
