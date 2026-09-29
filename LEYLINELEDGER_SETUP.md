# @LeylineLedger Content Export — Setup Runbook (2026-09-17)

**Purpose.** Stage daily price-movement data (biggest movers, new-set price behavior,
raw latest snapshot) somewhere the @LeylineLedger content pipeline — running on its own
cloud machine — can read it. Same two-tier account split as the existing price-archive
backup (`backup_setup_2026-07-22.md`): the daily snapshot task runs as SYSTEM, which
cannot see your per-user Google Drive folder, so export-and-mirror are two steps.

**What got added**
- `leylineledger_export.py` — reads `price_history.sqlite` **read-only**, writes
  `manifest.json`, `latest_snapshot.csv`, `movers.csv`, `new_sets.json` to
  `leylineledger_export/`. Read the module docstring — especially the FRESHNESS
  CONTRACT section — before wiring up content generation downstream.
- `run_price_snapshot.bat` — **updated** to call `leylineledger_export.py` right after
  the snapshot, same SYSTEM task, no new task to register. Writes locally only.
- `mirror_leylineledger_to_gdrive.bat` — **new**, user-context task, ships
  `leylineledger_export/` to Google Drive via `robocopy /MIR`.

**Nothing about the actual price snapshot logic changed** — `price_snapshotter.py` is
untouched. This is purely a read-only consumer bolted on after it.

---

## Setup steps

**1. Confirm/edit the Drive path in `mirror_leylineledger_to_gdrive.bat`.**
Defaults to `G:\My Drive\LeylineLedger` (same drive letter as `mirror_to_gdrive.bat`).
Edit the `DST` line if your Drive-for-Desktop mounts elsewhere, or if you want the bot
pipeline pointed at a different folder name. This is the folder you'll share access to
from the cloud machine running the bots — Google Drive lets you share a specific
subfolder without exposing the rest of your Drive.

**2. No new task for the export itself** — it's already wired into your existing
09:00 SYSTEM snapshot task via the updated `run_price_snapshot.bat`. Nothing to
register.

**3. Register the new mirror task** (your user account, daily ~09:10 — the snapshot +
export together take well under a minute, so 10 minutes of buffer is generous). In an
elevated PowerShell:
```
schtasks /Create /TN "LeylineLedgerMirror" /TR "C:\dev\the-oracle-mtg\mirror_leylineledger_to_gdrive.bat" /SC DAILY /ST 09:10 /RU ajpbr /RP * /F
```
`/RP *` prompts for your password (same reasoning as the existing `OraclePriceBackupMirror`
task — needs to run whether or not you're logged on).

**4. Smoke-test now, without waiting for tomorrow:**
```
C:\dev\the-oracle-mtg\run_price_snapshot.bat
C:\dev\the-oracle-mtg\mirror_leylineledger_to_gdrive.bat
type C:\dev\the-oracle-mtg\leylineledger_export.log
type C:\dev\the-oracle-mtg\leylineledger_mirror.log
```
Confirm `manifest.json`, `latest_snapshot.csv`, `movers.csv`, `new_sets.json` appear in
both `C:\dev\the-oracle-mtg\leylineledger_export\` and your Google Drive
`LeylineLedger` folder.

**5. Before the bot layer posts anything**, it should read `manifest.json` first and
skip/caveat when `is_stale` is true or `recent_gap_dates` is non-empty — see the
FRESHNESS CONTRACT in the script docstring. This is not optional polish: three
snapshot days have been silently missed since 2026-07-16 (most recently 2026-09-09,
*after* the liveness monitor was supposedly built), and a brand-new account has no
credibility buffer for confidently posting "today's biggest mover" off stale data.

---

## Operational notes

- `leylineledger_export.py` opens the archive with SQLite's read-only URI mode
  (`mode=ro`) — it cannot write to `price_history.sqlite` even if something in it were
  broken. It has no failure path that touches the live archive.
- Robocopy exit codes 0-7 are all "success" (bits for "files copied" / "extra files
  removed" etc, not error flags) — the script only treats 8+ as a real failure. Don't
  be alarmed by a nonzero exit in the log.
- `leylineledger_sets_cache.json` is a small cached copy of Scryfall's `/sets` index
  (not the multi-hundred-MB card bulk), refreshed automatically if older than 12h.
  Gitignored, like the export folder itself.
- **Not yet done**: the export currently reruns the *whole* movers computation each
  day rather than only the delta — fine at current archive size (a few hundred
  thousand rows), worth revisiting if runtime becomes noticeable as the archive grows
  over the coming year.
- **Scope note**: this pulls data OUT of the Oracle project for a separate,
  public-facing use. It doesn't touch the PPR/revival price-history track at all — but
  see the priority discussion in chat about time split against the Oct 2 Reality
  Fracture pre-registration gate.
