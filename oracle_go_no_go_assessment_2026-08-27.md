# The Oracle — Strategic Go/No-Go Assessment

**Date:** 2026-08-27 · **By:** Cowork (PM role), at Anthony's request after ~6 weeks of low activity
**Status:** assessment for Rule-4 decision. Not a decision.

---

## 1. Where each track actually stands

| Track | Status | Honest read |
|---|---|---|
| **Sealed optimizer** | DONE-FOR-NOW (07-16) | A working, SOS-calibrated instrument with a **mapped ceiling**: 22% engine capture on Marvel, colors 2/7, bound by the one-archetype-per-pair taxonomy. Two seductive fixes were **falsified cheaply by pre-registered gates** (+80pp theme builder → cluster-size bias; base-quality floor → +0pp). Moving it requires a taxonomy overhaul that the gate evidence says is hard. |
| **Revival / synergy detection** | EARNED NEGATIVE (07-18) | The symbolic synergy graph **cannot** separate set-specific revival from intrinsic connectivity (v1 sum corr 0.948). Structural — the information is not in the substrate. Design space exhausted, not under-explored. The *thesis* is untested, not falsified. |
| **PPR price track** | Instrument built (07-20), thesis **untested** | The harness is genuinely good: movers, watchlist scorer, null/power estimator, node membership decoupled from the sealed `.pkl`. **Two pre-registration windows have now been lost** — Aug 7 (never filled) and, in effect, Aug 15 (12 days of drift). |
| **Ops / data** | Fragile, improving | Nine days of price history **permanently lost** to a silent death. Backups actively masked it. The liveness monitor was scoped 08-06 and is **still unbuilt on 08-27**. |

---

## 2. The pattern worth naming

**The analytical discipline is excellent. The operating cadence is where this project fails.**

Every technical artifact holds up. Pre-registered gates killed two attractive hypotheses that a less rigorous project would have shipped. Earned negatives are recorded honestly instead of being quietly re-scoped. An external review found four real LP/parsing defects and they were independently verified rather than waved through. Validator discipline caught a false PASS. That is genuinely better practice than most professional teams manage.

And against that: **two pre-registration deadlines missed, nine days of unrecoverable data lost to a monitor that is still unbuilt three weeks after being scoped, and zero commits since 2026-08-06** — the entire Aug-15 steering package is still sitting uncommitted on disk.

This is not a discipline problem in the sessions. It is a mismatch between the project's *shape* and its *rhythm*. The work runs in intense multi-hour steering bursts separated by weeks of silence. But the core asset — a live price archive feeding **time-boxed forward tests against external release dates** — requires *continuity*. Magic's calendar does not wait for the next session. A forward test is the one kind of work that cannot be caught up on later.

Everything else in the project can absorb a six-week gap. The PPR forward test is the only part that structurally cannot, and it is the part that has been chosen as the live priority.

---

## 3. So: is it worth continuing?

The question is malformed. There are three projects here and they have different answers.

**Sealed optimizer — no, not now.** The ceiling is mapped, the cheap fixes are falsified, and the remaining work is a taxonomy overhaul the evidence says is expensive. More importantly: **no user has ever said they would use it.** The friend Tier-1 verdict ("would they use it") has been an armed passive loop since June and has produced one schedulable session. Resuming build work before that question is answered is investing against an unvalidated demand assumption — the exact error the project's own philosophy warns about everywhere else.

**Revival detection — no.** Earned negative, correctly recorded. Leave it down.

**PPR forward test — yes, but only if the operating rhythm changes.** It is the only track with an unfalsified core claim, a built instrument, and a real external deadline. It is also the only one where continued drift converts directly into permanent loss.

---

## 4. What continuing should actually mean

**A pre-committed kill criterion for the whole PPR track — RATIFIED 2026-08-27 (D-2026-08-27-12), not left to Oct 3.**

> Reality Fracture (Oct 2) is pre-registered on time and properly powered per `hob_power_table_and_bar_recommendation_2026-08-27.md` §4. If the watchlist fails to beat the §A null at **50% ∧ $0.25** — the primary bar, N ≈ 50 — the price-to-power thesis is **put down like sealed was**, and the archive continues only as a cheap standing asset.

**Ratified in exactly this form, with the power precondition explicit** — it cuts both ways: an under-powered run is no evidence either way, and a *powered* null cannot afterwards be re-scoped. Rejected: requiring two consecutive nulls (defers a verdict into 2027); a null merely triggering a decision point (maximally exposed to re-scoping).

Without that written down in advance, a null on Oct 3 will get re-scoped into "the test was weak" — which is exactly what happened to HOB twice, and it is the mechanism by which a project becomes unfalsifiable.

**Three things gate Oct 2, and none of them is analysis:**

1. **The liveness monitor gets built** (`snapshotter_liveness_monitor_code_kickoff_2026-08-27.md`). Not because it is interesting, but because a dead archive between now and Oct 2 ends the run with no recovery. This is the single highest value-per-hour item on the board.
2. **The pre-registration lock is calendar-anchored, not session-anchored.** Both misses had the same shape: the lock depended on a session happening. Reality Fracture spoilers will start well before Oct 2 — the watchlist must be committed before them, on a date set now.
3. **The Aug-15 package gets committed.** A pre-registration living in untracked files is not a pre-registration. The timestamp is the entire product.

**HOB itself is worth finishing, but only as a protocol rehearsal.** It cannot produce a verdict — 12 of 21 days elapsed with no market-wide wave, and the watchlist would be assembled with post-`t0` movement visible. Its value is proving the full sequence can execute on a deadline, which is precisely the capability that has failed twice. Treat it as a fire drill and say so in every readout.

---

## 5. The question this assessment can't answer

**What is a validated PPR scanner worth to you?**

The project began in frustration at evaluating collector box EV. If the answer is "a tool I use a few times a year for my own buying," the current build is already close to sufficient and the honest move is to stop engineering and start using it. If the answer is "something other people pay for," then the friend Tier-1 demo has been the critical path since June and every calibration hour spent instead of on that is avoidance.

Nothing in the repo answers this, and every scope decision downstream depends on it. **That is the Rule-4 call actually worth making today** — more than any of the technical ones.
