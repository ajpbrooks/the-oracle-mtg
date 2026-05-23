# Synergy Finder + Bridge Cards Revival — §3 Investigation
**Branch:** synergy-bridge-revival
**Executed:** 2026-05-23
**Executed by:** Claude Code

---

## §3a — Slug mapping verification

Engine count: 24. Unique slugs: 24. Both invariants hold.

| Slug | Engine name |
|---|---|
| `1_1_counters` | +1/+1 Counters |
| `aristocrats` | Aristocrats |
| `artifacts` | Artifacts |
| `blink` | Blink |
| `enchantress` | Enchantress |
| `energy` | Energy |
| `infect` | Infect |
| `landfall` | Landfall |
| `lifegain` | Lifegain |
| `mill` | Mill |
| `reanimator` | Reanimator |
| `sos_lorehold_flashback` | SOS Lorehold Flashback |
| `sos_prismari_opus` | SOS Prismari Opus |
| `sos_quandrix_increment` | SOS Quandrix Increment |
| `sos_silverquill_repartee` | SOS Silverquill Repartee |
| `sos_witherbloom_lifegain` | SOS Witherbloom Lifegain |
| `spellslinger` | Spellslinger |
| `superfriends` | Superfriends |
| `tmnt_alliance` | TMNT Alliance |
| `tmnt_disappear` | TMNT Disappear |
| `tmnt_mutagen` | TMNT Mutagen |
| `tmnt_sneak` | TMNT Sneak |
| `tokens` | Tokens |
| `voltron` | Voltron |

**Result: PASS.**

### Witherbloom rename — Investigation finding

One slug mismatch discovered at investigation time:

- **Current engine name:** "SOS Witherbloom Lifegain" → slug `sos_witherbloom_lifegain`
- **Backup file:** `synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl`
- **Root cause:** The engine variable `SOS_WITHERBLOOM_INFUSION_ENGINE` in `role_taxonomy.py:6372` has `name="SOS Witherbloom Lifegain"` — the display name was updated after the Gen4 build on 2026-04-23, but the variable name retained "INFUSION". The backup file was named from the old display name.
- **Resolution:** Deploy script uses `SLUG_OVERRIDES` to map `sos_witherbloom_lifegain` → `synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl`. Graph content is valid — same B/G Witherbloom archetype; the rename was cosmetic. See D-Rev-1.

---

## §3b — Source manifest

24 files confirmed in `backups/`. Byte counts and SHA-256 prefixes (16 hex chars):

| File | Bytes | SHA-256 (prefix) |
|---|---|---|
| synergy_graph_1_1_counters_20260423_151254.pkl | 1,259,883 | a82b5c6ae068ff7e |
| synergy_graph_aristocrats_20260423_151258.pkl | 3,868,215 | 318297c2240a32d9 |
| synergy_graph_artifacts_20260423_151332.pkl | 691,424 | 7705156a8f45d51f |
| synergy_graph_blink_20260423_151315.pkl | 923,213 | d9f24d1b7a3d8ae0 |
| synergy_graph_enchantress_20260423_151323.pkl | 203,405 | 741bae7884669a9e |
| synergy_graph_energy_20260423_151320.pkl | 166,970 | d953c882cd9b8b7b |
| synergy_graph_infect_20260423_151335.pkl | 733,753 | c5fed499d64b2a06 |
| synergy_graph_landfall_20260423_151247.pkl | 345,719 | f4d121f2f102612a |
| synergy_graph_lifegain_20260423_151250.pkl | 2,260,527 | 5fbf84cb938b5d72 |
| synergy_graph_mill_20260423_151325.pkl | 347,267 | ca68cc39eef7a8c7 |
| synergy_graph_reanimator_20260423_151311.pkl | 1,414,498 | 03a1aff66de31d52 |
| synergy_graph_sos_lorehold_flashback_20260423_151449.pkl | 877,189 | 046255c2eb02951b |
| synergy_graph_sos_prismari_opus_20260423_151443.pkl | 406,297 | 5d30863ccb6c0c5b |
| synergy_graph_sos_quandrix_increment_20260423_151453.pkl | 275,120 | 9d5ee5053fd34d1e |
| synergy_graph_sos_silverquill_repartee_20260423_151438.pkl | 470,661 | 1042f5007f40d8d6 |
| synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl | 513,485 | b747165cd8c18315 |
| synergy_graph_spellslinger_20260423_151308.pkl | 2,206,110 | 096d92a73697d84e |
| synergy_graph_superfriends_20260423_151337.pkl | 510,170 | bd1fe181d9427d22 |
| synergy_graph_tmnt_alliance_20260423_151433.pkl | 1,738,022 | 7b69217b48fe2023 |
| synergy_graph_tmnt_disappear_20260423_151415.pkl | 2,386,187 | 6462b3c1c91d91c4 |
| synergy_graph_tmnt_mutagen_20260423_151242.pkl | 1,736,594 | 4429f01cfc5b9cd3 |
| synergy_graph_tmnt_sneak_20260423_151340.pkl | 3,862,621 | 79d217afcd0fd0a1 |
| synergy_graph_tokens_20260423_151304.pkl | 917,344 | 7a876e042ab3736a |
| synergy_graph_voltron_20260423_151328.pkl | 1,376,145 | 35581a37768bf231 |

**Total: 24 files. All > 1 KB (smallest: energy at 166,970 bytes).**

---

## §3c — Runtime-path collision check

**Result: PASS — zero `synergy_graph_*.pkl` files in repo root prior to deploy.**

Verified in worktree and main repo root before any deploy action.

---

## §3d — Schema compatibility probe

Three graphs probed using `synergy_graph.load_graph()`:

| File | Probe type | Result | Nodes | Edges |
|---|---|---|---|---|
| synergy_graph_sos_witherbloom_infusion_20260423_151446.pkl | Renamed engine (highest risk) | LOAD OK | 1,548 | 2,017 |
| synergy_graph_aristocrats_20260423_151258.pkl | Generic (representative) | LOAD OK | 4,418 | 33,931 |
| synergy_graph_tmnt_mutagen_20260423_151242.pkl | TMNT (oldest, schema-drift risk) | LOAD OK | 2,918 | 14,702 |

**Result: PASS — all three load without exception. B2 expected to PASS for all 24.**

---

## §3 Summary

| Check | Result |
|---|---|
| Slug mapping | PASS (24 engines, 24 unique slugs) |
| Witherbloom rename | Finding: 1 cosmetic rename handled via SLUG_OVERRIDES in deploy script (D-Rev-1) |
| Source manifest | 24 files, all > 1 KB, hashes recorded above |
| Collision check | PASS (repo root clear) |
| Schema probe | PASS (3/3 representative probes load OK) |

**Go/no-go recommendation: GO.** Proceed to §4 implementation.

Note on gitignore: `*.pkl` is gitignored globally in `.gitignore:37`. Deployed runtime files are not git-tracked. D-Rev-2 (formerly D-Rev-1) addresses disposition. The deploy script is committed; the runtime files are regenerable by running it.
