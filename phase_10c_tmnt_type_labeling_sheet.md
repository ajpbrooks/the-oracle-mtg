# Phase 10c — TMNT Archetype-Type Labeling Sheet (Anthony / Rule 4)

**Purpose:** lock your lived-experience archetype-TYPE label for each of the 10 TMNT archetypes from the redesigned-v4 re-run (`tmt_..._20260612T143713Z.json`). Comparing your labels against the model's resolves the ship-vs-tune call from ground truth instead of the WB case alone (D10c-2 §4).

> **STATUS (2026-06-12) — superseded as the canonical label store.** The authoritative TMNT type labels now live in `profiler/acceptance_manifest.json` → `reference_labels_by_color_pair`, keyed by **color pair** (robust to the run-to-run archetype *name* drift that makes the name-keyed fill-in fields below fragile). The labels themselves are recorded in `phase_10c_decisions.md` D10c-3. This sheet is retained as the **human-readable record** of the original 10-archetype labeling exercise; the blank fill-in fields below are intentionally left as-is — refer to the manifest for the canonical, name-drift-proof labels.

**How to fill:** for each archetype put your label in **`YOUR TYPE`** — one of:
`synergy-payoff · spell-velocity · aggro · control · midrange · combo · novel`
Use **`novel`** if it fits none of the six anchored types (a genuinely new game-plan family). Add a one-line note if you're uncertain or if your confidence is low/medium (that itself is data on whether the model's `medium` parking is honest).

---

## ⚠ The one adjudication that decides this — the Disappear/Sneak family

TMNT has two set-signature synergy mechanics: **Sneak** (return an unblocked attacker to hand → re-trigger ETBs) and **Disappear** ("if a permanent left the battlefield under your control this turn"). **Five** archetypes are built on them (WU, WB, UB, BR, BG), yet the model labeled them `midrange / aggro`, **not** `synergy-payoff` — while it *did* call the +1/+1-counter and artifact engines `synergy-payoff` (WG, UR, UG).

That asymmetry is the whole question:
- If Sneak/Disappear value engines are, in your lived experience, **just midrange/aggro with a synergy flavor** → the model's labels are defensible → **ship** (instrument validated; 0-novel correct for TMNT).
- If they're a **distinct synergy-payoff family** (same category as the counter/artifact engines the model *did* tag) → the model was **inconsistent at `medium` confidence** → real W2 force-fit gap → **tune**.
- If "Disappear" is genuinely **novel** (no anchor fits) → the model should have said `novel` and didn't → **tune**.

Your call on these five is the highest-signal input on the page.

---

## The 10 archetypes

### 1. WU Sneak Blink
- **Model:** `midrange` / type-conf **medium** / id-conf medium / removal 3.0
- **Anchors:** Don & Leo, Problem Solvers, Donatello, Gadget Master, Prehistoric Pet
- **Mechanic:** Sneak (return unblocked attackers to hand) + Don & Leo end-step blink to repeatedly retrigger ETBs and Disappear. Value via card draw, removal ETBs, tokens.
- **YOUR TYPE:** ____________  · note: __________________________

### 2. WB Ninja Ambush  *(the original "silent error" case)*
- **Model:** `aggro` / type-conf **medium** / id-conf high / removal 4.5
- **Anchors:** Dark Leo & Shredder, Splinter, Radical Rat, Hamato Yoshi, Karai, Quintessential Katana
- **Mechanic:** Ninja tribal with Sneak tempo. Ninjas sneak in during combat (return attackers to hand), triggering ETB removal, tokens, Disappear. Splinter lords pump; Dark Leo & Shredder grants deathtouch + makes Ninja tokens.
- **YOUR TYPE:** ____________  · note: __________________________

### 3. WR Alliance Aggro
- **Model:** `aggro` / type-conf **high** / id-conf high / removal 3.5
- **Anchors:** The Neutrinos, Sally Pride, Lioness Leader, Raph & Leo, Sibling Rivals
- **Mechanic:** Alliance triggers on "whenever another creature enters" for counters/damage/keywords; token generators feed it; go-wide aggro that snowballs via repeated ETBs.
- **YOUR TYPE:** ____________  · note: __________________________

### 4. WG Counter Synergy
- **Model:** `synergy-payoff` / type-conf **high** / id-conf high / removal 2.0
- **Anchors:** Mikey & Leo, Chaos & Order, Agent Bishop, Man in Black, Leader's Talent, Michelangelo
- **Mechanic:** +1/+1 counter synergy via Mutagen tokens; Mikey & Leo draws on counter placement; Weirdness to 11 doubles counters. Grow-over-time.
- **YOUR TYPE:** ____________  · note: __________________________

### 5. UB Disappear Value  *(D-4's "likely silent inconsistency" — was 5.0 uncapped)*
- **Model:** `midrange` / type-conf **medium** / id-conf high / removal 5.0
- **Anchors:** Krang & Shredder, Ninja Teen, Rat King, Verminister, Super Shredder
- **Mechanic:** Disappear triggers generate tokens/scry/free spells via Krang & Shredder; Sneak + bounce enable Disappear. "Control-oriented value engine."
- **YOUR TYPE:** ____________  · note: __________________________

### 6. UR Artifact Synergy
- **Model:** `synergy-payoff` / type-conf **high** / id-conf high / removal 1.5
- **Anchors:** Baxter Stockman, Does Machines, Donatello Mutant Mechanic, Ravenous Robots, Don & Raph
- **Mechanic:** Artifact-matters: Robot tokens on artifact casts, artifact-creature lords, animate artifacts. Robots/Equipment/Food all count.
- **YOUR TYPE:** ____________  · note: __________________________

### 7. UG Mutagen Counters
- **Model:** `synergy-payoff` / type-conf **high** / id-conf high / removal 1.5
- **Anchors:** Genghis Frog, Ray Fillet, Michelangelo Weirdness to 11, Mikey & Don, Venus
- **Mechanic:** Create Mutagen tokens (sac for +1/+1 counter); Weirdness to 11 doubles; Ray Fillet converts counters to draw. Counter-engine.
- **YOUR TYPE:** ____________  · note: __________________________

### 8. BR Disappear Aggro
- **Model:** `aggro` / type-conf **medium** / id-conf medium / removal 5.0
- **Anchors:** Super Shredder, Ninja Teen, Tokka & Rahzar, Terrible Twos, Shredder's Armor
- **Mechanic:** Aggressive creatures + Disappear value. Super Shredder grows when any permanent leaves; sac outlets enable Disappear while providing removal. *(removal 5.0 is high for an aggro label — worth your eye.)*
- **YOUR TYPE:** ____________  · note: __________________________

### 9. BG Disappear Midrange
- **Model:** `midrange` / type-conf **medium** / id-conf high / removal 4.0
- **Anchors:** Pizza Face, Gastromancer, The Last Ronin, Tainted Treats, Lord Dregg
- **Mechanic:** Disappear via Food-token sac + creature deaths + Sneak; Pizza Face adds 3 counters on Disappear; Food provides fodder + lifegain. "Midrange value grinding." *(This is the closest analog to last run's BG Disappear Food, which was tagged synergy-payoff.)*
- **YOUR TYPE:** ____________  · note: __________________________

### 10. RG Stompy Midrange
- **Model:** `midrange` / type-conf **medium** / id-conf medium / removal 2.5
- **Anchors:** Raph & Mikey, Troublemakers, Slash, Reptile Rampager, Groundchuck & Dirtbag
- **Mechanic:** Big creatures + Alliance triggers + Mutagen growth; ramp into top-end via Groundchuck & Dirtbag.
- **YOUR TYPE:** ____________  · note: __________________________

---

## Reading the result (what your labels will tell us)

- **Agreement high + you label the 5 Sneak/Disappear archetypes midrange/aggro** → model is right, **0-novel is correct for TMNT**, §5.2 was mis-specified (it assumed WB=novel). → **Ship:** re-spec §5.2 to "10/10 structured visibility (PASS) + type-accuracy ≥ [your threshold]"; defer the novel-branch test to Marvel.
- **You label the Sneak/Disappear cluster `synergy-payoff` (or `novel`) but the model said midrange/aggro at `medium`** → confirmed **force-fit at medium**; the safety net (Trigger 7 = novel|low) misses it. → **Tune:** extend Trigger 7 to fire on `medium` type-conf, or recalibrate the novel branch. Targeted follow-up brief, not a merge.
- **Either way:** the novel branch itself is **not** validated by TMNT (it never fired; TMNT may simply lack a true-novel type). Its real test is **Marvel**.

**Note on `medium`:** the model put 6/10 at `medium` type-confidence and never used `low`. If your read is that several of those should be *low* (you'd want a human to look), that's independent evidence the model under-expresses uncertainty — which argues for widening the forced flag regardless of the novel question.
