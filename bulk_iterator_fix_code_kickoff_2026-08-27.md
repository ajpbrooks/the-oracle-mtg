# Code Kickoff — Bulk-Iterator Streaming Fix (D-2026-08-27-3)

**Drafted:** 2026-08-27 (Cowork, PM role) · **Model:** Opus 4.8 · **Gate:** oracle-validator on the "working" claim
**Worktree:** fresh worktree via `git worktree add` from `C:\dev\the-oracle-mtg` — **not** a sibling dir the main repo doesn't track (2026-06-19 stranded-worktree lesson). Report the commit SHA + `git log --oneline` line. Merge `--no-ff`.
**Data-path gotcha:** `default-cards.json` (623 MB) and `price_history.sqlite` are gitignored and live in the MAIN checkout. Pass `--data-root` / `--db` pointers when running from a worktree.
**Priority: HOB-blocking.** This is on the critical path for Commit 2, hard-deadlined before `t1` on **2026-09-05**.

---

## 1. What is actually broken

Post-migration, Scryfall's `default-cards.json` is materialized as a **single line** — one 623 MB JSON array, zero newlines (verified: `wc -l` returns 0).

`ppr_power_table_run._iter_bulk_cards` line-streams first and falls back to a whole-file `json.load` when the line pass yields nothing. On a single-line array the line pass **always** yields nothing, so it **always** takes the fallback, which allocates the entire document. On a 4 GB machine it is OOM-killed.

**Both versions in play are broken, differently:**

| Version | Behaviour |
|---|---|
| Committed `master` | pre-migration idiom → yields nothing / silently wrong result |
| Working-tree edit (uncommitted, `mtime` 2026-08-06 15:27 UTC) | line pass empty → whole-file `json.load` → **OOM** |

**`revival_extractor._iter_bulk` is committed and carries the same flaw.** Its docstring is cited by the orphaned edit as "the ratified migration-robust idiom" — the idiom was ratified without ever being tested against the layout it was written for. **Both call sites are in scope.**

### Provenance note — read this before you start

The working-tree edit to `ppr_power_table_run.py` is **orphaned work from the 2026-08-06 JSONL migration batch**. Its siblings were committed and merged (`9fe6ce8` → `8d8b61c`, gate-verified); this file was left behind for three weeks. So the migration fix was landed *incompletely*, and the gap was invisible because the acceptance manifest had no criterion covering this file.

**Do not treat that edit as a starting point. Re-derive the fix.** It does not solve the problem it claims to solve — it converts a silent empty result into a memory blow-up.

---

## 2. Scope

Replace the layout-fragile iterator with one that **actually streams a single-line array**, at both call sites:

- `ppr_power_table_run._iter_bulk_cards`
- `revival_extractor._iter_bulk`

Preferred shape: **one shared helper**, so the idiom cannot drift apart again — `scryfall_bulk.py` is the natural home, since it already owns `_materialize_array` and is where the migration knowledge lives. If you disagree on placement, flag and stop rather than picking a second-best home silently.

**Requirements:**

- Streams a single-line `[{...},{...}]` array in bounded memory.
- Still handles a genuine one-object-per-line file (the legacy layout).
- **Fails loudly** on a layout it cannot parse. Never returns an empty iterator on a non-empty file — that silent-empty behaviour is the root of both the original migration incident and this one.

**Reference point, not a specification:** Cowork's verification run did a full field-level pass over the 623 MB file in **3.2 s** by splitting on top-level object boundaries and regex-projecting the needed fields. That is a *verification helper*, not production code, and is not committed. A proper streaming parse is the right production answer; the 3.2 s figure is there so you know what good looks like and don't accept something 100× slower.

---

## 3. Definition of Done (P-4 — tests in the same commit)

- **Single-line array fixture** → iterator yields the expected object count. This test **must fail on the current code** before it passes — demonstrate that.
- **One-object-per-line fixture** → same object count (no regression on the legacy layout).
- **Malformed/unknown layout fixture** → raises loudly. Assert it does **not** return an empty iterator.
- **Bounded memory:** assert peak RSS stays under a sane ceiling while iterating a large synthetic fixture. Do not assert on wall-clock alone.
- **Upper-bound timing assertion, not a lower-bound one** (a lower bound passes by waiting longer — the unwired-timeout lesson).
- Both call sites covered, or the shared helper covered once plus a thin test per call site.

---

## 4. Acceptance-manifest gap to close

The reason this survived three weeks is that `profiler/acceptance_manifest.json` had no criterion touching this file. **Add one**, so a future incomplete merge is mechanically visible rather than depending on someone forcing a look.

If wiring a criterion for a non-profiler file doesn't fit the manifest's current schema, **flag and stop** — that's a design call, not something to improvise.

---

## 5. Verification run once green

Run the real R2 and report the grid:

```
python ppr_power_table_run.py --t0 2026-07-16 --window 21 \
  --json-out hob_power_table_21d_v2.json --txt-out hob_power_table_21d_v2.txt
```

**Cross-check against Cowork's read-only run** (`hob_power_table_and_bar_recommendation_2026-08-27.md`). Expected, and these should reconcile closely:

- §A pool at `t0` = 2026-07-16: **15,795** (the committed 07-20 run recorded 15,793)
- paired at `t1` = 2026-08-06: **15,747**, with **48 dropped for no-`t1`** — report the drop count, **do not impute**
- `50% ∧ $0.25` no floor: **0.584%** · at `p0` ≥ $0.50: **2.777%**
- `100% ∧ $0.25` no floor: **0.159%** · at `p0` ≥ $0.50: **0.490%**

**If your numbers differ materially, stop and reconcile before reporting.** Do not silently adopt either set. Cowork's run used a regex projection rather than a JSON parse; a discrepancy is as likely to be a defect in that helper as in yours, and either way it must be understood before the pre-registration leans on these figures.

---

## 6. Out of scope — flag and stop

- The four remaining LP/parsing defects (D-1..D-5) from `pipeline_integrity_brief_2026-07-10.md`. **Especially D-3, the dead ETB regex — that one is a decide-don't-patch, not a fix.**
- The liveness monitor (separately briefed, `snapshotter_liveness_monitor_code_kickoff_2026-08-27.md`).
- Any recalibration. This fix changes *how the file is read*, not *what is scored*. **If you find it perturbs any scoring output, stop immediately and report** — that would mean the committed pre-migration path was silently producing different data than expected, which is a much larger finding than this brief.

---

## 7. Reporting back

What ran, artifact paths, commit SHA, validator verdict, and for each §3 bullet the teeth-test evidence (failing-before / passing-after). **Verify the committed artifact, not the reported claim.**
