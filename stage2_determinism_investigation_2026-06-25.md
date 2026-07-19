# Stage 2 Pick Determinism — §1 Investigation (Claude Code, 2026-06-25)

**Brief:** `stage2_pick_determinism_fix_code_kickoff.md`. **Symptom doc:** `stage2_silverquill_overfire_diagnosis_2026-06-25.md` (CORRECTION section). **Branch:** `stage2-determinism` (worktree `the-oracle-mtg-stage2-determinism`, off master `06cbdc7`). **Model:** Opus 4.8. **Regime:** rules-fallback, `ANTHROPIC_API_KEY` unset.

> **Headline:** The brief's root-cause hypothesis — *order-sensitive `set`/`dict` iteration tipping a near-tie across Python versions* — is **REFUTED**. The Pool_5 flip is **not** iteration order and **not** the Python version. It is a **`base_quality` (scoring-input) divergence driven by the per-machine, gitignored `llm_cache_stage1.sqlite`.** This is a **flag-and-stop**: the prescribed §2 fix (pin iteration order) would change nothing, and the §3 re-baseline to 4/6 bakes in a result a fresh clone cannot reproduce. The real fix is to pin the canonical scoring **regime**, which is an Anthony/Cowork decision, not a Stage-2 ordering change.

---

## TL;DR evidence table

| Experiment | Result | Conclusion |
|---|---|---|
| `PYTHONHASHSEED` ∈ {0,1,2,3,5,7,11,13,42,99,1000,31337}, py3.14.4 | **Identical** picks + identical score digest `3615ffc81e24759f` | Hash / `set` / `dict` iteration order does **not** affect the pick. |
| Python **3.10.20 vs 3.14.4**, cold | Picks **identical** (Pool_5 → Prismari both); `base_quality` **bit-identical** (0 diffs); tags identical; Pool_5/Pool_3 **0 field diffs** | Python version does **not** flip Pool_5. |
| **Cold vs Warm cache**, same py3.14.4, same code | Cold → Pool_5 **Prismari 9.50** (5/6). Warm → Pool_5 **Lorehold 8.86** (4/6) = Anthony's deployment | **The cache is the driver.** |
| Warm regime, seeds {0,1,2,7} | Identical digest `cea256c38f31e9b0` | Warm is also fully hash-stable; only the *regime* moves the pick. |

---

## §1.1 — `PYTHONHASHSEED` reproduction (the brief's prescribed diagnostic): NEGATIVE

Ran the 6-pool Stage 2 snapshot (`select_archetypes` on each anchor pool) under twelve hash seeds on the deployment interpreter (Python **3.14.4**). Harness: `stage2_determinism_outputs/sweep_picks.py` (prints each pool's #1 pick **and** a SHA-256 digest of *every* config's `viability/raw/avg_top23/archetype_premium` across all 6 pools — so any score change anywhere is caught, not just a #1 flip).

```
seed=0     digest=3615ffc81e24759f  Pool_5:RU+W:SOS Prismari Opus:9.5  ...
seed=1     digest=3615ffc81e24759f  Pool_5:RU+W:SOS Prismari Opus:9.5  ...
seed=2..31337  (all 12)  digest=3615ffc81e24759f  Pool_5:RU+W:SOS Prismari Opus:9.5
```

`PYTHONHASHSEED=0` vs `=1` full-probe JSON outputs (`probe_seed0.json`, `probe_seed1.json`) are **byte-identical** excluding the seed header line.

**Conclusion:** the scores are completely hash-order-independent. This is consistent with a static read of the code: `tag_archetypes` returns `set`s of card names that are only ever used for **membership testing** (`c.name in archetype_card_names`), never iterated to drive a float sum; every premium/quality summation iterates a **list** (`top23`, `eligible`, `archetype_in_top23`) whose order is fixed by the input-JSON order through a **stable** sort. **The brief's leading hypothesis does not hold on this interpreter.**

## §1.2 — Cross-version (Python 3.10.20 via uv vs 3.14.4): picks IDENTICAL

3.10 was stood up isolated via `uv run --no-project --python 3.10` (Stage 2's transitive imports are stdlib + project `.py` only; no third-party install needed). Cold regime both sides.

- **Picks identical** — Pool_5 → **Prismari** on *both* 3.10.20 and 3.14.4. (My 3.14.4 result matches Cowork's *3.10 sandbox* result, the opposite of what the CORRECTION's "3.14 → Lorehold" attribution predicts.)
- **`base_quality` bit-identical across versions** (`bq_cold_py310.json` vs `bq_cold_py314.json`, 0 diffs over all 6 pools) — Stage 1 scoring is version-deterministic.
- **Tag-set membership identical** across versions (0 diffs).
- **Pool_5 and Pool_3 fully identical** across versions (0 field diffs in any config).
- **Only residual cross-version artifact:** a **≤0.01** difference in the *rounded* `archetype_premium`/`arch_premium_raw` for **9 non-pick-deciding configs** in Pools 1/2/4/6 (e.g. Pool_6 `UW+B Witherbloom` 1.69 vs 1.70). Inputs (`base_quality`), tag membership, and `top23` are all identical, so this is a last-ULP `round(premium, 2)` boundary artifact consistent with different interpreter **builds** (uv/Astral MSVC vs pythoncore). It is **hash-independent, never changes a #1 pick**, and removing it would require changing the score rounding/representation — explicitly out of scope ("scores byte-identical").

**Conclusion:** the Python version does not flip Pool_5. The "3.10 vs 3.14" framing in the symptom doc is a coincidental correlate of the real variable below.

## §1.3 — DECISIVE: the driver is the gitignored `llm_cache_stage1.sqlite`

The main checkout `C:\dev\the-oracle-mtg` (Anthony's deployment working tree) contains a warm **`llm_cache_stage1.sqlite`** (323 KB, dated **2026-05-08**). It is **gitignored and untracked** (`.gitignore` line 24–25: "SQLite caches (binary, regenerable)"). A fresh clone / a fresh worktree has none.

`stage1_llm_override.get_or_compute_llm_score` calls **`get_cached_score` first** and returns the cached value *before* any API call. So with `ANTHROPIC_API_KEY` unset:
- **Cold** (no cache): every low-confidence card falls back to its **rules** `base_quality`.
- **Warm** (cache present): every cached low-confidence card uses its stored **Haiku** `base_quality` — no key required.

Same code, same Python 3.14.4, only the cache differs:

```
WARM (cwd = main checkout)   Pool_5:RW+B:SOS Lorehold Flashback:8.86   (4/6)   = Anthony's deployment
COLD (cwd = fresh worktree)  Pool_5:RU+W:SOS Prismari Opus:9.5         (5/6)
```

The cache changes `base_quality` for **48 cards across the 6 pools (10 in Pool_5)**, with large deltas — e.g. for Pool_5:

| Card | cold (rules) | warm (cached Haiku) | Δ |
|---|---|---|---|
| Silverquill Charm | 10.00 | 7.40 | −2.60 |
| Elemental Mascot | 9.13 | 6.40 | −2.73 |
| Expressive Firedancer | 8.16 | 6.80 | −1.36 |
| Molten Note | 4.66 | 6.20 | +1.54 |
| Exhibition Tidecaller | 3.50 | 5.20 | +1.70 |
| Professor Dellian Fel | 9.31 | 8.60 | −0.71 |
| Thunderdrum Soloist | 7.47 | 7.10 | −0.37 |
| … (10 total) | | | |

Net effect pulls the **Prismari (RU)** config down harder than **Lorehold (RW)**, flipping the order:

| Pool_5 | COLD (rules-only) | WARM (cache) |
|---|---|---|
| RU+W Prismari | **9.50 (#1)** | 8.78 (#2) |
| RW+B Lorehold | 9.14 (#2) | **8.86 (#1)** |
| margin | Prismari **+0.36** | Lorehold **+0.08** |

**Pool_5 is a genuine near-tie only in the warm regime (0.08).** Cold it is a clean 0.36 Prismari win. The whole Prismari↔Lorehold flip is the −0.72 swing the cache puts on Prismari's score.

(Pool_3 is Lorehold-over-Witherbloom in **both** regimes — 8.63 vs 8.27 cold, 8.56 vs 8.34 warm — so its "miss" is regime-independent, matching the prior "healthy Lorehold out-scores Witherbloom" finding.)

---

## §1.4 — Why this is a flag-and-stop (per brief §4 + governance Rule 2)

The brief's premise — "Pool_5 is a genuine near-tie [in all environments], so a hair of nondeterminism (`set`/`dict` iteration) tips it across Python versions" — is refuted on every clause:

1. **Not iteration order.** 12 hash seeds → identical scores (both regimes).
2. **Not Python version.** 3.10 and 3.14 give identical picks and bit-identical `base_quality`.
3. **Not a universal near-tie.** Cold it is Prismari +0.36; the near-tie exists only in the warm regime.
4. **The driver is a scoring INPUT** (`base_quality`), diverging because of a **per-machine, gitignored cache**.

Therefore the prescribed remedy does not apply:
- **§2 (pin iteration order):** would change **nothing** — picks are already 100% deterministic given a fixed regime. Implementing it would be inert and would *imply* the cross-machine divergence is solved when it is not.
- **§3 (re-baseline snapshot to 4/6):** **regime-dependent.** 4/6 is the **warm-cache** result (Anthony's machine, his May-8 cache); 5/6 is the **cold** result (fresh clone, CI, the *current committed* `EXPECTED_PICK_SNAPSHOT`). Hard-coding 4/6 bakes in a number that a fresh checkout cannot reproduce — the opposite of reproducibility.
- The **"scores byte-identical"** constraint cannot bridge the regimes: they genuinely have different `base_quality`.

## §1.5 — Recommended direction (for Cowork/Anthony — NOT implemented here)

The real fix is to **pin the canonical scoring regime** for the snapshot/gate, then (optionally) add the harmless ordering hardening as defensive hygiene. Options, in rough order of cleanliness:

1. **Run the gate cache-aside (rules-only).** Make `tests/test_orchestrator.py` (and the determinism gate) ignore/disable `llm_cache_stage1.sqlite` (e.g. point `CACHE_DB` at a temp path, or skip cache reads when no key). Fully reproducible from the repo; yields **5/6** (Pool_5 Prismari). The *current committed baseline already matches this.*
2. **Freeze a canonical `base_quality` fixture.** Commit the per-pool scored values (or the relevant cache rows) so the snapshot never depends on a per-machine gitignored artifact. Most robust; makes "the answer" a committed fact.
3. **Declare warm-cache canonical and commit the cache.** Re-baseline to 4/6 *and* track `llm_cache_stage1.sqlite`. Not recommended — binary, 200 MB+ sibling cache, "regenerable", and an anti-pattern, but it is the only path under which "4/6" is reproducible.

Whichever regime is chosen, the ordering hardening from §2 (sort tag sets before any iteration that could matter; total stable tie-break `(viability, color_key, archetype)` on the final sort; explicit stable key on the top-N cutoff) is still worth landing as **defensive** hygiene against a *future* near-tie — it keeps every score byte-identical and is safe — but it is **not** the fix for the observed flip and should not be sold as such. **Awaiting direction before implementing §2/§3.**

---

## Reproduce

```bash
# from the worktree root (cold / fresh-clone regime):
cd C:/dev/the-oracle-mtg-stage2-determinism
for s in 0 1 2 7; do PYTHONHASHSEED=$s python stage2_determinism_outputs/sweep_picks.py; done   # identical
PYTHONHASHSEED=0 uv run --no-project --python 3.10 python stage2_determinism_outputs/sweep_picks.py  # 3.10, still Prismari

# warm regime = run with cwd at the main checkout that holds llm_cache_stage1.sqlite:
cd C:/dev/the-oracle-mtg
PYTHONHASHSEED=0 python C:/dev/the-oracle-mtg-stage2-determinism/stage2_determinism_outputs/sweep_picks.py  # Pool_5 -> Lorehold (4/6)
```

**Artifacts** (committed under `stage2_determinism_outputs/`): `probe_determinism.py`, `sweep_picks.py`, `base_quality_probe.py`; `probe_seed0.json`, `probe_seed1.json` (3.14 cold, identical), `probe_py310_seed0.json` (3.10 cold), `probe_warm_py314_seed0.json` (3.14 warm); `bq_cold_py314.json`, `bq_cold_py310.json`, `bq_warm_py314.json`; `summary_seed0.txt`, `summary_seed1.txt`.
