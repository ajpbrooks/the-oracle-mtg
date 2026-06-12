# UI-Implied Data Contract — Read of the Claude Design Exports

**Created:** 2026-06-12 (Cowork). **Source:** `app.jsx`, `data.js` (the authoritative `window.MTG_DATA` model), `views.jsx` (confirmed field usage). **Purpose:** extract what the UI needs the backend to produce, map each field to what the pipeline already produces vs. gaps, and surface "preserve-now" signals — **without** starting the orchestrator build (still parked).

> ⚠ **READ THIS FIRST — the mock is DIRECTIONAL, not a spec (Anthony, 2026-06-12).** Claude Design produced this from a *high-level description of the project + desired look-and-feel*. The specific elements — the exact seven tabs, the cross-engine columns, the `0..1` scale, the precise `signals`/`sub` breakdowns, field names — are **illustrative, not requirements.** Do **not** build to this literally, and do **not** unpark work on the strength of it. What's trustworthy is what *independently matches the project's own prior decisions* (Mode A/B, a "signals" view, a recommended build, confidence, a rationale panel) — those are real intent; the rest is Design's elaboration.
>
> **Headline (corrected):** the durable, design-independent takeaways are narrow but real: (1) **any** UI Anthony builds will want **human-readable "why"/rationale text**, and the pipeline emits numbers — and this matches his own "rationale panel = 80% of Mode B's value" note, so it's the one finding to act on (cheaply, by preserving explanatory text now); (2) integration will need **an API layer translating pipeline internals → flat view-models**, true regardless of the final UI. Everything below about *specific* tabs/fields/consumers is **"a UI like this would plausibly want X,"** not a commitment.

---

## 1. The view-model the UI consumes (`window.MTG_DATA`)

| Object | Key fields | Feeds |
|---|---|---|
| `POOL[]` | `n, c, cmc, t, st, co[], r, q(0..1), pt, tags[], arch[]` | Database, Console, everything |
| `ARCHETYPES{}` | `id, name, colors[], symbol, tag, score(0-100), signals[{label,v,of}], curve[8], depth` | Console, Mode B signals |
| `DECK` | `archetype, spells[names], lands[{name,n}], swap_candidates[{out,in,delta,why}]` | Console, **Mode A build** |
| `SYNERGY[]` | `[cardA, cardB, weight(0..1)]` edges | Synergy tab |
| `BRIDGES[]` | `name, in[archIds], flex(0..1), why` | Bridge tab |
| `PPR[]` | `rank, name, rarity, score, why` | PPR Scanner tab |
| `ENGINES[]`+`CROSS[]` | per card: `s[]` across `[ORACLE, LIMITS, LR/Bot, 17Lands GIH, MTGAZone]` | Cross-Engine tab |
| `CONFIDENCE` | `level, score, rationale, sub[{k,v}]` | Header + Console + Mode A |

Two structural facts from `app.jsx`: the UI talks to a **local backend at `127.0.0.1:7717`** (status bar), and shows **stage chips `1 score · 2 select · 3 solve · ● solved`** — it expects to surface pipeline stage status. Mode toggle = **B (Signals)** / **A (Build)**, matching our Mode A/B.

---

## 2. Pipeline mapping — produce ✓ / partial ◐ / gap ✗

- **POOL** — `n,c,cmc,t,st,co,r,pt` ✓ (Scryfall/Stage 0). `q` ◐ **scale mismatch** (UI wants 0..1; `screen.py` base_quality is 0..10 — normalize in the API layer). `tags[]` ◐ (mix of Stage 1 `is_removal` + legacy `role_taxonomy`/synergy classification — needs one unified tag layer). `arch[]` ✓ (Stage 2 `tag_archetypes`).
- **ARCHETYPES.score / curve / depth** ◐ — Stage 2 `score_config` (map to 0-100) + curve derivable; `depth` is a qualitative label to emit.
- **ARCHETYPES.signals[]** ✗→◐ — the Mode B core. Individual numbers exist (removal density ✓, bombs derivable, sac enablers via tags) but there is **no structured "signals" aggregator** emitting `{label, v, of}` blocks. New light assembler needed.
- **DECK.spells/lands** ✓ — Stage 3 LP output (lands ◐ — mana base is Stage 4 "refine").
- **DECK.swap_candidates[{out,in,delta,why}]** ✗ — LP can produce next-best alternatives + quality delta, but **does not emit swap candidates, and the `why` is an explanation string we don't generate.**
- **SYNERGY[]** ✓ — legacy synergy graph (24 Gen4 graphs; Synergy Finder revived).
- **BRIDGES[]** ✓ data / ✗ `why` — legacy Bridge Cards (revived) produces the pairs+flex; the `why` string is not generated.
- **PPR[]** ◐ — **the LLM profiler output IS a pre-community-data ranking** = the natural PPR source. Clean consumer match; needs an adapter (PPR Scanner is one of the not-yet-revived legacy tabs). `why` strings = profiler `notes` (partially there).
- **CROSS[]** ✗ (mostly) — needs external/community ingestion: `17Lands GIH` = **10b-1** (now has a consumer); `LIMITS / LR-Bot / MTGAZone` = external scrapes **not in scope**. Demo-trimmable to ORACLE + 17lands.
- **CONFIDENCE** ✗→◐ — **10b-3 confidence bands now has a consumer** (header/Console/Mode A). Needs `level/score/rationale/sub[]` — the `rationale` + `sub` metric breakdown (archetype delta, 2-drop density, removal count…) are mostly computable but **not assembled or explained today.**

---

## 3. Findings — at the right confidence level (post-caveat)

**Durable (acts now / trustworthy because it matches prior project intent):**
1. **Rationale/"why" text is the one real, design-independent gap.** Across the mock the UI wants explanations (`why`/rationale) and the pipeline emits numbers. This holds for *any* UI and matches Anthony's own "rationale panel = 80% of Mode B's value" note. **Act on it cheaply now via the preserve-now flags (§4)** — don't discard profiler `notes`, `mechanic_summary`, or LP swap deltas; they're the seed corpus for whatever rationale layer comes.
2. **Integration needs an API layer** translating pipeline internals → flat view-models (the mock's `127.0.0.1:7717` is illustrative of *that a local backend exists*, not the actual port). True regardless of final UI; the orchestrator owns it.

**Directional only (do NOT build/unpark on this — confirm with Anthony when the workstream is pulled):**
3. ~~Mode B = legacy revival is load-bearing~~ — **WALKED BACK.** The mock *happens* to show tabs resembling the six legacy features, but Design likely pattern-matched these from the high-level brief. This is **not** evidence that Mode B must be the legacy tabs or that the legacy adapters (PPR/Database/Cross-Engine) are required. Treat the legacy-revival follow-ons at their prior priority, not promoted.
4. ~~10b-3 confidence bands / 10b-1 17lands have "confirmed consumers"~~ — **WALKED BACK to "plausible, unconfirmed."** A UI like this *would* plausibly show a confidence readout and a cross-engine/17lands comparison — but a mock isn't a commitment. **Do not unpark 10b-1/10b-3 on this.** They still need a *real, decided* consumer.
5. **Specific shapes are illustrative:** the `signals[{label,v,of}]` blocks, `CONFIDENCE.sub[]`, the `0..1` quality scale, the exact tab set — all Design's elaboration. Useful as *inspiration* for Stage 5, not as a schema to implement.

---

## 4. Preserve-now flags (cheap, so we don't rebuild later)

These cost ~nothing to honor now and would be expensive to retrofit:
- **Don't discard explanatory text.** Keep profiler `notes`, archetype `mechanic_summary`, and any LP "why this over that" signal — they're the seed corpus for the UI's `why` fields. (Connects to the post-10c rationale need.)
- **Keep the swap/alternative info from the LP.** Whatever the solver knows about the next-best card per slot + the quality delta should be *emitted*, not thrown away — `DECK.swap_candidates` depends on it.
- **Normalize quality to a documented scale once** (0..1 vs 0..10) so UI and pipeline don't drift.
- **Keep a per-archetype `signals` assembler in mind** when touching Stage 2 — the raw numbers exist; emitting them as `{label,v,of}` is cheap if designed in, costly if bolted on.

## 5. Stays parked (do NOT start)
The orchestrator, the API server, Stage 5 shaping, the legacy-adapter revivals, the rationale layer, and the 10b-1/10b-3 builds all remain parked behind 10c + Marvel. This read only *targets* them with a concrete contract; it does not start them. The demo Mode A/B-on-SOS path is now much better specified for when the gap analysis is pulled.
