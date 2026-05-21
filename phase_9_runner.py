"""
Phase 9 — LLM Set Profiler Runner
====================================
Executes the SOS profiler prompt against a specified Claude model via the
Anthropic API with extended thinking. Saves raw model output + metadata to
phase_9_profiler_outputs/<model>_sos_<timestamp>.json.

Usage:
    python phase_9_runner.py --model sonnet   # claude-sonnet-4-6
    python phase_9_runner.py --model opus     # claude-opus-4-6

Requirements:
    pip install anthropic
    ANTHROPIC_API_KEY environment variable set

Design notes:
- The profiler input is ONLY the prompt + slim card data. No project context,
  no anchor pool data, no calibration data injected. This ensures a blind test.
- Extended thinking is enabled to let the model reason through archetype
  discovery before producing JSON output.
- Output is saved regardless of JSON validity — the harness validates separately.
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import anthropic

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

MODELS = {
    "sonnet": {
        "model_id": "claude-sonnet-4-6",
        "thinking_budget": 8000,
        "max_tokens": 16000,
    },
    "opus": {
        "model_id": "claude-opus-4-6",
        "thinking_budget": 16000,
        "max_tokens": 24000,
    },
}

PROMPT_FILE = Path("phase_9_profiler_prompt.md")
CARDS_FILE = Path("phase_9_sos_cards.json")
OUTPUT_DIR = Path("phase_9_profiler_outputs")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_prompt() -> str:
    """Extract just the prompt text from the markdown file (between the --- delimiters)."""
    raw = PROMPT_FILE.read_text(encoding="utf-8")
    # Find the PROMPT TEXT section
    start_marker = "## PROMPT TEXT (passed to model as user message)"
    end_marker = "---\n\nEND OF PROMPT"
    start = raw.find(start_marker)
    if start == -1:
        # Fall back: use everything after the header block
        lines = raw.split("\n")
        # Skip frontmatter (first few lines up to the first empty line after ---)
        start = 0
        for i, line in enumerate(lines):
            if line.strip() == "---" and i > 3:
                start = i + 1
                break
        return "\n".join(lines[start:]).strip()

    text = raw[start + len(start_marker):]
    end = text.find(end_marker)
    if end != -1:
        text = text[:end]
    return text.strip()


def load_cards() -> dict:
    """Load the slim SOS card data."""
    with open(CARDS_FILE, encoding="utf-8") as f:
        return json.load(f)


def build_user_message(prompt: str, cards: dict) -> str:
    """Combine prompt + card data into a single user message."""
    card_data_json = json.dumps(
        {"set_code": "SOS", "cards": cards["cards"]},
        indent=2,
        ensure_ascii=False
    )
    return (
        f"{prompt}\n\n"
        f"---\n\n"
        f"## SOS CARD DATA\n\n"
        f"```json\n{card_data_json}\n```"
    )


def extract_text_content(response) -> str:
    """Extract text content from API response, skipping thinking blocks."""
    parts = []
    for block in response.content:
        if block.type == "text":
            parts.append(block.text)
    return "\n".join(parts)


def validate_json_output(text: str) -> tuple[bool, dict | None, str]:
    """
    Try to parse the model's text output as JSON.
    Returns (is_valid, parsed_dict, error_message).
    Strips markdown code fences if present.
    """
    cleaned = text.strip()
    # Remove optional markdown code fences
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:])
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()
        elif cleaned.endswith("```\n"):
            cleaned = cleaned[:-4].strip()

    try:
        parsed = json.loads(cleaned)
        return True, parsed, ""
    except json.JSONDecodeError as e:
        return False, None, str(e)


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------

def run_profiler(model_key: str, dry_run: bool = False) -> Path:
    """Run the profiler for a given model key. Returns path to output file."""
    if model_key not in MODELS:
        print(f"ERROR: Unknown model key '{model_key}'. Choose from: {list(MODELS.keys())}")
        sys.exit(1)

    config = MODELS[model_key]
    model_id = config["model_id"]

    print(f"=== Phase 9 Profiler Runner ===")
    print(f"Model:    {model_id}")
    print(f"Thinking: {config['thinking_budget']} budget tokens")
    print(f"Max out:  {config['max_tokens']} tokens")
    print()

    # Load inputs
    print("Loading prompt...")
    prompt = load_prompt()
    print(f"  Prompt: {len(prompt)} chars")

    print("Loading card data...")
    cards = load_cards()
    print(f"  Cards: {cards['_unique_card_count']} unique SOS cards")

    user_message = build_user_message(prompt, cards)
    print(f"  User message: {len(user_message)} chars")

    if dry_run:
        print("\n[DRY RUN] Would send to API. Exiting.")
        return None

    # Call API
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY environment variable not set")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    print(f"\nCalling {model_id} API...")
    start_time = time.time()

    response = client.messages.create(
        model=model_id,
        max_tokens=config["max_tokens"],
        thinking={
            "type": "enabled",
            "budget_tokens": config["thinking_budget"],
        },
        messages=[
            {"role": "user", "content": user_message}
        ],
        # System prompt: minimal, no project context
        system=(
            "You are an expert MTG limited format analyst. "
            "Follow the instructions in the user message precisely. "
            "Respond with strict JSON only — no markdown, no prose outside the JSON object."
        ),
    )

    elapsed = time.time() - start_time
    print(f"API call completed in {elapsed:.1f}s")
    print(f"Input tokens:  {response.usage.input_tokens}")
    print(f"Output tokens: {response.usage.output_tokens}")

    # Extract text output
    raw_text = extract_text_content(response)
    print(f"Raw output: {len(raw_text)} chars")

    # Validate JSON
    is_valid, parsed, error = validate_json_output(raw_text)
    if is_valid:
        print("JSON validation: PASS")
    else:
        print(f"JSON validation: FAIL — {error}")
        print("Raw output saved for manual inspection.")

    # Save output
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_model_name = model_id.replace("-", "_").replace(".", "_")
    output_file = OUTPUT_DIR / f"{safe_model_name}_sos_{timestamp}.json"

    output_record = {
        "_phase": "Phase 9 — LLM Profiler Viability Test",
        "_model": model_id,
        "_generated_at": timestamp,
        "_elapsed_seconds": round(elapsed, 1),
        "_input_tokens": response.usage.input_tokens,
        "_output_tokens": response.usage.output_tokens,
        "_json_valid": is_valid,
        "_json_error": error if not is_valid else None,
        "_raw_text": raw_text,
        "profiler_output": parsed if is_valid else None,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_record, f, indent=2, ensure_ascii=False)

    print(f"\nOutput saved: {output_file}")

    if not is_valid:
        print("\nWARNING: JSON validation failed. Raw text:")
        print("-" * 60)
        print(raw_text[:2000])
        print("-" * 60)

    return output_file


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Phase 9 LLM Set Profiler Runner")
    parser.add_argument(
        "--model",
        choices=["sonnet", "opus"],
        required=True,
        help="Model to run: 'sonnet' (claude-sonnet-4-6) or 'opus' (claude-opus-4-6)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Load inputs and print stats but don't call the API",
    )
    args = parser.parse_args()

    output_path = run_profiler(args.model, dry_run=args.dry_run)
    if output_path:
        print(f"\nDone. Update phase_9_investigation.md §3c with output path: {output_path}")


if __name__ == "__main__":
    main()
