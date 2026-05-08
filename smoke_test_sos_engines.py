"""
Smoke tests for the 5 Secrets of Strixhaven (SOS) engines.

Each test picks a handful of known SOS cards per engine and asserts their
tier is within the expected band. Expectations are calibrated to match the
existing multi-engine convention:
  - Single-role keyword creatures tier B (need synergy partners for A/S)
  - Multi-role keyword carriers (Opus full template = keyword + trigger) tier S
  - Keyword-adjacent supporting cards (pests, flashback fillers) tier B-A
  - Universal staples (Sol Ring, etc.) should be noise
"""
from __future__ import annotations
import json
import sys
from role_taxonomy import ALL_ENGINES, classify_card

# Force UTF-8 on Windows
if hasattr(sys.stdout, "reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass

TESTS = {
    "SOS Silverquill Repartee": [
        # Repartee keyword creatures: single-role -> B tier (needs spell partners)
        ("Lecturing Scornmage", ["B", "A"]),
        ("Scolding Administrator", ["B", "A"]),
        ("Graduation Day", ["B", "A"]),
        ("Melancholic Poet", ["B", "A"]),
        ("Inkling Mascot", ["B", "A"]),
        # Universal staple — should not flag
        ("Sol Ring", ["noise"]),
    ],
    "SOS Prismari Opus": [
        # Opus carriers hit keyword + spellcast trigger -> S tier
        ("Tackle Artist", ["A", "S"]),
        ("Muse Seeker", ["A", "S"]),
        ("Deluge Virtuoso", ["A", "S"]),
        ("Thunderdrum Soloist", ["A", "S"]),
        # Spell-only mana — should flag as Prismari fuel
        ("Abstract Paintmage", ["C", "B", "A"]),
        ("Rapturous Moment", ["C", "B", "A"]),
        # Universal staple — tightened pattern excludes Sol Ring (colorless mana)
        ("Sol Ring", ["noise"]),
    ],
    "SOS Witherbloom Lifegain": [
        # Infusion keyword creatures tier B/A depending on matcher depth
        ("Tragedy Feaster", ["B", "A"]),
        ("Tenured Concocter", ["B", "A"]),
        ("Efflorescence", ["B", "A"]),
        ("Poisoner's Apprentice", ["B", "A"]),
        # Pest creators: primary fuel for Infusion's lifegain check
        ("Pestbrood Sloth", ["B", "A", "S"]),
        ("Pest Rescuer", ["B", "A", "S"]),
        # Noise
        ("Sol Ring", ["noise"]),
    ],
    "SOS Lorehold Flashback": [
        # GY-leaves payoffs + looting is the full archetype engine
        ("Owlin Historian", ["A", "S"]),
        # Single-role graveyard-leaves payoff: B without a filler partner
        ("Garrison Excavator", ["B", "A"]),
        # Flashback spells with looting tier solidly
        ("Duel Tactics", ["B", "A", "C"]),
        ("Pursue the Past", ["B", "A", "S"]),
        ("Sol Ring", ["noise"]),
    ],
    "SOS Quandrix Increment": [
        # Bare Increment keyword (reminder text stripped) -> B tier
        ("Cuboid Colony", ["B", "A"]),
        ("Pensive Professor", ["B", "A"]),
        ("Hungry Graffalon", ["B", "A"]),
        ("Topiary Lecturer", ["B", "A"]),
        # Berta hits Increment + fractal + X-scaling: S tier
        ("Berta, Wise Extrapolator", ["A", "S"]),
        ("Sol Ring", ["noise"]),
    ],
}


def load_card_index() -> dict[str, dict]:
    with open("oracle_cards.json", encoding="utf-8") as f:
        data = json.load(f)
    idx: dict[str, dict] = {}
    for c in data:
        if c.get("lang") != "en":
            continue
        nm = c.get("name", "")
        # Prefer SOS printings for SOS-era cards; fall back to any printing
        if nm not in idx or c.get("set") in ("sos", "soc"):
            idx[nm] = c
    return idx


def main() -> None:
    cards = load_card_index()
    total_pass = total_fail = 0

    for engine_name, cases in TESTS.items():
        engine = ALL_ENGINES[engine_name]
        print(f"\n{'='*80}")
        print(f"  ENGINE: {engine_name}")
        print(f"{'='*80}\n")

        eng_pass = eng_fail = 0
        for name, allowed_tiers in cases:
            card = cards.get(name)
            if not card:
                print(f"  [MISS CARD]  {name}: not found in oracle_cards.json")
                eng_fail += 1
                continue
            text = card.get("oracle_text", "") or ""
            tl = card.get("type_line", "") or ""
            cls = classify_card(name, text, tl, engine)
            ok = cls.tier in allowed_tiers
            status = "[PASS]" if ok else "[FAIL]"
            if ok: eng_pass += 1
            else: eng_fail += 1
            roles = ", ".join(r.role_name for r in cls.roles) or "(none)"
            print(f"  {status}  {name}")
            print(f"         Tier: {cls.tier} (score {cls.score:.2f})  |  Roles: {roles}")
            if not ok:
                print(f"         expected tier in {allowed_tiers}")
        print(f"\n  Results: {eng_pass}/{eng_pass+eng_fail} passed "
              f"({100*eng_pass/(eng_pass+eng_fail):.0f}%)")
        total_pass += eng_pass
        total_fail += eng_fail

    total = total_pass + total_fail
    print(f"\n{'='*80}")
    print(f"  OVERALL: {total_pass}/{total} passed ({100*total_pass/total:.0f}%)")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
