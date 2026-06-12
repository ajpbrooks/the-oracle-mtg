"""
Schema validation and API retry wrapper for the profiler.

Validation: loads profiler/schema/profiler_output_v1.json and checks the parsed
LLM output against it. Uses jsonschema if available; falls back to a structural
check otherwise.

Retry: wraps Anthropic API calls with exponential backoff on transient errors
(429 rate-limit, 5xx). Logs token cost to run_audit.log.

Install: pip install jsonschema anthropic
"""

import json
import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import jsonschema
    _JSONSCHEMA_AVAILABLE = True
except ImportError:
    _JSONSCHEMA_AVAILABLE = False
    logger.warning("jsonschema not installed — using fallback structural validation. Run: pip install jsonschema")

_SCHEMA_DIR = Path(__file__).parent / "schema"

# Archetype-type enums (D10c-2). Kept in sync with profiler_output_v1.json so the
# no-jsonschema fallback enforces enum membership the same way Draft7Validator does.
_ARCHETYPE_TYPE_ENUM = ("synergy-payoff", "spell-velocity", "aggro", "control", "midrange", "combo", "novel")
_TYPE_CONFIDENCE_ENUM = ("high", "medium", "low")

# Transient HTTP status codes that warrant a retry
_RETRYABLE_STATUS = {429, 500, 502, 503, 504, 529}


class ProfilerAPIError(RuntimeError):
    """Raised when all API retries are exhausted or a hard error is received."""


class ProfilerSchemaError(ValueError):
    """Raised when the profiler output fails schema validation after retries."""


# ---------------------------------------------------------------------------
# Schema loading
# ---------------------------------------------------------------------------

def load_schema(version: str = "v1") -> dict:
    path = _SCHEMA_DIR / f"profiler_output_{version}.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_output(output: dict, schema: dict) -> tuple[bool, list[str]]:
    """Validate profiler output dict against JSON schema.

    Returns (is_valid, error_list). error_list is empty on success.
    Falls back to structural check if jsonschema is not installed.
    """
    if _JSONSCHEMA_AVAILABLE:
        validator = jsonschema.Draft7Validator(schema)
        errors = [e.message for e in validator.iter_errors(output)]
        return (len(errors) == 0), errors
    else:
        return _fallback_validate(output)


def _fallback_validate(output: dict) -> tuple[bool, list[str]]:
    """Minimal structural check when jsonschema is unavailable."""
    errors = []
    if not isinstance(output, dict):
        return False, ["Output is not a JSON object"]
    for field in ("archetypes", "card_assignments", "low_confidence_flags"):
        if field not in output:
            errors.append(f"Missing required field: {field}")
    if "archetypes" in output:
        if not isinstance(output["archetypes"], list) or len(output["archetypes"]) == 0:
            errors.append("archetypes must be a non-empty array")
        else:
            for i, arch in enumerate(output["archetypes"]):
                for req in ("name", "color_pair", "expected_structural", "archetype_type", "type_confidence"):
                    if req not in arch:
                        errors.append(f"archetypes[{i}] missing required field: {req}")
                if "archetype_type" in arch and arch["archetype_type"] not in _ARCHETYPE_TYPE_ENUM:
                    errors.append(f"archetypes[{i}].archetype_type not in enum: {arch['archetype_type']!r}")
                if "type_confidence" in arch and arch["type_confidence"] not in _TYPE_CONFIDENCE_ENUM:
                    errors.append(f"archetypes[{i}].type_confidence not in enum: {arch['type_confidence']!r}")
                if "expected_structural" in arch:
                    es = arch["expected_structural"]
                    for req in ("removal_density", "archetype_density", "curve_target"):
                        if req not in es:
                            errors.append(f"archetypes[{i}].expected_structural missing: {req}")
    if "card_assignments" in output:
        if not isinstance(output["card_assignments"], list) or len(output["card_assignments"]) == 0:
            errors.append("card_assignments must be a non-empty array")
        else:
            for i, ca in enumerate(output["card_assignments"]):
                for req in ("name", "archetype_affinities"):
                    if req not in ca:
                        errors.append(f"card_assignments[{i}] missing required field: {req}")
    if "low_confidence_flags" in output:
        if not isinstance(output["low_confidence_flags"], list):
            errors.append("low_confidence_flags must be an array")
    return (len(errors) == 0), errors


# ---------------------------------------------------------------------------
# API retry wrapper
# ---------------------------------------------------------------------------

def retry_api_call(
    client,
    prompt: str,
    model: str,
    thinking_budget: int,
    max_tokens: int,
    max_retries: int = 2,
    output_dir: str = "phase_10a_profiler_outputs",
) -> tuple[str, dict]:
    """Call the Anthropic messages API with exponential backoff on transient errors.

    Returns (raw_text, usage_metadata_dict).
    Raises ProfilerAPIError after max_retries exhausted or on non-retryable errors.
    Writes each retry outcome to <output_dir>/run_audit.log.
    """
    import anthropic

    _SYSTEM = (
        "You are an expert MTG limited format analyst. "
        "Follow the instructions in the user message precisely. "
        "Respond with strict JSON only — no markdown, no prose outside the JSON object."
    )

    audit_log = Path(output_dir) / "run_audit.log"
    audit_log.parent.mkdir(parents=True, exist_ok=True)

    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            with client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                thinking={"type": "adaptive"},
                system=_SYSTEM,
                messages=[{"role": "user", "content": prompt}],
            ) as stream:
                response = stream.get_final_message()
            raw_text = _extract_text(response)
            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }
            if hasattr(response.usage, "cache_read_input_tokens"):
                usage["cache_read_input_tokens"] = response.usage.cache_read_input_tokens
            _append_audit(audit_log, attempt, "ok", usage=usage)
            return raw_text, usage

        except anthropic.RateLimitError as exc:
            last_exc = exc
            _append_audit(audit_log, attempt, f"rate_limit: {exc}")
        except anthropic.APIStatusError as exc:
            if exc.status_code in _RETRYABLE_STATUS:
                last_exc = exc
                _append_audit(audit_log, attempt, f"transient_{exc.status_code}: {exc}")
            else:
                _append_audit(audit_log, attempt, f"hard_error_{exc.status_code}: {exc}")
                raise ProfilerAPIError(f"Non-retryable API error {exc.status_code}: {exc}") from exc
        except anthropic.APIConnectionError as exc:
            last_exc = exc
            _append_audit(audit_log, attempt, f"connection_error: {exc}")

        if attempt < max_retries:
            wait = 15 * (2 ** attempt)  # 15s, 30s
            logger.info("API call attempt %d/%d failed, retrying in %ds...", attempt + 1, max_retries + 1, wait)
            time.sleep(wait)

    raise ProfilerAPIError(f"API call failed after {max_retries + 1} attempts: {last_exc}") from last_exc


def _extract_text(response) -> str:
    """Extract text content blocks from API response, skipping thinking blocks."""
    return "\n".join(
        block.text for block in response.content if block.type == "text"
    )


def _append_audit(log_path: Path, attempt: int, status: str, usage: dict | None = None) -> None:
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).isoformat()
    entry = {"ts": ts, "attempt": attempt, "status": status}
    if usage:
        entry["usage"] = usage
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# JSON extraction helper (used by run_profiler.py)
# ---------------------------------------------------------------------------

def extract_json(raw_text: str) -> tuple[bool, dict | None, str]:
    """Parse raw LLM output as JSON. Strips markdown fences if present.

    Returns (is_valid, parsed_dict, error_message).
    """
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:])
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rstrip()[:-3].strip()
    try:
        parsed = json.loads(cleaned)
        return True, parsed, ""
    except json.JSONDecodeError as e:
        return False, None, str(e)
