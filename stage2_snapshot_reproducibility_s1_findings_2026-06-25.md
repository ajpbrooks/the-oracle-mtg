# Stage 2 Snapshot Reproducibility — §1 Findings (Claude Code, 2026-06-25)

**Brief:** `stage2_snapshot_reproducibility_brief_2026-06-25.md` (§1 only). **Branch:** `stage2-snapshot-fixture` (worktree off master `aabff70`). **Model:** Opus 4.8. **Scope:** investigation only — no fixture, no scoring change. Stop + hand back for Anthony's §5 regime decision before §2.

> **Headline:** The Pool_5 flip is driven **solely by `llm_cache_stage1.sqlite`** (the Stage-1 LLM-override cache). The 201 MB `llm_cache.sqlite` (synergy/`hybrid_classifier`) has **zero** effect on the Stage-2 pick. Anthony's "cache-aside but Lorehold" anomaly was **NOT** mid-run cache recreation (a recreated cache comes back **empty → Prismari**); it is explained by main's **`.env` API key** (length 108) making any run from the main checkout a **live-LLM** run, plus the populated stage1 cache being a different file than the obvious 201 MB one. **Canonical regime = warm/LLM-override (deployment) → 4/6** — recommended, and it motivates §2's frozen fixture (the warm scores depend on a per-machine cache/key, so freeze them to make the snapshot reproducible).

## §1.1 — Controlled cache toggle (PYTHONHASHSEED=0, API key blanked, clean per state)

Each state set up clean, run from the keyless worktree (no `.env`), recreated caches deleted between trials. Harness: `stage2_snapshot_outputs/run_states.sh` + `state_probe.py` (full log: `four_state_results.txt`).

| State | `llm_cache.sqlite` | `llm_cache_stage1.sqlite` | **Pool_5 #1** | #1-vs-#2 margin | snapshot | pick digest |
|---|---|---|---|---|---|---|
| **(a) both** | present | present (74 rows) | **Lorehold** 8.86 | **0.08** | **4/6** | `5d59a5f7…` |
| **(b) big only** | present | absent → recreated **0 rows** | **Prismari** 9.50 | 0.36 | 5/6 | `a0ac19be…` |
| **(c) stage1 only** | absent | present (74 rows) | **Lorehold** 8.86 | **0.08** | **4/6** | `5d59a5f7…` |
| **(d) neither** | absent | absent → recreated **0 rows** | **Prismari** 9.50 | 0.36 | 5/6 | `a0ac19be…` |

**Which cache drives the flip:** `llm_cache_stage1.sqlite`, unambiguously.
- **(a) ≡ (c)** (identical digest `5d59a5f7`) and **(b) ≡ (d)** (identical digest `a0ac19be`): adding/removing the **201 MB `llm_cache.sqlite` changes nothing** — it is not in the Stage-2 pick path (`select_archetypes → role_taxonomy.classify_card` is rules-based stdlib; the big cache belongs to `hybrid_classifier.py`, unused here).
- Stage-1 cache **populated (74 rows) → Pool_5 Lorehold (4/6)**; **absent/empty → Pool_5 Prismari (5/6)**. That single file is the entire mechanism.

## §1.2 — Anomaly reconciliation: recreation is REFUTED; the real cause is the live key

The brief's hypothesis was that Anthony's cache-aside-but-Lorehold run "recreated `llm_cache_stage1.sqlite` mid-run (the rename collision), so it wasn't cleanly cold." The rowcount evidence **refutes that specific mechanism**:

- In states (b) and (d) the cache **was** recreated mid-run (file present afterward) but **with 0 rows** — `get_cached_score` → `_init_cache_db()` creates an **empty** table; with the key blank, `call_llm_for_score` fails and nothing is stored.
- An **empty** recreated cache = all misses = rules fallback = **Pool_5 Prismari (5/6)**. So a run that merely recreated the cache mid-run would give **Prismari, not Lorehold**. Recreation cannot explain the anomaly.

The anomaly is instead explained by two facts about the **main checkout** (neither present in a fresh clone/worktree):
1. **`.env` holds a live `ANTHROPIC_API_KEY`** (confirmed: present, value length 108). `config._load_dotenv()` loads it at import, and an empty shell var does **not** override it. So **any Stage-1 run from main makes live Haiku calls** — even "cache-aside" — which **regenerate the same overrides** (temperature 0) → Lorehold. Main effectively *cannot* produce the cold result without also removing/blanking the key.
2. The populated cache is the **323 KB `llm_cache_stage1.sqlite`**, not the conspicuous **201 MB `llm_cache.sqlite`**; deleting "the cache" (the big one) leaves the stage1 overrides intact → still Lorehold.

**Cross-check that (d) was a true cold run:** state (d) digest `a0ac19be`, Pool_5 `RU+W Prismari 9.5` margin 0.36 — **matches Code's prior committed cold finding exactly**, and `[after] rows=0` proves no live call populated the cache (the no-`.env`-in-worktree guarantee held).

## §1.3 — Near-tie margins (#1 vs #2)

| Pool | warm/LLM (canonical) margin | cold/rules margin | reading |
|---|---|---|---|
| **Pool_5** | **0.08** (Lorehold 8.86 / Prismari 8.78) | 0.36 (Prismari / Lorehold) | **Genuine near-tie** — the *only* pool that flips between regimes. |
| **Pool_3** | 0.22 (Lorehold 8.56 / Witherbloom 8.34) | 0.36 (Lorehold / Witherbloom) | **Lorehold wins in BOTH regimes** — a moderate, *regime-stable* gap, not a coin-flip. Its deviation from the expected Witherbloom is robust (matches the Silverquill-fix finding: healthy Lorehold > Witherbloom; Pool_3 went 0-2 lived). |

- **Pool_5 is the genuine near-tie** (0.08 in the canonical warm regime) — fairly treated as a coin-flip, not a failure.
- **Pool_3 is not really a near-tie** (0.22–0.36); calling it a coin-flip would overstate. It is a settled-but-arguable Lorehold call → belongs to the queued near-tie/label review, not to this reproducibility fix.
- Adjacent fragility worth recording (not regime-flipping): **Pool_2 holds Silverquill in both regimes but is a 0.11 knife-edge in cold** (Silverquill 8.21 vs Prismari 8.10) and 0.32 warm; **Pool_4 holds Lorehold** at 0.17 warm / 0.20 cold.

## §1.4 — Canonical regime recommendation (for Anthony, §5)

**Recommend: warm / LLM-override = canonical (deployment-representative) → snapshot 4/6.**
- The Stage-1 LLM override exists precisely to repair the rules engine's blind spots on low-confidence cards (e.g. Opus/Prismari cards the rules engine misreads). Warm/LLM is the **calibrated, intended** pipeline; **rules-only is the explicitly-degraded fallback** (Stage-1 design docs). The product runs warm.
- Deployment (main: `.env` key + warm cache) produces 4/6 deterministically; the recorded "5/6" only appears in a stripped environment (fresh clone, no key, no cache).

**Caveats to carry into §2 (not decided here):**
- The warm result depends on a **per-machine, gitignored** artifact (the stage1 cache) **or** a live key — *neither reproducible from a fresh clone*. This is exactly what §2's **committed frozen score fixture** solves (capture the warm/LLM `base_quality` + the Stage-2-consumed fields once → snapshot becomes hermetic: 4/6 from a clean clone, no cache/API).
- **Coverage flag for the §2 capture:** the current stage1 cache holds **74 rows** (a partial May-8 snapshot of whatever was scored then). The fixture should capture **complete** canonical scores for all low-confidence cards across the 6 pools — ideally a fresh full LLM scoring pass with the key — so the frozen values don't silently depend on which cards happened to be cached. (Implementation detail for §2 / Anthony's call.)

## Reproduce

```bash
cd C:/dev/the-oracle-mtg-stage2-snapshot-fixture
bash stage2_snapshot_outputs/run_states.sh        # 4 states, copies caches from the main checkout, cleans up after
```

**Artifacts** (committed under `stage2_snapshot_outputs/`): `run_states.sh` (driver), `state_probe.py` (per-state 6-pool probe), `_rowcount.py` (cache rowcount helper), `four_state_results.txt` (full run log). No caches are committed (gitignored); the driver copies them from the main checkout at run time and removes them afterward.

---

**Status:** §1 complete and committed. **Not done (deliberately):** no fixture built, no scoring touched, no re-baseline, no merge. **Hand back for Anthony's §5 regime decision before §2.**
