"""
Phase 9 — Grok Input Package Builder
=======================================
Produces a compact, paste-friendly version of the SOS profiler prompt + card
data for Anthony to run manually in Grok (x.com chat).

Grok has a context window that may not fit 220 full Scryfall cards. This script:
1. Produces a compact card list (name, mana_cost, type_line, oracle_text only)
2. Strips Scryfall URLs and image data
3. Splits into a part-1 (prompt + archetypes context) and part-2 (card data)
   if the combined character count exceeds a threshold.

Output:
    phase_9_profiler_outputs/grok_input_part1.txt  — prompt + instructions
    phase_9_profiler_outputs/grok_input_part2.txt  — card data (if split needed)
    phase_9_profiler_outputs/grok_sos_PENDING.json — placeholder for Anthony's output

Usage:
    python phase_9_grok_package_builder.py
"""

import json
from pathlib import Path

CARDS_FILE = Path("phase_9_sos_cards.json")
PROMPT_FILE = Path("phase_9_profiler_prompt.md")
OUTPUT_DIR = Path("phase_9_profiler_outputs")

# Grok practical context limit for paste workflow (conservative estimate)
CHAR_LIMIT = 80_000


def compact_card(card: dict) -> str:
    """Format a card as a compact text block."""
    name = card.get("name", "Unknown")
    cost = card.get("mana_cost", "")
    cmc = card.get("cmc", 0)
    type_line = card.get("type_line", "")
    oracle = card.get("oracle_text", "")
    colors = "".join(card.get("colors", []) or ["C"])
    kw = ", ".join(card.get("keywords", []))

    parts = [f"[{name}] ({cost}, {colors})", f"  Type: {type_line}"]
    if oracle:
        parts.append(f"  Text: {oracle}")
    if kw:
        parts.append(f"  Keywords: {kw}")
    pw = card.get("power")
    tou = card.get("toughness")
    if pw and tou:
        parts.append(f"  P/T: {pw}/{tou}")
    return "\n".join(parts)


def load_prompt_text() -> str:
    """Extract the user-message portion of the prompt."""
    raw = PROMPT_FILE.read_text(encoding="utf-8")
    start_marker = "## PROMPT TEXT (passed to model as user message)"
    end_marker = "---\n\nEND OF PROMPT"
    start = raw.find(start_marker)
    if start == -1:
        return raw
    text = raw[start + len(start_marker):]
    end = text.find(end_marker)
    if end != -1:
        text = text[:end]
    return text.strip()


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    with open(CARDS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    cards = data["cards"]

    prompt_text = load_prompt_text()
    card_lines = [compact_card(c) for c in cards]
    card_block = "\n\n".join(card_lines)

    full_text = (
        f"{prompt_text}\n\n"
        f"---\n\n"
        f"## SOS CARD DATA ({len(cards)} cards)\n\n"
        f"{card_block}"
    )

    if len(full_text) <= CHAR_LIMIT:
        # Single-part paste
        part1 = full_text
        part2 = None
    else:
        # Split: part 1 = prompt, part 2 = card data
        part1 = (
            f"{prompt_text}\n\n"
            f"---\n\n"
            f"I will send you the card data in the next message. "
            f"When you receive it, produce the JSON output in the schema shown above.\n\n"
            f"Reply 'Ready' when you have understood the instructions."
        )
        part2 = (
            f"## SOS CARD DATA ({len(cards)} cards)\n\n"
            f"{card_block}\n\n"
            f"---\n\n"
            f"Now produce the full JSON profiler output as instructed."
        )
        print(f"Split needed: {len(full_text)} chars > {CHAR_LIMIT} limit")

    # Write files
    part1_file = OUTPUT_DIR / "grok_input_part1.txt"
    part1_file.write_text(part1, encoding="utf-8")
    print(f"Wrote {part1_file} ({len(part1)} chars)")

    if part2:
        part2_file = OUTPUT_DIR / "grok_input_part2.txt"
        part2_file.write_text(part2, encoding="utf-8")
        print(f"Wrote {part2_file} ({len(part2)} chars)")
        print("\nGrok workflow:")
        print("  1. Paste grok_input_part1.txt into Grok chat")
        print("  2. Wait for 'Ready' reply")
        print("  3. Paste grok_input_part2.txt")
        print("  4. Copy Grok's JSON response")
    else:
        print("\nGrok workflow:")
        print("  1. Paste grok_input_part1.txt into Grok chat (single paste)")
        print("  2. Copy Grok's JSON response")

    print("  5. Save response to: phase_9_profiler_outputs/grok_sos_<timestamp>.json")
    print("     Format: { \"_model\": \"grok\", \"_generated_at\": \"<ISO timestamp>\",")
    print("               \"_raw_text\": \"<paste here>\", \"profiler_output\": <JSON if valid> }")

    # Write placeholder output file
    placeholder_file = OUTPUT_DIR / "grok_sos_PENDING.json"
    placeholder = {
        "_phase": "Phase 9 — LLM Profiler Viability Test",
        "_model": "grok",
        "_status": "PENDING — Anthony runs manually via x.com paste workflow",
        "_input_package": str(part1_file),
        "_instructions": (
            "Run grok_input_part1.txt (and part2 if it exists) in Grok. "
            "Paste raw JSON output into this file as 'profiler_output'. "
            "Record timestamps and any notes."
        ),
        "_generated_at": None,
        "_elapsed_seconds": None,
        "_json_valid": None,
        "_raw_text": None,
        "profiler_output": None,
    }
    with open(placeholder_file, "w", encoding="utf-8") as f:
        json.dump(placeholder, f, indent=2)
    print(f"\nWrote placeholder: {placeholder_file}")
    print("Update this file after Anthony completes the Grok run.")


if __name__ == "__main__":
    main()
