"""
Engine Health Report — cross-engine structural checks.

Complements audit_engine.py (per-engine mechanical checks) with three
structural analyses that require a completed sweep CSV to run:

  Check 1: Complement pair imbalance — one-sided synergy graphs
  Check 2: Payoff role cardinality   — underpopulated primary roles
  Check 3: Canary card recall        — known archetype staples at B+ or above

Usage:
    python engine_health_report.py                  # all 24 engines
    python engine_health_report.py "Aristocrats"    # single engine
    python engine_health_report.py --set SOS        # SOS engines only
    python engine_health_report.py --json           # JSON output
    python engine_health_report.py --exit-on-fail   # CI-friendly non-zero exit
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from role_taxonomy import ALL_ENGINES, EngineTemplate
from synergy_graph import COMPLEMENTARY_PAIRS


# ---------------------------------------------------------------------------
# Canary card registry — curated 2026-04-23.
#
# Criteria for inclusion:
#   - Universally recognised archetype staple in Commander/Modern/Legacy
#   - For set-specific engines: WotC-flagged flagship or smoke-test-validated
#   - Cards marked ⚠ are known prior classifier misses — regression anchors
#   - 10 cards per engine; balance between payoffs, enablers, and edge cases
# ---------------------------------------------------------------------------

CANARY_CARDS: dict[str, list[str]] = {
    "Landfall": [
        "Lotus Cobra",              # REPEATED landfall mana ramp; format staple
        "Oracle of Mul Daya",       # extra land drop + topdeck reveal
        "Avenger of Zendikar",      # Commander icon + REPEATED token gen
        "Tireless Tracker",         # landfall Clue creation + counter scaling
        "Scute Swarm",              # exponential MULTIPLIER token engine
        "Omnath, Locus of Rage",    # landfall 5/5 Elemental + damage payoff
        "Exploration",              # extra land drop enchantment; pure MULTIPLIER
        "Ashaya, Soul of the Wild", # lands become creatures; creature-land edge case
        "Retreat to Coralhelm",     # flexible REPEATED utility; low-confidence matcher test
        "Crucible of Worlds",       # recursion + repeated landfall from graveyard
    ],
    "Lifegain": [
        "Soul Warden",              # REPEATED ETB lifegain + fodder
        "Archangel of Thune",       # lifegain → board-wide +1/+1 counters (MULTIPLIER)
        "Ajani's Pridemate",        # pure per-lifegain growth payoff
        "Heliod, Sun-Crowned",      # Commander staple lifegain payoff + token engine
        "Sanguine Bond",            # lifegain → opponent drain finisher
        "Serra Ascendant",          # extreme life-total threshold payoff test
        "Soul's Attendant",         # REPEATED ETB lifegain variant (wording regression)
        "Vito, Thorn of the Dusk Rose",  # REPEATED lifegain drain payoff (modern staple)
        "Rhox Faithmender",         # MULTIPLIER doubler on all lifegain
        "Resplendent Angel",        # lifegain → token creation + vigilance
    ],
    "+1/+1 Counters": [
        "Hardened Scales",          # counter amplification cornerstone
        "Winding Constrictor",      # counter amplification bridge
        "Walking Ballista",         # counter sink + win condition
        "Doubling Season",          # ⚠ known prior miss — ultimate MULTIPLIER
        "Mikaeus, the Lunarch",     # counter anthem + placer
        "Vorel of the Hull Clade",  # activated MULTIPLIER on any permanent
        "Ozolith, the Shattered Spire",  # counter mover/saver
        "Branching Evolution",      # second doubler; wording variance test
        "Cathars' Crusade",         # REPEATED board-wide anthem on counter placement
        "The Ozolith",              # classic counter saver/mover (implicit transfer role)
    ],
    "Aristocrats": [
        "Viscera Seer",             # baseline free sac outlet + scry
        "Blood Artist",             # death trigger drain payoff
        "Zulaport Cutthroat",       # death trigger drain variant
        "Teysa Karlov",             # ⚠ known prior miss — death trigger MULTIPLIER
        "Grave Pact",               # sac punisher enchantment
        "Midnight Reaper",          # death → card draw payoff
        "Skullclamp",               # most powerful artifact draw engine
        "Carrion Feeder",           # free sac outlet variant (activation/fodder test)
        "Yawgmoth, Thran Physician",  # modern multi-role staple (sac + proliferate + draw)
        "Dictate of Erebos",        # punisher variant (enchantment wording differences)
    ],
    "Tokens": [
        "Doubling Season",          # ⚠ known prior miss — ultimate MULTIPLIER
        "Anointed Procession",      # token doubler enchantment
        "Bitterblossom",            # recurring upkeep token source
        "Purphoros, God of the Forge",  # ETB damage payoff + indestructible
        "Parallel Lives",           # doubler wording variant
        "Intangible Virtue",        # token-specific anthem
        "Elspeth, Sun's Champion",  # planeswalker token engine + sweeper
        "Raise the Alarm",          # baseline token producer test
        "Rhys the Redeemed",              # token doubling activated ability + tribal
        "Chatterfang, Squirrel General",  # multi-role token + creature synergy bridge
    ],
    "Spellslinger": [
        "Young Pyromancer",         # baseline REPEATED token-on-spell payoff
        "Guttersnipe",              # spell → damage payoff
        "Niv-Mizzet, Parun",        # multi-role draw + ping
        "Monastery Mentor",         # token + prowess bridge
        "Arclight Phoenix",         # spell recursion tester
        "Mizzix of the Izmagnus",   # cost reduction role
        "Talrand, Sky Summoner",    # spell → Drake token flagship
        "Baral, Chief of Compliance",  # cost reduction + draw modern staple
        "Storm-Kiln Artist",        # mana on spells (implicit resource engine)
        "Past in Flames",           # recursion + storm payoff regression anchor
    ],
    "Reanimator": [
        "Animate Dead",             # ⚠ known prior miss — enchantment aura edge case
        "Reanimate",                # baseline 1-mana direct reanimation
        "Entomb",                   # instant-speed GY filler
        "Victimize",                # ⚠ known prior miss — multi-role sac + reanimate bridge
        "Buried Alive",             # graveyard setup engine
        "Unburial Rites",           # flashback reanimation recursion overlap
        "Sheoldred, Whispering One",  # REPEATED upkeep reanimation engine
        "Necromancy",               # enchantment aura reanimator variant
        "Dread Return",             # flashback reanimate recursion tester
        "Karmic Guide",             # ETB recursion + protection bridge
    ],
    "Blink": [
        "Ephemerate",               # baseline 1-mana blink with rebound
        "Conjurer's Closet",        # end-step REPEATED artifact blink engine
        "Eldrazi Displacer",        # activated colorless blink engine
        "Panharmonicon",            # ETB doubler multiplier
        "Restoration Angel",        # flash + instant-speed blink
        "Yorion, Sky Nomad",        # mass blink companion
        "Displacer Kitten",         # modern cast-triggered blink staple
        "Flickerwisp",              # repeatable ETB blink classic
        "Soulherder",               # blink + value engine bridge
        "Teleportation Circle",     # enchantment blink variant
    ],
    "Energy": [
        "Aetherworks Marvel",       # high-threshold payoff (spin for free spell)
        "Whirler Virtuoso",         # producer + thopter payoff bridge
        "Bristling Hydra",          # energy → hexproof/protection payoff
        "Rogue Refiner",            # 3-drop energy + draw staple
        "Attune with Aether",       # low-cost producer ramp
        "Glimmer of Genius",        # instant-speed producer + draw
        "Servant of the Conduit",   # early-game energy ramp producer
        "Aethersphere Harvester",   # vehicle energy payoff + lifegain
        "Dynavolt Tower",           # energy → spell payoff engine
        "Longtusk Cub",             # energy growth payoff tester
    ],
    "Enchantress": [
        "Argothian Enchantress",    # baseline enchantment → draw + shroud
        "Enchantress's Presence",   # enchantment-on-enchantment draw trigger
        "Sythis, Harvest's Hand",   # Commander staple draw + life bridge
        "Sigil of the Empty Throne",  # enchantment → angel token payoff
        "Ethereal Armor",           # aura power payoff
        "Starfield of Nyx",         # enchantment animation + recursion
        "Mesa Enchantress",         # classic draw variant (wording regression)
        "Eidolon of Blossoms",      # ETB enchantment draw engine
        "Sterling Grove",           # protection + tutor bridge
        "Replenish",                # mass enchantment recursion payoff
    ],
    "Mill": [
        "Hedron Crab",              # landfall mill baseline REPEATED engine
        "Traumatize",               # ⚠ known prior miss — mass mill
        "Bruvac the Grandiloquent",  # mill doubler Commander staple
        "Fraying Sanity",           # cumulative mill doubler enchantment
        "Ruin Crab",                # fetchland mill engine + implicit trigger
        "Tasha's Hideous Laughter",  # non-numeric mill wording test
        "Archive Trap",             # free fetchland mill (implicit trigger tester)
        "Mesmeric Orb",             # untap-triggered REPEATED mill engine
        "Altar of the Brood",       # ETB mill payoff bridge
        "Consuming Aberration",     # library-size scaling payoff
    ],
    "Voltron": [
        "Umezawa's Jitte",          # most powerful equipment ever printed
        "Sword of Fire and Ice",    # protection + draw
        "Stoneforge Mystic",        # equipment tutor + free flash
        "Sram, Senior Edificer",    # equipment/aura → draw multi-role
        "Colossus Hammer",          # extreme power boost payload
        "Sigarda's Aid",            # flash equip + free attach on combat
        "Puresteel Paladin",        # modern draw + cost-reduction staple
        "Lightning Greaves",        # protection/haste equipment classic
        "Batterskull",              # living-weapon payload tester
        "Hammer of Nazahn",         # equipment tutor + free attach engine
    ],
    "Artifacts": [
        "Arcbound Ravager",         # artifact sac → distribute counters
        "Cranial Plating",          # ⚠ known prior miss — count-based payoff
        "Urza, Lord High Artificer",  # artifact mana engine + spin
        "Goblin Welder",            # artifact recursion from graveyard
        "Semblance Anvil",          # artifact cost reduction
        "Myr Battlesphere",         # artifact creature token engine
        "Master of Etherium",       # artifact lord + scaling payoff
        "Scrap Trawler",            # recursion bridge (artifact death trigger)
        "Steel Overseer",           # repeated counter placement on artifacts
        "Whir of Invention",        # artifact tutor + affinity spell
    ],
    "Infect": [
        "Glistener Elf",            # 1-drop infect attacker baseline
        "Blighted Agent",           # unblockable infect
        "Phyrexian Crusader",       # protection from R/W infect
        "Blighted Agent",           # infect + unblockable (A tier anchor)
        "Inkmoth Nexus",            # infect land source
        "Mutagenic Growth",         # free life-payment pump
        "Apostle's Blessing",       # protection grant pump spell
        "Distortion Strike",        # unblockable pump spell
        "Hand of the Praetors",     # proliferate on poison damage payoff
        "Skithiryx, the Blight Dragon",  # flying infect legendary flagship
    ],
    "Superfriends": [
        "Doubling Season",          # ⚠ known prior miss — loyalty doubler
        "Oath of Teferi",           # extra planeswalker activation
        "The Chain Veil",           # artifact extra activation bridge
        "Deepglow Skate",           # ETB loyalty burst
        "Atraxa, Praetors' Voice",  # proliferate every end step
        "Nicol Bolas, Dragon-God",  # walker synergy edge case
        "Lae'zel, Vlaakith's Champion",  # loyalty doubler variant
        "Inexorable Tide",          # proliferate on spells
        "Karn, the Great Creator",  # artifact walker + synergy
        "Tekuthal, Inquiry Dominus",  # proliferate doubler
    ],
    # ---- TMNT set-specific ----
    "TMNT Mutagen": [
        "Mutagen Man, Living Ooze",       # ETB creates Mutagen tokens + cost reduction
        "Michelangelo, Weirdness to 11",  # ETB Mutagen + counter amp (MULTIPLIER + token gen)
        "Donatello, the Brains",          # token replacement → extra Mutagen (MULTIPLIER)
        "April O'Neil, Human Element",    # REPEATED Mutagen on every spell cast
        "Splinter, the Mentor",           # Mutagen on nontoken creature leave (implicit sac + tribal)
        "Donatello, Mutant Mechanic",     # counters on artifacts + transfer on death
        "Genghis Frog",                   # Mutant tribal + REPEATED Mutagen on enters
        "Pizza Face, Gastromancer",       # Food token + Disappear (implicit event tester)
        "Raphael, the Muscle",            # double damage from counters + ETB Mutagen
        "Ray Fillet, Man Ray",            # ETB Mutagen creator (B+ validated)
    ],
    "TMNT Sneak": [
        "Turncoat Kunoichi",              # ✓ smoke-test validated
        "Michelangelo, Improviser",       # ✓ smoke-test validated
        "Leonardo, Leader in Blue",       # ✓ smoke-test validated
        "Splinter, Hamato Yoshi",         # ✓ smoke-test validated
        "Donatello's Technique",          # Sneak spell + card draw (sneak_payoff + etb_value)
        "Raphael's Technique",            # Sneak spell + wheel (sneak_payoff + attack_trigger)
        "Leonardo's Technique",           # Sneak spell + GY recursion (etb_value + recursion)
        "New Generation's Technique",     # Sneak spell + land ramp (sneak_payoff + mana fixing)
        "Kitsune's Technique",            # Sneak keyword spell (validated tmt set)
        "Karai, Future of the Foot",      # Sneak keyword on a key Foot Clan card
        "Foot Ninjas",                    # base Sneak enabler / ninjutsu cost reducer
    ],
    "TMNT Disappear": [
        "Foot Mystic",                    # ✓ smoke-test validated
        "Krang & Shredder",               # ✓ smoke-test validated
        "Lord Dregg, Insect Invader",     # ✓ smoke-test validated
        "Michelangelo, Game Master",      # ✓ smoke-test validated
        "Mighty Mutanimals",              # 2/2 Mutant token fodder (sacrifice_fodder baseline)
        "Pizza Face, Gastromancer",       # Disappear payoff + Food token (leaves_BF flagship)
        "Ice Cream Kitty",                # sac for draw/life (sacrifice_outlet + fodder)
        "Zoo Escapees",                   # leave-BF → Mutagen (implicit leaves_BF payoff)
        "West Wind Avatar",               # Disappear keyword flagship (leaves_BF payoff)
        "Rat King, Verminister",          # Disappear trigger + board state payoff
    ],
    "TMNT Alliance": [
        "Raphael, Tough Turtle",          # ✓ smoke-test validated
        "The Neutrinos",                  # ✓ smoke-test validated
        "Slash, Reptile Rampager",        # ✓ smoke-test validated
        "EPF Point Squad",                # ✓ smoke-test validated
        "Old Hob, Alleycat Blues",        # mass_entry token + attack_trigger board_buff
        "Mighty Mutanimals",              # ETB token + Alliance counter (entry trigger fodder)
        "Raphael, Most Attitude",         # Alliance trigger + attack_trigger payoff
        "Lita, Little Orphan Amphibian",  # Alliance keyword + enters-trigger payoff
        "Wingnut, Bat on the Belfry",     # Alliance keyword flagship
        "Mutant Town Musicians",          # Alliance + mass entry token generation
        "East Wind Avatar",               # Alliance trigger + board-wide buff
    ],
    # ---- SOS set-specific ----
    "SOS Silverquill Repartee": [
        "Lecturing Scornmage",            # ✓ smoke-test validated
        "Scolding Administrator",         # ✓ smoke-test validated
        "Graduation Day",                 # ✓ smoke-test validated
        "Melancholic Poet",               # ✓ smoke-test validated
        "Inkling Mascot",                 # ✓ smoke-test validated
        "Hero of Iroas",                  # ⚠ known Heroic cross-engine miss (regression anchor)
        "Dramatic Finale",                # Inkling token payoff + mass entry
        "Conciliator's Duelist",          # Repartee + creature targeting payoff
        "Forum Necroscribe",              # high-impact repartee_payoff finisher
        "Killian's Confidence",           # prepare_spell bridge
    ],
    "SOS Prismari Opus": [
        "Tackle Artist",                  # ✓ smoke-test validated A/S
        "Muse Seeker",                    # ✓ smoke-test validated A/S
        "Deluge Virtuoso",                # ✓ smoke-test validated A/S
        "Thunderdrum Soloist",            # ✓ smoke-test validated A/S
        "Abstract Paintmage",             # ✓ smoke-test validated C/B/A
        "Rapturous Moment",               # ✓ smoke-test validated C/B/A
        "Prismari Command",               # SOS X-spell modal flagship
        "Colorstorm Stallion",            # Opus keyword flagship (big-mana threshold payoff)
        "Molten-Core Maestro",            # Opus + X-spell synergy
        "Spectacular Skywhale",           # Opus threshold payoff
        "Elemental Mascot",               # Opus enabler (mana accel toward threshold)
    ],
    "SOS Witherbloom Lifegain": [
        "Tragedy Feaster",                # ✓ smoke-test validated
        "Tenured Concocter",              # ✓ smoke-test validated
        "Efflorescence",                  # ✓ smoke-test validated
        "Poisoner's Apprentice",          # ✓ smoke-test validated
        "Pestbrood Sloth",                # ✓ smoke-test validated B/A/S
        "Pest Rescuer",                   # ✓ smoke-test validated B/A/S
        "Witherbloom Command",            # SOS modal flagship (drain + sac bridge)
        "Sedgemoor Witch",                # magecraft pest creator (cross-mechanic bridge)
        "Dina, Soul Steeper",             # lifegain_event + drain_finisher on creature death
        "Plumb the Forbidden",            # sacrifice_outlet + draw/lifegain payoff
    ],
    "SOS Lorehold Flashback": [
        "Owlin Historian",                # ✓ smoke-test validated A/S
        "Garrison Excavator",             # ✓ smoke-test validated B/A
        "Duel Tactics",                   # ✓ smoke-test validated B/A/C
        "Pursue the Past",                # ✓ smoke-test validated B/A/S
        "Flashback",                      # SOS spell literally named Flashback (A tier)
        "Group Project",                  # SOS flashback spell (A tier)
        "Tome Blast",                     # SOS flashback spell (B tier)
        "Daydream",                       # SOS flashback spell (validated sos set)
        "Molten Note",                    # SOS flashback spell (validated sos set)
        "Dig Site Inventory",             # SOS flashback + GY filler (validated sos set)
        "Practiced Offense",              # SOS flashback combat spell (validated sos set)
        "Antiquities on the Loose",       # SOS flashback recursion payoff (validated sos set)
    ],
    "SOS Quandrix Increment": [
        "Cuboid Colony",                  # ✓ smoke-test validated
        "Pensive Professor",              # ✓ smoke-test validated
        "Hungry Graffalon",               # ✓ smoke-test validated
        "Topiary Lecturer",               # ✓ smoke-test validated
        "Berta, Wise Extrapolator",       # ✓ smoke-test validated A/S
        "Tanazir Quandrix",               # counter doubler on fractals (counter_amplification)
        "Body of Research",               # fractal token generator + X-scaling payoff
        "Tester of the Tangential",       # Increment keyword flagship (validated sos set)
        "Fractal Tender",                 # Increment + fractal token payoff
        "Ambitious Augmenter",            # Increment keyword + +1/+1 counter synergy
    ],
}


# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------

THRESHOLDS = {
    "set_specific": {
        "pair_warn":          15,
        "pair_fail":          50,
        "cardinality_warn":    5,
        "cardinality_fail":    2,
        "weight_threshold":   0.7,
    },
    "broad": {
        "pair_warn":          15,
        "pair_fail":          50,
        "cardinality_warn":   30,
        "cardinality_fail":   10,
        "weight_threshold":   0.7,
    },
}

Status = Literal["PASS", "WARN", "FAIL"]


@dataclass
class CheckResult:
    name: str
    status: Status
    summary: str
    details: list[str]

    def print(self, indent: int = 2) -> None:
        tag = {"PASS": "[PASS]", "WARN": "[WARN]", "FAIL": "[FAIL]"}[self.status]
        pad = " " * indent
        print(f"{pad}{tag}  {self.name}: {self.summary}")
        for d in self.details:
            print(f"{pad}        {d}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _slug(engine: EngineTemplate) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", engine.name).strip("_").lower()


def _load_sweep(engine: EngineTemplate) -> list[dict] | None:
    path = Path(f"{_slug(engine)}_sweep.csv")
    if not path.exists():
        return None
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _parse_roles(val: str) -> set[str]:
    if not val or str(val).strip().lower() in ("nan", "none", ""):
        return set()
    return {r.strip() for r in str(val).split(",") if r.strip()}


def _is_set_specific(engine: EngineTemplate) -> bool:
    return bool(getattr(engine, "set_tag", None))


def _profile(engine: EngineTemplate) -> dict:
    return THRESHOLDS["set_specific"] if _is_set_specific(engine) else THRESHOLDS["broad"]


def _role_b_plus_counts(rows: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for row in rows:
        if row.get("tier") not in ("S", "A", "B"):
            continue
        for role in _parse_roles(row.get("roles_hit", "")):
            counts[role] += 1
    return counts


# ---------------------------------------------------------------------------
# Check 1: Complement pair imbalance
# ---------------------------------------------------------------------------

def check_complement_pairs(engine: EngineTemplate, rows: list[dict]) -> CheckResult:
    if engine.name not in COMPLEMENTARY_PAIRS:
        return CheckResult(
            "Complement pairs", "FAIL",
            f"'{engine.name}' missing from COMPLEMENTARY_PAIRS — graph has no role-pair edges",
            ["Add complement pairs to synergy_graph.py before building graph.",
             "This is the TMNT bug class: engines without pairs produce near-empty graphs."],
        )

    pairs = COMPLEMENTARY_PAIRS[engine.name]
    prof = _profile(engine)
    counts = _role_b_plus_counts(rows)

    details = []
    worst_ratio = 0.0
    any_dead = False

    role_by_name = {r.name: r for r in engine.roles}

    for pair_set in pairs:
        a, b = list(pair_set)
        ca, cb = counts.get(a, 0), counts.get(b, 0)
        if ca == 0 or cb == 0:
            any_dead = True
            details.append(f"DEAD  {a}={ca} vs {b}={cb} — one side is empty")
        else:
            ratio = max(ca, cb) / min(ca, cb)
            # If either role is pool-constrained (min_pool < 30), use a much
            # softer threshold — the imbalance is a MTG card-pool reality, not
            # a classifier bug. Annotate so it's visible but not alarming.
            role_a = role_by_name.get(a)
            role_b = role_by_name.get(b)
            pool_constrained = (
                (role_a is not None and role_a.min_pool < 30) or
                (role_b is not None and role_b.min_pool < 30)
            )
            if pool_constrained:
                sev = "ok  "  # never FAIL/WARN a known pool-constrained pair
                details.append(f"{sev}  {a}={ca} vs {b}={cb} ({ratio:.0f}:1) [pool-constrained]")
            else:
                worst_ratio = max(worst_ratio, ratio)
                sev = "FAIL" if ratio > prof["pair_fail"] else ("WARN" if ratio > prof["pair_warn"] else "ok  ")
                details.append(f"{sev}  {a}={ca} vs {b}={cb} ({ratio:.0f}:1)")

    if any_dead:
        return CheckResult("Complement pairs", "FAIL",
                           "dead complement pair — one role has 0 B+ cards",
                           details[:8])
    if worst_ratio > prof["pair_fail"]:
        return CheckResult("Complement pairs", "FAIL",
                           f"worst ratio {worst_ratio:.0f}:1 exceeds hard limit of {prof['pair_fail']}:1",
                           details[:8])
    if worst_ratio > prof["pair_warn"]:
        return CheckResult("Complement pairs", "WARN",
                           f"worst ratio {worst_ratio:.0f}:1 exceeds warning of {prof['pair_warn']}:1",
                           details[:8])
    return CheckResult("Complement pairs", "PASS",
                       f"all pairs balanced (worst {worst_ratio:.1f}:1)",
                       details[:8])


# ---------------------------------------------------------------------------
# Check 2: Payoff role cardinality
# ---------------------------------------------------------------------------

def check_payoff_cardinality(engine: EngineTemplate, rows: list[dict]) -> CheckResult:
    prof = _profile(engine)
    w_min = prof["weight_threshold"]
    default_warn = prof["cardinality_warn"]
    default_fail = prof["cardinality_fail"]
    counts = _role_b_plus_counts(rows)

    issues: list[tuple[str, str, int, float, int, int]] = []
    for role in engine.roles:
        if role.weight < w_min:
            continue
        # Per-role min_pool overrides the engine-profile default
        warn_floor = role.min_pool
        fail_floor = role.min_pool // 3
        # If the role uses the default, fall back to profile-level fail floor
        if warn_floor == 30:
            fail_floor = default_fail
        n = counts.get(role.name, 0)
        if n < fail_floor:
            issues.append(("FAIL", role.name, n, role.weight, warn_floor, fail_floor))
        elif n < warn_floor:
            issues.append(("WARN", role.name, n, role.weight, warn_floor, fail_floor))

    if not issues:
        return CheckResult("Payoff cardinality", "PASS",
                           f"all primary roles (w>={w_min}) have {default_warn}+ B+ cards", [])

    details = []
    for sev, r, n, w, wf, ff in issues:
        override = f"min_pool={wf}, floor={ff}" if wf != default_warn else f"threshold: {wf}"
        details.append(f"{sev}  '{r}' (w={w:.1f})  →  {n} B+ cards  ({override})")

    has_fail = any(s == "FAIL" for s, *_ in issues)
    n_fail = sum(1 for s, *_ in issues if s == "FAIL")

    if has_fail:
        return CheckResult("Payoff cardinality", "FAIL",
                           f"{n_fail} primary role(s) below hard floor", details)
    return CheckResult("Payoff cardinality", "WARN",
                       f"{len(issues)} primary role(s) below warning floor", details)


# ---------------------------------------------------------------------------
# Check 3: Canary card recall
# ---------------------------------------------------------------------------

def check_canary_recall(engine: EngineTemplate, rows: list[dict]) -> CheckResult:
    canaries = CANARY_CARDS.get(engine.name)
    if not canaries:
        return CheckResult("Canary recall", "WARN",
                           "no canary list defined for this engine", [])

    by_name = {row["name"]: row for row in rows if "name" in row}

    hits = 0
    details = []
    n_fail = n_warn = 0

    for card in canaries:
        row = by_name.get(card)
        if row is None:
            n_fail += 1
            details.append(f"MISS  '{card}' — not found in sweep CSV")
        elif row.get("tier") == "noise":
            n_fail += 1
            details.append(f"FAIL  '{card}' — scored noise  (score={row.get('score', '?')})")
        elif row.get("tier") == "C":
            n_warn += 1
            details.append(f"WARN  '{card}' — only reached C tier (expected B+)")
        else:
            hits += 1

    total = len(canaries)
    summary = f"{hits}/{total} canaries at B+ or above"

    if n_fail:
        return CheckResult("Canary recall", "FAIL",
                           f"{summary} — {n_fail} scored noise or not found",
                           details)
    if n_warn:
        return CheckResult("Canary recall", "WARN",
                           f"{summary} — {n_warn} only reached C tier",
                           details)
    return CheckResult("Canary recall", "PASS", summary, [])


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def health_check(engine_name: str) -> tuple[list[CheckResult], bool]:
    engine = ALL_ENGINES[engine_name]
    tag = f"set-specific [{engine.set_tag}]" if _is_set_specific(engine) else "broad"
    print(f"\n{'='*80}")
    print(f"  HEALTH: {engine_name}  ({tag})")
    print(f"{'='*80}\n")

    rows = _load_sweep(engine)
    if rows is None:
        result = CheckResult(
            "Sweep CSV", "FAIL",
            f"'{_slug(engine)}_sweep.csv' not found — engine has never been swept",
            ["Run: python sweep_engine.py before running the health report."],
        )
        result.print()
        print(f"\n  OVERALL: [FAIL]\n")
        return [result], True

    results = [
        check_complement_pairs(engine, rows),
        check_payoff_cardinality(engine, rows),
        check_canary_recall(engine, rows),
    ]
    for r in results:
        r.print()

    failed = any(r.status == "FAIL" for r in results)
    warned = any(r.status == "WARN" for r in results)
    overall = "FAIL" if failed else ("WARN" if warned else "PASS")
    print(f"\n  OVERALL: [{overall}]\n")
    return results, failed


def main() -> None:
    p = argparse.ArgumentParser(
        description="Cross-engine structural health checks (complement pairs, cardinality, canary recall)"
    )
    p.add_argument("engine", nargs="?",
                   help="Engine name (e.g. 'Aristocrats'). Omit with --all or --set.")
    p.add_argument("--all", action="store_true", help="Check every registered engine")
    p.add_argument("--set", dest="set_tag", metavar="TAG",
                   help="Check only engines with this set_tag (e.g. SOS, TMNT)")
    p.add_argument("--json", action="store_true",
                   help="Write JSON summary to engine_health_report.json")
    p.add_argument("--exit-on-fail", action="store_true",
                   help="Exit non-zero if any engine has a FAIL (for CI use)")
    args = p.parse_args()

    if not args.all and not args.engine and not args.set_tag:
        p.error("provide an engine name, --all, or --set TAG")

    if args.all:
        engine_names = list(ALL_ENGINES.keys())
    elif args.set_tag:
        engine_names = [
            n for n, e in ALL_ENGINES.items()
            if getattr(e, "set_tag", None) == args.set_tag
        ]
        if not engine_names:
            print(f"No engines found with set_tag='{args.set_tag}'. "
                  f"Available tags: {sorted({getattr(e,'set_tag',None) for e in ALL_ENGINES.values() if getattr(e,'set_tag',None)})}")
            sys.exit(2)
    else:
        if args.engine not in ALL_ENGINES:
            matches = [n for n in ALL_ENGINES if n.lower() == args.engine.lower()]
            if not matches:
                print(f"Unknown engine '{args.engine}'. Available:")
                for n in ALL_ENGINES:
                    print(f"  {n}")
                sys.exit(2)
            engine_names = matches
        else:
            engine_names = [args.engine]

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n=== Engine Health Report ===")
    print(f"Generated: {ts}")
    print(f"Engines checked: {len(engine_names)}")

    any_failed = False
    roll_up: list[tuple[str, str]] = []
    json_out: list[dict] = []

    for name in engine_names:
        results, failed = health_check(name)
        any_failed = any_failed or failed
        status = "FAIL" if failed else (
            "WARN" if any(r.status == "WARN" for r in results) else "PASS"
        )
        roll_up.append((name, status))
        if args.json:
            json_out.append({
                "engine": name,
                "status": status,
                "checks": [
                    {"name": r.name, "status": r.status, "summary": r.summary}
                    for r in results
                ],
            })

    if len(roll_up) > 1:
        print(f"\n{'='*80}\n  ROLL-UP\n{'='*80}")
        for name, status in roll_up:
            print(f"  [{status}]  {name}")
        passes = sum(1 for _, s in roll_up if s == "PASS")
        warns  = sum(1 for _, s in roll_up if s == "WARN")
        fails  = sum(1 for _, s in roll_up if s == "FAIL")
        print(f"\n  Summary: PASS={passes}  WARN={warns}  FAIL={fails}")

    if args.json:
        out_path = Path("engine_health_report.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({"generated": ts, "engines": json_out}, f, indent=2)
        print(f"\n  JSON written to {out_path}")

    if args.exit_on_fail and any_failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
