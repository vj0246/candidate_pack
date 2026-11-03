# What didn't work

These are the ideas we tested and dropped, with the real numbers from our backtests and a line on why we think each
one failed. Every number is after costs and comes from the unmodified harness. Unless a line says otherwise, Task 1
figures are on our development window (April 2017 to December 2020), and Task 2 figures are on a random half of the
symbols ("half A"), March 2022 to September 2023. We held the rest back so we had something honest to test on.

When we say "random-pick benchmark" for Task 2, we mean the same strategy with the same rules, stops and costs, but
with each stock given a fixed random score instead of its momentum. Beating that tells us the stock selection adds
something, rather than just the regime filter and the market doing the work.

## Task 1: Nifty futures

The four Sharpe numbers are: no delay / 1-bar fill delay / 2-bar fill delay / double costs (Sharpe is measured over
the 6% cash rate).

1. **Holding every night, no filter.** 0.27 / -4.94 / -3.48 / -0.73, drawdown -34.6%. The overnight gap is real
   (about +15 bp a night), but the first 15 minutes of the next morning give back 7 bp, a round trip costs 5 bp and
   carry costs 1.9 bp. Unconditional nights simply aren't worth trading; uptrend nights are, which is what we kept.
2. **Long-short trend following** (20/50/100-day averages, Donchian channels, EMA crosses). The best was a 20-day
   average long-short at 0.65 / 0.82 / 0.69 / 0.35, drawdown -19.3%, 98 trades a year; an EMA 25/100 long-short
   reached 0.81 with a -23.5% drawdown. Every long-only version beat its long-short twin. Shorts are held overnight,
   and the overnight gap they pay (+15 bp a night on average) swamps the 4.7% a year of carry they earn.
3. **Fading the morning move** (betting against the gap plus the first half hour, holding until 14:45). A correlation
   of -0.156 looked promising, but no quintile had a t-stat above 1.3 and the means weren't monotone. A handful of
   2020 crash days produced the whole effect. We never traded it.
4. **Donchian breakout, long only.** A 100-bar channel looked good (1.28 / 1.12 / 1.05 / 1.12, drawdown -10.0%), but
   its neighbours scored 0.70 (60 bars), 1.27 (75), 0.83 (125) and 0.49 (150). There was no plateau, so the 100-bar
   result was a lucky lookback.
5. **A vote across six trend horizons** (go long when k of 6 moving averages agree). With k = 4: 1.22 / 0.97 / 0.94 /
   0.52, 127 trades a year. The votes flicker around their thresholds and the turnover kills it at double costs.
6. **Only trading while the overnight premium is "alive"** (trailing m-night overnight return positive). For m = 20,
   60 and 120 we got 1.71 / 2.13 / 1.52, against 1.95 without the filter. No plateau, so it's an extra knob fitting
   noise.
7. **Only trading on volatile nights** (20-day volatility at least 10%). Walk-forward Sharpe fell from 1.82 to 1.57
   and the average over neighbouring settings from 1.68 to 1.59, even though double-cost Sharpe rose from 0.59 to
   0.72. Calm nights still earn +6.6 bp net (t = 2.4). The premium scales with risk, but a position that can only be
   0 or 1 can't scale with it, so gating just throws away profitable nights.
8. **Staying in through the day when the trend is still up at 09:15**, to save the round-trip cost. Our first check
   looked good, but it quietly depended on the 14:30 re-entry, which itself depends on the afternoon being measured.
   Decided properly at 09:15, the stretch we would have held averaged -8.6 bp (t = -3.7). Holding through costs
   3.9 bp a day even after the saved trading cost.
9. **Going flat on high-volatility nights** (the Kelly argument: a state is worth trading only if its mean/variance
   beats the strategy's). By volatility tercile, mean/variance per night was 0.0044 / 0.0035 / 0.0040 against 0.0040
   overall, so no volatility state is worth dropping. We rejected it without a backtest.
10. **Adding an intraday short** on downtrend days when the 09:15 bar closes below its open (short from 09:30 to
    15:15, on top of the overnight long). Sharpe fell from 2.36 to 0.44 and drawdown went from -4.1% to -18.3%. The
    104 shorts lost 16.6 bp each before costs and 21.6 bp after, with a 49% hit rate, and were positive before costs
    only in 2018. After a weak open in a downtrend the session tends to bounce, and short-covering rallies did the
    damage.
11. **Letting a regression decide instead of hard rules.** Each night an ordinary least-squares model, fitted only on
    nights that had already finished, predicted the overnight return from the trend, the day's move and recent
    volatility. We went long only if the prediction beat the 6.9 bp cost of the trade. Sharpe 1.57 vs 2.36, CAGR 20.1%
    vs 16.1%, drawdown -8.4% vs -4.1%, 589 trades vs 314; double costs 0.79 and a 2-bar delay 1.10. The model nearly
    doubled the number of nights traded, and the extra nights cleared the cost hurdle only on paper. The simple rule
    picks nights better.

## Task 2: NSE momentum

Items 1 to 12 are Sharpe on half A / half B and drawdown on half A / half B, March 2022 to September 2023 (item 9
also gives full-window figures). From item 13 on, everything is on the full window (March 2022 to June 2024) with all
names, compared with the 2.12 Sharpe and -16.3% drawdown we submit.

1. **The template: top 10 by six-month return, rebalanced monthly, no risk control.** 1.24 / 1.64, drawdown -25.3% /
   -24.1%. It's always fully invested, so it eats every broad sell-off, and the drawdown alone fails the bar.
2. **Requiring each stock to be above its own 100-day average.** On its own, 1.18 / 1.60, no better than the
   template. In the final design it changed nothing (2.13 / 2.11 with or without it), so we took it out: the positive
   63-day return and the trailing stop already do the same job.
3. **Using Nifty 50 above its 200-day average as the regime filter** instead of our equal-weight index of the whole
   universe. 1.52 / 1.44, drawdown -20.8% / -24.0%, against 1.71 / 1.92 for the universe filter. We hold mid and small
   caps, and Nifty 50 turns too late for them.
4. **A soft regime** (stop buying when risk is off, but keep what we hold). 1.19 / 1.47, drawdown -18.7% / -18.5%.
   Selling everything when breadth breaks is exactly where the drawdown protection comes from.
5. **Breakout entries** (a stop-buy at the prior 20-day high for top-ranked names). 1.52 / 2.01, drawdown -14.2% /
   -15.9%. Not better than buying at the open, and more moving parts; waiting for confirmation costs entry price.
6. **Momentum divided by volatility.** 1.57 / 1.93 against 1.71 / 1.92 for plain returns. In this bull market the
   volatile winners kept winning (the low-volatility factor's information coefficient was -0.035).
7. **A tight 10% trailing stop.** 1.47 / 1.84 with 108 / 116 trades a year. Ordinary noise in mid caps keeps
   triggering it.
8. **Monthly rebalancing.** 1.67 to 1.72 / 1.80 to 2.08, against 2.13 / 2.11 weekly. Monthly reacts too slowly to new
   leaders and to names losing steam.
9. **Our own first frozen version.** It passed development (2.15 / 1.98), but on the full window with every name it
   scored 1.64 with a -24.1% drawdown, and 1.02 on the October 2023 to June 2024 holdout. In the February to March 2024
   sell-off it stopped out of names, bought the same still-top-ranked names back at the next weekly rebalance, and
   stopped out again (WEBELSOLAR three times). We fixed it by refusing to buy a name that is already more than 15%
   below its 63-day high. We found this by looking at the holdout, and we say so.
10. **A factor-momentum regime** (risk off when an index of our own top-15 basket is below its 100-day average, after
    Ehsani and Linnainmaa 2022). The median Sharpe over random half-universes fell from 1.64 to 1.21 and the drawdown
    deepened to -26.1%. The basket index is too noisy day to day and forces repeated sell-everything exits.
11. **Blending raw and residual momentum, on the early weekly version.** The median half-universe Sharpe was 1.80
    against 2.01 for residual momentum alone, though its worst half-universe was better (1.50 vs 1.11). It failed on
    that version only. Once we moved to daily evaluation and judged versions against the random-pick benchmark, the
    blend had the best weakest-period result, and it's what we submit (see #13).
12. **Inverse-volatility weights.** On the earlier version they did nothing (half-universe median 1.60 vs 1.64). On
    top of residual momentum they nudged the robustness checks up (2.01 vs 1.92) but pulled the full-window Sharpe
    down to 1.895, below the 1.9 bar. Calmer names have less upside in a momentum book.
13. **A single momentum signal with daily evaluation.** Against the random-pick benchmark, raw momentum added +0.88 /
    +0.62 / -0.26 Sharpe across our three periods, and residual momentum (after removing three statistical factors)
    added +0.68 / -0.36 / +1.12. Each one failed in a different period: raw in the early-2024 sell-off of crowded
    winners, residual in the high-beta rally of 2023. So we submit their average (+0.80 / +0.03 / +0.21).
14. **Monthly rebalancing on the residual version.** A full-window Sharpe of 2.02 looked better, but moving the
    rebalance day dropped it as low as 1.42, and the half-universe median fell from 1.92 to 1.43. That's calendar luck.
15. **Volatility-adjusted raw momentum**, the way NSE's momentum indices do it. Its edge over the random-pick benchmark
    fell to -0.94 Sharpe in January to September 2023 (vs +0.03 for what we submit). In that rally the winners were
    the volatile names, and dividing by volatility pushed them down the list.
16. **Skipping the most recent month** (the usual 12-1 convention). It had the best weakest-period result (+0.11 vs
    +0.03) and a higher Sharpe (2.15), but leaned harder on 2023 (Sharpe without it 0.94 vs 1.21), was more sensitive
    to a delayed fill (2-day delay 1.90 vs 2.05) and traded 18% more. We adopted it briefly, then reversed it.
17. **No trailing stop.** 29% fewer trades and a higher Sharpe (2.20), but the worst drawdown across half-universes
    and neighbouring settings sank to -23% / -25%, right at the bar, and its edge over random picks turned negative in
    January to September 2023 (-0.12). The stop is drawdown insurance, and we kept it.
18. **Waiting for the regime to turn up before re-entering** after a risk-off. Full-window Sharpe 2.121 vs 2.117, same
    drawdown, one trade fewer. With three risk-off events in the sample it barely ever fires, so it isn't worth the
    extra code.
19. **Triggering the stop on the close instead of intraday**, to dodge intraday wicks and trade less. Sharpe 2.14 vs
    2.12, 42 fewer trades, cost drag 4.1 vs 4.7 CAGR points, and better delay and half-universe results. But the
    drawdown deepened to -18.6% (worst neighbouring setting -23.6%), and its edge over random picks fell to -0.32 in
    January to September 2023. It helps random picks as much as ours, and a gap through the level now exits a day
    later.
20. **Only buying after a down day** (a pullback entry). Sharpe 2.10 vs 2.12, drawdown -18.4% vs -16.3%. The 2-day
    delay (1.91), the worst half-universe (1.32) and the worst neighbouring setting (1.69) all fell by more than 0.1,
    and the edge over random picks turned negative in January to September 2023 (-0.09). In a broad rally the
    strongest names rarely close down, so the filter delays exactly the best entries.
21. **Ranking on a one-week average of the daily scores**, to cut trading. Turnover fell from 16.8x to 15.0x a year,
    but Sharpe dropped to 1.97, the 1-day delay to 1.87 and double costs to 1.82, and the edge over random picks fell
    to -0.52 in January to September 2023. Smoothing makes every new leader late, which costs more than the trading
    it saves.
22. **Not selling a holding just because its liquidity dipped** (the Rs 10 crore floor applied to new buys only).
    Sharpe 2.37 vs 2.12 and every robustness check improved, but the edge over random picks in the weakest period rose
    only +0.02. Two small caps, ELECTCAST and CUPID, produced 67% of the gain, and names that were already liquid at
    the start gained nothing. It's really a bet on late-blooming small caps, the part of the universe most flattered by
    survivorship bias, held below our own tradability floor.
23. **Only buying steady climbers** (more up days than down days over 63 days; Da, Gurun and Warachka 2014's "frog in
    the pan"). Sharpe 2.03 vs 2.12, the worst neighbouring setting fell from 1.87 to 1.69, and the edge over random
    picks was lower in every period (-0.02 in January to September 2023). The winners that move in jumps, which this
    skips, kept winning in this sample.
24. **Learning the signal weights from their own track record.** Instead of an equal blend, each of the six ranks
    (raw and residual momentum at three horizons) was weighted by how well it had ranked stocks in the past, measured
    only on 21-day windows that had fully finished. Sharpe 1.96 vs 2.12, CAGR 44.6% vs 48.1%, same drawdown. With
    about two years of data the weights chase whichever signal worked last month and turn late. Equal weights are hard
    to beat out of sample.
