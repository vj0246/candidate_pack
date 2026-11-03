# Indian equities and F&O: what I learned on the H TO H take-home (Oct to Nov 2026)

A compact memory of lessons from about 150 backtests on Nifty 50 15-minute bars (Apr 2017 to Jan 2022) and 555 NSE
stocks daily (Mar 2022 to Jun 2024). Every number is after costs. These are findings on one sample, not laws: treat
them as strong priors to re-test, not facts.

## Costs and accounting (know these cold)
- Nifty futures as modelled: 0.025% per side; roll = 2 sides (0.05%) when held through monthly expiry; carry = position
  x (cash rate - dividend yield) / 252 per night (6% - 1.3% = 4.7% a year; longs pay, shorts receive); cash earns 6%
  whether or not you trade, so Sharpe is measured over cash.
- Real Indian delivery equity costs: statutory charges about 0.11 to 0.12% per side for liquid names; 0.2% per side
  all-in is fair for liquid mid caps, optimistic for small caps or size.
- Cost sensitivity is the first stress test. Nifty overnight strategy Sharpe by cost per side: 0 bp 3.18, 1 bp 2.85,
  2.5 bp 2.36, 5 bp 1.50, 7.5 bp 0.61. Stock momentum: 0 bp 2.28, 20 bp 2.12, 40 bp 1.95, 60 bp 1.79.
- One overnight round trip in Nifty futures needs about 6.9 bp of edge (5 bp trading + 1.9 bp carry) just to break
  even. Any signal that trades more must clear this every time.
- With a 1x cap and idle cash at 0%, CAGR roughly tracks exposure; a higher CAGR at the same Sharpe means a deeper
  drawdown. Only a higher Sharpe gives "more CAGR, same drawdown".

## Nifty 50: what worked and what didn't
- The return is made overnight and lost intraday: close-to-open +38.7% a year (t 6.1) vs open-to-close -25.3% a year
  (t -3.0), same sign every year 2017 to 2020.
- The overnight premium is concentrated in uptrends (about +19 bp a night above the 20-day average, t 8.5; +10 bp
  below, not significant) and after up days. Trend gate (20 and 100-day averages of COMPLETED daily closes) + "close
  above today's open" at 14:30 gave Sharpe 2.36, DD -4.1%, 65 trades a year; robust across every fast/slow setting
  (2.0 to 2.7). But 2020 was half the profit, and the frozen design scored 0.94 on the clean 2021 holdout.
- The 09:15 bar averaged -7 bp over all nights (the opening auction overshoots). Exiting at 09:30 avoids the auction
  print; exiting at the 09:15 open scores higher in a spot-index backtest but is less realistic for futures.
- Didn't work: holding every night (0.27); long-short trend (shorts pay the positive overnight gap, which outweighs
  carry); Donchian breakouts (no plateau); vote ensembles (turnover); volatility gates (calm nights are profitable too);
  holding through the day (-8.6 bp a day in uptrends); intraday shorts on weak opens (session tends to rebound;
  -16.6 bp per trade before costs); a walk-forward regression of the night's return (traded twice as many nights, the
  extra ones only cleared costs on paper).
- Entry at 14:30 is the latest that still fills before the close under a 2-bar delay; always design for delay.
- Expiry nights held: roughly break-even after roll; not worth avoiding, and you can't without a calendar rule.
- Muhurat and short sessions exist; use "first bar at or after time T" logic, never "bar == T" or 25 bars a day.

## NSE stock momentum: what worked and what didn't
- Raw momentum rides broad leadership but crashes in crowded-cluster sell-offs; residual momentum (after removing 3
  statistical factors) avoids those but lags high-beta rallies. Averaging the two was the most robust choice.
- An equal-weight breadth regime over the whole universe (sell everything below its 100-day average) beat a Nifty 50
  regime: Nifty 50 turns late for mid and small caps. Without the regime: Sharpe 1.83, DD -21%.
- Rank buffer (buy top 15, hold until rank 30) is the Novy-Marx/Velikov buy-hold spread; it lets daily evaluation run
  at only about 17x turnover a year and removes rebalance-weekday luck. Monthly rebalancing was calendar luck.
- A 15% trailing stop is drawdown insurance (without it DD -20% vs -16%); 10% whipsaws in mid caps.
- Never buy a name your own stop would treat as broken (more than the stop distance below its recent high); without
  this, a sell-off creates a stop-out / buy-back loop.
- Didn't work: volatility-adjusted momentum (in 2023 the volatile names were the winners); skip-month (more dependent
  on one year and on fill timing); close-based stops; buy-on-pullback (leaders rarely close down in a rally); score
  smoothing (makes every new leader late); frog-in-the-pan; IC-learned signal weights (equal weights win with short
  samples); concentrating to 10 or 12 names.
- Most of the in-sample return was regime-timed small and mid-cap beta: alpha vs an equal-weight + regime benchmark had
  t = 0.79. Expect much less out of sample (our estimate: Sharpe about 0.7 vs 2.1 in-sample).

## Data traps in Indian equities
- Survivorship: a universe chosen by today's liquidity flatters momentum twice (dead names missing, late bloomers
  present). Measure it: rerun on names liquid at the start (2.12 fell to 1.82). A daily liquidity filter helps but
  does not remove it; gains concentrated in a couple of small caps are a red flag.
- Prices split/bonus adjusted but not dividend adjusted: momentum of high-yield PSUs is understated; ex-dates look
  like gaps. Corporate actions (demergers) produce -45% one-day prints: exclude names with a single-day move above
  about 35% (beyond NSE's 20% band) from eligibility.
- Spot index vs futures: backtests on spot plus modelled carry miss basis and the separate futures pre-open auction.

## Research method that held up
- Lock a holdout before research and unlock once; report the clean holdout number even if it's ugly.
- Write the acceptance rule before each test; judge with a robustness battery: 1 and 2-step delay, 2x cost, best year
  removed, worst half of the universe, worst neighbouring parameter. Reject if any worsens by more than 0.1 Sharpe.
- Use a fair random benchmark for stock selection: same rules, persistent random scores (redrawing ranks every week
  measures churn, not skill). Expect seed noise of 0.1 to 0.2 Sharpe per sub-period.
- Never take the best cell of a grid; look for plateaus. Count every value ever tried as a parameter.
- Compute a deflated Sharpe with an honest trial count; regress on the obvious beta benchmark.
- With a 1x cap, Kelly says full size when the expected edge is positive and cash otherwise; volatility gating rarely
  adds value when return per unit variance is flat across states.
- ML on short samples (about 600 days of stocks, 1,200 nights of index) lost to simple, economically motivated rules
  every time. Use learning only with much longer data and walk-forward validation.
- Parallel process pools can hang in small cloud containers; set OMP_NUM_THREADS=1 per worker or run serially.
