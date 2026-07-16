"""sealed_randomizer — demo-only random sealed-pool generator.

Simulates a 6-booster sealed pool for one set by sampling the LOCAL Scryfall bulk
by rarity (the legacy sealed_simulator logic, ported to raw Scryfall dicts). Returns
`pool_raw` in the exact shape run_spine / load_pool consume (a flat list of card
dicts, one entry per physical card; multiples repeated) — so a random pool flows
through the pipeline identically to a preset or pasted pool, images included.

SCOPE / HONESTY:
  * The optimizer spine is SOS-only (Stage 2 = hardcoded SOS engines), so a
    *meaningful* build requires set_code='sos'. Other sets generate a pool but the
    archetype layer would mis-score them.
  * Booster composition is a GENERIC approximation (7 commons, 3 uncommons,
    1 rare-or-mythic, 2 wildcards per pack), not the set's exact collation table.
  * Reuses pool_adapter._card_index()'s cached bulk parse — no second 169MB read.
"""

from __future__ import annotations

import random
from functools import lru_cache

from .pool_adapter import _card_index

_COMMONS_PER_PACK = 7
_UNCOMMONS_PER_PACK = 3
_WILDCARDS_PER_PACK = 2
_MYTHIC_CHANCE = 0.125
_RARITIES = ("common", "uncommon", "rare", "mythic")


@lru_cache(maxsize=4)
def _cards_by_rarity(set_code: str) -> dict:
    """{'common':[dict,...], 'uncommon':[...], 'rare':[...], 'mythic':[...]} for one
    set, deduped by Scryfall id. Built from the adapter's cached bulk parse."""
    seen: set = set()
    buckets: dict = {r: [] for r in _RARITIES}
    for c in _card_index().values():
        if c.get("set") != set_code:
            continue
        cid = c.get("id")
        if cid in seen:
            continue
        seen.add(cid)
        r = c.get("rarity")
        if r in buckets:
            buckets[r].append(c)
    return buckets


def available(set_code: str = "sos") -> dict:
    """{rarity: count} for the set — for diagnostics / availability checks."""
    return {r: len(v) for r, v in _cards_by_rarity(set_code).items()}


def random_pool(set_code: str = "sos", num_boosters: int = 6, seed=None) -> list:
    """Simulate `num_boosters` boosters -> pool_raw (flat list of card dicts,
    multiples repeated). Raises ValueError if the set lacks the rarities to build a
    pack (so the caller can surface an honest error instead of a degenerate pool)."""
    b = _cards_by_rarity(set_code)
    if not b["common"] or not b["uncommon"] or not (b["rare"] or b["mythic"]):
        raise ValueError(
            f"set '{set_code}' lacks the rarities to simulate boosters: "
            f"{ {r: len(v) for r, v in b.items()} }"
        )
    rng = random.Random(seed)
    pool: list = []

    def pick(bucket: str):
        return rng.choice(b[bucket])

    for _ in range(num_boosters):
        for _ in range(_COMMONS_PER_PACK):
            pool.append(pick("common"))
        for _ in range(_UNCOMMONS_PER_PACK):
            pool.append(pick("uncommon"))
        # rare/mythic slot
        if b["mythic"] and rng.random() < _MYTHIC_CHANCE:
            pool.append(pick("mythic"))
        else:
            pool.append(pick("rare") if b["rare"] else pick("mythic"))
        # wildcard slots (any rarity, weighted)
        for _ in range(_WILDCARDS_PER_PACK):
            roll = rng.random()
            if roll < 0.65:
                pool.append(pick("common"))
            elif roll < 0.90:
                pool.append(pick("uncommon"))
            elif roll < 0.98 and b["rare"]:
                pool.append(pick("rare"))
            else:
                pool.append(pick("mythic") if b["mythic"] else pick("rare"))
    return pool
