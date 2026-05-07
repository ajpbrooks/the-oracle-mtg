# Engine Audit Brief

**Purpose:** Every new engine must pass `audit_engine.py` before it ships.
Three prior audits (Silverquill, Mutagen/Silverquill, TMNT Sneak/Disappear/
Alliance) caught the same class of bug repeatedly — matchers or markers
that use fundamental Magic templating as signal. The audit mechanically
checks for those patterns so we stop catching them in production sweeps.

## How to use

```bash
# Audit a single engine
python audit_engine.py "SOS Silverquill Repartee"

# Audit every registered engine
python audit_engine.py --all

# CI-friendly (exits non-zero if any engine has FAIL)
python audit_engine.py --all --exit-on-fail
```

An engine ships when `audit_engine.py --exit-on-fail` passes and its
`smoke_test_*.py` counterpart passes. WARN is acceptable if the author
has read the warning and confirmed the behavior is intentional — common
for set-specific engines with narrow keyword spaces (Silverquill's 0%
escalation is legitimately unavoidable).

## The 7 checks

Each one exists because a real bug fell through without it.

### 1. Tier pyramid
S/A/B counts should form a pyramid (S ≤ A ≤ B). An inverted pyramid or
empty band above C indicates bimodal scoring — either the S threshold
is too loose, or the A threshold is unreachable.

**Caught:** Enchantress had S=36, A=0, B=72 before calibration — multi-role
cards all landed at 5+ (S), single-role at 2.0-2.5 (B), nothing in A.

### 2. B+ breadth
Total S+A+B count vs. a ceiling (set-specific: <1000, broad: <3500).
More than this, and the engine is labeling instead of filtering.

**Caught:** TMNT Sneak was flagging 9,416 cards (26% of corpus) as
archetype synergy. Target is <800 for a set-specific engine.

### 3. Single-role B+
For each role, count cards that tier B+ on exactly that one role (no
others). Any single role solo-labeling hundreds of cards means its weight
is too close to the payoff weight — it's doing archetype identification
on its own when it should only contribute in combination.

**Caught:** TMNT Sneak had 4,401 cards tier B+ on `evasion_attacker`
alone (w=1.1). Every card with flying. Fix was dropping enabler weights
to 0.3 so single-role scores can't reach B threshold.

### 4. Escalation rate
Fraction of corpus that hits `should_escalate`. Set-specific target <1%
warn / <5% fail; broad target <3% warn / <10% fail. At ~$0.02/card LLM
cost, a 1% rate on a 35k corpus is ~$7 per engine per full hybrid run.

**Caught:** Silverquill's `target\s+creature` escalation marker flagged
3,739 cards (10.3%) — every removal spell, every pump, every aura.
Mutagen's `\bif.*would\b` flagged every replacement effect.

### 5. Marker reachability
For each escalation marker, count cards where (a) the marker matches,
AND (b) the regex score was 0. That's how many cards the marker could
actually save. Markers that are structurally shadowed by primary role
patterns (same regex, same or narrower) produce 0 and are dead code.

Fires WARN when ≥50% of markers are dead. A single redundant marker
isn't actionable, but widespread dead markers suggest the author copied
markers from their role matchers without checking whether they add
coverage.

**Caught:** Silverquill had every marker (repartee, prepared, inkling)
mirrored by a primary role matcher — so total escalations went to 0.
That's acceptable here (narrow keyword space) but should be a
conscious choice.

### 6. Universal-staple pollution
Sol Ring, Counterspell, Lightning Bolt, and 5 other universal staples
must classify as noise for set-specific engines. Broad engines can
legitimately tier a staple or two (Llanowar Elves → Landfall), but
mass-pollution indicates over-broad matchers.

**Caught:** Sol Ring tiered C in Prismari Opus because the mana-boost
matcher accepted `add {C}{C}` on any colorless mana producer. Fix
required colored mana specifically.

### 7. Known-carrier coverage
For set-specific engines, find cards in the set whose oracle text
contains the archetype keyword. All must tier B+ or the regex is
missing carriers — usually because `_strip_reminder_text` erased the
keyword context.

**Caught:** 7 TMNT Sneak carriers ("Donatello's Technique",
"Jennika's Technique", etc.) tiered noise because the Sneak-cost
matcher required `\{\d` and these cards had `Sneak {U}` (single
colored mana, no digit).

## Thresholds

```python
THRESHOLDS = {
    "set_specific": {
        "b_plus_max":       1000,
        "single_role_max":   500,
        "escalation_warn":  0.01,   # 1%
        "escalation_fail":  0.05,   # 5%
    },
    "broad": {
        "b_plus_max":       3500,
        "single_role_max":  2000,
        "escalation_warn":  0.03,
        "escalation_fail":  0.10,
    },
}
```

Set-specific engines are identified by `set_tag` being set on the
`EngineTemplate`. They get tighter thresholds because a set-specific
archetype by definition has a narrow card pool — thousands of hits
means the regex isn't archetype-aware, it's just detecting primitives.

## Registering a new set

When adding a set-specific engine for a new set, update
`audit_engine.py`:

1. Add the set's Scryfall code prefixes to `SET_CODE_MAP`:
   ```python
   SET_CODE_MAP = {
       "TMNT": ("tmt", "tmc", "ttmc"),
       "SOS":  ("sos", "soc", "tsos", "tsoc"),
       "NEW":  ("new", "new_commander_code"),
   }
   ```
2. If the engine's first role name doesn't strip to the archetype
   keyword (e.g., Lorehold's first role is `graveyard_leaves_payoff`
   but the keyword is `flashback`), add an override:
   ```python
   KEYWORD_OVERRIDES = {
       "SOS Lorehold Flashback": "flashback",
       ...
   }
   ```

## The recurring bug class

All three prior audits caught the same pattern. Keep it in mind when
writing new engines:

> **Supporting-role weights too close to payoff-role weights**
>
> If your payoff role is `w=1.4` and your enabler roles are `w=1.0+`,
> a single enabler match (at REPEATED ×1.5, conf 0.8) scores 1.2,
> which exceeds the B threshold (1.0). Any card with that primitive
> tiers B on its own. For set-specific engines where the payoff
> keyword has few analogs, enabler weights must drop below 0.5 so
> single-role max scores stay under 1.0.

The math:
- Single enabler, REPEATED, max conf: `w * 1.5 * 0.95`
- For this to stay under B=1.0, `w < 0.70`
- With multi-role bonus (1.25-1.35x), two enablers at `w=0.4` still
  exceed B. Drop enablers to `w=0.3` for clean behavior.

A new engine is ready to ship when:
- `audit_engine.py` reports PASS or WARN-with-justification
- `smoke_test_*.py` is at 100% for that engine's cases
- Sweep CSV tier distribution was inspected by a human
