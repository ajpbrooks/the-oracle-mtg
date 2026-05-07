"""
The Oracle — Smoke Test for New Engine Templates

Tests LANDFALL_ENGINE, LIFEGAIN_ENGINE, and COUNTERS_ENGINE against
known Arena Standard cards to verify regex matchers are firing correctly.

Each test case specifies:
- A card name and its oracle text (manually transcribed from Scryfall)
- Which engine to test against
- Expected roles/tiers
- Pass criteria

Usage:
    python smoke_test_engines.py
"""

import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from role_taxonomy import (
    classify_card,
    LANDFALL_ENGINE,
    LIFEGAIN_ENGINE,
    COUNTERS_ENGINE,
    CardClassification,
)


# ---------------------------------------------------------------------------
# Test card data — oracle text from known Arena Standard staples
# ---------------------------------------------------------------------------

LANDFALL_TESTS = [
    {
        "name": "Scute Swarm",
        "oracle_text": "Landfall — Whenever a land enters the battlefield under your control, create a 1/1 green Insect creature token. If you control six or more lands, create a token that's a copy of Scute Swarm instead.",
        "type_line": "Creature — Insect",
        "expect_roles": ["landfall_payoff"],
        "expect_min_tier": "B",
    },
    {
        "name": "Lotus Cobra",
        "oracle_text": "Landfall — Whenever a land enters the battlefield under your control, add one mana of any color.",
        "type_line": "Creature — Snake",
        "expect_roles": ["landfall_payoff"],
        "expect_min_tier": "B",
    },
    {
        "name": "Azusa, Lost but Seeking",
        "oracle_text": "You may play two additional lands on each of your turns.",
        "type_line": "Legendary Creature — Human Monk",
        "expect_roles": ["extra_land_drop"],
        "expect_min_tier": "B",
    },
    {
        "name": "Oracle of Mul Daya",
        "oracle_text": "You may play an additional land on each of your turns.\nPlay with the top card of your library revealed.\nYou may play lands from the top of your library.",
        "type_line": "Creature — Elf Shaman",
        "expect_roles": ["extra_land_drop"],
        "expect_min_tier": "A",
    },
    {
        "name": "Rampant Growth",
        "oracle_text": "Search your library for a basic land card, put that card onto the battlefield tapped, then shuffle.",
        "type_line": "Sorcery",
        "expect_roles": ["land_ramp"],
        "expect_min_tier": "C",
    },
    {
        "name": "Cultivate",
        "oracle_text": "Search your library for up to two basic land cards, reveal those cards, put one onto the battlefield tapped and the other into your hand, then shuffle.",
        "type_line": "Sorcery",
        "expect_roles": ["land_ramp"],
        "expect_min_tier": "C",
    },
    {
        "name": "Crucible of Worlds",
        "oracle_text": "You may play land cards from your graveyard.",
        "type_line": "Artifact",
        "expect_roles": ["land_bounce"],
        "expect_min_tier": "B",
    },
    {
        "name": "Felidar Retreat",
        "oracle_text": "Landfall — Whenever a land enters the battlefield under your control, choose one —\n• Create a 2/2 white Cat Beast creature token.\n• Put a +1/+1 counter on each creature you control. Those creatures gain vigilance until end of turn.",
        "type_line": "Enchantment",
        "expect_roles": ["landfall_payoff"],
        "expect_min_tier": "B",
    },
    {
        "name": "Spelunking",
        "oracle_text": "When Spelunking enters the battlefield, search your library for a basic land card, put it onto the battlefield tapped, then shuffle.\nLands you control enter the battlefield untapped.",
        "type_line": "Enchantment",
        "expect_roles": ["land_ramp"],
        "expect_min_tier": "C",
    },
    {
        "name": "Aftermath Analyst",
        "oracle_text": "When Aftermath Analyst dies, you may pay {G}. If you do, put all land cards from your graveyard onto the battlefield tapped.",
        "type_line": "Creature — Elf Druid",
        "expect_roles": [],  # might not match standard patterns — worth checking
        "expect_min_tier": "noise",  # no direct landfall keyword
    },
]

LIFEGAIN_TESTS = [
    {
        "name": "Ajani's Pridemate",
        "oracle_text": "Whenever you gain life, put a +1/+1 counter on Ajani's Pridemate.",
        "type_line": "Creature — Cat Soldier",
        "expect_roles": ["lifegain_payoff"],
        "expect_min_tier": "B",
    },
    {
        "name": "Voice of the Blessed",
        "oracle_text": "Whenever you gain life, put a +1/+1 counter on Voice of the Blessed.\nAs long as Voice of the Blessed has four or more +1/+1 counters on it, it has flying and vigilance.\nAs long as Voice of the Blessed has ten or more +1/+1 counters on it, it has indestructible.",
        "type_line": "Creature — Spirit Cleric",
        "expect_roles": ["lifegain_payoff"],
        "expect_min_tier": "B",
    },
    {
        "name": "Soul Warden",
        "oracle_text": "Whenever another creature enters the battlefield, you gain 1 life.",
        "type_line": "Creature — Human Cleric",
        "expect_roles": ["lifegain_trigger"],
        "expect_min_tier": "B",
    },
    {
        "name": "Heliod, Sun-Crowned",
        "oracle_text": "Whenever you gain life, put a +1/+1 counter on target creature or enchantment you control.\n{1}{W}: Another target creature gains lifelink until end of turn.",
        "type_line": "Legendary Enchantment Creature — God",
        "expect_roles": ["lifegain_payoff"],
        "expect_min_tier": "A",
    },
    {
        "name": "Lunarch Veteran",
        "oracle_text": "Whenever another creature enters the battlefield under your control, you gain 1 life.",
        "type_line": "Creature — Human Cleric",
        "expect_roles": ["lifegain_trigger"],
        "expect_min_tier": "B",
    },
    {
        "name": "Righteous Valkyrie",
        "oracle_text": "Whenever another Angel or Cleric enters the battlefield under your control, you gain life equal to that creature's toughness.\nAs long as you have at least 7 more life than your starting life total, creatures you control get +2/+2.",
        "type_line": "Creature — Angel Cleric",
        "expect_roles": ["lifegain_trigger", "lifegain_payoff"],
        "expect_min_tier": "A",
    },
    {
        "name": "Dina, Soul Steeper",
        "oracle_text": "Whenever you gain life, each opponent loses 1 life.\n{1}, Sacrifice another creature: Dina, Soul Steeper gets +X/+0 until end of turn, where X is the sacrificed creature's power.",
        "type_line": "Legendary Creature — Dryad Druid",
        "expect_roles": ["life_converter"],
        "expect_min_tier": "B",
    },
    {
        "name": "Linden, the Steadfast Queen",
        "oracle_text": "Vigilance\nWhenever a white creature you control attacks, you gain 1 life.",
        "type_line": "Legendary Creature — Human Noble",
        "expect_roles": ["lifegain_trigger"],
        "expect_min_tier": "C",
    },
    {
        "name": "Trelasarra, Moon Dancer",
        "oracle_text": "Whenever you gain life, put a +1/+1 counter on Trelasarra, Moon Dancer and scry 1.",
        "type_line": "Legendary Creature — Elf Cleric",
        "expect_roles": ["lifegain_payoff"],
        "expect_min_tier": "B",
    },
    {
        "name": "Angel of Vitality",
        "oracle_text": "Flying\nIf you would gain life, you gain that much life plus 1 instead.\nAngel of Vitality gets +2/+2 as long as you have 25 or more life.",
        "type_line": "Creature — Angel",
        "expect_roles": ["lifegain_doubler"],
        "expect_min_tier": "B",
    },
]

COUNTERS_TESTS = [
    {
        "name": "Hardened Scales",
        "oracle_text": "If one or more +1/+1 counters would be put on a creature you control, that many plus one +1/+1 counters are put on it instead.",
        "type_line": "Enchantment",
        "expect_roles": ["counter_amplification"],
        "expect_min_tier": "A",
    },
    {
        "name": "Luminarch Aspirant",
        "oracle_text": "At the beginning of combat on your turn, put a +1/+1 counter on target creature you control.",
        "type_line": "Creature — Human Cleric",
        "expect_roles": ["counter_placement"],
        "expect_min_tier": "C",
    },
    {
        "name": "Conclave Mentor",
        "oracle_text": "If one or more +1/+1 counters would be put on a creature you control, that many plus one +1/+1 counters are put on that creature instead.\nWhen Conclave Mentor dies, you gain life equal to the number of +1/+1 counters on it.",
        "type_line": "Creature — Centaur Cleric",
        "expect_roles": ["counter_amplification"],
        "expect_min_tier": "A",
    },
    {
        "name": "Branching Evolution",
        "oracle_text": "If one or more +1/+1 counters would be put on a creature you control, twice that many +1/+1 counters are put on it instead.",
        "type_line": "Enchantment",
        "expect_roles": ["counter_amplification"],
        "expect_min_tier": "A",
    },
    {
        "name": "Rishkar, Peema Renegade",
        "oracle_text": "When Rishkar, Peema Renegade enters the battlefield, put a +1/+1 counter on each of up to two target creatures.\nEach creature you control with a +1/+1 counter on it has \"{T}: Add {G}.\"",
        "type_line": "Legendary Creature — Elf Druid",
        "expect_roles": ["counter_placement", "counter_payoff"],
        "expect_min_tier": "A",
    },
    {
        "name": "Vorinclex, Monstrous Raider",
        "oracle_text": "Trample, haste\nIf you would put one or more counters on a permanent or player, put twice that many of each of those kinds of counters on that permanent or player instead.\nIf an opponent would put one or more counters on a permanent or player, they put half that many of each of those kinds of counters on that permanent or player instead, rounded down.",
        "type_line": "Legendary Creature — Phyrexian Praetor",
        "expect_roles": ["counter_amplification"],
        "expect_min_tier": "A",
    },
    {
        "name": "Evolution Sage",
        "oracle_text": "Whenever a land enters the battlefield under your control, proliferate.",
        "type_line": "Creature — Elf Druid",
        "expect_roles": ["proliferate"],
        "expect_min_tier": "A",
    },
    {
        "name": "Karn's Bastion",
        "oracle_text": "{T}: Add {C}.\n{4}, {T}: Proliferate.",
        "type_line": "Land",
        "expect_roles": ["proliferate"],
        "expect_min_tier": "A",
    },
    {
        "name": "Ozolith, the Shattered Spire",
        "oracle_text": "If one or more +1/+1 counters would be put on an artifact or creature you control, that many plus one +1/+1 counters are put on it instead.\n{1}{G}, {T}: Put a +1/+1 counter on target creature.\nCycling {2}",
        "type_line": "Legendary Artifact",
        "expect_roles": ["counter_amplification", "counter_placement"],
        "expect_min_tier": "A",
    },
    {
        "name": "Zabaz, the Glimmerwasp",
        "oracle_text": "Modular 1\nIf a modular triggered ability would put one or more +1/+1 counters on a creature you control, that many plus one +1/+1 counters are put on it instead.\n{R}: Destroy target artifact you control.\nZabaz, the Glimmerwasp has flying as long as it has a +1/+1 counter on it.",
        "type_line": "Legendary Artifact Creature — Insect",
        "expect_roles": ["counter_placement", "counter_amplification"],
        "expect_min_tier": "A",
    },
]


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

TIER_ORDER = {"S": 4, "A": 3, "B": 2, "C": 1, "noise": 0}


def run_tests(test_cases, engine, engine_name):
    print(f"\n{'='*80}")
    print(f"  ENGINE: {engine_name}")
    print(f"{'='*80}\n")

    passed = 0
    failed = 0

    for tc in test_cases:
        c = classify_card(
            tc["name"],
            tc["oracle_text"],
            tc["type_line"],
            engine,
        )

        # Check: did the expected roles fire?
        actual_roles = {m.role_name for m in c.roles}
        expected_roles = set(tc["expect_roles"])
        roles_ok = expected_roles.issubset(actual_roles) or not expected_roles

        # Check: tier at or above expected minimum
        tier_ok = TIER_ORDER.get(c.tier, 0) >= TIER_ORDER.get(tc["expect_min_tier"], 0)

        ok = roles_ok and tier_ok
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1

        # Print result
        role_str = ", ".join(sorted(actual_roles)) if actual_roles else "(none)"
        implicit_str = ", ".join(sorted({m.role_name for m in c.implicit_event_matches})) if c.implicit_event_matches else ""

        print(f"  [{status}] {tc['name']}")
        print(f"         Tier: {c.tier} (score {c.score:.2f})  |  Roles: {role_str}")
        if implicit_str:
            print(f"         Implicit: {implicit_str}")
        if not roles_ok:
            missing = expected_roles - actual_roles
            print(f"         MISSING ROLES: {missing}")
        if not tier_ok:
            print(f"         TIER TOO LOW: got {c.tier}, expected >= {tc['expect_min_tier']}")

        # Show match details for failures
        if not ok:
            print(f"         --- Match Details ---")
            for m in c.all_matches:
                print(f"           {m.role_name}: {m.role_type.value} (conf={m.confidence:.2f})")
                print(f"             evidence: {m.evidence[:80]}")

        print()

    total = passed + failed
    pct = 100 * passed / total if total else 0
    print(f"  Results: {passed}/{total} passed ({pct:.0f}%)")
    verdict = "PASS" if pct >= 80 else "REVIEW"
    print(f"  VERDICT: {verdict}")
    return passed, failed


def main():
    total_pass = 0
    total_fail = 0

    p, f = run_tests(LANDFALL_TESTS, LANDFALL_ENGINE, "Landfall")
    total_pass += p
    total_fail += f

    p, f = run_tests(LIFEGAIN_TESTS, LIFEGAIN_ENGINE, "Lifegain")
    total_pass += p
    total_fail += f

    p, f = run_tests(COUNTERS_TESTS, COUNTERS_ENGINE, "+1/+1 Counters")
    total_pass += p
    total_fail += f

    print(f"\n{'='*80}")
    print(f"  OVERALL: {total_pass}/{total_pass + total_fail} passed ({100*total_pass/(total_pass+total_fail):.0f}%)")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
