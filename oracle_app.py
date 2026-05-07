"""
The Oracle — Streamlit UI

Exposes the core features interactively:
  1. Synergy Graph — search any card, see grouped synergy partners
  2. PPR Scanner — Budget Gems, Overpriced, Bulk Synergy views
  3. Bridge Finder — cards filling two roles at once
  4. Card Database — filterable sweep results

Supports multiple engine archetypes with per-engine synergy graphs.
Includes format, color identity, CMC, and rarity filtering throughout.

Launch:
    streamlit run oracle_app.py
"""

from __future__ import annotations

import contextlib
import io
import os
import re
import sys
from pathlib import Path

# Ensure we run from the project directory so relative paths work
os.chdir(Path(__file__).parent)

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Page config (must be first Streamlit call)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="The Oracle — MTG Synergy Engine",
    page_icon="🔮",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Backend imports (after chdir so module paths resolve)
# ---------------------------------------------------------------------------
from synergy_graph import (
    COMPLEMENTARY_PAIRS,
    ROLE_LABELS,
    _resolve_name,
    bridges,
    graph_path_for,
    grouped_neighbors,
    load_graph,
)
from role_taxonomy import ALL_ENGINES, EngineTemplate, available_set_tags, engines_for_set
from sealed_optimizer_lp import (
    BatchPoolResult,
    ModifierSet,
    SealedResult,
    export_batch_results,
    greedy_baseline_build,
    optimize_all_engines,
    optimize_sealed_pool,
    parse_pool_text,
    pool_from_names,
    run_batch_test,
    simulate_sealed_pool,
)


# ---------------------------------------------------------------------------
# Engine helpers
# ---------------------------------------------------------------------------

def engine_slug(engine: EngineTemplate) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", engine.name).strip("_").lower()


def sweep_csv_path(engine: EngineTemplate) -> Path:
    slug = engine_slug(engine)
    path = Path(f"{slug}_sweep.csv")
    if not path.exists() and engine.name == "TMNT Mutagen":
        legacy = Path("mutagen_sweep.csv")
        if legacy.exists():
            return legacy
    return path


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FORMAT_OPTIONS = {
    "All Formats": None,
    "Standard (Arena)": "legal_standard",
    "Pioneer": "legal_pioneer",
    "Modern": "legal_modern",
    "Commander": "legal_commander",
    "Pauper": "legal_pauper",
}

# MTG color identity — WUBRG order
ALL_COLORS = ["W", "U", "B", "R", "G"]
COLOR_LABELS = {
    "W": "White (W)",
    "U": "Blue (U)",
    "B": "Black (B)",
    "R": "Red (R)",
    "G": "Green (G)",
    "C": "Colorless",
}
COLOR_EMOJI = {
    "W": "⚪", "U": "🔵", "B": "⚫", "R": "🔴", "G": "🟢", "C": "◇",
}

RARITY_OPTIONS = ["common", "uncommon", "rare", "mythic"]
RARITY_LABELS = {
    "common": "Common",
    "uncommon": "Uncommon",
    "rare": "Rare",
    "mythic": "Mythic",
}


# ---------------------------------------------------------------------------
# Caching
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner="Loading synergy graph...")
def get_graph(graph_path: str):
    p = Path(graph_path)
    if p.exists():
        return load_graph(p)
    return None


@st.cache_data(show_spinner="Loading card database...")
def get_sweep_df(csv_path: str):
    df = pd.read_csv(csv_path)
    for col in ["score", "price_usd", "ppr", "cmc"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    # Ensure color_identity column exists
    if "color_identity" not in df.columns:
        df["color_identity"] = "C"
    df["color_identity"] = df["color_identity"].fillna("C")
    # Ensure rarity column exists
    if "rarity" not in df.columns:
        df["rarity"] = "common"
    df["rarity"] = df["rarity"].fillna("common")
    return df


@st.cache_data(show_spinner="Loading card images index...")
def get_image_index() -> dict[str, str]:
    """Build oracle_id -> small image URL mapping from oracle_cards.json."""
    import json as _json
    p = Path("oracle_cards.json")
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        data = _json.load(f)
    idx: dict[str, str] = {}
    for card in data:
        oid = card.get("oracle_id", "")
        if not oid or oid in idx:
            continue
        uris = card.get("image_uris")
        if uris:
            idx[oid] = uris.get("normal", uris.get("small", ""))
        elif card.get("card_faces"):
            # DFCs: use front face image
            front = card["card_faces"][0]
            furis = front.get("image_uris", {})
            if furis:
                idx[oid] = furis.get("normal", furis.get("small", ""))
    return idx


@st.cache_data(show_spinner=False)
def get_name_image_map() -> dict[str, str]:
    """Build card name -> image URL from oracle_cards.json (engine-independent, one-time load)."""
    import json as _json
    p = Path("oracle_cards.json")
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        data = _json.load(f)
    result: dict[str, str] = {}
    for card in data:
        name = card.get("name", "")
        if not name or name in result:
            continue
        uris = card.get("image_uris")
        if uris:
            result[name] = uris.get("normal", uris.get("small", ""))
        elif card.get("card_faces"):
            front = card["card_faces"][0]
            furis = front.get("image_uris", {})
            if furis:
                result[name] = furis.get("normal", furis.get("small", ""))
    return {k: v for k, v in result.items() if v}


@st.cache_data(show_spinner=False)
def get_set_index() -> tuple[dict[str, str], dict[str, str]]:
    """
    Build oracle_id -> set_code mapping and set_code -> set_name mapping
    from oracle_cards.json. Used by Sealed Optimizer to filter pools by set.

    Only includes sets with 100+ cards and draftable set types.
    Returns (oid_to_set, set_names) where set_names is {code: "Name (code)"}.
    """
    import json as _json
    p = Path("oracle_cards.json")
    if not p.exists():
        return {}, {}
    with open(p, encoding="utf-8") as f:
        data = _json.load(f)

    draftable_types = {"expansion", "draft_innovation", "masters", "core", "eternal"}
    oid_to_set: dict[str, str] = {}
    set_meta: dict[str, dict] = {}  # code -> {name, type, count}

    for card in data:
        oid = card.get("oracle_id", "")
        s = card.get("set", "")
        stype = card.get("set_type", "")
        sname = card.get("set_name", "")
        if oid and s:
            # Map oracle_id to its set (first occurrence wins for oracle cards)
            if oid not in oid_to_set:
                oid_to_set[oid] = s
            if s not in set_meta:
                set_meta[s] = {"name": sname, "type": stype, "count": 0}
            set_meta[s]["count"] += 1

    # Filter to draftable sets with enough cards
    set_names: dict[str, str] = {}
    for code, info in sorted(set_meta.items(), key=lambda x: x[1]["name"]):
        if info["type"] in draftable_types and info["count"] >= 80:
            set_names[code] = f"{info['name']} ({code.upper()}, {info['count']} cards)"

    return oid_to_set, set_names


@st.cache_data(ttl=None, show_spinner=False)
def _fetch_set_list() -> list[dict]:
    """Fetch the full Scryfall set list (cached for the session)."""
    import requests as _req
    try:
        resp = _req.get("https://api.scryfall.com/sets", timeout=15)
        return resp.json().get("data", []) if resp.ok else []
    except Exception:
        return []


@st.cache_data(ttl=None, show_spinner=False)
def get_set_oracle_ids(set_code: str) -> set[str] | None:
    """
    Return all oracle_ids that appear in sealed packs for set_code.

    Modern sets ship with bonus sheets (Mystical Archives, Special Guests, etc.)
    under a separate Scryfall set code linked via parent_set_code. Filtering by
    the main set code alone misses all those reprints. This function collects
    oracle_ids from:
      - The main set (e.g. 'sos')
      - Any child sets of type 'masterpiece' (bonus sheets in sealed packs)

    Returns None on network failure so the caller can fall back gracefully.
    Cached for the lifetime of the Streamlit session.
    """
    import requests as _req

    # Find bonus-sheet children: same parent, type=masterpiece
    all_sets = _fetch_set_list()
    bonus_codes = [
        s["code"] for s in all_sets
        if s.get("parent_set_code") == set_code and s.get("set_type") == "masterpiece"
    ]
    codes_to_fetch = [set_code] + bonus_codes

    oids: set[str] = set()
    try:
        for code in codes_to_fetch:
            url = f"https://api.scryfall.com/cards/search?q=e:{code}&unique=oracle"
            while url:
                resp = _req.get(url, timeout=15)
                if not resp.ok:
                    break
                data = resp.json()
                for card in data.get("data", []):
                    oid = card.get("oracle_id")
                    if oid:
                        oids.add(oid)
                url = data.get("next_page") if data.get("has_more") else None
    except Exception:
        return None
    return oids or None


def get_card_image_url(name: str, G=None, image_index: dict = None) -> str | None:
    """Look up a card's image URL by name via the graph and image index."""
    if not image_index or not G:
        return None
    for oid, attrs in G.nodes(data=True):
        if attrs["data"].name == name:
            return image_index.get(oid)
    return None


# ---------------------------------------------------------------------------
# Deck session state — persists within the browser session
# ---------------------------------------------------------------------------

if "deck" not in st.session_state:
    st.session_state["deck"] = {}  # {card_name: qty}


# ---------------------------------------------------------------------------
# Filter helpers
# ---------------------------------------------------------------------------

def apply_format_filter(df: pd.DataFrame, format_col: str | None) -> pd.DataFrame:
    if format_col is None or format_col not in df.columns:
        return df
    return df[df[format_col] == "legal"]


def apply_color_filter(df: pd.DataFrame, selected_colors: list[str]) -> pd.DataFrame:
    """Filter to cards whose color identity is a subset of the selected colors.
    If no colors selected, return all cards (no filter)."""
    if not selected_colors:
        return df
    allowed = set(selected_colors)
    def _fits(ci_str):
        if pd.isna(ci_str) or ci_str == "C":
            return True  # Colorless fits in any deck
        card_colors = set(ci_str.split(","))
        return card_colors.issubset(allowed)
    return df[df["color_identity"].apply(_fits)]


def apply_cmc_filter(df: pd.DataFrame, cmc_range: tuple[float, float]) -> pd.DataFrame:
    if "cmc" not in df.columns:
        return df
    return df[(df["cmc"] >= cmc_range[0]) & (df["cmc"] <= cmc_range[1])]


def apply_rarity_filter(df: pd.DataFrame, rarities: list[str]) -> pd.DataFrame:
    if not rarities or "rarity" not in df.columns:
        return df
    return df[df["rarity"].isin(rarities)]


def color_identity_display(ci_str: str) -> str:
    """Convert 'G,W' to '🟢⚪' for display."""
    if pd.isna(ci_str) or ci_str == "C":
        return "◇"
    return "".join(COLOR_EMOJI.get(c, c) for c in ci_str.split(","))


def resolve_with_suggestions(G, query: str):
    q = query.lower().strip()
    if not q:
        return None, []
    exact = None
    partial = []
    for oid, attrs in G.nodes(data=True):
        name = attrs["data"].name.lower()
        if name == q:
            exact = oid
            break
        if q in name:
            partial.append((oid, attrs["data"].name))
    if exact:
        return exact, []
    if len(partial) == 1:
        return partial[0][0], []
    if len(partial) > 1:
        return None, partial[:20]
    return None, []


def run_grouped_neighbors(G, card_name, engine, per_group=8):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        result = grouped_neighbors(G, card_name, per_group=per_group, engine=engine)
    return result


def run_bridges(G, role_a, role_b, top_k=20):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        result = bridges(G, role_a, role_b, top_k=top_k)
    return result


def _label(role: str) -> str:
    return ROLE_LABELS.get(role, role.replace("_", " ").title())


def _add_color_to_synergy_df(df: pd.DataFrame, G, oid_col_or_names: str = "Name") -> pd.DataFrame:
    """Add a Colors column to a synergy result DataFrame by looking up NodeData."""
    colors = []
    for _, row in df.iterrows():
        name = row[oid_col_or_names]
        ci = ""
        for oid, attrs in G.nodes(data=True):
            if attrs["data"].name == name:
                ci = getattr(attrs["data"], "color_identity", "C")
                break
        colors.append(color_identity_display(ci))
    df.insert(1, "Colors", colors)
    return df


def _filter_synergy_rows_by_color(rows: list[tuple], G, allowed_colors: set[str] | None,
                                   name_idx: int = 0) -> list[tuple]:
    """Filter synergy result rows by color identity. Returns filtered list."""
    if not allowed_colors:
        return rows
    filtered = []
    for row in rows:
        name = row[name_idx]
        for oid, attrs in G.nodes(data=True):
            if attrs["data"].name == name:
                ci = getattr(attrs["data"], "color_identity", "C")
                if ci == "C":
                    filtered.append(row)
                else:
                    card_colors = set(ci.split(","))
                    if card_colors.issubset(allowed_colors):
                        filtered.append(row)
                break
    return filtered


def _filter_synergy_rows_by_format(rows: list[tuple], legal_names: set[str] | None,
                                    name_idx: int = 0) -> list[tuple]:
    """Filter synergy result rows by format legality. Returns filtered list."""
    if not legal_names:
        return rows
    return [row for row in rows if row[name_idx] in legal_names]


def _deck_add_widget(card_names: list[str], key_suffix: str) -> None:
    """Compact expander to save cards from any result set into the deck."""
    if not card_names:
        return
    with st.expander("📥 Add to deck", expanded=False):
        col_sel, col_qty, col_btn = st.columns([4, 1, 1])
        with col_sel:
            chosen = st.multiselect(
                "Cards",
                sorted(set(card_names)),
                key=f"deck_sel_{key_suffix}",
                label_visibility="collapsed",
            )
        with col_qty:
            qty = st.number_input(
                "Qty", min_value=1, max_value=4, value=1,
                key=f"deck_qty_{key_suffix}",
                label_visibility="collapsed",
            )
        with col_btn:
            st.write("")  # vertical alignment
            if st.button("Add", key=f"deck_btn_{key_suffix}"):
                for name in chosen:
                    st.session_state["deck"][name] = (
                        st.session_state["deck"].get(name, 0) + int(qty)
                    )
                if chosen:
                    st.toast(f"Added {len(chosen)} card(s) to deck")


def render_card_hover_table(
    df: pd.DataFrame,
    name_img: dict[str, str],
    name_col: str = "Name",
    height: int | None = None,
) -> None:
    """
    Render a DataFrame as a styled HTML table where hovering a card name
    shows a floating card-art tooltip.  Uses st.components.v1.html so it
    lives in an iframe; the tooltip is clamped inside that viewport.
    """
    import html as _html
    import streamlit.components.v1 as components

    # Height: grow with rows, cap at 640 so long tables scroll inside the iframe
    frame_h = height or max(min(len(df) * 30 + 54, 640), 280)

    cols = list(df.columns)

    # ---- Header ----
    hdr = "".join(f"<th>{_html.escape(str(c))}</th>" for c in cols)

    # ---- Rows ----
    body_parts: list[str] = []
    for _, row in df.iterrows():
        cells = ""
        for c in cols:
            val = row[c]
            if isinstance(val, float) and not pd.isna(val):
                display = f"{val:.2f}"
            elif val is None or (isinstance(val, float) and pd.isna(val)):
                display = "—"
            else:
                display = _html.escape(str(val))

            if c == name_col:
                img_url = name_img.get(str(row[c]), "")
                if img_url:
                    cells += (
                        f'<td class="cn" data-img="{img_url}" '
                        f'title="Hover to preview">{display}</td>'
                    )
                else:
                    cells += f"<td>{display}</td>"
            else:
                cells += f"<td>{display}</td>"
        body_parts.append(f"<tr>{cells}</tr>")
    body = "\n".join(body_parts)

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:ui-sans-serif,system-ui,-apple-system,sans-serif;
        font-size:12.5px;background:transparent;overflow-x:hidden}}
  .wrap{{overflow-y:auto;max-height:{frame_h - 4}px}}
  table{{width:100%;border-collapse:collapse}}
  th{{background:#0e1117;color:#8b95a1;padding:6px 10px;text-align:left;
      position:sticky;top:0;z-index:1;font-size:11px;
      text-transform:uppercase;letter-spacing:.06em;
      border-bottom:1px solid #262730}}
  td{{padding:5px 10px;border-bottom:1px solid #1a1d27;
      color:#fafafa;white-space:nowrap;max-width:260px;
      overflow:hidden;text-overflow:ellipsis}}
  tr:hover td{{background:rgba(100,149,237,.10)}}
  /* Card-name cells — subtle blue + crosshair hint */
  .cn{{color:#6ea8fe;cursor:crosshair}}
  /* Floating tooltip image */
  #tip{{position:fixed;pointer-events:none;display:none;z-index:9999;
        width:204px;border-radius:10px;
        box-shadow:0 8px 32px rgba(0,0,0,.85)}}
</style>
</head>
<body>
<img id="tip" src="" alt="">
<div class="wrap">
<table>
  <thead><tr>{hdr}</tr></thead>
  <tbody>{body}</tbody>
</table>
</div>
<script>
const tip = document.getElementById('tip');
function move(e){{
  const W=window.innerWidth, H=window.innerHeight, tw=204, th=285;
  let x=e.clientX+16, y=e.clientY-120;
  if(x+tw>W) x=e.clientX-tw-8;
  if(y<4) y=4;
  if(y+th>H-4) y=H-th-4;
  tip.style.left=x+'px'; tip.style.top=y+'px';
}}
document.querySelectorAll('.cn[data-img]').forEach(el=>{{
  el.addEventListener('mouseenter',e=>{{
    tip.src=el.dataset.img; tip.style.display='block'; move(e);
  }});
  el.addEventListener('mousemove',move);
  el.addEventListener('mouseleave',()=>tip.style.display='none');
}});
</script>
</body>
</html>"""

    components.html(html, height=frame_h, scrolling=False)


# ---------------------------------------------------------------------------
# Sidebar — Engine, Format, Color, Rarity
# ---------------------------------------------------------------------------

with st.sidebar:
    st.title("🔮 The Oracle")
    st.caption("MTG Synergy & Value Engine")
    st.divider()

    # Set selector — scopes which archetypes are available in the engine dropdown
    _set_tags = available_set_tags()
    selected_set = st.selectbox(
        "**Set**",
        _set_tags,
        index=len(_set_tags) - 1,
        key="set_select",
        help="Select the set your sealed pool is from. Only archetypes designed for this set will be available.",
    )
    set_engines = engines_for_set(selected_set)

    # Engine selector — "Auto-detect" runs LP on top 3 pool fits, picks best
    AUTO_LABEL = "Auto-detect (recommended)"
    engine_names = [AUTO_LABEL] + list(set_engines.keys())
    selected_engine_name = st.selectbox(
        "**Deck Archetype**",
        engine_names,
        index=0,
        key="engine_select",
        help="Auto-detect runs the LP optimizer on every archetype in this set and picks the highest-scoring deck.",
    )
    is_auto = selected_engine_name == AUTO_LABEL
    engine = set_engines.get(selected_engine_name) or list(set_engines.values())[0]

    # Show archetype metadata for set-specific engines
    if not is_auto and engine.set_tag:
        color_pip_map = {"W": "⚪", "U": "🔵", "B": "⚫", "R": "🔴", "G": "🟢"}
        pref_str = " / ".join(
            color_pip_map.get(c, c) for c in (engine.preferred_colors or [])
        )
        meta_parts = [f"Set: **{engine.set_tag}**"]
        if pref_str:
            meta_parts.append(f"Colors: {pref_str}")
        st.caption("  ·  ".join(meta_parts))

    # Format filter
    selected_format = st.selectbox(
        "**Format**",
        list(FORMAT_OPTIONS.keys()),
        index=0,
        key="format_select",
    )
    format_col = FORMAT_OPTIONS[selected_format]

    # Color identity filter
    selected_colors = st.multiselect(
        "**Color Identity** (deck colors)",
        ALL_COLORS + ["C"],
        format_func=lambda c: f"{COLOR_EMOJI.get(c, '')} {COLOR_LABELS.get(c, c)}",
        default=[],
        key="color_filter",
        help="Select your deck's colors. Cards with color identity within these colors will be shown. Leave empty for all colors.",
    )
    # Convert to set for filtering (empty = no filter)
    color_filter_set = set(selected_colors) if selected_colors else None

    # Check resources
    gpath = graph_path_for(engine)
    csv_path = sweep_csv_path(engine)
    has_sweep = csv_path.exists()
    has_graph = gpath.exists()

    # Load resources
    G = get_graph(str(gpath)) if has_graph else None
    sweep_df = get_sweep_df(str(csv_path)) if has_sweep else None
    image_index = get_image_index()
    name_img_map = get_name_image_map()

    st.divider()

    # Engine info
    st.markdown(f"**{engine.name} Engine**")
    st.markdown(f"*{engine.loop_description}*")
    st.divider()

    if G is not None:
        st.markdown(f"Cards in graph: **{G.number_of_nodes():,}**")
        st.markdown(f"Synergy edges: **{G.number_of_edges():,}**")

    if sweep_df is not None:
        filtered_sweep = apply_format_filter(sweep_df, format_col)
        filtered_sweep = apply_color_filter(filtered_sweep, list(color_filter_set) if color_filter_set else [])
        scored = len(filtered_sweep[filtered_sweep["tier"] != "noise"])
        st.markdown(f"Cards in database: **{len(filtered_sweep):,}**")
        st.markdown(f"Cards with synergy: **{scored:,}**")
        active_filters = []
        if format_col:
            active_filters.append(selected_format)
        if color_filter_set:
            active_filters.append("".join(COLOR_EMOJI.get(c, c) for c in sorted(color_filter_set)))
        if active_filters:
            st.caption(f"Filters: {' | '.join(active_filters)}")
    else:
        st.warning(f"No sweep file found: {csv_path}")

    st.divider()
    st.markdown("**Engine Roles**")
    for r in engine.roles:
        st.markdown(f"- {_label(r.name)} (weight {r.weight:.1f})")

    if engine.implicit_events:
        st.markdown("**Implicit Events**")
        for ev in engine.implicit_events:
            st.markdown(f"- {ev.name} (weight {ev.weight:.1f})")

    st.divider()
    st.caption("Data: Scryfall Oracle Cards")
    st.caption(f"Engine: {engine.name}")
    if st.button("🔄 Clear cache & reload", key="clear_cache"):
        st.cache_resource.clear()
        st.cache_data.clear()
        st.rerun()

    # ------------------------------------------------------------------
    # Data Freshness panel
    # ------------------------------------------------------------------
    st.divider()
    st.markdown("**🗄️ Data Freshness**")

    # Load local metadata (no network call — just reads oracle_meta.json)
    try:
        from data_manager import (
            STALE_DAYS,
            check_freshness,
            full_refresh,
            get_local_meta,
            local_data_age_days,
        )
        _local_meta = get_local_meta()
        _age        = local_data_age_days()
    except ImportError:
        _local_meta = {}
        _age        = None

    # Show local data age
    if _age is None:
        st.caption("⚠️ No local metadata — run a refresh first.")
    elif _age == 0:
        st.caption("✅ Data refreshed today")
    elif _age <= STALE_DAYS:
        st.caption(f"✅ Data is {_age}d old")
    else:
        st.warning(f"⚠️ Data is {_age}d old — a new set may have released.")

    if _local_meta.get("scryfall_updated_at"):
        _ts = _local_meta["scryfall_updated_at"][:10]
        st.caption(f"Scryfall snapshot: {_ts}")
    if _local_meta.get("card_count"):
        st.caption(f"Cards: {_local_meta['card_count']:,}")

    # Check for updates button (network call — only on click)
    if "freshness_status" not in st.session_state:
        st.session_state["freshness_status"] = None

    if st.button("🔍 Check for updates", key="btn_check_fresh"):
        with st.spinner("Checking Scryfall..."):
            st.session_state["freshness_status"] = check_freshness()

    _fs = st.session_state.get("freshness_status")
    if _fs:
        if _fs.get("error"):
            st.error(f"Scryfall unreachable: {_fs['error']}")
        elif _fs["update_available"]:
            st.warning(
                f"🆕 Update available  \n"
                f"Scryfall: **{_fs['scryfall_updated_at'][:10]}**  \n"
                f"Local:    {(_fs['local_updated_at'] or 'never')[:10]}  \n"
                f"Size: ~{_fs['size_mb']:.0f} MB"
            )
        else:
            st.success("✅ Local data matches Scryfall")

    # Update Now button — runs full pipeline inside st.status
    st.markdown("")
    if st.button("⬇️ Update Now", key="btn_update_now", type="primary"):
        _log_lines: list[str] = []

        with st.status("Refreshing Oracle data…", expanded=True) as _status_box:
            _msg_area = st.empty()

            def _ui_log(msg: str) -> None:
                _log_lines.append(msg)
                _msg_area.text("\n".join(_log_lines[-18:]))

            _result = full_refresh(log=_ui_log)

            if _result.get("errors"):
                _status_box.update(
                    label=f"Completed with {len(_result['errors'])} error(s)",
                    state="error",
                )
            else:
                _status_box.update(
                    label=(
                        f"✅ Done in {_result.get('total_seconds', '?')}s — "
                        f"{len(_result['swept'])} engines swept, "
                        f"{len(_result['built'])} graphs rebuilt"
                    ),
                    state="complete",
                )

        # Clear all caches so updated data is picked up on rerun
        st.cache_data.clear()
        st.cache_resource.clear()
        st.session_state["freshness_status"] = None
        st.rerun()

    # Deck status
    _deck_count = sum(st.session_state["deck"].values())
    if _deck_count:
        st.divider()
        st.markdown(f"🃏 **Deck: {_deck_count} cards** ({len(st.session_state['deck'])} unique)")
        st.caption("Go to 🃏 Deck Builder tab to view & export.")


# Engine role names for current engine
ROLE_NAMES = [r.name for r in engine.roles]


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tab_synergy, tab_bridges, tab_ppr, tab_database, tab_compare, tab_deck, tab_sealed = st.tabs([
    "🔗 Synergy Finder",
    "🌉 Bridge Cards",
    "💰 PPR Scanner",
    "📋 Card Database",
    "⚖️ Cross-Engine",
    "🃏 Deck Builder",
    "🎯 Sealed Optimizer",
])


# ===========================================================================
# TAB 1: Synergy Finder
# ===========================================================================

with tab_synergy:
    st.header("Synergy Finder")
    st.markdown("Search any card to see its best synergy partners, grouped by relationship type.")

    if G is None:
        st.info(
            f"No synergy graph found for **{engine.name}**. "
            f"Build it with: `python synergy_graph.py build \"{engine.name}\"`"
        )
    else:
        col_search, col_opts = st.columns([3, 1])
        with col_search:
            query = st.text_input(
                "Card name",
                placeholder="e.g. Chatterfang, Doubling Season, Hardened Scales...",
                key="synergy_query",
            )
        with col_opts:
            per_group = st.slider("Results per group", 4, 40, 10, key="per_group")

        if query:
            oid, suggestions = resolve_with_suggestions(G, query)

            if suggestions:
                st.warning(f"Multiple matches for '{query}'. Please select:")
                selected = st.selectbox(
                    "Did you mean...",
                    [name for _, name in suggestions],
                    key="disambig",
                )
                if selected:
                    oid = resolve_with_suggestions(G, selected)[0]

            if oid:
                seed = G.nodes[oid]["data"]
                seed_ci = getattr(seed, "color_identity", "C")
                seed_img = image_index.get(oid)

                # Seed card header with image
                st.divider()
                if seed_img:
                    col_img, col_info = st.columns([1, 3])
                    with col_img:
                        st.image(seed_img, width=200)
                    with col_info:
                        c1, c2, c3, c4, c5 = st.columns(5)
                        c1.metric("Tier", seed.tier)
                        c2.metric("Score", f"{seed.score:.2f}")
                        c3.metric("Price", f"${seed.price_usd:.2f}")
                        ppr_val = seed.price_usd / (seed.score + 0.1) if seed.score > 0 and seed.price_usd > 0 else None
                        c4.metric("PPR", f"{ppr_val:.2f}" if ppr_val else "N/A")
                        c5.metric("Colors", color_identity_display(seed_ci))

                        st.markdown(f"**Type:** {seed.type_line}")
                        st.markdown(f"**Roles:** {', '.join(_label(r) for r in sorted(seed.roles))}")
                        if seed.implicit_events:
                            st.markdown(f"**Loop triggers:** {', '.join(sorted(seed.implicit_events))}")
                        if seed.tribal:
                            st.markdown(f"**Tribal:** {', '.join(seed.tribal)}")
                else:
                    c1, c2, c3, c4, c5 = st.columns(5)
                    c1.metric("Tier", seed.tier)
                    c2.metric("Score", f"{seed.score:.2f}")
                    c3.metric("Price", f"${seed.price_usd:.2f}")
                    ppr_val = seed.price_usd / (seed.score + 0.1) if seed.score > 0 and seed.price_usd > 0 else None
                    c4.metric("PPR", f"{ppr_val:.2f}" if ppr_val else "N/A")
                    c5.metric("Colors", color_identity_display(seed_ci))

                    st.markdown(f"**Type:** {seed.type_line}")
                    st.markdown(f"**Roles:** {', '.join(_label(r) for r in sorted(seed.roles))}")
                    if seed.implicit_events:
                        st.markdown(f"**Loop triggers:** {', '.join(sorted(seed.implicit_events))}")
                    if seed.tribal:
                        st.markdown(f"**Tribal:** {', '.join(seed.tribal)}")

                # Run the grouped query (with extra headroom so color filter has enough to show)
                fetch_count = per_group * 3 if color_filter_set else per_group
                with st.spinner("Computing synergies..."):
                    result = run_grouped_neighbors(G, seed.name, engine=engine, per_group=fetch_count)

                if not result:
                    st.info("No synergy partners found for this card.")
                else:
                    bridge_key = "bridges"
                    complement_keys = [k for k in result if k.startswith("Best ")]
                    loop_key = "loop_triggers"
                    shared_keys = [k for k in result if k.startswith("Also does")]
                    tribal_key = "tribal"

                    # Build format-legal name set for synergy filtering
                    _synergy_legal_names = None
                    if format_col and sweep_df is not None:
                        _synergy_legal_names = set(
                            sweep_df.loc[sweep_df[format_col] == "legal", "name"]
                        )

                    def _show_synergy_group(label, rows, columns, expanded=True, show_conf=True):
                        """Display a synergy group with format + color filter + color column."""
                        if not rows:
                            return
                        # Apply format filter
                        if _synergy_legal_names is not None:
                            rows = _filter_synergy_rows_by_format(rows, _synergy_legal_names)
                        # Apply color filter
                        if color_filter_set:
                            rows = _filter_synergy_rows_by_color(rows, G, color_filter_set)
                        rows = rows[:per_group]
                        if not rows:
                            return
                        with st.expander(label, expanded=expanded):
                            df = pd.DataFrame(rows, columns=columns)
                            df = _add_color_to_synergy_df(df, G, "Name")
                            for c in ["Score", "Weight"]:
                                if c in df.columns:
                                    df[c] = df[c].astype(float).round(2)
                            render_card_hover_table(df, name_img_map)

                    if bridge_key in result and result[bridge_key]:
                        _show_synergy_group(
                            "🌉 Bridge Cards — fill your role AND a complementary role",
                            result[bridge_key],
                            ["Name", "Tier", "Score", "Price", "PPR", "Weight", "Fills"],
                        )

                    for key in sorted(complement_keys):
                        if result[key]:
                            _show_synergy_group(
                                f"🔗 {key}", result[key],
                                ["Name", "Tier", "Score", "Price", "PPR", "Weight", "Conf"],
                            )

                    if loop_key in result and result[loop_key]:
                        _show_synergy_group(
                            "⚡ Loop Triggers — fire when your engine cycles",
                            result[loop_key],
                            ["Name", "Tier", "Score", "Price", "PPR", "Weight", "Conf"],
                        )

                    for key in sorted(shared_keys):
                        if result[key]:
                            _show_synergy_group(
                                f"📋 {key} (redundancy)", result[key],
                                ["Name", "Tier", "Score", "Price", "PPR", "Weight", "Conf"],
                                expanded=False,
                            )

                    if tribal_key in result and result[tribal_key]:
                        _show_synergy_group(
                            "🐢 Tribal — shared creature type",
                            result[tribal_key],
                            ["Name", "Tier", "Score", "Price", "PPR", "Weight", "Conf"],
                            expanded=False,
                        )

                    # Collect all partner names across every group for deck add
                    _all_partner_names = []
                    _seen = set()
                    for _group_rows in result.values():
                        for _row in _group_rows:
                            if _row[0] not in _seen:
                                _all_partner_names.append(_row[0])
                                _seen.add(_row[0])
                    _deck_add_widget(_all_partner_names, f"synergy_{query[:12].replace(' ', '_')}")

            elif not suggestions:
                # Check if the card exists in sweep_df but has no synergy (tier=noise)
                if sweep_df is not None:
                    q_lower = query.lower().strip()
                    sweep_match = sweep_df[sweep_df["name"].str.lower() == q_lower]
                    if sweep_match.empty:
                        sweep_match = sweep_df[sweep_df["name"].str.lower().str.contains(q_lower, na=False)]
                    if not sweep_match.empty:
                        row = sweep_match.iloc[0]
                        card_name = row["name"]
                        card_tier = row.get("tier", "noise")
                        card_score = row.get("score", 0)
                        card_oid = row.get("oracle_id", "")

                        # Show card image if available
                        if card_oid and card_oid in image_index:
                            st.image(image_index[card_oid], width=200)

                        if card_tier == "noise" or card_score == 0:
                            st.warning(
                                f"**{card_name}** was found but has **no synergy** with the "
                                f"**{engine.name}** engine (tier: noise, score: 0). "
                                f"This card doesn't match any roles in this archetype."
                            )
                            # Cross-engine check: which engines DO have synergy?
                            other_hits = []
                            for eng_name, eng in ALL_ENGINES.items():
                                if eng_name == selected_engine_name:
                                    continue
                                other_csv = sweep_csv_path(eng)
                                if other_csv.exists():
                                    other_df = get_sweep_df(str(other_csv))
                                    match = other_df[other_df["name"] == card_name]
                                    if not match.empty:
                                        t = match.iloc[0].get("tier", "noise")
                                        s = match.iloc[0].get("score", 0)
                                        if t != "noise" and s > 0:
                                            other_hits.append((eng_name, t, s))
                            if other_hits:
                                other_hits.sort(key=lambda x: -x[2])
                                lines = [f"- **{n}**: tier {t}, score {s:.1f}" for n, t, s in other_hits]
                                st.info("**This card has synergy with other engines:**\n" + "\n".join(lines))
                            else:
                                st.caption("This card has no synergy with any engine.")
                        else:
                            st.warning(
                                f"**{card_name}** is in the database (tier: {card_tier}, "
                                f"score: {card_score:.1f}) but not in the synergy graph. "
                                f"Try rebuilding the graph."
                            )
                    else:
                        st.error(f"No card found matching '{query}'. Check the spelling or try a partial name.")
                else:
                    st.error(f"No card found matching '{query}'. Try a different name.")


# ===========================================================================
# TAB 2: Bridge Cards
# ===========================================================================

with tab_bridges:
    st.header("Bridge Card Finder")
    st.markdown("Find cards that fill **two roles at once** — the glue pieces that make the engine work.")

    if G is None:
        st.info(
            f"Bridge Card Finder requires a synergy graph for **{engine.name}**. "
            f"Build it with: `python synergy_graph.py build \"{engine.name}\"`"
        )
    else:
        col_a, col_b = st.columns([2, 2])
        with col_a:
            role_a = st.selectbox(
                "Role A", ROLE_NAMES, format_func=_label, key="bridge_role_a",
            )
        with col_b:
            role_b = st.selectbox(
                "Role B", [r for r in ROLE_NAMES if r != role_a],
                format_func=_label, key="bridge_role_b",
            )

        # Bridge filters
        col_bk, col_bc, col_br = st.columns([1, 2, 2])
        with col_bk:
            top_k = st.slider("Show top", 5, 50, 20, key="bridge_topk")
        with col_bc:
            bridge_cmc = st.slider("CMC range", 0.0, 16.0, (0.0, 16.0), 1.0, key="bridge_cmc")
        with col_br:
            bridge_rarity = st.multiselect(
                "Rarity", RARITY_OPTIONS,
                format_func=lambda r: RARITY_LABELS.get(r, r),
                default=RARITY_OPTIONS,
                key="bridge_rarity",
            )

        if st.button("Find Bridges", key="btn_bridges"):
            # Fetch more than top_k so we can filter
            with st.spinner("Searching..."):
                results = run_bridges(G, role_a, role_b, top_k=top_k * 3)

            if not results:
                st.info(f"No cards found filling both {_label(role_a)} and {_label(role_b)}.")
            else:
                # Build DataFrame with color identity
                df = pd.DataFrame(
                    results,
                    columns=["Name", "Score", "Tier", "Price", "PPR",
                             f"Conf: {_label(role_a)}", f"Conf: {_label(role_b)}"],
                )
                # Look up color_identity, cmc, rarity, oracle_id from graph nodes
                ci_list, cmc_list, rarity_list, oid_list = [], [], [], []
                for _, row in df.iterrows():
                    name = row["Name"]
                    ci, cmc_val, rar, node_oid = "C", 0.0, "common", ""
                    for oid, attrs in G.nodes(data=True):
                        if attrs["data"].name == name:
                            ci = getattr(attrs["data"], "color_identity", "C")
                            cmc_val = attrs["data"].cmc
                            rar = attrs["data"].rarity
                            node_oid = oid
                            break
                    ci_list.append(ci)
                    cmc_list.append(cmc_val)
                    rarity_list.append(rar)
                    oid_list.append(node_oid)
                df["_ci"] = ci_list
                df["_cmc"] = cmc_list
                df["_rarity"] = rarity_list
                df["_oid"] = oid_list

                # Apply format filter via sweep_df cross-reference
                if format_col and sweep_df is not None:
                    legal_names = set(
                        sweep_df.loc[sweep_df[format_col] == "legal", "name"]
                    )
                    df = df[df["Name"].isin(legal_names)]

                # Apply color filter
                if color_filter_set:
                    def _fits_ci(ci):
                        if ci == "C":
                            return True
                        return set(ci.split(",")).issubset(color_filter_set)
                    df = df[df["_ci"].apply(_fits_ci)]

                df = df[(df["_cmc"] >= bridge_cmc[0]) & (df["_cmc"] <= bridge_cmc[1])]
                if bridge_rarity:
                    df = df[df["_rarity"].isin(bridge_rarity)]

                df = df.head(top_k)

                if df.empty:
                    st.info("No bridges match your filters.")
                else:
                    # Add display columns
                    df.insert(1, "Colors", df["_ci"].apply(color_identity_display))
                    df["CMC"] = df["_cmc"]
                    df["Rarity"] = df["_rarity"].apply(lambda r: RARITY_LABELS.get(r, r))

                    display_cols = ["Name", "Colors", "Score", "Tier", "Price", "PPR",
                                    "CMC", "Rarity",
                                    f"Conf: {_label(role_a)}", f"Conf: {_label(role_b)}"]

                    df["Score"] = df["Score"].astype(float).round(2)
                    df["Price"] = df["Price"].astype(float).round(2)
                    df["PPR"] = df["PPR"].astype(float).round(2)
                    st.success(f"{len(df)} bridge cards found")
                    render_card_hover_table(df[display_cols], name_img_map)
                    _deck_add_widget(df["Name"].tolist(), f"bridges_{role_a}_{role_b}")


# ===========================================================================
# TAB 3: PPR Scanner
# ===========================================================================

with tab_ppr:
    st.header("Price-to-Power Ratio Scanner")
    fmt_label = f" ({selected_format})" if format_col else ""
    st.markdown(f"**PPR = Price / (Score + 0.1)** — Lower is better. Engine: **{engine.name}**{fmt_label}")

    if sweep_df is None:
        st.warning(f"No sweep data available for {engine.name}. Run the sweep first.")
    else:
        # PPR-level filters (color, CMC, rarity)
        col_pc, col_pm, col_pr = st.columns([2, 2, 2])
        with col_pc:
            ppr_cmc = st.slider("CMC range", 0.0, 16.0, (0.0, 16.0), 1.0, key="ppr_cmc")
        with col_pm:
            ppr_rarity = st.multiselect(
                "Rarity", RARITY_OPTIONS,
                format_func=lambda r: RARITY_LABELS.get(r, r),
                default=RARITY_OPTIONS,
                key="ppr_rarity",
            )
        with col_pr:
            pass  # reserved for future filters

        ppr_tab_gems, ppr_tab_over, ppr_tab_bulk = st.tabs([
            "💎 Budget Gems",
            "📉 Overpriced",
            "📦 Bulk Synergy",
        ])

        # Prepare filtered dataset
        ppr_df = sweep_df.dropna(subset=["ppr", "score", "price_usd"]).copy()
        ppr_df = ppr_df[ppr_df["price_usd"] > 0]
        ppr_df = ppr_df[ppr_df["score"] > 0]
        ppr_df = apply_format_filter(ppr_df, format_col)
        ppr_df = apply_color_filter(ppr_df, list(color_filter_set) if color_filter_set else [])
        ppr_df = apply_cmc_filter(ppr_df, ppr_cmc)
        ppr_df = apply_rarity_filter(ppr_df, ppr_rarity)

        # Add display color column
        if "color_identity" in ppr_df.columns:
            ppr_df["colors_display"] = ppr_df["color_identity"].apply(color_identity_display)

        base_display = ["name", "colors_display", "tier", "score", "price_usd", "ppr",
                        "cmc", "rarity", "roles_hit", "type_line"]
        display_cols = [c for c in base_display if c in ppr_df.columns]
        col_rename = {
            "name": "Name", "colors_display": "Colors", "tier": "Tier", "score": "Score",
            "price_usd": "Price", "ppr": "PPR", "cmc": "CMC", "rarity": "Rarity",
            "roles_hit": "Roles", "type_line": "Type",
        }

        with ppr_tab_gems:
            st.subheader("Budget Gems — S/A tier, best value")
            st.markdown("High synergy, low price. Cards worth buying that you might not know about.")

            price_range = st.slider("Price range ($)", 0.25, 20.0, (0.25, 5.0), 0.25, key="gems_price")
            n_gems = st.slider("Show top", 10, 100, 25, key="gems_n")

            gems = ppr_df[
                (ppr_df["tier"].isin(["S", "A"]))
                & (ppr_df["price_usd"] >= price_range[0])
                & (ppr_df["price_usd"] <= price_range[1])
            ].sort_values("ppr").head(n_gems)

            render_card_hover_table(gems[display_cols].rename(columns=col_rename), name_img_map)
            st.caption(f"{len(gems)} cards shown")
            _deck_add_widget(gems["name"].tolist(), "ppr_gems")

        with ppr_tab_over:
            st.subheader(f"Overpriced for {engine.name} — S/A tier, high PPR")
            st.markdown("You want this effect, but the price isn't justified by the synergy score.")

            ppr_floor = st.slider("Min PPR", 2.0, 50.0, 5.0, 1.0, key="over_ppr")
            n_over = st.slider("Show top", 10, 100, 25, key="over_n")

            over = ppr_df[
                (ppr_df["tier"].isin(["S", "A"]))
                & (ppr_df["ppr"] > ppr_floor)
            ].sort_values("ppr", ascending=False).head(n_over)

            render_card_hover_table(over[display_cols].rename(columns=col_rename), name_img_map)
            st.caption(f"{len(over)} cards shown")
            _deck_add_widget(over["name"].tolist(), "ppr_over")

        with ppr_tab_bulk:
            st.subheader("Bulk Synergy — B/C tier, under $0.25")
            st.markdown("Functional pieces you probably already own. Check your bulk box.")

            n_bulk = st.slider("Show top", 10, 100, 25, key="bulk_n")

            bulk = ppr_df[
                (ppr_df["tier"].isin(["B", "C"]))
                & (ppr_df["price_usd"] < 0.25)
            ].sort_values("ppr").head(n_bulk)

            render_card_hover_table(bulk[display_cols].rename(columns=col_rename), name_img_map)
            st.caption(f"{len(bulk)} cards shown")
            _deck_add_widget(bulk["name"].tolist(), "ppr_bulk")


# ===========================================================================
# TAB 4: Card Database
# ===========================================================================

with tab_database:
    st.header("Card Database")
    total_str = f"{len(sweep_df):,}" if sweep_df is not None else "0"
    st.markdown(f"Search and filter the **{engine.name}** engine sweep ({total_str} cards).")

    if sweep_df is None:
        st.warning(f"No sweep data available for {engine.name}. Run the sweep first.")
    else:
        # Start with format + color filtered data
        db_base = apply_format_filter(sweep_df, format_col)
        db_base = apply_color_filter(db_base, list(color_filter_set) if color_filter_set else [])

        active_filters = []
        if format_col:
            active_filters.append(selected_format)
        if color_filter_set:
            active_filters.append("colors: " + "".join(COLOR_EMOJI.get(c, c) for c in sorted(color_filter_set)))
        if active_filters:
            st.caption(f"Global filters: {' | '.join(active_filters)} ({len(db_base):,} cards)")

        # Row 1: Name + Tier
        col_f1, col_f2 = st.columns([3, 1])
        with col_f1:
            name_filter = st.text_input(
                "Search by name",
                key="db_name",
                help="Name search includes all tiers (including noise).",
            )
        with col_f2:
            tier_filter = st.multiselect(
                "Tier", ["S", "A", "B", "C", "noise"],
                default=["S", "A", "B", "C"],
                key="db_tier",
            )

        # Row 2: Price, CMC, Rarity, Role
        col_f3, col_f4, col_f5, col_f6 = st.columns([2, 2, 2, 2])
        with col_f3:
            price_max_val = float(db_base["price_usd"].max()) if not db_base["price_usd"].isna().all() else 100.0
            price_cap = min(price_max_val, 200.0)
            price_filter = st.slider("Max price ($)", 0.0, price_cap, price_cap, key="db_price")
        with col_f4:
            db_cmc = st.slider("CMC range", 0.0, 16.0, (0.0, 16.0), 1.0, key="db_cmc")
        with col_f5:
            db_rarity = st.multiselect(
                "Rarity", RARITY_OPTIONS,
                format_func=lambda r: RARITY_LABELS.get(r, r),
                default=RARITY_OPTIONS,
                key="db_rarity",
            )
        with col_f6:
            role_filter = st.multiselect(
                "Must include role", ROLE_NAMES, format_func=_label, key="db_roles",
            )

        # Apply filters
        filtered = db_base.copy()
        if name_filter:
            # When searching by name, include ALL tiers so noise cards are findable
            filtered = filtered[filtered["name"].str.contains(name_filter, case=False, na=False)]
        if tier_filter and not name_filter:
            # Only apply tier filter when NOT searching by name
            filtered = filtered[filtered["tier"].isin(tier_filter)]
        filtered = filtered[filtered["price_usd"].fillna(0) <= price_filter]
        filtered = apply_cmc_filter(filtered, db_cmc)
        filtered = apply_rarity_filter(filtered, db_rarity)
        if role_filter:
            for role in role_filter:
                filtered = filtered[filtered["roles_hit"].str.contains(role, case=False, na=False)]

        # Sort options
        sort_col = st.selectbox(
            "Sort by",
            ["score", "ppr", "price_usd", "cmc", "name", "tier"],
            index=0,
            key="db_sort",
        )
        sort_asc = sort_col in ("ppr", "price_usd", "cmc", "name")
        filtered = filtered.sort_values(sort_col, ascending=sort_asc, na_position="last")

        # Add display color column
        if "color_identity" in filtered.columns:
            filtered = filtered.copy()
            filtered["colors_display"] = filtered["color_identity"].apply(color_identity_display)

        db_cols_all = ["name", "colors_display", "tier", "score", "price_usd", "ppr",
                       "cmc", "rarity", "roles_hit", "n_roles", "n_implicit", "type_line"]
        db_cols = [c for c in db_cols_all if c in filtered.columns]

        render_card_hover_table(
            filtered[db_cols].head(200).rename(columns={
                "name": "Name", "colors_display": "Colors", "tier": "Tier",
                "score": "Score", "price_usd": "Price", "ppr": "PPR",
                "cmc": "CMC", "rarity": "Rarity", "roles_hit": "Roles",
                "n_roles": "# Roles", "n_implicit": "# Implicit", "type_line": "Type",
            }),
            name_img_map,
        )
        st.caption(f"Showing {min(200, len(filtered))} of {len(filtered):,} matching cards")
        _deck_add_widget(filtered["name"].head(200).tolist(), "database")


# ===========================================================================
# TAB 5: Cross-Engine Comparison
# ===========================================================================

with tab_compare:
    st.header("Cross-Engine Comparison")
    st.markdown(
        "Enter a card name to see how it scores across **all 9 archetypes** at once. "
        "Identifies multi-archetype staples and confirms where a card truly belongs."
    )

    compare_query = st.text_input(
        "Card name",
        placeholder="e.g. Chatterfang, Hardened Scales, Doubling Season...",
        key="compare_query",
    )

    if compare_query:
        q = compare_query.lower().strip()
        rows = []
        card_image_url: str | None = None
        exact_name: str | None = None

        # Search every engine's sweep CSV
        for eng_name, eng in ALL_ENGINES.items():
            csv = sweep_csv_path(eng)
            if not csv.exists():
                rows.append({
                    "Engine": eng_name,
                    "Tier": "—",
                    "Score": None,
                    "PPR": None,
                    "Price ($)": None,
                    "Roles": "no data",
                })
                continue

            eng_df = get_sweep_df(str(csv))

            # Exact match first, then partial
            match = eng_df[eng_df["name"].str.lower() == q]
            if match.empty:
                match = eng_df[eng_df["name"].str.lower().str.contains(q, na=False)]

            if match.empty:
                rows.append({
                    "Engine": eng_name,
                    "Tier": "—",
                    "Score": None,
                    "PPR": None,
                    "Price ($)": None,
                    "Roles": "not found",
                })
            else:
                row = match.iloc[0]
                # Grab name + image on first hit
                if exact_name is None:
                    exact_name = row["name"]
                    oid = row.get("oracle_id", "")
                    if oid and image_index:
                        card_image_url = image_index.get(str(oid))

                score_val = float(row.get("score", 0) or 0)
                ppr_val = float(row.get("ppr", 0) or 0)
                price_val = float(row.get("price_usd", 0) or 0)
                tier_val = row.get("tier", "noise")
                roles_val = row.get("roles_hit", "") or ""

                rows.append({
                    "Engine": eng_name,
                    "Tier": tier_val,
                    "Score": round(score_val, 2),
                    "PPR": round(ppr_val, 2) if ppr_val > 0 else None,
                    "Price ($)": round(price_val, 2) if price_val > 0 else None,
                    "Roles": roles_val,
                })

        if rows:
            if exact_name is None:
                st.error(f"No card found matching '{compare_query}'. Check the spelling or try a partial name.")
            else:
                # Card header
                col_img, col_meta = st.columns([1, 3])
                with col_img:
                    if card_image_url:
                        st.image(card_image_url, width=200)
                with col_meta:
                    st.subheader(exact_name)
                    scored = [r for r in rows if r["Score"] and r["Score"] > 0 and r["Tier"] not in ("—", "noise")]
                    noise_only = [r for r in rows if r["Score"] and r["Score"] > 0 and r["Tier"] == "noise"]
                    if scored:
                        best = max(scored, key=lambda x: x["Score"])
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Best archetype", best["Engine"])
                        c2.metric("Best tier / score", f"{best['Tier']} / {best['Score']}")
                        c3.metric("Archetypes with synergy", f"{len(scored)} of {len(rows)}")
                    else:
                        st.info("This card scores **noise** or was not found in any engine.")

                st.divider()

                # Comparison table — sort by Score descending, put "not found" rows at bottom
                compare_df = pd.DataFrame(rows)
                compare_df["_sort"] = compare_df["Score"].fillna(-1)
                compare_df = compare_df.sort_values("_sort", ascending=False).drop(columns=["_sort"])

                st.dataframe(compare_df, use_container_width=True, hide_index=True)

                # Quick insight: flag if it's a genuine multi-archetype staple
                if len(scored) >= 3:
                    st.success(
                        f"**Multi-archetype staple** — {exact_name} has meaningful synergy across "
                        f"{len(scored)} engines. Strong candidate for any deck running these strategies."
                    )
                elif len(scored) == 2:
                    names = " and ".join(r["Engine"] for r in scored[:2])
                    st.info(f"**Dual-role piece** — fits {names}. Good flexible include.")
                elif len(scored) == 1:
                    st.caption(f"Focused piece — best home is {scored[0]['Engine']}.")

                if noise_only:
                    eng_names = ", ".join(r["Engine"] for r in noise_only)
                    st.caption(f"Scores above zero but below threshold (noise) in: {eng_names}")

                if exact_name:
                    _deck_add_widget([exact_name], f"compare_{exact_name[:12].replace(' ', '_')}")


# ===========================================================================
# TAB 6: Deck Builder
# ===========================================================================

with tab_deck:
    st.header("Deck Builder")
    st.markdown("Build your deck from synergy research, then export to Arena.")

    deck = st.session_state["deck"]

    # --- Quick Add ---
    with st.container():
        col_qa, col_qq, col_qb = st.columns([4, 1, 1])
        with col_qa:
            qa_name = st.text_input(
                "Quick add", placeholder="Type any card name...",
                key="qa_name", label_visibility="visible",
            )
        with col_qq:
            qa_qty = st.number_input("Qty", 1, 4, 1, key="qa_qty", label_visibility="visible")
        with col_qb:
            st.write("")
            st.write("")
            if st.button("Add", key="qa_add"):
                if qa_name.strip():
                    name_key = qa_name.strip()
                    # Resolve canonical name from sweep_df if possible
                    if sweep_df is not None:
                        m = sweep_df[sweep_df["name"].str.lower() == name_key.lower()]
                        if not m.empty:
                            name_key = m.iloc[0]["name"]
                    deck[name_key] = deck.get(name_key, 0) + qa_qty
                    st.toast(f"Added {qa_qty}x {name_key}")

    st.divider()

    if not deck:
        st.info(
            "Your deck is empty. Use the **📥 Add to deck** panels in any tab, "
            "or type a card name above."
        )
    else:
        # Pre-build lookup for card metadata from current sweep
        _name_meta: dict = {}
        if sweep_df is not None:
            _name_meta = sweep_df.set_index("name").to_dict("index")

        # --- Stats row ---
        total_qty = sum(deck.values())
        unique_ct = len(deck)
        total_price = sum(
            float(_name_meta.get(n, {}).get("price_usd", 0) or 0) * q
            for n, q in deck.items()
        )

        c1, c2, c3 = st.columns(3)
        c1.metric("Total cards", total_qty)
        c2.metric("Unique cards", unique_ct)
        c3.metric("Est. price", f"${total_price:.2f}" if total_price > 0 else "N/A")

        st.divider()

        # --- Deck list editor ---
        st.subheader("Deck list")
        st.caption("Edit Qty to change quantities. Set Qty to 0 then click **Apply changes** to remove a card.")

        deck_rows = []
        for name, qty in sorted(deck.items()):
            d = _name_meta.get(name, {})
            deck_rows.append({
                "Name": name,
                "Qty": qty,
                "Type": str(d.get("type_line", "") or "").split("—")[0].strip(),
                "CMC": float(d.get("cmc", 0) or 0) if d else 0.0,
                "Price ($)": round(float(d.get("price_usd", 0) or 0), 2) if d.get("price_usd") else None,
                "Tier": d.get("tier", ""),
            })

        deck_df = pd.DataFrame(deck_rows)

        edited_df = st.data_editor(
            deck_df,
            column_config={
                "Name": st.column_config.TextColumn("Card", disabled=True),
                "Qty": st.column_config.NumberColumn("Qty", min_value=0, max_value=20, step=1),
                "Type": st.column_config.TextColumn("Type", disabled=True),
                "CMC": st.column_config.NumberColumn("CMC", disabled=True, format="%.0f"),
                "Price ($)": st.column_config.NumberColumn("Price", disabled=True, format="$%.2f"),
                "Tier": st.column_config.TextColumn("Tier", disabled=True),
            },
            hide_index=True,
            use_container_width=True,
            key="deck_editor",
        )

        col_apply, col_clear = st.columns([1, 1])
        with col_apply:
            if st.button("✅ Apply changes", key="deck_apply"):
                new_deck = {}
                for _, row in edited_df.iterrows():
                    if int(row["Qty"]) > 0:
                        new_deck[row["Name"]] = int(row["Qty"])
                st.session_state["deck"] = new_deck
                st.rerun()
        with col_clear:
            if st.button("🗑️ Clear deck", key="deck_clear"):
                st.session_state["deck"] = {}
                st.rerun()

        st.divider()

        # --- Mana curve ---
        if any(r["CMC"] is not None for r in deck_rows):
            st.subheader("Mana curve")
            curve: dict[str, int] = {}
            for r in deck_rows:
                cmc_val = int(r["CMC"]) if r["CMC"] is not None else 0
                bucket = str(cmc_val) if cmc_val <= 7 else "8+"
                curve[bucket] = curve.get(bucket, 0) + r["Qty"]
            curve_df = pd.DataFrame(
                sorted(curve.items(), key=lambda x: int(x[0]) if x[0] != "8+" else 9),
                columns=["CMC", "Cards"],
            ).set_index("CMC")
            st.bar_chart(curve_df, use_container_width=True, height=220)

        st.divider()

        # --- Arena Export ---
        st.subheader("Arena Export")
        st.markdown("Paste directly into the Arena deck editor (Decks → Import).")

        # Sort creatures first, then non-creatures, alphabetically within each group
        _creatures, _others = {}, {}
        for name, qty in deck.items():
            tl = str(_name_meta.get(name, {}).get("type_line", "") or "")
            if "Creature" in tl:
                _creatures[name] = qty
            else:
                _others[name] = qty

        arena_lines = [f"{q} {n}" for n, q in sorted(_creatures.items())]
        if _creatures and _others:
            arena_lines.append("")
        arena_lines += [f"{q} {n}" for n, q in sorted(_others.items())]
        arena_text = "\n".join(arena_lines)

        st.text_area("", arena_text, height=min(400, max(150, total_qty * 14)), key="arena_export")
        st.download_button(
            "⬇️ Download oracle_deck.txt",
            data=arena_text,
            file_name="oracle_deck.txt",
            mime="text/plain",
            key="deck_download",
        )


# ===========================================================================
# TAB 7 — Sealed Optimizer
# ===========================================================================

def _render_sealed_result(
    result: SealedResult,
    baseline: SealedResult | None,
    key_prefix: str,
    name_img: dict[str, str] | None = None,
    compact: bool = False,
):
    """
    Shared renderer for a single optimized deck.

    Args:
        compact: If True, skip hover table and use st.dataframe (for batch
                 side-by-side where iframe hover doesn't fit well).
        name_img: Card name -> image URL mapping for hover tooltips.
    """
    # Score comparison — no price columns (sealed = you play what you open)
    if baseline is not None:
        sc1, sc2, sc3 = st.columns(3)
        sc1.metric(
            "Optimized Score",
            f"{result.total_synergy:.1f}",
            help="Sum of synergy scores for all non-land cards in the optimized deck.",
        )
        sc2.metric(
            "Baseline Score",
            f"{baseline.total_synergy:.1f}",
            help="Greedy human baseline: best cards by score in the dominant two colors.",
        )
        edge = result.total_synergy - baseline.total_synergy
        sc3.metric(
            "LP Edge",
            f"+{edge:.1f}" if edge >= 0 else f"{edge:.1f}",
            delta=f"{edge / max(baseline.total_synergy, 0.1) * 100:+.0f}%",
            help="How much the LP optimizer outperformed greedy selection. Positive = better deck found.",
        )
    else:
        st.metric("Synergy Score", f"{result.total_synergy:.1f}")

    # Deck Summary table
    _deck = result.deck_df.copy()
    _tl = _deck["type_line"].fillna("") if "type_line" in _deck.columns else pd.Series([""] * len(_deck))
    _qty = _deck["qty"].fillna(1).astype(int) if "qty" in _deck.columns else pd.Series([1] * len(_deck))

    def _count_type(keyword: str) -> int:
        return int(_qty[_tl.str.contains(keyword, case=False, na=False)].sum())

    _creatures   = _count_type("Creature")
    _instants    = _count_type("Instant")
    _sorceries   = _count_type("Sorcery")
    _enchantments = _count_type("Enchantment")
    _artifacts   = _count_type("Artifact")
    _other       = int(_qty.sum()) - _creatures - _instants - _sorceries - _enchantments - _artifacts

    # Creature types (subtypes)
    _ctypes: dict[str, int] = {}
    for _, _r in _deck[_tl.str.contains("Creature", case=False, na=False)].iterrows():
        _tl_str = str(_r.get("type_line", "") or "")
        _q = int(_r.get("qty", 1))
        if " — " in _tl_str:
            for _sub in _tl_str.split(" — ", 1)[1].split():
                _ctypes[_sub] = _ctypes.get(_sub, 0) + _q

    # Colors
    _color_symbol = {"W": "⚪", "U": "🔵", "B": "⚫", "R": "🔴", "G": "🟢"}
    _colors_present: set[str] = set()
    _mc_col = _deck["mana_cost"].fillna("") if "mana_cost" in _deck.columns else pd.Series([""] * len(_deck))
    for _mc in _mc_col:
        for _sym in re.findall(r"\{([^}]+)\}", str(_mc)):
            for _part in _sym.split("/"):
                if _part.strip() in _color_symbol:
                    _colors_present.add(_part.strip())
    _color_str = "  ".join(
        _color_symbol[c] for c in "WUBRG" if c in _colors_present
    ) or "Colorless"

    _ctype_str = "  ·  ".join(
        f"{v}x {k}" for k, v in sorted(_ctypes.items(), key=lambda x: -x[1])[:6]
    ) or "—"

    with st.expander("Deck Summary", expanded=True):
        _s1, _s2, _s3, _s4, _s5, _s6 = st.columns(6)
        _s1.metric("Creatures",    _creatures)
        _s2.metric("Instants",     _instants)
        _s3.metric("Sorceries",    _sorceries)
        _s4.metric("Enchantments", _enchantments)
        _s5.metric("Artifacts",    _artifacts)
        _s6.metric("Other",        _other if _other > 0 else 0)
        st.caption(f"**Colors:** {_color_str}")
        st.caption(f"**Creature types:** {_ctype_str}")

    # Optimal Lines
    st.markdown("**Optimal Lines**")
    for line in result.optimal_lines:
        st.markdown(f"- {line}")

    # Decklist — no price, no proxy column
    display_cols = ["name", "qty", "tier", "score", "cmc", "type_line"]
    if "splash" in result.deck_df.columns and result.deck_df["splash"].any():
        display_cols.append("splash")
    if "synergy_contribution" in result.deck_df.columns:
        display_cols.append("synergy_contribution")
    if "roles_hit" in result.deck_df.columns:
        display_cols.append("roles_hit")
    available_cols = [c for c in display_cols if c in result.deck_df.columns]

    disp_df = result.deck_df[available_cols].copy()
    if "splash" in disp_df.columns:
        # Use the per-card splash_note when available so each row tells the
        # reader exactly which color it needs, not just that it's a splash.
        _notes = (result.deck_df.get("splash_note", pd.Series([""] * len(disp_df)))
                  .reindex(disp_df.index).fillna(""))
        disp_df["splash"] = [
            (f"💧 {n}" if isinstance(n, str) and n else "💧 Splash") if bool(v) else ""
            for v, n in zip(disp_df["splash"], _notes)
        ]
    if "cmc" in disp_df.columns:
        disp_df = disp_df.sort_values("cmc")
    col_renames = {
        "name": "Card", "qty": "Qty", "tier": "Tier", "score": "Score",
        "cmc": "CMC", "type_line": "Type", "splash": "Splash",
        "synergy_contribution": "Synergy", "roles_hit": "Roles",
    }
    disp_df = disp_df.rename(columns={k: v for k, v in col_renames.items() if k in disp_df.columns})

    if compact or not name_img:
        st.dataframe(disp_df, use_container_width=True, hide_index=True)
    else:
        render_card_hover_table(disp_df, name_img, name_col="Card")

    # Lands
    from collections import Counter as _Counter
    land_counts = _Counter(result.lands)
    st.markdown("**Lands:**  " + "  |  ".join(f"{v}x {k}" for k, v in sorted(land_counts.items())))

    # Splash summary — call out which colors were splashed and the fixing supporting them
    splash_colors = getattr(result, "splash_colors", None) or []
    fixing_sources = getattr(result, "fixing_sources", None) or {}
    if splash_colors:
        _color_label = {"W": "⚪ W", "U": "🔵 U", "B": "⚫ B", "R": "🔴 R", "G": "🟢 G"}
        parts = []
        for c in splash_colors:
            sources = fixing_sources.get(c, 0.0)
            parts.append(f"{_color_label.get(c, c)} ({sources:.1f} sources)")
        st.markdown("💧 **Splash:**  " + "  ·  ".join(parts))
        st.caption(
            "Splashed cards need an off-color source. The land section above includes "
            "the fixing lands and basics that support them — verify your draws can "
            "produce the splash color in time."
        )

    # Mana curve
    if result.mana_curve:
        curve_items = sorted(
            result.mana_curve.items(),
            key=lambda kv: int(kv[0]) if kv[0] != "8+" else 9,
        )
        curve_chart_df = pd.DataFrame(curve_items, columns=["CMC", "Cards"]).set_index("CMC")
        st.bar_chart(curve_chart_df, use_container_width=True, height=180)

    # Risks
    st.markdown("**Risks**")
    for risk in result.risks:
        st.markdown(f"- {risk}")

    # Notable exclusions — why certain cards didn't make the cut
    excl = getattr(result, "notable_exclusions", None)
    if excl is not None and not excl.empty:
        on_color_bombs = int((excl["priority"] == 1).sum()) if "priority" in excl.columns else 0
        off_color_count = int(excl["reason"].str.startswith("Off-color").sum())
        label = f"Notable exclusions ({len(excl)})"
        if on_color_bombs:
            label += f" — {on_color_bombs} on-color rare/mythic"
        elif off_color_count:
            label += f" — {off_color_count} off-color"
        with st.expander(label, expanded=False):
            st.caption(
                "Cards from your pool that didn't make the deck. "
                "On-color rares/mythics appear first. "
                "Off-color = can't be cast without a fixing source. "
                "Review these if you want to splash a bomb or shift colors."
            )
            disp_excl = excl.drop(columns=["priority"], errors="ignore").rename(columns={
                "name": "Card", "score": "Score", "cmc": "CMC",
                "rarity": "Rarity", "color_identity": "Colors", "reason": "Reason",
            })
            if name_img and not compact:
                render_card_hover_table(disp_excl, name_img, name_col="Card")
            else:
                st.dataframe(disp_excl, use_container_width=True, hide_index=True)


with tab_sealed:
    st.header("Sealed Optimizer")
    st.markdown(
        "Build optimal 40-card decks via LP solver, or practice with random pools. "
        "The optimizer maximizes synergy while respecting curve, color, and creature constraints."
    )

    if sweep_df is None:
        st.error(
            f"No sweep data for **{engine.name}**. "
            "Run a data refresh first (sidebar → Update Now)."
        )
    else:
        # ---------------------------------------------------------------
        # Set filter — sealed is a single-set format
        # ---------------------------------------------------------------
        oid_to_set, set_names = get_set_index()

        # Build set options: "All Sets" + each draftable set
        set_options = ["All Sets"] + list(set_names.keys())
        set_labels = {"All Sets": "All Sets (full card pool)"}
        set_labels.update(set_names)

        selected_set = st.selectbox(
            "**Set** (sealed pools come from one set)",
            set_options,
            format_func=lambda s: set_labels.get(s, s),
            index=0,
            key="sealed_set_filter",
        )

        # Filter sweep_df by set — this is what all optimizer paths use.
        # We use the Scryfall API to get every oracle_id printed in the selected
        # set, which correctly handles reprints (oracle_cards.json maps each card
        # to its latest canonical printing, so reprints would be invisible otherwise).
        if selected_set != "All Sets":
            _api_oids = get_set_oracle_ids(selected_set)
            if _api_oids and "oracle_id" in sweep_df.columns:
                # API path: includes reprints
                sealed_sweep_df = sweep_df[sweep_df["oracle_id"].isin(_api_oids)].copy()
            elif oid_to_set and "oracle_id" in sweep_df.columns:
                # Fallback: oracle_cards.json mapping (misses reprints, but better than nothing)
                _fallback_oids = {oid for oid, s in oid_to_set.items() if s == selected_set}
                sealed_sweep_df = sweep_df[sweep_df["oracle_id"].isin(_fallback_oids)].copy()
                st.caption("⚠️ Could not reach Scryfall — reprint cards may be missing from this pool.")
            else:
                sealed_sweep_df = sweep_df.copy()
            if sealed_sweep_df.empty:
                st.warning(
                    f"No cards from **{set_labels.get(selected_set, selected_set)}** "
                    f"found in the {engine.name} sweep. Try 'All Sets' or a different engine."
                )
            else:
                st.caption(f"Filtered to **{len(sealed_sweep_df)}** cards from {set_labels.get(selected_set, selected_set)}")
        else:
            sealed_sweep_df = sweep_df

        # ---------------------------------------------------------------
        # Mode selector
        # ---------------------------------------------------------------
        sealed_mode = st.radio(
            "Mode",
            ["Upload Pool", "Practice Mode"],
            horizontal=True,
            key="sealed_mode_select",
        )

        # Shared tuning controls
        st.subheader("Optimization Settings")
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            curve_style = st.slider(
                "Curve style",
                0.0, 1.0, 0.5,
                help="0.0 = Aggressive (low curve), 1.0 = Safe (higher curve)",
                key="sealed_curve_style",
            )
        with col_s2:
            synergy_vs_consistency = st.slider(
                "Synergy vs Consistency",
                0.0, 1.0, 0.6,
                help="0.0 = Pure consistency, 1.0 = Pure synergy",
                key="sealed_syn_con",
            )

        # ---- Force constraints (shared across both modes) ----
        with st.expander("Advanced: Force colors or anchor cards", expanded=False):
            st.caption(
                "Override auto-detected colors, or lock specific cards into the deck. "
                "The optimizer builds the best deck around your choices — may be "
                "sub-optimal vs. unconstrained, but tailored to what you want to play."
            )
            _color_opts = ["W", "U", "B", "R", "G"]
            _color_labels = {"W": "⚪ White", "U": "🔵 Blue", "B": "⚫ Black", "R": "🔴 Red", "G": "🟢 Green"}
            forced_colors = st.multiselect(
                "Force deck colors",
                _color_opts,
                format_func=lambda c: _color_labels[c],
                default=[],
                key="sealed_forced_colors",
                help="Lock the deck to these colors. Leave empty to auto-detect from the pool.",
            )
            forced_cards_input = st.text_input(
                "Anchor cards (must include) — comma-separated names",
                value="",
                key="sealed_must_include_text",
                placeholder="Krang & Shredder, Raph & Leo, Sibling Rivals",
                help="These cards will always be in the deck. The optimizer fits the remaining slots around them.",
            )
            forced_cards = [c.strip() for c in forced_cards_input.split(",") if c.strip()]

            allow_splash = st.checkbox(
                "Allow splash (include high-value off-color cards backed by fixing)",
                value=False,
                key="sealed_allow_splash",
                help="When enabled, off-color cards scoring above the threshold can "
                     "be added if the pool has fixing lands for their colors. Capped "
                     "at 2 splash cards by default.",
            )
            splash_threshold = st.slider(
                "Minimum score to splash",
                min_value=2.0, max_value=6.0, value=3.5, step=0.5,
                key="sealed_splash_threshold",
                help="Off-color cards must score at least this much to be eligible. "
                     "3.5 ≈ A-tier; lower lets weaker splashes through.",
            ) if allow_splash else 3.5

        _sealed_mods = ModifierSet(
            colors=forced_colors if forced_colors else [],
            must_include=forced_cards,
            allow_splash=allow_splash,
            splash_threshold=splash_threshold,
        )

        st.divider()

        # ===============================================================
        # UPLOAD POOL MODE
        # ===============================================================
        if sealed_mode == "Upload Pool":
            st.subheader("Pool Input")
            input_method = st.radio(
                "How do you want to provide your sealed pool?",
                ["Paste card list", "Upload CSV"],
                horizontal=True,
                key="sealed_input_method",
            )

            sealed_pool_df = None

            if input_method == "Paste card list":
                pool_text = st.text_area(
                    "Paste your card list — Arena export or plain names (one per line)",
                    height=200,
                    key="sealed_pool_text",
                    placeholder="1 Lightning Bolt (M25) 141\n2 Forest (BFZ) 273\n— or plain —\n1x Splinter Twin\nSnapcaster Mage\n...",
                )
                if pool_text.strip():
                    card_names = parse_pool_text(pool_text)
                    sealed_pool_df, _unmatched = pool_from_names(card_names, sealed_sweep_df)
                    if sealed_pool_df.empty:
                        st.warning("No cards matched the current engine's sweep data.")
                    else:
                        _total = len(card_names)
                        _matched = len(sealed_pool_df)
                        if _unmatched:
                            st.success(f"Matched **{_matched} of {_total}** cards.")
                            _uniq_missing = sorted(set(_unmatched))
                            with st.expander(
                                f"⚠️ {len(_uniq_missing)} card(s) not found in sweep data "
                                f"({len(_unmatched)} cop{'y' if len(_unmatched) == 1 else 'ies'} "
                                f"excluded from optimizer)",
                                expanded=True,
                            ):
                                st.caption(
                                    "These cards are missing from the sweep CSV and will not be "
                                    "considered by the optimizer. They may be from a newer set, "
                                    "use a different name format, or simply haven't been swept yet."
                                )
                                st.write(", ".join(_uniq_missing))
                        else:
                            st.success(f"Matched all **{_matched}** cards.")
            else:
                uploaded = st.file_uploader(
                    "Upload sealed pool CSV (must have a 'name' column)",
                    type=["csv"],
                    key="sealed_upload",
                )
                if uploaded is not None:
                    try:
                        raw = pd.read_csv(uploaded)
                        if "name" in raw.columns:
                            card_names = raw["name"].dropna().tolist()
                            sealed_pool_df, _unmatched = pool_from_names(card_names, sealed_sweep_df)
                            if sealed_pool_df.empty:
                                st.warning("No cards matched.")
                            else:
                                _total = len(card_names)
                                _matched = len(sealed_pool_df)
                                if _unmatched:
                                    st.success(f"Matched **{_matched} of {_total}** cards.")
                                    _uniq_missing = sorted(set(_unmatched))
                                    with st.expander(
                                        f"⚠️ {len(_uniq_missing)} card(s) not found in sweep data "
                                        f"({len(_unmatched)} cop{'y' if len(_unmatched) == 1 else 'ies'} "
                                        f"excluded from optimizer)",
                                        expanded=True,
                                    ):
                                        st.caption(
                                            "These cards are missing from the sweep CSV and will not be "
                                            "considered by the optimizer. They may be from a newer set, "
                                            "use a different name format, or simply haven't been swept yet."
                                        )
                                        st.write(", ".join(_uniq_missing))
                                else:
                                    st.success(f"Matched all **{_matched}** cards.")
                        else:
                            st.error("CSV must have a 'name' column.")
                    except Exception as exc:
                        st.error(f"Error reading CSV: {exc}")

            if sealed_pool_df is not None and not sealed_pool_df.empty:
                if selected_set == "All Sets":
                    st.info(
                        "Select a specific set above to enable the optimizer. "
                        "Sealed pools come from a single set — running archetypes from other sets "
                        "against your pool produces meaningless scores."
                    )
                elif st.button("🎯 Optimize All Archetypes", type="primary", key="sealed_optimize_btn"):
                    _active_set_tag = selected_set
                    _spinner_msg = f"Running LP solver on all {selected_set} archetypes..."
                    with st.spinner(_spinner_msg):
                        _all_results = optimize_all_engines(
                            pool_df=sealed_pool_df,
                            set_tag=_active_set_tag,
                            modifiers=_sealed_mods,
                            curve_style=curve_style,
                            synergy_weight=synergy_vs_consistency,
                            consistency_weight=1.0 - synergy_vs_consistency,
                        )
                        _base_result = (
                            greedy_baseline_build(
                                pool_df=sealed_pool_df,
                                engine_name=_all_results[0].engine_name,
                                modifiers=_sealed_mods,
                                set_tag=_active_set_tag,
                            )
                            if _all_results else None
                        )
                    st.session_state["sealed_all_results"] = _all_results
                    st.session_state["sealed_baseline"] = _base_result
                    # Clear stale single-result keys
                    st.session_state.pop("sealed_result", None)
                    st.session_state.pop("sealed_arena_export", None)

            if "sealed_all_results" in st.session_state and sealed_mode == "Upload Pool":
                _all_results = st.session_state["sealed_all_results"]
                _baseline    = st.session_state.get("sealed_baseline")

                if not _all_results:
                    st.error(
                        "LP solver failed for all archetypes. "
                        "Check your pool size and set filter, then try again."
                    )
                else:
                    st.divider()

                    if len(_all_results) == 1:
                        # Single-engine path — no tabs needed
                        _r = _all_results[0]
                        if _r.low_fit_warning:
                            st.warning(
                                "⚠️ No archetype strongly matches this pool. Showing best available fit. "
                                "Consider playing your strongest individual cards regardless of archetype."
                            )
                        _render_sealed_result(_r, _baseline, "upload", name_img=name_img_map)
                        st.divider()
                        st.subheader("Export")
                        st.text_area("Arena Import", _r.arena_export, height=300, key="sealed_arena_export")
                        st.download_button(
                            "⬇️ Download Decklist", data=_r.arena_export,
                            file_name="oracle_sealed_deck.txt", mime="text/plain", key="sealed_download",
                        )
                    else:
                        # Multi-engine tabbed display — best archetype is always first tab
                        _tab_labels = [
                            f"{r.engine_name} ({r.total_synergy:.1f})"
                            for r in _all_results
                        ]
                        _tabs = st.tabs(_tab_labels)
                        for _tab, _r in zip(_tabs, _all_results):
                            with _tab:
                                _key = _r.engine_name.replace(" ", "_")
                                _render_sealed_result(
                                    result=_r,
                                    baseline=_baseline,
                                    key_prefix=_key,
                                    name_img=name_img_map,
                                )
                                st.text_area(
                                    "Arena Export",
                                    _r.arena_export,
                                    height=300,
                                    key=f"export_{_key}",
                                )
                                st.download_button(
                                    "⬇️ Download Decklist",
                                    data=_r.arena_export,
                                    file_name=f"oracle_{_key}.txt",
                                    mime="text/plain",
                                    key=f"download_{_key}",
                                )

        # ===============================================================
        # PRACTICE MODE
        # ===============================================================
        else:
            # Test Batch Mode toggle
            batch_mode = st.checkbox("Test Batch Mode", value=False, key="sealed_batch_toggle",
                                     help="Generate multiple pools at once for rapid iteration testing.")

            # -----------------------------------------------------------
            # BATCH MODE
            # -----------------------------------------------------------
            if batch_mode:
                st.subheader("Batch Test")
                st.caption(
                    "Generate N pools, optimize each, compare against greedy human baseline. "
                    "Use this to stress-test PuLP weights and catch optimizer blind spots."
                )

                col_b1, col_b2 = st.columns([2, 1])
                with col_b1:
                    num_pools = st.slider("Generate N Pools", 1, 50, 10, key="sealed_batch_n")
                with col_b2:
                    batch_seed = st.number_input("Random seed", value=42, key="sealed_batch_seed")

                if st.button("🚀 Run Batch", type="primary", key="sealed_batch_run"):
                    progress = st.progress(0, text="Generating pools...")
                    batch_results: list[BatchPoolResult] = []

                    for i in range(num_pools):
                        pool = simulate_sealed_pool(sealed_sweep_df, seed=int(batch_seed) + i)
                        _engine_arg = "auto" if is_auto else engine.name
                        opt = optimize_sealed_pool(
                            pool, engine_name=_engine_arg,
                            curve_style=curve_style,
                            synergy_weight=synergy_vs_consistency,
                            consistency_weight=1.0 - synergy_vs_consistency,
                            set_tag=selected_set,
                        )
                        base = greedy_baseline_build(pool, engine_name=opt.engine_name, set_tag=selected_set)
                        opt_names = set(opt.deck_df["name"])
                        base_names = set(base.deck_df["name"])
                        surprises = []
                        for name in opt_names - base_names:
                            card_row = opt.deck_df[opt.deck_df["name"] == name]
                            if not card_row.empty:
                                price = float(card_row.iloc[0].get("price_usd", 0) or 0)
                                score = float(card_row.iloc[0].get("score", 0) or 0)
                                if price <= 0.50 and score > 0.5:
                                    surprises.append(name)
                        batch_results.append(BatchPoolResult(
                            pool_id=i + 1, pool_df=pool,
                            optimized=opt, baseline=base,
                            synergy_delta=round(opt.total_synergy - base.total_synergy, 2),
                            cost_delta=round(opt.total_cost - base.total_cost, 2),
                            surprise_picks=surprises,
                        ))
                        progress.progress((i + 1) / num_pools, text=f"Pool {i+1}/{num_pools}...")

                    progress.empty()
                    st.session_state["sealed_batch"] = batch_results

                if "sealed_batch" in st.session_state:
                    batch_results = st.session_state["sealed_batch"]
                    st.divider()

                    # Summary stats
                    st.subheader(f"Batch Results ({len(batch_results)} pools)")
                    deltas = [r.synergy_delta for r in batch_results]
                    avg_delta = sum(deltas) / len(deltas)
                    wins = sum(1 for d in deltas if d > 0)
                    surprise_total = sum(len(r.surprise_picks) for r in batch_results)

                    sm1, sm2, sm3, sm4 = st.columns(4)
                    sm1.metric("Avg Synergy Edge", f"+{avg_delta:.1f}")
                    sm2.metric("Optimizer Wins", f"{wins}/{len(batch_results)}")
                    sm3.metric("Avg Opt Score", f"{sum(r.optimized.total_synergy for r in batch_results)/len(batch_results):.1f}")
                    sm4.metric("Revival Gems Found", str(surprise_total))

                    # Summary table
                    summary_rows = []
                    for r in batch_results:
                        summary_rows.append({
                            "Pool": r.pool_id,
                            "Opt Score": r.optimized.total_synergy,
                            "Base Score": r.baseline.total_synergy,
                            "Delta": r.synergy_delta,
                            "Surprises": len(r.surprise_picks),
                            "Opt Avg CMC": round(r.optimized.deck_df["cmc"].mean(), 1) if "cmc" in r.optimized.deck_df.columns else 0,
                            "Base Avg CMC": round(r.baseline.deck_df["cmc"].mean(), 1) if "cmc" in r.baseline.deck_df.columns else 0,
                        })
                    st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

                    # Per-pool details (collapsed)
                    st.divider()
                    st.subheader("Per-Pool Details")
                    for r in batch_results:
                        label = (
                            f"Pool #{r.pool_id} — "
                            f"Delta: {r.synergy_delta:+.1f} | "
                            f"Surprises: {len(r.surprise_picks)}"
                        )
                        with st.expander(label, expanded=False):
                            # Raw pool (collapsed)
                            with st.expander(f"Raw pool ({len(r.pool_df)} cards)", expanded=False):
                                pool_show_cols = ["name", "tier", "score", "cmc", "rarity", "type_line"]
                                pool_show = [c for c in pool_show_cols if c in r.pool_df.columns]
                                st.dataframe(
                                    r.pool_df[pool_show].sort_values("score", ascending=False),
                                    use_container_width=True, hide_index=True, height=250,
                                )

                            # Side by side: Optimized vs Baseline
                            col_opt, col_base = st.columns(2)
                            with col_opt:
                                st.markdown(f"**Optimized** (score: {r.optimized.total_synergy})")
                                opt_show = r.optimized.deck_df[["name", "score", "cmc", "tier"]].copy() \
                                    if all(c in r.optimized.deck_df.columns for c in ["name", "score", "cmc", "tier"]) \
                                    else r.optimized.deck_df[["name"]].copy()
                                st.dataframe(opt_show.sort_values("cmc" if "cmc" in opt_show.columns else "name"),
                                             use_container_width=True, hide_index=True, height=300)
                            with col_base:
                                st.markdown(f"**Human Baseline** (score: {r.baseline.total_synergy})")
                                base_show = r.baseline.deck_df[["name", "score", "cmc", "tier"]].copy() \
                                    if all(c in r.baseline.deck_df.columns for c in ["name", "score", "cmc", "tier"]) \
                                    else r.baseline.deck_df[["name"]].copy()
                                st.dataframe(base_show.sort_values("cmc" if "cmc" in base_show.columns else "name"),
                                             use_container_width=True, hide_index=True, height=300)

                            # Curve comparison
                            cdiff = r.curve_diff()
                            if cdiff:
                                curve_comp_rows = []
                                for bucket, (opt_ct, base_ct) in cdiff.items():
                                    curve_comp_rows.append({"CMC": bucket, "Optimized": opt_ct, "Baseline": base_ct})
                                curve_comp_df = pd.DataFrame(curve_comp_rows).set_index("CMC")
                                st.bar_chart(curve_comp_df, use_container_width=True, height=180)

                            # Surprise picks
                            if r.surprise_picks:
                                st.markdown("**Revival Gems** (in optimizer, not in baseline, under $0.50):")
                                st.markdown(", ".join(f"**{s}**" for s in r.surprise_picks))

                    # Export button
                    st.divider()
                    export_json = export_batch_results(batch_results)
                    st.download_button(
                        "📊 Export Batch Results (JSON)",
                        data=export_json,
                        file_name="oracle_batch_test_results.json",
                        mime="application/json",
                        key="sealed_batch_export",
                    )

            # -----------------------------------------------------------
            # SINGLE PRACTICE MODE
            # -----------------------------------------------------------
            else:
                st.subheader("Practice Pool")
                st.caption(
                    "Generate a random sealed pool, then tweak the curve and synergy sliders "
                    "and re-optimize as many times as you like against the same pool."
                )

                col_gen, col_reopt = st.columns(2)
                with col_gen:
                    gen_clicked = st.button("🎲 Generate New Pool", type="primary", key="sealed_practice_gen")
                with col_reopt:
                    has_pool = "practice_pool" in st.session_state
                    reopt_clicked = st.button(
                        "🔄 Re-Optimize (same pool)",
                        disabled=not has_pool,
                        key="sealed_practice_reopt",
                        help="Re-run the optimizer on the current pool with your updated slider settings." if has_pool else "Generate a pool first.",
                    )

                # Generate new pool
                if gen_clicked:
                    import time as _time
                    seed = int(_time.time() * 1000) % 999999
                    with st.spinner("Cracking packs..."):
                        pool = simulate_sealed_pool(sealed_sweep_df, seed=seed)
                    st.session_state["practice_pool"] = pool
                    st.session_state.pop("practice_opt", None)
                    st.session_state.pop("practice_base", None)
                    # Flag auto-optimize for the next render, then rerun.
                    # We can't auto-optimize here because the Re-Optimize
                    # button was already rendered as disabled (has_pool was
                    # False at widget-render time). The rerun lets the button
                    # appear enabled AND kicks off the first optimization.
                    st.session_state["practice_auto_optimize"] = True
                    st.rerun()

                # Optimize (or re-optimize) the stored pool
                auto_opt = st.session_state.pop("practice_auto_optimize", False)
                if (reopt_clicked or auto_opt) and "practice_pool" in st.session_state:
                    pool = st.session_state["practice_pool"]
                    with st.spinner("Running LP solver..."):
                        _engine_arg = "auto" if is_auto else engine.name
                        opt = optimize_sealed_pool(
                            pool, engine_name=_engine_arg,
                            curve_style=curve_style,
                            synergy_weight=synergy_vs_consistency,
                            consistency_weight=1.0 - synergy_vs_consistency,
                            modifiers=_sealed_mods,
                            set_tag=selected_set,
                        )
                        base = greedy_baseline_build(
                            pool, engine_name=opt.engine_name,
                            modifiers=_sealed_mods,
                            set_tag=selected_set,
                        )
                    st.session_state["practice_opt"] = opt
                    st.session_state["practice_base"] = base
                    st.session_state.pop("practice_arena_export", None)

                if "practice_opt" in st.session_state and not batch_mode:
                    pool = st.session_state["practice_pool"]
                    opt = st.session_state["practice_opt"]
                    base = st.session_state["practice_base"]

                    # Pool overview
                    with st.expander(f"Raw Pool ({len(pool)} cards)", expanded=False):
                        pool_cols = ["name", "tier", "score", "cmc", "rarity", "type_line"]
                        pool_show = [c for c in pool_cols if c in pool.columns]
                        render_card_hover_table(
                            pool[pool_show].sort_values("score", ascending=False).reset_index(drop=True),
                            name_img_map, name_col="name", height=350,
                        )

                    st.divider()

                    # Side by side comparison
                    col_opt, col_base = st.columns(2)
                    with col_opt:
                        st.markdown("### Optimized Build")
                        if opt.low_fit_warning:
                            st.warning(
                                "⚠️ No archetype strongly matches this pool. Showing best available fit. "
                                "Consider playing your strongest individual cards regardless of archetype."
                            )
                        _render_sealed_result(opt, base, "practice_opt", name_img=name_img_map)
                    with col_base:
                        st.markdown("### Human Baseline")
                        _render_sealed_result(base, None, "practice_base", name_img=name_img_map)

                    st.divider()

                    # Edge summary
                    edge = opt.total_synergy - base.total_synergy
                    edge_pct = edge / max(base.total_synergy, 0.1) * 100
                    st.subheader("Edge Analysis")
                    ea1, ea2 = st.columns(2)
                    ea1.metric("Synergy Edge", f"+{edge:.1f}" if edge > 0 else f"{edge:.1f}",
                               delta=f"{edge_pct:+.0f}%")
                    # Surprise picks — cards the optimizer found that human missed
                    opt_names = set(opt.deck_df["name"])
                    base_names = set(base.deck_df["name"])
                    unique_to_opt = opt_names - base_names
                    ea2.metric("Unique Optimizer Picks", len(unique_to_opt))
                    if unique_to_opt:
                        st.markdown("**Optimizer found, human missed:** "
                                    + ", ".join(f"**{s}**" for s in sorted(unique_to_opt)))

                    st.divider()

                    # Export
                    st.subheader("Export")
                    st.text_area("Arena Import", opt.arena_export, height=250, key="practice_arena_export")
                    st.download_button(
                        "⬇️ Download Decklist", data=opt.arena_export,
                        file_name="oracle_sealed_deck.txt", mime="text/plain", key="practice_download",
                    )
