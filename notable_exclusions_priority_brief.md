# Notable Exclusions — Priority Rewrite Brief

## Problem

The current `classify_exclusions` function (sealed_optimizer_lp.py, lines 724-796) sorts notable exclusions by raw score descending. This means a high-scoring off-color card appears above a medium-scoring on-color, on-archetype card that the user is far more likely to question.

In practice: a user picks Prismari Opus (U/R), opens Prismari-seeded packs, and sees blue-red cards with engine role hits sitting in the sideboard with no prominent explanation. Instead, the top of the notable exclusions list shows off-color bombs they were never going to play. The exclusions that would build trust in the optimizer ("we cut this on-archetype card because X") are buried below exclusions the user already understands ("off-color card is off-color").

## Current behavior

**Notability filter** (line 764): card is notable if `rarity_notable` (uncommon/rare/mythic) OR `score_notable` (score >= 0.30) OR (`shares_color` and score > 0).

**Reason assignment** (lines 768-779): priority order is off-color → curve-capped → zero-score → displaced.

**Sort** (line 795): `sort_values(["score", "name"], ascending=[False, True])` — highest score first regardless of relevance.

## Proposed changes

### 1. Add engine context to `classify_exclusions`

The function currently has no knowledge of the detected engine or the card's role assignments. Add two parameters:

```python
def classify_exclusions(
    card_info: pd.DataFrame,
    selected_names: set[str],
    main_colors: list[str],
    cmc_bucket_fill: dict[int, int],
    cmc_bucket_cap: dict[int, int],
    high_cmc_used: int,
    high_cmc_cap: int,
    engine: EngineTemplate | None = None,        # NEW
    selected_roles: dict[str, int] | None = None, # NEW: role_name → count in deck
) -> pd.DataFrame:
```

`engine` gives access to `engine.roles` (the role names this archetype cares about).
`selected_roles` is a dict of how many cards in the final deck fill each engine role — used to generate "deck already has N cards in this role" explanations.

### 2. Compute `selected_roles` at the call site

At line ~1534 in `optimize_sealed_pool`, before calling `classify_exclusions`, compute:

```python
# Count role coverage in the final deck
selected_roles: dict[str, int] = {}
if engine and "roles_hit" in card_info.columns:
    engine_role_names = {r.name for r in engine.roles}
    for r in selected_rows:
        for role in str(r.get("roles_hit", "") or "").split(","):
            role = role.strip()
            if role and role in engine_role_names:
                selected_roles[role] = selected_roles.get(role, 0) + int(r.get("qty", 1))
```

Pass `engine=engine` and `selected_roles=selected_roles` to `classify_exclusions`.

### 3. Add priority tiers to each exclusion

Replace the single-axis sort with a priority tier system. Add a `priority` column:

```python
# Priority tiers (lower number = shown first):
# 1 = on-color + has engine roles (the "why not this?" cards)
# 2 = on-color + rare/mythic without engine roles (bombs user expects to see)
# 3 = off-color + rare/mythic (splashable bombs — user may consider)
# 4 = everything else notable

card_has_engine_roles = False
matched_roles = set()
if engine and "roles_hit" in card.index:
    roles_str = str(card.get("roles_hit", "") or "")
    card_roles = {r.strip() for r in roles_str.split(",") if r.strip()}
    engine_role_names = {r.name for r in engine.roles}
    matched_roles = card_roles & engine_role_names
    card_has_engine_roles = bool(matched_roles)

if is_on_color and card_has_engine_roles:
    priority = 1
elif is_on_color and rarity in ("rare", "mythic"):
    priority = 2
elif not is_on_color and rarity in ("rare", "mythic"):
    priority = 3
else:
    priority = 4
```

### 4. Enrich reason text for priority-1 cards

Priority-1 cards (on-color, on-archetype, excluded) need the best explanations because they're the ones that undermine user trust. Enhance the reason for these cards:

```python
if priority == 1 and matched_roles and selected_roles:
    # Show which roles this card fills and how saturated those roles are in the deck
    role_info_parts = []
    for role in sorted(matched_roles):
        deck_count = selected_roles.get(role, 0)
        role_info_parts.append(f"{role}({deck_count} in deck)")
    roles_summary = ", ".join(role_info_parts)

    if not is_on_color:
        reason = f"Off-color — needs {'/'.join(off_colors)}, deck is {deck_colors}"
    elif cmc >= 5 and high_cmc_used >= high_cmc_cap:
        reason = f"Curve-capped at CMC {cmc} ({high_cmc_used}/{high_cmc_cap}) — roles: {roles_summary}"
    elif score == 0:
        reason = f"No engine signal despite role match ({roles_summary})"
    else:
        reason = f"Displaced — roles already covered: {roles_summary}"
```

This gives the user concrete information: "this card fills `spell_copy` but you already have 3 spell_copy cards in the deck, so adding a 4th has diminishing returns."

### 5. Update sort order

Replace the current sort (line 795):

```python
# CURRENT:
df = df.sort_values(["score", "name"], ascending=[False, True])

# NEW:
df = df.sort_values(["priority", "score", "name"], ascending=[True, False, True])
```

Priority-1 cards (on-color, on-archetype) appear first, sorted by score within tier. Off-color bombs appear later. Commons with no engine signal appear last.

### 6. Add `roles_hit` and `priority` to output columns

Update the `rows.append()` dict:

```python
rows.append({
    "name": name,
    "score": round(score, 2),
    "cmc": cmc,
    "rarity": rarity or "common",
    "color_identity": ci_str or "C",
    "roles_hit": ",".join(sorted(matched_roles)) if matched_roles else "",
    "priority": priority,
    "reason": reason,
})
```

### 7. Update UI display (oracle_app.py, ~line 1738)

In the expander, show priority-1 count in the label for immediate user orientation:

```python
on_archetype_excluded = int((excl["priority"] == 1).sum()) if "priority" in excl.columns else 0
label = f"Notable exclusions ({len(excl)})"
if on_archetype_excluded:
    label += f" — {on_archetype_excluded} on-archetype"
elif off_color_count:
    label += f" — {off_color_count} off-color"
```

Optionally, add a visual separator or subheading between priority tiers in the table so the user can see the grouping. At minimum, if `priority` column exists, don't display it raw — either drop it before rendering or map to a label ("On-archetype", "Bomb", "Splash candidate", "Other").

## Call site updates

Both call sites need the new parameters:

**Line ~1534** (main `optimize_sealed_pool`):
```python
notable_exclusions = classify_exclusions(
    card_info=card_info,
    selected_names=selected_names,
    main_colors=main_colors,
    cmc_bucket_fill={},
    cmc_bucket_cap={},
    high_cmc_used=high_cmc_used,
    high_cmc_cap=8,
    engine=engine,                    # NEW
    selected_roles=selected_roles,    # NEW (computed above)
)
```

**Line ~1758** (`greedy_baseline_build`): Pass `engine=engine` and compute `selected_roles` similarly. If the greedy builder doesn't have engine context, pass `engine=None` and the function falls back to current behavior (no priority-1 tier, no role-based reasons).

## What this does NOT change

- The notability filter itself (which cards are considered notable) — same criteria
- The LP objective, constraints, or any optimization logic
- The `SealedResult` dataclass
- Any other UI tab

## Testing

After implementation, verify on the SOS Prismari Opus pool Anthony currently has open:
1. On-color U/R cards with Prismari roles should appear at the top of the exclusions list
2. Each should have a reason referencing specific roles and deck coverage counts
3. Off-color bombs should appear below the on-archetype cards
4. The expander label should show "N on-archetype" count
