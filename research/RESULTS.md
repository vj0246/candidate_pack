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
