# HOB Set Classification → Sealed Reopen Rule-4 Call

**Drafted:** 2026-08-15 (Cowork, Chat-role hat — artifact filed per multi-hat discipline).
**Decision owner:** Anthony (Rule 4). **Support:** banked `marvel_capture/` recipe, Grok domain spot-check.
**Question:** does HOB clear **sealed reopen-trigger #2** (`sealed_done_for_now_decision_2026-07-16.md` §7) — the awaited SOS-like second-set generalization verdict?

---

## §1 — Highest-risk assumption, stated first

**The classification could come out SOS-like and the reopen still be wrong.**

Marvel Phase B closed sealed on a specific finding: the 22% engine-capture baseline is bound by the **one-archetype-per-pair taxonomy**, and *every lever routed back to it*. Two seductive hypotheses were falsified by pre-registered gates — the theme-coordinate builder (+80pp, exposed as cluster-size bias × a villain-heavy pool set; 0/4 de-biased) and the base-quality floor (+0pp, builds byte-identical).

That ceiling is a property of **the instrument's taxonomy**, not of Marvel. A guild-mapped set makes the taxonomy *fit better* — it does not raise the ceiling. So the honest framing of the reopen question is:

> Does HOB being SOS-like give evidence that the 22% ceiling was **Marvel-specific**, or only that the instrument performs better on sets shaped like the one it was calibrated on?

Those are different claims, and the second one is nearly tautological. **A reopen justified only by "HOB is guild-mapped" is circular.** The reopen needs a *measured capture rate on HOB pools*, not a classification.

This is the load-bearing risk and it should be settled before any build effort is committed.

---

## §2 — What the classification recipe actually does

Banked from Marvel Phase B (`marvel_capture/`, `measure_pool.py`, `validate_capture.py`): the **multimodality + gold-card signal + SOS-control** discriminator, which classifies a set as **guild-mapped** vs **theme-driven** *before* calibration effort is spent.

Per `archetype_unit_convention_brief_2026-06-17.md` §70, it sets one parameter:

- **guild-mapped** → proceed with normal per-pair calibration.
- **theme-driven** → expect the ceiling; do not fund a full guild-style calibration; apply the dominant-theme heuristic.

It is a **cost-allocation** instrument, not a quality verdict. It tells you whether calibration effort is likely to be wasted. It does not tell you the instrument will clear 22%.

---

## §3 — Investigation before prescription (mandatory §3 per brief discipline)

**§3a — Structural inventory (no new tooling).**

1. Run the `marvel_capture/` classification recipe against the HOB card pool: multimodality, gold-card signal, SOS control.
2. Record the raw output. Do not interpret yet.
3. Fill §2 of `hob_watchlist_curation_worksheet_2026-08-15.md` — the guild/mechanic confirmation table — **from Anthony's drafts**, independently of the recipe output. Two independent reads, then compare.

**§3b — Baseline measurement (this is the part that actually decides it).**

4. Capture Anthony's HOB sealed pools + the decks he actually built + records, in `marvel_capture/TEMPLATE.md` format. **This is the decaying asset** — memory of a sealed pool degrades fast and Arena history is not forever.
5. Run `measure_pool.py` to get an **engine-capture rate on HOB pools**, directly comparable to Marvel's 22% and to the SOS control.

**Pre-registration (freeze before looking at step 5's output):**

> The reopen is justified only if HOB classifies **guild-mapped** *and* engine capture on HOB pools materially exceeds the Marvel 22% baseline. Anthony sets the numeric margin **before** the run. If capture lands at ~22% on a guild-mapped set, the ceiling is confirmed as taxonomy-bound rather than Marvel-specific, and sealed stays rested — that is a clean, cheap, informative negative.

Freezing that margin now is what makes this a test rather than a rationalisation. It is the pattern that has killed weak ideas cheaply in this project four times.

---

## §4 — Sequencing recommendation, with confidence

**Recommendation: do §3a + step 4 (pool capture) now; hold step 5 and the Rule-4 call until after the PPR Commit 1 lock. Confidence: high.**

Reasoning:

- **Step 4 is the only genuinely time-critical piece here**, and it is cheap. It is also the piece Anthony did *not* pick in this session's options, but it is a prerequisite for step 5 regardless of which way the reopen goes — capturing pools does not reopen sealed, it just means a future decision has data instead of recollection.
- The classification recipe (§3a) is not time-sensitive; HOB's card pool is not going to change.
- The PPR lock **is** time-sensitive and every day of delay costs contamination.
- Deferring the Rule-4 call costs nothing and buys a properly pre-registered margin.

**Explicit flag:** this recommendation partially re-inserts the "capture pools as dormant anchors" option that was declined in favour of running the recipe. It is re-raised because the recipe path *depends* on it at step 5 — I am flagging the dependency, not overriding the call. If Anthony wants the recipe run without pool capture, §3a can proceed alone and step 5 waits.

---

## §5 — What a reopen would actually cost (so the decision is priced)

Not scoped in detail — flagged so the Rule-4 call is not made on classification alone:

- Authoring + auditing HOB archetype engines (`role_taxonomy` `EngineTemplate` per archetype, 7-check `audit_engine.py` + smoke tests) — manual, per-archetype, never yet run per-set-on-release.
- Downstream: synergy-graph build + deploy, then UI exposure.
- Against a known ceiling the classification does not lift.
- **And it competes directly with the PPR workstream**, which is the current active build track and is on a hard external clock (Reality Fracture, Oct 2).

Per the project's own scope discipline: any new work must clearly strengthen the two core features. Sealed strengthens neither the synergy/revival thesis nor PPR.
