#!/usr/bin/env python3
"""
tests/test_revival_extractor.py — committed gate for revival_extractor.py.

Synthetic mini-engine + mini-graph + synthetic new-set cards. No pipeline
artifacts, no network, no real pkl/bulk/price DB.
Run: python tests/test_revival_extractor.py

Proves:
  [1] SHARED_ROLE fires with the pipeline's exact weight, and its dynamic
      confidence floor rises with role size
  [2] IMPLICIT_LINK fires producer->consumer over COMPLEMENTARY roles in BOTH
      directions, and does NOT fire across non-complementary roles
  [3] COMPLEMENT fires — the query-time-only rule that a stored-edge or
      shared-attribute proxy would miss entirely
  [4] the candidate filter excludes in-target-set (reprint), expensive,
      non-eternal-playable and unpriced cards
  [5] re-pricing reads the archive's `usd` column at the LATEST snapshot, NOT
      the stale node price_usd and not an older snapshot
  [6] ordering is deterministic (descending strength, ties by oracle_id) and
      reruns are byte-identical
  [7] target-set node exclusion propagates to EVERY derived index and to the
      dynamic SHARED_ROLE floor

Note on [1]: a SHARED_ROLE edge can never clear MIN_EDGE_WEIGHT (0.3) on its
own — max role weight 1.0 * max conf 1.0 * SHARED_ROLE_WEIGHT 0.25 = 0.25.
That is by design (synergy_graph.py:357-360: shared-role edges "mostly exist to
break ties when two cards already have a complement link"). So the shared-role
contribution is pinned on a composite edge that also carries implicit + tribal.
"""

from __future__ import annotations

import json
import os
import pickle
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import networkx as nx

import revival_extractor as rx
import role_taxonomy as rt
import synergy_graph as sg

FAILURES: list[str] = []


def check(cond, label):
    print(f"  {'PASS' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILURES.append(label)


def approx(a, b, tol=1e-9):
    return abs(a - b) < tol


# --------------------------------------------------------------------------
# A real (minimal) EngineTemplate, so classify_card works end-to-end
# --------------------------------------------------------------------------
def matcher(pattern, conf, role_type=None):
    return rt.RoleMatcher(
        role_type=role_type or rt.RoleType.REPEATED,
        pattern=re.compile(pattern, re.I),
        confidence=conf,
        explanation_template="test matcher",
    )


ENGINE = rt.EngineTemplate(
    name="TEST ENGINE",
    loop_description="synthetic engine for the revival extractor gate",
    roles=[
        rt.EngineRole("token_generation", "makes tokens", 1.0,
                      [matcher(r"create[s]? .{0,40}token", 0.9)]),
        rt.EngineRole("sacrifice_outlet", "sacrifices things", 0.9,
                      [matcher(r"sacrifice a creature", 0.9)]),
        rt.EngineRole("unrelated_role", "unrelated", 0.4,
                      [matcher(r"unrelated widget", 0.9)]),
    ],
    implicit_events=[
        rt.ImplicitEvent("creature_death", "a creature dies", 0.8,
                         [matcher(r"whenever a creature dies", 0.9)]),
    ],
)

PAIRS = {frozenset(["token_generation", "sacrifice_outlet"]): 1.0}

# Pipeline constants this test pins (read, never redefined)
W_SHARED = rx.SHARED_ROLE_WEIGHT      # 0.25
W_IMPLICIT = rx.IMPLICIT_LINK_WEIGHT  # 0.6
W_TRIBAL = rx.TRIBAL_EDGE_WEIGHT      # 0.15


def with_engine(fn):
    """Register the synthetic engine + its complement block for the duration."""
    def wrapper(*a, **k):
        sg.COMPLEMENTARY_PAIRS[ENGINE.name] = PAIRS
        rt.ALL_ENGINES["test_engine"] = ENGINE
        try:
            return fn(*a, **k)
        finally:
            sg.COMPLEMENTARY_PAIRS.pop(ENGINE.name, None)
            rt.ALL_ENGINES.pop("test_engine", None)
    return wrapper


# --------------------------------------------------------------------------
# Duck-typed classification (score_new_card only reads these attributes)
# --------------------------------------------------------------------------
class FakeMatch:
    def __init__(self, role_name, confidence):
        self.role_name, self.confidence = role_name, confidence


class FakeClassification:
    def __init__(self, roles=(), events=(), tribal=(), tier="A"):
        self.roles = [FakeMatch(r, c) for r, c in roles]
        self.implicit_event_matches = [FakeMatch(f"implicit:{e}", c) for e, c in events]
        self.tribal_matches = [FakeMatch(t, 1.0) for t in tribal]
        self.tier = tier


def node(oid, name, roles=None, events=None, tribal=None, score=1.0):
    return sg.NodeData(
        oracle_id=oid, name=name, score=score, tier="A",
        price_usd=99.0,     # deliberately STALE and above every ceiling: if the
        ppr=0.0,            # extractor ever read this, [5] would fail
        roles=roles or {}, implicit_events=events or {}, tribal=tribal or [],
        type_line="Creature", cmc=2.0, set="", rarity="rare", color_identity="B",
    )


NODES = [
    # token maker + sac outlet + death payoff + tribal: the composite edge that
    # pins SHARED_ROLE, IMPLICIT_LINK, TRIBAL and COMPLEMENT simultaneously
    node("old-hybrid", "Old Hybrid Engine",
         roles={"token_generation": 0.9, "sacrifice_outlet": 0.8},
         events={"creature_death": 0.9}, tribal=["tribal:caring"]),
    # pure death payoff -> implicit dir B only (+ complement)
    node("old-consumer", "Old Death Payoff",
         roles={"sacrifice_outlet": 0.8}, events={"creature_death": 0.9}),
    # pure sac outlet -> complement only
    node("old-sac", "Old Sac Outlet", roles={"sacrifice_outlet": 0.9}),
    # token maker + weak sac -> the reprint probe for [4]
    node("old-token", "Old Token Maker",
         roles={"token_generation": 0.9, "sacrifice_outlet": 0.7}),
    # negative control: no shared, no complement, no implicit
    node("old-unrelated", "Old Unrelated", roles={"unrelated_role": 0.9}),
    # identical pair -> determinism tie-break probe (note b before a)
    node("tie-b", "Tie Card B", roles={"sacrifice_outlet": 0.5}),
    node("tie-a", "Tie Card A", roles={"sacrifice_outlet": 0.5}),
    # filter probes
    node("old-nonlegal", "Old Not Eternal", roles={"sacrifice_outlet": 0.9}),
    node("old-unpriced", "Old Unpriced", roles={"sacrifice_outlet": 0.9}),
]


def make_graph():
    G = nx.Graph()
    for n in NODES:
        G.add_node(n.oracle_id, data=n)
    return G


def reasons_for(scores, oid):
    return set(scores.get(oid, {}).get("reasons", []))


# --------------------------------------------------------------------------
# [1][2][3] the three rules
# --------------------------------------------------------------------------
@with_engine
def test_rules():
    print("\n[1-3] all three edge rules fire, with pipeline arithmetic")
    theme = rx.build_theme_index(make_graph(), ENGINE)

    # A new TOKEN GENERATOR that also cares about a tribe.
    new_token = FakeClassification(roles=[("token_generation", 0.9)],
                                   tribal=["tribal:caring"])
    s = rx.score_new_card(new_token, theme)

    # ---- the composite edge: old-hybrid ----------------------------------
    r = reasons_for(s, "old-hybrid")
    check("shared:token_generation" in r,
          "[1] SHARED_ROLE fires on the composite edge")
    check("implicit:creature_death" in r,
          "[2] IMPLICIT_LINK fires (dir B): new producer -> old death-payoff consumer")
    check("tribal:tribal:caring" in r, "[aux] TRIBAL fires")
    check("complement:token_generation+sacrifice_outlet" in r,
          "[3] COMPLEMENT fires: new token maker -> old sac outlet")

    w_shared = 1.0 * min(0.9, 0.9) * W_SHARED          # 0.225
    w_implicit = 0.8 * 0.9 * W_IMPLICIT                # 0.432
    w_complement = 1.0 * min(0.9, 0.8)                 # 0.800
    expected = w_shared + w_implicit + W_TRIBAL + w_complement
    check(approx(s["old-hybrid"]["weight"], expected),
          f"[1-3] composite weight pins all four coefficients "
          f"({w_shared}+{w_implicit}+{W_TRIBAL}+{w_complement} = {expected:.4f})")

    # ---- COMPLEMENT in isolation: this is the revival signal --------------
    check(reasons_for(s, "old-sac") == {"complement:token_generation+sacrifice_outlet"},
          "[3] COMPLEMENT alone links a new token maker to an old sac outlet")
    check(approx(s["old-sac"]["weight"], 1.0 * min(0.9, 0.9)),
          "[3] COMPLEMENT weight == bonus * min(my_conf, partner_conf)")

    # ---- IMPLICIT dir B in isolation --------------------------------------
    check("implicit:creature_death" in reasons_for(s, "old-consumer"),
          "[2] IMPLICIT_LINK dir B on a pure consumer")
    check(approx(s["old-consumer"]["weight"], 0.8 * 0.9 * W_IMPLICIT + 1.0 * min(0.9, 0.8)),
          "[2] dir-B weight uses the CONSUMER's confidence (synergy_graph.py:690)")

    # ---- negative controls -------------------------------------------------
    check("old-unrelated" not in s,
          "[2] no edge to a non-complementary, non-shared-role node")
    check(rx.score_new_card(FakeClassification(), theme) == {},
          "[1-3] a card matching no role/event/tribe produces no edges")

    # A shared role ALONE is pruned below MIN_EDGE_WEIGHT — by design.
    plain = rx.score_new_card(
        FakeClassification(roles=[("unrelated_role", 0.9)]), theme)
    check("old-unrelated" not in plain,
          "[1] a lone SHARED_ROLE edge (0.4*0.9*0.25=0.09) is pruned at "
          "MIN_EDGE_WEIGHT, matching build_graph")

    # ---- IMPLICIT dir A: the NEW card is the consumer ---------------------
    new_consumer = FakeClassification(roles=[("sacrifice_outlet", 0.9)],
                                      events=[("creature_death", 0.7)])
    s2 = rx.score_new_card(new_consumer, theme)
    check("implicit:creature_death" in reasons_for(s2, "old-token"),
          "[2] IMPLICIT_LINK fires (dir A): new consumer -> old complementary producer")
    # old-token also shares sacrifice_outlet (0.7) with the new card, so the
    # edge carries shared + implicit(dir A) + complement.
    dir_a = 0.8 * 0.7 * W_IMPLICIT                      # 0.336, uses NEW conf 0.7
    shared = 0.9 * min(0.9, 0.7) * W_SHARED             # 0.1575
    comp = 1.0 * min(0.9, 0.9)                          # 0.9
    check(approx(s2["old-token"]["weight"], dir_a + shared + comp),
          f"[2] dir-A weight uses the NEW card's (consumer) confidence ({dir_a:.4f})")


@with_engine
def test_shared_role_floor():
    print("\n[1] dynamic SHARED_ROLE confidence floor")
    G = make_graph()
    for i in range(600):                    # push the role past 500 members
        n = node(f"filler-{i:04d}", f"Filler {i}", roles={"token_generation": 0.65})
        G.add_node(n.oracle_id, data=n)
    theme = rx.build_theme_index(G, ENGINE)
    check(theme.role_floor["token_generation"] == 0.70,
          "floor rises to 0.70 for a >500-member role (synergy_graph.py:585-588)")
    check(theme.role_floor["sacrifice_outlet"] == rx.SHARED_ROLE_MIN_CONF,
          "a small role keeps the 0.60 default floor")

    low = rx.score_new_card(
        FakeClassification(roles=[("token_generation", 0.65)]), theme)
    check(not any("shared:token_generation" in v["reasons"] for v in low.values()),
          "a sub-floor NEW card produces no SHARED_ROLE edge")

    # The new card also carries the tribe: adding 600 token_generation
    # producers SATURATES old-hybrid (a sacrifice_outlet consumer), so its
    # Direction-B implicit edge is now correctly suppressed and shared-role
    # alone (0.225) would fall under MIN_EDGE_WEIGHT. Pairing shared with
    # tribal (0.15) keeps the composite above the floor so the shared-role
    # reason is observable independently of the saturation rule.
    high = rx.score_new_card(
        FakeClassification(roles=[("token_generation", 0.95)],
                           tribal=["tribal:caring"]), theme)
    check(not any(k.startswith("filler-") for k in high),
          "sub-floor MEMBERS stay excluded even for a high-confidence new card")
    check("shared:token_generation" in reasons_for(high, "old-hybrid"),
          "an above-floor member is still linked")
    check("old-hybrid" in theme.saturated_consumers
          and "implicit:creature_death" not in reasons_for(high, "old-hybrid"),
          "600 producers saturate old-hybrid, suppressing its Direction-B edge")


# --------------------------------------------------------------------------
# [7] exclusion propagates to every derived index
# --------------------------------------------------------------------------
@with_engine
def test_exclusion():
    print("\n[7] target-set node exclusion propagates to all derived indices")
    G = make_graph()
    theme = rx.build_theme_index(G, ENGINE, exclude_oids={"old-hybrid", "old-consumer"})

    check(theme.excluded == 2, "excluded count is reported")
    check("old-hybrid" not in theme.nodes, "excluded node absent from the node map")
    check(all(o != "old-hybrid" for o, _ in theme.role_index["token_generation"]),
          "excluded node absent from role_index")
    check("creature_death" not in theme.event_index,
          "excluded nodes absent from event_index (the only two consumers)")
    check("old-hybrid" not in theme.role_to_producers.get("token_generation", set()),
          "excluded node absent from role_to_producers")
    check("old-hybrid" not in theme.key_role_producers,
          "excluded node absent from key_role_producers")
    check(all("old-hybrid" not in oids for oids in theme.tribal_index.values()),
          "excluded node absent from tribal_index")

    s = rx.score_new_card(FakeClassification(roles=[("token_generation", 0.9)]), theme)
    check("old-hybrid" not in s and "old-consumer" not in s,
          "excluded nodes cannot appear in any score")
    check(not any("implicit:" in r for v in s.values() for r in v["reasons"]),
          "removing the only consumers removes every implicit edge")

    # The dynamic floor must be recomputed from the FILTERED membership.
    big = make_graph()
    for i in range(600):
        n = node(f"f-{i:04d}", f"F {i}", roles={"token_generation": 0.9})
        big.add_node(n.oracle_id, data=n)
    keep = rx.build_theme_index(big, ENGINE)
    dropped = rx.build_theme_index(
        big, ENGINE, exclude_oids={f"f-{i:04d}" for i in range(600)})
    check(keep.role_floor["token_generation"] == 0.70
          and dropped.role_floor["token_generation"] == rx.SHARED_ROLE_MIN_CONF,
          "dynamic floor recomputed from the FILTERED node set (0.70 -> 0.60)")


# --------------------------------------------------------------------------
# [4][5][6] end-to-end: filter, re-pricing, determinism
# --------------------------------------------------------------------------
def write_fixture(root: Path):
    (root / sg.graph_path_for(ENGINE).name).write_bytes(pickle.dumps(make_graph()))

    def card(oid, name, set_code, legal=True, **extra):
        c = {
            "oracle_id": oid, "name": name, "set": set_code, "lang": "en",
            "digital": False, "layout": "normal", "oracle_text": "Vanilla.",
            "type_line": "Creature — Test", "collector_number": "1",
            "id": f"sid-{oid}-{set_code}",
            "legalities": {f: ("legal" if legal else "not_legal")
                           for f in ("modern", "pioneer", "commander")},
        }
        c.update(extra)
        return c

    bulk = [card(n.oracle_id, n.name, "old",
                 legal=(n.oracle_id != "old-nonlegal")) for n in NODES]
    bulk += [
        # old-token is ALSO reprinted in the target set -> single "no printing
        # in the target set" predicate must drop it
        card("old-token", "Old Token Maker", "new"),
        # the new set's card: a token generator, as a DFC so the DFC-safe text
        # helper is exercised (the roles live on the faces, not top level)
        card("new-token", "New Token Maker", "new", layout="transform",
             oracle_text=None, card_faces=[
                 {"oracle_text": "Create a 1/1 white Soldier creature token.",
                  "type_line": "Creature — Test"},
                 {"oracle_text": "Flipped side.", "type_line": "Creature — Test"},
             ]),
    ]
    (root / "default-cards.json").write_text(
        "[\n" + ",\n".join(json.dumps(c) for c in bulk) + "\n]\n", encoding="utf-8")

    con = sqlite3.connect(root / "price_history.sqlite")
    con.execute("""CREATE TABLE price_history (
        snapshot_date TEXT NOT NULL, oracle_id TEXT NOT NULL, name TEXT,
        usd REAL, usd_foil REAL, usd_etched REAL, set_code TEXT,
        scryfall_updated_at TEXT, PRIMARY KEY (snapshot_date, oracle_id))""")
    con.executemany(
        "INSERT INTO price_history (snapshot_date, oracle_id, name, usd) VALUES (?,?,?,?)",
        [
            ("2020-01-01", "old-sac", "Old Sac Outlet", 0.10),   # stale snapshot
            ("2026-07-18", "old-sac", "Old Sac Outlet", 0.50),   # latest
            ("2026-07-18", "old-hybrid", "Old Hybrid Engine", 2.00),
            ("2026-07-18", "old-consumer", "Old Death Payoff", 1.25),
            ("2026-07-18", "old-token", "Old Token Maker", 0.20),
            ("2026-07-18", "old-unrelated", "Old Unrelated", 500.00),
            ("2026-07-18", "old-nonlegal", "Old Not Eternal", 0.40),
            ("2026-07-18", "tie-a", "Tie Card A", 0.30),
            ("2026-07-18", "tie-b", "Tie Card B", 0.30),
            # old-unpriced deliberately absent from every snapshot
        ])
    con.commit()
    con.close()


@with_engine
def test_extract():
    print("\n[4-6] end-to-end filter, re-pricing and determinism on a temp root")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        cfg = rx.Config(target_set="new", data_root=root, price_ceiling=3.0,
                        min_weight=0.5, min_tier="noise", top_k=20)
        result = rx.extract(cfg)
        rows = result["watchlist"]
        by_oid = {r["oracle_id"]: r for r in rows}
        rejects = result["header"]["filter_rejections"]

        check(bool(rows), "the run produced a non-empty watchlist")

        # ---- [5] RE-PRICING ------------------------------------------------
        # Every node carries price_usd=99.0. If the extractor read node prices,
        # the $3 ceiling would empty the watchlist entirely.
        check(result["header"]["price_snapshot_date"] == "2026-07-18",
              "[5] uses the LATEST snapshot_date")
        check(by_oid.get("old-sac", {}).get("usd") == 0.50,
              "[5] price is the archive `usd` at the latest snapshot (0.50) — "
              "not the stale node price_usd (99.0), not the 2020 row (0.10)")
        check(all(r["usd"] != 99.0 for r in rows),
              "[5] no row carries a node price")
        check(all(r["snapshot_date"] == "2026-07-18" for r in rows),
              "[5] every row stamps the snapshot it was priced from")

        # ---- [4] FILTER ----------------------------------------------------
        # With exclusion ON the reprint is removed from the scoring universe
        # upstream, so it never reaches the filter to be counted. The filter
        # predicate is the defence-in-depth fallback, asserted below in the
        # --no-exclude-target-set-nodes mode.
        check("old-token" not in by_oid,
              "[4] excluded: has a printing in the target set (reprint)")
        check(rejects.get("printed_in_target_set", 0) == 0,
              "[4] with exclusion on, the reprint never reaches the filter")
        check("old-unrelated" not in by_oid,
              "[4] excluded: expensive ($500) — and it formed no qualifying edge")
        check("old-nonlegal" not in by_oid and rejects.get("not_eternal_playable") == 1,
              "[4] excluded: not legal in Modern/Pioneer/Commander")
        check("old-unpriced" not in by_oid and rejects.get("no_fresh_price") == 1,
              "[4] excluded: no fresh price in the archive")
        check(all(r["usd"] < 3.0 for r in rows), "[4] every row is under the ceiling")
        check(all(r["formats"] for r in rows), "[4] every row is eternal-playable")

        cheap = rx.extract(rx.Config(target_set="new", data_root=root,
                                     price_ceiling=0.60, min_weight=0.5,
                                     min_tier="noise"))["watchlist"]
        check(all(r["usd"] < 0.60 for r in cheap) and len(cheap) < len(rows),
              "[4] the price ceiling is configurable and binding")

        # ---- row shape -----------------------------------------------------
        r0 = rows[0]
        need = {"oracle_id", "name", "themes_strengthened", "responsible_new_cards",
                "usd", "snapshot_date", "revival_strength", "formats"}
        check(need <= set(r0), "row carries every required field")
        check(r0["responsible_new_cards"][0]["new_card"] == "New Token Maker",
              "row names the responsible NEW card")
        check(bool(r0["responsible_new_cards"][0]["reasons"]),
              "row carries the edge reasons")
        check(r0["themes_strengthened"][0]["theme"] == ENGINE.name,
              "row names the theme strengthened")
        check(any("complement:" in x for x in r0["responsible_new_cards"][0]["reasons"]),
              "the DFC new card was read via the DFC-safe helper and complemented")

        # ---- [6] DETERMINISM ------------------------------------------------
        again = rx.extract(cfg)
        check(json.dumps(result, sort_keys=True) == json.dumps(again, sort_keys=True),
              "[6] two runs produce identical structures")
        check(rx.render_table(result, 20) == rx.render_table(again, 20),
              "[6] rendered tables are byte-identical")
        strengths = [r["revival_strength"] for r in rows]
        check(strengths == sorted(strengths, reverse=True),
              "[6] sorted by descending revival strength")
        tied = [r["oracle_id"] for r in rows if r["oracle_id"] in ("tie-a", "tie-b")]
        check(tied == ["tie-a", "tie-b"],
              "[6] equal-strength rows are ordered by ascending oracle_id")

        # ---- header disclosure ---------------------------------------------
        h = result["header"]
        check("Recall is bounded" in h["recall_ceiling"],
              "header states the theme recall ceiling")
        check("themes_without_complement_block" in h,
              "header flags any theme lacking a COMPLEMENTARY_PAIRS block")
        ex = h["target_set_node_exclusion"]
        check(ex["enabled"] is True and "recomputed" in ex["note"],
              "header discloses the target-set node exclusion + index recompute")


@with_engine
def test_exclusion_end_to_end():
    print("\n[7] exclusion is parameterised by set code, end-to-end")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        # 'old-token' is a node AND has a printing in set 'new' -> with exclusion
        # on it must be removed from the scoring universe entirely.
        on = rx.extract(rx.Config(target_set="new", data_root=root, min_tier="noise"))
        off = rx.extract(rx.Config(target_set="new", data_root=root, min_tier="noise",
                                   exclude_target_set_nodes=False))
        check(on["header"]["target_set_node_exclusion"]["nodes_removed"] == 1,
              "exactly the one target-set node is removed")
        check(off["header"]["target_set_node_exclusion"]["nodes_removed"] == 0,
              "--no-exclude-target-set-nodes leaves the universe intact")
        # Excluding it changes scoring for OTHER cards (it was a producer), while
        # the filter would have dropped it from the output either way.
        check("old-token" not in {r["oracle_id"] for r in on["watchlist"]}
              and "old-token" not in {r["oracle_id"] for r in off["watchlist"]},
              "the reprint is filtered out of the OUTPUT in both modes")
        # Defence in depth: with exclusion OFF the reprint DOES reach the
        # candidate filter, and the "no printing in the target set" predicate
        # is what catches it.
        check(off["header"]["filter_rejections"].get("printed_in_target_set") == 1,
              "with exclusion off, the filter predicate catches the reprint")
        check(on["themes"][0]["nodes_after_exclusion"]
              < off["themes"][0]["nodes_after_exclusion"],
              "exclusion shrinks the scoring universe (not just the output)")


@with_engine
def test_complement_reason_order_is_hash_stable():
    """
    Regression: COMPLEMENTARY_PAIRS keys are frozensets. Iterating them with
    list() leaks PYTHONHASHSEED into the emitted reason order whenever a card
    fills BOTH roles of a pair, which broke byte-identical reruns on the real
    msh run. Guarded two ways: the in-process ordering invariant, and an
    end-to-end run under two different hash seeds in subprocesses.
    """
    print("\n[6] complement reason order is stable under hash randomisation")
    theme = rx.build_theme_index(make_graph(), ENGINE)
    # A card filling BOTH sides of the token_generation/sacrifice_outlet pair.
    both = FakeClassification(roles=[("token_generation", 0.9),
                                     ("sacrifice_outlet", 0.9)])
    tags = [r for r in rx.score_new_card(both, theme)["old-hybrid"]["reasons"]
            if r.startswith("complement:")]
    check(len(tags) == 2 and tags == sorted(tags),
          "both complement directions emit in sorted (hash-independent) order")

    import subprocess
    repo = Path(__file__).resolve().parent.parent
    here = Path(__file__).resolve().parent
    # The synthetic engine is registered in THIS process only, so the child has
    # to re-register it before calling extract().
    bootstrap = (
        "import sys, json;"
        f"sys.path[:0] = [r'{repo}', r'{here}'];"
        "import test_revival_extractor as t, revival_extractor as rx,"
        " synergy_graph as sg, role_taxonomy as rt;"
        "sg.COMPLEMENTARY_PAIRS[t.ENGINE.name] = t.PAIRS;"
        "rt.ALL_ENGINES['test_engine'] = t.ENGINE;"
        "r = rx.extract(rx.Config(target_set='new', data_root=__import__('pathlib')"
        ".Path(sys.argv[1]), min_tier='noise'));"
        "open(sys.argv[2], 'w', encoding='utf-8', newline='\\n')"
        ".write(json.dumps(r, indent=2, ensure_ascii=False))"
    )
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        outs = []
        for seed in ("0", "12345"):
            out = root / f"out_{seed}.json"
            env = {**os.environ, "PYTHONHASHSEED": seed}
            r = subprocess.run(
                [sys.executable, "-c", bootstrap, str(root), str(out)],
                capture_output=True, text=True, env=env,
            )
            ok = r.returncode == 0 and out.exists()
            check(ok, f"run under PYTHONHASHSEED={seed} succeeded")
            if not ok:
                print(f"      stderr: {r.stderr.strip()[:400]}")
                return
            outs.append(out.read_bytes())
        check(outs[0] == outs[1],
              "[6] byte-identical output under two different PYTHONHASHSEEDs")


@with_engine
def test_implicit_cap_and_saturation():
    """
    Brief A §5 — the coverage gap that let the Direction-B cap omission ship.

    The base fixture never reaches 100 eligible producers for any consumer, so
    neither cap branch was ever entered. This builds a theme that does.

    Layout: 150 token_generation producers. token_generation is the complement
    partner of sacrifice_outlet, so any consumer whose roles include
    sacrifice_outlet has 150 eligible producers -> SATURATED. A consumer whose
    only role is unrelated_role (no complement partner) has 0 -> unsaturated.
    """
    print("\n[5] IMPLICIT cap: Direction-A exact cap + Direction-B saturation")
    G = make_graph()
    for i in range(150):
        n = node(f"prod-{i:04d}", f"Producer {i}",
                 roles={"token_generation": 0.9}, score=float(i))
        G.add_node(n.oracle_id, data=n)
    # A saturated consumer: sacrifice_outlet -> 150 complementary producers.
    sat = node("sat-consumer", "Saturated Consumer",
               roles={"sacrifice_outlet": 0.9}, events={"creature_death": 0.9})
    G.add_node(sat.oracle_id, data=sat)
    # An unsaturated consumer: unrelated_role has no complement partner.
    uns = node("uns-consumer", "Unsaturated Consumer",
               roles={"unrelated_role": 0.9}, events={"creature_death": 0.9})
    G.add_node(uns.oracle_id, data=uns)
    theme = rx.build_theme_index(G, ENGINE)

    check("sat-consumer" in theme.saturated_consumers,
          "a consumer with 150 eligible producers is marked saturated")
    check("uns-consumer" not in theme.saturated_consumers,
          "a consumer with no complementary producers is not saturated")
    # In THIS graph old-consumer is saturated too (it is a sacrifice_outlet
    # consumer, so the 150 token_generation producers count for it). The base
    # fixture, with only a handful of producers, must stay unsaturated.
    check("old-consumer" in theme.saturated_consumers,
          "old-consumer is also saturated once 150 producers exist")
    check(not rx.build_theme_index(make_graph(), ENGINE).saturated_consumers,
          "the base fixture has NO saturated consumers (<100 producers)")

    # ---- (b)/(c) Direction B: suppressed vs kept -------------------------
    # A new TOKEN GENERATOR is a producer for both consumers above.
    new_producer = FakeClassification(roles=[("token_generation", 0.9)])
    s = rx.score_new_card(new_producer, theme)
    check("implicit:creature_death" not in reasons_for(s, "sat-consumer"),
          "(b) Direction-B edge to a SATURATED consumer is suppressed")

    # For the unsaturated consumer the new card must fill a role complementary
    # to ITS roles; unrelated_role has no partner, so use the pure-implicit
    # path instead: a consumer with NO roles links to key-role producers.
    G2 = make_graph()
    for i in range(150):
        n = node(f"p-{i:04d}", f"P {i}", roles={"token_generation": 0.9})
        G2.add_node(n.oracle_id, data=n)
    pure = node("pure-consumer", "Pure Implicit Consumer",
                events={"creature_death": 0.9})          # no roles at all
    G2.add_node(pure.oracle_id, data=pure)
    theme2 = rx.build_theme_index(G2, ENGINE)
    check("pure-consumer" in theme2.saturated_consumers,
          "a pure-implicit consumer is saturated off key_role_producers (150)")
    s2 = rx.score_new_card(new_producer, theme2)
    check("implicit:creature_death" not in reasons_for(s2, "pure-consumer"),
          "(b) pure-implicit saturated consumer is suppressed too")

    # (c) unsaturated consumer still gets its Direction-B edge: the base
    # fixture's old-consumer has 2 eligible producers, well under the cap.
    base = rx.build_theme_index(make_graph(), ENGINE)
    check("implicit:creature_death" in reasons_for(
              rx.score_new_card(new_producer, base), "old-consumer"),
          "(c) Direction-B edge to an UNSATURATED consumer is kept")

    # ---- (a) Direction A: exact cap of 100, build_graph's tie-break -------
    # New card is the CONSUMER; the 150 producers are real scored nodes.
    new_consumer = FakeClassification(roles=[("sacrifice_outlet", 0.9)],
                                      events=[("creature_death", 0.7)])
    s3 = rx.score_new_card(new_consumer, theme)
    linked = {oid for oid in s3
              if "implicit:creature_death" in s3[oid]["reasons"]
              and oid.startswith("prod-")}
    check(len(linked) == rx.IMPLICIT_MAX_PER_CONSUMER,
          f"(a) Direction-A cap keeps exactly {rx.IMPLICIT_MAX_PER_CONSUMER} "
          f"producers (got {len(linked)})")
    # scores are 0..149, so the top 100 by score are prod-0050..prod-0149
    check(linked == {f"prod-{i:04d}" for i in range(50, 150)},
          "(a) the cap keeps the HIGHEST-scoring producers")

    # Tie-break parity: build_graph sorts (score, oid) reverse=True, so on a
    # score tie the LARGER oid wins. Give every producer an identical score.
    G3 = make_graph()
    for i in range(150):
        n = node(f"tp-{i:04d}", f"TP {i}", roles={"token_generation": 0.9},
                 score=5.0)                      # all tied
        G3.add_node(n.oracle_id, data=n)
    theme3 = rx.build_theme_index(G3, ENGINE)
    s4 = rx.score_new_card(new_consumer, theme3)
    tied = {oid for oid in s4
            if "implicit:creature_death" in s4[oid]["reasons"]
            and oid.startswith("tp-")}
    check(tied == {f"tp-{i:04d}" for i in range(50, 150)},
          "(a) on score ties the cap keeps the LARGEST oids, matching "
          "build_graph's scored.sort(reverse=True)")


@with_engine
def test_saturation_boundary_is_inclusive():
    """
    Brief A §2 ratifies `>= IMPLICIT_MAX_PER_CONSUMER` where build_graph caps at
    `>` — a deliberate one-off strictness. It was untested: mutating `>=` to `>`
    left the suite green, because no consumer in the corpus sits on the
    boundary. Pin it directly so the ratified constant cannot drift silently.
    """
    print("\n[5] saturation boundary is inclusive (>=, not >)")
    for n_producers, expect_saturated in ((99, False), (100, True), (101, True)):
        G = nx.Graph()
        for i in range(n_producers):
            p = node(f"bp-{i:04d}", f"BP {i}", roles={"token_generation": 0.9})
            G.add_node(p.oracle_id, data=p)
        c = node("boundary", "Boundary Consumer",
                 roles={"sacrifice_outlet": 0.9}, events={"creature_death": 0.9})
        G.add_node(c.oracle_id, data=c)
        theme = rx.build_theme_index(G, ENGINE)
        got = "boundary" in theme.saturated_consumers
        check(got is expect_saturated,
              f"{n_producers} eligible producers -> saturated={expect_saturated}")


@with_engine
def test_header_limitations_match_behaviour():
    """
    Regression: the emitted `limitations` header once claimed the Direction-B
    cap was "not applied" long after it was, contradicting the module docstring
    and shipping a false statement into the artifact the face-validity gate
    reads. Pin the header against the behaviour it describes.
    """
    print("\n[6] emitted header limitations match actual behaviour")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        h = rx.extract(rx.Config(target_set="new", data_root=root,
                                 min_tier="noise"))["header"]
        lims = " ".join(h["limitations"])
        check("not applied" not in lims,
              "header does NOT claim the cap is unapplied")
        check("applied in both directions" in lims.lower(),
              "header states the cap IS applied in both directions")
        check("saturation suppression" in lims.lower(),
              "header discloses the ratified saturation approximation")
        check("counted twice" in lims or "double" in lims.lower(),
              "header discloses the deferred defect (b) inflation caveat")


@with_engine
def test_header_strength_limitation_is_metric_aware():
    """
    Regression: the emitted strength limitation described the RAW SUM. Under
    --metric lift/concentration that shipped a false self-description into the
    artifact header — the same defect class as the stale cap disclaimer.
    """
    print("\n[C] emitted strength limitation matches the active metric")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        text = {}
        for metric in rx.METRICS:
            h = rx.extract(rx.Config(target_set="new", data_root=root,
                                     min_tier="noise", metric=metric,
                                     min_new_support=0.0))["header"]
            text[metric] = " ".join(h["limitations"])
        check("unscaled aggregate" in text["sum"], "sum: describes the raw sum")
        check("baseline-relative lift" in text["lift"]
              and "unscaled aggregate" not in text["lift"],
              "lift: describes lift, and does NOT claim to be the raw sum")
        check("QUANTIZED" in text["lift"],
              "lift: discloses the measured quantization caveat")
        check("strongest individual" in text["concentration"]
              and "unscaled aggregate" not in text["concentration"],
              "concentration: describes the strongest-edge metric")


def test_price_snapshot_pin():
    """Brief A §4 — pinning makes byte-identity a standing gate."""
    print("\n[4] --price-snapshot-date pin")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        db = root / "price_history.sqlite"
        latest, prices = rx.load_fresh_prices(db)
        check(latest == "2026-07-18", "unpinned resolves to the latest snapshot")
        pinned, old = rx.load_fresh_prices(db, "2020-01-01")
        check(pinned == "2020-01-01", "pinned resolves to the requested snapshot")
        check(old.get("old-sac") == 0.10 and prices.get("old-sac") == 0.50,
              "the pin actually changes the prices read (0.10 vs 0.50)")
        try:
            rx.load_fresh_prices(db, "1999-01-01")
            check(False, "a missing snapshot date raises")
        except SystemExit as e:
            check("no rows for" in str(e), "a missing snapshot date fails loudly")


@with_engine
def test_pinned_determinism():
    """Brief A §8 — byte-identical reruns with the snapshot PINNED."""
    print("\n[6] determinism with the price snapshot pinned")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        cfg = rx.Config(target_set="new", data_root=root, min_tier="noise",
                        price_snapshot_date="2026-07-18")
        a = rx.extract(cfg)
        b = rx.extract(cfg)
        check(json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True),
              "pinned reruns are identical")
        check(a["header"]["price_snapshot_pinned"] is True,
              "header records that the snapshot was pinned")
        check(rx.extract(rx.Config(target_set="new", data_root=root,
                                   min_tier="noise"))["header"]
              ["price_snapshot_pinned"] is False,
              "header records when the snapshot was NOT pinned")


@with_engine
def test_baseline_is_same_scale():
    """
    Brief C §4 — baseline_support must be produced by the SAME scorer as
    new_support, seeded with Y's own roles/events/tribal, excluding Y itself.
    """
    print("\n[C] baseline_support: same scorer, same scale, excludes self")
    theme = rx.build_theme_index(make_graph(), ENGINE)

    # old-sac is a pure sacrifice_outlet (0.9). Its baseline is whatever a NEW
    # card with identical roles would score against the same theme, minus the
    # self-edge. Compute the reference directly through score_new_card.
    ref = rx.score_new_card(
        FakeClassification(roles=[("sacrifice_outlet", 0.9)]), theme,
        exclude_oid="old-sac")
    expected = sum(r["weight"] for r in ref.values() if r["weight"] >= 0.5)
    got = rx.baseline_support("old-sac", theme, 0.5)
    check(approx(got, expected),
          f"baseline == same-scorer score of an identical new card ({expected:.4f})")
    check(got > 0, "baseline is non-zero for a connected node")

    # Self-exclusion, probed on old-hybrid: it fills BOTH roles of the
    # complement pair, so it would complement ITSELF for 1.0*min(0.9,0.8)=0.8.
    # (old-sac fills one role only, so it cannot self-edge either way — it
    # would make a vacuous probe.)
    raw = rx.score_new_card(rx.NodeAsCandidate(theme.nodes["old-hybrid"]), theme,
                            exclude_oid="old-hybrid")
    check("old-hybrid" not in raw, "a node forms no edge to itself")
    unguarded = rx.score_new_card(rx.NodeAsCandidate(theme.nodes["old-hybrid"]), theme)
    check("old-hybrid" in unguarded,
          "without exclude_oid the self-edge WOULD appear (exclusion is load-bearing)")
    # The suppressed self-edge is a full composite (shared x2 + implicit both
    # directions + tribal + BOTH complement directions), not a single term.
    # Its presence of both complement tags is also a live witness of the
    # deferred defect (b) dual-role double-count.
    self_reasons = set(unguarded["old-hybrid"]["reasons"])
    check(unguarded["old-hybrid"]["weight"] > 1.0,
          "the suppressed self-edge is substantial, not a rounding artifact")
    check({"complement:sacrifice_outlet+token_generation",
           "complement:token_generation+sacrifice_outlet"} <= self_reasons,
          "both complement directions fire on a dual-role card [defect (b) witness]")

    # A node with no roles/events/tribe has zero baseline.
    G = make_graph()
    G.add_node("lonely", data=node("lonely", "Lonely"))
    t2 = rx.build_theme_index(G, ENGINE)
    check(rx.baseline_support("lonely", t2, 0.5) == 0.0,
          "an unconnected node has zero baseline")
    check(rx.baseline_support("not-a-node", t2, 0.5) == 0.0,
          "an unknown oracle_id has zero baseline (no crash)")


@with_engine
def test_metric_lift():
    """Brief C §3 candidate 1 — ordering, PRIOR floor, min-new-support gate."""
    print("\n[C] metric=lift: ordering, PRIOR floor, min-support gate")

    def rows():
        return [
            # hub: huge new support but also a huge baseline -> low lift
            {"oracle_id": "hub", "raw_sum_diagnostic": 100.0, "top_k_edges": [5.0],
             "themes_strengthened": [{"theme": ENGINE.name, "weight": 100.0}]},
            # sleeper: modest new support, tiny baseline -> high lift
            {"oracle_id": "sleeper", "raw_sum_diagnostic": 20.0, "top_k_edges": [9.0],
             "themes_strengthened": [{"theme": ENGINE.name, "weight": 20.0}]},
            # tiny: below the gate -> disqualified regardless of ratio
            {"oracle_id": "tiny", "raw_sum_diagnostic": 0.4, "top_k_edges": [0.4],
             "themes_strengthened": [{"theme": ENGINE.name, "weight": 0.4}]},
        ]

    fake_theme = {ENGINE.name: rx.build_theme_index(make_graph(), ENGINE)}
    baselines = {"hub": 200.0, "sleeper": 1.0, "tiny": 0.0}
    real = rx.baseline_support
    rx.baseline_support = lambda oid, theme, mw: baselines[oid]
    try:
        cfg = rx.Config(target_set="x", data_root=Path("."), metric="lift",
                        prior=1.0, min_new_support=5.0, baseline_top_n=0)
        out, meta = rx._apply_metric(rows(), cfg, fake_theme)
        by = {r["oracle_id"]: r for r in out}
        check(approx(by["hub"]["revival_lift"], 100.0 / 201.0, 1e-6),
              "lift == new_support / (baseline + PRIOR)")
        check(approx(by["sleeper"]["revival_lift"], 20.0 / 2.0, 1e-6),
              "low-baseline card gets the high lift")
        check(by["sleeper"]["revival_strength"] > by["hub"]["revival_strength"],
              "lift ranks the sleeper ABOVE the hub (the whole point)")
        check(by["tiny"]["revival_strength"] == 0.0
              and by["tiny"]["revival_lift"] is None,
              "min-new-support gate disqualifies a near-zero-support card")
        check(meta["passed_min_new_support_gate"] == 2, "gate count reported")

        # PRIOR floor: raising it must compress lift toward the raw ratio.
        cfg2 = rx.Config(target_set="x", data_root=Path("."), metric="lift",
                         prior=100.0, min_new_support=5.0, baseline_top_n=0)
        out2 = {r["oracle_id"]: r for r in rx._apply_metric(rows(), cfg2, fake_theme)[0]}
        check(out2["sleeper"]["revival_lift"] < by["sleeper"]["revival_lift"],
              "a larger PRIOR damps the small-baseline blow-up")
        check(out2["sleeper"]["revival_lift"] == round(20.0 / 101.0, 6),
              "PRIOR enters the denominator exactly")

        # Two-stage truncation.
        cfg3 = rx.Config(target_set="x", data_root=Path("."), metric="lift",
                         prior=1.0, min_new_support=5.0, baseline_top_n=1)
        out3, meta3 = rx._apply_metric(rows(), cfg3, fake_theme)
        b3 = {r["oracle_id"]: r for r in out3}
        check(meta3["baseline_evaluated"] == 1 and meta3["baseline_truncated"] is True,
              "two-stage truncation is applied and disclosed")
        check(b3["hub"]["revival_lift"] is not None
              and b3["sleeper"]["revival_lift"] is None,
              "truncation keeps the top raw-sum card, drops the rest")
        check("pre-truncated" in meta3["truncation_note"],
              "the truncation note discloses the raw-sum pre-truncation bias")
    finally:
        rx.baseline_support = real


@with_engine
def test_metric_concentration():
    """Brief C §3 candidate 2 — strongest-enabler ordering, top-k mean."""
    print("\n[C] metric=concentration: strongest enabler")
    rows = [
        # diffuse hub: many weak touches summing high
        {"oracle_id": "diffuse", "raw_sum_diagnostic": 100.0,
         "top_k_edges": [2.0, 1.9, 1.8], "themes_strengthened": []},
        # focused: one very strong specific enabler
        {"oracle_id": "focused", "raw_sum_diagnostic": 12.0,
         "top_k_edges": [9.0, 1.0, 0.5], "themes_strengthened": []},
    ]
    cfg = rx.Config(target_set="x", data_root=Path("."), metric="concentration",
                    concentration_k=1)
    out = {r["oracle_id"]: r for r in rx._apply_metric([dict(r) for r in rows], cfg, {})[0]}
    check(out["focused"]["revival_strength"] == 9.0,
          "k=1 ranks by the single strongest edge")
    check(out["focused"]["revival_strength"] > out["diffuse"]["revival_strength"],
          "concentration ranks the focused card above the diffuse hub")

    cfg3 = rx.Config(target_set="x", data_root=Path("."), metric="concentration",
                     concentration_k=3)
    out3 = {r["oracle_id"]: r for r in rx._apply_metric([dict(r) for r in rows], cfg3, {})[0]}
    check(approx(out3["focused"]["revival_strength"], (9.0 + 1.0 + 0.5) / 3),
          "k=3 uses the mean of the top-3 edges")
    check(approx(out3["diffuse"]["revival_strength"], (2.0 + 1.9 + 1.8) / 3),
          "k=3 mean computed per card")

    empty = rx._apply_metric(
        [{"oracle_id": "z", "raw_sum_diagnostic": 0.0, "top_k_edges": [],
          "themes_strengthened": []}], cfg, {})[0]
    check(empty[0]["revival_strength"] == 0.0, "no edges -> zero, no crash")


@with_engine
def test_raw_sum_diagnostic_retained():
    """Brief C §6 — the raw sum must survive every metric, for auditability."""
    print("\n[C] raw sum retained as a diagnostic under every metric")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_fixture(root)
        base = None
        for metric in rx.METRICS:
            r = rx.extract(rx.Config(target_set="new", data_root=root,
                                     min_tier="noise", metric=metric,
                                     min_new_support=0.0, baseline_top_n=0))
            sums = {x["oracle_id"]: x["raw_sum_diagnostic"] for x in r["watchlist"]}
            check(all(v > 0 for v in sums.values()),
                  f"metric={metric}: raw_sum_diagnostic present and non-zero")
            if base is None:
                base = sums
            else:
                check(sums == base,
                      f"metric={metric}: raw sum is IDENTICAL across metrics "
                      f"(the metric changes ranking, never the underlying edges)")
            check(r["header"]["metric"]["metric"] == metric,
                  f"metric={metric}: header records the active metric")


@with_engine
def test_set_invariance_harness():
    """Brief C §5 test 2 — the Jaccard harness itself must be correct."""
    print("\n[C] set-invariance harness (top-k Jaccard)")
    a = [{"oracle_id": c} for c in "abcde"]
    check(rx.top_k_jaccard(a, a, 5) == 1.0, "identical top-5 -> overlap 1.0")
    b = [{"oracle_id": c} for c in "fghij"]
    check(rx.top_k_jaccard(a, b, 5) == 0.0, "disjoint top-5 -> overlap 0.0")
    c = [{"oracle_id": x} for x in "abcfg"]
    check(approx(rx.top_k_jaccard(a, c, 5), 3 / 7), "partial overlap = |∩|/|∪|")
    check(rx.top_k_jaccard(a, b, 0) == 0.0, "k=0 -> 0.0, no ZeroDivisionError")
    check(rx.top_k_jaccard([], [], 5) == 0.0, "two empty lists -> 0.0")
    check(rx.top_k_jaccard(a, b, 100) == 0.0, "k beyond list length is safe")


@with_engine
def test_direction_a_cut_is_exclusive():
    """
    Brief C §9 housekeeping — pins the Direction-A cap CONSTANT at 100.

    HONEST SCOPE (corrected after audit): this does NOT pin the `>` vs `>=`
    operator at synergy_graph.py:679, and no test can. At exactly 100 eligible
    producers the two are a semantic no-op — `>` skips truncation, `>=` sorts
    and takes [:100], yielding the same set. Mutating the operator leaves this
    test green, by construction. The asymmetry with Direction-B is real: there
    `>=` IS observable (saturated vs not at exactly 100), which is why
    test_saturation_boundary_is_inclusive has teeth and this one cannot.
    What this test does pin, usefully, is that the cap fires at 100 and keeps
    exactly 100.
    """
    print("\n[C/§9] Direction-A exact cut is exclusive (>, not >=)")
    for n_producers, expect_linked in ((100, 100), (101, 100)):
        G = nx.Graph()
        for i in range(n_producers):
            p = node(f"ap-{i:04d}", f"AP {i}", roles={"token_generation": 0.9},
                     score=float(i))
            G.add_node(p.oracle_id, data=p)
        theme = rx.build_theme_index(G, ENGINE)
        s = rx.score_new_card(
            FakeClassification(roles=[("sacrifice_outlet", 0.9)],
                               events=[("creature_death", 0.7)]), theme)
        linked = sum(1 for oid in s
                     if "implicit:creature_death" in s[oid]["reasons"])
        check(linked == expect_linked,
              f"{n_producers} producers -> {expect_linked} implicit links "
              f"(got {linked}); the cap keeps exactly 100")


def test_dfc_helpers():
    print("\n[aux] DFC-safe text helpers (scryfall-data canonical version)")
    dfc = {"layout": "transform", "card_faces": [
        {"oracle_text": "Front.", "type_line": "Creature"},
        {"oracle_text": "Back.", "type_line": "Land"}]}
    check(rx.get_oracle_text(dfc) == "Front. | FACE_BREAK | Back.",
          "DFC oracle text joins both faces")
    check(rx.get_type_line(dfc) == "Creature // Land", "DFC type line joins both faces")
    check(rx.get_oracle_text({"layout": "normal"}) == "", "missing oracle_text -> ''")
    check(rx.get_oracle_text({"layout": "normal", "oracle_text": None}) == "",
          "null oracle_text -> '' (no crash)")
    check("double_faced_token" in rx.MULTI_FACE_LAYOUTS
          and "art_series" in rx.MULTI_FACE_LAYOUTS,
          "uses the canonical layout set, not the narrower nested copies")


def main():
    print("=" * 70)
    print("test_revival_extractor.py")
    print("=" * 70)
    test_rules()
    test_shared_role_floor()
    test_exclusion()
    test_extract()
    test_complement_reason_order_is_hash_stable()
    test_implicit_cap_and_saturation()
    test_saturation_boundary_is_inclusive()
    test_header_limitations_match_behaviour()
    test_header_strength_limitation_is_metric_aware()
    test_price_snapshot_pin()
    test_pinned_determinism()
    test_exclusion_end_to_end()
    test_baseline_is_same_scale()
    test_metric_lift()
    test_metric_concentration()
    test_raw_sum_diagnostic_retained()
    test_set_invariance_harness()
    test_direction_a_cut_is_exclusive()
    test_dfc_helpers()
    print("\n" + "=" * 70)
    if FAILURES:
        print(f"FAILED ({len(FAILURES)}):")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
