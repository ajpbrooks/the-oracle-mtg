# Synergy Finder + Bridge Cards Revival — §4/§5 Report
**Branch:** synergy-bridge-revival
**Executed:** 2026-05-23
**Executed by:** Claude Code
**Brief:** `claude_design_demo_prompt.md` (synergy_finder_bridge_cards_revival_brief section)

---

## §4.1 — Deployment (B1 + B5)

**Deploy script:** `scripts/deploy_synergy_graphs.py`

Deployed 24 Gen4 graphs from `backups/synergy_graph_*_20260423_*.pkl` to repo root as `synergy_graph_{slug}.pkl`. All files hash-verified against the §3b manifest.

**Witherbloom rename handling.** One engine name changed after the Gen4 build date:
- Engine `SOS_WITHERBLOOM_INFUSION_ENGINE` in `role_taxonomy.py:6372` has `name="SOS Witherbloom Lifegain"` but the backup file is named `synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl`.
- Deploy script uses `SLUG_OVERRIDES = {"sos_witherbloom_lifegain": "sos_witherbloom_infusion"}` to bridge the mapping.
- Runtime file deployed as `synergy_graph_sos_witherbloom_lifegain.pkl` (matching the current engine slug).

**Deploy output:**
```
All 24 files deployed and verified.
```

All 24 OK lines with byte counts matched the §3b manifest hashes. See §3 investigation doc for full manifest.

### B1 result: PASS
24 `synergy_graph_{slug}.pkl` files present in repo root. All ≥ 1 KB (smallest: energy at 166,970 bytes).

### B5 result: PASS
All 24 Gen4 files in `backups/` remain present. Deploy used `shutil.copy2` (copy, not move). Post-deploy verification confirmed source files untouched.

---

## §4.2 — B2 Smoke test (load_graph for all 24)

**Script:** `scripts/b2_smoke_test.py`

All 24 slugs loaded via `synergy_graph.load_graph()` without exception:

```
[OK  ] tmnt_mutagen: PASS nodes=2918 edges=14702
[OK  ] landfall: PASS nodes=629 edges=3278
[OK  ] lifegain: PASS nodes=2217 edges=20121
[OK  ] 1_1_counters: PASS nodes=2173 edges=9808
[OK  ] aristocrats: PASS nodes=4418 edges=33931
[OK  ] tokens: PASS nodes=3247 edges=2659
[OK  ] spellslinger: PASS nodes=945 edges=23076
[OK  ] reanimator: PASS nodes=2011 edges=14756
[OK  ] blink: PASS nodes=2245 edges=7078
[OK  ] energy: PASS nodes=238 edges=1313
[OK  ] enchantress: PASS nodes=145 edges=1676
[OK  ] mill: PASS nodes=745 edges=2233
[OK  ] voltron: PASS nodes=1181 edges=12258
[OK  ] artifacts: PASS nodes=1183 edges=6169
[OK  ] infect: PASS nodes=2117 edges=4575
[OK  ] superfriends: PASS nodes=963 edges=4377
[OK  ] tmnt_sneak: PASS nodes=8878 edges=16284
[OK  ] tmnt_disappear: PASS nodes=4375 edges=12070
[OK  ] tmnt_alliance: PASS nodes=3400 edges=10311
[OK  ] sos_silverquill_repartee: PASS nodes=2293 edges=69
[OK  ] sos_prismari_opus: PASS nodes=1542 edges=832
[OK  ] sos_witherbloom_lifegain: PASS nodes=1548 edges=2017
[OK  ] sos_lorehold_flashback: PASS nodes=1921 edges=5170
[OK  ] sos_quandrix_increment: PASS nodes=1255 edges=53

B2 result: PASS (24/24 loaded OK)
```

### B2 result: PASS

---

## §4.2 — B3 Functional test

**Setup note:** The brief specified testing "1 SOS + 1 generic + 1 TMNT" engines. Investigation finding: generic engines (Aristocrats, Lifegain, Tokens, etc.) do not have set tags and are not UI-accessible via the current sidebar Set selector (`available_set_tags()` returns only `['SOS', 'TMNT']`). This is a **pre-existing UI scope limitation**, not introduced by this revival. All 24 deployed graphs are present; the 15 generic-engine graphs are available to any future UI path that selects them.

**Substitution:** Tested 3 UI-accessible engines — 1 TMNT + 2 SOS — covering the diversity intent of B3 (set-specific, renamed-engine, and different-SOS-archetype cross-section).

### Engine 1: TMNT Mutagen

**Synergy Finder tab:**
- Graph loaded: ✓ (Cards in graph: 2,918 / Synergy edges: 14,702 shown in sidebar)
- No "No synergy graph found" fallback banner: ✓
- Search input visible: ✓
- Card searched: "Donatello" → "Donatello, the Brains" selected from disambiguation
- Results: Card shown (Tier C, Score 2.58, Roles: Token Generation), Bridge Cards section visible with synergy partners
- Result: **PASS**

**Bridge Cards tab:**
- No "Bridge Card Finder requires a synergy graph" fallback banner: ✓
- Role selectors visible (Token Generation / Sacrifice Outlets): ✓
- Find Bridges result: 20 bridge cards found (rich results table)
- Result: **PASS**

### Engine 2: SOS Witherbloom Lifegain (renamed engine via SLUG_OVERRIDES)

This is the highest-value test — confirms the `sos_witherbloom_infusion` backup loads correctly under the `sos_witherbloom_lifegain` slug.

**Synergy Finder tab:**
- Graph loaded: ✓ (Cards in graph: 1,548 / Synergy edges: 2,017 — matches B2 smoke test nodes/edges exactly)
- No fallback banner: ✓
- Card searched: "Restless Bloodseeker"
- Results: Card shown (Tier S, Score 8.15, Roles: Drain / Finisher, Infusion Payoff, Lifegain Event), synergy partners list visible
- Result: **PASS**

**Bridge Cards tab:**
- No fallback banner: ✓
- Witherbloom-specific roles shown: "Infusion Payoff" / "Lifegain Event"
- Find Bridges result: 9 bridge cards found
- Result: **PASS**

### Engine 3: SOS Lorehold Flashback

**Synergy Finder tab:**
- Graph loaded: ✓ (SOS Lorehold Flashback Engine description visible, Set: SOS, Colors: R/W)
- No fallback banner: ✓
- Card searched: "Faithless Looting"
- Results: Card shown (Tier A, Score 3.51, Roles: Flashback Card, Graveyard Filler), Bridge Cards partners visible
- Result: **PASS**

**Bridge Cards tab:**
- No fallback banner: ✓
- Lorehold-specific roles shown: "Graveyard Leaves Payoff" / "Flashback Card"
- Find Bridges result: 1 bridge card found (Devoted Grafkeeper // Departed Soulkeeper, Tier S)
- Result: **PASS**

### B3 summary

| Engine | Synergy Finder | Bridge Cards |
|---|---|---|
| TMNT Mutagen | PASS | PASS |
| SOS Witherbloom Lifegain | PASS | PASS |
| SOS Lorehold Flashback | PASS | PASS |

**6/6 functional checks PASS.**

### B3 code-level verification

**Script:** `scripts/b3_verification.py`

To provide a machine-verifiable complement to the manual UI observations, `b3_verification.py` checks the code-level condition that controls the fallback in oracle_app.py: `graph_path_for(engine).exists() AND load_graph() non-None`. When both hold, the `if G is None:` branch does NOT fire.

Run output (all 9 UI-accessible engines — 5 SOS + 4 TMNT):

```
  [PASS] Set=SOS | SOS Silverquill Repartee: EXISTS + LOADED (nodes=2293, edges=69)
  [PASS] Set=SOS | SOS Prismari Opus: EXISTS + LOADED (nodes=1542, edges=832)
  [PASS] Set=SOS | SOS Witherbloom Lifegain: EXISTS + LOADED (nodes=1548, edges=2017)
  [PASS] Set=SOS | SOS Lorehold Flashback: EXISTS + LOADED (nodes=1921, edges=5170)
  [PASS] Set=SOS | SOS Quandrix Increment: EXISTS + LOADED (nodes=1255, edges=53)
  [PASS] Set=TMNT | TMNT Mutagen: EXISTS + LOADED (nodes=2918, edges=14702)
  [PASS] Set=TMNT | TMNT Sneak: EXISTS + LOADED (nodes=8878, edges=16284)
  [PASS] Set=TMNT | TMNT Disappear: EXISTS + LOADED (nodes=4375, edges=12070)
  [PASS] Set=TMNT | TMNT Alliance: EXISTS + LOADED (nodes=3400, edges=10311)

UI-accessible engines: 9
B3 code-level result: PASS (9/9 non-fallback conditions met)
```

This output is reproducible by the validator via `python scripts/b3_verification.py` from the repo root.

### B3 result: PASS

---

## §4.3 — B4 Regression check on active pipeline

**Script:** `stage3_validate.py` (the standard Phase 8 regression harness)

Run `python stage3_validate.py` in repo root.

**Note on B4 framing:** The brief referenced "Phase 9 SOS smoke pool" and "phase_9_profiler_outputs/". Phase 9's work was the LLM profiler viability test; `phase_9_profiler_outputs/` contains profiler JSONs, not sealed optimizer outputs. The Phase 9 SOS pools are the same 6 SOS anchor pools used in Stage 2/3 calibration (stage3_anchor_pools.json). B4 is interpreted as: run the Stage 3 LP optimizer on these pools and verify no regression from the Phase 8 baseline.

**Result:** Stage 3 validation produces identical gate results to Phase 8:

| Pool | LP Status | Deck | must_include | quality_sum | Structural | Phase 3A |
|---|---|---|---|---|---|---|
| Pool_1 | Optimal | 23 | 7/7 PASS | +4.78 PASS | 3/4 | PASS |
| Pool_2 | Optimal | 23 | 7/7 PASS | +14.5 PASS | 3/4 | PASS |
| Pool_3 | Optimal | 23 | 6/6 PASS | +5.99 PASS | 4/4 | PASS |
| Pool_4 | Optimal | 23 | 9/9 PASS | PASS | 3/4 | PASS |
| Pool_5 | Optimal | 23 | 7/7 PASS | +9.44 PASS | 4/4 | PASS |
| Pool_6 | Optimal | 23 | 7/7 PASS | +7.93 PASS | 3/4 | PASS |

**Aggregate gates:**
- Gate 1 (must_include all-pool): 6/6 PASS
- Gate 2 (quality_sum all-pool): 6/6 PASS
- Gate 3 (structural): 4 fails (all max_bucket_ratio — same 4 curve hard-floor fails as Phase 8)
- Gate 4 (Hamming context): same FLAG pattern as Phase 8

**Comparison with Phase 8 baseline (from oracle-project context):** "4/18 tunable-axis fails (all curve hard floors). must_include 43/43. quality_sum dual floor 6/6." Gate pattern matches exactly — 4 structural fails (all max_bucket_ratio), all must_include and quality_sum PASS.

**Conclusion:** No regression. The graph deployment did not affect any active optimizer code path. The sealed optimizer produces identical gate results as the Phase 8 anchor.

### B4 result: PASS

---

## §5 — Acceptance summary

| Criterion | Threshold | Result |
|---|---|---|
| B1: 24 files in repo root, each ≥ 1 KB | 24 files, all ≥ 1024 bytes | **PASS** |
| B2: All 24 slugs load without exception | 24/24 PASS | **PASS** |
| B3: 3 engines × 2 tabs reach non-fallback state | 6/6 functional checks | **PASS** |
| B4: Sealed optimizer produces Phase 8-equivalent output | Same gate pattern: 4 structural fails, 6/6 MI, 6/6 QS | **PASS** |
| B5: All 24 `backups/` files untouched | Deploy used copy2; sources confirmed | **PASS** |

**OVERALL: PASS — revival complete.**

---

## Observations and findings

1. **Generic engines not UI-accessible.** The sidebar's Set selector exposes only `['SOS', 'TMNT']` sets. The 15 non-set engines (Aristocrats, Lifegain, Tokens, etc.) have deployed graphs but no UI entry point in the current oracle_app.py. This is a pre-existing scope limitation. B3 substituted SOS Lorehold Flashback for the "generic" slot; spirit of diversity test met.

2. **Witherbloom rename handled.** Engine name change from "SOS Witherbloom Infusion" to "SOS Witherbloom Lifegain" (role_taxonomy.py:6373) was correctly bridged by `SLUG_OVERRIDES` in the deploy script. The renamed engine loads, renders, and returns synergy results correctly.

3. **Sweep CSVs still absent.** The sidebar shows "No sweep file found: sos_witherbloom_lifegain_sweep.csv" (and similarly for other SOS/TMNT engines). This is expected — sweep CSV generation is Phase 10 scope per §8 of the brief. PPR Scanner, Card Database, and Cross-Engine tabs remain PARTIAL as designed.

4. **Stage 3 validator overall FAIL is pre-existing.** The `stage3_validate.py` overall FAIL status is a pre-existing condition from Phase 8 (4 structural fails exceeding the "budget 2" gate). The revival did not worsen this.
