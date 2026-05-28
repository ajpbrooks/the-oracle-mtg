"""
profiler/screen.py — Stage 1 base_quality screen for profiler nominations.

Reads a profiler output JSON, scores every nominated card via Stage 1's
card_quality_scorer.score_card(), and writes a parallel *_screened.json artifact
with per-card passes_base_quality_screen annotations.

This is the "objective floor + audit trail" layer in the three-filter architecture:
    LLM profiler → Stage 1 base_quality screen → human edit pass.

The screen does NOT mutate the profiler output. Override happens at human edit pass.

DEFAULT_THRESHOLD (0.60) is a placeholder per §4.2 brief. base_quality scores are
on a 0-10 scale (vanilla 1/1 ≈ 3.5, strong bomb ≥ 8.0). Calibrate the threshold
before treating it as a meaningful gate — at 0.60 almost everything passes, which is
intentional while the screen is being introduced.

CLI:
    python -m profiler.screen <profiler_output.json>
    python -m profiler.screen <profiler_output.json> --threshold 5.5
    python -m profiler.screen <profiler_output.json> --oracle-cards /path/to/oracle_cards.json
"""

import argparse
import copy
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

DEFAULT_THRESHOLD = 0.60
_ORACLE_CARDS_PATH = Path("oracle_cards.json")


# ---------------------------------------------------------------------------
# Name index
# ---------------------------------------------------------------------------

def build_name_index(oracle_cards_path: Path) -> dict:
    """Build card name → Scryfall dict lookup from oracle_cards.json."""
    with open(oracle_cards_path, encoding="utf-8") as f:
        all_cards = json.load(f)
    idx = {}
    for card in all_cards:
        name = card.get("name", "")
        if name:
            idx[name] = card
    return idx


# ---------------------------------------------------------------------------
# Card scoring
# ---------------------------------------------------------------------------

def _score_one_card(name: str, name_idx: dict) -> float | None:
    """Look up name in Scryfall index, score via Stage 1. Returns base_quality or None."""
    try:
        from stage1_card_loader import load_card_from_scryfall
        from card_quality_scorer import score_card
    except ImportError as exc:
        raise ImportError(
            f"Cannot import Stage 1 modules: {exc}. "
            "Run screen.py from the repo root (the directory containing "
            "card_quality_scorer.py and stage1_card_loader.py)."
        ) from exc

    scryfall_dict = name_idx.get(name)
    if scryfall_dict is None:
        return None

    try:
        card_obj = load_card_from_scryfall(scryfall_dict)
        if card_obj is None:
            return None
        return score_card(card_obj)["base_quality"]
    except Exception as exc:
        logger.warning("Scoring failed for '%s': %s", name, exc)
        return None


# ---------------------------------------------------------------------------
# Core screening logic
# ---------------------------------------------------------------------------

def run_screen(
    profiler_output: dict,
    name_idx: dict,
    threshold: float = DEFAULT_THRESHOLD,
) -> dict:
    """Annotate profiler output dict with base_quality screen results.

    Returns a deep copy of profiler_output with each card_assignment entry
    augmented by:
        passes_base_quality_screen: bool | None  (None = could not score)
        base_quality_score: float | None

    Also adds a _screen_meta block with threshold, stats, and timestamp.
    The input dict is NOT modified.
    """
    screened = copy.deepcopy(profiler_output)
    card_assignments = screened.get("card_assignments", [])

    # Score each unique name once; cache results for cards appearing in
    # multiple archetype_affinities entries.
    score_cache: dict = {}
    pass_count = fail_count = null_count = 0

    for entry in card_assignments:
        name = entry.get("name", "")
        if name not in score_cache:
            base_q = _score_one_card(name, name_idx)
            if base_q is None:
                passes = None
                null_count += 1
            elif base_q >= threshold:
                passes = True
                pass_count += 1
            else:
                passes = False
                fail_count += 1
            score_cache[name] = (base_q, passes)
        else:
            base_q, passes = score_cache[name]

        entry["passes_base_quality_screen"] = passes
        entry["base_quality_score"] = round(base_q, 2) if base_q is not None else None

    total_unique = len(score_cache)
    screened["_screen_meta"] = {
        "threshold": threshold,
        "screened_at": datetime.now(timezone.utc).isoformat(),
        "total_unique_cards": total_unique,
        "passes": pass_count,
        "fails": fail_count,
        "null_unscored": null_count,
        "pass_rate": round(pass_count / total_unique, 3) if total_unique else None,
    }

    return screened


# ---------------------------------------------------------------------------
# File I/O
# ---------------------------------------------------------------------------

def screen_file(
    input_path: Path,
    oracle_cards_path: Path = _ORACLE_CARDS_PATH,
    threshold: float = DEFAULT_THRESHOLD,
    output_path: Path | None = None,
) -> Path:
    """Screen a profiler output file and write a *_screened.json artifact.

    Returns the output path. Raises ValueError if the input is already screened.
    """
    input_path = Path(input_path)
    if input_path.stem.endswith("_screened"):
        raise ValueError(f"Input appears to already be a screened file: {input_path}")

    with open(input_path, encoding="utf-8") as f:
        profiler_output = json.load(f)

    logger.info("Loading oracle_cards.json from '%s'...", oracle_cards_path)
    name_idx = build_name_index(oracle_cards_path)
    logger.info("  %d cards indexed", len(name_idx))

    n_assignments = len(profiler_output.get("card_assignments", []))
    logger.info(
        "Scoring %d card_assignment entries (threshold=%.2f)...",
        n_assignments, threshold,
    )

    screened = run_screen(profiler_output, name_idx, threshold)
    meta = screened["_screen_meta"]
    logger.info(
        "Screen complete: %d unique cards scored — %d pass (%.1f%%), %d fail, %d unscored",
        meta["total_unique_cards"],
        meta["passes"],
        (meta["pass_rate"] or 0) * 100,
        meta["fails"],
        meta["null_unscored"],
    )

    if output_path is None:
        output_path = input_path.with_stem(input_path.stem + "_screened")
    output_path = Path(output_path)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(screened, f, indent=2, ensure_ascii=False)

    logger.info("Screened artifact written: %s", output_path)
    return output_path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli():
    parser = argparse.ArgumentParser(
        description="Stage 1 base_quality screen for profiler nominations",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("input_path", type=Path,
                        help="Path to profiler output JSON file (not already screened)")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD,
                        help="base_quality score below which passes_base_quality_screen=False")
    parser.add_argument("--oracle-cards", type=Path, default=_ORACLE_CARDS_PATH,
                        help="Path to oracle_cards.json")
    parser.add_argument("--output-path", type=Path, default=None,
                        help="Output file path (default: {input_stem}_screened.json alongside input)")
    args = parser.parse_args()

    screen_file(
        input_path=args.input_path,
        oracle_cards_path=args.oracle_cards,
        threshold=args.threshold,
        output_path=args.output_path,
    )


if __name__ == "__main__":
    _cli()
