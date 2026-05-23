# Synergy Finder + Bridge Cards Revival — Decision Log
**Branch:** synergy-bridge-revival
**Executed:** 2026-05-23

---

## D-Rev-1 — `*.pkl` files are gitignored; deploy script is the regeneration path

**Decision:** The 24 `synergy_graph_{slug}.pkl` runtime files are NOT git-tracked. They are gitignored via `.gitignore:37` (`*.pkl`). This is the default path — no change to `.gitignore` was made.

**Implication:** A fresh clone or new worktree will NOT have the runtime files. Running `python scripts/deploy_synergy_graphs.py` re-deploys them from `backups/` (which is also gitignored but is present locally on Anthony's machine).

**Action required for fresh setup:** Re-run `deploy_synergy_graphs.py` after cloning. The script documents this in its module docstring.

**Rationale:** The 24 files total ~31 MB of pickled NetworkX graphs — too large for git tracking, and they are regenerable from backups. Keeping them gitignored matches existing project discipline (backups/ also gitignored).

---

## D-Rev-2 — Deploy script retained in `scripts/` as a documented re-deploy hook

**Decision:** `scripts/deploy_synergy_graphs.py` is committed to the worktree branch (and merged to master). It is retained as:
1. A record of the deploy operation and source manifest.
2. A re-deploy hook if the runtime `.pkl` files are ever lost (new machine, fresh clone, etc.).

**Not archived.** The script is small enough that keeping it in `scripts/` is zero overhead and provides clear documentation of the `SLUG_OVERRIDES` mapping.

---

## D-Rev-3 — Schema probe PASS; no rebuild needed

**Decision:** §3d schema probe confirmed all 3 representative graphs (SOS Witherbloom Infusion, Aristocrats, TMNT Mutagen) load without exception using the current `synergy_graph.load_graph()`. D-Rev-3 (rebuild decision) does not apply.

---

## D-Rev-4 (new) — Generic engines not UI-accessible; out of scope

**Finding:** The oracle_app.py sidebar only exposes engines where `engine.set_tag` is in `available_set_tags()` = `['SOS', 'TMNT']`. The 15 generic engines (Aristocrats, Lifegain, Tokens, Spellslinger, etc.) have no set tag and are not selectable via the UI.

**Decision:** Out of scope for this brief. The graphs are deployed and loadable for all 24 engines. Future work to expose generic engines via the UI (e.g., adding a "Generic / Commander" set option to the sidebar) is a separate UX brief.

**B3 impact:** "Generic" engine slot substituted with SOS Lorehold Flashback. B3 spirit of diversity met (2 SOS + 1 TMNT covering different archetypes).

---

## D-Rev-5 (new) — Witherbloom rename: `sos_witherbloom_infusion` → `sos_witherbloom_lifegain`

**Finding:** The engine variable `SOS_WITHERBLOOM_INFUSION_ENGINE` in `role_taxonomy.py:6372` has `name="SOS Witherbloom Lifegain"`. The Gen4 backup was built under the old name, producing `synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl`. The current slug is `sos_witherbloom_lifegain`.

**Decision:** Handled via `SLUG_OVERRIDES` in `scripts/deploy_synergy_graphs.py`. No code changes to `role_taxonomy.py` or `synergy_graph.py`. The deployed runtime file is named `synergy_graph_sos_witherbloom_lifegain.pkl` (matching the current engine slug), loaded from the backup named with the old slug.

**Validation:** B2 smoke test PASS (nodes=1548, edges=2017). B3 functional test PASS (Restless Bloodseeker found, 9 bridge cards, Witherbloom-specific roles loaded).
