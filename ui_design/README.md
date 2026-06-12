# UI Design (Claude Design) — staging folder

**Purpose:** a spot for Anthony's Claude Design UI artifacts that Cowork and Claude Code can both read, so the UI informs the build where it actually binds — without pulling the demo/orchestrator workstream forward prematurely.

**Created:** 2026-06-12. Drop spot only; not yet incorporated into active work.

## What's most useful to drop here (in priority order)
1. **What each screen displays** — even a plain list of the fields/data each view shows (card quality, archetype, confidence, rationale "why this pick", splash candidates, role coverage…). This is the highest-value input: it defines the data contract the backend must produce.
2. **Exported code**, if Claude Design produces any (HTML/React/CSS) — the literal components.
3. **Mockups / screenshots / design specs** — visual reference for Stage 5 output shaping.
4. **Any interaction notes** — Mode A (build-for-me) vs Mode B (signals) flows, what's clickable, what the user does.

## How / when this gets used (per PROJECT_STATE)
- The UI binds at **Stage 5 (output shaping)** and the **orchestrator API contract** — NOT Stages 1–3 or the per-set profiler workflow (those are UI-agnostic).
- **Now / cheap:** a "UI-implied data contract" read — Cowork extracts what data each screen needs → (a) de-risks the contract unknown, (b) tells us whether parked items 10b-3 (confidence bands) and 10b-4 (edit-pass tooling) have a consumer here, (c) flags pipeline outputs to preserve now rather than rebuild later.
- **Parked until the gap analysis** (behind 10c + Marvel onboarding): Stage 5 design, the API layer, and the orchestrator wiring. The gap analysis is where the UI contract becomes load-bearing.

## Tracking note
If the exports are large or binary (images, bundled code), add them to `.gitignore` and keep this README as the tracked index. If they're lightweight specs we want versioned, track them. Decide once the actual artifacts are here. Cowork never runs git — Anthony/Code commit.
