# F3 — Broad color-pair removal-depth signal (instrumentation): Claude Code Kickoff

**Cowork → Code handoff (2026-06-19).** Build the broad, type-unrestricted color-pair removal-depth signal specified in `phase_10c_color_pair_ceilings_investigation_brief.md` (§3 findings **F2 + F3**, and **F5** anchors). This is **instrumentation only** — it quantifies the bug the ceilings work targets; it does NOT change any ceiling formula. **Model:** Sonnet 4.6. No API key needed (rules-based; runs in the no-key regime).

**Authoritative spec:** the ceilings brief, committed. Read F1–F5 first; F2 and F3 are the contract. Do NOT crawl the rest of the repo.

**Goal in one line:** compute, per color pair, a removal-depth number from a set's cards using a **broad, type-unrestricted** removal definition (so UB/Marvel reads ~12–13, not 3), as a standalone signal a future §4 ceiling fix can consume.

---

**Scope discipline — instrumentation ONLY.** Forbidden in this pass: changing the type→ceiling table in `profiler/prompts/profiler_prompt_v4.md`; touching the `min()`/`final_removal` composition (F1); tuning any ceiling numbers; implementing design-space options (c)/(d). §4 is **gated on lived Marvel anchors** — this builds the *measurement*, not the *fix*. If building the signal seems to require touching the ceiling formula, STOP and flag.

**Step 0 — Worktree (git discipline, `ai_tool_governance.md` → Claude Code → Git discipline).** `git -C C:\dev\the-oracle-mtg worktree add ..\the-oracle-mtg-f3 f3-removal-depth` (created FROM main). Commit on branch `f3-removal-depth`; report the commit SHA + `git log --oneline` line. Branch from current master.

**Step 1 — Build the broad removal detector (the F2 lesson is the whole point).**
- Do **NOT** reuse Stage 1 `_detect_removal` / `is_removal` — it is **instant/sorcery-gated** (`stage1_card_loader.py`) and reads UB Black as 3, missing the 8/13 permanent-borne sources. That trap is exactly what F3 exists to avoid.
- **Hard removal, type-UNRESTRICTED:** detect removal patterns (destroy / exile / "deals N damage to target" / fight-bite / -X/-X / etc.) on **any** card type — creatures (ETB/activated), enchantments, artifacts, and instants/sorceries alike. Adapt the existing removal pattern set but drop the type gate. Keep it conservative; document each pattern.
- **Pseudo removal:** reuse the existing `card_quality_scorer.pseudo_removal_rate` (per F3 — the pseudo half already exists). Do not reinvent it.

**Step 2 — Compute per-pair depth (F3 operationalization, exactly).** For a color pair {X,Y}: over set cards with `color_identity ⊆ {X,Y}` (include colorless) that **pass the base_quality screen**, sum **1.0 per hard-removal source + 0.5 per pseudo-removal source**. Recompute from card data via the loader — the screened profiler JSON has `base_quality_score` but **no per-card removal flag**, so depth cannot be read off it. Emit depth for all 10 pairs of a set. Standalone module + CLI (mirror `mechanic_coverage_check.py`'s shape: `python removal_depth.py --set msh`).

**Step 3 — Verify the signal (this is instrumentation, so correctness = reproducing known anchors).**
- **Primary proof (F2):** UB on Marvel (`msh`) must read **~12–13** under the broad definition (vs. Stage-1-narrow 3). If it doesn't, the pattern set is wrong → STOP and report (don't paper over it).
- **Sanity (F5):** print the per-pair depth next to F5's emitted `removal_density` for SOS (6 pools) + TMNT + Marvel. These are **different metrics** (depth ≠ the profiler's emitted density) so they won't match exactly — you're checking plausible ordering/magnitude and, for UB, the deliberate gap (emitted ceiling 2.0 vs. actual depth ~12–13). Report the table; do not tune to fit.

**Step 4 — Report back; do NOT merge.** Provide: the broad pattern set (documented), the per-pair depth tables for msh/sos/tmt, the UB≈12–13 proof, and confirmation nothing in the ceiling/prompt path was touched. Run the **oracle-validator** subagent on the committed signal. Cowork independently verifies the UB proof + a couple of pairs before any merge.

**Stop-and-report triggers:** UB/Marvel broad depth ≠ ~12–13 (pattern set wrong — report the miss, don't tune); building the signal pulls in the ceiling formula or the profiler prompt (scope creep — stop); base_quality-screen access needs a refactor beyond a read (flag). Anything past Steps 1–3 → flag, don't fold in.

**Logistics.** Worktree `the-oracle-mtg-f3` (from main), branch `f3-removal-depth`. Own commit(s); report SHA + `git log` line. Cowork blesses → `--no-ff` merge. The §4 ceiling fix remains a separate, lived-anchor-gated phase — this signal is its prerequisite, not its start.
