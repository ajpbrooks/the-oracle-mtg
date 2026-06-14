"""
Phase 10c — Synthetic Novel-Branch Validation harness (D10c-10).

Off the production acceptance gate (one-off validation). Feeds a small synthetic
pool (set code 'zzz') through the REAL v4 profiler path by swapping ONLY the
'oracle' bulk data file via prompt_builder._BULK_PATHS.

Two pools (select with --bulk):
  - synthetic_chaos_oracle.json     (default): 19 cards = 13 UR chaos + 6 GW aggro.
  - synthetic_chaos_puregamble.json          : 17 cards = 11 UR self-contained
    gambles (Twin-Faced Oracle + Loaded Dice dropped) + 6 GW aggro. The
    pure-gamble re-run isolates whether the two odds-shifter "enablers" caused
    the first run's synergy-payoff force-fit.

Faithfulness contract: load_set_cards / build_prompt / load_template("v4") /
load_schema("v1") / retry_api_call / validate_output all run UNMODIFIED. The
only non-production element is the input card data — which is the point of the
test. The production prompt, schema, and classifier logic are untouched, and the
real oracle_cards.json / phase_10a_profiler_outputs/ are never read or written.

Why a monkeypatch (not POOL_SPECS): a single-code set falls through to
_Slice(bulk="oracle", set_code="zzz"), and _read_bulk reads _BULK_PATHS["oracle"]
at call time. Pointing that one dict entry at the synthetic file is the minimal
faithful injection; POOL_SPECS only supports the two hardcoded bulk paths, so it
would require editing production prompt_builder.py instead.

Usage (from the repo root C:\\dev\\the-oracle-mtg):
    python phase_10c_novel_test\\run_synthetic.py --dry-run
    python phase_10c_novel_test\\run_synthetic.py --model claude-opus-4-6
    python phase_10c_novel_test\\run_synthetic.py --bulk synthetic_chaos_puregamble.json --dry-run
    python phase_10c_novel_test\\run_synthetic.py --bulk synthetic_chaos_puregamble.json --model claude-opus-4-6
"""

import argparse
import sys
from pathlib import Path

# Run-location-independent: resolve the repo root from this file's location so the
# imports and the synthetic bulk path work regardless of the current directory.
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import profiler.prompt_builder as pb  # noqa: E402
from profiler.run_profiler import main  # noqa: E402

_TEST_DIR = _REPO_ROOT / "phase_10c_novel_test"
_OUTPUT_DIR = _TEST_DIR / "outputs"
_SET_CODE = "zzz"
_DEFAULT_BULK = "synthetic_chaos_oracle.json"  # 19-card pool; --bulk overrides


def run() -> dict:
    parser = argparse.ArgumentParser(
        description="Synthetic novel-branch validation runner (off the production gate)."
    )
    parser.add_argument("--model", default="claude-opus-4-6", help="Anthropic model ID")
    parser.add_argument("--bulk", default=_DEFAULT_BULK,
                        help="Synthetic oracle bulk filename (resolved under "
                             "phase_10c_novel_test/) or an absolute path. "
                             "Default is the 19-card pool.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Load cards + build prompt but do NOT call the API")
    parser.add_argument("--force-refresh", action="store_true",
                        help="Bypass cache and re-run even if a cached result exists")
    args = parser.parse_args()

    bulk_path = Path(args.bulk)
    if not bulk_path.is_absolute():
        bulk_path = _TEST_DIR / args.bulk
    if not bulk_path.exists():
        raise FileNotFoundError(f"Synthetic bulk not found: {bulk_path}")

    # THE INJECTION — swap ONLY the 'oracle' bulk file. Everything downstream is
    # the production path. _read_bulk reads this dict entry at call time.
    pb._BULK_PATHS["oracle"] = bulk_path
    print(f"[harness] _BULK_PATHS['oracle'] -> {bulk_path}")
    print(f"[harness] set_code={_SET_CODE!r}  model={args.model!r}  "
          f"dry_run={args.dry_run}  force_refresh={args.force_refresh}")

    return main(
        set_code=_SET_CODE,
        model=args.model,
        output_dir=str(_OUTPUT_DIR),
        dry_run=args.dry_run,
        force_refresh=args.force_refresh,
    )


if __name__ == "__main__":
    run()
