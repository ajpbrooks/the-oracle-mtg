# Land Selection Fix — Off-Color Dual Lands Brief

## Problem

`select_lands` (sealed_optimizer_lp.py, lines 535-590) includes any nonbasic land that produces at least one of the deck's main colors. A G/U dual land in a U/R deck passes the filter because it produces U. But functionally it's a worse Island — the green pip is dead text, and many duals have ETB-tapped conditions that make them strictly inferior to a basic when only one color is relevant.

The only case where a partially-off-color dual is worth playing is when it brings utility beyond mana fixing: surveil, scry, cycling, channel, or similar effects that are valuable even when one color is dead.

## Current logic (lines 555-571)

```python
for _, land in pool_nonbasics.iterrows():
    if len(selected_lands) >= num_lands - 6:
        break
    # ... type_line and oracle_text checks ...
    produces_main = False
    for lt, color in {"forest": "G", ...}.items():
        if lt in tl and color in main_colors:
            produces_main = True
    # ... mana symbol checks ...
    if produces_main:
        selected_lands.append(land["name"])
```

The filter is binary: produces any main color → include. No evaluation of how many colors match, whether the land has utility, or whether a basic would be better.

## Proposed fix

Replace the binary `produces_main` check with a scoring system that evaluates each nonbasic land on three axes:

### 1. Color coverage score

How many of the land's colors are in the deck's main colors?

```python
# Determine which colors this land produces
land_colors = set()
for lt, color in {"forest": "G", "island": "U", "mountain": "R", "plains": "W", "swamp": "B"}.items():
    if lt in tl:
        land_colors.add(color)
for color in ["W", "U", "B", "R", "G"]:
    if "{" + color + "}" in oracle.upper():
        land_colors.add(color)
if "any color" in oracle:
    land_colors = set(main_colors)  # treat as perfect fixing

# Score: what fraction of the land's colors are useful?
main_set = set(main_colors)
relevant_colors = land_colors & main_set
if not relevant_colors:
    continue  # produces no main colors, skip entirely

color_coverage = len(relevant_colors) / max(len(land_colors), 1)
# 1.0 = all colors relevant (U/R dual in U/R deck)
# 0.5 = half relevant (G/U dual in U/R deck — one dead color)
# For "any color" lands: always 1.0
```

### 2. Utility score

Does the land do something beyond producing mana? Check oracle text for value keywords:

```python
UTILITY_KEYWORDS = [
    "surveil", "scry", "draw a card", "cycling", "channel",
    "when .* enters", "sacrifice .*:",  # ETB/sacrifice effects
    "{t}.*target",                       # activated abilities targeting things
    "create .* token",                   # token production
    "each opponent loses",               # drain effects
    "whenever",                          # triggered abilities
]

has_utility = any(re.search(kw, oracle, re.IGNORECASE) for kw in UTILITY_KEYWORDS)
utility_score = 1.0 if has_utility else 0.0
```

### 3. ETB penalty

Lands that enter tapped are a real tempo cost. Especially bad for a partially-off-color land where the fixing isn't even needed:

```python
enters_tapped = bool(re.search(r"enters.*tapped", oracle, re.IGNORECASE))
# Conditional untapped (e.g., "if you control two lands") is slightly better
conditional_untapped = bool(re.search(r"unless|if you control", oracle, re.IGNORECASE))

if enters_tapped and not conditional_untapped:
    etb_penalty = 0.3  # always tapped = significant penalty
elif enters_tapped and conditional_untapped:
    etb_penalty = 0.15  # sometimes tapped = moderate penalty
else:
    etb_penalty = 0.0  # untapped = no penalty
```

### 4. Combined inclusion decision

```python
# Include the land if:
# (a) All produced colors are relevant (full dual in our colors), OR
# (b) Partial color match BUT has utility that justifies the slot, OR
# (c) It's a "any color" fixer

# Reject if: partial color match + no utility + ETB cost
# (This is the G/U conditional-untapped dual in a U/R deck case)

include = False
if color_coverage >= 1.0:
    # Perfect color match — always include (U/R dual in U/R deck)
    include = True
elif color_coverage >= 0.5 and has_utility:
    # Partial match but has upside beyond mana (surveil land, etc.)
    include = True
elif color_coverage >= 0.5 and not enters_tapped and len(relevant_colors) >= 2:
    # Partial match, untapped, produces 2+ main colors (triome in 2-color deck)
    include = True
# else: partial match, no utility, possibly ETB — skip, a basic is better

if include:
    selected_lands.append(land["name"])
```

### 5. Sort nonbasics by quality before selecting

Currently, lands are iterated in whatever order `pool_nonbasics` has them. Better to sort by quality so the best fixing/utility lands get picked first:

```python
# Score each candidate nonbasic
scored_lands = []
for _, land in pool_nonbasics.iterrows():
    # ... compute color_coverage, utility_score, etb_penalty ...
    if not relevant_colors:
        continue
    land_score = color_coverage + utility_score - etb_penalty
    # Bonus for producing 2+ main colors (actual fixing, not just one color)
    if len(relevant_colors) >= 2:
        land_score += 0.5
    scored_lands.append((land_score, land))

# Sort best-first, take up to (num_lands - 6) nonbasics
scored_lands.sort(key=lambda x: -x[0])
for score, land in scored_lands:
    if len(selected_lands) >= num_lands - 6:
        break
    # ... apply inclusion logic above ...
```

## Edge cases to handle

**Triomes / 3-color lands:** A Ketria Triome (G/U/R) in a U/R deck has `color_coverage = 0.67` (2 of 3 relevant). This should be included — it's real fixing for both main colors even though the green pip is dead. The `len(relevant_colors) >= 2` check in the inclusion logic handles this.

**Fetch lands / "search for" lands:** Cards that search for land types rather than producing mana directly. These often don't have mana symbols in oracle text. Current logic may miss them. Consider checking for `"search your library for .*(land|forest|island|mountain|plains|swamp)"` patterns.

**"Any color" lands with downside:** Cards like "tap, pay 1 life: add one mana of any color" — these are always good fixing and should always be included. The `"any color" in oracle` check handles this.

**Artifact lands:** Lands with "Artifact" in type_line (e.g., Darksteel Citadel). These may be relevant if the deck has artifact synergy. Current logic doesn't check for this — acceptable to defer.

## What this does NOT change

- The pip-proportional basic land allocation (lines 573-590) — unchanged
- The LP objective or any optimization logic — lands are selected post-LP
- The `num_lands - 6` cap on nonbasics — unchanged
- Land count (17 total) — unchanged

## Testing

Verify against Anthony's current SOS Prismari pool:
1. The G/U conditional-untapped dual should NOT be in the final land selection
2. A basic Island should appear in its place
3. Any U/R duals should still be selected
4. Any utility lands (surveil, scry) should still be selected even if partially off-color
