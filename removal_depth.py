"""
removal_depth.py -- F3 broad color-pair removal-depth signal (INSTRUMENTATION ONLY).

Computes, per color pair, a removal-depth number from a set's screened pool using a
BROAD, type-UNRESTRICTED removal definition. This is a standalone measurement signal
a future (gated) §4 ceiling fix can consume; it does NOT change any ceiling formula,
the type->ceiling table, or the min()/final_removal composition.

WHY BROAD (finding F2, phase_10c_color_pair_ceilings_investigation_brief.md):
    Stage 1's `_detect_removal` is INSTANT/SORCERY-GATED -- it returns False for any
    card whose type_line lacks "Instant"/"Sorcery" (stage1_card_loader.py:118-119).
    On Marvel (msh) it therefore reads UB Black removal as 3, missing the 8/13 sources
    that sit on permanents (creature ETB/activated, enchantments, artifacts). A depth
    signal that reused `is_removal` would read UB as removal-SHALLOW and fail to measure
    the very bug §4 targets. So this module drops ONLY the type gate; the patterns are
    the project's own, reused (not reinvented).

OPERATIONALIZATION (finding F3, exactly):
    Removal depth of color pair {X,Y}
      = sum over screened-pool cards with color_identity subset of {X,Y} (colorless
        included) that PASS the base_quality screen
        of { 1.0 per hard-removal source, 0.5 per pseudo-removal source }.
    The screened profiler JSON carries `passes_base_quality_screen` + `base_quality_score`
    but NO per-card removal flag, so depth is recomputed from card data via the loader.

TAXONOMY (reused from the codebase, type gate dropped -- see detect_* below):
    hard   = stage1_card_loader._REMOVAL_PATTERNS + _is_permanent_stat_reduction
             (destroy/exile target creature|permanent, mass destroy/exile, fixed/X
              damage to target creature, permanent -X/-Y), minus the self-target guard.
    pseudo = the loader's is_pseudo_removal pattern block (big temporary -X/-Y until EOT,
             bite "deals damage equal to its power", fight). The codebase classifies
             fight/bite as PSEUDO (0.5), so this module does too -- "reuse, don't
             reinvent the pseudo half" (kickoff Step 1). Hard wins on overlap (no
             double-count).

Usage:
    python removal_depth.py --set msh            # primary F2 proof set (Marvel)
    python removal_depth.py --set tmt            # needs oracle_cards.json present
    python removal_depth.py --set sos
    python removal_depth.py --pool <screened.json> --cards <cards.json>
Exit code always 0 (diagnostic instrumentation, not a gate).
"""
import argparse
import json
import re
import sys
from itertools import combinations
from pathlib import Path

# Reuse the project's own removal definitions; we drop ONLY the type gate.
from stage1_card_loader import (
    _REMOVAL_PATTERNS,
    _is_permanent_stat_reduction,
    _detect_removal,            # narrow (instant/sorcery-gated) -- for the F2 gap proof
    load_card_from_scryfall,
)

COLORS = ["W", "U", "B", "R", "G"]
PAIRS = ["".join(p) for p in combinations(COLORS, 2)]   # WU WB WR WG UB UR UG BR BG RG

# F5 emitted removal_density baseline (different metric than depth -- side-by-side
# plausibility only; do NOT tune depth to match). Source: investigation brief F5 table.
F5_EMITTED = {
    "msh": {"UB": 2.0, "WG": 2.5},   # UB = the proof case; WG = secondary low flag
    "tmt": {"WB": 4.5, "WG": 2.0, "UB": 2.0, "UR": 2.0, "UG": 1.5,
            "BG": 4.5, "RG": 2.5, "WU": 2.5, "WR": 3.5, "BR": 4.5},
    "sos": {"WB": 5.0, "BG": 2.0, "UR": 1.5, "WR": 4.0, "GU": 1.5},
}

# Per-set defaults: (screened pool with passes_base_quality_screen, card-data source).
# Card data must carry color_identity + oracle_text + type_line per card.
#   msh -> marvel_msh_card_data.json : purpose-built 314-card Marvel data (in-tree).
#   tmt -> oracle_cards.json         : tmnt_cards.csv lacks color_identity; bulk covers 182/182.
#   sos -> phase_9_sos_cards.json    : old format, no screen flag -> all pool cards counted (caveat).
SET_REGISTRY = {
    "msh": {
        "pool": "phase_10a_profiler_outputs/msh_claude_opus_4_6_20260614T150313Z_screened.json",
        "cards": "marvel_msh_card_data.json",
    },
    "tmt": {
        "pool": "phase_10a_profiler_outputs/tmt_claude_opus_4_6_20260612T172620Z_screened.json",
        "cards": "oracle_cards.json",
    },
    "sos": {
        "pool": "phase_9_sos_cards.json",
        "cards": "phase_9_sos_cards.json",
    },
}


# ---------------------------------------------------------------------------
# Broad (type-UNRESTRICTED) detectors -- the F2 lesson, reused not reinvented.
# ---------------------------------------------------------------------------
# Self-target guard, copied verbatim from stage1_card_loader._detect_removal:132 --
# "exile/destroy/deal damage to target ... creature YOU CONTROL" is flicker/pump/Fling,
# not removal.
_SELF_TARGET_GUARD = re.compile(
    r"(?:exile|destroy|deals? \d+ damage to) target (?:\w+ )*creature you control"
)

# Pseudo-removal patterns, copied verbatim from stage1_card_loader (the is_pseudo_removal
# block, :680-684). Type gate dropped; the codebase keeps fight/bite as PSEUDO.
_PSEUDO_PATTERNS = [
    r"target (?:\w+ )*creature gets -[3-9]/-\d+ until end of turn",      # big temp debuff
    r"target (?:\w+ )*creature gets -\d+/-[3-9] until end of turn",      # big temp debuff
    r"deals damage equal to its power to target (?:\w+ )*creature",     # bite
    r"fights? (?:up to one )?target (?:\w+ )*creature (?:an )?(?:opponent|they) control",  # fight
]


def detect_broad_hard(type_line, oracle_text):
    """Hard removal on ANY card type. Mirrors _detect_removal's pattern test minus the
    'Sorcery/Instant in type_line' gate, keeping the self-target guard. Conservative:
    same verbs the project already trusts (destroy/exile/mass/damage-to-creature, plus
    permanent -X/-Y)."""
    if not oracle_text:
        return False
    text = oracle_text.lower()
    is_hard = (
        any(re.search(p, text) for p in _REMOVAL_PATTERNS)
        or _is_permanent_stat_reduction(text)
    )
    if not is_hard:
        return False
    if _SELF_TARGET_GUARD.search(text):
        return False
    return True


def detect_broad_pseudo(type_line, oracle_text, is_hard):
    """Pseudo removal on ANY card type. Mirrors the loader's is_pseudo_removal patterns
    minus the type gate. Hard wins on overlap (is_hard guard) so no card is double-counted."""
    if is_hard or not oracle_text:
        return False
    text = oracle_text.lower()
    return any(re.search(p, text) for p in _PSEUDO_PATTERNS)


def classify_card(card, oracle_text, type_line):
    """Return ('hard'|'pseudo'|None, weight). Uses the broad detectors."""
    hard = detect_broad_hard(type_line, oracle_text)
    if hard:
        return "hard", 1.0
    if detect_broad_pseudo(type_line, oracle_text, hard):
        return "pseudo", 0.5
    return None, 0.0


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
def _resolve(path):
    """Resolve a path against CWD then the script's own directory (so the module runs
    from either the worktree root or the main checkout)."""
    p = Path(path)
    if p.exists():
        return p
    alt = Path(__file__).resolve().parent / path
    return alt if alt.exists() else p


def _card_list(raw):
    """Normalize a card-data file to a list of Scryfall dicts.
    Accepts a bare list (oracle_cards.json) or {... 'cards': [...]} (per-set files)."""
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
    """Return (passer_names, screen_applied). Screen passers come from the JSON's
    `passes_base_quality_screen` flag (a read -- no recompute). For old-format pool
    files lacking card_assignments, all cards count and screen_applied=False (caveat)."""
    d = json.loads(_resolve(pool_path).read_text(encoding="utf-8"))
    if isinstance(d, dict) and "card_assignments" in d:
        names = [c["name"] for c in d["card_assignments"]
                 if c.get("passes_base_quality_screen")]
        return names, True
    # old format: a {'cards': [...]} pool with no per-card screen flag
    return [c["name"] for c in _card_list(d)], False


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
def _source_bucket(type_line):
    if "Creature" in type_line:
        return "creature-borne"
    if "Instant" in type_line or "Sorcery" in type_line:
        return "instant/sorcery"
    return "other-permanent"


def analyze(pool_path, cards_path):
    passer_names, screen_applied = load_pool(pool_path)
    idx = build_card_index(cards_path)

    rows, missing = [], []
    for name in passer_names:
        sd = idx.get(name)
        if sd is None:
            missing.append(name)
            continue
        card = load_card_from_scryfall(sd)      # None for lands/tokens -- never removal
        if card is None:
            continue
        ci = frozenset(sd.get("color_identity", []))
        kind, weight = classify_card(card, card.oracle_text, card.type_line)
        if kind is None:
            continue
        rows.append({
            "name": name, "ci": ci, "kind": kind, "weight": weight,
            "bucket": _source_bucket(card.type_line),
            "narrow": _detect_removal(card.type_line, card.oracle_text)[0],
        })

    # Per-pair depth: card in pair P iff color_identity subset of P (colorless in all).
    pair_depth = {p: 0.0 for p in PAIRS}
    for r in rows:
        for p in PAIRS:
            if r["ci"] <= set(p):
                pair_depth[p] += r["weight"]

    return {
        "pool": str(pool_path), "cards": str(cards_path),
        "screen_applied": screen_applied, "n_passers": len(passer_names),
        "rows": rows, "pair_depth": pair_depth, "missing": missing,
    }


def _black_proof(rows):
    """Reproduce F2: broad vs narrow mono-black removal count + source breakdown.
    Mono-black = color_identity exactly {B} (the 'main-set black removal' cut)."""
    mb = [r for r in rows if r["ci"] == frozenset({"B"})]
    broad = [r for r in mb if r["kind"] in ("hard", "pseudo")]
    narrow = [r for r in mb if r["narrow"]]
    buckets = {"creature-borne": 0, "other-permanent": 0, "instant/sorcery": 0}
    for r in broad:
        buckets[r["bucket"]] += 1
    return {
        "broad_count": len(broad),
        "broad_weight": round(sum(r["weight"] for r in broad), 2),
        "narrow_count": len(narrow),
        "buckets": buckets,
        "cards": broad,
    }


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def report(res, set_code=None, verbose=False):
    print("\n=== Removal-depth signal (BROAD, type-unrestricted) ===")
    print("pool:  %s" % Path(res["pool"]).name)
    print("cards: %s" % Path(res["cards"]).name)
    print("screen: %s (%d screened-pool cards)"
          % ("passes_base_quality_screen flag"
             if res["screen_applied"] else "NO screen flag in pool file -> all counted",
             res["n_passers"]))
    if res["missing"]:
        print("  WARN: %d passer name(s) absent from card data (skipped): %s"
              % (len(res["missing"]), ", ".join(res["missing"][:8])))

    n_hard = sum(1 for r in res["rows"] if r["kind"] == "hard")
    n_pseudo = sum(1 for r in res["rows"] if r["kind"] == "pseudo")
    print("  removal sources detected: %d hard (1.0 each) + %d pseudo (0.5 each)"
          % (n_hard, n_pseudo))

    emitted = F5_EMITTED.get(set_code, {}) if set_code else {}
    print("\n  Per-pair removal depth (1.0*hard + 0.5*pseudo over color_identity-subset cards):")
    print("    %-5s %8s   %s" % ("pair", "depth", "F5 emitted removal_density (ref; diff metric)"))
    for p in sorted(PAIRS, key=lambda x: -res["pair_depth"][x]):
        ref = emitted.get(p)
        # SOS F5 table writes the GU pair as "GU"; normalize lookup
        if ref is None and set_code == "sos" and p == "GU":
            ref = emitted.get("GU")
        ref_s = ("%.1f" % ref) if ref is not None else "-"
        print("    %-5s %8.1f   %s" % (p, res["pair_depth"][p], ref_s))

    bp = _black_proof(res["rows"])
    print("\n  --- F2 PRIMARY PROOF (mono-black, color_identity == {B}) ---")
    print("    BROAD removal sources: %d  (depth weight %.1f)"
          % (bp["broad_count"], bp["broad_weight"]))
    print("    by source type: %d creature-borne, %d other-permanent, %d instant/sorcery"
          % (bp["buckets"]["creature-borne"], bp["buckets"]["other-permanent"],
             bp["buckets"]["instant/sorcery"]))
    print("    NARROW Stage-1 _detect_removal (instant/sorcery-gated): %d"
          % bp["narrow_count"])
    print("    F2 anchor: broad ~12-13 (vs narrow 3). %s"
          % ("MATCH" if 11 <= bp["broad_count"] <= 14 else "OUT OF BAND -> investigate"))
    if verbose or not (11 <= bp["broad_count"] <= 14):
        print("    mono-black broad sources:")
        for r in sorted(bp["cards"], key=lambda r: (r["bucket"], r["name"])):
            print("      %-34s [%s/%s]" % (r["name"][:34], r["kind"], r["bucket"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description="F3 broad color-pair removal-depth signal (instrumentation)")
    ap.add_argument("--set", dest="set_code", choices=sorted(SET_REGISTRY),
                    help="resolve pool+cards from the per-set registry")
    ap.add_argument("--pool", help="path to a screened pool JSON (overrides --set)")
    ap.add_argument("--cards", help="path to card-data JSON (overrides --set)")
    ap.add_argument("--verbose", action="store_true", help="list mono-black broad sources")
    args = ap.parse_args(argv)

    pool = args.pool
    cards = args.cards
    if args.set_code:
        pool = pool or SET_REGISTRY[args.set_code]["pool"]
        cards = cards or SET_REGISTRY[args.set_code]["cards"]
    if not pool or not cards:
        ap.error("provide --set, or both --pool and --cards")

    if not _resolve(pool).exists():
        print("ERROR: pool %s not found." % pool, file=sys.stderr)
        return 2
    if not _resolve(cards).exists():
        print("ERROR: card data %s not found." % cards, file=sys.stderr)
        return 2

    res = analyze(pool, cards)
    report(res, set_code=args.set_code, verbose=args.verbose)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
