# Steering Decisions — 2026-08-27

**Session:** Cowork (PM role + Chat-role analysis hat) · **Present:** Anthony (Rule-4)
**Context:** first working session after ~6 weeks low activity. State assessment → HOB rescue decision → R1/R2/Section-C runs → liveness-monitor kickoff → strategic go/no-go → commit backlog.

> **AMENDED after the `e849f4b` commit.** D-2026-08-27-3 was materially wrong as first written and is corrected below; D-6 and D-7 were added from Code's commit-backlog report. The original text is preserved in git history at `e849f4b`.

---

## D-2026-08-27-1 — HOB run: RESCUE, at a re-specified bar

**Decision (Anthony).** The HOB forward test is rescued rather than written off, but **not at the originally specified bar**. §D thresholds are re-specified per `hob_power_table_and_bar_recommendation_2026-08-27.md` §4.

**Evidence that forced the re-spec.** At the provisional `100% ∧ $0.25` bar with N=15, a watchlist carrying a genuine **20× edge returns zero hits 61.6% of the time** over the 21-day horizon. The modal outcome of the 09-05 readout, under a *true* thesis, was an uninterpretable null.

**Ruling on the tempting fix.** Dropping to `25% ∧ $0.10` — the only bar with resolution at N=15 — is **rejected**. A card moving $0.40 → $0.50 clears it and is economically meaningless; buying statistical cleanliness by measuring an untradeable move is self-deception. **The binding constraint is N, not the bar, and N is cheap** (Section C generation is mechanical).

**Re-spec:**

| | Bar | N | Role |
|---|---|---|---|
| Primary | `50% ∧ $0.25`, `p0` ≥ $0.50 | ≈ 50 | The verdict bar. 80% power at ~5× lift. |
| Secondary | `25% ∧ $0.10` | same list | Directional readout. Never the verdict. |
| Descriptive | `100% ∧ $0.25` | same list | Pre-registered as **underpowered**; reported descriptively, no verdict either way. |

**New mechanical selection rule for §B:** `p0` ≥ $0.50. The `p0`-floor inversion is large and mechanical (100%∧$0.25: 0.159% unfloored → 0.490% at `p0` ≥ $0.50) — a joint REL∧ABS bar excludes anything too cheap to clear the ABS leg. A $0.12 card must more than triple to clear the primary bar. **Sub-$0.50 candidates are excluded by rule, not by taste.**

**Honesty clause, updated.** HOB is now a **protocol rehearsal, not a verdict-producing run**: 12 of 21 days elapsed with no market-wide wave, and the watchlist will be assembled with post-`t0` movement visible. HOB remains non-kill-eligible. **Reality Fracture (Oct 2) is decisive.**

---

## D-2026-08-27-2 — Liveness monitor: three Rule-4 opens RATIFIED

**Decision (Anthony).** All three open questions from `snapshotter_liveness_monitor_brief_2026-08-06.md` §3 are ratified as Cowork recommended:

| Open | Ratified |
|---|---|
| Alarm channel | **Email-on-alarm primary**, sentinel file secondary |
| Staleness threshold | **1 day** |
| Row-count floor | **Relative** — today < 90% of trailing-7-day median (promoted from "defer to v2") |

**Consequence.** `snapshotter_liveness_monitor_code_kickoff_2026-08-27.md` is **unblocked** and may go to Code. The monitor is promoted from "medium priority / non-blocking" to a **dependency of the Reality Fracture pre-registration**.

**Design hole added by Cowork during drafting (in scope for the build).** A monitor on this host cannot alarm about this host being down — when the machine is off, job and monitor are both off. Measured evidence: `08-26` is missing from the archive purely because the PC was off. A 1-day threshold therefore fires on every overnight shutdown, which is the alarm-fatigue path — and alarm fatigue converts a silent failure into an ignored one, which is worse. **Required mitigation:** record a monitor heartbeat and classify `HOST_DOWN` (gap covered by a matching heartbeat gap → informational) vs `JOB_BROKEN` (heartbeats continuous across the gap → loud). Only `JOB_BROKEN` escalates.

---

## D-2026-08-27-3 — Bulk-iterator OOM — **AMENDED**, and now on the HOB critical path

> **Correction.** As first written this entry described the defect as living in committed code. It does not. Code's commit-backlog triage caught the error and Cowork verified it directly from the file. The corrected finding is worse, not better.

**What is actually true.** `ppr_power_table_run.py` was sitting **modified and uncommitted** in the working tree (+54/−16). Its `mtime` is **2026-08-06 15:27 UTC** — it is part of the **JSONL migration fix batch** and was written the same afternoon as `9fe6ce8`. Its siblings were committed, gate-verified and merged (`8d8b61c`); **this file's fix was left in the working tree and shipped nowhere for three weeks.**

**So the migration fix was landed incompletely** — and the incompleteness was invisible because the validator gate verifies committed artifacts against acceptance criteria, and nobody had asserted an acceptance criterion covering this file. This is a *new* variant of the standing anti-pattern: not "a quiet signal isn't a live one" but **"a merged fix isn't necessarily a complete one."**

**Both versions are broken, in different ways:**

| Version | Behaviour on the post-migration single-line 623 MB array |
|---|---|
| Committed `master` | pre-migration idiom → yields nothing / wrong result |
| Uncommitted working tree | line-stream yields nothing → falls through to whole-file `json.load` → **OOM-killed** |

Code's independent read is correct and matches Cowork's: the working-tree edit **"converts a silent empty result into a memory blow-up; it does not stream the single-line layout."** `revival_extractor._iter_bulk` — which the orphaned docstring cites as "the ratified migration-robust idiom" — **is committed and carries the same flaw.** The idiom was ratified without being tested against the layout it was written for.

**Critical-path consequence (this is the part that changes scheduling).** `ppr_power_table_run.py` **cannot produce R2 on any current version.** R2 blocks Commit 2 (thresholds), hard-deadlined before `t1` on 2026-09-05. Code would have hit the identical wall Cowork hit. The bar decision itself is *not* blocked — Cowork's read-only verification run produced the numbers by another route — but **the artifact of record under the validator gate is blocked until the iterator is fixed.**

**Ruling: fix the iterator before 09-05.** It moves from queued item #3 to HOB-blocking. Rationale: Reality Fracture needs the tool working regardless, the fix is small (Cowork's field-level regex projection did a full pass in **3.2 s**), and discovering its problems now beats discovering them on Oct 1.

**Do not treat the working-tree edit as a starting point** — re-derive it. P-4 applies: a unit test in the same commit, with teeth on a single-line-array fixture (assert > 0 objects yielded **and** bounded peak RSS). Cowork's verification helper is not production code and is not committed.

---

## D-2026-08-27-4 — Section A resolved from data, not recall

The HOB mechanic inventory discrepancy the worksheet left open is **settled mechanically** from `default-cards.json` (193 HOB oracle_ids). Recorded in `hob_section_a_resolution_2026-08-27.md`.

- **Ferocious is real** (6 keyword hits) — the worksheet's open "real, or imported from elsewhere?" is closed.
- **Landfall (9 cards) was missing from the worksheet's inventory entirely** — a top-4 mechanic by volume.
- **Hone is real but marginal** (2 cards) — cannot carry a revival axis; deprioritised.
- All five claimed gold pairs confirmed (BR 7 · UW 6 · BG 6 · RW 6 · GU 5).
- **Wolf (11) is a real tribe absent from the guild map.**

Anthony retains Section A's *"what it actually played like"* column and all of Section B — witness questions no card database can answer.

---

## D-2026-08-27-5 — Strategic assessment filed; the open Rule-4 call named

`oracle_go_no_go_assessment_2026-08-27.md` filed. Findings recorded, **decision not taken**:

- **Sealed** — do not resume. Ceiling mapped, cheap fixes falsified, and no user has yet said they would use it (friend Tier-1 still unanswered since June).
- **Revival detection** — leave down. Earned negative correctly recorded.
- **PPR forward test** — continue, conditional on the operating rhythm changing.
- **Named pattern:** the analytical discipline is excellent; the **operating cadence** is the failure point.

**Proposed pre-committed kill criterion (NOT yet ratified — carried to the next steering session):**

> Reality Fracture (Oct 2) is pre-registered on time and properly powered. If the watchlist fails to beat the §A null at `50% ∧ $0.25` (primary bar, N ≈ 50), the price-to-power thesis is put down like sealed was, and the archive continues only as a cheap standing asset.

**The Rule-4 call Cowork flags as most valuable and still unmade:** *what is a validated PPR scanner actually worth to Anthony* — personal tool vs. something others pay for.

---

## D-2026-08-27-6 — Commit backlog landed; four off-list files pending a Rule-4 call

**Three commits on `master`, pushed:** `cdcca0d` (08-15 package + PROJECT_STATE) → `418e2e6` (08-27 verification runs) → `e849f4b` (steering + assessment). 17 files, ~4,200 lines. Code verified from `git log --name-only` / `git ls-tree -r HEAD`, **not** `git status` (2026-06-19 lesson observed). `git check-ignore -v` returned exit 1 across all 16 targets — no force-add needed, no `.gitignore` bug. `revival_hob.json` **does not exist**, so no ignore call is required for it.

**Flag-and-stop worked.** Code was instructed to hard-stop on any `.py` modification and did, which is the only reason the orphaned migration fix (D-3) surfaced at all rather than being swept into a docs commit.

**Four files left untracked, pending Anthony (Rule-4).** All four are **external-consultation artifacts**, and `ai_tool_governance.md` requires external consultation to produce a durable artifact:

| File | Size | What |
|---|---|---|
| `oracle_external_review_summary_2026-07-19.md` | 24 KB | the summary that fed the Fable review → the 4 verified LP/parsing defects |
| `hob_card_list_for_grok_2026-08-06.md` | 52 KB | exactly what Grok was shown for HOB domain validation |
| `hob_revival_grok_review_request_2026-08-06.md` | 4.8 KB | the 08-06 review request |
| `make_hob_list.py` | 1.1 KB | one-shot generator for the Grok list |

**Cowork recommendation: commit all four.** These are the evidence trail for two external consultations whose outputs already changed the plan. Leaving them untracked is the same failure class as the uncommitted pre-registration — the vetting artifact exists but is not durable. `make_hob_list.py` is a `.py` file and so was correctly excluded from a docs-only sweep; it should go in its own small commit with a note that it is a one-shot generator, not pipeline code.

---

## D-2026-08-27-7 — `origin/master` had been stale for five weeks

Code reports `origin/master` was at **`a51e0cb`** (~2026-07-22) while local `HEAD` was at `638bd5d`. The push was a clean fast-forward, and the two are now identical at `e849f4b`.

**This is more serious than the docs backlog it was found alongside.** For five weeks the GitHub remote — designated in `oracle-project` skill as *"the cross-machine source of truth"* — **did not contain the Scryfall JSONL migration fix** (`9fe6ce8` → `8d8b61c`), the bulk-refresh record (`ce4a639`), or the liveness-monitor brief (`f1dd26b`). A local disk failure in that window would have lost the fix for the bug that killed the price snapshotter, on top of the nine days of price history already lost to it.

**Root cause is identical to every other finding today: pushes only happen when a session happens.** The `price_history.sqlite` archive has an automated two-tier backup (local SYSTEM task + Drive mirror). **The code has no equivalent** — its off-site copy depends entirely on a human remembering to push.

**Carried as an open item, not decided:** whether to automate a push (or at least a staleness alarm on `origin/master`). Cowork notes this is a natural second tripwire for the liveness monitor already briefed — same failure shape, same detection pattern, marginal extra cost.

---

## D-2026-08-27-11 — Commit 1: watchlist LOCKED at N=15, UNRANKED

**Decision (Anthony).** Lock now rather than widen further. `hob_prereg_2026-08-15.md` §B filled and locked 2026-08-27.

**Tranche 2 returned nothing.** 71 Equipment/Hone + Treasure candidates at identical filters → **1 keep → that keep failed §D** (Chainsaw, `dsk`, first paper printing 2024-09-27, 43 days inside the 2-year cutoff; `reprint: false`, so no earlier printing exists). **Net zero.** The age filter could not be applied at generation time — `default-cards.json` (623 MB) exceeds the file-transfer cap and the device shell was down — which is exactly the drop the tranche was over-generated (71, not 30) to absorb.

**N = 15.** Power at the primary bar: **34.7% at 5× lift**, 3 hits needed for p<0.05.

**UNRANKED, and precision@5 retired.** A conviction ranking produced on 08-27 would be formed with 12 days of post-`t0` movement visible, making it *more* hindsight-exposed than no ranking. `K = 15`, aggregate hit rate only. **This was Cowork's call, offered to Anthony for overrule.**

**The finding worth keeping — evergreen axes cannot produce revival.** Across 164 candidates Anthony cut 148, and the dominant reason was not *"no synergy"* but ***"this card already has a home"*** (*Commander voltron staple*, *Modern Hammer Time*, *NEO already had this home*, *that set already was the Treasure home*). Equipment payoffs have been continuously supported for twenty years, so HOB printing 12 Equipment cards revives nothing. **Revival requires a capability that was under-supported and is now supported.**

**The inverse is the working generator — the SUPPLY GAP.** HOB prints **14 Amass cards and zero proliferate**; **8 of the 15** locked entries are proliferate / counter-doubling effects filling that hole. This principle is **Anthony's, not the tool's** — the generator matched shared oracle text and produced 1,894 candidates of which the overwhelming majority were correctly cut. **Carry the supply-gap principle forward as the primary generator for Reality Fracture**, where it gets five weeks of runway instead of nine days.

---

## D-2026-08-27-12 — Oct 2 KILL CRITERION: RATIFIED

**Decision (Anthony, Rule 4).** Ratified in the form Cowork recommended — **a single properly-powered null kills the track**:

> If **Reality Fracture (Oct 2)** is pre-registered on time at **N ≥ 50 with ≥ 80% power**, and the watchlist **fails to beat the §A null at `50% ∧ $0.25`**, the price-to-power thesis is **put down like sealed was**, and the price archive continues only as a cheap standing asset.

**Why the power precondition is load-bearing.** It cuts both ways deliberately: an under-powered run counts as *no evidence in either direction*, so a weak run cannot be scored as a pass — and, critically, a **powered** null cannot afterwards be re-scoped into *"the test was weak."* That re-scoping is the exact mechanism by which this project has already lost two windows, and an unfalsifiable thesis is worth less than a falsified one.

**Rejected alternatives, on record:** requiring two consecutive powered nulls (defers any verdict into 2027 and keeps the archive and Anthony's attention committed throughout); and a null merely triggering a decision point (maximally exposed to the re-scoping pattern above).

**HOB remains non-kill-eligible** — it is a protocol rehearsal at 34.7% power. Nothing it returns on 09-05 bears on this criterion.

---

## D-2026-08-27-13 — Session close-out priority

**Rule applied:** *finish everything with a deadline first.* The diagnosed failure mode (D-5) is not sloppiness inside sessions but deadline-bound work slipping through the gaps **between** them — the mechanism that killed both prior pre-registration windows.

Ordering: merge `r2-reproducibility-and-bulk-sweep` (unblocks Commit 2 — `hob_power_table_21d_v3.txt` is not on master until then) → **Commit 2 §D thresholds before 09-05** → liveness monitor handed to Code **in parallel**, not after, since it costs Anthony one paste and has already slipped three weeks on "medium priority, non-blocking."

**Cowork will not draft §C/§D with placeholder figures ahead of the merge.** A pre-registration asserting numbers it cannot back is the same defect class as `archive_span_days: 4` (D-9). §C is fillable immediately post-merge: **B-reprint does not block the freeze** (derived from static printing history, uncorruptible by post-`t0` information, producible at readout); **B-obvious** seeds from the 97 already-moved cards; **B-random** is R=2000, K=15 at the committed seed.

---

## D-2026-08-27-14 — Kill criterion AMENDED: an unassemblable watchlist is itself the verdict

**Origin.** Cowork identified a logic defect in **D-2026-08-27-12**, ratified hours earlier and drafted by Cowork. Surfaced before it could do damage; the fix is ratified here.

**The defect.** D-12 fires only if Reality Fracture is *"pre-registered on time at N ≥ 50 with ≥ 80% power."* **Commit 1 demonstrated that assembling N ≥ 50 is the hard part** — two tranches, 164 candidates, a ~90% cut rate, final **N = 15**; N = 30 was unreachable, let alone 50.

If Reality Fracture also caps out near 15, **the antecedent never fires.** Nothing is put down, no verdict is ever reached, and the thesis survives indefinitely on *"the run wasn't properly powered."* That is exactly the unfalsifiability D-12 exists to prevent — the escape hatch was simply moved from the readout to the setup.

**Amendment (ratified, Anthony, Rule 4).** D-12 gains a second, independent trigger:

> **If N ≥ 50 cannot be assembled for Reality Fracture by the lock date** — using the supply-gap generator (D-11) and the same mispricing bar — **that is itself the verdict.** A thesis whose candidate space is too thin to test at an economically meaningful bar is not a tradeable edge. The track is put down on **insufficient testable surface**, not left open pending a larger list.

**Both directions now terminate:** too few *hits* is decisive, and too few *candidates* is decisive. There is no state in which the run simply defers.

**Guard against the obvious loophole:** N ≥ 50 must be reached at the **same** bar and the **same** mispricing standard used for HOB. Padding the list by relaxing the cull to clear a headcount converts the kill criterion into a formality — it would manufacture the antecedent rather than satisfy it.

**Reachability is genuinely uncertain, not hopeless — and that is the point of testing it early.** At the observed ~10% keep rate, N = 50 needs ~500 candidates through the tight filter; tranche 1 produced 201. Two reasons for cautious optimism: the **supply-gap generator selects for the property actually being tested** rather than for shared oracle-text vocabulary, so its keep rate should be far higher than the text-matcher's; and Reality Fracture is **in-universe rather than a licensed reskin**, so it may open more genuine capability gaps than HOB's largely evergreen mechanics did.

**Scheduling consequence:** build the supply-gap generator and run it against Reality Fracture spoilers **as they appear in September**, not in the final week. Whether N ≥ 50 is reachable must be known in early September — while there is still time to react — rather than discovered on Oct 1.

---

## D-2026-08-27-15 — Alarm channel SUPERSEDED: off-host cloud check replaces email

**Amends D-2026-08-27-2**, which ratified *"email-on-alarm as primary, sentinel file secondary"* earlier the same day. **The email channel is dropped.** No SMTP credential is configured, `--selftest-email` is not run, and `setx /M` Step 1 of the setup runbook is **skipped**.

**Decision (Anthony, Rule 4).** Anthony declined to create and store an SMTP app password. Reasonable on its own terms — a machine-level env var is readable by any local administrator, and it is one more credential to hold and revoke.

**The monitor is unaffected.** It runs without any mail configuration; alarms simply record `UNDELIVERABLE` and fall back to the sentinel. Step 2 (`schtasks /RU SYSTEM /ST 09:45`) needs no credential and is the only registration step required.

**Replacement channel — a daily OFF-HOST check.** A Cowork scheduled task (`trig_01PSxZ4nFRRM8oCnAhtpDKQY`, `30 14 * * *` UTC = **10:30 America/New_York**, bound to `ajp-desktop`, push notifications on) reads `price_archive_status.json` and the sentinel through the device bridge, **independently cross-checks `price_history.sqlite` itself** (max `snapshot_date`, staleness in days, newest-day row count vs the trailing-7 median), and reports. Healthy → one line. ALARM / exit 3 / `JOB_BROKEN` / status-file-disagrees-with-archive → escalated loudly.

**This is better than email, not merely equivalent, and for a specific reason.** D-2 recorded the design hole that *a monitor on the host cannot alarm about the host being down* — when the PC is off, job and monitor are both off. **A check that runs off the host does not have that blind spot.** "Could not reach `ajp-desktop`" is an observation the on-host monitor structurally cannot make, and the task is instructed never to report it as healthy.

It also applies the standing discipline to the monitor itself: it **verifies the archive, not only the monitor's report** — a status file claiming health is a *reported claim*, and D-3's lesson is that reported claims are not evidence of correctness. A disagreement between the two is flagged as a finding in its own right.

**Honest limits, recorded so they are not rediscovered:**
- It depends on the desktop app being connected when it fires; an unreachable machine yields *"no verdict"*, not a green light.
- It is one more moving part between the archive and Anthony, and it is itself unmonitored.
- **The two halves are now separately owned** — local detection (Code, in-repo, gate-tested) and off-host delivery (a Cowork scheduled task, outside the repo and outside `make verify-liveness`). The repo's gate cannot prove the alarm reaches anyone. If the channel is ever silently lost, nothing in the repo will notice — the same class of gap as an acceptance manifest that covers no criterion for a file (D-3).

**Standing check:** if no liveness report has arrived for several consecutive days, treat the *absence* of reports as suspicious rather than reassuring. A quiet channel is not a live one.

---

## D-2026-08-27-16 — Monitor registered; two silent gaps found; interior-gap blind spot recorded

**Registration complete (2026-08-28).** `OraclePriceLivenessCheck` registered as SYSTEM, `/RL HIGHEST`, 09:45 daily. First forced run returned **OK** in 0.19s: A/liveness FRESH (0d behind), A/row-floor ROWS_OK (38,626 rows = 100% of trailing median), B/backup BACKUP_PROGRESSING.

**SYSTEM requirement confirmed live, from both directions.** The `.bat` header asserted the interactive user cannot read the SYSTEM-owned `.gz` backups. Confirmed: the Cowork Linux mount gets `Permission denied` on every backup `.gz`, while the monitor running as SYSTEM read their exact byte sizes (91,621,711 vs 88,920,507). Tripwire B is functional only as SYSTEM. **Do not downgrade this task's account** — under a user account it alarms `BACKUP_UNREADABLE` daily, which trains the operator to ignore it.

**Full task inventory (was previously undocumented):**

| Task | Time | Script |
|---|---|---|
| `OraclePriceSnapshot` | 09:00 | `run_price_snapshot.bat` |
| `OraclePriceBackupLocal` | 09:15 | `do_local_backup.bat` |
| `OraclePriceBackupMirror` | 09:30 | `mirror_to_gdrive.bat` |
| `OraclePriceLivenessCheck` | 09:45 | `do_liveness_check.bat` |

All four now have **"Wake the computer to run this task"** and **"Run task as soon as possible after a scheduled start is missed"** enabled, and **"Enable All Tasks History"** was turned on machine-wide (it had been **disabled**, so no scheduler history exists for anything before 2026-08-28).

### FINDING — two silent single-day gaps, cause unknown

Independent audit of `price_history.sqlite` (not of the monitor's report) found **34 snapshot dates across a 44-day span; 10 days missing** in three runs:

- `2026-07-29 .. 2026-08-05` (8 days) — the known outage. Logged `ERROR during snapshot: 'download_uri'` ×8. **Ran and failed loudly.**
- `2026-08-12` (1 day) — **no log entry whatsoever.**
- `2026-08-26` (1 day) — **no log entry whatsoever.**

The snapshotter writes its first log line at 09:00:02 on start, so an absent line means **the process never started**, not that it started and failed. Cause is **not established**. The initial hypothesis (missed start on a sleeping desktop) is weakened by the creator's report that the machine does not sleep, and **scheduler history was disabled**, so the evidence needed to settle it was never recorded. Treat this as **open and unexplained**, not fixed.

Implied silent-failure rate: **~4.5% of days** (2 of 44 outside the known outage).

### BLIND SPOT — the monitor cannot see interior gaps

Every current tripwire is a **head-of-series** check: `MAX(snapshot_date)` staleness, newest-day row count, newest backup size. **A day that fails and is followed by a success leaves the head perfectly fresh, so interior holes are invisible by construction — permanently.** Neither Aug 12 nor Aug 26 would have been caught by the monitor as built. They were found only by an ad-hoc audit.

Second blind spot: row count is **constant at 38,626 every single day**, so A/row-floor is a **cliff detector, not a drift detector**. If the snapshotter ever rewrote stale prices for the same card set, row count would not move and every tripwire would stay green.

### Risk to Reality Fracture (2026-10-02)

Analysis tolerates a 3-day backward-only snap, so isolated holes are absorbed and neither gap invalidates existing work. The exposure is **correlated failures**: at ~4.5%/day an observation window will likely contain a hole, and **two adjacent holes breach the 3-day tolerance and silently drop cards from the panel** — a selection effect on a pre-registered result, with no alarm.

### Open items
1. **Interior-gap check** — add a missing-date-run tripwire to the monitor. Cheap query, closes the blind spot that hid both gaps. *Not yet built.*
2. **Diagnose Aug 12 / Aug 26** — System-log boot/uptime evidence may still exist even though scheduler history does not.
3. **`OraclePriceBackupMirror` is unwatched** — Tripwire B checks only local `.gz` backups, not the Drive mirror.
4. **Stale comment** in `do_liveness_check.bat` still instructs `setx /M` email setup, abandoned by D-15.
5. **D-15 and D-16 uncommitted.**

---

## D-2026-08-27-17 — Tripwire C (interior gaps) built; closes the blind spot from D-16

**Closes D-16 open item 1.** `check_interior_gaps()` added to `snapshotter_liveness_monitor.py`, wired into `run_checks`, reported as tripwire **`C/gaps`**. New CLI flag `--gap-window-days` (default 30). `make verify-liveness` passes: **7 new gate tests (C1-C7) and 10/10 mutations caught, including the new M10.**

**What it detects.** Missing calendar days strictly between the window start and the newest snapshot. Days *after* the newest belong to Tripwire A and are deliberately not counted (C7), so a stale archive still fires exactly one alarm rather than two.

**Escalation is deliberately narrow, and this is the central design decision.** Missed price days are **non-recoverable** — Scryfall serves only the current snapshot — so a gap is news exactly once. An alarm that fires every morning about a hole nobody can fill is how an operator learns to ignore the monitor, which is the *precise* failure that cost nine days in July. So:

- **New** gaps escalate; gaps already recorded in `liveness_state.json` (`known_gaps`) become a standing note in the OK headline. The information never disappears — only the escalation does (C4).
- Persisted **after** classification, same ordering rule as the heartbeat, so a run can never acknowledge a gap it has not yet reported.

**Each gap is classified against the heartbeat log**, which makes this diagnostic rather than a counter:

| Evidence | Class | Escalates? |
|---|---|---|
| Heartbeat present that day | `job_miss` — host was up at 09:45, snapshot absent anyway | **ALARM** |
| Heartbeat absent, inside heartbeat history | `host_down` — unrecoverable, nothing broken | no |
| Earlier than heartbeat history | `unverifiable` — we hold no record and refuse to guess | no |

`job_miss` is the **Aug-12 / Aug-26 signature** and the class this was built for. Claiming "host was down" about a day we have no record of would be inventing evidence; the monitor does not do that (C5).

**One escalation is cause-independent:** a missing **run** of `SNAP_TOLERANCE_DAYS` (3) or more alarms even when the cause was a benign host-down (C6), because it breaks the backward-only snap regardless of why it happened and silently drops cards from any run covering it. That is the Reality Fracture risk from D-16, now instrumented.

**Verified against the live archive (read-only, no state write).** Correctly found all three runs: `2026-07-30..08-05` (7 days, clipped by the 30-day window), `2026-08-12`, `2026-08-26` — all `unverifiable`, since heartbeat history began 2026-08-28.

**C3 is the teeth test:** on a fixture with one interior hole, A/liveness, A/row-floor and B/backup are all green and only C fires. If A or B ever catches an interior hole on its own, C3 starts failing and C is redundant.

**Expect one alarm on the next scheduled run.** The July run is new and exceeds tolerance, so 2026-08-29 09:45 will fire `GAP_RUN_EXCEEDS_TOLERANCE`, write the sentinel, and be picked up by the 10:30 off-host check. It self-acknowledges, so 08-30 goes quiet. **This is a free live end-to-end test of the whole alarm path** — sentinel, status file, off-host read, push — on a finding already understood. Treat a *silent* 08-29 as suspicious, not reassuring.

**Limits, recorded honestly:**
- Self-acknowledgment means an alarm raised while nobody is looking still clears itself. Mitigated only by the status JSON carrying the full `known_gaps` list every day, and by the off-host check reading it.
- The window ages gaps out: the July run leaves the 30-day window around 2026-09-04 and stops being counted at all.
- Still blind to a **content** failure — the same 38,626 rows rewritten with stale prices moves no count and trips nothing.

**Remaining open:** D-16 items 2-5 (diagnose Aug 12/26 from the System log, `OraclePriceBackupMirror` unwatched, stale `setx /M` comment, and D-15/16/17 uncommitted).
