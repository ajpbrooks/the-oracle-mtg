#!/usr/bin/env python3
"""Validate + enrich a Marvel sealed capture (see TEMPLATE.md).

Resolves the pool/deck card names against the local MSH card data, flags anything
unresolved (with a closest-match suggestion), checks the deck is a subset of the
pool, and reuses removal_depth.py to compute lived removal density + per-pair
depth. Writes <capture>.enriched.json next to the input and prints a summary.

Usage:  python marvel_capture/validate_capture.py marvel_capture/<file>.md
"""
import re
import sys, json, difflib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
import removal_depth as rd  # reuse classify_cards / pair_depths / color_depth

CARD_DATA = REPO / "marvel_msh_card_data.json"
PAIRS = ["WU","WB","WR","WG","UB","UR","UG","BR","BG","RG"]


# ---- capture parsing ------------------------------------------------------


_QTY_RE = re.compile(r"^(\d+)\s*[xX]?\s+(.+)$")
def _norm_card_line(line):
    """(count, name): tolerate Arena 'N Card' quantity prefixes + inline ' #' comments."""
    if "#" in line:
        line = line.split("#", 1)[0].strip()
    m = _QTY_RE.match(line)
    return (int(m.group(1)), m.group(2).strip()) if m else (1, line)


def parse_capture(path):
    meta, sections, cur = {}, {"POOL": [], "DECK": [], "KEY CUTS": []}, None
    lands = ""
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        s = line.strip()
        if s.startswith("## "):
            cur = s[3:].strip().upper()
            if cur not in sections and cur != "META":
                cur = None
            continue
        if not s or s.startswith("#") or s.startswith(">") or s.startswith("<"):
            continue
        if cur == "META":
            if s.startswith("- ") and ":" in s:
                k, v = s[2:].split(":", 1)
                v = v.split("#", 1)[0].strip() if "#" in v else v.strip()
                meta[k.strip()] = v
            continue
        if cur == "DECK" and s.upper().startswith("LANDS:"):
            lands = s.split(":", 1)[1].strip()
            continue
        if cur in sections:
            name = s
            if cur == "KEY CUTS":
                for delim in ("—", " - "):
                    if delim in name:
                        name = name.split(delim, 1)[0].strip()
                        break
                _, nm = _norm_card_line(name)
                if nm:
                    sections[cur].append(nm)
            else:
                cnt, nm = _norm_card_line(name)
                if nm:
                    sections[cur].extend([nm] * cnt)
    meta["_lands"] = lands
    return meta, sections


# ---- resolution -----------------------------------------------------------
def resolve(names, index):
    ok, missing = [], []
    keys = list(index.keys())
    for n in names:
        if n in index:
            ok.append(n)
        else:
            sug = difflib.get_close_matches(n, keys, n=1, cutoff=0.6)
            missing.append((n, sug[0] if sug else None))
    return ok, missing


def color_balance(names, index):
    from collections import Counter
    c = Counter()
    for n in names:
        ci = index[n].get("color_identity", [])
        if not ci:
            c["C"] += 1
        for col in ci:
            c[col] += 1
    return dict(c)


def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    cap_path = Path(argv[1])
    meta, sec = parse_capture(cap_path)
    index = rd.build_card_index(str(CARD_DATA))

    pool_ok, pool_miss = resolve(sec["POOL"], index)
    deck_ok, deck_miss = resolve(sec["DECK"], index)
    cuts_ok, _ = resolve(sec["KEY CUTS"], index)

    deck_not_in_pool = [n for n in deck_ok if n not in set(pool_ok)]

    # removal depth (reuse removal_depth.py) over resolved pool + deck
    pool_rows, _, _ = rd.classify_cards(index, pool_ok)
    deck_rows, _, _ = rd.classify_cards(index, deck_ok)
    pool_pair = rd.pair_depths(pool_rows)
    black = rd.color_depth(pool_rows, "B")

    out = {
        "event_id": meta.get("event_id", cap_path.stem),
        "meta": {k: v for k, v in meta.items() if not k.startswith("_")},
        "lands": meta.get("_lands", ""),
        "counts": {"pool_listed": len(sec["POOL"]), "pool_resolved": len(pool_ok),
                   "deck_listed": len(sec["DECK"]), "deck_resolved": len(deck_ok),
                   "cuts": len(cuts_ok)},
        "unresolved_pool": pool_miss, "unresolved_deck": deck_miss,
        "deck_not_in_pool": deck_not_in_pool,
        "deck_color_balance": color_balance(deck_ok, index),
        "pool_removal_liberal_by_pair": {p: pool_pair[p]["liberal"] for p in PAIRS},
        "pool_removal_strict_by_pair": {p: pool_pair[p]["strict"] for p in PAIRS},
        "pool_black_removal": black,
        "deck_removal_total": {"strict": round(sum(r["weight"] for r in deck_rows if r["tier"] == "strict"), 1),
                               "liberal": round(sum(r["weight"] for r in deck_rows), 1),
                               "n_sources": len(deck_rows)},
    }
    out_path = cap_path.with_suffix(".enriched.json")
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")

    # ---- readable summary ----
    W = print
    W("\n" + "=" * 64)
    W(f"CAPTURE: {out['event_id']}   colors={meta.get('final_colors','?')}  "
      f"archetype={meta.get('archetype_read','?')} ({meta.get('confidence','?')})")
    W("=" * 64)
    c = out["counts"]
    W(f"Pool: {c['pool_resolved']}/{c['pool_listed']} resolved   "
      f"Deck: {c['deck_resolved']}/{c['deck_listed']} resolved   Cuts: {c['cuts']}")
    if pool_miss or deck_miss:
        W("\n  UNRESOLVED (fix spelling — suggestion shown):")
        for n, sug in pool_miss:
            W(f"    [pool] {n!r}" + (f"  -> did you mean {sug!r}?" if sug else "  (no close match)"))
        for n, sug in deck_miss:
            W(f"    [deck] {n!r}" + (f"  -> did you mean {sug!r}?" if sug else "  (no close match)"))
    if deck_not_in_pool:
        W("\n  ⚠ DECK CARDS NOT IN POOL (typo or forgot to list in pool):")
        for n in deck_not_in_pool:
            W(f"    {n}")
    W(f"\n  Deck color balance: {out['deck_color_balance']}")
    W(f"  Deck removal played: {out['deck_removal_total']['strict']} strict / "
      f"{out['deck_removal_total']['liberal']} liberal  ({out['deck_removal_total']['n_sources']} sources)")
    bl = out["pool_black_removal"]
    W(f"  Pool BLACK removal (the 6-vs-13 anchor): mono-B {bl['mono']['strict']}s/{bl['mono']['liberal']}l  "
      f"| B-in-ci {bl['in_ci']['strict']}s/{bl['in_ci']['liberal']}l")
    W("\n  Pool removal depth by pair (liberal, sorted) — which pairs the pool could support:")
    for p in sorted(PAIRS, key=lambda x: -out["pool_removal_liberal_by_pair"][x]):
        W(f"    {p}:  {out['pool_removal_liberal_by_pair'][p]:>4}  "
          f"(strict {out['pool_removal_strict_by_pair'][p]})")
    W(f"\n  -> wrote {out_path.name}")
    W("")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
