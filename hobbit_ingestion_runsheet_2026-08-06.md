# Hobbit (HOB) Ingestion Run-Sheet

**Date:** 2026-08-06 · **Drafted by:** Cowork (execution artifact; Code/PowerShell runs the commands, Cowork never runs git or the profiler).
**Decision (Anthony, this session):** run **BOTH** tracks — prioritize the time-boxed **PPR pre-registration** (Track A), then the **sealed profiler onboarding** (Track B).
**Canonical grounding:** `PROJECT_STATE.md` In-flight (PPR Workstream 2 — Hobbit pre-registration ~Aug 7); `ppr_edge_validation_spec_2026-07-16.md` §4–6; `ppr_backtest_s3_findings.md` §3.3/§3.5/§3.6; `NEW_SET_ONBOARDING_RUNBOOK.md`; `sealed_done_for_now_decision_2026-07-16.md` §3.2 (SOS-like vs theme-driven reopen trigger).

---

## Set facts (verified 2026-08-06)

- **HOB** — "The Hobbit," Universes Beyond, **321-card main expansion**, **Standard-legal + draftable/sealed-playable**. First Tolkien set legal in Standard.
- **HOC** — 158 Commander-only cards (Legacy/Vintage/Commander legal; NOT Standard/sealed). Out of scope for sealed; relevant only as revival-candidate *format legality* for PPR.
- **Release:** Aug 14, 2026. **Prerelease:** Aug 7–13, 2026. Full list is spoiled (WotC gallery live) → effectively in Scryfall now.
- **Local bulk is stale:** `oracle_cards.json` + `default-cards.json` are dated **2026-06-13**; `hob` is in the price archive but absent from the bulk (confirmed in `s3_findings` §3.3 — 18 `hob` oracle_ids in archive, 0 in bulk). **Refresh is the gating prerequisite for everything below.**

---

## Timing reality (cold)

A pre-registered forward test only counts if watchlist + baselines + thresholds are **locked before the treatment can move prices.** Spoilers are fully out, so speculative movement on revived old cards may already be underway. Hobbit is explicitly the **non-kill-eligible dry run** (licensed → collector-demand confounder); **Reality Fracture (Oct 2) is the decisive run.** So a slightly-late lock is not fatal here — but the cleaner the lock, the better even the dry run. **Lock Track A ASAP** (ideally before prerelease price action gets going).

---

## ⚠️ UPSTREAM BLOCKER (found 2026-08-06 by Code) — resolve before STEP 0

Scryfall migrated its bulk-data schema (`download_uri`→`jsonl_download_uri`, now gzipped JSONL; `size`→`compressed_size`). This **breaks both the bulk refresh and the price snapshotter**, which share the dropped key. Two consequences: (1) STEP 0 refresh throws `KeyError: 'download_uri'` until fixed; (2) the **price snapshotter has been silently dead since 2026-07-28** — the archive is actually **07-16 → 07-28 (~12 days), not ~21**, with a dead zone to now. **Fix per `scryfall_bulk_schema_migration_scope_2026-08-06.md` first** (core fetch fix → temp-DB verify → fresh backup → capture today's snapshot → refresh path). Only then does STEP 0 below run clean.

## STEP 0 — Shared prerequisite: refresh the Scryfall bulk (both tracks depend on this)

Run in a **networked shell on your machine** (Claude Code CLI or PowerShell in `C:\dev\the-oracle-mtg`). Note: the device bridge Cowork uses has no network, and this repo/bulk isn't in the cloud — so this must run on your box, not from the Cowork session.

```
python refresh_data.py --check           # exit 0 = up to date, exit 2 = newer bulk available (expect 2)
python refresh_data.py --download-only    # pulls fresh oracle_cards.json (~176MB) + default-cards.json (~547MB)
```

**Verify HOB actually landed before doing anything else:**
```
python -m profiler.run_profiler --set hob --model claude-opus-4-6 --dry-run
```
Expect `Set 'hob': N cards loaded` with **N ≈ 180 nonland / 193 unique** — **NOT 321** (that number is printings-including-variants: showcase/borderless/promos, not distinct cards). Code verified 193 unique against the refreshed bulk on 2026-08-06 (`ce4a639`). **Completeness caveat:** HOB doesn't fully release until Aug 14 (prerelease Aug 7), so confirm 193 is the *complete* sealable pool — not a still-spoiling partial — by checking it against the official main-set numbered count before locking Track A's B-reprint set or running Track B's profiler. If the count climbs over the next 1–2 days, the set was still finalizing → wait for it to settle; **do NOT hand-edit the bulk.**

> **Back up the price archive first if not already done today.** `price_history.sqlite` is precious/non-regenerable. The automated backup tasks (`OraclePriceBackupLocal` 09:15, `OraclePriceBackupMirror` 09:30) should have a fresh copy — confirm `C:\dev\oracle-backups` + the Google Drive mirror have today's `.gz` before the drop.

---

## TRACK A — PPR pre-registration (priority; time-boxed by the drop)

Goal: a **committed, timestamped, locked** pre-registration BEFORE HOB moves prices. Hobbit = caveated dry run. Fill `hob_prereg_2026-08-06.md` (companion scaffold) and commit it.

### A1 — Re-run the power table on the pre-drop archive window
On 2026-07-20 the archive was 4 days and **no threshold could be frozen** (57% of cheap cards moved exactly 0% over 3 days). **UPDATE (2026-08-06, snapshotter confirmed live via `price_snapshot.log`):** the power table scores a **two-endpoint `t0`→`t1` delta**, so the 07-29→08-05 outage gap is **irrelevant** — you only need both endpoints present, and 07-16 and 08-06 both are. **Run the full 21-day `07-16 → 08-06` window as primary** (it matches the Hobbit 21-day settle horizon → best-calibrated thresholds); also produce **`07-16 → 07-28` (12-day)** as a cross-check. Caveat: `t1`=08-06 may carry mild HOB spoiler-speculation contamination → slightly inflates the null → thresholds a touch more conservative (safe; B-random is HOB-agnostic). Emit the joint REL∧ABS grid.
```
python ppr_power_table_run.py            # confirm its flags/args against the committed script before running
```
- Point `t0 = 2026-07-16`, `t1 ≈ 2026-08-06` (~21-day window), B-random pool = the ~15.8k in-graph, cheap (<$3), eternal-playable, ≥2yr pool (`s3_findings` §3.5).
- Use the output to pick the **joint REL∧ABS go/no-go grid.** Per §3.6 the naive 50%/$1.00 is near-unsatisfiable on a sub-$3 universe (only 3.1% of the pool can even hit it) — **the grid must span ABS floors well below $1.00, evaluated jointly with REL, not swept independently.**

### A2 — Generate revival candidates over the refreshed HOB oracle text
The symbolic revival extractor is a rested **earned-negative** (it can't cleanly separate revival from intrinsic connectivity) — so use it **only as a candidate *generator*, not a ranker**, then curate.
```
python revival_extractor.py --set hob     # confirm exact flags against the committed script; outputs candidate list
```
Feed the raw candidate list into **Anthony + Grok curation** → a ranked ~10–15 old-card watchlist. Each entry needs: the specific new HOB card(s) creating the support, the synergy-edge rationale, current price snapshot, and the eternal format(s) where the support matters.

### A3 — Fill + lock the pre-registration
Fill `hob_prereg_2026-08-06.md`: candidate universe (frozen), watchlist, frozen baselines (B-reprint = HOB cards with a true earlier paper printing → *excluded*; B-obvious; B-random), and the go/no-go grid from A1. Then **commit it (Code/PowerShell), timestamped, before the drop.** Committing before the drop is the whole point — it's what separates edge from hindsight.

### A4 — After the settle window (~drop + 21 days)
Score the watchlist vs baselines with the merged harness (`ppr_backtest.py`): precision@K (K=20), median uplift vs B-random & B-obvious, Spearman signal↔realized-move. **Hobbit result is instrument shakeout, not a thesis verdict** — record it, don't kill/greenlight on it.

---

## TRACK B — Sealed profiler onboarding (after Track A is locked)

Run HOB end-to-end through `NEW_SET_ONBOARDING_RUNBOOK.md`. This is an **armed passive loop** (sealed is done-for-now), not the live priority — but see the classification note, which upgrades its value.

### B0 — Step 1b axis classification (done — PROCEED)
HOB is **`2-color-guild`** → the runbook says PROCEED (not STOP). It has **5 *designed* archetypes** mapped to color pairs, with the other 5 pairs as **coverage** (the profiler emits all 10; `designed` is a soft prior only). Designed pairs and themes:

| Pair | Archetype | Mechanic/theme |
|---|---|---|
| WU | Humans (go-wide/ground) | card-draw payoff |
| WR | Dwarves | Equipment + **Storied** |
| GU | Elves | ramp + **landfall**, oversized creatures |
| RB | Goblins | **Amass** (one big threat) |
| BG | Wargs | **Ferocious** (control a 4+ power creature) |

New mechanics to watch for rules-layer coverage: **Storied, Amass, Ferocious** (+ landfall, Equipment — both already covered).

### B1 — Run the runbook (commands from `NEW_SET_ONBOARDING_RUNBOOK.md`)
```
python -m profiler.run_profiler --set hob --model claude-opus-4-6 --force-refresh   # ~30 min, ~$5-6, Opus required
python -m profiler.screen phase_*_profiler_outputs/<hob_output>.json                # base-quality screen
python mechanic_coverage_check.py phase_*_profiler_outputs/<hob_output>_screened.json  # tripwire, not a gate
```
- **Mechanic-coverage tripwire:** baseline central-tail rate is ~8–12%. A rate **materially above ~20%** means a new mechanic (Storied/Amass/Ferocious) is being mis-parsed by the rules layer → eyeball the flagged central-tail cards, then decide update-`role_taxonomy` vs accept-with-rationale (log it). **Amass** (creates/grows an Army token) and **Ferocious** (power-threshold trigger) are the likeliest to confuse the parser.
- Human edit pass (~30 min target), then inspect classifier `archetype_type`/`type_confidence`, record your lived-experience type labels, `validate_acceptance --committed <ref>` → **oracle-validator** confirms, then force-add + commit (Steps 5–7).

### B2 — The classification finding that matters (read this)
**Correction to my first-pass call:** I initially said Hobbit is "theme-driven → expect the Marvel ceiling." The archetype structure says otherwise. Marvel was *theme-driven* — archetypes organized around flavor (Villains/Heroes) cutting across the mechanical taxonomy, which is what produced the 22% capture ceiling. **HOB's archetypes are mechanic/creature-type mapped to color pairs (Amass aggro, landfall ramp, Equipment, Ferocious) using largely reused mechanics — that is the SOS pattern, i.e. potentially SOS-like, not theme-driven.**

If that holds, **HOB is a candidate for the SOS-like second-set generalization verdict** — sealed reopen-trigger #2 (`sealed_done_for_now_decision` §7). That makes Track B a real generalization test, not a foregone ceiling re-confirmation. **Confirm the classification before drawing the verdict** via the banked multimodality/gold-card/SOS-control set-classification recipe (`marvel_capture/`) + your lived read (Rule 4) — don't declare SOS-like on my structural inference alone.

---

## Role handoffs (governance)

| Work | Who |
|---|---|
| Bulk refresh, profiler runs, power-table run, revival extractor, all `git` | **Anthony / Claude Code / PowerShell** (Cowork never runs git or the profiler) |
| Pre-registration doc, run-sheet, briefs, classification reasoning, curation support | **Cowork** |
| Watchlist curation, SOS-like/theme-driven ruling, go/no-go margins | **Anthony (Rule 4)** + Grok domain spot-check |
| Every "passed"/"working" claim on the sealed onboarding | **oracle-validator** subagent (`validate_acceptance --committed`) |

## Immediate next action

**Anthony (or Code): run STEP 0 refresh + the `--dry-run` HOB confirm.** Everything else unblocks from a clean refresh. Report the loaded HOB card count back here and I'll help fill the pre-registration + curate the watchlist.
