"""Two scope-critical checks:
  (A) Pool_3: is RW Lorehold over-broad (degenerate premium) the way Silverquill is, or
      is BG Witherbloom genuinely the weaker build? Compares Lorehold vs Witherbloom
      premium decomposition + tier histograms on Pool_3.
  (B) Pool_2 vs Pool_5 tension: payoff-vs-fuel composition of the BW top-23 + the
      premium-retention math, to confirm no Silverquill signal separates them.
"""
import os, sys, json
from pathlib import Path
from statistics import mean
os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage2_archetype_selector as s2
from role_taxonomy import classify_card, RoleType

POOLS = {p["pool_id"]: p for p in json.loads(Path("stage2_anchor_pools.json").read_text(encoding="utf-8"))["pools"]}
SILVER = "SOS Silverquill Repartee"
LORE = "SOS Lorehold Flashback"
WITHER = "SOS Witherbloom Lifegain"


def echo(scored, main, arch):
    m = frozenset(main)
    tags = s2.tag_archetypes(scored)
    tagset = tags.get(arch, set())
    elig = s2._eligible_cards(scored, m, frozenset())
    top23 = s2._top_n_cards(elig)
    avg23 = mean(c.base_quality for c in top23)
    in23 = [c for c in top23 if c.name in tagset and (not c.color_identity or set(c.color_identity).issubset(m))]
    cnt = len(in23)
    avgq = mean(c.base_quality for c in in23) if in23 else 0
    depth = min(1.0, cnt / 7)
    removal = s2._removal_density(elig)  # is_removal count over the color-eligible set
    return dict(avg23=round(avg23, 3), cnt=cnt, avgq=round(avgq, 3),
                depth=round(depth, 3), prem=round(avgq * depth, 3),
                echo=round(avgq * depth / avg23, 3) if avg23 else None,
                removal=removal)


def tier_hist(scored, arch):
    eng = s2.SOS_ENGINES[arch]
    h = {"S": 0, "A": 0, "B": 0, "C": 0, "noise": 0}
    for c in scored:
        if "Land" in c.type_line:
            continue
        r = classify_card(c.name, c.oracle_text, c.type_line, eng)
        h[r.tier] += 1
    return h


print("=" * 78)
print("(A) Pool_3 — is Lorehold over-broad, or is Witherbloom genuinely weaker?")
print("-" * 78)
s3 = s2.load_pool(POOLS["Pool_3"]["cards"])
print(f"  Lorehold  (RW): {echo(s3, ['R','W'], LORE)}")
print(f"            tiers: {tier_hist(s3, LORE)}")
print(f"  Witherbloom(BG): {echo(s3, ['B','G'], WITHER)}")
print(f"            tiers: {tier_hist(s3, WITHER)}")
print(f"  Silverquill(BW): {echo(s3, ['B','W'], SILVER)}")
print(f"            tiers: {tier_hist(s3, SILVER)}")
print("  NOTE: echo>=~1.0 with no S/A core => degenerate/over-broad. echo<1.0 with an")
print("  S/A core => honest engine. This decides whether Pool_3 is a Silverquill-scope")
print("  problem (Lorehold honest, Witherbloom just lower) or a general over-fire.")

print("\n" + "=" * 78)
print("(B) Pool_2 vs Pool_5 — payoff/fuel composition of the BW top-23 (tension check)")
print("-" * 78)


def payoff_fuel_in_top23(scored):
    m = frozenset(["B", "W"])
    eng = s2.SOS_ENGINES[SILVER]
    tags = s2.tag_archetypes(scored)
    tagset = tags.get(SILVER, set())
    top23 = s2._top_n_cards(s2._eligible_cards(scored, m, frozenset()))
    in23 = [c for c in top23 if c.name in tagset and (not c.color_identity or set(c.color_identity).issubset(m))]
    payoff = fuel = 0
    pcards = []
    for c in in23:
        r = classify_card(c.name, c.oracle_text, c.type_line, eng)
        fired = {mm.role_name for mm in r.roles if mm.role_type != RoleType.NONE}
        if "repartee_payoff" in fired:
            payoff += 1
            pcards.append(f"{c.name}(q{c.base_quality:.1f})")
        else:
            fuel += 1
    return len(in23), payoff, fuel, pcards


for pid in ["Pool_2", "Pool_5"]:
    sc = s2.load_pool(POOLS[pid]["cards"])
    n, payoff, fuel, pcards = payoff_fuel_in_top23(sc)
    e = echo(sc, ["B", "W"], SILVER)
    print(f"  {pid}: BW-top23 Silverquill tags={n} (payoff={payoff}, fuel={fuel})  "
          f"premium={e['prem']} avg23={e['avg23']}")
    print(f"         payoff cards in top23: {pcards or '(none)'}")
print("\n  If payoff/fuel ratios are ~equal, no Silverquill-internal signal separates the")
print("  pools => any premium reduction hits both equally (Pool_2 HIT and Pool_5 miss).")
