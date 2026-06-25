"""build_view_model — run_spine output -> the spec §4 Mode-A view-model contract.

Pure transform. Imports nothing from the pipeline; it only reshapes the dict
`orchestrator.run_spine` returns (plus the resolved pool, for per-card cmc/type/
mana_cost the deck-name list lacks). Honest v1 stubs (see spec §5), each labeled:
  - manabase_stub : naive pip-split over the 23 deck cards -> 17 basics (sum 40).
  - why           : the Stage 2 `reasoning` string + a templated deck summary.
  - confidence    : heuristic from the #1->#2 viability gap (NOT a calibrated band).
`unresolved` (from the adapter) and `errors` (from run_spine) are ALWAYS surfaced.

Contract (spec §4), with two honest additions noted inline (`errors`, alt `splash`):
    {
      pool_size, resolved, unresolved[],
      recommendation: {colors, splash, archetype, viability, why,
                       deck[{name,cmc,type,qty}], splash_flags[],
                       manabase_stub[{land,qty}], confidence{level,note}} | null,
      alternatives: [{colors, splash, archetype, viability} x<=3],
      stage_status: {stage1, stage2, stage3},
      caveats[], errors[]
    }
"""

from __future__ import annotations

import re

PIPS = ("W", "U", "B", "R", "G")
COLOR_TO_BASIC = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest"}
TOTAL_LANDS = 17  # 17 lands + 23 spells = 40

_PIP_RE = re.compile(r"\{([^}]+)\}")

# Primary-type priority for grouping the deck (creatures first, as players expect).
_TYPE_PRIORITY = (
    "Creature", "Planeswalker", "Instant", "Sorcery",
    "Artifact", "Enchantment", "Battle", "Land",
)


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def _primary_type(type_line: str) -> str:
    """Coarse bucket for grouping. DFC -> front face. Falls back to 'Other'."""
    tl = (type_line or "").split(" // ")[0]
    for t in _TYPE_PRIORITY:
        if t in tl:
            return t
    return "Other"


def _count_pip(mana_cost: str, color: str) -> int:
    """Pure (non-hybrid) pips of `color` in a mana cost — matches
    ScoredCard.pip_count_in_color (re-derived here to keep this module
    pipeline-independent)."""
    return sum(1 for tok in _PIP_RE.findall(mana_cost or "") if tok == color)


def _front_mana_cost(card: dict) -> str:
    """Front-face mana cost for pip counting. Scryfall joins BOTH faces in a DFC's
    top-level mana_cost (e.g. '{W} // {1}{W}'); the card is cast as its front face,
    so count only that — else the back face inflates the pip split."""
    faces = card.get("card_faces")
    if faces and faces[0].get("mana_cost"):
        return faces[0]["mana_cost"]
    mc = card.get("mana_cost", "") or ""
    return mc.split(" // ")[0] if " // " in mc else mc


def _build_lookup(pool_raw: list) -> dict:
    """name -> raw card dict, WITH a DFC front-face fallback. Stage 3's deck uses
    front-face names ('Elite Interceptor'), but the pool dict's name is the full
    'Elite Interceptor // Rejoinder' — without this fallback those deck cards miss
    the lookup and render as cmc 0 / type Other."""
    lookup: dict = {}
    for c in pool_raw:
        nm = c.get("name")
        if not nm:
            continue
        lookup.setdefault(nm, c)
        if " // " in nm:
            lookup.setdefault(nm.split(" // ")[0], c)
    return lookup


def _largest_remainder(weights: dict, total: int) -> dict:
    """Allocate `total` integer units across keys proportionally to `weights`
    (sum exactly == total via largest-remainder). weights must sum > 0."""
    wsum = sum(weights.values())
    raw = {k: total * w / wsum for k, w in weights.items()}
    alloc = {k: int(v) for k, v in raw.items()}
    rem = total - sum(alloc.values())
    # hand out the remaining units to the largest fractional parts
    order = sorted(weights, key=lambda k: raw[k] - alloc[k], reverse=True)
    for i in range(rem):
        alloc[order[i % len(order)]] += 1
    return alloc


# ---------------------------------------------------------------------------
# contract pieces
# ---------------------------------------------------------------------------

def _deck_entries(deck_names: list, lookup: dict) -> list:
    """[{name,cmc,type,qty}], first-seen order; qty folds duplicates."""
    counts: dict = {}
    order: list = []
    for nm in deck_names:
        if nm not in counts:
            counts[nm] = 0
            order.append(nm)
        counts[nm] += 1
    out = []
    for nm in order:
        c = lookup.get(nm, {})
        try:
            cmc = int(float(c.get("cmc", 0) or 0))
        except (TypeError, ValueError):
            cmc = 0
        out.append({
            "name": nm,
            "cmc": cmc,
            "type": _primary_type(c.get("type_line", "")),
            "qty": counts[nm],
        })
    return out


def _manabase_stub(deck_names: list, lookup: dict) -> tuple[list, str | None]:
    """Naive pip-split: count W/U/B/R/G pips across the 23 deck cards, allocate
    TOTAL_LANDS basics proportionally (largest-remainder, sums to TOTAL_LANDS).
    Returns (stub, note). Stub is [{land, qty}] in WUBRG order."""
    pip_counts = {c: 0 for c in PIPS}
    for nm in deck_names:
        mc = _front_mana_cost(lookup.get(nm, {}))
        for c in PIPS:
            pip_counts[c] += _count_pip(mc, c)
    present = {c: pip_counts[c] for c in PIPS if pip_counts[c] > 0}
    if not present:
        # colorless-only deck (degenerate) — be honest rather than fabricate a split
        return [], f"no colored pips found; {TOTAL_LANDS} basics not allocated"
    alloc = _largest_remainder(present, TOTAL_LANDS)
    stub = [{"land": COLOR_TO_BASIC[c], "qty": alloc[c]} for c in PIPS if alloc.get(c)]
    return stub, None


def _nonbasic_land_hints(pool_raw: list, colors: list, splash: str | None) -> list:
    """Names of nonbasic lands in the POOL whose color identity touches the deck's
    colors — surfaced as 'slot these over basics' hints (spec: surface pool dual
    lands as splash hints)."""
    wanted = set(colors or []) | ({splash} if splash else set())
    hints: list = []
    seen: set = set()
    for c in pool_raw:
        tl = c.get("type_line", "")
        if "Land" not in tl or "Basic Land" in tl:
            continue
        ci = set(c.get("color_identity") or c.get("colors") or [])
        if ci and ci & wanted and c.get("name") not in seen:
            seen.add(c.get("name"))
            hints.append(c["name"])
    return hints


def _confidence(configs: list) -> dict:
    """Heuristic from the #1->#2 viability gap. Clearly labeled — NOT a 10b-3 band."""
    if len(configs) < 2:
        return {"level": "low", "note": "only one viable config considered (heuristic)"}
    gap = round(configs[0]["viability_score"] - configs[1]["viability_score"], 2)
    level = "high" if gap >= 1.5 else "med" if gap >= 0.5 else "low"
    return {"level": level, "note": f"gap to #2 = +{gap:.2f} (heuristic, not a calibrated band)"}


def _curve_str(curve: dict) -> str:
    if not curve:
        return "n/a"
    return " ".join(f"{b}:{curve[b]}" for b in sorted(curve) if curve.get(b))


def _why(top_config: dict, s3_config: dict, build: dict) -> str:
    """Reused Stage 2 reasoning string + a templated one-line deck summary
    (colors · archetype · removal · curve). Not a rationale layer (spec §5)."""
    base = (top_config.get("reasoning") or "").strip()
    colors = "".join(s3_config.get("colors", []))
    splash = ("+" + s3_config["splash_color"]) if s3_config.get("splash_color") else ""
    removal = top_config.get("removal_density")
    curve = build.get("rationale", {}).get("curve_distribution", {})
    summary = (
        f"Build summary: {colors}{splash} {s3_config.get('archetype')} - "
        f"{removal} removal - curve [{_curve_str(curve)}]."
    )
    return f"{base}\n\n{summary}" if base else summary


def _alt(c: dict) -> dict:
    return {
        "colors": c.get("main_colors", []),
        "splash": c.get("splash_colors", []),
        "archetype": c.get("archetype"),
        "viability": c.get("viability_score"),
    }


def _stage_status(res: dict) -> dict:
    has_cfg = bool(res.get("stage2_configs"))
    builds = res.get("builds", [])
    if builds:
        s3 = builds[0].get("lp_status", "?")
    elif res.get("errors"):
        s3 = "error"
    else:
        s3 = "—"
    return {
        "stage1": "done" if has_cfg else "—",   # Stage 1 scoring runs inside Stage 2 load_pool
        "stage2": "done" if has_cfg else ("error" if res.get("errors") else "—"),
        "stage3": s3,
    }


def _base_caveats(set_label: str) -> list:
    caveats = [
        "Manabase is a naive pip-split SUGGESTION (17 basics) — Stage 4 manabase "
        "refinement is the next stage; swap in dual/utility lands and adjust counts.",
        "'Why' is the Stage 2 reasoning string + a templated deck summary, not a "
        "full rationale layer.",
        "Confidence is a heuristic from the #1->#2 viability gap, not a calibrated "
        "confidence band.",
    ]
    if set_label == "SOS":
        caveats.append(
            "Card quality is calibrated on SOS; these picks are the SOS-calibrated ones."
        )
    else:
        caveats.append(
            "Card quality is calibrated on SOS (+ the per-set workflow for TMNT/Marvel). "
            "A pasted non-SOS pool runs, but quality is only as good as that set's "
            "calibration — strongest on SOS."
        )
    return caveats


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def build_view_model(
    run_spine_result: dict,
    pool_raw: list,
    *,
    unresolved: list | None = None,
    set_label: str = "SOS",
) -> dict:
    """run_spine output -> spec §4 contract.

    pool_raw is the resolved pool (raw Scryfall dicts) — needed for per-card
    cmc/type/mana_cost (run_spine returns deck NAMES only) and dual-land hints.
    `unresolved` (name-lookup misses) and run_spine `errors` are always surfaced.
    """
    unresolved = list(unresolved or [])
    res = run_spine_result or {}
    errors = list(res.get("errors", []))
    configs = res.get("stage2_configs", []) or []
    builds = res.get("builds", []) or []
    pool_size = res.get("pool_size", len(pool_raw))
    lookup = _build_lookup(pool_raw)

    caveats = _base_caveats(set_label)

    vm: dict = {
        "pool_size": pool_size,
        "resolved": pool_size,            # cards in the pool we built from (copies incl.)
        "unresolved": unresolved,
        "recommendation": None,
        "alternatives": [_alt(c) for c in configs[:3]],
        "stage_status": _stage_status(res),
        "caveats": caveats,
        "errors": errors,                 # honest addition (spec §3: always surface)
    }

    # No build -> surface errors/alternatives, recommendation stays null.
    if not builds:
        if not errors:
            vm["errors"].append("no build produced (Stage 3 returned no deck)")
        return vm

    build = builds[0]
    cfg = build.get("config", {})
    top = configs[0] if configs else {}

    deck = _deck_entries(build.get("deck", []), lookup)
    manabase, mana_note = _manabase_stub(build.get("deck", []), lookup)
    if mana_note:
        caveats.append(f"Manabase stub: {mana_note}.")
    duals = _nonbasic_land_hints(pool_raw, cfg.get("colors", []), cfg.get("splash_color"))
    if duals:
        caveats.append(
            "Pool nonbasic lands you can slot over basics: " + ", ".join(duals) + "."
        )

    vm["recommendation"] = {
        "colors": cfg.get("colors", []),
        "splash": [cfg["splash_color"]] if cfg.get("splash_color") else [],
        "archetype": cfg.get("archetype"),
        "viability": top.get("viability_score"),
        "why": _why(top, cfg, build),
        "deck": deck,
        "splash_flags": build.get("splash_flags", []),
        "manabase_stub": manabase,
        "confidence": _confidence(configs),
    }
    return vm
