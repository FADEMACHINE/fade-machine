"""Read-only breakdown of both MACHINE records (no writes, no CBBD calls)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
import cbb_board as b

def main():
    from supabase import create_client
    c = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_ANON_KEY"])
    b._client = lambda: c
    for t in ("model_plays", "machine_top3"):
        df, err = b.load_table(t)
        if err:
            print(t, "ERR", err); continue
        d = df[df["status"].isin(["won", "lost", "push"])].copy()
        recs = d.to_dict("records")
        d["win"] = (d["status"] == "won").astype(int)
        d["fav"] = d["ml"] < 0
        d["ml_u"] = [b.units(int(m), s) for m, s in zip(d["ml"], d["status"])]
        ats, ats_u = [], []
        for r in recs:
            got, m = b.ats_line(r), b._margin(r)
            if got and m is not None and got[1] is not None:
                cv = m + got[0]; res = "won" if cv > 0 else "lost" if cv < 0 else "push"
                ats.append(res); ats_u.append(b._payout(got[1]) if res == "won" else -1.0 if res == "lost" else 0.0)
            else:
                ats.append(None); ats_u.append(None)
        d["ats"], d["ats_u"] = ats, ats_u
        d["cover"] = (d["ats"] == "won").astype(float).where(d["ats"].notna())
        d["strat_u"] = [mu if f else au for f, mu, au in zip(d["fav"], d["ml_u"], d["ats_u"])]
        d["strat_w"] = [w if f else cvr for f, w, cvr in zip(d["fav"], d["win"], d["cover"])]
        d["impl"] = [(-m / (-m + 100)) if m < 0 else (100 / (m + 100)) for m in d["ml"]]
        d["rules"] = d.get("rules_version", pd.Series(["v1"] * len(d), index=d.index)).fillna("v1")
        d["real_checks"] = [p - (2 if v == "v1" else 0) for p, v in zip(d["checks_passed"], d["rules"])]
        d["week"] = pd.to_datetime(d["game_date"]).dt.to_period("W").astype(str)
        d["value_bin"] = pd.cut(d["value_pts"], [-99, 3, 6, 10, 15, 99])
        d["price_bin"] = pd.cut(d["ml"], [-400, -250, -200, -150, 0, 175, 225, 400])
        d["site"] = ["neutral" if n else s for n, s in zip(d["neutral"], d["side"])]
        print(f"\n===== {t}: {len(d)} graded, {len(df)} total, ats known {d['ats'].notna().sum()} =====")
        def grp(col):
            g = d.groupby(col, observed=True).agg(n=("win", "size"), win_pct=("win", "mean"),
                implied=("impl", "mean"), model_wp=("model_wp", "mean"), ml_u=("ml_u", "sum"),
                cover_pct=("cover", "mean"), ats_u=("ats_u", "sum"),
                strat_w=("strat_w", "mean"), strat_u=("strat_u", "sum"))
            print(f"\n-- by {col}\n{g.round(3).to_string()}")
        for col in ("fav", "rules", "real_checks", "value_bin", "price_bin", "site", "week"):
            grp(col)
        d["favdog_checks"] = [("F" if f else "D") + str(rc) for f, rc in zip(d["fav"], d["real_checks"])]
        grp("favdog_checks")
        bm = ((d["model_wp"] - d["win"]) ** 2).mean(); bb = ((d["impl"] - d["win"]) ** 2).mean()
        print(f"\nBrier model {bm:.4f} vs market {bb:.4f}")
        rows = []
        for r, w, cvr, f in zip(recs, d["win"], d["cover"], d["fav"]):
            for ch in (r.get("checks") or []):
                rows.append({"check": ch["name"], "passed": {True: "pass", False: "fail"}.get(ch["passed"], "n/a"),
                             "fav": f, "win": w, "cover": cvr})
        ck = pd.DataFrame(rows)
        if not ck.empty:
            g = ck.groupby(["check", "fav", "passed"]).agg(n=("win", "size"), win_pct=("win", "mean"),
                                                         cover_pct=("cover", "mean"))
            print(f"\n-- per check x fav\n{g.round(3).to_string()}")

main()
