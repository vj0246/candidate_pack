# Improvement loops

All training data is in-sample since the holdout unlock (D-002, D-010), so a change is judged on out-of-sample
proxies from `research/scorecard.py`, never on full-window Sharpe alone.

- Task 1: walk-forward OOS Sharpe (each year, the best of centre + one-step neighbours chosen on earlier years
  only), neighbourhood mean/min Sharpe, per-year Sharpe, 1/2-bar delay, 2x cost.
- Task 2: 8 random half-universes (median/min Sharpe, worst DD), 5 rebalance-weekday offsets, one-step
  neighbourhood, time halves (to Sep 2023 / after), 2x cost, names liquid at the window start (survivorship).

## Acceptance rule (pre-registered 2026-10-28, before any loop)
- Task 1: wf_oos and neigh_mean each up >= 0.05; cost2x not down > 0.05; delay2 not down > 0.10; year_min not
  lower.
- Task 2: halves_median, offset_mean and neigh_mean each up >= 0.05; halves_worst_dd and neigh_worst_dd not worse
  by > 2 points; early not down > 0.10.
- Both: <= 6 parameters; an economic reason (literature where possible).
- Web research is limited to methodology and published evidence. Knowledge of market paths inside the hidden
  windows (Task 1 from Feb 2022, Task 2 from Jul 2024) is never used to choose a design or a parameter.

## Loop 0: baseline (2026-10-28)
| Task 1 | sharpe | wf_oos | fixed_oos | neigh_mean | neigh_min | year_min | year_med | delay1 | delay2 | cost2x | max_dd | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| task1.py (L0) | 1.73 | 1.82 | 1.93 | 1.68 | 1.30 | 0.09 | 1.03 | 1.64 | 1.22 | 0.59 | -7.3% | 126 |

| Task 2 | sharpe | halves_med | halves_min | offset_mean | offset_min | neigh_mean | neigh_min | h1 | h2 | cost2x | early | max_dd | halves_worst_dd | neigh_worst_dd | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| task2.py (L0) | 1.98 | 1.64 | 1.27 | 1.82 | 1.71 | 1.87 | 1.61 | 2.29 | 1.62 | 1.82 | 1.52 | -19.5% | -21.4% | -24.2% | 105 |

Weak spots: Task 1 cost2x 0.59 and year_min 0.09 (calm 2017); Task 2 halves_min 1.27, h2 1.62, survivorship 1.52.

## Loop 1 (2026-10-28): risk scaling and residual momentum
Research: Barroso & Santa-Clara (2015, momentum risk is predictable from its own volatility; scaling nearly
doubles Sharpe); Blitz, Huij & Martens (2011, residual momentum: similar returns, shallower drawdowns);
Boyarchenko et al. (NY Fed SR917, overnight drift is compensation for inventory risk, rising after risk shocks);
Bhat, Pandey & Rao (J. Futures Markets 2024, Nifty variance risk premium is earned overnight).

Pre-registered hypotheses and outcomes:
- T1-L1a volatility gate (trade only if trailing 20-day vol >= 10%; 5th param). EDA first: net per-night return by
  vol tercile +6.6 / +7.6 / +15.7 bp (t 2.4 / 2.3 / 3.5). Calm nights still pay after costs and the high tercile is
  mostly 2020. Scorecard: wf_oos 1.82 -> 1.57, neigh_mean 1.68 -> 1.59 (cost2x 0.59 -> 0.72). REJECTED.
- T2-L1a residual momentum (beta-adjusted vs the equal-weight market, scaled by residual vol; no new param):
  halves_median 1.64 -> 1.90, offset_mean 1.82 -> 2.02, neigh_mean 1.87 -> 1.89, early 1.52 -> 1.73, DDs better.
  Fails the rule on neigh_mean (+0.02). NOT ADOPTED.
- T2-L1b vol-managed new-buy size (basket 126-day vol vs its own running median; no new param): halves_median
  1.66, offset_mean 1.91, neigh_mean 1.97, DDs better. Fails on halves_median (+0.02). NOT ADOPTED.
- T2-L1c = L1a + L1b (pre-registered after seeing L1a/L1b, same rule):

| Task 2 | sharpe | halves_med | halves_min | offset_mean | offset_min | neigh_mean | neigh_min | h1 | h2 | cost2x | early | max_dd | halves_worst_dd | neigh_worst_dd | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| task2.py (L0) | 1.98 | 1.64 | 1.27 | 1.82 | 1.71 | 1.87 | 1.61 | 2.29 | 1.62 | 1.82 | 1.52 | -19.5% | -21.4% | -24.2% | 105 |
| L1a resmom | 1.90 | 1.90 | 1.22 | 2.02 | 1.90 | 1.89 | 1.76 | 1.69 | 2.30 | 1.76 | 1.73 | -17.0% | -19.0% | -21.0% | 95 |
| L1b volsize | 2.03 | 1.66 | 1.34 | 1.91 | 1.81 | 1.97 | 1.72 | 2.33 | 1.64 | 1.90 | 1.58 | -16.5% | -19.1% | -20.0% | 105 |
| L1c resmom+volsize | 1.93 | 1.92 | 1.20 | 2.05 | 1.93 | 1.92 | 1.79 | 1.74 | 2.29 | 1.79 | 1.73 | -16.4% | -18.7% | -19.9% | 95 |

  L1c: halves_median +0.287, offset_mean +0.233, neigh_mean **+0.0485** (rule needs +0.05), DDs and early better.
  Misses the pre-registered threshold by 0.0015, so it is NOT ADOPTED under the rule. Flagged for the user's decision
  at the end of the loops; Loop 2 scores Task 2 ideas on both tracks (L0 and L1c).

Status after Loop 1: task1.py and task2.py unchanged.
