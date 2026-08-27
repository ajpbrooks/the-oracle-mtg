# Review — "Data-Driven Pivot for HOB Revival Watchlist" (Anthony + Grok, 2026-08-15)

**Reviewer:** Cowork (Chat-role hat — pre-brief vetting filter, per governance Rule 1). **Filed as the vetting artifact.**
**Decision owner:** Anthony (Rule 4).

---

## Verdict

**Split the proposal in two, and reject the half that touches Commit 1.**

- **For Commit 1 (this week): NO as written.** Do not replace Section B's seed with 17lands/Untapped-derived priors. Four independent reasons below; R1 and R2 are the load-bearing ones.
- **As a chartered workstream: YES, and it's a good one.** What is being described is **the LLM revival detector**. It is a legitimate build that strengthens a core feature, and the proposal contains two genuinely sharp ideas. It should be scoped, gated, and evaluated — *after* this run produces the ground truth it needs.

**The underlying problem the proposal is solving is real and I'm not dismissing it.** Anthony's Limited skill should not be the rate-limiting input to a pre-registered financial test. §6 below fixes that without importing a new unvalidated prior — and it does so by moving the burden to where his expertise is *strongest*, which is not Magic.

---

## R1 — The proposed prior has the same structural defect that produced the earned negative

This is the objection I'd want overturned before anything else.

The revival extractor was put down on 2026-07-18 because its score measured **graph connectivity, not directional revival** — ~98.6% complement-driven, ~0.95-correlated with the raw count of contributing new cards. It ranked *how connected a card is*, when the thesis needs *what specifically newly enables what*.

17lands GIH WR / play rate measures **how strong a HOB card is inside HOB's Limited environment**. That is a cardinal ranking of the new set's cards. It is not directional either. It contains almost no information about whether a $2 card from 2015 becomes playable in Modern or Standard.

The failure mode is identical in shape: *substitute an available, well-measured proxy for the unavailable directional quantity, because the proxy is quantitative and the real thing isn't.* The proposal cites the earned negative as motivation, then proposes a replacement that shares its defect.

**Where the directional reasoning actually lives in the proposal is step 2** — "Synergy Research agent generates candidate old cards they newly enable." That LLM pass is doing 100% of the work the thesis depends on. 17lands is only choosing which HOB cards get fed into it. So the proposal is not "statistics replace gut"; it is **"LLM judgment replaces human judgment, with a statistical pre-filter."** That's a defensible thing to build. It is not what §2 of the proposal claims it is, and the distinction matters for how the result gets interpreted.

---

## R2 — It is the LLM detector, and it would consume the run that was supposed to evaluate it

The earned-negative decision logged a standing sequence: *"Standing unfunded path: human-curated watchlist to test the thesis before building an LLM detector."*

That ordering was deliberate and it has two payoffs: (a) if the revival thesis is dead, you never pay for the detector; (b) the human-curated list becomes **ground truth to evaluate the detector against**.

The proposal's §4 acknowledges this — "creates a natural path for later LLM detector work once we have a human-curated ground-truth list" — but the workflow it specifies *is* the detector, and running it as the source of §B destroys the ground truth in the same motion. After this run you would have one list, produced by the detector, scored against price movement, with **no human baseline to compare it to**. You could not answer "did the agent add anything over a human?" — which is the entire question that justifies building it.

**Keep them separable.** Human list this run; agent list next run (Reality Fracture, Oct 2); compare. That comparison is worth more than either list alone, and Oct 2 is already designated the decisive run.

---

## R3 — The data is four days old, the cited numbers are unverified, and the noise mitigation collides with the clock

HOB hit Arena **2026-08-11**; paper prerelease began 08-07. As of today the 17lands sample is **4 days**.

- **The cited figures are assertions, not measurements.** "Rakdos ~59% WR on ~12k Sealed games," "Azorius softest," and the top-GIH list are presented as observed signal but nothing in this project has verified them. This is the exact error class that has cost the most here historically — a confident claim about a quantity nobody measured. Before any of it is used, it needs to be pulled and recorded with sample sizes per card.
- **The specific cards cited are the least stable statistic in the dataset.** Smaug, Dáin, Gollum, Beorn are rares/mythics. Rare/mythic GIH WR at day 4 has thin per-card n, and it is *also* the most confounded measure for this purpose: a bomb wins games because it is a bomb, not because it enables anything. The proposal's own §5 says to prefer Drawn Improvement and build-arounds over raw GIH bombs — and then the evidence it cites is a list of raw GIH bombs.
- **The mitigation contradicts the schedule.** "Re-pull in 3–5 days" pushes the lock to roughly 08-18 → 08-20, i.e. a quarter to a third of the way through a 21-day t0→t1 window, during which the watchlist keeps absorbing market information. You cannot simultaneously wait for 17lands to stabilise and lock Commit 1 promptly. **Pick one.** I'd pick locking.

---

## R4 — The load-bearing bridge signal does not exist yet and won't until after t1

This is the quietest problem and possibly the most serious.

The proposal knows Limited performance doesn't transfer to constructed, and mitigates it by weighting **Untapped Standard inclusion rates** as the secondary signal. That bridge is the only thing connecting the data to the thesis.

Standard data at day +4 is early-brew noise. Constructed metagames take weeks to settle, and — **assumption, verify** — secondary sources indicate no Standard rotation accompanies HOB, meaning HOB cards must displace entrenched decks rather than fill a vacuum. That makes settling *slower*, not faster.

So the bridge signal becomes meaningful somewhere around week 3–6 — at or after `t1` = 2026-09-05. **The mitigation is scheduled to arrive after the test ends.**

> **Independent finding worth logging regardless of this proposal's outcome:** if HOB enters a non-rotating Standard, the 21-day window may be too short to capture the second wave at all. A null result on 09-05 could be a *timing* artifact rather than evidence about the thesis. HOB is non-kill-eligible so this is survivable, but it must be stated in the readout, and it is an argument for extending `t1` or adding a `t2 = t0 + 45d` secondary readout. Add to `hob_prereg_2026-08-15.md` §E. This is a real design question that has nothing to do with agents.

---

## R5 — Governance: the proposed split inverts the flow

Governance is explicit: ideas flow **Chat → Cowork → Code**. Grok is *narrow bounded consultation* — domain validation and spot-checks — and specifically **does not generate planning content** and **does not land output directly in the plan**. Grok → Cowork directly is prohibited; vetting must produce an artifact (this document is that artifact).

The proposal has Grok "run the first data extraction + synergy candidate pass" and "own the domain-specialist agent content." That makes Grok the **generator of the primary artifact of a pre-registered test**. It is the anti-pattern the rule exists for, and note that the proposal itself is co-authored planning content — which is not a scolding, just evidence that the boundary erodes by default rather than by intent.

There is also a track record to weigh: Grok has been **strong** on community / player-behaviour / domain questions (the Phase 9 scalability cycle, the D10a-11 directional-priors consult) and **weaker** on framework calibration reasoning (the Phase 8 cycle). Watchlist generation for a pre-registered financial test is closer to the second category than the first.

**Keep Grok in its validated lane: reviewer and domain spot-check on a list someone else generated.** That is genuinely valuable and is where its accuracy has held up.

---

## R6 — What a PASS would mean changes, and not in a good way

The pre-registration's §0 claim is that **the tool** flags undervalued cards ahead of the market. If §B is generated by 17lands + Grok, then a PASS validates *17lands plus Grok*, not the Oracle — and there is no product path from that result unless the whole pipeline is then built anyway.

This objection is partially pre-existing: the extractor is generator-only, so §B was always going to lean on human curation, which also isn't "the tool." But the human-curation version at least produces the ground truth that makes the tool buildable and measurable. The 17lands version adds an **external data dependency** that would have to be licensed, scraped, or maintained before any of it ships. That's not disqualifying — 17lands publishes public datasets and productionising it is feasible — but it's a build decision that should be made deliberately, not inherited by using it once as a convenience.

---

## §6 — What to do for Commit 1 instead (the actual fix for the stated problem)

**The premise to reject is "the worksheet needs Anthony to be a good Magic player."** It doesn't, and rewriting it around that is a smaller change than the proposal.

Three moves, all cheap, none importing a new prior:

1. **Reframe the Section B prompts from judgment to observation.** "Which mechanic overperformed?" asks him to be an evaluator. "Which HOB card did you see win a game on the spot, and how often?" asks him to be a **witness**. A self-described average player is a perfectly reliable witness. Skill variance attacks the first framing and barely touches the second.

2. **Move candidate generation to structure, not skill.** Directional candidates can be derived mechanically from HOB oracle text + type/keyword overlap + the synergy graph + Scryfall legality — no Limited skill and no new data source required. That is Code work against assets already in the repo. It produces the "HOB card → old card" links; Anthony never has to invent them, only cull them.

3. **Put Anthony where he is actually the strongest input in the room — the mispricing column.** The pre-reg's hardest column is *"why hasn't the market priced this yet?"* That is not a Magic question. It is a market-efficiency question, and it is being asked of someone with an MBA in finance and ten-plus years trading futures. **This is the column that decides whether the run has any edge, and it is the one he is most qualified for and least aware of being qualified for.** Weak answers there are the best available predictor of a false positive.

Net effect: his required Magic contribution drops to *reporting what he saw* and *vetoing implausible links*, the automation lands on generation and filtering where it belongs, and no unvalidated prior enters a pre-registered test.

I have revised the worksheet accordingly.

---

## §7 — If the detector is chartered: required gates

Do not build it without these. All three are cheap and all three exist because of specific past failures here.

1. **Decoy / falsification gate — non-negotiable.** An LLM will produce a fluent rationale for nearly any (new card, old card) pair; fluency is not signal. Feed the agent a mixed set of real HOB→old links and **decoys** (old cards paired against a different set's support, or randomly shuffled pairs) and require it to score decoys materially lower. If it can't separate them, its rationales are confabulation and everything downstream is noise. Pre-register the separation margin before running.
2. **Ground-truth comparison.** Evaluate agent output against the human-curated list from *this* run, plus realised price movement. "The agent beats the human" is the claim that justifies the build; make it measurable.
3. **Pre-registered gate before any tuning**, per the standing pattern that cheaply killed the theme-refactor (+80pp, exposed as cluster-size bias) and the base-quality floor (+0pp). Freeze the prediction and the go/no-go before looking at output.

Plus a scope note: 17lands ingestion cadence/shape has been a parked open question since Phase 10b (API vs. exports, refresh schedule). Charter it explicitly rather than letting it arrive as a side effect.

---

## §8 — On agent ownership (opinion requested)

**The split is close to right; one correction.**

**Agreed:** Claude Code owns the runtime — scaffolding, orchestration, persistent state, tool-calling, retries, logging, handoff contracts, integration with `revival_extractor.py` / the price harness / the synergy graphs. That is squarely its demonstrated strength and it is where reliability lives.

**Corrected:** *"Grok owns the domain-specialist agent content"* → **Grok reviews it; Chat-role authors it; Code implements it.** This isn't bureaucracy. It preserves the single-direction flow, it keeps Grok in the lane where its accuracy has actually held (domain spot-check, player behaviour, Oracle-text correctness), and it keeps it out of the lane where it has been weaker (framework reasoning). Grok reviewing a prompt is high-value; Grok owning the prompt makes an external tool the author of a load-bearing project artifact with no vetting step in between.

**And the part the proposal is missing entirely:** *nobody owns evaluation.* The split covers who builds the plumbing and who writes the card reasoning, and assigns no owner to "does this agent actually work." Given this project's history — a false PASS caught by independent verification, two seductive hypotheses killed by pre-registered gates, an instrument earned-negative'd — **evaluation ownership is the most important of the three roles.** It should sit with Cowork (independent verification) plus the oracle-validator gate, and it should be assigned in writing before a line of agent code is written.

Rule of thumb, revised:

| Work | Owner |
|---|---|
| Plumbing, data movement, filtering, state, orchestration | **Claude Code** |
| Domain prompt + evaluation criteria — *authoring* | **Chat-role (Cowork)** |
| Domain prompt + evaluation criteria — *review / spot-check* | **Grok** |
| Does the agent actually work | **Cowork independent verification + oracle-validator** |
| Any of the above disagreeing | **Anthony (Rule 4)** |

---

## §9 — What's genuinely good here and should survive

Credit where it's due; these carry forward into the charter:

- **Drawn Improvement / IWD over raw GIH WR** is the correct metric instinct — it separates build-arounds from bombs, and build-arounds are what create revival links. If this is ever built, that distinction is the right foundation. (The evidence cited in §2 of the proposal doesn't follow it, but the principle in §5 is right.)
- **Automating this direction is correct long-term.** Manual curation does not scale to every set release, and the per-set onboarding cadence is a known product gap.
- **The structure/domain split instinct** matches how this project already works; formalising it is right, with the correction above.
- **Naming the skill-insecurity bottleneck out loud** was the most useful part of the proposal. It's a real constraint, it was silently shaping the design, and it now has an explicit fix.
