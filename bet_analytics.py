"""Bet history bank + trend analysis for the Profile tab.

Reads the SQLite ledger (bet_store) rather than the JSON account, so every bet
the user has ever placed is queryable in one place.

Chart colors: profit teal #0d9488 against brand red #e10600 for loss. The
obvious choice was the app's existing green/red (#4ade80 / #f87171), but that
pair separates by only ΔE 7.9 under deuteranopia — the classic red/green trap,
effectively one color for a red-green colorblind reader. This pair measures
ΔE 13.9 and clears the lightness, chroma, contrast and normal-vision checks
too. Sign is never carried by color alone: every bar and figure is labelled.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui_extras

import bet_store
from bet_slips import fmt_odds, american_to_implied_prob

PROFIT = "#0d9488"   # teal — validated against the loss red for CVD separation
LOSS = "#e10600"     # brand red
INK = "#f5f5f5"
MUTED = "#a6a8ad"
GRID = "#333336"
SURFACE = "#161616"

MARKET_ORDER = ["Moneyline", "Spread", "Total"]


def summarize(df):
    """Headline figures over the settled portion of a history frame."""
    settled = df[df["is_settled"]] if not df.empty else df
    staked = float(settled["stake"].sum()) if not settled.empty else 0.0
    net = float(settled["steel_result"].sum()) if not settled.empty else 0.0
    wins = int((settled["steel_result"] > 0).sum()) if not settled.empty else 0
    losses = int((settled["steel_result"] < 0).sum()) if not settled.empty else 0
    pushes = int((settled["steel_result"] == 0).sum()) if not settled.empty else 0
    decided = wins + losses
    open_n = int((~df["is_settled"]).sum()) if not df.empty else 0
    return {
        "total": int(len(df)), "open": open_n, "settled": int(len(settled)),
        "wins": wins, "losses": losses, "pushes": pushes,
        "staked": staked, "net": net,
        "roi": (net / staked * 100) if staked else 0.0,
        "win_rate": (wins / decided * 100) if decided else 0.0,
        "avg_stake": float(settled["stake"].mean()) if not settled.empty else 0.0,
        "best": float(settled["steel_result"].max()) if not settled.empty else 0.0,
        "worst": float(settled["steel_result"].min()) if not settled.empty else 0.0,
    }


def longest_streak(df):
    """(kind, length) of the longest run of wins or losses, pushes ignored."""
    seq = [r for r in df[df["is_settled"]]["steel_result"].tolist() if r != 0]
    best_kind, best_len, cur_kind, cur_len = None, 0, None, 0
    for r in seq:
        kind = "W" if r > 0 else "L"
        cur_len = cur_len + 1 if kind == cur_kind else 1
        cur_kind = kind
        if cur_len > best_len:
            best_kind, best_len = kind, cur_len
    return best_kind, best_len


def cumulative_pl_chart(df):
    """Running P/L over time — the headline trend (Plotly: hover, zoom, pan).

    One series, so no legend. A dashed zero line carries polarity so the line
    colour doesn't have to; markers are teal above zero and red below.
    """
    d = df[df["is_settled"]].copy()
    if d.empty:
        return None
    d = d.sort_values("placed_at")
    d["running_pl"] = d["steel_result"].cumsum()
    d["Bet"] = range(1, len(d) + 1)
    d["Placed"] = d["placed_at"].dt.strftime("%b %d, %Y")
    d["Play"] = d["label"].fillna(d["market"].fillna("Bet"))

    fig = go.Figure()
    fig.add_hline(y=0, line=dict(color=GRID, dash="dash", width=1))
    # Linear, not smoothed: the total only changes at each settled bet.
    fig.add_trace(go.Scatter(
        x=d["Bet"], y=d["running_pl"], mode="lines+markers",
        line=dict(color=INK, width=2),
        marker=dict(size=7, color=[PROFIT if v >= 0 else LOSS for v in d["running_pl"]],
                    line=dict(color=SURFACE, width=1)),
        customdata=list(zip(d["Placed"], d["Play"], d["steel_result"])),
        hovertemplate=("<b>%{customdata[1]}</b><br>%{customdata[0]}<br>"
                       "Result %{customdata[2]:+.0f}<br>Running P/L %{y:+.0f}<extra></extra>"),
    ))
    fig.update_xaxes(title="Settled bets (in order)", dtick=max(1, len(d) // 10), showgrid=False)
    fig.update_yaxes(title="Cumulative Steel")
    return ui_extras.style_fig(fig, height=280)


def pl_by_market_chart(df):
    """Net Steel by market. Diverging fill by sign, every bar labelled so the
    sign never depends on colour."""
    d = df[df["is_settled"]]
    if d.empty:
        return None
    g = (d.groupby(d["market"].fillna("Other"))
           .agg(net=("steel_result", "sum"), bets=("id", "count"))
           .reset_index().rename(columns={"market": "Market"}))
    if g.empty:
        return None
    g = g.sort_values("net")   # Plotly draws bottom-up, so biggest winner ends on top
    fig = go.Figure(go.Bar(
        x=g["net"], y=g["Market"], orientation="h",
        marker=dict(color=[PROFIT if v >= 0 else LOSS for v in g["net"]], cornerradius=4),
        text=[f"{v:+.0f}" for v in g["net"]], textposition="outside",
        textfont=dict(color=INK, size=12, family="Roboto Mono, monospace"),
        customdata=g["bets"],
        hovertemplate="<b>%{y}</b><br>%{customdata} bets<br>Net %{x:+.0f} Steel<extra></extra>",
        cliponaxis=False,
    ))
    lo, hi = float(g["net"].min()), float(g["net"].max())
    span = max(abs(lo), abs(hi), 1.0)
    fig.update_xaxes(title="Net Steel", range=[min(0.0, lo) - span * 0.25, max(0.0, hi) + span * 0.2],
                     zeroline=True, zerolinecolor=MUTED)
    fig.update_yaxes(showgrid=False)
    return ui_extras.style_fig(fig, height=max(140, 48 * len(g) + 40))


def market_breakdown_table(df):
    """Record, stake, P/L and ROI per market."""
    d = df[df["is_settled"]]
    if d.empty:
        return pd.DataFrame()
    rows = []
    for market, grp in d.groupby(d["market"].fillna("Other")):
        w = int((grp["steel_result"] > 0).sum())
        l = int((grp["steel_result"] < 0).sum())
        p = int((grp["steel_result"] == 0).sum())
        staked = float(grp["stake"].sum())
        net = float(grp["steel_result"].sum())
        rows.append({
            "Market": market,
            "Bets": len(grp),
            "Record": f"{w}-{l}" + (f"-{p}" if p else ""),
            "Win %": round(w / (w + l) * 100, 1) if (w + l) else 0.0,
            "Staked": round(staked, 1),
            "Net Steel": round(net, 1),
            "ROI %": round(net / staked * 100, 1) if staked else 0.0,
        })
    return pd.DataFrame(rows).sort_values("Net Steel", ascending=False)


def _history_view(df):
    """The raw ledger, shaped for reading."""
    v = pd.DataFrame({
        "Placed": df["placed_at"],
        "Bet": df["label"].fillna(""),
        "Market": df["market"].fillna(""),
        "Selection": df["selection"].fillna(""),
        "Line": df["line"],
        "Odds": df["odds"].apply(lambda o: fmt_odds(int(o)) if pd.notna(o) else "—"),
        "Stake": df["stake"],
        "Status": df["status"].str.upper(),
        "Result": df["steel_result"],
        "Score": [
            f"{a:.0f}-{h:.0f}" if pd.notna(a) and pd.notna(h) else "—"
            for a, h in zip(df["away_score"], df["home_score"])
        ],
        "Settled": df["settled_at"],
    })
    return v


def render_bet_history_section(username, rows=None, storage_note=None):
    """Full bet bank + trends, rendered under the Profile tab.

    `rows` lets the caller supply bets from whichever backend is active
    (Supabase when signed in, the local ledger for guests); it falls back to
    the local ledger so the function still works standalone.
    """
    df = (bet_store.frame_from_rows(rows) if rows is not None
          else bet_store.history_frame(username))
    st.markdown(
        "<div style='font-size:0.7rem;color:var(--muted,#a6a8ad);font-weight:600;"
        "letter-spacing:0.8px;margin:4px 0 2px 0'>BET BANK</div>",
        unsafe_allow_html=True,
    )
    if storage_note:
        st.caption(storage_note)
    if df.empty:
        ui_extras.empty_state("No bets recorded yet. Every Steel bet you place is banked here.",
                              key="bh_empty")
        return

    s = summarize(df)
    kind, streak = longest_streak(df)

    m = st.columns(4)
    m[0].metric("Bets banked", s["total"],
                f"{s['open']} still open" if s["open"] else None, delta_color="off")
    m[1].metric("Record", f"{s['wins']}-{s['losses']}"
                + (f"-{s['pushes']}" if s["pushes"] else ""),
                f"{s['win_rate']:.0f}% win rate" if s["settled"] else None,
                delta_color="off")
    m[2].metric("Net Steel", f"{s['net']:+.0f}",
                f"{s['roi']:+.1f}% ROI" if s["staked"] else None, delta_color="off")
    m[3].metric("Longest streak",
                f"{streak}{kind}" if kind else "—",
                f"best {s['best']:+.0f} · worst {s['worst']:+.0f}" if s["settled"] else None,
                delta_color="off")

    if s["settled"] == 0:
        st.info(
            "Nothing has settled yet, so there's no trend to chart. Game-line "
            "bets settle automatically once the game finishes."
        )
    else:
        t1, t2 = st.tabs(["📈 Running P/L", "📊 By market"])
        with t1:
            c = cumulative_pl_chart(df)
            if c is not None:
                st.caption("Cumulative Steel across settled bets, in the order they were placed. "
                           "Hover any point for the bet; drag to zoom, double-tap to reset.")
                ui_extras.show_fig(c, key="bh_pl_chart")
        with t2:
            c = pl_by_market_chart(df)
            if c is not None:
                st.caption("Net Steel won or lost per market.")
                ui_extras.show_fig(c, key="bh_market_chart")
            bd = market_breakdown_table(df)
            if not bd.empty:
                st.dataframe(bd, use_container_width=True, hide_index=True)

    st.markdown(
        "<div style='font-size:0.7rem;color:var(--muted,#a6a8ad);font-weight:600;"
        "letter-spacing:0.8px;margin:14px 0 2px 0'>FULL HISTORY</div>",
        unsafe_allow_html=True,
    )
    f1, f2, f3 = st.columns([2, 1.3, 1.3])
    with f1:
        q = st.text_input("Search", key="bh_q", placeholder="Team, player, market…")
    with f2:
        statuses = sorted(df["status"].dropna().unique().tolist())
        pick = st.multiselect("Status", statuses, default=[], key="bh_status",
                              placeholder="Any status")
    with f3:
        markets = sorted(df["market"].dropna().unique().tolist())
        mpick = st.multiselect("Market", markets, default=[], key="bh_market",
                               placeholder="Any market")

    view = df
    if pick:
        view = view[view["status"].isin(pick)]
    if mpick:
        view = view[view["market"].isin(mpick)]
    if q:
        ql = q.lower()
        hay = (view["label"].fillna("") + " " + view["player"].fillna("") + " "
               + view["market"].fillna("") + " " + view["away"].fillna("") + " "
               + view["home"].fillna("") + " " + view["selection"].fillna(""))
        view = view[hay.str.lower().str.contains(ql, regex=False)]

    st.caption(f"{len(view)} of {len(df)} bets")
    st.dataframe(
        _history_view(view.sort_values("placed_at", ascending=False)),
        use_container_width=True, hide_index=True,
        column_config={
            "Placed": st.column_config.DatetimeColumn("Placed", format="MMM DD, YYYY HH:mm"),
            "Settled": st.column_config.DatetimeColumn("Settled", format="MMM DD, YYYY HH:mm"),
            "Stake": st.column_config.NumberColumn("Stake", format="%.0f"),
            "Result": st.column_config.NumberColumn("Result", format="%+.0f"),
            "Line": st.column_config.NumberColumn("Line", format="%g"),
        },
    )
    st.download_button(
        "⬇ Export history (CSV)",
        _history_view(view).to_csv(index=False).encode("utf-8"),
        file_name=f"fade_machine_bets_{username}.csv",
        mime="text/csv",
        key="bh_csv",
    )
