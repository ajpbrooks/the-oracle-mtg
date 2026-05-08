# Cowork Session Handoff — 2026-05-08

Paste the contents of this file as the opening message in the next Cowork session. It captures the full state we ended with after the OneDrive→Google Drive→local migration and the data-integrity findings.

---

Resuming The Oracle project after Cowork session reset post-migration.
**New project location: `C:\dev\the-oracle-mtg`** (or wherever the migration landed — confirm).
Google Drive and OneDrive folders are deprecated and deleted. Only mount the local folder.

Please load the oracle-project skill for full context. The skill is partly OUT OF DATE — see corrections below.

---

## Where we left off (2026-05-08 session)

### Major workflow recovery completed
- Discovered Claude Code had been working in deprecated OneDrive folder all session — all Stage 3 work was untracked and invisible from Cowork's Google Drive mount.
- Recovered the work: pushed implementation branch `claude/quirky-tesla-65f354` (commit `6815731`) to GitHub, pushed brief correction commit `1b03bcb` to master.
- Migrated entire project off Google Drive to a local folder. GitHub is the cross-machine source of truth; the local folder has the LLM caches and `.env`. Google Drive and OneDrive folders deleted.

### Stage 3 implementation status
- `stage3_lp.py` (~27KB): Phases 3A–3F implemented. Hard constraints, curve linearization, splash tax, lean modifier, archetype premium, full §5 rationale schema all present.
- `stage3_validate.py`: validation harness built, has `--smoke-only` and `--pool` flags, structural checks always run, Hamming gate runs when correct_deck filled.
- `stage3_anchor_pools.json`: 5-pool scaffold, all `correct_deck` arrays empty.
- **Branch is `claude/quirky-tesla-65f354`, not yet merged to master.** Code review found gaps documented below — do not merge until rebuild is done.

### Code review findings (gaps from brief)
1. **`role_coverage_bonus` missing from LP objective.** Brief §3 specified tiered role weights with diminishing returns; code has none. Decision deferred to v1.1 — let validation surface whether it matters.
2. **`archetype_premium` floor at 1.0 not 0.8** — anti-synergy detection deferred to v2 (documented in code).
3. **Greedy fallback doesn't respect splash cap** — minor edge case.
4. **Phase gates 3B–3E couldn't have run** — those gates require `correct_deck` data which doesn't exist yet. Phases are coded but calibration validation is still ahead.

### CRITICAL DATA INTEGRITY FINDING — anchor pools
- Verified `test pools/SOS Sealed Decklists.xlsx` against `stage2_anchor_pools.json` via Jaccard similarity.
- **Only 2 of 5 JSON pools match real play history.** The Excel has 6 real (pool, deck) pairs.
- JSON Pool_1, Pool_3, Pool_4: NOT real plays. Pool_1 is synthetic UR Prismari Opus. Pool_3 (41 cards) and Pool_4 (42 cards) are half-sized — possibly decks mistakenly treated as pools.
- JSON Pool_2 = Excel Sheet2 (BW Silverquill + R splash) — real play, matches.
- JSON Pool_5 = Excel Sheet1 (BW off-archetype Silverquill) — **mislabeled.** JSON says UR Prismari Opus; the actual pool is BW Silverquill. The 0.13 synergy density that prompted Claude Code's "Stage 1 LLM gap" investigation was caused by the mislabel, not by Stage 1.
- The 6th anchor (Excel Sheet 6, RW Lorehold Flashback 2-2) was never imported into the JSON.

### Skill corrections needed
- Skill says Stage 2 has 6 anchor pools; JSON has 5; Excel has 6. JSON is partially synthetic and mislabeled.
- Skill says "Pool 5 is a documented selector miss... zero Opus cards in pool" — this framing is **bogus**. It was based on the mislabeled JSON Pool_5. The actual Pool 5 data is a BW pool, not a UR pool with no Opus cards. Remove this honest exception from the skill.
- Skill says Stage 2 calibrated "4/5 PASS on real-play pools" — this metric needs re-measuring against the corrected anchor set. 3 of the 5 evaluated pools weren't real plays.

### Next major work — anchor data rebuild
1. Extract all 6 Excel sheets' pools and decks.
2. Normalize card names (Excel uses front-face only; Scryfall uses "Front // Back" format for DFCs).
3. Match against Scryfall data to populate full card dicts.
4. Derive each pool's actual `expected_main_colors` and `expected_archetype` from the deck's mana base + archetype payoff cards.
5. Regenerate `stage2_anchor_pools.json` with all 6 pools.
6. Regenerate `stage3_anchor_pools.json` with `config_under_test` from actual play and `correct_deck` populated from each Excel sheet's column 4.
7. Result: 6 type-(a) anchors with ground truth.

### After rebuild, in order
- Re-run Stage 2 evaluation against corrected 6-pool anchor set; report actual pass rate.
- Run Stage 3 `python stage3_validate.py` against corrected anchors; triage results per brief §7.
- Update skill to reflect corrected anchor count (6 not 5) and corrected pass rates.
- Decide on `role_coverage_bonus` based on validation evidence.

### Pending tasks (TodoList from prior session)
- #5 [pending] Run stage3_validate.py and capture results — blocked on rebuild
- #6 [pending] Triage validation results — blocked on #5
- #7 [deferred] Draft Mode A orchestrator brief
- #8 [deferred] Design two-tier format-overlay architecture for Stage 1
- #13 [pending] Decide: implement role_coverage_bonus or defer
- #14 [pending] Migrate project off Google Drive — should be COMPLETED by the time you read this
- #15 [pending] Rebuild anchor data from Excel — primary next work
- #16 [pending] Re-run Stage 2 evaluation against corrected anchors

### Workflow discipline reminders (carry over)
- Briefs before code. Investigation briefs before fix briefs.
- Anthony is the calibration authority. No coefficient tuning without numeric anchor targets.
- Cold hard truth over optimism. Surface problems early.
- Claude Code's reports this session were inaccurate three times (Phase gates "passing" when they couldn't run, Pool 5 LLM gap retracted, files reported as committed that lived only in OneDrive). Treat its reports as claims requiring verification, not ground truth.
- Don't host project in cloud-sync folders. We hit `.git` corruption on Cowork's Google Drive mount during this session; that's the cause of the migration.
