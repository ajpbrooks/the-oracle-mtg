"""
Smoke test for all 6 new engine templates:
Enchantress, Mill, Voltron, Artifacts, Infect, Superfriends.
"""

import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from role_taxonomy import (
    classify_card,
    ENCHANTRESS_ENGINE, MILL_ENGINE, VOLTRON_ENGINE,
    ARTIFACTS_ENGINE, INFECT_ENGINE, SUPERFRIENDS_ENGINE,
)

TIER_ORDER = {"S": 4, "A": 3, "B": 2, "C": 1, "noise": 0}


def run_tests(engine, tests, name):
    print(f"\n{'='*80}")
    print(f"  ENGINE: {name}")
    print(f"{'='*80}\n")
    passed = failed = 0
    for tc in tests:
        c = classify_card(tc["name"], tc["oracle_text"], tc["type_line"], engine)
        actual_roles = {m.role_name for m in c.roles}
        expected_roles = set(tc.get("expect_roles", []))
        roles_ok = expected_roles.issubset(actual_roles) or not expected_roles
        tier_ok = TIER_ORDER.get(c.tier, 0) >= TIER_ORDER.get(tc["expect_min_tier"], 0)
        ok = roles_ok and tier_ok
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1
        role_str = ", ".join(sorted(actual_roles)) if actual_roles else "(none)"
        impl_str = ", ".join(sorted({m.role_name for m in c.implicit_event_matches})) if c.implicit_event_matches else ""
        print(f"  [{status}] {tc['name']}")
        print(f"         Tier: {c.tier} (score {c.score:.2f})  |  Roles: {role_str}")
        if impl_str:
            print(f"         Implicit: {impl_str}")
        if not ok:
            if not roles_ok:
                print(f"         MISSING: {expected_roles - actual_roles}")
            if not tier_ok:
                print(f"         TIER TOO LOW: got {c.tier}, expected >= {tc['expect_min_tier']}")
            for m in c.all_matches:
                print(f"           {m.role_name}: {m.role_type.value} (conf={m.confidence:.2f}) -- {m.evidence[:80]}")
        print()
    total = passed + failed
    pct = 100 * passed / total if total else 0
    print(f"  Results: {passed}/{total} passed ({pct:.0f}%)")
    return passed, failed


def main():
    total_p = total_f = 0

    # === ENCHANTRESS ===
    p, f = run_tests(ENCHANTRESS_ENGINE, [
        {
            "name": "Argothian Enchantress",
            "oracle_text": "Shroud. Whenever you cast an enchantment spell, draw a card.",
            "type_line": "Creature - Human Druid",
            "expect_roles": ["enchantress_draw"],
            "expect_min_tier": "B",
        },
        {
            "name": "Sythis, Harvest's Hand",
            "oracle_text": "Whenever you cast an enchantment spell, you gain 1 life and draw a card.",
            "type_line": "Legendary Enchantment Creature - Nymph",
            "expect_roles": ["enchantress_draw"],
            "expect_min_tier": "A",
        },
        {
            "name": "Ethereal Armor",
            "oracle_text": "Enchanted creature gets +1/+1 for each enchantment you control and has first strike.",
            "type_line": "Enchantment - Aura",
            "expect_roles": ["enchantment_count"],
            "expect_min_tier": "B",
        },
        {
            "name": "Sphere of Safety",
            "oracle_text": "Creatures can't attack you or planeswalkers you control unless their controller pays {X} for each of those creatures, where X is the number of enchantments you control.",
            "type_line": "Enchantment",
            "expect_roles": ["enchantment_count"],
            "expect_min_tier": "B",
        },
        {
            "name": "Setessan Champion",
            "oracle_text": "Constellation \u2014 Whenever an enchantment enters the battlefield under your control, put a +1/+1 counter on Setessan Champion and draw a card.",
            "type_line": "Creature - Human Warrior",
            "expect_roles": ["constellation_payoff"],
            "expect_min_tier": "A",
        },
        {
            "name": "Kor Spiritdancer",
            "oracle_text": "Kor Spiritdancer gets +2/+2 for each Aura attached to it. Whenever you cast an Aura spell, you may draw a card.",
            "type_line": "Creature - Kor Wizard",
            "expect_roles": ["aura_synergy"],
            "expect_min_tier": "B",
        },
        {
            "name": "Lightning Bolt",
            "oracle_text": "Lightning Bolt deals 3 damage to any target.",
            "type_line": "Instant",
            "expect_roles": [],
            "expect_min_tier": "noise",
        },
    ], "Enchantress")
    total_p += p; total_f += f

    # === MILL ===
    p, f = run_tests(MILL_ENGINE, [
        {
            "name": "Hedron Crab",
            "oracle_text": "Landfall \u2014 Whenever a land enters the battlefield under your control, target player mills three cards.",
            "type_line": "Creature - Crab",
            "expect_roles": ["mill_engine"],
            "expect_min_tier": "B",
        },
        {
            "name": "Bruvac the Grandiloquent",
            "oracle_text": "If an opponent would mill one or more cards, they mill twice that many cards instead.",
            "type_line": "Legendary Creature - Human Advisor",
            "expect_roles": ["mill_amplifier"],
            "expect_min_tier": "A",
        },
        {
            "name": "Consuming Aberration",
            "oracle_text": "Consuming Aberration's power and toughness are each equal to the number of cards in your opponents' graveyards. Whenever you cast a spell, each opponent mills two cards.",
            "type_line": "Creature - Horror",
            "expect_roles": ["mill_engine", "mill_payoff"],
            "expect_min_tier": "A",
        },
        {
            "name": "Glimpse the Unthinkable",
            "oracle_text": "Target player mills ten cards.",
            "type_line": "Sorcery",
            "expect_roles": ["mill_engine"],
            "expect_min_tier": "B",
        },
        {
            "name": "Ruin Crab",
            "oracle_text": "Landfall \u2014 Whenever a land enters the battlefield under your control, each opponent mills three cards.",
            "type_line": "Creature - Crab",
            "expect_roles": ["mill_engine"],
            "expect_min_tier": "B",
        },
        {
            "name": "Sol Ring",
            "oracle_text": "{T}: Add {C}{C}.",
            "type_line": "Artifact",
            "expect_roles": [],
            "expect_min_tier": "noise",
        },
    ], "Mill")
    total_p += p; total_f += f

    # === VOLTRON ===
    p, f = run_tests(VOLTRON_ENGINE, [
        {
            "name": "Puresteel Paladin",
            "oracle_text": "Whenever an Equipment enters the battlefield under your control, you may draw a card. Metalcraft \u2014 Equipment you control have equip {0} as long as you control three or more artifacts.",
            "type_line": "Creature - Human Knight",
            "expect_roles": ["equipment_synergy"],
            "expect_min_tier": "A",
        },
        {
            "name": "Sram, Senior Edificer",
            "oracle_text": "Whenever you cast an Aura, Equipment, or Vehicle spell, draw a card.",
            "type_line": "Legendary Creature - Dwarf Advisor",
            "expect_roles": ["attach_payoff"],
            "expect_min_tier": "C",
        },
        {
            "name": "Rancor",
            "oracle_text": "Enchanted creature gets +2/+0 and has trample. When Rancor is put into a graveyard from the battlefield, return Rancor to its owner's hand.",
            "type_line": "Enchantment - Aura",
            "expect_roles": ["aura_buff"],
            "expect_min_tier": "C",
        },
        {
            "name": "All That Glitters",
            "oracle_text": "Enchanted creature gets +1/+1 for each artifact and/or enchantment you control.",
            "type_line": "Enchantment - Aura",
            "expect_roles": ["aura_buff"],
            "expect_min_tier": "B",
        },
        {
            "name": "Counterspell",
            "oracle_text": "Counter target spell.",
            "type_line": "Instant",
            "expect_roles": [],
            "expect_min_tier": "noise",
        },
    ], "Voltron")
    total_p += p; total_f += f

    # === ARTIFACTS ===
    p, f = run_tests(ARTIFACTS_ENGINE, [
        {
            "name": "Cranial Plating",
            "oracle_text": "Equipped creature gets +1/+0 for each artifact you control. {B}{B}: Attach Cranial Plating to target creature you control. Equip {1}",
            "type_line": "Artifact - Equipment",
            "expect_roles": ["artifact_payoff"],
            "expect_min_tier": "B",
        },
        {
            "name": "Thought Monitor",
            "oracle_text": "Affinity for artifacts. Flying. When Thought Monitor enters the battlefield, draw two cards.",
            "type_line": "Artifact Creature - Construct",
            "expect_roles": ["artifact_cost_reduction"],
            "expect_min_tier": "B",
        },
        {
            "name": "Krark-Clan Ironworks",
            "oracle_text": "Sacrifice an artifact: Add {C}{C}.",
            "type_line": "Artifact",
            "expect_roles": ["artifact_sacrifice"],
            "expect_min_tier": "B",
        },
        {
            "name": "Scrap Trawler",
            "oracle_text": "Whenever Scrap Trawler or another artifact you control is put into a graveyard from the battlefield, return target artifact card with lesser mana value from your graveyard to your hand.",
            "type_line": "Artifact Creature - Construct",
            "expect_roles": ["artifact_recursion"],
            "expect_min_tier": "B",
        },
        {
            "name": "Academy Manufactor",
            "oracle_text": "If you would create a Clue, Food, or Treasure token, instead create one of each.",
            "type_line": "Artifact Creature - Assembly-Worker",
            "expect_roles": [],
            "expect_min_tier": "noise",  # replacement effect, no direct artifact-count-matters
        },
        {
            "name": "Brainstorm",
            "oracle_text": "Draw three cards, then put two cards from your hand on top of your library.",
            "type_line": "Instant",
            "expect_roles": [],
            "expect_min_tier": "noise",
        },
    ], "Artifacts")
    total_p += p; total_f += f

    # === INFECT ===
    p, f = run_tests(INFECT_ENGINE, [
        {
            "name": "Glistener Elf",
            "oracle_text": "Infect",
            "type_line": "Creature - Phyrexian Elf Warrior",
            "expect_roles": ["poison_delivery"],
            "expect_min_tier": "B",
        },
        {
            "name": "Blighted Agent",
            "oracle_text": "Infect. Blighted Agent can't be blocked.",
            "type_line": "Creature - Phyrexian Human Rogue",
            "expect_roles": ["poison_delivery", "infect_evasion"],
            "expect_min_tier": "A",
        },
        {
            "name": "Inexorable Tide",
            "oracle_text": "Whenever you cast a spell, proliferate.",
            "type_line": "Enchantment",
            "expect_roles": ["proliferate"],
            "expect_min_tier": "B",  # Single-role proliferate caps at B in regex-only; LLM may upgrade
        },
        {
            "name": "Skithiryx, the Blight Dragon",
            "oracle_text": "Flying, infect. {B}: Skithiryx gains haste until end of turn. {B}{B}: Regenerate Skithiryx.",
            "type_line": "Legendary Creature - Phyrexian Dragon Skeleton",
            "expect_roles": ["poison_delivery"],
            "expect_min_tier": "B",
        },
        {
            "name": "Mutagenic Growth",
            "oracle_text": "Target creature gets +2/+2 until end of turn.",
            "type_line": "Instant",
            "expect_roles": ["infect_pump"],
            "expect_min_tier": "C",
        },
        {
            "name": "Sol Ring",
            "oracle_text": "{T}: Add {C}{C}.",
            "type_line": "Artifact",
            "expect_roles": [],
            "expect_min_tier": "noise",
        },
    ], "Infect")
    total_p += p; total_f += f

    # === SUPERFRIENDS ===
    p, f = run_tests(SUPERFRIENDS_ENGINE, [
        {
            "name": "The Chain Veil",
            "oracle_text": "At the beginning of your end step, if you didn't activate a loyalty ability of a planeswalker this turn, you lose 2 life. {4}, {T}: For each planeswalker you control, you may activate one of its loyalty abilities once this turn as though none of its loyalty abilities have been activated this turn.",
            "type_line": "Legendary Artifact",
            "expect_roles": ["planeswalker_payoff"],
            "expect_min_tier": "A",
        },
        {
            "name": "Inexorable Tide",
            "oracle_text": "Whenever you cast a spell, proliferate.",
            "type_line": "Enchantment",
            "expect_roles": ["loyalty_proliferate"],
            "expect_min_tier": "B",  # Single-role proliferate caps at B in regex-only; LLM may upgrade
        },
        {
            "name": "Oath of Teferi",
            "oracle_text": "When Oath of Teferi enters the battlefield, exile another target permanent you control. Return it to the battlefield under its owner's control at the beginning of the next end step. You may activate the loyalty abilities of planeswalkers you control twice each turn rather than only once.",
            "type_line": "Legendary Enchantment",
            "expect_roles": ["planeswalker_payoff"],
            "expect_min_tier": "A",
        },
        {
            "name": "Carth the Lion",
            "oracle_text": "Whenever Carth the Lion enters the battlefield or a planeswalker you control dies, look at the top seven cards of your library. You may reveal a planeswalker card from among them and put it into your hand. Put the rest on the bottom of your library in a random order. Planeswalkers' loyalty abilities you activate cost an additional +1 to activate.",
            "type_line": "Legendary Creature - Human Warrior",
            "expect_roles": ["planeswalker_payoff"],
            "expect_min_tier": "B",
        },
        {
            "name": "Sol Ring",
            "oracle_text": "{T}: Add {C}{C}.",
            "type_line": "Artifact",
            "expect_roles": [],
            "expect_min_tier": "noise",
        },
    ], "Superfriends")
    total_p += p; total_f += f

    print(f"\n{'='*80}")
    print(f"  OVERALL: {total_p}/{total_p + total_f} passed ({100*total_p/(total_p+total_f):.0f}%)")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
