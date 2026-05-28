# Phase 10a §3e — Color-Pair Removal-Density Priors (Deepened)

**Type:** Cowork-drafted prep content for Phase 10a §3e.
**Drafted:** 2026-05-28 (Cowork Session, post-revival).
**Source brief:** `phase_10a_profiler_production_brief.md` §3e.
**Disposition:** Claude Code reads this file during the Phase 10a §3e execution session and translates the content (modulo any in-session refinement, and modulo Grok-consult adjustments per the parent brief) into `phase_10a_investigation.md` §3e in the `phase-10a-profiler-production` worktree. The translation can be a near-verbatim paste with minor framing edits.

This file is a **drafting aid for Code**, not the canonical §3e deliverable. The canonical deliverable lives in `phase_10a_investigation.md` §3e. Once §3e is committed to the worktree, this file can be deleted or kept as historical reference.

**Relationship to current brief.** The brief at `phase_10a_profiler_production_brief.md` lines 143-154 already contains all 10 color-pair priors with one-sentence rationales. This prep deepens those rationales to 2-4 sentences each, anchors them in mechanic-level color identity (what *kind* of removal each color carries, at what rarity), and proposes four reassessments to the brief's current state (see §2 below).

---

## §0 What §3e is and isn't

**Is.** A set-agnostic baseline of expected per-color-pair removal density, embedded directly into the §4.4 prompt template as a structural prior the profiler reasons against. The priors come from MTG color-identity heuristics, not from any specific set's card list.

**Is.** The reference table the §4.4 prompt assertion "if observed removal density differs from the baseline prior by more than 1.0 slot, emit a `low_confidence_flag`" measures against. Without a per-pair baseline, that assertion can't fire.

**Isn't.** A claim about how any specific set distributes removal. SOS, the next Standard set, and any future set may push specific color pairs harder or softer than the baseline — the priors are starting points the profiler adjusts based on observed Scryfall card text.

**Isn't.** A final answer. The parent brief explicitly recommends a Grok consult on this table before §4.4 lands (color-pair removal-density priors are exactly the domain question Grok is strongest on). This Cowork draft + a Grok ping is the intended sequence before §4.4 prompt engineering.

**Frame on "removal slot count."** The buckets below correspond to expected slot counts in a competently-built 23-card sealed deck of that color pair. The bucket-to-count mapping (see §2.4 below) is the operational fix for §4.4's "differs by more than 1.0 slot" assertion: buckets alone aren't numeric, so the §4.4 rule cannot be checked against bucket labels.

---

## §1 Deepened color-pair removal-density priors

| Color pair | Bucket | Typical slot range | Deepened rationale |
|---|---|---|---|
| **WU** | medium | 3-4 | White contributes conditional permanent answers — Pacifism/Banishing-Light-style auras and exile effects at common-uncommon, usually with restrictions like "tapped" or "non-Human." Blue contributes bounce (Unsummon-style) and counters, neither of which permanently removes a threat — both are tempo answers that trade card-for-time. Net removal density is W's permanent answers stacked with U's tempo answers; the count holds at "medium" only if tempo answers are credited toward the slot count, which they should be because the downstream §4.4 use case is "how many spells in this deck can deal with an opposing threat," not "how many spells exile-or-destroy creatures." Adjust downward if the set is recursion-heavy or pushes indestructible creatures at common-uncommon (bounce and counters lose value against either); adjust upward if W has unconditional permanent removal at common. |
| **WB** | high | 5-6 | Black contributes destroy effects ("Destroy target creature" variants) and -X/-X spells at common-uncommon — the most consistent permanent-removal access of any color. White layers conditional exile that handles the threats B can't (indestructible, recursion, planeswalkers in some sets). The styles complement rather than overlap, so WB typically has the densest answer suite in sealed: destroy + exile coverage at both common and uncommon. Adjust downward only if the set actively starves B of common removal, which is rare. |
| **WR** | medium-high | 4-5 | Red contributes burn (damage-based removal, scaling with creature toughness — Lightning-Strike-tier at common in burn-heavy sets, Shock-tier in burn-light sets). White contributes conditional exile. The combination handles small-to-medium threats efficiently, but degrades against high-toughness late-game creatures unless R has a Lightning-Strike-equivalent at common. Adjust upward if the set offers X-damage burn at common; adjust downward if R's common removal caps at 2 damage. |
| **WG** | low-medium | 2-3 | White's conditional exile is the only true permanent-removal access. Green contributes fight effects (which require G to deploy a comparable creature to win the fight, effectively trading G's wincon creature for the opposing threat) and artifact/enchantment destruction (usually creature-irrelevant). WG removal density is structurally the lowest among W-paired archetypes — the archetype typically wins through combat math, big-creature tempo, lifegain triggers, or +1/+1 counter accumulation rather than attrition through answers. Adjust upward if W has unconditional permanent removal at common or G has unconditional fight effects at common; adjust downward if W's removal is locked above common rarity. (Bucket reassessed from "medium" — see §2.1.) |
| **UB** | high | 5-6 | Black contributes destroy effects and -X/-X — high-density permanent removal. Blue contributes counters (situational, must be held up at instant speed) and bounce (tempo-only). The combination gives UB the broadest answer suite in sealed: permanent removal from B plus the ability to handle uncounterable/indestructible threats before they hit play through counters. Adjust downward if the set's U commons offer only hard-conditional counters (counter-creature-only, counter-spell-only) that can't reliably hold up mana for. |
| **UR** | low | 1-2 | Red contributes burn; blue contributes neither permanent removal nor reliable tempo answers beyond bounce. UR is structurally the lowest-removal-density allied color pair — Prismari-style archetypes are pressure-based by necessity rather than preference. The archetype typically trades the removal axis for spell-velocity (cantrips, spells-matter triggers, looting), which is why UR commonly leans into "spells-matter" or "noncreature-spells-matter" mechanics rather than answer-focused gameplay. Phase 9's Prismari removal error 2.0 was the profiler over-estimating this prior; this row is the calibration target for §4.4. Adjust upward if the set offers X-damage burn at common or U has an atypical permanent removal common; adjust downward if R's common burn caps at 2 damage. |
| **UG** | low | 1-2 | Green contributes fight effects (toughness-dependent) and artifact/enchantment destruction (usually creature-irrelevant). Blue contributes bounce and counters (tempo-only). Combined, UG removal density is low — both halves contribute conditional or tempo answers rather than permanent removal. The archetype's wincon is typically ramp-into-big-threat or tempo-counter-into-evasion, not attrition through removal. Adjust upward if G has unconditional fight effects at common or U has permanent removal at common; adjust downward if both colors' answers are locked above common rarity. (Bucket reassessed from "low-medium" — see §2.2.) |
| **BR** | high | 5-6 (often 6+) | Black contributes destroy effects and -X/-X; red contributes burn. Both halves are removal-heavy at common, and the styles complement (B kills high-toughness creatures R can't burn; R answers indestructible at sorcery speed via lethal burn). BR is the textbook densest removal pair in sealed — typically 5-6 removal slots in a competently-built deck without straining the curve, and 6+ in removal-heavy sets. Adjust downward only if the set pushes BR toward aggression-via-evasion (menace tribal, sacrifice-with-creature-payoff) and shifts removal slots into creature slots. |
| **BG** | medium-high | 4-5 | Black contributes destroy effects and -X/-X at common-uncommon. Green adds creature pressure but contributes essentially no removal beyond fight effects (which compete with green's wincon-creature slots) and artifact/enchantment destruction (usually creature-irrelevant). BG's removal density is approximately B's solo removal density, not summed across two colors — green's contribution to the answer suite is near-zero. The "medium-high" bucket is defensible only because B alone is high-density; reassess to "medium" if the set's B common removal is conditional (sorcery-speed only, or "destroy non-token" style limitations). |
| **RG** | low-medium | 2-3 | Red contributes burn at common (damage-based, capped by creature toughness). Green adds creature pressure and ramp but contributes no permanent removal beyond fight effects (which trade green's wincon creatures for opposing threats — net-neutral at best). RG's removal density is approximately R's solo removal density. Adjust downward if R is burn-light at common (Shock-tier only); adjust upward if the set pushes R toward X-damage burn or unconditional combat-trick removal at common. (Bucket reassessed from "medium" — see §2.3, coupled to §2.1.) |

---

## §2 Bucket reassessments (approved 2026-05-28, Grok-confirmed 2026-05-28)

Four reassessments to the brief's original §3e table. **All four were proposed by Cowork on 2026-05-28, approved by Anthony on 2026-05-28, and independently confirmed by Grok on 2026-05-28.** The §1 table above reflects the post-reassessment state. This section preserves the change history so Code translating to `phase_10a_investigation.md` §3e can capture the chain in the D10a-<N> decision-log entry.

### §2.1 — WG: medium → low-medium

**Brief's current state.** WG is bucketed "medium" with rationale "Limited removal access; relies on combat math."

**Pushback.** The rationale itself describes a structurally removal-light archetype, but the bucket label ("medium") doesn't match. "Medium" implies WG has comparable answer density to WU and RG, both of which have stronger removal contributions on one side (WU adds bounce/counters from U; RG adds burn from R). WG has neither — W's conditional exile is the only true removal access. The bucket label should align with the rationale: low-medium (2-3 slots).

**Risk if not corrected.** The §4.4 prompt embeds the prior verbatim. A "medium" prior for WG would cause the profiler to over-estimate WG removal density and not emit a `low_confidence_flag` when observed cards show 2-3 slots (which would be the expected baseline under the corrected prior). This is the symmetric failure mode to the Phase 9 Prismari error 2.0, but on the under-flagging side.

### §2.2 — UG: low-medium → low

**Brief's current state.** UG is bucketed "low-medium" with rationale "Both colors light on direct removal; relies on tempo and counters."

**Pushback.** UR is bucketed "low" but at least has R's burn at common (real damage-based removal that hits players too). UG has G's fight effects (require a comparable creature) and U's bounce (tempo-only). Neither half offers permanent removal at common. UG should be at most parity with UR, and arguably lower because R's burn is a more flexible answer than fight effects. The "low-medium" bucket is generous; "low" aligns better with the operational mechanics.

**Risk if not corrected.** Same shape as §2.1 — the profiler under-flags UG removal-density assertions when observed slot count matches the corrected prior of 1-2 slots.

### §2.3 — RG: medium → low-medium (consistency with §2.1)

**Brief's current state.** RG is bucketed "medium" with rationale "Red burn; green doesn't add removal."

**Pushback.** §2.1 proposes WG: medium → low-medium because only one color (W) carries removal. RG has the same structural shape: only R contributes removal; G adds creature pressure but no answers. If §2.1 is accepted, internal consistency requires RG: medium → low-medium for the same reason. W's conditional exile and R's burn both deliver roughly 2-3 removal slots in a sealed deck — both are sub-optimal-only-color contributions to an answer suite, and both pairs are realistically low-medium not medium.

**The defensible alternative.** Reject §2.1 *and* §2.3 (keep both WG and RG at "medium"). This preserves consistency in the other direction — single-color-removal pairs all land at "medium" — at the cost of medium becoming a wider bucket than the §2.4 slot-count mapping suggests.

**Cowork's read.** §2.1 + §2.3 together (both pairs → low-medium) is the more honest framing. The bucket label should reflect the answer-suite density, and 2-3 slots is closer to low-medium (2-3) than medium (3-4) per the §2.4 slot-count mapping.

**Coupled decision.** §2.1 and §2.3 should be decided together — accepting one without the other introduces the inconsistency this proposal is correcting. Anthony's decision-log entry should address both pairs in one D10a-<N>.

### §2.4 — Bucket → slot-count conversion

**Brief's current state.** §3e priors are expressed as buckets (low, low-medium, medium, medium-high, high). §4.4's prompt template includes the assertion "if observed removal density in a color pair differs from the baseline prior by more than 1.0 slot, emit a `low_confidence_flag`."

**Pushback.** Bucket labels aren't numeric. The §4.4 assertion can't fire against a bucket. Either §3e provides numeric slot-count ranges per bucket, or §4.4's deviation rule needs reformulation in bucket terms (e.g., "if observed density is more than one bucket away from prior"). The cleaner fix is §3e providing slot-count ranges — that's the operational unit the system already uses (Phase 9 reported the Prismari error as "removal error 2.0," in slot-count units, not bucket-jumps).

**Proposed mapping (sealed 23-card maindeck).**
- low: 1-2 slots
- low-medium: 2-3 slots
- medium: 3-4 slots
- medium-high: 4-5 slots
- high: 5-6+ slots

The §1 table above already includes this mapping in the "Typical slot range" column. If Anthony approves §2.4, the column lands in `phase_10a_investigation.md` §3e as part of the canonical table.

---

## §3 Set-agnosticism reminder and adjustment heuristics

The parent brief already states (line 158): *"These are baseline priors. Some sets push specific color pairs harder than the baseline (a set with strong blue removal cards moves UR to medium). The prompt template should ask the profiler to start from these priors and adjust based on observed card text in the input Scryfall data."*

The deepened rationales in §1 explicitly include adjustment heuristics per-pair ("adjust upward if...", "adjust downward if..."). These are intended to land in §4.4's prompt template as conditional instructions, so the profiler isn't locked to baseline priors when the set's card text contradicts them.

**Set-specific adjustment signals worth highlighting in §4.4.** The original three (signals 1-3) come from Cowork's draft; signals 4-6 were added on Grok consult (2026-05-28).

1. **An unusual common removal slot.** If a color carries a removal effect at common that's outside its color-identity baseline (e.g., U with permanent removal at common, G with unconditional creature removal at common), every prior involving that color shifts upward.

2. **A common removal slot that's been compressed.** If a color's typical removal access is restricted to higher rarities (e.g., B's common removal is "destroy creature with power 2 or less" only), every prior involving that color shifts downward.

3. **X-damage burn at common in R.** This single card type meaningfully shifts WR, UR, BR, RG, and mono-R priors upward, because X-damage scales with mana and removes the toughness cap on burn-based removal.

4. **Common mass removal (added per Grok consult).** A Pyroclasm-equivalent at common shifts every prior involving that color upward by ~0.5-1.0 slot. The shift is "per pair containing that color," not "across all colors" — a R mass-removal common shifts WR, UR, BR, RG up; it does not shift WB, WG, etc.

5. **Pseudo-removal density (added per Grok consult).** -1/-1 counters, freeze/tap-down effects, "can't attack or block" enchantments, and fight effects credit at **0.5 fractional slot each** when they appear at common/uncommon density. This matches the Stage 1 `removal_eq` weighting convention (hard removal 1.0, pseudo-removal 0.5) and prevents the profiler from either ignoring these effects entirely or double-counting them as full removal. Fight effects sit in this bucket conceptually — they trade green's wincon creature for the opposing threat, which is a fractional answer at best.

6. **Tribal/keyword-conditional removal (added per Grok consult — low priority).** "Destroy target creature with menace" or "exile target creature with flying" only contributes meaningful removal density if the format has enough creatures matching the condition. Flag this only if the profiler observes multiple such cards in the set; a single conditional card doesn't move the prior.

**Downgrade signal worth flagging separately (added per Grok consult).** Over-crediting tempo answers in pairs with recursion or indestructible themes. Specifically WU and UB: their bucket counts assume bounce + counters can functionally handle threats, but recursion ("return target creature card from your graveyard to the battlefield") and indestructible payoffs invalidate that assumption — a bounced threat that recurs is no longer a removed threat. When the profiler observes recursion or indestructible density at common, it should emit a separate flag pairing the bounce-heavy color's prior with the recursion density, so the §5 acceptance interpretation knows the WU/UB density estimate is over-counted.

All signals are observable from Scryfall oracle text without set-specific tier-list knowledge, which keeps the adjustment process compatible with R3 (training-data exposure on public sets is unavoidable; reasoning from card text is the protected layer).

---

## §4 Validator-readable claims for §3e completion

When §3e lands in `phase_10a_investigation.md`, the validator subagent (oracle-validator, Opus 4.6, read-only) should be able to verify these claims:

**Claim §3e.1 (REQUIRED).** `phase_10a_investigation.md` §3e exists and contains a table with rows for all 10 color pairs: WU, WB, WR, WG, UB, UR, UG, BR, BG, RG.

**Claim §3e.2 (REQUIRED).** Each row has: (a) bucket label, (b) typical slot range (numeric), (c) rationale of ≥ 2 sentences anchored in mechanic-level color identity (mentions specific removal mechanics — destroy, exile, burn, bounce, counter, fight, -X/-X — by name).

**Claim §3e.3 (REQUIRED).** Each row includes ≥ 1 adjustment heuristic ("adjust upward if..." or "adjust downward if...") tied to observable Scryfall card text, not set-specific tier-list knowledge.

**Claim §3e.4 (REQUIRED).** The §2.1, §2.2, §2.3, and §2.4 reassessment proposals are either accepted (table reflects corrected bucket/format) or explicitly rejected with rationale in `phase_10a_decisions.md` as a D10a-<N> entry. Silent reversion is a validator failure. §2.1 and §2.3 are explicitly coupled — they must be accepted together or rejected together to preserve internal consistency.

**Claim §3e.5 (REQUIRED).** The table's adjustment heuristics are framed against observable card text, not set-specific knowledge (no "in SOS we know UR is...", no "tier lists say...").

---

## §5 Coupling to §4.4

§3e content lands in §4.4's prompt template as embedded structural priors. The §4.4 prompt asserts "the profiler starts from these priors and emits `low_confidence_flag` if observed slot count deviates from the prior by more than 1.0 slot." The chain:

- §3e table → embedded into §4.4 prompt template → profiler reads priors at runtime → profiler computes observed slot count from Scryfall input → comparison → flag emission if deviation > 1.0.

The §2.4 bucket → slot-count conversion is the operational unblock for this chain. Without slot counts, the deviation comparison has no defined unit.

**Cross-reference to §4.3.** §4.3 enforces that `low_confidence_flags` fire on at least four triggers (ambiguity-in-notes, low-self-assessed structural confidence, non-obvious pseudo-removal, multi-archetype-affinity). §3e adds an implicit fifth trigger via §4.4: color-pair removal-density deviation > 1.0 slot. Code should confirm at §3e commit time whether §4.3's trigger list explicitly includes this case or whether it should be added.

---

## §6 Grok-consult outcome (2026-05-28)

Grok review request filed at `phase_10a_section_3e_grok_review_request_2026-05-28.md`. Grok response received 2026-05-28. Outcome classification: **mild signal** — all 10 bucket assignments and all 4 reassessments confirmed; primary contributions are refinements to the adjustment-heuristics layer (§3 above).

**Confirmed without change:**
- All 10 bucket assignments in the §1 table.
- All 4 reassessments (§2.1 WG, §2.2 UG, §2.3 RG, §2.4 slot-count conversion).
- The Phase 9 Prismari error 2.0 diagnosis as a missing-color-pair-prior issue rather than a different root cause.
- The slot-count mapping in §2.4 (low 1-2, low-medium 2-3, medium 3-4, medium-high 4-5, high 5-6+).
- The sealed-vs-draft anchor on 23-card sealed maindecks.
- Three-color archetypes scoped out for Phase 10a v1.

**Incorporated into §3 above:**
- Adjustment signal #4 (common mass removal).
- Adjustment signal #5 (pseudo-removal at 0.5 fractional credit, matching Stage 1 `removal_eq` convention).
- Adjustment signal #6 (tribal/keyword-conditional removal, low priority).
- WU/UB recursion+bounce downgrade flag.

**Cowork's read on Grok's WU caveat.** Grok flagged that WU's "medium" bucket relies on crediting tempo answers, and recommended an explicit prompt instruction: "WU's medium count assumes tempo answers are credited; flag if the pool is recursion-heavy." This is now incorporated into §3 as the recursion+bounce downgrade flag, applying to both WU and UB.

**Three forward questions — Anthony resolutions (2026-05-28).** Grok closed with three questions tied to The Oracle pipeline. Anthony ruled on all three:

**Decision 1 — §4.4 deviation surfacing format: AUDITABLE NUMERIC.** The §4.4 prompt template instructs the profiler to emit deviations in the form `observed X vs prior Y → low_confidence_flag + note`. Rationale: matches the Phase 9 error-reporting convention (Prismari error reported as numeric 2.0, not bucket-jumps), preserves §2.4's bucket-to-slot operational unit, makes the deviation rule independently auditable post-run. Action for Code: §4.4 prompt template incorporates the numeric format verbatim; no softer "materially above/below baseline" prose is acceptable in the schema-validated field.

**Decision 2 — Validation plan as A7 acceptance criterion: ADD ALONGSIDE A1-A6.** Phase 10a brief acceptance criteria expand from A1-A6 to A1-A7. A7 is structurally distinct from A1-A6: it's a SOS-anchored regression gate (run against the 6 SOS anchor pools using Phase 8 LP outputs as part of the comparison baseline), whereas A1-A6 are non-SOS generalization gates evaluated at §5. A7 evaluates at end of §4.4 (or any time after §4.4 lands), pre-§5. Draft A7 text below; Code translates into the brief amendment when §3e lands.

**Decision 3 — Pseudo-removal fractional credit consistency: EXPLICIT 0.5 IN §4.4 PROMPT.** §4.4 prompt template explicitly instructs the profiler to weight pseudo-removal at 0.5 when computing observed_density. This matches Stage 1's `removal_eq` convention (hard removal 1.0, pseudo-removal 0.5). Keeps the prior baseline (§3e §1 table) and the observation (profiler output) on the same scale, preventing measurement-error-from-scale-mismatch. Adjustment signal #5 in §3 above already specifies this; the §4.4 prompt instruction lands the same number in the prompt template.

---

### Decision 2 — A7 acceptance criterion draft text

For Code to translate into `phase_10a_profiler_production_brief.md` §2 acceptance criteria table when §3e lands. A7 row matches the A1-A6 format:

| ID | Criterion | Threshold | Rationale |
|---|---|---|---|
| A7 | §3e color-pair removal-density prior calibration check (SOS regression) | For each of the 6 SOS anchor pools, the new profiler's removal-density estimate for the called archetype is compared against (a) Anthony's actual deck's `removal_eq` count (primary anchor) and (b) Phase 8 LP output's `removal_eq` count (diagnostic). **Pass:** ≥ 5/6 pools have profiler estimate within 1.0 slot of Anthony's deck. **Diagnostic recorded for all 6 pools:** deviation vs. Phase 8 LP `removal_eq`. Pools where profiler diverges from Phase 8 LP by > 1.0 slot are flagged in `low_confidence_flags` but do not gate A7. **Fail:** ≥ 2 pools deviate > 1.0 slot vs. Anthony's deck. | Confirms §3e priors deliver calibrated estimates on the set they were derived against before §5 tests generalization on a non-SOS set. Anthony's deck is the primary anchor per the convention established by A2 ("Anthony compares profiler-named archetypes against his lived-experience archetypes"). Phase 8 LP is secondary diagnostic — LP outputs carry their own residual error from old priors, so deviation from Phase 8 LP is informational, not gating. Distinct from A3/A4 (non-SOS generalization gates); A7 is the SOS regression check. |

**A7 evaluation point.** End of §4.4, before §5 fires. A7 failure routes through one §4.4 prompt revision cycle (sharing the corrective-iteration cap with A1-A4 per brief line 300). If A7 still fails after one revision, escalate to Anthony — the prior table itself may need re-derivation, which would re-open §3e.

**A7 measurement script.** Code adds a small validation script (e.g., `profiler/validate_a7.py`) that takes (a) new profiler output on each SOS pool, (b) Anthony's deck `removal_eq` per pool from existing anchor data, (c) Phase 8 LP output `removal_eq` per pool from existing Phase 8 artifacts, and computes the 6-pool comparison.

**A7's coupling to brief structure.** A7 is a **pre-§5 gate**, not a §5 acceptance evaluation. The brief's existing §5 fail condition (line 59) — "Any one of A1-A4 fails OR A6 fails; A5 routes through §3d/§3c" — stays unchanged; A7 doesn't appear in the §5 fail condition because §5 cannot fire until A7 passes. A7 is non-negotiable on the same grounds as A6 (audit-trail integrity, but here for the calibration set itself): if the SOS calibration set regresses, the non-SOS generalization test is uninterpretable. The brief amendment Code lands should add A7 to the §2 acceptance criteria table AND add a one-sentence note clarifying A7's pre-§5 gating role to distinguish it from A1-A6's §5-evaluated status.

---

### D10a-<N> decision-log entries to file when §3e lands

Code files **four separate D10a-<N> entries** in `phase_10a_decisions.md` capturing the full chain:

1. **§3e bucket reassessment chain (D10a-<N>).** Cowork drafted four reassessments (WG: medium→low-medium, UG: low-medium→low, RG: medium→low-medium, bucket→slot-count conversion). Anthony approved on 2026-05-28. Grok independently confirmed all four on 2026-05-28 and added two adjustment heuristics (mass removal at common, pseudo-removal at 0.5 fractional credit) plus a recursion+bounce coincidence flag. Final §3e state lands in `phase_10a_investigation.md` §3e.

2. **§4.4 deviation surfacing format (D10a-<N>).** Auditable numeric format ("observed X vs prior Y → low_confidence_flag + note") adopted. Rationale: matches Phase 9 error-reporting convention and §2.4 slot-count unit. Authority: Anthony, 2026-05-28.

3. **A7 acceptance criterion added (D10a-<N>).** Phase 10a brief amended: A1-A6 → A1-A7. A7 is SOS-anchored regression check (6-pool comparison vs. Anthony's decks + Phase 8 LP). Evaluates end of §4.4, pre-§5. Authority: Anthony, 2026-05-28. Brief amendment lands in same commit as §3e.

4. **§4.4 pseudo-removal weight: explicit 0.5 (D10a-<N>).** §4.4 prompt template instructs profiler to weight pseudo-removal at 0.5 when computing observed_density, matching Stage 1's `removal_eq` convention. Authority: Anthony, 2026-05-28.

---

### Implications for adjacent Phase 10a work

**§3a Stage 1 audit (pending Code).** Decision 3 makes the 0.5 pseudo-removal weight load-bearing across two pipeline stages (Stage 1 `removal_eq` and §4.4 profiler observed_density). §3a should explicitly verify this coefficient as set-agnostic and flag it as cross-stage-shared. Cowork suggests a footnote in §3a's audit deliverables flagging this dependency.

**§4.3 low_confidence_flag triggers.** Decision 1 (auditable numeric format) implies §4.3's trigger list should explicitly add the "color-pair removal-density deviation > 1.0 slot" trigger (currently mentioned in §3e prep §5 cross-reference but not formally in §4.3's enumerated triggers). Code confirms at §4.3 commit time.

**§4.4 prompt template (downstream).** §4.4 now has three concrete instructions baked in from §3e: (a) §1 prior table embedded verbatim, (b) §3 adjustment heuristics (six signals + one downgrade flag), (c) Decision 3's 0.5 pseudo-removal weight. Plus Decision 1's deviation surfacing format. §4.4's prompt-engineering work is well-scoped.

---

## §7 Disposition

When Phase 10a §3e lands in `phase_10a_investigation.md`:
- This file becomes redundant as forward-looking input.
- Anthony's call whether to delete, archive, or retain as drafting history. Per the pattern set by `phase_10a_section_3b_i_prep.md`, "retain if cheap" is reasonable — this file is cheap to retain.
- The canonical §3e lives in the worktree investigation doc — that's the load-bearing artifact.

If §3e in-session refinement (Code + Grok consult) diverges substantively from this draft, **the divergence is recorded in `phase_10a_decisions.md` as a D10a-<N> entry** explaining the change — so the Cowork → Grok → Code translation chain is auditable.

---

**End of §3e prep.**
