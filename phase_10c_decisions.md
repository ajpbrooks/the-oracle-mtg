# Phase 10c — Decision Log

Anthony-via-chat decisions during Phase 10c, timestamped for the validator audit trail. Continues `phase_8/9/10a/10b_decisions.md`.

---

## D10c-1 — Open Phase 10c; first pickup + scope confirmations (2026-06-12, Cowork-recommended, Anthony-confirmed)

Phase 10b CLOSED (D10b-1..6). Phase 10c opened. Four scope decisions confirmed via Cowork:

1. **First pickup = archetype-type classifier instrumentation redesign** (recommended; D10b-6 §5). It is the shared upstream unblock for both archetype-specific extreme-flag floors and any archetype-type-based transfer in re-scoped 10b-2 — highest leverage. Brief: `phase_10c_classifier_instrumentation_redesign_brief.md`. Instrument-first, NOT taxonomy-first — no 7th "Ninja Sneak" category; the fix is the three changes (structured-field emission + novel/none branch + decouple flag).

2. **Pair the redesign with a live profiler validation run = YES.** A TMNT re-run through the redesigned v4 simultaneously (a) serves as the WB-Ninja-Sneak regression test and (b) clears carry-forward #1 (v4 `directional_priors` *emission* never exercised live — 10b-B hand-authored TMNT priors). Environment requirement on Anthony's machine: `ANTHROPIC_API_KEY` + `oracle_cards.json`; if absent, Code stops and flags rather than hand-authoring priors.

3. **No new sealed pools since TMNT** — only SOS + TMNT pools exist. A new **Marvel** set releases in ~1 week (Anthony). Consequence: **land the redesign + validating run before Marvel drops** so Marvel's first profiler run is auditable from the start, and Marvel becomes the first real post-redesign novel-type validation (post-cutoff, brand-new IP → maximal novel-type pressure). 10b-C multi-archetype and the transfer-prior 3rd-clean-set gate remain calendar-gated (Marvel may supply the data).

4. **Fresh worktree/branch = YES** — `the-oracle-mtg-phase-10c-classifier` / `phase-10c-classifier-redesign` (Phase 8 lesson: direct Code to the explicit worktree in the kickoff prompt).

**Validator gate named in the brief (§5):** structured-field completeness (every archetype emits `archetype_type`∈enum + `type_confidence`); WB-Ninja-Sneak silent path closed (TMNT re-run: `novel`/low-confidence type + forced Trigger-7 flag; the old high-confidence-no-flag-no-type path impossible); force-add `run_audit.log` + `*_screened.json` (carry-forward #2). Verified via `validate_acceptance.py --committed <ref>` + oracle-validator, not a reported claim.

**Open items deferred to implementation (brief §10):** confirm the novel branch applies *no* type-ceiling (color-prior preserved + forced flag) over a conservative-cap alternative; confirm the `archetype_type` enum labels; lock lived-experience ground-truth type labels before the eventual post-redesign D-4 accuracy re-run (not needed to ship the instrument). → all resolved in D10c-2.

## D10c-2 — Classifier-redesign §10 decisions: novel ceiling, enum labels, label timing (2026-06-12, Cowork-recommended, Anthony-confirmed)

Resolves the three brief §10 open items.

1. **Novel branch applies NO removal ceiling.** `archetype_type: "novel"` → no type-ceiling; color-prior-with-signals stands, `type_confidence: "low"`, Trigger-7 forced flag. Conservative-cap alternative **rejected**: the WB Ninja Sneak failure was false-confidence-without-a-flag, not a wrong number (Anthony's 10a Rule-4 ruling held the 4.5 prior defensible); an unvalidated cap on an unrecognized type reintroduces the silent-shift failure mode (Phase-8 unvalidated-targets anti-pattern at its worst). The forced flag — not a cap — is the safety mechanism. Corollary: an *ambiguously-recognized* type emits its best-guess anchor at `type_confidence: low` (Trigger 7 fires on low confidence regardless of `novel`), so no "ambiguous" enum value is needed.

2. **Enum labels LOCKED:** `synergy-payoff, spell-velocity, aggro, control, midrange, combo, novel` (lowercase-hyphenated). One revision from the first draft — `lifegain-synergy → synergy-payoff` — so the canonical token reflects the category's defining feature (a build-around payoff engine that wants its slots for enablers over removal; lifegain is the SOS instance) rather than mis-anchoring the model on future non-lifegain synergy sets. These become the permanent structured-output contract + the future D-4 accuracy-scoring key.

3. **Grok consult on the enum = NOT NOW.** The six families were already Cowork-drafted / Grok-confirmed / Anthony-confirmed at D10a-7; the novel branch is the design's hedge against taxonomy incompleteness; the rename is a labeling/generalization judgment, not a sealed-MTG assumption that flips on Grok's input. The high-value Grok moment is the **post-redesign D-4 accuracy re-run on Marvel archetype families** ("do these six cleanly bucket Marvel, or does it bring a family needing its own removal treatment?") — a real domain question with a real consumer. Cowork drafts the scoped request at that point per the consultation discipline.

4. **Ground-truth type labels: deferred, non-blocking.** The §5 gate validates the silent-path closure (forced flag), not label correctness, so the instrument ships without labels. Anthony locks lived-experience type labels per archetype when the TMNT re-run output lands (and per Marvel after seeing the set), ahead of the accuracy re-run. WB Ninja Sneak's expected label (`novel`) to be confirmed at re-run time to sharpen the §5.2 assertion.

## D10c-3 — TMNT re-run result + ship-with-prompt-clarity disposition + §5.2 re-spec (2026-06-12, Cowork-recommended w/ pushback, Anthony Rule-4)

The redesigned-v4 TMNT re-run (`phase_10a_profiler_outputs/tmt_..._20260612T143713Z.json`, branch `phase-10c-classifier-redesign`) was independently verified by Cowork against the committed artifact (not Code's report).

**Result — instrument validated:** **10/10** archetypes emit structured `archetype_type` + `type_confidence` (was 2/15). The invisibility defect — D-4's primary finding — is **closed**. Type accuracy vs Anthony's locked labels (`phase_10c_tmnt_type_labeling_sheet.md`) = **8/10**. Both misses are `synergy-payoff` read as `midrange` in the Sneak/Disappear value-engine subset (WU Sneak Blink, UB Disappear Value), both at `type_confidence: medium`. **0/10 novel by ground truth** → the novel branch was correctly silent; **this is NOT a W2 force-fit failure.** Concrete stake of the UB miss: emitted `midrange`/removal **5.0**; as `synergy-payoff` its ceiling is ~2.5 → the over-removal error archetype-specific floors are meant to prevent — now *visible/arguable* instead of silent (the instrument's win).

**Grok consulted (Anthony-carried) on the 10 archetypes.** Labels are Anthony Rule-4 authoritative. Grok's *recommendation* ("targeted tune rather than full ship") was vetted by Cowork (governance: external input vets through Cowork, Anthony tiebreaks): diagnosis accepted (a real synergy-payoff↔midrange boundary issue on mechanic-heavy sets), **timing rejected** — (a) the named tune "extend Trigger 7 to `medium`" fires at **2/6 precision** on this run (4 of 6 mediums were correct → alarm fatigue), and (b) tuning a boundary/density rule on **2 misses from one set** is the N=1 trap. Marvel (~1 week, genuinely novel) is the natural N=2 calibration set and the novel branch's first real test.

**Disposition (Anthony Rule-4): SHIP NOW + one cheap prompt-clarity edit; defer heavier tuning to a post-Marvel pass.**
- **Ship the instrument** — it delivered auditability + a clean, conservative, characterized 8/10 (errors coarse-not-chaotic). Merge so master is Marvel-ready (the original sequencing goal — visibility — is met).
- **One prompt-clarity edit (Change 2b):** a Step-1 define-vs-ride disambiguation for set-signature mechanics — *dedicated value engine → synergy-payoff; pure combat-tempo → aggro; value-grind/incidental rider → midrange*, with the UB/WB/BG worked contrast. It is prompt clarity, not a coefficient tune. Anthony authored the core wording; Cowork added the BG-stays-midrange guard against over-correction.
- **§5.2 re-spec:** the original "WB = novel + forced flag" was a false-premise criterion (WB is `aggro`; TMNT has no novel type). Replaced with: post-edit TMNT re-run matches locked labels **≥ 9/10**, improving on the 8/10 baseline, **no regression** (esp. BG = `midrange`); a flipped previously-correct archetype → Code stops and reports. Novel-branch validation **deferred to Marvel**. This is principled re-spec (harder, measurable, label-anchored), not goalpost-moving.
- **Rejected-for-now (→ post-Marvel, N=2):** Trigger-7 sensitivity to `medium`; mechanic-density priors. The post-Marvel pass also runs the deferred D-4 accuracy measurement on N=2 and reconsiders archetype-specific floors.

**Next:** Code implements Change 2b on the branch → re-runs TMNT (force-add artifacts) → updates the `validate_acceptance` manifest for the re-spec'd §5.2 → oracle-validator on the committed re-run → if ≥9/10 & no regression, `--no-ff` merge; else stop & report. Marvel run (post-merge, when the set + `oracle_cards.json` land) is the novel-branch test and the N=2 calibration anchor.

## D10c-4 — Profiler cache keys on version-string, not content → silent-stale trap (2026-06-12, Code-flagged, Cowork-ruled)

Code flag (findings + memory): `profiler/cache.py` keys on the prompt-version string (`v4`), not prompt content. Editing v4 **in place** — as the 10c redesign and Change 2b both do — means a normal re-run returns the **stale pre-edit cache**, silently. Code used `--force-refresh` for the 10c live run; without it the Change 2b re-run (and the Marvel run) would validate the OLD prompt's output → a **false gate PASS**. This is the same trust-defect class as 10a's reported-vs-true.

**Ruling:**
1. **Immediate, non-negotiable:** the Change 2b TMNT re-run **and** the Marvel run use `--force-refresh` (or equivalent cache-bypass). A `≥9/10` measured on stale cache is invalid.
2. **Durable fix (preferred): content-hash the cache key** so any prompt edit auto-invalidates — fixes the failure *mode*, not the instance (audit-driven-not-patch-driven, D10 pattern). Fold into this branch since it directly protects the high-stakes Marvel run from a silent stale-cache PASS; **if it proves larger/riskier than a small change, Code flags and splits it to an immediate follow-up** — but `--force-refresh` on both runs is the hard floor until it lands. A version-string bump (v4→v5) is the fallback but is inferior (manual, re-breaks on the next in-place edit).

## D10c-5 — Profiler key-resolution bug: `.env` loader bypassed (2026-06-12, Code-flagged, Cowork-ruled)

Code flag (during the 10c finish work): `run_profiler` reads `ANTHROPIC_API_KEY` from `os.environ` directly and **never invokes `config.py`'s `.env` loader** — so `.env`-at-project-root does **not** work for a profiler run; only a real shell/env var does. This contradicts `config.py`'s own docstring ("put it in `.env` … or shell") and the runbook's original `.env` guidance. It surfaced when the 10c worktree run failed with "key not set" despite a main-repo `.env`; `setx` (env var) unblocked it, the `.env` copy was a red herring.

**Ruling (Cowork):** legitimate bug, **fix it — but as its own small change, NOT folded into the classifier branch** (it's unrelated profiler infra; folding would muddy the classifier gate). ~1 line: have `run_profiler` resolve the key via `config.py`'s resolver (which loads `.env`) instead of reading `os.environ` directly. **Verify:** a `.env`-only setup (no env var) resolves the key. Own small commit on master (or a tiny branch); **land before the Marvel `msh` run** (runway to 2026-06-26). **Not blocking** the classifier work, which proceeds via the env var.

Corollary handled now (Cowork): the runbook was corrected to make the **env var the primary, reliable method** (also cwd/worktree-independent — it dodges both this bug and the worktree-doesn't-share-`.env` gotcha); `.env` is noted as valid only after this fix lands. The `config.py` docstring becomes truthful again once the fix ships. **Code shipped the fix on master `6fdce1e`** (run_profiler → `config.get_api_key()`; `.env`-only resolution verified).

## D10c-6 — Cowork independent verification of the post-Change-2b TMNT re-run: PASS + audit-log hygiene flag (2026-06-12)

Cowork read the **committed** re-run `tmt_..._20260612T172620Z.json` (branch `phase-10c-classifier-redesign` @ `aeacfad`), keyed on **color pair** — archetype *names* drifted between runs (LLM nondeterminism: WU Sneak Blink→Sneak Tempo, BG Disappear Midrange→Disappear Food, RG Stompy→RG Mutant Midrange, etc.); the §5.2 manifest correctly matches on color pair, which is robust to the drift.

**Verdict: PASS (Change 2b confirmed; merge blessed).**
- **10/10** archetypes carry structured `archetype_type` + `type_confidence`. Type accuracy **10/10** vs locked labels (by color pair). Both former misses fixed: WU→`synergy-payoff`, UB→`synergy-payoff`. **BG stayed `midrange`** (no over-correction). **Zero regressions** on the 8 previously-correct.
- `novel`=0 (correct — TMNT has no novel type). **Trigger-7 fired** on the one low-confidence type (BR `aggro`/low) — decoupled flag working. UB over-removal miss concretely fixed (synergy-payoff → build-priority ceiling → removal 2.0, was midrange/5.0). Screen genuinely ran (182/182 cards annotated).

**Audit-log flag — WITHDRAWN on post-merge re-check (Cowork error, 2026-06-12).** I initially flagged `run_audit.log` as stale (showing only the 14:37 entry), but that was a **stale worktree read on my end** — the committed log on master carries **both** entries, including the gated 17:26 run (`input 32003 / output 80756 tokens`). Carry-forward #2 was honored; the gated run's cost is captured. Lesson (mine, and on-brand): verify against the **committed/authoritative artifact**, not a worktree copy whose append the mount hadn't flushed. **Residual (optional, low priority):** the §5.3 gate still checks artifact *presence*, not *freshness* — a pre-existing 10b-A "presence ≠ value-validity" hardening item, nice-to-have before Marvel but **not** driven by any actual miss.

**Merge:** Anthony/Code run the `--no-ff` (Cowork never runs git). Glance at Code's noted region in `run_profiler.py` during the merge — the branch's cache-fix region vs master's D10c-5 key block are different regions (clean auto-merge), but worth the look.

## D10c-7 — Marvel pool definition: two Scryfall codes + loader-extension decision (2026-06-13, Cowork-investigated, Anthony Rule-4 confirmed)

Pre-Marvel pool investigation (Cowork, live Scryfall + code read) corrected two wrong assumptions carried in the handoff brief + runbook (`msh`, "~384 cards", single code).

**Verified set structure:**
- **`msh` "Marvel Super Heroes"** — the **276-card** main draftable set (453 with variant printings). Fully spoiled on Scryfall as of 2026-06-13. (Earlier "~384" was never right; 276 draftable / 453 prints.)
- **`mar` "Marvel Universe"** — an umbrella holding the **Source Material** bonus-sheet reprints: **60 "Marvel Super Heroes Source Material" + 40 "Spider-Man Source Material"**. Both already on Scryfall.
- **No `msm` code** (Anthony's first guess) — the bonus sheet is the 60-card MSH slice of `mar`. Anthony's "the set is `mar` not `msh`" was directionally right about where the bonus sheet lives, but the **main draftable set is `msh`**; `mar` is only the Source Material umbrella.

**Decision (Anthony Rule-4, lived sealed experience):** the Source Material cards **are** in the draftable Play Boosters (~1-in-24) and are **in scope**. Cowork's initial "exclude the bonus sheet" recommendation (argued from the ~0.25-per-pool frequency + non-archetype-defining nature) was **overridden** — they're openable, playable cards the tool should know. **Marvel pool = `msh` (276) ∪ (the 60 MSH Source Material from `mar`)** ≈ 336 unique. The **40 Spider-Man Source Material are excluded** (different set's Limited environment).

**Loader consequence + decision:** `profiler/prompt_builder.py::load_set_cards` filters `oracle_cards.json` by a single exact lowercase code. Two problems for Marvel: (a) the pool spans two codes; (b) **`oracle_cards.json` is the Oracle-dedup bulk**, so the 60 reprints' single oracle entry is filed under their *original* set, not `mar` — a `set=='mar'` filter likely returns ~0 of them. Anthony chose the **proper fix: extend the loader** to assemble a multi-code/multi-source pool (over a manual per-run merge or an msh-only profile). Scoped as an **investigation-first Code brief**: `marvel_multicode_pool_loader_brief.md` (§3 mandatory observation of where the 60 live in the bulk + the robust 60-vs-40 discriminator, before §4 implementation). A **second pre-Marvel Code item alongside §5.3**; data-loading infra, kept **off** the classifier gate. Explicit worktree; Cowork + oracle-validator verify before `--no-ff`.

**Follow-ups (Cowork, doc edits):** correct `NEW_SET_ONBOARDING_RUNBOOK.md` (Marvel codes `msh`+`mar`-slice, count ~336 not ~384, the two-code pool + Spider-Man exclusion, dry-run as the real completeness gate) once the loader mechanism is defined. Skill/PROJECT_STATE Marvel pointers updated at next state refresh.

## D10c-8 — Marvel pool §3 investigation outcome + §4 design rulings (2026-06-13, Code-investigated, Anthony Rule-4 ruled)

The investigation-first §3 of `marvel_multicode_pool_loader_brief.md` returned (Code), empirical against fresh **2026-06-13** bulks (`oracle_cards.json` 176 MB / `default-cards.json` 547 MB; repo copies were stale Apr/Mar, pre-Marvel).

**§3 findings (verified):**
- **Landmine confirmed.** `set=='mar'` in `oracle_cards.json` (dedup bulk) returns **7**, not 60 — it files 51 of the 58 in-scope reprints under their original sets. The 60 must come from `default-cards.json` (full slice present: 60 prints → **58 unique nonland**, all self-resolving oracle text).
- **Discriminator = `released_at`, clean + robust.** Within `mar`: `2026-06-26` == exactly the 60 MSH Source Material (IN); `2025-09-26` == exactly the 40 Spider-Man Source Material (OUT). `collector_number` (41–100 vs 1–40) independently confirms. `promo_types` rejected as a trap (sourcematerial on 40/40 SPM but only 13/60 MSH) — the fragile-subtag the brief warned against. No name allowlist.
- **Collisions.** 60 ↔ msh main = 0 (oracle_id + name). 0 of the 60 are DFC (all `layout=normal`) — the "//" worry is moot for Marvel. One in-slice dup: Heroic Intervention ×3 → dedup-by-oracle_id needed regardless.
- **msh leak.** The dedup bulk also drops **2 real nonland msh cards** (Crimson Operative, Hero in Training) → 254 loaded vs **256** true draftable-nonland. Same landmine, on the primary set.
- **Count correction.** True playable pool ≈ **314** (256 msh-nonland + 58 MSH-SM-nonland), NOT 336 — the 336 double-counted the 20 lands the loader skips.

**Rulings (Anthony Rule-4):**
1. **msh source = ALL-DEFAULT.** Load msh from `default-cards.json` with representative-print dedup (the machinery the 60 need anyway) → fixes the 2-card leak (256 nonland); the entire Marvel pool resolves from one bulk. `sos`/`tmt` stay on the `oracle_cards` single-code path (unchanged, no regression). HYBRID (312, silently drops 2) rejected — silent incompleteness is the exact defect this brief exists to fix.
2. **CLI = auto-expand `--set msh`.** A `POOL_SPECS` registry expands `--set msh` to the composite pool; unregistered codes fall through to single-code (sos/tmt byte-identical). The complete pool is the **default** path — can't be forgotten during onboarding. Accepted trade-off: `--set msh` no longer returns the literal main-set-only (no current need; escape hatch is YAGNI).
3. **Refresh-tooling fix = SPLIT, land first.** UA headers + `default_cards` fetch as their own small `data_manager.py` change, merged **before** the loader branch. It's a live BLOCKER (Step 1 `refresh_data.py --download-only` 400s — Scryfall hard-rejects no-User-Agent) on the critical path for *any* onboarding, and orthogonal to loader logic → off the classifier gate (D10c-4/-5 separation). Loader branch depends on it. Kickoff: `refresh_tooling_fix_code_kickoff.md`.

**§5 gate re-spec (adopted; witness corrected 2026-06-14 — see addendum):** assert pool ≈ **314** unique nonland (msh 256 + MSH-SM 58), deduped by oracle_id; exclusion spot-check targets a **SPM-exclusive** `mar` card whose oracle_id exists *only* in the 2025-09-26 sheet — **Arachnogenesis (cn 31) / Clever Impersonator (cn 8) absent** — plus a comprehensive guard (`total==314 ∧ bonus_sheet==58 ∧ all 36 SPM-exclusive oracle_ids absent`). NOT Counterspell/Path to Exile: those (with Beast Within, Heroic Intervention) are the **4 cards dual-printed across both sheets under one oracle_id**, so their 2026 MSH print is legitimately in the pool and can't witness exclusion. Discriminator is `released_at`; `collector_number` (41–100 vs 1–40) independently confirms, zero overlap. Backward-compat: `--set sos`/`tmt` return 252/181 as before.

**Latent caveat (flagged, NOT acted on):** if the dedup bulk leaks 2 of msh's 256, `sos`/`tmt` (same load path) may also be quietly short vs their true draftable size. Those pools are calibrated/shipped — re-loading now is out of scope + a regression risk. Parked as a known caveat.

**Cowork follow-ups:** brief §4/§5 updated to the decided spec; refresh-infra kickoff issued; runbook correction (codes / ~314 / refresh-prereq / dry-run gate) on loader settle.

**Loader §4 verification + merge blessing (2026-06-14, commit `12b66f1`, branch `marvel-multicode-pool`).** Code built §4 exactly (POOL_SPECS slices, ALL-DEFAULT msh, `mar`@2026-06-26 slice, auto-expand, dedup by oracle_id, `source="bonus_sheet"`). Cowork **independently re-derived from the fresh 2026-06-14 `default-cards.json`** (own query, not the loader code): pool **314** = 256 msh-nonland + 58 MSH-SM (Heroic Intervention ×3→1); **0** of 36 SPM-exclusive oracle_ids in the pool; `sos`/`tmt` byte-identical (252/181); discriminator clean on `released_at` AND `collector_number` (41–100 vs 1–40, zero overlap). oracle-validator independently PASS/HIGH (ran the committed code, two-way exclusion re-derivation, byte-identity, commit hygiene). **§5 witness correction ratified** (Code-flagged): the named witnesses Counterspell/Path to Exile are 2 of 4 cards dual-printed across both `mar` sheets under one oracle_id → legitimately in the pool via their 2026 print → invalid as exclusion witnesses. Replaced with SPM-exclusive Arachnogenesis/Clever Impersonator + the count guard (loader unchanged — spec-example fix only). *Cowork-process note:* an initial Cowork suspicion that Code's `collector_number` claim was wrong was traced to a cn↔date mis-pairing on Cowork's side and **retracted** after a direct range check — Code was correct on both discriminators. **Blessed for `--no-ff` merge.** Post-merge: runbook correction + repoint the §5.3 gate's C10c-3 `output_glob` to `msh_*Z.json` for the real Marvel profiler run.
