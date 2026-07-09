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
  requires one. v2 derives it per config from the color-eligible curve
  (`select_lean`; lean default "auto"). An explicit `lean=` still forces a lean.
  This is a structural curve-match heuristic, not calibrated precision; it
  affects Stage 3 deck contents only, never the Stage 2 archetype pick.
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

from stage2_archetype_selector import (
    select_archetypes,
    load_pool,
    _eligible_cards,   # reused (do not reinvent) — color-eligibility + land exclusion
    _top_n_cards,      # reused — top-N by base_quality
)
from stage3_lp import build_deck, CURVE_TARGETS, _curve_bucket

# Lean default is now "auto": derive the Stage 3 lean per config from that config's
# color-eligible curve (see select_lean). An explicit lean ("aggro"|"midrange"|
# "defensive") still FORCES that lean — the override is preserved (testing + the
# future Mode-A entry point). build_deck() already falls back unknown leans to its
# own midrange, so an unresolved "auto" sentinel reaching Stage 3 is curve-safe.
DEFAULT_LEAN = "auto"

# Curve-match near-tie band, in cards of total bucket movement. If the nearest lean
# beats the runner-up by no more than this, the match is ambiguous and select_lean
# returns "midrange" (the safe default). One card is the bucket-count resolution;
# below it "nearest" is not a meaningful distinction. (Inter-target L1 gaps are 6-12,
# so this only catches genuine ties, it does not force midrange.)
LEAN_NEAR_TIE = 1.0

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
# Lean seam (spine v2) — curve-derived lean selection
# ---------------------------------------------------------------------------

def _curve_distribution(cards: list) -> dict:
    """CMC-bucket histogram (buckets 1-7) for a card list, reusing Stage 3's
    _curve_bucket so the shape is comparable to CURVE_TARGETS apples-to-apples."""
    dist = {b: 0 for b in range(1, 8)}
    for c in cards:
        dist[_curve_bucket(c)] += 1
    return dist


def _bucket_distance(dist: dict, target: dict) -> float:
    """Simple bucket-distance: sum of absolute per-bucket differences (L1)."""
    return float(sum(abs(dist.get(b, 0) - target.get(b, 0)) for b in range(1, 8)))


def select_lean(config: dict, scored_pool: list) -> str:
    """
    Derive the Stage 3 lean for a Stage 2 config from its color-eligible curve.

    Signal: the CMC-bucket distribution of the top ~23 color-eligible cards by
    base_quality. This is chosen BEFORE any lean is applied, so it is
    lean-INDEPENDENT and avoids the circularity of lean -> selection -> lean.
    That distribution is matched to the nearest lean in stage3_lp.CURVE_TARGETS by
    simple bucket-distance; the nearest wins. On a tie or near-tie (runner-up within
    LEAN_NEAR_TIE), return "midrange" — the safe default.

    Eligibility reuses the Stage 2 helpers (_eligible_cards / _top_n_cards); nothing
    is reinvented. This is a structural heuristic (which curve SHAPE the pool can
    best support), NOT a judgment of which lean a pool "really wants" in lived play.

    Read-only over scored_pool; never influences the Stage 2 archetype pick.
    """
    main = frozenset(config.get("main_colors", []))
    splash = frozenset(config.get("splash_colors") or [])
    eligible = _eligible_cards(scored_pool, main, splash)
    top = _top_n_cards(eligible)                 # top ~23 by base_quality
    dist = _curve_distribution(top)

    ranked = sorted(
        ((lean, _bucket_distance(dist, target)) for lean, target in CURVE_TARGETS.items()),
        key=lambda kv: kv[1],
    )
    best_lean, best_d = ranked[0]
    second_d = ranked[1][1] if len(ranked) > 1 else best_d
    if (second_d - best_d) <= LEAN_NEAR_TIE:      # ambiguous -> safe default
        return "midrange"
    return best_lean


# ---------------------------------------------------------------------------
# Core spine
# ---------------------------------------------------------------------------

def run_spine(
    pool_raw: list,
    top_n: int = 3,
    build: str = "top",
    lean: str = DEFAULT_LEAN,
    must_include: Optional[list] = None,
    engine_set=None,
) -> dict:
    """
    Run the Stage 2 → Stage 3 spine on one raw sealed pool.

    Args:
        pool_raw:     list of raw Scryfall card dicts (the sealed pool).
        top_n:        how many Stage 2 configs to rank.
        build:        "top" → build only config #1; "all" → build every config.
        lean:         Stage 3 curve lean; "auto" (default) derives it per config via
                      select_lean. "aggro"|"midrange"|"defensive" forces that lean.
        must_include: optional list of card names to hard-constrain into the deck.
        engine_set:   optional EngineSet (profiler_engine.EngineSet). Defaults to the
                      authored SOS engines (behavior-preserving; the default is set
                      inside select_archetypes/build_deck). Pass a profiler-built
                      EngineSet to run the spine off a profile (Fork A profiler→engine
                      adapter); the SOS A/B harness uses this to compare authored vs
                      profiler.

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
    # Provisional firewall (Marvel Phase A). Any non-authored engine source (the
    # profiler-driven adapter, e.g. Marvel/msh) is the measurement INSTRUMENT,
    # not a validated recommendation. Stamp the whole result AND every build so
    # no downstream consumer (demo, Mode A, future UI) can present it as a
    # verdict. Authored sets (SOS/TMT) and the default (engine_set=None → SOS)
    # are non-provisional.
    _source = getattr(engine_set, "source", "authored") if engine_set is not None else "authored"
    _provisional = _source not in (None, "authored")
    _prov_note = (
        "ADAPTER-SOURCED, NOT VALIDATED — profiler-driven build; Marvel Phase A "
        "measurement instrument only, NOT a recommendation."
    )

    result: dict = {
        "pool_size": len(pool_raw),
        "stage2_configs": [],
        "builds": [],
        "errors": [],
        "provisional": _provisional,
        "engine_source": _source,
    }
    if _provisional:
        result["provisional_note"] = _prov_note
    if not pool_raw:
        result["errors"].append("empty pool")
        return result

    # Stage 2 — archetype/config ranking
    try:
        configs = select_archetypes(pool_raw, top_n=top_n, engine_set=engine_set)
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
        # "auto" -> derive the lean per config from its color-eligible curve; an
        # explicit lean forces that lean (override preserved). Lean affects only the
        # Stage 3 curve nudge — never the Stage 2 pick (no upstream feedback here).
        resolved_lean = select_lean(s2_cfg, scored_pool) if lean == "auto" else lean
        s3_cfg = _s2_to_s3_config(s2_cfg, lean=resolved_lean)
        s3_cfg["_lean_source"] = "auto-derived" if lean == "auto" else "override"
        try:
            deck = build_deck(scored_pool, s3_cfg, must_include=must_include,
                              engine_set=engine_set)
        except Exception as e:  # noqa: BLE001
            result["errors"].append(
                f"stage3 build_deck failed for rank {s2_cfg.get('rank')}: {e}"
            )
            continue
        build_entry = {
            "config": s3_cfg,
            "lp_status": deck.get("lp_status", "?"),
            "solve_time_s": deck.get("solve_time_s"),
            "deck": deck.get("deck", []),
            "splash_flags": deck.get("splash_flags", []),
            "rationale": deck.get("rationale", {}),
            "provisional": _provisional,
        }
        if _provisional:
            build_entry["provisional_note"] = _prov_note
        result["builds"].append(build_entry)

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
    if result.get("provisional"):
        lines.append("*" * 70)
        lines.append("** PROVISIONAL — ADAPTER-SOURCED, NOT VALIDATED **")
        lines.append(f"** engine source: {result.get('engine_source')}  |  "
                     f"measurement instrument only, NOT a recommendation (Phase A) **")
        lines.append("*" * 70)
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
# Non-SOS instrument path (Marvel Phase A)
# ---------------------------------------------------------------------------

# Default opened-pool capture per non-SOS set (a tracked §3 fixture for msh).
_DEFAULT_CAPTURES = {"MSH": "marvel_capture/_example_event.md"}


def _run_nonsos_instrument(args, set_code: str, build_mode: str) -> int:
    """
    Run the adapter-sourced instrument spine for a non-SOS set (Phase A: msh).

    Resolves the set's EngineSet (profiler-driven for msh), ingests an opened
    pool from a capture file, and runs the spine — which stamps the result
    provisional. This is the measurement instrument, NOT a recommendation path.
    """
    # Lazy imports keep the SOS dev-harness path's import graph untouched.
    from profiler_engine import engines_for
    import marvel_ingest

    try:
        engine_set = engines_for(set_code)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    capture = args.capture or _DEFAULT_CAPTURES.get(set_code)
    if not capture:
        print(f"ERROR: --set {set_code} needs --capture <pool.md|names.txt> "
              f"(no default capture registered).", file=sys.stderr)
        return 1
    if not Path(capture).exists():
        print(f"ERROR: capture file not found: {capture}", file=sys.stderr)
        return 1

    pool, missing = marvel_ingest.ingest_pool(capture)
    print(f"[{set_code}] capture: {capture}")
    print(f"[{set_code}] pool resolved: {len(pool)} cards"
          + (f"  ({len(missing)} unresolved)" if missing else ""))
    for name, suggestion in missing:
        hint = f" -> did you mean '{suggestion}'?" if suggestion else " (no close match)"
        print(f"    UNRESOLVED: {name}{hint}")
    if not pool:
        print(f"ERROR: no cards resolved from {capture}; nothing to build.", file=sys.stderr)
        return 1

    res = run_spine(
        pool, top_n=args.top_n, build=build_mode, lean=args.lean,
        engine_set=engine_set,
    )
    print("=" * 70)
    print(format_summary(res))
    print("=" * 70)

    n_opt = sum(1 for b in res["builds"] if b["lp_status"] == "Optimal")
    print(f"\nInstrument roll-up [{set_code}]: {n_opt}/{len(res['builds'])} "
          f"config(s) built Optimal  |  provisional={res['provisional']}")

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"set": set_code, "capture": capture,
                        "unresolved": missing, "result": res},
                       indent=2, default=str),
            encoding="utf-8",
        )
        print(f"Structured results written: {args.json_out}")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2 → Stage 3 spine (SOS dev harness + Marvel instrument)")
    ap.add_argument("--set", dest="set_code", default="SOS",
                    help="set to run: SOS (default, authored dev harness) | MSH "
                         "(Marvel, adapter-sourced PROVISIONAL instrument)")
    ap.add_argument("--capture", help="capture .md / name-list path for a non-SOS "
                    "opened pool (default for MSH: marvel_capture/_example_event.md)")
    ap.add_argument("--pool", help="anchor pool_id to run (SOS only; default: all)")
    ap.add_argument("--all-configs", action="store_true",
                    help="build every top-N config, not just #1")
    ap.add_argument("--top-n", type=int, default=3, help="Stage 2 configs to rank")
    ap.add_argument("--lean", default=DEFAULT_LEAN,
                    help="Stage 3 lean: auto (default; per-config) | aggro | midrange | defensive")
    ap.add_argument("--json", dest="json_out", help="dump structured results to this path")
    args = ap.parse_args(argv)

    set_code = (args.set_code or "SOS").upper()
    build_mode = "all" if args.all_configs else "top"

    # Non-SOS sets run the Marvel-style instrument path: resolve the set's
    # (adapter-sourced) EngineSet, ingest an opened pool from a capture file, and
    # run the spine with that engine_set — which stamps the result provisional.
    if set_code != "SOS":
        return _run_nonsos_instrument(args, set_code, build_mode)

    if not ANCHOR_POOLS_PATH.exists():
        print(f"ERROR: {ANCHOR_POOLS_PATH} not found.", file=sys.stderr)
        return 1

    pools = load_anchor_pools()
    if args.pool:
        pools = [p for p in pools if p.get("pool_id") == args.pool]
        if not pools:
            print(f"ERROR: pool '{args.pool}' not found.", file=sys.stderr)
            return 1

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
