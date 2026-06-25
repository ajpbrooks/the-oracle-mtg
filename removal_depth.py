"""
removal_depth.py -- F3 broad color-pair removal-depth signal (INSTRUMENTATION ONLY).

Computes, per color pair, a removal-depth number from a set's screened pool using a
BROAD, type-UNRESTRICTED removal definition. This is a standalone MEASUREMENT signal a
future (gated) §4 ceiling fix can consume; it does NOT change any ceiling formula, the
type->ceiling table, or the min()/final_removal composition.

WHY BROAD (finding F2, phase_10c_color_pair_ceilings_investigation_brief.md):
    Stage 1's `_detect_removal` is INSTANT/SORCERY-GATED -- it returns False for any card
    whose type_line lacks "Instant"/"Sorcery" (stage1_card_loader.py:118-119). On Marvel it
    reads UB black removal as 3, missing the permanent-borne sources (creature ETB/activated,
    enchantments, artifacts, sagas). A depth signal built on `is_removal` would read a
    removal-DEEP pair as removal-SHALLOW and fail to measure the very ceiling bug §4 targets.
    So this module drops ONLY the type gate; the strict patterns are the project's own.

TWO TIERS (the §3 investigation, phase_10c_f3_removal_depth_s3_investigation.md):
    strict  = the project's CORE vocabulary (clean targeted/mass destroy-exile-damage-debuff):
              stage1_card_loader._REMOVAL_PATTERNS + _is_permanent_stat_reduction (hard) and
              the loader's is_pseudo_removal patterns (pseudo) -- type gate dropped, self-target
              guard kept. This is what the parked build caught (msh mono-black 6 / B-in-ci 8).
    liberal = strict PLUS 8 EXTENDED families (mass each-creature, exile/destroy-each, up-to-one,
              damage-to-any-target, edict, trigger-destroy-it, bite-twice, static opp-anthem).
              These reconcile the discredited "~13" (= the liberal-weighted B-in-ci = 14.0).

WEIGHTING: hard = 1.0, pseudo = 0.5 (the profiler convention). Hard wins on overlap.

OPERATIONALIZATION: removal depth of color pair {X,Y} = Σ over screened-pool cards with
    color_identity ⊆ {X,Y} (colorless incl.) that PASS the base_quality screen of {weight}.
    Per pair we emit FOUR numbers (kickoff §2):
        hard_depth    = Σ 1.0 over hard cards          (any tier)
        pseudo_depth  = Σ 0.5 over pseudo cards         (any tier)
        strict_depth  = Σ weight over STRICT-tier cards (clean/unconditional vocab)
        liberal_depth = Σ weight over ALL cards         (= hard_depth + pseudo_depth)
    (so strict_depth ≤ liberal_depth; liberal_depth == hard_depth + pseudo_depth.)
    A `mar_depth` split is also emitted because the msh-main-set vs mar-bonus-sheet choice is
    a load-bearing knob (§3.4). The screened JSON carries `base_quality_score` but NO per-card
    removal flag or oracle text, so depth is recomputed from card data via the loader.

THE STRICT-vs-LIBERAL CANONICAL DEFINITION IS AN ANTHONY RULE-4 CALL (§7.1). This module
emits BOTH counts + a per-card audit (name, set, pairs, bucket, weight, tier, matched rule,
note) so the boundary is settled by inspection, not by Code's default.

Usage (run from the MAIN checkout so oracle_cards.json resolves for tmt):
    python removal_depth.py --set msh        # Marvel 314-card pool (msh 256 + mar 58)
    python removal_depth.py --set tmt        # needs oracle_cards.json present
    python removal_depth.py --set sos        # 6 lived SOS sealed pools (stage2_anchor_pools.json)
    python removal_depth.py --pool <screened.json> --cards <cards.json>
    python removal_depth.py --set msh --reconcile     # print the "13" reconciliation block
Artifacts (JSON + per-card CSV audit) are written to --out (default: a dir next to this
script) so a run from any CWD still commits its outputs to the worktree. Exit code always 0
(diagnostic instrumentation, not a gate).
"""
import argparse
import csv
import json
import re
import sys
from itertools import combinations
from pathlib import Path

# Reuse the project's own removal definitions; we drop ONLY the instant/sorcery type gate.
from stage1_card_loader import (
    _REMOVAL_PATTERNS,
    _is_permanent_stat_reduction,
    _detect_removal,            # narrow (i/s-gated) -- imported ONLY for the F2 contrast column
    load_card_from_scryfall,
)

COLORS = ["W", "U", "B", "R", "G"]
PAIRS = ["".join(p) for p in combinations(COLORS, 2)]   # WU WB WR WG UB UR UG BR BG RG
HARD, PSEUDO = 1.0, 0.5

# F5 emitted removal_density baseline (a DIFFERENT metric than depth -- side-by-side
# plausibility only; do NOT tune depth to match). Source: ceilings brief F5 table.
F5_EMITTED = {
    "msh": {"UB": 2.0, "WG": 2.5},
    "tmt": {"WB": 4.5, "WG": 2.0, "UB": 2.0, "UR": 2.0, "UG": 1.5,
            "BG": 4.5, "RG": 2.5, "WU": 2.5, "WR": 3.5, "BR": 4.5},
    "sos": {"WB": 5.0, "BG": 2.0, "UR": 1.5, "WR": 4.0, "UG": 1.5},
}

# Per-set registry. mode="screened_pool": read passer names from a screened JSON, join to a
# card-data file. mode="anchor_pools": iterate full sealed pools (cards inline; no screen flag).
SET_REGISTRY = {
    "msh": {"mode": "screened_pool",
            "pool": "phase_10a_profiler_outputs/msh_claude_opus_4_6_20260614T150313Z_screened.json",
            "cards": "marvel_msh_card_data.json"},
    "tmt": {"mode": "screened_pool",
            "pool": "phase_10a_profiler_outputs/tmt_claude_opus_4_6_20260612T172620Z_screened.json",
            "cards": "oracle_cards.json"},
    "sos": {"mode": "anchor_pools",
            "pools": "stage2_anchor_pools.json"},
}

# ===========================================================================
# THE PATTERN SET -- one inspectable place (mirrors structural_flags.py discipline).
# Thresholds/patterns live HERE and nowhere else. tier ∈ {strict, liberal}; bucket weight
# ∈ {HARD, PSEUDO}. The audit reports the matched rule so every classification is checkable.
# ===========================================================================

# Self-target guard, verbatim from stage1_card_loader._detect_removal:132 -- "exile/destroy/
# deal damage to target ... creature you control" is flicker/pump/Fling, not removal.
_SELF_TARGET_GUARD = re.compile(
    r"(?:exile|destroy|deals? \d+ damage to) target (?:\w+ )*creature you control")

# STRICT pseudo: the loader is_pseudo_removal patterns (stage1_card_loader.py:680-684),
# copied verbatim with the type gate dropped. (id, regex)
_STRICT_PSEUDO = [
    ("temp_-X/-Y_until_eot", re.compile(r"target (?:\w+ )*creature gets -[3-9]/-\d+ until end of turn")),
    ("temp_-X/-Y_until_eot", re.compile(r"target (?:\w+ )*creature gets -\d+/-[3-9] until end of turn")),
    ("bite_its_power",       re.compile(r"deals damage equal to its power to target (?:\w+ )*creature")),
    ("fight",                re.compile(r"fights? (?:up to one )?target (?:\w+ )*creature (?:an )?(?:opponent|they) control")),
]

# LIBERAL extended families (the §3.3 taxonomy). (id, weight, regex, note). Order = priority.
_LIBERAL = [
    ("mass_destroy_exile_each",   HARD,   re.compile(r"(?:destroy|exile) each (?:other )?creature"),
        "mass/partial wipe (mana-value/odd-even); conditional"),
    ("up_to_one_destroy",         HARD,   re.compile(r"destroy up to one target (?:\w+ )*(?:creature|permanent)"),
        "may hit nothing; often saga-gated"),
    ("damage_to_any_target",      HARD,   re.compile(r"deals \d+ damage to any target"),
        "pinger; equipment combat-triggers precision-guarded out (§7.5)"),
    ("edict_sacrifice",           HARD,   re.compile(r"(?:each player|each opponent|target player|target opponent) sacrifices? a creature"),
        "opponent chooses the body; anchored to edict phrasing (not sac-cost)"),
    ("trigger_destroy_it",        HARD,   re.compile(r"deals (?:combat )?damage to you, destroy it"),
        "reactive / repeatable"),
    ("bite_twice_power",          HARD,   re.compile(r"deals damage equal to twice its power to (?:up to one target |target )?creature"),
        "one-sided fight; immediate fight/bite = hard per kickoff §3.3 + F7 (§7.4)"),
    ("mass_each_creature_debuff", PSEUDO, re.compile(r"each (?:other )?creature (?:you don't control )?gets -\d+/-\d+"),
        "mass shrink; small base (e.g. -1/-1)"),
    ("static_opp_anthem",         PSEUDO, re.compile(r"creatures your opponents control get -\d+/-\d+"),
        "anthem-on-a-body (§7.2: count or exclude)"),
]

# Precision guard for damage_to_any_target: an equipment whose EQUIPPED CREATURE deals the
# damage (Sword of Fire and Ice et al.) is evasion/value, not removal depth (§7.5).
_EQUIP_DAMAGE_GUARD = re.compile(r"equipped creature deals (?:combat )?damage")


def _strict_hard_rule(text):
    """Return the matched STRICT-hard clause (the regex source, for the audit), or None.
    Mirrors detect_broad_hard but reports WHICH clause fired."""
    for p in _REMOVAL_PATTERNS:
        if re.search(p, text):
            return p
    if _is_permanent_stat_reduction(text):
        return "permanent -X/-Y (no 'until end of turn')"
    return None


def classify(oracle_text):
    """Classify a card's oracle_text. Return dict(bucket, weight, tier, rule, note) or None.
    Order: strict-hard (guarded) -> strict-pseudo -> liberal families. First match wins."""
    if not oracle_text:
        return None
    text = oracle_text.lower()

    # 1. strict hard (self-target guard nullifies only the strict-hard match)
    hr = _strict_hard_rule(text)
    if hr and not _SELF_TARGET_GUARD.search(text):
        return {"bucket": "hard", "weight": HARD, "tier": "strict", "rule": hr, "note": ""}

    # 2. strict pseudo
    for rid, rx in _STRICT_PSEUDO:
        if rx.search(text):
            return {"bucket": "pseudo", "weight": PSEUDO, "tier": "strict", "rule": rid, "note": ""}

    # 3. liberal extended
    for rid, weight, rx, note in _LIBERAL:
        if rx.search(text):
            if rid == "damage_to_any_target" and _EQUIP_DAMAGE_GUARD.search(text):
                continue   # equipment combat trigger -- not removal depth
            return {"bucket": "hard" if weight == HARD else "pseudo",
                    "weight": weight, "tier": "liberal", "rule": rid, "note": note}
    return None


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
def _resolve(path):
    """Resolve a path against CWD then the script's own directory (so the module runs from
    either the main checkout or the worktree)."""
    p = Path(path)
    if p.exists():
        return p
    alt = Path(__file__).resolve().parent / path
    return alt if alt.exists() else p


def _card_list(raw):
    """Normalize a card-data file to a list of Scryfall dicts (bare list, or {'cards': [...]})."""
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict) and isinstance(raw.get("cards"), list):
        return raw["cards"]
    raise ValueError("unrecognized card-data shape (expected list or {'cards': [...]})")


def build_card_index(cards_path):
    """name -> Scryfall dict, with a front-face fallback for DFC names."""
    raw = json.loads(_resolve(cards_path).read_text(encoding="utf-8"))
    idx = {}
    for c in _card_list(raw):
        nm = c.get("name", "")
        if not nm:
            continue
        idx.setdefault(nm, c)
        if " // " in nm:
            idx.setdefault(nm.split(" // ")[0], c)
    return idx


def load_pool(pool_path):
    """Return (passer_names, screen_applied). Passers come from `passes_base_quality_screen`
    (a field read). Old-format pools lacking card_assignments -> all cards, screen_applied=False."""
    d = json.loads(_resolve(pool_path).read_text(encoding="utf-8"))
    if isinstance(d, dict) and "card_assignments" in d:
        names = [c["name"] for c in d["card_assignments"] if c.get("passes_base_quality_screen")]
        return names, True
    return [c["name"] for c in _card_list(d)], False


# ---------------------------------------------------------------------------
# Classification over a card collection -> audit rows
# ---------------------------------------------------------------------------
def _source_bucket(type_line):
    if "Creature" in type_line:
        return "creature-borne"
    if "Instant" in type_line or "Sorcery" in type_line:
        return "instant/sorcery"
    return "other-permanent"


def classify_cards(name_to_scryfall, names):
    """Classify each named card. Return (rows, missing, skipped). Each row is a removal source
    with its color_identity, set, bucket/weight/tier/rule, source bucket, and narrow flag."""
    rows, missing, skipped = [], [], []
    for name in names:
        sd = name_to_scryfall.get(name)
        if sd is None:
            missing.append(name)
            continue
        card = load_card_from_scryfall(sd)   # None for lands/tokens (never removal)
        if card is None:
            skipped.append(name)
            continue
        res = classify(card.oracle_text)
        if res is None:
            continue
        ci = frozenset(sd.get("color_identity", []))
        rows.append({
            "name": name,
            "set": sd.get("set", "?"),
            "ci": ci,
            "ci_str": "".join(sorted(ci)) or "C",
            "bucket": res["bucket"], "weight": res["weight"],
            "tier": res["tier"], "rule": res["rule"], "note": res["note"],
            "src": _source_bucket(card.type_line),
            "pairs": [p for p in PAIRS if ci <= set(p)],
            "narrow": _detect_removal(card.type_line, card.oracle_text)[0],
        })
    return rows, missing, skipped


def pair_depths(rows):
    """Per-pair {hard, pseudo, strict, liberal, mar} over cards with color_identity ⊆ pair."""
    out = {}
    for p in PAIRS:
        ps = set(p)
        inp = [r for r in rows if r["ci"] <= ps]
        hard = sum(r["weight"] for r in inp if r["bucket"] == "hard")
        pseudo = sum(r["weight"] for r in inp if r["bucket"] == "pseudo")
        strict = sum(r["weight"] for r in inp if r["tier"] == "strict")
        out[p] = {"hard": round(hard, 1), "pseudo": round(pseudo, 1),
                  "strict": round(strict, 1), "liberal": round(hard + pseudo, 1),
                  "mar": round(sum(r["weight"] for r in inp if r["set"] == "mar"), 1)}
    return out


def color_depth(rows, color):
    """strict/liberal weighted depth for mono-`color` (ci=={color}) and color-in-ci cuts."""
    def agg(subset):
        strict = sum(r["weight"] for r in subset if r["tier"] == "strict")
        liberal = sum(r["weight"] for r in subset)
        return {"n": len(subset), "strict": round(strict, 1), "liberal": round(liberal, 1)}
    mono = [r for r in rows if r["ci"] == frozenset({color})]
    incol = [r for r in rows if color in r["ci"]]
    return {"mono": agg(mono), "in_ci": agg(incol)}


# ---------------------------------------------------------------------------
# Report + artifacts
# ---------------------------------------------------------------------------
def _depth_table(pair_d, set_code, header="Per-pair removal depth"):
    emitted = F5_EMITTED.get(set_code, {}) if set_code else {}
    print("\n  %s (sorted by liberal depth):" % header)
    print("    %-5s %7s %7s %7s %7s %7s   %s"
          % ("pair", "strict", "liberal", "hard", "pseudo", "mar", "F5 ref (diff metric)"))
    for p in sorted(PAIRS, key=lambda x: -pair_d[x]["liberal"]):
        d = pair_d[p]
        ref = emitted.get(p)
        ref_s = ("%.1f" % ref) if ref is not None else "-"
        print("    %-5s %7.1f %7.1f %7.1f %7.1f %7.1f   %s"
              % (p, d["strict"], d["liberal"], d["hard"], d["pseudo"], d["mar"], ref_s))


def _reconcile_block(rows, set_code=None):
    """Print strict vs liberal for black with the mar split + the UB>>UG black-vs-green anchor
    sanity. The discredited-'13'/'6-8' reconciliation lines are the MARVEL (msh) proof case."""
    b = color_depth(rows, "B")
    g = color_depth(rows, "G")
    mar_b = sum(r["weight"] for r in rows if "B" in r["ci"] and r["set"] == "mar")
    print("\n  --- BLACK removal depth (strict vs liberal vocabulary; mar bonus-sheet split) ---")
    print("    black mono ({B}):  strict %.1f  |  liberal %.1f" % (b["mono"]["strict"], b["mono"]["liberal"]))
    print("    black B-in-ci:     strict %.1f  |  liberal %.1f   (of liberal, %.1f is mar bonus-sheet)"
          % (b["in_ci"]["strict"], b["in_ci"]["liberal"], mar_b))
    if set_code == "msh":
        print("    => MARVEL anchor: discredited '~13' == the LIBERAL-weighted B-in-ci; corrected")
        print("       '6-8' == STRICT (mono 5-6, B-in-ci 7-8). The gap is strict-vs-liberal vocab.")
    print("\n  --- UB >> UG ANCHOR SANITY (directional; NOT a tuning target) ---")
    print("    black (UB-defining):  mono strict %.1f/lib %.1f | in-ci strict %.1f/lib %.1f"
          % (b["mono"]["strict"], b["mono"]["liberal"], b["in_ci"]["strict"], b["in_ci"]["liberal"]))
    print("    green (UG-defining):  mono strict %.1f/lib %.1f | in-ci strict %.1f/lib %.1f"
          % (g["mono"]["strict"], g["mono"]["liberal"], g["in_ci"]["strict"], g["in_ci"]["liberal"]))
    dom = b["in_ci"]["liberal"] > g["in_ci"]["liberal"] and b["mono"]["liberal"] > g["mono"]["liberal"]
    print("    VERDICT: UB %s UG  (black depth %s green depth on both cuts)"
          % (("DOMINATES" if dom else "DOES NOT dominate"), (">" if dom else "<=")))
    return dom


def report(res, set_code=None, verbose=False, reconcile=False):
    print("\n=== Removal-depth signal (BROAD, type-unrestricted) :: %s ===" % res["label"])
    print("pool:  %s" % res["pool"])
    print("cards: %s" % res["cards"])
    print("screen: %s (%d cards)"
          % ("passes_base_quality_screen" if res["screen_applied"]
             else "NO screen flag -> all counted", res["n_cards"]))
    if res["missing"]:
        print("  WARN: %d name(s) absent from card data: %s"
              % (len(res["missing"]), ", ".join(res["missing"][:6])))
    if res["skipped"]:
        print("  note: %d card(s) skipped by loader (lands/tokens/empty DFC faces)" % len(res["skipped"]))
    n_hard = sum(1 for r in res["rows"] if r["bucket"] == "hard")
    n_pseudo = sum(1 for r in res["rows"] if r["bucket"] == "pseudo")
    n_strict = sum(1 for r in res["rows"] if r["tier"] == "strict")
    print("  removal sources: %d hard + %d pseudo  (%d strict / %d liberal-only)"
          % (n_hard, n_pseudo, n_strict, len(res["rows"]) - n_strict))
    _depth_table(res["pair_depth"], set_code)
    if reconcile and any("B" in r["ci"] for r in res["rows"]):
        res["ub_dominates_ug"] = _reconcile_block(res["rows"], set_code)
    if verbose:
        print("\n  per-card audit (removal sources):")
        for r in sorted(res["rows"], key=lambda r: (r["tier"], r["ci_str"], -r["weight"], r["name"])):
            print("    [%-7s/%-6s] %-34s %-5s %-3s %s"
                  % (r["tier"], r["bucket"], r["name"][:34], r["set"], r["ci_str"], r["rule"][:38]))


def write_artifacts(res, out_dir, tag):
    """Write the structured JSON + a per-card CSV audit. Returns the two paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # JSON (pair tables + reconciliation-ready rows)
    json_path = out_dir / ("%s_removal_depth.json" % tag)
    payload = {
        "label": res["label"], "pool": res["pool"], "cards": res["cards"],
        "screen_applied": res["screen_applied"], "n_cards": res["n_cards"],
        "pair_depth": res["pair_depth"],
        "rows": [{k: (sorted(v) if isinstance(v, (set, frozenset)) else v)
                  for k, v in r.items() if k != "ci"} for r in res["rows"]],
        "missing": res["missing"], "skipped_count": len(res["skipped"]),
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    # CSV audit (Anthony-friendly; one row per removal source)
    csv_path = out_dir / ("%s_removal_audit.csv" % tag)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "set", "color_identity", "pairs", "bucket", "weight",
                    "tier", "matched_rule", "note", "narrow_is_removal"])
        for r in sorted(res["rows"], key=lambda r: (r["tier"], r["ci_str"], -r["weight"], r["name"])):
            w.writerow([r["name"], r["set"], r["ci_str"], " ".join(r["pairs"]),
                        r["bucket"], r["weight"], r["tier"], r["rule"], r["note"], r["narrow"]])
    return json_path, csv_path


# ---------------------------------------------------------------------------
# Per-mode runners
# ---------------------------------------------------------------------------
def run_screened_pool(pool, cards, label):
    passer_names, screen_applied = load_pool(pool)
    idx = build_card_index(cards)
    rows, missing, skipped = classify_cards(idx, passer_names)
    return {"label": label, "pool": Path(str(pool)).name, "cards": Path(str(cards)).name,
            "screen_applied": screen_applied, "n_cards": len(passer_names),
            "rows": rows, "pair_depth": pair_depths(rows), "missing": missing, "skipped": skipped}


def run_anchor_pools(pools_path):
    """SOS 6 lived pools: full Scryfall cards inline, no screen flag (all count)."""
    d = json.loads(_resolve(pools_path).read_text(encoding="utf-8"))
    results = []
    for pool in d["pools"]:
        # Unique full names only (the pool's cards carry full DFC names; no front-face
        # fallback here, so a removal-fronted DFC can't be double-counted under two keys).
        idx = {}
        for c in pool.get("cards", []):
            if c.get("name"):
                idx.setdefault(c["name"], c)
        rows, missing, skipped = classify_cards(idx, list(idx))
        pid = pool.get("pool_id", "?")
        main = "".join(sorted(pool.get("expected_main_colors", [])))
        results.append({
            "label": "%s (%s %s)" % (pid, main, pool.get("expected_archetype", "")),
            "pool": "stage2_anchor_pools.json::%s" % pid, "cards": "(inline)",
            "screen_applied": False, "n_cards": len(idx),
            "rows": rows, "pair_depth": pair_depths(rows), "missing": missing, "skipped": skipped,
            "_pid": pid, "_main": main})
    return results


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="F3 broad color-pair removal-depth signal (instrumentation)")
    ap.add_argument("--set", dest="set_code", choices=sorted(SET_REGISTRY),
                    help="resolve pool+cards from the per-set registry")
    ap.add_argument("--pool", help="path to a screened pool JSON (overrides --set)")
    ap.add_argument("--cards", help="path to card-data JSON (overrides --set)")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "phase_10c_f3_removal_depth_outputs"),
                    help="output dir for JSON + CSV audit (default: dir next to this script)")
    ap.add_argument("--verbose", action="store_true", help="print the per-card audit to stdout")
    ap.add_argument("--reconcile", action="store_true", help="print the '13' reconciliation + UB>>UG sanity")
    args = ap.parse_args(argv)

    # explicit --pool/--cards override
    if args.pool or args.cards:
        if not (args.pool and args.cards):
            ap.error("provide BOTH --pool and --cards, or use --set")
        if not _resolve(args.pool).exists() or not _resolve(args.cards).exists():
            print("ERROR: --pool or --cards not found.", file=sys.stderr)
            return 2
        res = run_screened_pool(args.pool, args.cards, Path(args.pool).stem)
        report(res, set_code=args.set_code, verbose=args.verbose, reconcile=args.reconcile)
        jp, cp = write_artifacts(res, args.out, Path(args.pool).stem)
        print("\n  artifacts: %s | %s" % (jp.name, cp.name))
        return 0

    if not args.set_code:
        ap.error("provide --set, or both --pool and --cards")

    reg = SET_REGISTRY[args.set_code]
    if reg["mode"] == "anchor_pools":
        if not _resolve(reg["pools"]).exists():
            print("ERROR: pools %s not found." % reg["pools"], file=sys.stderr)
            return 2
        results = run_anchor_pools(reg["pools"])
        for res in results:
            report(res, set_code=args.set_code, verbose=args.verbose, reconcile=args.reconcile)
            tag = "sos_%s" % res["_pid"].lower()
            jp, cp = write_artifacts(res, args.out, tag)
            print("\n  artifacts: %s | %s" % (jp.name, cp.name))
        # SOS own-pair summary vs F5 lived
        print("\n=== SOS 6-pool own-pair depth vs F5 lived removal_density ===")
        print("    %-7s %-6s %8s %8s   %s" % ("pool", "pair", "strict", "liberal", "F5 lived"))
        for res in results:
            pr = res["_main"]
            pair_key = next((p for p in PAIRS if set(p) == set(pr)), pr)
            d = res["pair_depth"].get(pair_key)
            f5 = F5_EMITTED["sos"].get(pair_key, "-")
            if d:
                print("    %-7s %-6s %8.1f %8.1f   %s"
                      % (res["_pid"], pair_key, d["strict"], d["liberal"], f5))
        return 0

    # screened_pool mode
    pool, cards = reg["pool"], reg["cards"]
    if not _resolve(pool).exists():
        print("ERROR: pool %s not found (run from the main checkout for tmt)." % pool, file=sys.stderr)
        return 2
    if not _resolve(cards).exists():
        print("ERROR: card data %s not found (oracle_cards.json is in the main checkout only)." % cards, file=sys.stderr)
        return 2
    res = run_screened_pool(pool, cards, args.set_code)
    report(res, set_code=args.set_code, verbose=args.verbose, reconcile=args.reconcile)
    jp, cp = write_artifacts(res, args.out, args.set_code)
    print("\n  artifacts: %s | %s" % (jp.name, cp.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
