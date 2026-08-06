# Scope Note — Scryfall Bulk-Data Schema Migration Fix

**Date:** 2026-08-06 · **Drafted by:** Cowork (Chat-role scoping → PM filing). **Ratifies:** Code's flag-and-stop investigation (relayed 2026-08-06). **Implements:** Claude Code, on a branch, through the gate. **Anthony:** Rule-4 calls flagged inline.
**Governance:** this is a defect/ops fix to the ingest core + the precious price archive → in Code's implementation lane (ops/harness scope, governance amendment / anti-pattern #7), gated by P-4 test + oracle-validator + temp-DB discipline. Cowork scopes the contract; Code implements. Cowork never runs git or the snapshotter.

---

## 1. Diagnosis (affirmed — Code is right)

Scryfall migrated the bulk-data index schema. Both our bulk consumers key on fields that no longer exist:

| Old (code expects) | New (API returns) |
|---|---|
| `download_uri` → plain `.json` array | `jsonl_download_uri` → **gzipped JSONL** (`.jsonl.gz`) |
| `size` | `compressed_size` |

**Two blockers, one root cause:**
1. **Bulk refresh dead** — `refresh_data.py --check` → `KeyError: 'download_uri'` at `data_manager.py:148`; download path (`:245`) fails the same way. Blocks HOB load → both run-sheet tracks.
2. **Price snapshotter silently dead since 2026-07-28** — `price_snapshotter.py:510` uses the same key; when Scryfall dropped it (~Jul 28) the daily job began failing silently. `price_history.sqlite` maxes at `snapshot_date = 2026-07-28` (498,168 rows); backups Jul 30→Aug 5 are byte-identical (34,972,144 B) — the backup task faithfully re-archiving a frozen DB.

This is a **format migration, not a key rename** — even pointed at the new URL, downstream ingest expects an uncompressed JSON array, not gzipped JSONL.

---

## 2. Contract decision (ratified — Code's recommendation stands)

**Preserve the on-disk array contract.** Fix at the fetch layer only: resolve `jsonl_download_uri`, download the `.jsonl.gz`, decompress, and **materialize the same `oracle_cards.json` / `default-cards.json` JSON arrays** every downstream reader already consumes. Do **not** re-plumb readers to stream JSONL.

- **Rationale:** minimal blast radius — `stage1_card_loader`, `profiler`, `data_manager` consumers and every audit gate stay valid. Re-plumbing readers touches the whole pipeline for no benefit.
- **Implementation note (Cowork add):** `default-cards.json` is ~547 MB as an array — **stream the JSONL → array write** (open `[`, emit records comma-separated, close `]`); do not load all records + `json.dumps` in memory, or a 547 MB payload risks OOM.
- **Shared core:** the snapshotter and the refresh share ~80% of this work (resolve new key + gunzip + iterate records). Build one helper; both consume it. The snapshotter may iterate the decompressed stream directly for prices; the refresh materializes the array files.

**★ Anthony Rule-4:** confirm array-preservation over reader re-plumb (recommended). One-line ack is enough.

---

## 3. Consumers to touch (Code to grep for completeness)

- `data_manager.py` (index parse ~L148; download ~L245)
- `refresh_data.py` (calls the above; `--check` / `--download-only`)
- `price_snapshotter.py` (~L510)
- **Grep the repo for every `["download_uri"]`, `["size"]`, `.get("download_uri")`** and any bulk-index field access — audit-driven fix, not patch-the-named-lines (Phase 9 D10 pattern: enumerate the full universe, fix all sites).

---

## 4. Guardrails (governance — non-negotiable)

- **P-4 unit test in the same commit:** a fixture covering (a) new-schema index parse (`jsonl_download_uri` / `compressed_size` present, `download_uri` absent), and (b) gzip-JSONL decode → array materialization on a tiny synthetic `.jsonl.gz`. This is exactly the silent-failure class P-4 exists to catch.
- **Price DB is precious/non-regenerable → temp-DB only for correctness testing.** Verify the fixed snapshotter against a **temp SQLite** (per the 2026-07-16 snapshotter audit discipline): expected ~38k rows, prices sane, **`usd = 0.5` scored as a real price (not a sentinel)**, **NULL never coerced to 0/fallback**, idempotent re-run, `oracle_id` skip behavior intact.
- **oracle-validator sign-off** on the "working" claim before merge (`Makefile verify` + code-auditor if wired).
- **Branch + `--no-ff` merge.** Unlike the additive HOB onboarding work, this IS production ingest-core code → it gets a branch (created via `git worktree add` from `C:\dev\the-oracle-mtg` **or** a branch in the main checkout so master can see it; report SHA + `git log --oneline`). Note: keep the branch in the **main checkout**, not a fresh worktree, so the on-disk bulks/`.env` are present (the worktree-gitignore trap).

---

## 5. Time-critical carve-out — capture today's snapshot without waiting for full merge

The forward-series continuity (drop-day `t0` + settle series) is the genuinely unrecoverable asset. Capture it as soon as the core fix passes temp-DB verification — do **not** block it on the full validator+merge ceremony, because:

- A snapshot for a new `snapshot_date` is **insert-only** (PK = `(snapshot_date, oracle_id)`) — it does **not** mutate any historical row.
- It is **fully reversible**: a bad run is undone by `DELETE FROM price_history WHERE snapshot_date = '2026-08-06'` — no history touched.

**Sequence for the live capture:** (1) core fix passes temp-DB smoke → (2) take a **fresh manual backup** of `price_history.sqlite` (current `.gz` are stale-identical, so the automated copy is not a real safety net right now) → (3) one live snapshotter run → (4) verify the new day's rows (count ~38k, prices sane, NULLs preserved) before trusting it. Full validator sign-off + `--no-ff` merge can follow same-/next-day.

**★ Anthony Rule-4:** approve the additive/reversible live-capture-today run ahead of full merge (recommended, given the bounded+reversible blast radius).

---

## 6. Urgency reframe (cold truth — corrects the run-sheet A1 premise)

Code's "clean pre-Hobbit null is gone for good after today" **overstates it in one direction and understates the real loss in another:**

- **Overstates:** the *clean* (uncontaminated) null is **already partly spent** — HOB has been fully spoiled for weeks and prerelease is tomorrow, so today's prices already reflect speculation. A snapshot captured today is a `t0`-anchor near the drop, **not** an uncontaminated baseline. Do not sell it as "clean."
- **Still-valid null:** the **07-16 → 07-28 (~12-day) stretch** remains a usable, fully-pre-prerelease pre-drop window for the power-table null (run-sheet A1) — smaller than the claimed 21 days, but real. Use it; stop claiming 21.
- **The real unrecoverable loss** is not "today's price" — it's **forward-series continuity through the drop**. Every day the snapshotter stays dead past prerelease is drop-window data (`t0`/settle) that cannot be reconstructed (Scryfall bulk is current-snapshot-only; no backfill). That is why resume-now matters — framed correctly as series continuity, not "clean baseline."

**Net:** resume ASAP for series continuity; treat the power-table null as the 12-day 07-16→07-28 window; Hobbit remains the caveated **dry run** (Reality Fracture Oct 2 decisive), so the 9-day gap dents but does not sink it.

---

## 7. Follow-ups (log now, do NOT scope-creep the urgent fix)

- **Monitoring gap — silent death went 9 days unnoticed.** The snapshotter failed silently and the backup task cheerfully archived a frozen DB 7× without any alarm. Add a **liveness check** (alarm if no new `snapshot_date` in >1 day) and/or a **byte-identical-backup warning**. This is exactly the silent-failure class the Pipeline Integrity brief targets (D-6 spirit). File as a small follow-up brief after the fix lands.
- **Backups are not a safety net while the source is dead** — the "fresh backup" in §5 must be a deliberate manual copy, since the automation is currently duplicating stale bytes.

---

## 8. Recommended sequence

1. **Core fetch fix** (new key + gunzip + JSONL iterate; shared helper) + **P-4 test** — branch, main checkout.
2. **Temp-DB verify snapshotter** → **fresh manual backup** → **live capture today (2026-08-06)** → verify the day's rows. *(§5 carve-out.)*
3. **Refresh path** (materialize array files; stream-write default-cards) → **pull fresh bulk** → **HOB lands** (`--dry-run` confirms ~321).
4. **oracle-validator** sign-off → **`--no-ff` merge** to master.
5. **Run-sheet tracks unblock** (power-table re-run on the 12-day null; HOB profiler / revival-candidate generation).
6. **File the monitoring follow-up** (§7).

**Answer to Code's question:** scope-with-Cowork-first (this note) **and** draft the fix on a branch — they're not exclusive. This note is the scope; implement against it, test + validator gate it, and take the reversible today-capture as soon as the core passes temp-DB smoke.
