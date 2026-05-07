"""
Stage 1 LLM Usage Summary
==========================
Reads llm_usage_stage1.jsonl and prints a spend/latency summary.

Usage:
    python stage1_llm_usage_summary.py

Prints:
  - Total API calls (non-cached) and failures
  - Total + average cost in USD
  - Token counts
  - p50/p95 latency
  - Top-10 most expensive cards
  - Score clamp warnings (flag for prompt/model drift investigation)
"""

import json
from pathlib import Path

USAGE_LOG = Path("llm_usage_stage1.jsonl")
_W = 72  # display width


def main():
    if not USAGE_LOG.exists():
        print("No usage log found at llm_usage_stage1.jsonl.")
        print("Run stage1_holdout_test.py first to generate API calls.")
        return

    records = []
    for line in USAGE_LOG.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    if not records:
        print("Usage log is empty.")
        return

    successful = [r for r in records if "llm_score" in r]
    errors     = [r for r in records if "error" in r]

    total_input  = sum(r.get("input_tokens", 0) for r in successful)
    total_output = sum(r.get("output_tokens", 0) for r in successful)
    total_cost   = sum(r.get("cost_usd", 0.0) for r in successful)
    avg_cost     = total_cost / len(successful) if successful else 0.0

    latencies = sorted(r["latency_ms"] for r in successful if "latency_ms" in r)
    p50 = latencies[len(latencies) // 2] if latencies else 0
    p95_idx = max(0, int(len(latencies) * 0.95) - 1)
    p95 = latencies[p95_idx] if latencies else 0

    print("=" * _W)
    print("Stage 1 LLM Usage Summary".center(_W))
    print("=" * _W)
    print(f"  Total API calls (non-cached):  {len(successful)}")
    print(f"  Failed calls:                  {len(errors)}")
    print(f"  Total input tokens:            {total_input:,}")
    print(f"  Total output tokens:           {total_output:,}")
    print(f"  Total cost (USD):              ${total_cost:.5f}")
    print(f"  Avg cost per call (USD):       ${avg_cost:.5f}")
    print(f"  Latency p50 / p95:             {p50}ms / {p95}ms")

    # Top-10 most expensive cards
    print(f"\n  {'Top calls by cost'}")
    print(f"  {'Card':<50} {'Cost':>10} {'Latency':>9}")
    print(f"  {'-' * 70}")
    for r in sorted(successful, key=lambda x: -x.get("cost_usd", 0.0))[:10]:
        name = r.get("card_name", "?")[:50]
        cost = r.get("cost_usd", 0.0)
        lat  = r.get("latency_ms", 0)
        print(f"  {name:<50} ${cost:>9.5f} {lat:>7}ms")

    # Score clamp warnings — indicates prompt drift if these appear frequently
    clamped = [r for r in successful if r.get("score_clamped")]
    print()
    if clamped:
        print(f"  CLAMP WARNINGS — {len(clamped)} score(s) fell outside [0, 10]:")
        for r in clamped:
            raw  = r.get("raw_score_before_clamp", "?")
            final = r.get("llm_score", "?")
            print(f"    {r.get('card_name', '?')}: raw={raw}, clamped={final}")
        print("  If clamps recur, inspect the prompt for score bias.")
    else:
        print("  No score clamps detected.")

    # Error details
    if errors:
        print(f"\n  FAILED CALLS ({len(errors)}):")
        for r in errors:
            print(f"    {r.get('card_name', '?')}: {r.get('error', '?')[:120]}")


if __name__ == "__main__":
    main()
