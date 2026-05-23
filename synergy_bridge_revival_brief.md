# Synergy Finder + Bridge Cards Revival Brief

**Status:** Draft, awaiting Anthony go-ahead. Code-executable in 1 session.
**Drafted:** 2026-05-23 (Cowork, post-legacy-cleanup at `e20467b`).
**Source authority:** `legacy_features_archaeology.md` Part 5 (CC-1: Deploy canonical Gen4 graphs); `legacy_features_archaeology.md` §2 functional testing (5 PARTIAL + 1 PASS, Session 2).
**Prerequisite phases:** Legacy archaeology merged (`b61eb2c`); legacy cleanup merged (`e20467b`); 24 Gen4 graphs preserved canonical at `backups/synergy_graph_*_20260423_*.pkl`.
**Branch:** `synergy-bridge-revival` (suggested; worktree from PowerShell).
**Estimated duration:** 1 Claude Code session (≤ 2 hours wall-clock).

---

## §1 Context

The legacy archaeology recommended **Revive** for Synergy Finder and Bridge Cards at **LOW cost** (Part 5 CC-1). The blocking gap was a single filename/path mismatch:

- **Runtime expectation** (`synergy_graph.graph_path_for(engine)` at `synergy_graph.py:1237-1241`): a file named `synergy_graph_{slug}.pkl` in the current working directory, where `slug = re.sub(r"[^a-zA-Z0-9]+", "_", engine.name).strip("_").lower()`.
- **Canonical Gen4 location post-cleanup**: 24 timestamped files at `backups/synergy_graph_{slug}_20260423_{HHMMSS}.pkl`.

In `oracle_app.py`, both tabs render the same fallback when the graph load returns None:
- Synergy Finder tab (line 833-837): "No synergy graph found for **{engine.name}**. Build it with: `python synergy_graph.py build "{engine.name}"`"
- Bridge Cards tab (line 1057-1061): same pattern, "Bridge Card Finder requires a synergy graph for **{engine.name}**..."

Both tabs are **already wired**. The features are not broken; they are unfed. Deploying the 24 Gen4 graphs to the runtime path closes the gap for all 24 engines simultaneously — no per-engine code change required.

**Why this scope is locked to 2 features.** PPR Scanner, Card Database, and Cross-Engine tabs also test PARTIAL today, but their gap is sweep-CSV availability, not graph availability. Phase 10 will produce per-set sweeps as a byproduct, automatically activating those three tabs. They are deliberately **out of scope** here. See §8.

**Why this is happening now and not later.** Two conditions converged on 2026-05-23: (a) legacy cleanup landed, separating Gen4 canonical from Gen1/2/3 superseded on disk, so the source of truth is unambiguous; (b) Phase 10a §5 is calendar-blocked on Anthony's next non-SOS Arena sealed event, freeing Code attention for parallel low-risk work. This brief threads that window.

---

## §2 Goal and acceptance criteria

**Goal.** Both Synergy Finder and Bridge Cards transition from PARTIAL to PASS for all 24 engines without modifying any active-pipeline code. Sealed Optimizer (the active product) remains unaffected.

**Pre-committed acceptance criteria** (locked at brief commit; evaluated at §5 acceptance gate):

| # | Criterion | Threshold | Rationale |
|---|---|---|---|
| B1 | Graph deployment | All 24 `synergy_graph_{slug}.pkl` files present in repo root, each ≥ 1 KB | One file per engine in `ALL_ENGINES`. Size floor catches accidentally empty / truncated copies. |
| B2 | Load smoke test | Code runs `load_graph(Path(f'synergy_graph_{s}.pkl'))` for all 24 slugs; all return without exception. Result recorded in `synergy_bridge_revival_report.md`. Validator asserts the documented result. | Same load path Streamlit uses. Confirms binary compatibility against current `synergy_graph.py`. Read-only validator cannot execute Python; Code captures the run output for validator to read. |
| B3 | Tab functional test | On Streamlit launch, Synergy Finder tab and Bridge Cards tab both render non-fallback content for ≥ 3 representative engines satisfying the criteria below (1 SOS + 1 generic + 1 TMNT). | Functional cross-section. Code selects specific engines at execution time; criteria: SOS = any of 5 SOS engines (active sealed), generic = any non-SOS non-TMNT engine (mid-history), TMNT = any of 4 TMNT engines (oldest, highest schema-drift risk). |
| B4 | No regression in active pipeline | Sealed Optimizer tab produces a 40-card output for the Phase 9 SOS smoke pool whose card-set equals the Phase 9 anchor's card-set (set equality on card names; order and formatting differences ignored). | Active product must remain unaffected. Set-equality is the load-bearing check; LP solver output order may legitimately vary. |
| B5 | Source preservation | All 24 Gen4 files in `backups/` remain present with original timestamps and byte counts (manifest match) | Deploy is copy, not move. Backup remains authoritative source. |

**Pass condition.** All five criteria met → revival complete → close brief, update PROJECT_STATE.md, optionally mark archaeology Part 5 CC-1 as executed.

**Fail condition.** Any one of B1-B5 fails. B2 failures are diagnostic (likely indicates a `synergy_graph.py` schema change since 2026-04-23 — the canonical Gen4 build date). B3 failures with B2 PASS indicate a UI or resolver issue, not a graph issue. B4 failure halts the brief and requires investigation (sealed optimizer must not be touched). B5 failure means the copy operation moved instead of copied — recoverable from git but a discipline miss.

**No corrective-iteration cap.** Scope is too small to warrant Phase 10a-style 10a.1 corrective machinery. If revival fails outright, the brief closes FAIL, root cause is documented, and Anthony decides whether to retry (likely after a schema-update step) or shelve.

---

## §3 Investigation phase

**Most of §3 is already completed in the Cowork drafting session (2026-05-23).** Code's §3 work is verification of the in-session findings against the worktree state at execution time.

### §3a — Slug ↔ filename mapping (verified in Cowork)

The Cowork verification listed 24 Gen4 files in `backups/` and confirmed slug derivation produces matching filenames for all 24 engines in `ALL_ENGINES` (`role_taxonomy.py:7047-7072`). The 24 slugs:

```
1_1_counters, aristocrats, artifacts, blink, enchantress, energy, infect,
landfall, lifegain, mill, reanimator, sos_lorehold_flashback,
sos_prismari_opus, sos_quandrix_increment, sos_silverquill_repartee,
sos_witherbloom_infusion, spellslinger, superfriends, tmnt_alliance,
tmnt_disappear, tmnt_mutagen, tmnt_sneak, tokens, voltron
```

**Code re-verification at execution time.** Re-run the slug check immediately before deploy:
```python
from role_taxonomy import ALL_ENGINES
import re
slugs = [re.sub(r"[^a-zA-Z0-9]+", "_", e.name).strip("_").lower() for e in ALL_ENGINES.values()]
# Assert len(slugs) == 24 and len(set(slugs)) == 24
```
Both invariants must hold. If a new engine was added between brief commit and execution (unlikely in 1-session scope), the mapping needs an updated source file.

### §3b — Source manifest

24 Gen4 files at `backups/synergy_graph_{slug}_20260423_{HHMMSS}.pkl`. Code records the manifest as the first investigation step — file list, byte counts, sha256 hashes — into `synergy_bridge_revival_investigation.md` (worktree). This manifest is the B5 reference for source-preservation checks at acceptance time.

### §3c — Runtime-path collision check

Repo root must contain **zero** preexisting `synergy_graph_*.pkl` files before deploy. Verified empty as of Cowork drafting time. Code re-verifies at execution start and aborts deploy if any collision is found (would indicate uncoordinated graph deployment from another source).

### §3d — Schema-compatibility probe

Load any one of the 24 Gen4 files using the current `synergy_graph.load_graph()` before bulk-deploying. If load raises (e.g., `_RemapMainUnpickler` cannot resolve a class, `KeyError` on a node attribute, or a `pickle` protocol mismatch), schema drift has occurred between 2026-04-23 and now and the revival cannot proceed without a rebuild. Halt and surface to Anthony.

If load succeeds, B2 is highly likely to PASS for all 24.

**Validator gate at end of §3.** Investigation doc lists: (a) slug-mapping result, (b) source manifest with byte counts, (c) collision check result, (d) schema probe result. Anthony reviews and calls go/no-go before §4.

---

## §4 Implementation

### §4.1 — Deploy the 24 Gen4 graphs

**Operation.** Copy each `backups/synergy_graph_{slug}_20260423_{HHMMSS}.pkl` to repo root as `synergy_graph_{slug}.pkl`. Use copy (not move, not symlink, not rename in place). One Python script lands in the worktree at `scripts/deploy_synergy_graphs.py` (suggested path; Code may choose differently if the worktree has a more conventional location).

**Script shape** (illustrative, Code finalizes):
```python
import shutil, re
from pathlib import Path
from role_taxonomy import ALL_ENGINES

BACKUP_DIR = Path("backups")
ROOT = Path(".")

def slug(name): return re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()

for engine in ALL_ENGINES.values():
    s = slug(engine.name)
    candidates = sorted(BACKUP_DIR.glob(f"synergy_graph_{s}_20260423_*.pkl"))
    if len(candidates) != 1:
        raise RuntimeError(f"Expected exactly 1 Gen4 candidate for {s}, found {len(candidates)}: {candidates}")
    src = candidates[0]
    dst = ROOT / f"synergy_graph_{s}.pkl"
    if dst.exists():
        raise RuntimeError(f"Refusing to overwrite existing {dst}")
    shutil.copy2(src, dst)
    print(f"Deployed {src.name} → {dst.name}")
```

**Idempotency.** Script aborts if target exists. Re-running after a partial deploy requires manual cleanup of partial state — intentional, to surface accidental double-runs.

**Discipline.** Script is committed to the worktree as a one-shot deployment record. It does not become part of the active pipeline. After revival closes, the script may be archived to `backups/legacy/` or retained as a re-deploy hook if Anthony anticipates needing to re-execute (e.g., if `synergy_graph_*.pkl` is added to `.gitignore` post-revival and the repo doesn't persist them).

**Validator gate at end of §4.1.** All 24 target files exist in repo root, byte counts match sources (allowing for filesystem metadata-only differences), sha256 hashes match sources. B5 source-preservation check passes (sources untouched).

### §4.2 — Functional smoke testing

**Procedure.**
1. Launch Streamlit: `streamlit run oracle_app.py`.
2. For each of three representative engines (SOS Witherbloom Infusion + Aristocrats + TMNT Mutagen — chosen for set diversity + engine-age diversity), perform:
   - Select the engine in the sealed-optimizer UI sidebar.
   - Navigate to Synergy Finder tab.
   - Verify: NO "No synergy graph found" info banner.
   - Verify: search input is present.
   - Search for a known card from that engine's domain (e.g., for Aristocrats: "Bastion of Remembrance" or any common Aristocrats card; for SOS Witherbloom Infusion: any Witherbloom card from SOS; for TMNT Mutagen: any TMNT Mutagen card). Verify result list is non-empty and shows grouped neighbors.
   - Navigate to Bridge Cards tab.
   - Verify: NO "Bridge Card Finder requires a synergy graph" info banner.
   - Select two roles, click "Find Bridges". Verify: result list non-empty (or, if empty, info banner indicates "No bridges match your filters" — that's a valid result, not a failure).
3. Record each tab's behavior + screenshot or text capture in `synergy_bridge_revival_report.md` (worktree).

**Pass criterion for B3.** Three engines × 2 tabs = 6 functional checks. All 6 must reach a non-fallback state (banner-free render). If any one falls back to the "No synergy graph found" banner, B3 FAILS and the brief stalls.

**Validator gate at end of §4.2.** Functional report exists, 6 checks documented, B3 status explicit.

### §4.3 — Regression check on active pipeline

Run the existing Sealed Optimizer flow on the Phase 9 SOS smoke pool (the pool used as Phase 9's validation anchor). Compare the produced 40-card output against the Phase 9-committed output (`phase_9_profiler_outputs/`). The optimizer is LP-driven and should be deterministic at fixed inputs and coefficients; the comparison is set-equality on card names, not byte-equality on output formatting.

**Pass criterion for B4.** The 40-card SET produced revival-time equals the Phase 9 anchor SET. Order, formatting, or metadata differences are not failures. Card-name divergence (any missing or extra card) triggers immediate halt — that would indicate the revival has somehow disturbed an active code path.

**Validator gate at end of §4.3.** Regression check result documented in revival report.

---

## §5 Acceptance test

Acceptance criteria B1-B5 are evaluated by the validator subagent (`oracle-validator`, Opus 4.6, read-only) against the revival report and the worktree state.

**Procedure (validator-readable).**

1. **B1.** Validator lists `synergy_graph_*.pkl` files in repo root. Asserts count == 24 and each file size ≥ 1024 bytes.
2. **B2.** Validator reads `synergy_bridge_revival_report.md` for the Code-captured `load_graph()` run results. Asserts: 24 entries documented, all PASS (no exception), and the report includes either stdout capture or an explicit no-exception attestation from Code.
3. **B3.** Validator reads `synergy_bridge_revival_report.md`, asserts all 6 functional checks (3 engines × 2 tabs) reach non-fallback state.
4. **B4.** Validator reads sealed-optimizer regression result from revival report, asserts SET-EQUALITY between revival-time card list and Phase 9 anchor card list (40 cards, name equality, order-independent).
5. **B5.** Validator compares `backups/synergy_graph_*_20260423_*.pkl` file list, sizes, and (optionally) hashes against the §3b source manifest. Asserts zero changes.

**Pass condition.** All five claims PASS → brief closes PASS.

---

## §6 File outputs

Files produced or modified by this brief:

- `scripts/deploy_synergy_graphs.py` (new) — one-shot deploy script.
- `synergy_graph_{slug}.pkl` × 24 (new in repo root) — deployed Gen4 graphs.
- `synergy_bridge_revival_investigation.md` (new) — §3 investigation outputs (slug map, source manifest, collision check, schema probe).
- `synergy_bridge_revival_report.md` (new) — §4 + §5 functional results + regression check.
- `synergy_bridge_revival_decisions.md` (new) — decision log; empty at start, populated during execution.
- `PROJECT_STATE.md` (modified at brief close) — recent decisions row + Parked entry update.

**Not modified.** `oracle_app.py`, `synergy_graph.py`, `role_taxonomy.py`, `data_manager.py`, `stage*.py`, `sealed_optimizer*.py`, `backups/` contents.

**Possibly modified.** `.gitignore` — if Anthony decides the 24 `synergy_graph_*.pkl` files should not be tracked (they are derived artifacts, not source). See §11.

---

## §7 Decision log

D-Rev-1 through D-Rev-N — populated during execution into `synergy_bridge_revival_decisions.md`. At brief draft time, no entries are pre-committed.

Likely entries (predicted, not pre-committed):
- D-Rev-1: Whether `synergy_graph_*.pkl` files are git-tracked or gitignored (see §11).
- D-Rev-2: Disposition of `scripts/deploy_synergy_graphs.py` after revival closes (retain / archive).
- D-Rev-3: If §3d schema probe fails, the rebuild decision (defer / regenerate from current `synergy_graph.py build` flow).

---

## §8 Out of scope

- **PPR Scanner, Card Database, Cross-Engine tab revival.** All three are PARTIAL today, but their gap is sweep CSV availability, not graph availability. Phase 10 produces per-set sweeps as a byproduct. Sequencing rationale: let Phase 10 land first; those three tabs activate "for free."
- **Deck Builder tab.** Already PASS per archaeology Session 2. No work needed.
- **Graph regeneration / rebuild from current `synergy_graph.py build`.** Only triggers if §3d schema probe fails. Out of scope unless triggered.
- **Engine additions or modifications to `ALL_ENGINES`.** Stability of the engine set is a precondition.
- **Performance optimization** of Streamlit graph loading. The `@st.cache_resource` decorator already handles lazy loading; further optimization is unwarranted at N=24 engines.
- **UI polish or feature extensions** on Synergy Finder / Bridge Cards. Revival restores existing functionality; new features are separate work.

---

## §9 Risks

**R1. Schema drift between 2026-04-23 (Gen4 build date) and revival execution date.** `synergy_graph.py` has changed since 2026-04-23. If a pickle-incompatible class field, attribute name, or `_RemapMainUnpickler` mapping changed, `load_graph()` will raise. Mitigation: §3d schema probe runs first; if it fails, brief stalls and Anthony decides whether to rebuild (out of scope here) or shelve. **Probability:** Low — `synergy_graph.py:1262-1272` shows a `_RemapMainUnpickler` that defensively remaps `__main__` → `synergy_graph`, suggesting historical schema awareness.

**R2. Card resolver drift.** `_resolve_name` and `resolve_with_suggestions` may have been refined since Gen4 build. Cards in the graph might fail to match current Scryfall data, producing empty search results in Synergy Finder. Mitigation: tabs already handle empty results gracefully (no crash; "No matches" UI). B3 functional test uses well-known cards likely to match. **Probability:** Medium — possible but degrades feature value rather than breaking it.

**R3. Sealed Optimizer regression from incidental code path.** Unlikely but possible — some shared helper in `synergy_graph.py` or `data_manager.py` might silently read from one of the newly-deployed `.pkl` files. Mitigation: B4 regression check on Phase 9 smoke pool catches any divergence. **Probability:** Low — graph files are read only through `get_graph()` which is gated behind UI tab selection.

**R4. .gitignore decision deferred too long.** If revival closes without deciding whether to track the 24 `.pkl` files, the next `git status` shows 24 untracked files in perpetuity. Mitigation: D-Rev-1 forced as a brief-close decision. **Probability:** Certain unless explicitly addressed; mitigation is mandatory.

**R5. Revival promises value that Anthony doesn't actually use.** Anthony's primary use is the Sealed Optimizer (per project memory). Synergy Finder + Bridge Cards are useful sealed-adjacent tools but their actual usage frequency is unproven. Mitigation: scope is locked at 1 session of effort; sunk cost is bounded. If Anthony finds the features unused after a month, archive them rather than maintain them. **Probability:** Medium-uncertain; not a blocker but worth honest acknowledgment.

---

## §10 Worktree / merge workflow

- Worktree created from PowerShell: `git worktree add ..\the-oracle-mtg-synergy-bridge -b synergy-bridge-revival master`
- All revival work in the worktree.
- **Direct Claude Code to the worktree path explicitly** in the kickoff prompt — repeated lesson from Phase 8/9/10a.
- Commits may land directly on `synergy-bridge-revival` branch.
- Validator subagent invoked at §3 close, §4.1 close, §4.2 close, §4.3 close, and §5 close. Use `.claude/agents/oracle-validator.md` config; Opus 4.6.
- Merge to master via `--no-ff` after Claims B1-B5 PASS.
- Push to origin after merge.
- **Never run git from Cowork.** Cowork edits files; Claude Code (or Anthony from PowerShell) commits.

---

## §11 Post-phase actions

**If PASS:**
- Update `PROJECT_STATE.md`:
  - Add recent decision row for revival merge hash.
  - Move "Synergy Finder + Bridge Cards revival" from Parked > Legacy feature revival candidates into a "Recently completed" or "Recent decisions" position.
  - Update "Open strategic questions" entry on legacy revival (the question about whether to act during Phase 10a calendar block is now partially answered for this slice).
- Update `legacy_features_archaeology.md` Part 5 CC-1 with executed status + merge hash.
- Decide D-Rev-1 (gitignore vs. track the 24 `.pkl`). Two defensible options, with tradeoffs:
  - **Track** the 24 files. Implication: fresh clone has working Synergy Finder + Bridge Cards immediately; no re-run of deploy script needed. Cost: ~50-200 MB of pickled binaries in git history (depending on per-graph size), permanent.
  - **Gitignore** the 24 files with regeneration documented in `scripts/deploy_synergy_graphs.py` header and `README.md`. Implication: fresh clone requires running deploy script; backups remain canonical. Cost: discoverability friction (a clone-and-launch user sees the "No synergy graph found" banner until they read the docs).

  Anthony decides at brief close based on whether fresh-clone usability or repo-size hygiene is higher priority. The decision is logged but doesn't change revival's PASS/FAIL status.
- Loop in friends informally if desired — both features are now demonstrable to the friend review board.

**If FAIL:**
- Document root cause in `synergy_bridge_revival_decisions.md`.
- If §3d schema probe failed: Anthony decides between (a) drafting a graph rebuild brief that regenerates Gen5 graphs from current `synergy_graph.py build`, or (b) shelving revival until a natural rebuild trigger arrives.
- If B3 failed despite §3d passing: probable card-resolver issue. Smaller follow-up brief on resolver-graph compatibility.
- If B4 failed: immediate halt, rollback deploy, investigate the regression separately. This would be a real surprise.

---

**End of brief.**
