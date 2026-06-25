"""names_to_pool — pasted card list -> raw Scryfall pool dicts, fully OFFLINE.

Pure, no network. Resolves names against the local `oracle_cards.json` bulk
(the same Scryfall dict shape `run_spine` / `load_pool` consume). The name->dict
index mirrors the in-repo pattern `removal_depth.build_card_index` (front-face
fallback for DFC `A // B` names) and adds case-insensitive matching + line
parsing (`Nx ` / `N ` quantity prefixes, and a tolerant strip of an Arena-export
`(SET) collector` tail so a pasted Arena sealed list resolves).

Public API:
    names_to_pool(text) -> (pool_raw: list[dict], unresolved: list[str])
    parse_lines(text)   -> list[(qty: int, name: str)]
    warm_index()        -> int   # build/cache the index, return its size
"""

from __future__ import annotations

import json
import re
from functools import lru_cache

from .data_paths import find_data_file

ORACLE_CARDS = "oracle_cards.json"

# "3x Name", "3 Name", "3xName" (qty optional). No MTG card name begins with
# "<digits> ", so a leading number is always a quantity.
_QTY_RE = re.compile(r"^(?:(\d+)\s*[xX]?\s+)?(.+?)\s*$")

# Arena deck export tail: "... (M21) 162" / "... (OTJ) 0123a". Tolerant strip so a
# pasted Arena sealed list ("save as deck" workaround) resolves to bare names.
_ARENA_TAIL_RE = re.compile(r"\s*\([0-9A-Za-z]{2,5}\)\s+[0-9A-Za-z★\-]+\s*$")


@lru_cache(maxsize=1)
def _card_index() -> dict:
    """name(lowercased) -> Scryfall dict. Built once, cached. Offline file read.

    DFC `A // B`: index both the full name and the front-face `A` (matches the
    repo's build_card_index)."""
    path = find_data_file(ORACLE_CARDS)
    raw = json.loads(path.read_text(encoding="utf-8"))
    cards = raw["cards"] if isinstance(raw, dict) and "cards" in raw else raw
    idx: dict = {}
    for c in cards:
        nm = c.get("name", "")
        if not nm:
            continue
        idx.setdefault(nm.lower(), c)
        if " // " in nm:
            idx.setdefault(nm.split(" // ")[0].lower(), c)
    return idx


def warm_index() -> int:
    """Force-build the index (e.g. at server startup so the first /build isn't
    cold). Returns the number of resolvable name keys."""
    return len(_card_index())


def _parse_line(line: str) -> tuple[int, str]:
    m = _QTY_RE.match(line)
    qty = int(m.group(1)) if m and m.group(1) else 1
    name = (m.group(2) if m else line).strip()
    name = _ARENA_TAIL_RE.sub("", name).strip()
    return qty, name


def parse_lines(text: str) -> list[tuple[int, str]]:
    """Parse pasted text -> [(qty, name)]. Blank lines and `#` comments skipped."""
    out: list[tuple[int, str]] = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        qty, name = _parse_line(line)
        if name:
            out.append((qty, name))
    return out


def names_to_pool(text: str) -> tuple[list, list]:
    """Resolve a pasted list to (pool_raw, unresolved).

    pool_raw  : list of raw Scryfall dicts (qty copies each), ready for run_spine.
    unresolved: names that did not resolve (order-preserved, de-duplicated) — always
                surfaced to the caller, never silently dropped.
    """
    idx = _card_index()
    pool_raw: list = []
    unresolved: list = []
    seen_unresolved: set = set()
    for qty, name in parse_lines(text):
        card = idx.get(name.lower())
        if card is None and " // " in name:
            card = idx.get(name.split(" // ")[0].lower())
        if card is None:
            if name.lower() not in seen_unresolved:
                seen_unresolved.add(name.lower())
                unresolved.append(name)
            continue
        pool_raw.extend([card] * max(1, qty))
    return pool_raw, unresolved
