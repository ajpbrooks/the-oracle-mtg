# Code Report — Price-Snapshotter Liveness Monitor (§6 reporting-back)

**Date:** 2026-08-28 · **Kickoff:** `snapshotter_liveness_monitor_code_kickoff_2026-08-27.md`
**Branch:** `snapshotter-liveness-monitor` · **Base:** master `29ed431`
**Worktree:** `C:\dev\the-oracle-mtg-liveness-monitor`, created with `git worktree add` from
the main checkout so it is tracked (2026-06-19 stranded-worktree lesson observed)
**Gate:** oracle-validator — **OVERALL CONFIRMED, confidence HIGH**, all six claim sets
**Status:** committed, **NOT merged**. Awaiting Cowork verify + `--no-ff`.

> **One item needs Anthony (Rule-4) before merge** — §2.1 below is a measured deviation from
> a ratified §4 bullet. It is not a defect and needs no fix; it needs recording.

---

## 0. The block was already lifted

The kickoff header says *"BLOCKED ON: Anthony's one-line ratification of §1."* That
ratification is on disk and committed: `steering_2026-08-27_decisions.md`
**D-2026-08-27-2** ratifies all three opens exactly as recommended — email primary with the
sentinel secondary, a 1-day staleness threshold, and a **relative** row floor (< 90% of the
trailing-7-day median, promoted out of "defer to v2") — and states the kickoff *"is
**unblocked** and may go to Code."* Work started from that, not from an assumption.

---

## 1. Commits

| SHA | What |
|---|---|
| `e3ab424` | the monitor, the P-4 gate, the scheduler wrapper, the setup runbook |
| `486a4a2` | the mutation harness, `make verify-liveness`, two robustness fixes |
| *(this commit)* | validator follow-up: suite-wide `Z1` guard, and this report |

```
e3ab424 Liveness monitor: two tripwires on the price archive, with the heartbeat that keeps them worth reading
486a4a2 Mutation harness for the liveness gate, plus a named make target for it
```

| File | Role |
|---|---|
| `snapshotter_liveness_monitor.py` | the two tripwires |
| `tests/test_snapshotter_liveness_monitor.py` | P-4 gate, 114 checks |
| `tests/mutation_harness_liveness_monitor.py` | 9 mutations — does the gate have teeth? |
| `do_liveness_check.bat` | Task Scheduler wrapper (SYSTEM) |
| `snapshotter_liveness_monitor_setup_2026-08-28.md` | Anthony's two setup steps |
| `Makefile` | **the one modified file** — gains a `verify-liveness` target |

**Additions only, plus that one Makefile target.** Modifying it was deliberate:
D-2026-08-27-3 found a fix sitting broken and unnoticed for three weeks precisely because no
acceptance criterion covered that file, and the monitor guarding the non-regenerable archive
should not be the next one. Verified: `price_snapshotter.py` and `backup_price_archive.py`
resolve to **identical blob SHAs** at `29ed431` and at the branch tip. No pipeline code, and
nothing in the snapshotter or backup write path, is touched.

---

## 2. Three things measured during the build that changed the design

The kickoff asked for two tripwires. Two of the three specified behaviours, implemented
literally, would not have worked. All three findings are pinned by tests.

### 2.1 The brief's Tripwire B could never have fired — **Rule-4 flag**

The brief and kickoff both specify: *alarm if the newest backup `.gz` is **byte-identical**
to the previous day's.* Measured — two gzips of an identical payload, written a second apart:

```
sizes            134   134
identical bytes? False
header1  1f8b0808 5e79916a 00ff
header2  1f8b0808 5f79916a 00ff
                  ^^^^^^^^ the 4-byte MTIME field
```

Python's `gzip` stamps the current time into the header, and `gzip.open(path, "wb")` also
embeds the **source filename** — which for rotated backups differs by date. Two backups of a
frozen DB therefore differ in *two* places as files while agreeing completely as content. A
byte-identical file test is silent on precisely the input it was written to catch.

The real Jul 30 → Aug 5 masking is still visible in the retained set, and it shows what the
correct discriminator is:

```
price_history_2026-08-01.sqlite.gz   34,972,144 B
price_history_2026-08-03.sqlite.gz   34,972,144 B   <- identical body, different header
price_history_2026-08-25.sqlite.gz   86,214,075 B
price_history_2026-08-27.sqlite.gz   88,920,507 B   <- a growing archive changes size
```

**Implemented:** compare **size** first — free, and the true discriminator — then, only on a
size tie, the sha256 of the **decompressed** stream. The brief's "sizes first, hash on a
size-tie" instinct was exactly right; only the thing being hashed was wrong.

> **Rule-4 for Anthony.** This is a deviation from a ratified §4 bullet ("two byte-identical
> fixture `.gz` → B alarms"). It is measured rather than argued — test `B3` demonstrates the
> literal version silent on frozen input before the real one is shown alarming, and
> oracle-validator independently confirmed the live Aug-01 / Aug-03 size tie. Nothing needs
> fixing; it needs **recording as a superseded bullet** so the next reader does not "restore"
> it. Mutation M1 exists to catch exactly that restoration.

### 2.2 The backup files are unreadable by the account that would have run the check

```
price_history_2026-08-25.sqlite.gz                            86214075 DENIED
price_history_2026-08-27.sqlite.gz                            88920507 DENIED
price_history_2026-08-06_manual_pre-jsonl-capture.sqlite.gz   35150445 READABLE
```

The rotated backups are written by `OraclePriceBackupLocal` as SYSTEM; only the one
hand-made file is readable by Anthony's user. The trap: **`stat()` succeeds on files you
cannot read.** A size comparison alone therefore returns a confident, cheerful verdict about
files the monitor never opened — the same "quiet signal read as a live one" shape as the
original incident, rebuilt inside the thing meant to detect it.

**Implemented:** a one-byte readability probe on both files *before* the size comparison, and
`BACKUP_UNREADABLE` is an **ALARM**, never a skip. Test `B5` shows the probe-less version
reporting healthy on an unreadable pair. The runbook schedules the task as SYSTEM for this
reason.

### 2.3 The monitor died printing its own verdict

Run the way Task Scheduler runs it — stdout redirected to a log under the machine's OEM
codepage:

```
$ PYTHONIOENCODING=cp437 python snapshotter_liveness_monitor.py ...
UnicodeEncodeError: 'charmap' codec can't encode character '\u2014' in position 31
exit=1
```

An em dash in its own first status line killed it, producing a bare traceback and exit 1 — a
**contentless false alarm on a healthy morning**, from the one program whose entire job is to
be trustworthy when nobody is watching. Found by running it the way it will actually run
rather than the way it is convenient to test.

**Implemented:** `sys.stdout/stderr.reconfigure(errors="replace")` on entry — degrade the
characters, never the run. Test `U1` runs the module as a subprocess under both `cp437` and
`ascii` and asserts exit 0 with the verdict still in the log.

---

## 3. The HOST_DOWN / JOB_BROKEN split (kickoff §2, required mitigation)

The monitor writes one UTC date per run to `liveness_state.json`. When it finds a gap in
`snapshot_date`, it asks whether *it* was alive across that gap:

| Evidence | Verdict | Escalates? | Exit |
|---|---|---|---|
| heartbeats continuous across the gap | `JOB_BROKEN` | yes — email | 1 |
| heartbeats absent across the gap | `HOST_DOWN` | no | 2 |
| no heartbeat at or before the last good snapshot | `NO_BASELINE` | no | 2 |

Three decisions worth flagging:

**`HOST_DOWN` requires positive evidence, not merely missing evidence.** It is a claim about
the world, so it needs an **anchor** heartbeat on or before `MAX(snapshot_date)` proving the
monitor was already running when the gap opened. Without that anchor, absent heartbeats only
mean *"we weren't here"*, which says nothing about the job — so the verdict is `NO_BASELINE`
and the monitor says it cannot tell rather than guessing. Test `A6` pins the consequence: a
monitor installed *during* an outage cannot promote itself to `HOST_DOWN` tomorrow using
heartbeats it wrote after the fact.

**A partially-heartbeaten gap resolves to `JOB_BROKEN`.** One day where the host was
demonstrably up and nothing was written is the real failure, and loud is the safe direction.

**`UNKNOWN` exits 2, never 0.** "Could not tell" encoded as "healthy" is the failure this
work exists to remove; it does not get to reappear in the exit code.

---

## 4. §4 Definition of Done — evidence per bullet

Committed gate run from a clean `git archive` extraction (not the working tree): **114
`[PASS]`, 0 `[FAIL]`, exit 0.**

| §4 bullet | Test | Evidence |
|---|---|---|
| 3d stale + continuous heartbeats → `JOB_BROKEN` | `A1` | code, `ALARM`, exit 1, exactly one email escalation, gap days `[08-26, 08-27]` all heartbeat-covered, anchor `08-25` |
| fresh → silent | `A2`, `A2b` | `FRESH`, exit 0, no email, no sentinel — including at exactly 1 day behind |
| 3d stale + matching heartbeat gap → `HOST_DOWN`, no escalation | `A3` | **same archive as A1**, only the heartbeat log differs; `INFO`, zero emails, no sentinel, exit 2 |
| row count at 80% of trailing median → alarms | `A5` | `ROW_FLOOR` / `ALARM`, plus end-to-end exit 1 while liveness still reads `FRESH` — a partial write is loud even on a current archive |
| ...at 98% → silent | `A5` | `ROWS_OK` / `OK` |
| two identical-content fixture `.gz` → B alarms | `B1` | `BACKUP_FROZEN`, digests equal, exactly 2 decompressions |
| two differing → silent | `B2` | `BACKUP_PROGRESSING`, **0** decompressions |
| **upper**-bound timing assertion | `T1` | literally `elapsed < 5.0` (measured 0.03 s) on a 30-day archive plus 15 MB of `os.urandom` backups, asserted from both the harness clock and the monitor's own `elapsed_seconds`; plus the decompression counter pinned at 0. A counter has teeth where a stopwatch alone does not, and the bound is an **upper** one because a lower bound passes by waiting longer |
| first install: no sentinel / no heartbeats → no false alarm | `F1` | fresh archive, no state file → `OK`, exit 0, no email; baseline written for next time |
| ...and no silent health claim before a baseline | `F2`, `F3`, `F4`, `A6`, `B6` | stale + no state → `NO_BASELINE`, status `UNKNOWN`, exit 2, headline literally contains "NOT a health verdict"; same for a corrupt state file, a too-thin median window, and < 2 backups |
| read-only against the live archive; temp fixtures only | `R1`, `Z1` | every archive connection URI asserted to carry `mode=ro`; fixture archive sha256 + size identical after a full run; a write through that same URI proven refused by SQLite. `Z1` fingerprints **every production path** at import and re-checks after the whole suite. Offline throughout — temp fixtures and an injected SMTP transport |

Beyond the §4 list: `A4` / `B3` / `B5` (teeth, below), `B4` (unreadable = alarm), `B7`
(hand-made backup files excluded from the rotation comparison, same parse as
`backup_price_archive.py`), `E1`–`E4` (alarm channel), `F5` (missing archive), `U1`
(unattended console).

---

## 5. "A monitor that cannot fail its own test is theater"

**In-suite negatives.** Three tests implement the *rejected* design alongside the real one and
show it silent on the input it was meant to catch, in the same run:

- `A4` — a heartbeat-blind classifier returns the identical verdict for the `A1` and `A3`
  archives, so it cannot distinguish a dead job from a sleeping PC. The real one diverges.
- `B3` — file-level byte comparison of two frozen backups: **silent**. Content digest:
  **catches it**.
- `B5` — the size-differs fast path without a readability probe reports **healthy** on files
  that cannot be opened. With the probe: `ALARM`.

**Mutation harness** — `tests/mutation_harness_liveness_monitor.py`. Nine mutations, each
breaking one property in a throwaway copy of the committed files; every one must make the
gate fail.

| Mutation | Caught by |
|---|---|
| M1 Tripwire B hashes the `.gz` file (the brief's literal design) | 5 checks |
| M2 stale always alarms (no `HOST_DOWN` mitigation) | 7 checks |
| M3 no readability probe | 4 checks |
| M4 row floor never fires | 4 checks |
| M5 `UNKNOWN` reported as `OK` / exit 0 | 6 checks |
| M6 archive opened read-write | 1 check |
| M7 undeliverable alarm downgraded to quiet | 4 checks |
| M8 threshold tightened to 0 days (fires every overnight shutdown) | 2 checks |
| M9 no unattended-console hardening | 6 checks |

**`HARNESS RESULT: PASS — all 9 mutations caught.`** A mutation whose pattern stops applying
after a refactor is reported as `HARNESS ERROR` and fails the run — never silently counted as
a pass.

---

## 6. Live run (read-only)

Against the real archive and the real backup directory, with state/sentinel/status redirected
to a scratch path and `--no-email --no-state-write`:

```
PRICE-ARCHIVE LIVENESS MONITOR - ALARM   (checked 2026-08-28T12:16:49Z, 0.09s)
  [OK   ] A/liveness: FRESH - archive current - newest snapshot 2026-08-27 (1d behind, tolerance 1d)
  [OK   ] A/row-floor: ROWS_OK - 2026-08-27 wrote 38626 rows (100.0% of trailing median 38626)
  [ALARM] B/backup: BACKUP_UNREADABLE - cannot read the backups (PermissionError: [Errno 13] ...
           price_history_2026-08-25.sqlite.gz). The backup task runs as SYSTEM; run this
           monitor as SYSTEM too, or it is checking files it cannot open.
```

All three lines are correct. The archive is genuinely healthy (33 distinct days, newest
`2026-08-27`, 38,626 rows — 1 day behind is inside the ratified tolerance because today's
09:00 job had not run yet). And Tripwire B, run under the wrong account, **refuses to claim
health** instead of quietly passing. That is the design working on first live contact.

Nothing was written: `C:\dev\oracle-backups` still contains only `backup.log`,
`backup_runner.log` and the `.gz` set.

---

## 7. What is still Anthony's to do — and why I did not do it

Both remaining steps are in `snapshotter_liveness_monitor_setup_2026-08-28.md`.

1. **Configure the alarm channel** — `setx /M` of six `ORACLE_ALARM_*` vars (machine-level,
   because SYSTEM does not see user environment), then `--selftest-email`. This needs an SMTP
   app password. **I did not enter, request, or handle any credential, and nothing in this
   session sent mail.** The email path is fully exercised in tests through an injected
   transport, but the one thing tests cannot prove is that a real relay accepts real
   credentials — `--selftest-email` exists so that proof takes one command.
2. **Register the task as SYSTEM** (`schtasks /Create ... /RU SYSTEM`), which needs
   elevation. Tick *"Run task as soon as possible after a scheduled start is missed"*.

Until step 1 is done, an alarm still exits 1 and still writes the sentinel, and the status
file records `UNDELIVERABLE` — it degrades to the July surface rather than to silence, but it
does degrade. **The monitor is not finished work until step 1 is done.** An untested alarm
channel is indistinguishable from no alarm channel.

---

## 8. Stated limits — flagged, not papered over

- **It cannot alarm about this host being down.** When the PC is off, job and monitor are both
  off. Scoped honestly to *"machine on, job broken"*, which is what happened on 07-28.
- **It fires on the second morning, not the first.** `staleness > 1 day` deliberately
  tolerates today's job not having run yet. Same-morning detection is
  `--max-staleness-days 0`, one flag in the `.bat` — but that fires on every overnight
  shutdown for a host with no heartbeat anchor, which is the alarm-fatigue path
  D-2026-08-27-2 warns about. **Rule-4 if Anthony wants it tighter.**
- **Tripwire B has never run successfully against the live backups**, because the account
  available here cannot read them. It is proven on fixtures, and on the live directory it
  correctly refuses to claim health. Step 2's forced SYSTEM run is the live proof; until it
  happens, B is *unverified in production* and the SYSTEM-account requirement is a reasoned
  claim rather than a measured one.
- **`make` is not on PATH in this shell**, so `verify-liveness` was validated by running its
  two recipe lines directly, not through `make` itself.
- **The row floor compares snapshot days, not calendar days**, so a host-down gap does not
  drag the median. A slow decline that stays within 10% per step is invisible to it — this
  catches a partial write, not a drift.
- **`07-29 → 08-05` remains permanently unrecoverable.** Nothing here changes that.

---

## 9. Validator verdict

**oracle-validator: OVERALL CONFIRMED — confidence HIGH.** Six claim sets, each CONFIRMED at
HIGH, verified against a `git archive` extraction of the commit rather than the working tree
or this report. *"No false PASS found. No test without teeth found. No §4 bullet without real
coverage."*

Two things it did that are worth more than the verdict itself:

- **It proved the read-only claim by a stronger route than the suite does.** It wrapped the
  whole gate in a `sys.addaudithook` on `open` / `sqlite3.connect` / `os.remove` / `os.rename`
  / `shutil.copyfile` filtered to the live paths, and on `socket.connect` / `getaddrinfo` /
  `urllib.Request`: **0 live-path accesses, 0 network events, gate exit 0.** Independent of
  anything the suite says about itself.
- **It wrote five mutations of its own** for properties the shipped nine did not cover —
  removing the size fast path, letting `date_from_name` accept the hand-made files, allowing a
  self-manufactured post-gap anchor, never clearing the sentinel, collapsing the row-floor
  window. **All five also caught.** It judged M1/M2/M3 "the highest-value mutations, not
  strawmen" because they restore designs that were actually proposed.

**Its findings, and what was done with each:**

| Finding | Response |
|---|---|
| Worktree drift appeared mid-run; `Makefile` is *modified*, so "additions only" must be restated | Committed as `486a4a2`; the property is restated as "additions only, plus a `verify-liveness` Makefile target" in §1, and the tip was re-gated from a clean extraction |
| The §4 "byte-identical" deviation is measured, not asserted — but is still a change to a ratified bullet and should be recorded as such | **Elevated to a Rule-4 flag** in §2.1 and in this report's header |
| `do_liveness_check.bat` writes a fourth path (`liveness_runner.log`) not covered by the module-scoped read-only claim | Already listed in the runbook's "What it writes" table; the module-scoped claim stands as scoped |
| **The weakest check in the suite** was `R1`'s `...or its mtime is older than 5s` — a stale write slips past it | **Fixed.** Replaced with `Z1`, which fingerprints all five production paths at import and re-checks after the entire suite, and which carries its own teeth (the fingerprint is shown to detect creation and modification on a throwaway file). Gate 107 → 114 checks |
| Not yet live — no scheduled task exists, so the SYSTEM-account requirement is untested in production | Already §7 and §8; restated here as the single largest remaining unknown |

---

## 10. Recommendation

Merge `snapshotter-liveness-monitor` with `--no-ff` after Cowork's verify, then do §7's two
setup steps **before 2026-09-05**, not after. The monitor is a stated dependency of the
Reality Fracture pre-registration, and every day it sits committed-but-unscheduled is a day
the archive is protected by exactly what protected it on 2026-07-28.
