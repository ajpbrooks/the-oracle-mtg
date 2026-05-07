# Engine Health Report — Implementation Brief

## Goal

Create `engine_health_report.py` — a script that runs automated quality checks across all 24 engines after any sweep or calibration pass. It detects role-definition gaps, complement-pair imbalances, and classification blind spots that currently only surface when a human notices something looks wrong (e.g., the TMNT missing-COMPLEMENTARY_PAIRS bug, the Repartee-Heroic gap).

This is NOT a replacement for `audit_engine.py`. That script runs 7 mechanical checks on individual engines (tier pyramid, B+ breadth, single-role B+, escalation rate, marker overlap, staple pollution, known-carrier recall). The health report is a **cross-engine, structural** analysis that catches problems `audit_engine.py` cannot: role imbalances within complement pairs, underweight payoff pools relative to peers, and must-hit card misses.

## Relationship to existing tools

- `audit_engine.py` — per-engine mechanical checks. Health report complements it; no duplication.
- `generate_validation_report.py` — regex-only sweep validator. Health report goes deeper (role ratios, cross-engine comparison).
- `engine_validation_report.txt` (70KB) — human-readable output from validation. Health report is structured/machine-parseable.

## Data sources

The script reads from files already produced by the existing pipeline:

- **Sweep CSVs**: `{engine_slug}_sweep.csv` (25 files). Columns used: `name`, `tier`, `score`, `roles_hit`, `is_ambiguous`, `oracle_id`. Located in project root.
- **COMPLEMENTARY_PAIRS**: dict in `synergy_graph.py` (line 78+). Maps engine name → frozenset(role_a, role_b) → bonus weight. Defines which role pairs form synergy edges.
- **Engine definitions**: `ALL_ENGINES` list from `role_taxonomy.py`. Each `EngineTemplate` has `.name`, `.roles` (list of `EngineRole` with `.name`, `.weight`, `.matchers`), `.set_tag` (None for generic, e.g. "SOS"/"TMNT" for set-specific).
- **Graph pickles**: `synergy_graph_{slug}.pkl` (24 files). Used for edge-count and connectivity checks.

## Three checks to implement

### Check 1: Complement Pair Imbalance Ratio

**What it catches:** The Repartee bug — `repartee_payoff` had 17 cards while its complement roles had 2,000+. A 1:126 ratio means the payoff side is starved and the synergy graph for that pair is effectively one-sided.

**Logic:**
```
For each engine in ALL_ENGINES:
    Load the engine's sweep CSV
    For each complement pair (role_a, role_b) in COMPLEMENTARY_PAIRS[engine.name]:
        count_a = number of B+ tier cards in sweep where roles_hit contains role_a
        count_b = number of B+ tier cards in sweep where roles_hit contains role_b
        ratio = max(count_a, count_b) / max(min(count_a, count_b), 1)
        if ratio > 15:
            WARN: "{engine.name}: {role_a}={count_a} vs {role_b}={count_b} (ratio {ratio:.0f}:1)"
```

**Thresholds:**
- ratio > 15 → WARN
- ratio > 50 → FAIL
- Either side = 0 → FAIL (dead complement pair)

**Edge case:** If an engine is missing from `COMPLEMENTARY_PAIRS` entirely, that's itself a FAIL — it means the TMNT bug (no complement pairs defined, graph builds with no role-pair edges). This is the check that would have caught the TMNT Sneak/Disappear/Alliance issue.

### Check 2: Payoff Cardinality Benchmark

**What it catches:** Engines where a primary payoff role has too few cards to generate meaningful synergy edges. Different from Check 1 because it doesn't require a complement pair — it flags absolute underpopulation.

**Logic:**
```
For each engine in ALL_ENGINES:
    is_set_specific = engine.set_tag is not None
    Load the engine's sweep CSV
    For each role in engine.roles:
        role_count = number of B+ tier cards where roles_hit contains role.name
        # Use different thresholds for set-specific vs. general engines
        if is_set_specific:
            if role.weight >= 0.7 and role_count < 5:
                WARN: "{engine.name}: primary role '{role.name}' has only {role_count} B+ cards"
        else:
            if role.weight >= 0.7 and role_count < 30:
                WARN: "{engine.name}: primary role '{role.name}' has only {role_count} B+ cards"
```

**Why weight >= 0.7:** This targets primary payoff/enabler roles, not utility roles. Low-weight roles (removal, ramp) are expected to be sparse in the sweep — they contribute small scores by design. Primary roles with few cards indicate a classification gap.

**Thresholds (general engines):**
- Primary role (weight >= 0.7) with < 30 B+ cards → WARN
- Primary role with < 10 B+ cards → FAIL

**Thresholds (set-specific engines):**
- Primary role (weight >= 0.7) with < 5 B+ cards → WARN
- Primary role with < 2 B+ cards → FAIL

### Check 3: Canary Card Recall Test

**What it catches:** Cards that are unambiguous, canonical examples of an archetype but the classifier misses them entirely. This is the only check that catches "we never considered mechanic X" gaps (like Heroic for Repartee). Automated pattern-matching can't discover a mechanic it doesn't know about — a curated reference list can.

**Structure:**
```python
CANARY_CARDS: dict[str, list[str]] = {
    "Aristocrats": [
        "Viscera Seer",         # free sac outlet, tier S archetype-definer
        "Blood Artist",         # death trigger payoff, tier S
        "Zulaport Cutthroat",   # death trigger payoff, tier S
        "Teysa Karlov",         # death trigger doubler (known prior miss)
        "Grave Pact",           # sac punisher
    ],
    "Tokens": [
        "Doubling Season",      # token doubler (known prior miss)
        "Anointed Procession",  # token doubler
        "Raise the Alarm",      # basic token producer
        "Bitterblossom",        # recurring token source
        "Purphoros, God of the Forge",  # token payoff
    ],
    "+1/+1 Counters": [
        "Hardened Scales",
        "Winding Constrictor",
        "Walking Ballista",
        "Doubling Season",      # can appear in multiple engines
        "Mikaeus, the Lunarch",
    ],
    # ... 5-10 cards per engine, 24 engines total
    # SET-SPECIFIC engines use set cards:
    "SOS Silverquill Repartee": [
        # Fill with known SOS repartee payoffs and enablers
    ],
}
```

**Logic:**
```
For each engine_name, canary_list in CANARY_CARDS:
    Load the engine's sweep CSV
    For each card_name in canary_list:
        Look up card_name in the sweep
        if not found OR tier == "noise":
            FAIL: "{engine_name}: canary card '{card_name}' scored as noise"
        elif tier == "C":
            WARN: "{engine_name}: canary card '{card_name}' only reached C tier (expected B+)"
```

**Important:** The canary list must be curated by someone with MTG knowledge. The script checks recall against the list; it cannot generate the list. This is the one part that requires a manual curation session. Recommend 5-10 cards per engine. Include known prior misses (Teysa Karlov, Doubling Season, Animate Dead, etc.) as regression anchors.

**For set-specific engines:** Canary cards should be set-specific. Use cards that WotC previewed as archetype flagships or that 17Lands data shows as top performers in that archetype.

## Output format

Print a structured report to stdout and optionally write to `engine_health_report.txt`. Format:

```
=== Engine Health Report ===
Generated: 2026-04-21 14:30:00
Engines checked: 24

--- Aristocrats ---
  [PASS]  Complement pair balance: sac_outlet=247 vs death_payoff=189 (1.3:1)
  [PASS]  Complement pair balance: fodder_generation=312 vs sac_outlet=247 (1.3:1)
  [WARN]  Payoff cardinality: drain_finisher has 22 B+ cards (threshold: 30)
  [PASS]  Canary recall: 5/5 canaries at B+ or above

--- SOS Silverquill Repartee ---
  [FAIL]  Complement pair balance: repartee_fuel=2142 vs repartee_payoff=17 (126:1)
  [FAIL]  Payoff cardinality: repartee_payoff has 17 B+ cards (threshold: 30)
  [WARN]  Canary recall: 4/5 canaries at B+ — MISS: "Hero of Iroas"

--- TMNT Sneak ---
  [PASS]  Engine present in COMPLEMENTARY_PAIRS
  [PASS]  Complement pair balance: ...
  ...

=== Summary ===
  PASS: 18 engines
  WARN: 4 engines (Aristocrats, Voltron, Mill, Reanimator)
  FAIL: 2 engines (SOS Silverquill Repartee, SOS Quandrix Increment)
```

## CLI interface

```
python engine_health_report.py                  # Run all 24 engines
python engine_health_report.py "Aristocrats"    # Run one engine
python engine_health_report.py --set SOS        # Run only SOS engines
python engine_health_report.py --json           # Output as JSON (for future UI integration)
python engine_health_report.py --exit-on-fail   # Non-zero exit code if any FAIL (CI-friendly)
```

Mirror the CLI patterns from `audit_engine.py` for consistency.

## Implementation notes

1. **Import from existing modules.** Use `from role_taxonomy import ALL_ENGINES, EngineTemplate` and `from synergy_graph import COMPLEMENTARY_PAIRS, graph_path_for`. Don't re-define engine lists or pair maps.

2. **Sweep CSV loading.** Slug derivation must match `graph_path_for` logic: `re.sub(r"[^a-zA-Z0-9]+", "_", engine.name).strip("_").lower()`. The CSV is `{slug}_sweep.csv`. If a sweep CSV doesn't exist for an engine, that's a FAIL (engine was never swept).

3. **roles_hit parsing.** The `roles_hit` column is a comma-separated string (e.g., `"sac_outlet,death_payoff,recursion"`). Parse with `str(val).split(",")` and strip whitespace. Handle NaN/empty values.

4. **Canary card curation.** The CANARY_CARDS dict should be defined at the top of the file, not loaded from an external file. It's small enough to inline (~240 entries for 24 engines × 10 cards) and having it in the source makes it easy to update during a Claude Code session. Include a comment block explaining the curation criteria.

5. **Graph connectivity check (optional bonus).** If time permits, add a 4th check: load each engine's graph pickle and report edge count + number of connected components. A graph with many small disconnected clusters suggests the COMPLEMENTARY_PAIRS don't adequately connect the engine's role taxonomy. This would have flagged the TMNT near-empty graphs. Low priority since the TMNT fix is already shipped, but useful as a regression check.

## Canary card curation session

The canary lists are the one part that requires MTG domain knowledge. Recommend doing this as a focused session:

1. For each of the 19 general engines: name 5-10 cards that are universally recognized as archetype staples (Commander/Modern/Legacy staples for that strategy). Prioritize cards that have been involved in prior misses (the 6 known-staple misses from the validation report: Teysa Karlov, Animate Dead, Victimize, Traumatize, Cranial Plating, Doubling Season).

2. For each of the 5 SOS engines: name 3-5 cards from the SOS set that are designed as archetype flagships (WotC preview cards, high-rarity archetype payoffs).

3. For the 3 TMNT engines: name 3-5 TMNT-specific cards per engine (Mutant/Turtle/Ninja tribal pieces, set-specific mechanics).

This curation can happen interactively in a Claude Code session — describe each engine's strategy and ask for canonical examples. The LLM can suggest candidates and Anthony confirms/edits. Estimate: 30-45 minutes for all 24 engines.
