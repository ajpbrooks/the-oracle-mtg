"""Quick smoke-check on non-extended card types to verify no regression."""
from card_quality_scorer import Card, score_card

tests = [
    # Vanilla 1/1: small_body_penalty MUST still apply (no abilities)
    Card("Vanilla 1/1 (1W)", cmc=1, colored_pip_count=1,
         is_creature=True, power=1, toughness=1, anchor_low=3.5, anchor_high=3.5),
    # Vanilla 2/2 for 2
    Card("Vanilla 2/2 (1W)", cmc=2, colored_pip_count=1,
         is_creature=True, power=2, toughness=2, anchor_low=4.5, anchor_high=5.0),
    # Sorcery exile removal (4 CMC, unconditional exile)
    Card("Exile sorcery (3W)", cmc=4, colored_pip_count=1,
         is_removal=True, removal_exile=True, removal_unconditional=True, anchor_low=6.5, anchor_high=7.0),
    # Wall (0/4 for 2)
    Card("Wall 0/4 (1W)", cmc=2, colored_pip_count=1,
         is_creature=True, power=0, toughness=4, anchor_low=2.0, anchor_high=2.5),
    # Instant removal (3 CMC, conditional, no exile)
    Card("Conditional instant (2B)", cmc=3, colored_pip_count=1,
         is_removal=True, removal_instant=True, removal_restriction_count=1, anchor_low=6.5, anchor_high=7.0),
    # Vanilla enchantment (non-creature, non-removal, not sorcery/instant) — should be 4.0 fallback
    Card("Vanilla enchantment (2W)", cmc=3, colored_pip_count=1,
         type_line="Enchantment", anchor_low=4.0, anchor_high=4.0),
]

print(f"\n{'Card':<35} {'Score':>6} {'Anchor':>9} {'Diff':>6} {'Conf':>5}")
print("-" * 65)
for c in tests:
    r = score_card(c)
    anchor_str = f"{r['anchor_low']:.1f}-{r['anchor_high']:.1f}"
    print(f"{r['name'][:35]:<35} {r['base_quality']:>6.2f} {anchor_str:>9} {r['diff_mid']:>+6.2f} {r['confidence']:>5.2f}")

print("\nKey invariants:")
v11 = score_card(tests[0])
print(f"  Vanilla 1/1 score: {v11['base_quality']:.2f} (expected ~3.5 — penalty must apply)")
enc = score_card(tests[5])
print(f"  Enchantment fallback: {enc['base_quality']:.2f} (expected ~3.85 after pip penalty)")
