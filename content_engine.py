"""Content engine for FADE MACHINE.
Turns raw sample datasets (ATS trends, fantasy projections) into computed
insights: leaderboards, movers, and dynamically generated headlines — so
Trends/Headlines/the dashboard strip show real derived content instead of
static placeholder text.
"""
import json
import os
import pandas as pd

ATS_PATH = "ats_trends.json"


def load_ats_trends():
    paths = [ATS_PATH, os.path.join(os.path.dirname(__file__), ATS_PATH)]
    for p in paths:
        if os.path.exists(p):
            with open(p, "r") as f:
                return json.load(f)
    return {"seasons": [], "divisions": [], "records": []}


def ats_dataframe(data=None):
    data = data or load_ats_trends()
    df = pd.DataFrame(data.get("records", []))
    if df.empty:
        return df
    df["games"] = df["ats_wins"] + df["ats_losses"] + df["ats_pushes"]
    return df


def build_ats_trends_from_rows(teams_rows, ats_rows):
    """Aggregate raw ats_results view rows (one row per game) into one row
    per team per season — the same shape load_ats_trends() returns from the
    sample JSON, so both sources are interchangeable for aggregate_ats().
    Only games with a computed verdict (covering_team or push) count;
    undecided games (no result/spread_line yet) are excluded, not guessed.
    """
    if not teams_rows or not ats_rows:
        return {"seasons": [], "divisions": [], "records": []}

    team_info = {t["team_id"]: t for t in teams_rows}
    df = pd.DataFrame(ats_rows)
    decided = df[df["push"].notna()].copy()
    if decided.empty:
        return {"seasons": [], "divisions": [], "records": []}

    long_rows = []
    for _, g in decided.iterrows():
        for team, is_home in ((g["home_team"], True), (g["away_team"], False)):
            if g["push"]:
                outcome = "push"
            elif g["covering_team"] == team:
                outcome = "win"
            else:
                outcome = "loss"
            long_rows.append({"team": team, "season": g["season"], "is_home": is_home, "outcome": outcome})
    long_df = pd.DataFrame(long_rows)

    records = []
    for (team, season), grp in long_df.groupby(["team", "season"]):
        info = team_info.get(team, {})
        home, away = grp[grp["is_home"]], grp[~grp["is_home"]]
        wins, losses, pushes = (grp["outcome"] == "win").sum(), (grp["outcome"] == "loss").sum(), (grp["outcome"] == "push").sum()
        games = int(wins + losses + pushes)
        records.append({
            "team": team,
            "team_name": info.get("name", team),
            "division": info.get("division", "Unknown"),
            "season": int(season),
            "ats_wins": int(wins),
            "ats_losses": int(losses),
            "ats_pushes": int(pushes),
            "home_ats_wins": int((home["outcome"] == "win").sum()),
            "home_ats_losses": int((home["outcome"] == "loss").sum()),
            "away_ats_wins": int((away["outcome"] == "win").sum()),
            "away_ats_losses": int((away["outcome"] == "loss").sum()),
            "cover_pct": round(int(wins) / games, 3) if games else 0.0,
        })

    seasons = sorted(long_df["season"].unique().tolist())
    divisions = sorted({team_info.get(t, {}).get("division", "Unknown") for t in long_df["team"].unique()})
    return {"seasons": seasons, "divisions": divisions, "records": records}


def aggregate_ats(df, seasons=None, divisions=None, teams=None):
    """Aggregate ATS records across the selected seasons for each team."""
    if df.empty:
        return pd.DataFrame()
    filtered = df.copy()
    if seasons:
        filtered = filtered[filtered["season"].isin(seasons)]
    if divisions:
        filtered = filtered[filtered["division"].isin(divisions)]
    if teams:
        filtered = filtered[filtered["team"].isin(teams)]
    if filtered.empty:
        return pd.DataFrame()
    grouped = filtered.groupby(["team", "team_name", "division"], as_index=False).agg(
        ats_wins=("ats_wins", "sum"),
        ats_losses=("ats_losses", "sum"),
        ats_pushes=("ats_pushes", "sum"),
        home_ats_wins=("home_ats_wins", "sum"),
        home_ats_losses=("home_ats_losses", "sum"),
        away_ats_wins=("away_ats_wins", "sum"),
        away_ats_losses=("away_ats_losses", "sum"),
    )
    grouped["games"] = grouped["ats_wins"] + grouped["ats_losses"] + grouped["ats_pushes"]
    grouped["cover_pct"] = (grouped["ats_wins"] / grouped["games"].replace(0, 1)).round(3)
    grouped["record"] = grouped["ats_wins"].astype(str) + "-" + grouped["ats_losses"].astype(str) + "-" + grouped["ats_pushes"].astype(str)
    grouped = grouped.sort_values("cover_pct", ascending=False).reset_index(drop=True)
    return grouped


def best_worst_ats(agg_df, n=5):
    if agg_df.empty:
        return [], []
    best = agg_df.sort_values("cover_pct", ascending=False).head(n).to_dict("records")
    worst = agg_df.sort_values("cover_pct", ascending=True).head(n).to_dict("records")
    return best, worst
