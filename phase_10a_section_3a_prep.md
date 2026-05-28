# Phase 10a §3a — Stage 1 Audit Scope Extension: Pseudo-Removal Weight Cross-Stage Dependency

**Type:** Cowork-drafted prep content for Phase 10a §3a.
**Drafted:** 2026-05-28 (Cowork Session, post-§3e Grok consult).
**Source brief:** `phase_10a_profiler_production_brief.md` §3a (line 69-80).
**Disposition:** Claude Code reads this file during the Phase 10a §3a execution session and incorporates the additional audit scope (§1 below) into `phase_10a_investigation.md` §3a's audit table. This file is a **scope-extension supplement**, not a replacement for the brief's existing §3a deliverable — Code follows the brief's §3a table format and adds the rows specified here.

Once §3a is committed to the worktree, this file can be deleted or retained as historical reference per the project pattern.

---

## §0 What this prep adds

The brief's §3a audit (line 71) currently lists eight Stage 1 `base_quality` coefficients to audit for set-agnosticism: `ALPHA_CLASS`, `ALPHA_EVASION`, `ALPHA_CA`, `ALPHA_MODAL`, `ALPHA_SINK`, `ALPHA_DEF`, `PIP_PENALTY`, `SMALL_BODY_PENALTY_WEIGHT`. These are the **scoring coefficients** that produce per-card `base_quality` scores.

**What's missing from that list.** Stage 1 also produces two boolean classification flags and a fractional weight that the LP (Phase 7+8) and now the §4.4 profiler (Phase 10a §3e Decision 3) both consume:

- `is_removal: bool` (per-card flag for hard removal)
- `is_pseudo_removal: bool` (per-card flag for soft/conditional removal — -X/-X effects, fight effects, freeze/tap-down, "can't attack or block")
- **0.5 weight** applied to `is_pseudo_removal` cards when computing deck-level `removal_eq` rollup

The 0.5 weight is **newly cross-stage load-bearing** as of 2026-05-28 — §3e Decision 3 instructs §4.4's prompt template to use the same 0.5 weight when the profiler computes observed removal density, so the §3e priors' "slot count" units stay consistent with the LP's `removal_eq` units. Before §3e Decision 3, the 0.5 weight was Stage-1-internal and the audit didn't need to assess it for cross-stage drift risk. After §3e Decision 3, it does.

**This prep doc surfaces the scope extension.** §3a's audit table should include rows for the two flags + the 0.5 weight in addition to the eight `base_quality` coefficients. The audit asks the same set-agnosticism question for each: "Was this calibrated against SOS-specific data, and if so, what's the bias risk for a non-SOS set?"

---

## §1 Additional audit table rows (for inclusion in §3a's table)

Code adds these three rows to the §3a audit table per the brief's column format (`Feature | Calibration source | Set-agnostic confidence | Mitigation if low`).

### Row N+1: `is_removal` classification logic

| Field | Value |
|---|---|
| Feature | `is_removal: bool` (Stage 1 per-card flag) |
| Calibration source | Phase 5/6 rule-set against SOS cards + LLM-override fallback for low-confidence cases. Rule-set anchors are SOS-specific (e.g., specific destroy/exile templates seen in SOS commons-uncommons). |
| Set-agnostic confidence | **Medium.** The "what counts as removal" definition is largely color-pie-stable across sets (destroy creature, exile creature, deal lethal damage), but specific oracle-text templates and edge cases (e.g., "destroy target attacking creature," "Exile target tapped creature") may need set-specific extensions. The LLM-override fallback catches some of this, but it's reactive, not preventive. |
| Mitigation if low | Re-run the classification logic on a new-set's card list and audit the boundary cases (cards the rule-set marks `False` but a human would mark `True`, and vice versa). Phase 7 already established the precedent for extending `is_removal` (BG pseudo-removal extension); this is the same shape of work for any new set. |

### Row N+2: `is_pseudo_removal` classification logic

| Field | Value |
|---|---|
| Feature | `is_pseudo_removal: bool` (Stage 1 per-card flag) |
| Calibration source | Phase 7 introduced the flag for BG pseudo-removal cases; rules expanded in subsequent phases. Anchors are SOS examples (specific -X/-X effects, fight effects, freeze cards observed in SOS). |
| Set-agnostic confidence | **Medium-low.** The category "pseudo-removal" is conceptually stable (effects that disable a threat without permanently removing it), but the boundary is fuzzier than `is_removal`. Specific examples vary heavily by set: -1/-1 counters in one set, -2/-2 effects in another, "creature gets -X/-X until end of turn" in a third. Edge cases (e.g., "this creature can't be blocked by creatures with power 2 or greater" — is that pseudo-removal of large creatures?) are genuinely judgment calls. |
| Mitigation if low | Same re-classification pass as `is_removal` for a new set. Flag any new set's pseudo-removal effects that don't fit the existing rule-set, and decide at audit time whether to extend the rules or accept the omission. Cross-stage impact: pseudo-removal misclassification now affects (a) LP's `removal_eq`, (b) §4.4 profiler's observed_density vs. §3e prior comparison. Both consume the same flag. |

### Row N+3: 0.5 pseudo-removal weight (cross-stage)

| Field | Value |
|---|---|
| Feature | **0.5** — the fractional weight applied to `is_pseudo_removal: True` cards when computing deck-level `removal_eq` rollup. Now also consumed by §4.4 profiler per §3e Decision 3. |
| Calibration source | Phase 7 set the weight at 0.5 as a "first-cut" value — half-credit for soft removal vs full credit for hard removal. No empirical derivation; chosen as a defensible compromise between "ignore pseudo-removal" (0.0) and "treat as full removal" (1.0). |
| Set-agnostic confidence | **Low.** The 0.5 figure is conventional, not principled. Sets with strong pseudo-removal (e.g., a set pushing -3/-3 effects at common, or a set where fight effects are reliably one-sided) may warrant a higher weight; sets with weak pseudo-removal (mostly -1/-1 effects on toughness-3+ creatures) may warrant a lower weight. **The cross-stage promotion via §3e Decision 3 raises the stakes:** before, a wrong weight only affected LP behavior (one consumer); now it affects LP and §4.4 profiler (two consumers, on different scales). |
| Mitigation if low | **Two-path mitigation, Anthony picks at §3a close.** Path A (preferred for Phase 10a): keep 0.5 as the locked cross-stage value, document the low-confidence assessment in §3a, and flag the weight for re-derivation as a Phase 11 / future-set onboarding task. Path B (heavier): redesign Stage 1 to emit the actual `removal_eq` weight per card (per pseudo-removal subtype) rather than a single boolean × fixed weight, which lets the LP and profiler both consume a more nuanced signal. Path B is out of Phase 10a scope; Path A is the recommended Phase 10a action with Path B explicitly enqueued for future work. |

---

## §2 Cross-stage dependency callout

A note for §3a's deliverable section (post-table, before the "Reading the result" guidance at brief line 80):

> **Cross-stage dependency note (2026-05-28).** The 0.5 pseudo-removal weight is consumed by three downstream systems: Stage 1's deck-level `removal_eq` rollup, the Phase 7-8 LP's removal structural gate, and the §4.4 profiler's observed-density-vs-§3e-prior comparison. A change to this value cascades across all three. Any §3a outcome that recommends adjusting the 0.5 weight should be coupled with a coordinated update across all three consumers in a single brief amendment, not patched piecemeal. This dependency was introduced by §3e Decision 3 (filed 2026-05-28); before that, the 0.5 weight was Stage-1-internal.

---

## §3 Validator claim addition for §3a

The brief's §3a doesn't explicitly enumerate validator claims (the audit's outcome is judgment-based, not numeric per line 80). Cowork suggests Code add one explicit validator-readable claim covering the scope extension:

**Claim §3a.X (REQUIRED).** `phase_10a_investigation.md` §3a's audit table includes rows for `is_removal`, `is_pseudo_removal`, and the 0.5 pseudo-removal weight in addition to the eight `base_quality` coefficients listed in the brief at line 71. Each new row has the four columns from the brief's prescribed format (Feature / Calibration source / Set-agnostic confidence / Mitigation if low) filled in.

This claim makes the scope extension auditable post-§3a-commit — Code can verify it ran the extended scope, not just the brief's original eight coefficients.

---

## §4 Coupling to §3e and the four D10a-<N> entries

The §3e prep doc's §6 (post-Grok consult) enumerated four D10a-<N> entries Code files when §3e lands. Decision 3 (explicit 0.5 pseudo-removal weight in §4.4 prompt) is the one that creates §3a's new dependency. When Code files Decision 3's D10a-<N> entry, the audit-trail note should reference §3a's extended scope by D10a-<N> identifier so the chain is visible.

The audit-trail chain: §3e Decision 3 introduces cross-stage 0.5-weight load-bearing → §3a prep extends audit scope to cover the 0.5 weight → §3a audit outcome determines whether 0.5 is held or queued for re-derivation → §4.4 prompt template references the audit outcome via the same D10a-<N> reference.

---

## §5 Disposition

When Phase 10a §3a lands in `phase_10a_investigation.md`:
- This file becomes redundant as forward-looking input.
- Anthony's call whether to delete, archive, or retain as drafting history. Per the pattern set by `phase_10a_section_3b_i_prep.md` and `phase_10a_section_3e_prep.md`, "retain if cheap" is reasonable — this file is cheap to retain.
- The canonical §3a lives in the worktree investigation doc.

If §3a in-session refinement diverges substantively from this draft, the divergence is recorded in `phase_10a_decisions.md` as a D10a-<N> entry.

---

**End of §3a prep.**
