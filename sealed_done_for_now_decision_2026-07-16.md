# Sealed Optimizer — "Done-for-Now" Decision Record

*Date: 2026-07-16. Purpose: define an explicit put-down line for the sealed optimizer so it stops drifting, and free the pivot to the PPR / synergy "terminal" basket. Not disposable. Supersedes the §5 "calendar-blocked make-or-break gate" framing (see §3.2).*

---

## 1. Decision in one line

Sealed **active development stops after a short closure pass.** Its two outstanding validation verdicts are **reframed as armed, passive loops — not blockers** — because neither can close on a near timeline (no SOS event is coming; friend feedback is weeks-to-months out) and the one that *was* closeable (theme-driven generalization) is already answered by Marvel. This frees active build effort to move to the PPR / synergy basket now.

## 2. Why now

- **Near-zero build value remains on sealed.** Marvel Phase B closed with the finding that the one expensive lever — the taxonomy / archetype-selection overhaul — is Rule-4 hard and *explicitly not justified now*. The cheap fixes were falsified with pre-registered gates (theme-coordinate refactor exposed as cluster-size bias, +0 de-biased; base-quality floor +0pp, builds byte-identical). There is no known partial fix that moves the 22% baseline.
- **The remaining value is validation, and validation is externally paced.** Sitting on sealed does not make the validation events arrive faster. So keeping the seat warm buys nothing.

## 3. The three original gates, re-read against reality

### 3.1 Theme-driven generalization — ALREADY ANSWERED (no wait)
Marvel (`msh`) was the non-SOS, theme-driven probe. Verdict: **22% engine-capture baseline, colors-match 2/7, taxonomy-bound, cause understood.** Generalization to theme-driven sets is *weak with a known cause*. Nothing to wait for here; it's banked.

### 3.2 SOS-like generalization on a *second* set — REFRAMED, no longer a calendar gate
This is the only genuinely open generalization question: does the pipeline hit quality on a **non-SOS but SOS-like (guild/archetype-mapped)** set?

- The original §5 trigger — "Anthony's next non-SOS Arena sealed **event**" — is **DEAD.** Once the next set drops, events focus on it; there is no SOS event coming.
- **Simulation does not substitute.** Anthony can simulate a pool and build from it at any time — valuable for dogfooding build quality — but a simulated **SOS** pool re-tests the *training distribution*, not generalization. It cannot fill the §5-equivalent verdict.
- **Reframe:** retire §5 as a calendar-blocked make-or-break gate. Replace with: **slot the next Standard set through `NEW_SET_ONBOARDING_RUNBOOK` when it drops, classify it first (SOS-like → expect it to work; theme-driven → expect the Marvel ceiling).** The Phase A seam (`engines_for(set_code)`, `orchestrator --set`) already makes this a slot-in. The verdict fires when a *SOS-like* set onboards — not before, and not on a calendar Anthony doesn't control.

### 3.3 Friend Tier-1 "would they use it" — ARMED, not a blocker
Realistic gather time is weeks-to-months. Cannot gate the put-down. Stays armed via `demo_friend_session_kit_2026-06-26.md` + `demo_friend_running_log.md` (Joe = session 01, 1/1 schedulable). Updates the record when sessions 2–4 land.

## 4. The put-down line (what "done-for-now" requires)

### 4.1 Closure pass — the only real remaining work (hours)
- [ ] **Commit the uncommitted `demo/` upgrades** (hover images / cards-not-chosen / SOS randomizer) — *Anthony (git); eyeball the diff first, truncation caution noted historically.*
- [ ] **Convention-brief mechanic-axis flag** — draft the explicit mechanic-theme-axis case into `archetype_unit_convention_brief` before ratification (Grok flag). *Cowork can do.*
- [ ] **Record the ceilings caution** — do not harden the color-pair ceilings work around the pair atom (Grok flag). *One-line note in the brief / PROJECT_STATE.*
- [ ] **Confirm parked branches labeled do-not-merge** in PROJECT_STATE — `marvel-theme-experiment` (throwaway), `marvel-base-quality-floor` (+0pp scaffolding). *Anthony (git) verifies.*
- [ ] **Update PROJECT_STATE**: §5 retired/reframed per §3.2; sealed marked *done-for-now* with the reopen triggers in §7.

### 4.2 Optional interim self-signal — your call, not a gate
Since pools can be simulated anytime: build a handful of simulated pools yourself and log your own quality read in the running log. **Caveats, stated plainly:** (a) you're the builder, so it's a biased proxy; (b) simulated-SOS tests the training set, not generalization. Treat as a sanity floor while friends are months out — not evidence the pipeline generalizes.

### 4.3 Armed passive loops — fire on their own cadence, block nothing
- Friend Tier-1 loop → `demo_friend_running_log.md`.
- Next-SOS-like-set generalization → `NEW_SET_ONBOARDING_RUNBOOK`.
- Any lived-pool disagreements captured still route to Stage 2/3/4 per `demo_anchor_candidates.md`.

## 5. What put-down does and does not mean

- **Stops:** active sealed engineering.
- **Continues:** the passive loops; lived-pool anchors keep refining the pipeline if captured.
- **Does NOT mean sealed is validated or finished.** The theme-driven verdict is *negative with a known cause*; the SOS-like second-set verdict is *pending*. Honest status: a working, SOS-calibrated instrument with a mapped ceiling on theme-driven sets and one open generalization question.

## 6. Dependency handoff to PPR / synergy basket

- **Start PPR on the parts that do NOT depend on power estimation:** price feed / ingestion, the synergy-revival graph (already Revive-recommended), and the backtest harness.
- **Hold the price-to-POWER axis provisional** until a second SOS-like set validates that the power / archetype engine (`card_quality_scorer` + the Stage 2/3 pipeline) generalizes. PPR's power axis leans on the *same substrate* that hit the Marvel ceiling — if the next SOS-like set's generalization verdict is weak, that substrate is suspect and you want to know *before* betting a pricing feature on it.
- Net: the shared substrate (`card_quality_scorer` + synergy graph) serves both features, so no sealed work is wasted regardless of which becomes the hero.

## 7. Reopen triggers (sealed comes off the shelf if)

1. Friend Tier-1 gate clears **≥ half schedulable** AND a concrete blocker names a specific *buildable* gap (not a preference).
2. A new **SOS-like** set onboards and its generalization verdict is **strong** — evidence that investing further in the sealed engine pays.
3. A deliberate decision to **fund the taxonomy / archetype-selection overhaul** (Rule-4).

---

*Companion docs: `marvel_phase_b_decision_record_2026-07-10.md` (why the expensive lever is parked), `demo_friend_session_kit_2026-06-26.md` + `demo_friend_running_log.md` + `demo_anchor_candidates.md` (the armed friend loop), `NEW_SET_ONBOARDING_RUNBOOK.md` (the armed generalization loop).*
