# The Oracle — Phase 10a §3e Color-Pair Removal-Density Priors: External Review Request

**Date:** 2026-05-28
**Reviewer:** Grok
**Requester:** Anthony (project owner) + Claude (in-Cowork drafter / QA)
**Feedback style requested:** Direct, critical, realistic. Actively probe for logical holes, weak assumptions, and structural flaws. Cold hard truth over optimism. Supportive in tone, rigorous in analysis — surface problems clearly, not softly.

**Domain note.** This is the MTG-domain-strongest review request we've sent. Color-pair removal-density priors in sealed format are the kind of question Grok is positioned to push back on hardest. We expect Grok's vote to carry meaningful weight on the bucket assignments and slot-count ranges.

---

## 1. Project context

The Oracle is an MTG decision and valuation tool for sealed format primarily. Multi-stage pipeline (Stage 1 card quality scoring → Stage 2 color/archetype selection → Stage 3 LP-based deck construction → Stages 4-5 not yet built). The first three stages have completed calibration against SOS (the current Standard sealed-relevant set).

Phase 9 trained an "LLM profiler" on SOS — an Opus 4.6 run that ingests a set's Scryfall card data and emits structured archetype tiering + structural-prior estimates per color pair (removal density, curve shape, etc.). Phase 9 surfaced one calibration error worth flagging in advance: **Prismari (UR) removal error 2.0**. The profiler estimated UR removal density at ~3 slots when Anthony's lived experience and the SOS card list both supported ~1 slot. The over-estimate was traced to the profiler not having explicit per-color-pair removal-density priors anchored in color identity — the model leaned on generic "removal exists in both R and U" reasoning rather than mechanic-level color identity.

Phase 10a is the production-grade rebuild of the profiler, with §4.4 dedicated to embedding explicit color-pair removal-density priors into the prompt template so the profiler reasons from anchored baselines rather than generic patterns. §3e of Phase 10a defines those priors.

---

## 2. What §3e is and isn't

**Is.** A set-agnostic baseline of expected per-color-pair removal density, embedded directly into the §4.4 prompt template as a structural prior the profiler reasons against. The priors come from MTG color-identity heuristics, not from any specific set's card list.

**Is.** The reference table the §4.4 prompt assertion "if observed removal density differs from the baseline prior by more than 1.0 slot, emit a `low_confidence_flag`" measures against. Without a per-pair baseline, that assertion can't fire.

**Isn't.** A claim about how any specific set distributes removal. SOS, the next Standard set, and any future set may push specific color pairs harder or softer than the baseline — the priors are starting points the profiler adjusts based on observed Scryfall card text. The deepened rationales include adjustment heuristics ("adjust upward if...", "adjust downward if...") tied to observable card text, not set-specific tier-list knowledge.

**Frame on "removal slot count."** Buckets correspond to expected slot counts in a competently-built 23-card sealed maindeck of that color pair. The bucket-to-count mapping (see §3.5 below) is the operational unit the system uses — Phase 9 reported the Prismari error as "removal error 2.0" in slot-count units, not bucket-jumps.

---

## 3. The deepened §3e table (post-reassessment, Anthony-approved 2026-05-28)

Cowork drafted a deepened version of the brief's §3e table on 2026-05-28 and proposed four reassessments. Anthony approved all four. The table below shows the **post-reassessment state** that Cowork's draft commits to before Grok's review. Where a row's bucket has shifted from the brief's original state, the change is annotated.

| Color pair | Bucket | Slot range | Rationale |
|---|---|---|---|
| **WU** | medium | 3-4 | White contributes conditional permanent answers — Pacifism/Banishing-Light-style auras and exile effects at common-uncommon, usually with restrictions like "tapped" or "non-Human." Blue contributes bounce (Unsummon-style) and counters, neither of which permanently removes a threat — both are tempo answers that trade card-for-time. Net removal density is W's permanent answers stacked with U's tempo answers; the count holds at "medium" only if tempo answers are credited toward the slot count, which they should be because the downstream §4.4 use case is "how many spells in this deck can deal with an opposing threat," not "how many spells exile-or-destroy creatures." |
| **WB** | high | 5-6 | Black contributes destroy effects and -X/-X spells at common-uncommon — the most consistent permanent-removal access of any color. White layers conditional exile that handles the threats B can't (indestructible, recursion, planeswalkers in some sets). The styles complement rather than overlap, so WB typically has the densest answer suite in sealed: destroy + exile coverage at both common and uncommon. |
| **WR** | medium-high | 4-5 | Red contributes burn (damage-based removal, Lightning-Strike-tier at common in burn-heavy sets, Shock-tier in burn-light sets). White contributes conditional exile. The combination handles small-to-medium threats efficiently, but degrades against high-toughness late-game creatures unless R has a Lightning-Strike-equivalent at common. |
| **WG** | low-medium **(was: medium)** | 2-3 | White's conditional exile is the only true permanent-removal access. Green contributes fight effects (which require G to deploy a comparable creature to win the fight, effectively trading G's wincon creature for the opposing threat) and artifact/enchantment destruction (usually creature-irrelevant). WG removal density is structurally the lowest among W-paired archetypes — the archetype typically wins through combat math, big-creature tempo, lifegain triggers, or +1/+1 counter accumulation rather than attrition through answers. |
| **UB** | high | 5-6 | Black contributes destroy effects and -X/-X — high-density permanent removal. Blue contributes counters (situational, must be held up at instant speed) and bounce (tempo-only). The combination gives UB the broadest answer suite in sealed: permanent removal from B plus the ability to handle uncounterable/indestructible threats before they hit play through counters. |
| **UR** | low | 1-2 | Red contributes burn; blue contributes neither permanent removal nor reliable tempo answers beyond bounce. UR is structurally the lowest-removal-density allied color pair — Prismari-style archetypes are pressure-based by necessity rather than preference. The archetype typically trades the removal axis for spell-velocity (cantrips, spells-matter triggers, looting), which is why UR commonly leans into "spells-matter" or "noncreature-spells-matter" mechanics rather than answer-focused gameplay. **This row is the calibration target for §4.4 — Phase 9's Prismari error 2.0 was the profiler over-estimating this prior.** |
| **UG** | low **(was: low-medium)** | 1-2 | Green contributes fight effects (toughness-dependent) and artifact/enchantment destruction (usually creature-irrelevant). Blue contributes bounce and counters (tempo-only). Combined, UG removal density is low — both halves contribute conditional or tempo answers rather than permanent removal. The archetype's wincon is typically ramp-into-big-threat or tempo-counter-into-evasion, not attrition through removal. UG is arguably the lowest-removal pair given R's burn (at least flexible damage) is absent and G's fight effects are weaker than burn structurally. |
| **BR** | high | 5-6 (often 6+) | Black contributes destroy effects and -X/-X; red contributes burn. Both halves are removal-heavy at common, and the styles complement (B kills high-toughness creatures R can't burn; R answers indestructible at sorcery speed via lethal burn). BR is the textbook densest removal pair in sealed — typically 5-6 removal slots in a competently-built deck without straining the curve, and 6+ in removal-heavy sets. |
| **BG** | medium-high | 4-5 | Black contributes destroy effects and -X/-X at common-uncommon. Green adds creature pressure but contributes essentially no removal beyond fight effects (which compete with green's wincon-creature slots) and artifact/enchantment destruction (usually creature-irrelevant). BG's removal density is approximately B's solo removal density, not summed across two colors — green's contribution to the answer suite is near-zero. |
| **RG** | low-medium **(was: medium)** | 2-3 | Red contributes burn at common (damage-based, capped by creature toughness). Green adds creature pressure and ramp but contributes no permanent removal beyond fight effects (which trade green's wincon creatures for opposing threats — net-neutral at best). RG's removal density is approximately R's solo removal density. The bucket sits in the same structural position as WG — single-color-carrying — and was reassessed to match. |

---

## 3.5 Bucket → slot-count mapping (Anthony-approved 2026-05-28)

The brief's original §3e table used bucket labels only. §4.4's prompt assertion ("deviates by more than 1.0 slot") requires numeric ranges; bucket labels alone aren't operational against that rule. Cowork proposed a mapping; Anthony approved.

| Bucket | Slot range (sealed 23-card maindeck) |
|---|---|
| low | 1-2 |
| low-medium | 2-3 |
| medium | 3-4 |
| medium-high | 4-5 |
| high | 5-6+ |

---

## 4. The four reassessments — what changed from the brief's original state

The brief at `phase_10a_profiler_production_brief.md` lines 143-154 had all 10 priors with one-sentence rationales. Four reassessments were filed during the Cowork drafting pass and approved by Anthony. Grok's review should treat all four as candidates for pushback.

### §2.1 — WG: medium → low-medium
**Pushback rationale.** The brief's original rationale ("Limited removal access; relies on combat math") describes a structurally removal-light archetype, but the "medium" bucket implies parity with WU and RG. WG has neither U's tempo answers nor R's burn — just W's conditional exile. Bucket should align with the rationale.

### §2.2 — UG: low-medium → low
**Pushback rationale.** UR is bucketed "low" but at least has R's burn at common (flexible damage). UG has neither burn nor permanent removal — only fight effects (toughness-dependent) and bounce (tempo-only). UG should be at most parity with UR.

### §2.3 — RG: medium → low-medium (coupled to §2.1)
**Pushback rationale.** RG has the same structural shape as WG: only one color carries removal (R), the other adds creature pressure but no answers. If §2.1 is correct, internal consistency requires the same bucket downgrade for RG. The two reassessments are explicitly coupled.

### §2.4 — Bucket → slot-count conversion
**Pushback rationale.** §4.4's "deviates by more than 1.0 slot" assertion needs numeric ranges; bucket labels aren't operational against that rule. Phase 9 already reported errors in slot-count units (Prismari error 2.0), confirming this is the system's native unit.

---

## 5. Critical questions for Grok

### 5.1 Bucket assignments — are the 10 priors right?

Specifically the four that aren't unambiguous:

1. **WG at low-medium (2-3 slots).** Is this defensible against historical sealed sets you have direct knowledge of? Or is "medium" (3-4 slots) closer to typical WG removal access? Cowork's claim: W's conditional exile alone delivers ~2-3 slots, G adds nothing.

2. **UG at low (1-2 slots).** Should UG actually be below UR? Or is UR the genuine floor and UG should sit at low-medium? Cowork's claim: G's fight effects are structurally weaker than R's burn, and U adds nothing either way.

3. **RG at low-medium (2-3 slots).** Same as §5.1.1 but for the R+G axis. Cowork's claim: R's burn at common typically delivers ~2-3 slots, capped by creature toughness; G adds nothing.

4. **WU at medium (3-4 slots).** Is the "tempo answers count as removal" framing legitimate? Or should WU actually be low-medium (counting only W's permanent answers)? Cowork's claim: §4.4's downstream use is "can this deck deal with opposing threats," so tempo answers belong in the count.

### 5.2 Slot-count mapping — are the ranges right?

The §3.5 mapping is:
- low: 1-2
- low-medium: 2-3
- medium: 3-4
- medium-high: 4-5
- high: 5-6+

Specifically:
- Is "high = 5-6+" too generous? Should it be 4-5 with "high+" reserved for 6+? Or is BR's typical 5-6 removal density genuinely the standard for "high"?
- Is "low = 1-2" too generous? Should it be 0-1 with "low" reserved for 1-2 confirmed? This matters for UR's calibration.
- Are the overlap zones (low-medium spans both 2-3, medium spans 3-4) a problem? Would discrete buckets (low=1, low-medium=2, medium=3, etc.) be more useful operationally?

### 5.3 Adjustment heuristics — are they specific enough?

§3 of the §3e prep doc lists three set-feature adjustment signals:
- An unusual common removal slot (e.g., U with permanent removal at common)
- A common removal slot that's been compressed (e.g., B's common removal restricted to "destroy creature with power 2 or less")
- X-damage burn at common in R

Are these the right three? Are there other features sealed-format-aware that should trigger a prior shift?

Specific candidates worth considering:
- **Pseudo-removal density.** -1/-1 counters, freeze effects, attack/block restrictions. Should these count as partial removal slots? At what fractional weight?
- **Mass removal at uncommon or common.** A common-tier Pyroclasm-equivalent meaningfully shifts every prior involving that color.
- **Tribal/keyword-conditional removal.** "Destroy target creature with menace" — counts as removal only if the format has enough menace creatures to trigger it.

### 5.4 Phase 9 Prismari error — does the diagnosis hold?

The framing throughout §3e treats UR as the canonical "low" pair and the Phase 9 error as confirmation. Push back if you think:
- UR is sometimes higher than "low" in real sets (and Phase 9 over-estimated for a different reason than the prior was wrong).
- The Prismari error 2.0 is symptomatic of something else (prompt design, model confusion, set-specific noise) rather than a missing color-pair prior.
- The "spells-matter pressure archetype" framing for UR is set-specific (Strixhaven/SOS) rather than universal.

### 5.5 What's missing?

What aren't we considering? Two specific probes:

1. **Three-color archetypes.** Phase 10a is currently scoped to 10 allied + enemy color pairs. Three-color archetypes (shards, wedges) come up in some sealed formats. Should the priors handle these? If so, how?

2. **Format-specific baselines.** Sealed and draft have different removal-density expectations. The Oracle is sealed-only. Is the 23-card maindeck the right anchor, or should the priors be per-rarity-distribution-curve (commons vs. uncommons)?

### 5.6 Critical risk

What's the biggest hidden risk in this prior table? The Phase 8 review cycle exposed three structural target defects that the in-context author missed. The pattern suggests there's probably a blind spot here too. Be aggressive about probing for it.

---

## 6. What we're not asking

Not in scope:
- The §4.4 prompt template design itself (separate work, lands after §3e).
- The §3a base_quality audit or §3b test-set selection (separate Phase 10a subsections).
- General Phase 10 architecture (settled; brief at `phase_10a_profiler_production_brief.md`).
- The bucket-vs-numeric debate beyond §5.2 (settled via §2.4 reassessment).

In scope:
- Whether the 10 bucket assignments are right or wrong, especially WG/UG/RG/WU.
- Whether the slot-count ranges are realistic in actual sealed play.
- Whether the adjustment heuristics are specific enough to be useful in a prompt.
- Whether the Phase 9 Prismari error diagnosis is correctly attributed to a missing prior.
- Anything missing — additional priors, additional heuristics, additional risks.

---

## 7. Process

When you respond:
- Anthony will read your response alongside Claude's draft.
- The three of us triangulate.
- Anthony's lived MTG experience is the heaviest vote when AIs disagree or converge on something his gut flags.
- Output: a D10a-<N> decision-log entry recording the §3e table that lands in `phase_10a_investigation.md`.

If Grok pushes back on a bucket assignment, **provide the alternative bucket AND the rationale anchored in mechanic-level color identity** (which specific removal types each color contributes, at what rate). "WG should be medium" without "because W's exile is denser than Cowork claims" isn't actionable — we need the substance to update the table.

If Grok agrees with the current state on all 10 priors, **explicitly say so** — that's the "null signal" outcome and is a valid result. Don't manufacture pushback to look rigorous.

---

**End of review request.**
