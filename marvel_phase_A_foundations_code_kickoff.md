# Code Kickoff — Marvel Phase A: foundations + measurement instrument

**Cowork → Code handoff (2026-07-09).** Roadmap: `marvel_full_buildout_roadmap_2026-07-09.md`.
**Goal of Phase A:** make a Marvel (`msh`) pool run Stage2→Stage3 end-to-end via the parked
profiler→engine adapter, so its build can be **measured** against Anthony's lived builds in
Phase B. This is the instrument, NOT the product — the adapter is capped 3/6 and every
Marvel build it emits must be labeled provisional. **Model:** Opus 4.8 (Code default).
**Investigation-first:** §1 reports back BEFORE any §2 code. **Worktree:** `the-oracle-mtg-marvel-phaseA`, branch `marvel-phase-a` off master (`11a3384`). Report back, do NOT merge.

## Authoritative context
- `orchestrator.py` L23-28 (SOS-only, states the seam is unbuilt) · `stage2_archetype_selector.py`
  `SOS_ENGINES` (L196), `_archetype_premium`→`SOS_ENGINES.get` (L445), `select_archetypes` (L664)
  · `stage3_lp.py` imports `SOS_ENGINES` (L69), `archetype_premium`→`SOS_ENGINES.get` (L176),
  build path `SOS_ENGINES.get` (L601).
- Parked engine source: branch `profiler-engine-adapter` (`ProfilerEngine`, on origin) +
  `stage2-profiler-premium`@`a0b468f`. Committed Marvel profile:
  `phase_10a_profiler_outputs/msh_claude_opus_4_6_20260614T150313Z_screened.json`.
- Pool loader: branch `marvel-multicode-pool` (§5 PASS, unmerged); also a `marvel-onboarding`
  branch — **check what each contains before duplicating**.
- Player-pool ingestion reference: `marvel_capture/validate_capture.py` already resolves a name
  list against `marvel_msh_card_data.json` and reuses `removal_depth.py`; reuse its resolver.

## §1 — Investigation (mandatory; REPORT BACK before §2)
1. **Seam census.** Enumerate every read of `SOS_ENGINES` (and `ARCHETYPE_NAMES`) across
   stage2/stage3/orchestrator. Confirm the *only* coupling is `dict[archetype] -> EngineTemplate`
   (i.e. the stages don't reach into SOS-specific globals elsewhere). Report the full call list.
2. **Adapter shape.** From `profiler-engine-adapter`: what does `ProfilerEngine` consume (the
   screened profile JSON?) and does it produce objects duck-compatible with the `EngineTemplate`
   interface the stages use (whatever `SOS_ENGINES.get(archetype).<attrs>` touches — enumerate
   those attrs)? Report the gap between adapter output and the `EngineTemplate` contract.
3. **Onboarding branch state.** Diff `marvel-multicode-pool` and `marvel-onboarding` vs master;
   report what's needed to land Layer 1 (pool loader + C10c-3 `output_glob` repoint) and whether
   `validate_acceptance` currently passes for msh on either branch.
4. **Ingestion contract.** What exact card/pool object shape does `stage2.select_archetypes`
   expect as input (fields on each pool card)? Report it so ingestion targets the real contract.
**Stop and report §1 + a proposed §2 design.** If the adapter is NOT duck-compatible with
`EngineTemplate`, flag the adapter shape (that's Phase B-adjacent) — do not silently rewrite it.

## §2 — Implementation — after §1 sign-off
1. **`engines_for(set_code)` resolver.** New function (home TBD in §1 — likely `role_taxonomy`
   next to `engines_for_set`): `sos`/`tmt` → authored engines (existing); `msh` →
   adapter-derived engines over the committed msh screened profile. Returns the same
   `dict[archetype -> EngineTemplate-compatible]` shape.
2. **Thread it through, no behavior change for SOS.** Replace the hardcoded `SOS_ENGINES.get`
   sites in stage2/stage3 with the resolved dict for the active set. **Regression guard:**
   `--set sos` runs must be byte-identical to today (the orchestrator snapshot gate + the 5/6
   result must not move). SOS is the canary.
3. **Parameterize `orchestrator.py`** off SOS-only: accept `--set msh`, load the msh engine dict,
   run the ingested pool. Keep the SOS dev harness path working unchanged.
4. **Opened-pool ingestion.** A small module (reuse `validate_capture.py`'s resolver) that turns
   a `marvel_capture/*.md` (or a plain name list) into the Stage-2 pool contract from §1.4.
5. **Provisional firewall.** Any Marvel build path stamps `provisional=True` / a visible
   "adapter-sourced, not validated" marker in output. No Marvel build may be presented as a
   recommendation.

## §3 — Validation gate
- **SOS regression:** `python tests\test_orchestrator.py` GATE PASS (snapshot unchanged);
  `python -m demo.test_smoke` 4/4; the 5/6 SOS result unmoved. **This is the acceptance bar for
  Phase A** — the seam must be invisible to SOS.
- **Marvel end-to-end:** `--set msh` on one lived pool produces a Stage3 build without error,
  stamped provisional. (Quality is NOT judged here — that's Phase B.)
- oracle-validator confirms the SOS regression table; do not self-certify.

## Stop-and-report triggers
- Adapter output not duck-compatible with `EngineTemplate` → report; do not reshape the adapter.
- Any SOS regression in the snapshot/5-of-6 → stop; the seam must be behavior-preserving for SOS.
- Ingestion needs a pool field the capture format doesn't carry → report; don't invent data.
- Change reaches into engine *quality* (premium math, affinity data) → out of Phase A scope, flag.

## Scope
Phase A is plumbing + instrument only. It does **not** attempt to make the Marvel build good —
that's the Phase B door decision (author vs profiler-fix). Firewall the provisional build; keep
SOS byte-identical; report §1 before coding.

---

## §1 SIGN-OFF + RULING (Cowork + Anthony, 2026-07-09)

**§1 investigation ACCEPTED.** Scope collapsed as reported: Layer 1 already on master;
EngineSet seam already exists on `stage2-profiler-premium` (master+1); adapter duck-compatible
(no stop-and-report). Phase A = land + wire + ingest + firewall.

**GOVERNANCE RULING — Option A (Anthony ratified).** Rebase/cherry-pick the single
`stage2-profiler-premium` commit onto `marvel-phase-a` as the base. Rationale: premium fires
only for `is_profiler_engine`, so SOS/TMNT and any future *authored* Marvel engines are
untouched; A is the *fairer* Phase B instrument (measures the profiler route's real 3/6 ceiling,
not a 0/6 strawman); forecloses neither Phase B door (premium is orthogonal to the affinity-data
cap); more reversible than B's surgery. **Two binding conditions:**
1. **Provisional, not a verdict.** Landing the premium is NOT a vote for the profiler route.
   Stamp/document the Marvel build as the provisional instrument; the Phase B author-vs-profiler
   fork stays fully open.
2. **SOS canary is a hard gate.** The ruling is contingent on §3 SOS byte-identical actually
   passing (snapshot gate + 5/6 unmoved). If SOS moves one point → STOP and report; do not
   proceed on a base that regressed SOS.

**Q2 — §3 pool: the example is sufficient.** §3 is a plumbing bar (stamped build, no error), not
a quality judgment. Use `_example_event.md` (commit it as a tracked fixture). Reserve real lived
pools for Phase B measurement.

**Q3 — tracked-dependency discipline.** Ingestion module depends ONLY on already-tracked code
(`removal_depth.build_card_index` + `marvel_msh_card_data.json`) — no untracked production
dependency. Separately commit `marvel_capture/TEMPLATE.md` + `validate_capture.py` (kit, don't
lose it) + `_example_event.md` (as §3 fixture); leave generated `*.enriched.json` untracked.

**Proceed to §2** per your proposed design (base → registry wiring → `--set msh` orchestrator →
ingestion module → provisional firewall → §3 gate). Report back at §3 results; oracle-validator
confirms the SOS regression table before any merge to master. Do NOT merge — Anthony runs git.

**Nice-to-have (non-blocking):** msh acceptance PASS is derived at runtime with no stored
record — have oracle-validator emit an explicit msh gate-PASS line when it confirms §3.
