"""
Phase 10a — Production Profiler Runner
========================================
Programmatic entry point for the LLM set profiler. Loads Scryfall card data
for a set, builds the prompt from a versioned template, calls the Anthropic API
with extended thinking, validates the output against a JSON schema, and writes
the result to disk. Content-addressed caching avoids re-running identical inputs.

Usage:
    python -m profiler.run_profiler --set SOS --model claude-opus-4-6
    python -m profiler.run_profiler --set SOS --model claude-opus-4-6 --force-refresh
    python -m profiler.run_profiler --set SOS --model claude-opus-4-6 --dry-run

Requirements:
    pip install anthropic jsonschema
    ANTHROPIC_API_KEY environment variable set

Design decisions (from phase_10a_investigation.md §3f):
- Slim card format: name + oracle_text + mana_cost + type_line + rarity only.
  No quality scores, no classification flags. Profiler reasons from card text.
- Thinking budget: 16000 tokens (Opus default). Configurable via --thinking-budget.
- Cache key: prompt CONTENT + schema CONTENT + model + sorted card content
  (version strings folded in as salt). Editing the prompt or schema in place —
  not just bumping the version string — invalidates the cache (D10c-4 fix).
- stage1_card_loader.py is not called here; card loading lives in prompt_builder.py.
  If Stage 1 loader needs extension, surface as a separate change with own validator.
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------

DEFAULT_PROMPT_VERSION = "v4"  # Phase 10b-B: directional-priors prompt is the production default (was v2; v3 added the build-priority ceiling)
DEFAULT_SCHEMA_VERSION = "v1"  # v1 schema extended (non-breaking) with optional directional_priors in 10b-B
DEFAULT_OUTPUT_DIR = "phase_10a_profiler_outputs"
DEFAULT_THINKING_BUDGET = 16000   # Opus production default; D6 Phase 9 baseline
DEFAULT_MAX_TOKENS = 128000       # 128K for adaptive thinking: thinking tokens count against max_tokens pool; 64K truncated TMT §5 run

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Core function
# ---------------------------------------------------------------------------

def main(
    set_code: str,
    model: str,
    prompt_version: str = DEFAULT_PROMPT_VERSION,
    schema_version: str = DEFAULT_SCHEMA_VERSION,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    thinking_budget: int = DEFAULT_THINKING_BUDGET,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    force_refresh: bool = False,
    dry_run: bool = False,
) -> dict:
    """Run the profiler for a given set code and model. Returns the profiler output dict.

    On cache hit (and force_refresh=False), returns the cached output without an API call.
    On cache miss (or force_refresh=True), calls the API, validates, caches, and writes to disk.
    """
    import anthropic

    from profiler.cache import cache_hit, compute_cache_key, read_cache, write_cache
    from profiler.prompt_builder import build_prompt, load_set_cards, load_template
    from profiler.validate import (
        ProfilerAPIError,
        ProfilerSchemaError,
        extract_json,
        load_schema,
        retry_api_call,
        validate_output,
    )

    logger.info("=== Phase 10a Profiler Runner ===")
    logger.info("Set: %s | Model: %s | Prompt: %s | Schema: %s", set_code, model, prompt_version, schema_version)

    # -- Load inputs --
    logger.info("Loading card data for set '%s'...", set_code)
    cards = load_set_cards(set_code)
    logger.info("  %d cards loaded", len(cards))

    logger.info("Loading prompt template '%s'...", prompt_version)
    template = load_template(prompt_version)
    logger.info("  Template: %d chars", len(template))

    schema = load_schema(schema_version)

    # -- Cache check --
    # Pass prompt + schema CONTENT (not just version strings) so an in-place v4
    # edit auto-invalidates instead of returning a stale pre-edit cache (D10c-4).
    cache_key = compute_cache_key(prompt_version, schema_version, model, cards, template, schema)
    logger.info("Cache key (first 16): %s...", cache_key[:16])

    if dry_run:
        prompt = build_prompt(cards, template, set_code)
        logger.info("[DRY RUN] Would send %d-char prompt to %s. Exiting.", len(prompt), model)
        return {}

    if not force_refresh and cache_hit(cache_key, output_dir):
        logger.info("Cache HIT — returning cached output (use --force-refresh to bypass)")
        return read_cache(cache_key, output_dir)

    # -- Build prompt --
    prompt = build_prompt(cards, template, set_code)
    logger.info("Prompt built: %d chars", len(prompt))

    # -- API call --
    # Resolve the key via config.get_api_key(), which loads .env at import time
    # (config.py's documented contract), instead of reading os.environ directly.
    # This lets a .env-only setup work — the onboarding runbook's "key in .env at
    # the project root" guidance was previously broken for the profiler because
    # run_profiler never imported config, so config._load_dotenv() never ran (D10c-5).
    from config import get_api_key
    try:
        api_key = get_api_key()
    except RuntimeError as exc:
        logger.error("%s", exc)
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    logger.info("Calling %s (thinking_budget=%d, max_tokens=%d)...", model, thinking_budget, max_tokens)
    start_time = time.time()

    try:
        raw_text, usage = retry_api_call(
            client=client,
            prompt=prompt,
            model=model,
            thinking_budget=thinking_budget,
            max_tokens=max_tokens,
            output_dir=output_dir,
        )
    except ProfilerAPIError as exc:
        logger.error("API call failed: %s", exc)
        sys.exit(1)

    elapsed = time.time() - start_time
    logger.info("API call complete: %.1fs | input=%s output=%s tokens",
                elapsed, usage.get("input_tokens", "?"), usage.get("output_tokens", "?"))

    # -- Parse JSON --
    is_json, parsed, json_error = extract_json(raw_text)
    if not is_json:
        logger.error("JSON parse failed: %s", json_error)
        _write_fail_artifact(raw_text, json_error, set_code, model, output_dir)
        sys.exit(1)

    # -- Schema validation (with one retry) --
    is_valid, errors = validate_output(parsed, schema)
    if not is_valid:
        logger.warning("Schema validation FAIL (attempt 1): %s", errors[:3])
        logger.info("Retrying API call for schema fix...")
        try:
            raw_text2, usage2 = retry_api_call(
                client=client,
                prompt=prompt,
                model=model,
                thinking_budget=thinking_budget,
                max_tokens=max_tokens,
                output_dir=output_dir,
            )
            is_json2, parsed2, json_error2 = extract_json(raw_text2)
            if is_json2:
                is_valid2, errors2 = validate_output(parsed2, schema)
                if is_valid2:
                    parsed, usage = parsed2, usage2
                    is_valid = True
                    logger.info("Schema validation PASS on retry")
                else:
                    logger.error("Schema validation FAIL on retry: %s", errors2[:3])
                    raise ProfilerSchemaError(f"Schema validation failed after retry: {errors2}")
            else:
                raise ProfilerSchemaError(f"JSON parse failed on retry: {json_error2}")
        except ProfilerAPIError as exc:
            raise ProfilerSchemaError(f"API retry failed: {exc}") from exc

    logger.info("Schema validation PASS")

    # -- low_confidence_flags sanity check --
    flags = parsed.get("low_confidence_flags", [])
    if len(flags) == 0:
        logger.warning(
            "low_confidence_flags is empty — a %d-card profile with zero flags is suspicious. "
            "Verify §4.3 trigger categories are covered in the prompt.",
            len(cards),
        )

    # -- Write output --
    output_path = _write_output(parsed, usage, elapsed, set_code, model, prompt_version, schema_version, output_dir)
    logger.info("Output written: %s", output_path)

    # -- Cache write --
    write_cache(cache_key, parsed, output_dir)
    logger.info("Cached at key %s...", cache_key[:16])

    return parsed


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_output(
    output_dict: dict,
    usage: dict,
    elapsed: float,
    set_code: str,
    model: str,
    prompt_version: str,
    schema_version: str,
    output_dir: str,
) -> Path:
    """Write the full output file (profiler output + _meta) and return the path."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_model = model.replace("-", "_").replace(".", "_")
    filename = f"{set_code.lower()}_{safe_model}_{ts}.json"
    out_path = Path(output_dir) / filename

    record = {
        "_meta": {
            "prompt_template_version": prompt_version,
            "schema_version": schema_version,
            "model_id": model,
            "set_code": set_code.upper(),
            "generated_at": ts,
            "elapsed_seconds": round(elapsed, 1),
            "_usage": usage,
        },
        **output_dict,
    }

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)

    return out_path


def _write_fail_artifact(raw_text: str, error: str, set_code: str, model: str, output_dir: str) -> None:
    """Write a SCHEMA_FAIL artifact for debugging when validation fails irrecoverably."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_model = model.replace("-", "_").replace(".", "_")
    filename = f"{set_code.lower()}_{safe_model}_{ts}_FAIL.txt"
    out_path = Path(output_dir) / filename
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(f"ERROR: {error}\n\n---\n\n{raw_text}")
    logger.info("Failure artifact written: %s", out_path)


def _log_cost(usage: dict, run_meta: dict, output_dir: str) -> None:
    """Append cost entry to run_audit.log (supplemental; retry_api_call also logs)."""
    from datetime import datetime, timezone
    from profiler.validate import _append_audit
    log_path = Path(output_dir) / "run_audit.log"
    _append_audit(log_path, attempt=-1, status="final", usage=usage)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli():
    parser = argparse.ArgumentParser(
        description="Phase 10a Production Profiler Runner",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--set", dest="set_code", required=True,
                        help="Set code (e.g. SOS, MOM, BIG). Case-insensitive.")
    parser.add_argument("--model", default="claude-opus-4-6",
                        help="Anthropic model ID")
    parser.add_argument("--prompt-version", default=DEFAULT_PROMPT_VERSION,
                        help="Prompt template version (e.g. v2)")
    parser.add_argument("--schema-version", default=DEFAULT_SCHEMA_VERSION,
                        help="Output schema version (e.g. v1)")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR,
                        help="Directory for output files and audit log")
    parser.add_argument("--thinking-budget", type=int, default=DEFAULT_THINKING_BUDGET,
                        help="Extended thinking token budget")
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS,
                        help="Max total tokens in response (thinking + output)")
    parser.add_argument("--force-refresh", action="store_true",
                        help="Bypass cache and re-run even if a cached result exists")
    parser.add_argument("--dry-run", action="store_true",
                        help="Load inputs and build prompt but do not call API")
    args = parser.parse_args()

    main(
        set_code=args.set_code,
        model=args.model,
        prompt_version=args.prompt_version,
        schema_version=args.schema_version,
        output_dir=args.output_dir,
        thinking_budget=args.thinking_budget,
        max_tokens=args.max_tokens,
        force_refresh=args.force_refresh,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    _cli()
