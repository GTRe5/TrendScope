"""
app.py
======
Streamlit dashboard for live GitHub Trending data.

Run standalone with:
    streamlit run app.py

In the companion Colab notebook this file (and crawler.py) is uploaded
alongside the notebook and launched in the background, tunnelled with
pyngrok so you get a public URL.

UI notes
--------
The look is a small homage to the subject matter: a dark, terminal /
code-editor inspired theme (GitHub's own dark palette), a "shell window"
hero with a live command-line readout of the current filters, and a
diff-style "+N" treatment for stars gained -- echoing a git diff. Colors
and fonts are defined once as a small token system at the top of the
CSS block below so the whole page stays consistent.
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from crawler import crawl_github_trending

CSV_FALLBACK_PATH = "data/github_trending.csv"

# Color tokens -- reused by both the CSS block and the Plotly chart styling
# below, so chart colors line up with the rest of the page. Near-black base
# with a dark-orange accent (no green/blue in the chrome).
COLORS = {
    "bg": "#111111",
    "surface": "#1a1a1a",
    "surface_2": "#242424",
    "border": "#333333",
    "text": "#f2ece3",
    "text_dim": "#9c9690",
    "orange": "#ff7a1a",
    "orange_deep": "#c2410c",
}
CHART_COLORWAY = ["#ff7a1a", "#ffb454", "#d9480f", "#f4a300", "#ff5d2e", "#c2410c", "#ffd166", "#8a3b12"]

# --------------------------------------------------------------------------
# Page configuration
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="GitHub Trending Dashboard",
    page_icon="🐙",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* ---------- terminal hero ---------- */
    .term-window {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        overflow: hidden;
        margin-bottom: 1.3rem;
    }
    .term-titlebar {
        display: flex; align-items: center; gap: 8px;
        padding: 10px 14px;
        background: #1c2128;
        border-bottom: 1px solid #30363d;
    }
    .term-dot { width: 11px; height: 11px; border-radius: 50%; }
    .term-dot.red { background: #ff5f56; }
    .term-dot.yellow { background: #ffbd2e; }
    .term-dot.green { background: #ff7a1a; }
    .term-titlebar .path {
        margin-left: 8px; color: #8b949e;
        font-family: 'JetBrains Mono', monospace; font-size: 0.78rem;
    }
    .term-body { padding: 22px 26px 26px; }
    .term-body .prompt {
        font-family: 'JetBrains Mono', monospace;
        color: #ff7a1a; font-size: 0.92rem;
    }
    .term-body .cmd {
        font-family: 'JetBrains Mono', monospace;
        color: #e6edf3; font-size: 0.92rem;
    }
    .term-body .cursor {
        display: inline-block; width: 7px; height: 1rem;
        background: #ff7a1a; margin-left: 4px;
        animation: blink 1s steps(1) infinite; vertical-align: -2px;
    }
    @keyframes blink { 50% { opacity: 0; } }
    .term-body h1 {
        font-weight: 700; font-size: 1.85rem; color: #e6edf3;
        margin: 12px 0 4px;
    }
    .term-body p.sub { color: #8b949e; margin: 0; font-size: 0.92rem; }

    /* ---------- stat chips ---------- */
    .stat-row { display: flex; gap: 12px; margin-bottom: 1.3rem; flex-wrap: wrap; }
    .stat-chip {
        flex: 1; min-width: 160px;
        background: #161b22; border: 1px solid #30363d; border-radius: 10px;
        padding: 14px 16px;
    }
    .stat-chip .label {
        color: #8b949e; font-size: 0.74rem; text-transform: uppercase; letter-spacing: .05em;
    }
    .stat-chip .value {
        font-family: 'JetBrains Mono', monospace; font-weight: 700;
        font-size: 1.55rem; color: #e6edf3; margin-top: 4px;
    }
    .stat-chip .value.green { color: #ff7a1a; }

    /* ---------- tabs ---------- */
    button[data-baseweb="tab"] { font-family: 'Inter', sans-serif; color: #8b949e; }
    button[data-baseweb="tab"][aria-selected="true"] { color: #e6edf3; }
    div[data-baseweb="tab-highlight"] { background-color: #ff7a1a !important; }

    /* ---------- misc ---------- */
    .stButton button { border-radius: 6px; font-weight: 600; font-family: 'JetBrains Mono', monospace; }
    div[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; }
    footer.app-footer {
        color: #8b949e; font-size: 0.82rem; margin-top: 0.6rem;
    }
    footer.app-footer a { color: #58a6ff; }
    </style>
    """,
    unsafe_allow_html=True,
)


def style_fig(fig, height: int = 420):
    """Apply the page's shared dark theme + colorway to a Plotly figure."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=COLORS["text"]),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        colorway=CHART_COLORWAY,
    )
    fig.update_xaxes(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"])
    fig.update_yaxes(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"])
    return fig


# --------------------------------------------------------------------------
# Data loading -- cached so we don't hit GitHub on every click.
# --------------------------------------------------------------------------
@st.cache_data(ttl=600, show_spinner="Crawling github.com/trending ...")
def load_data(language: str, since: str) -> pd.DataFrame:
    """Crawl fresh data. Falls back to the last saved CSV snapshot if the
    live crawl fails (e.g. no internet, or GitHub tweaks its HTML)."""
    try:
        return crawl_github_trending(language=language, since=since)
    except Exception as exc:  # noqa: BLE001 -- any failure should fall back, not crash
        st.warning(f"Live crawl failed ({exc}). Showing the last saved snapshot instead.")
        try:
            return pd.read_csv(CSV_FALLBACK_PATH)
        except FileNotFoundError:
            return pd.DataFrame()


# --------------------------------------------------------------------------
# Sidebar -- controls
# --------------------------------------------------------------------------
st.sidebar.markdown(
    """
    <div style="font-family:'JetBrains Mono',monospace; color:#ff7a1a; font-size:0.8rem;">$ configure</div>
    <div style="font-size:1.25rem; font-weight:700; margin:2px 0 14px;">🐙 Controls</div>
    """,
    unsafe_allow_html=True,
)

since = st.sidebar.selectbox("Trending period", ["daily", "weekly", "monthly"], index=0)

language = st.sidebar.text_input(
    "Filter by language (optional)", placeholder="e.g. python, rust, typescript"
).strip().lower()

search = st.sidebar.text_input(
    "Search name / description", placeholder="e.g. llm, database, editor"
).strip().lower()

st.sidebar.divider()

if st.sidebar.button("Refresh now", icon=":material/refresh:", width="stretch", type="primary"):
    load_data.clear()  # bust the cache so the very next call re-crawls live

st.sidebar.caption(
    "Data source: [github.com/trending](https://github.com/trending) "
    "-- crawled live, no API key required."
)

# --------------------------------------------------------------------------
# Load + filter
# --------------------------------------------------------------------------
df = load_data(language=language, since=since)

if df.empty:
    st.error("No data available yet. Click '🔄 Refresh now' or check your connection.")
    st.stop()

if language:
    df = df[df["language"].str.lower() == language]

if search:
    mask = df["full_name"].str.lower().str.contains(search) | df["description"].str.lower().str.contains(search)
    df = df[mask]

if df.empty:
    st.warning("No repositories match your filters. Try clearing the search or language box.")
    st.stop()

# --------------------------------------------------------------------------
# Header -- terminal-style hero with a live readout of the active filters
# --------------------------------------------------------------------------
crawled_at = df["crawled_at"].iloc[0] if "crawled_at" in df else "unknown"

flags = [f"--since={since}"]
if language:
    flags.append(f"--lang={language}")
if search:
    flags.append(f"--search={search}")
cmd_str = "github-trending " + " ".join(flags)

st.markdown(
    f"""
    <div class="term-window">
        <div class="term-titlebar">
            <div class="term-dot red"></div>
            <div class="term-dot yellow"></div>
            <div class="term-dot green"></div>
            <span class="path">trending-dashboard — zsh</span>
        </div>
        <div class="term-body">
            <span class="prompt">$</span> <span class="cmd">{cmd_str}</span><span class="cursor"></span>
            <h1>🐙 GitHub Trending Dashboard</h1>
            <p class="sub">Live snapshot of trending repositories, crawled straight from github.com/trending
            &middot; last crawled {crawled_at} UTC</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# KPIs
# --------------------------------------------------------------------------
total_repos = len(df)
total_stars = int(df["stars"].sum())
total_gained = int(df["stars_gained"].sum())
top_language_mode = df["language"].mode()
top_language = top_language_mode.iat[0] if not top_language_mode.empty else "—"

st.markdown(
    f"""
    <div class="stat-row">
        <div class="stat-chip">
            <div class="label">Repos shown</div>
            <div class="value">{total_repos:,}</div>
        </div>
        <div class="stat-chip">
            <div class="label">Total stars</div>
            <div class="value">{total_stars:,}</div>
        </div>
        <div class="stat-chip">
            <div class="label">Stars gained &middot; {since}</div>
            <div class="value green">+{total_gained:,}</div>
        </div>
        <div class="stat-chip">
            <div class="label">Top language</div>
            <div class="value">{top_language}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# Charts -- grouped into tabs so the page doesn't sprawl
# --------------------------------------------------------------------------
tab_bar, tab_pie, tab_box, tab_tree, tab_scatter = st.tabs([
    ":material/trending_up: Top movers",
    ":material/pie_chart: Language mix",
    ":material/bar_chart: Distribution",
    ":material/account_tree: Composition",
    ":material/star: Stars vs forks",
])

with tab_bar:
    with st.container(border=True):
        st.caption(f"Top 10 repos by stars gained ({since})")
        top_n = df.sort_values("stars_gained", ascending=False).head(10)
        fig_bar = px.bar(
            top_n,
            x="stars_gained",
            y="full_name",
            orientation="h",
            color="language",
            text="stars_gained",
            labels={"stars_gained": f"Stars gained ({since})", "full_name": ""},
        )
        fig_bar.update_traces(
            textposition="outside",  # numbers sit on the dark canvas, not inside the colored bar
            textfont=dict(color=COLORS["text"], family="JetBrains Mono, monospace", size=12),
            cliponaxis=False,
        )
        fig_bar.update_layout(yaxis={"categoryorder": "total ascending"})
        fig_bar.update_xaxes(range=[0, top_n["stars_gained"].max() * 1.18])  # headroom so labels don't clip
        st.plotly_chart(style_fig(fig_bar), width="stretch")

with tab_pie:
    with st.container(border=True):
        st.caption("Share of repos shown, by language")
        lang_counts = df["language"].value_counts().reset_index()
        lang_counts.columns = ["language", "count"]
        fig_pie = px.pie(lang_counts, names="language", values="count", hole=0.55)
        fig_pie.update_traces(
            textposition="outside",  # labels land on the dark canvas, not on a (possibly light) wedge color
            textinfo="label+percent",
            textfont=dict(color=COLORS["text"], size=12),
            showlegend=False,
        )
        st.plotly_chart(style_fig(fig_pie), width="stretch")

with tab_box:
    with st.container(border=True):
        metric_labels = {"stars": "Stars", "stars_gained": f"Stars gained ({since})", "forks": "Forks"}
        box_metric = st.radio(
            "Metric", list(metric_labels), format_func=lambda m: metric_labels[m],
            horizontal=True, key="box_metric",
        )
        st.caption(
            f"Spread of **{metric_labels[box_metric]}** across the {len(df)} repos shown — "
            "box = Q1 to Q3 (IQR), line = median (Q2), whiskers = rest of the range "
            "(excluding outliers), ◇ = mean, dots = individual repos."
        )
        fig_box = px.box(
            df,
            y=box_metric,
            points="all",
            hover_data=["full_name", "language"],
            labels={box_metric: metric_labels[box_metric]},
            color_discrete_sequence=[COLORS["orange"]],
        )
        fig_box.update_traces(boxmean=True, jitter=0.4, marker=dict(opacity=0.6, size=5))
        st.plotly_chart(style_fig(fig_box, height=460), width="stretch")

        q1, med, q3 = df[box_metric].quantile([0.25, 0.5, 0.75])
        qcol1, qcol2, qcol3, qcol4 = st.columns(4)
        qcol1.metric("Q1 (25th pct)", f"{q1:,.0f}")
        qcol2.metric("Q2 / median", f"{med:,.0f}")
        qcol3.metric("Q3 (75th pct)", f"{q3:,.0f}")
        qcol4.metric("IQR (Q3 − Q1)", f"{(q3 - q1):,.0f}")

with tab_tree:
    with st.container(border=True):
        st.caption("Stars by language, broken down by repo · color = stars gained")
        fig_tree = px.treemap(
            df,
            path=["language", "full_name"],
            values="stars",
            color="stars_gained",
            color_continuous_scale=["#1c2128", "#7a2e0a", "#c2410c", "#ff7a1a"],  # dark → deep orange → bright orange
            hover_data={"description": True},
        )
        fig_tree.update_traces(
            marker=dict(line=dict(color=COLORS["bg"], width=1.5)),
            textfont=dict(color=COLORS["text"]),
        )
        st.plotly_chart(style_fig(fig_tree, height=460), width="stretch")

with tab_scatter:
    with st.container(border=True):
        st.caption("Stars vs. forks (bubble size = stars gained, log/log scale)")
        fig_scatter = px.scatter(
            df,
            x="stars",
            y="forks",
            size="stars_gained",
            color="language",
            hover_name="full_name",
            hover_data={"description": True},
            log_x=True,
            log_y=True,
        )
        st.plotly_chart(style_fig(fig_scatter, height=460), width="stretch")

# --------------------------------------------------------------------------
# Full data table  (plain HTML -- avoids the canvas ⋮ hover-button overlay
# that st.dataframe's glide-data-grid renderer draws on column headers)
# --------------------------------------------------------------------------
def build_table_html(data: pd.DataFrame, period: str) -> str:
    """Return a fully styled HTML table matching the page's dark-orange theme."""
    max_gained = max(int(data["stars_gained"].max()), 1)
    rows_html = ""
    for _, r in data.iterrows():
        gained     = int(r["stars_gained"])
        pct        = gained / max_gained * 100
        desc       = str(r.get("description") or "")
        url        = str(r.get("url") or "")
        link       = (f'<a href="{url}" target="_blank" style="color:#58a6ff;'
                      f'text-decoration:none;font-size:0.8rem;white-space:nowrap;">Open ↗</a>'
                      if url else "")
        bar        = (f'<div style="display:flex;align-items:center;gap:8px;">'
                      f'<div style="flex:1;background:#21262d;border-radius:3px;height:5px;">'
                      f'<div style="width:{pct:.1f}%;background:#ff7a1a;height:5px;border-radius:3px;"></div>'
                      f'</div>'
                      f'<span style="color:#ff7a1a;font-family:JetBrains Mono,monospace;'
                      f'font-size:0.78rem;min-width:52px;text-align:right;">+{gained:,}</span>'
                      f'</div>')
        rows_html += (
            f'<tr class="tr">'
            f'<td style="color:#8b949e;width:40px;">{int(r["rank"])}</td>'
            f'<td style="font-weight:600;white-space:nowrap;">{r["full_name"]}</td>'
            f'<td style="white-space:nowrap;">{r["language"]}</td>'
            f'<td style="font-family:JetBrains Mono,monospace;white-space:nowrap;">{int(r["stars"]):,}</td>'
            f'<td style="font-family:JetBrains Mono,monospace;white-space:nowrap;">{int(r["forks"]):,}</td>'
            f'<td style="min-width:160px;">{bar}</td>'
            f'<td style="color:#8b949e;max-width:280px;overflow:hidden;text-overflow:ellipsis;'
            f'white-space:nowrap;">{desc[:90]}{"…" if len(desc) > 90 else ""}</td>'
            f'<td>{link}</td>'
            f'</tr>'
        )
    return f"""
    <style>
        .repo-tbl {{
            width:100%;border-collapse:collapse;
            font-family:Inter,sans-serif;font-size:0.85rem;color:#e6edf3;
        }}
        .repo-tbl th {{
            padding:10px 14px;text-align:left;color:#8b949e;
            font-size:0.74rem;text-transform:uppercase;letter-spacing:.05em;
            background:#1c2128;border-bottom:2px solid #30363d;white-space:nowrap;
            font-weight:600;
        }}
        .repo-tbl td {{ padding:9px 14px;border-bottom:1px solid #21262d;vertical-align:middle; }}
        .repo-tbl .tr:hover td {{ background:#1c2128; }}
        .repo-tbl .tr:last-child td {{ border-bottom:none; }}
    </style>
    <div style="overflow-x:auto;">
        <table class="repo-tbl">
            <thead><tr>
                <th>#</th><th>Repository</th><th>Language</th>
                <th>★ Stars</th><th>⑂ Forks</th><th>+Stars ({period})</th>
                <th>Description</th><th>Repo</th>
            </tr></thead>
            <tbody>{rows_html}</tbody>
        </table>
    </div>
    """

with st.container(border=True):
    st.caption(":material/folder_open: Full list")
    col_sort, col_order = st.columns([2, 1])
    sort_by = col_sort.selectbox(
        "Sort by",
        ["rank", "stars", "forks", "stars_gained"],
        format_func=lambda c: {"rank": "# Rank", "stars": "★ Stars", "forks": "⑂ Forks", "stars_gained": f"+Stars ({since})"}[c],
        label_visibility="collapsed",
    )
    ascending = col_order.radio(
        "Order", ["↑ Asc", "↓ Desc"],
        horizontal=True, label_visibility="collapsed",
    ) == "↑ Asc"
    df_sorted = df.sort_values(sort_by, ascending=ascending)
    st.markdown(build_table_html(df_sorted, since), unsafe_allow_html=True)

st.markdown(
    '<footer class="app-footer">'
    'Built with Streamlit · data crawled directly from '
    '<a href="https://github.com/trending">github.com/trending</a>'
    ' · created by <span style="color:#ff7a1a;font-weight:600;">GTRe5</span>'
    '</footer>',
    unsafe_allow_html=True,
)