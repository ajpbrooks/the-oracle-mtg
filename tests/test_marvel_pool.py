"""
tests/test_marvel_pool.py — §5 validation gate for the Marvel multi-code pool
loader (Phase 10c / D10c-8).

Requires fresh Scryfall bulks in the repo root (both oracle_cards.json AND
default-cards.json):
    python refresh_data.py --download-only

Run from the repo root:
    python tests/test_marvel_pool.py
Exit code: 0 = all gate assertions pass, 1 = any fail.

Gate (D10c-8 §5):
  - Marvel pool (--set msh) = 314 unique nonland: 256 msh (ALL-DEFAULT) + 58 MSH
    Source Material (60 prints - 2 Heroic-Intervention dups), deduped by oracle_id.
  - exactly 58 carry source=="bonus_sheet"; the 256 msh-main do not.
  - Heroic Intervention appears exactly once (oracle_id dedup of the in-slice x3).
  - exclusion of the 40 Spider-Man Source Material (released_at 2025-09-26): the
    COMPREHENSIVE guard is total==314 AND bonus==58 — both 58 tagged cards came from
    the mar 2026-06-26 slice, so a 2025-09-26 leak would force both counts higher.

    NB (correction to D10c-8 §5's named witnesses): Counterspell and Path to Exile
    are NOT valid exclusion witnesses. Fresh 2026-06-14 data shows 4 cards are
    dual-printed in BOTH sheets under one oracle_id — Heroic Intervention, Beast
    Within, Counterspell, Path to Exile (mar cn 52/47/.. @ 2026-06-26 in the 60;
    cn 9/4/.. @ 2025-09-26 in the 40). The loader correctly includes their
    2026-06-26 MSH-SM print and the 2025-09-26 print contributes nothing (predicate
    filters it pre-dedup), so those NAMES are legitimately present. Real witnesses
    are the 36 SPM-exclusive cards (e.g. Arachnogenesis, Clever Impersonator).
  - backward-compat: --set sos -> 252, --set tmt -> 181 (single-code oracle path
    unchanged, byte-identical to the pre-pool loader).
  - prompt card-block shape unchanged: format_cards_for_prompt emits exactly the 5
    canonical fields (no "source" leak) even for the tagged bonus-sheet cards.

This gate is data-loading infra — kept OFF the classifier acceptance gate
(D10c-4/-5 separation).
"""

import json
import sys
from pathlib import Path

# Windows console UTF-8 (mirrors refresh_data.py) so the report never crashes on
# a cp1252 console; printed strings below are also kept ASCII-only as a backstop.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# repo root on path so this runs standalone from anywhere
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from profiler.prompt_builder import (  # noqa: E402
    _PROMPT_FIELDS,
    format_cards_for_prompt,
    load_set_cards,
)

EXPECT_MARVEL_TOTAL = 314
EXPECT_MSH_MAIN = 256
EXPECT_BONUS = 58
EXPECT_SOS = 252
EXPECT_TMT = 181

# Real exclusion witnesses: SPM-exclusive cards (released_at 2025-09-26 only) — must
# be ABSENT. (Distinct from Counterspell/Path to Exile, which are dual-printed in the
# in-scope 60 — see module docstring.)
SPM_EXCLUSIVE_WITNESSES = ("Arachnogenesis", "Clever Impersonator", "Comeuppance")

# Dual-printed across BOTH source sheets under one oracle_id — legitimately PRESENT
# in the pool via their 2026-06-26 MSH-SM print, exactly once each.
DUAL_PRINTED = ("Counterspell", "Path to Exile", "Beast Within", "Heroic Intervention")


def _check(label: str, cond: bool, detail: str = "") -> bool:
    print(f"  [{'OK ' if cond else 'FAIL'}] {label}{(' -- ' + detail) if detail else ''}")
    return cond


def main() -> int:
    print("\n" + "=" * 70)
    print("MARVEL MULTI-CODE POOL - SECTION 5 VALIDATION GATE (Phase 10c / D10c-8)")
    print("=" * 70)
    ok = True

    # --- Marvel composite pool (auto-expanded from --set msh) ---
    marvel = load_set_cards("msh")
    names = [c["name"] for c in marvel]
    tagged = [c for c in marvel if c.get("source") == "bonus_sheet"]
    main = [c for c in marvel if c.get("source") != "bonus_sheet"]

    print("\nMarvel pool (--set msh, auto-expanded):")
    ok &= _check(f"total == {EXPECT_MARVEL_TOTAL} unique nonland",
                 len(marvel) == EXPECT_MARVEL_TOTAL, f"got {len(marvel)}")
    ok &= _check(f"msh main (untagged) == {EXPECT_MSH_MAIN}",
                 len(main) == EXPECT_MSH_MAIN, f"got {len(main)}")
    ok &= _check(f"bonus_sheet tagged == {EXPECT_BONUS}",
                 len(tagged) == EXPECT_BONUS, f"got {len(tagged)}")

    # exclusion of the 40 SPM (released_at 2025-09-26): total==314 AND bonus==58 IS
    # the comprehensive guard — a 2025-09-26 leak would force both counts higher.
    print("\nExclusion of the 40 Spider-Man Source Material (2025-09-26):")
    ok &= _check("comprehensive guard: total==314 AND bonus==58 (no 2025-09-26 leak)",
                 len(marvel) == EXPECT_MARVEL_TOTAL and len(tagged) == EXPECT_BONUS)
    for nm in SPM_EXCLUSIVE_WITNESSES:
        ok &= _check(f"SPM-exclusive '{nm}' absent", nm not in names)

    # dual-printed cards: present exactly once, via their 2026-06-26 MSH-SM print
    print("\nDual-printed cards (in BOTH sheets; included via the 60, deduped):")
    for nm in DUAL_PRINTED:
        ok &= _check(f"'{nm}' present exactly once", names.count(nm) == 1,
                     f"count={names.count(nm)}")

    # --- prompt shape unchanged: provenance key must not leak into the prompt ---
    print("\nPrompt card-block shape:")
    block = json.loads(format_cards_for_prompt(marvel, "msh"))
    bad = [c for c in block["cards"] if tuple(c.keys()) != _PROMPT_FIELDS]
    ok &= _check("every card-block = exactly the 5 canonical fields in order (no 'source')",
                 not bad, f"{len(bad)} card(s) with extra/missing/reordered keys")

    # --- backward-compat regression (single-code oracle path) ---
    print("\nBackward-compat (single-code oracle path, unchanged):")
    sos = load_set_cards("sos")
    ok &= _check(f"--set sos == {EXPECT_SOS}", len(sos) == EXPECT_SOS, f"got {len(sos)}")
    ok &= _check("sos carries no 'source' tag", all("source" not in c for c in sos))
    tmt = load_set_cards("tmt")
    ok &= _check(f"--set tmt == {EXPECT_TMT}", len(tmt) == EXPECT_TMT, f"got {len(tmt)}")

    print("\n" + "=" * 70)
    print(f"MARVEL POOL SECTION-5 GATE: {'PASS' if ok else 'FAIL'}")
    print("=" * 70 + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
