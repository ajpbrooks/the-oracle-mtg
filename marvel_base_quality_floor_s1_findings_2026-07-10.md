# §1 Findings — base-quality floor for strong-but-underscored msh cards (2026-07-10)

**Status: investigation complete, STOPPED before §2 per kickoff. Awaiting sign-off.**
Reproductions are deterministic; the disconnect is regime-independent for the target cards
(they are high-confidence rules-scored — see below). No code changed.

---

## 0. Baseline reproduced (exactly)
`marvel_capture/phaseB_results.json` reproduces the stated baseline byte-for-byte:
- **Overall engine-capture: 6/27 = 22%.**
- **2-color subset (test_1 WB, test_5 BU, test_7 BU): 2/10 = 20%.**

## 1. The disconnect, characterized (all 314 msh cards)
Source: committed screened profile `msh_..._screened.json`. Its `base_quality_score` field **is**
`score_card()`'s output — verified: 6 of the 7 kickoff-table bombs are **high-confidence**
(no LLM override), and their `rules_score` matches the profile to the cent
(Baron 4.18, Construct 4.25, Kang-TT 5.88, Elektra 4.32, Madame 5.15, Bullseye 5.54). Only
*The Ruinous Wrecking Crew* is LLM-overridden (rules 2.92 → warm 6.40). So the profile is an
authoritative, committed snapshot of build-time base_quality.

- **Set median base_quality = 5.58** (confirms the kickoff figure exactly). mean 5.62, range 1.43–13.87.
- **S/A best-affinity cards below median:**

  | best affinity | below median | ≥ median | total | % below |
  |---|---|---|---|---|
  | **S** | 13 | 23 | 36 | 36% |
  | **A** | 60 | 62 | 122 | 49% |
  | B | 71 | 66 | 137 | 52% |
  | C | 13 | 6 | 19 | 68% |

  **158 cards are best-affinity S/A; 73 (46%) score below the set median.** In other words the
  profiler tier and the rules base_quality are ~uncorrelated — S/A affinity carries essentially no
  base_quality signal. Worst S/A offenders: Undercover Skrull (A, 1.43), Mole Man (A, 2.14),
  Repulsor Blast (A, 2.85), The Astonishing Ant-Man (**S**, 3.08), Doom Reigns Supreme (A, 3.20),
  Earth's Mightiest Heroes (A, 3.50), plus an anthem/aura cluster at 3.70–3.90 (Anthem of Champions,
  Warleader's Call, Rancor, Primal Vigor, …).

## 2. Root cause in `card_quality_scorer.py`
The scorer credits **generic combat/tempo/card-advantage** signals: evasion keywords, ETB *combat*
triggers, Instant/Sorcery removal, raw card draw (`ca_potential`), body size, mana sinks. It has
**no pattern for archetype build-around value.** The target bombs carry their value in exactly the
abilities it does not model:

| card | rules_bq | what the scorer sees | the value it misses |
|---|---|---|---|
| Baron Strucker | 4.18 | 2/2 body + one draw (ca 1.4) | static Villain cost-reducer + connive engine |
| Construct a Cosmic Cube | 4.25 | **enchantment fallback = flat 4.0** | escalating "Plan" token/engine |
| Doom Reigns Supreme | 3.85 | flat 4.0 − pip | "whenever a Villain enters" drain engine |
| Anthem of Champions | 3.70 | flat 4.0 − pip | team anthem (+1/+1 to all) |
| Elektra | 4.32 | vanilla 3/3 | Sneak alt-cost + ETB **destroy** (creature ETB removal is not credited — removal detection is Instant/Sorcery-only) |
| The Astonishing Ant-Man (S) | 3.08 | 1/1, small-body territory | draw→+1/+1 counters + token mana-sink engine |

Two concrete structural holes: **(i)** non-creature, non-removal, non-artifact, non-saga permanents
(most engine **enchantments**) hit the bare `class_specific_rate` fallback `return 4.0` with no
floor logic at all; **(ii)** payoff **creatures** whose text is a static anthem / "whenever a
[tribe] …" engine / built-in removal score as plain bodies in `creature_rate`. This is intrinsic to
a rules scorer and is precisely why keyword-floor expansion (option b) is whack-a-mole **and** edits
the SOS-shared base_quality path.

## 3. The decisive constraint: the floor's reach is COLOR-GATED
I traced **why** each of the 21 distinct cut engine cards was cut (color-ineligible vs. cut on
score/curve within the instrument's colors):

- **Only 6 cut bombs are color-eligible** in the pair the instrument actually built — the only cards
  a base_quality floor can rescue:
  - test_1 (instrument **BW = human's colors**): Baron Strucker (S/4.18), Madame Masque (A/5.15),
    Construct a Cosmic Cube (S/4.25), Elektra (A/4.32) — all S/A below median → **floorable**.
  - test_2 (RU): Trickster's Stratagem (A/4.81, floorable); Crimson Operative (B-tier — not S/A, not floored).
- **15 of 21 cut bombs are COLOR-INELIGIBLE** — the instrument picked a *different* color pair than
  the human (test_3 BW→UW, test_4 WG→BG, test_5 BU→GR, test_6 WU→RW). Kang-TT (5.88), Thor (6.84),
  Mighty Thor (7.57), Kang-Conqueror (8.35), Crossbones, Cap America, Black Panther … are all
  **high** base_quality already; they were cut purely because they aren't in the built colors. **A
  base_quality floor cannot touch them** — that is the archetype/color-selection problem, i.e. the
  theme-gate door that was closed.

**Ceiling implied by this:** the floor can lift at most test_1 (0/5 → up to **4/5**; Bullseye is
BR, color-ineligible) and test_2 (3/5 → **4/5**). Best case ≈ 6 → 11 / 27 = **41% (+19pp)**;
realistic ≈ **+11 to +19pp**, and it is **concentrated almost entirely in test_1**. The 2-color
subset moves the most (test_1 0/5 → ~4/5 ⇒ 2/10 → ~6/10 = 60%). This clears the pre-registered
+15pp bar but on a **thin, single-pool-dominated margin** — the honest read is that base_quality is
a genuine but *minority* cause of the 22%; color-pair mismatch is the majority cause and is out of
scope here.

**Cut-line check (test_1, deterministic rules regime):** BW has only 34 eligible nonland spells; the
23rd-best base_quality ≈ **5.15**. Baron/Construct/Elektra sit at 4.18–4.32 (ranks 28–32). A floor to
the **set median 5.58** lifts them above the cut line → they should enter. So median is both
principled *and* sufficient here (validated for real by the LP in §3, not just by ranking).

## 4. Recommended mechanism — (a) affinity-tier floor, median-valued, profiler-gated
Prefer **(a)** exactly as the kickoff anticipated; it is **structurally SOS-neutral**.

- **Rule:** a card whose best profiler affinity (max over the set's ProfilerEngines) is **S or A**
  gets its `base_quality` floored to the **set median base_quality** (5.58 for msh — the median of
  the committed screened profile's `base_quality_score`, a set-level constant, *not* the opened
  pool's median and *not* tuned to the 7 pools). Floor only ever **raises**, never above the median,
  so it cannot manufacture bombs — it only stops an S/A archetype card from ranking below the
  average role-player. Single S+A floor (no per-tier or per-card constants).
- **SOS-neutrality (structural, not empirical):** gate on `engine_set.source == "profiler"`. SOS
  runs the **authored** EngineSet (`source == "authored"`) or the default `engine_set=None`, so the
  floor **never fires** on SOS/demo → base_quality path byte-identical → SOS snapshot must stay 5/6
  and demo 4/4. (Still verified by the §3 hard guard.)
- **Where:** the `load_pool()` choke point (the base_quality path both stages read). Thread the
  existing `engine_set` into `load_pool`; reuse `ProfilerEngine.classify().tier` for the tier lookup
  — nothing reinvented. `score_card()` / `card_quality_scorer.py` stay calibration-locked.

**Flag (scope, per kickoff):** flooring `base_quality` at `load_pool` necessarily propagates to
Stage-2 viability (could shift an archetype/color pick) and the Stage-3 LP objective — that
propagation *is* the mechanism ("keeps them in any archetype"). I am not editing the selector logic
or the LP formula, only the card value. If you want archetype selection provably untouched, the
**split** option is to floor **only the Stage-3 build objective** (leave Stage-2 viability on raw
base_quality); for test_1 the instrument already picks BW, so the Stage-3-only variant still rescues
the bombs. Default recommendation: floor at `load_pool` (both stages); switch to Stage-3-only if you
want zero movement in the Stage-2 pick.

Rejected **(b) keyword-floor expansion:** general but edits the SOS-shared base_quality path
(regression risk on the acceptance bar) and is unbounded whack-a-mole against engine/anthem/Plan
text — the opposite of SOS-neutral.

---

# §2/§3 — Implemented, measured, VERDICT: NO-GO on lift (2026-07-10)

Anthony signed off on mechanism **(a) median floor, Option 2 (Stage-3 objective only)**. Built on
branch `marvel-base-quality-floor` (off master):
- `profiler_engine.py`: `EngineSet.base_quality_median` (set-level median from the committed
  profile, 5.575 for msh), `best_affinity_tier()`, and `floored_base_quality()` — floors an
  S/A-affinity card's base_quality up to the set median, **identity for `source != "profiler"`**.
- `stage3_lp.build_deck`: the LP objective (and greedy fallback) rank on `floored_base_quality`
  instead of raw `base_quality`. Objective-only; rationale still reports true stage1 base_quality;
  Stage-2 pick untouched.

## HARD guard — PASS (SOS held byte-stable)
- `python tests/test_orchestrator.py` → **GATE PASS, exit 0**, SOS snapshot **5/6 unmoved**
  (Pool_1/2/3/4/6 HIT + Pool_5 tolerated coin-flip). `python -m demo.test_smoke` → **4/4 PASS**.
- This is structural: the floor is the identity on authored/SOS sets. The SOS-neutrality half holds.

## LIFT — FAIL (+0pp). The approved mechanism does not move engine-capture.
Controlled A/B in one regime/cache (floor off vs on), 7 pools, `phaseB_results.json` untouched:

| | overall | 2-color |
|---|---|---|
| baseline (floor OFF) | 6/27 = **22%** | 2/10 = **20%** |
| **approved: bq floor ON** | 6/27 = **22%** | 2/10 = **20%** |
| (exp) bq floor + S/A premium≥1.0 | 7/27 = 26% | 3/10 = 30% |
| (exp) S/A premium≥1.0 only | 6/27 = 22% | 2/10 = 20% |

**Every pool's build is byte-identical** with the floor on. **+0pp.**

## Why the floor is the wrong lever (root cause of the null result)
The cuts are **archetype-premium / taxonomy driven, not base_quality driven.** Traced on test_1
(the one colors-match pool, instrument builds BW = human's colors):
- The taxonomy has 10 **fixed color-pair** archetypes. The human built **WB Villains**, but there is
  **no WB Villain archetype** — Villain exists only as **BU** and **BR**. So the only in-color
  archetype for WB is **WB Equipment Valor**, and the instrument builds that.
- The Villain bombs are `"noise"` in Equipment Valor → `archetype_premium = 0.85` (penalty), while
  Equipment-Valor members get **1.45–1.90** (`ARCHETYPE_TIER_MULTIPLIERS = {S:2.5, A:1.9, B:1.45,
  C:1.15, noise:0.85}`). The premium spread (~1.7×) **dominates** the floor's base_quality lift
  (5.58/4.18 ≈ 1.33×): floored bomb eff = `5.58 × 0.85 = 4.74`, just under the ~5.16 cut line.
- Even the out-of-scope experiment that also floors the **premium** to neutral 1.0 for S/A cards only
  reaches +4pp overall / +10pp 2-color (one bomb sneaks into test_1). The Villain bombs cannot
  compete with Equipment-Valor members at ~2× premium — because the instrument is, per its model,
  correctly building a *different archetype* than the human did.

This is the **archetype-discrimination / taxonomy problem** — the same class the theme-gate closed
the door on — surfacing through the premium, not the score. The kickoff's premise ("eligible but
under-scored → a base_quality floor rescues them") is **falsified by measurement**: the bombs are
under-scored *and* off-archetype, and the archetype premium is the binding term.

## Verdict
Per the pre-registered gate ("do NOT merge until the SOS guard **AND** the lift both hold"): the SOS
guard holds but **the lift does not (+0pp ≪ +15pp) → NO-GO. Do not merge.** The base-quality floor —
the "surviving cheaper partial fix" — does not survive measurement. The implementation is correct,
SOS-neutral, and committed on the branch (labeled NO-GO) so the diagnosis is reproducible and the
`floored_base_quality` scaffolding is available if a future, in-scope decision tackles the archetype
premium/taxonomy directly (Anthony Rule-4 territory, not a base_quality change).

## 5. (superseded by the §3 verdict above)
Original go/no-go for §2
The fix is cheap, SOS-neutral by construction, and does capture the *real* within-color disconnect —
but §1 shows its reach is color-gated and the headline lift will lean on test_1. Recommend
proceeding with (a) median floor at `load_pool`, then measuring the true lift in §3 and reporting it
honestly even if it lands nearer +15pp than +19pp. **Not merging; Anthony runs git; branch off
master at sign-off.**
