# Orchestrator spine v1 — build brief + findings (2026-06-19)

**What shipped.** `orchestrator.py` — the first end-to-end Stage 2 → Stage 3
pipeline spine. Takes a raw sealed pool, runs Stage 2 archetype/config ranking,
adapts the config across the stage boundary, and runs Stage 3 ILP deck build,
returning a unified build object. CLI dev harness runs the 6 SOS anchor pools.

**Why now.** Per the 2026-06-18 roadmap synthesis, the project's headline risk
is indefinite subsystem polishing while the integration spine stays parked. The
spine is the "first end-to-end demo" anchor against that risk, and it is
buildable today without Marvel lived play (which gates calibration threads, not
plumbing). It also produces a concrete Stage 3 build object that Stage 4-5
design can be drawn *against* rather than in the abstract.

---

## Scope (deliberate boundaries)

1. **SOS-only.** Stage 2 (`SOS_ENGINES`) and Stage 3 (`archetype_premium`) are
   hardcoded to the hand-authored SOS role-taxonomy engines. The spine inherits
   that scope; it does not change it.
2. **Stops at Stage 3.** Return value is the Stage 3 build object. No Stage 4
   (cuts/sideboard), no Stage 5 (output formatting). That binding is
   intentionally deferred — it depends on the UI-rendering / Claude Design
   decision that is not yet ready to make.
3. **Mode-agnostic.** The build object is the shared data layer both Mode A and
   Mode B consume. The spine does not prejudge the Mode A vs B contract.

---

## Findings from the build probe

### F1 — Stage 2/3 are hardcoded to SOS engines; they do NOT consume profiler output
`stage2_archetype_selector.py` imports `SOS_*_ENGINE` constants and builds a
fixed `SOS_ENGINES` dict; `tag_archetypes` / `select_archetypes` iterate exactly
those. The profiler → `screen.py` → `*_screened.json` path (the three-filter
architecture) terminates at the screened artifact and never flows into Stage 2/3.
**Consequence:** a new set (Marvel/msh) has a validated profiler profile but no
authored engines, so Stage 2/3 cannot build a Marvel deck today. This is the
deliberately-deferred feature-refresh **fork A (author engines)**, not an
oversight. The "live-profiler-consuming spine" — the one that works for any new
set — is blocked on fork A or on a new profiler→engine adapter. That is the real
integration-spine work; this v1 does not attempt it.

### F2 — Stage 2 → Stage 3 config-contract mismatch (the adapter is the spine's substance)
Stage 2 emits `{main_colors[list], splash_colors[list], archetype}`. Stage 3
`build_deck` expects `{colors[list], splash_color[scalar|None], archetype, lean}`.
The two stages were validated independently against their own anchor JSONs and
**were never chained.** `orchestrator._s2_to_s3_config()` is that missing glue:
- `main_colors` → `colors`
- `splash_colors[list]` → `splash_color` (first; extras recorded in
  `_dropped_splash` so the loss is visible — Stage 3 models a single splash).
- `lean` — Stage 2 does not emit one; v1 defaults to `midrange` (override via
  `lean=`). **Lean selection is an open seam** (likely Stage 2.5 / Stage 4).

### F3 — Spine works end-to-end; it surfaces (does not cause) the known Stage 2 Silverquill over-fire
All 6 SOS anchor pools produce an **Optimal** 23-spell build (6/6). But Stage 2's
top-pick archetype matches the pool's expected archetype in only **3/6**:

| Pool | expected | Stage 2 #1 pick | match | build |
|------|----------|-----------------|-------|-------|
| Pool_1 | BW Silverquill Repartee | BW+G Silverquill Repartee | HIT | Optimal |
| Pool_2 | BW Silverquill Repartee | BW+R Silverquill Repartee | HIT | Optimal |
| Pool_3 | BG Witherbloom Lifegain | BW+R Silverquill Repartee | miss | Optimal |
| Pool_4 | RW Lorehold Flashback | RW+U Lorehold Flashback | HIT | Optimal |
| Pool_5 | RU Prismari Opus | BW+R Silverquill Repartee | miss | Optimal |
| Pool_6 | RW Lorehold Flashback | BW+R Silverquill Repartee | miss | Optimal |

Silverquill Repartee is the #1 pick in **5/6** pools, beating the expected
archetype even where it should lose (Witherbloom never surfaces; Prismari and one
Lorehold get out-competed). This is the **known, already-parked "Stage 2
Silverquill over-fire"** — not a spine bug; the spine transmits faithfully. The
new information is that the spine reproduces it **end-to-end across all anchors at
once**, where Stage 2 was previously validated against its anchors in isolation.

**Byproduct value:** the spine doubles as the end-to-end integration harness that
makes Stage-2 calibration drift visible at the deck level. Run
`python orchestrator.py` to reproduce the table above.

---

## What this does and does not unblock

- **Unblocks:** a concrete, reproducible pool→build artifact to design Stage 4-5
  against; an integration harness for Stage-2/3 calibration regressions.
- **Does NOT unblock / out of scope:** the Marvel/live-profiler path (fork A);
  Stage 4-5 output shape (the deferred UI-contract decision); the Silverquill
  over-fire fix (calibration, partly gated on lived play). None of these were
  goals; the spine deliberately stops short of all three.

## Suggested next entries (not committed — sequencing is Anthony/Cowork's)
1. Fix lean selection seam (currently hardcoded `midrange`) — small, buildable now.
2. Use the spine as a regression harness while addressing the Silverquill
   over-fire (anchors-before-formulas; partly gated).
3. Scope the profiler→engine adapter (the path to a set-agnostic spine; this is
   fork A territory and a larger decision).

## Files
- `orchestrator.py` — the spine module + CLI harness.
- `stage2_anchor_pools.json` — the 6 SOS anchor pools (input).
- Reproduce: `python orchestrator.py` (needs `pulp` installed for Stage 3).
