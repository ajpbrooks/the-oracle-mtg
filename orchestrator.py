"""
orchestrator.py — Stage 2 → Stage 3 end-to-end spine (v1, SOS-scoped)
=====================================================================

Purpose
-------
The first end-to-end pipeline spine: take a raw sealed pool and produce a
built deck, by chaining the stages that already exist —

    raw pool (Scryfall dicts)
        → Stage 2  select_archetypes()      (archetype/config ranking)
        → [config adapter]                  (this module's glue)
        → Stage 1+3 load_pool() + build_deck()  (ILP deck build)
        → Stage 3 build object               (23 spells + splash + rationale)

This is the "first friend-playable demo" anchor from the roadmap spine, minus
Stage 4-5. It exists to (a) prove the chain runs end-to-end and (b) produce a
concrete Stage 3 build object that Stage 4-5 design can be drawn *against*
instead of in the abstract.

Deliberate scope boundaries (read before extending)
---------------------------------------------------
1. SOS-ONLY. Stage 2 (`stage2_archetype_selector.SOS_ENGINES`) and Stage 3
   (`stage3_lp.archetype_premium`) are hardcoded to the hand-authored SOS
   role-taxonomy engines. They do NOT consume profiler output. A new set
   (e.g. Marvel/msh) has a validated profiler profile but no authored engines
   — its engine authoring is the deliberately-deferred feature-refresh "fork A".
   Until that fork is built (or a profiler→engine adapter exists), this spine
   only runs SOS pools. This module does not change that; it surfaces it.

2. STOPS AT STAGE 3. The return value is the Stage 3 build object. There is NO
   Stage 4 (cuts/sideboard) and NO Stage 5 (output formatting). That binding is
   intentionally deferred — output format binds to UI rendering + the Claude
   Design context, a decision that is not yet ready to be made. Do not add
   presentation shaping here; that is Stage 5's job once it is designed.

3. MODE-AGNOSTIC. The build object is the shared data layer both Mode A and
   Mode B consume. This module does not prejudge the Mode A vs B contract.

Known v1 gaps (candidates for the integration-design decision, not bugs)
------------------------------------------------------------------------
- LEAN. Stage 2 does not emit a `lean` (aggro/midrange/defensive); Stage 3
  requires one. v1 defaults to "midrange" (override via `lean=`). Lean
  selection is an open seam — likely a Stage 2.5 / Stage 4 concern.
- MUST_INCLUDE. Set/pool-specific must-include lists are not auto-sourced here
  (for SOS they live in `must_include_confirmations_2026-05-15.json`). Pass
  them explicitly via `must_include=`. Auto-sourcing is part of the deferred
  profiler-consumption seam.
- CONFIG CONTRACT. Stage 2 emits {main_colors, splash_colors[list], archetype};
  Stage 3 expects {colors, splash_color[scalar], archetype, lean}. The two
  stages were validated independently and never chained. `_s2_to_s3_config()`
  below is that missing adapter — the actual substance of the spine.

CLI
---
    python orchestrator.py                 # run all 6 SOS anchor pools, top config each
    python orchestrator.py --pool Pool_1   # one anchor pool
    python orchestrator.py --all-configs   # build every top-N config, not just #1
    python orchestrator.py --lean aggro    # override Stage 3 lean
    python orchestrator.py --json out.json # also dump structured results to JSON
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from stage2_archetype_selector import select_archetypes, load_pool
from stage3_lp import build_deck

DEFAULT_LEAN = "midrange"
ANCHOR_POOLS_PATH = Path("stage2_anchor_pools.json")


# ---------------------------------------------------------------------------
# Config adapter — the missing Stage 2 → Stage 3 glue
# ---------------------------------------------------------------------------

def _s2_to_s3_config(s2_config: dict, lean: str = DEFAULT_LEAN) -> dict:
    """
    Translate a Stage 2 config dict into the shape Stage 3 build_deck() expects.

    Stage 2 output keys : main_colors (list), splash_colors (list), archetype
    Stage 3 input keys  : colors (list), splash_color (scalar|None), archetype, lean

    Stage 3 currently models a single splash color; if Stage 2 proposes more
    than one splash, v1 takes the first and records the rest in 'dropped_splash'
    so the loss is visible rather than silent.
    """
    splashes = s2_config.get("splash_colors") or []
    return {
        "colors": list(s2_config.get("main_colors", [])),
        "splash_color": splashes[0] if splashes else None,
        "archetype": s2_config.get("archetype", "goodstuff"),
        "lean": lean,
        # carried for the audit trail / printer; ignored by build_deck:
        "_dropped_splash": splashes[1:],
        "_stage2_rank": s2_config.get("rank"),
        "_stage2_viability": s2_config.get("viability_score"),
    }


# ---------------------------------------------------------------------------
# Core spine
# ---------------------------------------------------------------------------

def run_spine(
    pool_raw: list,
    top_n: int = 3,
    build: str = "top",
    lean: str = DEFAULT_LEAN,
    must_include: Optional[list] = None,
) -> dict:
    """
    Run the Stage 2 → Stage 3 spine on one raw sealed pool.

    Args:
        pool_raw:     list of raw Scryfall card dicts (the sealed pool).
        top_n:        how many Stage 2 configs to rank.
        build:        "top" → build only config #1; "all" → build every config.
        lean:         Stage 3 curve lean (aggro|midrange|defensive).
        must_include: optional list of card names to hard-constrain into the deck.

    Returns a structured dict:
        {
          "pool_size": int,
          "stage2_configs": [ <raw Stage 2 config dicts> ],
          "builds": [
             {
               "config": <adapted Stage 3 config>,
               "lp_status": str,         # "Optimal" on success
               "solve_time_s": float,
               "deck": [card names],     # 23 spells
               "splash_flags": [card names],
               "rationale": dict,
             }, ...
          ],
          "errors": [ ... ],
        }
    """
    result: dict = {
        "pool_size": len(pool_raw),
        "stage2_configs": [],
        "builds": [],
        "errors": [],
    }
    if not pool_raw:
        result["errors"].append("empty pool")
        return result

    # Stage 2 — archetype/config ranking
    try:
        configs = select_archetypes(pool_raw, top_n=top_n)
    except Exception as e:  # noqa: BLE001 — spine surfaces, doesn't swallow
        result["errors"].append(f"stage2 select_archetypes failed: {e}")
        return result
    result["stage2_configs"] = configs
    if not configs:
        result["errors"].append("stage2 returned no configs")
        return result

    # Stage 1+3 — score the pool once, build the chosen config(s)
    scored_pool = load_pool(pool_raw)
    to_build = configs if build == "all" else configs[:1]

    for s2_cfg in to_build:
        s3_cfg = _s2_to_s3_config(s2_cfg, lean=lean)
        try:
            deck = build_deck(scored_pool, s3_cfg, must_include=must_include)
        except Exception as e:  # noqa: BLE001
            result["errors"].append(
                f"stage3 build_deck failed for rank {s2_cfg.get('rank')}: {e}"
            )
            continue
        result["builds"].append({
            "config": s3_cfg,
            "lp_status": deck.get("lp_status", "?"),
            "solve_time_s": deck.get("solve_time_s"),
            "deck": deck.get("deck", []),
            "splash_flags": deck.get("splash_flags", []),
            "rationale": deck.get("rationale", {}),
        })

    return result


# ---------------------------------------------------------------------------
# Anchor-pool loading (SOS dev harness)
# ---------------------------------------------------------------------------

def load_anchor_pools(path: Path = ANCHOR_POOLS_PATH) -> list:
    """Return the list of SOS anchor-pool dicts from stage2_anchor_pools.json."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["pools"]


def find_anchor_pool(pool_id: str, path: Path = ANCHOR_POOLS_PATH) -> Optional[dict]:
    for p in load_anchor_pools(path):
        if p.get("pool_id") == pool_id:
            return p
    return None


# ---------------------------------------------------------------------------
# Human-readable summary
# ---------------------------------------------------------------------------

def format_summary(result: dict, pool_meta: Optional[dict] = None) -> str:
    lines = []
    head = f"Pool size: {result['pool_size']} cards"
    if pool_meta:
        exp_c = "".join(pool_meta.get("expected_main_colors", []) or [])
        head += (
            f"  |  {pool_meta.get('pool_id', '?')}"
            f"  |  expected: {exp_c} {pool_meta.get('expected_archetype', '?')}"
        )
    lines.append(head)

    lines.append("\nStage 2 — ranked configs:")
    for c in result["stage2_configs"]:
        main = "".join(c["main_colors"])
        spl = ("+" + "".join(c["splash_colors"])) if c["splash_colors"] else ""
        lines.append(
            f"  #{c['rank']}  {main}{spl:<4} {c['archetype']:<28} "
            f"viability={c['viability_score']:.3f}"
        )

    for b in result["builds"]:
        cfg = b["config"]
        main = "".join(cfg["colors"])
        spl = ("+" + cfg["splash_color"]) if cfg["splash_color"] else ""
        lines.append(
            f"\nStage 3 build — {main}{spl} {cfg['archetype']} (lean={cfg['lean']})"
        )
        lines.append(
            f"  lp_status: {b['lp_status']}   solve: {b['solve_time_s']}s   "
            f"spells: {len(b['deck'])}   splashed: {b['splash_flags'] or '—'}"
        )
        if cfg.get("_dropped_splash"):
            lines.append(f"  NOTE dropped extra splash colors: {cfg['_dropped_splash']}")
        # compact deck list (counts)
        counts: dict = {}
        for name in b["deck"]:
            counts[name] = counts.get(name, 0) + 1
        deck_str = ", ".join(
            f"{n}{' x' + str(ct) if ct > 1 else ''}" for n, ct in counts.items()
        )
        lines.append(f"  deck: {deck_str}")

    if result["errors"]:
        lines.append("\nERRORS:")
        lines.extend(f"  - {e}" for e in result["errors"])

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2 → Stage 3 spine (SOS dev harness)")
    ap.add_argument("--pool", help="anchor pool_id to run (default: all)")
    ap.add_argument("--all-configs", action="store_true",
                    help="build every top-N config, not just #1")
    ap.add_argument("--top-n", type=int, default=3, help="Stage 2 configs to rank")
    ap.add_argument("--lean", default=DEFAULT_LEAN, help="Stage 3 lean")
    ap.add_argument("--json", dest="json_out", help="dump structured results to this path")
    args = ap.parse_args(argv)

    if not ANCHOR_POOLS_PATH.exists():
        print(f"ERROR: {ANCHOR_POOLS_PATH} not found.", file=sys.stderr)
        return 1

    pools = load_anchor_pools()
    if args.pool:
        pools = [p for p in pools if p.get("pool_id") == args.pool]
        if not pools:
            print(f"ERROR: pool '{args.pool}' not found.", file=sys.stderr)
            return 1

    build_mode = "all" if args.all_configs else "top"
    all_results = []
    for p in pools:
        res = run_spine(
            p["cards"], top_n=args.top_n, build=build_mode, lean=args.lean,
        )
        all_results.append({"pool_id": p.get("pool_id"), "result": res})
        print("=" * 70)
        print(format_summary(res, pool_meta=p))
    print("=" * 70)

    # one-line pass/fail roll-up
    n_ok = sum(
        1 for r in all_results
        if r["result"]["builds"] and all(
            b["lp_status"] == "Optimal" for b in r["result"]["builds"]
        )
    )
    print(f"\nSpine roll-up: {n_ok}/{len(all_results)} pools built Optimal deck(s).")

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(all_results, indent=2, default=str), encoding="utf-8"
        )
        print(f"Structured results written: {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
