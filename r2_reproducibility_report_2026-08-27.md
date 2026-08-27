# R2 Reproducibility + Bulk-Reader Family Sweep — Code Report

**Brief:** `r2_reproducibility_code_kickoff_2026-08-27.md` (Cowork, 2026-08-27, amended before handover)
**Branch:** `r2-reproducibility-and-bulk-sweep`, off `master` at `f4d76d3`. **Committed, NOT merged** — awaiting Cowork verify + `--no-ff`.
**Deadline:** before `t1` 2026-09-05. **Status: all in-scope items complete.**

---

## 0. One-line status per item

| Item | Status | Commit |
|---|---|---|
| §1a `p0`-floor grid as committed output | DONE | `695479a` |
| §1b `archive_span_days` derived | DONE, **widened to 5 instances** | `0851ebb` + `d0c4e61` |
| §2a `load_legalities` through the shared reader | DONE | `5dbdb59` |
| §2b `price_snapshotter` | **NOT TOUCHED** — byte-unchanged vs `master`, verified | — |
| §3 Rule-4 answers | acknowledged, no code change; **one manifest retarget was forced** | `7b7b3f9` |
| R2 re-run + artifact of record | DONE — `hob_power_table_21d_v3.*` | `51d1267` + `54684e2` |
| `--window 3` canary | **HOLDS** | see §4 |

---

## 1. §1a — the `p0`-floor grid is now committed output

**What ran.** `python ppr_power_table_run.py --t0 2026-07-16 --window 21` against the live archive, from committed code only. Artifact: `hob_power_table_21d_v3.json` / `.txt`. It **supersedes `hob_power_table_21d_v2.*`** as the figure of record for Commit 2; v2 is left in place as history, because it is the artifact that carried the false caveat and is worth being able to point at.

**Where the computation lives.** `ppr_backtest.p0_floor_grid(base, bars, floors)` — pure, takes the already-computed measurable deltas as plain data. It rides the delta pass `power_table` already makes, so it adds no archive I/O, and it is unit-testable with no sqlite at all. `power_table` calls it and carries the result. Bars and floors are parameters, not a frozen grid.

Grid = the four bars the pre-registration names × floors (none, $0.50, $1.00) — a deliberate **subset** of the full 20-cell REL×ABS grid. Crossing all 20 with three floors triples the table and buries the four cells that carry a decision.

**The numbers.**

```
   p0floor    REL     ABS    poolN   hits   nullHit
      none   25%    0.10    15745    373   2.3690%
      none   50%    0.25    15745     92   0.5843%
      none  100%    0.25    15745     25   0.1588%
      none  100%    0.50    15745     17   0.1080%
     $0.50   25%    0.10     2447    210   8.5819%
     $0.50   50%    0.25     2447     68   2.7789%   <- the primary bar
     $0.50  100%    0.25     2447     12   0.4904%
     $0.50  100%    0.50     2447     12   0.4904%
     $1.00   25%    0.10     1297    123   9.4834%
     $1.00   50%    0.25     1297     35   2.6985%
     $1.00  100%    0.25     1297      6   0.4626%
     $1.00  100%    0.50     1297      6   0.4626%
```

**Reconciliation with the Cowork cross-check** (`hob_power_table_and_bar_recommendation_2026-08-27.md` §1): **every hit count matches exactly** — 373/92/25, 210/68/12, 123/35/6. The denominators differ by two cards (2,447 vs 2,449; 1,297 vs 1,299), which is the same +2 already disclosed there: the out-of-band regex projection built a §A pool of 15,795 against the committed path's 15,793. Hence **2.7789% here vs 2.777% there**. The committed path is the reproducible one, and is what Commit 2 should quote. The brief's `2.779%` matches this run.

**The inversion is surfaced in the artifact.** `P0_FLOOR_INVERSION_NOTE` is rendered into every emitted `.txt`, immediately under the grid:

> A p0 floor RAISES nullHit, and that is arithmetic, not a bug. A joint REL AND ABS bar can only be cleared from t0 >= ABS/REL on a bare-threshold move, so the UNFLOORED pool is diluted with cards priced too low to ever qualify. Removing them shrinks the denominator faster than the numerator and the base rate goes UP. Do not 'correct' the sign.

It travels **with the numbers**, not in a docstring, because the reader who needs it is reading the artifact.

**Failing-before / passing-after.** Before: no committed code emits a floor column; `grep -r p0_floor` on `master` returns nothing outside the brief. After: T21 (`tests/test_ppr_backtest.py`) pins hand-computed `pool_n`/`hits`/`rate`, the inversion **directionally** (0.20 → 0.3333 on a fixture where the arithmetic is visible in the comment), the inclusive floor boundary (a card at exactly $0.50 is *in* the $0.50 sub-pool — an exclusive `>` would silently shift every floored denominator), empty-sub-pool → `None` not `0.0`, parameter threading with non-default values through both the pure function and `power_table`, the note's presence in rendered text, and **cell invariance**: changing the floor parameters leaves `cells` and `uplift_null_by_k` byte-identical.

---

## 2. §1b — the artifact stops lying about its own archive

The committed R2 artifact carried `archive_span_days: 4` and a caveat reading *"With a 4-day archive … supports no verdict"*, while the archive spans **42 days (2026-07-16 .. 2026-08-27, 33 snapshots)** with both 21-day endpoints present.

**Ruled a provenance defect, not decide-don't-patch** (D-2026-08-27-9): zero calibration blast radius, no score/cell/pick changes. Explicitly not a precedent for D-3.

**What was built.**
- `archive_span(conn)` — the DB's own MIN/MAX and `MAX - MIN` in days, plus `snapshot_count` reported **alongside** it, because a 42-day span holding 33 snapshots has gaps and a caveat quoting only the span hides them. Empty archive → `None` endpoints, never a fabricated zero-length range.
- `archive_coverage_note(span, t0, window)` — one derived sentence, shared by every note that describes the archive.
- The distinction drawn is **coverage, not length**: does `[t0, t0+window]` lie inside the snapshot range. It deliberately says nothing about whether the **horizon has resolution** — a separate property, reported separately. Conflating the two is how the old sentence managed to be wrong and reassuring at once.

**Scope widened, and why.** The brief named one literal. The test I wrote for it found more — this is the first thing to flag for ratification.

| # | Where | Emitted into |
|---|---|---|
| 1 | `power_table`'s `caveat` | the R2 artifact (the one the brief names) |
| 2 | `compare_to_null`'s `note` | the edge-claim artifact |
| 3 | `reprint_sanity_check`'s `note` | the §4F artifact |
| 4 | `main()`'s `--help` epilog | every `--help` |
| 5 | `ppr_power_table_run`'s `interpretation` block | **the R2 artifact of record** |

1–3 are now derived from one shared function. 4 cannot be (argparse builds the epilog before any DB is open), so it asserts no span at all and points at the artifact.

**#5 is the one worth a decision.** Found while verifying the §1a output. The two `interpretation` warnings were measured on a 3-day run and then emitted verbatim into `hob_power_table_21d_v2.json` — the 21-day figure of record. Every clause was false of the artifact carrying it:

- *"most cards move exactly 0.00% over 3 days"* — the run is 21 days.
- *"hits are so rare (<0.3%)"* — the worst cell hits at 2.37%, and the floored 25%∧$0.10 cell at 8.58%.
- *"With a real 21-day window these distributions should spread out"* — this **is** a real 21-day window.
- And `cells_with_zero_required_margin` was **0**, so the warning described a condition that was not present.

Both warnings are now **conditional on the state they describe** and quote **measured** values (`pool_flat_share` / `pool_flat_count` — new, descriptive only, entering no cell — plus `max_null_hit_rate` and the actual `window_days`). A run where the condition does not hold now says so.

The regenerated v3 reads:

> 21.7% of the measurable pool moved exactly 0.00% over the 21-day window (3,424 of 15,745) … The zero-margin horizon artifact this field exists to warn about is **NOT present in this run**.

> Null precision@K p95 = 0.0000 in 26 of 40 scored cells: hits are rare enough (max nullHit **2.3690%**) that a size-K draw usually contains none.

A detail worth having: the refreshed `--window 3` canary now measures **57.2% flat (9,028 of 15,793)** — the old hardcoded string said *"~57% of cards move exactly 0.00%"*. It was **true, once**. The defect was never a wrong measurement; it was a measurement that outlived the run it came from and got emitted on every other window. That is the same shape as `archive_span_days: 4`, and it is why deriving beats correcting.

I judged this in scope under §1b's own ruling — same defect class, same zero blast radius, and it sits in the very artifact the brief exists to make trustworthy. **Flagging it explicitly for Anthony/Cowork to ratify or revert**; it is isolated in `d0c4e61`, so reverting costs one `git revert`.

T23 pins it: `run.main()` driven at **two** window lengths on **one** fixture with the real `power_table` — same archive, same pool, same seed, so anything identical across the two runs is a constant, and a constant is what the defect was. It asserts the measured flat share (4/4 at 3d, 3/4 at 21d), that the warning is **not** constant across windows, that each warning appears **iff** the condition it describes obtains, and that **both** branches of that conditional are exercised.

**Failing-before / passing-after.** T22 pins: the span equals an **independent** MAX−MIN re-derivation; the caveat tracks the archive it is given (two fixtures, 40 days vs 4, producing different text for the *same* t0/window — a constant cannot pass); both coverage branches; the empty-archive branch; and an **AST guard** that no emittable string literal asserts a hardcoded span (AST, not substring, because the docstrings legitimately quote the sentence while explaining its removal). T19 pins that the runner's `archive_span_days` is derived from the power table's own `archive` block, using a `4242` sentinel unreachable from the fixture — a hardcoded literal *or* an independent re-query both fail it. T14/T16 pin the other two derived notes.

---

## 3. §2a — `load_legalities` through the shared reader

The last whole-file `json.load` on the Commit-2 path: **1,051 MB peak on the 202 MB `oracle_cards.json`**, the entire memory cost of an R2 run.

Unlike `load_first_printing` it never crashed and never returned a wrong answer, so no test could have caught it and no run would have noticed until the machine ran out of memory. **Its defect is measured, not asserted.**

**Measured (B8, `tests/test_bulk_iterator.py`, child process, 100 MB single-line fixture):**

| | peak RSS | wall |
|---|---|---|
| committed-before (whole-file `json.load`) | **547 MB** | 0.6 s |
| after (shared streaming reader) | **171 MB** | 0.9 s |

3.2× reduction, against a **400 MB ceiling the before-idiom is shown to breach** — a ceiling nothing violates has no teeth. Wall clock is an **upper** bound only; a lower-bound assertion passes by waiting longer (the unwired-timeout lesson from the 2026-07 snapshotter lock work).

B8's ceiling is looser than B5's on purpose and says so: `load_legalities` retains one entry per `oracle_id` by construction, so its floor is O(distinct cards). The claim is that peak tracks the **retained table**, not the whole parsed document.

**Behaviour parity is pinned, not assumed.** B7 asserts the return value is byte-for-byte what the committed-before idiom produced on the same input — including the `or {}` mapping for absent/null `legalities`, which `build_b_random_pool` relies on to fail a card closed. The absent-key vs empty-dict distinction is load-bearing downstream, so it is tested directly. An AST check confirms the function **calls** `iter_bulk_records` and makes no `json.load` call (substring would not do — the docstring names `json.load` while explaining why it no longer calls it).

---

## 4. The canary

**It holds.** `--window 3`, `t0` 2026-07-16, live archive, master's code vs this branch's:

- `cells` — **byte-identical**
- `uplift_null_by_k` — **byte-identical**
- `pool_requested` / `pool_measurable` / `pool_dropped` / `drop_census` / `seed` / `r` / `window_days` / `tolerance_days` / `grid_rel` / `grid_abs` / `grid_k` — identical

The only differences are the added blocks (`archive`, `p0_floor_grid*`) and the corrected provenance (`archive_span_days` 4 → 42) plus the derived caveat. The same holds for the 21-day run: **v3's `cells` and `uplift_null_by_k` are byte-identical to v2's.** The null numbers the pre-registration was going to freeze off did not move; what changed is that they are now reproducible from committed code, and that the artifact stops disclaiming itself with a false statement.

One presentational caveat on the word *byte-identical*: Python writes CRLF and `.gitattributes` stores LF, so file-level comparison is line-ending-normalised. The JSON structures compared above are exact. Left alone deliberately — changing the writers' newline handling would touch every artifact's bytes for no functional gain.

---

## 5. §3 — Rule-4 answers, and one thing they forced

Both answers acknowledged, no code change intended:
- **`--data-root` vs `--root`** — `--root` is correct and already in the runner. Nothing to do.
- **Acceptance-manifest scope** — PPR-BULK-1..4 stay in the profiler-workflow manifest. Not split (D-2026-08-27-11).

**But the sweep forced a retarget, and it is worth reading.** `python -m profiler.validate_acceptance` went to **OVERALL FAIL** at PPR-BULK-4 after the §2a commit: the criterion pins the literal `"B7  both call sites"`, and B7 now covers **three** call sites (`load_first_printing`, `load_legalities`, `load_bulk`).

I **retargeted the criterion rather than reverting the wording**. Restoring a literally false word to keep a string match alive is the defect class D-2026-08-27-9 rules on — the gate would pass while the claim it names became untrue, which is the exact shape PPR-BULK-* exists to catch. PPR-BULK-2 was also widened (a third `required_field` for the `oracle_cards` reader, so an incomplete revert of the sweep is mechanically visible), and PPR-BULK-4 now pins `B8` so the new gate cannot be quietly gutted either. Retargeting a criterion is **not** the manifest split that was deferred.

Validator: **OVERALL PASS** (was OVERALL FAIL).

---

## 6. §4 — flag and stop

- **`price_snapshotter.py`** — **not touched.** `git diff master..HEAD -- price_snapshotter.py tests/test_price_snapshotter.py` is empty. Deferred past `t1` per §2b; I did not form an independent view that it should move, so there is nothing to flag.
- **D-1..D-5** — untouched. §1b is explicitly not a precedent for D-3.
- **Liveness monitor** — not built here; separately briefed and queued next.
- **Recalibration** — none. The canary in §4 is the evidence.

---

## 7. Gates

| Gate | Verdict |
|---|---|
| `tests/test_ppr_backtest.py` (T1–T23) | **PASS** |
| `tests/test_bulk_iterator.py` (B1–B8) | **PASS** |
| `tests/test_ppr_manifest_parity.py` (P1–P7, live data) | **PASS** |
| `tests/test_scryfall_bulk.py` | **PASS** |
| `tests/test_price_snapshotter.py` | **PASS** (unchanged code, run as a regression check) |
| `tests/test_revival_extractor.py` | **PASS** |
| `python -m profiler.validate_acceptance` | **OVERALL PASS** |
| `oracle-validator` | **all 6 claim sets CONFIRMED** — see §8 |

---

## 8. oracle-validator

**Verdict: all six claim sets CONFIRMED.** Five at HIGH, one (2c, "no stale
literal survives anywhere emittable") at MEDIUM — and the validator said exactly
what would raise it to HIGH, so I did that (see below).

| Claim | Verdict |
|---|---|
| 1 — `p0`-floor grid is first-class committed output | **CONFIRMED / HIGH** |
| 2 — no hardcoded archive span where it can be emitted | **CONFIRMED / MEDIUM** |
| 3 — `load_legalities` no longer whole-file loads | **CONFIRMED / HIGH** |
| 4 — the `--window 3` canary holds | **CONFIRMED / HIGH** |
| 5 — scope discipline (`price_snapshotter` untouched) | **CONFIRMED / HIGH** |
| 6 — gates | **CONFIRMED / HIGH** |

It did not take my word for the headline number: it re-derived 2.7789% / 68 /
2,447 from its own raw SQL at the two snapshot dates, with its own arithmetic and
its own hit rule, and matched exactly. It also re-ran the full 21-day generation
and found **every top-level key** of the regenerated artifact identical to the
committed one, `provenance` included — which is the actual §1a claim, that the
figure is reproducible from committed code alone.

It mutation-tested rather than read:

| Mutant | Result |
|---|---|
| `"p0_floor_grid": []` in `power_table`, function left intact | T21 **FAILS** — the "tested but never called" shape is guarded |
| floor boundary `>=` → `>` | 6 T21 checks **FAIL** |
| stale span as an emittable literal in `ppr_backtest` | T22 **FAILS** |
| stale span in a `ppr_backtest` **docstring** | T22 passes — the AST guard genuinely distinguishes the two |
| `"archive_span_days": 4` restored in the runner | T19 **FAILS** on the 4242 sentinel |
| **stale span in the runner's `--help` text and module banner** | **nothing failed** |

### What I did about it

**Note 2 / Note 6 — the runner's `--help` surface was undefended.** Real gap, and
it is the same shape as the epilog I missed on the first pass. `ppr_power_table_run`
builds its parser with `description=__doc__`, so its module docstring *and* every
`help=` string print at `--help`; T22's guard was scoped to `ppr_backtest.py` and
excluded docstrings there. The guard now runs over both modules with a
`docstrings_are_emitted` flag — excluded for `ppr_backtest` (whose `main()` passes
a literal `description=`), **included** for the runner. Both halves of the
validator's Mutant D now fail the gate; I re-injected them to confirm. The premise
the exclusion rests on is asserted too: if `ppr_backtest` ever starts passing
`description=__doc__`, that check fails rather than the exclusion silently going
wrong.

**Note 1 — the `interpretation` block.** Independently confirmed what I had already
queued, and called it "the strongest thing I found". Fixed; see §2 above and the
decision request in §9.

**Note 3 — asymmetric stale prose.** `ppr_backtest.py`'s module banner still read
*"The live archive currently holds FOUR consecutive days … There is no signal in
four days"* while I had corrected the sibling banner in the runner. Fixed, and the
widened guard now covers it. The runner's banner also had to stop *quoting* the old
phrase, because on that module the docstring is itself an emitted surface — a
quoted stale literal on a user-facing surface is still a stale literal there.

**Note 5 — cosmetic.** T21's failure detail read confusingly under mutation. Fixed.

**Note 3, third bullet — `PROJECT_STATE.md`. NOT FIXED, flagged.** Line 3: *"The
power table reports (correctly) that a 4-day archive supports no verdict yet"*;
line 22: *"on a 4-day archive the required-uplift margin is 0.0000 across the whole
grid"*. Both present tense, both false, and the second is now doubly false — the
margin is not 0.0000 across the 21-day grid. This is the same reader-quotes-a-false-
self-description risk. I have not touched it: `PROJECT_STATE.md` is the project's
status narrative, not a provenance literal in an artifact, and rewriting live status
prose is Cowork's call, not a side effect of a code branch. **Recommend updating it
at merge.**

---

## 9. What Anthony / Cowork are being asked to decide

1. **Ratify or revert the §1b widening.** The brief named one stale literal; I fixed five. Four are the same sentence in the same module and I consider them non-optional (fixing one and leaving three leaves the identical false statement reachable through a different artifact). The fifth — the `interpretation` block — is the judgement call, and it is isolated in its own commit.
2. **Ratify the acceptance-manifest retarget** (§5). It was forced, but it edits a gate, and edits to gates should be seen.
3. **Quote 2.7789%, not 2.777%**, for the primary bar in Commit 2 — the committed path's pool is 15,793, and that is the number a reader can regenerate.

## Appendix — decisions to fold into `steering_2026-08-27_decisions.md` at merge

**D-2026-08-27-8** — `p0`-floor emission promoted to Commit-2-blocking. Delivered: `ppr_backtest.p0_floor_grid`, carried by `power_table`, rendered with its inversion note, committed as `hob_power_table_21d_v3.*`. Primary bar 50%∧$0.25 with `p0` ≥ $0.50 = **2.7789%** (68 / 2,447).

**D-2026-08-27-9** — `archive_span_days` ruled a provenance defect. Delivered, and **the instance count was five, not one**. Instances 1–3 share one derived function; 4 (the `--help` epilog) cannot be derived and now asserts nothing; 5 (the `interpretation` block, found while verifying §1a, false in the 21-day artifact of record) is flagged for ratification.

**D-2026-08-27-10** — bulk-reader family sweep, split by risk. `load_legalities` done and measured (547 MB → 171 MB). `price_snapshotter.rows_from_bulk` untouched and byte-unchanged, still deferred past `t1`.

**D-2026-08-27-11** — acceptance-manifest split deferred; PPR-BULK-* stay in the profiler manifest. Two criteria were **retargeted** in place (not moved) because the §2a sweep made PPR-BULK-4's pinned string false.
