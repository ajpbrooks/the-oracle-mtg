"""
Prompt construction for the profiler.

- load_template(): reads a versioned markdown prompt file
- format_cards_for_prompt(): slim JSON card list (name/oracle_text/mana_cost/type_line/rarity)
- build_prompt(): combines template + formatted card data into the user message
- compute_cache_key(): SHA-256 for content-addressed caching (delegates to cache.py)
- load_set_cards(): loads slim card dicts for a set, resolving multi-code "pools"

Pool model (Phase 10c / D10c-8)
-------------------------------
A profiled "set" is a POOL = an ordered list of slices, each a filter over a
Scryfall bulk file:

    _Slice(bulk, set_code, predicate, source)

The slim dicts from every slice are unioned and deduped by oracle_id (one
representative print per oracle card). Most sets are a single slice over the
Oracle dedup bulk (oracle_cards.json) and stay byte-identical to the pre-pool
loader. Codes registered in POOL_SPECS auto-expand to a composite pool; e.g.
`msh` (Marvel) = the msh main set loaded ALL-DEFAULT (which recovers 2 cards the
dedup bulk files under their original set) UNION the 60 "Marvel Super Heroes
Source Material" bonus-sheet reprints carried under the `mar` umbrella.
See marvel_multicode_pool_loader_brief.md / phase_10c_decisions.md (D10c-7/-8).
"""

import gc
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from profiler.cache import compute_cache_key  # re-exported for callers

logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).parent / "prompts"

# Scryfall bulk files (repo root; gitignored, fetched by refresh_data.py).
_ORACLE_CARDS_PATH = Path("oracle_cards.json")    # dedup bulk: one entry per oracle_id
_DEFAULT_CARDS_PATH = Path("default-cards.json")  # all-prints bulk: one entry per print
_BULK_PATHS = {"oracle": _ORACLE_CARDS_PATH, "default": _DEFAULT_CARDS_PATH}

# Types that Stage 1 loader skips — mirror that logic without importing Card/scoring
_SKIP_TYPE_FRAGMENTS = ("Land", "Token")

# The five slim fields the profiler prompt carries, in order. load_set_cards may
# attach provenance keys (e.g. "source") to a slim dict; format_cards_for_prompt
# projects to exactly these so the model-facing card-block shape stays unchanged.
_PROMPT_FIELDS = ("name", "oracle_text", "mana_cost", "type_line", "rarity")

# Marvel Source Material discriminator (D10c-8 §3): within the `mar` umbrella,
# released_at isolates the 60 MSH Source Material (IN scope, 2026-06-26) from the
# 40 Spider-Man Source Material (OUT of scope, 2025-09-26). collector_number
# (41–100 vs 1–40) independently confirms. NOT promo_types — the §3 trap:
# 'sourcematerial' tags only 13/60 of the MSH cards but 40/40 of the SPM cards.
_MSH_SOURCE_MATERIAL_RELEASE = "2026-06-26"


@dataclass(frozen=True)
class _Slice:
    """One component of a pool: a filtered view of a Scryfall bulk file.

    bulk:      "oracle" (oracle_cards.json) or "default" (default-cards.json).
    set_code:  Scryfall set code to match on `set` (case-insensitive).
    predicate: optional extra per-card filter, e.g. a released_at gate.
    source:    optional provenance tag attached to each slim dict from this slice
               (carried on the returned dict; projected out of the prompt).
    """

    bulk: str
    set_code: str
    predicate: Optional[Callable[[dict], bool]] = None
    source: Optional[str] = None


# POOL_SPECS — primary set code -> composite pool. A code present here auto-expands
# (D10c-8 ruling 2: no --pool flag); a code absent falls through to a single oracle
# slice, byte-identical to the pre-pool loader (regression-guarded by sos=252 /
# tmt=181). The Marvel pool (~314 unique nonland) is the default `--set msh` path.
POOL_SPECS: dict[str, list[_Slice]] = {
    "msh": [
        # msh main set, ALL-DEFAULT (D10c-8 ruling 1). Loading from the all-prints
        # bulk + representative-print dedup recovers the 2 nonland cards the dedup
        # bulk files under their original set (Crimson Operative, Hero in Training)
        # -> 256 nonland, vs 254 from oracle_cards.json.
        _Slice(bulk="default", set_code="msh"),
        # The 60 MSH Source Material bonus-sheet reprints -> 58 unique nonland
        # (after the Heroic Intervention x3 in-slice collapse).
        _Slice(
            bulk="default",
            set_code="mar",
            predicate=lambda c: c.get("released_at") == _MSH_SOURCE_MATERIAL_RELEASE,
            source="bonus_sheet",
        ),
    ],
}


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
    """Serialize the slim card list as the JSON block for the user message.

    Projects each card to the canonical prompt fields, dropping any provenance keys
    (e.g. "source"), so the model-facing card-block shape is identical across pool
    types — a single-slice set and a composite pool emit the same schema.
    """
    projected = [{k: c.get(k, "") for k in _PROMPT_FIELDS} for c in cards]
    return json.dumps(
        {"set_code": set_code.upper(), "cards": projected},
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


# ---------------------------------------------------------------------------
# Pool loading
# ---------------------------------------------------------------------------

def _read_bulk(bulk: str) -> list[dict]:
    """Load and parse a Scryfall bulk file. Raises FileNotFoundError with a refresh hint."""
    path = _BULK_PATHS[bulk]
    if not path.exists():
        raise FileNotFoundError(
            f"{path.name} not found at {path.resolve()}. "
            "Run the data refresh (python refresh_data.py --download-only) to "
            "download Scryfall bulk data."
        )
    logger.info("Loading %s ...", path.name)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _slim_from_card(card: dict) -> dict:
    """Build the slim prompt dict from a Scryfall card object.

    For DFCs (card_faces present) uses the front face for oracle_text/mana_cost and
    top-level type_line/rarity — mirrors stage1_card_loader without importing the
    scoring stack. Extraction is identical to the pre-pool loader, so a single
    oracle slice stays byte-identical to today.
    """
    type_line = card.get("type_line", "")
    faces = card.get("card_faces")
    if faces:
        front = faces[0]
        oracle_text = front.get("oracle_text", "")
        mana_cost = front.get("mana_cost") or card.get("mana_cost", "")
        type_line = card.get("type_line") or front.get("type_line", "")
    else:
        oracle_text = card.get("oracle_text", "")
        mana_cost = card.get("mana_cost", "")
    return {
        "name": card.get("name", ""),
        "oracle_text": oracle_text,
        "mana_cost": mana_cost,
        "type_line": type_line,
        "rarity": card.get("rarity", ""),
    }


def _oracle_key(card: dict, index: int) -> str:
    """Dedup key. Prefer oracle_id; fall back to a per-card unique sentinel so a card
    lacking oracle_id is never collapsed away (preserves single-slice parity)."""
    return card.get("oracle_id") or card.get("id") or f"__noid__{index}"


def _load_slice(cards: list[dict], sl: _Slice, seen: set, counters: dict) -> list[dict]:
    """Resolve one slice to an ordered list of slim dicts.

    Dedup by oracle_id within the slice — representative print = first occurrence in
    bulk file order (all prints of an oracle card share the slim fields, so the pick
    only affects which object is read, not the output). `seen` carries oracle keys
    already emitted by earlier slices, so a card shared across slices is not
    double-counted (cross-slice dedup, first slice wins). Lands/tokens are skipped
    by type_line fragment, mirroring the Stage 1 loader.
    """
    target = sl.set_code.lower()
    rep_card: dict[str, dict] = {}   # oracle_key -> representative card
    rep_order: list[str] = []        # oracle_keys in file order

    for idx, card in enumerate(cards):
        if card.get("set", "").lower() != target:
            continue
        # default bulk is one object per print; ignore non-English variants so a
        # foreign print can't become the representative. (oracle bulk is already
        # one-per-oracle and language-canonical, so this never applies there.)
        if sl.bulk == "default" and card.get("lang") != "en":
            continue
        if sl.predicate is not None and not sl.predicate(card):
            continue
        key = _oracle_key(card, idx)
        if key in seen:
            counters["dup"] += 1   # already emitted by an earlier slice
            continue
        if key in rep_card:
            counters["dup"] += 1   # additional print of a card already in this slice
            continue
        rep_card[key] = card
        rep_order.append(key)

    out: list[dict] = []
    for key in rep_order:
        card = rep_card[key]
        type_line = card.get("type_line", "")
        if any(frag in type_line for frag in _SKIP_TYPE_FRAGMENTS):
            counters["land" if "Land" in type_line else "token"] += 1
            continue
        slim = _slim_from_card(card)
        if sl.source:
            slim["source"] = sl.source
        out.append(slim)
        seen.add(key)
    return out


def load_set_cards(set_code: str) -> list[dict]:
    """Load slim card dicts for a set or composite pool.

    Resolves set_code to a pool spec: a code in POOL_SPECS expands to its composite
    pool; any other code is a single slice over oracle_cards.json — byte-identical to
    the pre-pool loader. Slices are unioned and deduped by oracle_id.

    Returns slim dicts {name, oracle_text, mana_cost, type_line, rarity}, with an
    optional "source" provenance key on cards from a tagged slice (projected out of
    the prompt by format_cards_for_prompt).

    Raises FileNotFoundError if a required bulk file is missing; ValueError if the
    resolved pool is empty.
    """
    target = set_code.lower()
    spec = POOL_SPECS.get(target)
    if spec is None:
        spec = [_Slice(bulk="oracle", set_code=target)]
        logger.info("Loading set '%s' (single-code oracle slice)...", target)
    else:
        logger.info(
            "Loading pool '%s' (%d slices: %s)...",
            target, len(spec), ", ".join(f"{s.bulk}:{s.set_code}" for s in spec),
        )

    counters = {"land": 0, "token": 0, "dup": 0}
    seen: set = set()
    slim_cards: list[dict] = []

    # Read each distinct bulk once (default-cards.json is ~547 MB), in first-use
    # order, then free it before loading the next.
    bulks_in_order: list[str] = []
    for s in spec:
        if s.bulk not in bulks_in_order:
            bulks_in_order.append(s.bulk)

    for bulk in bulks_in_order:
        cards = _read_bulk(bulk)
        for s in spec:
            if s.bulk != bulk:
                continue
            slice_out = _load_slice(cards, s, seen, counters)
            tag = f" [{s.source}]" if s.source else ""
            logger.info("  slice %s:%s%s -> %d nonland", s.bulk, s.set_code, tag, len(slice_out))
            slim_cards.extend(slice_out)
        del cards
        gc.collect()

    tagged = sum(1 for c in slim_cards if c.get("source"))
    logger.info(
        "Pool '%s': %d unique nonland (%d main + %d tagged); "
        "%d lands, %d tokens, %d dup prints skipped",
        target, len(slim_cards), len(slim_cards) - tagged, tagged,
        counters["land"], counters["token"], counters["dup"],
    )

    if not slim_cards:
        raise ValueError(
            f"No cards found for set code '{set_code}'. "
            "Check that the bulk data is current and the set code is correct "
            "(Scryfall lowercase codes, e.g. 'sos' not 'SOS'). "
            "If this is a recently released set, run the data refresh first."
        )

    return slim_cards
