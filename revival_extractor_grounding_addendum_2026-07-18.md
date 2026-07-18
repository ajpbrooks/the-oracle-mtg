# Grounding Addendum — Revival Extractor v1 (corrections to the 2026-07-16 kickoff)

**Status:** NEW — ACTIVE. Cowork-drafted 2026-07-18. **Read alongside** `revival_extractor_code_kickoff_2026-07-16.md`; this addendum **supersedes** that kickoff's §4 (approach) and the first bullet of §6 (face-validity set). Everything else in the kickoff stands.
**Type:** Brief correction on the PPR/synergy track. Not sealed-pipeline code.
**Why it exists:** anti-pattern #8 discipline — the kickoff asserts premises about how the synergy graph *already* behaves that, when grounded against the committed source at `a588256`, are wrong in one load-bearing way. Correcting the contract before Code builds against it. Every premise below carries a file/line cite or is explicitly marked **"Code verify."**

---

## §1 The load-bearing correction (supersedes kickoff §4)

**Kickoff premise (§4 Step A + fallback proxy):** reuse the edge-scoring logic in `build_graph`; if it's entangled, fall back to a proxy of "shared `roles` ∩ `implicit_events` ∩ tribes."

**Grounded reality:** the synergy signal the extractor needs is **not** fully contained in the graphs' stored edges. The graphs store only shared-role, implicit-link, and tribal edges. **Complement edges are never stored** — they are computed on-demand at query time inside `neighbors()` (`synergy_graph.py:793–820`; see also the build_graph comment at `:606–612`: "COMPLEMENT edges — COMPUTED ON-DEMAND at query time … Precomputing these is untenable").

Complement pairs are exactly `token_generation ↔ sacrifice_outlet`, `sac_outlet ↔ recursion`, `token_producer ↔ anthem` (`COMPLEMENTARY_PAIRS`, `synergy_graph.py:78+`) — i.e. **the project's own headline revival examples.** A new sacrifice outlet reviving old token-generators is a *complement* relationship, not a shared-role one.

**Consequence for the proxy:** "shared roles ∩ events ∩ tribes" does the wrong thing twice — it flags shared-role overlap (two token-makers, usually *not* a revival) and **misses every complement revival** (the actual signal). It also mismodels implicit synergy: the real implicit edge is producer→consumer across *complementary* roles (`synergy_graph.py:660–692`), not "shared events." A proxy blind to complements makes the face-validity gate uninterpretable — a null result can't distinguish "no revival signal" from "we didn't look where revivals live," which defeats the cheap-kill purpose.

**Corrected v1 approach (do this instead):**

1. **Classify new-set cards with the existing generic classifier.** `role_taxonomy.classify_card(name, oracle_text, type_line, engine)` (`role_taxonomy.py:7341`) is generic, deterministic, and LLM-free (see `reclassify_rows`, `synergy_graph.py:416`, docstring "Re-classify … no LLM"). For each of the 24 themes (engine `E_T`), classify each new-set card against `E_T` → roles / implicit_events / tribal. **This means the new set never needs to have been profiled** — classification is text→roles per engine.
2. **Score the classified new card against `E_T`'s graph nodes by replicating all THREE real rules**, in the new module, using each engine's own weights/floors:
   - **SHARED_ROLE** (`synergy_graph.py:582–600`): weight `role_weight * min(conf_a, conf_b) * SHARED_ROLE_WEIGHT`, with the dynamic confidence floor for large roles (`:588–595`).
   - **IMPLICIT_LINK** producer→consumer restricted to complementary roles (`:660–692`): weight `event_weight * conf * IMPLICIT_LINK_WEIGHT`.
   - **COMPLEMENT** (`COMPLEMENTARY_PAIRS[E_T.name]`, scored as in `neighbors()` `:793–820`): weight `bonus * min(my_conf, partner_conf)`.
3. **Do NOT** rely on injecting a temp node into `neighbors()` and calling it as-is: `neighbors()` Step 1 reads *stored* edges (`:786–791`), which a freshly-injected temp node has none of — you'd capture complements only and silently drop shared-role and implicit. The scorer must compute all three rules explicitly.
4. **Do NOT refactor `build_graph`.** The `_add_edge` closure (`:561`) and the edge passes are entangled in `build_graph`; the correct move is a self-contained scorer in the new module that reads the same engine constants, **not** a pipeline extraction. If you believe a behavior-preserving extraction is genuinely cleaner, **flag-and-stop** as a separate brief (Rule 1) — do not do it here.

This touches zero pipeline code, reuses `classify_card` + the complement-scoring pattern, and is the honest minimum for a *trustworthy* face-validity kill.

---

## §2 Face-validity set correction (supersedes kickoff §6 bullet 1)

**Kickoff offered:** SOS (`sos`) or Marvel (`msh`).

**Grounded reality:** **SOS is contaminated.** Five of the 24 engines *are* the SOS guild mechanics — `SOS_SILVERQUILL_REPARTEE_ENGINE`, `SOS_PRISMARI_OPUS_ENGINE`, `SOS_WITHERBLOOM_INFUSION_ENGINE`, `SOS_LOREHOLD_FLASHBACK_ENGINE`, `SOS_QUANDRIX_INCREMENT_ENGINE` (`role_taxonomy.py:5963–6885`), built from SOS cards. Running SOS as the "new set" tests the model on data it was constructed from.

**Corrected:** use **Marvel (`msh`)** for the face-validity run — **gated on a node-membership check.** Before trusting the result, confirm **no graph node has `set == "msh"`** (Code verify — I could not load a pkl from the sandbox). If any Marvel cards are already nodes, the gate is contaminated too; fall back to a set whose cards are absent from the node set. The licensed/theme-driven confounder for Marvel is already documented (PPR spec §10) — acceptable for face-validity (which tests *synergy defensibility*, not price), not for the priced forward test.

---

## §3 Smaller corrections

- **Price column name:** the archive column is **`usd`** (verified: `price_history(snapshot_date, oracle_id, name, usd, usd_foil, usd_etched, set_code, scryfall_updated_at)`), **not** `price_usd`. `price_usd` is the *stale node* field to be ignored (kickoff §3.3 is right to ignore it; just don't confuse the names — a silent null trap).
- **Redundant filter bullets:** kickoff §4C "old = no printing in new set" and "not a reprint" are one predicate stated twice — collapse to a single "no printing in the target set."
- **DFC-safe text helpers are duplicated, not shared:** `get_oracle_text`/`get_type_line` exist in ≥4 files (`synergy_graph.py:432/441` nested, `sweep_engine.py:82/94`, `validate_3_synergies.py:86/99`, `calibrate_mutagen.py:66/77`) with no canonical import. Use the `scryfall-data` skill's version in the new module; do not import the nested copies.
- **pkl→engine mapping:** `graph_path_for(engine)` (`synergy_graph.py:1237`) slugifies `engine.name` → pkl path. Invert `ALL_ENGINES` through it to map each of the 24 pkls back to its engine (needed to know which engine to classify against and which `COMPLEMENTARY_PAIRS` block to read).

---

## §4 Residual items Code must verify (not asserted here)

1. **Marvel node membership** — is any node `set == "msh"`? If yes, gate is contaminated (§2).
2. **Complement coverage across all 24 engines** — `COMPLEMENTARY_PAIRS` has per-engine blocks; I verified Mutagen, Landfall, Lifegain, Counters, Aristocrats, Tokens, Spellslinger, Reanimator. Confirm the remaining engines (Blink, Energy, Enchantress, Mill, Voltron, Artifacts, Infect, Superfriends, 3× TMNT, 5× SOS) each have a block; a theme with no complement block yields shared-role+implicit only (not a bug, but state it in the output header for that theme).
3. **`classify_card` return shape** — inferred from `build_graph` usage (`synergy_graph.py:505–518`): `cls.tier`, `cls.roles[*].role_name/.confidence`, `cls.implicit_event_matches[*].role_name/.confidence`, `cls.tribal_matches[*].role_name`. Confirm the exact signature/return before relying on it.
4. **Bulk freshness** — `default-cards.json` is dated Jun 14; confirm it contains the target set's cards for the face-validity run (Marvel/SOS should be present). For the live Reality Fracture forward test the bulk must be refreshed first, or the extractor sees zero new cards.

---

## §5 What in the kickoff still stands (unchanged)

§1 goal, §2 strict scope (new read-only module, no sealed-pipeline touch, no LLM in v1), §3 inputs (with the `usd` name fix), §4 Steps B–D (revival-strength = aggregate new-edge weight; cheap/eternal/old filter; ranked JSON + table, deterministic), §5 limitations, and §6's determinism / no-pipeline-touch / committed-test / validator-auditor gates. Only the *how* of Step A and the *choice* of face-validity set changed.

---

*Cross-refs: `revival_extractor_code_kickoff_2026-07-16.md` (the brief this corrects), `ppr_edge_validation_spec_2026-07-16.md`, `ai_tool_governance.md` (anti-pattern #8, the discipline this addendum enacts).*
