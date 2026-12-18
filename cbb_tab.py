"""College Hoops tab: today's board, MACHINE Power Ratings, team lookup and the
March Madness cheat sheet. Data and model live in cbb_data.py; the edges the
cheat sheet flags live in cbb_edges.py (that's the file to keep tuning).
"""
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import cbb_data as cd
import app_settings
import auth_store
import cbb_board
import cbb_edges
import cbb_value
import ui_extras


class _noop:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _rec(w, l, p=0):
    return f"{int(w)}-{int(l)}" + (f"-{int(p)}" if p else "")


def _ranks(r):
    winpct = r["wins"] / r["games"].where(r["games"] > 0, 1)
    rank = lambda s, asc=False: dict(zip(r["team_id"], s.rank(ascending=asc, method="min").astype(int)))
    return {"net": rank(r["net"]), "off": rank(r["off"]), "def": rank(r["def"]),
            "sos": rank(r["sos"]), "winpct": rank(winpct)}


def _with_flags(r):
    ranks = _ranks(r)
    r = r.copy()
    flags = [cbb_edges.team_flags(row, ranks) for row in r.to_dict("records")]
    r["edges"] = [", ".join(("✅ " if t == "edge" else "🚫 ") + n for n, t, _ in f) for f in flags]
    r["off_rank"] = r["team_id"].map(ranks["off"])
    r["def_rank"] = r["team_id"].map(ranks["def"])
    return r


def _ratings_table(r):
    return pd.DataFrame({
        "Rk": r["rank"],
        "Team": r["team"],
        "W-L": [_rec(w, l) for w, l in zip(r["wins"], r["losses"])],
        "Net": r["net"].round(1),
        "Off (rk)": [f"{o:+.1f} ({k})" for o, k in zip(r["off"], r["off_rank"])],
        "Def (rk)": [f"{d:+.1f} ({k})" for d, k in zip(r["def"], r["def_rank"])],
        "SOS": r["sos"],
        "ATS": [_rec(w, l, p) for w, l, p in zip(r["ats_w"], r["ats_l"], r["ats_p"])],
        "O/U": [_rec(o, u) for o, u in zip(r["over"], r["under"])],
        "Last 10": [_rec(w, n - w) for w, n in zip(r["last10_w"], r["last10_n"])],
        "Edges": r["edges"],
    })


# ---- Sections --------------------------------------------------------------
def _board(games, ratings, model):
    day = st.date_input("Games on", value=datetime.now(cd.ET).date(), key="cbb_day")
    day_games = games[games["date"].dt.tz_convert(cd.ET).dt.date == day] if not games.empty else games
    if day_games.empty:
        st.info("No D1 games found for that date.")
        return
    only_edges = st.checkbox("Only games where the model disagrees with the line by 3+", key="cbb_only_edges")
    rows = []
    for g in day_games.to_dict("records"):
        p = cd.project(g, ratings, model)
        line = "" if g["home_spread"] is None or pd.isna(g["home_spread"]) else f"{g['home_abbr']} {g['home_spread']:+g}"
        row = {
            "Tip (ET)": g["date"].tz_convert(cd.ET).strftime("%-I:%M %p"),
            "Matchup": f"{'#' + str(g['away_rank']) + ' ' if g['away_rank'] and g['away_rank'] <= 25 else ''}{g['away']} "
                       f"{'vs' if g['neutral'] else '@'} "
                       f"{'#' + str(g['home_rank']) + ' ' if g['home_rank'] and g['home_rank'] <= 25 else ''}{g['home']}",
            "Status": g["status"],
            "Line": line,
            "Total": g["total_line"],
            "MACHINE": "" if not p else f"{g['home_abbr']} {-p['margin']:+.1f}",
            "Home win %": None if not p else round(100 * p["home_wp"]),
            "Proj total": None if not p else round(p["total"], 1),
            "Spread edge": None if not p or "spread_edge" not in p else round(p["spread_edge"], 1),
            "Total edge": None if not p or "total_edge" not in p else round(p["total_edge"], 1),
            "Small sample": bool(p and p["thin"]),
        }
        if g["completed"]:
            row["Status"] = f"F {int(g['away_score'])}-{int(g['home_score'])}"
        rows.append(row)
    df = pd.DataFrame(rows)
    if only_edges:
        df = df[(df["Spread edge"].abs() >= 3) | (df["Total edge"].abs() >= 3)]
    ui_extras.grid(df, key="cbb_board_grid", height=min(560, 60 + 42 * max(len(df), 1)), pin=["Matchup"])
    st.caption("MACHINE is the model's fair line for the home side. Spread edge > 0 means the model likes "
               "the home team more than the market; < 0 the road team. Total edge > 0 leans over. "
               "Lines are ESPN's posted numbers. Small sample = a team has fewer than "
               f"{cd.MIN_GAMES} games, so trust it less.")


def _ratings_map(r, q=""):
    """Every rated team placed by offense (x) vs defense (y); up-and-right is
    better on both ends. Colour = Net, so the elite cluster glows red."""
    hit = r["team"].str.contains(q, case=False, na=False) if q else pd.Series(False, index=r.index)
    rec = [_rec(w, l) for w, l in zip(r["wins"], r["losses"])]
    fig = go.Figure(go.Scatter(
        x=r["off"], y=r["def"], mode="markers",
        marker=dict(size=[13 if h else 7 for h in hit], color=r["net"],
                    colorscale=[[0, "#5c5e63"], [0.55, "#8a1c14"], [1, ui_extras.RED]],
                    line=dict(color=[ui_extras.INK if h else "rgba(0,0,0,0)" for h in hit], width=2),
                    colorbar=dict(title=dict(text="Net", font=dict(color=ui_extras.MUTED)),
                                  thickness=10, tickfont=dict(color=ui_extras.MUTED))),
        customdata=list(zip(r["team"], r["rank"], rec, r["net"])),
        hovertemplate=("<b>#%{customdata[1]} %{customdata[0]}</b> (%{customdata[2]})<br>"
                       "Off %{x:+.1f} · Def %{y:+.1f}<br>Net %{customdata[3]:+.1f}<extra></extra>"),
    ))
    fig.add_hline(y=0, line=dict(color=ui_extras.GRID, dash="dot"))
    fig.add_vline(x=0, line=dict(color=ui_extras.GRID, dash="dot"))
    # Name the searched teams only when it's a short list, so labels don't pile up.
    for _, t in (r[hit] if hit.sum() <= 3 else r.iloc[0:0]).iterrows():
        fig.add_annotation(x=t["off"], y=t["def"], text=t["team"], showarrow=True, arrowcolor=ui_extras.INK,
                           font=dict(color=ui_extras.INK, size=12), ax=0, ay=-28)
    fig.update_xaxes(title="Offense (pts vs avg)")
    fig.update_yaxes(title="Defense (pts vs avg)")
    return ui_extras.style_fig(fig, height=420)


def _ratings(r):
    q = st.text_input("Find a team", key="cbb_find")
    view = r[r["team"].str.contains(q, case=False, na=False)] if q else r
    with st.expander("🗺️ Team map: offense vs defense", expanded=True):
        st.caption("Each dot is a team. Up-and-right is good at both ends. Hover for details, "
                   "drag to zoom, double-tap to reset. Teams you search for are outlined.")
        ui_extras.show_fig(_ratings_map(r, q), key="cbb_ratings_map")
    st.caption("Tap a column header to sort; use its menu to filter.")
    ui_extras.grid(_ratings_table(view), key="cbb_ratings_grid", height=600, pin=["Rk", "Team"])
    st.caption("Net = points better than an average D1 team on a neutral floor (Off + Def). "
               "SOS = opponents' average Net. Built only from this season's scores.")


def _team(games, r):
    team = st.selectbox("Team", r["team"].tolist(), key="cbb_team")
    t = r[r["team"] == team].iloc[0]
    c = st.columns(4)
    c[0].metric("MACHINE rank", f"#{t['rank']}", f"Net {t['net']:+.1f}")
    c[1].metric("Record", _rec(t["wins"], t["losses"]), f"Last 10: {_rec(t['last10_w'], t['last10_n'] - t['last10_w'])}")
    c[2].metric("ATS", _rec(t["ats_w"], t["ats_l"], t["ats_p"]),
                f"Fav {_rec(t['fav_ats_w'], t['fav_ats_l'])} · Dog {_rec(t['dog_ats_w'], t['dog_ats_l'])}")
    c[3].metric("O/U", _rec(t["over"], t["under"]), f"Close games {_rec(t['close_w'], t['close_n'] - t['close_w'])}")
    if t["edges"]:
        st.markdown(f"**Edges:** {t['edges']}")
    tid = t["team_id"]
    mine = games[((games["home_id"] == tid) | (games["away_id"] == tid)) & games["completed"]]
    log = []
    for g in mine.iloc[::-1].to_dict("records"):
        home = g["home_id"] == tid
        pts, opp = (g["home_score"], g["away_score"]) if home else (g["away_score"], g["home_score"])
        spread = None if g["home_spread"] is None or pd.isna(g["home_spread"]) else (g["home_spread"] if home else -g["home_spread"])
        ats = "" if spread is None else ("W" if pts - opp + spread > 0 else "L" if pts - opp + spread < 0 else "P")
        log.append({
            "Date": g["date"].tz_convert(cd.ET).strftime("%b %-d"),
            "Opponent": ("vs " if home or g["neutral"] else "@ ") + (g["away"] if home else g["home"]),
            "Result": f"{'W' if pts > opp else 'L'} {int(pts)}-{int(opp)}",
            "Line": "" if spread is None else f"{spread:+g}",
            "ATS": ats,
            "Total": g["total_line"],
        })
    st.dataframe(pd.DataFrame(log), hide_index=True, width="stretch")


def _matchup(r, model, key):
    names = r["team"].tolist()
    c = st.columns(2)
    a = c[0].selectbox("Team A", names, index=0, key=f"{key}_a")
    b = c[1].selectbox("Team B", names, index=min(1, len(names) - 1), key=f"{key}_b")
    if a == b:
        return
    ta, tb = r[r["team"] == a].iloc[0], r[r["team"] == b].iloc[0]
    p = cd.project({"home_id": ta["team_id"], "away_id": tb["team_id"], "neutral": True,
                    "home_spread": None, "total_line": None}, r, model)
    if not p:
        return
    fav, dog = (a, b) if p["margin"] >= 0 else (b, a)
    st.markdown(f"**Neutral floor:** {fav} by {abs(p['margin']):.1f} · "
                f"{a} win {100 * p['home_wp']:.0f}% · projected {p['home_pts']:.0f}-{p['away_pts']:.0f} "
                f"(total {p['total']:.1f})")


def _march(games, r, model):
    tourney = games[games["tournament"]] if not games.empty else games
    if not tourney.empty:
        st.markdown("#### NCAA Tournament games")
        rows = []
        for g in tourney.to_dict("records"):
            p = cd.project(g, r, model)
            fav = g["home"] if p and p["margin"] >= 0 else g["away"]
            rows.append({
                "Round": g["notes"].split(" - ")[-1] if g["notes"] else "",
                "Matchup": f"{g['away']} vs {g['home']}",
                "MACHINE pick": fav if p else "",
                "Win %": None if not p else round(100 * max(p["home_wp"], 1 - p["home_wp"])),
                "Line": "" if g["home_spread"] is None or pd.isna(g["home_spread"]) else f"{g['home_abbr']} {g['home_spread']:+g}",
                "Spread edge": None if not p or "spread_edge" not in p else round(p["spread_edge"], 1),
                "Result": f"{int(g['away_score'])}-{int(g['home_score'])}" if g["completed"] else g["status"],
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.info("The bracket lands on Selection Sunday. Until then this is Bracket Watch: the top 68 "
                "by MACHINE rating with every edge flagged, so the cheat sheet is ready the moment "
                "seeds drop.")

    st.markdown("#### Cheat sheet: top 68")
    top = r.head(68)
    sheet = _ratings_table(top)
    ui_extras.grid(sheet, key="cbb_cheat_grid", height=500, pin=["Rk", "Team"])
    st.download_button("Download cheat sheet (CSV)", sheet.to_csv(index=False),
                       file_name=f"fade_machine_cheat_sheet_{datetime.now(cd.ET):%Y%m%d}.csv",
                       mime="text/csv", key="cbb_csv")

    st.markdown("#### Edge legend")
    for e in cbb_edges.EDGES:
        st.markdown(f"{'✅' if e['tone'] == 'edge' else '🚫'} **{e['name']}**: {e['why']}")

    st.markdown("#### Head-to-head")
    _matchup(r, model, "cbb_h2h")


# ---- Entry -----------------------------------------------------------------
def _season_data():
    """(games, ratings, model) for the sections that need the whole season.
    Built once per session view and only when such a section is open: the
    Machine Model page reads its picks from Supabase and needs none of it."""
    if "_cbb_season" in st.session_state.get("_cbb_run", {}):
        return st.session_state["_cbb_run"]["_cbb_season"]
    season = cd.season_for()
    first = not st.session_state.get("cbb_loaded_once")
    slot = st.empty()
    if first:   # branded loader on the first load of the session only
        with slot.container():
            ui_extras.lottie("loader", height=90, key="cbb_loader")
            st.markdown("<div style='text-align:center;color:#a6a8ad'>Loading the college basketball "
                        "season…</div>", unsafe_allow_html=True)
    with st.spinner("Loading the college basketball season…") if not first else _noop():
        games, failed = cd.load_season(season)
    slot.empty()
    st.session_state["cbb_loaded_once"] = True
    if games.empty:
        st.info("College basketball data isn't reachable right now (ESPN scoreboard). Nothing is shown "
                "rather than sample numbers. Try again shortly.")
        return None
    if failed:
        st.caption(f"{failed} day(s) of the schedule didn't load and will retry on the next refresh.")
    ratings, model = cd.fit_ratings(games)
    done = int(games["completed"].sum())
    st.caption(f"{season - 1}-{str(season)[-2:]} season · {done:,} completed D1 games · "
               f"{len(ratings)} rated teams · refreshes every 30 min")
    if not ratings.empty and done < 600:
        st.warning("Early season: ratings are built from only a few games per team and pulled toward "
                   "average on purpose. Treat edges as a watchlist until teams have 8-10 games.")
    if not ratings.empty:
        ratings = _with_flags(ratings)
    out = (games, ratings, model)
    st.session_state.setdefault("_cbb_run", {})["_cbb_season"] = out
    return out


def render_cbb_tab():
    app_settings.apply()   # admin Master Settings drive the checklist, Top 3 and lookahead
    st.session_state["_cbb_run"] = {}   # per-run memo for _season_data
    # on_change="rerun" + .open: only the section being viewed is built on each
    # rerun. The Machine Model opens first and loads no season data at all.
    model_board, board, value, power, team, march = st.tabs(
        ["🎯 Machine Model", "📅 Board", "💰 CBB Value", "📊 Power Ratings", "🔎 Team", "🏆 March Madness"],
        key="cbb_sections", on_change="rerun")
    if model_board.open:
        with model_board:
            cbb_board.render_board()
            with st.expander("✅ The MACHINE MODEL checklist"):
                cbb_value.render_checklist()
            if auth_store.is_admin():
                st.divider()
                data = _season_data()
                if data and not data[1].empty:
                    days, source = cbb_value.lookahead(*data)
                    cbb_board.render_lookahead(days, cbb_value.STATS_SOURCES.get(source))
    for tab, fn in ((board, "board"), (value, "value"), (power, "power"), (team, "team"), (march, "march")):
        if not tab.open:
            continue
        with tab:
            data = _season_data()
            if not data:
                continue
            games, ratings, model = data
            if ratings.empty and fn != "board":
                st.info("No completed games yet this season, so there are no ratings.")
                continue
            if fn == "board":
                _board(games, ratings, model)
            elif fn == "value":
                cbb_value.render_value(games, ratings, model)
            elif fn == "power":
                _ratings(ratings)
            elif fn == "team":
                _team(games, ratings)
            else:
                _march(games, ratings, model)
