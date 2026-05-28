"""
The Oracle — Phase 10a LLM Set Profiler package.

Primary exports:
    run_profiler    Main entry point: loads set cards, calls API, validates, caches.
    build_prompt    Combines a versioned template with formatted card data.
    validate_output Schema-validates a parsed profiler output dict.

CLI usage:
    python -m profiler.run_profiler --set SOS --model claude-opus-4-6

See phase_10a_investigation.md §3f for the module design and §4.1 for the
validator gate covering this package.
"""

from profiler.prompt_builder import build_prompt
from profiler.validate import validate_output


def __getattr__(name: str):
    if name == "run_profiler":
        from profiler.run_profiler import main
        return main
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["run_profiler", "build_prompt", "validate_output"]
