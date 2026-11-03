# Interview preparation: H TO H Partners quant research take-home

This is your study guide for the 45-minute walkthrough. It covers what the two strategies do and why, every number
you might be asked about, what we tried and dropped, what we never did, the hard questions an interviewer is likely to
ask, and the code changes they may ask you to make live. Every number here is after costs and comes from the unmodified
`harness_public.py` or from a saved research output in this repository.

Read sections 1 to 4 until you can say them without notes. Practise section 7 with the code open.

---

## 1. The 60-second version

**Task 1 (Nifty futures).** On Nifty, the money is made overnight and given back during the day. On the 2017 to 2020
bars the close-to-open gap earned +38.7% a year (t = 6.1) while open-to-close lost -25.3% a year (t = -3.0), with the
same signs every year. So we hold the future overnight only, and only when that premium is strongest: the index is above
its 20-day and 100-day averages of completed daily closes and above today's opening level. We decide on the 14:30 bar
(fill 14:45) and exit on the 09:15 bar the next morning (fill 09:30). Otherwise we sit in cash at 6%.
Result: Sharpe 2.356, CAGR 16.06%, max drawdown -4.14%, 314 trades (65 a year).

**Task 2 (NSE momentum).** Stocks that outperformed over 3 to 9 months tend to keep outperforming. We rank stocks on
the average of two momentum signals, raw returns and residual returns (what's left after removing the three biggest
common factors), over 63, 126 and 189 days. We hold the top 15, keep a name while it stays in the top 30, never buy a
name more than 15% below its recent high, use a 15% trailing stop, and sell everything when an equal-weight index of
the whole universe falls below its 100-day average. Result: Sharpe 2.117, CAGR 48.09%, max drawdown -16.31%,
299 trades (129 a year).

**Both beat the bar.** Task 1 needs Sharpe > 1.0 and drawdown better than -15%. Task 2 needs Sharpe > 1.9 and
drawdown better than -25%.

**The honest one-liner.** "Both clear the bar in-sample. Task 1 should hold up, because the effect is simple, persistent
and not sensitive to its settings. Task 2 is the weaker one: most of its return is small and mid-cap market exposure in
one strong market, and I'd expect a hidden-period Sharpe around 0.7, not 2.1. The report says so."

---

## 2. The rules, and how we comply

| Rule (email / README) | How we comply |
|---|---|
| No look-ahead: decide with data up to t, act at t+1 | Task 1 averages use completed days only (`.shift(1)` on daily closes); harness look-ahead check OK; audits re-ran 592 truncations and 50 future-noise tests with identical positions. Task 2 uses only `hist`, which the harness cuts at `date`; identical orders on truncated data and with randomised future prices. |
| At most 6 tunable parameters, all in PARAMS | Task 1: 4. Task 2: 6. A 7th setting, the number of statistical factors (N_FACTORS = 3), was compared at 1 and 3, so the report lists it with a sensitivity check (1: 2.20, 2: 2.26, 3: 2.12, 5: 2.19). The email allows more than 6 with a sensitivity check; the harness rejects more than 6 keys in PARAMS, so it is a module constant. |
| No hard-coded dates, deterministic, no external data, no file reads | Checked by the rule book (21 of 21 pass for each task). No randomness at all. |
| Runs in under 10 minutes on a laptop | Task 1 under 1 s; Task 2 about 16 s. |
| Task 1: 1x max, signal on close, fill next open, first 200 bars flat | Positions are 0 or +1 (long only). Harness handles fills and warm-up. |
| Task 1 costs | 0.025% per side; roll 0.05% (2 sides) the day after holding through a monthly expiry; carry pos x (6% - 1.3%) / 252 per night (shorts would receive it); cash earns 6% a year always; Sharpe is measured over 6%. |
| Task 2: long only, max 15 names, max 15% per new buy, no leverage, 0.2% per side, idle cash earns 0 | Base weight 1/15 = 6.7%, scaled down when the basket is unusually volatile; Sharpe measured against 0. |
| Use 2021 for warm-up only | Scored window starts 2 Mar 2022; with short history the code uses only the lookbacks that fit (nothing is bought before 64 days of history). |
| Short sessions (Muhurat 2021-11-04 in the file; 2024-03-02, 2024-05-18, 2025-10-21 later) | Entry and exit trigger on the first bar at or after their time each day, so any session length works. See section 6. |
| Corporate actions (SPLPETRO in the file; ABFRL, STAR, INDIAGLYCO, ALLCARGO later) | Any stock with a one-day move above 35% in its lookback is ineligible, so we never buy into one. If we hold a name on its event day, the stop or the next ranking sells it; a synthetic -50% day on one holding cost 4.2% of equity and broke nothing. |

---

## 3. Task 1 in depth

### The idea and the economics
- Overnight holders carry risk they cannot trade out of: news (US markets, global macro, results) arrives while India
  is closed. They get paid for it. During the session, leveraged intraday longs must be squared off, and the opening
  auction tends to overshoot (the 09:15 bar alone averaged -7.2 bp).
- The premium is concentrated in uptrends: about +19 bp a night above the 20-day average (t = 8.5), +10 bp below
  (t = 1.7, not significant).
- It's larger after up days: buying pressure during the session carries into the next open.
- Per traded night: +21.0 bp gross against a 6.9 bp hurdle (5 bp round trip plus 1.9 bp carry), +14.2 bp net.

### The code, line by line (what to say)
- `_sma_of_completed_days`: groups bars by day, takes each day's last close, rolls an n-day mean, then `.shift(1)` so
  today's bars only see averages of days that have finished. Without the shift, today's close would leak into today's
  decisions.
- `day_open`: today's first-bar open. At the 14:30 decision bar it is already in the past.
- `uptrend`: close above both averages and above today's open. NaN comparisons are False, so warm-up is flat.
- The loop with `exit_done` / `entry_done`: on each new day both reset. The first bar at or after `t_out` (09:15) sets
  the position to 0, which fills at 09:30. The first bar at or after `t_in` (14:30) sets it to 1 if `uptrend`, which
  fills at 14:45. "At or after" (not "equal to") is what makes short or odd sessions safe.

### Why these timings
- **14:30 entry:** the latest decision that still fills before the close under a 2-bar delay (14:45, 15:00 or 15:15).
- **09:15 exit decision (09:30 fill):** exits at a continuous-trading price instead of the 09:15 opening-auction print.
  Exiting at the 09:15 open scored higher (2.70; idea R1) but relies on filling at the auction price, so we kept 09:30
  for realism. Be ready to discuss this trade-off.
- **20 / 100 days:** 20 is the middle of a plateau; 100 comes from the gap study (the premium is insignificant below
  the 100-day average). The 50-day cell scored higher and we did not take it.

### Numbers to know

| | Sharpe | CAGR | Max DD |
|---|---|---|---|
| As submitted | 2.356 | 16.06% | -4.14% |
| 1-bar fill delay | 2.175 | 15.3% | -3.8% |
| 2-bar fill delay | 1.720 | 12.9% | -4.2% |
| 2x costs | 1.497 | 12.2% | -4.5% |
| Zero costs (gross) | 3.176 | 20.1% | -3.8% |
| Development 2017-2020 | 2.49 | 15.4% | -1.6% |
| 2021-Jan 2022 (holdout, already used) | 2.16 | 18.2% | -4.1% |
| Best year (2020) removed | 1.56 | | |
| Always long Nifty | 0.53 | 14.9% | -38.3% |

- Year-wise return: 2017 4.72%, 2018 11.18%, 2019 10.36%, 2020 33.22%, 2021 18.33%, Jan 2022 1.34%.
- Year Sharpe: 0.15, 2.09, 1.26, 4.68, 2.19, 1.86.
- Cost curve (bp per side: Sharpe): 0: 3.18, 1: 2.85, 2.5 (harness): 2.36, 3.75: 1.93, 5: 1.50, 7.5: 0.61.
- Turnover 130x notional a year; time in market 4.24% of bars; about 65 nights held a year; carry 1.2% a year.
- Bootstrap 90% interval for Sharpe: 1.41 to 3.26.
- Sensitivity: every fast/slow average pair from 5 to 60 days by 50 to 200 days scores 2.03 to 2.68.

### Why the CAGR is "only" 16% and time in market 4%
- 4% is measured in 15-minute bars: about 65 nights a year, roughly 4 of 25 bars each.
- CAGR = 6% cash + about 10% from the edge. Holding more nights adds nights that earn about zero after costs:
  removing the up-day condition doubles trades (608) and adds just 0.8 CAGR points, at Sharpe 1.73.
- The reference makes 23.3% CAGR at Sharpe 1.22 by being in the market 55% of the time. That is mostly market
  exposure. With positions capped at 1x we cannot scale our edge up.

### Risks (what would break it)
- The overnight premium fades, or doesn't carry from the spot index to futures.
- Costs rise: at 2x costs Sharpe is 1.50; at 7.5 bp per side it's 0.61.
- Calm grind-up markets earn about the cash rate (2017: Sharpe 0.15).
- A crash that starts from an up day in an uptrend: one night can cost a full gap.
- Concentration: 2020 is 52% of the profit; Sharpe over 2017 to 2019 alone is 1.25.

---

## 4. Task 2 in depth

### The idea and the economics
- Momentum: news diffuses slowly, investors under-react, institutional buying builds over months.
- Raw momentum rides broad leadership but crashes when a crowded cluster sells off together. Residual momentum
  (Blitz, Huij and Martens 2011) avoids cluster crashes but lags high-beta rallies. Against a random-pick benchmark,
  each added skill in two of our three periods, in different periods, so we rank on their average.
- Momentum's known failure is a broad sell-off. Idle cash earns 0 here, but Sharpe is measured against 0, so stepping
  aside costs no Sharpe.

### The code, piece by piece
- `_risk_on`: equal-weight index of daily returns of every stock (clipped at +-20% so a corporate-action spike can't
  move it), compared with its own `regime_days` average. Below it: sell everything, buy nothing.
- `_scores`: eligibility = 60-day median traded value at least Rs 10 crore (the README's own liquidity line), at
  least 40 traded days, full history, positive 63-day return, no single-day move above 35% in the lookback.
  - Raw momentum = return over each horizon (using last traded prices, so a missing day can't hide a jump).
  - Residual momentum: demean the daily returns, take the top 3 principal components with an SVD, regress each
    stock on those factor returns, keep the residuals (including each stock's own intercept, its idiosyncratic drift),
    and score the sum of residuals over each horizon divided by residual volatility x sqrt(horizon), a t-statistic.
  - Score = average of the raw percentile ranks and the residual percentile ranks. The tiny `1e-6 x` term breaks exact
    ties by the 189-day return so results never depend on alphabetical ticker order.
- `_basket_vol_scale`: Barroso and Santa-Clara (2015) volatility management. Today's top-15 basket volatility over 126
  days, compared with the median of every value seen so far. New buys are scaled down when it's above normal.
  In-sample it is worth about +0.04 Sharpe either way (within noise); we keep it as crash insurance.
- `orders`: sell holdings ranked worse than 30 (`hold_rank`) or ineligible; buy top-15 names we don't hold, but only if
  the close is within 15% of the 63-day high (we never buy what our own stop would call broken); place a stop-sell 15%
  below the highest close since entry for every holding.
- `tail`: only the last 260 rows are used for speed; it extends automatically if you set a longer lookback.

### Numbers to know

| | Sharpe | CAGR | Max DD |
|---|---|---|---|
| As submitted | 2.117 | 48.09% | -16.31% |
| 1-day / 2-day delay | 2.13 / 2.05 | | |
| 2x costs | 1.953 | 43.6% | -16.9% |
| Zero costs (gross) | 2.281 | 52.7% | -15.7% |
| Mar 2022 to Sep 2023 | 2.07 | 40.7% | -16.3% |
| Oct 2023 to Jun 2024 (holdout, used) | 2.21 | 64.6% | -15.3% |
| Best year (2023) removed | 1.21 | | |
| Monthly rebalancing | 1.88 | 39.0% | -16.4% |
| Only the 317 names liquid at the start | 1.82 | 36.7% | -14.2% |
| Nifty 50 buy and hold | 1.26 | +44.6% total | -15.3% |

- Year-wise: 2022 (from March) 17.72%, 2023 82.55%, 2024 (to June) 15.92%. Year Sharpe 1.16 / 3.72 / 1.29.
- Turnover 16.8x equity a year; cost drag about 4.7 CAGR points; average hold 21 days; time invested 75% (about 96%
  whenever the regime is on).
- Exits: 189 by ranking or regime, 110 by stop. Win rate 49%, average trade +4.86%.
- Top 10 trades = 69% of summed trade P&L: TITAGARH +143%, ANANDRATHI +132%, CUPID +130%, RECLTD +124%, JWL +96%,
  BECTORFOOD +84%, MAZDOCK +82%, BSE +72%, NEWGEN +71%, JBMA +69%.
- Bootstrap 90% interval for Sharpe: 0.88 to 3.51.
- Grids: n_pos x stop and regime x hold, 18 cells, Sharpe 1.57 to 2.22 (13 of 18 above 1.9), every cell keeps
  drawdown better than -25% (worst -24.0%).

### "Why didn't you beat their 51.6% CAGR?"
- The bar is Sharpe > 1.9 and drawdown better than -25%. We beat both: 2.12 vs 1.93, -16.3% vs -23.9%.
- We had versions at 52 to 54% CAGR: no trailing stop (2.20 / 53.6% / -20.0%), no near-high entry check (2.21 / 52.3%
  / -17.4%). We turned them down because the extra return came with a deeper drawdown and no extra edge over random
  picks, and the email says the hidden period is tougher and judged risk-adjusted.
- With a 1x cap and idle cash at 0%, CAGR roughly tracks exposure. Matching 51.6% would have meant more drawdown,
  not more skill.

### Risks (what would break it)
- Leadership does not repeat: without 2023 the Sharpe is 1.21; before April 2023 it's 0.79.
- A few big winners don't appear (top 10 trades are 69% of trade P&L).
- Survivorship flatters us (section 5).
- Stops get gapped through on news days (8 of 110 stop exits came on days that opened more than 5% below the
  previous close).
- Whipsaw: the regime index oscillating around its average forces repeated sell-everything exits at 0.4% round trip.
- Capacity: in our judgement 0.2% a side is credible only for small capital in mid and small caps.

---

## 5. Survivorship bias, dividends and other data issues

**Survivorship.** The universe is the set of names liquid in October 2026. Two channels flatter a long-only momentum
book:
1. Dead names are missing: stocks that were liquid in 2022 to 2024 and later collapsed, delisted or dried up. Many
   collapses are former momentum names.
2. Late bloomers are present because they succeeded: a small cap that ran up and only became liquid later.

What we measured: running the strategy only on the 317 names already liquid at the start gives Sharpe 1.82, CAGR 36.7%,
DD -14.2%, against 2.12 / 48.1% / -16.3%. That's an upper bound on channel 2 (a smaller pool also hurts). Channel 1 can't
be measured from this data. The proper fix: rebuild a point-in-time universe from NSE bhavcopy archives including
delisted symbols, or from historical index constituents, and re-run unchanged; or inject synthetic dead names at the
historical delisting rate. Note that the hidden universe is also chosen as of October 2026, so the bias flatters the
hidden run too. Our daily Rs 10 crore liquidity filter reduces channel 2 but does not remove it: idea #22 in
failed_ideas.md shows 67% of one variant's gain came from two late-blooming small caps.

**Dividends.** Prices are split and bonus adjusted but not dividend adjusted, and the harness credits no dividends.
So our results match what is scored. Effects: a high-yield stock's momentum is understated by roughly its yield over
the lookback (small next to the 50 to 150% moves of top-ranked names), and an ex-dividend drop moves a holding closer
to its stop. We can't fix it: dividend data would be external data, and an ex-date drop looks like any other gap down.
For Task 1, the futures carry already nets off the 1.3% index dividend yield.

**Futures vs spot (Task 1).** We trade futures but the data is the spot index; the harness models futures as spot plus
carry. Real futures add basis noise and, at the open, a separate pre-open auction. That's one reason we exit at 09:30,
not at the 09:15 auction print.

**Expiry nights.** We held 13 of 58 expiry nights. They earned 10.4 bp gross against about 12 bp of roll, carry and
costs, roughly break-even, worth about 0.13% a year to avoid. The strategy cannot know expiry dates within the rules:
the expiry file isn't passed to `positions()`, and the expiry weekday changes in September 2025 (Thursday to Tuesday),
so a weekday rule would amount to a hard-coded date.

---

## 6. Edge cases the interviewer may probe

- **Muhurat / short sessions (Task 1).** Because both triggers use "first bar at or after", a 3-bar evening session
  (for example 18:15 to 18:45) triggers the exit and the entry check on its first bar. If the signal is still long, the
  position is simply held through. A 13:45 to 14:30 session buys at the next day's 09:15 open and sells at 09:30, about
  -12 bp once. Nothing crashes.
- **Days with fewer than 25 bars or bars with fewer than 15 one-minute candles.** Nothing in the code assumes 25 bars.
- **First 200 bars.** Forced flat by the harness; our averages are NaN there anyway.
- **Task 2 first call.** The harness calls `orders()` on the close before 2 March 2022, with about 10 months of history.
  Lookbacks longer than the history are skipped; the regime needs at least 21 days.
- **Corporate-action crash on a holding.** Covered in section 2 (about -4.2% of equity for a -50% day on one name).
- **A stock with no price on a day.** Orders on it lapse (harness rule); positions are valued at the last close.

---

## 7. Live coding: likely requests and the exact edits

Run `python harness_public.py task1 task1.py` (or task2) after each edit. Keep edits small and explain them aloud.

1. **Make Task 1 long-short.** Add a downtrend condition and use it at entry:
   ```python
   downtrend = (close < _sma_of_completed_days(bars, params['n_fast'])) & \
               (close < _sma_of_completed_days(bars, params['n_slow'])) & (close < day_open)
   ...
   pos, entry_done = (1.0 if uptrend[i] else (-1.0 if downtrend[i] else 0.0)), True
   ```
   Our audit ran a version like this: Sharpe 1.77, CAGR 22.6%, DD -4.5%. Say why it's worse: shorts are held overnight
   and pay the overnight gap, which averages positive even in downtrends; the carry they earn (4.7% a year) is smaller.
2. **Change the exit time.** Set `t_out` to 945 in PARAMS. The grid says 09:15 is best (09:45 scores lower).
3. **Exit at the 09:15 open instead of 09:30.** Decide flat on the last bar of the entry day (15:15) instead of the next
   morning. It scored 2.70 but fills at the auction price; explain why we didn't submit it.
4. **Add a stop to Task 1.** A stop at 1% below the entry never fires (2.356 unchanged); a 0.3% stop gives 2.363 / DD
   -3.63% / CAGR 15.70%. Positions are only 0/1, so the stop just sets `pos = 0.0` when the close falls below
   entry x (1 - stop).
5. **Task 2 monthly rebalancing.** Set `'rebalance': 'monthly'` in PARAMS. Sharpe 1.88. Stops still run daily.
6. **Change n_pos.** `'n_pos': 10` (keep hold_rank at 2x): Sharpe 1.86, DD -19.7%. Fewer names, more concentration.
7. **Use Nifty 50 for the regime.** In `orders`, replace `_risk_on(close, ...)` with
   `hist['nifty']['close'].iloc[-1] > hist['nifty']['close'].iloc[-params['regime_days']:].mean()`. Sharpe 1.96,
   DD -16.9%, CAGR 43.5%. Nifty 50 turns later than mid and small caps.
8. **Stop-buy entries.** Replace the market buy with `{'symbol': s, 'side': 'buy', 'type': 'stop', 'trigger':
   float(hist['high'][s].iloc[-1]), 'weight': weight, 'max_positions': params['n_pos']}`. Sharpe 2.05, DD -14.4%.
9. **Remove the trailing stop.** Delete the loop that appends stop-sell orders. Sharpe 2.20, CAGR 53.6%, DD -20.0%.
10. **Remove volatility sizing.** Replace `_basket_vol_scale(...)` with `1.0`. Sharpe 2.15, CAGR 50.0%, DD -16.6%.
11. **Sector cap.** Can't be done faithfully: there's no sector data in the pack and external data is banned. Say so.
12. **Longer lookback (e.g. regime_days 300).** Works: the history window extends automatically.

Traps to avoid live: never use `.bfill()`, `shift(-k)`, centred rolling windows or full-sample statistics in Task 1;
never read `hist` beyond `date` (you can't anyway); keep PARAMS at 6 keys or fewer, or the harness raises an error.

---

## 8. How we guarded against overfitting (and where we didn't)

- **Locked holdout.** Before any research we locked Task 1 bars from 2021 and Task 2 dates from October 2023 (and Task 2
  development used only a random half of the symbols). We unlocked once. Our only clean out-of-sample numbers: the
  frozen designs scored **0.94** (Task 1, 2021) and **1.02** (Task 2, October 2023 to June 2024). Say these numbers if
  asked; they're in the report.
- **After the unlock** we kept improving, with acceptance rules written down before each test: the up-day condition
  (Task 1), the buy-side fix, and the raw + residual blend with daily evaluation (Task 2). Every one of those is
  disclosed as holdout-informed. The later Task 2 acceptance rules were written after seeing candidate results.
- **Random-pick benchmark.** For Task 2, we compare against the same strategy with persistent random scores. The full-
  window skill is about +0.27 Sharpe (beats 75% of random books), but the per-period figures move by 0.1 to 0.2 with
  the random seed, so differences of a few hundredths are noise.
- **Deflated Sharpe** (adjusts for how many backtests were tried, 30 to 200 trials): Task 1 1.08 to 1.40; Task 2 0.29
  to 0.74 (or 1.77 to 1.86 if trial dispersion comes from the parameter grid).
- **Benchmark regression.** Against an equal-weight index of all liquid names with the same regime switch, Task 2's
  alpha has t = 0.79. Most of the return is the regime-timed small and mid-cap market.
- **Plateaus, not peaks.** We never took the best cell of a grid; the report's grids show the chosen cells mid-grid.
  For the factor count, our chosen 3 is the lowest scorer of 1, 2, 3 and 5.
- **About 35 failed ideas** are listed with numbers in failed_ideas.md. In total we ran well over 100 backtests per task
  including grids, which is why the deflated Sharpe matters.

**Realistic hidden-period expectation (our judgement, from the audit):** Task 1 about 1.0 (0.6 to 1.3). Task 2 about
0.7 (0.3 to 1.1), with a drawdown near -25% possible.

---

## 9. What we tried that didn't work (headlines)

Full list with numbers: failed_ideas.md. The ones worth remembering:
- Task 1: every-night holding (0.27); long-short trend (best 0.81); Donchian breakout (lucky lookback, no plateau);
  volatility gates (throw away profitable calm nights); holding through the day (-8.6 bp per day, t -3.7); intraday
  short sleeve (0.44; the shorts lost before costs); a walk-forward regression (1.57: it traded twice as many nights,
  the extra ones only cleared costs on paper).
- Task 2: the template (DD fails the bar); Nifty 50 regime (turns late); soft regime; breakout entries; volatility-
  adjusted momentum (in this market the volatile names were the winners); 10% stop (whipsaws); monthly rebalancing
  (calendar luck); skip-month (more dependent on 2023 and on fill timing); no stop (deeper drawdown); close-based stop;
  buy-on-pullback; score smoothing; liquidity hysteresis (a survivorship bet); frog-in-the-pan; learned signal weights
  (1.96; equal weights are hard to beat with two years of data).
- Ablation (remove one component at a time): regime switch, 15 names and the stop all earn their place; the
  near-high check and volatility sizing are close to neutral in-sample.

---

## 10. What we did NOT do (and what to say)

- **No point-in-time universe.** We can't rebuild one without external data; we estimated the bias instead (section 5).
- **No dividend adjustment.** Not allowed (external data) and not scored; impact is small.
- **No real futures prices, basis or expiry calendar inside the strategy.** Not available to `positions()`.
- **No sector or industry controls.** No sector data in the pack.
- **No deep learning.** About 600 trading days for Task 2 and 1,200 nights for Task 1 is far too little to train a
  network that generalises; the two simple learning methods we did try (walk-forward regression, learned signal
  weights) both lost to the hand-built rules.
- **No fractional position sizing in Task 1.** The interface allows only -1, 0 or +1. Kelly says full size whenever
  the expected edge is positive and cash otherwise, which is what the trend gate does.
- **No short side in Task 2.** Long-only by the rules.
- **No transaction-cost model beyond the harness.** We stress-tested at 2x and at several cost levels instead.
- **The holdout was not kept clean to the end.** Say it plainly: we unlocked once, then improved with disclosure.

---

## 11. Hard questions and suggested answers

- **"Your Sharpe of 2.36 looks too good. Is it real?"** The edge is simple and documented (overnight premium), it's
  stable across every trend setting we tried (2.0 to 2.7), and it survives a 2-bar delay (1.72) and 2x costs (1.50).
  But half the profit is 2020, the frozen design scored 0.94 on the clean 2021 holdout, and we expect about 1.0 on
  new data.
- **"Isn't Task 2 just beta?"** Mostly, yes. The alpha against a regime-timed equal-weight index has t = 0.79. Our
  selection adds return more than Sharpe. The regime filter and the stop are what keep the drawdown at -16%.
- **"How do you know you didn't overfit?"** We don't fully. We locked a holdout, wrote acceptance rules before tests,
  compared against random picks, avoided best-cell choices, listed every failed idea, and computed a deflated Sharpe.
  The honest expectation is in the report.
- **"Why the 15% stop?"** It's drawdown insurance. Without it Sharpe is slightly higher (2.20) but drawdown deepens to
  -20% and the edge over random picks turns negative in 2023. 10% whipsaws; 15 to 20% is a plateau.
- **"Why daily evaluation if costs are 0.2% a side?"** The 15/30 rank buffer means daily evaluation rarely trades
  (16.8x turnover a year); it removes the dependence on which weekday you rebalance.
- **"Why 3 statistical factors?"** It strips market, size/beta and the dominant sector rotation. We compared 1 and 3;
  2 and 5 score higher (2.26, 2.19), so 3 is not a tuned best.
- **"What would you do with more time or data?"** A point-in-time universe from bhavcopy archives; real futures data
  with the actual expiry calendar; sector data for caps; a longer sample covering a real bear market.
- **"What if the hidden period is a bear market?"** Task 1 goes to cash below its averages and earns 6%. Task 2 sells
  everything when breadth breaks, but whipsaw around the regime line is its main risk.
- **"What did you build this with?"** Be straightforward about your tools and process: numpy and pandas only in the
  strategies; research scripts in the repository; if you used AI coding assistants for research or review, say how you
  used them and that every number came from your own harness runs.

---

## 12. Key files in the repository (not in the zip)

- `task1.py`, `task2.py`: the submitted strategies.
- `report.pdf`, `failed_ideas.md`: submitted documents. `research/make_report.py` rebuilds the report.
- `DECISIONS.md`: every design decision with evidence (D-001 to D-017).
- `LOOPS.md`, `research/RESULTS.md`, `research_log.md`: the research diary, in order.
- `research/audit/A2_explainability.md`: line-by-line explanations and walkthrough checks.
- `research/out/harness_task1.txt`, `harness_task2.txt`: the exact harness printouts.
- `research/ablation.py`, `research/out/ablation.json`: remove-one-component results.
