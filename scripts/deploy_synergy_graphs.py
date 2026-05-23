"""
deploy_synergy_graphs.py — One-shot deployment of 24 Gen4 synergy graphs.

Copies Gen4 pickled graphs from backups/ to the repo root so Streamlit can
find them at runtime. The 24 source files are canonical as of 2026-04-23.

*.pkl files are gitignored — this script must be re-run after a fresh clone
or on any machine that needs the Synergy Finder + Bridge Cards tabs to work.

Usage:
    python scripts/deploy_synergy_graphs.py
    python scripts/deploy_synergy_graphs.py --dry-run
    python scripts/deploy_synergy_graphs.py --backup-dir /path/to/backups --target-dir /path/to/repo

Idempotency: aborts if any target file already exists. Remove existing files
first if re-deploying.
"""
import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path


def slug(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()


# Mapping for engines whose display name changed after the Gen4 build.
# Key: current slug from ALL_ENGINES. Value: the slug embedded in the backup filename.
SLUG_OVERRIDES = {
    "sos_witherbloom_lifegain": "sos_witherbloom_infusion",
}

# SHA-256 prefix reference manifest (first 16 hex chars). Used for post-deploy integrity check.
MANIFEST = {
    "synergy_graph_1_1_counters_20260423_151254.pkl":             "a82b5c6ae068ff7e",
    "synergy_graph_aristocrats_20260423_151258.pkl":              "318297c2240a32d9",
    "synergy_graph_artifacts_20260423_151332.pkl":                "7705156a8f45d51f",
    "synergy_graph_blink_20260423_151315.pkl":                    "d9f24d1b7a3d8ae0",
    "synergy_graph_enchantress_20260423_151323.pkl":              "741bae7884669a9e",
    "synergy_graph_energy_20260423_151320.pkl":                   "d953c882cd9b8b7b",
    "synergy_graph_infect_20260423_151335.pkl":                   "c5fed499d64b2a06",
    "synergy_graph_landfall_20260423_151247.pkl":                 "f4d121f2f102612a",
    "synergy_graph_lifegain_20260423_151250.pkl":                 "5fbf84cb938b5d72",
    "synergy_graph_mill_20260423_151325.pkl":                     "ca68cc39eef7a8c7",
    "synergy_graph_reanimator_20260423_151311.pkl":               "03a1aff66de31d52",
    "synergy_graph_sos_lorehold_flashback_20260423_151449.pkl":   "046255c2eb02951b",
    "synergy_graph_sos_prismari_opus_20260423_151443.pkl":        "5d30863ccb6c0c5b",
    "synergy_graph_sos_quandrix_increment_20260423_151453.pkl":   "9d5ee5053fd34d1e",
    "synergy_graph_sos_silverquill_repartee_20260423_151438.pkl": "1042f5007f40d8d6",
    "synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl": "b747165cd8c18315",
    "synergy_graph_spellslinger_20260423_151308.pkl":             "096d92a73697d84e",
    "synergy_graph_superfriends_20260423_151337.pkl":             "bd1fe181d9427d22",
    "synergy_graph_tmnt_alliance_20260423_151433.pkl":            "7b69217b48fe2023",
    "synergy_graph_tmnt_disappear_20260423_151415.pkl":           "6462b3c1c91d91c4",
    "synergy_graph_tmnt_mutagen_20260423_151242.pkl":             "4429f01cfc5b9cd3",
    "synergy_graph_tmnt_sneak_20260423_151340.pkl":               "79d217afcd0fd0a1",
    "synergy_graph_tokens_20260423_151304.pkl":                   "7a876e042ab3736a",
    "synergy_graph_voltron_20260423_151328.pkl":                  "35581a37768bf231",
}


def sha256_prefix(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy Gen4 synergy graphs to runtime path.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be copied without copying.")
    parser.add_argument("--backup-dir", type=Path, default=None, help="Path to backups/ directory.")
    parser.add_argument("--target-dir", type=Path, default=None, help="Path to repo root (deploy destination).")
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    repo_root = script_dir.parent

    backup_dir = args.backup_dir or (repo_root / "backups")
    target_dir = args.target_dir or repo_root

    if not backup_dir.is_dir():
        print(f"ERROR: backup directory not found: {backup_dir}", file=sys.stderr)
        sys.exit(1)

    # Import ALL_ENGINES from the repo at target_dir.
    sys.path.insert(0, str(target_dir))
    try:
        from role_taxonomy import ALL_ENGINES
    except ImportError as e:
        print(f"ERROR: cannot import ALL_ENGINES from {target_dir}: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Backup dir : {backup_dir}")
    print(f"Target dir : {target_dir}")
    print(f"Dry run    : {args.dry_run}")
    print()

    errors: list[str] = []
    deployed: list[tuple[Path, Path]] = []

    for engine in ALL_ENGINES.values():
        s = slug(engine.name)
        backup_slug = SLUG_OVERRIDES.get(s, s)
        candidates = sorted(backup_dir.glob(f"synergy_graph_{backup_slug}_20260423_*.pkl"))

        if len(candidates) != 1:
            errors.append(
                f"Expected exactly 1 Gen4 source for '{engine.name}' (backup_slug={backup_slug}), "
                f"found {len(candidates)}: {[c.name for c in candidates]}"
            )
            continue

        src = candidates[0]
        dst = target_dir / f"synergy_graph_{s}.pkl"

        if dst.exists():
            errors.append(f"Target already exists, refusing to overwrite: {dst}")
            continue

        deployed.append((src, dst))

    if errors:
        print("ERRORS — aborting before any copies:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        sys.exit(1)

    for src, dst in deployed:
        if args.dry_run:
            print(f"[DRY RUN] {src.name} -> {dst.name}")
        else:
            shutil.copy2(src, dst)
            print(f"Deployed  {src.name} -> {dst.name}")

    if not args.dry_run:
        print(f"\nVerifying {len(deployed)} deployed files against manifest...")
        verify_errors = []
        for src, dst in deployed:
            expected = MANIFEST.get(src.name)
            if expected is None:
                verify_errors.append(f"No manifest entry for {src.name}")
                continue
            actual = sha256_prefix(dst)
            if actual != expected:
                verify_errors.append(f"Hash mismatch for {dst.name}: expected {expected}, got {actual}")
            else:
                print(f"  OK  {dst.name}  ({dst.stat().st_size:,} bytes)")

        if verify_errors:
            print("\nVERIFICATION ERRORS:", file=sys.stderr)
            for e in verify_errors:
                print(f"  {e}", file=sys.stderr)
            sys.exit(1)
        else:
            print(f"\nAll {len(deployed)} files deployed and verified.")


if __name__ == "__main__":
    main()
