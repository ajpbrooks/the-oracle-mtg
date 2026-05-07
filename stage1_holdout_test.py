"""
Stage 1 Held-Out Validation Test
=================================
Runs Anthony's hand-scored SOS anchor cards through the calibrated rubric
to test whether the calibration generalizes beyond the original 10 anchors.

Anchors here are from Anthony's real-play experience across 8+ SOS sealed
events. Card stats pulled from oracle_cards.json.

NOTE on input judgment calls:
- Affinity is NOT modeled — Witherbloom scored at full 8 CMC (formula will likely
  underrate; that's a finding, not a bug)
- Lifelink treated as 0.8 evasion-equivalent (deters attacks, gains tempo)
- DFC cards scored on front face only
- Surveil/Scry/etc treated as riders (count of 1)
- X-spells: mana_cost includes {X} so effective_cmc fires (+3 to CMC floor)
- Sorcery-bombs (Capstone) and Planeswalkers fall to fallback class_rate=4.0
  until Changes 4/5 are implemented
"""

from card_quality_scorer import Card, score_card


# --- Held-out anchor cards (Anthony's real-play scoring) ---
ANCHORS = [
    Card(
        name="Witherbloom, the Balancer (6BG, 5/5 Dragon, fly+DT, affinity-creatures)",
        cmc=8, colored_pip_count=2,
        is_creature=True, power=5, toughness=5,
        weighted_evasion_score=3.0,  # flying 1.5 + deathtouch 1.5
        mana_cost="{6}{B}{G}",
        type_line="Legendary Creature — Elder Dragon",
        oracle_text=(
            "Affinity for creatures (This spell costs {1} less to cast for each creature you control.)\n"
            "Flying, deathtouch\n"
            "Instant and sorcery spells you cast have affinity for creatures."
        ),
        anchor_low=7.5, anchor_high=8.0,
        notes="Affinity for creatures; real CMC 8 but plays far cheaper with board presence",
    ),
    Card(
        name="Improvisation Capstone (5RR sorcery — free spells from exile)",
        cmc=7, colored_pip_count=2,
        # modal_flex and mana_sink_bonus intentionally zeroed:
        # Paradigm is repeatability (not modality); Capstone has no activated ability.
        # spell_rate's "without paying" pattern bonus (+3.0) captures the bomb structurally.
        # Keeping the padding terms would launder misapplied concepts into the rubric.
        mana_cost="{5}{R}{R}",
        type_line="Sorcery — Lesson",
        oracle_text=(
            "Exile cards from the top of your library until you exile cards with total mana value 4 or "
            "greater. You may cast any number of spells from among them without paying their mana costs.\n"
            "Paradigm (Then exile this spell. After you first resolve a spell with this name, you may cast "
            "a copy of it from exile without paying its mana cost at the beginning of each of your first "
            "main phases.)"
        ),
        anchor_low=9.5, anchor_high=10.0,
        notes="Free multi-spell + Paradigm (reusable every turn); LLM required to evaluate full impact",
    ),
    Card(
        name="Cheerful Osteomancer // Raise Dead (3B, 4/2 DFC)",
        cmc=4, colored_pip_count=1,
        is_creature=True, power=4, toughness=2,
        ca_potential=1.6,  # back face = recursion
        anchor_low=5.0, anchor_high=5.5,
        notes="DFC scored on front face only; back face counted as CA",
    ),
    Card(
        name="Burrog Banemaker (B, 1/1 deathtouch, 1B pump)",
        cmc=1, colored_pip_count=1,
        is_creature=True, power=1, toughness=1,
        weighted_evasion_score=1.5,  # deathtouch
        mana_sink_bonus=1.0,  # +1/+1 pump activated
        anchor_low=6.5, anchor_high=7.0,
        notes="1/1 deathtouch — small-body penalty fires until Change 3",
    ),
    Card(
        name="Landscape Painter // Vibrant Idea (1U, 2/1 DFC)",
        cmc=2, colored_pip_count=1,
        is_creature=True, power=2, toughness=1,
        ca_potential=0.5,  # back face is some sorcery, mild value
        anchor_low=4.0, anchor_high=4.5,
        notes="Vanilla 2/1 with mediocre back face",
    ),
    Card(
        name="Stirring Hopesinger (2W, 1/3 fly+lifelink, Repartee counter trigger)",
        cmc=3, colored_pip_count=1,
        is_creature=True, power=1, toughness=3,
        weighted_evasion_score=2.3,  # flying 1.5 + lifelink 0.8
        ca_potential=1.5,  # Repartee trigger (synergy in vacuum-light form)
        oracle_text="flying lifelink",
        anchor_low=7.5, anchor_high=8.0,
        notes="1/3 body triggers wall_rate — needs is_wall_variant fix in Change 2",
    ),
    Card(
        name="Unsubtle Mockery (2R instant, 4 dmg + surveil 1)",
        cmc=3, colored_pip_count=1,
        is_removal=True, removal_instant=True,
        removal_unconditional=False,
        removal_rider_count=1,  # surveil
        removal_restriction_count=1,  # creature only
        anchor_low=6.0, anchor_high=6.0,
        notes="Burn-style removal; 4 damage handles most sealed creatures but not bombs",
    ),
    Card(
        name="Shellshock (XR instant, X dmg + mutagen tokens)",
        cmc=1, colored_pip_count=1,
        mana_cost="{X}{R}",  # triggers effective_cmc (+3) — Change 1
        type_line="Instant",
        is_removal=True, removal_instant=True,
        removal_unconditional=False,
        removal_rider_count=1,  # creates mutagen tokens
        removal_restriction_count=1,  # "up to one target creature that player controls" per opponent
        oracle_text=(
            "For each opponent, choose up to one target creature that player controls. "
            "Shellshock deals X damage to each of those creatures. "
            "You create a Mutagen token for each creature dealt damage this way. "
            "(They're artifacts with \"{1}, {T}, Sacrifice this token: Put a +1/+1 counter on target "
            "creature. Activate only as a sorcery.\")"
        ),
        anchor_low=4.5, anchor_high=5.0,
        notes="X-cost; in sealed hits 1 creature for X damage + 1 Mutagen token; effective_cmc=4 after Change 1",
    ),
    Card(
        name="Professor Dellian Fel (2BG planeswalker, loyalty 5)",
        cmc=4, colored_pip_count=2,
        # ca_potential and modal_flex intentionally zeroed:
        # planeswalker_rate (Change 4) handles all ability scoring from oracle_text.
        mana_cost="{2}{B}{G}",
        type_line="Legendary Planeswalker — Dellian",
        starting_loyalty=5.0,
        oracle_text=(
            "+2: You gain 3 life.\n"
            "0: You draw a card and lose 1 life.\n"
            "−3: Destroy target creature.\n"
            "−6: You get an emblem with \"Whenever you gain life, target opponent loses that much life.\""
        ),
        anchor_low=9.0, anchor_high=9.5,
        notes="Planeswalker — +2 lifelink-loop setup, 0-draw, -3 removal, -6 game-ending emblem",
    ),

    # -----------------------------------------------------------------------
    # Phase 1C-C anchor expansion (Anthony's real-play scoring, 19 new cards)
    # Covers: Prepare (4), Increment (3), Converge (1), Flashback (3),
    #         Counterspell (3), Artifact (2), Drawback-addl-cost (2), Drawback-ongoing (1)
    # -----------------------------------------------------------------------

    # --- Prepare cards (4) ---
    Card(
        name="Adventurous Eater // Have a Bite (2B Prepare, 3/2 + counter+lifegain)",
        cmc=3, colored_pip_count=1,
        is_creature=True, power=3, toughness=2,
        mana_cost="{2}{B}",
        type_line="Creature — Human Warlock",
        oracle_text="this creature enters prepared.",
        ca_potential=0.6,  # Prepare +0.6 (filler back face: counter + 1 life)
        anchor_low=4.0, anchor_high=4.0,
        notes="Prepare; back face is +1/+1 counter + 1 life. Body OK, back face mostly feeds Witherbloom triggers.",
    ),
    Card(
        name="Maelstrom Artisan // Rocket Volley (1RR Prepare, 3/2 haste + nonbasic LD)",
        cmc=3, colored_pip_count=2,
        is_creature=True, power=3, toughness=2,
        mana_cost="{1}{R}{R}",
        type_line="Creature — Minotaur Sorcerer",
        weighted_evasion_score=0.4,  # haste
        oracle_text="haste\nthis creature enters prepared.",
        ca_potential=0.4,  # Prepare reduced — back face is nonbasic LD (rarely useful in sealed)
        anchor_low=4.0, anchor_high=4.0,
        notes="Prepare with weak back face (nonbasic land destruction rarely useful in sealed).",
    ),
    Card(
        name="Emeritus of Ideation // Ancestral Recall (3UU Prepare, 5/5 fly+ward2 + draw 3)",
        cmc=5, colored_pip_count=2,
        is_creature=True, power=5, toughness=5,
        mana_cost="{3}{U}{U}",
        type_line="Creature — Human Wizard",
        weighted_evasion_score=2.0,  # flying 1.5 + ward 0.4 + 0.2*2
        oracle_text="flying\nward {2}\nthis creature enters prepared.",
        ca_potential=1.5,  # back face = 1-mana draw 3 (Ancestral Recall) — premium reload
        anchor_low=7.0, anchor_high=7.5,
        notes="Premium Prepare. 5/5 fly+ward + reload via attack-graveyard trigger. Back face is 1-mana draw 3.",
    ),
    Card(
        name="Abigale, Poet Laureate // Heroic Stanza (1WB Prepare, 2/3 fly + easy reload)",
        cmc=3, colored_pip_count=2,
        is_creature=True, power=2, toughness=3,
        mana_cost="{1}{W}{B}",
        type_line="Legendary Creature — Bird Bard",
        weighted_evasion_score=1.5,  # flying
        oracle_text="flying\nwhenever you cast a creature spell, this creature becomes prepared.",
        ca_potential=0.8,  # Prepare + frequent reload on creature casts
        anchor_low=7.0, anchor_high=7.0,
        notes="Easy-reload Prepare via creature casts. Body decent, triggers on common play pattern.",
    ),

    # --- Increment creatures (3) ---
    Card(
        name="Cuboid Colony (GU, 1/1 flash+fly+trample, Increment)",
        cmc=2, colored_pip_count=2,
        is_creature=True, power=1, toughness=1,
        mana_cost="{G}{U}",
        type_line="Creature — Insect",
        weighted_evasion_score=2.7,  # flying 1.5 + trample (low power_factor) + flash-like utility
        oracle_text="flash\nflying, trample\nincrement",
        is_increment=True,
        anchor_low=5.5, anchor_high=6.0,
        notes="CMC 2 Increment with flash + flying + trample. Flat +2.1 bonus applies.",
    ),
    Card(
        # Phase 1D-A Fix 1: wall_variant suppression for Increment creatures.
        # Loader infers effective 2/4 via +2/+2 Increment growth (CMC 3, printed T=2 > 0).
        # Using loader-inferred stats so holdout reflects end-to-end pipeline behavior.
        name="Pensive Professor (1UU, 0/2 Increment, draw on counter trigger)",
        cmc=3, colored_pip_count=2,
        is_creature=True, power=2, toughness=4,
        mana_cost="{1}{U}{U}",
        type_line="Creature — Human Wizard",
        oracle_text="increment\nwhenever one or more +1/+1 counters are put on this creature, draw a card.",
        is_increment=True,
        ca_potential=1.4,  # card draw on each counter trigger
        anchor_low=7.0, anchor_high=7.5,
        notes="CMC 3 Increment; loader infers 2/4 (+2/+2 growth). Fix 1 suppresses wall_rate. Expected ~6.5-7.5.",
    ),
    Card(
        name="Hungry Graffalon (3G, 3/4 reach, Increment)",
        cmc=4, colored_pip_count=1,
        is_creature=True, power=3, toughness=4,
        mana_cost="{3}{G}",
        type_line="Creature — Giraffe",
        weighted_evasion_score=0.4,  # reach
        oracle_text="reach\nincrement",
        is_increment=True,
        anchor_low=6.0, anchor_high=6.5,
        notes="CMC 4 Increment 3/4 reach — loader gives effective 5/6 (+2/+2). Harder to trigger at larger size.",
    ),

    # --- Converge creature (1) — CRITICAL CALIBRATION FINDING ---
    Card(
        # Anthony rated ALL 4 Converge creatures at 3-3.5.
        # Phase 1C-A Converge +2/+2 growth is over-crediting in the pool scorer.
        # This anchor uses PRINTED P/T (2/2), not the pool-scorer effective (4/4).
        # Expected result: ~2.7-2.9 (slight undershoot vs 3.0-3.5 band).
        # Pool scorer gives 5.58 (massive overshoot via +2/+2 Converge growth).
        # Action: reduce Converge growth in a separate calibration pass.
        name="Magmablood Archaic (2/R 2/R 2/R, 2/2 trample+reach, Converge + spellslinger)",
        cmc=6, colored_pip_count=3,  # hybrid pips: 3 * 0.7 rounded up
        is_creature=True, power=2, toughness=2,
        mana_cost="{2/R}{2/R}{2/R}",
        type_line="Creature — Avatar",
        weighted_evasion_score=0.7,  # trample at low power_factor + reach
        oracle_text=(
            "trample, reach\n"
            "converge — this creature enters with a +1/+1 counter on it for each color of mana spent to cast it.\n"
            "whenever you cast an instant or sorcery spell, creatures you control get +1/+0 until end of turn "
            "for each color of mana spent to cast that spell."
        ),
        anchor_low=3.0, anchor_high=3.5,
        notes="CALIBRATION FLAG: pool scorer gives 5.58 via Converge +2/+2. Anthony rates all 4 Converge creatures 3-3.5. Converge growth needs reduction.",
    ),

    # --- Flashback spells (3) ---
    Card(
        name="Daydream (W sorcery, self-flicker +1/+1 counter, Flashback 2W)",
        cmc=1, colored_pip_count=1,
        mana_cost="{W}",
        type_line="Sorcery",
        oracle_text="exile target creature you control, then return that card to the battlefield under its owner's control with a +1/+1 counter on it.\nflashback {2}{w}",
        ca_potential=1.5,  # Flashback +0.7 + flicker ETB synergy
        anchor_low=5.0, anchor_high=5.5,
        notes="Self-flicker for ETB triggers + counter. Flashback adds reuse. Best in ETB-heavy decks.",
    ),
    Card(
        name="Duel Tactics (R sorcery, 1 dmg + can't block, Flashback 1R)",
        cmc=1, colored_pip_count=1,
        mana_cost="{R}",
        type_line="Sorcery",
        is_removal=True,
        removal_instant=False,  # sorcery speed
        removal_unconditional=False,
        removal_rider_count=1,  # "can't block this turn"
        removal_restriction_count=1,  # creature restriction
        oracle_text="duel tactics deals 1 damage to target creature. it can't block this turn.\nflashback {1}{r}",
        ca_potential=1.0,  # Flashback bonus
        anchor_low=5.0, anchor_high=5.5,
        notes="Expected big miss HIGH: removal_rate treats 1-damage burn as normal removal (~7.6). Identifies damage-quantity calibration gap.",
    ),
    Card(
        name="Dig Site Inventory (W sorcery, +1/+1 counter + vigilance EOT, Flashback W)",
        cmc=1, colored_pip_count=1,
        mana_cost="{W}",
        type_line="Sorcery",
        oracle_text="put a +1/+1 counter on target creature you control. it gains vigilance until end of turn.\nflashback {w}",
        ca_potential=1.0,  # Flashback at equal cost
        anchor_low=5.0, anchor_high=5.0,
        notes="Cheap counter + temporary vigilance. Flashback for reuse.",
    ),

    # --- Counterspells (3) ---
    Card(
        name="Mana Sculpt (1UU instant, hard counter + Wizard mana-rebate rider)",
        cmc=3, colored_pip_count=2,
        is_counterspell=True,  # "counter target spell" → loader sets this; match it here
        mana_cost="{1}{U}{U}",
        type_line="Instant",
        oracle_text="counter target spell. if you control a wizard, add an amount of {c} equal to the amount of mana spent to cast that spell at the beginning of your next main phase.",
        anchor_low=5.5, anchor_high=6.0,
        notes="3-mana hard counter with Wizard mana-rebate rider. Rider (add {c}) not detected by current counterspell_rate formula.",
    ),
    Card(
        # Phase 1D-A Fix 4: loader detects cost-reduction pattern and sets cmc=2.
        # Using loader-inferred cmc=2 so holdout reflects end-to-end pipeline behavior.
        name="Brush Off (2UU instant, hard counter, costs 1U less vs instant/sorcery)",
        cmc=2, colored_pip_count=2,
        is_counterspell=True,  # "counter target spell" → loader sets this; match it here
        mana_cost="{2}{U}{U}",
        type_line="Instant",
        oracle_text="this spell costs {1}{u} less to cast if it targets an instant or sorcery spell.\ncounter target spell.",
        anchor_low=5.5, anchor_high=6.0,
        notes="Effective 2-mana counter vs instants/sorceries; Fix 4 reduces CMC to 2.",
    ),
    Card(
        name="Quandrix Charm (GU instant, modal: soft counter / destroy enchant / 5/5)",
        cmc=2, colored_pip_count=2,
        mana_cost="{G}{U}",
        type_line="Instant",
        modal_flex=1.0,  # choose one
        oracle_text="choose one —\ncounter target spell unless its controller pays {2}.\ndestroy target enchantment.\ntarget creature has base power and toughness 5/5 until end of turn.",
        anchor_low=6.0, anchor_high=6.0,
        notes="2-mana modal — soft counter / enchantment removal / 5/5 buff. Utility early; loses value late.",
    ),

    # --- Artifacts (2) ---
    Card(
        name="Cauldron of Essence (1BG artifact, death drain + reanimate-via-sac)",
        cmc=3, colored_pip_count=2,
        mana_cost="{1}{B}{G}",
        type_line="Artifact",
        oracle_text=(
            "whenever a creature you control dies, each opponent loses 1 life and you gain 1 life.\n"
            "{1}{b}{g}, {t}, sacrifice a creature: return target creature card from your graveyard "
            "to the battlefield. activate only as a sorcery."
        ),
        anchor_low=7.0, anchor_high=7.5,
        notes="Witherbloom engine: death trigger + reanimate-via-sac = kill/trigger/return loops. Rules layer misses full value.",
    ),
    Card(
        name="Resonating Lute (2UR artifact, lands tap for 2 spell-only mana + draw at 7)",
        cmc=4, colored_pip_count=2,
        mana_cost="{2}{U}{R}",
        type_line="Artifact",
        oracle_text=(
            "lands you control have \"{t}: add two mana of any one color. spend this mana only to cast "
            "instant and sorcery spells.\"\n"
            "{t}: draw a card. activate only if you have seven or more cards in your hand."
        ),
        anchor_low=7.0, anchor_high=7.5,
        notes="Doubles mana for instants/sorceries — excellent in Prismari Opus / spellslinger. Rules layer underscore expected.",
    ),

    # --- Drawback: additional cost (2) ---
    Card(
        name="Seize the Spoils (2R sorcery, additional cost discard, draw 2 + treasure)",
        cmc=3, colored_pip_count=1,
        mana_cost="{2}{R}",
        type_line="Sorcery",
        oracle_text="as an additional cost to cast this spell, discard a card.\ndraw two cards and create a treasure token.",
        ca_potential=2.8,  # draw 2 = 2 * 1.4
        anchor_low=3.0, anchor_high=3.5,
        notes="Expected big miss HIGH: spell_rate + ca_potential overrates discard-for-draw-2. Rules layer ignores discard cost here (cmc bump only in loader). Identifies additional-cost calibration gap.",
    ),
    Card(
        name="Fix What's Broken (2WB sorcery, addl cost pay X life, reanimate CMC-X creatures)",
        cmc=4, colored_pip_count=2,
        mana_cost="{2}{W}{B}",
        type_line="Sorcery",
        oracle_text="as an additional cost to cast this spell, pay x life.\nreturn each artifact and creature card with mana value x from your graveyard to the battlefield.",
        ca_potential=2.0,  # mass reanimation potential
        anchor_low=6.5, anchor_high=7.0,
        notes="Mass reanimation gated on life payment. Late-game game-ender with stocked graveyard.",
    ),

    # --- Drawback: ongoing / Type 1 Infusion-style (1) ---
    Card(
        name="Muse Seeker (1U, 1/2 Opus discard-unless-5+-mana)",
        cmc=2, colored_pip_count=1,
        is_creature=True, power=1, toughness=2,
        mana_cost="{1}{U}",
        type_line="Creature — Elf Wizard",
        oracle_text=(
            "opus — whenever you cast an instant or sorcery spell, draw a card. "
            "then discard a card unless five or more mana was spent to cast that spell."
        ),
        ca_potential=1.4,  # draw on each cast
        anchor_low=3.0, anchor_high=3.5,
        notes="Type 1 pattern: 'discard ... unless'. Penalty = 0.5 (P+T=3 < 4 threshold). Tests is_type1_penalty_infusion on Opus mechanic.",
    ),

    # -----------------------------------------------------------------------
    # Phase 1E anchor (1): Opus mechanic calibration
    # Added 2026-05-07 after Stage 2 v1 calibration revealed Pool 5 (UR Prismari)
    # failure traced to Stage 1 undervaluing Opus cards with solid bodies.
    # Maestro was scoring 5.67 rules-only with confidence 1.00 (LLM never fired).
    # After Phase 1E: opus_bonus(+1.5) lifts rules score to ~7.17; LLM override
    # fires (confidence 0.60 < 0.65 threshold) for further refinement.
    # -----------------------------------------------------------------------
    Card(
        name="Molten-Core Maestro (1R, 2/2 menace, Opus growth+mana)",
        cmc=2, colored_pip_count=1,
        is_creature=True, power=2, toughness=2,
        mana_cost="{1}{R}",
        type_line="Creature — Goblin Bard",
        weighted_evasion_score=0.6,  # menace
        oracle_text=(
            "menace\n"
            "opus — whenever you cast an instant or sorcery spell, put a +1/+1 counter "
            "on this creature. if five or more mana was spent to cast that spell, add an "
            "amount of {r} equal to this creature's power."
        ),
        anchor_low=6.5, anchor_high=7.0,
        notes="Phase 1E Opus anchor. Vacuum-conditional band: 6.5-7.0 (archetype lift is Stage 2's job). LLM scores 6.80 — correct for generic sealed context. LLM override must fire (conf=0.60).",
    ),
]


_COL_WIDTH = 125


def main():
    print("=" * _COL_WIDTH)
    print("STAGE 1 HELD-OUT VALIDATION".center(_COL_WIDTH))
    print("(Anthony's real-play anchors from 8+ SOS sealed events)".center(_COL_WIDTH))
    print("=" * _COL_WIDTH)
    print(
        f"\n{'Card':<56} {'class':>6} {'evas':>5} {'ca':>4} {'def':>5} "
        f"{'Rules':>6} {'Final':>6} {'Anchor':>9} {'Diff':>6} {'Band':>5} "
        f"{'Conf':>5} {'LLM':>4} {'LLM-C':>6}"
    )
    print("-" * _COL_WIDTH)

    results = []
    for c in ANCHORS:
        r = score_card(c)
        results.append(r)
        anchor_str = f"{r['anchor_low']:.1f}-{r['anchor_high']:.1f}"
        band = "OK" if r["in_band"] else "MISS"
        # Show YES on override, FAIL if rules flagged low-confidence but LLM fell back
        if r.get("llm_used"):
            llm_flag = "YES"
        elif r.get("low_confidence"):
            llm_flag = "FAIL"
        else:
            llm_flag = ""
        llm_conf_str = (
            f"{r['llm_confidence']:.2f}" if r.get("llm_confidence") is not None else "    -"
        )
        print(
            f"{r['name'][:56]:<56} "
            f"{r['class_rate']:>6.2f} "
            f"{r['evasion']:>5.2f} "
            f"{r['ca']:>4.2f} "
            f"{r['defense']:>5.2f} "
            f"{r['rules_score']:>6.2f} "
            f"{r['base_quality']:>6.2f} "
            f"{anchor_str:>9} "
            f"{r['diff_mid']:>+6.2f} "
            f"{band:>5} "
            f"{r['confidence']:>5.2f} "
            f"{llm_flag:>4} "
            f"{llm_conf_str:>6}"
        )

    print(f"\n{'=' * _COL_WIDTH}")
    print("DIAGNOSTICS".center(_COL_WIDTH))
    print("=" * _COL_WIDTH)
    diffs = [abs(r["diff_mid"]) for r in results]
    in_band = sum(1 for r in results if r["in_band"])
    within_05 = sum(1 for d in diffs if d <= 0.5)
    within_10 = sum(1 for d in diffs if d <= 1.0)
    llm_triggered = sum(1 for r in results if r.get("llm_used", False))
    print(f"  Mean absolute diff (vs anchor midpoint): {sum(diffs)/len(diffs):.2f}  (Phase 2 target: <0.30)")
    print(f"  Max absolute diff:                       {max(diffs):.2f}")
    print(f"  In anchor band:                          {in_band} / {len(results)}  (target: >=6/9)")
    print(f"  Within +/-0.5 of midpoint:               {within_05} / {len(results)}  (target: >=7/9)")
    print(f"  Within ±1.0 of midpoint:                 {within_10} / {len(results)}")
    print(f"  LLM override triggered:                  {llm_triggered} / {len(results)}  (expected: 4)")

    # Show LLM reasoning for overridden cards - useful for auditing blind spots
    llm_cards = [r for r in results if r.get("llm_used")]
    if llm_cards:
        print(f"\n{'-' * _COL_WIDTH}")
        print("LLM OVERRIDE DETAILS (reasoning from Haiku)")
        print(f"{'-' * _COL_WIDTH}")
        for r in llm_cards:
            print(f"  {r['name'][:80]}")
            print(f"    Rules->Final: {r['rules_score']:.2f} -> {r['base_quality']:.2f}  "
                  f"(anchor {r['anchor_low']:.1f}-{r['anchor_high']:.1f}, "
                  f"diff {r['diff_mid']:+.2f}, LLM-conf {r.get('llm_confidence', '?')})")
            if r.get("llm_reasoning"):
                # Wrap reasoning at 100 chars for readability
                reasoning = r["llm_reasoning"]
                print(f"    Reasoning: {reasoning[:200]}" + ("..." if len(reasoning) > 200 else ""))
            print()

    print(f"\n{'-' * _COL_WIDTH}")
    print("WORST MISSES (bias direction tells us the structural gap)")
    print(f"{'-' * _COL_WIDTH}")
    sorted_by_diff = sorted(results, key=lambda r: -abs(r["diff_mid"]))
    for r in sorted_by_diff[:5]:
        direction = "OVER" if r["diff_mid"] > 0 else "UNDER"
        print(f"  {direction:>4} by {abs(r['diff_mid']):>4.2f}: {r['name'][:75]}")
        print(f"            Notes: {r['notes']}")


if __name__ == "__main__":
    main()
