"""Read-only: print the checklist detail for today's Top 3 picks (no writes)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cbb_board as b
from supabase import create_client
c = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_ANON_KEY"])
b._client = lambda: c
df, err = b.load_table("machine_top3")
day = sorted(df["game_date"].astype(str).unique())[-1]
for _, r in df[df["game_date"].astype(str) == day].iterrows():
    print(f"\n== {r['game_date']} {r.get('team')} {r.get('ml')} vs {r.get('home') if r.get('side')=='away' else r.get('away')}")
    for ch in (r.get("checks") or []):
        print("   ", ch)
