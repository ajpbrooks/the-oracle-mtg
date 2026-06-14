# Refresh Tooling Fix — User-Agent + default_cards fetch: Claude Code Kickoff

**Cowork → Code (2026-06-13).** Split out per **D10c-8 ruling 3** and landed **first**, ahead of the Marvel loader branch. This is a live **BLOCKER**: runbook Step 1 (`refresh_data.py --download-only`) fails today, which blocks *any* onboarding. Small, self-contained, own commit. **Model:** Sonnet 4.6. Off the classifier gate (refresh infra — D10c-4/-5 separation).

## The two defects (Code-diagnosed in the §3 investigation)
1. **No User-Agent → HTTP 400.** `data_manager.download_bulk()` (≈ `data_manager.py:195`) issues its Scryfall calls without a `User-Agent` header, and Scryfall now hard-rejects that with 400. Every refresh is broken.
2. **`default_cards` is never fetched.** The same tooling only ever pulls `oracle_cards`. The Marvel loader (D10c-8) sources the msh main set **and** the 60 Source Material from `default-cards.json`, so the refresh must produce it.

## The fix
1. **Add a `User-Agent` header to all Scryfall HTTP calls** in `data_manager.py` (the ~3 call sites: bulk-index lookup + the bulk download(s)). Use a descriptive UA per Scryfall's API etiquette (e.g. `the-oracle-mtg/1.0 (contact: <repo or email>)`). A clear constant, reused across the calls.
2. **Fetch `default_cards` alongside `oracle_cards`.** Add the `default_cards` bulk type to the download path and wire it into `refresh_data.py --download-only` so a refresh writes both `oracle_cards.json` and `default-cards.json` to the repo root (both gitignored, regenerable). Keep `oracle_cards` behavior intact.

## Validation
- `python refresh_data.py --download-only` exits 0 and writes a fresh **`oracle_cards.json` and `default-cards.json`** (both dated current).
- `python refresh_data.py --check` still behaves (exit 0 up-to-date / 2 newer-available).
- Confirm Scryfall returns 200 (not 400) with the UA — a quick logged status or a one-line assertion in the run.
- oracle-validator not required for this infra change, but report the before/after status-code + the two written filenames/sizes.

## Stop-and-report
- The bulk-download path is structured such that adding `default_cards` isn't a small change (e.g. hard-coded single-bulk assumptions everywhere) → flag and we scope it, don't refactor broadly here.
- Anything beyond the UA header + the `default_cards` fetch → flag, don't fold in.

## Logistics
- **Explicit worktree:** `the-oracle-mtg-refresh-tooling-fix`, branch `refresh-tooling-ua-defaultcards`. Own commit; report back with the validation output. Cowork blesses → `--no-ff` merge to master. The Marvel loader branch (`marvel-multicode-pool`) rebases on / depends on this.
