# The Oracle — Mode A Demo: Friend Session Kit
*Drafted 2026-06-26. Working doc (keep — not disposable). Mode of delivery: **you drive, they react** (screen-share or sit-together).*

## 0. What this kit is for

Turn 3–4 driven demo sessions into structured signal that decides, in your priority order:

1. **Would they actually use it** — the core value prop, before any v2 polish.
2. **Which v2 to build next** — Stage-4 manabase vs. real rationale layer vs. Mode-B/signals vs. React UI, all competing for the same build time.
3. **Are the picks trustworthy** — ranked #3 for the product call, but every disagreement is a **lived anchor** the pipeline is bottlenecked on, so it pays in regardless.

The entire design fights one thing: **friends are nice.** A polite "yeah I'd use this" is the default answer and it's worthless. Everything below converts politeness into something concrete or throws it away.

---

## 1. Pre-flight (before anyone is watching)

- **Run from your MAIN checkout**, not a worktree — so `.env` + the warm LLM cache are present and scores match the calibrated pipeline. From a bare worktree, low-confidence cards fall back to rules scores; picks stay stable but magnitudes drift, and you don't want a friend scrutinizing a viability number that's off.
- **Merge the Pool_3 flip to master first.** Right now `master` is two commits behind `pool3-label-flip`. If you demo off stale master, Pool_3 shows as **BG Witherbloom** instead of **RW Lorehold** — wrong data in front of a friend. Fix (clean fast-forward):
  ```
  git -C C:\dev\the-oracle-mtg checkout master
  git -C C:\dev\the-oracle-mtg merge --ff-only pool3-label-flip
  git -C C:\dev\the-oracle-mtg push origin master
  ```
- **Confirm green:** `python tests/test_orchestrator.py` (GATE PASS) and `python -m demo.test_smoke` (4/4 — passed cold here on 2026-06-26).
- **Start AND pre-warm the server.** Hit one preset build yourself before they're watching so the ~176MB index is loaded. A 10-second spinner on the first friend-facing build kills the first impression.
- **Have a real pool ready to paste** — ideally one the friend in front of you actually played, or one you both remember. The paste moment is where "would I use it" stops being hypothetical.

---

## 2. The anti-bias protocol (you are the biggest threat to this data)

1. **Show the build BEFORE the why.** Let them react to the 23 cards cold. If you explain the reasoning first, you've handed them the answer and they'll nod along.
2. **Don't defend the pick.** When they question a card, write down the disagreement — don't argue the tool was right. Every "I'd never play that" is worth more than a compliment.
3. **Don't pre-narrate quality.** Not "watch how good this is." Just "here's what it picked — what do you think?"
4. **Vary the pools.** Presets skew **2× BW Silverquill, 3× RW Lorehold, 1× RU Prismari.** Don't run three Lorehold pools back-to-back or the tool looks like it only knows one deck. Suggested order: a BW (Pool_1) → an RW (Pool_3 or 4) → the **Prismari (Pool_5)** for contrast → then paste a live pool.

---

## 3. Run-of-show (per friend, ~15–20 min)

**A. Cold open — no explanation.** "Here's a sealed pool; the tool's about to tell me what to build." Build a preset. *Before revealing the why:* "If this were your pool, would you build these colors / this archetype?" → capture the cold guess (Tier-3).

**B. Reveal the deck.** Let them scan the 23. Capture every per-card disagreement as it comes (Tier-3).

**C. Reveal the why + manabase stub + alternatives.** Now ask which of these layers they'd want *more* of (sets up Tier-2).

**D. The paste moment.** Paste a pool *they* know. Same A→C sequence. Highest-signal moment for Tier-1 — they have real context to judge against.

**E. Exit questions (Tier-1).** The ones that actually decide things. Below.

---

## 4. The question set (priority-ordered)

### Tier 1 — Would they use it *(your #1)*
Never ask "would you use this?" — you'll get a yes. Ask:

- **Last-event delta:** "Walk me through how you built your deck at your *last* sealed event. Would this have changed any of those decisions?" → reveals real workflow and the real delta.
- **The blocking gap:** "What's the *one* thing missing that would stop you reaching for this at your next event?" → forces a concrete blocker, not a vibe.
- **The commitment test:** "Next sealed event you play — can I sit with you and run your pool through this first?" A yes you can *put on a calendar* is real signal. A yes you can't schedule is politeness.
- **The substitution test:** "What do you use today — gut, a tier list, a streamer, nothing? Is this better or worse than that, and where?"

### Tier 2 — Which v2 to build next *(your #2)*
They don't know your internal terms. Translate to concrete upgrades, then **force a rank** — don't let them approve all four:

| What you say to them | What it actually is | vs. today |
|---|---|---|
| "Tell me *why*, card by card" | Real rationale layer | one-line summary now |
| "Give me the *real* mana base" | Stage 4 manabase | naive 17-basic split now |
| "Let me explore / tweak other builds" | Mode B + signals | single locked build now |
| "Make it look + feel like a real app" | React UI | thin hand-built page now |

Closing question: **"If I could build only ONE of these before you'd actually use it, which?"** Record a forced 1st and 2nd. If everything's a yes, you've learned nothing — push until they choose.

### Tier 3 — Are the picks trustworthy *(your #3, but feeds the pipeline)*
Captured *continuously* during B/C, not as a separate interview. For every disagreement: **which card (in or out?) → what they'd play instead → why** (curve / power / synergy / colors / removal). These rows **are lived anchors** — even if no UI ever ships, they refine Stage 2/3. Log them rigorously.

---

## 5. Capture sheet — copy one block per friend per pool

```
FRIEND: Joe   DATE: 6/26/2026   POOL: [ preset: random | pasted: Deck — 23 spells
Creature (19)
Bogwater Lumaret
Melancholic Poet
Mindful Biomancer
Shattered Acolyte
2× Stone Docent
2× Abigale, Poet Laureate
Imperious Inkmage
2× Pest Mascot
Topiary Lecturer
2× Ulna Alley Shopkeep
Hungry Graffalon
Pestbrood Sloth
2× Summoned Dromedary
Tenured Concocter
Planeswalker (1)
Professor Dellian Fel
Instant (2)
Silverquill Charm
Efflorescence
Sorcery (1)
End of the Hunt

Manabase stub — 17 lands
WPlains ×5 BSwamp ×7 GForest ×5

Cards not chosen — 55 (the pool minus the 23)
In your colors (19)
Shattered Sanctum
Skycoach Waypoint
Dig Site Inventory
Graduation Day
2× Masterful Flourish
Oracle's Restoration
Studious First-Year // Rampant Growth
Environmental Scientist
Teacher's Pest
Adventurous Eater // Have a Bite
Chelonian Tackle
Grapple with Death
Potioner's Trove
Render Speechless
2× Rancorous Archaic
Stirring Honormancer
Sundering Archaic
Off-color / other (36)
Paradox Gardens
Spectacle Summit
Exhibition Tidecaller
2× Banishing Betrayal
2× Choreographed Sparks
Cuboid Colony
2× Hydro-Channeler
2× Molten Note
Pterafractyl
Pursue the Past
Tome Blast
Elemental Mascot
Paradox Surveyor
Quick Study
Strife Scholar // Awaken the Ages
Suspend Aggression
2× Unsubtle Mockery
Resonating Lute
2× Run Behind
Spellbook Seeker // Careful Study
Stadium Tidalmage
2× Startled Relic Sloth
Tackle Artist
Tam, Observant Sequencer // Deep Sight
Wilt in the Heat
Muse's Encouragement
Homesickness
Visionary's Dance
Wisdom of Ages]

TOOL OUTPUT
  colors/splash: BG + W   archetype: SOS Witherbloom Lifegain   viability: 8.33   confidence: low

COLD PRE-REVEAL GUESS (before they saw the "why")
  their colors/archetype: BG + W   agreed with tool? [ Y ]

DECK DISAGREEMENTS  (Tier 3 — these become pipeline anchors)
  card                  | in/out | they'd play instead   | reason (curve/power/synergy/colors/removal)
  ----------------------|--------|-----------------------|--------------------------------------------
  Shattered Sanctum_____|in______|_______________________|Rare dual land that covers two of the colors in the deck. Swap a basic black land for this.
  ______________________|________|_______________________|____________________________________________
  ______________________|________|_______________________|____________________________________________

TIER 1 — would they use it
  last-event delta:    arrived at essentially the same deck as would have without the tool. There are a one or two cards that were left out that I would have been on the fence about, but overall the tools output would have saved the time of thinking through the 95% of the deck that I would have arrived on anyway.
  missing blocker:     I enjoy deckbuilding and if I wasn't pushed for time I prefer to think through the process on my own.
  commitment:          [ Y-scheduled for next Arena sealed event ]
  substitutes for:     [ streamer | tier list ]   better/worse: better

TIER 2 — forced rank (which v2 first):   1st Explore / tweak builds  2nd Also see alternative builds   3rd Force pick colors to fit deck to, and/or cards that I want included

VERBATIM QUOTE WORTH KEEPING: "ability to explore and tweak builds"

ANCHOR CANDIDATES FLAGGED (disagreements to promote to the pipeline): Only significant disagreement is the inclusion of Shattered Sanctum over a basic land. Would have considered using Studious First-Year for mana fixing or Potioner's Trove for mana fixing and lifegain support. Red had strong removal, but seemingly weak creature spells, I would have liked the ability to choose the removal and see what the tool would have suggested to build around it.
```

---

## 6. After the sessions — turning it into decisions

- **Tier 1 is the gate.** If **≥ half** give a *schedulable* commitment, the value prop holds — proceed to v2. If they're all vague yeses, the honest read is the core loop isn't compelling yet, and a prettier UI won't fix that. Don't skip this read because it's the uncomfortable one.
- **Tier 2 picks the v2.** Tally the forced #1s; the modal answer is your next build. Resist building the one *you* find most interesting over the one they ranked.
- **Tier 3 feeds the pipeline.** Collect the flagged anchor candidates and hand them to a future Stage-2 session — the disagreement rows map onto the per-pool expected-label format already used in `stage2_anchor_pools.json` / the holdout test. These accrue value independent of the UI track.
- **The trap to watch:** a friend who lights up at the UI-polish question (Tier-2) but gives a vague Tier-1 commitment is telling you "fun toy," not "tool I'll use." **Weight Tier-1 commitments above Tier-2 enthusiasm** every time.

---

## 7. Known rough edges — get ahead of them so they don't derail a session

- **Non-SOS pasted pools** run, but quality is only as good as that set's calibration — strongest on SOS. If a friend pastes a non-calibrated pool and the build looks off, note the set and move on; it's not a pick-quality failure.
- **The manabase is a naive 17-basic split** — a friend *will* notice it isn't real mana. That's on-label; it's literally Tier-2 option #2. Let them want it rather than apologizing for it.
- **Splash builds** surface a "splash — verify mana" flag — expect a mana question; redirect it into Tier-2.
- **Confidence is a heuristic** off the #1→#2 viability gap, not a calibrated band. Don't oversell the number.
