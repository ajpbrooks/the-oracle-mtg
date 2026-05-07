"""
Engine audit — 7 mechanical checks for every engine before it ships.

Each check maps to a real bug we've hit in a prior audit (Silverquill, Mutagen,
TMNT). See ENGINE_AUDIT.md for the rationale behind each check and the
thresholds.

Usage:
    python audit_engine.py "SOS Silverquill Repartee"
    python audit_engine.py --all
    python audit_engine.py --all --exit-on-fail    # CI-friendly

Exit code is 0 if all checks PASS (WARN allowed), non-zero if any check FAILS.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

if hasattr(sys.stdout, "reconfigure"):
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass

from role_taxonomy import ALL_ENGINES, EngineTemplate, classify_card
from hybrid_classifier import should_escalate


# ---------------------------------------------------------------------------
# Thresholds — differ for set-specific (narrow archetype) vs broad engines.
# These come from the spread we've observed across 24 engines: set-specific
# engines live in 100–1000 B+ count, broad engines in 200–3000 B+ count.
# ---------------------------------------------------------------------------

THRESHOLDS = {
    "set_specific": {
        "b_plus_max":        1000,   # Any more suggests loose matchers
        "single_role_max":   500,    # One primitive shouldn't label 500+ cards
        "escalation_warn":   0.01,   # 1%
        "escalation_fail":   0.05,   # 5%
    },
    "broad": {
        "b_plus_max":        3500,
        "single_role_max":   2000,
        "escalation_warn":   0.03,
        "escalation_fail":   0.10,
    },
}

# Universal staples — should be noise for set-specific engines. Broad engines
# can legitimately tier some of these (Birds of Paradise → Landfall, etc.).
UNIVERSAL_STAPLES = [
    "Sol Ring",
    "Counterspell",
    "Lightning Bolt",
    "Swords to Plowshares",
    "Dark Ritual",
    "Brainstorm",
    "Llanowar Elves",
    "Command Tower",
]


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

Status = Literal["PASS", "WARN", "FAIL"]


@dataclass
class CheckResult:
    name: str
    status: Status
    summary: str
    details: list[str]

    def print(self, indent: int = 2) -> None:
        tag = {"PASS": "[PASS]", "WARN": "[WARN]", "FAIL": "[FAIL]"}[self.status]
        pad = " " * indent
        print(f"{pad}{tag}  {self.name}: {self.summary}")
        for d in self.details:
            print(f"{pad}        {d}")


def _get_oracle_text(c: dict) -> str:
    if "card_faces" in c:
        return " | FACE_BREAK | ".join(
            f.get("oracle_text", "") for f in c["card_faces"] if f.get("oracle_text")
        )
    return c.get("oracle_text", "") or ""


def _get_type_line(c: dict) -> str:
    if "card_faces" in c:
        return " // ".join(f.get("type_line", "") for f in c["card_faces"])
    return c.get("type_line", "") or ""


def _load_cards(oracle_path: Path) -> list[dict]:
    with open(oracle_path, encoding="utf-8") as f:
        data = json.load(f)
    return [c for c in data if c.get("lang") == "en" and not c.get("digital")]


def _classify_all(cards: list[dict], engine: EngineTemplate) -> list[tuple[dict, object]]:
    """Classify every card against the engine. Returns (card, classification) pairs."""
    out = []
    for c in cards:
        txt = _get_oracle_text(c)
        tl = _get_type_line(c)
        cls = classify_card(c.get("name", ""), txt, tl, engine)
        out.append((c, cls))
    return out


def _is_set_specific(engine: EngineTemplate) -> bool:
    return bool(getattr(engine, "set_tag", None))


def _threshold_profile(engine: EngineTemplate) -> dict:
    return THRESHOLDS["set_specific"] if _is_set_specific(engine) else THRESHOLDS["broad"]


# Per-engine archetype keyword overrides. Used by the known-carriers check
# when the first role's name strips to something other than the actual
# archetype keyword (e.g., Lorehold's first role is `graveyard_leaves_payoff`
# but the keyword that appears in card text is `flashback`).
KEYWORD_OVERRIDES = {
    "SOS Lorehold Flashback":   "flashback",
    "SOS Quandrix Increment":   "increment",
    # Mutagen doesn't have a single keyword — first role is `token_generation`
    # which is a primitive, not the archetype signature. Skip this check.
    "TMNT Mutagen":             None,
}


def _guess_keyword(engine: EngineTemplate) -> str | None:
    """Guess the archetype keyword from the first primary role's name.
    e.g., 'sneak_payoff' -> 'sneak'. Returns None if can't infer."""
    if engine.name in KEYWORD_OVERRIDES:
        return KEYWORD_OVERRIDES[engine.name]
    if not engine.roles:
        return None
    first = engine.roles[0].name
    for suffix in ("_payoff", "_carrier"):
        if first.endswith(suffix):
            return first[: -len(suffix)]
    return None


# ---------------------------------------------------------------------------
# The 7 checks
# ---------------------------------------------------------------------------

def check_pyramid(classified: list[tuple[dict, object]]) -> CheckResult:
    """S/A/B counts should form a pyramid (S <= A <= B). Empty bands above
    C indicate bimodal scoring — usually a matcher-confidence issue."""
    tiers = Counter(cls.tier for _, cls in classified)
    s, a, b, c = tiers["S"], tiers["A"], tiers["B"], tiers["C"]
    summary = f"S={s} A={a} B={b} C={c} noise={tiers['noise']}"
    details = []
    if s > a:
        return CheckResult("Tier pyramid", "FAIL",
                           f"{summary} — S({s}) > A({a}), inverted pyramid",
                           ["Thresholds too loose at S or too tight at A"])
    if a > b:
        return CheckResult("Tier pyramid", "FAIL",
                           f"{summary} — A({a}) > B({b}), inverted pyramid",
                           ["Likely over-weighted MULTIPLIER matchers in a few roles"])
    if s > 0 and a == 0:
        return CheckResult("Tier pyramid", "FAIL",
                           f"{summary} — S-tier populated but A-tier is empty",
                           ["Bimodal scoring: scores cluster above S threshold or below B,",
                            " nothing lands in the A band. Fix: raise S or lower A threshold."])
    return CheckResult("Tier pyramid", "PASS", summary, [])


def check_b_plus_breadth(classified: list[tuple[dict, object]],
                         engine: EngineTemplate) -> CheckResult:
    """B+ count shouldn't exceed the profile's max. Sets the ceiling for how
    many cards the engine can reasonably label as meaningful synergy."""
    b_plus = sum(1 for _, cls in classified if cls.tier in ("S", "A", "B"))
    total = len(classified)
    pct = 100 * b_plus / total if total else 0
    limit = _threshold_profile(engine)["b_plus_max"]
    tag = "set-specific" if _is_set_specific(engine) else "broad"
    summary = f"{b_plus} B+ ({pct:.2f}%)"
    if b_plus > limit:
        return CheckResult("B+ breadth", "FAIL",
                           f"{summary} — over {tag} target of {limit}",
                           ["This engine is labeling too many cards — not filtering.",
                            "Likely cause: enabler roles weighted too high, or matchers too loose.",
                            "Fix: lower enabler-role weights below w=0.5 for set-specific engines."])
    return CheckResult("B+ breadth", "PASS",
                       f"{summary} — under {tag} target of {limit}", [])


def check_single_role_b_plus(classified: list[tuple[dict, object]],
                             engine: EngineTemplate) -> CheckResult:
    """Count cards that tier B+ on exactly ONE role. If any single enabler
    role labels hundreds of cards alone, its weight is too close to payoff
    weights and it's doing archetype-identification on its own."""
    per_role = Counter()
    for _, cls in classified:
        if cls.tier not in ("S", "A", "B"):
            continue
        unique_roles = {r.role_name for r in cls.roles}
        if len(unique_roles) == 1:
            per_role[next(iter(unique_roles))] += 1
    if not per_role:
        return CheckResult("Single-role B+", "PASS",
                           "no role solo-labels B+ cards", [])
    worst_role, worst_count = per_role.most_common(1)[0]
    limit = _threshold_profile(engine)["single_role_max"]
    summary = f"max={worst_count} ({worst_role})"
    details = [f"{cnt:>5}  {name}" for name, cnt in per_role.most_common()]
    if worst_count > limit:
        details.append(f"Target: max <{limit}")
        details.append("Fix: drop this role's weight below payoff-role weight, "
                       "enough that role_weight * 1.5 * max_conf < B threshold.")
        return CheckResult("Single-role B+", "FAIL",
                           f"{summary} — exceeds {limit}", details)
    return CheckResult("Single-role B+", "PASS",
                       f"{summary} — under {limit}", details[:5])


def check_escalation_rate(classified: list[tuple[dict, object]],
                          engine: EngineTemplate) -> CheckResult:
    """Escalation rate. Over-broad markers flag generic Magic templating
    (e.g., 'target creature', 'if you would') for LLM review.
    At $0.02/card, even 1% escalation costs ~$7 per engine per full run."""
    esc_count = 0
    reason_counts = Counter()
    for c, cls in classified:
        txt = _get_oracle_text(c)
        esc, reason = should_escalate(cls, txt, engine)
        if esc:
            esc_count += 1
            reason_counts[reason] += 1
    total = len(classified)
    rate = esc_count / total if total else 0
    profile = _threshold_profile(engine)
    summary = f"{esc_count}/{total} = {100*rate:.3f}%"
    details = [f"{cnt:>5}  {r[:75]}" for r, cnt in reason_counts.most_common(5)]
    if rate >= profile["escalation_fail"]:
        return CheckResult("Escalation rate", "FAIL",
                           f"{summary} — hard fail above {100*profile['escalation_fail']:.0f}%",
                           details + ["Investigate which markers fire most often — "
                                      "they likely match fundamental Magic templating."])
    if rate >= profile["escalation_warn"]:
        return CheckResult("Escalation rate", "WARN",
                           f"{summary} — over {100*profile['escalation_warn']:.0f}% warning line",
                           details)
    return CheckResult("Escalation rate", "PASS",
                       f"{summary} — under {100*profile['escalation_warn']:.0f}% target", details[:3])


def check_marker_overlap(classified: list[tuple[dict, object]],
                         engine: EngineTemplate) -> CheckResult:
    """For each escalation marker, count cards where the marker matches AND
    regex score is 0 (i.e., the marker could meaningfully escalate). If every
    marker is shadowed by a primary role matcher (0 potential escalations),
    the escalation path is structurally unreachable — warn so the author
    makes that a deliberate choice, not an accident."""
    if not engine.escalation_markers:
        return CheckResult("Marker reachability", "PASS", "no markers defined", [])
    marker_hits = []  # (pattern, cards_with_text_and_score_zero)
    for m in engine.escalation_markers:
        count = 0
        for c, cls in classified:
            if cls.score > 0:
                continue
            txt = _get_oracle_text(c)
            if m.search(txt):
                count += 1
        marker_hits.append((m.pattern, count))
    total_potential = sum(n for _, n in marker_hits)
    dead_markers = [p for p, n in marker_hits if n == 0]
    summary = f"{total_potential} potential escalations across {len(engine.escalation_markers)} markers"
    details = [f"{n:>4}  {p[:70]}" for p, n in marker_hits]
    if total_potential == 0:
        return CheckResult("Marker reachability", "WARN",
                           "0 potential escalations — every marker fully shadowed by primary roles",
                           details + ["This may be intentional (narrow archetype with no fuzzy edge cases)",
                                      "or a bug (markers copied from role matchers). Confirm with author."])
    if len(dead_markers) == len(engine.escalation_markers):
        # (Can't happen if total_potential > 0, but defensive)
        return CheckResult("Marker reachability", "WARN",
                           "all markers are dead code", details)
    # Only WARN when a majority of markers are dead — a single redundant
    # marker among many isn't actionable, but 50%+ dead indicates the
    # author probably cargo-culted markers from primary role patterns.
    if len(dead_markers) >= len(engine.escalation_markers) / 2:
        return CheckResult("Marker reachability", "WARN",
                           f"{len(dead_markers)}/{len(engine.escalation_markers)} markers are dead code",
                           details + ["Dead: " + ", ".join(p[:40] for p in dead_markers[:3]),
                                      "Markers that mirror primary role patterns can never fire "
                                      "(role matcher makes score > 0 first)."])
    # Minor dead-marker count: PASS with note
    note = [f"note: {len(dead_markers)} minor dead marker(s)"] if dead_markers else []
    return CheckResult("Marker reachability", "PASS", summary, details[:3] + note)


def check_staple_pollution(classified: list[tuple[dict, object]],
                           engine: EngineTemplate) -> CheckResult:
    """Universal staples (Sol Ring, Counterspell, Lightning Bolt) must not
    tier as archetype synergy for set-specific engines. For broad engines,
    some legitimate matches are allowed (e.g., Llanowar Elves → Landfall)
    but mass-pollution is still a bug."""
    by_name = {c.get("name"): (c, cls) for c, cls in classified}
    offenders = []
    for staple in UNIVERSAL_STAPLES:
        pair = by_name.get(staple)
        if not pair:
            continue
        c, cls = pair
        if cls.tier in ("S", "A", "B"):
            offenders.append((staple, cls.tier, cls.score,
                              ",".join(r.role_name for r in cls.roles)))
    if not offenders:
        return CheckResult("Staple pollution", "PASS",
                           f"all {len(UNIVERSAL_STAPLES)} staples classify as noise or C-tier", [])
    details = [f"{s:25} tier={t}  score={sc:.2f}  roles={r}" for s, t, sc, r in offenders]
    if _is_set_specific(engine):
        return CheckResult("Staple pollution", "FAIL",
                           f"{len(offenders)} universal staple(s) tier B+ in a set-specific engine",
                           details)
    # Broad engines: allow a couple, fail on mass pollution
    if len(offenders) >= 4:
        return CheckResult("Staple pollution", "FAIL",
                           f"{len(offenders)} staples tier B+ — likely loose matchers",
                           details)
    return CheckResult("Staple pollution", "WARN",
                       f"{len(offenders)} staple(s) tier B+ — confirm intentional",
                       details)


def check_known_carriers(classified: list[tuple[dict, object]],
                         engine: EngineTemplate) -> CheckResult:
    """For set-specific engines, find cards from the set that contain the
    archetype keyword in oracle text. All must tier B+ or the regex is
    missing keyword carriers (usually reminder-text stripping issues)."""
    if not _is_set_specific(engine):
        return CheckResult("Known carriers", "PASS",
                           "skipped (broad engine — no single archetype keyword)", [])
    keyword = _guess_keyword(engine)
    if not keyword:
        return CheckResult("Known carriers", "WARN",
                           "could not guess archetype keyword from first role name", [])
    # Map set_tag to actual Scryfall set-code prefixes. Set codes don't always
    # match set_tag abbreviation (TMNT → tmt/tmc/ttmc etc), so keep an explicit
    # mapping. Add an entry per new set_tag when registering set-specific engines.
    SET_CODE_MAP = {
        "TMNT": ("tmt", "tmc", "ttmc", "tmt"),
        "SOS":  ("sos", "soc", "tsos", "tsoc"),
    }
    set_tag = engine.set_tag
    prefixes = SET_CODE_MAP.get(set_tag, (set_tag.lower(),))
    misses = []
    total_carriers = 0
    for c, cls in classified:
        s = c.get("set", "").lower()
        if not any(s.startswith(p) for p in prefixes):
            continue
        txt = _get_oracle_text(c).lower()
        if keyword not in txt:
            continue
        total_carriers += 1
        if cls.tier not in ("S", "A", "B"):
            misses.append((c.get("name"), cls.tier, cls.score))
    if total_carriers == 0:
        return CheckResult("Known carriers", "WARN",
                           f"no '{keyword}' carriers found in set '{set_tag}'",
                           ["Either the keyword guess is wrong or the set isn't loaded yet."])
    summary = f"{total_carriers - len(misses)}/{total_carriers} '{keyword}' carriers tier B+"
    details = [f"  {n:30} tier={t}  score={sc:.2f}" for n, t, sc in misses[:8]]
    if misses:
        return CheckResult("Known carriers", "FAIL",
                           summary + f" — {len(misses)} missed",
                           details + ["Usually caused by reminder-text stripping erasing",
                                      "the keyword context. Add a matcher for the",
                                      "stripped form (e.g., bare '{keyword} {cost}')."])
    return CheckResult("Known carriers", "PASS", summary, [])


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def audit(engine_name: str, cards: list[dict]) -> tuple[list[CheckResult], bool]:
    """Run all 7 checks. Returns (results, any_failed)."""
    engine = ALL_ENGINES[engine_name]
    classified = _classify_all(cards, engine)
    tag = f"set-specific [{engine.set_tag}]" if _is_set_specific(engine) else "broad"
    print(f"\n{'='*80}")
    print(f"  AUDIT: {engine_name}  ({tag})")
    print(f"{'='*80}\n")

    results = [
        check_pyramid(classified),
        check_b_plus_breadth(classified, engine),
        check_single_role_b_plus(classified, engine),
        check_escalation_rate(classified, engine),
        check_marker_overlap(classified, engine),
        check_staple_pollution(classified, engine),
        check_known_carriers(classified, engine),
    ]
    for r in results:
        r.print()

    failed = any(r.status == "FAIL" for r in results)
    warned = any(r.status == "WARN" for r in results)
    summary_tag = "FAIL" if failed else ("WARN" if warned else "PASS")
    print(f"\n  OVERALL: [{summary_tag}]\n")
    return results, failed


def main() -> None:
    p = argparse.ArgumentParser(description="Mechanical audit checks for engine quality")
    p.add_argument("engine", nargs="?", help="Engine name (e.g., 'TMNT Sneak'). Omit with --all.")
    p.add_argument("--all", action="store_true", help="Audit every registered engine")
    p.add_argument("--oracle-path", default="oracle_cards.json")
    p.add_argument("--exit-on-fail", action="store_true",
                   help="Exit non-zero if any engine has a FAIL (for CI use)")
    args = p.parse_args()

    if not args.all and not args.engine:
        p.error("provide an engine name or --all")

    cards = _load_cards(Path(args.oracle_path))
    print(f"Loaded {len(cards):,} playable English cards")

    if args.all:
        engine_names = list(ALL_ENGINES.keys())
    else:
        if args.engine not in ALL_ENGINES:
            # Case-insensitive lookup
            matches = [n for n in ALL_ENGINES if n.lower() == args.engine.lower()]
            if not matches:
                print(f"Unknown engine '{args.engine}'. Available:")
                for n in ALL_ENGINES: print(f"  {n}")
                sys.exit(2)
            engine_names = matches
        else:
            engine_names = [args.engine]

    any_failed = False
    roll_up = []
    for name in engine_names:
        results, failed = audit(name, cards)
        any_failed = any_failed or failed
        status = "FAIL" if failed else (
            "WARN" if any(r.status == "WARN" for r in results) else "PASS"
        )
        roll_up.append((name, status))

    if len(roll_up) > 1:
        print(f"\n{'='*80}\n  ROLL-UP\n{'='*80}")
        for name, status in roll_up:
            print(f"  [{status}]  {name}")

    if args.exit_on_fail and any_failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
