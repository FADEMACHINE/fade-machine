"""Machine Model visuals: the redesigned home of the College Hoops board.

Pure presentation. Every number comes from cbb_board's graded picks (real
results only); this module just turns them into HTML cards styled to match
the phone mockup: strategy hero, KPI tiles, Top 3 pick cards with a check
points meter, bet-approach bars and a recent-picks list.

Colours follow the brand: black / white / grey / red, with teal (#0d9488,
#2dd4bf for text on black) for wins and profit instead of green.
"""
import html

import pandas as pd
import streamlit as st

from bet_slips import fmt_odds

CSS = """
<style>
.mm-label{font-size:.72rem;font-weight:600;letter-spacing:.08em;color:#a3a3a3;text-transform:uppercase}
.mm-mono{font-family:'Roboto Mono',ui-monospace,SFMono-Regular,Menlo,monospace}
.mm-pos{color:#2dd4bf !important}.mm-neg{color:#ff6b66 !important}.mm-flat{color:#d4d4d4 !important}
.mm-hero{background:linear-gradient(180deg,#1a0605,#120404);border:1px solid #4a0f0c;border-radius:16px;
  padding:16px 18px;display:flex;flex-direction:column;gap:8px;margin-bottom:10px}
.mm-hero-top{display:flex;justify-content:space-between;align-items:center;gap:8px}
.mm-big{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.mm-big .mm-rec{font-size:2.5rem;font-weight:700;line-height:1;color:#f5f5f5}
.mm-big .mm-units{font-size:1.25rem;font-weight:700}
.mm-sub{font-size:.85rem;color:#b3b3b3}
.mm-form{display:flex;align-items:center;gap:5px;flex-wrap:wrap}
.mm-chip{width:20px;height:20px;border-radius:5px;font-size:.66rem;font-weight:700;display:inline-grid;
  place-items:center;box-sizing:border-box}
.mm-chip.w{background:#0d9488;color:#fff}.mm-chip.l{background:#3a1210;border:1px solid #ff4d47;color:#ff6b66}
.mm-chip.e{background:#262626;color:#d4d4d4}
.mm-tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-bottom:6px}
.mm-tile{background:#141414;border:1px solid #242424;border-radius:14px;padding:12px 14px;display:flex;
  flex-direction:column;gap:3px}
.mm-tile .mm-v{font-size:1.4rem;font-weight:700;color:#f5f5f5}
.mm-tile .mm-u{font-size:.85rem;font-weight:700}
.mm-h2{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:18px 0 8px}
.mm-h2 .mm-h2t{font-family:'Oswald',sans-serif;font-size:1.45rem;font-weight:600;text-transform:uppercase;
  letter-spacing:.02em;color:#f5f5f5;line-height:1.1}
.mm-h2 span{font-size:.8rem;color:#a3a3a3}
.mm-card{background:#141414;border:1px solid #2a2a2a;border-radius:16px;padding:14px 16px;display:flex;
  flex-direction:column;gap:12px;margin-bottom:6px;transition:border-color .15s ease,transform .15s ease,box-shadow .15s ease}
.mm-card:hover{border-color:#5a1410;transform:translateY(-2px);box-shadow:0 10px 24px rgba(0,0,0,.45)}
.mm-tile,.mm-hero{transition:border-color .15s ease}.mm-tile:hover{border-color:#3a3a3a}
.mm-meter>div,.mm-track>div{animation:mm-grow .6s ease-out both;transform-origin:left}
@keyframes mm-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.mm-jump{display:flex;gap:8px;overflow-x:auto;padding:4px 0 10px;scrollbar-width:none}
.mm-jump a{flex:0 0 auto;padding:8px 14px;min-height:36px;box-sizing:border-box;border-radius:999px;
  border:1px solid #333;background:#141414;color:#f5f5f5 !important;font-size:.82rem;font-weight:600;
  text-decoration:none !important;transition:background-color .15s ease,border-color .15s ease,transform .12s ease}
.mm-jump a:hover{background:#2a0806;border-color:#e10600}.mm-jump a:active{transform:scale(.96)}
.mm-anchor{scroll-margin-top:72px}
@media (prefers-reduced-motion: reduce){.mm-card,.mm-jump a{transition:none}.mm-meter>div,.mm-track>div{animation:none}}
.mm-row{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.mm-tags{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.mm-tag{font-size:.68rem;font-weight:600;color:#d4d4d4;border:1px solid #333;border-radius:6px;padding:2px 7px;
  letter-spacing:.04em}
.mm-tag.rank{background:#f5f5f5;color:#0a0a0a;border-color:#f5f5f5;font-weight:700}
.mm-tag.play{background:#e10600;color:#fff;border-color:#e10600;font-weight:700}
.mm-status{font-size:.7rem;font-weight:700;letter-spacing:.06em}
.mm-team{display:flex;justify-content:space-between;align-items:flex-end;gap:10px}
.mm-team b{font-size:1.1rem;color:#f5f5f5}.mm-team small{display:block;font-size:.82rem;color:#a3a3a3;margin-top:2px}
.mm-price{font-size:1.6rem;font-weight:700;color:#f5f5f5;white-space:nowrap}
.mm-meter{height:7px;border-radius:4px;background:#333;overflow:hidden}
.mm-meter>div{height:7px;background:#e10600;border-radius:4px}
.mm-legs{display:flex;gap:8px;font-size:.8rem}
.mm-leg{flex:1;background:#0f0f0f;border:1px solid #262626;border-radius:10px;padding:8px 10px;color:#a3a3a3}
.mm-leg b{color:#f5f5f5}
.mm-check{display:flex;gap:10px;align-items:flex-start;background:#141414;border:1px solid #242424;
  border-radius:12px;padding:10px 12px;margin-bottom:6px}
.mm-check .mm-ico{font-weight:700;width:18px;text-align:center}
.mm-check .mm-body{flex:1}.mm-check .mm-body b{font-size:.9rem;color:#f5f5f5}
.mm-check .mm-body div{font-size:.8rem;color:#a3a3a3}
.mm-bar{margin-bottom:10px}.mm-bar .mm-row{font-size:.88rem}
.mm-track{height:10px;background:#1a1a1a;border-radius:5px;margin-top:4px}
.mm-track>div{height:10px;border-radius:5px}
.mm-day{font-size:.7rem;font-weight:600;color:#a3a3a3;letter-spacing:.08em;padding:12px 0 6px}
.mm-line{display:flex;align-items:center;gap:10px;padding:9px 0;border-top:1px solid #1f1f1f}
.mm-line .mm-name{flex:1;font-size:.92rem;font-weight:600;color:#f5f5f5}
.mm-line .mm-mono{font-size:.85rem;color:#b3b3b3}
.mm-models{display:flex;flex-direction:column;gap:8px;margin-bottom:6px}
.mm-model{background:#141414;border:1px solid #242424;border-radius:14px;padding:12px 14px;display:flex;
  flex-direction:column;gap:8px}
.mm-model.top{border-color:#e10600;background:linear-gradient(180deg,#1a0605,#120404)}
.mm-model .mm-mname{font-size:1rem;font-weight:700;color:#f5f5f5}
.mm-model .mm-mhow{font-size:.78rem;color:#a3a3a3}
.mm-mstats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
.mm-mstats div{display:flex;flex-direction:column;gap:1px}
.mm-mstats b{font-size:.98rem;color:#f5f5f5}
.mm-mstats span{font-size:.66rem;font-weight:600;letter-spacing:.06em;color:#8a8a8a;text-transform:uppercase}
</style>
"""


def css():
    st.markdown(CSS, unsafe_allow_html=True)


def _e(s):
    return html.escape(str(s))


def _cls(u):
    return "mm-pos" if u > 0.004 else "mm-neg" if u < -0.004 else "mm-flat"


def units_html(u, suffix="u"):
    txt = f"{u:+.2f}{suffix}".replace("-", "−")   # a true minus sign, only in the number
    return f"<span class='mm-mono {_cls(u)}'>{txt}</span>"


def _chip(u):
    k, t = ("w", "W") if u > 0.004 else ("l", "L") if u < -0.004 else ("e", "E")
    return f"<span class='mm-chip {k}'>{t}</span>"


def hero(title, record, units, roi, note, form, span="full season"):
    """The headline card: the owner's chosen strategy record and recent form."""
    chips = "".join(_chip(u) for u in form)
    return (f"<div class='mm-hero'><div class='mm-hero-top'><span class='mm-label'>{_e(title)}</span>"
            f"<span class='mm-sub'>{_e(span)}</span></div>"
            f"<div class='mm-big'><span class='mm-rec mm-mono'>{_e(record)}</span>"
            f"<span class='mm-units'>{units_html(units)}</span></div>"
            f"<span class='mm-sub'>{_e(note)} · ROI {roi:+.1f}%</span>"
            + (f"<div class='mm-form'><span class='mm-label' style='margin-right:4px'>Last {len(form)}</span>"
               f"{chips}</div>" if form else "")
            + "</div>")


def tiles(items):
    """[(label, value, units or extra text)] as a 2-up grid of KPI tiles."""
    cells = "".join(
        f"<div class='mm-tile'><span class='mm-label'>{_e(lab)}</span>"
        f"<span class='mm-v mm-mono'>{_e(val)}</span>"
        f"<span class='mm-u'>{units_html(u) if isinstance(u, (int, float)) else _e(u)}</span></div>"
        for lab, val, u in items)
    return f"<div class='mm-tiles'>{cells}</div>"


def jumpbar(items):
    """[(label, anchor id)] as a row of pills that jump down the page."""
    pills = "".join(f"<a href='#{a}'>{_e(lab)}</a>" for lab, a in items)
    st.markdown(f"<nav class='mm-jump' aria-label='Jump to'>{pills}</nav>", unsafe_allow_html=True)


def heading(text, right="", anchor=None):
    id_attr = f" id='{_e(anchor)}'" if anchor else ""
    st.markdown(f"<div class='mm-h2 mm-anchor'{id_attr}>"
                f"<div class='mm-h2t' role='heading' aria-level='3'>{_e(text)}</div>"
                f"<span>{_e(right)}</span></div>",
                unsafe_allow_html=True)


def points(checks, fallback):
    """(points, max points, passed check names) from a pick's saved checks.
    Weighted picks (rules v3+) carry a weight per check; older ones count 1 each."""
    weighted = bool(checks) and all("weight" in c for c in checks)
    counted = [c for c in checks if c.get("passed") is not None and c.get("name") not in ("Price lane", "Model value")
               and (c.get("weight", 1) > 0)]
    passed = [c for c in counted if c.get("passed") is True]
    if weighted:
        return sum(c["weight"] for c in passed), sum(c["weight"] for c in counted), [c["name"] for c in passed]
    p, s = fallback
    return int(p or 0), int(s or 0), [c["name"] for c in passed]


SHORT = {"Schedule / fatigue": "Rest", "Guards / turnovers": "Turnovers", "Free throws": "Free throws",
         "Rebounding": "Rebounding", "Shooting profile": "Shooting", "Motivation": "Motivation",
         "Ratings lag": "Ratings lag"}


def _score(r):
    """'Lost 56–82' / 'Won 84–83', from the pick's side; '' until final."""
    hs, as_ = r.get("home_score"), r.get("away_score")
    if hs is None or as_ is None or pd.isna(hs) or pd.isna(as_):
        return ""
    mine, theirs = (int(hs), int(as_)) if r["side"] == "home" else (int(as_), int(hs))
    word = "Won" if mine > theirs else "Lost" if mine < theirs else "Tied"
    return f"{word} {mine}–{theirs}"


def pick_card(r, checks, is_play, tip=""):
    """One Top 3 pick, as the mockup's card. `r` is a graded/pending board row."""
    ml = int(r["ml"])
    status = r["status"]
    if status in ("won", "lost", "push"):
        u = float(r.get("units") or 0)
        word = "WON" if u > 0.004 else "LOST" if u < -0.004 else "EVEN"
        stat = f"<span class='mm-status {_cls(u)}'>FINAL · {word}</span>"
        right = units_html(u)
    else:
        stat = f"<span class='mm-status' style='color:#d4d4d4'>LOCKED{(' · ' + _e(tip)) if tip else ''}</span>"
        right = ""
    tags = [f"<span class='mm-tag rank'>#{int(r['rank'])}</span>"] if r.get("rank") is not None and not pd.isna(r.get("rank")) else []
    if is_play:
        tags.append("<span class='mm-tag play'>PLAY</span>")
    tags.append(f"<span class='mm-tag'>{'FAVOURITE' if ml < 0 else 'UNDERDOG'}</span>")
    if r.get("neutral"):
        tags.append("<span class='mm-tag'>NEUTRAL</span>")
    opp = r["home"] if r["side"] == "away" else r["away"]
    where = "vs" if r.get("neutral") else ("@" if r["side"] == "away" else "vs")
    sub = f"{where} {_e(opp)}" + (f" · {_e(_score(r))}" if _score(r) else "")
    pts, mx, names = points(checks, (r.get("checks_passed"), r.get("checks_scored")))
    pct = 0 if not mx else min(100, round(100 * pts / mx))
    unit = "pts" if checks and all("weight" in c for c in checks) else "checks"
    legs = ""
    sp, ss = r.get("spread_line"), r.get("spread_stake")
    if ss and sp is not None and not pd.isna(sp) and float(ss) > 0 and not float(r.get("ml_stake") or 0):
        legs = (f"<div class='mm-legs'><span class='mm-leg'>Spread <b class='mm-mono'>1.00u {float(sp):+g}</b>"
                f"</span></div>")
    elif ss and sp is not None and not pd.isna(sp) and float(ss) > 0:
        x = round(float(r["ml_stake"]), 2)
        legs = (f"<div class='mm-legs'><span class='mm-leg'>ML <b class='mm-mono'>{x:.2f}u {fmt_odds(ml)}</b></span>"
                f"<span class='mm-leg'>Spread <b class='mm-mono'>{1 - x:.2f}u {float(sp):+g}</b></span></div>")
    else:
        legs = f"<div class='mm-legs'><span class='mm-leg'>ML <b class='mm-mono'>1.00u {fmt_odds(ml)}</b></span></div>"
    return (f"<div class='mm-card'><div class='mm-row'><div class='mm-tags'>{''.join(tags)}</div>{stat}</div>"
            f"<div class='mm-team'><div><b>{_e(r['team'])}</b><small>{sub}</small></div>"
            f"<div style='text-align:right'><div class='mm-price mm-mono'>{fmt_odds(ml)}</div>{right}</div></div>"
            f"<div><div class='mm-row' style='font-size:.8rem;color:#b3b3b3'><span>Check points</span>"
            f"<b class='mm-mono' style='color:#f5f5f5'>{pts} / {mx} {unit}</b></div>"
            f"<div class='mm-meter' style='margin-top:6px'><div style='width:{pct}%'></div></div>"
            f"<div style='font-size:.8rem;color:#a3a3a3;margin-top:6px'>"
            f"{_e(' · '.join(SHORT.get(n, n) for n in names) or 'No checks passed')}</div></div>"
            f"{legs}</div>")


def checks_list(checks):
    """Every check with its points and the real numbers behind it."""
    out = []
    for c in checks:
        name, passed, w = c.get("name"), c.get("passed"), c.get("weight")
        if name in ("Price lane", "Model value"):
            continue
        if passed is None or w == 0:
            ico, col, pts = "–", "#737373", "not counted"
        elif passed:
            ico, col, pts = "✓", "#2dd4bf", f"+{w if w is not None else 1}"
        else:
            ico, col, pts = "✕", "#ff6b66", f"0 / {w if w is not None else 1}"
        out.append(f"<div class='mm-check'><span class='mm-ico' style='color:{col}'>{ico}</span>"
                   f"<div class='mm-body'><div class='mm-row'><b>{_e(name)}</b>"
                   f"<span class='mm-mono' style='font-size:.75rem;color:{col}'>{pts}</span></div>"
                   f"<div>{_e(c.get('detail', ''))}</div></div></div>")
    return "".join(out)


def model_table(rows):
    """The bet models ranked side by side. Each row: dict(rank, name, how, top,
    stats=[(label, value, units-or-None)]). The #1 row (top=True) is outlined in red."""
    out = []
    for r in rows:
        tag = (f"<span class='mm-tag play'>#{r['rank']} MODEL</span>" if r.get("top")
               else f"<span class='mm-tag'>#{r['rank']}</span>")
        cells = "".join(
            f"<div><span>{_e(lab)}</span>"
            + (f"<b class='mm-mono'>{units_html(u)}</b>" if u is not None else f"<b class='mm-mono'>{_e(val)}</b>")
            + "</div>" for lab, val, u in r["stats"])
        out.append(f"<div class='mm-model{' top' if r.get('top') else ''}'>"
                   f"<div class='mm-row'><span class='mm-mname'>{_e(r['name'])}</span>{tag}</div>"
                   f"<span class='mm-mhow'>{_e(r['how'])}</span>"
                   f"<div class='mm-mstats'>{cells}</div></div>")
    return f"<div class='mm-models'>{''.join(out)}</div>"


def approach_bars(rows):
    """[(name, units, picks)] as horizontal bars scaled to the largest |units|."""
    top = max([abs(u) for _, u, _ in rows] + [0.01])
    out = []
    for name, u, n in rows:
        colour = "#0d9488" if u >= 0 else "#e10600"
        out.append(f"<div class='mm-bar'><div class='mm-row'><span>{_e(name)}"
                   f" <span style='color:#737373;font-size:.75rem'>· {n} picks</span></span>"
                   f"{units_html(u)}</div><div class='mm-track'><div style='width:{max(3, round(100 * abs(u) / top))}%;"
                   f"background:{colour}'></div></div></div>")
    return "".join(out)


def recent_list(df, days=3):
    """The last few graded days, one line per pick, grouped by day."""
    done = df[df["status"].isin(["won", "lost", "push"])]
    out = []
    for d in sorted(done["game_date"].unique(), reverse=True)[:days]:
        part = done[done["game_date"] == d].sort_values("rank") if "rank" in done else done[done["game_date"] == d]
        w, l = int((part["units"] > 0.004).sum()), int((part["units"] < -0.004).sum())
        out.append(f"<div class='mm-day'>{f'{d:%b %-d}'.upper()} · {w}–{l}</div>")
        for r in part.to_dict("records"):
            mine, theirs = ((r["home_score"], r["away_score"]) if r["side"] == "home"
                            else (r["away_score"], r["home_score"]))
            out.append(f"<div class='mm-line'>{_chip(float(r['units']))}<span class='mm-name'>{_e(r['team'])}</span>"
                       f"<span class='mm-mono'>{fmt_odds(int(r['ml']))}</span>"
                       f"<span class='mm-mono' style='width:64px;text-align:right'>{int(mine)}–{int(theirs)}</span>"
                       f"{units_html(float(r['units']))}</div>")
    return "".join(out)
