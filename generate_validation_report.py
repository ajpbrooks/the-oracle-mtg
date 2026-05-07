"""
Generate a human-readable validation report for all engine sweeps.

Outputs engine_validation_report.txt with:
  - Top 30 highest-scoring cards per engine (eyeball check)
  - Role hit breakdown (which roles are firing / never firing)
  - Score histogram per engine (distribution shape)
  - Known-staple spot checks (does X show up where expected?)

No dependencies beyond pandas. Read the file and compare against MTG intuition:
if a deck-defining staple is missing from top 30, that's a regex gap worth fixing
before spending LLM money on the hybrid pass.
"""

from __future__ import annotations
import pandas as pd
from pathlib import Path

# (engine_name, sweep_csv, thresholds)
ENGINES = [
    ("Mutagen",       "mutagen_sweep.csv",       (4.0, 2.5, 1.2, 0.3)),
    ("Aristocrats",   "aristocrats_sweep.csv",   (4.0, 2.5, 1.2, 0.3)),
    ("Spellslinger",  "spellslinger_sweep.csv",  (4.0, 2.5, 1.2, 0.3)),
    ("Reanimator",    "reanimator_sweep.csv",    (3.5, 2.5, 1.2, 0.3)),
    ("Counters",      "1_1_counters_sweep.csv",  (4.0, 2.5, 1.2, 0.3)),
    ("Tokens",        "tokens_sweep.csv",        (4.5, 2.8, 1.0, 0.3)),
    ("Blink",         "blink_sweep.csv",         (3.5, 2.5, 1.2, 0.3)),
    ("Landfall",      "landfall_sweep.csv",      (4.0, 2.5, 1.2, 0.3)),
    ("Lifegain",      "lifegain_sweep.csv",      (4.0, 2.5, 1.2, 0.3)),
    ("Energy",        "energy_sweep.csv",        (4.2, 2.5, 1.2, 0.3)),
    ("Enchantress",   "enchantress_sweep.csv",   (5.0, 2.0, 1.2, 0.3)),
    ("Mill",          "mill_sweep.csv",          (4.0, 2.5, 1.2, 0.3)),
    ("Voltron",       "voltron_sweep.csv",       (4.0, 2.5, 1.2, 0.3)),
    ("Artifacts",     "artifacts_sweep.csv",     (4.0, 2.5, 1.2, 0.3)),
    ("Infect",        "infect_sweep.csv",        (4.0, 2.5, 1.2, 0.3)),
    ("Superfriends",  "superfriends_sweep.csv",  (4.0, 2.5, 1.2, 0.3)),
]

# Known staples per engine — cards that MUST show up somewhere reasonable.
# If any of these land in "noise" or "C", the regex has a gap.
STAPLES = {
    "Aristocrats":  ["Blood Artist", "Zulaport Cutthroat", "Cruel Celebrant",
                     "Teysa Karlov", "Viscera Seer", "Grave Pact"],
    "Spellslinger": ["Young Pyromancer", "Guttersnipe", "Storm-Kiln Artist",
                     "Thermo-Alchemist", "Murmuring Mystic"],
    "Reanimator":   ["Reanimate", "Animate Dead", "Exhume", "Sheoldred, Whispering One",
                     "Victimize", "Chainer, Dementia Master"],
    "Counters":     ["Hardened Scales", "Doubling Season", "Ozolith, the Shattered Spire",
                     "Branching Evolution", "Luminarch Aspirant"],
    "Tokens":       ["Anointed Procession", "Doubling Season", "Parallel Lives",
                     "Intangible Virtue", "Mondrak, Glory Dominus"],
    "Blink":        ["Restoration Angel", "Felidar Guardian", "Soulherder",
                     "Yarok, the Desecrated", "Ephemerate"],
    "Landfall":     ["Lotus Cobra", "Scute Swarm", "Oracle of Mul Daya",
                     "Azusa, Lost but Seeking", "Felidar Retreat"],
    "Lifegain":     ["Ajani's Pridemate", "Heliod, Sun-Crowned", "Soul Warden",
                     "Righteous Valkyrie", "Karlov of the Ghost Council"],
    "Energy":       ["Whirler Virtuoso", "Longtusk Cub", "Aetherworks Marvel",
                     "Bristling Hydra", "Aether Hub"],
    "Enchantress":  ["Argothian Enchantress", "Setessan Champion", "Sythis, Harvest's Hand",
                     "Kor Spiritdancer", "Ethereal Armor", "Sphere of Safety"],
    "Mill":         ["Hedron Crab", "Bruvac the Grandiloquent", "Consuming Aberration",
                     "Glimpse the Unthinkable", "Traumatize"],
    "Voltron":      ["Sram, Senior Edificer", "Puresteel Paladin", "Rancor",
                     "All That Glitters", "Cranial Plating"],
    "Artifacts":    ["Cranial Plating", "Krark-Clan Ironworks", "Scrap Trawler",
                     "Thought Monitor", "Urza, Lord High Artificer"],
    "Infect":       ["Glistener Elf", "Blighted Agent", "Inkmoth Nexus",
                     "Skithiryx, the Blight Dragon", "Inexorable Tide"],
    "Superfriends": ["The Chain Veil", "Oath of Teferi", "Doubling Season",
                     "Carth the Lion", "Inexorable Tide"],
}


def apply_tiers(df: pd.DataFrame, s: float, a: float, b: float, c: float) -> pd.Series:
    def tier(x: float) -> str:
        if x >= s: return "S"
        if x >= a: return "A"
        if x >= b: return "B"
        if x >= c: return "C"
        return "noise"
    return df["score"].apply(tier)


def report_engine(name: str, csv: str, thresholds: tuple, out: list[str]) -> None:
    path = Path(csv)
    if not path.exists():
        out.append(f"\n{'='*80}\n{name}: NO SWEEP CSV ({csv})\n{'='*80}\n")
        return

    df = pd.read_csv(csv)
    s, a, b, c = thresholds
    df["tier_calc"] = apply_tiers(df, s, a, b, c)
    scored = df[df["tier_calc"] != "noise"].sort_values("score", ascending=False)

    out.append(f"\n{'='*80}")
    out.append(f"  {name}  (thresholds: S>={s}, A>={a}, B>={b}, C>={c})")
    out.append(f"{'='*80}")

    # Distribution
    dist = df["tier_calc"].value_counts().reindex(["S","A","B","C","noise"], fill_value=0)
    out.append(f"\nTier distribution:")
    out.append(f"  S={dist['S']}  A={dist['A']}  B={dist['B']}  C={dist['C']}  noise={dist['noise']}")

    # Score histogram
    out.append(f"\nScore histogram (scored cards only):")
    for lo in range(0, 11):
        cnt = len(scored[(scored["score"] >= lo) & (scored["score"] < lo + 1)])
        bar = "#" * min(cnt // 2, 50) if cnt > 0 else ""
        if cnt > 0:
            out.append(f"  [{lo:>2}-{lo+1:>2}): {cnt:>5}  {bar}")

    # Role hits
    role_counts: dict[str, int] = {}
    for roles_str in scored["roles_hit"].dropna():
        for r in str(roles_str).split(","):
            r = r.strip()
            if r:
                role_counts[r] = role_counts.get(r, 0) + 1
    out.append(f"\nPrimary role hits (on scored cards):")
    for r, cnt in sorted(role_counts.items(), key=lambda x: -x[1]):
        out.append(f"  {r:<30} {cnt:>5}")

    # Top 30
    out.append(f"\nTop 30 highest-scoring cards:")
    out.append(f"  {'Tier':<5} {'Score':>6}  {'Name':<42}  {'Roles'}")
    out.append(f"  {'-'*5} {'-'*6}  {'-'*42}  {'-'*40}")
    for _, row in scored.head(30).iterrows():
        nm = str(row["name"])[:42]
        roles = str(row.get("roles_hit", ""))[:40]
        out.append(f"  {row['tier_calc']:<5} {row['score']:>6.2f}  {nm:<42}  {roles}")

    # Known-staple spot check
    staples = STAPLES.get(name, [])
    if staples:
        out.append(f"\nKnown-staple spot check:")
        df_by_name = df.set_index("name")
        for staple in staples:
            matches = df[df["name"].str.contains(staple, case=False, na=False, regex=False)]
            if matches.empty:
                # Try DFC partial match
                matches = df[df["name"].str.startswith(staple, na=False)]
            if matches.empty:
                out.append(f"  [MISS]   {staple}: not found in sweep CSV")
            else:
                best = matches.sort_values("score", ascending=False).iloc[0]
                tag = "[OK]   " if best["tier_calc"] in ("S","A","B") else (
                      "[LOW]  " if best["tier_calc"] == "C" else "[NOISE]")
                out.append(f"  {tag} {staple[:38]:<38} -> {best['tier_calc']:<5} "
                           f"score={best['score']:5.2f}  ({best['name'][:35]})")


def main() -> None:
    out: list[str] = []
    out.append("=" * 80)
    out.append("  ORACLE MTG — Engine Validation Report (regex-only sweeps)")
    out.append("=" * 80)
    out.append(f"\nThis report shows regex-classification results across {len(ENGINES)} engines.")
    out.append("Use it to spot regex gaps BEFORE paying for LLM escalation.")
    out.append("\nWhat to look for:")
    out.append("  - Top 30 should look like a 'who's who' of that archetype")
    out.append("  - Known staples should tier B+ (ideally A/S)")
    out.append("  - Histogram should taper smoothly (no huge gaps = threshold is wrong)")
    out.append("  - No primary role should be at 0 hits (= dead regex)")

    for name, csv, thresholds in ENGINES:
        report_engine(name, csv, thresholds, out)

    out_path = Path("engine_validation_report.txt")
    out_path.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size // 1024} KB, {len(out)} lines)")


if __name__ == "__main__":
    main()
