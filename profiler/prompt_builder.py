"""
Prompt construction for the profiler.

- load_template(): reads a versioned markdown prompt file
- format_cards_for_prompt(): slim JSON card list (name/oracle_text/mana_cost/type_line/rarity)
- build_prompt(): combines template + formatted card data into the user message
- compute_cache_key(): SHA-256 for content-addressed caching (delegates to cache.py)
- load_set_cards(): loads slim card dicts for a set from oracle_cards.json
"""

import json
import logging
from pathlib import Path

from profiler.cache import compute_cache_key  # re-exported for callers

logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).parent / "prompts"
_ORACLE_CARDS_PATH = Path("oracle_cards.json")

# Types that Stage 1 loader skips — mirror that logic without importing Card/scoring
_SKIP_TYPE_FRAGMENTS = ("Land", "Token")


def load_template(version: str) -> str:
    """Read profiler/prompts/profiler_prompt_<version>.md and return the prompt text.

    Extracts text between '## PROMPT TEXT' and 'END OF PROMPT' markers if present;
    otherwise returns the full file content stripped of frontmatter.
    """
    path = _PROMPTS_DIR / f"profiler_prompt_{version}.md"
    if not path.exists():
        raise FileNotFoundError(
            f"Prompt template not found: {path}. "
            f"Available versions: {[p.stem for p in _PROMPTS_DIR.glob('profiler_prompt_*.md')]}"
        )
    raw = path.read_text(encoding="utf-8")

    start_marker = "## PROMPT TEXT"
    end_marker = "END OF PROMPT"

    start_idx = raw.find(start_marker)
    if start_idx != -1:
        text = raw[start_idx + len(start_marker):]
        end_idx = text.find(end_marker)
        if end_idx != -1:
            text = text[:end_idx]
        return text.strip()

    # No markers — strip markdown frontmatter (lines before first blank line after ---)
    lines = raw.split("\n")
    content_start = 0
    for i, line in enumerate(lines):
        if line.strip() == "---" and i > 2:
            content_start = i + 1
            break
    return "\n".join(lines[content_start:]).strip()


def format_cards_for_prompt(cards: list[dict], set_code: str) -> str:
    """Serialize slim card list as the JSON block that goes into the user message."""
    return json.dumps(
        {"set_code": set_code.upper(), "cards": cards},
        indent=2,
        ensure_ascii=False,
    )


def build_prompt(cards: list[dict], template: str, set_code: str = "") -> str:
    """Combine the prompt template with formatted card data into a single user message."""
    card_block = format_cards_for_prompt(cards, set_code)
    label = f"{set_code.upper()} CARD DATA" if set_code else "CARD DATA"
    return (
        f"{template}\n\n"
        f"---\n\n"
        f"## {label}\n\n"
        f"```json\n{card_block}\n```"
    )


def load_set_cards(set_code: str) -> list[dict]:
    """Load slim card dicts for a set from oracle_cards.json.

    Filters oracle_cards.json by set == set_code (case-insensitive). Skips lands,
    tokens, and basic non-playables. For DFCs (cards with card_faces), uses the
    front face (card_faces[0]) for oracle_text and mana_cost — mirrors the skip and
    face-selection logic in stage1_card_loader.py without importing the scoring stack.

    Returns a list of slim dicts: {name, oracle_text, mana_cost, type_line, rarity}.
    Raises FileNotFoundError if oracle_cards.json is missing.
    Raises ValueError if no cards are found for set_code.
    """
    if not _ORACLE_CARDS_PATH.exists():
        raise FileNotFoundError(
            f"oracle_cards.json not found at {_ORACLE_CARDS_PATH.resolve()}. "
            "Run the data refresh to download Scryfall bulk data."
        )

    target = set_code.lower()
    logger.info("Loading oracle_cards.json and filtering for set '%s'...", target)

    with open(_ORACLE_CARDS_PATH, encoding="utf-8") as f:
        all_cards = json.load(f)

    slim_cards: list[dict] = []
    skipped_land = skipped_token = skipped_other = 0

    for card in all_cards:
        if card.get("set", "").lower() != target:
            continue

        type_line = card.get("type_line", "")

        # Skip lands and tokens (same criteria as stage1_card_loader.load_card_from_scryfall)
        if any(frag in type_line for frag in _SKIP_TYPE_FRAGMENTS):
            if "Land" in type_line:
                skipped_land += 1
            else:
                skipped_token += 1
            continue

        # DFC handling: use front face for text fields, top-level for rarity
        faces = card.get("card_faces")
        if faces:
            if not faces:
                skipped_other += 1
                continue
            front = faces[0]
            oracle_text = front.get("oracle_text", "")
            mana_cost = front.get("mana_cost") or card.get("mana_cost", "")
            # For DFC type_line: use top-level if available, else front face
            type_line = card.get("type_line") or front.get("type_line", "")
        else:
            oracle_text = card.get("oracle_text", "")
            mana_cost = card.get("mana_cost", "")

        slim_cards.append({
            "name": card.get("name", ""),
            "oracle_text": oracle_text,
            "mana_cost": mana_cost,
            "type_line": type_line,
            "rarity": card.get("rarity", ""),
        })

    logger.info(
        "Set '%s': %d cards loaded, %d lands skipped, %d tokens skipped, %d other skipped",
        target, len(slim_cards), skipped_land, skipped_token, skipped_other,
    )

    if not slim_cards:
        raise ValueError(
            f"No cards found for set code '{set_code}'. "
            "Check that oracle_cards.json is current and the set code is correct "
            f"(Scryfall lowercase codes, e.g. 'sos' not 'SOS'). "
            "If this is a recently released set, run the data refresh first."
        )

    return slim_cards
