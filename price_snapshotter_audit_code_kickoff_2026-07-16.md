# Code Kickoff — Retroactive Audit: `price_snapshotter.py`

**Status:** NEW — ACTIVE, ready for Code. Cowork-drafted 2026-07-16.
**Type:** Retroactive audit of Cowork-authored production code (a flagged Rule-1/Rule-3 deviation — see `ai_tool_governance.md` Code role → "Scope of implementation" + anti-pattern #7, and the PROJECT_STATE deviation note).
**Why this exists:** Cowork authored, self-tested, and committed the price snapshotter this session without a brief→Code handoff or the validator/auditor gates. Self-testing is not the independent verification the gate exists to provide. Anthony's call (Rule 4): route it to Code to audit under the gates rather than trust the author's own tests.

---

## §1 Scope — STRICT

**Audit only these two files. Do not add features, do not touch pipeline code, do not refactor beyond fixing a confirmed defect.**

- `price_snapshotter.py` (the daily Scryfall price archiver)
- `run_price_snapshot.bat` (Task Scheduler wrapper, runs as SYSTEM)

Out of scope: the PPR spec, the revival extractor, anything in the sealed pipeline. If you find an issue outside these two files, **stop and flag** (Rule 1) — do not fix it here.

---

## §2 Spec claims to verify (EXISTS / BINDS / TESTED)

For each, confirm the code does what's claimed, on **all** paths (including the `default_cards` aggregation path and error paths), per the `oracle-code-auditor` contract.

| # | Claim | Why it matters |
|---|---|---|
| C1 | **Missing / `None` / unparseable prices are stored as SQL `NULL`, never the sealed pipeline's `0.5` fallback.** `_to_price()` returns `None` on `None` or bad string; `write_snapshot` passes it through as NULL. | This is the highest-risk correctness point. A `0.5` for "no data" would make a card that later gets real data at \$0.25 look like a **price drop** — silently corrupting the movement signal the whole PPR track depends on. |
| C2 | **Idempotent writes.** PK `(snapshot_date, oracle_id)` + `INSERT OR REPLACE` → re-running the same day refreshes, never duplicates. | The task can fire more than once/day (manual + scheduled). Duplicate rows would double-count. |
| C3 | **Cards without `oracle_id` are skipped** (tokens, art-series, special objects). | Prevents junk / null-key rows. |
| C4 | **`default_cards` mode aggregates to the cheapest non-foil `usd` per `oracle_id`;** a `None` usd never displaces a real number. | The "cheapest to acquire" price is the revival-relevant one. Wrong aggregation = wrong price series. |
| C5 | **Every Scryfall call sends the project UA header** (`the-oracle-mtg/...`); download is streamed/chunked; timeouts + one retry on the bulk fetch. | Scryfall returns HTTP 400 to default UAs; a 180 MB unbounded read is a memory/robustness risk. |
| C6 | **Schema + index correct; provenance (`scryfall_updated_at`) recorded;** the DB is the durable store and is `.gitignored`. | Time-series queries must be fast as the archive grows; provenance lets you trace a bad snapshot to a Scryfall bulk. |
| C7 | **Wrapper uses absolute paths** (python exe + `--db` + log) so it is correct under the SYSTEM account's minimal PATH, and appends output to a log. | A relative DB path under the scheduler would write the archive to the wrong directory. |

---

## §3 Acceptance gate (pre-committed)

- **`oracle-validator` + `oracle-code-auditor` PASS** on the two files (this is also a live exercise of the newly-installed code-auditor, P-5).
- **A committed test file `tests/test_price_snapshotter.py`** (closes the P-4 test-with-every-change gap) with a **red test per correctness claim**, especially:
  - **C1 teeth:** a test that FAILS if a `0.5` (or any non-NULL) is stored for a `None`/bad price — so the fallback can never silently creep back in.
  - C2: write same date twice → row count unchanged.
  - C3: object with no `oracle_id` → absent from output.
  - C4: two printings of one `oracle_id` → cheapest usd wins; None never beats a number.
- **No-network fixture:** the tests parse/aggregate/write against a small synthetic bulk JSON (no live Scryfall), so the gate runs offline and deterministically.
- **`py_compile` clean.**

---

## §4 Cowork's prior test evidence — for REPRODUCTION, not trust

Cowork ran ad-hoc synthetic checks that passed: NULL-not-0.5 (C1), token skip (C3), `default_cards` min-agg (C4), and idempotency (C2). **Do not rely on these** — they are the author's own tests, which is exactly the independence gap this audit closes. Build your own committed tests (§3); if yours disagree with Cowork's result, yours are canonical and you should **stop and flag** the discrepancy.

---

## §5 Data-safety + flag-and-stop

- **The live archive `price_history.sqlite` is precious and non-regenerable.** The audit and its tests must use a **temp DB** — never drop, rewrite, or run tests against the real archive.
- If you find a defect: **stop and report to Cowork** (Rule 1). Do not silently fix and expand. In the report, state explicitly **whether any already-collected snapshot rows are affected** (e.g., if C1 were wrong, existing rows may carry bad values and need a re-pull) — archive integrity is the priority.
- Handoff: report the commit SHA + `git log --oneline` line(s) per the Code git-discipline rules.

---

*Cross-refs: `ppr_edge_validation_spec_2026-07-16.md` (why the archive matters), `ai_tool_governance.md` (the rule this audit remediates), `sealed_done_for_now_decision_2026-07-16.md` (the pivot this track serves).*
