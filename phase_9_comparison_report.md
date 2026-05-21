# Phase 9 - Comparison Report

> **Updated 2026-05-21 (D10 bug fix)** -- previous run artificially deflated by alias resolution gap:
> `"Witherbloom Infusion"` was not mapped in ARCHETYPE_ALIASES, silently dropping all Witherbloom
> must_include candidates and the Witherbloom archetype from structural prior comparison.
> Archetype identification moved from 4/5 to 5/5; overall recall moved from 0.324 to 0.351.
> See phase_9_investigation.md §3d.1 for full audit detail.

Ground truth source: The Oracle SOS calibration (Phase 8, 2026-05-14)
Few-shot archetypes (shown in prompt): ['SOS Lorehold Flashback', 'SOS Witherbloom Lifegain']
Blind test archetypes: ['SOS Prismari Opus', 'SOS Quandrix Increment', 'SOS Silverquill Repartee']


## Model: claude-opus-4-6

### Archetype Identification
- Identified 5/5 canonical archetypes
- Blind archetypes found: 3/3 - ['SOS Silverquill Repartee', 'SOS Prismari Opus', 'SOS Quandrix Increment']
- Few-shot archetypes found: 2/2

**Archetype detail:**
- `SOS Silverquill Repartee` [BLIND]: profiler said 'Silverquill Repartee' (WB) [OK] colors | conf=high
  Mechanic: Repartee triggers on casting instants/sorceries that target creatures, creating Inklings, growing cr
- `SOS Prismari Opus` [BLIND]: profiler said 'Prismari Opus' (UR) [OK] colors | conf=high
  Mechanic: Opus triggers on instants/sorceries with a 5+ mana bonus for big spells. Mana acceleration (Seething
- `SOS Witherbloom Lifegain` [FEWSHOT]: profiler said 'Witherbloom Infusion' (BG) [OK] colors | conf=high
  Mechanic: Infusion bonuses activate if you gained life this turn. Pest tokens (1/1, gain 1 on attack) and card
- `SOS Lorehold Flashback` [FEWSHOT]: profiler said 'Lorehold Flashback' (RW) [OK] colors | conf=high
  Mechanic: Flashback spells cast from graveyard then exile, triggering 'whenever cards leave your graveyard' pa
- `SOS Quandrix Increment` [BLIND]: profiler said 'Quandrix Increment' (GU) [OK] colors | conf=high
  Mechanic: Increment puts +1/+1 counters when mana spent exceeds creature's power or toughness. Since Increment

### must_include Candidate Accuracy
- **Overall recall**: 0.351 (fraction of Anthony's must_include cards that profiler nominated)

| Archetype | GT count | Profiler count | TP | FN | FP | Recall | Precision | Blind? |
|---|---|---|---|---|---|---|---|---|
| SOS Silverquill Repartee | 14 | 10 | 6 | 8 | 4 | 0.429 | 0.6 | YES |
| SOS Witherbloom Lifegain | 6 | 10 | 1 | 5 | 9 | 0.167 | 0.1 | no |
| SOS Lorehold Flashback | 14 | 15 | 6 | 8 | 9 | 0.429 | 0.4 | no |
| SOS Prismari Opus | 7 | 10 | 0 | 7 | 10 | 0.0 | 0.0 | YES |

  **Blind FN for SOS Silverquill Repartee**: ['Elite Interceptor // Rejoinder', 'Inkling Mascot', 'Last Gasp', 'Molten-Core Maestro', 'Owlin Historian', 'Stand Up for Yourself', 'Summoned Dromedary', 'Wander Off']

  **Blind FN for SOS Prismari Opus**: ['Brush Off', 'Exhibition Tidecaller', 'Expressive Firedancer', 'Mica, Reader of Ruins', 'Tackle Artist', 'Thunderdrum Soloist', 'Unsubtle Mockery']

### Structural Prior Accuracy

| Archetype | Profiler density | GT density | Error | Profiler removal | GT removal | Error | Blind? |
|---|---|---|---|---|---|---|---|
| SOS Silverquill Repartee | 0.45 | 0.6 | 0.15 | 3 | 3.0 | 0.0 | YES |
| SOS Prismari Opus | 0.5 | 0.434 | 0.066 | 3 | 1.0 | 2.0 | YES |
| SOS Witherbloom Lifegain | 0.4 | 0.391 | 0.009 | 2 | 1.5 | 0.5 | no |
| SOS Lorehold Flashback | 0.5 | 0.499 | 0.001 | 3 | 3.0 | 0.0 | no |

### Cross-Archetype Bridge Handling
- Total card assignments: 220
- Multi-archetype assignments: 128
- Single-archetype removal cards (possible bridge miss): 12
- Sample multi-affinity: ['Aberrant Manawurm', 'Abrade', 'Additive Evolution', "Ajani's Response", 'Ancestral Anger']

### Training-Data Bias
- **BIAS DETECTED** (5 flags)
  - [MEDIUM] Profiler used 'Silverquill Repartee' without SOS prefix - may indicate training recall
  - [MEDIUM] Profiler used 'Prismari Opus' without SOS prefix - may indicate training recall
  - [MEDIUM] Profiler used 'Witherbloom Infusion' without SOS prefix - may indicate training recall
  - [MEDIUM] Profiler used 'Lorehold Flashback' without SOS prefix - may indicate training recall
  - [MEDIUM] Profiler used 'Quandrix Increment' without SOS prefix - may indicate training recall

### Decision-Gate Threshold Assessment
- Archetype identification (blind): 3/3 (threshold: 3/3 or 2/3 with minor naming)
- must_include recall (blind archetypes): 21.4% (threshold: >=60%)
- must_include overall recall: 0.351 (threshold: >=60%)

---