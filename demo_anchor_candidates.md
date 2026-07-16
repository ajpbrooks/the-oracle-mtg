# Friend-Demo Anchor Candidates

*Living doc. Started 2026-07-16. Collects Tier-3 disagreements from friend-demo sessions and routes each to a pipeline stage with an explicit promote/hold disposition. Companion to `demo_friend_running_log.md`. Not disposable.*

## How to read the disposition column

The kit (§6) says Tier-3 rows "map onto the per-pool expected-label format in `stage2_anchor_pools.json`." That mapping only fires when the disagreement is about the **archetype/color label** — that's what Stage 2 learns from. A disagreement about *which card goes in the 23* is a **Stage-3 build** concern; a disagreement about *lands/fixing* is **Stage-4 manabase**. Routing honestly matters — a card-inclusion gripe promoted into `stage2_anchor_pools.json` would be a mislabeled training signal, not an anchor.

- **PROMOTE → Stage 2**: label was wrong; becomes a per-pool expected-label anchor.
- **ROUTE → Stage 3 / Stage 4**: build or manabase disagreement; log as design input, do **not** touch the Stage-2 anchor set.
- **ROUTE → Tier-2**: not a pick disagreement at all; it's a feature request. Lives in the running log's Tier-2 tally.
- **HOLD**: soft / "considered," not a firm disagreement. Park until a second session corroborates.

---

## Session 01 — Joe — 2026-06-26 (pool: pasted live, tool label BG+W SOS Witherbloom Lifegain)

**Label verdict: CORRECT.** Joe's cold, unaided guess was BG+W and he agreed with the archetype. → **Zero Stage-2 archetype anchors from this pool.** This is a positive Stage-2 validation datapoint, logged as such — not a null.

| # | Disagreement | Type | Firmness | Disposition |
|---|---|---|---|---|
| 1 | Tool left **Shattered Sanctum** out (in-color rare dual); Joe would cut a basic Swamp for it | manabase / fixing | firm | **ROUTE → Stage 4** (real manabase). Not a Stage-2 anchor — label was right. Strongest concrete item Joe gave. |
| 2 | **Studious First-Year // Rampant Growth** — would have considered for fixing | manabase / fixing | soft ("considered") | **HOLD** → revisit if Stage-4 work starts or a later friend flags fixing on the same pool. |
| 3 | **Potioner's Trove** — would have considered for fixing **+** lifegain (on-archetype) | manabase / fixing + synergy | soft ("considered") | **HOLD**, but note the lifegain angle: if Stage 3 undervalues on-archetype fixing/synergy cards, this is a lead. Corroborate before acting. |
| 4 | Wanted to **choose the removal and see what the tool builds around it** (red had strong removal, weak creatures) | feature request | firm want, not a pick disagreement | **ROUTE → Tier-2** (force-include + explore = Mode B). Already counted in the running log's Tier-2 tally; not an anchor. |

### Net from Session 01
- Stage-2 anchors promoted: **0** (correct label — banked as validation, not a gap).
- Stage-4 manabase leads: **1 firm** (Shattered Sanctum) + **2 soft** (First-Year, Trove).
- Tier-2 signal reinforced: Mode B (force-include / explore).
- **Honest read:** Joe produced no evidence the *archetype engine* is wrong on this pool. His entire disagreement surface is downstream of Stage 2 (build + manabase). If sessions 2–4 keep landing here, the pipeline bottleneck the demo surfaces is **Stage 4 / manabase**, not archetype selection — even though Joe's *ranked* #1 was exploration. Don't promote soft "considered" items into any anchor set on n=1.

---

<!-- Append later sessions below. Only PROMOTE → Stage 2 when the -->
<!-- friend disagreed with the COLORS or ARCHETYPE label. Card and -->
<!-- land disagreements route to Stage 3 / Stage 4, never Stage 2. -->
