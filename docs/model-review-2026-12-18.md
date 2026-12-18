# FADE MACHINE CBB model review — 18 Dec 2026

What's working and what isn't, from every graded pick so far.

**Data:** 124 graded Model Board plays (`model_plays`) and 74 graded Top 3 picks
(`machine_top3`), 19 Nov – 17 Dec, pulled from Supabase. Every pick was matched to
DraftKings' opening and closing moneyline and spread from ESPN's game summary
(by team name), and all 198 final scores agree with ESPN. 122 of the plays and
72 of the Top 3 were made under rules v1; v3 has only 2 graded picks so far.

"Market" below means DraftKings' **closing** line with the vig taken out. It's the
toughest fair benchmark there is.

---

## The short version

1. **The results are break-even and could easily be luck.** Plays: 59-65, **+1.82u**
   on 1u moneylines (+1.5% ROI, 90% range −16% to +19%). Top 3: 36-38, **−1.55u**.
   Take out the week of 30 Nov (+15.1u) and the other 68 plays are **−13.3u**.
2. **The win probabilities are where the problem is.** The model says its picks win
   59% of the time. The closing market says 46%. They actually won **47.6%**. The
   market was almost exactly right, and the model was 12 points too confident.
3. **Bigger "value" doesn't win more.** If the model knew something the market
   didn't, picks where they disagree most would do best. They don't. Statistically,
   the gap between model and market adds nothing once you know the closing line
   (z = +0.2 for win/loss, z = −1.1 for margin).
4. **The market doesn't move toward these picks.** Only 34% of plays got a better
   price than the close. Measured against the close, the plays' expected return is
   **−4.5%**, about the vig. Most picks come after the line has already moved
   *against* the team (75 of 124 moved away between open and lock). The model's
   number stays put, the market moves on news, and that gap gets flagged as "value".
5. **Bright spots, all small samples:** underdogs that pass the free-throw,
   turnover or rest checks, and favourites from −150 to −199. These are hints to
   watch, not proven edges.

---

## 1. Overall record

| Board | Picks | W-L | Units (1u ML) | ROI | As bet (split) | ATS at close |
|---|---|---|---|---|---|---|
| Model Board | 124 | 59-65 | +1.82 | +1.5% | +0.48 | 62-62 (−5.9u) |
| Top 3 | 74 | 36-38 | −1.55 | −2.1% | −2.96 | 38-36 (−1.5u) |

Pure chance moves 124 moneyline bets at these prices by about **±13 units** (one
standard deviation). The closing lines expected **−5.6u**. The actual **+1.8u** is
0.6 SD of good luck: nowhere near enough to call an edge either way.

### By week (Model Board)

| Week of | Picks | W-L | Units |
|---|---|---|---|
| 16 Nov | 14 | 7-7 | +1.7 |
| 23 Nov | 30 | 10-20 | −9.0 |
| 30 Nov | 56 | 33-23 | **+15.1** |
| 7 Dec | 21 | 8-13 | −4.7 |
| 14 Dec | 3 | 1-2 | −1.4 |

Nearly all the profit came from one week, which happened to have the most picks.

## 2. Calibration: is the model's win % right?

| | Brier score (lower is better) | Log loss |
|---|---|---|
| Model win % | 0.247 | 0.697 |
| DraftKings close (no vig) | **0.232** | **0.658** |
| Locked price | 0.231 | 0.655 |
| 50/50 blend of model and close | 0.234 | 0.663 |

The model does worse than just reading the price, and averaging it with the market
still does worse than the market alone. In points: the model makes the picked team
**+2.9** on average, the closing spread said **−1.3**, and the actual average margin
was **−0.2**. Average miss on the final margin: model 9.7 pts, closing spread 9.2 pts.

**Favourites:** model +8.1, market +4.7, actual +4.6. The market was right and the
model overrated favourites by about 3.5 points.
**Underdogs:** model −1.3, market −6.1, actual −4.0. Dogs did beat the closing spread
by about 2 points (38-31 ATS). But the dogs the model liked most did *no* better,
so the credit probably goes to the dog lane and checklist, not the ratings.

### Bigger gap, better results? No.

| Model minus market (win-% pts) | Picks | Model | Market | Actual | ROI |
|---|---|---|---|---|---|
| ≤ 5 | 8 | 50% | 46% | 50% | +25% |
| 5–10 | 45 | 55% | 47% | 49% | +3% |
| 10–15 | 29 | 59% | 46% | 41% | −11% |
| 15–20 | 25 | 68% | 50% | 52% | −5% |
| > 20 | 17 | 63% | 36% | 47% | +18% |

The model's average gap to the close is **13 points**. Even the smallest gaps are
far above the 3-point `min_value_pts` gate, so in practice the gate filters nothing.

## 3. Line movement

| Picked side's implied win % | Open | At our lock | Close |
|---|---|---|---|
| Average | 49.5% | 48.0% | 47.9% |

- Between the open and our lock, the market moved **away** from the pick 75 times
  and toward it 33 times.
- After the lock it was about even: 45 away, 39 toward.
- Betting the opener instead would have been *worse* (−6.7% expected return vs
  −4.5%). Moving the lock earlier won't fix this.

When the line moves away from a team before we lock, the market usually knows
something the model doesn't (injuries, lineup news, sharp money), and the close
mostly stays there. Picks where the line moved more than 3 points away from our
team went 16-24, **−4.7u**.

## 4. Splits (Model Board, 1u moneyline)

| Split | Picks | W-L | Market expected | Units | ROI | ATS |
|---|---|---|---|---|---|---|
| Favourites | 55 | 35-20 | 64% | −2.6 | −5% | 24-31 |
| Underdogs | 69 | 24-45 | 31% | +4.4 | +6% | 38-31 |
| **−300 to −200** | 31 | 17-14 | 67% | **−6.9** | **−22%** | **9-22** |
| −199 to −150 | 24 | 18-6 | 61% | +4.3 | +18% | 15-9 |
| +150 to +199 | 33 | 13-20 | 35% | +3.3 | +10% | 17-16 |
| +200 to +300 | 36 | 11-25 | 28% | +1.1 | +3% | 21-15 |
| True home | 41 | 27-14 | 55% | +8.9 | +22% | 21-20 |
| True road | 46 | 17-29 | 38% | −1.5 | −3% | 24-22 |
| Neutral site | 37 | 15-22 | 46% | −5.6 | −15% | 17-20 |
| November | 45 | 18-27 | 45% | −6.8 | −15% | |
| December | 79 | 41-38 | 47% | +8.6 | +11% | |

The clearest pattern is **heavy favourites (−200 to −300)**. That's where the model
is most overconfident (79% vs the market's 67%), they won less than the market
expected, and they went 9-22 against the spread. The Top 3 heavy favourites were
also slightly negative (−1.0u).

Home and neutral splits point opposite ways on the Top 3 board (home −23%, road
+15%), so I'd treat them as noise.

**Top 3 by rank:** #1 16-12 (+1.6u), #2 11-15 (+2.1u), **#3 9-11 (−5.3u)**. Seven v1
Top 3 picks had no model value; v2's gates now stop that.

## 5. The checklist, one check at a time

"Over market" = actual wins minus the wins the closing line expected. This
controls for price, which raw win % doesn't.

| Check | Side | Passed: picks, over market, ROI | Failed: picks, over market, ROI |
|---|---|---|---|
| Free throws | Dog | 25, **+3.3**, **+34%** | 44, −0.8, −9% |
| Free throws | Fav | 23, −1.8, −14% | 32, +1.4, +2% |
| Guards / turnovers | Dog | 26, **+2.5**, **+24%** | 43, 0.0, −4% |
| Guards / turnovers | Fav | 20, +0.2, −1% | 35, −0.6, −7% |
| Schedule / fatigue | Dog | 14, **+2.9**, **+59%** | 55, −0.4, −7% |
| Schedule / fatigue | Fav | 8, −0.2, −5% | 47, −0.3, −5% |
| Rebounding | Dog | 18, −0.7, −17% | 51, +3.2, +15% |
| Rebounding | Fav | 13, +1.7, +17% | 42, −2.2, −11% |
| Shooting profile | Dog | 34, −0.4, −9% | 34, +3.1, +25% |
| Shooting profile | Fav | 39, +1.7, +3% | 16, −2.1, −23% |
| Ratings lag | All | 103, +3.7, +6% | 19, −0.8, −14% |
| Motivation | All | 2 passes | — |

- **Working (for underdogs):** free throws, turnovers and rest. Each one picked
  dogs that won about 3 more games than the market expected.
- **Mixed:** rebounding helped favourites but hurt underdogs. Shooting profile
  helped favourites and ran backwards for dogs (v3 already scores it for
  favourites only).
- **Not doing anything:** Motivation (2 passes in 124) and Roster continuity
  (never scored). Ratings lag passes 83% of the time, so it's close to a free
  point, though v3 stops scoring it after 15 Dec.
- **Not one check moves the closing line.** Expected return against the close is
  −4% to −5% for every check, passed or failed. None of these checks found picks
  the market later agreed with.

### v3 points, scored after the fact on the v1 picks

| v3 points | Picks | W-L | Market expected | Units | ROI |
|---|---|---|---|---|---|
| 0–1 | 11 | 2-9 | 30% | −4.6 | −41% |
| 2–3 | 62 | 27-35 | 45% | −3.0 | −5% |
| **4–5** | 36 | 20-16 | 49% | **+6.4** | +18% |
| **6+** | 15 | 10-5 | 56% | **+3.0** | +20% |

v3's "4 points to play" cut-off would have kept 51 of these plays (30-21, **+9.4u**)
and dropped 73 (−7.6u). **Big caveat:** the v3 weights were chosen by looking at
these same picks, so this is in-sample and overstates the edge. Even the 4+ group
has −4.8% expected return against the close. Fresh v3 picks are the only real test,
and there are 2 so far (both lost).

## 6. What to do about it

Ranked by how much I think they matter.

1. **Make closing-line value the headline number.** Win/loss on 124 picks is mostly
   noise (±13u). "Did we beat the close?" settles in about a quarter of the picks.
   Run `db/closing_lines.sql` in the Supabase SQL editor first: the `close_ml` /
   `close_spread` columns don't exist yet, so the line-movement report re-fetches
   from ESPN on every run and nothing gets stored.
2. **Pull the model's probabilities toward the market before checking value.**
   Today the model's probabilities are worse than the price. A blend like
   `p = 0.3 × model + 0.7 × market` with a value gate of about 2–3 points would cut
   the false "value" flags caused by the 13-point average overconfidence. The
   regression above puts the model's weight near zero right now, so start low and
   only raise it if CLV improves.
3. **Tighten or drop the −200 to −300 favourite lane.** This is the clearest
   failure: −6.9u, 9-22 ATS, and the model's worst overconfidence. A lane of −150
   to −200 kept the good part (+4.8u on 25). Small sample, but the logic fits too:
   the model is stretched furthest on big favourites.
4. **Add a steam guard.** Skip, or flag, a pick when the line has moved more than
   about 3 win-% points against our team since the open. Those picks went 16-24
   (−4.7u), and a move that size usually means news the model can't see.
5. **Lean on the underdog checks.** Free throws, turnovers and rest are the only
   checks with consistent positive results for dogs. A dog that passes at least
   two of them is worth tracking as its own split.
6. **Clean up the checks that do nothing.** Motivation (2% pass rate) and Roster
   continuity (never scored) add clutter to the cards without adding signal. Either
   wire in returning-minutes data or hide them.
7. **Judge v3 only on new picks.** Its in-sample results look good, but they're
   fitted to this same data. Give it about 75–100 graded picks and judge it on CLV
   before making more weight changes.

## Method notes

- Unit math: 1u on the moneyline at the locked price; "as bet" uses the saved
  split stakes (42 underdog plays had one saved; the rest are plain 1u moneylines).
- ATS uses DraftKings' closing spread for the picked team, at its closing spread
  price (−110 if missing).
- No-vig probability = each side's implied probability divided by the two-sided
  total. Expected return vs close = no-vig close prob × (1 + payout at our price) − 1.
- ESPN prices were checked with the same favourite/underdog guard as
  `cbb_matchups` (no swaps were needed).
- Projected margins come from the saved model win % with `MARGIN_SD` = 11.
- 90% ranges are bootstrap intervals on ROI (10,000 resamples).
