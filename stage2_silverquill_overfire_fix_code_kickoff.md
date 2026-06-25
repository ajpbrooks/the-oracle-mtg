# Code Kickoff — Stage 2 Silverquill Over-Fire Fix (2026-06-25)

**Handoff:** Cowork (drafts/owns) → Claude Code (implements). **Model: Opus 4.8.** **Validator gate: REQUIRED** (oracle-validator on the 6/6 claim). **Investigation-first: §3 committed before §4.** Branch: fresh worktree off master (name it in the kickoff; don't spawn an internal `.claude/worktrees/`). Git is Code/Anthony — Cowork never runs git.

**Read first:** `stage2_silverquill_overfire_diagnosis_2026-06-25.md` (Findings 1–4 — the full Cowork diagnosis this brief implements).

---

## §1 — Context (diagnosis already done)

Stage 2 mis-picks **BW Silverquill** on 3/6 lived SOS pools (Pool_3 Witherbloom, Pool_5 Prismari, Pool_6 Lorehold). Diagnosis (committed): the handover brief's "under-weights archetype / re-weight ALPHA" hypothesis is **REFUTED** — quality is tied; the archetype **premium** is the swing term and it favors Silverquill. Root cause (Findings 2–4):
- `_archetype_premium = avg_quality(tagged top23) × depth_factor`. Silverquill's engine tags **20–25 of ~76** nonland cards (2–3× any other engine), all **B/C tier (never S/A)**, so depth saturates and avg_quality ≈ avg_top23 → **the premium degenerates into a second copy of the quality term**, and BW (strongest pair) wins by double-counting quality.
- Precise locus: **Role 2 `creature_targeting_spell` (weight 1.0)** in `SOS_SILVERQUILL_REPARTEE_ENGINE` (role_taxonomy.py:5940) matches the entire removal + combat-trick suite of any pool. Generic interaction is being counted as archetype membership.

**Do NOT "fix" this by re-weighting `ALPHA_ARCHETYPE_PREM`** — the diagnosis shows that makes it worse.

## §2 — Goal

Restore Silverquill precision so the picker hits **6/6** on the lived SOS anchors — fix Pool_3/5/6 **while holding the 3 current HITs** (Pool_1/2 Silverquill, Pool_4 Lorehold) — without re-weighting the Stage 2 ALPHAs and without breaking the other four engines' classifications.

## §3 — Investigation FIRST (commit before §4)

1. **Quantify the fuel mechanism.** For each SOS pool, decompose Silverquill's tags by which role fired: how many cards are tagged via Role 1 `repartee_payoff` only, Role 2 `creature_targeting_spell` only, Role 3, or combinations. Confirm the prediction: the bulk of tags (and the premium mass) come from Role 2 generic interaction, and Pool_1/2 (true Silverquill) have meaningfully more Role-1 payoff density than Pool_3/5/6.
2. **Confirm the degeneracy quantitatively.** For each pool, report Silverquill's `archetype_premium` and `avg_top23` side by side — show premium ≈ avg_top23 (the echo). Do the same for a genuine engine (e.g. Lorehold) to show a healthy premium sits *below* avg_top23 and tracks real density.
3. **Enumerate fix levers (do NOT pick silently — surface to Anthony, §7):**
   - **(L1) Payoff-conditional fuel.** Role 2 "fuel" cards count toward Silverquill membership/premium **only if the pool clears a Role-1 payoff threshold** (≥N real Repartee/heroic payoffs). No payoffs → the removal suite is just removal, not Silverquill. (Engine- or tag-level.)
   - **(L2) Distinctiveness-weighted premium.** Make `_archetype_premium` reward distinctive synergy, not breadth of generic-good cards: tier-weight it (S/A heavily, C ~0) and/or require a minimum S/A core for an archetype to register premium at all. **General** — protects against any over-broad engine, not just Silverquill.
   - **(L3) Down-weight/retier Role 2** so generic creature-targeting spells land at noise/C and don't saturate depth. (Risk: must not starve true Silverquill pools of their fuel signal — pairs with L1.)
   - Note from the diagnosis: a **bare tag-threshold raise to A/S-only is NOT viable alone** (Silverquill emits no S/A → it would zero on Pool_1/2 too).
4. **Pick the minimal lever set** that the §3 data supports — prefer the most **general, least-hacky** combination (L1+L2 is the likely answer: L1 stops fuel-without-payoff; L2 hardens the premium for all engines). Record the choice + rationale before coding.

## §4 — Implementation (after §3 committed)

- Apply the chosen lever(s) in the smallest surface: engine def (role_taxonomy) for L1/L3, `_archetype_premium` (stage2) for L2. Keep thresholds/weights in one inspectable place.
- **Do NOT delete Role 2** — Silverquill genuinely wants creature-targeting fuel *when payoffs exist*. The fix is conditionality/weighting, not removal (Finding 4).
- Re-run all 6 SOS pools + dump the per-engine tag counts, tiers, and the Silverquill-vs-expected premium decomposition (the §3 tables) post-fix.

## §5 — Validation (the gate)

- **6/6 on the lived SOS anchors:** Pool_3→Witherbloom, Pool_5→Prismari, Pool_6→Lorehold now win; Pool_1/2→Silverquill and Pool_4→Lorehold still win. This is the hard gate.
- **No collateral regression:** the other four engines' tag counts / tiers on all 6 pools are unchanged (or changed only as intended by L2). Report a before/after table.
- **Orchestrator snapshot updated** (`tests/test_orchestrator.py` records the Stage-2 pick snapshot) — it should now read 6/6, and the full orchestrator gate must still PASS (6/6 Optimal builds).
- **oracle-validator** on the 6/6 + no-regression claim, from the committed artifacts.
- Honest-N caveat: SOS is the calibration set (6 pools). State that 6/6 here is fit-to-SOS; generalization to other sets rides on the per-set engine/profiler workflow, not this fix.

## §6 — Scope / OUT OF SCOPE

- **Do NOT** re-weight `ALPHA_ARCHETYPE_PREM` or other Stage 2 ALPHAs as the fix (diagnosis-refuted).
- **Do NOT** touch ceilings / profiler / Stage 1 / Stage 3 / the LP.
- **Do NOT** delete Role 2 or gut the Silverquill engine — precision via conditionality/weighting only.
- If L2 (premium robustness) changes behavior for other engines, that's in-scope **only** insofar as it must not break their correct picks; flag-and-stop if it forces a wider recalibration.

## §7 — Decisions surfaced for Anthony (fill during/after §3)

1. **Lever choice:** L1 (payoff-conditional fuel) vs L2 (distinctiveness-weighted premium) vs L1+L2 vs L3. Cowork lean: **L1 + L2** (L1 fixes the conceptual error; L2 generalizes the premium so no future engine can echo quality).
2. **Generalize L2 to all engines, or scope to the premium formula globally?** (Recommended global — it's a formula robustness fix, not Silverquill-specific.)
3. **Payoff threshold N for L1** (how many Role-1 payoffs make the pool "Silverquill"). Derive from the Pool_1/2-vs-3/5/6 Role-1 density gap in §3, not a guess.

---

**Definition of done:** §3 investigation committed (role-decomposition tables + degeneracy confirmation); chosen lever(s) implemented minimally; 6/6 on lived SOS anchors with the 3 HITs held and no collateral engine regression; orchestrator snapshot updated to 6/6 + full gate PASS; oracle-validator PASS on committed artifacts; §7 decisions recorded. Then back to Cowork to close (a) and pivot to (b) the integration/demo spine.
