# Failed ideas

Ideas we tested that did not make it into the final strategies, with the actual numbers from our runs and one line
on why we think each failed. Unless stated otherwise, Task 1 numbers are on the development window (Apr 2017 to Dec
2020), and Task 2 numbers are on symbol half A, Mar 2022 to Sep 2023, after costs, from the unmodified harness.

## Task 1

Columns: Sharpe (excess of 6%) with no delay / 1-bar delay / 2-bar delay / 2x costs, max drawdown, round trips a year.

1. **Pure overnight harvest (long every night, flat by the 09:30 open).** 0.27 / -4.94 / -3.48 / -0.73,
   DD -34.6%. The gap (+15 bp) is real, but the 09:15 bar gives back 7 bp, a daily round trip costs 5 bp, and carry
   costs 1.9 bp. Capturing the gap without the first bar needs an exit exactly at the 09:15 auction print; any delay
   destroys it. Unconditional nights are not worth trading; only uptrend nights are (kept, see task1.py).
2. **Long-short trend (SMA 20/50/100 days, Donchian, EMA cross).** Best was SMA-20 long-short:
   0.65 / 0.82 / 0.69 / 0.35, DD -19.3%, 98 trades/yr; EMA 25/100 long-short 0.81, DD -23.5%.
   Every long-only twin was better. Shorts are held overnight and pay the gap (+15 bp a night on average), which
   swamps the 4.7%/yr carry they receive.
3. **Fading the opening move** (opposite of gap + first 30 min, hold to 14:45). Correlation -0.156 looked strong, but
   quintile means were not monotone and none had |t| > 1.3: the correlation came from a few 2020 crash days.
   Not traded.
4. **Donchian channel breakout, long-only.** n = 100 bars looked good (1.28 / 1.12 / 1.05 / 1.12, DD -10.0%), but
   neighbours were 0.70 (n=60), 1.27 (75), 0.83 (125), 0.49 (150): no plateau, so 1.28 is a lucky lookback.
5. **Multi-horizon vote ensemble** (close above SMA of 1 to 32 days, long if k of 6 agree). k=4: 1.22 / 0.97 / 0.94 /
   0.52 with 127 trades/yr. Votes flicker around thresholds; the turnover kills it at 2x costs.
6. **"Premium alive" filter** (trade only while the trailing m-night overnight return is positive). m = 20/60/120:
   1.71 / 2.13 / 1.52 versus 1.95 without it. No plateau; an extra parameter that fits noise.

7. **Volatility gate on overnight nights** (trade only when trailing 20-day vol >= 10%, loop 1). Walk-forward
   out-of-sample Sharpe fell from 1.82 to 1.57 and the neighbourhood mean from 1.68 to 1.59 (2x-cost Sharpe rose
   from 0.59 to 0.72). Calm nights still earn +6.6 bp net (t 2.4); the premium scales with risk, but a +1/0
   position cannot scale, and gating throws profitable nights away.
8. **Hold through the day when the trend is still up at 09:15** (loop 3, to save the 5 bp round trip). A first
   check looked favourable, but it secretly conditioned on the 14:30 re-entry, which depends on the very afternoon
   being measured. Decided causally at 09:15, the stretch we would hold averaged -8.6 bp (t -3.7): holding through
   costs 3.9 bp a day net of the saved cost. The intraday drag in uptrends is real.
9. **Going flat in high-volatility nights** (loop 7, Kelly / mean-variance reasoning). A state adds Sharpe only if
   its mean/variance beats the strategy's; per-night mean/variance by volatility tercile was 0.0044 / 0.0035 / 0.0040
   against 0.0040 overall, so no volatility state is worth dropping. Rejected without a backtest.
10. **Intraday short sleeve** (loop 10, R6: on downtrend days when the 09:15 bar closes below its open, short from the
    09:30 open to the 15:15 open, on top of the long overnight leg). Sharpe fell from 2.36 to 0.44 and drawdown from
    -4.1% to -18.3%. The 104 shorts lost 16.6 bp each before costs and 21.6 bp after (hit rate 49%), positive gross
    only in 2018. After a weak open in a downtrend the rest of the session tends to rebound, and short-covering
    rallies produced the large losses.
11. **A walk-forward regression instead of hard rules** (loop 12, E1). Each night an ordinary least-squares fit on all
    completed nights (trend vs both averages, the day's move, recent volatility) predicted the overnight return, and
    we went long only when the prediction beat the 6.9 bp cost of the trade. Sharpe 1.57 vs 2.36, CAGR 20.1% vs 16.1%,
    drawdown -8.4% vs -4.1%, 589 trades vs 314; 2x cost 0.79 and 2-bar delay 1.10. The model nearly doubled the nights
    traded, and the extra ones cleared the cost hurdle only on paper. The simple rule picks nights better.

## Task 2

Columns: Sharpe on half A / half B, max drawdown A / B. Same harness, Mar 2022 to Sep 2023.

1. **Template: top 10 by 6-month return, monthly, no risk control.** 1.24 / 1.64, DD -25.3% / -24.1%. Always fully
   invested, so it eats every broad sell-off; the DD alone fails the bar.
2. **Own-trend filter (stock must be above its 100-day SMA).** Alone 1.18 / 1.60 (no better than the template). In
   the final design it made no difference at all (2.13 / 2.11 with and without), so it was removed: a positive 63-day
   return plus the trailing stop already do its job.
3. **Nifty 50 regime filter (Nifty above its 200-day SMA) instead of an equal-weight universe filter.** 1.52 / 1.44,
   DD -20.8% / -24.0%, vs 1.71 / 1.92 for the universe filter. We hold mid and small caps; Nifty 50 turns too late
   for them.
4. **Soft regime (block new buys when risk-off, but keep holdings).** 1.19 / 1.47, DD -18.7% / -18.5%. Exiting
   everything when breadth breaks is where the drawdown protection comes from.
5. **Breakout entries (daily stop-buy at the prior 20-day high for top-ranked names).** 1.52 / 2.01, DD -14.2% /
   -15.9%. Not better than buying at the open, and more moving parts. Confirmation costs entry price.
6. **Volatility-adjusted momentum (return / volatility).** 1.57 / 1.93 vs 1.71 / 1.92 raw. In this bull-market sample
   high-volatility winners kept winning (EDA: low-vol factor IC -0.035).
7. **Tight 10% trailing stop.** 1.47 / 1.84 with 108 / 116 trades a year. Normal noise in mid caps triggers it.
8. **Monthly rebalancing.** 1.67 to 1.72 / 1.80 to 2.08 vs 2.13 / 2.11 weekly. Monthly reacts too slowly to new
   leaders and to names losing momentum.
9. **Our own first frozen version (no buy-side consistency with the stop).** Passed dev (2.15 / 1.98), but on the
   full window with all names it scored Sharpe 1.64, DD -24.1%, and 1.02 on the Oct 2023 to Jun 2024 holdout. In
   the Feb to Mar 2024 momentum-cluster sell-off it stopped out of names, bought the same still-top-ranked names
   back at the next weekly rebalance, and stopped out again (WEBELSOLAR three times). Fixed by refusing to buy a
   name already more than `trail_stop` below its 63-day high. This fix was found by looking at the holdout, and is
   disclosed as such.
10. **Factor-momentum regime** (loop 2: risk-off when a walk-forward index of our own top-15 basket is below its
    100-day average, after Ehsani and Linnainmaa 2022). Random half-universe median Sharpe fell from 1.64 to 1.21
    and drawdown deepened to -26.1%. The basket index is too noisy at a daily frequency; it forces repeated
    sell-everything exits.
11. **Raw + residual momentum blend** (loop 3). Median half-universe Sharpe 1.80 vs 2.01 for residual momentum alone,
    although its worst half-universe was better (1.50 vs 1.11). Averaging the two signals dilutes residual
    momentum's protection in cluster sell-offs. (It failed on the weekly loop-3 version only. On the later daily
    version, judged against the fair random-pick benchmark, the blend had the best worst-period skill and is what we
    submit; see #13 and DECISIONS.md D-012.)
12. **Inverse-volatility weights within the basket** (loop 2). On the earlier version they did nothing (half-universe
    median 1.60 vs 1.64). On top of residual momentum they improved the robustness checks slightly (median 2.01 vs
    1.92) but cut the full-window Sharpe to 1.895, below the 1.9 bar, so we left them out: calmer names have smaller
    upside in a momentum book.
13. **Single-signal momentum with daily evaluation** (loop 5). Against a fair random-pick benchmark (persistent
    random ranks, same rules), raw momentum added skill of +0.88 / +0.62 / -0.26 Sharpe in our three periods and
    3-factor residual momentum +0.68 / -0.36 / +1.12. Each failed in a different period (raw in the cluster sell-off
    of early 2024, residual in the high-beta rally of 2023), so we submit their average (+0.80 / +0.03 / +0.21).
14. **Monthly rebalancing on the residual version** (loop 5). Full-window Sharpe 2.02 looked better, but shifting the
    rebalance day dropped it as low as 1.42 and the random half-universe median fell from 1.92 to 1.43: calendar luck.
15. **Volatility-adjusted raw momentum** (return divided by volatility, as in NSE's momentum indices; loop 7). Its
    skill over the fair random benchmark fell to -0.94 Sharpe in Jan-Sep 2023 (vs +0.03 for the submitted version):
    in that rally the winners were the volatile names, and dividing by volatility pushed them down the ranking.
16. **Skipping the most recent month** (12-1 convention; loop 7). Best worst-period skill (+0.11 vs +0.03) and a
    higher Sharpe (2.15), but more dependent on 2023 (Sharpe without it 0.94 vs 1.21), more sensitive to execution
    delay (2-day delay 1.90 vs 2.05) and 18% more turnover. Briefly adopted, then reversed under rule v3.
17. **No trailing stop** (loop 8, to cut turnover). 29% fewer trades and a higher Sharpe (2.20), but the worst
    drawdown across half-universes and neighbouring settings deepened to -23% / -25%, close to the -25% bar, and its
    skill over the fair random benchmark turned negative in Jan-Sep 2023 (-0.12). The stop is drawdown insurance.

18. **Regime hysteresis** (loop 9: after a risk-off, re-enter only once the regime's 100-day average is rising).
    Full-window Sharpe 2.121 vs 2.117, same drawdown, one trade fewer. With three risk-off events in the sample the
    rule barely fires; not worth the extra code.

19. **Closing-basis trailing stop** (loop 10, R2: sell at the next open only when the close is below the stop, to
    avoid intraday wicks and cut turnover). Sharpe 2.14 vs 2.12, 42 fewer trades, cost drag 4.1 vs 4.7 CAGR points,
    and better delay and half-universe results; but the drawdown deepened to -18.6% (worst neighbour -23.6%) and its
    skill over the fair random benchmark fell to -0.32 in Jan-Sep 2023 (vs +0.03). It helps random picks as much as
    ours, and a gap through the level now exits a day later.

20. **Buy only after a down close** (loop 10, R3: a pullback entry against the Indian short-term reversal). Sharpe
    2.10 vs 2.12, DD -18.4% vs -16.3%; the 2-day delay (1.91), the worst half-universe (1.32) and the worst neighbour
    (1.69) all fell by more than 0.1, and the skill over the fair benchmark turned negative in Jan-Sep 2023 (-0.09).
    In a broad rally the strongest leaders rarely close down, so the filter delays exactly the best entries.

21. **Ranking on a one-week average of daily scores** (loop 10, R4: signal smoothing to cut turnover, after
    Garleanu-Pedersen and Novy-Marx-Velikov). Turnover fell from 16.8x to 15.0x a year, but Sharpe fell to 1.97, the
    1-day delay to 1.87 and 2x cost to 1.82, and the skill over the fair random benchmark fell to -0.52 in Jan-Sep
    2023. Smoothing makes every new leader late, which costs more than the trading it saves.

22. **Liquidity floor for new buys only** (loop 10, R5: do not force-sell a holding because its 60-day median traded
    value dipped below Rs 10 crore). Sharpe 2.37 vs 2.12 and every robustness check improved, but skill over the fair
    random benchmark in the weakest period rose only +0.02 (below our +0.05 materiality bar). 67% of the gain came
    from two small caps (ELECTCAST, CUPID), and names liquid at the window start gained nothing. It is a bet on
    late-bloomer small caps, the survivorship-exposed segment, held below our own tradability floor.

23. **Frog-in-the-Pan entry filter** (loop 10, R7, after Da, Gurun and Warachka 2014: buy only names with more up days
    than down days over the last 63 days). Sharpe 2.03 vs 2.12, the worst neighbouring setting fell from 1.87 to
    1.69, and the skill over the fair random benchmark was lower in every period (-0.02 in Jan-Sep 2023). Trades and
    short holds were unchanged. In this sample the jump-driven winners it skips kept winning.
24. **Learning the signal weights from their own track record** (loop 12, E2). Instead of an equal blend, each of the
    six ranks (raw and residual momentum at three horizons) was weighted by its past information coefficient, measured
    only on 21-day windows that had fully finished. Sharpe 1.96 vs 2.12, CAGR 44.6% vs 48.1%, same drawdown. With about
    two years of data the weights chase whichever signal worked last month and turn late; equal weights are hard to
    beat out of sample.
