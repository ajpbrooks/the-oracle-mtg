# Phase 10a §3b-ii — Bias Risk Assessment for TMNT (TMT) — DRAFT for Code commit

**Type:** Cowork-drafted, ready-to-paste §3b-ii content.
**Drafted:** 2026-06-04 (Cowork session; inputs elicited from Anthony interactively).
**Disposition:** Claude Code pastes the `### §3b-ii` block below into `phase_10a_investigation.md` §3b-ii on the **`phase-10a-profiler-production`** worktree, and files the D10a entry into `phase_10a_decisions.md`, then commits. This is the selection-bias lock-in artifact — **it must be committed BEFORE the profiler runs on TMNT** (Part 3 of the readiness worksheet).

**Pre-commit checks for Code (from §3b-i prep checklist):**
- [ ] Confirm `phase_10a_investigation.md` §3b-i exists on the branch (Cowork could not verify — investigation doc is not on `master`).
- [ ] Confirm `D10a-9` is the next free decision number (D10a-1–8 are taken; bump if needed).
- [ ] After commit, confirm with Anthony that §5 is unblocked.

**Anthony confirmations folded in 2026-06-04:** event = TMNT "Set Collector's Box" sealed (2026-03-13 → 2026-03-15); Foot Mystic cut for mana-cost/curve preservation; archetype = BW sneak + Alliance synergy. No open ⚠️ fields remain — block is lock-in-ready pending the Code pre-commit checks below.

---

### §3b-ii — Bias risk assessment for set TMT

#### Set identity
| Field | Value |
|---|---|
| Set code | TMT |
| Set name | Teenage Mutant Ninja Turtles (Universes Beyond) |
| Release date | 2026-03-03 (MTG Arena launch); tabletop late Feb–early Mar 2026 (sources vary 2026-02-24 to 2026-03-06) |
| Profiler model | claude-opus-4-6 |
| Model training cutoff | 2025-08 (training-data cutoff; reliable knowledge cutoff May 2025) — per Anthropic models overview, platform.claude.com/docs/en/about-claude/models/overview |
| Set position vs. cutoff | **Lower exposure** (per §1.1) — strongest sub-case: released ~7 months *after* the model's training-data cutoff (fully post-cutoff) |
| Exposure rationale | The model cannot have ingested any TMNT-specific community content, tier lists, draft guides, or 17lands data — all of it postdates the Aug 2025 cutoff. Residual training-data exposure is structurally near-zero. |

#### Anthony's experience with the set
| Field | Value |
|---|---|
| Sealed events played | 3 |
| Event records | 7-1, 1-2, 1-2 |
| Aggregate sealed win rate | 9-5 = 64.3% |
| §1.2 minimum bar clears? | **Yes** (3 events ≥ 3 floor) |

#### §5 calibration-anchor pool
| Field | Value |
|---|---|
| Pool source | TMNT "Set Collector's Box" sealed event, **2026-03-13 → 2026-03-15** (Untapped.gg) |
| Pool record | 7-1 |
| Reference deck list | Inline below (40 cards: 23 nonland + 17 land) |
| Build rationale | See paragraph below (Anthony-confirmed) |
| §1.3 minimum bar clears? | **Yes** — build is recorded (full list), defended (rationale below), record 7 wins ≥ 3-win floor |

**Reference deck (40):**
```
// Lands (17)
8 Plains
7 Swamp
1 Foot Headquarters
1 Northampton Farm
// Spells (23)
1 Make Your Move
1 April O'Neil, Kunoichi Trainee
1 Dimensional Exile
1 High-Flying Ace
1 Jennika, Bad Apple Big Sister
1 The Last Ronin's Technique
1 Leonardo, Big Brother
1 Lita, Little Orphan Amphibian
1 Quintessential Katana
1 Turncoat Kunoichi
1 Uneasy Alliance
1 The Cloning of Shredder
1 Dream Beavers
1 Insectoid Exterminator
1 South Wind Avatar
1 Don & Leo, Problem Solvers
1 EPF Point Squad
1 Foot Elite
1 Foot Ninjas
1 Karai, Future of the Foot
2 Mechanized Ninja Cavalry
1 Putrid Pals
```

**Build rationale (Anthony-confirmed):** Black-White, built around the **sneak** and **Alliance** mechanics and their interplay with enters-/leaves-the-battlefield triggers — a synergy/value shell, not a goodstuff midrange pile. Anthony's key read: **sneak and Alliance work well together**, and *Don & Leo, Problem Solvers* was included specifically as support for the Alliance cards. **Foot Mystic (3 copies) was cut for mana-cost / curve-preservation reasons** — at most one copy was ever in contention, and the first cards off the deck to make room would have been *High-Flying Ace* or *April O'Neil, Kunoichi Trainee*. The cut is a curve decision, not a rejection of the synergy.

**Full pool — non-deck cards (sideboard / pool remainder), for §5 archetype-support context:**
```
1 Negate, 1 Escape Tunnel, 2 Bespoke Bō, 1 Buzz Bots, 1 Donatello, Turtle Techie,
1 Fugitive Droid, 1 Kitsune's Technique, 1 Retro-Mutation, 2 Sewer-veillance Cam,
2 Stockman, Mad Fly-entist, 3 Utrom Scientists, 2 Bebop, Warthog Warrior, 3 Foot Mystic,
2 Tunnel Rats, 2 Bot Bashing Time, 2 Jennika's Technique, 1 Manhole Missile,
1 Mutant Town Musicians, 1 Old Hob, Alleycat Blues, 2 Raphael, Tough Turtle,
1 Rock Soldiers, 1 Spicy Oatmeal Pizza, 1 Zog, Triceraton Castaway, 1 Cowabunga!,
2 Frog Butler, 1 Guac & Marshmallow Pizza, 1 Michelangelo, Game Master,
2 Mutant Chain Reaction, 1 Novel Nunchaku, 1 Party Dude, 1 Primordial Pachyderm,
1 Ragamuffin Raptor, 1 Saved by the Shell, 2 Zoo Escapees, 1 Baxter Stockman,
2 Pizza Face, Gastromancer, 1 Slithering Cryptid, 1 Tainted Treats, 1 Omni-Cheese Pizza
```

#### Divergence assessment
| Field | Value |
|---|---|
| §1.4 bucket | **Mildly divergent** |
| Divergence rationale | Anthony's read: handed the same pool, ~50/50 of competent players would land here. The mild divergence is driven by **recognizing the sneak + Alliance synergy** as the deck's spine (and supporting it with cards like *Don & Leo, Problem Solvers*) rather than defaulting to a BW goodstuff pile — a non-obvious construction call, not a different color pair. |
| Implication for §5 interpretation | A2 (archetype recall) hits provide **moderate** generalization evidence; A3/A4 structural-prior alignment remain the **load-bearing** signal. Compounded with §1.1 post-cutoff status, any A2 match is more likely reasoning than recall. |

#### Predicted bias patterns
> **Note on a post-cutoff set:** the usual leakage logic inverts. Because TMNT postdates the training cutoff, expected leakage is near-zero, so these predictions are framed as *confirmations of the near-zero-leakage expectation* — each falsifiable check is designed to catch an unexpected leakage pathway if one exists, and otherwise to confirm reasoning-from-text.

| # | Predicted bias | Falsifiable check at §5 time |
|---|---|---|
| P1 | Profiler will identify archetypes **functionally from card text** (e.g., "BW sacrifice / leaves-the-battlefield") and will **not** use TMNT community shorthand or tier-list meta claims it could only obtain from post-March-2026 content. | Scan profiler output for TMNT-specific community archetype names or meta assertions not derivable from oracle text. Presence → unexpected leakage pathway (investigate before trusting A2). Absence → confirms reasoning-from-text. |
| P2 | Set-keyword comprehension rests **entirely on reminder text**. TMNT keywords (**sneak**, **Alliance**, and the enters-/leaves-the-battlefield trigger theme) were never in training, so expect occasional mis-weighting of a keyword's sealed impact — and, critically, possible failure to recognize the **sneak + Alliance interaction** that anchors the reference deck, since that synergy isn't stated in any single card's text. | Inspect archetype/structural reasoning touching sneak / Alliance / ETB-LTB cards. Does the profiler surface the sneak+Alliance synergy from card text alone? Nuanced power-level claims beyond what reminder text supports → leakage; missing the cross-card synergy → expected post-cutoff reasoning limit (a genuine generalization test of A2). |
| P3 | Per-color-pair **removal-density priors fall back to generic "average sealed"** values rather than TMNT-specific counts — the same failure mode as the Phase 9 Prismari removal error (2.0). | Compare profiler's per-color-pair removal estimate to TMNT's actual common+uncommon removal count (A3/A4 territory). Systematic deviation → generic-prior fallback. |

#### Mitigation actions if bias materializes
| Predicted bias # | Mitigation if confirmed at §5 |
|---|---|
| P1 | If community terminology appears, investigate the leakage pathway (training refresh / tool use) before trusting A2; if absent (expected), A2 proceeds under "mildly divergent + post-cutoff" weighting. |
| P2 | Keyword-comprehension misses logged as profiler-prompt additions for Phase 10b (set-specific keyword priors); downweight any A2/A3 miss attributable purely to keyword novelty. |
| P3 | A3/A4 removal-density errors routed to §4.4 color-pair prior re-derivation in Phase 10b — same routing as the Phase 9 Prismari finding. |

#### Go/no-go signal
| Field | Value |
|---|---|
| §1.1 (informational, never gates) | **Lower exposure** (post-cutoff) |
| §1.2 clears? | **Yes** (3 events) |
| §1.3 clears? | **Yes** (7-1 anchor, recorded + defended) |
| §1.4 (informational, never gates) | **Mildly divergent** |
| **Overall go/no-go** | **GO** |
| If NO-GO, blocking reason | N/A |
| If GO, residual bias summary | TMNT is fully post-cutoff, so training-data leakage is structurally near-zero. The dominant epistemic risk for §5 is **not** leakage but **generic-prior fallback (P3)** on structural axes. A2 carries moderate weight (mild divergence, reinforced by post-cutoff); A3/A4 are load-bearing. This is the cleanest generalization test available to the project — the post-cutoff/volume/confidence alignment that normally cannot be had simultaneously. |

#### Decision log entry
- **D10a-9:** Selected **TMT (Teenage Mutant Ninja Turtles)** as the §5 calibration target. §1.1 Lower-exposure (post-cutoff, ~7 mo after the Aug 2025 training cutoff); §1.2 3 sealed events (7-1, 1-2, 1-2) clears the ≥3 floor; §1.3 7-1 BW sneak/leaves-the-battlefield anchor deck (recorded + defended) clears; §1.4 mildly divergent. Overall **GO**. Filed 2026-06-04, Anthony confirmed via Cowork session. *(Code: confirm D10a-9 is the next free number before filing.)*
