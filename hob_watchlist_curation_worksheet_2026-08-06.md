# HOB Revival Watchlist — Curation Worksheet

**Date:** 2026-08-06 · **Owner:** Anthony (lived read, Rule-4) + Grok (spoiler-aware domain pass) + Cowork (facilitation/structure). **Feeds:** `hob_prereg_2026-08-06.md` §B. **Target:** ranked **~10–15** old cards HOB genuinely revives.

---

## 0. Provenance + trust caveat (read first)

The A2 raw list (`revival_hob.json`, 16,475 candidates) is a **generator, not a ranker** — Code confirmed str is ~98.6% complement-driven and ~0.95-correlated with the *count* of contributing new cards, so it measures **graph connectivity, not revival** (the earned-negative). Two hard limits shape how we use it:

1. **The top of the list is mostly noise.** It surfaces cards that are synergistic with *everything* (Aristocrats/Tokens Commander hubs), not cards HOB specifically revives. See §A — my first pass cuts nearly all of the top-20.
2. **The best HOB revivals may not be on the list at all.** Only the 24 archetype themes on disk are visible; HOB's *new* mechanics (**Storied, Amass, Ferocious**) have **no theme**, so a genuine revival through those mechanics is **invisible to v1**. So curation is **mostly additive from domain knowledge** (§B), using the tool as a weak prior — not "filter the tool's list."

> **⚠️ Dependency on the A1 audit:** the parser sweep found `revival_extractor.py:245` uses a line-iterator. Code cited whole-file `json.load` for the extractor, and the 18,584-touched / 16,475-filtered counts look like the full in-graph universe (not a truncated read) — but **confirm the extractor read the complete universe before we trust even the generator role.** If it silently truncated, regenerate before curating.

---

## 1. Method (4 steps)

1. **Cut connectivity-noise.** Drop cards that are "always synergistic" regardless of set — generic Aristocrats/Tokens/Commander payoffs and known graph hubs. A revival needs a *specific* new HOB card creating *new* support, not a hub lighting up because the graph is dense there.
2. **Add tool-invisible HOB-mechanic revivals (§B — the main event).** Reason forward from HOB's actual support cards + new mechanics to the old cards they enable. This is where the real watchlist comes from.
3. **Apply the frozen universe filters** (`hob_prereg` §A): eternal-playable (Modern/Pioneer/Commander/Legacy/Vintage), first paper printing ≥ 2 yrs, `usd` < $3, present in a synergy graph, **exclude any card reprinted in HOB** (B-reprint).
4. **Rank to ~10–15** by conviction that HOB's *mechanical* support (not collector demand) will move the price.

**Curation principles (cold):**
- **Favor Modern/Pioneer revivals over Commander-only.** Hobbit is a *licensed* set → collector demand is the confounder, and Commander is where that demand is strongest. A Modern/Pioneer revival isolates the *mechanical* signal we're actually testing; a Commander-only hub is where signal and collector-noise are most tangled. The A2 top-20 skews hard `cmd` — a reason to distrust it, not lean on it.
- **A hub that's cheap and playable can still be a real revival** — don't cut purely on "it's a hub"; cut when the support isn't *new* or *HOB-specific*.
- This is the **non-kill-eligible dry run** — the goal is to exercise the protocol and get a defensible list, not perfection. Reality Fracture (Oct 2) is the decisive run.

---

## 2. Section A — first-pass triage of the A2 top-20 (Cowork, from card identity)

Cut/keep is my read on *whether the card is HOB-specific revival vs generic connectivity*; Anthony/Grok override freely.

| # | Card | $ | Read | Disposition |
|---|---|---|---|---|
| 1 | Lord Dregg, Insect Invader | 0.15 | Named the #1 graph hub in the extractor's own earned-negative report — pure connectivity | **CUT** |
| 2 | Ghave, Guru of Spores | 1.13 | Classic Commander aristocrats hub; cmd-only; collector-confounded | **CUT** |
| 3 | Ninja Teen | 1.14 | Tokens hub | **CUT** |
| 4 | Cauldron of Essence | 2.67 | Generic aristocrats; also near the $3 ceiling | **CUT** |
| 5 | King Darien XLVIII | 0.56 | Generic go-wide tokens payoff | **CUT** |
| 6 | Cabaretti Charm | 0.18 | Generic tokens | **CUT** |
| 7 | Gnawing Crescendo | 0.20 | Generic tokens/aristocrats | **CUT** |
| 8 | Suki, Courageous Rescuer | 0.32 | Tokens | **CUT** |
| 9 | Kavaron, Memorial World | 0.99 | Tokens land | **CUT** |
| 10 | Fallen Ideal | 0.34 | Voltron aura — *possible* WR-Dwarves-Equipment adjacency, but it's an aura not equipment | **WEAK / verify** |
| 11–20 | Shilgengar · Esper Origins · Thalia's Geistcaller · Trading Post · Xavier Sal · Phabine · Hidden Stockpile · Ethereal Absolution · Rat King · Krenko Baron | 0.25–2.09 | Aristocrats/Tokens Commander payoffs — connectivity | **CUT (mostly)** |

**Net:** essentially the entire top-20 is connectivity noise. That's not a failure of the run — it's the earned-negative doing exactly what we predicted. **The watchlist will come from §B, not from here.** (Do still skim the top ~200 in `revival_hob.json` for any card whose *contributing HOB card* is a specific new mechanic piece rather than a generic payoff — those are the rare true positives buried in the list.)

---

## 3. Section B — HOB-mechanic revival brainstorm (Anthony + Grok — the real watchlist)

Reason forward: **HOB support card → the old card it newly enables → is it cheap/old/eternal-playable?** Named HOB producers from the A2 run to start from: **Stone-Giant of High Pass, The Sackville-Bagginses, Fíli the Pathfinder, Smaug, Dáin Ironfoot** (+ whatever Grok's spoiler-aware pass adds).

| HOB mechanic / theme | Representative HOB support | Old cards it could revive (fill) | Format | $ | Notes |
|---|---|---|---|---|---|
| **Amass** (RB Goblins — one big threat) | «fill» | «Army/amass payoffs, sac-fodder, +1/+1 counter engines» | Mod/Pio? | | counter-engine adjacency |
| **Ferocious** (BG — power 4+ matters) | «fill» | «old power-matters / big-creature payoffs» | Mod/Pio? | | |
| **Storied** (WR Dwarves — Equipment) | «fill» | «old Equipment / artifact-count / historic payoffs» | Mod/Pio? | | |
| **Landfall** (GU Elves — ramp) | «fill» | «old landfall / lands-matter payoffs» | Mod/Pio? | | |
| **Humans** (WU) | «fill» | «old Human tribal payoffs» | Pio/Mod? | | |
| **Chase singles** (Smaug / Dáin / etc.) | «named» | «what specific old card does each enable?» | | | |

Guidance while filling: prefer entries where the support is **new and specific**, the payoff is **eternal-playable outside Commander**, and the card is **currently cheap** (the whole thesis is "cheap old card the market hasn't repriced yet"). Exclude anything HOB reprinted (B-reprint).

---

## 4. Section C — final watchlist (fill → copy into `hob_prereg` §B)

| # | Old card | oracle_id | HOB support card(s) | Rationale | Format | $ @ t0 | Conviction |
|---|---|---|---|---|---|---|---|
| 1 | «fill» | | | | | | |
| … | | | | | | | |

**Threshold pairing:** the joint REL∧ABS hit thresholds come from A1's power table (blocked pending the `load_first_printing` fix). Do not freeze §D of the pre-reg until that grid is in hand.
