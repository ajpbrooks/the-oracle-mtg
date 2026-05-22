"""
Phase 9 — Targeted Profiler Runner
=====================================
Runs the profiler on a targeted 60-card subset: all must_include cards
+ key archetype anchor cards + B/C tier sample. Designed to complete in
5-10 minutes and answer the core viability questions without hitting CLI
timeouts from 220-card full-set runs.

Key finding from full-set attempts: 220-card single-call profiling exceeds
practical time limits (>30 min) on the claude CLI. Targeted test documents
viability on the cards that matter for the comparison.

Usage:
    python phase_9_targeted_runner.py --model sonnet
    python phase_9_targeted_runner.py --model opus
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

# All must_include cards from Phase 8 calibration
MUST_INCLUDE_CARDS = {
    # Pool 1 — BW Silverquill
    "Erode", "Stand Up for Yourself", "Wander Off",
    "Elite Interceptor // Rejoinder", "Informed Inkwright", "Last Gasp", "Inkling Mascot",
    # Pool 2 — BW Silverquill
    "Bitter Triumph", "Molten-Core Maestro", "Owlin Historian",
    "Abigale, Poet Laureate // Heroic Stanza", "Summoned Dromedary",
    "Scolding Administrator", "Moment of Reckoning",
    # Pool 3 — BG Witherbloom
    "Vastlands Scavenger // Bind to Life", "Hungry Graffalon",
    "Witherbloom, the Balancer", "Old-Growth Educator",
    "Burrog Banemaker", "Pestbrood Sloth",
    # Pool 4 — RW Lorehold
    "Repel Calamity", "Improvisation Capstone",
    "Unsubtle Mockery", "Emeritus of Truce // Swords to Plowshares",
    "Stirring Hopesinger", "Pigment Wrangler // Striking Palette", "Molten Note",
    # Pool 5 — UR Prismari
    "Expressive Firedancer", "Tackle Artist", "Thunderdrum Soloist",
    "Mica, Reader of Ruins", "Exhibition Tidecaller", "Brush Off",
    # Pool 6 — RW Lorehold
    "Lorehold, the Historian", "Duel Tactics",
    "Charging Strifeknight", "Antiquities on the Loose",
}

# Additional archetype anchor/payoff cards not in must_include lists
ANCHOR_CARDS = {
    # Silverquill Repartee anchors (repartee keyword payoffs)
    "Rapier Wit", "Lecturing Scornmage", "Ascendant Dustspeaker",
    # Prismari Opus anchors (opus keyword payoffs)
    "Expressive Firedancer", "Thunderdrum Soloist", "Abstract Paintmage",
    "Rearing Embermare", "Tome Blast",
    # Witherbloom Lifegain anchors (infusion keyword payoffs)
    "Pest Mascot", "Pestbrood Sloth", "Leech Collector // Bloodletting", "Noxious Newt",
    # Lorehold Flashback anchors (graveyard-leaves triggers)
    "Owlin Historian", "Strife Scholar // Awaken the Ages",
    # Quandrix Increment anchors (increment keyword payoffs)
    "Studious First-Year // Rampant Growth",
}

# Sample cards to test B/C tier discrimination
SAMPLE_CARDS = {
    # Generic removal for bridge-card testing
    "End of the Hunt", "Last Gasp", "Burst Lightning", "Giant Growth",
    # Cross-archetype creatures
    "Shattered Acolyte", "Rancorous Archaic", "Group Project",
    # Colorless artifacts
    "Potioner's Trove", "Biblioplex Tomekeeper",
    # Quandrix-specific
    "Hydro-Channeler", "Quick Study", "Ancestral Anger",
}

ALL_TARGET_CARDS = MUST_INCLUDE_CARDS | ANCHOR_CARDS | SAMPLE_CARDS


def load_target_cards() -> list[dict]:
    """Load only the targeted card subset from phase_9_sos_cards.json."""
    with open(CARDS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    all_cards = data["cards"]
    target = []
    missing = set(ALL_TARGET_CARDS)
    for card in all_cards:
        name = card.get("name", "")
        if name in ALL_TARGET_CARDS:
            target.append(card)
            missing.discard(name)
    print(f"Target cards loaded: {len(target)} / {len(ALL_TARGET_CARDS)} requested")
    if missing:
        print(f"  Missing (not in SOS pool data): {sorted(missing)[:10]}")
    return target


def load_prompt_text() -> str:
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


def format_card_compact(card: dict) -> str:
    """Compact text format for a card."""
    name = card.get("name", "")
    cost = card.get("mana_cost", "")
    colors = "".join(card.get("colors", []) or ["C"])
    type_line = card.get("type_line", "")
    oracle = card.get("oracle_text", "")[:300]
    kw = ", ".join(card.get("keywords", []))
    pw = card.get("power")
    tou = card.get("toughness")
    parts = [f"[{name}] ({cost}, {colors})", f"  Type: {type_line}"]
    if oracle:
        parts.append(f"  Text: {oracle}")
    if kw:
        parts.append(f"  Keywords: {kw}")
    if pw and tou:
        parts.append(f"  P/T: {pw}/{tou}")
    return "\n".join(parts)


def build_targeted_message(prompt: str, cards: list[dict]) -> str:
    card_text = "\n\n".join(format_card_compact(c) for c in sorted(cards, key=lambda c: c.get("name", "")))
    return (
        f"{prompt}\n\n"
        f"---\n\n"
        f"## SOS CARD DATA ({len(cards)} key cards — targeted subset)\n\n"
        f"NOTE: This is a targeted subset of {len(cards)} cards from SOS, focused on the most archetype-relevant "
        f"cards. All 5 two-color guild archetypes are represented. Use the card text to identify keywords, "
        f"mechanics, and archetype roles.\n\n"
        f"{card_text}"
    )


def validate_json(text: str) -> tuple[bool, dict | None, str]:
    cleaned = text.strip()
    for prefix in ["```json\n", "```\n"]:
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()
    start = cleaned.find("{")
    if start > 0:
        cleaned = cleaned[start:]
    try:
        return True, json.loads(cleaned), ""
    except json.JSONDecodeError as e:
        return False, None, str(e)


def run_targeted(model_key: str, dry_run: bool = False) -> Path | None:
    if model_key not in MODELS:
        print(f"ERROR: Unknown model '{model_key}'")
        sys.exit(1)

    model_id = MODELS[model_key]
    print(f"=== Phase 9 Targeted Profiler ({model_id}) ===")

    target_cards = load_target_cards()
    prompt = load_prompt_text()
    user_msg = build_targeted_message(prompt, target_cards)
    print(f"Input size: {len(user_msg)} chars (~{len(user_msg)//4} tokens)")
    print(f"Cards: {len(target_cards)} targeted ({len(MUST_INCLUDE_CARDS)} must_include + anchors + sample)")

    if dry_run:
        print("[DRY RUN] Exiting.")
        return None

    cmd = [
        "claude", "-p",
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

    print(f"Running claude -p --model {model_id}...")
    start_time = time.time()
    try:
        result = subprocess.run(
            cmd,
            input=user_msg,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=600,  # 10 min for targeted (smaller input/output)
        )
        elapsed = time.time() - start_time
        print(f"Completed in {elapsed:.1f}s | exit: {result.returncode}")
    except subprocess.TimeoutExpired:
        elapsed = time.time() - start_time
        print(f"TIMEOUT after {elapsed:.1f}s")
        result = type("r", (), {"returncode": -1, "stderr": "TIMEOUT", "stdout": ""})()

    raw_text = result.stdout if hasattr(result, "stdout") else ""
    is_valid, parsed, error = validate_json(raw_text)
    if is_valid:
        print(f"JSON valid | archetypes: {len(parsed.get('archetypes', []))} | card_assignments: {len(parsed.get('card_assignments', []))}")
    else:
        print(f"JSON invalid: {error[:200]}")
        if raw_text:
            print(f"Raw output preview: {raw_text[:500]}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_model = model_id.replace("-", "_").replace(".", "_")
    output_file = OUTPUT_DIR / f"{safe_model}_sos_targeted_{timestamp}.json"

    record = {
        "_phase": "Phase 9 — LLM Profiler Viability Test",
        "_model": model_id,
        "_runner": "phase_9_targeted_runner.py (targeted 60-card subset)",
        "_test_type": "targeted",
        "_card_count": len(target_cards),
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
    parser = argparse.ArgumentParser(description="Phase 9 Targeted Profiler Runner")
    parser.add_argument("--model", choices=["sonnet", "opus"], required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run_targeted(args.model, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
