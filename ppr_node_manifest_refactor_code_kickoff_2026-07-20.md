# Code Kickoff — Synergy Node Manifest Refactor (decouple the B-random pool from sealed `.pkl`)

> **▶ Point Code at:** main checkout `C:\dev\the-oracle-mtg` — **continue on the existing branch `ppr-price-instrumentation`** (currently at `3bdc2a9`; do NOT branch off or start a worktree). Reads gitignored bulk data (`price_history.sqlite`, `default-cards.json`, the `synergy_graph_*.pkl`) that lives only in the main checkout.

**Status:** READY FOR CODE — Anthony-ratified 2026-07-20 (Rule-1 flag resolved: take the manifest). Cowork-drafted + owned. Scoped refactor of the §4 harness — **no §3 investigation phase** (the shape is known).
**Type:** Refactor on the PPR/price track. Behavior-preserving except for the intended decoupling.
**Recommended model:** Opus 4.8.

---

## §1 Why (the Rule-1 resolution)

`ppr_power_table_run.py` currently unpickles the 24 sealed `synergy_graph_*.pkl` files just to obtain the **set of node `oracle_id`s** used as the final B-random pool filter (§3.5: "+ present in a synergy graph → 15,793"). That drags `synergy_graph.NodeData` onto the path via a `sys.path` + `__main__` mutation. Three problems, all fixed by a committed node manifest:

1. **Sealed coupling in the price track's foundation** — the price track is supposed to be *independent* of the sealed substrate (PPR spec §2); a `sys.path` hack into sealed code undercuts that.
2. **Fragility** — pickled `NodeData` objects fail to load if `synergy_graph.py`'s `NodeData` class ever changes.
3. **Not reproducible from a clean clone** — the `.pkl` are **gitignored**, so a fresh checkout can't rebuild the pool at all.

A flat, committed manifest of node `oracle_id`s fixes all three: the runner reads a plain JSON file, imports nothing sealed, and the pool rebuilds anywhere.

---

## §2 Scope — STRICT

**A — New one-off generator: `export_synergy_node_manifest.py`.**
- Loads the 24 `synergy_graph_*.pkl` **once**, unions the node `oracle_id`s across all graphs, writes a **committed** `synergy_node_manifest.json`.
- This is the **only** file in the price track permitted to `import synergy_graph`. The acknowledged, isolated, run-once sealed read lives here and nowhere else.
- Deterministic: `oracle_id`s sorted; stable output. Include provenance in the JSON: source graph count, per-graph node counts (or at least the file list), total distinct node count, and a note that it derives from the gitignored `.pkl` at generation time.
- Does **not** modify `synergy_graph.py` or any sealed/pipeline file — read-only over the `.pkl`.

**B — Rewire the pool build to read the manifest.**
- `ppr_power_table_run.py` (and any pool-build path in `ppr_backtest.py`, if the graph-node filter lives there) reads `synergy_node_manifest.json` instead of unpickling. **Remove** the `synergy_graph` import and the `sys.path`/`__main__` mutation from the runner entirely.
- Missing/unreadable manifest → **fail loud** (clear error naming the generator to run), never a silent empty pool.

**C — Make the graph-node filter a toggle.**
- Add a parameter/CLI flag (e.g. `--graph-filter / --no-graph-filter`, default **on** = current behavior) so the B-random universe can be built *without* the graph restriction. Forward reason: the watchlist is now **human/Grok-curated, not graph-derived**, so when we score real watchlists the null must match the watchlist's actual universe. Default-on preserves today's numbers; the toggle just makes the alternative reachable.

**D — Touch no sealed-pipeline code** beyond the generator's read-only `.pkl` load. No changes to `synergy_graph.py`, snapshotter, extractor, or Stages 0–5. If the manifest cannot reproduce the exact current node set, **stop and flag** (Rule 1) — do not paper over a mismatch.

---

## §3 Definition of Done (tests ship in the same commit — pipeline-integrity DoD)

- **Membership parity test.** The pool built from the manifest yields the **identical node `oracle_id` set** as the current `.pkl`-derived path (prove equality on the committed graphs; the count is ~20,757 nodes, 15,793 after the full B-random funnel at `t0 = 2026-07-16`).
- **Decoupling test.** Assert the runner source contains **no `import synergy_graph`, no `sys.path` mutation, no `__main__` hack** (mirror the existing `test:1518` T18/T19 caller-level source-assert pattern).
- **Toggle test.** `--graph-filter` on → the current 15,793 pool; off → the pre-graph-filter pool (23,440 @ 07-19 / 23,453 @ 07-16 per §3.5).
- **Byte-identical regeneration.** Regenerate `ppr_power_table_archive.json` / `.txt` through the manifest path and confirm they are **byte-identical** to the committed versions — the refactor must not change a single number.
- **Reproducibility note.** `synergy_node_manifest.json` is **committed (force-add if needed), not gitignored**, so the pool rebuilds from a clean clone.
- **`oracle-validator` + `oracle-code-auditor` PASS.** Report commit SHA + `git log --oneline`. Cowork independently verifies the committed manifest + parity/decoupling tests before merge.

---

## §4 After this lands

This is the last item before the branch is merge-ready. On green + Cowork verification, `ppr-price-instrumentation` merges to master (`--no-ff`, Code/PowerShell — never Cowork), and Workstream 2 (Hobbit pre-registration, ~Aug 7) can begin against a clean, decoupled harness.

*Cross-refs: `ppr_price_instrumentation_code_kickoff_2026-07-19.md` (the harness this refactors), `ppr_backtest_s3_findings.md` §3.5 (the pool funnel + node counts), `ai_tool_governance.md` (Rule-1 flag → Anthony ratified → brief→Code).*
