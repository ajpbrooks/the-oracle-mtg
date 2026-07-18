# Code Kickoff — Revival Extractor: Metric Redesign (Brief C)

**Status:** NEW — ACTIVE, ready for Code. Cowork-drafted 2026-07-18. Critical path for the whole PPR/revival pivot.
**Type:** Change the *aggregation/ranking metric* in `revival_extractor.py` (branch `revival-extractor`). The three synergy rules, weights, neutralization, and candidate filter are NOT in scope — Brief A already made the rules faithful. Not sealed-pipeline code.
**Predecessors:** `revival_extractor_code_kickoff_2026-07-16.md`, `..._grounding_addendum_2026-07-18.md`, `..._cap_followup_code_kickoff_2026-07-18.md` (Brief A).
**Governance / grounding:** claims about *existing* behavior below are grounded against the committed source and the committed `revival_watchlist_msh.json`. The metric proposals in §3 are **design hypotheses, not asserted fixes** — §5's pre-registered tests decide whether any of them works. (This structure is deliberate: Brief A shipped an unverified empirical claim — "suppression kills the connectivity confound" — that Code's measurement falsified. This brief does not repeat that; it measures.)

---

## §1 What's actually wrong (grounded)

`revival_strength` is an **unscaled sum of new-edge weights** per old card: `extract()` does `slot["weight"] += rec["weight"]`, emitted as `round(slot["weight"], 6)` and ranked `sort(key=lambda r: (-r["revival_strength"], r["oracle_id"]))`. Consequences, measured:
- Code's audit: `revival_strength` is **~0.95 correlated with `responsible_new_card_count`** — it substantially measures *connectivity*, not revival. Complement is **~98.6% of emitted evidence** (both disclosed in the committed watchlist header).
- Cowork inspection of the committed `revival_watchlist_msh.json` top-20: dominated by generic synergy hubs on the densest role axes — #1 **Ghave, Guru of Spores** (189.8), then Zameck Guildmage, Sage of Fables, Fallen Ideal, Xavier Sal, Basking Broodscale, Throne of Geth. These are cards that fill popular complement roles (sac_outlet, fodder, counters, tokens) and therefore complement *hundreds* of new cards, accumulating large sums. **This list would look nearly identical for any set drop** — the tell that it measures intrinsic hubness, not what msh specifically revived.

**Root cause — design, not bug:** revival is *marginal, specific new support* — what a card gained that it didn't have before. The metric sums *total* new support with no baseline and no counterfactual, so a hub that already had 200 partners and gains 50 outranks a lonely $0.20 card that gains one perfect new enabler. The second is the real revival; the metric buries it.

**Framing that must be preserved in the record:** this is **not** the revival thesis failing its cheap kill. It is the v1 aggregation conflating connectivity with revival. The thesis is still untested. Do not let any artifact record "revival falsified."

---

## §2 Goal

A `revival_strength` that isolates **marginal, specific** new support, so the top-20 surfaces cheap old cards a set genuinely turbo-charges — and so the top-20 *changes* meaningfully from one "new set" to another. The synergy-edge machinery stays exactly as Brief A left it; only how per-card edges are aggregated into a rank changes.

---

## §3 Candidate metrics — implement BOTH, measure, let §5 decide

Do not assume a winner. Implement both behind a `--metric` flag and report both against §5.

**Candidate 1 — baseline-relative lift.** For each candidate old card Y:
- `new_support(Y)` = the current summed new-edge weight (already computed).
- `baseline_support(Y)` = Y's synergy connectivity to the *existing* (neutralized, pre-set) graph — see §4.
- `revival_lift(Y) = new_support(Y) / (baseline_support(Y) + PRIOR)`.
- **Guardrails (mandatory — these are the known ratio failure mode):** a `PRIOR` baseline floor and a **minimum absolute `new_support` gate** (Y must gain real new support to qualify, so a card going from near-zero to slightly-above-zero can't top the list on ratio alone). Expose both as CLI args.

**Candidate 2 — concentration / strongest-enabler.** Rank by the single strongest `(new_card -> Y)` edge weight (or the mean of the top-k), instead of the sum. Rewards "one strong, specific new enabler" (the revival narrative) over "many weak diffuse touches." Cheap — `responsible_new_cards` is already sorted by weight descending, so the strongest edge is in hand. No baseline needed.

Code MAY also test a **combination** (e.g., lift computed on the top-k strongest edges) if the two pure forms both underperform. Flag-and-stop if none of these clears §5 rather than inventing scope.

---

## §4 Computing `baseline_support(Y)` (precise, same-scale)

Compute it with the **identical three-rule scorer used for new cards**, seeded with Y's own `roles`/`implicit_events`/`tribal` (from `theme.nodes[Y]`), scored against the neutralized `theme` indices, excluding Y itself. This guarantees `new_support` and `baseline_support` are on the **same scale** — essential for the ratio to mean anything. Do NOT read Y's stored pkl edges for this (they were built pre-neutralization and include target-set nodes); use the indices, exactly as new-support does. Baseline is naturally pre-set because new cards are not nodes.

---

## §5 Pre-registered discriminating tests (freeze the bars BEFORE the run)

Both must be reported for each candidate metric; freeze the pass bars with Anthony before looking at outcomes.

1. **Face-validity.** Revised top-20 (msh, neutralized) — **>= 60% defensible** on Anthony's review (the kickoff §6 bar).
2. **Set-invariance — the decisive test.** Run the extractor on **msh** and on a **second set** (use `sos`, neutralized — it is contaminated for *face-validity* but fine for a ranking-*comparison* diagnostic), and measure **top-20 Jaccard overlap**. First measure the CURRENT unscaled metric's overlap to establish the hubness baseline. A real revival metric yields *set-specific* top-20s (low overlap); a hubness metric yields high overlap. **Proposed bar (freeze with Anthony): the winning metric's overlap must be <= half the current metric's, and its `revival_strength`-vs-`contributing_count` correlation must fall well below 0.95 (propose <= 0.5).**

If **neither** candidate clears both tests → **STOP and report.** That is an *earned* negative on symbolic revival detection — a far more informative result than the connectivity artifact — not something to tune around (the §7 overfit trap).

---

## §6 What must NOT change

- The three synergy rules, their weights, floors, fallbacks, pruning, composition (Brief A made them faithful — leave them).
- Neutralization, candidate filter (price/legality/no-printing), determinism.
- **Keep the raw unscaled sum in the output** as a diagnostic field alongside the new metric, so the ranking shift is auditable and the set-invariance comparison against the old metric is reproducible.

---

## §7 Scope guards & performance

- Read-only over the graphs. No sealed code. No pkl rebuild. `synergy_graph.py` byte-unmodified.
- Baseline reuses the module's own scorer + theme indices — no new pipeline dependency. Flag-and-stop if it appears to need a `build_graph` change (it should not).
- **Performance:** computing baseline for all ~17K candidates may be heavy. A **two-stage** approach is allowed: score `new_support` for all, take the top-N by `new_support` (N large enough not to pre-truncate real revivals — start N=500), then compute baseline + lift only for those N and re-rank. If two-stage is used, **disclose the N-truncation in the header.** Flag if even two-stage is too slow.

---

## §8 Acceptance gate

- `oracle-validator` and `oracle-code-auditor` both PASS.
- Determinism: byte-identical reruns with `--price-snapshot-date` pinned, across varied `PYTHONHASHSEED`.
- §5 tests run and reported for both candidates, with the frozen bars; the winning metric named, or a STOP-and-report if neither clears.
- Committed tests for the new metric: baseline computation correct + same-scale on a synthetic fixture; lift ordering; the `PRIOR` floor and min-`new_support` gate behavior; concentration ordering; the set-invariance harness deterministic.
- Raw-sum diagnostic retained. No-pipeline-touch guard + sealed smoke pass.
- Report SHA + `git log --oneline`. Cowork verifies the committed blob + re-inspects the revised top-20 before Anthony's face-validity review.

---

## §9 Housekeeping carried from Brief A

Fold in the two non-blocking items Code deferred rather than churn a SHA: the two off-by-one `synergy_graph.py` cite ranges, and a boundary test pinning the Direction-A exact cut (`> ` at the line Code cited) the way the n=100 `>=` mutant is now pinned. The deferred defect-(b) complement double-count stays with Brief B; note it perturbs complement weights slightly but is dwarfed by this aggregation change.

---

*Cross-refs: Brief A (`revival_extractor_cap_followup_code_kickoff_2026-07-18.md`), the grounding addendum, `ppr_edge_validation_spec_2026-07-16.md` (the pre-registration discipline this §5 mirrors), Brief B (sealed defects — queued after this), `ai_tool_governance.md` (anti-pattern #8; §5 pre-registration).*
