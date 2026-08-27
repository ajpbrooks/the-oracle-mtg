# Code Kickoff — HOB Pre-Registration Support Runs

**Drafted:** 2026-08-15 (Cowork, PM role) · **Implements:** `hob_prereg_2026-08-15.md` §A/§B-excl/§D
**Recommended model:** Opus 4.8 (per the 2026-06-13 convention) · **Gate:** oracle-validator on every "passed"/"working" claim
**Worktree:** create a fresh worktree from `C:\dev\the-oracle-mtg` via `git worktree add` — **not** a sibling dir the main repo doesn't track (2026-06-19 stranded-worktree lesson). Report the commit SHA + `git log --oneline` line back.
**Data-path gotcha:** gitignored bulk artifacts (`*.pkl`, `default-cards.json`, `price_history.sqlite`) live in the MAIN checkout — pass `--data-root` / `--db` pointers when running from a worktree.

**Scope discipline:** this brief is R1–R3 plus, separately gated, R4. If you find an adjacent defect, **flag and stop** — do not improvise into it.

---

## Context (why this is urgent)

The HOB pre-registration was never locked and the set has released. The run has been re-anchored to `t0` = 2026-08-15 / `t1` = 2026-09-05 to test the post-release settling wave. The corruptible artifact is the **watchlist**, so it locks first (Commit 1, Anthony-owned). These runs feed **Commit 2** (thresholds), which must land before `t1` exists on 2026-09-05.

Nothing here may look at data on or after `t1`.

---

## R1 — Already-moved exclusion artifact (blocks Commit 1)

**Task.** Materialise, as a committed artifact, every card that cleared **REL ≥ 50% ∧ ABS ≥ $0.25** between `snapshot_date` 2026-08-06 and 2026-08-15, restricted to cards with `usd < $3.00` and non-NULL `usd` at 08-06, excluding `set_code = 'hob'`.

**Output:** `hob_already_moved_2026-08-15.json` (+ a readable `.md`), fields: `oracle_id`, `name`, `p0`, `p1`, `abs_delta`, `rel_delta`, `set_code`.

**Cowork's read-only proxy result, for cross-check only:** n = **97** at that bar; n = **25** at 100% ∧ $0.25; paired cheap universe n = 28,585. If your count differs materially, reconcile before proceeding — do not silently adopt either number.

**Why it exists:** it is the enforceable guard against hindsight in §B. Self-attested blindness is not verifiable; an exclusion list is.

---

## R2 — 21-day power table over the §A pool (blocks Commit 2)

**Task.** Re-run `ppr_power_table_run.py` over the **frozen §A universe** (eternal-playable ∧ first-paper-printing ≥ 2 yrs ∧ `usd` < $3 non-NULL ∧ in-graph via committed `synergy_node_manifest.json`) across the window **2026-07-16 → 2026-08-06** (21 days, entirely pre-prerelease).

**Grid required:** bars `25%∧$0.10`, `50%∧$0.25`, `100%∧$0.25`, `100%∧$0.50` × `p0` floors `none`, `$0.50`, `$1.00`. Report `nullHit` and pool-eligibility % for every cell.

**Load-bearing correction this run exists to fix.** The superseded 08-06 scaffold proposed freezing thresholds against the **12-day** null (07-16 → 07-28) while running a **21-day** horizon. Cowork's unfiltered proxy measures the 21-day base rate at ~**1.8×** the 12-day rate (0.137% vs 0.077% at `100%∧$0.25`). Using the shorter window would have made the bar look easier to beat than it is — anti-conservative, and precisely the class of error this project has been burned by. **The null window must match the test horizon.**

**Known caveat to handle explicitly:** the 21-day window's `t1` (08-06) sits on the schema-migration bulk restore, and ~48 cards drop for no-`t1` versus 1 in the clean 12-day window. Report the drop count; do not impute.

**Cowork's unfiltered proxy, for sanity-check only (NOT for freezing):**

| Bar | no floor | `p0 ≥ $0.50` | `p0 ≥ $1.00` |
|---|---|---|---|
| 100% ∧ $0.25 | 0.137% (n=28,548) | 0.406% (n=4,685) | 0.320% (n=2,503) |
| 50% ∧ $0.25 | 0.553% | 2.540% | 2.357% |
| 100% ∧ $0.50 | 0.095% | 0.406% | 0.320% |

Note the counterintuitive direction: a `p0` floor **raises** `nullHit`, because the joint bar mechanically excludes anything under $0.25 at `t0`, so the unfloored pool is diluted with never-eligible cards. Surface this in the report so the floor is chosen deliberately.

---

## R3 — B-reprint list (blocks Commit 1)

**Task.** List every HOB card with a true earlier **paper, non-digital** printing, computed via `min(released_at)` over paper printings in `default-cards.json` — **not** the oracle-bulk representative date.

**Why:** the representative-date trap silently missed 20 real reprints in Marvel (45 → 65). A revival signal that surfaces reprints is inverted.

Also report the loaded HOB card count and confirm completeness (~180 nonland / 193 unique expected; the archive currently carries 188 `hob` rows). If the pool reads as still-spoiling rather than complete, **stop and flag** — that gates the §A refresh decision.

---

## R4 — Snapshotter liveness monitor (SEPARATE GATE — recommend running it first)

**Status:** scoped but never built (`snapshotter_liveness_monitor_brief_2026-08-06.md`, `f1dd26b`). **Cowork recommendation: promote it from "medium priority / non-blocking" to a dependency of this pre-registration.**

**Reasoning, stated plainly.** The snapshotter died silently on ~2026-07-28 and wrote nothing for nine days. Those nine days are permanently unrecoverable — Scryfall bulk is current-snapshot-only. It was found only because the Hobbit run-sheet forced someone to look, and the automated backup actively *masked* it by faithfully re-archiving a frozen DB. That failure has now cost one pre-registration window. If it recurs between 08-15 and 09-05 it destroys this run; if it recurs around **Reality Fracture (Oct 2)** it destroys the decisive one. The expected cost of building it is a few hours; the expected cost of not building it is a whole test window, and we have already paid that price once.

**Three Rule-4 opens already on record, with Cowork recommendations:**

| Open | Cowork recommendation | Reasoning |
|---|---|---|
| Alarm channel | **Email-on-alarm as primary** | A Task-Scheduler exit code or a sentinel file repeats the exact must-go-look flaw that just failed. The alarm has to arrive somewhere Anthony already reads. |
| Staleness threshold | **1 day** | Asymmetric: a false alarm is trivial, a lost day is unrecoverable. |
| Row-count floor | **Relative** — today < 90% of trailing-7-day median | Never a brittle hard constant; row counts drift upward with every set. |

Two independent tripwires as scoped: archive liveness, and backup non-progress (the second is what would have caught the byte-identical `.gz` masking).

**Definition of Done applies:** P-4 — anything touching a regex, an LP constraint, or a cross-stage field ships with a unit test in the same commit. Include an **upper-bound** timing assertion, not a lower-bound one (a lower bound passes by waiting longer — the unwired-timeout lesson).

---

## Reporting back

For each of R1–R4: what ran, the artifact path, the committed SHA, and validator verdict. **Verify the committed artifact, not the reported claim** — that is the standing gate, and it has caught a false PASS before.
