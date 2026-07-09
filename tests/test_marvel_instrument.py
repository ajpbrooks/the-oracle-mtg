"""
tests/test_marvel_instrument.py — Marvel Phase A instrument-seam gate.

Locks the plumbing the Phase A instrument adds, and the provisional firewall.
Does NOT judge Marvel build quality (that is Phase B). Uses only committed data
(the msh screened profile + marvel_msh_card_data.json + the tracked example
capture fixture) — no Scryfall bulks required.

Run from the repo root:
    python tests/test_marvel_instrument.py
Exit code: 0 = all gate assertions pass, 1 = any fail.

Gate:
  [1] engines_for("MSH") -> profiler-sourced EngineSet, 10 archetypes + goodstuff.
  [2] Ingestion of the example capture resolves the pool and surfaces the known
      "Massacre Gurl" typo with a close-match suggestion.
  [3] Spine on the (sub-23) example fixture: no crash, errors==[], provisional==True,
      status gracefully surfaced (Infeasible expected; not asserted as Optimal —
      the fixture is a truncated illustration, not a full sealed pool).
  [4] Spine on an adequate (>=23) real-msh pool: Optimal 23-card build, and EVERY
      build entry + the result are stamped provisional==True (the firewall).
  [5] Firewall negative control: the authored SOS path (engine_set=None) is
      provisional==False — the seam is invisible to SOS.
"""

import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# repo root on path so this runs standalone from anywhere
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import marvel_ingest  # noqa: E402
from profiler_engine import engines_for  # noqa: E402
from orchestrator import run_spine, load_anchor_pools  # noqa: E402

EXAMPLE_CAPTURE = "marvel_capture/_example_event.md"
CARD_DATA = "marvel_msh_card_data.json"

_fails = []


def check(cond, label):
    print(f"  [{'OK ' if cond else 'FAIL'}] {label}")
    if not cond:
        _fails.append(label)


def _adequate_ub_pool(n=45):
    """A deterministic >=23-card real-msh pool: nonland cards with color identity
    within {U,B}, taken in file order from the committed card data."""
    cards = json.loads(Path(CARD_DATA).read_text(encoding="utf-8"))["cards"]
    pool = []
    for c in cards:
        if "Land" in c.get("type_line", ""):
            continue
        if set(c.get("color_identity") or []) <= {"U", "B"}:
            pool.append(c)
        if len(pool) >= n:
            break
    return pool


print("\n[1] engines_for('MSH') — profiler EngineSet")
es = engines_for("MSH")
check(es.source == "profiler", f"source is 'profiler' -- {es.source}")
check(es.set_code == "MSH", f"set_code is 'MSH' -- {es.set_code}")
check("goodstuff" in es.engines, "goodstuff fallback present")
n_arch = len([n for n in es.names if n != "goodstuff"])
check(n_arch == 10, f"10 archetypes + goodstuff -- {n_arch}")

print("\n[2] Ingestion of the example capture")
pool, missing = marvel_ingest.ingest_pool(EXAMPLE_CAPTURE)
check(len(pool) >= 18, f"resolved a non-trivial pool -- {len(pool)} cards")
miss_names = {m[0] for m in missing}
check("Massacre Gurl" in miss_names, f"known typo surfaced as unresolved -- {sorted(miss_names)}")
gurl = next((m for m in missing if m[0] == "Massacre Gurl"), None)
check(gurl is not None and gurl[1] == "Massacre Girl",
      f"typo carries close-match suggestion -- {gurl[1] if gurl else None}")

print("\n[3] Spine on the sub-23 example fixture (graceful, provisional)")
res_ex = run_spine(pool, top_n=3, engine_set=es)
check(res_ex["errors"] == [], f"no errors surfaced -- {res_ex['errors']}")
check(res_ex["provisional"] is True, "result stamped provisional")
statuses = [b["lp_status"] for b in res_ex["builds"]]
check(all(s != "?" for s in statuses) or res_ex["builds"] == [],
      f"build status gracefully surfaced (no crash) -- {statuses}")

print("\n[4] Spine on an adequate (>=23) real-msh pool (Optimal + firewall)")
big = _adequate_ub_pool(45)
res_big = run_spine(big, top_n=3, engine_set=es)
check(res_big["errors"] == [], f"no errors -- {res_big['errors']}")
check(len(res_big["builds"]) >= 1, f"at least one build produced -- {len(res_big['builds'])}")
b0 = res_big["builds"][0] if res_big["builds"] else {}
check(b0.get("lp_status") == "Optimal", f"top build Optimal -- {b0.get('lp_status')}")
check(len(b0.get("deck", [])) == 23, f"top build fields 23 spells -- {len(b0.get('deck', []))}")
check(res_big["provisional"] is True, "result stamped provisional")
check(all(b.get("provisional") is True for b in res_big["builds"]),
      "EVERY build entry stamped provisional (firewall)")

print("\n[5] Firewall negative control — authored SOS path is NOT provisional")
sos_pool = load_anchor_pools()[0]["cards"]
res_sos = run_spine(sos_pool, top_n=1)  # engine_set=None -> authored SOS default
check(res_sos["provisional"] is False, f"SOS result NOT provisional -- {res_sos['provisional']}")
check(all(b.get("provisional") is False for b in res_sos["builds"]),
      "no SOS build stamped provisional")

print("\n" + "=" * 70)
if _fails:
    print(f"MARVEL INSTRUMENT GATE: FAIL ({len(_fails)} failed)")
    for f in _fails:
        print(f"  - {f}")
    print("=" * 70)
    sys.exit(1)
print("MARVEL INSTRUMENT GATE: PASS")
print("=" * 70)
sys.exit(0)
