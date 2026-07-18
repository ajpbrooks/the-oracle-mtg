# PPR Symbolic Revival Extractor — "Done-for-Now" / Earned-Negative Decision Record

**Date:** 2026-07-18. **Author:** Cowork (Chat-role), Anthony Rule-4 ratified.
**Companions:** `revival_extractor_code_kickoff_2026-07-16.md` (the build), `revival_extractor_grounding_addendum_2026-07-18.md`, `revival_extractor_cap_followup_code_kickoff_2026-07-18.md` (Brief A), `revival_extractor_metric_redesign_code_kickoff_2026-07-18.md` (Brief C), `ppr_edge_validation_spec_2026-07-16.md` (the pivot's test plan), `sealed_done_for_now_decision_2026-07-16.md` (the precedent this mirrors).
**Evidence:** committed on branch `revival-extractor` — `revival_extractor.py`, `revival_metric_eval.py`, `revival_metric_eval_results.json` (SHA `833fafd`).

---

## 1. Decision in one line

The **symbolic** revival extractor is put down (done-for-now), like sealed: it cannot separate genuine set-specific revival from a card's intrinsic synergy-graph connectivity, and the §3 design space is exhausted. The revival **thesis** is untouched by this — it remains untested, not falsified.

## 2. Why now — the cheap kill fired, cheaply

The whole point of the v1 face-validity gate was to be the cheap go/kill on the PPR pivot. It fired in ~a day against a pre-registered gate (frozen before outcomes: face-validity ≥60% defensible, set-invariance ≤½ current **and** ≤0.30, connectivity correlation ≤0.50). Both candidate metrics failed, Cowork independently verified the failure against the committed artifacts, and no amount of the metric's own free parameter rescues it. That is a successful kill, not a stall — the alternative was discovering this weeks into pre-registered forward tests on a signal that doesn't work.

## 3. The evidence (Cowork-verified against committed artifacts)

`revival_strength` in v1 was an unscaled sum of new-edge weights — measured **0.948** correlated with contributing-new-card count (r²≈0.90): it was measuring connectivity, not revival. Brief C tested two redesigns against the frozen gate:

| metric | msh↔sos top-20 overlap | connectivity corr | median contributing new cards (msh top-20) | verdict |
|---|---|---|---|---|
| sum (v1) | 0.143 | 0.948 | 114 | fails corr |
| lift (baseline-relative) | 0.000 | 0.028 | — | **degenerate** |
| concentration (strongest edge) | 0.000 | 0.580 | 62 | fails corr |

- **Lift is dead.** It passes the correlation leg only by *ceasing to measure revival*: it correlates 0.685 with **1/baseline** and 0.037 with the new support it exists to measure — it ranks "who was least connected before," not "who gained most." Its set-invariance "pass" is vacuous: the entire sos top-20 is one tied value (a **185-card plateau**), so which 20 appear is decided by oracle_id.
- **Concentration is the honest near-miss and still hubness.** It softened the connectivity correlation (0.948 → 0.580) but did not escape it. Its msh top-20 is still hub-dominated: **median 62 contributing new cards, 17 of 20 ≥30**; #1 (Lord Dregg) has **74** contributing cards and baseline connectivity 17,528. A genuinely revived card is touched by a handful of relevant new cards, not 62. A k-sweep (k=1..10) holds the correlation in .557–.590 — no k clears 0.50, and larger k walks set-invariance back toward the sum baseline.

## 4. Why the design space is exhausted (the structural reason)

The synergy graph encodes **undirected pairwise synergy**, which is intrinsically a connectivity/popularity property. Revival is a **directional, marginal, counterfactual** notion — *this new card gives this old card support it specifically lacked before.* A directional-marginal signal cannot be recovered from an undirected-aggregate one by re-weighting; the information is not in the substrate. Sum, max/concentration, and baseline-normalized lift all fail for the same root cause — which is why this is genuinely design-space-exhausted, not under-explored. A real revival signal would require a substrate that encodes directional *enabling* and a counterfactual baseline (LLM reasoning over the specific new→old pair, or a redesigned directional/temporal graph) — a much larger build than v1.

## 5. What this does and does NOT mean

- **Does:** the *symbolic* revival extractor is not a viable source of a trustworthy pre-registered watchlist. Put down.
- **Does NOT:** falsify the revival *thesis* (new mechanical support → old cards rise in price). We never obtained a clean watchlist to forward-test it. **PROJECT_STATE must not record "revival falsified."** The thesis is open.
- **Does NOT** invalidate the daily price archive — it is the load-bearing, non-regenerable asset and keeps running.

## 6. How the PPR pivot can still proceed (standing option, not yet funded)

The forward tests in `ppr_edge_validation_spec` need *a watchlist*, not this extractor. The EV-disciplined next step — if/when Anthony chooses to pursue the pivot further — is to **decouple thesis-validation from detector-building**: pre-register a **human/Grok-curated** watchlist (Anthony + domain friend pick ~10-15 old cards they expect the next set to revive) for the upcoming drops (Hobbit dry-run; Reality Fracture decisive), and score it against the price archive and the §5 baselines. This needs no working detector and costs almost nothing. Only if the thesis validates on a human-picked list does building an automated detector (LLM substrate) become worth the investment. Ordering the two uncertainties cheapest-first: "is the thesis true" before "can we automate it." Parked pending Anthony's go.

## 7. Put-down line — what "done-for-now" banks and parks

- **Banked (committed as the record):** `revival_extractor.py` (read-only module, faithful three-rule replication, `synergy_graph.py` byte-unmodified), `revival_metric_eval.py` (the eval harness), `revival_metric_eval_results.json` (the pre-registered gate + verified negative). 137 checks green; sealed smoke passes.
- **Parked:** **Brief B (sealed `synergy_graph.py` defects — aliasing `:674`, dual-role complement double-count `:809-818`, frozenset order `:800`)** drops to low priority — the defects live in sealed code that is itself done-for-now; they matter only if the 24 graphs are rebuilt. Confirmed real (Cowork-verified), documented, not fixed.
- **Kept live:** the daily price snapshotter (`OraclePriceSnapshot`, healthy — 3 consecutive days as of 2026-07-18).

## 8. Reopen triggers (the symbolic extractor / PPR detector comes off the shelf if)

1. A human/Grok-curated watchlist validates the revival **thesis** on a real drop (beats B-random and B-obvious) — then a *detector* is worth building, most likely on an LLM/directional substrate, **not** by revisiting the symbolic aggregations exhausted here.
2. A deliberate decision to fund the LLM/directional-graph substrate regardless.
3. The synergy graphs get rebuilt for another reason (sealed reopens), at which point Brief B's defects must be resolved first.

