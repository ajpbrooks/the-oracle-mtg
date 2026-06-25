# Review Request — Does Marvel's multi-modality require build-conditional removal ceilings? (2026-06-25)

> **RESOLVED 2026-06-25 (D10c-12):** Anthony Rule-4 ratified **(ii) per-archetype-type + (c) removal floor + (d) low-conf suppression**; **(iii) deferred on circularity**; **F6 informs, does not block** §4. Grok Q3 (mode-flag) parked as candidate-to-vet; Grok Q2 (floor formula) → §4 numbers. Next: Grok Q1 lived removal-count delta on BR + WU. This request doc is retained as the vetting audit trail.


**Role of this doc (governance):** Chat-role architecture vetting of a **sealed-MTG framework assumption** (F6, raised by Anthony 2026-06-25, logged in `phase_10c_color_pair_ceilings_investigation_brief.md`). The assumption is **flagged, NOT adopted** — this request exists to vet it before it reshapes the color-pair ceilings §4. Contains an embedded **bounded Grok sub-question** (sealed-domain spot-check only).

**Data-source lock (per 2026-06-17 Grok governance):** reason only from the committed files named below. Do **not** crawl the repo (stale-doc risk). Non-planning role: produce a recommendation + risks, not a plan change. Freshness pinned to the state after `phase_10c_decisions.md` D10c-11.

**Committed files in scope:**
- `phase_10c_color_pair_ceilings_investigation_brief.md` (the finding, §3 mechanism map F1, depth-operationalization F2/F3, design space F4, anchor set F5, and the new F6).
- `phase_10c_decisions.md` D10c-11 (the lived N=2 result that surfaced F6) and D10c-9 (the UB proof case).
- `marvel_lived_label_capture_worksheet.md` (Anthony's lived labels).
- Profiler output `phase_10a_profiler_outputs/msh_*150313Z.json` (emitted types + removal_density + anchor_cards, quoted inline below so you need not open it).

---

## 1. The current mechanism (from F1, exact)

The profiler assigns each color pair one **archetype type**; the type imposes a removal-density **ceiling**, composed with the color-prior as:

```
final_removal = min(color_prior_estimate, type_ceiling)
```

Type ceilings (prompt v4): synergy-payoff 1.0–2.5 · spell-velocity 1.5–3.0 · aggro color_prior−1.0 · control color_prior+ · midrange ≈ color_prior · combo 1.0–2.0 · novel = no ceiling.

**Known bug (D10c-9, UB proof case):** this is the **minimum of two upper bounds with no floor**. A removal-deep pair that classifies to a low-ceiling type has its real removal access silently discarded (UB: 6.0 color-prior → 2.0 type cap). The brief's lead fix candidates are **(c)** add a color-pair removal *floor* so a removal-deep pair is never cut below what it has, and **(d)** suppress the type-ceiling on a low-confidence fit.

## 2. The new finding (F6) that may go deeper than the bug

Anthony's lived Marvel play (D10c-11): Marvel is **deliberately designed so every one of the 10 color pairs is playable, and most pairs support more than one archetype** depending on which engine/payoff cards you open. If true, the ceiling's **unit** is wrong — it keys off the *pair* (or the pair's single assigned *type*), but a multi-modal pair has **no single removal appetite**. Three lived examples, each from the same committed pool:

| Pair | Mode A (model's call) | Mode B (Anthony's lived call) | Removal appetite differs? |
|---|---|---|---|
| **WU** | `synergy-payoff` @2.5 — "Second Draw Value" tempo engine (King T'Challa, Kid Loki, draw-two payoffs); wants enabler slots | `control` — stabilize + protect key pieces, grind with flash interaction | **Yes** — Mode B wants *more* interaction |
| **BR** | `aggro` @4.5 — "Villain Aggro" menace tokens (Madame Hydra, Crossbones); proactive beatdown | `midrange` — villain synergy + removal + direct damage, grindy/sac-centered | **Yes** — and note the model's own 4.5 is incoherent *for aggro* |
| **WG** | `midrange` @2.5 — "Hero Counters" fair value | `synergy-payoff` — heavy +1/+1 counter + landfall payoff engine; wants enabler slots | **Yes** — Mode B wants *less* removal |

In each case **both builds are real and reachable from one pool** — the disagreement between the model and lived play is not an error, it's two valid modes of a multi-modal pair (D10c-11: zero clear misses across all 10).

## 3. The decision to vet

**Q1 (the fork).** Given multi-modality, which ceiling **unit** is correct?
- **(i) per-color-pair** constant — rejected already (color-blind = the original bug).
- **(ii) per-archetype-type** (current) + the (c) floor + (d) low-conf suppression — does fixing color-blindness this way *suffice*, accepting that the profiler commits to one type per pair and the ceiling follows that commitment?
- **(iii) build-conditional** — derive removal appetite from the **engine/payoff cards actually in the build**, not the pair or its assigned type. Most faithful to F6, most complex.

**Q2 (the hole I want stress-tested).** Option (iii) and, to a lesser degree, the (c) floor risk **circularity**: the Oracle's optimizer *chooses the build* (which cards make the 23), but if the removal ceiling is conditioned on the build's payoff density, then the ceiling depends on the very thing it's shaping. Is build-conditional ceiling-setting coherent, or does it need a fixed-point / two-pass formulation (pick a provisional mode → set ceiling → optimize → re-check mode)? Or does this collapse to "the profiler already commits to one mode per pair, so (ii) is the honest ceiling and (iii) is over-reach"?

**Q3 (scope discipline).** Is F6 a reason to **widen** the ceilings work, or a reason to **hold** it? The brief's §4 gate already defers ceiling *numbers* pending lived anchors + a built depth signal. Does multi-modality argue we should NOT tune per-type ceiling numbers at all until the unit question is settled — i.e., F6 *blocks* §4 rather than just informing it?

## 4. Bounded Grok sub-question (sealed-domain only — do not answer Q1–Q3)

Narrow domain spot-check, no planning: **In limited/sealed, does a single two-color guild pair's removal *requirement* actually swing materially between its viable archetypes** (e.g. a proactive token-aggro build vs. a grindy sacrifice-midrange build in the same colors), enough that one removal target for the pair would mis-serve one of the builds? Answer from sealed/limited norms (17lands-style usage intuition welcome), citing the *kind* of evidence, not our specific cards. This calibrates how much Q1's option (iii) is worth.

## 5. What a good response returns
- A recommendation on Q1 (ii vs iii), with the **circularity** verdict on Q2 explicit.
- A Q3 call: does F6 **block** per-type ceiling-number tuning, or merely inform it?
- Risks/holes in whichever option is recommended.

**Out of scope:** picking ceiling *numbers* (still gated on lived anchors + the F3 depth signal), and any change to the profiler's type emission. This is purely about the **ceiling unit/object**, upstream of numbers.
