#!/usr/bin/env python3
"""Phase B engine-capture metric — score the provisional instrument against a lived pool.

For one filled capture (POOL + DECK + ENGINE sections), runs the MSH instrument on the pool
and reports the metrics that decide the framework question:
  - colors_match     : did the instrument pick the human's colors?
  - slot_overlap     : shared nonland slots / 23
  - engine_capture   : fraction of the human's ENGINE (payoff) cards the instrument KEPT  <-- headline
  - cut_payoffs      : which ENGINE cards the instrument dropped
Appends a structured record to marvel_capture/phaseB_results.json (accumulates across pools).

Usage:  python marvel_capture/measure_pool.py marvel_capture/<file>.md
Run from the repo root.  (Instrument builds are PROVISIONAL — measurement only.)
"""
import sys, json, re
from pathlib import Path
from collections import Counter

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "marvel_capture"))
import marvel_ingest
from profiler_engine import engines_for
from orchestrator import run_spine
from validate_capture import parse_capture
from removal_depth import build_card_index

RESULTS = REPO / "marvel_capture" / "phaseB_results.json"



_QTY_RE = re.compile(r"^(\d+)\s*[xX]?\s+(.+)$")


def _resolve_engine(lines, keyset):
    """ENGINE names, tolerating one-per-line OR comma lists (card names contain
    commas, so we greedily rejoin fragments into the longest valid card name),
    plus 'N Card' prefixes and inline comments."""
    names = []
    for line in lines:
        if "#" in line:
            line = line.split("#", 1)[0].strip()
        m = _QTY_RE.match(line)
        if m:
            line = m.group(2).strip()
        frags = [f.strip() for f in line.split(",")]
        i = 0
        while i < len(frags):
            hit = False
            for j in range(len(frags), i, -1):
                cand = ", ".join(frags[i:j]).strip()
                if cand in keyset:
                    names.append(cand); i = j; hit = True; break
            if not hit:
                if frags[i]:
                    names.append(frags[i])
                i += 1
    return names


def _section(path, header):
    """Return the name-lines under a '## HEADER' block (skips comments/placeholders)."""
    out, cur = [], False
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s.startswith("## "):
            cur = (s[3:].strip().upper() == header.upper()); continue
        if not cur or not s or s.startswith(("#", ">", "<")):
            continue
        out.append(s.split("#", 1)[0].strip() if "#" in s else s)
    return out


def measure(cap_path):
    cap_path = Path(cap_path)
    meta, sec = parse_capture(cap_path)
    human = Counter(sec["DECK"])                       # human's 23 nonland spells
    _keyset = set(build_card_index(str(REPO / "marvel_msh_card_data.json")))
    engine = _resolve_engine(_section(cap_path, "ENGINE"), _keyset)  # human's intended payoffs
    pool, missing = marvel_ingest.ingest_pool(cap_path)

    es = engines_for("MSH")
    res = run_spine(pool, top_n=3, engine_set=es)
    if not res.get("builds"):
        return {"event_id": meta.get("event_id", cap_path.stem), "error": "no build", "errors": res.get("errors")}
    b = res["builds"][0]
    ins = Counter(b["deck"])

    shared = sum((human & ins).values())
    ins_names = set(ins)
    kept = [c for c in engine if c in ins_names]
    cut = [c for c in engine if c not in ins_names]
    human_cols = "".join(sorted(c for c in meta.get("final_colors", "").upper() if c in "WUBRG"))
    ins_cols = "".join(sorted(b["config"]["colors"]))

    rec = {
        "event_id": meta.get("event_id", cap_path.stem),
        "capture_file": cap_path.name,
        "human_colors": meta.get("final_colors", "?"),
        "human_archetype": meta.get("archetype_read", "?"),
        "instrument_colors": "".join(b["config"]["colors"]),
        "instrument_archetype": b["config"]["archetype"],
        "colors_match": set(human_cols) == set(ins_cols) if human_cols else None,
        "slot_overlap": f"{shared}/{sum(human.values())}",
        "slot_overlap_pct": round(100 * shared / max(sum(human.values()), 1)),
        "engine_cards": engine,
        "engine_capture": f"{len(kept)}/{len(engine)}" if engine else "n/a (no ENGINE tagged)",
        "engine_capture_pct": round(100 * len(kept) / len(engine)) if engine else None,
        "cut_payoffs": cut,
        "unresolved_pool": [m[0] for m in missing],
        "provisional": res.get("provisional"),
    }
    return rec


def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    rec = measure(argv[1])
    # append/replace in results store (keyed by event_id)
    store = []
    if RESULTS.exists():
        store = json.loads(RESULTS.read_text(encoding="utf-8"))
    store = [r for r in store if r.get("capture_file") != rec.get("capture_file")] + [rec]
    RESULTS.write_text(json.dumps(store, indent=2), encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"POOL: {rec['event_id']}")
    print("=" * 60)
    if rec.get("error"):
        print("  ERROR:", rec["error"], rec.get("errors")); return 1
    print(f"  colors   : human {rec['human_colors']:6} vs instrument {rec['instrument_colors']:6}"
          f"  -> {'MATCH' if rec['colors_match'] else 'MISS'}")
    print(f"  archetype: human '{rec['human_archetype']}'  vs instrument '{rec['instrument_archetype']}'")
    print(f"  slot overlap : {rec['slot_overlap']}  ({rec['slot_overlap_pct']}%)")
    print(f"  ENGINE CAPTURE: {rec['engine_capture']}"
          + (f"  ({rec['engine_capture_pct']}%)" if rec['engine_capture_pct'] is not None else ""))
    if rec["cut_payoffs"]:
        print("  payoffs the instrument CUT:")
        for c in rec["cut_payoffs"]:
            print(f"     - {c}")
    print(f"\n  ({len(store)} pool(s) now in {RESULTS.name}; provisional instrument, measurement only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
