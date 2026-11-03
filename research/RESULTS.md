# Research loop 10+: results log

Append-only. One entry per idea, written by the research agent; audit verdicts are appended by the audit agent.
Every number is after all harness costs (Task 1: 0.025%/side, roll 0.05%, carry, Sharpe in excess of 6% cash;
Task 2: 0.2%/side). Gross figures appear only when labelled "gross".

Baseline (official harness, cloud re-run 2026-11-02):
- task1.py: Sharpe 2.356, CAGR 16.06%, max DD -4.14%, 314 trades.
- task2.py: Sharpe 2.117, CAGR 48.09%, max DD -16.31%, 299 trades.

Adoption rule: rule v3 (LOOPS.md). Primary criterion (v1 for Task 1, v2 for Task 2) passes AND no pipeline
robustness measure (1/2-step delay, 2x cost, best year removed, worst half-universe, worst neighbour) is worse by
more than 0.1 Sharpe. Then the audit agent must clear it. The holdout is spent: every change is holdout-informed.

Trial counter (for multiple-testing disclosure): starts at 0 for this loop.

## Entries

### R1 [T1] Exit at the 09:15 open (decide flat on the entry day's 15:15 bar) — trial 1
- Pre-registered 2026-11-02, before any run.
- Hypothesis: the overnight premium is the close-to-open gap; the 09:15 bar then gives part of it back (failed_ideas
  T1 #1: about -7 bp on average over all nights). On gated up-trend up-day nights the opening bar should also mean-
  revert, so exiting at the 09:15 open instead of the 09:30 open keeps more of the gap.
- Rationale (India): NSE's 09:00-09:08 pre-open call auction sets the opening prices of the index stocks; overnight
  information (US close, SGX/GIFT Nifty, ADRs) is absorbed there, and the first 15 minutes of continuous trading
  typically fade the auction overshoot as retail market-on-open orders are absorbed.
- Rule change: the flat decision is taken on the first bar at or after 15:15 (the session's last bar, a market-
  structure constant, not a parameter) of the entry day, so the harness fills the exit at the next day's 09:15 open.
  Fallback for short sessions with no 15:15 bar: the existing t_out = 09:15 exit (fill 09:30). No new parameter.
- Expected effect: same trades and turnover (65/yr), same cost; higher gross per night; but more delay-sensitive
  (a 1-bar delay becomes today's base exit). Known realism caveat: D-007 chose 09:30 deliberately to avoid
  filling at the spot index's auction print; the lead must weigh this.
- Pass criterion: rule v3 = rule v1 (wf_oos and neigh_mean each +0.05; cost2x not down > 0.05; delay2 not down
  > 0.10; year_min not lower) AND no pipeline measure (delay1, delay2, cost2x, best year removed, worst neighbour)
  worse by > 0.1. Neighbourhood: the default one; t_out's neighbour (09:45) is moot for the variant, so neigh is also
  reported for both files with t_out removed from the neighbourhood.

#### R1 results (2026-11-02; variant `research/variants/t1_R1_exit915open.py`; driver `python -m research.r10_t1 <variant>`, raw output `research/out/r10_t1_t1_R1_exit915open.json`)
Official harness (`python harness_public.py task1 research/variants/t1_R1_exit915open.py`): Sharpe 2.702, CAGR 17.02%,
max DD -4.32%, 314 trades (65/yr), win rate 72.3%, avg trade +0.17%, turnover 130x/yr, time in market 3.2% of bars,
look-ahead check OK. Rule book `python -m research.rulebook t1 <variant>`: 21 of 21 PASS.

| After costs | task1.py | R1 | diff |
|---|---|---|---|
| Sharpe | 2.356 | 2.702 | +0.35 |
| CAGR | 16.06% | 17.02% | +0.96 pts |
| Max DD | -4.14% | -4.32% | -0.18 pts |
| Trades (per yr) | 314 (65) | 314 (65) | 0 |
| Time in market (bars) | 4.2% | 3.2% | -1.1 pts |
| Turnover /yr | 130x | 130x | 0 |
| Cost drag (CAGR pts) | 3.99 | 4.02 | +0.03 |
| **wf_oos** (v1: >= +0.05) | 2.08 | 2.18 | **+0.10** |
| **neigh_mean** (v1: >= +0.05) | 2.26 | 2.64 | **+0.38** |
| neigh_mean without t_out neighbour | 2.35 | 2.63 | +0.28 |
| **cost2x** (v1: not < -0.05) | 1.50 | 1.80 | **+0.30** |
| **delay2** (v1: not < -0.10) | 1.72 | 1.96 | **+0.24** |
| **year_min** (v1: not lower) | 0.15 (2017) | 0.45 (2017) | **+0.30** |
| delay1 | 2.18 | 2.57 | +0.39 |
| Best year (2020) removed | 1.56 | 1.83 | +0.27 |
| Worst neighbour | 1.75 | 2.43 | +0.67 |
| Worst neighbour without t_out | 2.26 | 2.43 | +0.17 |
| Year Sharpe 2017/18/19/20/21 | 0.15 / 2.09 / 1.26 / 4.68 / 2.19 | 0.45 / 2.94 / 1.59 / 5.18 / 2.15 | 2021 -0.04 |
| Year return 2017/18/19/20/21/Jan-22 | 4.7 / 11.2 / 10.4 / 33.2 / 18.3 / 1.3% | 5.1 / 13.4 / 11.4 / 36.1 / 17.0 / 1.0% | |
| Cost curve 0 / 3.75 / 5 / 7.5 bp per side | 3.18 / 1.93 / 1.50 / 0.61 (gross first) | 3.57 / 2.25 / 1.80 / 0.87 (gross first) | |
| 2017-2020 / 2021-Jan 2022 Sharpe | 2.49 / 2.16 | 2.98 / 2.13 | |

Mechanism check: on the 314 held mornings the 09:15 bar returned -1.2 bp on average (t -0.91; by year -1.6 / -3.7 /
-1.4 / -2.7 / +1.3 / +4.4 bp, 2017 to Jan 2022). So the gain is mostly risk removal, not a fitted mean: the opening bar
is the noisiest bar of the day and has about zero mean on these nights; dropping it raises the annual excess mean from
9.28% to 10.12% and cuts annual volatility from 3.94% to 3.75%. The 1-bar-delay gain (+0.39) also reflects the later
entry (15:00 fill) that a delay implies, i.e. less afternoon drag. The mean was positive in 2021 and in Jan 2022, so
the opening-bar fade itself is not stable; the variance reduction is the part to rely on.

Caveats for the lead / audit agent: (1) realism: the exit fills at the spot index's 09:15 open, which is set from the
constituents' pre-open call auction; D-007 deliberately avoided this print. A real futures exit at 09:15:00 carries
basis and opening-spread risk not in the harness (but 2x cost still gives 1.80 vs 1.50, and the harness is the scorer).
(2) Adds one structural constant (SESSION_LAST = 15:15, the last bar of the NSE session), not a parameter; the
t_out = 09:15 exit remains only as a fallback for sessions without a 15:15 bar, so t_out is nearly inert in this
variant and its neighbour is moot (both neighbourhood figures are shown). (3) Max DD 0.18 pts worse; 2021 Sharpe 0.04
lower. (4) Holdout spent: holdout-informed like every change since D-010.

**Verdict: PASS under rule v3.** Rule v1 passes on all five tests (wf_oos +0.10, neigh_mean +0.38, cost2x +0.30,
delay2 +0.24, year_min +0.30) and no robustness measure worsens (all of delay1, delay2, cost2x, best year removed and
worst neighbour improve). Not adopted: the lead and the audit agent decide. Trial counter: 1. Loop stopped per stop
rule (a).

### R2 [T2] Closing-basis trailing stop (market sell next open when the close breaks the stop) — trial 2
- Pre-registered 2026-11-02, before any run. Task 1 parked pending audit of R1 (coordinator).
- Hypothesis: the intraday stop (fills when the day's LOW breaks peak x 0.85) is triggered by intraday wicks in thin
  mid and small caps that close back above the level; those exits cause the short-hold churn (55 trades held
  <= 5 days, -4.4% average; 109 stop exits). Exiting only when the CLOSE is below the level removes wick stop-outs,
  cuts turnover, and keeps the drawdown insurance, at the cost of a later exit (next open) on genuine breaks.
- Rationale (India): Indian mid and small caps have shallow order books; intraday liquidity air pockets (block
  sales, F&O-ban/ASM-list news, stop clusters) produce wicks that mean-revert by the close. Indian discretionary
  traders commonly use closing-basis stop-losses for exactly this reason. The closing price is set by NSE as a
  30-minute VWAP (14:59-15:29), a robust level.
- Rule change: replace the daily stop-sell order with: if today's close < (1 - trail_stop) x highest close since
  entry, a market sell at the next open. Everything else unchanged (the buy-side "intact" check already uses closes).
  No new parameter; PARAMS unchanged (6).
- Expected effect: fewer stop exits and fewer short holds, lower turnover and cost drag; larger loss on gap-down
  breaks; DD could be slightly deeper.
- Pass criterion: rule v3 = rule v2 (full Sharpe >= 1.9, DD better than -25%, worst-period fair-null skill at least
  0.05 above the baseline's +0.034, i.e. >= +0.084) AND no robustness measure (1/2-day delay, 2x cost, best year
  removed, worst half-universe, worst neighbour) worse by more than 0.1 Sharpe.

#### R2 results (2026-11-02; variant `research/variants/t2_R2_closestop.py`; driver `python -m research.r10_t2 <variant>` with 3 workers, 1 BLAS thread each; log `research/out/r10_t2_R2_log.txt`, raw `research/out/r10_t2_t2_R2_closestop.json`)
Official harness: Sharpe 2.139, CAGR 49.35%, max DD -18.58%, 257 trades (111/yr), win rate 50.6%, avg trade +5.73%,
avg hold 24.7 days, time in market 76.0%, turnover 14.3x/yr. Year returns 2022 / 2023 / H1 2024: 12.9% / 84.1% / 22.2%.

| After costs | task2.py | R2 | diff |
|---|---|---|---|
| Sharpe | 2.117 | 2.139 | +0.02 |
| CAGR | 48.09% | 49.35% | +1.26 pts |
| Max DD | -16.31% | -18.58% | -2.27 pts |
| Trades (per yr) | 299 (129) | 257 (111) | -42 |
| Held <= 5 days (avg ret) | 55 (-4.4%) | 30 (-3.6%) | -25 |
| Avg hold (days) | 21.3 | 24.7 | +3.4 |
| Turnover /yr | 16.8x | 14.3x | -2.6x |
| Cost drag (CAGR pts) | 4.66 | 4.11 | -0.55 |
| 1-day / 2-day delay | 2.13 / 2.05 | 2.28 / 2.39 | +0.15 / +0.34 |
| 2x cost | 1.95 | 2.00 | +0.05 |
| Best year (2023) removed | 1.21 | 1.23 | +0.03 |
| Half-universes median / worst | 1.85 / 1.44 | 2.01 / 1.61 | +0.16 / +0.18 |
| Neighbours mean / worst | 2.03 / 1.87 | 2.08 / 1.90 | +0.05 / +0.03 |
| Worst DD halves / neighbours | -20.0% / -21.5% | -19.5% / -23.6% | +0.5 / -2.1 pts |
| Early-liquid universe | 1.82 | 1.99 | +0.17 |
| Sharpe Mar 2022-Sep 2023 / Oct 2023-Jun 2024 | 2.07 / 2.25 | 1.78 / 2.76 | -0.29 / +0.52 |
| Year Sharpe 2022 / 2023 / 2024 | 1.16 / 3.72 / 1.29 | 0.87 / 3.73 / 1.71 | |
| **Fair-null skill: full** | +0.41 | +0.30 | -0.11 |
| Mar-Dec 2022 / Jan-Sep 2023 / Oct 2023-Jun 2024 | +0.80 / +0.03 / +0.21 | +0.50 / -0.32 / +0.47 | |
| **Worst-period skill** (v2: >= +0.084) | +0.03 | **-0.32** | -0.35 |
| Trades actual / null median | 299 / 239 | 257 / 218 | |

**Verdict: FAIL under rule v3** (primary rule v2 fails: worst-period skill -0.32 vs +0.03 needed +0.08; Sharpe and DD
bars pass, and no robustness measure worsens by > 0.1). Why: the closing-basis stop is an infrastructure gain that
helps random persistent picks at least as much as our ranking. Its gains come in Oct 2023 to Jun 2024, while
Mar 2022 to Sep 2023 gets worse (2.07 to 1.78), and drawdowns deepen (-18.6%; worst neighbour -23.6%). A gap-down
through the level now fills a day later at the open. Trial counter: 2.

### R3 [T2] Buy only on a down day (pullback entry) — trial 3
- Pre-registered 2026-11-02, before any run.
- Hypothesis: a new buy filled at the next open right after a strong up-close pays the overnight continuation gap and
  then suffers the short-term reversal; buying a top-ranked name only after a day on which it closed lower gets a
  better entry and fewer instant rank-outs (30 of the 55 holds of <= 5 days are rank-outs, mostly bought at the top
  and sliding to ranks 31 to 40 within days, average -4.4%).
- Rationale (India): one-day to one-week reversal is strong in Indian stocks (retail flow provides and demands
  liquidity; momentum stocks attract MIS/intraday chasing that unwinds), and strong closes in mid caps tend to gap
  up at the next open, so a market-on-open buy after an up day pays the gap. The momentum ranking stays the
  selection; only the entry day changes.
- Rule change: a new buy additionally requires today's close < yesterday's close (last traded prices). Holdings,
  sells, stops, sizing unchanged. No new parameter or constant.
- Expected effect: entries delayed by a day or two on average; somewhat more cash; trades similar or slightly fewer;
  fewer short holds; turnover similar.
- Pass criterion: as R2 (rule v2 with worst-period skill >= +0.084, Sharpe >= 1.9, DD better than -25%; and no
  robustness measure worse by > 0.1).

#### R3 results (2026-11-02; variant `research/variants/t2_R3_downday.py`; log `research/out/r10_t2_R3_log.txt`, raw `research/out/r10_t2_t2_R3_downday.json`)
Official harness: Sharpe 2.098, CAGR 46.38%, max DD -18.37%, 281 trades (121/yr), win rate 48.0%, avg trade +4.99%,
avg hold 21.4 days, time in market 71.5%, turnover 15.8x/yr. Year returns 2022 / 2023 / H1 2024: 16.9% / 70.9% / 21.4%.

| After costs | task2.py | R3 | diff |
|---|---|---|---|
| Sharpe | 2.117 | 2.098 | -0.02 |
| CAGR | 48.09% | 46.38% | -1.71 pts |
| Max DD | -16.31% | -18.37% | -2.06 pts |
| Trades (per yr) | 299 (129) | 281 (121) | -18 |
| Held <= 5 days (avg ret) | 55 (-4.4%) | 44 (-5.0%) | -11 |
| Turnover /yr / cost drag (CAGR pts) | 16.8x / 4.66 | 15.8x / 4.40 | -1.0x / -0.27 |
| 1-day / 2-day delay | 2.13 / 2.05 | 2.13 / 1.91 | 0.00 / **-0.14** |
| 2x cost | 1.95 | 1.94 | -0.02 |
| Best year (2023) removed | 1.21 | 1.36 | +0.16 |
| Half-universes median / worst | 1.85 / 1.44 | 1.84 / 1.32 | -0.01 / **-0.12** |
| Neighbours mean / worst | 2.03 / 1.87 | 2.00 / 1.69 | -0.03 / **-0.18** |
| Worst DD halves / neighbours | -20.0% / -21.5% | -18.3% / -20.8% | |
| Early-liquid universe | 1.82 | 1.76 | -0.06 |
| Year Sharpe 2022 / 2023 / 2024 | 1.16 / 3.72 / 1.29 | 1.12 / 3.41 / 1.69 | |
| Fair-null skill full | +0.41 | +0.45 | +0.04 |
| Mar-Dec 2022 / Jan-Sep 2023 / Oct 2023-Jun 2024 | +0.80 / +0.03 / +0.21 | +0.93 / -0.09 / +0.50 | |
| **Worst-period skill** (v2: >= +0.084) | +0.03 | **-0.09** | -0.13 |

**Verdict: FAIL under rule v3**: the primary fails (worst-period skill -0.09), and three robustness measures drop by
more than 0.1: 2-day delay -0.14, worst half-universe -0.12, worst neighbour -0.18. Waiting for a down close
misses the strongest leaders in a broad rally (Jan-Sep 2023 skill -0.09, 2023 Sharpe 3.41 vs 3.72). Short holds
fell only from 55 to 44 and got worse on average (-5.0%), so the pullback does not prevent the fast fades.
Trial counter: 3.

### R4 [T2] Score smoothing: rank on the average of the last 5 daily scores — trial 4
- Pre-registered 2026-11-02, before any run.
- Hypothesis: daily evaluation (adopted to remove weekday timing luck) also re-ranks on daily noise in the residual
  leg. Names jump into the top 15 for a day and fall back to ranks 31 to 40 within a week; 30 of the 55 holds of
  <= 5 days are such rank-outs. Ranking on a one-week moving average of each name's blended score keeps daily
  evaluation, so there is still no weekday luck, but it trades on the persistent part of the signal only.
- Rationale: trade slowly toward the target (Garleanu-Pedersen 2013); Novy-Marx and Velikov (2016) show that
  signal smoothing and buy/hold buffers are the cheapest turnover cuts for momentum. For India, 0.2% a side plus
  wider spreads in mid caps make one-day rank spikes costly. Unlike R2/R3, this changes the ranking only. The fair
  null's persistent random scores are already smooth, so the null is unaffected and any gain is selection.
- Rule change: keep each day's blended score in `state`; rank names eligible today on the mean of their scores over
  the last 5 evaluations (days when a name was not eligible are skipped; with less history, what exists). New
  constant SMOOTH_DAYS = 5 (one trading week; a single value, not tuned, disclosed as a structural constant).
  PARAMS unchanged (6). The buy filter, sizing, stops and regime are unchanged.
- Expected effect: fewer short holds and rank-outs; turnover and cost drag down; entries lag by a few days.
- Pass criterion: as R2.

#### R4 results (2026-11-02; variant `research/variants/t2_R4_smooth.py`; log `research/out/r10_t2_R4_log.txt`, raw `research/out/r10_t2_t2_R4_smooth.json`)
Official harness: Sharpe 1.970, CAGR 45.31%, max DD -17.22%, 266 trades (114/yr), win rate 44.0%, avg trade +4.91%,
avg hold 23.4 days, time in market 74.8%, turnover 15.0x/yr. Year returns 2022 / 2023 / H1 2024: 17.9% / 68.2% / 20.2%.

| After costs | task2.py | R4 | diff |
|---|---|---|---|
| Sharpe | 2.117 | 1.970 | -0.15 |
| CAGR | 48.09% | 45.31% | -2.78 pts |
| Max DD | -16.31% | -17.22% | -0.91 pts |
| Trades (per yr) | 299 (129) | 266 (114) | -33 |
| Held <= 5 days (avg ret) | 55 (-4.4%) | 41 (-5.2%) | -14 |
| Turnover /yr / cost drag (CAGR pts) | 16.8x / 4.66 | 15.0x / 4.20 | -1.9x / -0.46 |
| 1-day / 2-day delay | 2.13 / 2.05 | 1.87 / 1.94 | **-0.26** / **-0.11** |
| 2x cost | 1.95 | 1.82 | **-0.13** |
| Best year (2023) removed | 1.21 | 1.31 | +0.10 |
| Half-universes median / worst | 1.85 / 1.44 | 1.88 / 1.57 | +0.04 / +0.14 |
| Neighbours mean / worst | 2.03 / 1.87 | 2.05 / 1.81 | +0.02 / -0.06 |
| Early-liquid universe | 1.82 | 2.07 | +0.25 |
| Year Sharpe 2022 / 2023 / 2024 | 1.16 / 3.72 / 1.29 | 1.16 / 3.12 / 1.53 | |
| Fair-null skill full (null median unchanged, as designed) | +0.41 | +0.26 | -0.15 |
| Mar-Dec 2022 / Jan-Sep 2023 / Oct 2023-Jun 2024 | +0.80 / +0.03 / +0.21 | +0.79 / -0.52 / +0.22 | |
| **Worst-period skill** (v2: >= +0.084) | +0.03 | **-0.52** | -0.55 |

**Verdict: FAIL under rule v3**: the primary fails (worst-period skill -0.52; Sharpe 1.97 passes the 1.9 bar). Three
robustness measures drop by more than 0.1: 1-day delay -0.26, 2-day delay -0.11, 2x cost -0.13. The smoothing
removes noise but also lag-delays every new leader by several days; in the Jan-Sep 2023 rally the move was
captured late (2023 Sharpe 3.12 vs 3.72). The fast-fade holds were not fixed (41, -5.2%). Trial counter: 4.

### R5 [T2] Liquidity hysteresis: the liquidity floor applies to new buys only — trial 5
- Pre-registered 2026-11-02, before any run.
- Diagnostic (instrumented baseline run, before R5 was designed): of 152 rank-out sells, 12 were forced because the
  name dropped out of the eligible pool, 11 of them because its 60-day median traded value slipped below Rs 10 crore;
  those exits averaged +20.1% (vs +5.1% for genuine rank-outs), and 5 of the 30 holds of <= 5 days were such
  liquidity-flicker sells (TDPOWERSYS twice, NEULANDLAB, ASHAPURMIN, CUPID).
- Hypothesis: the liquidity floor is a tradability condition for entering, not a momentum signal. Selling a winner
  because its median turnover dipped briefly under the floor is pure cost and cuts winners short.
- Rationale (India): newly liquid NSE mid and small caps have lumpy delivery volumes (block deals, index-inclusion
  days, F&O-ban periods), so a 60-day median flickers around a fixed floor. For our position size (about 6% of a
  small book), exiting a Rs 8-10 crore-a-day name is still cheap. Standard practice in index rules, e.g. NSE's
  buffers for existing constituents, is to apply entry thresholds more loosely to holdings.
- Rule change: in the eligibility test, held names are exempt from the liquidity requirement (all other tests:
  history, positive shortest-horizon return and the 35% jump filter still apply). Buys still need the floor. No new
  parameter or constant.
- Expected effect: a dozen fewer forced sells and some re-buys avoided; slightly lower turnover; small effect overall.
- Pass criterion: as R2.

#### R5 results (2026-11-02; variant `research/variants/t2_R5_liqhyst.py`; log `research/out/r10_t2_R5_log.txt`, raw `research/out/r10_t2_t2_R5_liqhyst.json`)
Official harness: Sharpe 2.371, CAGR 55.75%, max DD -16.49%, 288 trades (124/yr), win rate 49.6%, avg trade +5.92%,
avg hold 22.1 days, time in market 75.2%, turnover 16.5x/yr. Year returns 2022 / 2023 / H1 2024: 17.8% / 81.7% / 30.9%.

| After costs | task2.py | R5 | diff |
|---|---|---|---|
| Sharpe | 2.117 | 2.371 | +0.25 |
| CAGR | 48.09% | 55.75% | +7.66 pts |
| Max DD | -16.31% | -16.49% | -0.18 pts |
| Trades (per yr) | 299 (129) | 288 (124) | -11 |
| Held <= 5 days (avg ret) | 55 (-4.4%) | 50 (-5.2%) | -5 |
| Turnover /yr / cost drag (CAGR pts) | 16.8x / 4.66 | 16.5x / 4.83 | -0.4x / +0.17 |
| 1-day / 2-day delay | 2.13 / 2.05 | 2.23 / 2.15 | +0.10 / +0.10 |
| 2x cost | 1.95 | 2.21 | +0.26 |
| Best year (2023) removed | 1.21 | 1.63 | +0.43 |
| Half-universes median / worst | 1.85 / 1.44 | 1.95 / 1.52 | +0.10 / +0.08 |
| Neighbours mean / worst | 2.03 / 1.87 | 2.22 / 1.97 | +0.19 / +0.10 |
| Worst DD halves / neighbours | -20.0% / -21.5% | -20.0% / -21.7% | |
| Early-liquid universe (names liquid at the start) | 1.82 | 1.82 | 0.00 |
| Sharpe Mar 2022-Sep 2023 / Oct 2023-Jun 2024 | 2.07 / 2.25 | 2.08 / 2.89 | +0.01 / +0.64 |
| Year Sharpe 2022 / 2023 / 2024 | 1.16 / 3.72 / 1.29 | 1.18 / 3.69 / 2.22 | |
| Fair-null skill full | +0.41 | +0.61 | +0.20 |
| Mar-Dec 2022 / Jan-Sep 2023 / Oct 2023-Jun 2024 | +0.80 / +0.03 / +0.21 | +0.75 / +0.06 / +0.75 | |
| **Worst-period skill** (v2: >= +0.084) | +0.034 | **+0.056** | +0.02 |

Attribution (sum of trade return / 15, R5 minus baseline, by symbol): net +0.170. ELECTCAST +0.061 and CUPID +0.052
give 67% of it; then TARIL +0.051, TDPOWERSYS +0.016, GODFRYPHLP +0.013; FORCEMOT -0.027 is the largest loser.
The early-liquid universe is identical to baseline (1.82), so the whole gain comes from names that became liquid
during the window and later dipped below the floor: the late-bloomer, survivorship-sensitive segment (D-009).

**Verdict: FAIL under rule v3**: the primary misses. Worst-period skill +0.056 is up only +0.02 on the baseline's
+0.034, below the 0.05 materiality threshold (needs >= +0.084). Sharpe and DD pass, and every robustness measure
improves (none worse by > 0.1). Close to a pass, but the rule is the rule. Beyond the rule: the gain is almost all
Oct 2023 to Jun 2024 and two small caps, held while below the liquidity floor that defines our tradable universe.
That is the segment most exposed to survivorship bias and to impact costs the flat 0.2% does not model. If the lead
wants to revisit it, it needs an a priori case and an audit, not a rule exception. Trial counter: 5.

Loop 10 stop: 4 consecutive Task 2 failures (R2 to R5), stop rule (c); Task 1 parked by the coordinator. Five
trials in loop 10: one pass (R1, Task 1, pending audit), four fails (Task 2).

### R6 [T1] Intraday short sleeve on downtrend days when the morning gap fails — trial 6
- Pre-registered 2026-11-02, before any run. Source: coordinator, from the reviewed external note
  (research/review_external_research.md; the note itself was not read, and no 2024-2026 narrative informed this).
  Baseline: task1.py (not R1).
- Hypothesis: on Nifty the session (open to close) loses on average (D-007: about -10 bp a day; -9.5 bp even in
  uptrends). On days already in a downtrend, where the 09:15 bar also closes below its own open (the opening move
  is failing), the intraday drift should be negative enough to pay a 5 bp round trip. Shorting only intraday avoids
  the overnight gap that killed the overnight shorts (failed_ideas T1 #2).
- Rationale (India): the overnight premium and intraday give-back are documented on our dev data. On downtrend days,
  domestic institutions sell into the session and FII futures hedging adds intraday pressure, while retail dip-buying
  happens at the open. A failing first bar marks days on which the opening bid did not hold.
- Rule change: keep the long overnight leg exactly. Add: at the t_out decision bar (first bar at or after 09:15),
  after the long exit, if close < both completed-day SMAs (n_fast, n_slow) and close < that bar's open, go -1 (fill
  09:30 open). Cover with a flat decision on the first bar at or after 15:00 (fill 15:15 open). At the 14:30 entry
  decision a short is kept unless the long condition holds (then flip to +1). New structural constant SHORT_COVER =
  15:00 (the second-to-last bar, so the cover fills before the close); no new parameter. Short sessions without a
  15:00 bar: the short is covered at the next t_out decision (fill 09:30); counted and reported.
- Expected effect: more trades (each short day is one round trip) and higher cost drag; delay-sensitive (a 2-bar delay
  covers at the next day's open); may lower Sharpe through added variance.
- Pass criterion: rule v3 = rule v1 vs task1.py (wf_oos and neigh_mean each +0.05; cost2x not down > 0.05; delay2
  not down > 0.10; year_min not lower) AND no robustness measure (delay1, delay2, cost2x, best year removed, worst
  neighbour) worse by > 0.1. The short sleeve's own stats (trades, gross and net bp per trade, hit rate, by year)
  are reported separately.

#### R6 results (2026-11-02; variant `research/variants/t1_R6_shortsleeve.py`; raw `research/out/r10_t1_t1_R6_shortsleeve.json`)
Official harness: Sharpe 0.437, CAGR 10.45%, max DD -18.25%, 418 trades (86.6/yr), win rate 61.0%, avg trade +0.07%,
turnover 173x/yr, time in market 12.3% of bars; look-ahead check OK. Year returns 2017-Jan 2022: 4.1 / 11.1 / 0.5 /
20.4 / 15.6 / -0.0%.

| After costs | task1.py | R6 | diff |
|---|---|---|---|
| Sharpe | 2.356 | 0.437 | -1.92 |
| CAGR | 16.06% | 10.45% | -5.6 pts |
| Max DD | -4.14% | -18.25% | -14.1 pts |
| Trades (per yr) | 314 (65) | 418 (87) | +104 |
| Turnover /yr / cost drag (CAGR pts) | 130x / 3.99 | 173x / 5.04 | |
| **wf_oos** | 2.08 | 0.48 | **-1.60** |
| **neigh_mean** (worst) | 2.26 (1.75) | 0.56 (0.40) | **-1.71** |
| **cost2x** | 1.50 | 0.02 | **-1.48** |
| delay1 / **delay2** | 2.18 / 1.72 | 0.45 / 0.69 | -1.72 / **-1.03** |
| **year_min** | 0.15 (2017) | -0.66 (2019) | **-0.81** |
| Best year (2020) removed | 1.56 | 0.34 | -1.23 |
| Year Sharpe 2017-2021 | 0.15 / 2.09 / 1.26 / 4.68 / 2.19 | -0.20 / 0.82 / -0.66 / 0.72 / 1.57 | |

Short sleeve on its own (104 trades, 21.5/yr; 0 held overnight; entry 09:30 open, cover 15:15 open):
gross -16.6 bp per trade, net -21.6 bp (t -0.99), hit rate 49% after costs. By year (n, gross / net bp per trade):
2017 1, -54 / -59; 2018 33, +5.0 / -0.0; 2019 32, -24 / -29; 2020 26, -30 / -35 (hit 62%, so the losses are rare
large rebounds); 2021 8, -24 / -29; Jan 2022 4, -28 / -33. Sleeve-only backtest: Sharpe -0.44, DD -18.3%. It does not
pay its 5 bp round trip; it does not even have a positive gross edge in any year except 2018.

**Verdict: FAIL under rule v3**: every rule v1 test fails by a wide margin. Why: the unconditional intraday give-back
does not carry over to days on which the downtrend and a failing 09:15 bar have already shown themselves. From the
09:30 open the rest of those sessions drifted up on average (mean reversion after a weak open), and the
largest losses came on sharp short-covering rebounds in 2019-2020. Trial counter: 6.

### R7 [T2] Frog-in-the-Pan entry filter: more up days than down days over the shortest horizon — trial 7
- Pre-registered 2026-11-02, before any run. Source: coordinator, from the reviewed external note (not read).
  Baseline: task2.py.
- Hypothesis (Da, Gurun and Warachka 2014): momentum built from many small moves ("continuous information") persists
  more than momentum built from a few large jumps ("discrete information"), because investors under-react to
  information arriving in small amounts. A new buy should come from a continuous winner: more up days than down days
  over the last min(horizons) = 63 trading days.
- Rationale (India): Indian small and mid cap momentum is often jump-driven (results surprises, order wins, operator
  moves, block deals) and such jumps attract attention and revert. The weak prior is noted: Indian evidence on
  continuous-information momentum is thin.
- Rule change: a new buy additionally requires (# days with close-to-close return > 0) > (# days with return < 0)
  over the last 63 daily returns, from last traded prices up to t. Holds, sells, stops, sizing and regime unchanged.
  No new parameter or constant.
- Expected effect: a few top-ranked jump names are skipped and the next eligible name is bought instead; trades and
  turnover roughly unchanged; it may reduce the fast-fade short holds if those were jump names.
- Pass criterion: rule v3 = rule v2 (Sharpe >= 1.9, DD better than -25%, worst-period fair-null skill >= +0.084)
  AND no robustness measure (1/2-day delay, 2x cost, best year removed, worst half-universe, worst neighbour) worse
  by > 0.1.

#### R7 results (2026-11-02; variant `research/variants/t2_R7_fip.py`; log `research/out/r10_t2_R7_log.txt`, raw `research/out/r10_t2_t2_R7_fip.json`)
Official harness: Sharpe 2.030, CAGR 44.40%, max DD -16.77%, 301 trades (130/yr), win rate 49.5%, avg trade +4.58%,
avg hold 21.0 days, time in market 74.8%, turnover 17.0x/yr. Year returns 2022 / 2023 / H1 2024: 15.9% / 73.8% / 16.6%.

| After costs | task2.py | R7 | diff |
|---|---|---|---|
| Sharpe | 2.117 | 2.030 | -0.09 |
| CAGR | 48.09% | 44.40% | -3.69 pts |
| Max DD | -16.31% | -16.77% | -0.46 pts |
| Trades (per yr) | 299 (129) | 301 (130) | +2 |
| Held <= 5 days (avg ret) | 55 (-4.4%) | 54 (-4.3%) | -1 |
| Turnover /yr / cost drag (CAGR pts) | 16.8x / 4.66 | 17.0x / 4.70 | |
| 1-day / 2-day delay | 2.13 / 2.05 | 2.08 / 2.09 | -0.04 / +0.04 |
| 2x cost | 1.95 | 1.86 | -0.09 |
| Best year (2023) removed | 1.21 | 1.20 | -0.00 |
| Half-universes median / worst | 1.85 / 1.44 | 1.81 / 1.41 | -0.04 / -0.02 |
| Neighbours mean / worst | 2.03 / 1.87 | 1.91 / 1.69 | -0.12 / **-0.18** |
| Early-liquid universe | 1.82 | 1.77 | -0.05 |
| Year Sharpe 2022 / 2023 / 2024 | 1.16 / 3.72 / 1.29 | 1.09 / 3.45 / 1.37 | |
| Fair-null skill full | +0.41 | +0.28 | -0.13 |
| Mar-Dec 2022 / Jan-Sep 2023 / Oct 2023-Jun 2024 | +0.80 / +0.03 / +0.21 | +0.65 / -0.02 / +0.02 | |
| **Worst-period skill** (v2: >= +0.084) | +0.034 | **-0.016** | -0.05 |
| Trades actual / null median | 299 / 239 | 301 / 204 | |

**Verdict: FAIL under rule v3**: the primary fails (worst-period skill -0.02; Sharpe and DD pass), and the worst
neighbour falls by 0.18. Skill is lower in all three periods. Trades and short holds are unchanged, so the filter
does not touch the churn. It swaps some top-ranked jump-driven winners for the next name, and in this sample those
jump winners kept going: no evidence that discrete-information momentum reverts in Indian mid caps over 2022-2024.
Trial counter: 7.

Loop 10 closed (coordinator: stop after R6 and R7). Seven trials: R1 (T1) PASS pending audit and the user's
realism decision; R2-R7 FAIL.

## Audit A1: submitted files (audit agent, 2026-11-02)
Scope: task1.py (D-013) and task2.py (D-012) as committed at 0ed6311. Every number below comes from a run I made on this
box (Python 3.13.18, numpy 2.5.3, pandas 3.0.5, 1 BLAS thread; both files reproduce the official 2.356 and 2.117
exactly under these newer versions). Scripts and raw output: `research/audit/a1_t1.py` -> `a1_t1.json`,
`a1_t1_odd.py`, `a1_t1_upday.py`, `a1_t2.py` -> `a1_t2_task2.json`, `a1_t1_variant.py` -> `a1_t1_R1_exit915open.json`,
harness logs `a1_harness_t1.txt`, `a1_harness_t2.txt`, `a1_spotcheck_R2_R5.txt`.

### CRITICAL (rule breach or look-ahead): none found
- T1 look-ahead: whole-prefix equality on 592 truncation cuts (400 random, 60 first-of-day, 60 last-of-day, 80 at
  14:30 decision bars): 0 mismatches. Future-noise injection (all bars after t replaced by a 1%/bar random walk) at
  40 cutoffs plus 10 "drop the rest of the day, append 3 odd bars" tests: 0 mismatches. Code review agrees: SMAs use
  `shift(1)` of completed daily closes; `day_open` is the day's first bar (in the past at 14:30); the loop is causal.
- T2 look-ahead: orders and equity identical, day by day, between the full data and (a) data truncated at
  2022-09-30 / 2023-09-29, (b) the same with every symbol that lists after the cutoff deleted (column existence
  carries no information), (c) all prices x exp(N(0, 0.2)) and volumes randomised after 2023-03-31 plus a fake,
  liquid, trending symbol that exists only after the cutoff: 0 order mismatches over 146 / 393 / 271 days, max
  equity diff 0.0. No same-day close-for-open use is possible (the harness slices `hist`); PCA, regime and
  liquidity use only `hist`; no module-level state.
- Params 4 (T1) and 6 (T2); no hard-coded dates; deterministic.

### HIGH
**H1. T2 skill over its own universe is not established; the 2.12 is mostly survivorship-biased small/mid-cap beta
in one rally.**
- Equal-weight all liquid names + the same regime (close-to-close, signal at t-1; not implementable, a beta
  reference): Sharpe 2.30. Regressing task2 daily returns on it: beta 1.09, alpha +6.7%/yr, **alpha t = 0.79**; IR vs
  the benchmark 0.76, which deflates to DSR 0.18 (N = 30) / 0.09 (N = 100).
- Fair null re-run with 16 NEW seeds (100 to 115; persistent random ranks, same code path): full +0.27 (actual beats
  75% of nulls); periods Mar-Dec 2022 **+0.68**, Jan-Sep 2023 **-0.13**, Oct 2023-Jun 2024 **-0.06**. Daily active
  return vs the mean null path: IR 1.05, **t 1.59**. Ranking skill is visible only in 2022.
- Concentration: 86% of log return earned from Apr 2023 on (Sharpe before Apr 2023 **0.79**, after 3.03); ex-2023
  1.21; top 10 trades = 69% of summed trade returns; top 5 names (TITAGARH, ANANDRATHI, RECLTD, CUPID, JWL) 41%;
  dropping the 10 best days 1.53.
- Deflated Sharpe vs 0 (T = 576 days, skew -1.68, kurtosis 13.0): with the null sampling variance, N = 30 / 100 /
  200 trials give deflated SR **0.74 / 0.44 / 0.29** (DSR prob 0.84 / 0.72 / 0.65). With the (much smaller)
  dispersion of my 23-cell grid (sd 0.12) as V, deflated SR 1.86 / 1.80 / 1.78, but that variance understates the
  search because all variants share the same beta. Trial count: >= 80 full-window configurations (18 failed ideas,
  ~25 loop candidates, ~40 grid cells, R2-R5, R7), so N = 100 is the central case.
- Survivorship: names already liquid at the window start (317) give 1.82 (-0.29).
- **Realistic hidden Sharpe after costs: 0.3 to 1.1 (central about 0.7). Max DD: -15% to -30%.** A -25% breach is
  plausible in a "tougher" market: in-sample skew is strongly negative and the regime has fired only 3 times.

**H2. The adoption statistic (rule v2/v3 worst-period fair-null skill) is dominated by seed noise, and the rules were
written after seeing results.**
- The same submitted file, same periods, 16 different seeds: worst-period skill moves from the lead's +0.03 (24
  seeds 0 to 23) to -0.13. Null per-period spread (p90 - median) is about 0.5 to 0.6 Sharpe, so the standard error
  of a 24-seed null median is about 0.1 and the per-period actual-vs-null difference has an SD of about 0.45. The
  0.05 materiality threshold is smaller than the measurement error. The L6blend choice (worst period +0.03 vs L1c
  -0.12, L6raw -0.26) and the R2-R5 margins (+0.02 to -0.35) are not distinguishable from noise.
- Circularity: rule v2 was defined after four candidates' period results; rule v3 after L7b passed v2 and was
  disliked; T1-L7a (up-day) was adopted under rule v1 on the day v3 was written. All changes since D-010 are
  holdout-informed, so there is no clean out-of-sample number for either submitted file. `wf_oos` re-slices the
  same data and is a robustness proxy, not OOS.
- Fix for the report: say this plainly; quote selection skill with its seed range, or use the daily active-return
  t-stat (1.59) instead of a period minimum.

### MEDIUM
**M1. T1 is one regime deep.** 2020 = 52% of P&L (2020 H2 alone 50%, half-year Sharpe 6.98); 2017 Sharpe 0.15,
2017-2019 1.25, ex-2020 1.56; dropping the 20 best days 1.54; top 10 trades 25% of trade P&L (top 20 43%). DSR is
not the problem: T = 1193 days, skew 0.56, kurtosis 11.4; null-variance deflated SR **1.63 / 1.40 / 1.19 / 1.08** at
N = 10 / 30 / 100 / 200 (DSR prob >= 0.99 throughout; ~100 trials per the earlier skeptic plus the up-day siblings).
The risk is non-stationarity, which DSR does not price. The up-day filter is consistent in sign each year (6 of 6),
but within trend-gated nights the up minus not-up difference is t 1.19 in 2017-2019 (8.5 vs 2.9 bp), t 1.91 in 2020
and t 2.04 in 2021+, so most of its evidence sits in the years used to pick it. In-sample lift 1.73 -> 2.36 should be
expected to roughly halve. **Realistic hidden Sharpe (current task1.py): 0.6 to 1.3, central about 1.0; DD -5% to
-12%.**

**M2. T2 drawdown margin depends on the regime length.** My grids (Sharpe / DD): hold_rank x trail_stop 1.79 to 2.22,
the chosen cell is not a peak (hold_rank 45 gives 2.22); horizons variants 1.87 to 2.20; n_pos x regime_days:
regime_days 125 gives 1.77 to 1.92 and DD -21.5% to **-25.5%** (n_pos 10). The surface is a plateau (grid sd 0.12),
not an isolated peak, but the DD bar is only about 2 regime steps away.

**M3. Survivorship cuts both ways on the score.** The universe is "liquid in Oct 2026", which is the END of the
hidden window, so the hidden score is also survivorship-flattered (late bloomers that rallied into Oct 2026 are in,
dead names are out). The report should say the bias inflates both in-sample and hidden results, and that
names-liquid-at-start (1.82) is only a partial estimate; dead names cannot be added back.

**M4. T1 economics vs score.** The P&L is the spot close-to-09:15-open gap: summed daily contributions are gap
+0.675, 09:15 bar -0.037, session after entry +0.026. I found no stale-print artefact: first open equals the
previous close on 0.08% of days; within-day open vs previous close MAD 0.37 bp (p99 2.0 bp); on held nights the
09:15 bar reverses the gap (corr -0.13; after a >0.5% down gap +16.6 bp, n 12) rather than catching up, which is
the opposite of what stale constituents would cause. The scorer uses spot, so futures basis and GIFT-Nifty-led
openings do not affect the score, but a real futures capture would differ (basis noise, weekend carry). Disclose as
a modelling assumption.

### LOW
- **L1 Odd sessions (T1).** Missing 14:30 bar -> decides at 14:45; Saturday special sessions -> exit only; evening
  Muhurat -> overnight hold decided on one bar's "up day"; one-bar 15:15 day -> holds through. A 2025-style
  afternoon Muhurat (13:45 to 14:30) enters on the 14:30 bar with no later bar, so the fill is the NEXT day's 09:15
  open and the exit 09:30: one round trip on the 09:15 bar (5 bp plus that bar's drift, about -7 bp on average).
  It happens once in the hidden window. History is unchanged when odd sessions are appended.
- **L2 Corporate actions (T2).** SPLPETRO was never traded. The 35% filter only blocks buys after a jump. Holding
  ABFRL / STAR / INDIAGLYCO / ALLCARGO through their hidden-window jump would book a phantom loss of about weight x
  50% (about -3% of equity) via the stop at min(open, trigger). In-sample, 8 of 110 stop exits gapped more than 5%
  through the trigger.
- **L3 Dividends.** Not adjusted. For T2, ordinary yields (momentum names mostly < 1%) cannot trigger a 15% stop or
  move a 3 to 9 month rank materially. For T1, ex-dividend drops lower the spot gap, so the bias is conservative.
- **L4 Timestamps.** Bar-start convention handled correctly (decide 14:30 bar close, fill 14:45 open; exit decided
  on the 09:15 bar close, fill 09:30). Harness-version robustness confirmed on pandas 3.0.5.
- **L5 Hidden-only file without train warm-up:** T1 flat about 100 trading days; T2 buys nothing before 64 rows
  (already known).

### Must be disclosed in report.pdf
1. T2: alpha over EW-liquid + regime t 0.79; selection-skill period increments change sign with the seed set (+0.03
   -> -0.13 worst period); 86% of log return from Apr 2023; top 10 trades 69%; DSR at N = 100: deflated SR 0.44.
2. Survivorship inflates the hidden score too (universe chosen at the end of the hidden window).
3. T1: 2020 = 52% of P&L, 2017-2019 Sharpe 1.25; DSR at N = 100: deflated SR 1.19; up-day (and R1 if adopted) chosen
   after the holdout unlock.
4. Trial counts (T1 ~100, T2 >= 80 configurations, plus loop 10's 7) and that rules v2/v3 were written after seeing
   results.
5. Expectations: T1 about 0.6 to 1.3; T2 about 0.3 to 1.1 with real risk of a DD near -25%.

### Audit of R1: CLEAR (with disclosure)
`research/variants/t1_R1_exit915open.py` (flat decided on the entry day's 15:15 bar, fills at the next 09:15 open).
- Look-ahead: harness check OK; whole-prefix truncation at 436 cuts (incl. 14:30 / 15:00 / 15:15 bars and day
  boundaries) and future noise at 30 cutoffs: 0 mismatches. The odd-session fallbacks are causal by construction.
- Reproduced: Sharpe **2.702**, CAGR 17.02%, DD -4.32%, 314 trades, win 72.3% (matches the R1 entry exactly). Same
  314 entries as task1.py; daily correlation 0.88.
- Mechanism: drops the 09:15 bar (held-night mean -1.2 bp, t -0.91, sd 23 bp), so the gain is mostly variance
  reduction, not a fitted mean. It extends a monotone surface (t_out 09:15 2.36 > 09:30 1.98 > 09:45 1.75 > 10:00
  1.69), so it is not an isolated peak. A 1-bar delay turns R1 back into roughly the current file, so the downside
  is bounded.
- Noise test: paired 20-day block bootstrap of the Sharpe difference: +0.35, 90% CI **[+0.02, +0.73]**, P(<= 0) 4.1%.
  One-sided p of about 0.04 is marginal once the 7 loop-10 trials are counted. By year the difference is +0.30 /
  +0.85 / +0.33 / +0.50 (2017 to 2020) but **-0.03 (2021) and -0.53 (Jan 2022)**, so there is no gain in the only
  years after the original design.
- DSR (null V): deflated SR 1.75 / 1.54 / 1.43 at N = 30 / 100 / 200.
- Expected hidden gain: 0 to +0.3, not +0.35.
- Disclose: the exit fills at the spot index's 09:15 auction-derived print, reversing D-007's stated realism reason
  (and failed_ideas T1 #1); a real futures exit at 09:15 carries opening-spread and basis risk the harness does not
  model; holdout-informed.

### Audit spot-check of FAIL entries
- R2 (`t2_R2_closestop.py`): official harness reproduced, Sharpe 2.139, CAGR 49.35%, DD -18.58%, 257 trades. Matches.
- R5 (`t2_R5_liqhyst.py`): reproduced, Sharpe 2.371, CAGR 55.75%, DD -16.49%, 288 trades. Matches. FAIL is the right
  call, but for the reason the entry gives beyond the rule (gain from two small caps held below the liquidity floor,
  survivorship-exposed). Its rule-v2 margin (+0.02) is inside the seed noise documented in H2, as are all R2-R5
  margins.
- R3, R4, R6, R7: not re-run (FAIL, no adoption pending).

## Lead decision (2026-11-02)
- R1: cleared by audit, NOT adopted by user decision (exit would fill at the 09:15 auction print; D-007 realism kept). DECISIONS.md D-014.
- Audit A1 disclosures added to report.pdf (section 3 and expectation sentences). task1.py and task2.py unchanged: Sharpe 2.356 / 2.117 re-confirmed.

## Loop 11 (2026-11-02): ablation for CAGR (research/ablation.py, research/out/ablation.json)
Goal set by the user: raise CAGR without hurting Sharpe or drawdown. Each variant removes or changes ONE component;
all numbers after costs from the unmodified harness. d1/d2 = 1/2-step fill delay Sharpe, c2 = 2x cost Sharpe.

| Task 1 variant | Sharpe | CAGR | Max DD | Trades | d1 | d2 | c2 |
|---|---|---|---|---|---|---|---|
| submitted | 2.356 | 16.1% | -4.1% | 314 | 2.18 | 1.72 | 1.50 |
| no up-day condition | 1.733 | 16.9% | -7.3% | 608 | 1.64 | 1.22 | 0.59 |
| no 20-day SMA | 2.187 | 18.2% | -6.2% | 390 | 2.05 | 1.64 | 1.36 |
| no 100-day SMA | 2.200 | 19.1% | -4.4% | 398 | 2.00 | 1.51 | 1.40 |
| up-day only (no trend) | 1.323 | 19.0% | -20.7% | 544 | 1.03 | 0.78 | 0.67 |
| every night (no filter) | 0.350 | 10.1% | -40.8% | 1184 | 0.32 | 0.29 | -0.61 |

| Task 2 variant | Sharpe | CAGR | Max DD | Trades | d1 | d2 | c2 | Sharpe ex-2023 | Turnover/yr |
|---|---|---|---|---|---|---|---|---|---|
| submitted | 2.117 | 48.1% | -16.3% | 299 | 2.13 | 2.05 | 1.95 | 1.21 | 16.8x |
| no volatility sizing | 2.152 | 50.0% | -16.6% | 299 | 2.08 | 2.02 | 1.99 | 1.31 | 17.2x |
| fill free cash (with vol sizing) | 2.104 | 49.2% | -15.9% | 297 | 2.11 | 1.95 | 1.94 | 1.28 | 17.1x |
| fill free cash (no vol sizing) | 2.184 | 51.5% | -16.2% | 295 | 2.08 | 1.90 | 2.02 | 1.44 | 17.1x |
| no near-high entry check | 2.207 | 52.3% | -17.4% | 299 | 2.08 | 1.95 | 2.04 | 1.37 | 16.8x |
| no trailing stop | 2.198 | 53.6% | -20.0% | 213 | 2.11 | 2.23 | 2.09 | 1.35 | 11.5x |
| no regime switch | 1.828 | 47.1% | -21.4% | 354 | 1.95 | 2.02 | 1.67 | 1.13 | 18.6x |
| n_pos 10 (weight 10%) | 1.860 | 44.2% | -19.7% | 211 | 1.73 | 1.97 | 1.70 | 0.98 | 17.6x |
| n_pos 12 (weight 8.3%) | 2.006 | 45.3% | -18.5% | 249 | 1.74 | 1.83 | 1.84 | 1.28 | 17.3x |
| hold_rank 45 | 2.221 | 50.5% | -15.1% | 230 | 1.92 | 1.87 | 2.09 | 1.50 | 13.3x |

Findings:
- Task 1 CAGR is structurally capped: every removal adds nights whose net edge is about zero; CAGR rises at most 3
  points (no 100-day SMA: 19.1%) and costs Sharpe 0.16, 2-bar delay -0.21 and 2x cost -0.10 (fails rule v3).
- Task 2 is already about 96% invested whenever the regime is on; the 75% average is regime cash. "Fill free cash"
  therefore adds little (+1.1 to +3.4 CAGR points) and the 2-day delay worsens by up to 0.15.
- Regime switch, 15 names and the trailing stop all earn their place (removing each lowers Sharpe or deepens DD).
- hold_rank 45 looks best on base numbers but loses 0.21 / 0.18 Sharpe at 1 / 2-day delay (fails rule v3) and is
  the best cell of a grid already searched: rejected.
- Only clean CAGR candidate: drop volatility sizing (+1.9 CAGR points, Sharpe +0.035, DD -0.3 pts, all robustness
  measures within 0.05). It was rejected in loop 6 (T2-L6b) on worst-period fair-null skill -0.04 vs +0.03, a gap
  the audit later showed is within seed noise (about 0.15). Decision left to the user.

## Loop 12 (2026-11-03): statistics / learning experiments, pre-registered before any run
User request: try regime / ML / betting / statistical techniques that generalise; no tuning; adopt only under rule v3.

### E1 [T1] Walk-forward OLS of the overnight trade return, trade iff prediction > harness hurdle — trial 8
- File: research/variants/t1_E1_wfols.py. Same timing as task1.py. Each night, OLS (intercept + 4 features: close vs
  20-day SMA, close vs 100-day SMA, close vs today's open, 20-day daily vol) fitted on every COMPLETED night so far
  (expanding window, target = exit-fill open / entry-fill open - 1). Go long iff predicted return > 6.87 bp = 2 sides x
  2.5 bp + one night of carry (harness constants: the Kelly/expected-edge betting rule under a 1x cap). Before 250
  completed nights, the submitted rule is the prior. No new tuned parameter; 250, 20 and the hurdle are fixed a priori.
- Hypothesis: a model that weighs the same information continuously, instead of three hard thresholds, keeps the
  profitable nights the up-day filter drops and drops weak ones it keeps. Expected: similar Sharpe; failure mode is
  noise in the fitted coefficients (overnight returns are noisy; R^2 will be tiny).
- Pass: rule v3 (rule v1 + no robustness measure worse by more than 0.1) against task1.py.

#### E1 results (official harness and research/r10_t1.py; all after costs)
| | task1.py | E1 | diff |
|---|---|---|---|
| Sharpe | 2.356 | 1.571 | -0.78 |
| CAGR | 16.06% | 20.08% | +4.0 pts |
| Max DD | -4.14% | -8.36% | -4.2 pts |
| Trades | 314 | 589 | +275 |
| wf_oos / neigh_mean | 2.08 / 2.26 | 1.62 / 1.64 | -0.46 / -0.63 |
| delay1 / delay2 / cost2x | 2.18 / 1.72 / 1.50 | 1.48 / 1.10 / 0.79 | -0.70 / -0.62 / -0.71 |
| best year removed | 1.56 | 1.08 | -0.49 |
**Verdict: FAIL** (every rule v1 test). The fitted model nearly doubles the nights traded; the extra nights clear the
6.9 bp hurdle only on paper (in-sample noise in a tiny-R^2 regression) and lose once delay or extra cost is applied.
The hard three-condition rule is the better selector. CAGR rises only by taking market exposure with a thin edge.

### E2 [T2] Signal weights learned from their own past information coefficient — trial 9
- File: research/variants/t2_E2_icweight.py. The six component ranks (raw and PCA-residual momentum at 63/126/189
  days) are weighted by max(mean Spearman IC, 0), where each IC compares a day's ranks with the following 21-day
  return and is only counted once that window has fully passed. Equal weights (= task2.py) until 60 IC observations
  exist or if no component has a positive mean IC. IC_DAYS = 21 and MIN_IC = 60 fixed a priori.
- Hypothesis: Fama-MacBeth style learning shifts weight to whichever signal is currently working (raw in broad
  rallies, residual in crowded sell-offs), which a fixed 50/50 blend cannot do. Failure mode: ICs are noisy and
  lag regime turns; the learning period inside the evaluation window is short.
- Pass: rule v3 against task2.py (rule v2 primary + no robustness measure worse by more than 0.1).

#### E2 results (official harness; after costs)
First run was identical to task2.py because of a bug (the IC clock used the fixed-length history slice, so no window
ever completed); fixed with a day counter before any judgement. Fixed version: Sharpe 1.956 vs 2.117, CAGR 44.57% vs
48.09%, max DD -16.35% vs -16.31%, 289 trades vs 299. **Verdict: FAIL** (base Sharpe already 0.16 below; rule v3
fails before the battery). Learned weights follow last month's winner signal and turn late; with about two years of
data the IC estimates are too noisy to beat equal weights, the classic result that equal weighting is hard to beat
out of sample (DeMiguel, Garlappi and Uppal 2009).
