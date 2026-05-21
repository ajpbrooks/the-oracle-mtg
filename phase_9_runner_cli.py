"""
Phase 9 — LLM Set Profiler Runner (CLI variant)
==================================================
Executes the SOS profiler prompt against a specified Claude model using the
claude CLI (pipes input via stdin). Uses OAuth authentication from Claude Code
credentials — no separate ANTHROPIC_API_KEY needed.

This runner produces a blind test: no oracle-project skill, no CLAUDE.md
project context, no prior calibration data. Model sees only prompt + card data.

Usage:
    python phase_9_runner_cli.py --model sonnet
    python phase_9_runner_cli.py --model opus
    python phase_9_runner_cli.py --model sonnet --dry-run

Model notes:
    'sonnet' -> claude-sonnet-4-6 with --effort max (proxy for extended thinking)
    'opus'   -> claude-opus-4-6 with --effort max
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

MODELS = {
    "sonnet": "claude-sonnet-4-6",
    "opus": "claude-opus-4-6",
}

PROMPT_FILE = Path("phase_9_profiler_prompt.md")
CARDS_FILE = Path("phase_9_sos_cards.json")
OUTPUT_DIR = Path("phase_9_profiler_outputs")


def load_prompt() -> str:
    raw = PROMPT_FILE.read_text(encoding="utf-8")
    start_marker = "## PROMPT TEXT (passed to model as user message)"
    end_marker = "---\n\nEND OF PROMPT"
    start = raw.find(start_marker)
    if start == -1:
        return raw.strip()
    text = raw[start + len(start_marker):]
    end = text.find(end_marker)
    if end != -1:
        text = text[:end]
    return text.strip()


def load_cards() -> dict:
    with open(CARDS_FILE, encoding="utf-8") as f:
        return json.load(f)


def build_combined_input(prompt: str, cards: dict) -> str:
    card_data = json.dumps(
        {"set_code": "SOS", "cards": cards["cards"]},
        indent=2,
        ensure_ascii=False
    )
    return (
        f"{prompt}\n\n"
        f"---\n\n"
        f"## SOS CARD DATA\n\n"
        f"```json\n{card_data}\n```"
    )


def strip_code_fences(text: str) -> str:
    """Remove markdown code fences that may wrap JSON output."""
    text = text.strip()
    for prefix in ["```json\n", "```\n", "```json", "```"]:
        if text.startswith(prefix):
            text = text[len(prefix):]
            break
    if text.endswith("```"):
        text = text[:-3].strip()
    return text.strip()


def validate_json(text: str) -> tuple[bool, dict | None, str]:
    cleaned = strip_code_fences(text)
    try:
        return True, json.loads(cleaned), ""
    except json.JSONDecodeError as e:
        # Try to find JSON start
        start = cleaned.find("{")
        if start > 0:
            try:
                return True, json.loads(cleaned[start:]), ""
            except Exception:
                pass
        return False, None, str(e)


def run_profiler_cli(model_key: str, dry_run: bool = False) -> Path | None:
    if model_key not in MODELS:
        print(f"ERROR: Unknown model '{model_key}'. Choose: {list(MODELS.keys())}")
        sys.exit(1)

    model_id = MODELS[model_key]

    print(f"=== Phase 9 Profiler Runner (CLI) ===")
    print(f"Model:  {model_id}")
    print(f"Auth:   Claude Code OAuth (no API key needed)")
    print(f"Mode:   Blind test (no oracle-project context)")
    print()

    prompt = load_prompt()
    cards = load_cards()
    combined = build_combined_input(prompt, cards)

    print(f"Prompt:  {len(prompt)} chars")
    print(f"Cards:   {cards['_unique_card_count']} unique SOS cards")
    print(f"Input:   {len(combined)} chars (~{len(combined)//4} tokens estimated)")

    if dry_run:
        print("\n[DRY RUN] Would pipe to claude CLI. Exiting.")
        return None

    cmd = [
        "claude",
        "-p",
        "--model", model_id,
        "--tools", "",
        "--no-session-persistence",
        "--system-prompt",
        (
            "You are an expert MTG limited format analyst. "
            "Follow the instructions in the user message precisely. "
            "Respond with strict JSON only — no markdown, no prose outside the JSON object. "
            "Do not use any tools."
        ),
    ]

    print(f"\nRunning: claude -p --model {model_id}")
    print("Piping combined prompt to stdin...")

    start_time = time.time()
    try:
        result = subprocess.run(
            cmd,
            input=combined,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=1800,  # 30 min max
        )
        elapsed = time.time() - start_time
        print(f"Completed in {elapsed:.1f}s | exit code: {result.returncode}")

        if result.returncode != 0:
            print(f"STDERR: {result.stderr[:500]}")

        raw_text = result.stdout
        print(f"Raw output: {len(raw_text)} chars")

    except subprocess.TimeoutExpired:
        elapsed = time.time() - start_time
        print(f"TIMEOUT after {elapsed:.1f}s")
        raw_text = ""
        result = type("r", (), {"returncode": -1, "stderr": "TIMEOUT"})()

    # Validate JSON
    is_valid, parsed, error = validate_json(raw_text)
    if is_valid:
        print("JSON validation: PASS")
        if isinstance(parsed, dict):
            n_archetypes = len(parsed.get("archetypes", []))
            n_cards = len(parsed.get("card_assignments", []))
            print(f"  Archetypes: {n_archetypes}, Card assignments: {n_cards}")
    else:
        print(f"JSON validation: FAIL — {error[:200]}")

    # Save output
    OUTPUT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_model = model_id.replace("-", "_").replace(".", "_")
    output_file = OUTPUT_DIR / f"{safe_model}_sos_{timestamp}.json"

    record = {
        "_phase": "Phase 9 — LLM Profiler Viability Test",
        "_model": model_id,
        "_runner": "phase_9_runner_cli.py (claude CLI, OAuth auth)",
        "_generated_at": timestamp,
        "_elapsed_seconds": round(elapsed, 1),
        "_cli_exit_code": getattr(result, "returncode", -1),
        "_json_valid": is_valid,
        "_json_error": error if not is_valid else None,
        "_raw_text": raw_text,
        "profiler_output": parsed if is_valid else None,
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)

    print(f"Output saved: {output_file}")
    return output_file


def main():
    parser = argparse.ArgumentParser(description="Phase 9 Profiler Runner (CLI variant)")
    parser.add_argument("--model", choices=["sonnet", "opus"], required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    path = run_profiler_cli(args.model, dry_run=args.dry_run)
    if path:
        print(f"\nDone. Update §3c in phase_9_investigation.md with: {path}")


if __name__ == "__main__":
    main()
