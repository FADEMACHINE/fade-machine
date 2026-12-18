"""Interactive building blocks shared across tabs: Plotly charts, AgGrid tables
and Lottie animations, all styled to the FADE MACHINE brand.

Every helper degrades gracefully: if a package is missing (e.g. an old
deploy that hasn't reinstalled requirements yet) the app falls back to the
plain Streamlit element instead of crashing.

Must not import app.py (circular import).
"""
import json
from functools import lru_cache
from pathlib import Path

import pandas as pd
import streamlit as st

# Brand palette (matches .streamlit/config.toml). Profit/loss uses teal vs red,
# not green vs red, for colour-blind readers.
RED = "#e10600"
PROFIT = "#0d9488"
INK = "#f5f5f5"
MUTED = "#a6a8ad"
GRID = "#333336"
BG = "#0a0a0a"
SURFACE = "#161616"

LOTTIE_DIR = Path(__file__).parent / "assets" / "lottie"


# ---- Plotly ----------------------------------------------------------------
def style_fig(fig, height=280, legend=False):
    """Dark brand layout: recessive grid, Inter/Roboto Mono, red hover accent."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=28 if legend else 8, b=8),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family="Inter, sans-serif", color=MUTED, size=12),
        hoverlabel=dict(bgcolor=BG, bordercolor=RED, font=dict(color=INK, family="Roboto Mono, monospace")),
        showlegend=legend,
        legend=dict(orientation="h", y=1.08, x=0, title=None, font=dict(color=MUTED)),
        dragmode="zoom",
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, title_font_size=11)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, title_font_size=11)
    return fig


def show_fig(fig, key=None):
    """Render a Plotly figure full width, without the busy toolbar logo."""
    st.plotly_chart(fig, width="stretch", key=key,
                    config={"displaylogo": False, "scrollZoom": False,
                            "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]})


# ---- AgGrid ----------------------------------------------------------------
def _grid_theme():
    from st_aggrid import StAggridTheme
    return StAggridTheme(base="quartz").withParams(
        backgroundColor=SURFACE,
        foregroundColor=INK,
        headerBackgroundColor=BG,
        headerTextColor=MUTED,
        headerFontWeight=600,
        borderColor=GRID,
        oddRowBackgroundColor="#121212",
        rowHoverColor="#2a0806",
        selectedRowBackgroundColor="#2a0806",
        accentColor=RED,
        fontFamily="Inter, sans-serif",
        fontSize=13,
        spacing=6,
        wrapperBorderRadius=8,
    )


def grid(df, key, height=420, pin=None, page_size=None):
    """Sortable, filterable, resizable table (AgGrid).

    pin: columns to freeze on the left (e.g. ["Rk", "Team"]).
    page_size: paginate instead of scrolling.
    Falls back to st.dataframe if streamlit-aggrid isn't installed.
    """
    if df is None or df.empty:
        st.caption("Nothing to show.")
        return
    try:
        from st_aggrid import AgGrid, GridOptionsBuilder
    except ImportError:
        st.dataframe(df, hide_index=True, width="stretch", height=height)
        return

    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_default_column(sortable=True, filter=True, resizable=True,
                                floatingFilter=False, suppressHeaderMenuButton=False,
                                minWidth=70)
    for c in pin or []:
        if c in df.columns:
            gb.configure_column(c, pinned="left")
    if page_size:
        gb.configure_pagination(paginationAutoPageSize=False, paginationPageSize=page_size)
    gb.configure_grid_options(animateRows=True, enableCellTextSelection=True,
                              autoSizeStrategy={"type": "fitCellContents"})
    AgGrid(df, gridOptions=gb.build(), height=height, theme=_grid_theme(), key=key,
           show_toolbar=False, show_search=False, show_download_button=False,
           allow_unsafe_jscode=False)


# ---- Lottie ----------------------------------------------------------------
@lru_cache(maxsize=8)
def _lottie_data(name):
    with open(LOTTIE_DIR / f"{name}.json") as f:
        return json.load(f)


def lottie(name, height=80, key=None):
    """Play a bundled animation from assets/lottie/<name>.json ("loader", "pulse").

    Returns False (and draws nothing) if streamlit-lottie or the file is missing,
    so callers can fall back to plain text.
    """
    try:
        from streamlit_lottie import st_lottie
        data = _lottie_data(name)
    except (ImportError, OSError, ValueError):
        return False
    st_lottie(data, height=height, key=key, loop=True, quality="high")
    return True


def empty_state(message, key, height=90):
    """Pulsing red signal above a short caption, for 'nothing here yet' spots."""
    lottie("pulse", height=height, key=key)
    st.markdown(f"<div style='text-align:center;color:{MUTED};font-size:0.9rem;"
                f"margin:-4px 0 12px 0'>{message}</div>", unsafe_allow_html=True)
