# Steering Session — 2026-08-15 — Decisions

**Surface:** Cowork (PM role + Chat-role hat for brief drafting). **Tiebreaker:** Anthony (Rule 4).
**Trigger:** first session since 2026-08-06. HOB released 2026-08-14; Anthony played several drafts + sealed events.

---

## §0 State verified at session start (not inherited from memory)

Read directly from `C:\dev\the-oracle-mtg` and `price_history.sqlite` (read-only), per the standing "verify the committed artifact, not the reported claim" rule:

- Last repo activity **2026-08-06**. Nine days idle.
- `hob_prereg_2026-08-06.md` — **STATUS: SCAFFOLD, all `«FILL»` slots empty, untracked, never committed.**
- Price archive **alive**: continuous 2026-08-06 → 2026-08-15, single missing day 08-12 (inside the ratified 3-day tolerance). Max `snapshot_date` 2026-08-15, 38,626 rows. `t0` = 08-06 confirmed pre-prerelease.
- HOB present in the archive at 188 rows (vs ~180 nonland / 193 unique expected).
- Bulk (`oracle_cards.json`, `default-cards.json`) dated 2026-08-06.

**The lock deadline was missed.** Prerelease ran Aug 7–13, release Aug 14. The "commit before the drop can move old-card prices" property is gone for the first wave.

---

## §1 Measurements taken before any curation (Cowork, read-only)

Recorded so contamination is on the record rather than in someone's head. Proxy caveat: over all paired cards with non-NULL `usd` < $3.00, **not** the frozen §A universe.

| Window | Paired n | Hit @ REL≥100% ∧ ABS≥$0.25 |
|---|---|---|
| Pre-HOB 12d (07-16 → 07-28) | 28,620 | 0.077% |
| Pre-HOB 21d (07-16 → 08-06) | 28,548 | **0.137%** |
| Post-drop 9d (08-06 → 08-15) | 28,688 | 0.087% |

- **M1:** the broad post-drop revival wave has **not** fired — aggregate hit rate is at null level.
- **M2 (defect found):** the 21-day null is ~**1.8×** the 12-day null. The superseded scaffold proposed freezing thresholds against the 12-day window while running a 21-day horizon — **anti-conservative**. The null window must match the test horizon.
- **M3:** 97 cheap non-HOB cards already cleared 50%∧$0.25 in 08-06 → 08-15; 25 cleared 100%∧$0.25. Largest include Prime Speaker Vannifar (+757%), Knucklebone Witch (+417%), Magda the Hoardmaster (+135%), Krenko Mob Boss (+70%), Quirion Ranger (+70%) — Elf/Goblin/Dwarf, HOB's guild tribes. **Causation not established**; the claim is only "already moved."
- **M4:** a `p0` floor **raises** `nullHit` (0.137% → 0.406% at `p0 ≥ $0.50`), because the joint bar mechanically excludes anything under $0.25 at `t0`. The floor must be chosen deliberately, not inherited.

---

## §2 Decisions (Anthony, this session)

**D-2026-08-15-1 — HOB PPR forward test: RE-ANCHOR AND LOCK CLEAN.**
New `t0` = 2026-08-15, `t1` = 2026-09-05 (21 days). Tests the post-release Standard-settling wave, which M1 shows has not run. The spoiler/prerelease wave is written off as contaminated and is **not** scored. Artifact: `hob_prereg_2026-08-15.md` (supersedes the 08-06 scaffold).
*Rejected:* scoring the original 08-06 → 08-27 window as a contaminated secondary readout; abandoning HOB entirely for Reality Fracture.
*Consequences:* mandatory §B-excl exclusion rule (the 97 already-moved cards are barred from the watchlist and seed the B-obvious basket); the honesty clause travels with every readout — this is a **weaker** test than the original design, measuring the second wave only.

**D-2026-08-15-2 — Two-commit lock sequence.**
The corruptible artifact is the **watchlist** (hindsight rewrites it); thresholds are not corruptible provided they derive from pre-`t0` data and freeze before `t1` exists. Therefore Commit 1 = §A + §B + §C, today. Commit 2 = §D thresholds from the Code 21-day power table, within days and hard-deadlined before 2026-09-05. **Commit 2 must not delay Commit 1.**

**D-2026-08-15-3 — Sealed: run the set-classification recipe, then Rule-4 the reopen.**
HOB's claimed guild/mechanic structure (WU Humans · WR Dwarves+Storied · GU Elves+landfall · RB Goblins+Amass · BG Ferocious) makes it a candidate for reopen-trigger #2. Artifact: `hob_set_classification_brief_2026-08-15.md`.
*Cowork flag on record:* the classification **alone is circular** — a guild-mapped set makes the taxonomy fit better without lifting the taxonomy-bound 22% ceiling. The brief therefore pre-registers a numeric engine-capture margin (Anthony sets it before the run) and makes **HOB pool capture** a step-5 dependency. Sequencing recommendation: classification + pool capture now, Rule-4 call after the PPR lock.

**D-2026-08-15-4 — Track B (HOB profiler onboarding): DEFER.**
Pool-completeness gate looks cleared (188 rows vs ~180/193 expected), but nothing downstream consumes profiler output yet and the run costs ~$6 + ~30 min edit pass. Not time-critical; the PPR lock is.

---

## §3 Cowork recommendation on record (not yet decided)

**Promote the snapshotter liveness monitor from "medium priority / non-blocking" to a dependency of the pre-registration.** It is scoped but never built (`snapshotter_liveness_monitor_brief_2026-08-06.md`, `f1dd26b`). The snapshotter died silently for nine permanently-lost days on ~07-28, was found only because the Hobbit run-sheet forced a look, and the automated backup *masked* it by faithfully re-archiving a frozen DB. That failure has already cost one pre-registration window. A recurrence between 08-15 and 09-05 destroys this run; a recurrence around Reality Fracture (Oct 2) destroys the decisive one. Cost to build: hours. Cost of not building: a whole test window, already paid once.

Three Rule-4 opens carry forward with Cowork recommendations: alarm channel → **email-on-alarm primary** (a scheduler exit code or sentinel file repeats the must-go-look flaw that just failed); staleness threshold → **1 day** (unrecoverable-loss vs trivial-false-alarm asymmetry); row-count floor → **relative** (today < 90% of trailing-7-day median), never a hard constant.

---

## §4 Artifacts produced this session

| File | Purpose | Owner next |
|---|---|---|
| `hob_prereg_2026-08-15.md` | Re-anchored pre-registration, supersedes 08-06 scaffold | Anthony fills §A/§B/§C → Code commits |
| `hob_watchlist_curation_worksheet_2026-08-15.md` | The set/card evaluation template; play-experience extraction | **Anthony — the only thing blocking Commit 1** |
| `hob_prereg_code_kickoff_2026-08-15.md` | R1 exclusion artifact, R2 21-day power table, R3 B-reprint list, R4 liveness monitor | Claude Code |
| `hob_set_classification_brief_2026-08-15.md` | Sealed reopen-trigger #2 test, with pre-registered margin | Anthony / Code |
| `steering_2026-08-15_decisions.md` | This record | — |

**Governance note:** all five are Cowork-authored planning artifacts, written to the repo working tree. **Cowork ran no git.** Committing is Anthony's or Code's.
