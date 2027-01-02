# FADE MACHINE — notes for Claude

NFL betting analytics app built in Streamlit. Analytics tool first: odds boards,
ATS/matchup trends from real historical results, fantasy rankings and a mock
draft, and play-money bets paid in "Steel" (not real money).

The owner often works from the Claude mobile app, so keep replies short, explain
changes in plain English, and finish each task with a commit on a branch plus a
PR they can merge from their phone.

## Run and check

```bash
pip install -r requirements.txt
python -m streamlit run app.py          # serves on :8501
python -m py_compile *.py scripts/*.py  # fast syntax check; there is no test suite
```

`main` is deployed to Streamlit Community Cloud — merging to `main` updates the
live app. Never push straight to `main`; open a PR.

## Secrets

Read through `st.secrets` (from `.streamlit/secrets.toml`, which is gitignored),
not environment variables:

- `ODDS_API_KEY` — The Odds API (live lines, props, final scores)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY` — historical games, accounts, durable bets
- `SUPABASE_KEY` — used only by `scripts/load_historical_data.py`
- `POST_STUDIO_PASSCODE` — unlocks the private Post Studio at `?studio=1`
- `ANTHROPIC_API_KEY` — optional Claude drafting in the Post Studio
- `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET` — post to @Fade_Machine
- `CBBD_API_KEY` — CollegeBasketballData.com (CBB team stats for the checklist). Free key = 1,000 calls/month: keep the 12-hour cache and the job's scoring rule (lock + 4 PM rescan); calls retry up to 3 times on timeouts/5xx

Every one is optional. Without them the app still runs on sample data and shows
an info banner, which is the normal state in a cloud session. Never commit keys,
and never hard-code a fallback key.

## Layout

| File | What it owns |
|---|---|
| `app.py` | Page setup, theme CSS, odds board, tabs, Steel balance/bet placement. Large — grep for the function you need rather than reading it whole. |
| `matchup_trends.py` | Game/matchup ATS trends from the Supabase `games` table |
| `bet_store.py` | SQLite ledger (`bets.db`) for guest bets |
| `user_data.py` | Routes bet reads/writes: signed in → Supabase, guest → SQLite |
| `auth_store.py`, `auth_ui.py` | Optional Supabase sign-in, cookie-backed sessions. One Supabase client per browser session (never shared); refresh tokens rotate, so every refresh writes the new one back to the cookie. `is_admin()` = row in `admin_users` |
| `app_settings.py` | Admin Master Settings (Profile → ⚙️ Master Settings): checklist thresholds, Top 3 lock time/size, lookahead, pause. Stored in Supabase `app_settings` (db/admin_settings.sql); `apply()` pushes them onto the model for the app and the daily job |
| `bet_settlement.py` | Settles open bets from The Odds API `/scores` |
| `bet_slips.py` | Groups repeat bets into slips; the My Bets tab |
| `bet_analytics.py` | Bet history and trend charts on the Profile tab |
| `ui_extras.py` | Shared interactive pieces in brand style: `style_fig`/`show_fig` (Plotly), `grid` (AgGrid tables, falls back to `st.dataframe`), `lottie`/`empty_state` (animations from `assets/lottie/`) |
| `content_engine.py` | ATS trend data and best/worst leaderboards for the Trends tab |
| `cbb_data.py` | College basketball: ESPN scoreboard fetch (no key, no Odds API credits) and the MACHINE ratings model (normal equations summed directly, cached 30 min; never build the full design matrix). Home court is pinned at `HOME_COURT` (3 pts): fitted freely it came out ~17 pts early season. `_odds_side_check` swaps prices back when ESPN flips home/away at neutral sites (the `details` string names the favourite) |
| `cbb_edges.py` | Editable list of CBB edges flagged on the ratings and March Madness cheat sheet |
| `cbb_value.py` | CBB Value: scores the owner's moneyline checklist (docs/cbb-moneyline-handoff.md) with CollegeBasketballData.com stats (Torvik as backup; Torvik blocks GitHub's servers) + ESPN lines; thresholds in `RULES`. Price lane and model value are gates (`GATES`), required but not counted. Rules v4: the win % behind value (`p["wp"]`, saved as `model_wp`) is the MACHINE blend, `RULES["model_weight"]` (0.3) of the ratings plus the rest from the book's no-vig price (`blend`/`market_prob`); `min_value_pts` 2. The ratings alone ran ~12 pts too confident with no edge over the close (docs/model-review-2026-12-18.md); v1–v3 picks saved the raw ratings win %. Master Settings key `model_weight`. **Rules v5 = Underdog Edge** (docs/model-review-2-2026-12-18.md): price lane is underdogs +150..+300 only unless `RULES["favourites"]` (Master Settings `bet_favourites`); the Model value gate is now "ratings agree": `p["gap"]` = MACHINE power ratings win% (`machine_wp`, from `cd.fit_ratings`, as in the backtest; not the efficiency projection `tv_proj`, which only feeds the MACHINE win % shown) − no-vig market win% ≥ `min_gap_pts` (0); weights FT 2, TO 2, rest 0, rebounding 0, `play_at` 2, so a play needs free throws or turnovers. `evaluate_day` prefers the side that qualifies Rules v3: passed checks earn points from `RULES["weights"]` (rebounds/turnovers/free throws/schedule 2, shooting profile 1 for favourites only, motivation 0 = shown only); `play_at` = points needed (4; Master Settings keys `play_at_points`, `w_*`). Each check dict saves its `weight`; `checks_passed`/`checks_scored` stay counts. Ratings lag isn't scored after it settles. Picks logged under v1 counted the gates (checks_passed 2 higher); v1/v2 counted every check as 1 |
| `cbb_board.py` | Machine Model page: logs every CBB Value PLAY (`model_plays`) and the daily MACHINE Top 3 (`machine_top3`), both locked at the price found and graded from ESPN finals. `bet_plan()`: favourites 1u moneyline; underdogs by `DOG_BET`: `mix` (#1 model, `DOG_SPREAD_SHARE` 0.75 of the unit on the spread, the rest on the moneyline; loses-but-covers = +0.43u on a +200 dog), `spread` or `moneyline`; stake columns in db/split_bets.sql; headline record graded by money result, plus a moneyline-vs-spread record (fav/dog) from the spread saved with every pick (older picks: DraftKings closing line via `cbb_matchups.closing_line`, stored in their empty `spread_line`/`spread_odds` at grading time, because ESPN sometimes returns summaries without lines to GitHub's servers and RLS only allows updating pending picks; `db/regrade.sql` re-grades old picks so they get one). The page leads with the #1 model (the mix) and the three models side by side, live on Underdog Edge picks only (`edge_picks`: rules v5+), then the labelled backtest (`BACKTEST`, from docs/model-review-2-2026-12-18.md, shown in the hero until the first live v5 pick is graded). The full-season toggle shows every pick under each approach (`approaches()`/`approach_table`) and line movement after lock (`line_moves`: locked price vs DraftKings close; closing lines stored at grading once db/closing_lines.sql is run). Top 3 (v5) = the day's qualifying plays only, ranked by check points then `gap`; fewer than 3 on thin days. Master Settings `dog_bet` (`mix`/`spread`/`moneyline`; an old saved `split` falls back to `mix`) and `dog_spread_share`; `bet_plan(mode=)`. `RULES_VERSION` = `RULES_BASE` plus the settings timestamp. `how_picks_are_chosen()` explains both boards' selection rules on the page, built from the live settings |
| `mm_ui.py` | Machine Model visuals (HTML/CSS only): #1 model hero, `model_table` (the three models ranked, #1 outlined in red), KPI tiles, Top 3 pick cards with a check-points meter, checklist breakdown, bet-approach bars, recent picks. Called by `cbb_board.render_board`; all numbers come from graded picks. Teal for wins, never green |
| `cbb_matchups.py` | Recent-matchup context for CBB Value plays (last 3 games vs the DraftKings closing line, common opponents). Informational only, not scored, not yet backtested |
| `cbb_tab.py` | College Hoops tab (the app's first tab; Machine Model is its first section): board, power ratings, team lookup, March Madness. Sections are lazy (`st.tabs(..., on_change="rerun")` + `.open`): only the open one is built, and the season (`_season_data`) loads only for sections that need it, never for the Machine Model. Heavy detail on the Machine Model sits behind `st.toggle`, not `st.expander` (an expander builds its contents even when closed) |
| `real_bets.py` | Profile → Real Bets: Juice Reel CSV import (no API exists) and real-money ROI analysis; Supabase table in `db/real_bets.sql` |
| `post_studio.py` | Private `?studio=1` page: picks → X drafts, pick-card image, post |
| `x_poster.py` | X API v2 posting (OAuth 1.0a) and image upload |
| `fantasy_models.py`, `mock_draft.py` | Fantasy rankings and the mock-draft hub |
| `db/*.sql` | Supabase schema — run by hand in the Supabase SQL editor |
| `scripts/daily_model_check.py` | Run by `.github/workflows/daily-model-check.yml`. GitHub drops most cron runs, so a Claude scheduled task dispatches it with `auto=true` at ~10:40 AM, 4:40 PM and 11:40 PM ET; a few backup crons remain. Scores only when the Top 3 is due and unlocked, at the 4 PM rescan, or when started by a person (`auto` off); otherwise grades. Prints both records to the log. Needs `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `CBBD_API_KEY` as GitHub repo secrets |
| `scripts/load_historical_data.py` | One-off nflverse → Supabase loader, not part of the app |
| `social/maction_buzz/` | Animated story Reels for Instagram @maction_buzz (college football, then college basketball). Not part of the app. Read its README for the house style, goals and how to make one |

Helper modules are imported by `app.py` and must not import `app.py` back
(circular import).

## Rules that matter

- ESPN can swap home/away at neutral sites after a pick is saved: grade and look up closing lines by team name (`cbb_board._scores_for`, `closing_line(team=...)`), never by the saved side label alone. `db/regrade.sql` resets graded picks so they're graded again.
- CollegeBasketballData's `/lines` mislabels home/away at some neutral-site games: never take historical prices from it; use ESPN's game-summary `pickcenter` (DraftKings) matched by team id.
- **Real data only.** Never invent odds, lines, scores, ADP or trends. If real
  data is missing, skip it or show sample data clearly labelled as sample.
- Bets price against the de-vigged MACHINE Consensus line, not a single book.
- Odds API free tier is ~500 credits/month: keep the 3-hour cache
  (`ODDS_API_TTL_SECONDS`) and don't add fetches on every rerun.
- Guest data (`users_db.json`, `bets.db`) is wiped on every redeploy; anything
  meant to persist goes to Supabase.
- Brand: black / white / grey / red (`#e10600`). Theme lives in
  `.streamlit/config.toml`. For chart profit/loss use teal `#0d9488` vs red,
  not green vs red (colour-blind safety).
- Commit messages are one imperative sentence describing the user-visible
  change, e.g. "Add game and matchup betting trends to every game card".
