"""
Stage 1 Phase 1B — SOS Pool Survey Runner
==========================================
Scores every non-land, non-token card in the SOS sealed pool using the Stage 1
rules + LLM hybrid scorer. Produces two output files:

  sos_pool_scores.csv  — full breakdown, importable to Excel / pandas for analysis
  sos_pool_scores.html — sortable, filterable browser table for eyeball review

Acceptance criteria (from Phase 1B brief):
  - All SOS cards scored (modulo lands/tokens)
  - Score distribution roughly 5-15% bombs (9+), 50-60% playables (5-7), 5-15% junk (<3)
  - LLM trigger rate 5-15%
  - Both validators still pass (run separately after this script)
  - Cost under $0.50 on first run; subsequent runs near-zero (LLM cache)

Usage:
  python score_full_sos_pool.py

Output files are gitignored (survey data, not source).
"""

import csv
import html as html_lib
import json
import sys
from datetime import datetime
from pathlib import Path

from card_quality_scorer import score_card
from stage1_card_loader import load_card_from_scryfall

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SCRYFALL_PATH = Path("oracle_cards.json")
OUTPUT_CSV    = Path("sos_pool_scores.csv")
OUTPUT_HTML   = Path("sos_pool_scores.html")
TARGET_SET    = "sos"   # Scryfall set code for SOS (confirmed 271 cards)

# CSV column order — maps score_dict key → CSV header label
CSV_COLUMNS = [
    ("name",           "Name"),
    ("mana_cost",      "Mana Cost"),
    ("type_line",      "Type"),
    ("base_quality",   "Score"),
    ("rules_score",    "Rules Score"),
    ("class_rate",     "Class Rate"),
    ("evasion",        "Evasion"),
    ("ca",             "CA"),
    ("modal",          "Modal"),
    ("sink",           "Sink"),
    ("defense",        "Defense"),
    ("pip_pen",        "Pip Pen"),
    ("confidence",     "Confidence"),
    ("low_confidence", "Low Conf"),
    ("llm_used",       "LLM Used"),
    ("llm_confidence", "LLM Conf"),
]


# ---------------------------------------------------------------------------
# Output: CSV
# ---------------------------------------------------------------------------

def write_csv(results, path):
    """Write scored results to a CSV file with one row per card."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([label for _, label in CSV_COLUMNS])
        for r in results:
            writer.writerow([r.get(key, "") for key, _ in CSV_COLUMNS])
    print(f"CSV written: {path}  ({len(results)} rows)")


# ---------------------------------------------------------------------------
# Output: HTML sortable table
# ---------------------------------------------------------------------------

def _row_bg(score):
    """Return background color for a score band."""
    if score >= 9.0:
        return "#c3e6cb"   # light green  — bomb
    if score >= 7.0:
        return "#d4edda"   # pale green   — excellent
    if score >= 5.0:
        return "#ffffff"   # white        — playable
    if score >= 3.0:
        return "#fff3cd"   # light yellow — marginal
    return "#f8d7da"       # light red    — junk


def _llm_badge(r):
    """Return HTML badge string for the LLM column."""
    if r.get("llm_used"):
        return '<span style="background:#cce5ff;padding:1px 5px;border-radius:3px;font-size:0.8em">LLM</span>'
    if r.get("low_confidence") and not r.get("llm_used"):
        return '<span style="background:#ffeeba;padding:1px 5px;border-radius:3px;font-size:0.8em">FAIL</span>'
    return ""


def _safe(val):
    """HTML-escape a value for use in attribute or text context."""
    return html_lib.escape(str(val) if val is not None else "", quote=True)


def _truncate(text, max_len=70):
    """Truncate text for display; full text available via title attr."""
    if not text or len(text) <= max_len:
        return text or ""
    return text[:max_len].rstrip() + "…"


def write_html(results, path, skipped, timestamp):
    """
    Write a self-contained sortable HTML table.

    Features:
    - Click any column header to sort (click again to reverse)
    - Filter input searches by name
    - Rows color-coded by score band
    - Oracle text truncated; hover for full text
    - LLM column shows LLM/FAIL badges
    - Each row has a permalink anchor: #card-{sanitized-name}
    """
    # Pre-sort by score descending for initial view (best cards first)
    sorted_results = sorted(results, key=lambda r: r["base_quality"], reverse=True)

    html_columns = [
        ("name",         "Name",       False),  # (key, header, is_numeric)
        ("mana_cost",    "Cost",       False),
        ("type_line",    "Type",       False),
        ("base_quality", "Score",      True),
        ("rules_score",  "Rules",      True),
        ("class_rate",   "Class",      True),
        ("evasion",      "Evasion",    True),
        ("ca",           "CA",         True),
        ("modal",        "Modal",      True),
        ("sink",         "Sink",       True),
        ("defense",      "Def",        True),
        ("pip_pen",      "Pip−",       True),
        ("confidence",   "Conf",       True),
        ("",             "LLM",        False),  # special: rendered from _llm_badge
        ("oracle_text",  "Oracle",     False),
    ]

    def make_row(r):
        anchor = re.sub(r'[^a-zA-Z0-9-]', '-', r["name"])
        bg = _row_bg(r["base_quality"])
        cells = []
        for key, _, is_num in html_columns:
            if key == "":
                # LLM badge column
                cells.append(f'<td>{_llm_badge(r)}</td>')
            elif key == "oracle_text":
                full = r.get("oracle_text", "")
                short = _truncate(full, 70)
                cells.append(
                    f'<td class="oracle-cell" title="{_safe(full)}">{_safe(short)}</td>'
                )
            elif key == "name":
                val = _safe(r.get(key, ""))
                cells.append(f'<td><a id="card-{anchor}" href="#card-{anchor}">{val}</a></td>')
            elif is_num:
                val = r.get(key, "")
                display = f"{val:.2f}" if isinstance(val, float) else str(val) if val is not None else ""
                sort_val = val if val is not None else 0
                cells.append(f'<td data-sort="{sort_val}">{display}</td>')
            else:
                val = _safe(str(r.get(key, "") or ""))
                cells.append(f'<td>{val}</td>')
        row_cells = "\n".join(cells)
        return f'<tr style="background:{bg}">\n{row_cells}\n</tr>'

    header_cells = "".join(
        f'<th onclick="sortTable({i})" class="sortable">{label}</th>'
        for i, (_, label, _) in enumerate(html_columns)
    )

    rows_html = "\n".join(make_row(r) for r in sorted_results)

    # Score band legend
    legend_items = [
        ("#c3e6cb", "Bomb (9+)"),
        ("#d4edda", "Excellent (7–9)"),
        ("#ffffff", "Playable (5–7)"),
        ("#fff3cd", "Marginal (3–5)"),
        ("#f8d7da", "Junk (<3)"),
    ]
    legend_html = " &nbsp; ".join(
        f'<span style="background:{bg};padding:2px 8px;border:1px solid #ccc;border-radius:3px">{label}</span>'
        for bg, label in legend_items
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>SOS Pool — Stage 1 Score Survey</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            font-size: 13px; margin: 20px; color: #222; }}
    h1   {{ font-size: 1.4em; margin-bottom: 6px; }}
    p    {{ margin: 4px 0; color: #555; }}
    #filter {{ width: 260px; padding: 5px 8px; font-size: 13px;
               border: 1px solid #ccc; border-radius: 4px; margin: 10px 0; }}
    table  {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ddd; padding: 4px 7px; text-align: left;
              white-space: nowrap; }}
    th.sortable {{ cursor: pointer; background: #f0f0f0; user-select: none; }}
    th.sortable:hover {{ background: #e0e0e0; }}
    th.sort-asc::after  {{ content: " ▲"; font-size: 0.75em; }}
    th.sort-desc::after {{ content: " ▼"; font-size: 0.75em; }}
    td a {{ color: #333; text-decoration: none; }}
    td a:hover {{ text-decoration: underline; }}
    .oracle-cell {{ max-width: 250px; overflow: hidden; text-overflow: ellipsis;
                    cursor: help; color: #555; }}
    tr:hover td {{ filter: brightness(0.96); }}
  </style>
</head>
<body>
  <h1>SOS Pool — Stage 1 Score Survey</h1>
  <p>Generated: {timestamp} &nbsp;|&nbsp; {len(results)} cards scored &nbsp;|&nbsp; {skipped} skipped (lands/tokens/unsupported)</p>
  <p>{legend_html}</p>
  <p><input id="filter" type="text" placeholder="Filter by card name…" /></p>

  <table id="scoreTable">
    <thead>
      <tr>{header_cells}</tr>
    </thead>
    <tbody>
{rows_html}
    </tbody>
  </table>

  <script>
    // --- Name filter ---
    document.getElementById("filter").addEventListener("input", function() {{
      const q = this.value.toLowerCase();
      document.querySelectorAll("#scoreTable tbody tr").forEach(function(row) {{
        const name = row.cells[0].textContent.toLowerCase();
        row.style.display = name.includes(q) ? "" : "none";
      }});
    }});

    // --- Column sort ---
    let _sortState = {{col: null, dir: "asc"}};

    function sortTable(colIdx) {{
      const table    = document.getElementById("scoreTable");
      const tbody    = table.querySelector("tbody");
      const headers  = table.querySelectorAll("th");
      const rows     = Array.from(tbody.querySelectorAll("tr"));

      // Toggle direction if clicking the same column; reset to asc for new column
      if (_sortState.col === colIdx) {{
        _sortState.dir = _sortState.dir === "asc" ? "desc" : "asc";
      }} else {{
        _sortState.col = colIdx;
        _sortState.dir = "asc";
      }}

      // Update sort indicator classes on headers
      headers.forEach(function(th, i) {{
        th.classList.remove("sort-asc", "sort-desc");
        if (i === colIdx) th.classList.add("sort-" + _sortState.dir);
      }});

      rows.sort(function(a, b) {{
        const av = a.cells[colIdx].dataset.sort !== undefined
                   ? a.cells[colIdx].dataset.sort
                   : a.cells[colIdx].textContent.trim();
        const bv = b.cells[colIdx].dataset.sort !== undefined
                   ? b.cells[colIdx].dataset.sort
                   : b.cells[colIdx].textContent.trim();
        const an = parseFloat(av), bn = parseFloat(bv);
        let cmp;
        if (!isNaN(an) && !isNaN(bn)) {{
          cmp = an - bn;
        }} else {{
          cmp = String(av).localeCompare(String(bv));
        }}
        return _sortState.dir === "asc" ? cmp : -cmp;
      }});

      rows.forEach(function(r) {{ tbody.appendChild(r); }});
    }}
  </script>
</body>
</html>"""

    path.write_text(html, encoding="utf-8")
    print(f"HTML written: {path}  ({len(results)} rows)")


# ---------------------------------------------------------------------------
# Distribution summary — printed to stdout after scoring
# ---------------------------------------------------------------------------

def print_distribution_summary(results):
    """Print score distribution, band counts, and LLM usage stats."""
    scores = [r["base_quality"] for r in results]
    if not scores:
        print("No cards scored.")
        return

    sorted_scores = sorted(scores)
    mean = sum(scores) / len(scores)
    median = sorted_scores[len(sorted_scores) // 2]
    llm_count  = sum(1 for r in results if r.get("llm_used"))
    fail_count = sum(1 for r in results if r.get("low_confidence") and not r.get("llm_used"))

    print("\n=== Score Distribution ===")
    print(f"  N:      {len(scores)}")
    print(f"  Min:    {sorted_scores[0]:.2f}")
    print(f"  Median: {median:.2f}")
    print(f"  Mean:   {mean:.2f}")
    print(f"  Max:    {sorted_scores[-1]:.2f}")

    print("\n  Score bands:")
    bands = [
        (0,  3,  "junk"),
        (3,  5,  "marginal"),
        (5,  7,  "playable"),
        (7,  9,  "excellent"),
        (9,  99, "bomb"),
    ]
    for low, high, label in bands:
        count = sum(1 for s in scores if low <= s < high)
        pct   = 100 * count / len(scores)
        bar   = "#" * int(pct / 2)
        hi_str = str(high) if high < 99 else "+"
        print(f"    {label:10} ({low:2}-{hi_str:>2}): {count:4d} ({pct:5.1f}%)  {bar}")

    llm_pct  = 100 * llm_count  / len(results)
    fail_pct = 100 * fail_count / len(results)
    print(f"\n  LLM triggered:          {llm_count:4d} ({llm_pct:.1f}%)")
    print(f"  LLM failed (rules fallback): {fail_count:3d} ({fail_pct:.1f}%)")

    # Top 10 / bottom 10 for quick sanity check
    by_score = sorted(results, key=lambda r: r["base_quality"], reverse=True)
    print("\n  Top 10 (highest score):")
    for r in by_score[:10]:
        llm_flag = " [LLM]" if r.get("llm_used") else ""
        print(f"    {r['base_quality']:5.2f}  {r['name']}{llm_flag}")
    print("\n  Bottom 10 (lowest score):")
    for r in by_score[-10:]:
        llm_flag = " [LLM]" if r.get("llm_used") else ""
        print(f"    {r['base_quality']:5.2f}  {r['name']}{llm_flag}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

# Import re here for _make_row's anchor sanitization; already imported in loader
import re


def main():
    if not SCRYFALL_PATH.exists():
        print(f"ERROR: {SCRYFALL_PATH} not found. Run refresh_data.py first.", file=sys.stderr)
        sys.exit(1)

    print(f"Loading {SCRYFALL_PATH} …")
    with open(SCRYFALL_PATH, encoding="utf-8") as f:
        all_cards = json.load(f)

    sos_cards = [c for c in all_cards if c.get("set") == TARGET_SET]
    print(f"Found {len(sos_cards)} SOS-set entries in Scryfall data.")

    results  = []
    skipped  = 0
    errors   = 0

    for i, scryfall_dict in enumerate(sos_cards):
        card = load_card_from_scryfall(scryfall_dict)
        if card is None:
            skipped += 1
            continue

        try:
            score_dict = score_card(card)
        except Exception as e:
            print(f"[SCORE ERROR] {card.name}: {e}", file=sys.stderr)
            errors += 1
            continue

        # Attach display fields not returned by score_card
        score_dict["mana_cost"]   = card.mana_cost
        score_dict["type_line"]   = card.type_line
        score_dict["oracle_text"] = card.oracle_text

        results.append(score_dict)

        # Progress indicator every 50 cards (LLM calls make this slow)
        if (i + 1) % 50 == 0:
            llm_so_far = sum(1 for r in results if r.get("llm_used"))
            print(f"  … {i+1}/{len(sos_cards)} processed  ({len(results)} scored, {llm_so_far} LLM calls so far)")

    print(f"\nScored {len(results)} cards.  Skipped {skipped} (lands/tokens/unsupported).  Errors: {errors}.")

    if not results:
        print("No results to write. Exiting.")
        sys.exit(1)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    write_csv(results, OUTPUT_CSV)
    write_html(results, OUTPUT_HTML, skipped, timestamp)
    print_distribution_summary(results)

    # Remind Anthony to run validators
    print("\n" + "-" * 57)
    print("Phase 1B engineering complete. Next steps:")
    print("  1. Open sos_pool_scores.html in a browser for eyeball review")
    print("  2. Run: python stage1_rubric_validator.py   (should still pass)")
    print("  3. Run: python stage1_holdout_test.py       (should still pass)")
    print("  4. Report back to Cowork: dist summary + top/bottom 10 + LLM cost")
    print("-" * 57 + "\n")


if __name__ == "__main__":
    main()
