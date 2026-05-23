# Legacy Cleanup Brief

**Created:** 2026-05-22
**Status:** Draft, ready for kickoff
**Project type:** Operational cleanup (file moves + deletions; no code changes)
**Model recommendation:** Sonnet 4.6 (extended thinking). Opus 4.6 for validator subagent.
**Prerequisite phases:** Legacy features archaeology complete and merged (`b61eb2c`). All cleanup decisions derive from archaeology Session 5 disposition recommendations.
**Branch:** `legacy-cleanup` (worktree)
**Estimated duration:** 1 Claude Code session
**New files produced:** None (pure cleanup; only file moves + deletions + brief artifacts)

---

## §1 Context

The legacy features archaeology (merged 2026-05-22 at `b61eb2c`) surfaced four operational cleanup recommendations as Open Issues + cross-cutting findings. All are atomic file operations — no code modifications, no design decisions, just executing the dispositions already locked in `legacy_features_archaeology.md` Part 5.

The cleanups remove repo drift accumulated from the April 7-12 2026 prototyping sprint and the subsequent migration from Google Drive to `C:\dev`. Each operation has a specific rationale grounded in archaeology findings. Aggregate effect: repo root and `backups/` become cleaner, future Cowork sessions don't have to re-litigate which legacy files matter, and the canonical Gen4 pickled graphs become trivially identifiable for any future Synergy Finder + Bridge Cards revival work.

**Why this work matters now.** The cleanup decisions are made; the alternative to executing them is letting them rot in `PROJECT_STATE.md` Parked items indefinitely. Small atomic operations are exactly the kind of work that's well-suited to a between-bigger-things session.

**Discipline relationship to archaeology.** Archaeology was investigation; this brief is execution. The cleanup operations have already been justified, validated, and approved via the Option 2 framing Anthony locked at archaeology brief commit. This brief is the action artifact.

---

## §2 Goal and acceptance criteria

**Goal.** Execute four cleanup operations atomically: archive `sweep_mutagen.py`, archive `role taxonomy/` folder, delete corrupted `oracle_engine_v12` (no extension), separate Gen1/2/3 pickled graphs from canonical Gen4. Verify no active-pipeline regression.

**Pre-committed acceptance criteria** (locked at brief creation):

| # | Criterion | Threshold |
|---|---|---|
| A1 | `sweep_mutagen.py` no longer at repo root | File at repo root absent; file present at `backups/legacy/diag_2026-05-pre-rebuild/sweep_mutagen.py` |
| A2 | `role taxonomy/` folder no longer at repo root | Folder absent; v1 `role_taxonomy.py` present at `backups/legacy/role_taxonomy_v1.py` with original content preserved |
| A3 | Corrupted `oracle_engine_v12` (no extension) removed from `backups/legacy/` | File absent from `backups/legacy/` |
| A4 | Gen1/Gen2/Gen3 pickled graphs separated from canonical Gen4 | `backups/synergy_graphs_superseded/` contains all Gen1/2/3 `.pkl` files; `backups/` root contains only Gen4 `.pkl` files |
| A5 | No code modifications | `git diff --diff-filter=M` against master shows no modified source files (only renames/deletions) |
| A6 | Active sealed pipeline smoke test | `python -c "from stage1_card_loader import *; from card_quality_scorer import *; from sealed_optimizer_lp import *; from data_manager import *; from synergy_graph import *; from role_taxonomy import *"` succeeds with no import errors. (Confirms the cleanup didn't accidentally remove anything the active pipeline depends on.) |

**Pass condition.** All six criteria met → cleanup closes → merge to master.

**Fail condition.** Any criterion fails → Claude Code stops, surfaces gap, Anthony decides whether to rollback or extend scope. No corrective-iteration loop — this is atomic cleanup, not iterative refinement.

---

## §3 Operations to perform

Each operation is atomic. Execute in order; commit after each (or batch into one commit at the end — either pattern works).

### §3.1 OI-1 — Archive `sweep_mutagen.py`

**Source:** Archaeology Session 1 R7 audit confirmed `sweep_mutagen.py` has no active-pipeline import dependency (it imports from `hybrid_classifier.py` and others, but is itself not imported from `oracle_app.py`, `data_manager.py`, `stage*.py`, or `card_quality_scorer.py`). Session 5 disposition: archive.

**Operation:** Move `C:\dev\the-oracle-mtg-legacy-cleanup\sweep_mutagen.py` → `C:\dev\the-oracle-mtg-legacy-cleanup\backups\legacy\diag_2026-05-pre-rebuild\sweep_mutagen.py`.

**Command:** `git mv sweep_mutagen.py backups/legacy/diag_2026-05-pre-rebuild/sweep_mutagen.py`

**Verify:** File no longer at repo root; file present at target location.

### §3.2 OI-2 — Archive `role taxonomy/` folder

**Source:** Archaeology Session 1 §3d findings — `role taxonomy/role_taxonomy.py` is the v1 classifier (563 lines, MUTAGEN_ENGINE only, no implicit events/tribal), superseded by the root `role_taxonomy.py` (v2, 7,619 lines, 14+ engines). The folder also contains `role taxonomy/oracle_engine_v12.py` which is identical to `backups/legacy/oracle_engine_v12.py`. Folder has no active imports. Session 5 disposition: move folder to backups.

**Operations** (do both):

1. **Preserve v1 source under a clear name:**
   - `git mv "role taxonomy/role_taxonomy.py" backups/legacy/role_taxonomy_v1.py`

2. **Remove the duplicate `oracle_engine_v12.py`:** It is bitwise-identical to `backups/legacy/oracle_engine_v12.py` per Session 1 finding; deletion loses nothing.
   - `git rm "role taxonomy/oracle_engine_v12.py"`

3. **Remove the now-empty folder.** If `git mv` and `git rm` leave the folder empty, remove it via `rmdir "role taxonomy"` from PowerShell, or just commit the removals and let git track the empty folder as absent. (Git does not track empty directories.)

**Verify:** `role taxonomy/` folder absent at repo root; `backups/legacy/role_taxonomy_v1.py` exists with original v1 content; `backups/legacy/oracle_engine_v12.py` exists (the canonical copy) and was unchanged.

### §3.3 OI-3 — Delete corrupted `oracle_engine_v12` (no extension)

**Source:** Archaeology Session 3 lineage analysis identified `oracle_engine_v12` (no `.py` extension) in `backups/legacy/` as an encoding-corrupted working-copy artifact from the April 10 v12 development session, created ~75 minutes before `sealed_optimizer_v1.py`. The `oracle_engine_v12.py` and `oracle_engine_v12_final.py` extensions cover the canonical v12 lineage. The no-extension corrupted copy has no recovery value.

**Operation:** Delete the corrupted file.

**Command:** `git rm "backups/legacy/oracle_engine_v12"` (no extension — quote the path to disambiguate from `oracle_engine_v12.py`)

**Verify:** File absent from `backups/legacy/`; `oracle_engine_v12.py` and `oracle_engine_v12_final.py` still present at original locations.

### §3.4 Gen1/Gen2/Gen3 pickled graphs separation

**Source:** Archaeology Session 4 pickled graph audit. 53 pickled graphs across 4 generations; Gen4 (Apr 23 timestamps) is canonical for all 24 engines; Gen1 ≡ Gen2 bitwise-identical for the 9 original engines (redundant rebuild). Session 5 disposition: archive Gen1/2/3 separately to make canonical Gen4 trivially identifiable.

**Operation:**

1. **Create the destination directory:**
   - `mkdir backups/synergy_graphs_superseded/`

2. **Identify Gen1/2/3 graphs.** Their filenames contain timestamps from Apr 12, Apr 14, or Apr 16 2026. Gen4 has Apr 23 2026 timestamps. Filename pattern: `synergy_graph_<engine>_<YYYYMMDD>_<HHMMSS>.pkl`.

3. **Move all Gen1/2/3 .pkl files to `backups/synergy_graphs_superseded/`.** Use `git mv` per file or in a loop. Approximate file count: 53 total minus 24 Gen4 canonical = 29 files to move. Verify with file listing before and after.

4. **Add a manifest `backups/synergy_graphs_superseded/README.md`** with a brief explanation:

```markdown
# Superseded Synergy Graphs

These are pickled NetworkX graphs from generations 1-3 (timestamps Apr 12, Apr 14, Apr 16 2026) of the synergy graph rebuild process. They are retained for historical audit; the canonical Gen4 graphs (Apr 23 2026 timestamps) live at `backups/synergy_graph_*.pkl` and are the operational copies.

Gen1 ≡ Gen2 bitwise-identical for the 9 original engines (redundant auto-rebuild). Gen3 added energy + enchantress engines (Apr 16). Gen4 added the SOS-specific and TMNT sub-engines (Apr 23), bringing total engines to 24.

See `legacy_features_archaeology.md` Part 3 for the full audit.
```

**Verify:** `backups/synergy_graphs_superseded/` contains all Gen1/2/3 `.pkl` files (count approximately 29); `backups/` root contains only Gen4 `.pkl` files (count approximately 24); README.md present in superseded folder.

---

## §4 Files touched / produced

**Moved:**
- `sweep_mutagen.py` → `backups/legacy/diag_2026-05-pre-rebuild/sweep_mutagen.py`
- `role taxonomy/role_taxonomy.py` → `backups/legacy/role_taxonomy_v1.py`
- Gen1/2/3 pickled graphs (~29 files) → `backups/synergy_graphs_superseded/`

**Deleted:**
- `role taxonomy/oracle_engine_v12.py` (duplicate of `backups/legacy/oracle_engine_v12.py`)
- `role taxonomy/` empty folder
- `backups/legacy/oracle_engine_v12` (corrupted no-extension file)

**New files:**
- `backups/synergy_graphs_superseded/README.md` — manifest explaining the archive

**Modified:**
- None. No source code changes.

**Post-merge Cowork follow-up (not in scope of this brief):**
- `PROJECT_STATE.md` "Parked / not blocking" — remove the four cleanup items (OI-1, OI-2, OI-3, archive Gen1/2/3) since they're now executed. Add to "Recent decisions" a one-line entry for the cleanup merge.

---

## §5 Decision log (locked at brief creation, 2026-05-22)

All decisions for this work derive from archaeology Session 5 disposition recommendations. No new strategic decisions are made in this brief.

- **Cleanup scope locked at four operations** (OI-1, OI-2, OI-3, Gen1/2/3 separation). Other cleanup recommendations from archaeology Part 5 (sealed_optimizer v4 patch consolidation, etc.) are deferred to future work — they require code annotations or notes which is more scope than pure cleanup.
- **No corrective-iteration cap needed.** Atomic operations; rollback is `git reset --hard master` if anything goes wrong.
- **Validator gate scope** includes the active-pipeline smoke test (A6) specifically to catch any inadvertent removal of files the active pipeline depends on. This is the same R7-style audit pattern archaeology Session 1 surfaced.

---

## §6 Validator claims (specific, bounded)

Invoke `oracle-validator` subagent (Opus 4.6, read-only) at completion.

**Claim 1 (REQUIRED, OI-1).** `sweep_mutagen.py` is absent from repo root and present at `backups/legacy/diag_2026-05-pre-rebuild/sweep_mutagen.py`. File content is byte-identical to the pre-move state (no modification, only move).

**Claim 2 (REQUIRED, OI-2).** `role taxonomy/` folder is absent from repo root. `backups/legacy/role_taxonomy_v1.py` exists with content matching the original `role taxonomy/role_taxonomy.py`. `backups/legacy/oracle_engine_v12.py` is unchanged from its pre-cleanup state.

**Claim 3 (REQUIRED, OI-3).** `backups/legacy/oracle_engine_v12` (no extension) is absent. `backups/legacy/oracle_engine_v12.py` and `backups/legacy/oracle_engine_v12_final.py` are still present and unchanged.

**Claim 4 (REQUIRED, Gen archive).** `backups/synergy_graphs_superseded/` exists and contains all `.pkl` files with timestamps from Apr 12, Apr 14, or Apr 16 2026. `backups/` root contains only `.pkl` files with Apr 23 2026 timestamps. `backups/synergy_graphs_superseded/README.md` exists with content explaining the archive. Total `.pkl` file count across both locations equals 53 (matching archaeology Session 4 inventory).

**Claim 5 (REQUIRED, A5).** `git diff --diff-filter=M master..HEAD` produces no output (no source file content was modified). `git diff --diff-filter=R master..HEAD` shows only renames consistent with §3 operations. `git diff --diff-filter=D master..HEAD` shows only the deletions specified in §3.

**Claim 6 (REQUIRED, smoke test A6).** Running `python -c "from stage1_card_loader import *; from card_quality_scorer import *; from sealed_optimizer_lp import *; from data_manager import *; from synergy_graph import *; from role_taxonomy import *"` from the worktree root succeeds with no `ImportError` or `ModuleNotFoundError`. Confirms the active sealed pipeline is unaffected by the cleanup.

**Phase passes if Claims 1-6 PASS.**

If any claim fails: stop. Anthony decides whether to rollback the cleanup (`git reset --hard master`) or address the specific failure. No corrective-iteration loop in this brief.

---

## §7 Out of scope

- **Any code modifications.** This is pure cleanup; no source files get edited.
- **`sealed_optimizer_v4.py` + `sealed_optimizer_v4_fixed.py` consolidation.** Archaeology recommended retaining v4_2 terminal and archiving the patches, but doing so cleanly requires either renaming with `_superseded` suffixes (file rename, not move) or adding a NOTE.md to `backups/legacy/`. Deferred — these files are already in `backups/legacy/` so the cleanup value is marginal.
- **Reviving legacy features.** Synergy Finder + Bridge Cards + Deck Builder revival is a separate decision; this cleanup makes revival easier but does not initiate it.
- **Updating `legacy_features_archaeology.md`** to reflect the new file locations. The archaeology document is a historical artifact at a point-in-time; updating it post-cleanup would obscure the audit trail. Future-Anthony reading it post-cleanup will see paths that no longer match reality, but the file content reflects the pre-cleanup state correctly.
- **Modifying `PROJECT_STATE.md`** or `SKILL.md` to reflect the cleanup. Those updates happen as a small Cowork follow-up after this brief merges.
- **Worktree cleanup** (removing the phase-8, phase-9, archaeology, and cleanup worktrees). Optional, deferred.

---

## §8 Risks

**R1. Active pipeline accidentally depends on something being removed.** Mitigation: A6 smoke test specifically catches this case. If smoke test fails, the failing import names the missing module; Anthony decides whether to restore or remediate.

**R2. Gen1/2/3 graph timestamps don't cleanly partition (e.g., some files have ambiguous dates).** Mitigation: Session 4 inventoried all 53 graphs with their timestamps; the archaeology document is the source of truth. If any file's generation is unclear, leave it at the original `backups/` location and surface in decisions log — better to under-archive than to misclassify.

**R3. `role taxonomy/` folder with embedded space in name causes shell-quoting issues.** Mitigation: Always quote the path in shell commands (`"role taxonomy/..."`). Git handles spaces correctly via quoted paths.

**R4. Corrupted `oracle_engine_v12` file has metadata that's load-bearing for some script.** Mitigation: Session 1 R7 audit showed no active-pipeline references; Session 3 confirmed it's a working-copy artifact. Risk is low. If anything breaks post-deletion, restore via `git checkout HEAD~1 -- "backups/legacy/oracle_engine_v12"` and surface as a finding.

**R5. Disk-space or path-length issues on Windows from the `role taxonomy/` folder name with space.** Mitigation: Path is short; no nested deep structure. Should not hit Windows MAX_PATH issues.

---

## §9 Worktree / merge workflow

- Worktree created from PowerShell (not Cowork): `git worktree add ..\the-oracle-mtg-legacy-cleanup -b legacy-cleanup master`
- All cleanup work in the worktree.
- **Direct Claude Code to the worktree path explicitly** in the kickoff prompt.
- Commit per operation OR batch into one commit at end — either pattern works. If batched, commit message should summarize all four operations.
- Validator subagent invoked at completion. Use `.claude/agents/oracle-validator.md` config; Opus 4.6.
- Merge to master via `--no-ff` after Claims 1-6 PASS.
- Push to origin after merge.
- **Never run git from Cowork.** Cowork edits files; Claude Code or PowerShell handles git.
- Worktree cleanup deferred to convenience.

---

## §10 Post-cleanup actions (Cowork follow-up, separate session)

After cleanup merges:

1. **Update `PROJECT_STATE.md`:**
   - Recent decisions: one-line entry "Legacy cleanup merged at `<hash>` — OI-1/2/3 executed; Gen1/2/3 graphs archived to `backups/synergy_graphs_superseded/`. Active pipeline smoke test PASS."
   - Parked items: remove the four executed cleanup entries (OI-1, OI-2, OI-3, archive Gen1/2/3).
2. **`SKILL.md`** — no update needed; the architecture section doesn't reference these specific files at the level of detail that the cleanup affects.
3. **Loop back to whatever Anthony picks next** — Phase 10a engineering, cheap legacy revival, framework v2 doc update, Stage 2 Silverquill fix, etc.

---

## §11 Claude Code session prompt (copy-paste-ready)

Single Claude Code session. Self-contained prompt:

```
Working directory: C:\dev\the-oracle-mtg-legacy-cleanup (the worktree from the legacy-cleanup branch, NOT the main repo at C:\dev\the-oracle-mtg). All operations land in this worktree.

Read legacy_cleanup_brief.md first — it is the canonical scope for this work. The full brief is in this worktree's root.

This is an operational cleanup session. Execute the four §3 operations atomically, validate via the §6 claims, and commit.

§3 operations to perform:

1. §3.1 OI-1: Move sweep_mutagen.py from repo root to backups/legacy/diag_2026-05-pre-rebuild/sweep_mutagen.py via `git mv`.

2. §3.2 OI-2: Move "role taxonomy/role_taxonomy.py" to backups/legacy/role_taxonomy_v1.py via `git mv`. Delete the duplicate "role taxonomy/oracle_engine_v12.py" via `git rm` (it is bitwise-identical to backups/legacy/oracle_engine_v12.py per archaeology Session 1 finding). The now-empty "role taxonomy/" folder will be implicitly removed since git doesn't track empty directories.

3. §3.3 OI-3: Delete the corrupted no-extension file via `git rm "backups/legacy/oracle_engine_v12"` (quote the path to disambiguate from oracle_engine_v12.py).

4. §3.4 Gen1/2/3 graph separation:
   - Create backups/synergy_graphs_superseded/ directory
   - Move all .pkl files with timestamps Apr 12, Apr 14, or Apr 16 2026 from backups/ to backups/synergy_graphs_superseded/ via `git mv`. Filename pattern: synergy_graph_<engine>_YYYYMMDD_HHMMSS.pkl
   - Apr 23 2026 timestamps stay at backups/ root (canonical Gen4)
   - Approximate file count: 29 files to move; 24 files to retain at backups/ root; total 53
   - Create backups/synergy_graphs_superseded/README.md with the content specified in §3.4 step 4 of the brief

Commit strategy: Either commit after each operation (4 commits total) OR batch into one commit with a summary message. Either pattern is fine.

After all operations complete:

5. Invoke the oracle-validator subagent (Opus 4.6, read-only) with brief §6 Claims 1-6 as the gating contract. Use .claude/agents/oracle-validator.md config. Capture the validator's CLAIM / EVIDENCE / VERDICT / CONFIDENCE / NOTES output. The smoke test (Claim 6) runs the Python import command from the brief and confirms no ImportError.

6. If validator passes all 6 claims, the cleanup effort is complete. Commit final state. Do NOT merge to master from Claude Code — Anthony handles the merge.

7. If validator returns FAIL on any claim, do NOT auto-correct. Document the failure clearly and stop. Anthony decides whether to rollback (`git reset --hard master`) or remediate.

Discipline reminders:
- No source code modifications. Pure file moves and deletions.
- Use `git mv` and `git rm` rather than filesystem operations directly — preserves git history of files as renames rather than delete+add.
- Quote paths with spaces (the "role taxonomy/" folder).
- If anything is ambiguous, surface to the decisions log rather than guessing.

Stop condition: All four §3 operations complete; validator Claims 1-6 PASS; final commit made on legacy-cleanup branch; ready for Anthony to merge to master.

Use Sonnet 4.6 with extended thinking. Opus 4.6 only for the validator subagent invocation.
```

---

**End of brief.**
