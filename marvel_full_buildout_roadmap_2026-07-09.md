# Marvel Full Build-Out Roadmap — optimizer at full strength on `msh`

**Drafted:** 2026-07-09 (Cowork, with Anthony). **Goal (Anthony):** the sealed optimizer
*functions at full strength* on Marvel — not a provisional/experimental build, the 5/6-class
quality bar the authored SOS engine hits. **Reality:** multi-session. This roadmap sequences it
and names the one genuine fork.

## The three layers (current state, verified 2026-07-09)
| Layer | What it is | Marvel state |
|---|---|---|
| **1. Set profile artifact** | profiler output + screen + edit-pass + lived type labels | **DONE, committed** (`phase_10a_profiler_outputs/msh_*150313Z*.json`, `msh_edit_pass_log`, D10c-11). Pool loader on branch `marvel-multicode-pool` (unmerged); `marvel-onboarding` branch exists. |
| **2. Set-specific engines** | synergy graphs + `EngineTemplate`s the optimizer scores against | **ZERO for Marvel.** SOS=5, TMNT=4, MSH=0. This is the wall. |
| **3. Consumer / seam** | Stage2/Stage3/orchestrator loading a set's engines | **SOS-hardcoded.** Both stages gate on `SOS_ENGINES.get(archetype)`; `orchestrator.py` is SOS-only by construction. |

## The fork (Layer 2 — unavoidable, decided in Phase B on data)
"Full strength" **excludes the parked profiler→engine adapter as an endpoint** — it caps at
**3/6 on SOS** (structural, profiler affinity-data quality; branches `profiler-engine-adapter`,
`stage2-profiler-premium`@`a0b468f`). Two doors to full strength, no third:
- **(a) Author 10 Marvel engines.** Proven full strength (SOS champion is authored). Heavy
  (multi-session, each of SOS/TMNT took that). **Reverses the standing "don't hand-author
  Marvel engines" decision** — the set-agnostic design exists to avoid exactly this.
- **(b) Fix profiler affinity-data quality** so the adapter clears the bar. Advances the
  any-set vision; **unproven** — the cap is currently structural. Genuine research.

We do **not** pick (a) vs (b) now. Phase A builds the instrument that measures how far the
adapter actually falls short *on Marvel*; that number forces the call (anchors before formulas).

## Phases
### Phase A — foundations + measurement instrument  *(unblocked — start now)*
Identical work regardless of which door wins in Phase B.
1. **Finish Layer 1 to master** — merge/reconcile `marvel-multicode-pool` (+ check
   `marvel-onboarding`), repoint the C10c-3 `output_glob` to `msh_*Z.json`, green
   `validate_acceptance` (oracle-validator confirms), commit. Marvel profile lives on master.
2. **Set-agnostic consumer seam** — replace the hardcoded `SOS_ENGINES.get(archetype)` in
   `stage2_archetype_selector.py` (L196/445/664) and `stage3_lp.py` (L69/176/601) with a
   `engines_for(set_code)` resolver: authored engines for SOS/TMNT, **adapter-derived**
   (`ProfilerEngine` over the committed msh profile) for MSH. Parameterize `orchestrator.py`
   off SOS-only.
3. **Real opened-pool ingestion** — take an actual ~84-card sealed pool (Anthony's lived
   captures / `marvel_capture/` names) → the screened-pool shape Stage 2 expects. Today the
   spine only reads baked SOS anchor pools.
- **Endpoint:** a Marvel pool runs Stage2→Stage3 end-to-end and emits a build, **labeled
  provisional** (adapter-sourced). That build is the instrument, not the product.

### Phase B — engine quality (the crux + the decision)
- Run Phase A end-to-end on Anthony's lived Marvel pools; compare the adapter's build to
  Anthony's actual build (divergence = signal). Establish the Marvel adapter quality number.
- **Decision gate:** below full strength (near-certain) → choose door (a) author or (b)
  profiler-fix, with the measured gap in hand. Execute the chosen door to the 5/6-class bar.

### Phase C — full wiring + validation
- Acceptance bar against lived Marvel pools; set selection in orchestrator/UI (the
  `sealed_set_engine_scoping_brief` set-selector work); feature-refresh go/no-go
  (`new_set_feature_refresh_dependency_map.md` §6).

## Roles (per ai_tool_governance)
Cowork drafts briefs + state + non-core modules · **Code** implements pipeline changes + runs
git + profiler · **oracle-validator** confirms gates · **Anthony** runs git, Rule-4 labels,
the Phase B door decision.

## Honest risks
- **Phase B door (a) is expensive and anti-scalable; door (b) may not close.** Full-strength
  Marvel is genuinely not guaranteed cheap either way. Phase A de-risks by measuring, not by
  making the problem go away.
- Adapter-in-the-loop (Phase A) must be firewalled as provisional so nobody reads its build as
  a real recommendation (the demo already refuses to show Marvel builds for this reason).
