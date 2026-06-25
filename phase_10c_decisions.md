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

## D10c-9 — Marvel run result + Grok type-validation triangulation + UB ruling (2026-06-14, Code-run, Grok-consulted, Anthony Rule-4)

**Marvel (`msh`) profiler run** (`msh_*_20260614T150313Z.json`, branch `marvel-onboarding`, Opus, 27.5 min, in=47775/out=83926): **10/10 archetypes structured-typed** (0 missing), **0 novel**, screen 314/314 annotated. Type distribution: 4 synergy-payoff / 3 midrange / 2 aggro / 1 spell-velocity; type_confidence 9 high + 1 medium (RG). Cowork independently re-read the worktree output (confirmed Code's table).

**Novel branch — 0 fired, and that's correct.** Marvel is Universes Beyond: it reskins *known* mechanics (connive, prowess, +1/+1 counters, equipment, artifacts, graveyard) — IP-novelty ≠ archetype-*structure* novelty. So the six families genuinely cover it. **Consequence (D10c-2/3 premise correction):** "brand-new post-cutoff IP → maximal novel-type pressure" conflated two novelties; the branch is now **0-for-2 live** (TMNT 0, Marvel 0) — built and correctly silent, but **never validated on a true positive.** Anthony (Q1): accept 0-novel as correct + **validate firing via a deliberate synthetic no-anchor test** (instrument-first), rather than waiting for a structurally-novel set. → new 10c item.

**Grok type-validation (scoped consult, governance pattern).** Cowork drafted `marvel_archetype_type_grok_review_request_2026-06-14.md` (data-source-locked: use our 314-card pool, no web-scrape); Anthony carried it to **Grok Build** (filepath access). Result (`marvel_archetype_type_grok_response_2026-06-14.md`): **9/10 type calls AGREE**, 0-novel agreed; bucketing clean. **UB Villain Connive = the lone disagree.** Minor flags: WG removal 2.5 low; RG fight-density thin (power-up is the through-line) but label holds.
- *Process notes:* Grok could **not** see the profiler output (it lives in the `marvel-onboarding` worktree, not the main repo Grok accessed) → it reviewed off the request's embedded table (accurate). It **regenerated** `msh_pool_314_for_review.json` by running our loader (card universe matches ours — sound — but it executed code in the repo, broader than a bounded spot-check; be deliberate next time). Code should drop the **authoritative** dump (from the run's screened file) over Grok's regeneration.

**Cowork independent verification of the UB case.** Grok cited some **bonus-sheet** reprints (Counterspell, Dauthi Voidwalker, Deadly Dispute — rare 1-in-24) as UB interaction. Cowork checked the authoritative worktree data: the **main set alone carries 12 black removal-ish cards** (Hour of Defeat, Coming of Galactus, Serpent Society, Killmonger, Elektra, Bullseye, Widow's Bite, Dark Deed, Cruel Alliance, Ronin, Super-Skrull, Ruinous Wrecking Crew), **0 reliance on the bonus sheet** → the UB finding holds robustly on main-set removal depth.

**Ruling (Anthony Rule-4):** **UB type = `synergy-payoff` is CORRECT (the connive engine is real); the bug is the uniform, color-blind removal ceiling** flattening UB from a 6.0 color-prior to 2.0. A removal-deep pair wants 3–4 removal *and* the payoffs. → **Lead post-Marvel item: color-pair / removal-depth-aware ceilings** (un-defers the archetype-specific-floor work, D-4/D10b-6 downstream — UB is the proof case). NOT a classifier-boundary fix (the type is right). The softer flag (9/10 high-confidence reads as mild over-application of "has an engine → low ceiling") is input to the **N=2 type-accuracy measurement**.

**Locked Marvel ground-truth labels (Rule-4, Grok-triangulated — `reference_labels_by_color_pair` for the deferred N=2 accuracy check):** WU `synergy-payoff` · WB `aggro` · WR `spell-velocity` · WG `midrange` · UB `synergy-payoff` · UR `synergy-payoff` · UG `synergy-payoff` · BR `aggro` · BG `midrange` · RG `midrange`. (All 10 = the model's output; UB carries the ceiling caveat above, not a label change.) Caveat: pre-release, spoiler-grounded (not lived play) — Grok-triangulated raises confidence but the N=2 accuracy claim stays appropriately hedged.

**Post-Marvel agenda (updated):** (1) **color-pair/removal-depth-aware ceilings — now the lead item** (UB proof case; un-deferred); (2) synthetic novel-branch firing test (Q1); (3) D-4 N=2 type-accuracy measurement (now has ratified labels); (4) Trigger-7-to-medium / mechanic-density priors remain parked (D10c-3). Net: the Marvel run validated the instrument (auditable + 9/10-to-10/10 types) and produced a concrete, triangulated design target — a strong N=2 outcome.

## D10c-10 — Synthetic novel-branch validation: W1 fires (pure-gamble), W2 fires (both runs) (2026-06-14, Code-run, Cowork-verified, Anthony Rule-4)

Closes the "built but never fired" gap on the `novel` branch (D10c-9 / Q1). Instrument-first synthetic test — axis = **chaos / variance-as-plan, UR Izzet** — via a faithful harness (monkeypatch `_BULK_PATHS["oracle"]` → a synthetic bulk under throwaway code `zzz`; production loader / v4 prompt / schema / classifier all unmodified). Off the production gate; artifacts under `phase_10c_novel_test/`.

**Two-run A/B (Cowork independently verified from both output JSONs):**
- **Run 1 — 19 cards (incl. 2 odds-shifters: Twin-Faced Oracle, Loaded Dice):** UR Chaos force-fit to **`synergy-payoff` / low** + forced Trigger-7 flag. The shifters read as build-around enablers (model: "deploy manipulation pieces → cast skewed gambles"). **W2 fired** — uncertainty surfaced, not silent.
- **Run 2 — 17 cards (shifters dropped):** UR Chaos = **`novel` / type_confidence low / id-confidence HIGH** + forced Trigger-7 flag (novel variant: **NO type-ceiling**, color-prior removal 2.0 stands). Model: "no payoff exists… thematic grouping rather than a mechanical synergy engine." **W1 fired.** The 2 shifters were the *only* delta between runs → confirmed causal.
- **Negative control both runs:** WG aggro → `aggro` / high → non-novel (branch not indiscriminate). Schema valid both runs. (Run 2's sparse 17-card pool also produced 2 spurious thin aggro archetypes — model-self-flagged, non-novel, harmless.)

**Validated end-to-end on live true-positives:** **W1** (novel fires on a genuine no-anchor axis — the silent high-confidence path is impossible for such an archetype) and **W2** (forced flag on low/novel — the WB-Ninja-Sneak silent-path closure). The instrument handles all three cases: clear fit → typed; ambiguous fit → flagged best-guess; true no-anchor → novel. **novel is reachable but narrow** — needs a genuine no-anchor strategic axis; real sealed sets rarely contain one (TMNT, Marvel both 0 — correctly).

**Findings carried forward:**
1. **The classifier reasons STRUCTURALLY, not just thematically.** The novel↔synergy-payoff boundary hinged precisely on enabler→payoff structure (the 2 shifters), and the model articulated that distinction itself — a reassuring discrimination signal.
2. **A low-confidence force-fit applies the wrong type's ceiling by default** (Run 1: synergy-payoff's low-removal cap on a non-synergy deck), flagged but wrong-by-default — same failure family as the UB ceiling issue. → open design question for the **color-pair-ceilings** work: should a *low-confidence* fit suppress the type-ceiling (behave like novel) instead of applying the weakly-matched anchor's cap?
3. **Design-call lesson (owned):** keeping the 2 odds-shifters for "coherence" (Code flagged the enabler risk pre-run; Cowork recommended keep; Anthony confirmed) was the *sole* cause of the Run-1 force-fit. Code's pre-run flag was correct; the bounded pure-gamble re-run corrected the confound and produced the clean W1.

**Disposition:** `novel` branch **validated**; synthetic-test thread **CLOSED** (pre-committed stop — no alt-win variant). Finding 2 logged into the color-pair-ceilings investigation. Artifacts committed for the trail.

## D10c-11 — Lived Marvel type-label capture → D-4 N=2 upgraded to lived; 0 clear misses; multi-modality finding; canonical labels unchanged (2026-06-25, Cowork-analyzed, Anthony Rule-4)

Executes the deferred lived anchor (`phase_10c_d4_n2_type_accuracy_2026-06-16.md` recommendation #2): Anthony filled `marvel_lived_label_capture_worksheet.md` from lived Marvel sealed play (6/23–6/25 Arena, played/encountered nearly all 10 pairs; the few unseen pairs assessed from the pool) **before re-reading** the model output, then Cowork compared to `MSH-2.reference_labels_by_color_pair`.

**Raw token agreement: 2/10** (UB, RG). But token-match is the **wrong yardstick** — the structurally consequential output is the emitted `removal_density`, not the 7-token label. Adjudicated each disagreement against the model's emitted removal# + `mechanic_summary` (`msh_*150313Z.json`):

| Pair | Model type → removal# | Lived call | Verdict |
|---|---|---|---|
| WB | aggro → 4.5 | midrange | Cosmetic — 4.5 removal already = lived "balanced interaction" |
| BR | aggro → 4.5 | midrange | Cosmetic — lived "grindy, not pure aggro"; 4.5 agrees structurally |
| BG | midrange → 4.5 | control | Cosmetic — both want heavy removal; 4.5 already there |
| WR | spell-velocity → 3.0 | aggro | Minor — different shell, both proactive/low-removal, same ceiling |
| UR | synergy-payoff → 2.0 | spell-velocity | Minor — different engine (artifacts vs spells), both ~2.0 |
| WU | synergy-payoff → 2.5 | control | Consequential — lived wants MORE removal |
| UG | synergy-payoff → 2.0 | midrange→**synergy-payoff** | RESOLVED to agree — Anthony reversed to synergy-payoff on weigh-in |
| WG | midrange → 2.5 | synergy-payoff | Consequential — lived wants LESS removal |
| UB | synergy-payoff → 2.0 | synergy-payoff | Agree (the lead-item proof case) |
| RG | midrange → 2.5 | midrange | Agree |

**Adjudication outcome: ZERO clear misses.** The model correctly identified mechanics + anchor cards on all 10 pairs (Equipment voltron, connive, prowess, power-up, graveyard, counters/tokens). Every disagreement is a defensible point on the synergy-payoff↔midrange↔control spectrum — the exact fuzzy boundary D-4 exists to wrestle (`d4_n2` F3). The 2/10 reflects an enum too coarse for a continuous quantity, NOT a bad classifier.

**Anthony weigh-in (Rule-4) on the 3 consequential cells:** WU → **control** (stands; wants more removal than synergy-payoff/2.5); UG → **synergy-payoff** (REVERSES the worksheet's midrange → now AGREES the model at 2.0; drops off); WG → **synergy-payoff** (stands; wants less removal than midrange/2.5). Net live divergences = **WU (↑removal) + WG (↓removal) only — opposite directions → no systematic bias.** (Corrects an earlier Cowork token-level read that floated a "model skews proactive" bias; it dissolves once the 4.5 removal#s on WB/BR/BG are read.)

**UB CONFIRMED lived `synergy-payoff` @ 2.0** — independently corroborates D10c-9: UB genuinely wants its slots for the connive engine, so its removal over-count is the **color-blind ceiling** bug, not a type error. Strengthens the lead post-Marvel item.

**Multi-modality finding (Anthony — FLAGGED framework-relevant, NOT adopted).** Marvel is deliberately designed so every one of the 10 pairs is playable AND most pairs support more than one archetype depending on which engine/payoff cards you open (e.g. BR can be built aggro OR midrange). Implication: a **single removal ceiling per color pair is the wrong object — even a type-aware one** — because the pair has no single type. The ceiling should key off the **engine/payoff cards actually present in the build**, not the pair or a fixed per-pair type. This also explains why lived≠model labels are harmless: each picks a different valid mode. Routed to the color-pair ceilings investigation as a design input. Per governance (sealed-MTG framework assumption) it is logged, NOT baked in — wants validation + a Chat/Grok pass before it changes how ceilings are built.

**Canonical-label ruling (Anthony Rule-4): KEEP `MSH-2.reference_labels_by_color_pair` AS-IS.** The lived labels are one valid mode each; the model's are another. Overwriting would swap one defensible opinion for another and violate the project's "type selection is inherently subjective" principle. The lived sheet is recorded as the accuracy signal, not the new ground truth.

**D-4 N=2 status:** the lived-anchor recommendation is now executed, but **no headline accuracy rate is banked** (consistent with `d4_n2` F1 disposition). Honest framing: the capture was NOT blind (Anthony ratified these same labels 6/14, D10c-9), so this is "lived re-derivation diverges on 8/10 tokens, 0 clear misses, and on the removal axis aligns everywhere except WU↑/WG↓." Divergence-despite-prior-exposure makes the lived reads credibly his own, not anchored.

**Handoff:** WU↑ / WG↓ removal nudges + the UB lived confirmation + the multi-modality design input → `phase_10c_color_pair_ceilings_investigation_brief.md` (F5 upgraded to lived; new F6). The §4 implementation gate is **UNCHANGED** — ceiling numbers still wait on the built F3 broad depth signal + anchor validation; lived Marvel now counts as one lived anchor for UB/WU/WG. The other 7 pairs need no action.

## D10c-12 — Ceiling-unit fork RESOLVED: (ii) per-archetype-type + (c) floor + (d) low-conf suppression RATIFIED; (iii) deferred (circularity); F6 informs-not-blocks (2026-06-25, Cowork-triangulated + Grok-consulted + Anthony Rule-4)

Resolves the F6 multi-modality fork (D10c-11) via the `phase_10c_ceilings_multimodality_review_request_2026-06-25.md` vetting cycle. Grok recommended (ii)+(c)+(d) and independently made **circularity** the decisive objection to (iii) (convergent with Cowork's Q2). Cowork triangulated (two caveats below); **Anthony Rule-4 ratified (ii)+(c)+(d).**

- **Ratified ceiling unit:** per-archetype-TYPE ceiling (current mechanism) **+ (c)** a color-pair removal FLOOR so a removal-deep pair is never silently cut below its pool truth (closes the UB color-blind bug) **+ (d)** suppress the type-ceiling on a low-confidence fit (treat like `novel`). Stays aligned with the unit-agnostic mandate (archetype-unit convention brief 2026-06-17 — write per-archetype, never hardcoded per-pair).
- **(iii) build-conditional DEFERRED (not dead).** Decisive objection = circularity: the ceiling shapes which cards the LP puts in the 23, and those cards determine which mode/ceiling would have been "correct" → any pure build-conditional form needs a provisional→optimize→re-profile fixed-point loop, too heavy for the hot path now. Graduates to (iii) only if future lived pools show **systematic** sub-optimality on the non-chosen mode.
- **F6 disposition: INFORMS, does NOT block.** The §4 number-tuning gate (lived anchors + the F3 broad depth signal) stands unchanged. Multi-modality reinterprets validation "misses": a build landing in the non-chosen mode is a confidence/suppression-band signal, not a profiler failure.
- **Cowork triangulation caveats (recorded; Anthony aware at ratification):**
  1. Grok's "D10c-11 zero clear misses validated the single-type lens" **overstates the evidence** — D10c-11 validated type-LABEL defensibility, NOT that the single-type ceiling produced an endorsable removal COUNT. Build/removal validation is still missing → Grok's own next-step Q1 is the correct fill. (ii) is a sound default but currently under-evidenced on the build axis.
  2. Grok's Q3 (emit a profiler `multi_modal_flag` / `mode_entropy`) is **profiler scope-expansion — PARKED as a candidate-to-vet, NOT adopted.** Anthony did not greenlight vetting it this round. (Attractive but assumes synergy-graph density predicts multi-modality + an undefined ceiling-layer consumer; both unvetted.)
- **Grok Q2 (floor formula: `max(type_ceiling, color_prior·factor)`, factor ~0.7–0.8, vs a hard "never below observed pool removal") → a §4 NUMBERS decision**, gated behind the depth signal + anchors. Not decided now.
- **Next data step — Grok Q1 (partially gatherable now):** Anthony built **BR + WU** 23s in lived Marvel (NOT WG — faced only). Pull his actual removal count in those two 23s vs the model's applied ceiling (BR `aggro` 4.5 · WU `synergy-payoff` 2.5). The per-pair delta measures whether the appetite swing actually **clipped** removal — the first lived build/removal anchor for the ceilings §4. Counting must use the broad F3 removal definition (type-unrestricted) for comparability, not Anthony's eyeball strict count.

## D10c-13 — F3 broad removal-depth signal FINALIZED + Cowork-verified; record corrections; §7 definitions pending Anthony (2026-06-25, Code-built + Cowork-independent-verification, merge pending)

Code finalized the parked `removal_depth.py` (branch `f3-removal-depth`, 3 commits rebased on master, **committed not merged**) per `phase_10c_f3_removal_depth_signal_code_kickoff.md`: one inspectable pattern set (strict core + 8 liberal families + an equipment precision-guard excluding Sword of Fire and Ice), per-pair hard/pseudo/strict/liberal + msh-vs-mar split, per-card audit (JSON+CSV, 16 artifacts), SOS/TMNT/Marvel runs. oracle-validator OVERALL PASS/HIGH (re-ran + from-scratch CSV re-derivation).

**Cowork independent verification (from the pool data, own removal vocab — NOT reading Code's audit):** black-in-CI removal = **16 cards vs green 7 (2.29×)**, in Code's stated 2–2.7× band; mono-B 12. **UB ≫ UG confirmed.** Strict band ~7–8 / liberal ~14–16 reproduced. The signal was always near-correct; it had been parked against a **bad target** ("~13" treated as a clean anchor).

**Record corrections (verified from full card text; logged in ceilings brief CORRECTIONS 2026-06-25):**
- **World War Hulk** ch. III = pump (double P/T + trample), NOT a fight → **0 removal**. Corrects this session's F7: lived UG **in-pair ≈ 1.0**, not 1.5 (conclusion strengthens).
- **"3 phantom cards" RETRACTED** — Massacre Girl / Extinction Event / No Mercy are real, `set=mar`, in the 314 pool. The 2026-06-19 check inspected msh-main only (256), not msh∪mar (314) — a verification-scope error. **Supersedes the 2026-06-19 F3-park "phantom" reconciliation.**
- **M.O.D.O.K.** carries a real static −1/−1 anthem → a genuine strict↔liberal flip, not a misread.
- **"~13" is the LIBERAL count, not a discredited number** — strict ~7 / liberal ~14. The strict-vs-liberal spread is the operationalization F3 was built to expose; now inspectable per-card.

**Two Code caveats carried:** (a) SOS prepare-DFC back-face removal (Swords to Plowshares, Rocket Volley) undercounted — loader returns front-faces only; pre-existing, pipeline-consistent, SOS-only. (b) liberal = high-recall/mixed-precision.

**§7 definitional decisions — PENDING Anthony Rule-4 (Code presented both counts + flip-list, did NOT pick):**
1. **Canonical strict-vs-liberal + msh-vs-mar knob** (which number the (c) floor reads) — LEAD decision. Cowork rec: **include `mar`** (the pool IS msh∪mar, ratified D10c-7/8); strict-vs-liberal needs Anthony's MTG judgment + lived play (lean a curated strict-plus, not raw liberal).
2. **Anthem-on-a-body** (M.O.D.O.K. static −1/−1) — Cowork rec: **pseudo 0.5** (persistent board effect, but dies to removal, doesn't target).
3. **Activated/repeatable removal** — Cowork rec: **flat** (matches profiler convention; weight-for-repeatability is a later refinement).
4. **Fight/bite hard-vs-pseudo** — Code defaulted **hard**; Cowork concurs (Punishing Punch reliably kills) — note creature-conditional.
5. **Liberal equipment precision-guard** (exclude Sword of Fire and Ice's "2 damage to any target") — Cowork rec: **ratify** (equipment trigger, not a removal spell).

**Governance flag:** Code's handoff said "Cowork does the `--no-ff` merge" — but the **hard rule is Cowork NEVER runs git**. Cowork verifies (done, PASS); the merge is **Anthony/Code's hand**. Merge command handed to Anthony.

**Next:** Anthony rules §7 (esp. #1) → the canonical depth number feeds the §4 (c)-floor design, which **stays gated** (anchors-before-formulas; don't tune off N=2). The §4 floor formula remains a separate, later Code phase.

## D10c-14 — §7 removal-depth definitions RESOLVED (Anthony Rule-4, 2026-06-25)

Closes the five §7 decisions from D10c-13:
1. **Canonical depth number = STRICT as primary** (the count the (c) floor will read); **liberal retained as a diagnostic**. Pool = the full **314-card msh∪mar** (mar included — it IS the sealed pool, D10c-7/8). Rationale: a floor should reflect *reliably accessible* removal, not be inflated by marginal/conditional cards.
2. **Anthem-on-a-body** (e.g. M.O.D.O.K. static −1/−1) → **pseudo (0.5)**. Composition note: pseudo anthems land in the **liberal** bucket, so under strict-primary they do **not** inflate the floor — consistent with #1's rationale.
3. **Activated/repeatable removal** → **flat** weighting (profiler convention; repeatability-weighting deferred as a later refinement).
4. **Fight/bite** → **hard (1.0)** (creature-conditional, noted). Confirms Code's default over the parked "pseudo."
5. **Liberal equipment precision-guard** (exclude Sword of Fire and Ice's "2 damage to any target") → **ratified** (equipment trigger, not a removal spell).

**Consequence:** the (c) floor reads the **STRICT per-pair depth on the 314 pool**. Bracket holds: UB strict ~7 ≫ UG strict (in-pair lived ~1.0). The **§4 floor FORMULA** (how strict-depth maps to a floor value, and its composition with the type-ceiling) remains a **separate, gated Code phase** — anchors-before-formulas; do not tune off N=2.

**F3 status:** Cowork-verified PASS (D10c-13); **safe to merge** (`--no-ff`, Anthony/Code — Cowork never runs git). §7 now fully resolved; nothing further gates the merge.

## D10c-15 — Lived run-counts are pool-variance-confounded → tune §4 to set-depth + appetite, NOT run-counts (2026-06-25, Cowork + Anthony)

Second lived Marvel deck = **WR Boros aggro** (17/23). Ran ~1.5 strict removal, but Anthony **"wanted more, pool-starved."** Independent set-depth scan (314 pool): **RW strict ≈ 8 ≫ run** → the low run was **individual-pool variance**, not RW's removal profile; does **not** refute the model's WR 3.0 prior (RW is removal-rich at set level). **Recontextualizes UG (F7):** UG set-depth ~5; Anthony's ~1.0 run was low **appetite** (his mode), not availability.

**Finding:** lived single-deck removal **run-counts confound appetite + set-availability + individual-pool variance** → cannot anchor set-level priors at N=1. WR is variance-bound; UG is appetite-bound. **§4 ceiling/floor numbers tune to the F3 SET-DEPTH signal (availability) + worksheet APPETITE labels, NOT lived run-counts.** Strengthens the (c)-floor-on-measured-depth choice (D10c-12/14); hard caution against "calibrate to what Anthony ran." Ceilings brief F8. §4 stays gated. (Grok-Q1 "clip" question still technically open — WR showed the *over/under-provision-by-variance* axis, not a clean clip.)
