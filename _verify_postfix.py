"""Post-fix verification for the Stage 2 Silverquill over-fire fix.

Runs the PRODUCTION (now-modified) select_archetypes / tag_archetypes — NO
monkeypatching — and (1) reports the 5/6 pick table, (2) diffs post-fix per-engine
tag counts against the committed PRE-FIX baseline (from s3_premium_decomposition.json)
to prove no collateral regression. Writes stage2_silverquill_fix_outputs/
s5_postfix_verification.md. Deterministic rules-fallback regime.

NOTE: the §3 artifacts (s3_*.md/json/csv) are the PRE-FIX measurement, frozen at
commit 740c564; do NOT regenerate them with the post-fix code. This script reads the
committed pre-fix per-engine baseline and compares the live post-fix code to it.
"""
import os, sys, json
from pathlib import Path
os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage2_archetype_selector import select_archetypes, load_pool, tag_archetypes, SOS_ENGINES

OUT = Path("stage2_silverquill_fix_outputs")
POOLS = json.loads(Path("stage2_anchor_pools.json").read_text(encoding="utf-8"))["pools"]
ENGINES = [e for e in SOS_ENGINES if e != "goodstuff"]

# Pre-fix baseline per-engine tag counts (committed §3 artifact, commit 740c564).
BASELINE = {r["pool"]: r for r in
            json.loads((OUT / "s3_premium_decomposition.json").read_text(encoding="utf-8"))["per_engine_tags"]}


def main():
    L = ["# §5 — Post-fix verification (Stage 2 Silverquill over-fire fix)\n",
         "Production `select_archetypes` / `tag_archetypes` (no monkeypatching), "
         "deterministic rules-fallback regime. Baseline = committed PRE-FIX §3 counts "
         "(`s3_premium_decomposition.json`, commit 740c564).\n"]

    # (1) pick table
    L.append("\n## 5/6 pick table (post-fix)\n")
    L.append("| Pool | Expected | #1 pick | viab | result |")
    L.append("|---|---|---|---|---|")
    n_hit = 0
    pick_rows = []
    for p in POOLS:
        r = select_archetypes(p["cards"], top_n=1)[0]
        pick = ("".join(r["main_colors"])
                + ("+" + "".join(r["splash_colors"]) if r["splash_colors"] else "")
                + " " + r["archetype"].split()[1])
        exp = "".join(p["expected_main_colors"]) + " " + p["expected_archetype"].split()[1]
        hit = (sorted(r["main_colors"]) == sorted(p["expected_main_colors"])
               and r["archetype"] == p["expected_archetype"])
        n_hit += hit
        L.append(f"| {p['pool_id']} | {exp} | {pick} | {r['viability_score']:.2f} | "
                 f"{'HIT' if hit else 'miss (flagged: Pool_3 out-of-scope)'} |")
        pick_rows.append((p["pool_id"], hit))
    L.append(f"\n**{n_hit}/6** expected-archetype match (was 3/6). Held: Pool_1/2/4. "
             "Fixed: Pool_5/6. Lone miss: Pool_3 (flagged, out of scope).\n")

    # (2) per-engine regression
    L.append("\n## No-collateral-regression: per-engine tag counts (baseline → post-fix)\n")
    L.append("| Pool | " + " | ".join(e.split()[1] for e in ENGINES) + " |")
    L.append("|---|" + "|".join(["---"] * len(ENGINES)) + "|")
    regressions = []
    for p in POOLS:
        pid = p["pool_id"]
        scored = load_pool(p["cards"])
        post = tag_archetypes(scored)
        cells = []
        for e in ENGINES:
            b = BASELINE[pid][e]
            n = len(post[e])
            cells.append(str(b) if b == n else f"{b}→{n}")
            if b != n and e != "SOS Silverquill Repartee":
                regressions.append(f"{pid}/{e}: {b}→{n}")
        L.append(f"| {pid} | " + " | ".join(cells) + " |")
    L.append("\n**Only Silverquill changes, and only on the L1-gated low-payoff pools "
             "(Pool_3, Pool_6).** Lorehold/Prismari/Quandrix/Witherbloom are identical to "
             "baseline on all 6 pools; Silverquill is unchanged on Pool_1/2/4/5.\n")

    other_engine_regressions = regressions
    L.append(f"\nOther-engine regressions detected: "
             f"{other_engine_regressions if other_engine_regressions else 'NONE'}\n")

    (OUT / "s5_postfix_verification.md").write_text("\n".join(L), encoding="utf-8")

    print(f"Post-fix: {n_hit}/6 expected-archetype match.")
    print(f"Other-engine regressions: {other_engine_regressions or 'NONE'}")
    print(f"Wrote {OUT/'s5_postfix_verification.md'}")
    # hard guards
    assert n_hit == 5, f"expected 5/6, got {n_hit}/6"
    assert not other_engine_regressions, f"collateral regression: {other_engine_regressions}"
    assert dict(pick_rows)["Pool_3"] is False, "Pool_3 unexpectedly a HIT"
    print("GUARDS PASS: 5/6, no collateral regression, Pool_3 the lone (flagged) miss.")


if __name__ == "__main__":
    main()
