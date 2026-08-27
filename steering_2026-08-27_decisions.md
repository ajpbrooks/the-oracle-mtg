# Steering Decisions — 2026-08-27

**Session:** Cowork (PM role + Chat-role analysis hat) · **Present:** Anthony (Rule-4)
**Context:** first working session after ~6 weeks low activity. State assessment → HOB rescue decision → R1/R2/Section-C runs → liveness-monitor kickoff → strategic go/no-go.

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

## D-2026-08-27-3 — New defect logged: bulk-iterator OOM (flag, not fix)

`ppr_power_table_run._iter_bulk_cards` **cannot run on the post-JSONL-migration bulk on a memory-constrained machine.** It line-streams first and falls back to a whole-file `json.load`; `default-cards.json` is now a **single 623 MB line**, so the line path yields zero objects and the fallback attempts to allocate the entire document → OOM-killed. `revival_extractor._iter_bulk` shares the idiom and the exposure.

**Second defect from the same migration, same class as the first:** a fallback that silently does the wrong thing instead of failing loudly.

**Not fixed in this session** — it touches production code and belongs to Code with a unit test in the same commit (P-4). Suggested teeth: assert the iterator yields > 0 objects on a single-line-array fixture, and assert peak RSS stays bounded.

**Workaround used for this session's runs** (field-level regex projection over object blobs, full pass 3.2 s) is **verification-only, not production code**, and is not committed.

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
- **Named pattern:** the analytical discipline is excellent; the **operating cadence** is the failure point. Two missed pre-reg deadlines, nine permanently lost days of data to a monitor still unbuilt three weeks after scoping, and 21 days with zero commits. The project's shape (time-boxed forward tests against external release dates) requires continuity; its rhythm (intense bursts separated by weeks) does not supply it.

**Proposed pre-committed kill criterion (NOT yet ratified — carried to the next steering session):**

> Reality Fracture (Oct 2) is pre-registered on time and properly powered. If the watchlist fails to beat the §A null at `50% ∧ $0.25` (primary bar, N ≈ 50), the price-to-power thesis is put down like sealed was, and the archive continues only as a cheap standing asset.

**The Rule-4 call Cowork flags as most valuable and still unmade:** *what is a validated PPR scanner actually worth to Anthony* — personal tool vs. something others pay for. Nothing in the repo answers it, and every downstream scope decision depends on it.

---

## Artifacts produced this session (all in repo root)

| File | What |
|---|---|
| `hob_power_table_and_bar_recommendation_2026-08-27.md` | R2 21-day null on the §A pool; bar re-spec; OOM defect §0 |
| `hob_already_moved_2026-08-15.{json,md}` | R1 exclusion list, n=97 (reconciles exactly with the kickoff proxy: 97 / 25) |
| `hob_section_c_candidates_2026-08-27.{json,md}` | 93 filtered watchlist candidates (15,924 → 1,894 → 201 → 93) |
| `hob_section_a_resolution_2026-08-27.md` | HOB mechanic inventory settled from card data |
| `hob_section_b_witness_worksheet_2026-08-27.md` | Anthony's remaining fill: Section A play column + Section B |
| `snapshotter_liveness_monitor_code_kickoff_2026-08-27.md` | Code-ready kickoff (unblocked by D-2026-08-27-2) |
| `oracle_go_no_go_assessment_2026-08-27.md` | Strategic assessment |
| `steering_2026-08-27_decisions.md` | This file |

**Provenance caveat carried on all measurement artifacts:** these are **Cowork read-only verification runs**, reconciled against the kickoff's proxy figures. The artifacts of record under the oracle-validator gate are still owed by Code (R1–R4).
