"""
profiler_engine.py — profiler→engine adapter (Fork A, 2026-06-19)
=================================================================

Lets Stage 2 `tag_archetypes` and Stage 3 `archetype_premium` consume an LLM
*profiler* output (`phase_10a_profiler_outputs/<set>_..._screened.json`) in place
of a hand-authored regex `EngineTemplate` (`role_taxonomy.py`). It is the
productized per-set path: the profiler runs once per set, the cached profile
drives the optimizer — no per-set regex authoring.

Authoritative spec: `fork_a_profiler_engine_adapter_code_kickoff.md` and
`fork_a_profiler_engine_adapter_investigation_2026-06-19.md`.

Why this is a thin adapter (the key resolved question)
------------------------------------------------------
The regex engine's tier vocabulary is exactly ``{"S","A","B","C","noise"}``
(`role_taxonomy.CardClassification.tier`; `stage3_lp.ARCHETYPE_TIER_MULTIPLIERS`
is keyed on it). The profiler emits, per card, a list of
``archetype_affinities = [{"archetype": <name>, "tier": "S"|"A"|"B"|"C"}, ...]``.
So the affinity→tier map is the **identity**: a card affine to the queried
archetype classifies at its stated tier; a card with no affinity to that
archetype classifies as ``"noise"`` (the off-archetype filler bucket). No
binary member/non-member fallback is needed — the strength gradient is native
to the profiler output. (The kickoff's stop-trigger "affinity carries no usable
tier signal" therefore does not fire.)

What this module is NOT
-----------------------
- It does not author or modify the regex SOS engines (they remain the
  calibration baseline + the SOS A/B reference).
- It does not wire any set into the live spine. The SOS A/B harness
  (`fork_a_sos_ab.py`) passes an `EngineSet` explicitly; the registry below is
  the seam future per-set wiring will use, but nothing is auto-wired here.

Contract
--------
A `ProfilerEngine` is **per-archetype** (mirroring the per-archetype regex
engines in `stage2_archetype_selector.SOS_ENGINES`). `role_taxonomy.classify_card`
dispatches to it via a duck-typed guard (`engine.is_profiler_engine`) and gets
back a `CardClassification` carrying only `.tier` populated — which is all the
two consumers read.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import json

from role_taxonomy import CardClassification

# Profiler affinity tiers map identically onto the engine tier vocabulary.
# Anything outside this set that still *appears* as an affinity is treated as a
# tangential member ("C") rather than dropped, so membership is never silently
# lost; the off-set tier is flagged on the returned classification.
_VALID_TIERS = {"S", "A", "B", "C"}
_NON_MEMBER_TIER = "noise"
_VALID_COLORS = set("WUBRG")


def _front_face(name: str) -> str:
    """
    Front-face of a (possibly double-faced) card name.

    Matches how Stage 1 `load_pool()` stores names — DFC cards are keyed by their
    front-face name only (e.g. "Adventurous Eater"), while the profiler keys on
    the full "Adventurous Eater // Have a Bite". This is the same idiom used in
    `stage3_lp.build_deck` (`_dfc_front`), `stage3_validate`, and
    `sealed_optimizer_lp` — reused here, not reinvented, so the lookup key lines
    up on both single- and double-faced cards.
    """
    return (name or "").split(" // ")[0].strip()


def _parse_color_pair(color_pair: str) -> frozenset:
    """Parse a profiler ``color_pair`` like "WB" into ``frozenset({"W","B"})``."""
    return frozenset(c for c in (color_pair or "").upper() if c in _VALID_COLORS)


class ProfilerEngine:
    """
    A per-archetype engine backed by a profiler's `card_assignments`, satisfying
    the slice of the `EngineTemplate` contract that `classify_card` consumers use.

    Holds a single archetype's lookup: ``{front_face_name -> tier}`` for every
    card the profiler marked affine to this archetype. Cards absent from the map
    are not members of this archetype → ``"noise"``.
    """

    # Duck-typed sentinel `classify_card` checks to dispatch to the profiler path.
    is_profiler_engine = True

    # ── EngineTemplate-compatibility shims (Fork A premium redesign, 2026-06-26) ──
    # Stage 2's post-fix `tag_archetypes` L1 gate and `_archetype_premium` L2 path
    # read these off the engine. The profiler carries no payoff/fuel role metadata,
    # so it declares an EMPTY payoff set + a DISABLED fuel gate: `is_payoff_anchored`
    # then returns False for every profiler card (no payoff_roles) and the L1 gate
    # (threshold > 0) never fires — i.e. the profiler keeps its full non-noise tag
    # set, exactly as before this redesign. The profiler does NOT reuse the authored
    # binary payoff/fuel L2 weighting (that would flatten every card to one weight);
    # instead `_archetype_premium` branches on `is_profiler_engine` and weights each
    # card by its TIER gradient (see PROFILER_TIER_DISTINCTIVENESS in stage2).
    payoff_roles: list = []
    fuel_payoff_threshold: int = 0
    fuel_distinctiveness_weight: float = 1.0

    def __init__(self, archetype: str, tier_by_front_face: dict[str, str],
                 must_include_fronts: Optional[set] = None):
        self.archetype = archetype
        self._tier = dict(tier_by_front_face)
        self._must_include = set(must_include_fronts or set())

    def classify(self, name: str) -> CardClassification:
        """
        Return a `CardClassification` whose `.tier` is this card's affinity tier
        for this engine's archetype (S/A/B/C), or "noise" if not affine.

        Only `.tier` is meaningful here; `score` is a coarse rank surrogate so any
        accidental score-based consumer degrades gracefully rather than crashing.
        """
        front = _front_face(name)
        raw = self._tier.get(front)
        flags = ["profiler"]
        if raw is None:
            tier = _NON_MEMBER_TIER
        elif raw in _VALID_TIERS:
            tier = raw
        else:
            # Affinity present but tier letter off-vocabulary: keep membership as
            # a tangential "C" and surface the anomaly rather than silently drop.
            tier = "C"
            flags.append(f"profiler_offset_tier:{raw}")
        if front in self._must_include:
            flags.append("profiler_must_include")
        return CardClassification(
            card_name=name,
            oracle_text="",
            type_line="",
            score=_TIER_RANK.get(tier, 0.0),
            tier=tier,
            flags=flags,
        )

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"ProfilerEngine(archetype={self.archetype!r}, cards={len(self._tier)})"


# Coarse score surrogate (NOT the engine's calibrated score; only a monotone
# stand-in keyed to tier so a stray `.score` read stays ordered).
_TIER_RANK = {"S": 4.0, "A": 3.0, "B": 2.0, "C": 1.0, _NON_MEMBER_TIER: 0.0}


@dataclass
class EngineSet:
    """
    A set's archetype bundle — the unit a per-set engine registry maps to. It
    carries everything Stage 2/3 derive from the authored SOS module globals so
    those stages can be made source-polymorphic without referencing globals:

      - ``engines``  : {archetype_name -> engine}  (EngineTemplate | ProfilerEngine | None)
      - ``colors``   : {archetype_name -> frozenset(colors)}  (natural color pair)
      - ``names``    : ordered list of archetype_name (config enumeration order)
      - ``set_code`` : the set this bundle describes ("SOS", "MSH", ...)
      - ``source``   : "authored" (regex) or "profiler"

    For the authored SOS set this wraps the existing
    ``SOS_ENGINES`` / ``ARCHETYPE_COLORS`` / ``ARCHETYPE_NAMES`` constants
    verbatim; for a profiled set it is produced by `build_profiler_engine_set`.
    """
    engines: dict
    colors: dict
    names: list
    set_code: str = ""
    source: str = "profiler"

    def engine_for(self, archetype: str):
        return self.engines.get(archetype)

    def colors_for(self, archetype: str) -> frozenset:
        return self.colors.get(archetype, frozenset())


# Sentinel name for the always-present "no engine" fallback config, mirroring
# the authored `SOS_ENGINES["goodstuff"] = None` entry.
GOODSTUFF = "goodstuff"


def build_profiler_engine_set(profile_path, set_code: Optional[str] = None) -> EngineSet:
    """
    Build an `EngineSet` of `ProfilerEngine`s from a profiler screened/raw JSON.

    Source schema (per `fork_a_..._investigation`):
      profile["archetypes"]        -> [{name, color_pair, ...}, ...]
      profile["card_assignments"]  -> [{name, archetype_affinities:[{archetype,tier}],
                                        is_must_include_candidate_for:[...]}, ...]

    Archetype names + colors are taken from the profile itself (profiler-native
    names, e.g. "Witherbloom Infusion") so this generalizes to any profiled set.
    Adds the GOODSTUFF fallback (engine None) so config enumeration matches the
    authored set's structure.
    """
    path = Path(profile_path)
    profile = json.loads(path.read_text(encoding="utf-8"))

    archetypes = profile.get("archetypes", [])
    assignments = profile.get("card_assignments", [])

    arch_names = [a["name"] for a in archetypes]
    # Per-archetype tier index + must-include set, keyed by front-face name.
    tier_index: dict[str, dict[str, str]] = {n: {} for n in arch_names}
    must_index: dict[str, set] = {n: set() for n in arch_names}

    for ca in assignments:
        front = _front_face(ca.get("name", ""))
        if not front:
            continue
        for aff in (ca.get("archetype_affinities") or []):
            arch = aff.get("archetype")
            if arch in tier_index:
                # If a card lists the same archetype twice, keep the stronger tier.
                prev = tier_index[arch].get(front)
                cur = aff.get("tier")
                tier_index[arch][front] = _stronger_tier(prev, cur)
        for arch in (ca.get("is_must_include_candidate_for") or []):
            if arch in must_index:
                must_index[arch].add(front)

    engines: dict = {}
    colors: dict = {}
    for a in archetypes:
        name = a["name"]
        engines[name] = ProfilerEngine(name, tier_index[name], must_index[name])
        colors[name] = _parse_color_pair(a.get("color_pair", ""))

    # Always-present goodstuff fallback (no engine, no color requirement).
    engines[GOODSTUFF] = None
    colors[GOODSTUFF] = frozenset()
    names = arch_names + [GOODSTUFF]

    return EngineSet(
        engines=engines,
        colors=colors,
        names=names,
        set_code=set_code or profile.get("set_code", ""),
        source="profiler",
    )


def _stronger_tier(a: Optional[str], b: Optional[str]) -> str:
    """Return the stronger of two tier letters (S > A > B > C); ignores None."""
    order = {"S": 4, "A": 3, "B": 2, "C": 1}
    best, best_rank = None, -1
    for t in (a, b):
        r = order.get(t, -1)
        if r > best_rank:
            best, best_rank = t, r
    return best if best is not None else "C"


# ---------------------------------------------------------------------------
# Per-set engine registry (keyed by set_code) — the seam future per-set wiring
# uses. Nothing is auto-wired into the live spine here; the SOS A/B passes its
# EngineSet explicitly. `stage2_archetype_selector` registers the authored SOS
# EngineSet at import time (it owns the authored constants; importing them here
# would be circular).
# ---------------------------------------------------------------------------

ENGINE_SET_REGISTRY: dict[str, EngineSet] = {}


def register_engine_set(engine_set: EngineSet) -> None:
    ENGINE_SET_REGISTRY[engine_set.set_code] = engine_set


def get_engine_set(set_code: str) -> Optional[EngineSet]:
    return ENGINE_SET_REGISTRY.get(set_code)


# Committed profiler screened profiles for adapter-driven (non-authored) sets.
# Phase A wires Marvel (msh) to its onboarding run. Add a set here when its
# screened profile lands; the profile path must be committed to git.
PROFILER_PROFILES: dict[str, str] = {
    "MSH": "phase_10a_profiler_outputs/msh_claude_opus_4_6_20260614T150313Z_screened.json",
}


def _authored_engine_set(code: str) -> Optional[EngineSet]:
    """
    Assemble an authored `EngineSet` from the regex `EngineTemplate`s that
    `role_taxonomy` already carries for a set tag (e.g. "TMT"). Used only for
    authored sets NOT pre-registered by their owning module. SOS is excluded in
    practice — it is registered verbatim as `SOS_ENGINE_SET` at stage2 import,
    so `engines_for("SOS")` returns that canonical object (byte-identical),
    never this re-derivation. Returns None when the set has no authored engines.
    """
    # Local import: role_taxonomy has no profiler_engine dependency, so importing
    # it here (rather than at module top) keeps the dependency graph acyclic.
    from role_taxonomy import engines_for_set

    regex_engines = engines_for_set(code)
    if not regex_engines:
        return None
    engines: dict = dict(regex_engines)
    colors: dict = {
        name: frozenset(e.preferred_colors or []) for name, e in regex_engines.items()
    }
    names: list = list(regex_engines.keys())
    # goodstuff fallback, mirroring the authored SOS bundle structure.
    engines[GOODSTUFF] = None
    colors[GOODSTUFF] = frozenset()
    names.append(GOODSTUFF)
    return EngineSet(
        engines=engines, colors=colors, names=names, set_code=code, source="authored"
    )


def engines_for(set_code: str) -> EngineSet:
    """
    Resolve a set code to its `EngineSet` — the source-polymorphic unit Stage 2/3
    consume. Authored sets (SOS/TMT) resolve to their regex `EngineTemplate`
    bundle; adapter sets (msh) resolve to a profiler-built bundle over the
    committed screened profile. Results are cached in `ENGINE_SET_REGISTRY`.

    Resolution order:
      1. Already registered (SOS is registered by stage2 at import; anything
         built below is cached) → return it verbatim.
      2. A committed profiler profile exists → build + register a ProfilerEngine
         bundle (the msh adapter path).
      3. Authored regex engines exist for the tag → assemble + register.
      4. Otherwise → ValueError.
    """
    code = (set_code or "").upper()

    existing = get_engine_set(code)
    if existing is not None:
        return existing

    if code in PROFILER_PROFILES:
        es = build_profiler_engine_set(PROFILER_PROFILES[code], set_code=code)
        register_engine_set(es)
        return es

    authored = _authored_engine_set(code)
    if authored is not None:
        register_engine_set(authored)
        return authored

    raise ValueError(
        f"engines_for: no EngineSet for set '{set_code}' "
        f"(not registered, no profiler profile, no authored engines)."
    )
