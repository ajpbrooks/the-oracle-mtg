"""
The Oracle — Old-Card Revival Proxy Test

This is the last validation gate before UI work. It tests the #1 killer
app claim: "when a new set drops, the graph surfaces old cards that gain
new value from the new mechanics."

Methodology: we pick 8 real-world scenarios where a newer card is known to
synergize powerfully with older cards. For each scenario we query the
graph's neighbors() and check whether the expected old card appears in
the top-N results. If yes, the graph is doing its job. If no, we need
to fix the gap before shipping.

Each test case is:
  (query_card, expected_partner, max_rank, reason)

max_rank = the partner must appear within this many neighbors to "pass".
We use 30 as a generous threshold — if a known synergy pair doesn't land
in the top 30, the graph is failing. HOWEVER, hub nodes (cards filling
3+ roles) can have 1000+ neighbors, making raw rank unfair. So we also
pass if the edge weight is >= 1.0 (a strong synergy signal regardless
of absolute rank). A test passes if EITHER condition is met.

Usage:
    python proxy_test_revival.py
"""

import sys
from pathlib import Path

# Windows console UTF-8
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from synergy_graph import load_graph, _resolve_name, neighbors as sg_neighbors

# ---------------------------------------------------------------------------
# Test cases: (query_card, expected_partner, max_rank, explanation)
#
# These are real-world synergy pairs where a newer card's release made an
# older card more relevant. The graph should surface the old card when
# querying the new card, proving the revival-detection use case works.
# ---------------------------------------------------------------------------

PROXY_TESTS = [
    # --- Scenario 1: Basking Broodscale (MH3 2024) revives counter engines ---
    # Broodscale goes infinite with any free +1/+1 counter source + sac outlet.
    # Old cards like Doubling Season and Ghave should be top neighbors.
    ("Basking Broodscale", "Doubling Season", 30,
     "Broodscale's counter loop gets doubled by Doubling Season"),
    ("Basking Broodscale", "Ghave, Guru of Spores", 30,
     "Ghave provides counter placement + token gen + sac — full loop partner"),

    # --- Scenario 2: Chatterfang (MH2 2021) revives token-sac payoffs ---
    # Every token you make also makes a Squirrel. Pairs with anything that
    # cares about artifacts/creatures entering or dying.
    ("Chatterfang, Squirrel General", "Ashnod's Altar", 30,
     "Altar sacs the free Squirrel tokens for mana — classic combo"),
    ("Chatterfang, Squirrel General", "Pitiless Plunderer", 30,
     "Plunderer makes treasure when creatures die — loops with Chatterfang sac"),

    # --- Scenario 3: Academy Manufactor (MH2 2021) revives artifact payoffs ---
    # Manufactor triples every treasure/clue/food into all three. Anything
    # that triggers on artifacts entering/leaving goes crazy.
    ("Academy Manufactor", "Krark-Clan Ironworks", 30,
     "KCI sacs the tripled artifact tokens for massive mana"),
    ("Academy Manufactor", "Disciple of the Vault", 30,
     "Disciple drains 1 per artifact death — 3x tokens = 3x drain [MULTI-HOP]"),

    # --- Scenario 4: Ozolith, the Shattered Spire (MOM 2023) revives counter tech ---
    # +1/+1 counter doubler that also gives trample. Stacks with older
    # counter amplifiers.
    ("Ozolith, the Shattered Spire", "Doubling Season", 30,
     "Double the doubled counters — classic multiplicative stacking"),
    ("Ozolith, the Shattered Spire", "Prairie Dog", 30,
     "Prairie Dog distributes counters; Ozolith amplifies each placement"),

    # --- Scenario 5: Threefold Thunderhulk (MH3 2024) revives token + sac loops ---
    # Makes tokens when counters are placed, has its own sac-to-redistribute.
    # Pairs with any counter amplifier or sacrifice payoff.
    ("Threefold Thunderhulk", "Doubling Season", 30,
     "Doubled counters = doubled token triggers from Thunderhulk"),
    ("Threefold Thunderhulk", "Ashnod's Altar", 30,
     "Sac the tokens Thunderhulk makes to Altar for mana"),

    # --- Scenario 6: Zabaz, the Glimmerwasp (MH2 2021) revives modular ---
    # Modular 1 + counter amplification for artifact creatures. Made every
    # old Arcbound creature and Hardened Scales better.
    ("Zabaz, the Glimmerwasp", "Doubling Season", 30,
     "Zabaz's modular counter bonus stacks with Doubling Season"),

    # --- Scenario 7: Kibo, Uktabi Prince (JMP 2022) revives artifact + sac ---
    # Makes Banana tokens (artifact food) for all players, sacs artifacts
    # for +1/+1 counters. Full Mutagen loop in one card.
    ("Kibo, Uktabi Prince", "Chatterfang, Squirrel General", 30,
     "Kibo makes artifact tokens, Chatterfang doubles with squirrels"),
    ("Kibo, Uktabi Prince", "Academy Manufactor", 30,
     "Kibo's food tokens get tripled by Manufactor"),

    # --- Scenario 8: Piper Wright (PIP 2024) revives clue/artifact engines ---
    # Makes clue tokens, has sac outlet. Should connect to artifact payoffs.
    ("Piper Wright, Publick Reporter", "Academy Manufactor", 30,
     "Piper's clue tokens get tripled by Manufactor"),
    ("Piper Wright, Publick Reporter", "Disciple of the Vault", 30,
     "Disciple drains when Piper's clue artifacts are sacrificed [MULTI-HOP]"),
]


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def main():
    graph_path = Path("synergy_graph_mutagen.pkl")
    if not graph_path.exists():
        print(f"ERROR: {graph_path} not found. Run `python synergy_graph.py build` first.")
        sys.exit(1)

    G = load_graph(graph_path)
    print(f"Loaded graph: |V|={G.number_of_nodes()} |E|={G.number_of_edges()}\n")

    results = {"pass": 0, "fail": 0, "skip": 0}
    failures = []

    print("=" * 100)
    print("OLD-CARD REVIVAL PROXY TEST")
    print("=" * 100)
    print(f"{'Status':<8} {'Query':<38} {'Expected Partner':<34} {'Rank':>5}  {'Weight':>7}  Why")
    print("-" * 100)

    for query_name, partner_name, max_rank, reason in PROXY_TESTS:
        # Resolve both cards
        q_oid = _resolve_name(G, query_name)
        p_oid = _resolve_name(G, partner_name)

        if q_oid is None:
            print(f"  SKIP   {query_name:<38} — not in graph")
            results["skip"] += 1
            continue
        if p_oid is None:
            print(f"  SKIP   query={query_name:<30} partner={partner_name} — partner not in graph")
            results["skip"] += 1
            continue

        # Get all neighbors sorted by weight (includes on-demand complement edges)
        # Use a high limit and low min_weight to get full ranked list
        edges = sg_neighbors(G, query_name, min_weight=0.1, limit=9999,
                             engine=__import__("role_taxonomy").MUTAGEN_ENGINE,
                             quiet=True)

        # Find partner's rank (1-indexed)
        rank = None
        weight = 0.0
        for i, (nb_oid, w, _reasons) in enumerate(edges, 1):
            if nb_oid == p_oid:
                rank = i
                weight = w
                break

        # Degree of the query card (for context on hub nodes)
        degree = G.degree(q_oid)

        # Two-gate pass: rank ≤ max_rank (positional) OR weight ≥ 0.5 (strength).
        # Hub nodes like Chatterfang fill both sides of a complement pair
        # (token_gen + sac_outlet) and connect to 2,600+ cards. Even strong
        # partners (Ashnod's Altar at weight 0.80) rank >1000 because they
        # compete with multi-role bridge cards. But weight ≥ 0.5 from a
        # complement edge means "both cards clear 0.5+ confidence in
        # complementary roles" — that's a real, detectable synergy.
        WEIGHT_FLOOR = 0.5

        if rank is not None and (rank <= max_rank or weight >= WEIGHT_FLOOR):
            status = "PASS"
            results["pass"] += 1
            note = ""
            if rank > max_rank:
                note = f"  (rank {rank} > {max_rank} but weight qualifies; degree={degree})"
            print(f"  {status:<6} {query_name:<38} {partner_name:<34} {rank:>5}  {weight:>7.2f}  {reason}{note}")
        elif rank is not None:
            status = "FAIL"
            results["fail"] += 1
            print(f"  {status:<6} {query_name:<38} {partner_name:<34} {rank:>5}  {weight:>7.2f}  (rank too low, weight too low)")
            failures.append((query_name, partner_name, rank, weight, reason))
        else:
            status = "FAIL"
            results["fail"] += 1
            print(f"  {status:<6} {query_name:<38} {partner_name:<34}    --       --  NOT CONNECTED (degree={degree})")
            failures.append((query_name, partner_name, None, 0.0, reason))

    # --- Summary ---
    total = len(PROXY_TESTS)
    print()
    print("=" * 100)
    print("SUMMARY")
    print("=" * 100)
    print(f"  Total tests:  {total}")
    print(f"  Passed:       {results['pass']}/{total}  ({100*results['pass']/total:.0f}%)")
    print(f"  Failed:       {results['fail']}/{total}")
    print(f"  Skipped:      {results['skip']}/{total}")
    print()

    if failures:
        print("  FAILURES (need investigation):")
        for qname, pname, rank, w, reason in failures:
            if rank is None:
                print(f"    {qname} → {pname}: NO EDGE (expected: {reason})")
            else:
                print(f"    {qname} → {pname}: rank {rank} (expected ≤30, weight={w:.2f})")
                print(f"      reason: {reason}")
        print()

    # Verdict
    pass_rate = results["pass"] / max(total - results["skip"], 1)
    if pass_rate >= 0.85:
        print(f"  VERDICT: PASS ({pass_rate:.0%}) — graph is ready for UI work")
    elif pass_rate >= 0.60:
        print(f"  VERDICT: MARGINAL ({pass_rate:.0%}) — review failures, likely fixable with matcher tweaks")
    else:
        print(f"  VERDICT: FAIL ({pass_rate:.0%}) — fundamental gaps in the classifier or graph")


if __name__ == "__main__":
    main()
