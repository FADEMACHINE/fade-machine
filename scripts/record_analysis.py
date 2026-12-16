"""Read-only backtest: records by how many of Rebounding / Turnovers / Free throws pass."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
import cbb_board as b
from supabase import create_client
c = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_ANON_KEY"])
b._client = lambda: c
CORE = ("Rebounding", "Guards / turnovers", "Free throws")
OTHER = ("Schedule / fatigue", "Motivation", "Shooting profile")
for t in ("model_plays", "machine_top3"):
    df, err = b.load_table(t)
    d = df[df["status"].isin(["won", "lost", "push"])].copy()
    rows = []
    for r in d.to_dict("records"):
        ch = {x["name"]: x["passed"] for x in (r.get("checks") or [])}
        core = sum(1 for n in CORE if ch.get(n) is True)
        other = sum(1 for n in OTHER if ch.get(n) is True)
        fav = r["ml"] < 0
        win = r["status"] == "won"
        mlu = b.units(int(r["ml"]), r["status"])
        got, m = b.ats_line(r), b._margin(r)
        cov = au = None
        if got and m is not None and got[1] is not None:
            cv = m + got[0]
            cov = cv > 0
            au = b._payout(got[1]) if cv > 0 else -1.0 if cv < 0 else 0.0
        su = mlu if fav else au
        sw = win if fav else cov
        rows.append(dict(core=core, other=other, fav=fav, win=win, mlu=mlu, sw=sw, su=su))
    x = pd.DataFrame(rows)
    def show(label, g):
        g = g[g["su"].notna()]
        w = int(g["sw"].sum()); n = len(g)
        print(f"  {label:38s} n={n:3d}  strat {w}-{n-w}  {g['su'].sum():+.2f}u  | ML {int(g['win'].sum())}-{n-int(g['win'].sum())} {g['mlu'].sum():+.2f}u")
    print(f"\n===== {t} ({len(x)} graded) — strategy = fav ML + dog spread")
    for k in range(4):
        show(f"core checks passed = {k}", x[x.core == k])
    for k in range(4):
        show(f"  favs core={k}", x[(x.core == k) & x.fav]); show(f"  dogs core={k}", x[(x.core == k) & ~x.fav])
    show("RULE A: core >= 2", x[x.core >= 2])
    show("RULE B: core >= 2 and total >= 3", x[(x.core >= 2) & (x.core + x.other >= 3)])
    show("RULE C: core >= 1 and total >= 3", x[(x.core >= 1) & (x.core + x.other >= 3)])
    show("RULE D: weighted (core x2 + other) >= 4", x[(2 * x.core + x.other) >= 4])
    show("current: total >= 3", x[(x.core + x.other) >= 3])
    show("everything", x)
