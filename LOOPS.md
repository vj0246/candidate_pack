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

## Loop 2 (2026-10-28): factor momentum and inverse-volatility weights
Research: Ehsani & Linnainmaa (J. Finance 2022, factor momentum: factor returns are autocorrelated and stock
momentum crashes when that breaks); volatility weighting applied to momentum (J. Alternative Investments; Baltas
2015): inverse-vol weights raise momentum Sharpe and cut drawdowns.

Pre-registered (no new parameter), each scored on both tracks:
- T2-L2a factor-momentum regime: walk-forward index of our own top-n basket (in `state`, no look-back bias); risk-off
  below its regime_days average. L0: halves_median 1.21, neigh_mean 1.49, DD -26%. L1c: 1.69 / 1.71. REJECTED on both
  (the factor index whipsaws and forces repeated sell-alls).
- T2-L2b inverse-vol new-buy weights. On L0: 1.60 / 1.82 / 1.88, REJECTED. On L1c (= residual momentum + vol-managed
  size + inverse-vol weights), against the adopted L0 baseline: halves_median +0.37, offset_mean +0.29, neigh_mean
  +0.08, halves_worst_dd -21.4% -> -18.8%, neigh_worst_dd -24.2% -> -20.0%, early 1.52 -> 1.88. PASSES. ADOPTED.

| Task 2 | sharpe | halves_med | halves_min | offset_mean | offset_min | neigh_mean | neigh_min | h1 | h2 | cost2x | early | max_dd | halves_worst_dd | neigh_worst_dd | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| task2.py (L0) | 1.98 | 1.64 | 1.27 | 1.82 | 1.71 | 1.87 | 1.61 | 2.29 | 1.62 | 1.82 | 1.52 | -19.5% | -21.4% | -24.2% | 105 |
| L2 L0+factor | 1.48 | 1.21 | 0.94 | 1.38 | 1.17 | 1.49 | 1.16 | 2.00 | 0.82 | 1.32 | 0.92 | -26.1% | -28.3% | -30.9% | 107 |
| L2 L0+invvol | 1.94 | 1.60 | 1.25 | 1.82 | 1.64 | 1.88 | 1.59 | 2.17 | 1.67 | 1.81 | 1.63 | -18.7% | -21.9% | -26.4% | 101 |
| L2 L1c+factor | 1.75 | 1.69 | 1.18 | 1.86 | 1.75 | 1.71 | 1.59 | 1.45 | 2.29 | 1.61 | 1.59 | -15.6% | -16.8% | -19.3% | 94 |
| **L2 L1c+invvol (adopted, task2.py L2)** | 1.89 | **2.01** | 1.11 | **2.11** | 1.89 | **1.95** | 1.64 | 1.55 | 2.51 | 1.74 | **1.88** | -15.7% | -18.8% | -20.0% | 94 |

Extra check before adopting (`research/loop2_check.py`, 8 random half-universes, medians):
- 2022: L0 0.86 vs L2 0.88 (L2 better in 5/8).
- Mar 2022 to Sep 2023: L0 1.90 vs L2 1.76 (L2 WORSE in 7/8).
- Oct 2023 to Jun 2024: L0 1.55 vs L2 2.80.
- 2024 H1: 1.09 vs 1.93.
- Worst time half: 1.55 vs 1.76.
- Component attribution (h1): residual momentum causes the drop (L1a h1 1.69); vol sizing does not (L1b h1 2.33).
  Residual momentum lags beta-led rallies and protects in cluster sell-offs, as the literature says.

Trade-off for the user: official harness, full window: L2 Sharpe **1.895** (DD -15.73%, CAGR 34.39%) vs L0 1.979
(DD -19.54%, CAGR 47.18%). L2 is better on every out-of-sample proxy but falls just under the 1.9 in-sample bar.
L0 is kept as research/variants/t2_L0.py. The clean task2.py rewrite reproduces the scored candidate exactly
and adds NaN guards on the volatility terms. report.pdf is now STALE (still describes L0).

Task 1: no change attempted this loop (no principled fix for its cost sensitivity survived loop 1).

## Loop 3 (2026-10-28): hybrid hold (Task 1) and signal blend (Task 2)
- T1-L3a hybrid hold: on days held overnight with the trend still up, stay in through the day instead of paying 5 bp
  to exit at 09:30 and re-enter at 14:45. First EDA (`loop3_t1_eda.py`) looked favourable (skipped stretch -4.1 /
  -0.2 / -2.5 bp by vol tercile, all better than the 5 bp round trip), but it conditioned on the 14:30 re-entry,
  which depends on the same afternoon prices: a hidden look-ahead. Causal version (`loop3_t1_eda2.py`, decided
  at 09:15 only): stretch -8.59 bp (t -3.73), benefit of holding through -3.86 bp/day (t -1.66), adds 55 bp of
  daytime noise. REJECTED before building. Confirms the daily exit is right.
- T2-L3a blend of raw and residual momentum ranks (50/50, no new param), against adopted L2: halves_median 2.01 ->
  1.80, offset_mean 2.11 -> 2.03, neigh_mean 1.95 -> 1.89. REJECTED under the rule. Note for the user: it has the
  best worst case (halves_min 1.11 -> 1.50; time halves 1.78 / 2.08 vs 1.55 / 2.51).

| Task 2 | sharpe | halves_med | halves_min | offset_mean | offset_min | neigh_mean | neigh_min | h1 | h2 | cost2x | early | max_dd | halves_worst_dd | neigh_worst_dd | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2 adopted | 1.89 | 2.01 | 1.11 | 2.11 | 1.89 | 1.95 | 1.64 | 1.55 | 2.51 | 1.74 | 1.88 | -15.7% | -18.8% | -20.0% | 94 |
| L3a blend | 1.88 | 1.80 | 1.50 | 2.03 | 1.88 | 1.89 | 1.74 | 1.78 | 2.08 | 1.75 | 1.69 | -17.2% | -18.9% | -20.5% | 101 |

Status after Loop 3: task1.py unchanged since L0; task2.py = L2.

## Loop 4 (2026-10-28): verification (`research/loop4_verify.py`)
- Random-selection null for Task 2: same regime, stops, liquidity filter and sizing, stocks picked at random
  (24 seeds each).
  - L2, random from all liquid names: Sharpe median 0.75 (5% to 95%: 0.31 to 1.08), DD -14.7%, CAGR 9.6%.
  - L2, random from positive-63-day names: median 0.84 (0.32 to 1.56).
  - L0, the same two nulls: 0.85 (0.38 to 1.20) and 0.87 (0.22 to 1.81).
  - The actual strategies (1.89, 1.98) beat 24/24 seeds in every null. The momentum ranking adds about +1.0 Sharpe
    beyond what timing and a survivorship-flattered universe give for free.
- 20-day block bootstrap, 90% intervals: Task 1 1.73 [0.83, 2.61]; Task 2 L2 1.89 [0.73, 3.23]; Task 2 L0 1.98
  [0.71, 3.35]. P(Sharpe > 0) >= 0.996 for all. The edges are real but the true Sharpe is uncertain by about +-1, so
  in-sample gaps under about 0.3 are not evidence.

## Summary after 4 loops
| | Before loops | After loops |
|---|---|---|
| Task 1 | task1.py L0 | unchanged (3 ideas tested, all failed the OOS proxies) |
| Task 2 | L0: full 1.98, halves median 1.64, offsets 1.82, neighbourhood 1.87, survivorship 1.52, worst DD -24.2% | L2: full 1.895, halves median 2.01, offsets 2.11, neighbourhood 1.95, survivorship 1.88, worst DD -20.0% |

Open decision for the user: L2 (better on every OOS proxy, full-window Sharpe 1.895 just under the 1.9 bar) vs
L0 (full-window 1.98) vs L3a (most consistent: worst half-universe 1.50; median metrics lower). report.pdf to be
regenerated after the choice.

## Final choice (2026-10-28, user objective: win in-sample AND out-of-sample)
Among tested Task 2 versions that clear the 1.9 full-window bar, pick the best on the OOS proxies:

| Version | full-window | halves_med | offset_mean | neigh_mean | early | worst DD (halves / neigh) |
|---|---|---|---|---|---|---|
| L0 | 1.98 | 1.64 | 1.82 | 1.87 | 1.52 | -21.4% / -24.2% |
| L1b vol sizing | 2.03 | 1.66 | 1.91 | 1.97 | 1.58 | -19.1% / -20.0% |
| **L1c residual momentum + vol sizing (SUBMITTED)** | **1.935** | **1.92** | **2.05** | 1.92 | **1.73** | **-18.7% / -19.9%** |
| L2 (L1c + inverse-vol weights) | 1.895 (fails bar) | 2.01 | 2.11 | 1.95 | 1.88 | -18.8% / -20.0% |

- task2.py rewritten as L1c (clean, NaN guards); reproduces the scored L1c exactly. Official harness: Sharpe 1.935,
  DD -16.36%, CAGR 36.43%, 217 trades.
- Random-selection null (24 seeds): median 0.86 (5% to 95%: 0.36 to 1.21); actual beats 24/24 (also 24/24 against
  positive-63-day random picks).
- Block bootstrap 90%: Task 1 [0.83, 2.61], Task 2 [0.76, 3.29].
- Full-window grids for L1c: 1.53 to 2.10, 10 of 18 cells >= 1.9 (L0: most below 1.9). Monthly rebalance scores 2.02;
  not switched (post hoc).
- Caveat: the in-sample margin is 0.035, and L1c missed the pre-registered neighbourhood threshold vs L0 by 0.0015;
  both stated in the report. Task 1 unchanged.
- report.pdf regenerated (3 pages) with a new section 3 (out-of-sample robustness) and a full disclosure of
  post-holdout changes.

## Loop 5 (2026-10-28): new approaches, with reviewer agents running in parallel
Agents launched (read-only): look-ahead audits of task1.py and task2.py; skeptic reviews of the Task 1 and
Task 2 results and of the loop selection process.

- T1-L5a daytime leg (does 09:30 -> 11:30 predict 11:30 -> 14:45?). EDA (`loop5_t1_eda.py`): corr +0.144 but rank
  corr +0.077, by year -0.02 to +0.27; trading the morning sign loses -2.40 bp/day after costs (t -1.42); |morning| >
  0.3% / 0.5%: +0.9 / +1.9 bp (t < 0.3). REJECTED at EDA. Afternoons in uptrends drift down (-3.3 bp, t -1.9),
  consistent with the overnight design.
- T2-L5a residual vs top-3 principal components instead of the market only (no new param). vs L1c: halves_median
  -0.037, offset_mean -0.006, neigh_mean +0.050; worst DD halves -18.7% -> -15.9%, neighbours -19.9% -> -16.0%;
  early -0.05; full window 1.935 -> 2.07. NOT ADOPTED (a tie on the primary proxies); noted as the strongest
  drawdown improver.
- T2-L5b monthly rebalance (scored 2.02 on the full window after the fact). halves_median -0.49, offset_mean -0.29
  (offset_min 1.42). REJECTED: the 2.02 was calendar luck.

| Task 2 | sharpe | halves_med | halves_min | offset_mean | offset_min | neigh_mean | neigh_min | h1 | h2 | cost2x | early | max_dd | halves_worst_dd | neigh_worst_dd | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1c (current) | 1.93 | 1.92 | 1.20 | 2.05 | 1.93 | 1.92 | 1.79 | 1.74 | 2.29 | 1.79 | 1.73 | -16.4% | -18.7% | -19.9% | 95 |
| L5a PCA-3 residual | 2.07 | 1.89 | 1.24 | 2.05 | 1.92 | 1.97 | 1.74 | 1.76 | 2.61 | 1.91 | 1.68 | -13.6% | -15.9% | -16.0% | 102 |
| L5b monthly | 2.02 | 1.43 | 1.15 | 1.76 | 1.42 | 1.92 | 1.73 | 1.60 | 2.75 | 1.89 | 1.68 | -17.0% | -18.1% | -19.8% | 75 |
- T2-L5c daily evaluation with the rank buffer (natural tranching; Hoffstein, Faber and Braun on rebalance timing
  luck: often > 100 bp/yr; fix = rebalance "a little but frequently"). New value of the existing `rebalance` param.
  - On L1c: halves_median +0.125, offset_mean -0.070, neigh_mean -0.002, worse DDs. REJECTED.
  - On L5a (PCA-3 residual + daily): halves_median +0.120, offset_mean +0.190, neigh_mean +0.153, halves_worst_dd
    -16.4% (better), neigh_worst_dd -18.5% (better), early 1.73 -> 2.10, cost2x 2.06. PASSES the rule.
  - Official harness: Sharpe 2.241, DD -15.28%, CAGR 43.61%, 285 trades, 81 s with agents loading the CPU.
    Years 2022 +14.6%, 2023 +65.6%, 2024 H1 +22.2%.
  - Concerns: gain concentrated after Sep 2023 (h1 1.77 vs 1.74; h2 3.06 vs 2.29); weakest neighbour 1.54; about
    123 trades/yr. PENDING: random-selection null and the reviewer agents' findings before swapping task2.py.

| Task 2 | sharpe | halves_med | halves_min | offset_mean | offset_min | neigh_mean | neigh_min | h1 | h2 | cost2x | early | max_dd | halves_worst_dd | neigh_worst_dd | trades/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L5 daily (on L1c) | 1.98 | 2.05 | 1.37 | 1.98 | 1.98 | 1.92 | 1.71 | 1.96 | 2.04 | 1.82 | 1.92 | -19.3% | -21.5% | -24.4% | 115 |
| L5 PCA-3 + daily | 2.24 | 2.04 | 1.18 | 2.24 | 2.24 | 2.08 | 1.54 | 1.77 | 3.06 | 2.06 | 2.10 | -15.3% | -16.4% | -18.5% | 125 |

### Agent findings so far (loop 5)
- Task 1 look-ahead audit: no look-ahead. Verified at 7,243 truncation cuts with bit-identical SMAs (a mutant without
  `shift(1)` fails 4,584 of them), whole-prefix equality on 914 cuts incl. the Muhurat day, holidays and a synthetic
  2022-2026 extension with odd sessions; all 608 trades fill 14:45 -> 09:30. Findings:
  (1) our `strict_lookahead` and the harness check compare only the last position, so a real leak (no `shift(1)`)
  passes both: low power;
  (2) `wf_oos` re-slices the same window around a centre chosen on 2017-2020, so it is a robustness proxy, not clean
  OOS; the only clean figure is the 2021 holdout (0.94);
  (3) an afternoon Muhurat session costs about 0.1% once;
  (4) a hidden-only run without train warm-up sits flat for about 5 months.
- Task 1 skeptic: partly believe; realistic hidden Sharpe about 0.9.
  - 2020 H2 = 64.5% of P&L; without 2020 0.88 (deflated 0.32 to 0.70); about 94 trials (15 to 30 effective).
  - Breakeven 4.3 bp/side without 2020; a 4 bp/night futures-capture haircut kills it outside 2020.
  - The trend gate's value is mostly 2020 crash avoidance: ungated overnight scored 1.35 in the holdout vs 0.94 gated.
- Follow-up candidates, both prompted by full-sample observations (disclosed):
  - T1-L5b faster gate 10/100: wf_oos 1.84 (+0.02), neigh 1.75 (+0.07), year_min 0.57, ex-2020 1.14, holdout 1.43.
    REJECTED: fails wf_oos, and in 2017-2020 a 10-day gate scored worse than 20 (1.75 vs 1.95). Its advantage comes
    from the holdout year, so adopting it would be holdout-fitting.
  - T1-L5c single 20-day gate (drops n_slow): wf_oos 1.81, neigh 1.61, year_min 0.60, 2017-19 1.26 vs 0.89,
    160 trades/yr. REJECTED. The 100-day filter mostly buys 2020 crash protection at the cost of balance in normal
    years.
- Task 1 stays unchanged. Report to add: 2020 H2 share, trial count, realistic expectation, wf_oos as a proxy.
- Random-selection null for the PCA-3 + daily candidate: two failed attempts (my bugs, not the strategy's):
  (1) random scores redrawn daily -> median -2.7, invalid (daily churn);
  (2) week-constant scores, but assigned by position in the eligible pool, so any pool change reshuffled identities
      -> median -0.65, invalid.
  Fixed (3): scores keyed by symbol and constant within a week (verified identical across days of a week). Random picks
  median 0.97 (5% to 95%: 0.59 to 1.54); positive-momentum random picks median 1.00 (0.64 to 1.37). The candidate's
  2.24 beats 24/24 in both. Selection adds about +1.25 Sharpe.
- Task 2 look-ahead audit (of L1c): no look-ahead; future-noise perturbation leaves past equity bit-identical; order
  invariants hold; runtime linear (~35 ms per call, 2x data fine). Robustness findings:
  (1) the regime needs 100 days, so with a short warm-up it sits in cash about 100 days (their test: 2.57 -> 1.82);
  (2) a NaN day before a jump hides it from the artifact filter;
  (3) a NaN close at a lookback anchor voids eligibility and can force a sell;
  (4) the stop peak is read from a 260-row tail;
  (5) vol sizing adds only about +0.03 Sharpe in-sample and depends on the start date (noise about 0.15);
  (6) half-universes were used for selection, so they are no longer independent; the "early" test only removes
      late-bloomers, it does not test dead names.
- L6 final candidate = PCA-3 residual + daily evaluation + fixes for (1)-(4): regime uses the available history (min
  21 days), forward-filled prices for returns, artifact detection and anchors; stop peak from full history. Results
  vs current L1c: halves_median +0.067, offset_mean +0.214, neigh_mean +0.157, worst DDs -16.4% / -18.5%, early 2.10,
  full 2.27, cost2x 2.08. PASSES. Swap after the Task 2 skeptic reports; a fresh look-ahead agent audits the swapped
  file.
- research/common.py strict_lookahead now compares the whole position prefix (audit finding: last-value checks miss
  leaks in thresholded signals).

### Task 2 skeptic review (loop 5) and corrections
Verdict WEAKENED. The 1.935 reproduces exactly; no look-ahead or accounting bug. But:
- **My random-selection nulls were invalid** (loop 4 for L0/L2, final_verify for L1c, loop 5 for L6): random ranks
  redrawn weekly churn about 85% of the book (~500 trades/yr vs 93), about 11 CAGR points of pure cost.
  WITHDRAWN: "random picks median 0.86, beaten 24/24, selection adds about +1.0" and "+1.25" for L6.
  - Fair null (persistent random ranks, same pool/regime/stops/sizing/costs): median 1.65 for L1c, so selection adds
    about +0.28 Sharpe (p about 0.2).
  - Rank IC of the residual score about 0 (20-day +0.004); raw momentum +0.029 (t 1.1). The edge is a right tail of
    a few names.
- Return is mostly universe beta in one bull episode:
  - Apr 2023 to Jun 2024 = 94% of P&L; before it Sharpe 0.45; ex-2023 1.07.
  - Equal-weight all liquid names + the same regime (not implementable under the 15-name cap) = Sharpe 2.15,
    DD -9.9%.
  - Least-liquid quintile Sharpe 2.66: a small and mid-cap tilt.
- Concentration: top 5 names 51% of P&L; blacklisting the top 5 winners gives 1.29. One entry day (2023-04-18,
  15 buys) made 26% of P&L.
- Survivorship haircut about -0.2 to -0.6 (ghost-loss stress: 2% of trades at -35% gives 1.66).
- Proxies are not independent: daily-return correlation with base is 0.82 to 0.88 (half-universes) and 0.94 to 0.95
  (offsets). They test name and timing noise, never the period. **This is a blind spot in the acceptance rule.**
- Post-holdout drift: original design dev 2.13 / holdout 1.00; L1c dev 1.74 / holdout 2.29. Holdout-fit cannot be
  told apart from a real gain.
- Regime filter and stops are drawdown insurance (regime about +0.1 Sharpe; stops cost 0.17 Sharpe and cut DD from
  -21% to -16%); vol scaling is decorative (+0.03).
- Expectation on fresh data: about 1.0 to 1.4 (agent judgement).
- Its advice: fair null + EW-plus-regime baseline in the report; a liquidity floor of 20-30 cr a priori; cap new buys
  per day (tranche entries); do not prefer residual over raw on current evidence; do not swap in L6 on a full-window
  gain.

Response: L6 swap ON HOLD. New test `research/fairnull.py`: each candidate vs its own fair null (24 persistent-rank
seeds), split into 3 periods (Mar-Dec 2022, Jan-Sep 2023, Oct 2023-Jun 2024), for L0, L1c, L6 and L6raw (L6
infrastructure with a raw momentum score) to separate infrastructure from score.

### Fair-null results (`research/fairnull.py`, 24 persistent-rank seeds each)
| Candidate | full: actual / null / increment | Mar-Dec 2022 inc | Jan-Sep 2023 inc | Oct 2023-Jun 2024 inc | worst period |
|---|---|---|---|---|---|
| L0 raw, weekly | 1.98 / 1.67 / +0.30 | +0.77 | +0.14 | -0.27 | -0.27 |
| L1c residual, weekly (current) | 1.93 / 1.68 / +0.25 | +0.21 | -0.12 | +0.40 | -0.12 |
| L6 PCA-3 residual, daily | 2.27 / 1.71 / +0.56 | +0.68 | -0.36 | +1.12 | -0.36 |
| L6raw raw, daily | 2.10 / 1.71 / +0.39 | +0.88 | +0.62 | -0.26 | -0.26 |

Raw and residual momentum add skill in different periods; daily infrastructure helps the raw score too.

**Rule v2 (adopted 2026-10-28 in response to the independent review, before testing L6blend; applied to all
candidates):** among candidates with full-window Sharpe >= 1.9 and DD better than -25%, choose the highest
worst-period increment over its own fair null (3 periods); break ties by mean increment. Pre-registered candidate:
L6blend = average of raw and PCA-3 residual percentile ranks on L6 infrastructure (no new parameter).

### Loop 5 decision (rule v2)
- L6blend fair null: full 2.12 vs null 1.71 (+0.41); periods +0.80 / -0.02 / +0.25; worst -0.02, the best of all
  candidates (L1c -0.12, L6raw -0.26, L0 -0.27, L6 -0.36). Scorecard: halves median 1.86 (worst 1.45), neighbours
  2.03 (worst 1.80), halves 2.05 / 2.29, cost2x 1.95, early 1.81, worst DD -21.5%.
- ADOPTED as task2.py (clean rewrite identical to the scored file). Official harness: Sharpe 2.119, DD -16.31%,
  CAGR 48.03%, 298 trades, 45 s. 13 of 18 grid cells >= 1.9. Bootstrap 90% [0.87, 3.54].
- Reference (not implementable): equal-weight all liquid names + same regime: Sharpe 2.14, CAGR 34.3%, DD -10.0%.
- report.pdf rewritten: invalid null claims removed; fair-null table by period; rule v2; EW reference; Task 1
  honesty (2020 H2 = 64% of P&L, expectation about 0.9, wf_oos is a proxy).
- PENDING: look-ahead audit of the new task2.py by a reviewer agent (launched, not yet reported).

### Audit of the adopted task2.py and fixes (loop 5 close)
- Reviewer agent: no look-ahead (future-noise perturbation: equity, order lists and state bit-identical up to each
  cutoff); SVD sign-invariant; thread-count invariant; the earlier audit's fixes confirmed; invariants hold.
- Findings fixed:
  (1) score ties were broken by alphabetical column order (about 0.02 Sharpe of noise) -> ties now broken by the
      189-day return; reversed column order now gives identical equity;
  (2) docstring overstated the short-history behaviour (nothing can be bought before 64 rows) -> corrected;
  (3) "NSE bands <= 20%" is false for F&O stocks -> the 35% filter is now described as a conservative trade-off;
  (4) fewer than 10 eligible names would sell the whole book -> rank-based sells are skipped without a valid
      ranking (never triggered in the data).
  Disclosure added to the report: number of statistical factors, score mix and vol sizing were compared, not tuned.
- Final task2.py, official harness: Sharpe 2.117, CAGR 48.09%, DD -16.31%, 299 trades.
  - Fair null: +0.41 full; by period +0.80 / +0.03 / +0.21 (positive in all three).
  - Bootstrap 90% [0.88, 3.51]; 2x cost 1.95; 13 of 18 grid cells >= 1.9; liquid-at-start 1.82; best year
    removed 1.21.

## Loop 6 (2026-10-28): tranching and simplification, judged by Rule v2
Rule v2 adoption carries rule v1's +0.05 materiality threshold (a change must raise the worst-period skill by
>= 0.05); otherwise the incumbent stays.
- T2-L6a tranched entries (at most n_pos // 3 = 5 new buys a day; no new param), prompted by the skeptic's finding
  that one entry day made 26% of L1c's P&L. Fair null: full +0.37; periods +0.78 / +0.04 / +0.19 (worst +0.04 vs
  +0.03). Scorecard: full 2.06, halves 1.85 (worst 1.39), neighbours 1.95, cost2x 1.89, worst DDs -18.7% / -19.5%.
  NOT ADOPTED: +0.01 on the worst period is noise; slightly lower drawdowns at a small Sharpe cost.
- T2-L6b drop volatility sizing (simplification; reviewers called it decorative). Fair null: full +0.42; periods
  +0.81 / -0.04 / +0.27 (worst -0.04 vs +0.03). REJECTED: the sizing protects the weakest period (Jan-Sep 2023).
- Submitted task2.py scorecard (for the record) printed above in the session; see
  research/out/scorecard_t2_final.json.

## Loop 7 (2026-10-29): rule book, pipeline, Kelly and the India literature
- Built `research/rulebook.py` (21 automated checks per task covering every rule in the email, README and harness;
  summary in RULEBOOK.md) and `research/pipeline.py` (every strategy: base, 1/2-bar or 1/2-day delay, 2x cost, time in
  market, overnight exposure, holding, drags, year-wise, best year removed, Kelly multiple).
- Kelly (research agent + own derivation): growth-optimal leverage f* = mean/variance is about 30x (Task 1) and 11x
  (Task 2) in-sample, and still far above 1 at half the Sharpe, so the 1x cap binds. Kelly says full size when the
  expected edge is positive and flat when it is not; that is what the gates and the regime do.
  - The agent's sharper rule: a state adds Sharpe only if its mean/variance exceeds the strategy's overall
    mean/variance. For Task 1 the vol terciles give 0.0044 / 0.0035 / 0.0040 vs 0.0040 overall, so a high-vol filter
    cannot help. Rejected from first principles, no backtest.
- India literature (agent; samples before the hidden windows only):
  - NSE momentum indices use vol-adjusted 6m/12m returns.
  - Momentum pays mainly after up markets (supports the regime filter).
  - Indian short-term reversal supports skipping the last month.
  - Nifty overnight evidence is thin.
- Pre-registered tests:
  - T2-L7a vol-adjusted raw leg: worst-period skill -0.94 (Jan-Sep 2023). REJECTED.
  - T2-L7b skip last month (12-1): fair-null periods +0.31 / +1.06 / +0.11 (worst +0.11 vs +0.03); scorecard full
    2.15, halves 1.90 (worst 1.35), neighbours 2.05 (worst 1.65), early 1.92. Passed rule v2 and was adopted, then
    REVERSED. The pipeline (built before this test) showed it weaker on: best year removed 0.94 vs 1.21; 1-day delay
    2.01 vs 2.13; 2-day delay 1.90 vs 2.05; worst half-universe 1.35 vs 1.44; worst neighbour 1.65 vs 1.87; turnover
    20.5x vs 16.8x. Its rule-v2 gain (+0.08) is within noise.
  - T1-L7a enter only if the 14:30 close is above today's opening level (agent idea, weaker evidence, flagged as a
    data-mining risk). Rule v1:
    - wf_oos 1.82 -> 2.08, neighbourhood 1.68 -> 2.26, 2x cost 0.59 -> 1.50, 2-bar delay 1.22 -> 1.72, worst year
      0.09 -> 0.15.
    - Every year and half-year improved (no negative half-years); without 2020 0.88 -> 1.56; 2021 0.94 -> 2.16
      (not clean: tested after the unlock).
    - Random-night null (keep a random 314 of 608 nights, 300 draws): median 1.26, 95th pct 1.74 vs 2.35 for the
      filter (beats 100%; dev 99.7%, 2021 97.7%).
    - Siblings: above yesterday's close 2.27, above today's mean 2.21, above the 09:30 open 2.80; only "last 30
      minutes up" fails (1.51). Not an auction-print artefact; we kept the pre-registered 09:15 version, not the
      best sibling.
    - Rule book 21/21. ADOPTED. Official: Sharpe 2.356, CAGR 16.06%, DD -4.14%, 314 trades (65/yr).
    - The skeptic agent for this change hit a rate limit; the sibling and null checks above were done instead.

**Rule v3 (2026-10-29, applies to all later decisions):** a change is adopted only if its primary criterion passes
(rule v1 for Task 1, rule v2 for Task 2) AND no pipeline robustness measure gets worse by more than 0.1 Sharpe.
The measures: 1- and 2-step delays, 2x cost, best year removed, worst half-universe, worst neighbour.
T1-L7a passes v3; T2-L7b fails it.


## Loop 8 (2026-10-29): cost forensics and cost-aware ideas (`research/costs.py`)
All figures after costs unless labelled gross.
- Task 1 cost curve (bp/side: Sharpe):
  0 (gross) 3.18 / 1 bp 2.85 / 2.5 bp (harness) 2.36 / 3.75 bp 1.93 / 5 bp 1.50 / 7.5 bp 0.61.
  - Per night: gross +21.0 bp vs a 6.9 bp hurdle (2 sides + carry), net +14.2 bp.
  - Every signal-strength tercile is profitable after costs (net +8.3 to +21.4 bp, t 2.0 to 4.2), so a confidence
    threshold would cut profitable nights. The up-day condition already halved trades (2x-cost Sharpe 0.59 -> 1.50).
- Task 2 cost curve (bp/side: Sharpe): 0 (gross) 2.28 / 10 bp 2.20 / 20 bp (harness) 2.12 / 40 bp 1.95 / 60 bp 1.79.
  - Cost drag 4.7 CAGR points.
  - Trades: rank-outs 152 (51%, +6.3% avg), stops 109 (36%, +4.0%), regime sell-offs 37 (12%, +0.9%, only 3
    events).
  - Churn: 55 trades held <= 5 days, -4.4% avg.
- Research agent (turnover, regime whipsaw, stops, Indian costs): our 1:2 rank buffer is the Novy-Marx-Velikov
  buy/hold spread; Indian delivery statutory costs about 0.11-0.12%/side, so 0.2% all-in is fair for liquid names.
- Pre-registered tests (zero new parameters), judged by rule v3:
  - T2-L8e re-entry block after a stop-out: identical results (2.117, 299 trades). REDUNDANT: the existing
    within-15%-of-63-day-high entry check already blocks stopped names.
  - T2-L8d no trailing stop: official 2.198, CAGR 53.6%, DD -20.0%, 213 trades (-29%); halves 2.09 (worst 1.63),
    neighbours 2.12, cost2x 2.09; but fair-null worst period -0.12 (vs +0.03) and worst DDs -23.3% / -24.8%
    (vs -20.0% / -21.5%). REJECTED: the stop is drawdown insurance worth keeping for a tougher, risk-judged hidden
    period.
- Final state: task1.py 2.356 / -4.14% (bootstrap 90% [1.41, 3.26]); task2.py 2.117 / -16.31% ([0.88, 3.51]).
  Rule book 42/42 PASS.

## Loop 9 (2026-10-29): regime hysteresis (`research/variants/t2_L9a_hyst.py`)
- Idea (research agent, loop 8): after a risk-off, re-enter only once the regime's own 100-day average has turned
  up, to avoid whipsaw re-entries. Zero new parameters.
- Official: Sharpe 2.121 vs 2.117, DD -16.31% (same), 298 vs 299 trades. Below the +0.05 materiality threshold, so
  REJECTED without the full battery: extra code for noise. With only 3 risk-off events in sample, re-entry timing
  cannot be measured.
- Partial de-risking was not re-run: it is the soft regime already rejected (failed_ideas T2 #4).
- Conclusion: the cost-aware levers are exhausted for this sample. Submitted files unchanged.

## Loop 10 (2026-11-02): research agent + audit agent (details in research/RESULTS.md)
- Seven pre-registered ideas, judged by rule v3. R1 (T1 exit at the 09:15 open) PASSED: 2.702 / -4.32%; not adopted
  by user decision (auction-print realism, D-014). Failed: R2 close-based stop 2.139, R3 buy after down close 2.098,
  R4 5-day score smoothing 1.970, R5 liquidity floor 2.371 (gain from survivorship-exposed small caps), R6 T1
  intraday short sleeve 0.437, R7 frog-in-the-pan filter 2.030. R6 and R7 came from a reviewed external note
  (research/review_external_research.md).
- Audit A1: no look-ahead; T2 skill weak (alpha t 0.79), deflated Sharpe T1 1.08 to 1.40, T2 0.29 to 0.74 (null
  dispersion). Disclosed in report.pdf. Submitted files unchanged.

## Loop 11 (2026-11-02): ablation for CAGR (research/ablation.py; table in research/RESULTS.md)
- 16 one-component variants. No change adopted (D-015): Task 1 CAGR is capped by the edge per night; Task 2 is
  already fully invested when risk-on; the only clean lever (drop volatility sizing, +1.9 CAGR points) is noise-level.

## Loop 12 (2026-11-03): learning methods (details in research/RESULTS.md)
- E1 walk-forward OLS for Task 1 (1.571) and E2 IC-weighted signal blend for Task 2 (1.956) both fail; no change (D-017).
