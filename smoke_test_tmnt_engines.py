"""
Smoke tests for the TMNT set-specific engines.

Locks in two invariants before and after weight/matcher tuning:
  1. Known keyword carriers (Sneak/Disappear/Alliance cards from the TMNT set)
     still tier B+ after the fix.
  2. Universal staples (Sol Ring, Counterspell) and cards that fire ONLY on
     generic enablers (flying-only creatures, plain sac outlets) stay out of
     B+ unless they also carry the archetype payoff keyword.

The enabler-only negative tests are the ones this audit was about: cards with
evasion but no Sneak keyword shouldn't tier as Sneak synergy candidates.
"""
from __future__ import annotations
import json
import sys
from role_taxonomy import ALL_ENGINES, classify_card

if hasattr(sys.stdout, "reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass


TESTS = {
    "TMNT Sneak": [
        # Known Sneak keyword carriers — must tier B+ (payoff role fires)
        ("Turncoat Kunoichi", ["B", "A", "S"]),
        ("Michelangelo, Improviser", ["B", "A", "S"]),
        ("Leonardo, Leader in Blue", ["B", "A", "S"]),
        ("Splinter, Hamato Yoshi", ["B", "A", "S"]),
        # Negative: pure evasion creature with no Sneak keyword — should NOT
        # tier B+ under the tightened weights. This is the audit's core fix.
        ("Serra Angel", ["noise", "C"]),
        ("Air Elemental", ["noise", "C"]),
        # Negative: pure ETB-value creature with no Sneak connection
        ("Mulldrifter", ["noise", "C"]),
        # Universal staples
        ("Sol Ring", ["noise"]),
        ("Counterspell", ["noise"]),
    ],
    "TMNT Disappear": [
        # Known Disappear keyword carriers
        ("Foot Mystic", ["B", "A", "S"]),
        ("Krang & Shredder", ["B", "A", "S"]),
        ("Lord Dregg, Insect Invader", ["B", "A", "S"]),
        ("Michelangelo, Game Master", ["B", "A", "S"]),
        # Negative: generic sac outlet with no Disappear payoff
        ("Viscera Seer", ["noise", "C"]),
        # Negative: token generator alone shouldn't tier B+
        ("Krenko, Mob Boss", ["noise", "C"]),
        # Staples
        ("Sol Ring", ["noise"]),
        ("Counterspell", ["noise"]),
    ],
    "TMNT Alliance": [
        # Known Alliance keyword carriers
        ("Raphael, Tough Turtle", ["B", "A", "S"]),
        ("The Neutrinos", ["B", "A", "S"]),
        ("Slash, Reptile Rampager", ["B", "A", "S"]),
        ("EPF Point Squad", ["B", "A", "S"]),
        # Negative: generic anthem, no Alliance connection
        ("Glorious Anthem", ["noise", "C"]),
        # Negative: mass-entry effect alone (no Alliance payoff)
        ("Rally the Ancestors", ["noise", "C"]),
        # Staples
        ("Sol Ring", ["noise"]),
        ("Counterspell", ["noise"]),
    ],
}


def load_card_index() -> dict[str, dict]:
    with open("oracle_cards.json", encoding="utf-8") as f:
        data = json.load(f)
    idx: dict[str, dict] = {}
    for c in data:
        if c.get("lang") != "en": continue
        nm = c.get("name", "")
        # Prefer TMNT printings for cards from the set; fall back otherwise
        if nm not in idx or c.get("set", "").startswith(("tmt", "tmc")):
            idx[nm] = c
    return idx


def get_oracle(c: dict) -> str:
    if "card_faces" in c:
        return " | FACE_BREAK | ".join(
            f.get("oracle_text", "") for f in c["card_faces"] if f.get("oracle_text")
        )
    return c.get("oracle_text", "") or ""


def main() -> None:
    cards = load_card_index()
    total_pass = total_fail = 0

    for engine_name, cases in TESTS.items():
        engine = ALL_ENGINES[engine_name]
        print(f"\n{'='*80}\n  ENGINE: {engine_name}\n{'='*80}\n")
        eng_pass = eng_fail = 0
        for name, allowed in cases:
            card = cards.get(name)
            if not card:
                print(f"  [MISS CARD]  {name}: not found")
                eng_fail += 1
                continue
            cls = classify_card(name, get_oracle(card), card.get("type_line", "") or "", engine)
            ok = cls.tier in allowed
            status = "[PASS]" if ok else "[FAIL]"
            if ok: eng_pass += 1
            else: eng_fail += 1
            roles = ", ".join(r.role_name for r in cls.roles) or "(none)"
            print(f"  {status}  {name}")
            print(f"         Tier: {cls.tier} (score {cls.score:.2f})  |  Roles: {roles}")
            if not ok:
                print(f"         expected tier in {allowed}")
        total = eng_pass + eng_fail
        print(f"\n  Results: {eng_pass}/{total} passed ({100*eng_pass/total:.0f}%)")
        total_pass += eng_pass
        total_fail += eng_fail

    total = total_pass + total_fail
    print(f"\n{'='*80}")
    print(f"  OVERALL: {total_pass}/{total} passed ({100*total_pass/total:.0f}%)")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
