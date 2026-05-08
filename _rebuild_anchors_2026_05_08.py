#!/usr/bin/env python3
"""
Anchor rebuild 2026-05-08.

Reads SOS Sealed Decklists.xlsx (6 sheets) and regenerates:
  stage2_anchor_pools.json  — 6 pools with full Scryfall card objects
  stage3_anchor_pools.json  — 6 anchors with 23-card correct_deck lists

Run from the worktree root:
  python _rebuild_anchors_2026_05_08.py

The script is interactive: it prompts for archetype confirmation per sheet.
"""

import json
import os
import shutil
import sys
from pathlib import Path

import openpyxl

# ---------------------------------------------------------------------------
# Paths (absolute so they survive any cwd changes)
# ---------------------------------------------------------------------------
HERE = Path(__file__).parent.resolve()
MAIN_REPO = Path("C:/dev/the-oracle-mtg")
SCRYFALL_JSON = MAIN_REPO / "oracle_cards.json"
EXCEL_FILE = HERE / "test pools" / "SOS Sealed Decklists.xlsx"
STAGE2_OUT = HERE / "stage2_anchor_pools.json"
STAGE3_OUT = HERE / "stage3_anchor_pools.json"
CONFIRMATIONS_OUT = HERE / "archetype_confirmations_2026-05-08.json"
BACKUP_DIR = HERE / "backups" / "2026-05-08_pre_anchor_rebuild"

# Inject worktree on sys.path for project imports (stage2_archetype_selector etc.)
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# ---------------------------------------------------------------------------
# Name normalization — applied at index-build time on BOTH sides
# ---------------------------------------------------------------------------
_APOS_TABLE = str.maketrans({
    "’": "'",   # RIGHT SINGLE QUOTATION MARK
    "‘": "'",   # LEFT SINGLE QUOTATION MARK
    "ʼ": "'",   # MODIFIER LETTER APOSTROPHE
})

def _norm(name: str) -> str:
    """Canonical form: apostrophe-normalized, stripped, lowercased."""
    return name.translate(_APOS_TABLE).strip().lower()


# ---------------------------------------------------------------------------
# Step 1: Backup
# ---------------------------------------------------------------------------
def do_backup() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    for src in [STAGE2_OUT, STAGE3_OUT]:
        if src.exists():
            shutil.copy2(src, BACKUP_DIR / src.name)
            print(f"  Backed up: {src.name}")
        else:
            print(f"  No pre-existing {src.name} to back up.")
    print(f"  Backup dir: {BACKUP_DIR}")


# ---------------------------------------------------------------------------
# Step 2: Scryfall index — normalized at build time
# ---------------------------------------------------------------------------
def build_scryfall_index() -> tuple[dict, dict]:
    """
    Returns:
        primary   — _norm(full_name)  -> card_obj
        secondary — _norm(front_face) -> card_obj  (DFC fallback)
    Both indexes are fully normalized; lookups only need to normalize the query.
    """
    print(f"Loading {SCRYFALL_JSON} ...")
    with open(SCRYFALL_JSON, encoding="utf-8") as f:
        raw = json.load(f)

    primary: dict[str, dict] = {}
    secondary: dict[str, dict] = {}
    dfc_collisions: list[str] = []

    for card in raw:
        name = card.get("name", "")
        if not name:
            continue
        nk = _norm(name)
        if nk not in primary:
            primary[nk] = card

        if " // " in name:
            front = name.split(" // ")[0]
            nf = _norm(front)
            if nf in secondary:
                dfc_collisions.append(nf)  # first entry kept; warn only
            else:
                secondary[nf] = card

    if dfc_collisions:
        print(f"  Warning: {len(dfc_collisions)} front-face DFC collisions (first entry kept): "
              f"{dfc_collisions[:5]}")
    print(f"  Primary index: {len(primary)} entries")
    print(f"  Secondary (front-face) index: {len(secondary)} entries")
    return primary, secondary


# ---------------------------------------------------------------------------
# Card lookup — two attempts against already-normalized indexes
# ---------------------------------------------------------------------------
def lookup_card(raw_name: str, primary: dict, secondary: dict) -> dict | None:
    nk = _norm(raw_name)
    return primary.get(nk) or secondary.get(nk)


# ---------------------------------------------------------------------------
# Excel parsing
# ---------------------------------------------------------------------------
BASIC_NAMES = frozenset({"plains", "island", "swamp", "mountain", "forest"})
BASICS_TO_COLOR = {"Plains": "W", "Island": "U", "Swamp": "B", "Mountain": "R", "Forest": "G"}


def parse_sheet(ws) -> tuple[list, list]:
    """
    Col A (index 0) = pool entries; Col D (index 3) = deck entries.
    Row 1 is the header; data begins at row 2.
    Returns (pool_entries, deck_entries): each list[(qty: int, name: str)].
    """
    pool_entries: list[tuple[int, str]] = []
    deck_entries: list[tuple[int, str]] = []

    for row in ws.iter_rows(min_row=2, values_only=True):
        cells = list(row)
        for out_list, col_idx in ((pool_entries, 0), (deck_entries, 3)):
            val = cells[col_idx] if len(cells) > col_idx else None
            if val is None:
                continue
            s = str(val).strip()
            if not s or s.lower() == "none":
                continue
            parts = s.split(" ", 1)
            if len(parts) == 2 and parts[0].isdigit():
                out_list.append((int(parts[0]), parts[1].strip()))

    return pool_entries, deck_entries


# ---------------------------------------------------------------------------
# Derive expected_main_colors and expected_splash (§7.1 and §7.2)
# ---------------------------------------------------------------------------
def derive_colors_and_splash(
    deck_entries: list,
    primary: dict,
    secondary: dict,
) -> tuple[list[str], list[str], str | None, str | None]:
    """
    Returns (main_colors, expected_splash, splash_card, splash_dual).
    Runs Stage 1 scorer on deck spells to obtain base_quality for splash_card selection.
    """
    # ── §7.1: main colors from basic land counts ──
    basic_counts = {k: 0 for k in BASICS_TO_COLOR}
    for qty, name in deck_entries:
        if name in basic_counts:
            basic_counts[name] += qty

    main_colors = sorted(
        c for basic, c in BASICS_TO_COLOR.items() if basic_counts[basic] >= 3
    )

    # Colors present but with < 3 basics are splash candidates
    potential_splash_colors = [
        c for basic, c in BASICS_TO_COLOR.items() if 0 < basic_counts[basic] < 3
    ]

    if not potential_splash_colors:
        return main_colors, [], None, None

    # ── §7.2: resolve non-basic deck cards through Stage 1 ──
    from stage2_archetype_selector import load_pool

    deck_scryfall = []
    for qty, name in deck_entries:
        if _norm(name) in BASIC_NAMES:
            continue
        card = lookup_card(name, primary, secondary)
        if card:
            for _ in range(qty):
                deck_scryfall.append(card)

    scored_deck = load_pool(deck_scryfall)

    # Non-basic lands in the deck (base_quality=0 in ScoredCard)
    deck_land_card_names = {sc.name for sc in scored_deck if "Land" in sc.type_line}

    splash_colors_found: list[str] = []
    splash_card_name: str | None = None
    splash_dual_name: str | None = None

    for sc in potential_splash_colors:
        # Condition 1: at least one dual land in deck that produces this color + a main color
        dual_candidates: list[str] = []
        for land_name in deck_land_card_names:
            land_card = lookup_card(land_name, primary, secondary)
            if land_card:
                ci = land_card.get("color_identity", [])
                if sc in ci and any(m in ci for m in main_colors):
                    dual_candidates.append(land_name)

        if not dual_candidates:
            continue  # no enabling dual → not a splash

        # Condition 2: at least one non-land spell in deck requiring this color
        splash_spell_candidates = [
            s for s in scored_deck
            if "Land" not in s.type_line and f"{{{sc}}}" in (s.mana_cost or "")
        ]
        if not splash_spell_candidates:
            continue  # dual present but no card requires the color → not a splash

        splash_colors_found.append(sc)
        dual_candidates.sort()
        splash_dual_name = dual_candidates[0]

        # splash_card: highest base_quality among spells requiring this color
        splash_spell_candidates.sort(key=lambda s: s.base_quality, reverse=True)
        splash_card_name = splash_spell_candidates[0].name

    return main_colors, splash_colors_found, splash_card_name, splash_dual_name


# ---------------------------------------------------------------------------
# Archetype proposal via Stage 2 tagger (§7.3)
# ---------------------------------------------------------------------------
def propose_archetype(pool_entries: list, primary: dict, secondary: dict) -> dict:
    """
    Runs tag_archetypes on the scored pool.
    Returns {archetype_name: set_of_card_names}.
    """
    from stage2_archetype_selector import load_pool, tag_archetypes

    pool_scryfall = []
    for qty, name in pool_entries:
        card = lookup_card(name, primary, secondary)
        if card:
            for _ in range(qty):
                pool_scryfall.append(card)

    scored_pool = load_pool(pool_scryfall)
    return tag_archetypes(scored_pool)


# ---------------------------------------------------------------------------
# Build correct_deck — non-land spells, 22–23 cards (§7.4)
# ---------------------------------------------------------------------------
def build_correct_deck(
    deck_entries: list,
    primary: dict,
    secondary: dict,
    sheet_label: str,
) -> tuple[list[str], str | None]:
    """
    Filters ALL lands using Scryfall type_line (starts with "Land", case-insensitive).
    Accepts length 22–23. Hard-aborts outside that range.
    Returns (spells, note) where note is None or the 22-card metadata string.
    """
    spells: list[str] = []
    for qty, name in deck_entries:
        card = lookup_card(name, primary, secondary)
        if card:
            tl = card.get("type_line", "")
            # "Land" appears in type_line for both basics ("Basic Land -- Plains")
            # and non-basics ("Land", "Legendary Land", etc.).  A substring check
            # covers both; startswith("land") would miss "Basic Land".
            if "land" in tl.lower():
                continue
            canonical = card["name"]
        else:
            # Not found in Scryfall -- include unless name matches a basic land
            if _norm(name) in BASIC_NAMES:
                continue
            canonical = name  # raw name as fallback on miss
        for _ in range(qty):
            spells.append(canonical)

    if len(spells) < 22 or len(spells) > 23:
        print(f"\nFATAL: {sheet_label} -> correct_deck has {len(spells)} non-land cards (expected 22-23).")
        print("Non-land spells:", spells)
        sys.exit(1)

    note = None
    if len(spells) == 22:
        note = (
            "22 non-land cards — sealed build with extra land in mana base; "
            "Hamming gate may need adjustment in Phase 5"
        )
        print(f"  NOTE: {sheet_label} correct_deck = 22 cards (real-play 22-spell build).")

    return spells, note


# ---------------------------------------------------------------------------
# Build pool cards list (§7.5)
# ---------------------------------------------------------------------------
def build_pool_cards(
    pool_entries: list,
    primary: dict,
    secondary: dict,
) -> tuple[list[dict], list[str], int]:
    """Returns (cards, misses, pool_size_raw)."""
    cards: list[dict] = []
    misses: list[str] = []
    pool_size_raw = sum(qty for qty, _ in pool_entries)

    for qty, name in pool_entries:
        card = lookup_card(name, primary, secondary)
        if card:
            for _ in range(qty):
                cards.append(card)
        else:
            misses.append(name)

    return cards, misses, pool_size_raw


# ---------------------------------------------------------------------------
# Per-sheet data gathering (shared by both modes)
# ---------------------------------------------------------------------------
def gather_sheet_data(
    i: int,
    sname: str,
    ws,
    primary: dict,
    secondary: dict,
) -> dict:
    """
    Parse one sheet, derive colors/splash, run archetype tagger.
    Returns a dict with all data needed for confirmation and assembly.
    Does NOT write any files or prompt for input.
    """
    pool_id = f"Pool_{i}"
    sep = "-" * 58
    print(f"\n{sep}")
    print(f"  Sheet {i}: \"{sname}\"  ->  {pool_id}")
    print(sep)

    pool_entries, deck_entries = parse_sheet(ws)
    pool_total = sum(q for q, _ in pool_entries)
    deck_total = sum(q for q, _ in deck_entries)
    print(f"  Pool: {len(pool_entries)} distinct rows, {pool_total} cards total")
    print(f"  Deck: {len(deck_entries)} distinct rows, {deck_total} cards total (incl. basics)")

    cards, misses, pool_size_raw = build_pool_cards(pool_entries, primary, secondary)
    if misses:
        print(f"\n  POOL MISSES ({len(misses)}): {misses}")
    else:
        print(f"  Pool cards resolved: {len(cards)}/{pool_size_raw} -- 0 misses")

    print(f"\n  Deriving colors and splash (Stage 1 scoring)...")
    main_colors, expected_splash, splash_card, splash_dual = derive_colors_and_splash(
        deck_entries, primary, secondary
    )
    print(f"  Main colors: {main_colors}")
    if expected_splash:
        print(f"  Splash: {expected_splash}  card: {splash_card!r}  dual: {splash_dual!r}")
    else:
        print(f"  Splash: none")

    correct_deck, deck_note = build_correct_deck(deck_entries, primary, secondary, sname)
    print(f"  correct_deck: {len(correct_deck)} non-land spells")

    print(f"\n  Running archetype tagger on pool...")
    tags = propose_archetype(pool_entries, primary, secondary)
    tag_counts = sorted(
        ((arch, len(names)) for arch, names in tags.items()),
        key=lambda x: x[1], reverse=True,
    )
    top_arch = next((arch for arch, cnt in tag_counts if cnt > 0), "UNKNOWN")

    print(f"\n  Tag frequencies:")
    for arch, cnt in tag_counts:
        if cnt > 0:
            sample = ", ".join(sorted(tags[arch])[:4])
            print(f"    {cnt:3d}  {arch}  (e.g. {sample})")

    top_count = len(tags.get(top_arch, set()))
    print(f"\n  Proposed archetype : \"{top_arch}\"")
    print(f"  Evidence           : {top_count}/{len(correct_deck)} spells tagged {top_arch}")
    print(f"  Deck colors derived: {', '.join(main_colors)}")

    return {
        "pool_id": pool_id,
        "sname": sname,
        "pool_entries": pool_entries,
        "deck_entries": deck_entries,
        "cards": cards,
        "misses": misses,
        "pool_size_raw": pool_size_raw,
        "main_colors": main_colors,
        "expected_splash": expected_splash,
        "splash_card": splash_card,
        "splash_dual": splash_dual,
        "correct_deck": correct_deck,
        "deck_note": deck_note,
        "top_arch": top_arch,
        "tags": tags,
    }


def assemble_records(sheet_data: dict, confirmed: str, method: str) -> tuple[dict, dict]:
    """Build Stage 2 pool and Stage 3 anchor dicts from gathered sheet data."""
    sname = sheet_data["sname"]
    pool_id = sheet_data["pool_id"]
    main_colors = sheet_data["main_colors"]
    expected_splash = sheet_data["expected_splash"]
    correct_deck = sheet_data["correct_deck"]
    deck_note = sheet_data["deck_note"]

    stage2_pool = {
        "pool_id": pool_id,
        "expected_main_colors": main_colors,
        "expected_archetype": confirmed,
        "expected_splash": expected_splash,
        "splash_card": sheet_data["splash_card"],
        "splash_dual": sheet_data["splash_dual"],
        "notes": (
            f"Auto-generated from SOS Sealed Decklists.xlsx {sname}. "
            "Anthony-confirmed archetype."
        ),
        "alternatives": [],
        "cards": sheet_data["cards"],
        "pool_size_raw": sheet_data["pool_size_raw"],
        "cards_found": len(sheet_data["cards"]),
        "cards_missed": sheet_data["misses"],
    }

    config_under_test: dict = {
        "colors": main_colors,
        "archetype": confirmed,
        "lean": "midrange",
    }
    if expected_splash:
        config_under_test["splash_color"] = expected_splash[0]

    anchor_notes = f"Auto-generated from SOS Sealed Decklists.xlsx {sname}."
    if deck_note:
        anchor_notes += f" {deck_note}"

    stage3_anchor = {
        "pool_id": pool_id,
        "anchor_type": "a",
        "config_under_test": config_under_test,
        "correct_deck": correct_deck,
        "must_include": [],
        "must_exclude": [],
        "notes": anchor_notes,
    }

    return stage2_pool, stage3_anchor


def write_outputs(stage2_pools: list, stage3_anchors: list, confirmations: dict) -> None:
    stage2_data = {"pools": stage2_pools}
    stage3_data = {
        "_schema_version": "1.1",
        "_notes": (
            "Stage 3 anchor pools for LP regression gate. Pool card data lives in "
            "stage2_anchor_pools.json (joined on pool_id). Built from test pools/SOS Sealed "
            "Decklists.xlsx, 6 anchors. correct_deck is 22-23 non-land spells; lands handled "
            "separately by the LP."
        ),
        "anchors": stage3_anchors,
    }

    for out_path, data in [
        (STAGE2_OUT, stage2_data),
        (STAGE3_OUT, stage3_data),
        (CONFIRMATIONS_OUT, confirmations),
    ]:
        tmp = out_path.with_suffix(".tmp")
        text = json.dumps(data, indent=2, ensure_ascii=False)
        tmp.write_text(text, encoding="utf-8")
        json.loads(tmp.read_text(encoding="utf-8"))  # round-trip validate
        tmp.replace(out_path)  # replace() is atomic-ish on Windows; rename() fails if target exists
        print(f"  Written: {out_path.name}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    import argparse
    # Reconfigure stdout/stderr to UTF-8 so Unicode in print statements
    # doesn't crash on Windows cp1252 consoles.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Anchor rebuild 2026-05-08")
    parser.add_argument(
        "--propose", action="store_true",
        help="Gather proposals for all 6 sheets and write a proposals template, then exit.",
    )
    parser.add_argument(
        "--rebuild", action="store_true",
        help="Run full rebuild using confirmations already in archetype_confirmations_2026-05-08.json.",
    )
    args = parser.parse_args()

    # Change cwd so LLM cache, .env, and oracle_cards.json are found by relative paths.
    os.chdir(str(MAIN_REPO))

    print("=" * 68)
    print("ANCHOR REBUILD -- 2026-05-08")
    if args.propose:
        print("MODE: --propose  (proposals only, no JSON writes, no backup)")
    elif args.rebuild:
        print("MODE: --rebuild  (using pre-confirmed archetype_confirmations JSON)")
    else:
        print("MODE: interactive")
    print("=" * 68)

    # ── Common setup ───────────────────────────────────────────────────────
    print("\nBuilding Scryfall index...")
    primary, secondary = build_scryfall_index()

    print("\nOpening Excel...")
    wb = openpyxl.load_workbook(str(EXCEL_FILE), data_only=True)
    sheet_names = wb.sheetnames
    print(f"  Sheets ({len(sheet_names)}): {sheet_names}")
    if len(sheet_names) != 6:
        print(f"  WARNING: expected 6 sheets, found {len(sheet_names)}. Continuing.")

    # ── PROPOSE MODE ───────────────────────────────────────────────────────
    if args.propose:
        print("\nGathering proposals for all 6 sheets...\n")
        proposals = {}
        for i, sname in enumerate(sheet_names, start=1):
            ws = wb[sname]
            sd = gather_sheet_data(i, sname, ws, primary, secondary)
            proposals[sd["pool_id"]] = {
                "sheet": sname,
                "proposed": sd["top_arch"],
                "main_colors": sd["main_colors"],
                "expected_splash": sd["expected_splash"],
                "correct_deck_len": len(sd["correct_deck"]),
                "confirmed": None,   # fill in before running --rebuild
                "method": None,
            }

        # Write template so it can be filled in and re-used
        tmp = CONFIRMATIONS_OUT.with_suffix(".tmp")
        tmp.write_text(json.dumps(proposals, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.rename(CONFIRMATIONS_OUT)
        print(f"\nProposals written to: {CONFIRMATIONS_OUT.name}")
        print("Fill in 'confirmed' for each pool, then run: python _rebuild_anchors_2026_05_08.py --rebuild")
        return

    # ── Load confirmations (rebuild and interactive modes) ─────────────────
    loaded_confirmations: dict = {}
    if CONFIRMATIONS_OUT.exists():
        raw_conf = json.loads(CONFIRMATIONS_OUT.read_text(encoding="utf-8"))
        # Only treat as confirmed if confirmed != null and method != null
        loaded_confirmations = {
            pid: v for pid, v in raw_conf.items()
            if v.get("confirmed") and v.get("method")
        }
        print(f"\nLoaded {len(loaded_confirmations)} pre-confirmed archetypes from {CONFIRMATIONS_OUT.name}")
    else:
        print(f"\nNo existing confirmations file found — will prompt per sheet.")

    if args.rebuild and len(loaded_confirmations) < len(sheet_names):
        missing = [f"Pool_{i+1}" for i in range(len(sheet_names))
                   if f"Pool_{i+1}" not in loaded_confirmations]
        print(f"\nERROR: --rebuild requires all {len(sheet_names)} confirmations; missing: {missing}")
        print(f"Run with --propose first, fill in the confirmations, then retry --rebuild.")
        sys.exit(1)

    # ── Backup (rebuild and interactive modes only) ────────────────────────
    print("\nBackup...")
    do_backup()

    # ── Per-sheet loop ─────────────────────────────────────────────────────
    print(f"\nPer-sheet processing ({len(sheet_names)} sheets)...\n")

    stage2_pools: list[dict] = []
    stage3_anchors: list[dict] = []
    confirmations: dict = {}

    for i, sname in enumerate(sheet_names, start=1):
        ws = wb[sname]
        sd = gather_sheet_data(i, sname, ws, primary, secondary)
        pool_id = sd["pool_id"]
        top_arch = sd["top_arch"]

        # ── Confirmation ──────────────────────────────────────────────────
        if pool_id in loaded_confirmations:
            confirmed = loaded_confirmations[pool_id]["confirmed"]
            method = loaded_confirmations[pool_id].get("method", "pre-confirmed")
            print(f"\n  -> PRE-CONFIRMED: \"{confirmed}\" ({method})")
        elif args.rebuild:
            # Should not reach here (checked above), but guard anyway
            print(f"\n  ERROR: --rebuild mode but no confirmation for {pool_id}.")
            sys.exit(1)
        else:
            # Interactive prompt
            print()
            user_in = input(
                f"  Confirm {pool_id}? [Enter = accept \"{top_arch}\", or type override]: "
            ).strip()
            if user_in == "":
                confirmed = top_arch
                method = "accepted"
            else:
                confirmed = user_in
                method = "overridden"
            print(f"  -> {method.upper()}: \"{confirmed}\"")

        confirmations[pool_id] = {
            "sheet": sname,
            "proposed": top_arch,
            "confirmed": confirmed,
            "method": method,
        }

        stage2_pool, stage3_anchor = assemble_records(sd, confirmed, method)
        stage2_pools.append(stage2_pool)
        stage3_anchors.append(stage3_anchor)

    # ── Write outputs ──────────────────────────────────────────────────────
    print(f"\nWriting outputs...")
    write_outputs(stage2_pools, stage3_anchors, confirmations)

    # ── Summary ────────────────────────────────────────────────────────────
    print("\n-- Summary ------------------------------------------------------")
    any_misses = False
    for p, a in zip(stage2_pools, stage3_anchors):
        ms = p["cards_missed"]
        miss_str = f"  MISSES={ms}" if ms else ""
        deck_len = len(a["correct_deck"])
        deck_flag = " (22-CARD BUILD)" if deck_len == 22 else ""
        print(
            f"  {p['pool_id']}: {p['expected_main_colors']} "
            f"| {p['expected_archetype']!r} "
            f"| pool={p['pool_size_raw']} | deck={deck_len}{deck_flag}{miss_str}"
        )
        if ms:
            any_misses = True

    if any_misses:
        print("\n  ATTENTION: card misses found above.")
        print("  Validator will return INCONCLUSIVE on claim 2.")
        print("  Review misses: fix spellings and re-run, or confirm proceed.")
    else:
        print("\n  0 misses -- validator should PASS on cards_missed claim.")

    # ── Pool ID audit ──────────────────────────────────────────────────────
    print("\n-- Pool_N reference audit (SS5) ---------------------------------")
    import subprocess
    result = subprocess.run(
        ["grep", "-rn", r"Pool_[1-5]",
         "--include=*.py", "--include=*.md",
         str(HERE)],
        capture_output=True, text=True,
    )
    if result and result.stdout and result.stdout.strip():
        print(result.stdout)
    else:
        print("  No hardcoded Pool_[1-5] references found in .py/.md files.")

    print("\nREBUILD COMPLETE.")
    print("Next step: invoke oracle-validator with the 8 SS13 claims.")


if __name__ == "__main__":
    main()
