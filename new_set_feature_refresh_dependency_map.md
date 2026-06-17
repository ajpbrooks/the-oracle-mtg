# New-Set Feature-Refresh — Dependency Map & Decision Menu

**Status:** Working reference. The **profiler/optimizer half is validated** (shipped on Marvel); the **feature half is a catalog of options**, most never run per-set-on-release.
**Last updated:** 2026-06-17 (Cowork — converted from skeleton to decision menu; reality-synced against the shipped Marvel/MSH profiler onboarding).
**Owner:** Cowork (project management).
**Promotes to:** when an item is greenlit and run for the first time, its one-line catalog entry graduates into a full step-by-step procedure in `NEW_SET_ONBOARDING_RUNBOOK.md` (or a sibling feature-refresh runbook).

---

## 0. What this doc is — and the discipline that keeps it honest

**This IS:** (a) a **catalog** of every Oracle feature that *could* be refreshed when a new set drops, what each needs, its rough cost, and whether it's one-time or per-set; (b) a **per-set go/no-go checklist** (§6) for deciding which to actually run at onboarding time.

**This is NOT a procedure for the feature half.** Most feature-side rows have **never been executed for a brand-new set**. Writing them as step-by-step SOP would be documenting theory as fact — the doc-level version of the project's "unvalidated structural targets" lesson. **Catalog depth = one line per item until it is actually greenlit and run; only then does it graduate to procedure.**

**Boundary with the runbook:** `NEW_SET_ONBOARDING_RUNBOOK.md` covers **Stage 0 → validated profile artifact** and stops there. This doc covers the **other half**: validated profile → each downstream feature.

**Boundary with the orchestrator:** the Stage 2/3 live-consumption / API / data-contract workstream is parked (PROJECT_STATE 2026-06-12). Where a dependency touches it, this map marks ⏸️ and stops.

---

## 1. Status & cadence legend

**Mechanism status:** ✅ exists + validated/repeatable · 🟡 exists but manual/not-yet-repeatable · ❌ not built yet · ⏸️ out of scope (parked)
**Cadence:** **PER-SET** (recurs every release) · **ONE-TIME** (build once, then it's just per-set refresh) · **N/A** (set-agnostic, nothing to do)

---

## 2. Master catalog

| Feature / Step | Status | Cadence | What a new set requires | Rough cost | Depends on |
|---|---|---|---|---|---|
| **Data refresh** | ✅ | PER-SET | Pull complete bulk for the new set code(s) from Scryfall | Trivial (scripted, ~min) | — |
| **Profiler → profile artifact** | ✅ | PER-SET | Run profiler → screen → edit pass → type-label lock → validate → commit | ~1 hr (28-min run + ~30-min edit pass) | data refresh |
| **Archetype engines** (`role_taxonomy`) | 🟡 | PER-SET | Hand-author one `EngineTemplate` per archetype (~200 lines structured config each: roles, events, markers, weights, `set_tag`, `preferred_colors`); pass `audit_engine.py` (7 checks) + smoke test | **High — the dominant manual cost.** ~10 engines/set; days, not hours | profiler archetype IDs |
| **Synergy graphs** | ✅ | PER-SET | Build + deploy graphs for the new engines (`scripts/deploy_synergy_graphs.py`; `*.pkl` gitignored) | Low (scripted, once engines exist) | engines |
| **Synergy Finder** (UI) | ✅ for built engines | PER-SET | Expose the set's engines in UI (`set_tag` + UI entry point) | Low–med | graphs |
| **Bridge Cards** (UI) | ✅ for built engines | PER-SET | Same graph dependency as Synergy Finder | Low | graphs |
| **PPR Scanner** | ❌ (adapter unbuilt) | ONE-TIME build, then PER-SET | profiler→consumer **adapter** (one-time), then sweep CSVs (`sweep_engine.py`) + settled price data per set | Adapter = med one-time; then low/set | adapter; sweeps; prices |
| **Card Database** | ❌ (adapter unbuilt) | ONE-TIME build, then PER-SET | Same adapter; sweep regen per set | Shares adapter cost | adapter; sweeps |
| **Cross-Engine** | ❌ (adapter unbuilt) | ONE-TIME build, then PER-SET | Same adapter; sweep regen per set | Shares adapter cost | adapter; sweeps |
| **Deck Builder** | ✅ | N/A | None — already functional, set-agnostic | Zero | — |
| **Stage 2/3 live profile consumption** | ⏸️ | — | Stages read profiler `profile` / `directional_priors` | Parked (orchestrator) | orchestrator |

**Honest takeaway:** the profiler half is validated; the engine→graph→Synergy/Bridge half is real but **manual and never run per-set-on-release**; the PPR/Card-DB/Cross-Engine half is blocked on a **one-time adapter that doesn't exist for any set yet**.

---

## 3. Dependency chains (why the decision surface is small)

```
data refresh ──> profiler → profile artifact          [✅ validated — runbook covers this, always run]
                    └─> [FORK A] author engines (~10, hand-authored + audited)   [🟡 PER-SET, dominant cost]
                           └─> synergy graphs (deploy)  [✅ low]
                                  ├─> Synergy Finder UI  [✅ low]
                                  └─> Bridge Cards UI    [✅ low]

[FORK B] PPR adapter   [❌ ONE-TIME build]  ──> sweep regen (per set) + settled prices
                                              └─> PPR Scanner / Card Database / Cross-Engine

Stage 2/3 live consumption  ──  ⏸️ orchestrator workstream (parked)
```

**You are not making 10 per-set choices — you are making 2 root forks** (§5). Everything else is a downstream consequence of those two, the always-run profiler path, or the parked orchestrator boundary.

---

## 4. New-set wrinkles — status against the shipped Marvel run

| Wrinkle | Status after Marvel/MSH onboarding |
|---|---|
| **Multi-set-code sealable pool** (MSH + MAR) | ✅ **CLOSED.** Multi-code loader (`a703342`) shipped; pool loads at **314** (msh 256 ∪ mar 58). |
| **Card-count verification** (the "~384" guess) | ✅ **CLOSED.** Actual sealable pool = **314**, not ~384. |
| **New mechanic: Power-up** | 🟡 **PARTIAL.** *Profiler* absorbed it cleanly — 0 novel types, Grok agreed 9/10 (RG carries it). The *engine-side* question (does Power-up map onto the REPEATED/ONE_SHOT role taxonomy?) is **untested** because no Marvel engines were authored — opens only under Fork A. |
| **Price instability on a days-old set** | 🟢 **OPEN (calendar).** No settled non-foil market for weeks → PPR signal is noise. Record the trustworthy-output window before relying on PPR for any new set. |

---

## 5. The two root forks (decide these per set; everything cascades)

**FORK A — Author engines for this set?**
- **Yes** → graphs + Synergy Finder + Bridge become available for the set. Cost: the dominant per-set manual effort (~10 hand-authored engines + audits).
- **No** → the entire lower-left chain is skipped for this set; profiler/optimizer path is unaffected.
- **Decision trigger:** author **only if** the set's archetypes are actually being exposed in Synergy Finder / Bridge in the product you're shipping. Under sealed-optimizer-first scoping these are speculative/legacy-revival features → default **defer**.

**FORK B — Build the PPR adapter? (one-time, not per-set)**
- The §5-PASS gate that deferred it is **cleared** — it's buildable now, independent of any set, validatable against SOS/TMNT via stale-sweep refresh.
- **Decision trigger:** build **only if** you intend to ship PPR Scanner / Card Database / Cross-Engine. Note: even once built, PPR output is untrustworthy on a fresh set until prices settle (§4), so there's no urgency tied to a release date.
- Default: **leave unbuilt** until one of those three features is committed to the product.

**Out of scope:** Stage 2/3 live consumption ⏸️ — orchestrator workstream, parked.

---

## 6. Per-set onboarding go/no-go checklist

Run at each new-set onboarding, *after* the profile artifact is validated (runbook complete):

1. **Always run** (the validated profiler half): data refresh → profiler → screen → edit pass → validate → commit. *(See `NEW_SET_ONBOARDING_RUNBOOK.md`.)*
2. **FORK A — author engines for this set? [ Y / N ]**
   - Decision trigger: are this set's archetypes being exposed in Synergy Finder / Bridge in the shipped product?
   - If **N** (default under current scoping): skip engines, graphs, Synergy Finder, Bridge for this set. Record the "defer" decision.
   - If **Y**: author ~10 engines → audit → deploy graphs → expose in UI. *(First time this runs, capture the steps → graduate to runbook procedure.)*
3. **FORK B — is the PPR adapter needed yet? [ build / skip ]** *(one-time; revisit only if PPR / Card DB / Cross-Engine is being shipped)*
   - If building: it's a standalone brief + Code build, validatable on SOS/TMNT — not gated on this set.
   - If a fresh set: note prices are noise for ~N weeks before PPR is trustworthy.
4. **Record the decisions** (a dated line per fork) so the next set inherits the rationale, not a blank slate.

**Marvel/MSH instance (recommended default):** Fork A = **defer** (sealed-optimizer-first; engines not shipping for Marvel). Fork B = **skip** (no PPR commitment; prices unsettled anyway). Net: nothing past the already-shipped profiler half. → confirm with Anthony at onboarding.

---

## 7. How this doc evolves

1. Cowork maintains the catalog (§2) + forks (§5) + checklist (§6).
2. The first time a fork is greenlit and run, capture the real steps and **graduate that item from one-line catalog entry → procedure** in the runbook.
3. Unbuilt rows (PPR adapter) stay ❌ until built; the map tracks them, it does not pretend they're done.
4. Each set's go/no-go decisions get a dated record (here or in the decision log) so rationale carries forward.
