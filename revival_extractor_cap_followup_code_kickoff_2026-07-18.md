# Code Kickoff — Revival Extractor v1: Cap Follow-up (Brief A)

**Status:** NEW — ACTIVE, ready for Code. Cowork-drafted 2026-07-18. Unblocks the v1 face-validity gate.
**Type:** Fix on the existing `revival_extractor.py` (branch `revival-extractor`, current tip `4d0511e`). Not sealed-pipeline code.
**Predecessors:** `revival_extractor_code_kickoff_2026-07-16.md`, `revival_extractor_grounding_addendum_2026-07-18.md`. This brief resolves the single `oracle-code-auditor` DISCREPANCY that failed the v1 gate.
**Governance / grounding:** premises about *existing* behavior below are grounded against the committed source (`synergy_graph.py` and `revival_extractor.py` at the cites shown); design proposals (§2's saturation rule) are stated as intent. The empirical cap-rate figures are attributed to Code's differential audit, not re-derived here.

---

## §1 What failed the gate, and the ratified decision

`oracle-validator` PASS (7/7). `oracle-code-auditor` DISCREPANCY: the module skips `IMPLICIT_MAX_PER_CONSUMER=100` **in Direction B** (the new card is the *producer*, existing nodes are consumers), disclosed as "recall-favoring." Code's differential test against real `build_graph`/`neighbors` found the skip drops ~288 of 307 producer-direction implicit edges (~94%) that the pipeline would never create, because ~76% of consumers are already capped. Effect is one-directional inflation of `revival_strength` (the module is a strict superset — 0 missed edges), and it is a direct driver of the 0.94 correlation between `revival_strength` and contributing-card count. The face-validity review is not worth Anthony's time until this is corrected — the ranking has a known distortion.

**Anthony's ruling (2026-07-18):** **replicate the cap.** Do not keep the uncapped Direction-B behavior. Rationale: uncapped scoring rewards new producers linking to already-saturated consumers — precisely the *lowest*-value revivals — so it inflates the score where revival value is lowest, and it makes the ranking measure connectivity rather than revival.

---

## §2 The core fix — replicate the Direction-B cap via saturation suppression

**The obstacle (grounded, `revival_extractor.py:428-448`, module docstring lines 59-65):** `build_graph`'s cap keeps a consumer's top-100 producers **by node `score`** (`synergy_graph.py:678-685`, `scored.sort(reverse=True)`). In Direction B the new card is a *candidate producer* competing for a slot, but `classify_card` yields an engine-fit score on a different scale than the stored node `score`, so the new card cannot be ranked against the existing producers for an exact top-100 cutoff. This is why the module skipped the cap. "Just apply the cap" is therefore underspecified — the brief must resolve the scale mismatch.

**Resolution — suppress Direction-B edges to already-saturated consumers.** For each node-consumer `C` the new card could produce for, compute `C`'s eligible-producer count exactly as `build_graph` does (`synergy_graph.py:667-676`: union of `role_to_producers[comp_role]` over `C`'s complementary roles, or `key_role_producers` for a pure-implicit `C`). If that count `>= IMPLICIT_MAX_PER_CONSUMER (100)`, **suppress the Direction-B edge** (`C` is saturated — a new producer would have to displace one of 100+ existing ones, and we have no comparable score to prove it does). If the count is `< 100`, `C` is unsaturated and the edge is created (the new producer genuinely adds support).

Why this is the right call, not just a workaround:
- **Semantically correct for revival.** A consumer already served by 100+ producers is not meaningfully *revived* by one more. Suppression matches the intent; the exact score-rank is machinery in service of that intent.
- **It kills the connectivity confound.** Saturated consumers are the dense ones driving the 0.94 correlation; cutting their Direction-B edges makes the top-20 rank revival, not connectivity — which is the whole point of the fix.
- **It is conservative (precision-favoring).** It is slightly stricter than `build_graph`'s exact top-100 (which would keep a new producer that beats the 100th-ranked). For a precision signal whose value is the top-20, erring strict on saturated consumers is desirable, not a loss. State this as a documented, ratified approximation (see §6).

Implementation notes: compute the saturation count **without mutating shared sets** (do not reproduce defect (a) — see §6); precompute per-consumer counts once per theme to avoid recomputation. **Rejected alternative:** deriving a node-comparable sweep score for the new card to do the exact top-100 rank — that pulls in sweep-scoring pipeline dependency and is scope creep for v1; revisit only if the saturation approximation proves too blunt on review.

---

## §3 Tie-break parity (Direction A)

`revival_extractor.py:422` ranks the Direction-A cap by `key=lambda o: (-score, o)` — score descending, **oid ascending** on ties. `build_graph` uses `scored.sort(reverse=True)` on `(score, oid)` — score descending, **oid descending** on ties (`synergy_graph.py:681`). Fix Direction A to descending-oid on score ties for exact parity (`key=lambda o: (theme.nodes[o].score, o), reverse=True`, or equivalent). Cosmetic to output only on exact score ties, but it is a faithfulness claim the auditor checks.

---

## §4 Make byte-identity a standing gate — `--price-snapshot-date`

`load_fresh_prices` currently pins to `SELECT MAX(snapshot_date)` (`revival_extractor.py:234`), so byte-identity holds only *within a single day* — tomorrow's snapshot silently changes the output and the determinism gate becomes meaningless as a regression check. Add a `--price-snapshot-date` CLI arg (default: latest) threaded into `load_fresh_prices`; pin it in the test and in any pre-registered watchlist run so byte-identical reruns are a *standing* gate, not a today-only coincidence.

---

## §5 Close the test-coverage gap that hid this

The Direction-B skip failed no committed test because the synthetic fixture never reaches 100 producers for any consumer (this is why the auditor, not the test suite, caught it — Code's own note). Add a regression test with a synthetic theme where at least one consumer has **> 100 eligible producers**, asserting: (a) the Direction-A cap keeps exactly 100 by the corrected tie-break; (b) a Direction-B edge to a saturated consumer is **suppressed**; (c) a Direction-B edge to an unsaturated consumer is **kept**; (d) determinism holds across a `PYTHONHASHSEED`-varied rerun.

---

## §6 Deviations to ratify (and one deferral)

Ratify these module-vs-pipeline differences as intentional, each with a one-line rationale in the module docstring so the auditor has a ratified reason:
- **Defect (a) aliasing — NOT reproduced (module is more correct).** `revival_extractor.py:418` copies (`set(theme.key_role_producers)`); it does not alias-and-mutate the shared set the way `synergy_graph.py:674` does. Correct known bug; keep. Cross-ref Brief B.
- **Defect (c) frozenset order — fixed (module is more correct).** `revival_extractor.py:490` uses `sorted(pair)`; required for determinism. Keep. Cross-ref Brief B.
- **Direction-B saturation approximation (§2)** — new deliberate deviation: conservative, precision-favoring, documented.

**Deferral — Defect (b) dual-role complement double-count.** The module **reproduces** neighbors' broken dedupe guard (`revival_extractor.py:487-495`, comment at `:467` explicitly "including the both-roles dedupe guard"): a card filling both roles of a complementary pair emits `complement:A+B` and `complement:B+A`, both pass the `reason_tag not in reasons` check, and the weight is added twice. This is a genuine inflation source, but it is (i) narrow (only cards filling *both* roles of a pair, e.g. Chatterfang-like), (ii) far smaller than the cap distortion, and (iii) spans both the pipeline and the module. **Do NOT fix it in Brief A** — decide it holistically in Brief B (pipeline + module together), so we don't create a divergence Brief B must then reconcile. Note it in the module docstring as a known, deferred inflation caveat on the v1 read.

---

## §7 Housekeeping

- Reconcile the module's `synergy_graph.py` line-cites against the committed source (Code flagged a few drift by a few lines).
- Ensure the final commit message's check count is accurate (the prior message said 60; the real count is 68).

---

## §8 Acceptance gate

- `oracle-validator` **and** `oracle-code-auditor` both PASS (the DISCREPANCY resolved, not narrated around).
- Determinism: byte-identical reruns with `--price-snapshot-date` pinned, across a varied `PYTHONHASHSEED`.
- The §5 regression test committed and passing (cap + saturation + unsaturated + determinism).
- No-pipeline-touch guard: `synergy_graph.py` byte-unmodified; sealed smoke (`python tests/test_orchestrator.py`) passes.
- Do not tune scoring to make the face-validity output look better (the §7 overfit trap the kickoff warns about); if something looks wrong, stop and report.
- Report the commit SHA + `git log --oneline`. Cowork verifies the committed blob (object-store export) before the face-validity review.

---

## §9 Scope guards

- **No sealed code.** `synergy_graph.py` stays byte-unmodified. The three sealed defects (a/b/c) are Brief B's; touch none of them here.
- **No pkl rebuild.** v1 runs against the current 24 pkls. Data artifacts (24 pkls, `default-cards.json`, `price_history.sqlite`) live in the MAIN checkout `C:\dev\the-oracle-mtg`, not the worktree.
- **Flag-and-stop** (Rule 1) if the saturation fix appears to require touching `build_graph` or rebuilding graphs — it should not; report if it does.

---

*Cross-refs: `revival_extractor_code_kickoff_2026-07-16.md`, `revival_extractor_grounding_addendum_2026-07-18.md`, Brief B (sealed `synergy_graph.py` defects — to be drafted), `ai_tool_governance.md` (Rule 1 flag-and-stop, anti-pattern #8).*
