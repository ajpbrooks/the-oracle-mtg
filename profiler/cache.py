"""
Profiler content-addressed cache.

Cache key = SHA-256 of (prompt CONTENT + schema CONTENT + model_id + sorted
card text), with the prompt/schema version strings folded in as salt. Re-running
with identical inputs reads from cache; editing the prompt template or schema —
even in place, without bumping the version string — changes the content hash and
invalidates the cache automatically (D10c-4: the version-string trap, where an
in-place v4 edit silently returned the pre-edit cached output).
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
    prompt_content: str,
    schema_content: dict | str | None = None,
) -> str:
    """SHA-256 of prompt CONTENT + schema CONTENT + model + sorted card content.

    Keys on the actual prompt-template CONTENT and schema CONTENT — not just the
    version strings — so editing a prompt or schema *in place* (e.g. the Phase 10c
    v4 prompt edits) auto-invalidates the cache instead of silently returning the
    pre-edit output (D10c-4, the version-string trap). The version strings are
    still folded in as salt (they disambiguate a rename that preserves content),
    but content is what makes a stale cache impossible. `prompt_content` is
    mandatory: a caller that omits it would reintroduce the trap, so it fails loud.

    Cards are sorted by name before hashing so insertion-order differences
    in the input don't produce different keys for the same logical card set.
    """
    prompt_hash = hashlib.sha256(prompt_content.encode("utf-8")).hexdigest()
    if schema_content is None:
        schema_repr = ""
    elif isinstance(schema_content, str):
        schema_repr = schema_content
    else:
        schema_repr = json.dumps(schema_content, sort_keys=True, ensure_ascii=False)
    schema_hash = hashlib.sha256(schema_repr.encode("utf-8")).hexdigest()

    card_fingerprint = "|".join(
        sorted(f"{c.get('name', '')}|{c.get('oracle_text', '')}" for c in cards)
    )
    payload = (
        f"{prompt_version}|{prompt_hash}|{schema_version}|{schema_hash}"
        f"|{model_id}|{card_fingerprint}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
