"""
Profiler content-addressed cache.

Cache key = SHA-256 of (prompt_version + "|" + schema_version + "|" + model_id
            + "|" + sorted card text). Re-running with identical inputs reads
from cache; changing the prompt version or model invalidates it automatically.
"""

import hashlib
import json
from pathlib import Path

_CACHE_SUBDIR = ".cache"


def _cache_dir(output_dir: str) -> Path:
    return Path(output_dir) / _CACHE_SUBDIR


def cache_path(cache_key: str, output_dir: str) -> Path:
    return _cache_dir(output_dir) / f"{cache_key[:8]}.json"


def cache_hit(cache_key: str, output_dir: str) -> bool:
    p = cache_path(cache_key, output_dir)
    if not p.exists():
        return False
    # Verify stored key matches (guard against 8-char prefix collision)
    try:
        with open(p, encoding="utf-8") as f:
            stored = json.load(f)
        return stored.get("_cache_key") == cache_key
    except (json.JSONDecodeError, OSError):
        return False


def read_cache(cache_key: str, output_dir: str) -> dict:
    p = cache_path(cache_key, output_dir)
    with open(p, encoding="utf-8") as f:
        stored = json.load(f)
    return stored["output"]


def write_cache(cache_key: str, output: dict, output_dir: str) -> None:
    d = _cache_dir(output_dir)
    d.mkdir(parents=True, exist_ok=True)
    p = cache_path(cache_key, output_dir)
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"_cache_key": cache_key, "output": output}, f, ensure_ascii=False)


def compute_cache_key(
    prompt_version: str,
    schema_version: str,
    model_id: str,
    cards: list[dict],
) -> str:
    """SHA-256 of sorted card content + version identifiers.

    Cards are sorted by name before hashing so insertion-order differences
    in the input don't produce different keys for the same logical card set.
    """
    card_fingerprint = "|".join(
        sorted(f"{c.get('name', '')}|{c.get('oracle_text', '')}" for c in cards)
    )
    payload = f"{prompt_version}|{schema_version}|{model_id}|{card_fingerprint}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
