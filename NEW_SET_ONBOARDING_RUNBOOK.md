# Runbook: Onboard a New MTG Set into The Oracle

**Owner:** Anthony (operator) · Claude Code (runs git + commands) · oracle-validator (verifies) · Cowork (state/docs)
**Frequency:** As needed — once per new sealed-relevant set release
**Last updated:** 2026-06-14 · **Last run:** TMNT, 2026-06-05 (inside the Phase 10a §5 investigation — first *routine* run will be Marvel)

> **Next set — Marvel Super Heroes (verified data-ready 2026-06-14).** The draftable Limited pool spans **two Scryfall codes**: main set **`msh`** (256 nonland) **+** the **60-card Marvel Super Heroes Source Material** bonus sheet, which Scryfall files under the **`mar`** umbrella (filtered to `released_at == "2026-06-26"`; the 40 Spider-Man Source Material at `2025-09-26` are excluded — they're a different set's bonus sheet). The loader's `POOL_SPECS` registry **auto-expands `--set msh`** to the composite pool → **~314 unique nonland** (256 main + 58 bonus after oracle_id dedup), bonus cards tagged `source="bonus_sheet"`. **Run command unchanged:** `python -m profiler.run_profiler --set msh --model claude-opus-4-6 --force-refresh`. The full pool is **already on Scryfall** (confirmed in the 2026-06-14 bulk; official release 2026-06-26 / prerelease ~June 19, but the complete setlist is up now — no need to wait). UB → **post-cutoff** (a real novel-type test for the 10c classifier) and **larger than SOS/TMNT** (~314 vs ~200–250) → higher profiler cost/time; **Opus required** (`--model claude-opus-4-6`; Sonnet timed out at 220 cards, D9). **One run-time step:** repoint the §5.3 gate's `C10c-3` `output_glob` from `tmt_*172620Z.json` to `msh_*Z.json` **in the onboarding commit** — not before (it FAILs if no msh output exists yet). Pool rationale + dual-sheet detail: **D10c-7 / D10c-8**.

> **Why this exists.** Until now the per-set workflow lived across the profiler code, phase briefs, and decision logs — never one procedure. TMNT was onboarded with Code + Cowork hand-holding each step. This runbook makes the next onboarding (Marvel, ~2026-06-19) repeatable and auditable from step one. Run it end-to-end on Marvel as the low-stakes shake-out; fix any step that snags.

> **Scope honesty — where this workflow currently ENDS.** This produces a **validated, committed set-profile artifact** (archetype types + structural priors + screened card nominations). As of 2026-06-12 **nothing in Stage 2/3 consumes that profile automatically** — there is no live "load this profile and build a deck" path yet. That consumer is part of the unbuilt Mode A orchestrator workstream (see PROJECT_STATE parked items). So "onboarded" today means "the set is profiled, screened, edited, validated, and committed," not "the tool can build a deck for this set in a UI."

---

## Prerequisites
- [ ] `ANTHROPIC_API_KEY` available — **either** a shell / Windows user env var (`setx ANTHROPIC_API_KEY "..."`, then a new shell — most robust, cwd/worktree-independent) **or** a gitignored `.env` at the repo root. (**D10c-5 landed `6fdce1e`:** `run_profiler` now resolves via `config.get_api_key()`, which loads `.env`, so `.env` works again. The env var is still preferred — it dodges the worktree-doesn't-share-`.env` gotcha.)
- [ ] `oracle_cards.json` (~176 MB) **and** `default-cards.json` (~547 MB) present at the repo root (Scryfall bulks, gitignored). Step 1 fetches **both** — the multi-code pool loader (e.g. Marvel) reads `default-cards.json`.
- [ ] Python deps: `pip install anthropic jsonschema` (`--break-system-packages` if needed).
- [ ] The set's **Scryfall set code** in **lowercase** (e.g. `sos`, `tmt`, `msh`). Confirm it on Scryfall before running. Single-code sets load directly from the bulk; **composite pools** (e.g. Marvel = `msh` + `mar`-slice) are registered in the loader's `POOL_SPECS` and auto-expand from the primary code.
- [ ] Working on a fresh worktree/branch if the run pairs with a prompt change; a plain run can be done on master.
- [ ] **Cowork never runs git or the profiler** — Code (or PowerShell) executes; Cowork edits docs and provides exact commands.

---

## Procedure

### Step 1 — Refresh Scryfall data so the new set is present
A newly released set won't be in an older `oracle_cards.json`. Check, then download.
```
python refresh_data.py --check          # exit 0 = up to date, exit 2 = newer data available
python refresh_data.py --download-only   # fetch fresh oracle_cards.json + default-cards.json (skip sweep/graphs)
```
**Expected result:** **both** bulks (`oracle_cards.json` + `default-cards.json`) updated with the new set's cards. (The refresh sends a Scryfall User-Agent — the no-UA → HTTP 400 blocker was fixed alongside the `default_cards` fetch.)
**Verify completeness before profiling:** run the dry-run and check the logged count — `python -m profiler.run_profiler --set <code> --model claude-opus-4-6 --dry-run`. Single-code sets log `Set 'X': N cards loaded`; composite pools log `Pool 'msh': N unique nonland (… main + … tagged)`. For **Marvel expect ~314** (256 main + 58 bonus). If well short, the set is still spoiling or the bulk lagged a day — wait/retry; a partial pool yields a wrong profile.
**If it fails:** Scryfall regenerates the bulk files daily — if the set just released, they may lag a day. Retry the next day. Do NOT hand-edit the bulk files.

### Step 1b — Determine the set's archetype axis (from the official set overview)
Before profiling, read the official WotC set overview and classify the set's **archetype axis** — this sets what the profiler should identify. (Convention: `archetype_unit_convention_brief_2026-06-17.md`, Grok-reviewed 2026-06-17.)

`archetype_axis ∈ { 2-color-guild | 3-color | 4-color-domain | artifact-colorless | other }`

- **`2-color-guild` (default — the only path currently supported):** proceed as-is. The profiler emits **all 10 two-color pairs** (full sealed coverage — the optimizer must be able to build any pair the pool forces, not just designed ones). From the overview, note which pairs are the set's **designed** archetypes; the rest are **coverage**. The `designed` tag is a **soft prior only** — it routes engine-authoring effort (Fork A) and calibrates synergy/removal-density expectations; it is **never** a filter, and coverage pairs are always legal if the pool supports them.
- **`3-color` / `4-color-domain` / `artifact-colorless` / `other` — STOP.** The pipeline currently **hardcodes the 2-color atom** (profiler prompt "2-color guild" + `color_pair` schema + per-pair ceilings). A non-2-color set needs the axis-parameter + unit-agnostic work first (Grok-endorsed, **not yet built**). Do not force-fit a wedge/shard set into 10 pairs — it would miss the real archetypes. Escalate to a design/Code phase per the convention brief.

### Step 2 — Run the profiler on the set
```
python -m profiler.run_profiler --set <code> --model claude-opus-4-6 --force-refresh
```
- Use the **lowercase** set code (e.g. `--set mom`). For a **composite pool** (Marvel), `--set msh` auto-expands to the registered ~314-card pool — no extra flag.
- `--model claude-opus-4-6` — Opus is the validated baseline. **Do NOT use Sonnet for full-set profiling** (it timed out on 220 cards, D9). (This is the per-use profiler API call — Opus is *necessary* here per the model convention, not the Code-task default.)
- `--force-refresh` is **mandatory whenever the prompt was edited in place** (D10c-4 cache trap: the cache keys on `prompt_version` string, not prompt text — an in-place v4 edit returns stale cached output without it). When in doubt, include it.
- Optional dry run first: add `--dry-run` to validate inputs/prompt assembly without an API call.

**Expected result:** a `tmt_…`-style output JSON written under `phase_*_profiler_outputs/`; schema validation passes automatically post-parse; ~30 min and ~$5–6 on Opus.
**If it fails:** see Troubleshooting (set code, API key, oracle_cards.json, cache).

### Step 3 — Run the base-quality screen
```
python -m profiler.screen phase_*_profiler_outputs/<output>.json
```
**Expected result:** a parallel `<output>_screened.json` with per-card `passes_base_quality_screen` + `base_quality_score`. The screen does **not** mutate the profiler output.
**If it fails / note:** the default `--threshold 0.60` is a placeholder — at that level almost everything passes (intentional while the screen is being introduced). Do not treat the screen as a hard gate until the threshold is calibrated. Override happens at the human edit pass (Step 4), not here.

### Step 3b — Mechanic-coverage check (does the rules layer cover this set?)
```
python mechanic_coverage_check.py phase_*_profiler_outputs/<output>_screened.json
```
**Why:** Stage 1 `card_quality_scorer` (base_quality) and Stage 3 generic `_detect_roles` are rules-based and **set-sensitive** — the profiler→engine adapter does NOT fix them. A genuinely novel mechanic can get the set's best cards mis-scored, and a perfect profile can't rescue a card Stage 1 scored as noise. This check reads the `*_screened.json` you just produced and flags the profiler's **central** cards (anchor/must-include/S-tier) that Stage 1 scores in the low tail.
**Expected result:** the PRIMARY "central-tail" rate near the **~12% SOS calibration baseline** (SOS 12% / TMNT 11% / Marvel 8% as of 2026-06-19). That baseline is mostly by-design-low synergy cards the archetype premium lifts — not bugs. This is a **tripwire, not a gate**.
**If it fails / spikes:** a rate **materially above ~20%** means the set likely introduced a mechanic the rules layer can't parse → eyeball the listed central-tail cards for a shared mechanic, and decide: update `role_taxonomy` / `card_quality_scorer`, or accept with rationale (log the decision). A handful of tail cards near baseline is normal — review them but don't over-react.

### Step 4 — Human edit pass (~30 min)
Review the profiler nominations + screen annotations; intervene only on genuine edge cases that survive both filters. This is the subjective, light layer (per the three-filter architecture). Log decisions as you go (model: `phase_10a_section_5_a1_edit_pass_log.md`).
**Expected result:** a short edit-pass log noting any overrides; target ≤30 min (TMNT §5 baseline).
**If it runs long:** if you're rewriting large swaths, that's a signal the profiler or screen regressed — stop and flag to Cowork/Code rather than grinding.

### Step 5 — Inspect the classifier output + lock your type labels (post-10c)
The redesigned profiler emits `archetype_type` + `type_confidence` for **every** archetype, and forces a low-confidence flag on `novel`/`low` types.
- [ ] Confirm every archetype carries a structured `archetype_type` (one of `synergy-payoff · spell-velocity · aggro · control · midrange · combo · novel`) and `type_confidence`.
- [ ] Read every `novel` / `type_confidence: low` flag — these are the model telling you to look.
- [ ] Record **your lived-experience type label** per archetype (Rule-4 ground truth). This is the key for the accuracy check and any later archetype-specific floors.
**Expected result:** a labeling sheet like `phase_10c_tmnt_type_labeling_sheet.md` for this set.

### Step 6 — Validate against the committed acceptance gate
```
python -m profiler.validate_acceptance --committed <branch-or-HEAD-ref>
```
**Expected result:** `OVERALL: PASS`. The gate checks the **committed** artifacts (not the working tree) — so commit first (Step 7) or point it at the right ref.
**If it fails:** read the per-criterion table; a FAIL with a missing artifact usually means an output wasn't force-added (Step 7). Invoke the **oracle-validator** subagent to confirm the table independently — do not self-certify a PASS (Phase 10a A6 lesson).

### Step 7 — Force-add the artifacts + commit (Code / PowerShell — Cowork never runs git)
The profiler outputs live under gitignored `phase_*_profiler_outputs/`, so they must be force-added or the gate can't see them (standing requirement, carry-forward #2):
```
git add -f phase_*_profiler_outputs/<output>.json \
           phase_*_profiler_outputs/<output>_screened.json \
           phase_*_profiler_outputs/<...>run_audit.log
git add <set>_type_labeling_sheet.md <edit_pass_log>.md
git commit -m "Onboard <SET>: profiler run + screen + edit pass + type labels"
```
**Expected result:** all three run artifacts (`output.json`, `_screened.json`, `run_audit.log`) committed and `--committed`-readable; clean tree.

---

## Verification
- [ ] `oracle_cards.json` contains the new set (Step 1).
- [ ] Profiler output exists, schema-valid, every archetype has `archetype_type` + `type_confidence` (Steps 2, 5).
- [ ] `_screened.json` exists alongside it (Step 3).
- [ ] Edit-pass log committed; ≤30 min (Step 4).
- [ ] Your type labels recorded (Step 5).
- [ ] `validate_acceptance --committed <ref>` → OVERALL: PASS, confirmed by oracle-validator (Step 6).
- [ ] All three run artifacts force-added + committed; tree clean (Step 7).

## After the profile artifact — feature-refresh go/no-go
This runbook ends at a **validated profile artifact** (the sealed-optimizer half). The downstream Oracle features (archetype engines, Synergy Finder, Bridge Cards, PPR Scanner, Card Database, Cross-Engine) are **not** automatically refreshed by the steps above and are **not** in default scope. Before considering any of them done for a set, run the per-set go/no-go in **`new_set_feature_refresh_dependency_map.md` §6** — it's two root decisions (author engines? build/skip the PPR adapter?) with default = defer under sealed-optimizer-first scoping. Record the decision so the next set inherits the rationale.

## Troubleshooting
| Symptom | Likely cause | Fix |
|---|---|---|
| `No cards found for set code '<X>'` | Wrong code (used uppercase) or stale data | Use Scryfall **lowercase** code; run Step 1 refresh. New set may lag Scryfall bulk by ~1 day. |
| Re-run returns identical output after a prompt edit | **Cache version trap** (D10c-4) — cache keys on `prompt_version`, not text | Add `--force-refresh`, or bump the prompt version / content-hash the key (durable fix). |
| `ANTHROPIC_API_KEY is not set` | Var not set in this shell. **`.env` does NOT work** — `run_profiler` reads `os.environ` directly, bypassing `config.py`'s `.env` loader (D10c-5 fix pending) | Set a **shell / Windows user env var** (`setx ANTHROPIC_API_KEY "..."`, then open a NEW shell). Verify value-safely with `python -m profiler.run_profiler --set <code> --model claude-opus-4-6 --dry-run`. |
| Same error **only from a worktree**, even with a main-repo `.env` | (a) worktrees don't share the gitignored `.env`, and (b) the profiler doesn't read `.env` anyway | Use an env var — cwd/worktree-independent and immune to the resolver bug. Never paste the key into chat or a tracked file. Once D10c-5 lands, a gitignored `.env` at the run root becomes a valid alternative. |
| `oracle_cards.json not found` | Bulk file missing | `python refresh_data.py --download-only`. |
| Profiler run hangs / times out | Sonnet on a full set (D9) | Use `--model claude-opus-4-6`. |
| Zero `low_confidence_flags` for a 200+ card set | Not credible per prompt contract | Re-run / inspect — the prompt requires a non-empty flag list. |
| Gate FAIL: artifact missing | Output not force-added (gitignored) | Force-add per Step 7, recommit, re-run gate. |

## Rollback
Profiling is non-destructive — it only writes new artifacts. To undo: delete the new `phase_*_profiler_outputs/<output>*` files (or `git revert` the onboarding commit). `oracle_cards.json` is gitignored and regenerable via Step 1, so a bad refresh is recovered by re-downloading. No live pipeline state is mutated (there's no consumer yet).

## Escalation (AI-tool roles, per governance)
| Situation | Who | How |
|---|---|---|
| Profiler/screen/git execution | Claude Code | Kickoff prompt pointing at the worktree |
| "Passed" claim needs independent check | oracle-validator subagent | `validate_acceptance --committed <ref>` + per-criterion table |
| Novel archetype type / ambiguous classification | Anthony (Rule 4) | Lived-experience label is canonical |
| Prompt/schema change, scope question | Cowork drafts brief → Code implements | Never let Code improvise scope |

## History
| Date | Run by | Notes |
|---|---|---|
| 2026-06-05 | Code + Cowork | TMNT, inside Phase 10a §5 (not yet a routine run). Edit pass 30 min; A6 screen initially skipped → caught by Cowork verification. |
| _next_ | _Marvel Super Heroes (`msh`), 2026-06-26_ | First routine run; ~384 cards (Opus, higher cost/time); post-10c novel-branch validation + N=2 calibration anchor. Pair with `--force-refresh`. |
