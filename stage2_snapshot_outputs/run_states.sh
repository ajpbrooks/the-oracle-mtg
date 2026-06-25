#!/usr/bin/env bash
# §1 controlled cache-toggle (stage2_snapshot_reproducibility_brief_2026-06-25.md).
# 4 cache states x the 6-pool Stage-2 snapshot. PYTHONHASHSEED=0, API key blanked,
# each state from a CLEAN start (any cache a run recreates is deleted between trials).
# Records Pool_5 #1 pick + #1-vs-#2 margin per state, and stage1-cache rowcount
# before/after each run (to expose mid-run recreation, the contradiction note).
set -u
WT="/c/dev/the-oracle-mtg-stage2-snapshot-fixture"
MAIN="/c/dev/the-oracle-mtg"
OUT="$WT/stage2_snapshot_outputs"
cd "$WT"

clean() {
  rm -f "$WT"/llm_cache.sqlite "$WT"/llm_cache_stage1.sqlite \
        "$WT"/llm_cache.sqlite-journal "$WT"/llm_cache_stage1.sqlite-journal
}

rowcount() { # $1 = sqlite path -> rowcount | "absent" | "NA(...)"
  if [ -f "$1" ]; then
    python "$OUT/_rowcount.py" "$1"
  else
    echo "absent"
  fi
}

run_state() { # $1=label  $2=description
  echo "================ STATE $1 : $2 ================"
  echo "[before] stage1=$(rowcount "$WT/llm_cache_stage1.sqlite") rows | llm_cache.sqlite=$([ -f "$WT/llm_cache.sqlite" ] && echo present || echo absent)"
  PYTHONHASHSEED=0 ANTHROPIC_API_KEY= python "$OUT/state_probe.py" "$1" 2>/dev/null
  echo "[after ] stage1 file: $([ -f "$WT/llm_cache_stage1.sqlite" ] && echo present || echo absent) | stage1 rows=$(rowcount "$WT/llm_cache_stage1.sqlite")"
  echo
}

clean; cp "$MAIN/llm_cache.sqlite" "$WT/"; cp "$MAIN/llm_cache_stage1.sqlite" "$WT/"
run_state "a_both"        "both caches present (= deployment main checkout)"

clean; cp "$MAIN/llm_cache.sqlite" "$WT/"
run_state "b_only_big"    "only llm_cache.sqlite (synergy/hybrid_classifier)"

clean; cp "$MAIN/llm_cache_stage1.sqlite" "$WT/"
run_state "c_only_stage1" "only llm_cache_stage1.sqlite (Stage-1 override)"

clean
run_state "d_neither"     "neither cache (cold rules-only = fresh clone)"

clean
echo "cleanup: caches removed from worktree (kept gitignored regardless)"
