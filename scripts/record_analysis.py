"""Read-only breakdown of both MACHINE records (no writes, no CBBD calls)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
import cbb_board

def main():
    from supabase import create_client
    c = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_ANON_KEY"])
    cbb_board._client = lambda: c
    for t in ("model_plays", "machine_top3"):
        df, err = cbb_board.load_table(t)
        if err:
            print(t, "ERR", err); continue
        d = df[df["status"].isin(["won", "lost", "push"])].copy()
        d["win"] = (d["status"] == "won").astype(int)
        d["fav"] = d["ml"] < 0
        d["ml_u"] = [cbb_board.units(int(m), s) for m, s in zip(d["ml"], d["status"])]
        d["money_u"] = [cbb_board.pick_units(r) for r in d.to_dict("records")]
        d["impl"] = [(-m / (-m + 100)) if m < 0 else (100 / (m + 100)) for m in d["ml"]]
        print(f"\n===== {t}: {len(d)} graded, {len(df)} total =====")
        def grp(col):
            g = d.groupby(col).agg(n=("win", "size"), wins=("win", "sum"), win_pct=("win", "mean"),
                                   model_wp=("model_wp", "mean"), implied=("impl", "mean"),
                                   ml_u=("ml_u", "sum"), money_u=("money_u", "sum"))
            print(f"\n-- by {col}\n{g.round(3).to_string()}")
        d["checks_bin"] = d["checks_passed"]
        d["value_bin"] = pd.cut(d["value_pts"], [-99, 3, 6, 10, 15, 99])
        d["price_bin"] = pd.cut(d["ml"], [-400, -250, -200, -150, 0, 175, 225, 400])
        d["site"] = ["neutral" if n else s for n, s in zip(d["neutral"], d["side"])]
        d["month_day"] = pd.to_datetime(d["game_date"]).dt.strftime("%m-%d")
        for col in ("fav", "checks_bin", "value_bin", "price_bin", "site"):
            grp(col)
        # calibration
        d["wp_bin"] = pd.cut(d["model_wp"], [0, .3, .4, .5, .6, .7, .8, 1])
        grp("wp_bin")
        brier_m = ((d["model_wp"] - d["win"]) ** 2).mean()
        brier_b = ((d["impl"] - d["win"]) ** 2).mean()
        print(f"\nBrier model {brier_m:.4f} vs market implied {brier_b:.4f} (lower is better)")
        # per-check
        rows = []
        for r in d.to_dict("records"):
            for ch in (r.get("checks") or []):
                rows.append({"check": ch["name"], "passed": ch["passed"], "win": r["win"],
                             "fav": r["fav"], "ml_u": r["ml_u"]})
        ck = pd.DataFrame(rows)
        if not ck.empty:
            ck["passed"] = ck["passed"].map({True: "pass", False: "fail"}).fillna("n/a")
            g = ck.groupby(["check", "passed"]).agg(n=("win", "size"), win_pct=("win", "mean"),
                                                     ml_u=("ml_u", "sum"))
            print(f"\n-- per check\n{g.round(3).to_string()}")
            g2 = ck.groupby(["check", "fav", "passed"]).agg(n=("win", "size"), win_pct=("win", "mean"),
                                                          ml_u=("ml_u", "sum"))
            print(f"\n-- per check x fav\n{g2.round(3).to_string()}")
        # ATS
        tw = cbb_board.two_way_frame(df)
        if not tw.empty:
            print("\n-- two-way\n" + cbb_board.two_way_table(tw).to_string())
        print("\n-- daily\n" + d.groupby("game_date").agg(n=("win", "size"), w=("win", "sum"),
              ml_u=("ml_u", "sum"), money_u=("money_u", "sum")).round(2).to_string())

main()
