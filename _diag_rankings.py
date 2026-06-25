"""Full config rankings per pool, baseline vs a strong-suppression candidate, to see
whether the true archetype is reachable at #1 once Silverquill is de-degenerated, or
whether a rival (e.g. Lorehold on Pool_3) is the real competitor (scope question)."""
import os, sys, json
from pathlib import Path
os.environ.pop("ANTHROPIC_API_KEY", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage2_archetype_selector as s2
from stage2_silverquill_experiment import make_patched_tag, make_patched_premium, _ORIG_TAG, _ORIG_PREM

POOLS = json.loads(Path("stage2_anchor_pools.json").read_text(encoding="utf-8"))["pools"]


def full_ranking(pool_raw):
    scored = s2.load_pool(pool_raw)
    tags = s2.tag_archetypes(scored)
    configs = s2.enumerate_configs(scored, tags)
    rows = []
    for mc, sp, arch in configs:
        m = s2.score_config(mc, sp, arch, scored, tags)
        rows.append((mc, sp, arch, m))
    # dedupe by (mainframe, arch) keeping best, like select_archetypes
    rows.sort(key=lambda x: x[3]["viability_score"], reverse=True)
    seen = set(); ded = []
    for mc, sp, arch, m in rows:
        k = (frozenset(mc), arch)
        if k not in seen:
            seen.add(k); ded.append((mc, sp, arch, m))
    return ded


def show(pid, pool_raw, expected_main, expected_arch, label):
    ded = full_ranking(pool_raw)
    print(f"\n--- {pid} [{label}] expected={''.join(expected_main)} {expected_arch.split()[1]} ---")
    print(f"  {'rk':>2} {'config':22} {'viab':>6} {'avg23':>6} {'aprem':>6} {'align':>5} {'rem':>3}")
    exp_rank = None
    for i, (mc, sp, arch, m) in enumerate(ded[:8], 1):
        cfg = f"{''.join(sorted(mc))}{'+'+''.join(sorted(sp)) if sp else ''} {arch.split()[1]}"
        print(f"  {i:>2} {cfg:22} {m['viability_score']:6.2f} {m['avg_top23']:6.2f} "
              f"{m['archetype_premium']:6.2f} {m['color_alignment']:5.2f} {m['removal_density']:3d}")
    for i, (mc, sp, arch, m) in enumerate(ded, 1):
        if sorted(mc) == sorted(expected_main) and arch == expected_arch:
            exp_rank = i
            print(f"   -> expected config rank = #{i}  viab={m['viability_score']:.2f} "
                  f"avg23={m['avg_top23']:.2f} aprem={m['archetype_premium']:.2f} "
                  f"align={m['color_alignment']:.2f} rem={m['removal_density']}")
            break
    if exp_rank is None:
        print("   -> expected config NOT in ranking")


def main():
    focus = {"Pool_2", "Pool_3", "Pool_5", "Pool_6"}
    # Baseline
    print("="*80, "\nBASELINE")
    for p in POOLS:
        if p["pool_id"] in focus:
            show(p["pool_id"], p["cards"], p["expected_main_colors"], p["expected_archetype"], "baseline")
    # Strong suppression: L2 w=0.20
    s2.tag_archetypes = make_patched_tag(None)
    s2._archetype_premium = make_patched_premium(0.20, 5)
    print("\n" + "="*80, "\nCANDIDATE C3_L2only_w20 (Silverquill premium de-degenerated)")
    for p in POOLS:
        if p["pool_id"] in focus:
            show(p["pool_id"], p["cards"], p["expected_main_colors"], p["expected_archetype"], "L2w20")
    s2.tag_archetypes = _ORIG_TAG
    s2._archetype_premium = _ORIG_PREM


if __name__ == "__main__":
    main()
