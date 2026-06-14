# Grok Review Request — Marvel (msh) Archetype Type Validation

**Purpose:** domain spot-check on whether The Oracle's six archetype **type-families** cleanly bucket Marvel Super Heroes (`msh`) sealed, and whether the **synergy-payoff** calls (which suppress a deck's removal count) are right. Per AI-tool governance: this is a bounded MTG-domain consultation; **Anthony is the Rule-4 tiebreaker**, Grok triangulates. Output feeds the post-Marvel N=2 type-accuracy check (not a live build).

**Important framing for Grok:** Marvel Super Heroes is **not released yet** (street date 2026-06-26) — neither you nor we have played it. Reason from **our card list** (below) + general sealed-archetype norms, and **flag where you're uncertain or extrapolating** rather than forcing a confident answer. We specifically want disagreement where you see it.

## Data sources — USE THESE FILES ONLY; do NOT web-scrape

Marvel is unreleased, so web spoiler dumps are incomplete/placeholder **and are a different card universe than ours.** Our pool is exactly **314 cards** = msh main set (256 nonland) + the **60-card MSH Source Material** slice of `mar` (58 after oracle_id dedup), **excluding** the 40 Spider-Man Source Material (a different set's bonus sheet). For any card fact — oracle text, what removal actually exists in a color, whether a card is even in the pool — use **only** these repo files, not the web:

- `marvel_archetype_type_grok_review_request_2026-06-14.md` — this request.
- `phase_10a_profiler_outputs/msh_claude_opus_4_6_20260614T150313Z.json` — the profiler output (archetypes, summaries, anchor cards, per-card `card_assignments`).
- `msh_pool_314_for_review.json` — **the authoritative card universe**: the exact 314 cards the profiler ingested, with `oracle_text`, `mana_cost`, `type_line`, `rarity`, `source` (main vs bonus_sheet), and `base_quality_score`.

If a card isn't in these files, treat it as **not in our pool**. Do not pull Marvel card data from the web — it won't match. **State which files you read.** (Scope: read these files, not the rest of the repo — this is a bounded domain spot-check, not a full-project review.)

---

## How the type drives a number (why this matters)

The Oracle classifies each 2-color sealed archetype into one of six type-families — **synergy-payoff, spell-velocity, aggro, control, midrange, combo** (plus a `novel` branch when none fit). The type imposes a **removal-density "build-priority ceiling":** e.g. a **synergy-payoff** deck is capped low on removal (~2.5) on the theory that it wants its slots for payoff *enablers* over interaction; an **aggro/midrange** deck is allowed more. So a type call is also a *removal-count* call. For Marvel the profiler typed all 10 two-color pairs — **0 novel, 9/10 at "high" confidence** — and four came back **synergy-payoff** with removal cut to ~2.0.

## The 10 archetypes (profiler output, msh, Opus)

| Pair | Archetype | Type (conf) | Removal | One-line identity |
|---|---|---|---|---|
| WU | Second Draw Value | synergy-payoff (high) | 2.5 | "draw your 2nd card each turn" payoffs (King T'Challa, Kid Loki, Jane Foster flicker) |
| WB | Equipment Valor | aggro (high) | 4.5 | Equipment voltron + attacks-alone payoffs (Winter Soldier, Cap's Shield) |
| WR | Prowess Spellslinger | spell-velocity (high) | 3.0 | prowess creatures grow per noncreature spell (Thor Odinson, Kree Commandos) |
| WG | Hero Counters | midrange (high) | 2.5 | Hero tribal + +1/+1 counters (Black Panther, Storm) |
| **UB** | **Villain Connive** | **synergy-payoff (high)** | **2.0** | Villain tribal, connive engine + 2nd-card payoffs (Baron Strucker, Kang, Leader) |
| UR | Artifacts Matter | synergy-payoff (high) | 2.0 | Iron Man artifact synergy, Treasure/Equipment density |
| UG | Counters and Tokens | synergy-payoff (high) | 2.0 | Ant-Man: +1/+1 counters → Insect tokens (Doc Samson doubling) |
| BR | Villain Aggro | aggro (high) | 4.5 | Villain 2/1-menace token aggro (Madame Hydra, Crossbones) |
| BG | Graveyard Midrange | midrange (high) | 4.5 | "2+ creatures in GY" payoffs + sacrifice (Killmonger, Serpent Society) |
| RG | Power-up Beatdown | midrange (**medium**) | 2.5 | cheap "power-up" creatures + fight-as-removal (Hulk, Shang-Chi) |

## Questions

1. **Bucketing.** Do the six type-families cleanly cover these 10, or does any archetype need its own treatment (a distinct family / special handling)? (We have a `novel` escape hatch that did **not** fire here — agree it shouldn't?)

2. **The four synergy-payoff calls (WU, UB, UR, UG).** For each: is it a **dedicated build-around payoff engine** (correctly wants its slots for enablers, so genuinely low removal ~2), or a **value-grind midrange** that in practice wants 4–6 removal? Where's the line for Marvel specifically?

3. **UB Villain Connive — the sharpest case.** The synergy-payoff ceiling cut UB's removal from a 6.0 color-prior to **2.0**. UB has the format's deepest removal. Even granting connive is the engine, does a UB connive deck really run only ~2 removal in sealed, or does its black removal access mean it wants 3–4 *and* the payoffs? (We're probing whether the uniform synergy-payoff ceiling should be **color-pair-aware** — i.e. an archetype-specific removal floor, currently deferred.)

4. **Over-application check.** Is **4 of 10** archetypes being synergy-payoff plausible for a set this synergy-dense, or does it read as the model over-applying the label at high confidence?

5. **Anything your read flags** that our types miss — an archetype you'd type differently, or a removal level that looks off.

---

*Return format:* per-archetype agree/disagree on the type + a one-line why, an explicit verdict on UB, and a flag on any answer you're extrapolating on (pre-release). Anthony reconciles + makes the final call.
