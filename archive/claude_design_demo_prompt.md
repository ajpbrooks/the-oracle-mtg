# Claude Design Prompt — The Oracle MTG Demo

**Purpose:** Disposable prompt to paste into Claude Design for an exploratory UI demo.
**Created:** 2026-05-23
**Disposition:** Delete after the demo experiments wrap up.

---

You're helping me build an interactive demo of "The Oracle" — a Magic: The Gathering sealed deck optimization tool I'm developing. I want a single-page interactive React mockup that captures the product's distinctive aesthetic and feature surface. This is exploratory design work — fake data is fine, polish over plumbing.

## What The Oracle is

The Oracle helps a Magic: The Gathering player optimize a sealed deck pool. In sealed format, a player opens six booster packs (~90 cards) and must build a 40-card deck on the spot. The optimization problem: which 22–23 spells + 17–18 lands give the best win rate?

The Oracle does this via a multi-stage pipeline:

- **Stage 1** — Card quality scoring (every card in the pool gets a `base_quality` 0.00–1.00 score)
- **Stage 2** — Archetype selection (picks which of the 5 set archetypes the pool best supports)
- **Stage 3** — LP-based deck construction (solves for the optimal 40 cards given the chosen archetype)

The example set is **Strixhaven: School of Mages (SOS)**, with five two-color "schools":

- **Witherbloom** (Black/Green — sacrifice / lifegain / value attrition)
- **Lorehold** (Red/White — spells-matter / aggro)
- **Quandrix** (Green/Blue — tokens / +1/+1 counters)
- **Prismari** (Blue/Red — instants & sorceries / treasure)
- **Silverquill** (White/Black — inspired aggressive / lifelink)

## Two product modes

**Mode B — "Show me the signals"** (PRIMARY focus of this demo)

A dense, technical, multi-pane view that exposes the underlying data: quality scores, archetype signals, synergy graphs, deck construction outputs. Aimed at experienced players who want to do the analysis themselves, with the tool acting as a power-user instrument.

**Mode A — "Build for me"** (secondary)

A simpler upload-pool → get-recommended-deck flow. Aimed at players who want a one-shot answer.

If a clean mode-toggle in the header is achievable in a single-page mockup, include it (clicking it could swap the central panel between the dense Mode B grid and a Mode A "here's your deck" summary view). If it adds too much surface area, just nail Mode B and include a disabled or dim toggle that hints at the duality.

## Aesthetic direction: Bloomberg Terminal meets MTG flavor

The visual language should feel like the **Bloomberg Terminal**:

- Dark background (near-black, not pure black — think `#0a0e14` or similar)
- Monospace or near-monospace typography for data (think JetBrains Mono, IBM Plex Mono); clean sans for labels
- Dense information density — multiple panes, tight margins, many numbers visible simultaneously
- Color used **semantically**: red/green for deltas, amber for warnings, mana colors for color identity — never decoratively
- Subtle 1px borders, no rounded-corner card shadows, no soft drop-shadows
- Hover states that **surface additional detail** rather than animate
- A status bar at the bottom (set name, pool size, model version, last-updated timestamp)
- Keyboard-shortcut hints visible in pane headers (e.g., `[1]`, `[2]` etc. — even if non-functional in mockup)

The aesthetic should feel like a **professional analytical instrument**, not a consumer app. Think: a quant looking at an order book, not a kid playing on Hearthstone.

**MTG flavor layered on top:**

- Feature names should evoke classic MTG cards where it fits. For example, a card-search feature could be named "**Demonic Tutor**" or "**Mystical Tutor**"; a meta-overview pane could be "**Sensei's Divining Top**"; a comparison tool could be "**Mirror Gallery**". Use restraint — one or two well-placed names, not a parade.
- Mana symbols (W/U/B/R/G — white/blue/black/red/green) should appear in the UI for color identity. Approximate colors: W `#F8F6D8`, U `#C1D7E9`, B `#BAB1AB`, R `#E49977`, G `#A3C095`. Render them as small filled circles or {W}-style chips.
- Subtle MTG card-frame motifs are welcome but should not dominate.
- Tone: reverent toward the game's depth — this is a tool for serious players. No condescension, no hand-holding, no over-explanation.

## Panes / features to include

Center the mockup on Mode B with these panes visible. Use a tabbed-and-paneled layout — your judgment on arrangement.

**Core sealed-optimizer panes (always visible or prominently tabbed):**

1. **Pool Viewer** — The 90-card sealed pool, sortable and filterable. Columns: card name, mana cost (rendered with mana symbols), type, color identity, `base_quality` score (0.00–1.00, two decimals). Color-code the quality column (red → amber → green gradient).
2. **Archetype Signals** — A panel showing the 5 SOS archetypes with a "support score" for each (how well the pool supports it, 0–100). Top archetype highlighted. Include a small breakdown of *why* (e.g., "12 sacrifice enablers, 4 payoffs, removal density 0.32" for Witherbloom).
3. **Deck Construction** — The 40-card recommended deck for the top archetype. Mana curve histogram. Color identity breakdown. Removal count, creature count, threat density. Show 2–3 "swap candidates" the user might consider as edits.
4. **Confidence Bar** — Prominent in the header or top-right: a high/medium/low confidence indicator with a one-line justification ("Pool depth strong in BG; lacks 2-drops").

**Legacy feature tabs (additional tabs in the same UI):**

5. **Synergy Finder** — A network-graph visualization showing card synergies in the pool. Nodes = cards, edges = synergy strength. User can click a node to see its top synergy partners in a side panel.
6. **Bridge Cards** — Cards that work in multiple archetypes. Show each bridge card with the 2–3 archetypes it supports and a "flex score." Useful for hedging color decisions.
7. **PPR Scanner** ("Pre-Pre-Release Scanner") — Given a set's full card list, surfaces the highest-impact uncommons and commons *before* community data exists. Ranked list with scores and short rationale per card.
8. **Card Database** — Searchable, filterable card browser for the whole set. Bloomberg-style table with sortable columns. Power-user filter syntax in the search bar (e.g., `cmc:2 color:wb type:creature`).
9. **Cross-Engine** — Comparison view showing how different scoring engines rate the same cards. Multi-column table: engine names as headers, cards as rows, scores in cells. Highlight divergences with subtle background tint.
10. **Deck Builder** — Manual deck-building interface for users who want to override the recommendation. Drag-and-drop or click-to-add from the pool. Live mana curve update.

## Data

Use **fake but plausible Strixhaven sealed pool data**. Real Strixhaven card names where you know them; invented MTG-style names if you don't. ~90 cards in the pool. Make the data internally consistent — the deck shown should actually be buildable from the pool shown, and the archetype signals should match the cards present.

## Constraints

- **Single page** — no routing, no multi-screen flow. Tabbed panels are fine.
- **Interactive but lightweight** — hover states, tab switching, sortable tables, filter inputs that actually filter. No backend, no real ML, no animations beyond instant transitions.
- **Self-contained React component** — usable as a single artifact file.
- **No fake-confidence UI tricks** — don't add spinners or "AI is thinking" animations for show. The aesthetic is "data is already here, look at it."

## What I'm trying to learn from this demo

1. Does Bloomberg-terminal aesthetic actually work for MTG sealed analysis, or does it feel cold/wrong in this context?
2. How much information density is too much before the UI becomes unreadable?
3. Which pane arrangement makes the cross-pane workflow (look at signals → check the deck → spot-check a card) feel natural?
4. Where does MTG flavor land well, and where does it feel forced?

Take a swing. Surprise me with the layout if you have a strong opinion — I'd rather see a confident design choice than a hedged one.
