"""state_probe.py -- one cache-state trial of the 6-pool Stage-2 snapshot (§1).
Brief: stage2_snapshot_reproducibility_brief_2026-06-25.md.

Runs select_archetypes on each anchor pool and prints, per pool, the #1 and #2
DEDUPED configs (as the production entry point returns them) + the #1-vs-#2
viability margin. Pool_5 and Pool_3 are starred (the near-tie watch-points).

The cache REGIME is whatever the cwd holds at process start (the bash driver
sets it up). Read-only over scoring; no scoring/threshold/engine code touched.
Run with PYTHONHASHSEED fixed and the API key blanked so the regime is exactly
the on-disk cache state (no live calls)."""
import contextlib, hashlib, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stage2_archetype_selector import select_archetypes  # noqa: E402


def quiet():
    return contextlib.redirect_stderr(open(os.devnull, "w", encoding="utf-8"))


def inv():
    return ", ".join(
        f"{f}={'present' if Path(f).exists() else 'absent'}"
        for f in ("llm_cache.sqlite", "llm_cache_stage1.sqlite")
    )


label = sys.argv[1] if len(sys.argv) > 1 else "?"
pools = json.loads(Path("stage2_anchor_pools.json").read_text(encoding="utf-8"))["pools"]
start_inv = inv()

rows, picks = [], []
for p in pools:
    pid = p["pool_id"]
    with quiet():
        res = select_archetypes(p["cards"], top_n=3)

    def fmt(r):
        if not r:
            return ("(none)", "", 0.0)
        pk = "".join(r["main_colors"]) + ("+" + "".join(r["splash_colors"]) if r["splash_colors"] else "")
        return (pk, r["archetype"], r["viability_score"])

    p1 = fmt(res[0] if res else None)
    p2 = fmt(res[1] if len(res) > 1 else None)
    margin = round(p1[2] - p2[2], 2)
    rows.append((pid, p1, p2, margin))
    picks.append(f"{pid}:{p1[0]}:{p1[1]}:{p1[2]}")

digest = hashlib.sha256(repr(picks).encode()).hexdigest()[:16]
print(f"### STATE {label} | hashseed={os.environ.get('PYTHONHASHSEED')} | "
      f"caches_at_start: {start_inv} | pick_digest={digest}")
for pid, p1, p2, margin in rows:
    star = "  <<< near-tie watch" if pid in ("Pool_5", "Pool_3") else ""
    print(f"  {pid}: #1 {p1[0]:<5} {p1[1]:<26} v={p1[2]:<5} | "
          f"#2 {p2[0]:<5} {p2[1]:<26} v={p2[2]:<5} | margin={margin}{star}")
