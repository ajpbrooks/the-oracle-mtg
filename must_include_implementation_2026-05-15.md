# `must_include` Generation + Schema 1.2 — Implementation Brief

**Date:** 2026-05-15
**Phase:** Implementation, follows `calibration_framework_2026-05-15.md`
**Implementer:** Claude Code (Sonnet 4.6 with extended thinking — execution work, not design)
**Source data:** `stage2_anchor_pools.json` + `stage3_anchor_pools.json` (post-rebuild, on master at the current HEAD)
**Outputs:** updated `stage3_anchor_pools.json` (schema 1.2), `stage3_validate.py` (new pass criteria), `must_include_confirmations_2026-05-15.json`
**Recommended model:** Sonnet 4.6 with extended thinking — execution work driven by a detailed brief, not architectural decisions.
**Validation gate:** at the end of this phase, invoke the `oracle-validator` subagent with the §10 claim list before declaring done.

---

## 1. Purpose and Scope

The calibration framework brief (`calibration_framework_2026-05-15.md`) defined the new Stage 3 pass criteria: `must_include` satisfaction, quality_sum gate, structural metrics, Hamming as context only. This brief operationalizes that decision — what files change, what data gets generated, how the harness is updated.

### In scope

- Bump `stage3_anchor_pools.json` schema from 1.1 to 1.2.
- Generate per-pool `must_include` lists from each pool's `correct_deck`, filtered by Stage 1 `base_quality ≥ 7.0`, reviewed and confirmed by Anthony.
- Compute per-pool `expected_quality_sum` and `expected_structural` targets per framework brief §7.
- Update `stage3_validate.py` to enforce the new aggregate pass criteria (framework brief §5).
- Run the updated harness against the current Stage 3 LP and report results under the new framework.

### Out of scope (explicit)

- LP coefficient tuning. The framework's pass criteria reveal what's broken; tuning follows in a separate brief.
- Stage 1 `is_removal` extension for BG pseudo-removal. Separate brief.
- Stage 2 Silverquill over-firing fix. Separate brief.
- `hamming_distance()` `//2` math for unequal-length decks. Reported as context now, not gated; lower urgency.
- `must_exclude` population. Schema supports it (empty list per pool); first-use waits for specific LP failures that motivate it.

---

## 2. Inputs and Outputs

### Inputs read
- `stage2_anchor_pools.json` — for each pool's full card list (used during Stage 1 scoring of `correct_deck` cards).
- `stage3_anchor_pools.json` (current v1.1) — for each pool's `correct_deck` and `config_under_test`.
- `card_quality_scorer.py` — for Stage 1 quality scoring of individual cards.
- `stage2_archetype_selector.py` — for `tag_archetypes(card)` (used in archetype density computation) and role detection.

### Files written
- `stage3_anchor_pools.json` (schema 1.2) — rewritten with new fields.
- `stage3_validate.py` — updated pass criteria logic.
- `must_include_confirmations_2026-05-15.json` — new file capturing Anthony's per-pool review decisions.
- `phase6_5_implementation_report_2026-05-15.md` — Phase 6.5 evaluation report (similar to Phase 4/5 reports), containing the new harness run results.

### Files NOT modified
- `stage2_anchor_pools.json` — anchor pool data is unchanged.
- `stage3_lp.py` — LP code is unchanged in this phase.
- Stage 1/Stage 2 calibration coefficients.
- Any other Python module.

---

## 3. Schema 1.2 Changes

Bump `stage3_anchor_pools.json` top-level `_schema_version` to `"1.2"`. Rewrite the `_notes` field to reference this brief and the framework brief.

Per-anchor object schema (additions in **bold**):

```json
{
  "pool_id": "Pool_3",
  "anchor_type": "hybrid",                      // changed from "a"
  "config_under_test": {
    "colors": ["B", "G"],
    "archetype": "SOS Witherbloom Lifegain",
    "lean": "midrange"
  },
  "correct_deck": [ /* 22-23 card names, unchanged */ ],
  "must_include": [                              // NEW — see §4
    "Tragedy Feaster",
    "Witherbloom Charm",
    /* ... 8-14 cards per pool ... */
  ],
  "must_exclude": [],                            // NEW — empty list, populated in future
  "expected_quality_sum": 134.7,                 // NEW — see §5
  "expected_structural": {                       // NEW — see §5
    "max_bucket_ratio": 1.5,
    "min_removal_count": 4,
    "min_archetype_density": 0.65,
    "required_roles": ["threat", "removal", "card_advantage", "finisher"]
  },
  "notes": "...existing notes..."
}
```

`anchor_type` changes from `"a"` to `"hybrid"` for all 6 anchors. Type strings `"a"` and `"b"` remain legal for future anchors that need pure-similarity or pure-critique targeting, but the SOS 6 are uniformly `"hybrid"`.

The schema-removed field `anthony_actual_record` stays removed (was already removed in v1.1).

---

## 4. `must_include` Generation Rules

### 4.1 Auto-proposal rule

For each pool:

1. Read `correct_deck` (the actual non-land cards Anthony played).
2. For each card name in `correct_deck`, score it via Stage 1's `card_quality_scorer` against the card's full Scryfall record (found in `stage2_anchor_pools.json`'s `cards` array for that pool).
3. Filter to cards with `base_quality ≥ 7.0`.
4. **Pool_2 special case:** also include `Molten-Core Maestro` regardless of its quality score. The splash decision (R splash via Fields of Strife for Maestro) is part of the build identity and must be enforced.
5. The resulting list is the auto-proposed `must_include` for that pool.

Expected list size per pool: 8-14 cards. If a pool's list is < 6 cards, flag it before review — the 7.0 threshold may be too tight for that pool and Anthony may want to lower it for that specific case.

### 4.2 Anthony review (interactive, per-pool)

Walk the 6 pools one at a time, same pattern as Phase 3 archetype confirmations. For each pool:

```
Pool_3 (BG SOS Witherbloom Lifegain) — auto-proposed must_include (N cards):
  - Tragedy Feaster (base_quality: 8.4)
  - Witherbloom Charm (base_quality: 7.8)
  - Postmortem Professor (base_quality: 7.2)
  ...

Confirm? [Enter to accept all] / [type "remove <name>" to drop a card] /
  [type "add <name>" to include a card below the threshold] / [type "done" when finished]
```

Anthony can:
- Press Enter to accept the auto-proposed list as-is.
- Type `remove <card name>` to drop a card from must_include (he decides the LP should be free to skip it).
- Type `add <card name>` to add a card below the 7.0 threshold (he believes it's a clear obvious-include despite scoring lower).
- Type `done` to finalize this pool and move to the next.

Each pool's final confirmed list is written to `must_include_confirmations_2026-05-15.json` for reproducibility:

```json
{
  "Pool_3": {
    "auto_proposed": ["Tragedy Feaster", "Witherbloom Charm", ...],
    "confirmed": ["Tragedy Feaster", "Witherbloom Charm", "Pest Mascot"],
    "removed": ["Postmortem Professor"],
    "added": ["Pest Mascot"]
  },
  ...
}
```

The implementer reads this file on subsequent runs and skips the interactive review (same pattern as `archetype_confirmations_2026-05-08.json`).

### 4.3 Threshold-too-tight handling

If any pool's auto-proposed list is < 6 cards, before the review prompt for that pool, print a warning:

```
WARNING: Pool_X's must_include list has only K cards at threshold 7.0.
Consider lowering the threshold to 6.5 for this pool. Lowered list would be: [...]
Continue with the 7.0 list, or use the 6.5 list?
```

Anthony chooses. The 6.5 fallback is per-pool; the project-wide threshold stays 7.0.

---

## 5. `expected_quality_sum` and `expected_structural` Derivation

Both are computed deterministically per pool — no Anthony review needed.

### 5.1 `expected_quality_sum`

For each pool: sum the Stage 1 `base_quality` scores of every card in `correct_deck`. Cards in correct_deck are non-land, so no land filtering needed at this step.

Cache the value in the anchor JSON. Recompute if Stage 1 calibration changes (the value depends on Stage 1's coefficients).

### 5.2 `expected_structural`

For each pool, derive four targets from Anthony's `correct_deck`:

**max_bucket_ratio**: hardcoded to 1.5. Means: no CMC bucket can be more than 1.5× any of its neighbors (CMC-N's count vs. CMC-(N-1) and CMC-(N+1)). Catches the "11 CMC-2 cards with 4 CMC-3 cards" pathology from Phase 5.

**min_removal_count**: `max(3, anthony_removal_count - 1)` where `anthony_removal_count` is the number of cards in `correct_deck` flagged by Stage 1's `is_removal`. Floor of 3 is the absolute minimum sealed removal count.

**min_archetype_density**: `max(0.6, anthony_archetype_density - 0.1)` where `anthony_archetype_density` is the fraction of cards in `correct_deck` that Stage 2's `tag_archetypes` flags as relevant to the pool's `expected_archetype`. Floor of 0.6 is the absolute minimum.

**required_roles**: the set of roles satisfied by `correct_deck`. Roles come from `role_taxonomy.py` (or equivalent role detection). Typical roles for non-degenerate decks: `threat`, `removal`, `card_advantage`, `finisher`. Compute the union actually present in Anthony's deck and store that as the per-pool requirement.

### 5.3 Stage 1's `is_removal` caveat for Pool_3

Phase 5 found that Stage 1's `is_removal` misses BG pseudo-removal. This means Pool_3's `anthony_removal_count` will be artificially low (Anthony's deck has pseudo-removal that doesn't get flagged). Two implications:

1. Pool_3's `min_removal_count` will be `max(3, ~2)` = 3, even though the "true" removal count in Anthony's deck is higher.
2. The LP's removal_count metric will compare against the same flawed `is_removal` rule, so the comparison is consistent (both sides under-count BG pseudo-removal).

The inconsistency between `is_removal`-counted and "true" removal is documented; the structural gate is internally consistent. Real fix is the Stage 1 `is_removal` extension brief.

---

## 6. Validation Harness Updates (`stage3_validate.py`)

### 6.1 New aggregate pass criteria (per framework brief §5)

Replace the existing Hamming-≤-3 pass logic with four checks, in priority order:

1. **`must_include` 100% satisfaction (per pool):** every card in `must_include` appears in the LP output. Aggregate: all 6 pools satisfy. Hard gate.
2. **`lp_quality_sum ≥ expected_quality_sum` (per pool):** LP output's quality sum is at least Anthony's. Aggregate: all 6 pools satisfy. Hard gate.
3. **Structural fail count ≤ 2 across 24 checks (aggregate):** 6 pools × 4 structural metrics = 24 checks. Up to 2 fails tolerated; ≥ 3 fails the gate.
4. **No pool with Hamming > 12 (per pool):** raw Hamming distance reported, but only > 12 fails the gate. The `//2` math issue for Pool_2's 22 vs. 23 length is mitigated by reporting raw distance.

### 6.2 Output format

Per pool, the harness reports:

```
Pool_X (<archetype>):
  LP status: optimal (solve time: 0.04s)
  Deck size: 23
  must_include satisfaction: K/N (PASS/FAIL)
    Missing: [list of cards if FAIL]
  quality_sum: 142.3 vs. expected 134.7 — PASS (delta +7.6)
  Structural:
    Curve max_bucket_ratio: 1.3 / 1.5 — PASS
    Removal count: 5 / min 4 — PASS
    Archetype density: 0.72 / min 0.65 — PASS
    Required roles satisfied: {threat, removal, card_advantage, finisher} ⊇ {threat, removal, card_advantage, finisher} — PASS
  Raw Hamming distance vs. correct_deck: 9 (context only, not gated)
```

Aggregate summary:

```
=== Aggregate Pass Criteria ===
  must_include all-pool satisfaction: 6/6 (PASS) [or X/6 (FAIL)]
  quality_sum all-pool: 6/6 (PASS)
  Structural aggregate fail count: 1 of 24 checks failed (PASS, ≤ 2)
  Hamming > 12 violations: 0 (PASS)

OVERALL: PASS / FAIL (with the specific failures listed)
```

### 6.3 Backward compatibility

The old `--smoke-only` and `--pool <id>` flags continue to work. Add a new flag `--legacy-hamming` that runs the old Hamming-≤-3 gate for historical comparison (reports the 0/6 baseline). Default behavior is the new framework.

---

## 7. Implementation Outline

```
1. Setup
   - Confirm working from master at current HEAD.
   - Verify stage2_anchor_pools.json and stage3_anchor_pools.json are post-rebuild
     (6 pools, 6 anchors, archetype names use "Witherbloom Lifegain" not "Infusion").

2. Back up the current stage3_anchor_pools.json to backups/2026-05-15_pre_must_include/.

3. Stage 1 quality scoring of correct_deck cards
   - For each pool's correct_deck, score each card via card_quality_scorer.
   - Cache results to avoid redundant LLM calls.
   - Report any unexpected scoring errors (cards that fail to score).

4. Auto-propose must_include lists per §4.1.
   - Output: dict of {pool_id: [(card_name, base_quality), ...]} for review.

5. Interactive Anthony review per §4.2.
   - Walk pools one at a time.
   - Capture confirmations to must_include_confirmations_2026-05-15.json.
   - Surface threshold-too-tight warnings per §4.3 as encountered.

6. Compute expected_quality_sum and expected_structural per §5.
   - Use the confirmed correct_deck (unchanged) for quality sum.
   - Use the structural derivation rules for the per-pool targets.

7. Write the updated stage3_anchor_pools.json (schema 1.2)
   - Atomic write: .tmp file then rename.
   - Round-trip JSON parse check before declaring success.

8. Update stage3_validate.py per §6.
   - Add new pass criteria logic.
   - Keep --smoke-only and --pool flags intact.
   - Add --legacy-hamming flag for the old comparison.

9. Run stage3_validate.py against the updated anchors with the current LP.
   - Capture full output.
   - Write phase6_5_implementation_report_2026-05-15.md with the results.

10. Invoke oracle-validator subagent on §10 claims.

11. Commit and push (Claude Code on Windows side, not Cowork).
```

---

## 8. Anthony Review Interaction Model

Same pattern as Phase 3 archetype confirmations:

- Walk pools sequentially (Pool_1 → Pool_2 → ... → Pool_6).
- For each pool, print the auto-proposed list with quality scores.
- Wait for input. Accept Enter (accept all), `remove <name>`, `add <name>`, `done`.
- Don't move to the next pool until current pool is confirmed.
- Write confirmations to the JSON file after EACH pool's confirmation (so a mid-session interruption doesn't lose progress).

If the implementer needs to add cards by name, the matching should reuse the same normalization rules from the Phase 3 rebuild (apostrophe canonicalization, front-face DFC fallback) so Anthony can type loose names like "Maestro" and have it resolve.

If a card name doesn't resolve to anything in the pool's `cards` array, print:

```
"<name>" not found in Pool_X's pool. Did you mean: [closest 3 fuzzy matches]?
```

And re-prompt.

---

## 9. Edge Cases and Risks

**Risk 1: Pool_2's Maestro auto-inclusion conflicts with the threshold rule.** Maestro might score below 7.0 (he's a mid-tier card whose value is "splash payoff," not raw quality). The §4.1 special case handles this — include regardless of score. Verify in implementation that Maestro is in Pool_2's correct_deck (it is, per Phase 3 data) and the auto-include logic fires.

**Risk 2: Stage 1 quality scoring drift between sessions.** If Stage 1's LLM cache is invalidated or the calibration changes between when `expected_quality_sum` is computed and when the LP runs, the comparison becomes inconsistent. Mitigation: write the cache version into the anchor JSON's `_notes`; the harness can warn if Stage 1's current version doesn't match.

**Risk 3: must_include list too thin for some pools.** Threshold-too-tight handling in §4.3. Per-pool 6.5 fallback. If multiple pools fall back to 6.5, the project-wide threshold may need revisiting in a future cycle.

**Risk 4: required_roles derivation depends on `role_taxonomy.py`.** If the role detection is incomplete (e.g., doesn't recognize a particular SOS card's role), `anthony_required_roles` may under-count. The LP will inherit the same gap. Document any pool where role detection looks incomplete; do not abort.

**Risk 5: harness `--legacy-hamming` mode produces a confusing baseline.** The 0/6 baseline under the retired gate is useful for context but shouldn't be presented as "the LP failed 6/6" — that framing is retired. The flag is for historical reproduction, with a header on its output noting the retirement.

---

## 10. Validation Gate — `oracle-validator` Claims

Before declaring this phase done, the implementer MUST invoke the `oracle-validator` subagent with these 7 claims, verbatim and separately (not bundled):

1. `stage3_anchor_pools.json` parses as valid JSON and `_schema_version` equals `"1.2"`.
2. All 6 anchors in `stage3_anchor_pools.json` have `anchor_type` equal to `"hybrid"`.
3. All 6 anchors have a non-empty `must_include` list (≥ 6 cards each, or a documented threshold-too-tight override).
4. Pool_2's `must_include` contains `Molten-Core Maestro` (per §4.1 special case).
5. All 6 anchors have a numeric `expected_quality_sum` and an `expected_structural` dict with all four sub-fields populated.
6. `must_include_confirmations_2026-05-15.json` exists with all 6 pool entries.
7. `stage3_validate.py` runs to completion with the new pass criteria and produces a report file at `phase6_5_implementation_report_2026-05-15.md`. Report whether the new criteria PASS, FAIL, or are MIXED (and which specific sub-gates failed if not full PASS).

Any FAIL, DID_NOT_RUN, or INCONCLUSIVE verdict on any claim blocks declaration of done.

---

## 11. Definition of Done

- `stage3_anchor_pools.json` updated to schema 1.2 with all new fields populated per §3 and §4.
- `stage3_validate.py` updated with new pass criteria per §6.
- `must_include_confirmations_2026-05-15.json` committed with all 6 confirmations.
- `phase6_5_implementation_report_2026-05-15.md` committed with the results of running the new harness against the current LP.
- Backup of pre-update `stage3_anchor_pools.json` in `backups/2026-05-15_pre_must_include/`.
- All 7 validator claims return PASS.
- Commit and push to master (Claude Code, not Cowork) with descriptive commit message.

After Done: the new harness output reveals which axes the LP fails (must_include? quality? structural? Hamming context?). That output becomes the input for the LP coefficient calibration brief that follows.
