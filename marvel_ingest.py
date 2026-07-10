"""
marvel_ingest.py — opened-pool ingestion for the Marvel (msh) instrument
========================================================================

Turns a sealed-pool *name list* (a `marvel_capture/*.md` capture file, or a
plain one-name-per-line text file) into the Stage-2 pool contract: a list of
raw Scryfall card dicts that `stage2_archetype_selector.load_pool` /
`orchestrator.run_spine` consume directly.

Phase A scope (the measurement instrument, NOT the product)
-----------------------------------------------------------
This is the ingestion leg of the Marvel Phase A spine. It resolves opened-pool
card names against the committed Marvel card data and hands the matched Scryfall
objects to the (profiler-driven) spine. Every build the spine emits off this
ingestion is stamped `provisional=True` upstream — see `orchestrator.run_spine`.

Tracked-dependency discipline (Phase A Q3 ruling, 2026-07-09)
-------------------------------------------------------------
Depends ONLY on already-tracked code + data:
  - `removal_depth.build_card_index`  (name -> Scryfall dict, DFC front-face aware)
  - `marvel_msh_card_data.json`       (the committed 314-card Marvel pool data)
It does NOT import the `marvel_capture/validate_capture.py` kit script (that is a
capture-QA convenience tool, not a production dependency); the resolve logic here
is a small, self-contained reuse of `build_card_index`.
"""

from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Optional

import removal_depth as rd

# Committed Marvel card data (repo root). The 314-card msh∪mar-bonus pool that
# `profiler/prompt_builder.load_set_cards("msh")` also indexes.
DEFAULT_CARD_DATA = "marvel_msh_card_data.json"

# Capture-file section header for the opened pool (see marvel_capture/TEMPLATE.md).
_POOL_SECTION = "POOL"



_QTY_RE = re.compile(r"^(\d+)\s*[xX]?\s+(.+)$")


def _norm_card_line(line: str):
    """(count, name) from a capture line, tolerating Arena 'N Card' / 'Nx Card'
    quantity prefixes and trailing ' # ...' inline comments. count >= 1."""
    if "#" in line:
        line = line.split("#", 1)[0].strip()
    m = _QTY_RE.match(line)
    if m:
        return int(m.group(1)), m.group(2).strip()
    return 1, line


def parse_capture_names(md_path, section: str = _POOL_SECTION) -> list[str]:
    """
    Extract the card-name list from one `## <section>` block of a capture .md.

    The capture format (marvel_capture/TEMPLATE.md) is markdown with `## POOL`
    and `## DECK` sections, one card name per line. Lines that are blank, a
    `LANDS: ...` shorthand, or a `- key: value` META-style line are skipped so
    the same parser tolerates the DECK section's land shorthand.
    """
    text = Path(md_path).read_text(encoding="utf-8")
    # Grab everything under `## <section>` up to the next `## ` header (or EOF).
    m = re.search(
        rf"^##\s*{re.escape(section)}\b\s*\n(.*?)(?=^##\s|\Z)",
        text,
        re.DOTALL | re.MULTILINE,
    )
    if not m:
        return []
    names = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line:
            continue
        if line.upper().startswith("LANDS:"):
            continue  # deck land shorthand, not a pool spell
        if line.startswith("- ") or line.startswith("#"):
            continue  # stray meta / sub-header
        cnt, nm = _norm_card_line(line)
        if nm:
            names.extend([nm] * cnt)
    return names


def parse_plain_names(txt_path) -> list[str]:
    """Read a plain one-name-per-line text file (blank lines / `#` comments skipped)."""
    text = Path(txt_path).read_text(encoding="utf-8")
    names = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        names.append(line)
    return names


def resolve_names(names: list[str], index: dict) -> tuple[list[dict], list[tuple]]:
    """
    Resolve a name list against a `build_card_index` map.

    Returns (pool, missing):
      - pool    : list of raw Scryfall dicts (in input order, resolved cards only)
      - missing : list of (name, suggestion) for names not found, where suggestion
                  is the closest index key (difflib, cutoff 0.6) or None.

    Front-face fallback: a DFC name typed as either "A" or "A // B" resolves,
    because `build_card_index` keys both the full name and its front face.
    """
    keys = list(index.keys())
    pool: list[dict] = []
    missing: list[tuple] = []
    for name in names:
        card = index.get(name) or index.get(name.split(" // ")[0].strip())
        if card is not None:
            pool.append(card)
        else:
            close = difflib.get_close_matches(name, keys, n=1, cutoff=0.6)
            missing.append((name, close[0] if close else None))
    return pool, missing


def ingest_pool(
    source,
    cards_path: str = DEFAULT_CARD_DATA,
    section: str = _POOL_SECTION,
) -> tuple[list[dict], list[tuple]]:
    """
    High-level entry: a capture-`.md` (or plain name-list) path -> (pool, missing).

    `.md` sources are parsed for their `## <section>` block (default POOL);
    any other extension is read as a plain one-name-per-line list. The returned
    `pool` is the Stage-2 contract (raw Scryfall dicts) ready for
    `run_spine(pool, engine_set=<msh EngineSet>)`.
    """
    src = Path(source)
    names = (
        parse_capture_names(src, section=section)
        if src.suffix.lower() == ".md"
        else parse_plain_names(src)
    )
    index = rd.build_card_index(cards_path)
    return resolve_names(names, index)
