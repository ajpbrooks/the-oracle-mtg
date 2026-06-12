# Runbook: Onboard a New MTG Set into The Oracle

**Owner:** Anthony (operator) · Claude Code (runs git + commands) · oracle-validator (verifies) · Cowork (state/docs)
**Frequency:** As needed — once per new sealed-relevant set release
**Last updated:** 2026-06-12 · **Last run:** TMNT, 2026-06-05 (inside the Phase 10a §5 investigation — first *routine* run will be Marvel)

> **Next set — Marvel Super Heroes (pre-flight confirmed 2026-06-12).** Scryfall main-set code **`msh`** (~384 cards), official release **2026-06-26**, but the **prerelease is ~June 19** and WOTC publishes the full setlist on/before prerelease — so the **complete pool should be on Scryfall by ~the 19th**, and onboarding can start then (no need to wait for the 26th). The only completeness risk is jumping the gun mid-spoiler-season *before* the full list is up — so as a cheap confirm, **sanity-check the downloaded count is ~384 before the calibration run** (Step 1 dry-run); if it's well short, the full list isn't up yet — wait, or use the partial pull for a runbook *dry-run* only. It's Universes Beyond → **post-cutoff** (a real novel-type test for the 10c classifier) and **larger than SOS/TMNT** (~384 vs ~200–250) → higher profiler cost/time; **use `--model claude-opus-4-6`** (Sonnet timed out at 220 cards, D9). Run command: `python -m profiler.run_profiler --set msh --model claude-opus-4-6 --force-refresh`. Confirm `msh` has a sealed/draftable product before treating it as a sealed set (some UB sets are Commander-only).

> **Why this exists.** Until now the per-set workflow lived across the profiler code, phase briefs, and decision logs — never one procedure. TMNT was onboarded with Code + Cowork hand-holding each step. This runbook makes the next onboarding (Marvel, ~2026-06-19) repeatable and auditable from step one. Run it end-to-end on Marvel as the low-stakes shake-out; fix any step that snags.

> **Scope honesty — where this workflow currently ENDS.** This produces a **validated, committed set-profile artifact** (archetype types + structural priors + screened card nominations). As of 2026-06-12 **nothing in Stage 2/3 consumes that profile automatically** — there is no live "load this profile and build a deck" path yet. That consumer is part of the unbuilt Mode A orchestrator workstream (see PROJECT_STATE parked items). So "onboarded" today means "the set is profiled, screened, edited, validated, and committed," not "the tool can build a deck for this set in a UI."

---

## Prerequisites
- [ ] `ANTHROPIC_API_KEY` available as a **shell / Windows user env var** — the reliable method, and cwd/worktree-independent (`setx ANTHROPIC_API_KEY "..."`, then open a new shell). **NOTE:** `.env`-at-project-root is *not* currently read by the profiler — `run_profiler` reads `os.environ` directly, bypassing `config.py`'s `.env` loader (**D10c-5** fix pending). Until that lands, use an env var, not `.env`.
- [ ] `oracle_cards.json` present at the repo root (Scryfall bulk, ~170 MB, gitignored). Step 1 refreshes it.
- [ ] Python deps: `pip install anthropic jsonschema` (`--break-system-packages` if needed).
- [ ] The set's **Scryfall set code** in **lowercase** (e.g. `sos`, `tmt`). Confirm it on Scryfall before running — the loader filters `oracle_cards.json` by exact lowercase code.
- [ ] Working on a fresh worktree/branch if the run pairs with a prompt change; a plain run can be done on master.
- [ ] **Cowork never runs git or the profiler** — Code (or PowerShell) executes; Cowork edits docs and provides exact commands.

---

## Procedure

### Step 1 — Refresh Scryfall data so the new set is present
A newly released set won't be in an older `oracle_cards.json`. Check, then download.
```
python refresh_data.py --check          # exit 0 = up to date, exit 2 = newer data available
python refresh_data.py --download-only   # fetch fresh oracle_cards.json (skip sweep/graphs)
```
**Expected result:** `oracle_cards.json` updated with the new set's cards.
**Verify completeness before profiling (esp. during spoiler season):** run the dry-run and check the logged card count against the set's known size — `python -m profiler.run_profiler --set <code> --model claude-opus-4-6 --dry-run` (logs "Set 'X': N cards loaded …"). If N is well short of expected (e.g. ≪384 for `msh`), the set is **still spoiling** — wait for the full list before the calibration run; a partial pool yields a wrong profile.
**If it fails:** Scryfall regenerates the bulk file daily — if the set just released, the bulk file may lag a day. Retry the next day. Do NOT hand-edit `oracle_cards.json`.

### Step 2 — Run the profiler on the set
```
python -m profiler.run_profiler --set <code> --model claude-opus-4-6 --force-refresh
```
- Use the **lowercase** set code (e.g. `--set mom`).
- `--model claude-opus-4-6` — Opus is the validated baseline. **Do NOT use Sonnet for full-set profiling** (it timed out on 220 cards, D9).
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
