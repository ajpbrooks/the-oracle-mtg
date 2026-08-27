# HOB Revival Watchlist — Curation Worksheet (RE-ANCHORED, rev. B)

**Supersedes:** `hob_watchlist_curation_worksheet_2026-08-06.md` (never filled) and rev. A of this file.
**Date:** 2026-08-15 · **Owner:** Anthony · **Support:** Code (mechanical generation), Grok (domain spot-check), Cowork (structure).
**Feeds:** `hob_prereg_2026-08-15.md` §B · **Target:** ranked **10–15** old cards HOB genuinely revives.
**Rev. B changes:** Section B reframed from *judgment* to *observation*; candidate generation moved to Code; the mispricing column promoted to the centre of the exercise. Rationale: `hob_agentic_curation_proposal_review_2026-08-15.md` §6.

This is the "set/card evaluation template." It is the only artifact blocking Commit 1, and it is the one that decays every day it stays open.

---

## 0. Read this before anything else — what you are and aren't being asked to do

**You are not being asked to be a good Limited player.** Rev. A implicitly was, and that was a design error on my part, not a shortcoming on yours.

Split the work by where the expertise actually is:

| Task | Owner | Why |
|---|---|---|
| Generate candidate HOB→old-card links | **Code** (oracle text, keywords, types, synergy graph, Scryfall legality) | Structural. No Limited skill involved. |
| Report what happened in your games | **You, as a witness** | An average player is a completely reliable witness. Skill variance attacks *evaluation*, barely touches *observation*. |
| Veto implausible links | **You + Grok** | Cheap, and you only need to recognise wrong, not generate right. |
| **Say why the market hasn't priced it** | **You** | See below. |
| Final conviction ranking + lock | **You (Rule 4)** | |

**The column that decides whether this run has any edge is "why hasn't the market priced this yet?" — and it is not a Magic question.** It is a market-efficiency question, asked of someone with an MBA in finance and ten-plus years trading futures. That is your strongest contribution to this project and it is the one you're least likely to count as a contribution. A card with a great synergy story and a weak answer in that column is a false positive; the reverse is often the real find.

**Three constraints are non-negotiable:**

1. **Exclusion rule.** Any card that already cleared 50% ∧ $0.25 between 08-06 and 08-15 (97 cards, measured) is **barred**. If you think one still has upside, it goes in the pre-reg's **B-obvious** basket, not the watchlist.
2. **You are testing the second wave.** The spoiler/prerelease pop already happened. Curate for what the Standard metagame reprices over the next three weeks, not what spikes on spoiler day.
3. **Do not look at recent price movement while filling Sections A–C.** Mechanics first, prices last (Section D). This ordering is the only thing protecting the run.

---

## 1. Provenance + trust caveat on the generator

`revival_hob.json` (16,475 candidates from `revival_extractor.py`) is a **generator, not a ranker** — the earned negative (2026-07-18) established its score is ~98.6% complement-driven and ~0.95-correlated with the raw count of contributing new cards. It measures **connectivity, not revival**.

1. **The top of the list is noise** — cards synergistic with everything (Aristocrats/Tokens Commander hubs). The 08-06 triage cut essentially the entire top-20 on that basis.
2. **The best HOB revivals may not appear on it at all.** Only the 24 archetype themes on disk are visible; HOB's *new* mechanics have no theme, so revivals through them are invisible to v1.

> **Open verification carried from 08-06:** the parser sweep flagged `revival_extractor.py:245` using a line-iterator while Code cited whole-file `json.load`. Confirm the extractor read the complete universe before trusting even the generator role. If it truncated, regenerate before curating.

**On 17lands / Untapped data (rev. B ruling).** Statistical Limited performance is **not** the seed for this run — it measures power inside HOB's draft environment, which is not directional evidence about old-card revival, and the Standard bridge data won't be meaningful until after `t1`. Full reasoning: review doc R1–R4. It may be used as an **optional, low-weight tiebreaker between two candidates you already believe in** — and if used at all, log which candidates it touched in Section D, because §B's generation method is itself a pre-registered parameter.

---

## 2. Section A — HOB mechanic inventory (CONFIRM FROM PLAY — discrepancy flagged)

Sources disagree and I have not resolved it. **Your drafts settle this.**

| Mechanic | Source | In `PROJECT_STATE` (08-06)? | Public set guides? | Confirm |
|---|---|---|---|---|
| **Storied** — permanent gains a bonus ability once you control it plus three artifacts / legendary permanents / Sagas | new | ✅ | ✅ | `«y/n»` |
| **Amass** — returning, building Goblin armies | returning | ✅ | ✅ | `«y/n»` |
| **Ferocious** — power 4+ matters | ? | ✅ | ✗ | `«y/n — real, or imported from elsewhere?»` |
| **Recruit** — loot, then make a 1/1 Human Soldier if you discarded a nonland | new | ✗ | ✅ | `«y/n»` |
| **Hone counters** — on Equipment, +1/+0 to equipped creature | new | ✗ | ✅ | `«y/n»` |
| **Adventure** | returning | ✗ | ✅ | `«y/n»` |

**Guild map to confirm** (from the 08-06 structural read — the same claim feeding the sealed-reopen question):

| Pair | Claimed identity | Confirm | What it actually played like |
|---|---|---|---|
| WU | Humans | `«y/n»` | `«fill»` |
| WR | Dwarves + Storied | `«y/n»` | `«fill»` |
| GU | Elves + landfall | `«y/n»` | `«fill»` |
| RB | Goblins + Amass | `«y/n»` | `«fill»` |
| BG | Ferocious | `«y/n»` | `«fill»` |

*(Fill once, used twice — this is also the raw input to the HOB set-classification / sealed-reopen question.)*

---

## 3. Section B — witness report (NOT an evaluation)

**Answer as an observer of events, not as a judge of card quality.** "I don't know if it's good" is a fine answer to any of these; "here's what I saw happen" is what's being asked. Short answers are fine — three sentences each beats an essay.

1. **Which HOB cards did you see win a game more or less on their own?** Not "which are best" — which ones did you watch end games. `«fill»`
2. **Which mechanic showed up in the decks that beat you?** You don't need to rate it. Just name what kept happening. `«fill»`
3. **Which mechanic did you see people build around and then lose with anyway?** These are the false-positive traps — the "obvious" revivals attached to them should be actively excluded. `«fill»`
4. **Did you ever wish you had a specific card from an older set while playing a HOB deck?** Even a vague one ("something that makes tokens cheaper"). This is the closest thing to a direct read of the thesis, and it does not require being good at the game. `«fill»`
5. **Which guild pair did you see winning most often?** Count of what you observed, not an assessment. `«fill»`
6. **What surprised you?** Anything that didn't play the way the card text reads. Surprise is exactly what constructed players discover in weeks two and three — the second wave this run is testing. `«fill»`

---

## 4. Section C — mechanically generated candidates (Code fills, you cull)

**Code produces this table** from HOB oracle text + keyword/type overlap + the synergy graph + Scryfall legality — no Limited skill, no new data source, all assets already in the repo. Your job is the last two columns.

| # | HOB support card | Old card it newly enables | Mechanical link (from oracle text) | Format where it matters | **Keep / veto** | **Why the market hasn't priced it** |
|---|---|---|---|---|---|---|
| 1 | `«Code»` | `«Code»` | `«Code»` | `«Code»` | `«you»` | `«you — the load-bearing column»` |
| … | | | | | | |

**Culling principles (cold):**

- **Favour Modern/Pioneer revivals over Commander-only.** HOB is licensed → collector demand is the confounder, and Commander is where that demand concentrates. Modern/Pioneer isolates the mechanical signal.
- **Tribal is this set's trap.** Elf/Goblin/Dwarf payoffs are the first thing anyone thinks of and the measured movers show the market already went there. Anything tribal needs a visibly higher bar.
- **A hub can still be a real revival** — cut on "the support isn't new or HOB-specific," not on "it's a hub."
- **If you can't articulate the mispricing, cut it.** No exceptions. A synergy you can explain and a mispricing you can't is a card that's already priced.

---

## 5. Section D — filters, then final watchlist

Apply in order, after Sections B–C are written:

1. Eternal-playable in the format where the support matters (commander / legacy / vintage / modern).
2. First **paper, non-digital** printing ≥ 2 years (≤ 2024-08-15), from `default-cards.json` `min(released_at)` — **never** the oracle-bulk representative date.
3. `usd` < $3.00 at `t0`, non-NULL (`0.5` is a real price, not a sentinel).
4. Present in a synergy-graph node.
5. **Not** reprinted in HOB (B-reprint).
6. **Not** on the 97-card already-moved list.

**Final watchlist → copy into `hob_prereg_2026-08-15.md` §B:**

| # | Old card | oracle_id | HOB support | Mispricing rationale | Format | $ @ t0 | Conviction | 17lands used? |
|---|---|---|---|---|---|---|---|---|
| 1 | `«fill»` | | | | | | | `y/n` |
| … | | | | | | | | |

**Then:** hand to Code for Commit 1. Thresholds (pre-reg §D) follow in Commit 2 from the power-table re-run — **do not wait on them to lock this list.**
