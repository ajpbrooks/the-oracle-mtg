# Brief: Scope Sealed Optimizer to Set-Specific Engines

## Design Decision

The sealed optimizer should **only** use set-specific engines (those with a `set_tag`) for a given sealed/draft pool. Generic engines (those with `set_tag=None`) are excluded from sealed engine selection — both auto-detect and manual dropdown.

**Rationale:** Sealed is a constrained format. WotC designs ~10 color-pair archetypes per set, and the card pool is drawn from that set. The "best deck in your pool" is almost always a flavor of one of those designed archetypes. Generic engines (broad Aristocrats, Tokens, etc.) add noise — they match real mechanics but miss set-specific synergies that the set engines capture. Set-specific engines are always a tighter fit for a set-specific card pool.

Generic engines remain available for other features (synergy graph exploration, anchor card discovery, constructed analysis, future cross-set features).

## Current State

- `EngineTemplate` already has `set_tag: Optional[str]` — `None` for generic, `"SOS"` / `"TMNT"` for set-specific.
- `auto_detect_engine()` accepts `candidate_engines: list[str] | None` but defaults to `ALL_ENGINES`.
- `oracle_app.py` line 537: engine dropdown uses `list(ALL_ENGINES.keys())` with no filtering.
- No helper function exists to filter engines by set tag.

## Implementation

### 1. Add helper to `role_taxonomy.py`

```python
def engines_for_set(set_tag: str) -> dict[str, EngineTemplate]:
    """Return only engines matching the given set tag."""
    return {k: v for k, v in ALL_ENGINES.items() if v.set_tag == set_tag}

def available_set_tags() -> list[str]:
    """Return sorted list of distinct set tags (excluding None)."""
    return sorted({e.set_tag for e in ALL_ENGINES.values() if e.set_tag})
```

### 2. Add set selector to UI (`oracle_app.py`)

Add a set selector **above** the engine dropdown in the Sealed Optimizer tab. This determines which engines populate the dropdown.

```python
# Set selector
set_tags = available_set_tags()  # e.g. ["SOS", "TMNT"]
selected_set = st.selectbox(
    "**Set**",
    set_tags,
    index=len(set_tags) - 1,  # default to most recent set
    key="set_select",
    help="Select the set your sealed pool is from. Only archetypes designed for this set will be available.",
)

# Engine selector — scoped to selected set
set_engines = engines_for_set(selected_set)
AUTO_LABEL = "Auto-detect (recommended)"
engine_names = [AUTO_LABEL] + list(set_engines.keys())
selected_engine_name = st.selectbox(
    "**Deck Archetype**",
    engine_names,
    index=0,
    key="engine_select",
    help="Auto-detect scores your pool against every archetype in this set, runs the optimizer on the top fits, and picks the best deck.",
)
```

### 3. Scope `auto_detect_engine` calls

Everywhere `auto_detect_engine` is called for sealed, pass `candidate_engines=list(set_engines.keys())`. The function already supports this parameter — it just needs to be wired up.

Key call sites in `sealed_optimizer_lp.py`:
- The main optimization path (~line 1080-1098) where auto-detect picks candidates and runs LP on each
- Pass `candidate_engines` through to `auto_detect_engine(pool_df, candidate_engines=set_engine_names)`

### 4. Scope fallback/safety-net paths

Line 1099: `engine_name = list(ALL_ENGINES.keys())[0]` — change to fall back to first engine in the set-scoped dict, not ALL_ENGINES.

Line 1101-1103: Same pattern — `ALL_ENGINES.get(engine_name)` fallback should use the set-scoped dict.

Line 1867: `greedy_baseline_build` also references `ALL_ENGINES` — scope this to set engines when called from sealed context.

### 5. Low auto-detect scores: what to do

When no set engine scores well (all fitness scores below a threshold), the optimizer should still pick the best-scoring set engine but **surface a warning** in the UI:

```
"⚠️ No archetype strongly matches this pool. Showing best available fit.
Consider playing your strongest individual cards regardless of archetype."
```

Do NOT fall back to generic engines. A weak fit to the correct set archetype is still more useful than a strong fit to a generic engine that doesn't reflect the set's actual synergy patterns.

**Suggested threshold:** fitness_score < 0.25 for the top candidate triggers the warning. This value should be tunable — expose as a constant at the top of the file.

### 6. What NOT to change

- `role_taxonomy.py` engine definitions: no changes needed. `set_tag` already exists and is populated.
- `synergy_graph.py`: no changes. Graph loading uses engine name lookups which work regardless of scoping.
- `classify_card`: no changes. Classification is engine-agnostic.
- Generic engines: keep them in `ALL_ENGINES`. They're still used by synergy graph tabs, PPR scanner, and future features.
- `_load_merged_graph` / cross-engine synergy: this still works within the set-scoped engine list. If the top-3 auto-detect candidates are all SOS engines, the merged graph pulls from SOS graphs. This is correct behavior.

## Files to Modify

| File | Change |
|------|--------|
| `role_taxonomy.py` | Add `engines_for_set()` and `available_set_tags()` helpers |
| `oracle_app.py` | Add set selector, scope engine dropdown and auto-detect calls to selected set |
| `sealed_optimizer_lp.py` | Thread `set_tag` or scoped engine dict through optimization path; update fallbacks |

## Testing

1. Select SOS → engine dropdown should show only: Auto-detect, SOS Silverquill Repartee, SOS Prismari Opus, SOS Witherbloom Infusion, SOS Lorehold Flashback, SOS Quandrix Increment
2. Auto-detect on an SOS pool should only evaluate those 5 engines
3. A pool that poorly fits all SOS engines should still produce a build (best available) with a warning
4. Generic engines should still appear in non-sealed tabs (synergy graph, card database, etc.)
5. Greedy baseline build should use same set-scoped engine as the LP build
