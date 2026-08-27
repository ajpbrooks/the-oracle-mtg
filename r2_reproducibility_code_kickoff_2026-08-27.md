# Code Kickoff — R2 Reproducibility + Bulk-Reader Family Sweep

**Drafted:** 2026-08-27 (Cowork, PM role) · **Model:** Opus 4.8 · **Gate:** oracle-validator
**Follows:** `bulk-iterator-streaming-fix` (`ae19544` → `72580c8`) — **merge that first, `--no-ff`, then branch from master.**
**Priority: §1 is Commit-2-blocking.** Hard deadline before `t1` on **2026-09-05**.

**Origin:** flags 1, 2, 3 and 5 from Code's own bulk-iterator report. All four were correctly raised and correctly not acted on. Two of them are worse than their position in that list suggests, and this brief says why.

---

## §1 — P0, blocks Commit 2

### 1a. Emit the `p0`-floor grid from `ppr_power_table_run` (Code's flag 5)

**Why this is the most serious item in the report.** `D-2026-08-27-1` specifies the pre-registration's **primary bar** as `50% ∧ $0.25` with **`p0` ≥ $0.50**. Its 21-day null — **2.779%** — is the number the entire power analysis rests on, and it is the number that set the watchlist target at N≈30 rather than N=15.

**That number is not reproducible from committed code.** Both Cowork's run and yours computed the floor columns out-of-band with uncommitted helpers. So Commit 2 would pre-register thresholds against a figure nobody can regenerate from the repo — which defeats the entire point of a pre-registration. On Oct 3, "where did 2.779% come from?" must have an answer that is not "a helper script that no longer exists."

**Task.** `ppr_power_table_run.py` emits the `p0`-floor dimension as first-class committed output: bars `25%∧$0.10`, `50%∧$0.25`, `100%∧$0.25`, `100%∧$0.50` × floors `none`, `$0.50`, `$1.00`. Both `nullHit` and pool-eligibility n per cell.

**Surface the floor inversion in the artifact itself.** A `p0` floor *raises* `nullHit` (100%∧$0.25: 0.159% → 0.490%) because a joint REL∧ABS bar mechanically excludes anything too cheap to clear the ABS leg, so the unfloored pool is diluted with never-eligible cards. It reads as a bug to anyone encountering it cold. A one-line note in the emitted `.txt` prevents a future reader — or Grok — from "correcting" it.

**Then re-run R2** and commit the artifact. It supersedes `hob_power_table_21d_v2.*` as the figure of record for Commit 2.

### 1b. Fix `archive_span_days` (Code's flag 1)

The committed R2 artifact carries `archive_span_days: 4` and a caveat reading *"With a 4-day archive… supports no verdict."* The archive holds **33 snapshots spanning 2026-07-16 → 2026-08-27**, and both 21-day endpoints are present.

**The artifact the pre-registration depends on currently disclaims itself into meaninglessness, using a false statement.** A reader quoting that caveat — future Anthony, the validator, Grok on a review pass — would correctly conclude the power table supports nothing.

**Ruling: this is not a decide-don't-patch case.** That caution exists to stop reflexive "fixes" to dead *scoring* code, where a red/green test ritual smuggles in a scoring change nobody chose (D-3, the ETB regex). This is a **provenance literal with zero calibration blast radius** — it changes no score, no cell, no pick. Different class. Fix it.

Compute the span from the archive. **P-4 test:** assert the emitted span matches the DB's actual `MAX - MIN` snapshot range on a fixture with a known span, and assert the caveat text is derived from that value rather than hardcoded. The file's own comment already says a hardcoded provenance string *"would lie precisely when it mattered most."* It is doing exactly that right now — make the comment true.

---

## §2 — P1, same family, cheap while the reader is fresh

Both are the identical whole-file-load pattern the shared reader now solves. Neither is layout-fragile, which is why they were correctly outside the last brief's scope.

**2a. `load_legalities` — 1,051 MB peak on the 202 MB `oracle_cards.json`.** It is the entire memory cost of the R2 run, which is on the Commit-2 path. Route it through the shared reader.

**2b. `price_snapshotter.rows_from_bulk` — the daily job.** Treat this as the highest-*consequence* item in the brief even though it is not deadline-blocking.

It currently runs against `oracle_cards` (~202 MB → ~1 GB peak) and survives. Under `--bulk default_cards` it is ~3.2 GB. This is the same failure family as the incident that silently froze the archive for nine days and cost one pre-registration window — and the liveness monitor that would *detect* that failure is still unbuilt. One set release, or one flag change, and the daily job is back in the failure mode we are still paying for.

Route it through the shared reader. **P-4:** bounded-RSS assertion on a large synthetic fixture, upper-bound timing only.

---

## §3 — Rule-4 answers you asked for

**Acceptance-manifest scope (PPR-BULK-1..4 in a profiler-workflow manifest).** **Leave them where they are.** They work, the schema fit exactly, and all four correctly FAIL against master. Splitting the price track into its own manifest mid-flight adds structural risk for zero additional test coverage before Oct 2. Revisit after Reality Fracture, when it is a tidying exercise rather than a change under deadline. You were right to record it rather than improvise.

**`--data-root` vs `--root`.** Cowork's error in the prior kickoff; `--root` is correct and covers all three data files. Noted for future briefs — no code change.

---

## §4 — Out of scope, flag and stop

- D-1..D-5 from `pipeline_integrity_brief_2026-07-10.md`. **Especially D-3** — still decide-don't-patch, and §1b is explicitly *not* a precedent for it.
- The liveness monitor (`snapshotter_liveness_monitor_code_kickoff_2026-08-27.md`) — separately briefed and queued next.
- Any recalibration. As before: if any change here perturbs a scoring output, **stop immediately and report.** The byte-identical `--window 3` reproduction from the last branch is the baseline that must continue to hold; re-run it as a canary.

---

## §5 — Reporting back

Per item: what ran, artifact path, commit SHA, validator verdict, and failing-before / passing-after evidence. Re-run the byte-identical `--window 3` canary and confirm it still holds. **Verify the committed artifact, not the reported claim.**

---

## Appendix — decisions to fold into `steering_2026-08-27_decisions.md` at merge

**D-2026-08-27-8 — `p0`-floor emission promoted to Commit-2-blocking.** The pre-registration's primary bar depends on a null that is not reproducible from committed code. Pre-registering against an unreproducible figure is self-defeating; the floor grid becomes first-class committed output before Commit 2.

**D-2026-08-27-9 — `archive_span_days` ruled a provenance defect, not a decide-don't-patch case.** Zero calibration blast radius; the artifact currently makes a false statement about itself that a pre-registration reader may quote. Fixed with a derived-value test. Explicitly **not** a precedent for D-3.

**D-2026-08-27-10 — bulk-reader family sweep.** `load_legalities` and `price_snapshotter.rows_from_bulk` routed through the shared reader. The second is the daily job and shares a failure family with the 9-day archive freeze; prioritised on consequence, not deadline.

**D-2026-08-27-11 — acceptance-manifest split deferred.** PPR-BULK-1..4 stay in the profiler manifest until after Reality Fracture (Rule-4, Cowork-recommended, Anthony to ratify).
