"""Model Board: durable, graded records of the MACHINE MODEL's CBB picks.

Two records, both in Supabase and both locked at the price first seen:

  model_plays   every game that passes the checklist (CBB Value, default rules)
  machine_top3  the 3 best-edge games each day, chosen once at TOP3_LOCK_HOUR
                ET and never changed: the "MACHINE bets 1 unit on each" tally

Rows are written by the CBB Value view when someone opens it and by the daily
job (scripts/daily_model_check.py, run by GitHub Actions), whichever is first.
They're graded from ESPN final scores. Records are flat 1 unit per pick.

If the viewer is signed in and has imported Juice Reel bets (real_bets.py),
picks they actually bet are marked.
"""
import json
import re
from datetime import datetime

import pandas as pd
import streamlit as st

import auth_store
import cbb_data as cd
from bet_slips import fmt_odds, implied_prob_to_american

RULES_BASE = "v5"      # bump when cbb_value.RULES change in a way that matters (v2: lane + value are gates; v3: weighted check points; v4: win % blended with the market; v5: Underdog Edge)
RULES_VERSION = RULES_BASE
TOP3_LOCK_HOUR = 10    # ET: the day's Top 3 is chosen at the first check after this
TOP_N = 3
TABLES = ("model_plays", "machine_top3")
PAUSED = False         # Master Settings: stop logging plays / locking the Top 3
DOG_BET = "mix"        # Master Settings: how underdogs are bet, one of BET_TYPES
DOG_SPREAD_SHARE = 0.75   # Master Settings: the mix's share of each unit on the spread (rest on the moneyline)
# The three bet models for underdogs. The mix is the #1 model: in the strategy
# review's backtest 70-80% on the spread was near the best return per unit of
# swing in every sample (docs/model-review-2-2026-12-18.md).
BET_TYPES = {"mix": "Mix: spread + moneyline", "spread": "Spread only", "moneyline": "Moneyline only"}
EDGE_SINCE = 5         # Underdog Edge started with rules v5: the live model records count picks from here

# Underdog Edge backtest (docs/model-review-2-2026-12-18.md): every D1 game
# 13 Nov - 16 Dec 2026 that would have qualified, at DraftKings closing prices.
# Real results, always shown labelled as a backtest.
BACKTEST = {"picks": 85, "span": "Nov 13 – Dec 16", "rows": (
    # bet type, label, W-L (bets that made / lost money), units, ROI %, worst drop (u), longest losing run
    ("mix", "75/25 mix", "56-29", 23.29, 27.4, 3.5, 3),
    ("spread", "Spread only", "56-29", 21.68, 25.5, 3.5, 3),
    ("moneyline", "Moneyline only", "38-47", 28.15, 33.1, 6.4, 5))}


def mix_name(share=None):
    """'75/25 mix': the spread / moneyline split of the mix model."""
    s = DOG_SPREAD_SHARE if share is None else share
    return f"{round(100 * s)}/{100 - round(100 * s)} mix"


def bet_label(kind=None):
    kind = DOG_BET if kind is None else kind
    if kind == "mix":
        s = round(100 * DOG_SPREAD_SHARE)
        return f"{mix_name()}: {s}% spread, {100 - s}% moneyline"
    return BET_TYPES.get(kind, kind)


def rules_num(version):
    """5 for 'v5' or 'v5-2026-12-18T10:00'; 0 if unreadable."""
    m = re.match(r"v(\d+)", str(version or ""))
    return int(m.group(1)) if m else 0


def edge_picks(df):
    """Only the picks made under Underdog Edge (rules v5 or later)."""
    if df is None or df.empty or "rules_version" not in df:
        return df.iloc[0:0] if df is not None else df
    return df[df["rules_version"].map(rules_num) >= EDGE_SINCE]
SPLIT_COLUMNS = ("spread_line", "spread_odds", "ml_stake", "spread_stake")   # db/split_bets.sql


# ---- Storage ---------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _anon_client(url, key):
    """A client that never carries a user session, so writes don't depend on
    who happens to be viewing."""
    from supabase import create_client
    return create_client(url, key)


def _client():
    try:
        url, key = st.secrets.get("SUPABASE_URL"), st.secrets.get("SUPABASE_ANON_KEY")
    except Exception:
        return None
    if not (url and key):
        return None
    try:
        return _anon_client(url, key)
    except Exception:
        return None


def _missing_table(exc, table):
    msg = str(exc)
    return table in msg and ("does not exist" in msg or "schema cache" in msg)


def _payout(odds):
    """Profit per 1 unit staked at American odds."""
    return odds / 100 if odds > 0 else 100 / abs(odds)


def bet_plan(ml, spread=None, spread_odds=None, stake=1.0, mode=None):
    """How a pick's 1-unit stake is bet.

    Favourites: all of it on the moneyline.
    Underdogs, by `mode` (DOG_BET unless given), when a spread is posted:
      "mix": DOG_SPREAD_SHARE of it on the spread, the rest on the moneyline.
      At 75/25 a dog that loses but covers still makes money (0.75 x spread
      payout - 0.25), an outright win pays both legs, no cover loses the unit.
      "spread": all of it on the spread.
      "moneyline": all of it on the moneyline.
    With no spread posted, underdogs go on the moneyline.
    """
    mode = DOG_BET if mode is None else mode
    if ml < 0 or mode == "moneyline" or spread is None or spread_odds is None:
        # No split, but the pick side's spread is still saved so the pick can be
        # graded against the spread too (spread_stake 0 means it isn't bet).
        return {"ml_stake": stake, "spread_stake": 0.0,
                "spread_line": None if spread is None else float(spread),
                "spread_odds": None if spread_odds is None else int(spread_odds)}
    if mode == "spread":
        return {"ml_stake": 0.0, "spread_stake": stake,
                "spread_line": float(spread), "spread_odds": int(spread_odds)}
    y = round(stake * min(1.0, max(0.0, float(DOG_SPREAD_SHARE))), 3)
    return {"ml_stake": round(stake - y, 3), "spread_stake": y,
            "spread_line": float(spread), "spread_odds": int(spread_odds)}


def play_row(r):
    g, p = r["game"], r["pick"]
    tip = g["date"]
    return {
        "id": f"{g['id']}-{p['side']}",
        "game_id": str(g["id"]),
        "game_date": tip.tz_convert(cd.ET).date().isoformat(),
        "tip_time": tip.isoformat(),
        "home": g["home"], "away": g["away"], "neutral": bool(g["neutral"]),
        "side": p["side"], "team": g[p["side"]], "ml": int(p["ml"]),
        "model_wp": None if p["wp"] is None else round(float(p["wp"]), 4),
        "fair_ml": None if p["wp"] is None else int(implied_prob_to_american(p["wp"])),
        "value_pts": None if p["value"] is None else round(float(p["value"]), 2),
        "checks_passed": int(p["passed"]), "checks_scored": int(p["scored"]),
        "checks": json.loads(json.dumps(p["checks"], default=str)),
        "rules_version": RULES_VERSION,
        **bet_plan(int(p["ml"]), p.get("spread"), p.get("spread_odds")),
    }


SPLIT_SQL_MISSING = {"flag": False}   # set when the split-bet columns aren't in the database yet


def _upsert(c, table, rows):
    """Insert without overwriting. If db/split_bets.sql hasn't been run, the
    split-bet columns don't exist yet: save the pick without them (so it's
    tracked as a plain moneyline bet) rather than losing it."""
    try:
        c.table(table).upsert(rows, on_conflict="id", ignore_duplicates=True, returning="minimal").execute()
    except Exception as e:
        msg = str(e)
        if not any(col in msg for col in SPLIT_COLUMNS):
            raise
        SPLIT_SQL_MISSING["flag"] = True
        slim = [{k: v for k, v in r.items() if k not in SPLIT_COLUMNS} for r in rows]
        c.table(table).upsert(slim, on_conflict="id", ignore_duplicates=True, returning="minimal").execute()


def log_plays(plays, throttle=True):
    """Insert new checklist plays; existing ones stay exactly as first logged.
    Returns (rows_sent, error). In the app, each game is sent at most once an
    hour per session so reruns don't hammer the database."""
    c = _client()
    if c is None or not plays or PAUSED:
        return 0, None
    rows = [play_row(r) for r in plays]
    now = datetime.now().timestamp()
    seen = st.session_state.setdefault("board_logged", {}) if throttle else {}
    rows = [r for r in rows if now - seen.get(r["id"], 0) > 3600]
    if not rows:
        return 0, None
    try:
        _upsert(c, "model_plays", rows)
    except Exception as e:
        return 0, ("The `model_plays` table isn't set up yet. Run db/model_plays.sql in Supabase."
                   if _missing_table(e, "model_plays") else f"Couldn't log plays: {str(e)[:160]}")
    for r in rows:
        seen[r["id"]] = now
    load_table.clear()
    return len(rows), None


# ---- Machine Top 3 ---------------------------------------------------------
def top3_candidates(results):
    """The day's best plays (Underdog Edge, rules v5): only games that qualify
    as checklist plays, ranked by check points, then by how far the ratings
    are above the market. Fewer than TOP_N on days with fewer plays."""
    import cbb_value as cv
    pool = [r for r in results if cv.is_play(r["pick"], cv.REQUIRE_CORE)]
    return sorted(pool, key=lambda r: (-r["pick"]["points"], -(r["pick"].get("gap") or 0)))[:TOP_N]


def has_top3(day):
    """True if the day's Top 3 is already locked (a free Supabase read)."""
    c = _client()
    if c is None:
        return False
    try:
        return bool(c.table("machine_top3").select("id").eq("game_date", day.isoformat())
                    .limit(1).execute().data)
    except Exception:
        return False


def top3_due(day, now=None):
    now = now or datetime.now(cd.ET)
    return day == now.date() and now.hour >= TOP3_LOCK_HOUR


def select_top3(results, day, force=False):
    """Lock in the day's Top 3 once. Returns (picked_count, error).
    Does nothing if the day already has picks or it's before the lock hour."""
    c = _client()
    if c is None or PAUSED or (not force and not top3_due(day)):
        return 0, None
    flag = f"top3_done_{day.isoformat()}"
    if not force:
        try:
            if st.session_state.get(flag):
                return 0, None
        except Exception:
            pass
    try:
        have = (c.table("machine_top3").select("id").eq("game_date", day.isoformat())
                .limit(1).execute().data) or []
    except Exception as e:
        return 0, ("The `machine_top3` table isn't set up yet. Run db/machine_top3.sql in Supabase."
                   if _missing_table(e, "machine_top3") else f"Couldn't read Top 3: {str(e)[:160]}")
    if have:
        _mark(flag)
        return 0, None
    picks = top3_candidates(results)
    if not picks:
        return 0, None
    rows = []
    for rank, r in enumerate(picks, 1):
        row = play_row(r)
        row.update({"id": f"{day.isoformat()}-{rank}", "rank": rank, "game_date": day.isoformat()})
        rows.append(row)
    try:
        _upsert(c, "machine_top3", rows)
    except Exception as e:
        return 0, f"Couldn't save Top 3: {str(e)[:160]}"
    _mark(flag)
    load_table.clear()
    return len(rows), None


def _mark(flag):
    try:
        st.session_state[flag] = True
    except Exception:
        pass   # outside Streamlit (the daily job) there's no session to remember it in


# ---- Load and grade --------------------------------------------------------
@st.cache_data(ttl=10 * 60, show_spinner=False)
def load_table(table):
    """(DataFrame, error) for one of TABLES."""
    c = _client()
    if c is None:
        return pd.DataFrame(), "no_supabase"
    rows, start = [], 0
    try:
        while True:
            page = (c.table(table).select("*").order("tip_time", desc=True)
                    .range(start, start + 999).execute().data) or []
            rows.extend(page)
            if len(page) < 1000:
                break
            start += 1000
    except Exception as e:
        return pd.DataFrame(), ("missing_table" if _missing_table(e, table) else str(e)[:160])
    df = pd.DataFrame(rows)
    if not df.empty:
        df["tip_time"] = pd.to_datetime(df["tip_time"], utc=True, errors="coerce")
        df["game_date"] = pd.to_datetime(df["game_date"]).dt.date
    return df, None


def _scores_for(p, g):
    """(score of the pick row's home team, score of its away team), matched by
    team name. ESPN sometimes swaps home and away at neutral sites after a pick
    is saved; matching by the home/away label then grades the wrong team."""
    by_name = {g["home"]: g["home_score"], g["away"]: g["away_score"]}
    if p["home"] in by_name and p["away"] in by_name and p["home"] != p["away"]:
        return by_name[p["home"]], by_name[p["away"]]
    return g["home_score"], g["away_score"]


def grade_pending(board, table):
    """Grade pending picks whose games have finished, from ESPN finals."""
    c = _client()
    if c is None or board.empty:
        return 0
    now = pd.Timestamp.now(tz="UTC")
    due = board[(board["status"] == "pending") & (board["tip_time"] < now - pd.Timedelta(hours=2))]
    if due.empty:
        return 0
    events, _ = cd.fetch_events(sorted(set(due["game_date"])))
    finals = cd.parse_events(events)
    if finals.empty:
        return 0
    finals = finals.drop_duplicates("id").set_index(finals["id"].astype(str))
    graded = 0
    for p in due.to_dict("records"):
        if p["game_id"] not in finals.index:
            continue
        g = finals.loc[p["game_id"]]
        if not g["completed"]:
            if g["state"] != "post":
                continue
            status = "void"   # over without a result: postponed / cancelled
        hs, as_ = _scores_for(p, g)
        if g["completed"]:
            mine, theirs = (hs, as_) if p["side"] == "home" else (as_, hs)
            status = "won" if mine > theirs else "lost" if mine < theirs else "push"
        row = {
            "status": status,
            "home_score": None if pd.isna(hs) else int(hs),
            "away_score": None if pd.isna(as_) else int(as_),
            "graded_at": now.isoformat(),
        }
        # Picks saved without a spread get DraftKings' closing spread stored
        # now, while grading: the database only lets pending picks be edited,
        # and ESPN doesn't always return lines to GitHub's servers later.
        if status != "void" and "spread_line" in p and _val(p, "spread_line") is None:
            import cbb_matchups
            got = cbb_matchups.closing_line(p["game_id"], p["side"], team=p.get("team"))
            if got:
                row["spread_line"] = float(got[0])
                row["spread_odds"] = None if got[1] is None else int(got[1])
        # Closing moneyline and spread for the line-movement report, once
        # db/closing_lines.sql has added the columns (checked on the row).
        if status != "void" and "close_ml" in p and _val(p, "close_ml") is None:
            import cbb_matchups
            cm = cbb_matchups.closing_ml(p["game_id"], p["side"], team=p.get("team"))
            cs = cbb_matchups.closing_line(p["game_id"], p["side"], team=p.get("team"))
            if cm is not None:
                row["close_ml"] = int(cm)
            if cs:
                row["close_spread"] = float(cs[0])
        try:
            res = c.table(table).update(row).eq("id", p["id"]).eq("status", "pending").execute()
            graded += 1 if res.data else 0
        except Exception:
            continue
    if graded:
        load_table.clear()
    return graded


def grade_all():
    """Grade both records. Returns {table: graded_count}."""
    out = {}
    for t in TABLES:
        df, err = load_table(t)
        out[t] = 0 if err else grade_pending(df, t)
    return out


def units(ml, status):
    """Profit for a flat 1-unit moneyline stake."""
    if status == "won":
        return ml / 100 if ml > 0 else 100 / abs(ml)
    if status == "lost":
        return -1.0
    return 0.0


def _val(r, k):
    v = r.get(k)
    return None if v is None or (isinstance(v, float) and pd.isna(v)) else v


def _margin(r):
    """The pick side's final margin, or None until graded."""
    if _val(r, "home_score") is None or _val(r, "away_score") is None:
        return None
    m = float(r["home_score"]) - float(r["away_score"])
    return m if r["side"] == "home" else -m


def pick_units(r):
    """Profit on a graded pick. Split picks add their moneyline and spread legs;
    picks without a split (favourites, older rows) are plain 1-unit moneylines."""
    status = r["status"]
    if status in ("pending", "void"):
        return 0.0
    ml_stake, sp_stake = _val(r, "ml_stake"), _val(r, "spread_stake")
    if not sp_stake or _val(r, "spread_line") is None or _val(r, "spread_odds") is None:
        return units(int(r["ml"]), status) * (float(ml_stake) if ml_stake else 1.0)
    margin = _margin(r)
    if margin is None:
        return 0.0
    ml_leg = float(ml_stake) * _payout(int(r["ml"])) if status == "won" else (
        -float(ml_stake) if status == "lost" else 0.0)
    cover = margin + float(r["spread_line"])
    sp_leg = (float(sp_stake) * _payout(int(r["spread_odds"])) if cover > 0
              else -float(sp_stake) if cover < 0 else 0.0)
    total = round(ml_leg + sp_leg, 3)
    return 0.0 if abs(total) < 0.005 else total   # stakes are rounded to 0.001u


def is_split(r):
    """True if any of the pick is on the spread (the mix or spread only)."""
    return bool(_val(r, "spread_stake")) and _val(r, "spread_line") is not None


def spread_only(r):
    return is_split(r) and not _val(r, "ml_stake")


# ---- Two ways to grade: outright and against the spread ---------------------
def ats_line(r):
    """(spread, price) for the pick side: the line saved with the pick, or for
    older picks saved without one, DraftKings' closing line from ESPN. None if
    neither exists."""
    line = _val(r, "spread_line")
    if line is not None:
        odds = _val(r, "spread_odds")
        return float(line), None if odds is None else int(odds)
    import cbb_matchups
    return cbb_matchups.closing_line(r["game_id"], r["side"], team=r.get("team"))


def two_way_frame(df):
    """Every graded pick with its moneyline result (did it win outright) and
    spread result (did it cover), each as a flat 1-unit bet."""
    done = df[df["status"].isin(["won", "lost", "push"])]
    if done.empty:
        return pd.DataFrame()
    rows = done.to_dict("records")
    need = [r for r in rows if _val(r, "spread_line") is None]
    if need:   # older picks: fetch closing lines in parallel (cached 12 hours)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(ats_line, need))
    out = []
    for r in rows:
        ml = int(r["ml"])
        got, margin = ats_line(r), _margin(r)
        ats = ats_u = None
        ml_u = units(ml, r["status"])
        mix_u = ml_u if ml < 0 else None   # the mix is for underdogs; favourites stay 1u ML
        if got and margin is not None:
            cover = margin + got[0]
            ats = "won" if cover > 0 else "lost" if cover < 0 else "push"
            if got[1] is not None:
                b = _payout(got[1])
                ats_u = b if ats == "won" else -1.0 if ats == "lost" else 0.0
                if ml > 0:   # the mix: DOG_SPREAD_SHARE on the spread, the rest on the moneyline
                    s = min(1.0, max(0.0, float(DOG_SPREAD_SHARE)))
                    mix_u = round((1 - s) * ml_u + s * ats_u, 3)
        out.append({"date": r.get("game_date"), "fav": ml < 0, "ml": r["status"], "ml_u": ml_u,
                    "mix": None if mix_u is None else ("won" if mix_u > 0.004 else
                                                       "lost" if mix_u < -0.004 else "push"),
                    "mix_u": mix_u,
                    "ats": ats, "ats_u": ats_u, "saved_line": _val(r, "spread_line") is not None,
                    "money": ("won" if pick_units(r) > 0 else "lost" if pick_units(r) < 0 else "push"),
                    "money_u": pick_units(r)})
    return pd.DataFrame(out)


# ---- Bet approaches: the same picks, bet four ways --------------------------
def approaches():
    """(name, how it bets) for each bet model, the #1 model (the mix) first."""
    s = round(100 * DOG_SPREAD_SHARE)
    return ((mix_name(), f"#1 model. Underdogs: {s}% of the unit on the spread, {100 - s}% on the moneyline, "
                         "so a cover makes money even if they lose outright. Favourites: 1u moneyline."),
            ("Spread only", "Every pick: 1u on the spread at its spread price."),
            ("Moneyline only", "Every pick: 1u on the moneyline at the locked price."),
            ("As bet", "Each pick as it was actually bet: the bet type set in Master Settings when it was made."))


def approach_for_bet(kind=None):
    """The approach-table row for a bet type (the live one by default)."""
    return {"mix": mix_name(), "spread": "Spread only", "moneyline": "Moneyline only"}.get(
        DOG_BET if kind is None else kind, mix_name())


def approach_table(tw):
    """The full-season record of every graded pick under each bet approach.
    Picks without a spread price are left out of the spread legs (counted)."""
    rows = []
    for name, how in approaches():
        if name == mix_name():
            part = tw[tw["mix_u"].notna()]
            res, u = part["mix"], part["mix_u"]
        elif name.startswith("As bet"):
            res, u = tw["money"], tw["money_u"]
        elif name.startswith("Moneyline"):
            res, u = tw["ml"], tw["ml_u"]
        else:
            part = tw[tw["ats_u"].notna()]
            res, u = part["ats"], part["ats_u"]
        n = len(u)
        rows.append({"Approach": name, "Record": _wlp(res) if n else "–",
                     "Win %": f"{(res == 'won').sum() / max(1, (res != 'push').sum()) * 100:.0f}%" if n else "–",
                     "Units": f"{u.sum():+.2f}" if n else "–",
                     "ROI": f"{u.sum() / n * 100:+.1f}%" if n else "–",
                     "Picks": n, "How it bets": how})
    return pd.DataFrame(rows).set_index("Approach")


# ---- Line movement after a pick locks ---------------------------------------
def _implied(ml):
    ml = int(ml)
    return -ml / (-ml + 100) if ml < 0 else 100 / (ml + 100)


def line_moves(df):
    """How DraftKings' closing line compares with the price each graded pick
    locked at. Moneyline: did the team's win chance implied by the price go up
    (the market moved our way)? Underdog spread bets: points gained or lost
    between the locked spread and the close. Uses the stored closing lines
    (db/closing_lines.sql), falling back to ESPN for picks without them."""
    import cbb_matchups
    done = df[df["status"].isin(["won", "lost", "push"])]
    need = [r for r in done.to_dict("records") if _val(r, "close_ml") is None]
    if need:   # fetch ESPN summaries in parallel (cached 12 hours)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda r: cbb_matchups.closing_ml(r["game_id"], r["side"], team=r.get("team")), need))
    ml_moves, sp_moves = [], []
    for r in done.to_dict("records"):
        close = _val(r, "close_ml")
        if close is None:
            close = cbb_matchups.closing_ml(r["game_id"], r["side"], team=r.get("team"))
        if close is not None:
            ml_moves.append((_implied(close) - _implied(r["ml"])) * 100)
        # Spread movement only where the spread was saved when the pick locked
        # (underdog split bets); older picks only ever had the closing spread.
        if int(r["ml"]) > 0 and _val(r, "spread_stake") and _val(r, "spread_line") is not None:
            cs = _val(r, "close_spread")
            if cs is None:
                got = cbb_matchups.closing_line(r["game_id"], r["side"], team=r.get("team"))
                cs = got[0] if got else None
            if cs is not None:
                sp_moves.append(float(r["spread_line"]) - float(cs))
    return {"n": len(done), "ml": ml_moves, "spread": sp_moves}


def line_move_lines(lm):
    """Plain-text summary of line_moves()."""
    out = []
    m = lm["ml"]
    if m:
        toward = sum(1 for x in m if x > 0.5)
        away = sum(1 for x in m if x < -0.5)
        out.append(f"Moneyline after lock: {toward} moved our way, {away} against, "
                   f"{len(m) - toward - away} flat (avg {sum(m) / len(m):+.1f} pts win chance, "
                   f"{len(m)} of {lm['n']} picks)")
    s = lm["spread"]
    if s:
        beat = sum(1 for x in s if x > 0)
        out.append(f"Underdog spreads after lock: beat the close {beat} of {len(s)}, "
                   f"avg {sum(s) / len(s):+.1f} pts")
    return out


def _wlp(res):
    w, l, p = int((res == "won").sum()), int((res == "lost").sum()), int((res == "push").sum())
    return f"{w}-{l}" + (f"-{p}" if p else "")


def two_way_table(tw):
    """Moneyline and spread records, all / favourites / underdogs."""
    rows = {}
    for label, part in (("All picks", tw), ("Favourites", tw[tw["fav"]]), ("Underdogs", tw[~tw["fav"]])):
        a = part[part["ats"].notna()]
        rows[label] = {"Moneyline": _wlp(part["ml"]), "ML units": f"{part['ml_u'].sum():+.2f}",
                       "Spread": _wlp(a["ats"]) if not a.empty else "–",
                       "Spread units": f"{a['ats_u'].dropna().sum():+.2f}" if not a.empty else "–"}
    return pd.DataFrame(rows).T


def record_lines(df):
    """The two-way record as plain text (for the daily job's log)."""
    tw = two_way_frame(df)
    if tw.empty:
        return ["no graded picks yet"]
    t = two_way_table(tw)
    out = [f"{k:<11} ML {v['Moneyline']} ({v['ML units']}u) | spread {v['Spread']} ({v['Spread units']}u)"
           for k, v in t.iterrows()]
    # The three models live, on Underdog Edge picks only (as on the page).
    etw = two_way_frame(edge_picks(df))
    if etw.empty:
        out.append("Underdog Edge models (live): no graded Underdog Edge picks yet")
    else:
        out.append("Underdog Edge models (live, 1u per pick):")
        eat = approach_table(etw)
        for i, kind in enumerate(("mix", "spread", "moneyline"), 1):
            name = approach_for_bet(kind)
            v = eat.loc[name]
            tag = "#1 " if kind == DOG_BET else ""
            out.append(f"  {tag + name:<33} {v['Record']:>7} ({v['Units']}u, ROI {v['ROI']})")
    out.append("Bet approaches (full season, all rules, 1u per pick):")
    for name, v in approach_table(tw).iterrows():
        out.append(f"  {name:<33} {v['Record']:>7} ({v['Units']}u, ROI {v['ROI']})")
    out += line_move_lines(line_moves(df))
    missing = int(tw["ats"].isna().sum())
    if missing:
        import cbb_matchups
        err, no_line = cbb_matchups.FETCH_ERRORS, cbb_matchups.NO_LINE["n"]
        out.append(f"{missing} pick(s) have no spread result"
                   + (f" ({err['n']} ESPN fetches failed, last: {err['last']})" if err["n"] else "")
                   + (f" ({no_line} ESPN summaries had no DraftKings line)" if no_line else ""))
    return out


def render_two_way(df):
    tw = two_way_frame(df)
    if tw.empty:
        return
    st.markdown("**Moneyline vs spread**")
    st.dataframe(two_way_table(tw), width="stretch")
    graded_ats = tw["ats"].notna()
    old = int((graded_ats & ~tw["saved_line"]).sum())
    st.caption("Moneyline: did the pick win outright (1u at the locked price). Spread: did the same "
               "team cover (1u at the spread price), so an underdog that loses close still counts. "
               "Each pick appears in both."
               + (f" {old} older pick{'s' if old != 1 else ''} saved without a spread use DraftKings' "
                  "closing spread." if old else "")
               + (f" {int((~graded_ats).sum())} without a posted spread are left out of the spread record."
                  if (~graded_ats).any() else ""))
    st.markdown("**Bet approaches: the same picks, bet four ways (full season)**")
    st.dataframe(approach_table(tw), width="stretch")
    st.caption("Each approach uses exactly the same picks; only how each pick is bet changes. "
               "Every pick counts as 1 unit. Win % leaves out pushes.")
    lm = line_moves(df)
    lines = line_move_lines(lm)
    if lines:
        st.markdown("**Line movement after the pick locked**")
        st.caption(" · ".join(lines) + ". Compared with DraftKings' closing line. If the market "
                   "regularly moves our way after we lock, the edge is more likely real.")


# ---- Real bets cross-check -------------------------------------------------
def _bet_keys():
    """{(ET date, team name lower)} of the signed-in user's Juice Reel
    moneyline bets, for the 'You bet it' marker."""
    if not auth_store.signed_in():
        return set()
    cached = st.session_state.get("_bet_keys_cache")
    uid = auth_store.current_user_id()
    if cached and cached[0] == uid and datetime.now().timestamp() - cached[1] < 600:
        return cached[2]
    keys = _load_bet_keys()
    st.session_state["_bet_keys_cache"] = (uid, datetime.now().timestamp(), keys)
    return keys


def _load_bet_keys():
    try:
        import real_bets
        legs = real_bets.load_from_account()
    except Exception:
        return set()
    if legs is None or legs.empty:
        return set()
    ml = legs[legs["leg_type"] == "Moneyline"].copy()
    ml["d"] = pd.to_datetime(ml["event_start_date"], utc=True, errors="coerce",
                             format="mixed").dt.tz_convert(cd.ET).dt.date
    return {(d, str(t).lower()) for d, t in zip(ml["d"], ml["bet_on"]) if pd.notna(d) and pd.notna(t)}


# ---- View ------------------------------------------------------------------
ICON = {"won": "✅ Won", "lost": "❌ Lost", "push": "➖ Push", "void": "Void", "pending": "⏳ Pending"}


def _record(df):
    df = df.copy()
    df["units"] = [pick_units(r) for r in df.to_dict("records")]
    done = df[df["status"].isin(["won", "lost", "push"])]
    # Graded by money result: an underdog mix that loses but covers still makes
    # money, so it's a win in the record (an older break-even combo was a push).
    w, l, p = int((done["units"] > 0).sum()), int((done["units"] < 0).sum()), int((done["units"] == 0).sum())
    risked = len(done)
    u = float(done["units"].sum())
    return df, {"w": int(w), "l": int(l), "p": int(p), "units": u,
                "roi": u / risked * 100 if risked else 0.0,
                "pending": int((df["status"] == "pending").sum())}


def _metrics(rec):
    m = st.columns(4)
    m[0].metric("Record", f"{rec['w']}-{rec['l']}" + (f"-{rec['p']}" if rec["p"] else ""))
    m[1].metric("Units", f"{rec['units']:+.2f}")
    m[2].metric("ROI", f"{rec['roi']:+.1f}%")
    m[3].metric("Pending", rec["pending"])


def _load_or_explain(table, sql_file):
    df, err = load_table(table)
    if err == "no_supabase":
        st.info("Needs Supabase (`SUPABASE_URL`, `SUPABASE_ANON_KEY`) to keep a record.")
    elif err == "missing_table":
        st.info(f"This table isn't set up yet. Run `{sql_file}` in the Supabase SQL editor.")
    elif err:
        st.error(f"Couldn't load: {err}")
    else:
        if grade_pending(df, table):
            df, _ = load_table(table)
        return df
    return None


# ---- Pick cards: 1 unit each, a "why" sentence and a recap ----------------
# Each phrase is what a passed check says about the matchup. Built only from
# the checks saved when the pick was made, so nothing is invented later.
CHECK_PHRASES = {
    "Schedule / fatigue": "a rest edge",
    "Motivation": "an opponent letdown, road-trip or lookahead spot",
    "Free throws": "a free-throw edge",
    "Rebounding": "a rebounding edge",
    "Guards / turnovers": "a turnover edge",
    "Ratings lag": "season-only ratings agreeing",
}


def _checks(r):
    checks = r.get("checks") or []
    if isinstance(checks, str):
        try:
            checks = json.loads(checks)
        except ValueError:
            checks = []
    # Picks saved before the numpy-bool fix stored some results as "True"/"False" text.
    fixed = []
    for c in checks:
        v = c.get("passed")
        if isinstance(v, str):
            v = {"true": True, "false": False}.get(v.strip().lower())
        fixed.append({**c, "passed": v})
    return fixed


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _to_win(ml):
    return ml / 100 if ml > 0 else 100 / abs(ml)


def reason_sentence(r):
    """One sentence on why the model picked this side, from the saved numbers."""
    ml, team = int(r["ml"]), r["team"]
    implied = 100 / (ml + 100) if ml > 0 else abs(ml) / (abs(ml) + 100)
    phrases = []
    for c in _checks(r):
        if c.get("passed") is not True:
            continue
        name = c.get("name")
        if name == "Shooting profile":
            phrases.append("steadier inside scoring" if ml < 0 else "3-point variance for the upset")
        elif name in CHECK_PHRASES:
            phrases.append(CHECK_PHRASES[name])
    backed = f", backed by {_join(phrases)}" if phrases else ""
    if r.get("model_wp") is None or pd.isna(r.get("model_wp")):
        return f"{team} at {fmt_odds(ml)} scored {checks_text(r)}{backed}."
    wp = float(r["model_wp"]) * 100
    fair = f" (fair {fmt_odds(int(r['fair_ml']))})" if r.get("fair_ml") is not None and not pd.isna(r.get("fair_ml")) else ""
    value = r.get("value_pts")
    edge = f", a {float(value):+.1f}-point edge" if value is not None and not pd.isna(value) else ""
    return (f"The model makes {team} a {wp:.1f}% winner{fair} against a {fmt_odds(ml)} price "
            f"that implies {implied * 100:.1f}%{edge}{backed}.")


def recap_sentence(r):
    """One-sentence recap of a finished game, from the final score. None until graded."""
    status = r["status"]
    if status == "pending":
        return None
    if status == "void":
        return "The game was postponed or cancelled, so the play is void and no units moved."
    if r.get("home_score") is None or pd.isna(r.get("home_score")):
        return None
    home = r["side"] == "home"
    mine, theirs = ((int(r["home_score"]), int(r["away_score"])) if home
                    else (int(r["away_score"]), int(r["home_score"])))
    opp = r["away"] if home else r["home"]
    ml = int(r["ml"])
    role = "favourite" if ml < 0 else "underdog"
    wp = ("" if r.get("model_wp") is None or pd.isna(r.get("model_wp"))
          else f" (the model gave them {float(r['model_wp']) * 100:.0f}%)")
    u = pick_units(r)
    if spread_only(r):
        line = f"{float(r['spread_line']):+g}"
        cover = (mine - theirs) + float(r["spread_line"])
        verdict = "covered" if cover > 0 else "pushed on" if cover == 0 else "didn't cover"
        return (f"{r['team']} {'beat' if mine > theirs else 'lost to'} {opp} {mine}-{theirs} and {verdict} "
                f"{line}: the 1-unit spread bet {u:+.2f} units.")
    if is_split(r):
        line = f"{float(r['spread_line']):+g}"
        if status == "won":
            return (f"{r['team']} beat {opp} {mine}-{theirs} outright as a {fmt_odds(ml)} underdog{wp}, "
                    f"so both the moneyline and the {line} spread won: {u:+.2f} units.")
        cover = (mine - theirs) + float(r["spread_line"])
        if cover > 0:
            return (f"{r['team']} lost {mine}-{theirs} to {opp} but covered {line}, so the spread leg "
                    f"won and the moneyline leg lost: "
                    + ("break-even (0.00 units)." if u == 0 else f"{u:+.2f} units."))
        if cover == 0:
            return (f"{r['team']} lost {mine}-{theirs} to {opp}, a push on {line}, so only the "
                    f"moneyline part lost: {u:+.2f} units.")
        return (f"{r['team']} lost {mine}-{theirs} to {opp} and didn't cover {line}, so both "
                f"legs lost: {u:+.2f} units.")
    if status == "won":
        return (f"{r['team']} beat {opp} {mine}-{theirs} as a {fmt_odds(ml)} {role}{wp}, "
                f"so the 1-unit play won {u:+.2f} units.")
    if status == "lost":
        return (f"{r['team']} lost {mine}-{theirs} to {opp} as a {fmt_odds(ml)} {role}{wp}, "
                f"so the 1-unit play lost {abs(u):.2f} unit.")
    return f"{r['team']} and {opp} finished level {mine}-{theirs}, so the play pushed and no units moved."


def bet_line(r):
    """Plain-English bet for a pick: what to stake where, and what each result pays."""
    ml = int(r["ml"])
    if not is_split(r):
        return f"1 unit on the {fmt_odds(ml)} moneyline (wins {_payout(ml):.2f}u)."
    if spread_only(r):
        so = int(r["spread_odds"])
        return (f"1 unit on {float(r['spread_line']):+g} ({fmt_odds(so)}), wins {_payout(so):.2f}u if they cover.")
    x, y = float(r["ml_stake"]), float(r["spread_stake"])
    line, so = float(r["spread_line"]), int(r["spread_odds"])
    win = x * _payout(ml) + y * _payout(so)
    cover_only = y * _payout(so) - x
    x2 = round(x, 2)    # shown so the two parts add up to exactly 1.00u
    middle = "break-even" if abs(cover_only) < 0.005 else f"{cover_only:+.2f}u".replace("-", "−")
    return (f"{x2:.2f}u on the {fmt_odds(ml)} moneyline + {1 - x2:.2f}u on {line:+g} ({fmt_odds(so)}). "
            f"Wins outright: {win:+.2f}u · loses but covers: {middle} · doesn't cover: −1.00u.")


def _card_label(r, bet, with_rank):
    icon = {"won": "✅", "lost": "❌", "push": "➖", "void": "⚪", "pending": "⏳"}.get(r["status"], "")
    if r["status"] in ("won", "lost", "push"):
        icon = "✅" if r["units"] > 0 else "❌" if r["units"] < 0 else "➖"
    rank = f"#{int(r['rank'])} " if with_rank and r.get("rank") is not None else ""
    ml = int(r["ml"])
    if r["status"] == "pending":
        if spread_only(r):
            money = f"1u spread {float(r['spread_line']):+g} · wins {_payout(int(r['spread_odds'])):.2f}u"
        elif is_split(r):
            win = float(r["ml_stake"]) * _payout(ml) + float(r["spread_stake"]) * _payout(int(r["spread_odds"]))
            money = f"mix ML + {float(r['spread_line']):+g} · wins {win:.2f}u"
        else:
            money = f"1u to win {_to_win(ml):.2f}u"
    else:
        money = f"{r['units']:+.2f}u"
    you = " 💵" if bet and (r["game_date"], str(r["team"]).lower()) in bet else ""
    return f"{icon} {rank}{r['game_date']:%b %-d} · {r['team']} {fmt_odds(ml)} · {money}{you}"


def checks_text(r):
    """'6/10 pts' for picks scored with weighted checks (v3+), else the old
    'passed/scored checks' count."""
    checks = _checks(r)
    if checks and all("weight" in c for c in checks):
        counted = [c for c in checks if c.get("weight", 0) > 0 and c.get("passed") is not None]
        pts = sum(c["weight"] for c in counted if c.get("passed") is True)
        return f"{pts}/{sum(c['weight'] for c in counted)} pts"
    return f"{r['checks_passed']}/{r['checks_scored']} checks"


def render_pick_cards(df, bet, with_rank=False, limit=None):
    """One dropdown per pick: the 1-unit stake, why the model picked it and,
    once final, a one-sentence recap."""
    rows = df.to_dict("records")
    for r in rows[:limit] if limit else rows:
        with st.expander(_card_label(r, bet, with_rank)):
            st.markdown(f"**Why the model picked it:** {reason_sentence(r)}")
            recap = recap_sentence(r)
            if recap:
                st.markdown(f"**Recap:** {recap}")
            matchup = f"{r['away']} {'vs' if r.get('neutral') else '@'} {r['home']}"
            tip = r["tip_time"].tz_convert(cd.ET).strftime("%-I:%M %p ET") if pd.notna(r.get("tip_time")) else ""
            st.caption(f"{matchup} · {tip} · {checks_text(r)}")
            st.markdown(f"**The bet:** {bet_line(r)}")
            checks = _checks(r)
            if checks:
                st.caption("  ".join(
                    f"{'✅' if c.get('passed') is True else '❌' if c.get('passed') is False else '➖'} {c.get('name')}"
                    for c in checks))


def _preview_frame(results):
    """Unsaved picks shaped like board rows, so they render as the same cards."""
    rows = []
    for r in results:
        row = play_row(r)
        row.update({"status": "pending", "home_score": None, "away_score": None, "units": 0.0})
        rows.append(row)
    df = pd.DataFrame(rows)
    if not df.empty:
        df["tip_time"] = pd.to_datetime(df["tip_time"], utc=True, errors="coerce")
        df["game_date"] = pd.to_datetime(df["game_date"]).dt.date
    return df


def render_lookahead(days, source):
    """Admin-only: tomorrow's potential picks from lines already posted.
    Nothing here is saved; the public record only logs a game on its own day."""
    st.markdown("### 🔭 Tomorrow's lookahead · admin only")
    st.caption("Scores tomorrow's games that already have moneylines, so you can scope lines early. "
               "Not saved and not public: the Top 3 and the checklist record still lock on game day, "
               "at that day's prices. Lines and stats can change before then.")
    if not days:
        st.info("Team stats aren't reachable right now, so tomorrow can't be scored.")
        return
    for d, results, plays, top3, n_games in days:
        st.markdown(f"**{d:%A %b %-d}:** {n_games} games scheduled, {len(results)} with moneylines posted, "
                    f"{len(plays)} meeting the checklist right now")
        if not results:
            st.caption("No moneylines posted yet. Check back later. Books usually post most lines the day before.")
            continue
        if top3:
            st.markdown("Top 3 if it locked now")
            df = _preview_frame(top3)
            df["rank"] = range(1, len(df) + 1)
            render_pick_cards(df, set(), with_rank=True)
        top_ids = {r["game"]["id"] for r in top3}
        others = [r for r in plays if r["game"]["id"] not in top_ids]
        if others:
            st.markdown("Also meeting the checklist")
            render_pick_cards(_preview_frame(others), set())
    if source:
        st.caption(f"Stats: {source}. Lines: DraftKings via ESPN.")


def how_picks_are_chosen():
    """Plain-English rules for both boards and the bet approaches, built from
    the live settings so the text always matches what the model does."""
    import cbb_value as cv
    r = cv.RULES
    fl, dl = r["fav_lane"], r["dog_lane"]
    order = ("Rebounding", "Guards / turnovers", "Free throws", "Schedule / fatigue",
             "Shooting profile", "Motivation", "Ratings lag")
    note = {"Shooting profile": " (favourites only)", "Ratings lag": " (before mid-December only)"}
    weights = "\n".join(f"   - {n}{note.get(n, '')}: "
                        + ("not counted" if cv.weight(n) == 0 else f"{cv.weight(n)} pt{'s' if cv.weight(n) != 1 else ''}")
                        for n in order)
    return f"""
**Underdog Edge** (rules v5, from the strategy review in docs/model-review-2-2026-12-18.md)

**Checklist plays** (every game that qualifies, logged as soon as it does)
1. Price lane: underdogs +{dl[0]} to +{dl[1]}""" + (f", or favourites {fl[0]} to {fl[1]}" if r["favourites"] else
   ". Favourites aren't bet: across every game this season they lost money") + f""".
2. Ratings agree: the MACHINE power ratings (fitted on this season's scores) must give the team at
   least the market's win chance (the book's price with the vig removed){f" plus {r['min_gap_pts']:g} points" if r['min_gap_pts'] else ""}.
   Bigger gaps didn't win more, so agreement is the bar. The MACHINE win chance shown on each pick
   blends {r['model_weight'] * 100:.0f}% the efficiency projection with {100 - r['model_weight'] * 100:.0f}% the market.
3. Its passed checks must add up to at least {r['play_at']} points. Points per check:
{weights}
   With free throws and turnovers at 2 points and a 2-point bar, a play needs one of those two:
   the only checks that held up on every game this season. The price lane and ratings
   agreement are requirements, not points. Older picks were made under earlier rules (each
   pick saves its rules version).

**MACHINE Top 3** (locked once a day at the first check after {TOP3_LOCK_HOUR} AM ET)
1. Only games that qualify as checklist plays.
2. Ranked by check points, then by how far the ratings are above the market; the top {TOP_N} lock.
3. On days with fewer than {TOP_N} plays, fewer are locked.
4. Each pick is locked at the price found then and never changes.

**How each pick is bet** (the "As bet" record; set in Master Settings)
- Underdogs now: {bet_label()}.
- The three models: the **{mix_name()}** (#1: {round(100 * DOG_SPREAD_SHARE)}% of the unit on the spread, the rest on
  the moneyline, so a cover makes money even when the dog loses), **spread only** (1 unit on the
  spread) and **moneyline only** (1 unit on the moneyline). The page tracks all three on every
  pick, whichever is bet.
- Older favourite picks: 1 unit on the moneyline.

**Bet approaches table**: the same graded picks bet each way, side by side, full season:
""" + "\n".join(f"- **{n}**: {h}" for n, h in approaches()) + """

**Line movement**: the price each pick locked at compared with DraftKings' closing line. A
pick "moved our way" when the market made our side more likely to win before tip-off.
"""


def _featured(top):
    """(day, picks) for the Top 3 cards: today's if locked, else the latest day."""
    today = datetime.now(cd.ET).date()
    day = today if (top["game_date"] == today).any() else top["game_date"].max()
    return day, top[top["game_date"] == day].sort_values("rank")


def _render_pick(r, plays, bet):
    """One redesigned Top 3 card plus its 'why' drop-down."""
    import mm_ui
    checks = _checks(r)
    tip = (r["tip_time"].tz_convert(cd.ET).strftime("tips %-I:%M %p ET")
           if r["status"] == "pending" and pd.notna(r.get("tip_time")) else "")
    st.markdown(mm_ui.pick_card(r, checks, (str(r["game_id"]), r["side"]) in plays, tip),
                unsafe_allow_html=True)
    you = bet and (r["game_date"], str(r["team"]).lower()) in bet
    with st.expander("Why the model picked it" + (" · 💵 you bet it" if you else "")):
        st.markdown(reason_sentence(r))
        recap = recap_sentence(r)
        if recap:
            st.markdown(f"**Recap:** {recap}")
        if checks:
            st.markdown(mm_ui.checks_list(checks), unsafe_allow_html=True)
        st.caption(f"The bet: {bet_line(r)}")


def render_board():
    import mm_ui
    bet = _bet_keys()
    if PAUSED:
        st.warning("The Machine Model is paused by the admin: no new plays or Top 3 picks are being "
                   "made. Existing picks are still graded.")
    if SPLIT_SQL_MISSING["flag"]:
        st.warning("Underdog split bets aren't being saved yet, so picks are recorded as plain moneyline "
                   "bets. Run `db/split_bets.sql` in the Supabase SQL editor.")
    mm_ui.css()

    top = _load_or_explain("machine_top3", "db/machine_top3.sql")
    board = _load_or_explain("model_plays", "db/model_plays.sql")
    board_rec = None
    if board is not None and not board.empty:
        board, board_rec = _record(board)
    plays = set() if board is None or board.empty else set(zip(board["game_id"].astype(str), board["side"]))

    if top is not None and top.empty:
        st.info("No Top 3 picks yet. The first set locks in at the next daily check.")
    if top is not None and not top.empty:
        top, rec = _record(top)
        tw = two_way_frame(top)
        at = approach_table(tw) if not tw.empty else None
        # The live model records count only Underdog Edge picks (rules v5+);
        # earlier picks were made under other rules (favourites, other checks).
        edge = edge_picks(top)
        etw = two_way_frame(edge) if not edge.empty else pd.DataFrame()
        eat = approach_table(etw) if not etw.empty else None

        # 1. The #1 model (the live bet type, the mix by default) on Underdog Edge picks.
        name = approach_for_bet()
        row = None if eat is None else eat.loc[name]
        col = {"Moneyline only": "ml_u", "Spread only": "ats_u"}.get(name, "mix_u")
        form = ([] if etw.empty else
                [float(u) for u in etw.sort_values("date")[col].dropna().tail(10)])
        if row is not None and int(row["Picks"]):
            st.markdown(mm_ui.hero("#1 model · Top 3", row["Record"], float(row["Units"]),
                                   float(str(row["ROI"]).rstrip("%")),
                                   f"Underdog Edge · {bet_label()}", form, span="since Underdog Edge"),
                        unsafe_allow_html=True)
        else:   # no live Underdog Edge picks graded yet: show the backtest, labelled as one
            bt = {k: v for k, *v in BACKTEST["rows"]}.get(DOG_BET, BACKTEST["rows"][0][1:])
            st.markdown(mm_ui.hero(f"#1 model · {bt[0]}", bt[1], bt[2], bt[3],
                                   f"{BACKTEST['picks']} qualifying games at DraftKings closing prices · "
                                   "the live record starts with the first graded Underdog Edge pick",
                                   [], span=f"Backtest · {BACKTEST['span']}"),
                        unsafe_allow_html=True)

        mm_ui.jumpbar([("Models", "mm-models"), ("Backtest", "mm-backtest"), ("Top 3", "mm-top3"),
                       ("Recent", "mm-recent"), ("All plays", "mm-plays")])

        # 2. The three models side by side on the same Underdog Edge picks.
        mm_ui.heading("The three models", "Live · Underdog Edge Top 3 · 1u per pick", anchor="mm-models")
        live = []
        for i, (kind, how) in enumerate((("mix", f"{round(100 * DOG_SPREAD_SHARE)}% spread + "
                                                 f"{100 - round(100 * DOG_SPREAD_SHARE)}% moneyline"),
                                         ("spread", "1u on the spread"), ("moneyline", "1u on the moneyline")), 1):
            nm = approach_for_bet(kind)
            v = None if eat is None else eat.loc[nm]
            has = v is not None and int(v["Picks"])
            live.append({"rank": i, "top": kind == DOG_BET, "name": nm, "how": how, "stats": [
                ("Record", v["Record"] if has else "0-0", None),
                ("Hit rate", v["Win %"] if has else "–", None),
                ("Units", None, float(v["Units"]) if has else 0.0),
                ("ROI", v["ROI"] if has else "–", None)]})
        st.markdown(mm_ui.model_table(live), unsafe_allow_html=True)
        if eat is None:
            st.caption("No Underdog Edge picks graded yet. These fill in as picks are graded; the backtest "
                       "below shows how the three models did on every qualifying game this season.")
        else:
            waiting = int(etw[~etw["fav"]]["ats_u"].isna().sum())
            if waiting:
                st.caption(f"{waiting} pick{'s' if waiting != 1 else ''} without a spread price yet "
                           "are left out of the spread and mix records.")

        # 3. The backtest the strategy came from, labelled as such.
        mm_ui.heading("Backtest", f"{BACKTEST['picks']} qualifying games · {BACKTEST['span']}", anchor="mm-backtest")
        st.markdown(mm_ui.model_table([
            {"rank": i, "top": kind == "mix", "name": label,
             "how": {"mix": "75% spread + 25% moneyline", "spread": "1u on the spread",
                     "moneyline": "1u on the moneyline"}[kind] + f" · longest losing run {run}",
             "stats": [("Record", wl, None), ("Units", None, u), ("ROI", f"{roi:+.1f}%", None),
                       ("Worst drop", f"−{dd:.1f}u", None)]}
            for i, (kind, label, wl, u, roi, dd, run) in enumerate(BACKTEST["rows"], 1)]), unsafe_allow_html=True)
        st.caption("Backtest, not live results: every D1 game this season that would have qualified for "
                   "Underdog Edge, at DraftKings closing prices (docs/model-review-2-2026-12-18.md). Record = "
                   "bets that made / lost money; worst drop = the biggest fall from a high. Expect live results to be lower: the filter was chosen on "
                   "this same data, and a realistic cover rate is about 55-58%.")
        # 4. Today's (or the latest) Top 3 as cards.
        day, picks = _featured(top)
        today = datetime.now(cd.ET).date()
        mm_ui.heading(f"Top 3 · {day:%b %-d}",
                      "Today" if day == today else f"Next lock after {TOP3_LOCK_HOUR} AM ET", anchor="mm-top3")
        if not picks.empty and edge_picks(picks).empty:
            st.caption("Locked under the earlier rules (before Underdog Edge), so they're bet as made and "
                       "left out of the three-model records. Underdog Edge picks start with the next Top 3.")
        for r in picks.to_dict("records"):
            _render_pick(r, plays, bet)

        earlier = top[top["game_date"] != day]
        if (earlier["status"].isin(["won", "lost", "push"])).any():
            mm_ui.heading("Recent picks", "Graded as bet", anchor="mm-recent")
            st.markdown(mm_ui.recent_list(earlier), unsafe_allow_html=True)

        # A toggle, not an expander: an expander builds everything inside it on
        # every rerun even when closed; this builds the tables only when asked.
        if st.toggle("Show the full Top 3 record, tables and every pick", key="mm_full_top3"):
            st.caption(f"As bet: each pick as it was bet when made. Underdogs are now bet as "
                       f"{BET_TYPES.get(DOG_BET, DOG_BET).lower()}; older favourite picks were 1u on the moneyline.")
            st.markdown(mm_ui.tiles([
                ("Record · as bet", f"{rec['w']}-{rec['l']}" + (f"-{rec['p']}" if rec["p"] else ""), rec["units"]),
                ("ROI · as bet", f"{rec['roi']:+.1f}%", f"{rec['pending']} pending")]), unsafe_allow_html=True)
            render_two_way(top)
            if at is not None:
                st.markdown("**Every Top 3 pick, all rules, bet each way**")
                st.dataframe(at, width="stretch")
            ordered = top.sort_values(["game_date", "rank"], ascending=[False, True])
            show_all = len(ordered) > 15 and st.checkbox(f"Show all {len(ordered)} picks", key="top3_all")
            render_pick_cards(ordered, bet, with_rank=True, limit=None if show_all else 15)
            g = top[top["status"].isin(["won", "lost", "push"])]
            by_day = g.groupby("game_date").agg(
                Picks=("id", "count"), Won=("units", lambda u: (u > 0).sum()),
                Lost=("units", lambda u: (u < 0).sum()), Even=("units", lambda u: (u == 0).sum()),
                Units=("units", "sum")).sort_index()
            by_day["Running units"] = by_day["Units"].cumsum().round(2)
            by_day["Units"] = by_day["Units"].round(2)
            by_day.index = [d.strftime("%b %-d") for d in by_day.index]
            st.markdown("**Day by day**")
            st.dataframe(by_day.iloc[::-1], width="stretch")

    # 4. Every checklist play, condensed.
    if board is not None:
        mm_ui.heading("Every checklist play", "Logged the moment a game qualifies", anchor="mm-plays")
        if board.empty:
            st.info("No plays logged yet. They appear as soon as a game meets the checklist.")
        else:
            r = board_rec
            st.markdown(mm_ui.tiles([
                ("Record · as bet", f"{r['w']}-{r['l']}" + (f"-{r['p']}" if r["p"] else ""), r["units"]),
                ("ROI · as bet", f"{r['roi']:+.1f}%", f"{r['pending']} pending")]), unsafe_allow_html=True)
            if st.toggle("Show every checklist play and its tables", key="mm_full_plays"):
                render_two_way(board)
                show_all = len(board) > 20 and st.checkbox(f"Show all {len(board)} plays", key="plays_all")
                render_pick_cards(board, bet, limit=None if show_all else 20)
    if not auth_store.signed_in():
        st.caption("Sign in and import your Juice Reel bets (Profile → Real Bets) to see which picks you bet (💵).")
    with st.expander("ℹ️ How the Machine Model picks its bets"):
        st.markdown(how_picks_are_chosen())
