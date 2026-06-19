# Ideas Backlog

**Purpose.** Frictionless capture of forward-looking ideas — UI direction, feature wishlist, scope-expansion thoughts, product positioning — that aren't ready to be briefs yet. Append-only. No vetting required to write here. Vetting happens when an idea graduates toward plan inclusion.

**Governance relationship.** This file is the capture container, NOT the vetting step. Per `ai_tool_governance.md`, ideas from external sources (Grok especially) require Chat-role vetting before they can land in `PROJECT_STATE.md` "Parked" section or in a brief. Tagging by source preserves the audit trail.

**Graduation paths.** An entry leaves "raw" status by one of these routes:
- Idea matures into a brief → status `committed-to-<brief>` with brief filename
- Idea folds into Vision doc when that gets formalized → status `vision-doc`
- Chat-role vetting passes idea but timing isn't right → status `vetted` (moves toward PROJECT_STATE Parked when timing aligns)
- Idea is explicitly decided not to pursue → status `retired` with one-line rationale (entry stays in file for audit)
- Idea is already documented elsewhere in the repo (discovered during vetting) → status `already-documented` with pointer

**Entry conventions.**
- One entry per coherent idea. Group sub-points that are clearly part of the same direction.
- Source: where the idea originated (Cowork session N, Grok thread, Anthony notebook, etc.). Multiple sources allowed if independently surfaced.
- Cowork note: optional one-line observation attached at capture time (overlaps with X, scope-distance from current pipeline, etc.).
- Don't curate. Marginal ideas count. Capture-then-vet is the discipline.

---

## Entries

### UI direction — Bloomberg-terminal aesthetic for Mode B

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions); confirmed by Anthony 2026-05-22 ("the elaborate design ideas from Grok are things that we did specifically discuss, I do want to keep them")
- Status: raw (specifics confirmed; awaiting Chat-role vetting for plan inclusion)
- Description: Mode B ("Show me the signals") rendered as a Bloomberg-terminal-style information-dense interface rather than soft consumer-app UI. Confirmed elements from prior discussions: dark theme, retro-terminal feel, multiple resizable/splittable panes or tabs, heavy use of tables, compact metrics, color-coded signals (green = strong, amber = situational, red = traps), a command bar / quick-query input at the top, a "ticker" or live-updating valuation pane for high-impact cards or archetype density, minimal chrome and maximum signal, monospace or clean condensed sans, subtle grid lines, scannable data layout.
- Adjacent: SKILL.md Mode B framing ("surface card quality, archetype tension, splash candidates, role coverage — let the human decide"); existing `oracle_app.py` Streamlit UI (legacy synergy graph, to be re-wired); "Design philosophy — human elements" entry below
- Open questions: Does the aesthetic apply only to Mode B, or also to Mode A's deeper-engagement surface? Does Streamlit support the density required, or is a different rendering vehicle needed?
- Cowork note: Headline UI direction. Mode A UI design is explicitly parked per Phase 10 kickoff; this entry doesn't change that, but it does set direction for when Mode A/B design phases land.

---

### UI direction — Classic MTG card naming convention for features

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions); confirmed by Anthony 2026-05-22
- Status: raw (specifics confirmed; awaiting Chat-role vetting for plan inclusion)
- Description: UI tabs, sections, and features named after classic main-line MTG cards rather than set-specific or thematic naming. Provides recurring thematic cohesion and easter-egg potential without breaking immersion. Confirmed Tutor → feature mapping: Demonic Tutor → learning / synergy exploration ("teach me this archetype"), Vampiric Tutor → search / query bar / card lookup, Mystical Tutor → signals / Mode B panel, Enlightened Tutor → deckbuilding guidance / reasoning pane, Worldly Tutor → splash / color exploration, Personal Tutor or Imperial Seal → personal Vault integration / saved builds.
- Adjacent: Bloomberg-terminal aesthetic entry above; "Design philosophy — human elements" entry below
- Open questions: Does the convention extend beyond Tutors (e.g., Sol Ring → economy/valuation, Brainstorm → quick-look helper) or stay scoped to a single card family? When does the mapping get locked into the codebase (string constants? config file? at first Mode A/B design phase?)
- Cowork note: Tutors are a defensible focal family because they unify around the "find what you need" theme — appropriate for tools that search, surface, or guide. Extending to other card families would require similar thematic coherence per family.

---

### Feature — Graph view of synergies (NetworkX rendered)

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions)
- Status: raw
- Description: Visual rendering of synergy graphs already produced by the existing pickled-graph layer, surfaced as a UI element rather than backend-only. Lets the user see card-to-card synergy structure in a sealed pool or deck.
- Adjacent: Existing synergy graph layer in `oracle_app.py` (legacy); Stage 3 LP objective integrates synergy graphs + archetype premiums (SKILL.md Stage 3).
- Open questions: Read-only viewer or interactive (filter by archetype, color, role)? Hover for card details? Does it consume the same synergy graph the LP uses, or a different abstraction layer for human consumption?
- Cowork note: Reuses existing pickled-graph data; relatively low new-backend-cost; high UI-design-cost. Natural fit for a Mode B pane in the Bloomberg aesthetic.

---

### Feature — RAG-powered card explanations / commentary

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions)
- Status: raw
- Description: RAG (retrieval-augmented generation) layer over card text plus Anthony's notes / Vault content, surfacing card-specific commentary and explanations contextual to the current pool or archetype. Goes beyond rules-text reading — pulls in archetype context, Anthony's prior insights on the card, common interactions.
- Adjacent: Stage 1 LLM override already uses LLM for low-confidence card scoring — RAG would be a richer evolution of similar pattern; "Anthony's Daily Thoughts & Ideas Vault" integration entry below
- Open questions: What corpus to index (Scryfall oracle text? rulings? Anthony's notes? community sources?); local vs. API embedding model; freshness/refresh cadence; UI surface (sidebar? hover? dedicated pane?)
- Cowork note: Distinct from Stage 1 LLM override in purpose — Stage 1 produces a numeric quality score, this would produce qualitative commentary. Worth scoping carefully before commitment; RAG infrastructure is non-trivial.

---

### Feature — "What if I swap this card?" deck simulation

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions); Cowork Session 3 ("post-Stage-3 card-swap interaction") confirms same direction
- Status: raw
- Description: Allow the user to swap a card in a built deck and see the cascading effect on curve, role coverage, archetype density, and overall deck score. Real-time feedback on hypothetical changes. Per Cowork Session 3, mentioned as Mode B v2/v3 work (Mode B v1 was scoped to just the post-Stage-2 config-pick checkpoint).
- Adjacent: Stage 3 LP already produces scored decks; Mode B design entry (post-Stage-3 swap is structurally a Mode B v2/v3 feature); Mode A collaborator UX patterns entry (manual override pattern is a simpler version of swap interaction)
- Open questions: LP re-run cost — is it fast enough for interactive use, or does it need a faster swap-specific heuristic? Single-swap or multi-swap (drag-and-drop builder)? Sits in Mode A (manual override) or Mode B (post-Stage-3 walkthrough) — likely both with different entry points.
- Cowork note: Natural Mode A power-user feature AND a Mode B v2/v3 feature. Speed of feedback is the main implementation question. Stage 3 LP would need to support fast partial re-solve for this to feel interactive.

---

### Backend — Graph database for long-term synergy storage

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions)
- Status: raw
- Description: Replace pickled synergy graphs with a graph database (Neo4j, KuzuDB, or similar) for long-term storage and richer querying of card-to-card synergy relationships across sets.
- Adjacent: Existing pickled-graph layer; Stage 3 LP synergy integration; multi-set support implied by per-set workflow (Phase 9/10)
- Open questions: Is the pickled-graph approach hitting real scaling pain, or is this premature? What query patterns would graph DB enable that pickle can't? Operational cost (hosting a graph DB) vs. local-file simplicity.
- Cowork note: Probably premature given current N=1 calibrated set. Revisit at N≥3 when cross-set synergy queries become meaningful. Could be a Phase 10b+ consideration paired with transfer-prior loader work.

---

### Feature — Per-card valuation / market-aware pricing layer

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions)
- Status: raw
- Description: Surface per-card valuation in the UI (likely via the Mode B "ticker"-style pane referenced in the Bloomberg aesthetic entry). Goes beyond base_quality toward market-aware pricing — recognizes that a card's value to a collector / trader / sealed-player can diverge from its pure quality score.
- Adjacent: SKILL.md "What The Oracle Is" mentions valuation alongside decision; Anthony's collector / sealed-market interest (SKILL.md Creator Context)
- Open questions: Pricing data source (Scryfall has tcgplayer integration; MTGGoldfish; other?); refresh cadence; whether valuation drives any pipeline decision or is purely a surfaced signal; how it interacts with `base_quality` (probably as a separate dimension, not blended)
- Cowork note: This was a Mode B implicit feature in Grok's summary but worth its own backlog entry because it's a real product-direction commitment. Don't blend valuation into `base_quality` — they're different axes.

---

### Scope expansion — Daily strategist / briefing surface

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions)
- Status: raw
- Description: Extend The Oracle beyond sealed deckbuilding into a daily strategist / briefing tool that integrates local Rochester signals (weather, local events?), Anthony's sealed pools, market/MTG finance angles, and other personal-context inputs into a structured morning briefing. Use case Anthony already runs through Grok.
- Adjacent: SKILL.md "What The Oracle Is" is scoped tightly to sealed deckbuilding — this is a meaningful scope expansion; "Anthony's Daily Thoughts & Ideas Vault" entry below
- Open questions: Is this The Oracle, or a separate product that shares some backend? Scope creep risk vs. user-value-add; what makes a sealed deckbuilding tool the right host for this vs. a standalone briefing app
- Cowork note: Scope-distant from current pipeline work (Stages 0-5, Mode A/B). Most likely lives as a separate product or a much-later add-on. Worth capturing the direction but not at risk of inflating Phase 10/11/12 scope. Vetting should specifically consider "is this The Oracle or is it a sibling product?"

---

### Integration — "Anthony's Daily Thoughts & Ideas Vault"

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions)
- Status: raw
- Description: A private pane or prompt library that feeds personal notes / thoughts / questions into Oracle queries. Becomes a feedback loop where Anthony's reflections inform RAG queries, deck-building reasoning, or future briefings.
- Adjacent: RAG-powered card explanations entry above; Daily strategist entry above; "Personal Tutor / Imperial Seal" UI naming hook
- Open questions: What format does the Vault take (markdown files? a database? Notion integration?); how does it stay private vs. project-tracked; what's the read path into Oracle queries
- Cowork note: Coupled with RAG and Daily strategist entries; likely a single later-phase project rather than three separate features. Useful to capture independently for now since the three might separate during vetting.

---

### UI direction — Recurring motifs and easter eggs (MTG-flavored)

- Captured: 2026-05-22
- Source: Grok (consolidated summary of prior discussions); confirmed by Anthony 2026-05-22
- Status: raw
- Description: Subtle, MTG-flavored recurring visual or naming motifs across the tool — not TMNT-style or set-specific. Patterns that reward attention without breaking immersion. Examples not yet enumerated; would be designed alongside the Bloomberg aesthetic and Tutor naming convention.
- Adjacent: Bloomberg-terminal aesthetic entry; Classic MTG card naming entry; "Design philosophy — human elements" entry below (this entry is a concrete expression of that philosophy)
- Open questions: Concrete examples (so far this is direction without specific motifs in mind); scope (loading screens? section dividers? error messages?); risk of over-cute
- Cowork note: Probably folds into a broader "Mode A/B UI design spec" entry when those get drafted, rather than staying a standalone backlog item. Keep separate for now since the design phase doesn't exist yet.

---

### Design philosophy — human elements and personal-preference catering

- Captured: 2026-05-22
- Source: Anthony direct statement 2026-05-22 ("I am probably somewhere on the spectrum as are many MTG players, it is important to me for this tool to convey 'human' elements and cater to personal interests or preferences")
- Status: raw (design-intent commitment; anchors multiple specific design decisions)
- Description: The Oracle's design carries human elements rather than presenting as a sterile algorithmic tool. Catering to personal interests and preferences — including aesthetic preferences, naming preferences, motif preferences — is part of the value proposition, not a polish concern. Rooted in Anthony's neurodivergence (and the observation that many MTG players are similarly somewhere on the spectrum) and his preference for pattern and motif structure. Anthony is the canonical user; design choices that resonate with his preferences likely resonate with the player demographic the tool targets.
- Adjacent: Bloomberg-terminal aesthetic entry (a specific expression of the philosophy — information-dense, signal-rich, pattern-respecting); Classic MTG naming entry (another specific expression — coherent thematic family, rewarding attention); Recurring motifs entry (concrete expression at the visual/UX layer); SKILL.md Creator Context section already documents Anthony's MTG player + collector + competitive-strategy background, which informs the user persona
- Open questions: How to balance "human elements" against discipline (the tool can't compromise structural correctness for vibe); how to communicate this design intent to friend-group reviewers so they evaluate UX against the right rubric, not a generic SaaS rubric
- Cowork note: This is foundational — multiple specific UI entries (Bloomberg aesthetic, Tutor naming, motifs) are concrete expressions of this philosophy. When any of those graduate from raw to vetted, vetting should reference this entry as the underlying design-intent anchor. Worth folding into the eventual Vision doc when that gets formalized.

---

### Stage 1 scoring refinements (multiple sub-items)

- Captured: 2026-05-22
- Source: Cowork Session 1 (2026-04-30)
- Status: raw
- Description: A cluster of related Stage 1 (`card_quality_scorer.py`) refinements surfaced during a discussion of the Blech / Loafing Pest quality gap. The system detects mechanical category but not scope or efficiency of effect. Sub-items:
  - **`effect_scope` dimension on RoleMatch.** Tag regex matches as `scope: all` vs `scope: single` (e.g., "buff each creature" vs "buff target creature") and apply a multiplier in `_compute_score`. Captures the magnitude difference between broad-effect and targeted effects.
  - **Specific-vs-broad regex pattern tiers.** Write tighter regex patterns for the "strong" version of an effect and assign higher confidence; keep the broad pattern at lower confidence. Lowest-effort path to effect quality differentiation.
  - **Stat-efficiency heuristic for base card quality.** Power + toughness relative to CMC as a scoring signal independent of engine roles. Possible component of a "base quality LP term."
  - **Rarity floor.** Quick guardrail: `if rarity in ('rare', 'mythic'): score = max(score, 0.8)`. Prevents the most jarring "your bomb is noise tier" outputs. **Verified not implemented as of 2026-05-22** — no `rarity` reference in `card_quality_scorer.py`.
  - **Mana efficiency / activation cost awareness.** System has no concept of whether a recurring effect costs mana each turn or is free. A free recursion loop is mechanically superior to a mana-gated one. Architectural concept rather than a quick fix.
  - **LLM-based comparative scoring within a role (considered and deprioritized).** Use the LLM fallback not just for classification but for ranking: "is this a strong or weak lifegain payoff?" Dismissed in original discussion as too costly/slow for the regex-first pipeline. Architecturally possible; captured for completeness, not active.
- Adjacent: SKILL.md Stage 1 calibration (mean error 0.82 across 29 anchors, ALPHA_CLASS / ALPHA_EVASION / etc.); Phase 8 D4 cross-stage classifier extension lesson; the Phase 10a `base_quality` screen depends on Stage 1's accuracy for the objective floor framing to hold (entry overlap with §3a Stage 1 set-agnosticism audit)
- Open questions: Which sub-items have empirical motivation (real anchor-pool errors that current Stage 1 misses)? Quick rarity-floor patch worth shipping ahead of larger refinements? Effect-scope work likely high-value since it touches the Blech-class failure mode directly.
- Cowork note: Rarity floor is the obvious quick ship. Effect-scope dimension is next in difficulty. Stat-efficiency and mana-efficiency are real architecture additions and would likely cluster into a Stage 1 v2 refactor rather than incremental tweaks. This entry overlaps with Phase 10a §3a audit work — when the audit identifies Stage 1 features as low set-agnostic confidence, some of these refinements may surface as remediation candidates.

---

### Architecture — Directed-graph synergy + cycle detection + "goodstuff" fallback

- Captured: 2026-05-22
- Source: Cowork Session 1 (2026-04-30)
- Status: raw
- Description: Three related architecture-level concepts:
  - **Directed graph for loop/chain modeling.** Current synergy graph is undirected. True loop detection (A enables B enables C enables A) would require directed edges with types encoding "card A's death triggers card B's ability." Identified as architecturally significant but lowest priority of all surfaced issues in original discussion.
  - **Cycle detection on directed graph.** Complement to the above — once edges have directionality, standard cycle-finding algorithms could identify self-sustaining loops. P3/future at best.
  - **"Goodstuff" fallback when no archetype fits.** When all set engine fitness scores are low, the output should communicate "your pool doesn't strongly support any archetype, play your best individual cards." The low-fit warning partially addresses this, but no explicit "goodstuff" build mode exists.
- Adjacent: Existing pickled-graph synergy layer; Stage 3 LP archetype-aware construction (SKILL.md Stage 3); existing low-fit warning mentioned in original session
- Open questions: Is the Cauldron+Pest loop class (and similar) a common enough failure mode in real sealed pools to justify directed-graph investment? Goodstuff mode — is it a separate build mode, or an automatic fallback the LP exits to when archetype scores cluster low?
- Cowork note: Directed-graph work is genuinely architectural — would touch the synergy layer broadly. Goodstuff fallback is a more targeted feature and probably ships independently. Worth keeping clustered in one entry since the directed-graph concept enables better goodstuff signal (knowing whether weak archetype scores are due to no synergies vs. wrong-direction synergies).

---

### Product positioning — value-prop framings and product-strategy principles

- Captured: 2026-05-22; updated 2026-05-22 with Cowork Sessions 2 / 3 / 5 additions
- Source: Cowork Session 1 (2026-04-30); Cowork Session 2; Cowork Session 3; Cowork Session 5
- Status: raw
- Description: Multiple positioning principles surfaced across sessions, each capturing a distinct framing of what The Oracle is or how it should be positioned:
  - **Time-saving framing.** Anthony's own framing of the sealed optimizer's value: "shortcut to building the best deck on paper" — skip the 20 minutes of agonizing over the build and arrive at the structurally strongest option faster. Distinct from the "outputs clearly better than..." framing currently in SKILL.md.
  - **Revenue / package positioning.** Sealed optimizer alone is a narrow market (Arena sealed players who want optimization). Full package (synergy graph + PPR scanner + sealed optimizer) targeting both Arena players and paper collectors/traders is more defensible commercially.
  - **"Two products, one pipeline" thesis.** The Mode A / Mode B duality itself is the product framing. Currently slogan-level in SKILL.md; has not been written up as a thesis explaining why the duality matters, what each mode does best, and how they reinforce each other.
  - **"Anthony is the calibration authority."** Calibration discipline rule that doubles as a positioning principle. The tool defers numeric judgment to the user rather than asserting confidence the framework can't warrant.
  - **"Show me what's interesting in my pool" as Mode B's wedge.** The differentiation angle for Mode B — discovery / signal-surfacing as the product, not deck-building.
  - **Competitive landscape — Untapped.gg as anchor.** "Most sealed deckbuilders are stat-driven, not synergy/quality-driven." The Oracle's wedge is synergy and quality framing.
  - **"Real collaborator vs. black box" as product philosophy.** Reinforces calibration-authority and collaborator-UX directions.
  - **Sealed market / collector interest as secondary product angle.** Mentioned in skill bio; not developed into a feature direction. Per-card valuation entry is the closest concrete expression.
  - **"Lack of this type of analysis in the community" as market differentiator (Cowork Session 5).** Anthony's observation that LLM-driven set profiling is underexplored in the MTG community. Potential market wedge — the Oracle would be doing something the community doesn't currently see at this depth.
  - **Per-set automation pipeline as competitive moat (Cowork Session 5).** The Phase 10 per-set workflow itself is positioning content — if the Oracle can profile and calibrate a new set within day-3 of release while competitors take weeks, the workflow is the moat.
  - **Audience segmentation by tier (Cowork Session 5).** Three candidate audience tiers surfaced via Grok: casual sealed player (low willingness to engage with depth), competitive grinder (wants day-1 calibration to gain edge), content creator (wants the analysis to share with audience). Segmentation not formalized; competitive grinder + content creator both want day-1 data per Grok's framing.
- Adjacent: SKILL.md "What The Oracle Is" (current framing); per-card valuation entry; daily strategist entry; Design philosophy — human elements entry; Mode B design entry; "Evolving Oracle" temporal product concept entry below (the per-set automation moat becomes evolving Oracle's user-facing manifestation)
- Open questions: Is the time-saving framing strong enough to lead with? Does the package strategy require commercial intent at all? "Two products one pipeline" thesis — Vision-doc section or standalone artifact? Audience segmentation — does the project commit to any tier, or stay personal-tool-first with segmentation as future positioning? Phase 10's day-3 target is implicitly aimed at competitive grinder + content creator tiers — worth making that connection explicit.
- Resolved questions: "PPR scanner" terminology (resolved 2026-05-22 via legacy archaeology) — refers to `ppr_scanner.py` + `ppr_validation_report.py` legacy modules powering the PPR Scanner Streamlit tab. Functional state PARTIAL post-migration (sweep CSV data-disconnected); recommended Revive with MEDIUM cost (sweep regen via Phase 10 byproduct). Full inventory: `legacy_features_archaeology.md`.
- Cowork note: Now 11 sub-items deep. This entry has grown beyond a coherent single direction and will need to split when it graduates to Vision doc — natural split lines: (a) value-prop framings, (b) audience / market positioning, (c) competitive landscape, (d) philosophical principles. For backlog the consolidated entry is fine; let the Vision doc impose structure.

---

### Mode B design — open architectural questions and deferral reasoning

- Captured: 2026-05-22; updated 2026-05-22 with Cowork Session 3 additions
- Source: Cowork Session 2; Cowork Session 3
- Status: raw (Mode B is currently deferred; this entry captures the design open questions + the explicit deferral reasoning + measurable trigger conditions for revisiting)
- Description: Mode B has slogan-level framing in SKILL.md ("Show me the signals — surface card quality, archetype tension, splash candidates, role coverage, let the human decide") but no design. Cowork Session 3 made the explicit case for Mode B deferral; below captures both the open design questions and the deferral reasoning.
- **Open design questions (Cowork Session 2):**
  - **Collaborative-not-black-box framing.** Anthony's own framing: Mode B should feel collaborative, not "just a black box" answer machine. The pool produces several signals and the user picks which path to take. UX philosophy that constrains all architectural choices below.
  - **"Signals" as the user-facing primitive.** Mode B's output unit is signals, not decks. Signals identified (non-exhaustive): card quality, archetype tension, splash candidates, role coverage, curve gaps, role coverage holes, splash bombs, win conditions. The set of signals is itself a design choice.
  - **Presentation model fork.** Two distinct presentation paradigms surfaced but not chosen: "3 paths, pick one" (prescriptive) vs. "7 signals, build your own conclusion" (information-dense). Very different products — UI density, decision burden, and how prescriptive the tool feels all flow from this choice.
  - **LP-short-circuit vs. LP-plus-presentation-layer fork.** Mode B might short-circuit Stage 3 LP entirely (would force Stage 3 to be decomposable / inspectable). OR Mode B might run alongside the LP (let Stage 3 stay LP-shaped, treat Mode B as a presentation layer). Real architectural choice not yet made.
  - **Decomposable-vs-monolithic Stage 3.** Follows from the LP-vs-presentation-layer fork.
  - **User-consultation placement.** After Stage 2's top-3 output, after Stage 3 produces a candidate, both, or neither. Different answers imply very different products.
  - **Stage 5 output divergence.** Separate code paths for Mode A vs Mode B, or just different rendering of same Stage 1-4 results. Open.
- **"Deep mode" v2 enhancement (Cowork Session 3):** LP-per-branch as a user-toggle option for higher-confidence choice presentation. Surfaces when user wants the tool to do real solver work behind each signal-branch before committing.
- **Deferral reasoning — "Mode A rationale panel as 80% of Mode B's value" (Cowork Session 3):** Explicit positioning argument that a rich, transparent Mode A delivers most of Mode B's transparency value without requiring the interactive multi-step flow. This is WHY Mode B got deferred. The deferral is not "Mode B is wrong" but "Mode B's marginal value over a transparent Mode A doesn't justify the build cost yet."
- **Measurable trigger conditions for revisiting the deferral (Cowork Session 3):**
  - **User routinely disagrees with Mode A's auto-picks.** If Anthony (or future users) consistently overrides Mode A's choices, that's the signal Mode B's interactive flow would deliver real value. Measurable via override frequency in Mode A logs.
  - **User base expanding beyond N=1.** Multi-user scenarios make the walkthrough format more justifiable. The interactive flow's value scales with the number of users; for N=1 the rationale panel is sufficient.
- Adjacent: SKILL.md Mode A/B framing (slogan-only); Bloomberg-terminal aesthetic entry (Mode B's UI vehicle assumes information-dense presentation, leans toward "7 signals" model); Mode A collaborator UX patterns entry (similar collaborator-not-black-box framing for manual overrides — the "rationale panel" enhancement that defers Mode B lives here); product positioning entry (calibration authority principle reinforces the user-as-decider stance); Frontend platform decision entry below (Streamlit's rerun-everything model is the technical reason Mode B can't be done well in the current stack); "What if I swap this card?" entry (post-Stage-3 card-swap interaction is functionally a Mode B v2/v3 feature)
- Open questions: Does the "signals" framing lock the presentation-model fork toward "7 signals build your own"? Does decomposable Stage 3 require a meaningful refactor of `stage3_lp.py`, or is the LP's intermediate state already inspectable enough? Friend-group review on Mode B paradigm choice would be useful when scheduled.
- Cowork note: This is the single biggest unresolved architectural cluster in the project, currently DEFERRED on the explicit "Mode A rationale panel covers 80% of value" reasoning. Stage 3 design is downstream of Mode B (Cowork Session 2: "write the Mode B brief first, then Stage 3"). Phase 10a/b don't block — they're profiler/screen work — but any future Stage 3 v2 refactor does block on Mode B design. The two measurable triggers above are the right way to know when to undefer rather than relying on gut.

---

### Architecture — Format-overlay architecture for Stage 1

- Captured: 2026-05-22
- Source: Cowork Session 2 (referenced as TaskList #12, still pending; context "isn't in any repo doc beyond a TaskList line")
- Status: raw (context-thin; needs more context from prior sessions to flesh out)
- Description: Format-overlay architecture for Stage 1 (`card_quality_scorer.py`). Single TaskList-reference exists; the architectural concept and what problem it solves are not documented in the repo. Best guess from naming: a layered overlay system that lets Stage 1 produce format-aware quality scores (sealed vs. constructed vs. Commander vs. draft) rather than a single sealed-centric score. May be related to the Beyond-sealed format support entry — if so, format-overlay is the implementation mechanism for supporting multiple formats.
- Adjacent: Beyond-sealed format support entry (likely the same architectural direction); SKILL.md Stage 1 (currently sealed-calibrated; the format-overlay would generalize this); Stage 1 scoring refinements entry (mana-efficiency awareness specifically — that may be a format-conditional feature since mana economy matters differently across formats)
- Open questions: What problem does format-overlay solve concretely? Is it a code refactor (single Stage 1 module with format-conditional logic) or a separate-modules approach (Stage 1 per format with shared interfaces)? What's TaskList #12's actual specification — needs context recovery from Cowork sessions or Anthony's memory.
- Cowork note: Captured because Cowork Session 2 surfaced it explicitly. Context is thin enough that this entry primarily exists to keep TaskList #12 from being forgotten. Worth flagging during Cowork Session 3+ processing to see if more context exists in those sessions. If Beyond-sealed format support and format-overlay turn out to be the same direction, can consolidate at vetting time.

---

### UX — Mode A collaborator patterns (manual overrides, deck variations, collaborator philosophy)

- Captured: 2026-05-22
- Source: Cowork Session 1 (2026-04-30); "collaborator" word referenced in earlier continuation brief but UX implications not spelled out
- Status: raw
- Description: A cluster of UX patterns for Mode A that all support a "collaborator, not oracle" interaction model:
  - **Collaborator philosophy.** Users should feel agency in the process, not that they're being handed an answer from a black box. Tabbed multi-archetype output is step one; manual overrides and gameplan presets are the next layer.
  - **Manual overrides in the optimizer.** User locks in or locks out specific cards; optimizer re-solves around those constraints. `ModifierSet` has `must_include` stubbed in code, but the UI for interactive card locking doesn't exist. Should also support `must_exclude` symmetrically.
  - **Deck variations as UX concept.** Show the same archetype built multiple ways (e.g., aggressive Prismari vs. controlling Prismari) rather than just one answer. Tabbed output across archetypes partially addresses this; doesn't yet address within-archetype variation.
- Adjacent: SKILL.md Mode A framing; Phase 7 hard LP must_include constraints (the code-level capability exists); "What if I swap this card?" simulation entry (closely related — both let the user explore alternatives)
- Open questions: Manual override UI form factor (checkbox in a card grid? drag-and-drop builder? command bar input as in the Bloomberg aesthetic?); how within-archetype variations are generated (different LP runs with different gameplan presets? user adjusts a slider?); how output communicates "this card was included because X" reasoning at the level of detail a collaborator interaction requires
- Cowork note: Strong fit with Bloomberg-aesthetic entry (command-bar manual override) and the "human elements" design philosophy. Probably the largest Mode A UX work cluster once design phases land.

---

### Evaluation methodology — three-build comparison + per-game notes + iterative friend-review + community references

- Captured: 2026-05-22; updated 2026-05-22 with Cowork Session 4 additions
- Source: Cowork Session 1 (2026-04-30); Cowork Session 4
- Status: raw
- Description: Evaluation discipline concepts surfaced but not fully formalized:
  - **Three-build comparison framework.** For each pool, compare Oracle build vs. Anthony's gut build vs. 17Lands-naive build. Focus on card-level disagreements, not win-rate statistics. Question to ask: "which cards differ, and who was right?"
  - **Per-game notes as testing data.** Record not just pool/build/W-L but specific in-game observations: "this card underperformed because X," "wished I had Y from the exclusions list," "drew Z but couldn't cast it." Format not defined.
  - **Bug-vs-tuning phase transition observation.** When "way off" outputs shift from being caused by bugs to being caused by tuning, the development process fundamentally changes. Bug fixes are binary; tuning is continuous with tradeoffs. Anthony was at that transition point on 2026-04-30; Phase 8 LP coefficient calibration is exactly tuning work.
  - **Iterative friend-review cadence (Cowork Session 4).** Friend-group review is iterative, not one-shot: first lighter pass on anchor data, heavier pass after LP outputs are presentable. Currently documented in task #13 description but not as a "rolling expert review" cadence. Distinct from the project-wide architecture review framing in PROJECT_STATE.md — that's milestone-based; this is per-deliverable.
  - **Community / domain expertise references (Cowork Session 4).** Limited Resources podcast as MTG expertise reference for archetype / card-evaluation calibration. 17lands is already covered in Phase 10b stub for community win-rate data; the podcast is qualitative domain depth rather than aggregated stats — different role, different value.
- Adjacent: Phase 9 friend-group review at decision gate (milestone-based architecture review); Phase 8 calibration anchors discipline; 17Lands ingestion entry (Phase 10b — provides community-data input for three-build comparison's third leg); Real-play calibration data assets entry below (the broader pool-history data that iterative friend-review could draw on); Tournament-outcome calibration entry below (the long-tail ground-truth source)
- Open questions: Where does three-build-comparison live (script? notebook? artifact format)? Per-game notes format (CSV, markdown per pool, structured JSON)? Should three-build comparison run automatically as part of the Phase 10 per-set workflow? How does Limited Resources content actually enter the calibration loop — listen-and-extract Anthony-driven, or structured ingestion (transcripts)? What's the cadence delta between "lighter anchor-data pass" and "heavier LP-output pass" — same friends both passes, different subset, both?
- Cowork note: Three-build comparison overlaps with Phase 10's generalization-test acceptance approach (reference build vs. profiler output). Bug-vs-tuning observation is a project insight worth preserving. Limited Resources is a "captured because Anthony surfaced it" reference; it doesn't have a concrete workflow yet. Iterative friend-review cadence is more detail than current docs capture — worth threading into eventual Vision-doc or process-doc work.

---

### Beyond-sealed format support (anchor cards, constructed, commander, draft pick advisor)

- Captured: 2026-05-22
- Source: Cowork Session 1 (2026-04-30); some items referenced as in `user_oracle_use_case.md` but that file does not exist in repo as of 2026-05-22 — captured here instead
- Status: raw
- Description: A cluster of beyond-sealed format-support ideas, all gated on Anthony's MTG engagement evolving (paper play, Commander play, etc.):
  - **"Anchor cards" for open formats.** Feature concept for more wide-open formats outside a single set, offering "creative / discovery type of output and analysis." Single mention in original session; no design or definition exists.
  - **Constructed deck-builder.** Archetype + budget constraints for Pioneer / Modern. Conditional on Anthony starting paper play.
  - **Commander card-swap finder.** Cost-effective swap recommendations for Commander decks. Conditional on Anthony playing Commander.
  - **Draft pick advisor.** Pick-by-pick advisor during draft (vs. Oracle's current post-draft pool optimization). Gap is implicit in the sealed/draft event framing but never explicitly raised.
- **2026-06-18 Chat-role format-expansion verdicts** (Chat-role idea-dev session; vetted candidates, not plan changes — sequencing is Anthony/Cowork's call):
  - **A3 — Paper prerelease sealed (VETTED).** Largest sealed-native TAM expansion: recurring, in-person, time-pressured, pure sealed, directly served by the existing engine. This is a *venue* expansion (paper, in-person) of the format the Oracle already does best, not a new format. Hurdle: pool input — solved by camera / image-recognition; validated as tractable by existing tools (Quiet Speculation's ION scanner, Delver Lens). Recommended as the strongest format-axis expansion.
  - **A4 — Draft expansion (VETTED, with positioning correction).** Build on the sealed model; reuses the engine; relevant even at top events (PTs include draft rounds). Positioning correction recorded: NOT "more empirical than 17Lands" (can't out-data the data king) but structural + pool-conditional + day-one, where 17Lands is aggregate + unconditional + lagging. Strategy: blend the structural signal with 17Lands data rather than oppose it; own the early and conditional slices.
  - **A7 — Standard constructed (CONSIDERED → recommend DE-PRIORITIZE; reasoning recorded to avoid relitigation).** Most crowded / most-solved space (Untapped, MTGGoldfish, 17Lands, creator meta — all free/fast), worst fit for the fixed-pool LP engine (open-pool → future LLM per the vision doc), and the qualifier-stakes sliver is tiny and already over-served by aggregated ladder data. The qualifier-stakes instinct is sound but better aimed at Limited (top events include draft). Supersedes/sharpens the "Constructed deck-builder" sub-item above for the *Standard* case specifically.
  - **A8 — Commander (PARKED — furthest future).** Biggest prize (largest, highest-spend, real deckbuilding pain) but hardest. Deeper blocker recorded beyond the existing "Commander card-swap finder" framing: the success criterion is subjective (table-appropriate power level / rule zero), NOT a computable maximum — a fuzzy objective layered on top of open-pool combinatorics.
- Adjacent: Daily strategist entry (similar scope-expansion territory); Bloomberg-terminal aesthetic (the UI vehicle for any of these); Coaching / trainer mode entry below (the non-format mode that came out of the same 2026-06-18 session); Commercial — revenue sizing + money-axis-before-format principle entry below (the Chat verdict that money-axis expansion should precede format-axis expansion directly bears on sequencing these); SKILL.md Creator Context (Anthony's MTG engagement is current sealed-focused; paper play and Commander are conditional)
- Open questions: Anchor cards — what does this concretely mean (a card the deck is built around? a starting point for discovery exploration?); draft pick advisor's pick-by-pick logic vs. Oracle's pool-aware reasoning; whether to think of these as separate products or modes of the same Oracle backbone
- Cowork note: All conditional on Anthony's engagement evolving. Capture but don't actively design. Closer to "scope expansion candidates" than "near-term features." `user_oracle_use_case.md` was referenced as containing some of this content; that file doesn't exist in the repo, so the content is captured here as the canonical home.

---

### Frontend platform — Streamlit replacement for Mode B vehicle

- Captured: 2026-05-22
- Source: Cowork Session 3
- Status: raw
- Description: When Mode B undefers, the current Streamlit-based `oracle_app.py` is structurally a poor fit. Two specific reasons surfaced:
  - **Streamlit's rerun-everything state model fights multi-step interactive flows.** Mode B's collaborative walkthrough requires preserved state across user choices and intermediate solver runs; Streamlit's rerun-on-every-interaction model means complex Mode B flows require ugly state-management workarounds or never feel responsive.
  - **Framework candidates floated.** FastAPI + React (heavier but full control over state, density, interactive components) or Gradio (lighter, designed for ML demos, mid-density UI). Neither is locked in; both are candidates worth evaluating against the Bloomberg-terminal aesthetic requirements.
- Adjacent: Bloomberg-terminal aesthetic entry (the UI density and pane-based layout requirements implied by the aesthetic likely exceed what Streamlit comfortably supports — this is the technical reason that aesthetic discussion needs a platform discussion alongside it); Mode B design entry (the framework decision is downstream of Mode B's design choices — what user-flow shape does Mode B actually need?); SKILL.md mentions Streamlit deprecation as a held item ("Streamlit deprecation; only blocks if/when UI re-wires to new pipeline")
- Open questions: FastAPI+React vs Gradio vs something else (Reflex? Solara? Plotly Dash?); does the platform decision need to be made before Mode B design, or can Mode B design proceed framework-agnostic and pick the vehicle at implementation time? Cost of porting the existing Streamlit UI vs. greenfield rebuild on the new framework.
- Cowork note: Tied to Mode B undeferral — if Mode B stays deferred indefinitely, the Streamlit replacement decision can stay deferred too. The Mode A rationale panel that delivers "80% of Mode B's value" likely runs fine on Streamlit. Framework discussion only becomes urgent when Mode B's interactive flow becomes urgent.

---

### Stage 3 — Archetype-specific lean axes (per-archetype lean dimensions)

- Captured: 2026-05-22
- Source: Cowork Session 3 (referenced in brief §8 as a one-liner; broader concept not developed)
- Status: raw
- Description: Current Stage 3 uses a global aggro/midrange/defensive lean axis. Some archetypes have lean dimensions that don't fit the global axis cleanly. Concrete example from Session 3: "Lorehold flashback graveyard-heavy vs. midrange beats" — both are valid Lorehold builds, both occupy different positions on a graveyard-emphasis axis that doesn't exist in the current global lean framework. The idea is to define per-archetype lean dimensions where the global axis breaks down.
- Adjacent: SKILL.md Stage 3 archetype tier multipliers (current global axis underlies tier scoring); SKILL.md Stage 2 archetype assignment (per-archetype lean would feed back into how Stage 2 ranks configs); Mode A collaborator UX entry (deck variations — same archetype built multiple ways — overlaps directly; archetype-specific lean is the substrate that makes the variations meaningful); Phase 8 D5-B curve gate relaxation (curve targets are already per-pool; per-archetype lean is the next granularity layer)
- Open questions: Are lean dimensions universal-but-fluid (every archetype has aggro/midrange/control AND archetype-specific axes) or strictly per-archetype (Lorehold has graveyard axis; Witherbloom has go-wide-vs-go-tall axis; etc.)? How does Stage 2 evaluate configs when each archetype has different lean dimensions to score on? Calibration cost — each archetype needs its own anchor data to define lean dimensions.
- Cowork note: Real Stage 3 calibration extension. Stage 3 is currently calibrated v1 post-Phase-8; this would be a v2 direction. Coupled with deck variations (Mode A UX patterns entry) — implementing per-archetype lean axes provides the variation substrate that the UX surfaces. If user-base expands beyond N=1, lean-axis differentiation becomes more valuable since different users prefer different leans within the same archetype.

---

### Calibration — Statistical / mathematical derivation of archetype-specific curve targets

- Captured: 2026-05-22
- Source: Cowork Session 3 (Anthony's stated interest during Q3 design discussion; only the empirical-anchor approach is captured in brief §8)
- Status: raw
- Description: Phase 8 derived per-pool curve targets from Anthony's reference decks (empirical-anchor approach). Cowork Session 3 surfaced an alternative: statistical / mathematical derivation of archetype-specific curve targets from data rather than from manual anchors. Could be a distribution fit, regression against archetype features, or a learned model — Session 3 didn't specify methodology.
- Adjacent: SKILL.md Stage 3 per-pool curve targets (current state — empirical-anchor-derived); SKILL.md Design Philosophy ("anchors before formulas" — this entry is essentially asking when the "formulas" step earns the right to replace the anchors); Archetype-specific lean axes entry (curve targets and lean dimensions are related parameters that vary per archetype); transfer-prior loader entry (Phase 10b — transfer priors are a statistical / mathematical mechanism for cross-set parameter derivation; this entry is the within-set analog)
- Open questions: What's the data source — Anthony's reference decks across multiple sets (depends on N≥2 calibrated sets)? 17lands meta data (depends on Phase 10b ingestion)? Frontier-model outputs? What's the methodology — distribution fitting, regression, ML model? Does statistical derivation replace empirical anchors, or supplement them as a sanity check? When does this earn the right to ship vs. empirical-anchors-are-sufficient?
- Cowork note: Tension with the "anchors before formulas" discipline — this is essentially asking when the formulas earn primacy. Probably blocked on N≥2 calibrated sets (same blocker as transfer-prior loader in Phase 10b). Worth re-evaluating at that milestone. Until then, the empirical-anchor approach is the right discipline.

---

### Calibration — Multi-home cards (cards spanning two archetypes)

- Captured: 2026-05-22; updated 2026-05-22 with Cowork Session 5 Phase 9 empirical-finding addition
- Source: Cowork Session 3 (brief §10 open question); Cowork Session 5 (Phase 9 empirical scale + "3+ affinity justification requirement" framing)
- Status: raw
- Description: Calibration anchor case for cards that play meaningfully in multiple archetypes — e.g., a 2-drop creature playable in both Witherbloom and Lorehold. Phase 9 LLM profiler output surfaced empirical scale: **128 of 220 SOS cards (~58%) carry multi-archetype affinity in the profiler's output**, far higher than initially assumed. This makes multi-home not an edge case but a dominant card class.
- Cowork Session 5 surfaced a concrete framework refinement: **"3+ affinity justification requirement"** — a card flagged with affinity to 3+ archetypes should require additional justification from the profiler (specific text features, role observations, or low-confidence flag) before being treated as universally relevant. Without justification, 3+ affinity may indicate profiler over-firing rather than genuine multi-archetype value.
- Adjacent: SKILL.md Stage 2 archetype tagging; Phase 7 hard LP must_include constraints (a multi-home card might be must_include in archetype A but not in B); Phase 9 LLM profiler output schema (`archetype_affinities` data structure already supports multi-home; downstream consumption may not); Stage 1 scoring refinements entry (effect_scope and confidence-weighting both relevant); Confidence-weighting entry (3+ affinity justification is confidence-weighting in disguise — uncertain multi-archetype claims get downweighted)
- Open questions: Does the 58% multi-archetype rate reflect SOS specifically (high cross-archetype-bridge set design) or generalize to other sets? How does Stage 2 handle a card with strong affinity to two archetypes — split contribution, full to both, or chosen-archetype-only? Does the LP need archetype-conditional must_include? Does Stage 3 archetype premium need multi-home logic? The "3+ affinity justification" rule — does it produce a measurably better profile output, or just constrain prompt behavior?
- Cowork note: Real calibration question that touches Stages 2 and 3 both, AND informs Phase 10a's profiler prompt design. The 3+ affinity justification rule is a concrete prompt refinement candidate — could be folded into Phase 10a §4.4 prompt engineering work if the §3a/§3e investigation surfaces multi-archetype over-firing as a failure mode. Phase 8 D4 cross-stage classifier-extension lesson applies — any solution will need explicit plumbing audit across Stages 2 and 3.

---

### Design principle — Build rationale data with LLM end-goal compatibility

- Captured: 2026-05-22
- Source: Cowork Session 3 (Anthony's directive that rationale data shape should be designed for forward LLM-polish compatibility; principle is implicit in brief §5 schema design but not stated as a guiding rule)
- Status: raw
- Description: Design principle for how rationale data structures (the "why" behind every Stage 1-5 decision) get shaped: design them so a downstream LLM can polish them into human-readable narrative, not just for current templated rendering. Implies structured data with semantically labeled fields (e.g., "this card was included because of role X with confidence Y, anchored by reference decks A and B") rather than pre-rendered strings ("Included for removal role"). The LLM-polish layer can read structured rationale and produce contextual prose; pre-rendered strings can't be re-contextualized.
- Adjacent: Phase 9 LLM profiler output schema (already structured for LLM consumption — same principle, applied to a different surface); SKILL.md Design Philosophy ("honest subjectivity elsewhere" — confidence bands, explicit flags — these are the kind of structured fields that LLM polish can use); RAG-powered card explanations entry (downstream consumer for LLM-polished rationale); Bloomberg-terminal aesthetic entry (the aesthetic's "scannable data layout" implies dense structured display — same data shape that LLM polish can also read)
- Open questions: Concrete schema for rationale at Stage 3 LP level — what fields, what semantic labels? Does the rationale schema need to be designed before Mode A v2 (rich rationale panel) work, or can it be retrofitted? What's the LLM polish layer's input contract — single-card rationale, deck-level rationale, both?
- Cowork note: Genuinely a design discipline principle, not just an idea. Worth threading into how any future rationale-generating work gets specified. Folds well into the eventual Vision doc / design-principles document. Reinforces the Phase 9 / Phase 10a profiler architecture decision (structured JSON output with low_confidence_flags, archetype_affinities, tier assignments) — that schema already follows this principle.

---

### Architecture — Multi-agent profiler team for new-set calibration

- Captured: 2026-05-22
- Source: Cowork Session 4 (raised during structural-target discussion; deeper framing not elaborated as standalone design)
- Status: raw
- Description: Evolution of Phase 10a's single-Opus-profiler architecture toward a coordinated multi-agent team. Each agent specializes — e.g., one agent profiles removal density per color pair, another handles archetype tagging, another estimates curve targets, another flags mechanically-novel cards. Agents emit calibration prescriptions like "this set's removal density is 1.2× standard" rather than raw archetype-and-tier output. Coordination layer integrates prescriptions into the same downstream schema Phase 10a profiler emits. Decomposition axes mentioned: by card type AND by mechanic (suggests grid decomposition rather than a single axis).
- Adjacent: Phase 10a profiler infrastructure (the v1 single-agent baseline this would evolve from); SKILL.md profiler architecture; transfer-prior loader entry (Phase 10b — multi-agent + transfer priors could be complementary, with agents specializing per axis and transfer priors handling cross-set coefficient inheritance); Statistical curve-target derivation entry (multi-agent decomposition is one way to operationalize the "formulas" step when N≥2+ calibrated sets exist)
- Open questions: Cost — multi-agent runs cost more than single-agent; does the calibration-prescription density justify the spend? Coordination — how do agents resolve conflicts (two agents disagree on a card's archetype affinity)? At what calibrated-set count does multi-agent earn primacy over single-agent? Does this architecture compose with the Phase 10a low-confidence flagging discipline (each agent flags its own low-confidence outputs)?
- Cowork note: Phase 10a is the right starting point — single-agent single-call. This entry captures the future architecture direction once Phase 10a's limitations show up empirically (cost too high for batch profiling, single-agent makes consistent errors that decomposition would catch, etc.). Probably a Phase 11+ direction at earliest. Calibration-prescription framing is the interesting part — current Phase 10a emits raw structure, this emits relationships like "1.2× standard" that are more interpretable.

---

### Operational — Narrow validator subagents per stage

- Captured: 2026-05-22
- Source: Cowork Session 4 (raised when setting up validator pattern as "worth bookmarking"; not formalized anywhere)
- Status: raw
- Description: Current `oracle-validator` is a generic Opus 4.6 read-only subagent that handles validator claims for all phases. Cowork Session 4 surfaced the alternative: multiple narrow validators with tighter contracts — e.g., `oracle-stage1-validator` (Stage 1 scoring claims only, can validate specific coefficient ranges and anchor errors), `oracle-stage2-validator` (Stage 2 archetype-selection claims), `oracle-stage3-validator` (Stage 3 LP claims, can check structural gates and tunable-axis fails directly). Each narrow validator has a tighter prompt and stronger contract than the generic.
- Adjacent: SKILL.md operational discipline (oracle-validator subagent gate); Phase 10a §7 validator claims (current single-validator approach); the narrow-validator-per-stage pattern would compose well with Phase 10a's per-subsection validator gates
- Open questions: Maintenance cost (N validators to keep aligned with stage code changes vs. 1); when does the project benefit from narrow validators — at what scale of validator-claim complexity does the generic validator's slack become problematic? Does narrow-validator-per-stage compose with multi-agent profiler (which is similar architectural pattern at a different surface)?
- Cowork note: Operational scaling pattern. Generic `oracle-validator` is currently sufficient and works well per Phase 8 / 9 / 10a usage. The narrow-validator pattern earns its right at the point where (a) validator-claim complexity per phase exceeds what one generic prompt can handle well, or (b) different stages have different validation contracts that benefit from specialization. Not pressing.

---

### Calibration — Tournament-outcome ground truth + contested-card play-record analysis

- Captured: 2026-05-22; updated 2026-05-22 with Cowork Session 5 contested-card sub-item
- Source: Cowork Session 4 (tournament-outcome framing); Cowork Session 5 (play-record analysis on contested cards as inter-rater calibration mechanism)
- Status: raw (currently blocked on data availability)
- Description: Two related ground-truth-via-play-data concepts:
  - **Aggregate tournament-outcome calibration (Cowork Session 4).** Use actual W-L records from LP-generated decks playing against real opponents as a ground-truth source for calibration validation. Distinct from Anthony's anchor builds (which represent his judgment about strong builds, not empirical performance). Currently blocked: no W-L data for LP-generated decks at scale, and Anthony plays his gut builds.
  - **Contested-card play-record analysis (Cowork Session 5).** Targeted version of the same approach for resolving subjective disagreements on specific contested cards. Concrete example: Ennis Debate Moderator — Anthony included as must_include for Silverquill Repartee; a peer reviewer saw it as filler. The data answer: track the card's in-game performance specifically across pools where it appeared, did it cast for value, was it sided in/out, did the user wish it were a different card. Inter-rater calibration via observation rather than opinion.
- Adjacent: SKILL.md design philosophy ("validate relentlessly... real-play pools"); Evaluation methodology entry (three-build comparison + per-game notes are the workflow surface that produces this kind of data); 17lands ingestion entry (community-aggregate win-rate data — the depersonalized version of tournament-outcome); Phase 9 must_include subjectivity philosophy (the Ennis example is literally the case study that motivated reframing must_include as subjective)
- Open questions: How does Oracle generate decks Anthony actually plays — Mode A undeferred + Anthony willing to play optimizer builds? Sample size for aggregate validation (≥30 events per archetype, years of play)? Does friend-group acting as additional LP-deck-playing pool reduce data-accumulation latency? Per-game notes format (Evaluation methodology entry open question) should specifically support contested-card observation — what's the data shape that makes the contested-card analysis actually answerable?
- Cowork note: Real long-tail validation direction. Aggregate calibration sits years out; contested-card analysis is more tractable in the near term IF per-game notes capture the right observations. Worth threading the per-game notes format design (Evaluation methodology entry) to make this analysis possible without retrospective data collection.

---

### Architecture — Confidence-weighting as generalizable detection pattern

- Captured: 2026-05-22
- Source: Cowork Session 4 (implicit in Stage 1 pseudo-removal extension; not called out as reusable design pattern)
- Status: raw
- Description: Pseudo-removal detection uses a 0.4-0.9 confidence weighting where matches at different specificity tiers contribute proportionally to the final classification. The same pattern could generalize to other detection problems in the pipeline — archetype tagging (instead of binary match/no-match, weight by tagger confidence), role detection (different role-evidence patterns contribute different weights), splash-card identification (strong-bomb vs marginal-splash signal), even Stage 2 config scoring (weight each axis contribution by confidence).
- Adjacent: SKILL.md Stage 1 `is_removal` + `is_pseudo_removal` plumbing (Phase 7/8); Phase 9 LLM profiler low-confidence flags (related — both express uncertainty, but different mechanism: confidence-weighting is a continuous contribution model, flagging is a discrete attention signal); Stage 1 scoring refinements entry (multiple sub-items in there are confidence-weighting candidates, especially specific-vs-broad regex tiers)
- Open questions: Where does confidence-weighting earn primacy over hard match/no-match (some classification problems benefit from crisp decisions even if internally probabilistic)? How do we calibrate confidence values when extending the pattern to a new detector — gut, anchor data, or LLM-derived? Does the pattern need a shared utility module so detectors don't reinvent the wheel each time?
- Cowork note: Reusable design pattern worth capturing explicitly. Stage 1 scoring refinements entry should reference this — several of the sub-items there (specific-vs-broad regex, effect_scope multiplier) are confidence-weighting in disguise.

---

### Architecture — DFC and complex-card-type handling broader than name normalization

- Captured: 2026-05-22
- Source: Cowork Session 4 (mentioned briefly in schema discussion; no roadmap entry)
- Status: raw
- Description: Phase 7 made `stage3_lp.py` DFC-aware for must_include checking via name normalization (front/back face name resolution). Broader DFC handling — and adjacent complex card types — isn't elaborated. Concrete cards types that need consideration: double-faced cards (DFC) beyond simple name resolution, Adventures (one card, two playable modes — main creature + adventure spell), split cards (one card, two cast modes — fuse or split), modal DFCs / MDFCs (one card, two distinct playable sides chosen at cast).
- Adjacent: Phase 7 hard LP must_include constraints (DFC name normalization was the v1 capability here); SKILL.md scryfall-data skill (DFC handling reference); Stage 1 scoring refinements entry (effect_scope and mana-efficiency awareness may need card-type-conditional logic for these complex types); Multi-home cards entry (Adventures conceptually multi-home — main face and adventure can fit different archetypes)
- Open questions: Does Stage 1 score a DFC / Adventure by front face only, sum-of-faces, max-of-faces, or face-weighted? Does Stage 3 LP treat a DFC as one slot (current state) or evaluate both faces' archetype contribution? Does the analysis differ enough between card-type subclasses (DFC vs Adventure vs split vs MDFC) to warrant separate code paths, or is one unified "two-face card" abstraction sufficient?
- Cowork note: Real pipeline coverage gap. Each card type has different gameplay semantics — an Adventure's adventure mode contributes differently than the main creature; a modal DFC's two sides may be different colors. SOS-only calibration may have masked this since SOS's DFC distribution is what it is; new sets with different DFC density will surface coverage issues. Worth flagging during Phase 10a §3a Stage 1 set-agnosticism audit if any of these card types appear in the §3b non-SOS test set.

---

### Calibration — Anchor pool aging / calibration data lifecycle

- Captured: 2026-05-22
- Source: Cowork Session 4 (raised implicitly; not connected to per-set agent work though adjacent)
- Status: raw
- Description: SOS-specific anchor pools become historical as new sets release and Standard rotates. No work-plan entry exists for what happens to SOS calibration data after SOS leaves Standard. Two distinct questions:
  - **Anchor preservation.** Do SOS anchors stay as calibration baseline forever (the "founder data point" model), or do they get retired / archived as their relevance fades? If retired, what replaces them — the latest calibrated set, a rolling-window mean, or some weighted blend?
  - **Anchor refresh cadence.** As Anthony plays new sets via the Phase 10a workflow, his new sets become candidate anchor data. What's the policy for how new pools get promoted into the active anchor set vs. just being one-time per-set calibrations?
- Adjacent: Phase 9 / 10 per-set workflow (the system for adding NEW sets); transfer-prior loader entry (Phase 10b — transfer priors implicitly assume a "founder set" the priors derive from); Real-play calibration data assets entry below (the broader data backdrop)
- Open questions: Is SOS forever the baseline because it's the most-deeply-calibrated set, or does that role pass to a successor at some milestone? How does the friend-review iterative cadence interact with anchor aging (do friends review aging anchors or only current ones)? Does Stage 1 base_quality screening (Phase 10a) need set-conditional behavior as anchors age (the Phase 10a §3a audit may already surface this)?
- Cowork note: Adjacent to Phase 10b transfer-prior work but conceptually distinct. Transfer priors handle "how does new set inherit calibration"; anchor aging handles "what's the lifecycle of the OLD calibration." Both questions probably surface together once N≥3 sets are calibrated. Not pressing pre-N=2.

---

### Calibration data assets — MTG Arena CSV exports and SOS Sealed Pools.xlsx

- Captured: 2026-05-22
- Source: Cowork Session 4 (flagged as out-of-scope in inspection note + rebuild brief; no specific roadmap)
- Status: raw
- Description: Two data assets exist in the repo or Anthony's sealed history that aren't currently being used as calibration anchors:
  - **`test pools/` — 10 timestamped MTG Arena CSV exports.** Each is a sealed pool Anthony played; pools beyond the 6 reference-deck-paired anchor pools (Pool_1 through Pool_6 in `stage2_anchor_pools.json`). Could become additional anchor data for must_include coverage breadth, structural-gate stress-testing, or three-build-comparison fuel.
  - **`SOS Sealed Pools.xlsx` (11 sheets).** Anthony's broader sealed history beyond the 6 calibrated anchors. Each sheet presumably a pool / event. Same potential use cases as the CSV exports.
- Adjacent: Evaluation methodology entry (three-build comparison + iterative friend-review both benefit from broader anchor data); Anchor pool aging entry above (these are the "available but not active" anchor data the aging question is about); Phase 6.5 must_include schema (the data shape the anchors live in); SKILL.md Stage 2 anchor data (currently 6 pools)
- Open questions: How much delta-value do additional anchor pools provide beyond the 6 calibrated ones (likely diminishing returns)? What's the cost of promoting a pool from "data asset" to "active anchor" — reference deck construction, must_include curation, structural gates? Are these pools all SOS, or do they include other sets (would inform anchor-aging discussion)?
- Cowork note: Real available data that the calibration framework is not currently consuming. The 6 anchors were chosen for deck-pairing depth, not for breadth. If breadth-vs-depth tradeoffs surface (e.g., a friend reviewer says "your anchors over-fit Anthony's tastes; need more diverse pools"), these assets are the obvious place to draw from. Worth keeping awareness of even if not active.

---

### Terminology — "Pseudo-removal" vs. community MTG vocabulary

- Captured: 2026-05-22
- Source: Cowork Session 4 (raised in passing; Anthony didn't answer directly; term landed in brief without community-parlance check)
- Status: raw (marginal — minor design consideration)
- Description: "Pseudo-removal" is the project's term for BG-style threats that act as functional removal (e.g., a creature that exiles or destroys when entering play, or a slow-grind value engine that effectively answers opposing threats). The community parlance for the same concept may differ — "soft removal," "answers," "tempo plays" are candidates. Mismatch between project terminology and community vocabulary creates friction for friend-group reviewers and future users who think in standard MTG terms.
- Adjacent: SKILL.md Stage 1 `is_pseudo_removal` plumbing (the term is currently load-bearing in code); Phase 7/8 D4 cross-stage classifier-extension lesson (terminology consistency matters at plumbing boundaries); broader project vocabulary discipline (no documented project glossary; terms drift)
- Open questions: Is there a community-standard term for this concept, and would renaming improve clarity? Does the project benefit from a `GLOSSARY.md` that locks terminology choices with rationale (project-term vs community-term-considered-and-rejected)? Cost of renaming a load-bearing term across code + briefs + docs (probably ≥0.5 session of Claude Code work)?
- Cowork note: Marginal item but real friction source for friend-group review (one person's `is_pseudo_removal` is another person's "removal-adjacent value"). Probably folds into a broader terminology-consistency pass when Vision doc gets formalized or when friend-group review surfaces vocabulary confusion. Don't pre-emptively rename.

---

### Scope expansion — Approach E fallback product scopes

- Captured: 2026-05-22
- Source: Cowork Session 5
- Status: raw (fallback candidates if Phase 10 generalization fails; currently parked)
- Description: Cluster of narrower product scopes The Oracle could pivot to if the LLM-profiler-driven workflow fails the Phase 10a generalization test (Approach E fallback path per Phase 10a §2 corrective-iteration cap). All assume the per-set automation pipeline isn't viable and the product needs a use case where slow calibration is acceptable:
  - **Post-rotation Standard analysis.** Analyze sets after they rotate out of Standard — retrospective tier lists, archetype evolution studies, format-defining cards. Slow calibration is fine because the format is closed.
  - **Sealed format retrospectives.** Analyze sets after the format matures (~3 months post-release). Builds on accumulated player experience and 17lands data rather than racing day-1.
  - **Cube design as alternative application.** Apply Oracle's quality + synergy + archetype framework to cube curation — what cards earn cube slots, how to balance archetypes, when to rotate cards in / out.
  - **Collection valuation.** Apply Oracle's quality scoring to a user's MTG collection — what's valuable, what's playable, what to trade away. Distinct from the per-card valuation entry (which is a Mode B ticker pane); this is collection-level analysis.
  - **Draft archive analysis.** Post-draft analysis of completed drafts — what picks were correct given the pool, where did the build go wrong, what archetype would have been better. Distinct from the draft pick advisor entry in Beyond-sealed support (that's pick-by-pick during draft; this is retrospective).
  - **Card valuations impact / new-set market angle (Anthony aside).** Collector/market angle of jumping on new-set card prices as synergistic potential surfaces — uses Oracle's profiler output to predict which cards will rise in value as the format matures. Speculative; mentioned once.
- Adjacent: Phase 10a §2 corrective-iteration cap (Approach E fallback decision point); SKILL.md Mode A/B framing (these are Mode-A-or-B-adjacent product modes that share the pipeline); per-card valuation entry (collection valuation is the next granularity layer); Beyond-sealed format support entry (draft pick advisor overlap with draft archive analysis); daily strategist entry (collector/market angle overlap with card valuations impact)
- Open questions: Are these strictly Approach-E-fallback (only relevant if Phase 10 fails), or potential parallel directions even if Phase 10 succeeds? Which has highest standalone product viability — cube design, collection valuation, and retrospective analysis target different audiences. If Phase 10 succeeds, are these absorbed as Mode A/B variants or do they become separate modes (Mode C: retrospective)? "Card valuations impact" — does this require Phase 10b 17lands ingestion + market price data, or can it work standalone?
- Cowork note: All of these were named as Approach E examples during Phase 9 scalability triangulation. Capturing them properly now so they don't have to be re-derived if Phase 10 generalization fails. Phase 10a's pre-committed acceptance criteria + corrective-iteration cap routes cleanly into this list if the workflow doesn't generalize — these become the substantive scope discussion at that decision point.

---

### Product concept — "Evolving Oracle" temporal product framing

- Captured: 2026-05-22
- Source: Cowork Session 5 (Grok's framing; captured as concept but not as feature spec)
- Status: raw
- Description: The Oracle is not a static product — it refines over weeks as data flows in. A user opening the same set's analysis on day 1 vs. day 7 vs. day 30 should see the confidence label shift (low → medium → high) and structural priors adjust as 17lands data accumulates, friend-group reviewers contribute, and Anthony's own play observations refine the picture. The product premise is the evolution, not just the day-1 output.
- This is positioning content but also a feature requirement: the system needs to surface temporal evolution (confidence-band updates, data-source freshness indicators, "last updated" surfaces) and the analysis output needs to behave correctly as priors update.
- Adjacent: Phase 10b 17lands ingestion entry (the temporal data source that drives the evolution); Phase 10b coarse confidence-band entry (the UI surface for the evolving-confidence signal); Phase 10a low-confidence flagging discipline (the in-phase consumer for confidence signal — predecessor of the temporal evolving display); Product positioning entry (per-set automation as competitive moat — evolving Oracle is the user-facing manifestation of the moat); audience segmentation (different tiers value evolution differently — competitive grinder wants day-1, content creator wants the full arc, casual player wants the "ready" stable view)
- Open questions: How does the UI signal evolution without overwhelming the user with versions and updates? Does the user see a single "current state" or a timeline view? When does an evolved analysis trigger re-notification (significant prior shift, new must_include candidates, archetype re-ranking)? How does evolving Oracle compose with the eventual Mode A undeferral — does Mode A's rationale panel also evolve, or is evolution Mode-B-only?
- Cowork note: Strong product concept — distinguishes Oracle from one-shot tier-list publishers. Aligns with the release-cadence-aware product timeline framing (heavy week 1-2, drops after week 3). Needs both product-positioning thinking and feature-spec work. Vision-doc-material when that gets formalized.

---

### Architecture — Axis interaction framework redesign (Phase 8 Lesson 4)

- Captured: 2026-05-22
- Source: Cowork Session 5 (Phase 8 Lesson 4 reference; mechanism not designed)
- Status: raw
- Description: Phase 8 surfaced Lesson 4: "Axis interactions are real and not currently modeled." Concrete compensation dynamics observed: high-CMC decks need more removal/counters; aggro needs less removal but more pump/evasion. Current Stage 3 LP treats axes (curve, removal, role coverage, density) as approximately independent — each has its own penalty/bonus term with no cross-term coupling. The redesign concept: conditional gates, joint thresholds, archetype-specific target families that explicitly model the compensation dynamics.
- Three candidate mechanisms (not yet selected):
  - **Conditional gates.** A curve gate that only fires if removal density is below a threshold (high-CMC decks get curve gate relaxation if they have removal to compensate).
  - **Joint thresholds.** Pairwise interaction terms in the LP objective (e.g., +bonus for removal-to-CMC ratio in a productive range, -penalty when both axes drift in compensating directions).
  - **Archetype-specific target families.** Different archetypes get different baseline axis-target tuples (aggro Lorehold has different curve+removal+density targets than midrange Lorehold), instead of one global axis structure with per-archetype tweaks.
- Adjacent: SKILL.md Stage 3 archetype tier multipliers (current global axis framework); Phase 8 D5-B curve gate relaxation (a one-off conditional-gate-style fix; this entry proposes generalizing the pattern); Archetype-specific lean axes entry (closely related — lean dimensions and axis interactions are different views of the same multi-axis Stage 3 calibration question); Statistical curve-target derivation entry (formulas-instead-of-anchors approach to multi-axis targeting); Confidence-weighting entry (joint-threshold mechanism is confidence-weighting in disguise — axes contribute proportionally to gate decisions)
- Open questions: Which mechanism (conditional gates / joint thresholds / archetype-specific target families) is the right primary? Are they composable, or does picking one shape the others? Calibration cost — axis interactions need more anchor data to calibrate than independent-axis terms (combinatorial explosion of axis combinations). Does multi-axis interaction redesign happen before or after per-archetype lean axes (Session 3 entry)?
- Cowork note: Real Stage 3 v2 architectural direction. Phase 8 met its tunable-axis-fail floor (4/18) but the failures cluster around exactly the axes that interact — curve hard floors in pools where high-CMC was compensated by other means. The compensation dynamics are real; the framework just doesn't currently express them. Tied to multi-home cards, archetype-specific lean axes, and statistical curve-target derivation entries — these all probably move together as Stage 3 v2 scope.

---

### Workflow — LLM-as-editor / self-correcting second-pass

- Captured: 2026-05-22
- Source: Cowork Session 5 (briefly considered when Anthony asked if Opus does edit pass; dismissed but concept exists)
- Status: raw (deprioritized; captured for completeness)
- Description: After the LLM profiler produces output and Stage 1 base_quality screen runs, a SECOND LLM pass acts as editor — reviewing the screened output, flagging inconsistencies, suggesting refinements. This is conceptually different from the human edit pass in Phase 10a; it's automating part of what the human would catch. Briefly considered in Session 5 and dismissed; not active.
- Adjacent: Phase 10a three-filter architecture (LLM profiler → base_quality screen → human edit pass — this entry would insert a fourth filter: LLM editor between screen and human); Phase 10a low-confidence flagging discipline (LLM-as-editor could specifically target low-confidence flags for review); Edit-pass tooling entry (Phase 10b — if the human edit-pass tooling captures common edit patterns, those patterns could be candidates for LLM-as-editor automation later)
- Open questions: Would the second pass earn its cost — Opus runs at ~28 min and a second pass doubles latency / cost? Does the second pass reduce or increase human edit-pass time (could be either — fixing things humans would fix, or introducing new errors)? Is "LLM editor" a different model than the profiler (claude-haiku-4-5 as fast editor?), or same model with different prompt?
- Cowork note: Captured because Session 5 surfaced it, even though dismissed. The dismissal logic — Opus edit pass would cost more than it saves vs. human edit pass — was provisional, not formal. Worth revisiting if Phase 10a §3c cost analysis shows Opus runs are cheap enough that a second pass is affordable, or if Phase 10b edit-pass-tooling ethnography reveals common edit patterns that an LLM editor could automate.

---

### Calibration framework v2 — precision-with-edit-pass-time as headline metric

- Captured: 2026-05-22
- Source: Cowork Session 5 (Phase 9 close implies this reframing; not formalized as framework update)
- Status: raw
- Description: Phase 9 closure reframed the success metric from "must_include recall against Anthony's GT" (35.1% — below original 60% threshold) to "edit-pass-time-to-ship-ready" (20 min — decisively inside <30 min threshold). The reframing is now operationally locked, but the underlying calibration framework (`calibration_framework_2026-05-15.md`) hasn't been updated to reflect the philosophical shift. The framework still positions four-axis structural gates + must_include + quality_sum as parallel orthogonal metrics; Phase 9 implies precision-with-edit-pass-time is the headline and the other axes are corroborating evidence.
- This is metric-framework-level positioning, not just a metric tweak — it changes how future calibration phases describe success and how Anthony's reference decks vs. profiler nominations get weighted in any future scoring framework.
- Adjacent: `calibration_framework_2026-05-15.md` (the document that needs updating); Phase 9 must_include subjectivity philosophy (the philosophical foundation for the reframing); Phase 10a §2 acceptance criteria (already operationally uses precision-with-edit-pass-time framing — A1 edit-pass time, A2-A4 archetype/structural alignment as corroboration); Phase 6.5 must_include schema work (the original four-axis framework that this v2 evolves from)
- Open questions: When does the framework update happen — alongside Phase 10a closure, after Phase 10b ships, or as a standalone calibration-framework-v2 brief? What's the formal mathematical statement of the new headline metric (edit-pass-time-to-ship-ready needs a definition that survives future-Anthony's review)? Does v2 retire the four-axis framework, or position it as inputs to the precision-with-edit-pass-time score?
- Cowork note: Genuinely framework-level. The Phase 10a brief operationally uses this reframing (A1 is the headline criterion, A2-A4 are corroboration); the framework document itself lags. Worth updating either alongside Phase 10a closure or as a standalone post-10a brief. Don't let it drift further or future calibration phases will inherit the inconsistency.

---

### Design principle — "Strong vs. weak claim" distinction on model authority

- Captured: 2026-05-22
- Source: Cowork Session 5 (philosophical framing drawn during Phase 9 close; Anthony adopted weak/medium stance; framing not captured as project principle)
- Status: raw
- Description: Model authority on a given output ranges from "weak claim" (suggestion the human should verify) through "medium claim" (default that survives unless overridden) to "strong claim" (high-confidence assertion the framework stands behind). The Oracle's design implicitly takes weak/medium positions on subjective surfaces (must_include nominations are weak claims pending human edit; archetype-tier assignments are medium claims) and strong positions on objective surfaces (Stage 1 base_quality is a strong claim because it's mechanically derived). Phase 9 adopted weak/medium stance on profiler output explicitly. The distinction itself isn't named in any project document.
- Naming this distinction explicitly informs every future feature design — "what claim strength is the framework taking on this output, and does the UI / downstream consumer treat it consistently with that strength?"
- Adjacent: Phase 9 LLM profiler low_confidence_flags (these are the in-output marker of weak vs. medium claims); Phase 10a §2 acceptance criteria (A1-A4 measure how much edit pass is required, which is the empirical signal of claim strength); "Anthony is the calibration authority" sub-principle in product positioning (the calibration-authority framing is the user-facing manifestation of claim-strength discipline — the human resolves strong-vs-weak ambiguity); Design philosophy — human elements entry (claim-strength discipline is consistent with human-centered design — the framework doesn't overstate confidence)
- Open questions: Concrete vocabulary — "weak / medium / strong" are placeholder; better terms (suggestion / default / assertion)? Does every framework output need an explicit claim-strength tag, or is implicit-via-context sufficient? How does claim strength compose with confidence bands (Phase 10b emission) — are they the same dimension or orthogonal?
- Cowork note: Real design discipline principle, similar to LLM-end-goal-compatibility (Session 3 entry). Worth folding into the eventual Vision doc / design-principles document. Reinforces the calibration-authority + collaborator philosophies — the framework is honest about what it's confident about.

---

### Architecture — Cross-stage contract framework

- Captured: 2026-05-22
- Source: Cowork Session 5 (Phase 7 `is_removal` extension achieved nothing at LP level until Phase 8 plumbing — hints at broader "cross-stage contract" framework concept)
- Status: raw
- Description: Phase 7/8 D4 surfaced a discipline lesson: "cross-stage classifier extensions need plumbing audits." Session 5 hinted at the broader framework concept that lesson is pointing toward — a formal cross-stage contract system where each stage explicitly declares (a) what it expects from upstream stages, (b) what it produces for downstream stages, (c) what classifier extensions or schema additions are in-flight. Any extension that adds a field at one stage triggers a contract review that checks downstream consumption.
- Could be implemented as a CONTRACTS.md or a code-level abstraction (interface definitions per stage, version-tagged), or as a discipline pattern (any classifier-extension brief MUST include a downstream-plumbing audit in §3, similar to investigation-first §3).
- Adjacent: SKILL.md Stage 0-5 architecture (the stages whose contracts need formalizing); Phase 8 D4 lesson (the specific incident that motivates the framework); the "Investigation briefs before fix briefs" discipline (related discipline-pattern shape — could compose cross-stage contracts into briefing requirements); cross-stage extension entries (Stage 1 scoring refinements, Multi-home cards, DFC handling — all are classifier-extension candidates that would benefit from contract-level discipline); narrow validator subagents entry (Session 4 — per-stage validators could enforce contract conformance directly)
- Open questions: Document-form (CONTRACTS.md) or code-form (interface abstraction) or discipline-form (briefing requirement)? When does the framework earn its cost — current Stage 0-5 only has ~5 inter-stage boundaries and the Phase 8 D4 incident is the only documented contract failure; is one incident enough to justify framework-level investment? Composes with narrow validator subagents (Session 4) — narrow validators could enforce stage-contract conformance directly.
- Cowork note: Real architectural-discipline direction, but Phase 8 D4 alone may not justify framework-level investment. Worth capturing the direction; revisit when (a) a second cross-stage plumbing incident occurs, validating the pattern, or (b) Stage 4/5 work surfaces new inter-stage boundaries that benefit from formal contracts. Don't pre-emptively build infrastructure for a single observed incident.

---

### Operational — Production model selection and benchmarking

- Captured: 2026-05-22
- Source: Cowork Session 5 (D11 explicitly deferred Grok benchmarking to Phase 10; benchmark methodology undefined); Anthony's pro Gemini account aside (latent capability)
- Status: raw
- Description: Phase 10a locks Opus 4.6 as production profiler runtime baseline per Phase 9 D9 (Sonnet timed out). Phase 10a §3d adds a contingent chunked-Sonnet evaluation if Opus exceeds A5 cost ceiling. But broader production-model-selection questions aren't scoped:
  - **Grok benchmarking against Opus.** D11 deferred Grok cross-validation to Phase 10. Phase 10a doesn't currently include Grok benchmarking. Phase 10b might, but no methodology is defined — what's the benchmark task, what counts as PASS, how much cost is allocated.
  - **Gemini latent capability.** Anthony has a pro Gemini account; Gemini was excluded from Phase 9 scope-cutting. If Phase 10b model-selection work expands, Gemini becomes an additional candidate. Latent capability, not active.
  - **Multiple LLM profilers in production strategy.** Production architecture might use different models for different sub-tasks (Opus for the structural profiling, Haiku for fast secondary scoring, etc.). Not currently scoped; Phase 10a's profiler is single-model.
- Adjacent: Phase 10a §3c Opus cost / cadence analysis; Phase 10a §3d chunked Sonnet evaluation; LLM-as-editor entry (one motivation for multiple models — fast editor + expensive profiler); Multi-agent profiler team entry (the architectural direction where multi-model becomes natural); Narrow validator subagents entry (similar specialization-by-task pattern).
- Open questions: Should Grok benchmarking land in Phase 10b? Benchmark methodology — same prompts as Phase 9, or new ones? How much cost is allocated to model-comparison work in 10b? Does Gemini get re-evaluated when Phase 10b model-selection scope opens, or stay excluded?
- Cowork note: Operationally important. Phase 10a is locked on Opus; Phase 10b will inevitably revisit model selection as costs become visible. Worth keeping all model-selection questions in one consolidated entry so Phase 10b's drafting has the full set to address (or explicitly defer). Anthony's Gemini access is a latent option that should be re-surfaced when 10b model-selection lands.

---

### Architecture — Extend COMPLEMENTARY_PAIRS for set-specific role pairs (sparse SOS graph finding)

- Captured: 2026-05-22
- Source: Legacy features archaeology Session 4 (pickled synergy graph audit)
- Status: raw
- Description: The legacy archaeology Session 4 surfaced a structural limitation in `synergy_graph.py`'s `COMPLEMENTARY_PAIRS` framework. Two SOS-specific archetype engines have near-zero edge:node ratios despite full role taxonomy support: `sos_silverquill_repartee` (2,293 nodes, 69 edges; ratio 0.030) and `sos_quandrix_increment` (1,255 nodes, 53 edges; ratio 0.042). The 9 original engines have edge:node ratios 10-100× higher. Root cause: `COMPLEMENTARY_PAIRS` declares which role pairs generate synergy edges, and it was not extended for set-specific role pairs introduced when SOS engines were added in Gen4 (April 23). The role taxonomy classifies the SOS cards correctly; the synergy graph just doesn't link them because the complementary-role relationships aren't declared. Set-specific engines will continue to produce sparse graphs unless `COMPLEMENTARY_PAIRS` is extended per set or the framework is reworked to derive pairs from role taxonomy structure rather than a static declaration.
- Adjacent: `synergy_graph.py` COMPLEMENTARY_PAIRS module-level constant; `role_taxonomy.py` SOS engine definitions (5 engines added in Gen4); Legacy features archaeology Synergy Finder + Bridge Cards entries (both depend on graph density; sparse graphs degrade their utility for SOS engines); Phase 10a profiler infrastructure (the profiler produces archetype affinity data — could feed a derived-pairs alternative to static `COMPLEMENTARY_PAIRS`); per-set workflow (any future set with novel mechanics will hit the same sparsity issue without remediation)
- Open questions: Static extension per set (add SOS role pairs explicitly) vs. derivation framework (infer pairs from role taxonomy + observed card co-occurrence)? Does Phase 10a's profiler output provide a natural data source for derived pairs? What's the friction for any future set — does adding a new set require manual `COMPLEMENTARY_PAIRS` curation, or can the framework handle it automatically?
- Cowork note: Real architectural limitation surfaced by the archaeology audit. Becomes practically blocking if Synergy Finder + Bridge Cards revival is pursued for SOS engines — the tabs work but produce sparse results, which is a worse UX than "feature broken." Probably folds into Mode B design work (Mode B is signal-discovery-oriented; sparse graphs hurt the core value proposition). Worth noting in any future SOS-engine work as a known limitation.

---

### Product — Finance / speculation layer as first-class paid product + Bloomberg-terminal feature port

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: A1 (paid finance product) vetted — flagged as strongest willingness-to-pay candidate; A2 (Bloomberg feature port) vetted-but-PARKED on data dependency per Anthony 2026-06-18
- Description: Productize the finance/spec layer (generalized PPR + old-card revival detection) as a paid speculation-signals service — the one direction where the EV-ceiling on pricing inverts (real secondary-market dollars vs. light gem stakes). Rationale: aligns with Anthony's finance background and the terminal aesthetic; comp is Quiet Speculation, which has run a paid MTG-finance sub since 2009 (~$12/mo) on a "a single good spec pays for the subscription" value frame. Precondition to charging: the ≥70%-genuinely-interesting PPR validation gate (discerning audience). The full **Bloomberg-terminal feature port** (A2, parked on data dependency) is the feature set to hold: per-card "fundamentals" page; price chart with event overlays (reprint / ban / rotation / PT-win markers); card screener (PPR generalized); comparable / relative-value analysis (revival logic as comps); signal alerts (spoiler-enables-a-card-you-hold); portfolio analytics (P&L + reprint-risk / rotation exposure); liquidity / buylist-vs-retail spread (bid-ask); backtesting the spec signal (flagged as the credibility-killer feature — turns the validation gate into a public track record); market indices (macro / marketing). Key caveat: the **data pipeline is the moat and the real work; the terminal UI is the easy part** — and the pipeline plays to Anthony's ETL/SQL/Power BI strengths, not his emerging-Python one. Unresolved: sourcing reliable granular historical price + buylist + volume data (the parking reason).
- Adjacent: existing "Feature — Per-card valuation / market-aware pricing layer" entry (the Mode B ticker pane — this entry is the productized, paid, much larger superset; don't blend valuation into `base_quality`); "UI direction — Bloomberg-terminal aesthetic for Mode B" entry (the UI shell A2 assumes — already captured, so this entry focuses on the data/feature layer, not re-deriving the aesthetic); `ppr_scanner.py` + `ppr_validation_report.py` (legacy PPR modules); `synergy_bridge_revival_*` briefs (revival logic); "Scope expansion — Approach E fallback product scopes" entry (collection valuation + card-valuations-impact overlap); "Commercial — revenue sizing" entry below (finance is the "standout move" doing triple duty per B2)
- Open questions: where does reliable granular historical price + buylist + volume data come from (the parking blocker)? Does the PPR ≥70%-interesting gate pass before any charging? Is backtesting worth shipping given it publicly exposes the track record? Is this The Oracle or a sibling product sharing the backend?
- Cowork note: Per the 2026-06-18 cross-cutting principle (B2), this is the highest-WTP direction and the recommended "widen the money axis before the format axis" move — triple duty (higher WTP + distinct higher-spend audience + reuses already-scoped PPR/revival work). Strongest single candidate for eventual PROJECT_STATE Parked promotion, but A2's feature build stays parked until the data-sourcing question is answered. Flag for Anthony: this is the one item here worth considering for promotion now.

---

### Feature / Mode — Coaching / trainer mode (pick/cut quizzing graded against the engine)

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: vetted
- Description: A trainer mode that quizzes the user on pick/cut decisions and grades their choices against the engine. Directly attacks the value-decay / churn structural problem: skill-improvement value does not decay between sets (unlike per-set analysis, which spikes at release and drops after week 3). Reuses the existing signals layer + play-gameplan output. Distinct from the format-expansion items — this is a new *mode* over the same engine, not a new format.
- Adjacent: "Beyond-sealed format support" entry (came out of the same 2026-06-18 session); "Product concept — Evolving Oracle" entry (the churn/decay problem this mode addresses); SKILL.md Mode A/B framing (a third interaction mode over the same pipeline); "Evaluation methodology — three-build comparison" entry (grading-against-engine reuses the same disagreement-surfacing machinery)
- Open questions: Does grading use Stage 3 LP output as ground truth, or a lighter pick-EV heuristic for speed? Single-card pick quizzes, full-pool cut exercises, or both? How does it handle the cases where the engine itself is uncertain (cross-expert disagreement → "honest uncertainty" rather than a graded right/wrong)? Sealed-only first, or draft pick-order too (ties to A4)?
- Cowork note: The churn-resistance argument is the strongest point in its favor — it's the one feature whose value persists across the release-cadence trough. Worth weighting that when sequencing against the format-axis items.

---

### Distribution — Shareable terminal-style reports + contributory results-data loop + creator-tier inversion

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: vetted — flagged as attacking the actual bottleneck (distribution, not engine quality)
- Description: Three distribution mechanics that target the real constraint (per B1, ~90% of revenue variance is distribution + market norms, not engine quality):
  - **Shareable terminal-style build reports.** Each use becomes marketing; aesthetic-aligned with the Bloomberg/terminal direction. Low marginal cost, compounding reach.
  - **Contributory results-data loop.** A loop where users contribute play results back — the moat free incumbents lack, and the mechanism by which 17Lands won its category. Turns the user base into the data asset.
  - **Creator-tier inversion.** Sell the 24h speed-edge (day-1 calibration before competitors) to content creators — turns potential competitors into a distribution channel AND a B2B revenue line.
- Adjacent: "Product positioning" entry (per-set automation as competitive moat; audience segmentation — competitive grinder + creator both want day-1 data); "Product concept — Evolving Oracle" entry (the speed-edge is the evolving-Oracle day-1 value); "Commercial — revenue sizing" entry below (the bull scenario explicitly requires creator distribution); "Calibration — Tournament-outcome ground truth" entry (the contributory data loop is the depersonalized, scaled version of real-play anchor collection)
- Open questions: What's the minimum lovable shareable-report format? What incentive makes users contribute results (the 17Lands model bundled contribution with a tool they already wanted)? Does the creator speed-edge survive if creators can just wait a few days for free aggregate data? B2B creator-tier pricing model?
- Cowork note: Per B1, distribution is where revenue actually lives — these three are the highest-leverage non-engine work in the whole summary. The contributory data loop also feeds calibration (closes the "decks Anthony actually plays" gap in the tournament-outcome entry), so it does double duty.

---

### Commercial — Revenue sizing + "money axis before format axis" principle + dilution traps

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: B1 reference (not committed); B2 design-philosophy principle (vetted)
- Description:
  - **B1 — First honest revenue sizing (reference, not committed).** Funnel: ~5M engaged Arena MAU → ~100–150k serious Arena-sealed core. Two swing multipliers: willingness-to-pay% and capture%. Scenarios at ~$6/mo: bear ~600 subs (~$45k/yr), base ~2,400 (~$170k/yr), bull ~8,000 (~$575k/yr, requires creator distribution + collector expansion). Verdict: realistically a solo/lifestyle business (~$50–200k/yr), not venture-scale; ~90% of variance is distribution + market norms, not engine quality. Margins excellent (maintainer-cost profiler model). Pricing-model note: freemium (free ratings for awareness vs. free 17Lands; paid optimizer + finance layer), with possible per-set passes to align price with the value spike and fight churn. Recommended framing: treat revenue as a bonus that funds the hobby, consistent with the labor-of-love posture.
  - **B2 — Cross-cutting principle (design-philosophy note).** WTP and base are gated by audience, value-frame, and distribution — NOT analytical depth. Corollary: **widen along the money axis (finance) before the format axis (more formats)**, because that's where willingness-to-pay actually exists. The finance/Bloomberg move does triple duty (higher WTP + distinct higher-spend audience + reuses already-scoped PPR/revival work).
  - **Dilution traps to consciously avoid (recorded).** (1) Building a worse MTGGoldfish (constructed meta-site). (2) Live in-game assistance (WotC ToS risk). (3) Answering "boost WTP" with "more sealed analysis" (wrong lever — past diminishing returns).
- Adjacent: "Product positioning — value-prop framings" entry (the natural eventual merge target / Vision-doc home; kept separate here to avoid further inflating that already-11-sub-item entry); "Product — Finance / speculation layer" entry above (the concrete expression of the money-axis principle); "Distribution" entry above (the bull scenario depends on it); "Beyond-sealed format support" entry (B2 says money-axis precedes these format items in sequencing)
- Open questions: Does the project commit to any commercial intent at all, or stay personal-tool-first with this as latent positioning? If freemium, exactly which features are free (awareness) vs. paid (optimizer + finance)? Per-set passes vs. subscription vs. both?
- Cowork note: B1 is a reference sizing, explicitly not a commitment — capture so it isn't re-derived. B2 is the load-bearing strategic conclusion of the whole 2026-06-18 session and should govern sequencing: finance before formats. Worth a one-line Vision-doc / PROJECT_STATE pointer when either is touched (flagged, not executed).

---

### Calibration methodology — validate-before-calibrate + expert panel + universal/set-specific split

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: vetted — actionable methodology
- Description: Addresses the concern that reference decks may calibrate the engine to a mediocre target. Findings recorded: (1) **set-specific vs. universal split** — `must_include` / `quality_sum` / per-pool numbers are set-specific; Stage 1 alphas, LP coefficients, and structural shapes are universal; (2) the universal layer leans on card-level judgments, which are less skill-exposed than full deckbuilding; (3) `quality_sum` is a *floor* that under-validates — it doesn't drag toward mediocrity; (4) the real skill-exposure is in coefficients fit to reproduce Anthony's decks + anchor scores; (5) D10a-11 was already a self-correction in exactly this direction. Plan: gather expert data, split by job — **validation** (final lists; cheap; do first) vs. **calibration** (needs the full triple incl. rationale → the parked Lolaman experiment). Discipline: **validate-before-calibrate** — measure the tool-vs-expert gap on 1–2 recoverable pools before touching any coefficients. Use an **expert panel** (a distribution, not a new single baseline); cross-expert disagreement becomes an honest-uncertainty signal for the signals layer.
- Adjacent: "Calibration — Tournament-outcome ground truth + contested-card play-record analysis" entry (the play-data sibling of this expert-judgment approach; cross-expert disagreement parallels contested-card inter-rater calibration); "Evaluation methodology — three-build comparison + iterative friend-review" entry (friend-group review is the lightweight front of the expert-panel idea); "Calibration data assets — Arena CSV / SOS Sealed Pools.xlsx" entry (the recoverable pools to run validation on first); "Architecture — Confidence-weighting as generalizable detection pattern" entry (cross-expert disagreement → confidence weight)
- Open questions: Which 1–2 recoverable pools to run the validate-before-calibrate gap test on? Panel composition + how to weight disagreeing experts? Does the Lolaman experiment (full triple incl. rationale) get prioritized, and at what cost? How does the universal-vs-set-specific split change the friend-review ask (validate set-specific numbers vs. stress universal coefficients)?
- Cowork note: The "validate before calibrate" discipline is the actionable headline — cheap, do-first, and it directly de-risks the mediocre-target concern before any coefficient is touched. Strong candidate to thread into the next friend-review cadence rather than waiting on the full Lolaman calibration experiment.

---

### Operational — Claude Code hooks assessment (narrow, belt-and-suspenders only)

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: vetted — narrow value; recommend 1–2 hooks max, no hook-creep
- Description: Assessment of where Claude Code hooks add value. Conclusion: most benefit is already realized by existing gates. Two genuinely useful spots, both belt-and-suspenders on the 10b-A acceptance manifest: a Stop / pre-commit hook that (a) force-adds the gitignored-but-required artifacts (`run_audit.log`, `*_screened.json`) and (b) auto-runs `validate_acceptance`. Caveats recorded: the §5.3 presence→freshness fix is a *logic* fix, not a triggering fix (a hook delivers it but doesn't fix it); the highest-severity failure (Cowork git corruption) is on a surface hooks don't cover.
- Adjacent: `phase_10b_A_acceptance_manifest.md` + `phase_10b_A_validator_gate_integrity_brief.md` (the gates a hook would back up); `ai_tool_governance.md` (the governance home for tooling decisions); NEW_SET_ONBOARDING_RUNBOOK.md (where a validate_acceptance hook would reduce manual steps)
- Open questions: Is the marginal value worth the maintenance surface even at 1–2 hooks? Does the force-add hook risk committing stale artifacts (the presence-vs-freshness caveat)? Which event (Stop vs. pre-commit) is the right trigger given Cowork never runs git?
- Cowork note: Explicitly bounded — "no hook-creep." Low priority; capture so the assessment isn't re-run. Note the sharp caveat: a hook can deliver the §5.3 fix but cannot *be* the fix, and the worst failure mode (git corruption) is out of hooks' reach.

---

### Architecture / methodology — Human-in-loop vs. game-simulation assessment (closes a recurring question)

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: vetted — closes a recurring question
- Description: Assessment of whether full automation via game simulation could remove the human pass. Conclusion: **not viable** — no new-set-current rules engine, weak/brittle agents, a chicken-and-egg metagame problem, and the human is the validation oracle (removing them is circular). It would also break the speed moat and re-litigate the settled "bands over false-precision win%" decision. Path forward: **decomposition, not removal** — extract the math-reducible slices of "play understanding" (mana-fixing probability, goldfish speed, threat/answer ratios, combat math) to shrink the human pass. Principle to record: **"lighter human pass, never zero."** Sharp insight: the one thing that would necessitate simulation (card-in-context quality) is exactly what simulation can least deliver.
- Adjacent: SKILL.md design philosophy (bands over false precision; human-as-validation-oracle); "Calibration methodology — validate-before-calibrate" entry (the human pass this assessment scopes); "Calibration — Tournament-outcome ground truth" entry (real-play data is the empirical complement to math-reducible decomposition); "Architecture — Confidence-weighting" entry (math-reducible slices are natural confidence-weighted inputs)
- Open questions: Which math-reducible slices are worth building first (mana-fixing probability and goldfish-speed look most tractable)? Do any of these slices already exist partially in the pipeline? How much does each slice actually shrink the human pass vs. add maintenance?
- Cowork note: Closes the recurring "can we just simulate it?" question with a recorded NO + a constructive reframe. The decomposition list (mana-fixing prob, goldfish speed, threat/answer ratios, combat math) is the reusable takeaway — candidate instrumentation that shrinks the human pass without pretending to replace it.

---

### Branding — public-brand collision constraints + shortlist (parked decision)

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: parked decision — constraints captured to prevent relitigation; action gated on USPTO/trademark check before any commercial commit
- Description: "OracleMTG.AI" stacks three trademark/collision problems: (1) Oracle Corp (litigious, in the tech/AI space; the `.AI` TLD worsens it), (2) "Oracle" as the WotC card-text term, and (3) "MTG"/Magic trademark. Recommendation: keep **"The Oracle" internal**; pick a distinctive, collision-free public brand. Shortlist (prophecy/foresight + knowledge/artifact themes): **Astrolabe** (best logo/emblem + aesthetic fit; minor pronunciation note), **Portent** (cleanest spoken), **Augur** (homophone with "auger" caveat), **Foretell** (clearest meaning); plus Reliquary, Mirari, Index (the last has a dual MTG/finance meaning). The "Tutor" concept is apt but edtech-collision-heavy and partly taken (Draftsim's "Arena Tutor") — candidate for a *feature/mode* name, not the brand.
- Adjacent: "UI direction — Classic MTG card naming convention for features" entry (where "Tutor" belongs — as a feature-name family, not the brand); SKILL.md project identity ("The Oracle" as the internal name)
- Open questions: Which shortlist name wins on the combined logo/spoken/meaning/collision axes? Does "Index" 's dual MTG/finance meaning make it the right fit *if* the finance layer becomes the lead product? When does the USPTO/trademark check actually run (gated on commercial intent)?
- Cowork note: Parked decision — the value here is the recorded constraint set so the `.AI` naming doesn't get relitigated. No action until there's commercial intent; the trademark check is the hard gate before any public brand is committed.

---

### Roadmap — Chat-role critical-path synthesis (reference; Cowork owns sequencing)

- Captured: 2026-06-18
- Source: Chat-role idea-development session (2026-06-18)
- Status: reference synthesis — NOT a plan change; Cowork owns actual sequencing
- Description: Chat-role synthesis of the critical-path spine to a usable product: finish per-set onboarding workflow → integration-design decision (Mode A vs. B, UI↔backend data contract, Stage 4-5 output shape) → build Stage 4-5 → orchestrator + live profiler consumption → API → UI / first friend-playable demo. Parallel tracks (discovery features, onboarding scale-hardening, calibration trust, product/business layer) fill in *around* the spine, not ahead of it. Future tail: format-overlay refactor → Standard → open-pool/conversational. **Headline risk recorded: indefinite subsystem polishing while the integration spine stays parked — anchor on reaching the first end-to-end demo.**
- Adjacent: `ROADMAP.md` + `PROJECT_STATE.md` (the canonical sequencing homes — this entry is a reference synthesis, not a replacement); "Mode B design" entry (the integration-design decision the spine waits on); "Frontend platform — Streamlit replacement" entry (the UI vehicle for the demo milestone); "Architecture — Format-overlay architecture for Stage 1" entry (the future-tail refactor); §7 of the parked-threads list in PROJECT_STATE (Mode A orchestrator / live profiler consumer — the spine's parked middle)
- Open questions: Does the integration-design decision (Mode A vs. B data contract) block on Mode B design, or can the spine proceed Mode-A-first? Is the "first friend-playable demo" the right anchor milestone to defend against subsystem-polishing drift?
- Cowork note: Reference only — sequencing stays with Cowork/PROJECT_STATE. The one genuinely actionable line is the **headline risk**: the project's failure mode is indefinite polishing while the integration spine stays parked. Flag for Anthony: worth a one-line note in PROJECT_STATE's risk framing (flagged, not executed — PROJECT_STATE edits are Anthony's call).

---

## Items from source summaries that were NOT captured (already documented or superseded)

For audit trail, the following items from source summaries are NOT separate backlog entries because they are already in the repo or superseded by current decisions.

**From Grok summary (2026-05-22):**

- Mode A / Mode B core split — documented in SKILL.md "What The Oracle Is"
- Design north star ("outputs clearly better than what a strong player produces alone, while staying fun and practical") — documented in SKILL.md Design Philosophy
- MVP protection (sealed pipeline first) — implicit in current state; SKILL.md Stages 0-5 reflect this
- Stage 0-5 architecture detail — SKILL.md Current Architecture table
- Hybrid Stage 1 scoring (rules + LLM override), role_taxonomy engines, LP formulation, calibration discipline — SKILL.md Stages 1-3 detail
- Streamlit as current rapid-prototyping vehicle — SKILL.md
- "Anchors before formulas" — SKILL.md Design Philosophy (Non-Negotiable)
- Friend-review loop and real-play anchor collection — PROJECT_STATE.md Parked items + Phase 9 brief §4 friend-group framing
- Per-set calibration overlay — superseded; this IS Phase 9/10 per-set workflow (the work itself, not a future idea)
- Profiler output as "soft priors" framing — superseded; Phase 9 closure landed on three-filter architecture (LLM nominates → Stage 1 base_quality screens → human edit refines), not soft-priors framing

**From Cowork Session 1 summary (2026-04-30 session, processed 2026-05-22):**

- Arena export per tab — shipped feature, not a future idea
- "No specific visual aesthetic, layout density, or color discussions occurred this session" — meta note, not an idea

**From Cowork Session 2 summary (processed 2026-05-22):**

- "Investigation briefs before fix briefs" — already documented in SKILL.md Brief discipline section
- The following items are workflow / operational-hygiene lessons that Anthony confirmed are already solved or moved past; not preserved formally:
  - Cowork "Desktop--" prefix labeling convention for duplicate-named mounts
  - Cowork (Linux) vs Code (Windows) phantom-modified-files behavior under `core.autocrlf=true` (the `.gitattributes` lesson)
  - Lean-vs-heavy Claude.ai Project philosophy ("Claude module hygiene" content)
  - Stage 3 design-dependency ordering lesson ("Stage 3 brief would have been written in wrong shape if Mode B hadn't been raised")
  - Diagnostic scripts (`_diag_pool2.py` etc.) purpose and disposition (partially documented — PROJECT_STATE.md notes archive location)
- "Nothing said this session" meta-notes on UI / visual direction and beyond-sealed features — meta notes, not ideas

**From Cowork Session 3 summary (processed 2026-05-22):**

- "Anchors before formulas, formulas before code" — already in SKILL.md Design Philosophy
- "Real-play anchors only; synthetic anchors lie about what real pools look like" — already implicit in calibration discipline; Phase 8 lessons reinforce
- Multi-format suite (sealed → Standard → broader) — already captured in Beyond-sealed format support entry
- Constructed deck-building from a collection — already captured in Beyond-sealed format support entry
- Post-Stage-3 card-swap interaction — already captured in "What if I swap this card?" entry (cross-referenced this session)
- "Bottom-up archetype discovery (Louvain clustering, seed-card expansion)" — already in SKILL.md roadmap as held item
- Anchor type (b) "subset critique" — must_include / must_exclude — already implemented in code per Phase 7 hard LP must_include constraints
- "Stretch goal: partial splash threshold revert 6.0 → 6.5" — too-specific technical decision; not idea-shaped
- All workflow / infrastructure lessons (cloud-sync corruption, GitHub-as-source-of-truth, Claude Code report verification, Cowork bash GitHub credentials) — Anthony confirmed already solved or moved past
- The following are operational unresolved-data questions, not forward-looking ideas; flagged for Anthony's attention but not captured as backlog entries:
  - "Dellian Fel" — referenced in skill Pool 5 description and stage2_anchor_pools.json metadata; never defined (deck nickname? card name? typo?)
  - Missing `Oracle_Project_Vision_v3.md` referenced in README — never recovered or recreated; README has a dead pointer
  - What "Pool_3" and "Pool_4" actually are in stage2_anchor_pools.json (41 / 42 cards, no match in real-play Excel) — origin never identified
  - Stage 2 calibration "4/5 PASS" claim suspect given 3 of 5 evaluated pools weren't real plays; broader question of true pass rate open
  - "Stage 2 honest exception for Pool 5 is bogus" — implies similar legacy assumptions may exist elsewhere in skill

**From Cowork Session 4 summary (processed 2026-05-22):**

- Decision-log artifact pattern (`phase_N_decisions.md`) — already documented in SKILL.md operational discipline + carried forward each phase
- Per-pool `must_exclude` population — already documented in framework + implementation briefs as deferred-until-motivated; schema supports
- Quality_sum gate gameability hedge — already in calibration framework brief Risk 2
- The following are workflow / operational-hygiene lessons; Anthony confirmed in Session 2 processing that workflow content stays out of ideas_backlog:
  - VS Code with Claude Code extension as editor workflow
  - Automated SKILL sync script (PowerShell wrapper for repo-to-AppData copy)
  - "How to update this skill" meta-section baked into skill
  - Cowork applying its own validator-style skepticism to incoming instructions
- "UI direction / formats / positioning / Mode A/B variations — none discussed this session" meta-notes — meta-notes, not ideas (those topics get content from other sessions)

**From Cowork Session 5 summary (processed 2026-05-22):**

- Edit-pass tooling form factor (CLI / web UI / spreadsheet-like) — already captured in Phase 10b stub 10b-4
- Confidence-band UI consumption — already captured in Phase 10b stub 10b-3 + Mode A deferral framing
- Bottom-up archetype discovery (Louvain clustering, seed-card expansion) — already in SKILL.md roadmap as held item; second sighting confirms it stays parked
- Two-tier format-overlay architecture — already captured in Format-overlay architecture entry (Session 2)
- "Mechanically adjacent" set similarity heuristic — already captured in Phase 10b stub 10b-2; Statistical curve-target derivation entry references the broader concept
- Color-pair-specific removal-density priors — already in Phase 10a brief §3e
- Brand-new-set acquisition workflow for generalization validation — already addressed in Phase 10a §3b-ii
- Phase 10 cost analysis: Opus runtime → cadence → API spend → latency-to-ship — already in Phase 10a §3c (with $500/year ceiling locked)
- Reference-deck structural derivation as fallback — already in PROJECT_STATE.md (subsumed-into-Phase-10)
- Friend-group as design partners broader than per-release validation — already captured in Evaluation methodology entry iterative-cadence sub-item + PROJECT_STATE.md framing
- "Compensation across axes" insight (Phase 8 Lesson 4) — overlap with Axis interaction framework redesign entry (Session 5); captured under that entry instead
- "Phase 10 may need to split 10a/10b" — already implemented as Phase 10a brief + Phase 10b stub
- 17lands API vs exports decision — already deferred to Phase 10b
- MTGGoldfish / MTGO league data exclusion — already documented decision
- Scryfall bulk data as primary source — operational default; bulk-vs-API tradeoff is implementation detail, not idea-shaped
- Vision doc unresolved — already in PROJECT_STATE.md outstanding artifacts
- Anthony's "ideal validation group" vs "realistic competing obligations" — already in PROJECT_STATE.md friend-group framing + Evaluation methodology entry
- "Grok skill varies by sub-domain" consultation routing principle — workflow / consultation discipline, leave out per Anthony's Session 2 confirmation
- Phantom Vision v3 reference / phase_8 brief silently modified file-state ambiguity — operational unresolved-data / linter questions, not ideas
- Validator subagent extensions to other validation tasks — partial overlap with Narrow validator subagents entry (Session 4); captured under that entry instead

**From Chat-role summary (2026-06-18):**

- Bloomberg-terminal UI aesthetic (the *shell* for the A2 finance feature port) — already captured in "UI direction — Bloomberg-terminal aesthetic for Mode B"; the new "Product — Finance / speculation layer" entry captures only the data/feature layer and cross-references the aesthetic rather than re-deriving it
- Mode B "ticker"-style valuation pane — already captured in "Feature — Per-card valuation / market-aware pricing layer"; the finance product entry is its productized paid superset and cross-references it
- General value-prop / positioning framings — the durable home is "Product positioning — value-prop framings"; only the 2026-06-18 *new* content (B1 sizing, B2 money-axis principle, dilution traps) was given its own "Commercial — revenue sizing" entry to avoid further inflating the already-11-sub-item positioning entry
- A3/A4/A7/A8 format/venue verdicts — not separate entries; folded as a dated 2026-06-18 update block into the existing "Beyond-sealed format support" entry

---

**End of file.** Append new entries above this line.
