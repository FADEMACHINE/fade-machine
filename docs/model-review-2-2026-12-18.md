# FADE MACHINE strategy review: what works, what doesn't, and what to bet

Second review, 18 Dec 2026. The [first review](model-review-2026-12-18.md) looked only
at the picks the model made. This one also tests the model and every checklist item on
**every D1 game since 12 Nov** that had DraftKings lines. That's a much bigger sample,
and it answers "should I take more picks or fewer?"

## Data

- **Your record:** 124 graded Model Board plays and 74 Top 3 picks (19 Nov – 17 Dec),
  each matched to DraftKings' open and close lines from ESPN.
- **Every game:** 1,380 games with DraftKings lines and a final score (2,760 team
  sides), from ESPN's game summaries.
- **Before each game, using only earlier games:**
  - The MACHINE season ratings, refitted each day.
  - Season-to-date free throws, turnovers, rebounding and 3-point rate, from
    CollegeBasketballData box scores (8 API calls).
  - Rest and back-to-backs, from the schedule.
- The checks use the same thresholds as `cbb_value.RULES`. Each team needed at least
  3 games of box scores.
- **Limits:**
  - The every-game test uses the MACHINE season ratings, which approximate the
    CollegeBasketballData ratings the app uses for "Model value".
  - Returns are measured at the closing price. Picks lock at about 10:40 AM, and the
    first review found those prices were about the same as the close on average.

## The headline

**Your edge is in underdogs, specifically +150 to +300 underdogs that win the
free-throw or turnover battle. Favourites, the rest check and big "value" gaps are
where it leaks.** Take fewer, more targeted picks.

| Group (every game, at closing prices) | Sides | Win % | Market expected | Moneyline ROI | Covers |
|---|---|---|---|---|---|
| Every side in your lanes, bet blind | 792 | 48% | 49% | −6.4% | 49% |
| **Dog +150..+300 passing Free throws OR Turnovers** | **129** | **40%** | **32%** | **+20.9%** | **60%** |
| **…and the ratings agree** (ratings win % ≥ market's) | **85** | **45%** | **32%** | **+33.1%** | **66%** |
| …same, but the ratings disagree | 44 | 32% | 32% | −2.7% | 50% |
| Dog passing **neither** check | 224 | 27% | 31% | **−18.3%** | 50% |
| Favourite −200..−300 | 192 | 65% | 68% | −8.9% | **41%** |

It survived both robustness checks:

| Dog FT-or-TO **and** ratings agree | Sides | Moneyline ROI | Spread ROI | Covers |
|---|---|---|---|---|
| All | 85 | +33.1% | +25.5% | 66% |
| Leaving out every game the model actually picked | 50 | +18.7% | +29.6% | 68% |
| November only | 54 | +37.2% | +34.2% | 70% |
| December only | 31 | +26.0% | +10.4% | 58% |

90% range on moneyline ROI: **+7% to +60%**. That's wide, but above zero.

## What's working best

1. **Underdogs with a free-throw edge.** Dogs passing the FT check beat the market
   by about 8 wins in 82 (+25.7% ROI, 62% covers). This matches your own picks
   (+33.6% on 25), and it still holds with the model's picks left out (+18.2%).
   Getting to the line and making free throws keeps an underdog close and lets it
   win late.
2. **Underdogs with a turnover edge.** +18.5% on 57 sides, and +24% in your picks.
   Fewer giveaways means fewer easy points for the better team. It's weaker in
   December, so treat it as the second-best signal.
3. **Ratings as a yes/no check, not a size-of-edge number.** For those underdogs,
   requiring the ratings to merely *agree* (ratings win % at or above the market's)
   took ROI from +21% to +33%. When the ratings disagreed, the same dogs broke
   even. Use agreement as a filter; don't demand a big gap.
4. **The split bet for underdogs.** On the best group it returned +29%, between the
   moneyline (+33%) and the spread (+26%), while losing far less in the bad weeks.
   Keep it.

## What's working worst

1. **Favourites, especially −200 to −300.** Across every game they covered only 41%
   (78-114). In your picks: −6.9u and 9-22 against the spread. The market already
   prices good teams fully, and the ratings overrate them by about 3.5 points.
   Checks don't rescue them either: favourites passing the free-throw check lost
   13.5%, and favourites with 4+ check points lost 11%.
2. **The Schedule / fatigue check.** It's worth 2 points in v3, but across every game
   rest-edge sides **lost** about 17–19% (106 sides). Your picks showed +59% on just
   14 rest-edge dogs. That was luck, and it's the main reason v3 looked better than
   it is.
3. **Big model "value".** Bigger gaps between ratings and market did not win more,
   in your picks or across every game. On its own the ratings model is clearly worse
   than the market:

   | | Brier (lower is better) | Average miss on final margin |
   |---|---|---|
   | Market close | **0.1725** | **9.3 pts** |
   | Ratings alone | 0.198 | 10.7 pts |

   Probability accuracy improves the lower the ratings weight goes (0.1 beats 0.3).
   So the value number misleads you when it's big.
4. **Rebounding and Motivation.** Rebounding does roughly nothing in either sample.
   Motivation almost never fires (2 times in 124 picks).
5. **Underdogs failing both checks:** −18% across 224 sides. These are the
   "cheap price, no reason" bets to cut first.

## Expand or shrink?

**Shrink.** Every way of narrowing the list toward the dog checks improved results;
widening it toward favourites or big value gaps hurt.

| Selection | Per day | Moneyline ROI |
|---|---|---|
| Every in-lane side | ~22 | −6.4% |
| Current-style: any dog | ~10 | −4.0% |
| Dog with FT or TO | ~3.6 | +20.9% |
| **Dog with FT or TO, ratings agree** | **~2.4** | **+33.1%** |
| Dog with FT **and** TO | ~0.3 | +46.7% (10 sides, too few to trust) |

Two to three picks a day is the sweet spot. Going tighter (needing both checks)
leaves too few picks to trust or to make the bankroll grow.

### About "hit rate"

Hit rate and profit pull in different directions. Favourites hit 60–65% and still
lose money; these +150 to +300 dogs hit about 40–45% and make money, because each
win pays 1.5–3 units. To **raise the hit rate**, bet the same dogs **on the spread**:
they covered 60–66% of the time. Your split bet already does part of this.

## The strategy going forward

**"Underdog Edge": shrink to the spots that work.**

1. **Underdogs only, +150 to +300.** Drop favourites from plays and from the Top 3.
   Keep tracking them on the page if you like, but don't bet them.
2. **Need Free throws OR Turnovers to pass.** Those are the only two checks that
   held up in both samples.
3. **Need the ratings to agree.** Ratings win % at or above the market's no-vig win %.
   This replaces "value ≥ 2 points". Under the v4 blend (30% ratings), a 2-point bar
   needs a ratings gap of about 13 points, which filters on the wrong thing.
4. **Stop scoring Schedule / fatigue** (weight 0), and drop Rebounding to 0. Keep
   both visible on the cards if you want the context.
5. **Bet the split** (current setting): about 0.48u moneyline and 0.52u spread when the
   spread is priced at −110. If a steadier hit rate matters more than ROI, go spread-only.
6. **Flat 1 unit, no increases until it proves itself.** Judge it after 100 new
   graded picks, mainly on whether it beats the closing line. Revert if those picks
   are winning less often than the market expected.
7. **Expect the edge to shrink as the season goes on.** December was weaker than
   November everywhere. Early-season lines lean on preseason guesses, and that's
   when a stats-driven checklist is most useful. Re-check in late January.

### Caveats

- 36 days and about 85–130 qualifying sides.
- I tested around 20 splits. Some good-looking ones will be luck, which is why only
  signals that held up both with the picked games left out and in both months are
  recommended. The "ratings agree" filter was found during this review, so it's the
  least proven part.
- The every-game test approximates the app's ratings with the MACHINE season
  ratings.

## Addendum: moneyline vs spread vs combo on Underdog Edge picks

These are the same Underdog Edge picks bet three ways, 1 unit of risk each. The
combo bets the spread and puts what it would win on the moneyline (about 0.48u
moneyline and 0.52u spread at −110), so a dog that loses but covers breaks even.
"Max drawdown" is the biggest drop from a high point, in units.

**Every game, closing prices (85 picks):**

| Bet type | Hit rate | Units | ROI | 90% range | Max drawdown | Longest losing run | Return per unit of swing |
|---|---|---|---|---|---|---|---|
| Moneyline only | 45% | **+28.2** | **+33.1%** | +6..+60% | 6.4u | 5 | 0.22 |
| Combo | 48% (+18 break-evens) | +24.5 | +28.8% | +9..+48% | 3.8u | 3 | 0.27 |
| Spread only | **66%** | +21.7 | +25.5% | **+10..+41%** | **3.5u** | **3** | **0.28** |

**ROI on the other samples:**

| Sample | Moneyline only | Combo | Spread only |
|---|---|---|---|
| Leaving out games the model picked (50) | +18.7% | +24.0% | **+29.6%** |
| November (54) | **+37.2%** | +35.3% | +34.2% |
| December (31) | **+26.0%** | +17.6% | +10.4% |
| Your logged plays that qualify, at locked prices (47) | **+27.7%** | +20.2% | +13.6% |
| Every dog +150..+300, no filter (353) | −4.0% | −0.3% | +3.2% |

**What this says:**
- **Moneyline only** made the most money in 4 of 5 samples, but with the biggest
  swings: roughly twice the drawdown, longer losing runs and the widest range.
- **Spread only** is the steadiest and has the highest hit rate (60–68%). It's the
  only one whose 90% range stays above zero in both the full and independent samples.
  But it was the weakest in December and on your own picks.
- **The combo** lands between the other two in every sample. It's never the best,
  never the worst, and keeps drawdowns close to spread-only.
- The combo was the first default. The 75/25 mix below replaced it.

## Addendum 2: the 75/25 mix, now the #1 model

The combo sizes its legs from the spread price. A fixed split is simpler and did a
little better, so the app now bets underdogs as a **mix: 75% of the unit on the
spread, 25% on the moneyline**. A +200 dog at +5.5 (−110) pays **+1.18u** if it
wins outright, **+0.43u** if it loses but covers, and **−1u** if it doesn't cover.

Share of the unit on the spread, same 85 picks at closing prices:

| Spread share | Units | ROI | Max drawdown | Longest losing run | Return per unit of swing | Not picked (50) | Nov (54) | Dec (31) | Your logged plays (47) |
|---|---|---|---|---|---|---|---|---|---|
| 0% (moneyline only) | +28.2 | +33.1% | 6.4u | 5 | 0.221 | +18.7% | +37.2% | +26.0% | +27.7% |
| 50% | +24.9 | +29.3% | 3.9u | 5 | 0.268 | +24.1% | +35.7% | +18.2% | +20.7% |
| 70% | +23.6 | +27.8% | 3.6u | 3 | 0.283 | +26.3% | +35.1% | +15.1% | +17.8% |
| **75%** | **+23.3** | **+27.4%** | **3.5u** | **3** | **0.286** | +26.8% | +34.9% | +14.3% | +17.1% |
| 80% | +23.0 | +27.0% | 3.5u | 3 | 0.287 | +27.4% | +34.8% | +13.5% | +16.4% |
| 90% | +22.3 | +26.3% | 3.4u | 3 | 0.287 | +28.5% | +34.5% | +12.0% | +15.0% |
| 100% (spread only) | +21.7 | +25.5% | 3.5u | 3 | 0.282 | +29.6% | +34.2% | +10.4% | +13.6% |

- Return per unit of swing is flat from 70% to 90%, so the exact share matters
  less than not going all one way. 75% keeps the spread's small drawdowns and
  short losing runs while keeping some of the moneyline's upside.
- The moneyline and spread results move together (correlation 0.63), so mixing
  smooths results less than two unrelated bets would.
- **In the app:** the 75/25 mix is the #1 model and is how new underdog picks are
  bet. Spread only and moneyline only are tracked side by side on the same picks
  for reference. The live records count Underdog Edge picks only (rules v5 on).
  Until the first one is graded, the page shows this backtest, labelled as one.
  Change the bet type or the share in Master Settings (How underdogs are bet).
- Expect less live. The filter was chosen on this data. A realistic spread cover
  rate is 55–58%, which is roughly +5% to +10% ROI, not +27%.
