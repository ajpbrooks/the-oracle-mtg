"""
The Oracle — Configuration and Anthropic client factory.

SaaS-ready pattern:
- Today: reads API key from env var (with .env file fallback for local dev).
- Production: same code, platform secrets supply the env var.
- Multi-tenant SaaS: get_anthropic_client() can grow a tenant_id parameter
  and wrap calls with per-tenant usage accounting — the classifier code
  never has to change.

The factory function (vs. a module-level global client) costs nothing today
and saves a refactor when per-tenant isolation or test mocking becomes
important later.
"""

from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv(path: Path = Path(".env")) -> None:
    """Minimal .env loader — avoids the python-dotenv dependency."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        # Shell env vars win over .env, BUT an empty string counts as unset —
        # otherwise a shell that exports `ANTHROPIC_API_KEY=""` silently blocks
        # the real key in .env from ever loading.
        if not os.environ.get(key):
            os.environ[key] = value


# Load .env once at import time
_load_dotenv()


def get_api_key() -> str:
    """Resolve Anthropic API key. Raises if unset."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. "
            "Put it in .env at the project root or set it in your shell."
        )
    return key


def get_max_spend_usd() -> float:
    """Spend cap for the current process. Default $1.00."""
    raw = os.environ.get("ORACLE_MAX_SPEND_USD", "1.00")
    try:
        return float(raw)
    except ValueError:
        return 1.00


def get_anthropic_client():
    """
    Factory for the Anthropic client.

    Today: fresh client using the env-resolved key.
    Tomorrow: wrap with per-tenant context / usage metering.
    """
    import anthropic  # lazy import so --help / tests work without SDK installed
    return anthropic.Anthropic(api_key=get_api_key())
