# Audit A2: compliance, report reproduction and walkthrough explainability (2026-11-02)

Scope: task1.py (D-013), task2.py (D-012), report.pdf (3 pages, as built 2026-11-02 08:25), failed_ideas.md,
requirements.txt, CONTEXT.md, CLAUDE.md, DECISIONS.md, research/RESULTS.md. No existing file was edited.
Box: Python 3.13.18, numpy 2.5.3, pandas 3.0.5, 1 BLAS thread, all runs serial (no process pools).
My scripts and raw outputs (session scratchpad, not in the repo):
`/tmp/claude-0/-home-user-candidate-pack/6978d290-e1c1-5c9b-b10e-bcf0f92cfe31/scratchpad/` with
`v_t1.py -> v_t1.json` (T1 report numbers, prefix look-ahead, synthetic sessions), `v_t2.py -> v_t2.json / v_t2.log`
(T2 report numbers, 18-cell grid, horizons, monthly, survivorship), `v_t2_ca.py -> v_t2_ca.json` (synthetic -50% day),
`h1.txt`, `h2.txt` (official CLI runs), `live/*.py, live/*.out` (live-coding edits run through the CLI harness).

## Summary of issues (ranked by severity)

| # | Severity | Issue |
|---|---|---|
| I1 | HIGH (honesty) | report.pdf never states the only clean out-of-sample numbers: T1 pre-up-day design scored **0.94** on the locked 2021 holdout (dev 2.08; research_log.md line 86); T2 original design **1.02** on its holdout (failed_ideas.md T2 #9 has it, the report does not). The report shows 2.16 / 2.21 "holdout (used)" instead. |
| I2 | MEDIUM (rule) | Hidden tuned constant in T2: number of statistical factors was tried at 1 (market only, L1c) and 3 (L5a/L6). README: "anything you tried more than one value of" counts. Report section 4 calls it "compared rather than tuned". Same argument, weaker, for vol sizing on/off and the T1 up-day definition (4 siblings tried). |
| I3 | MEDIUM (report) | Report section 2 says vol sizing is "worth only about +0.03 Sharpe here"; section 3 and RESULTS.md Loop 11 say removing it RAISES Sharpe 2.117 -> 2.152. The +0.03 is a stale loop-5 figure from L1c. Internal contradiction. |
| I4 | MEDIUM (report) | Report section 4: "Six tunable parameters per task". Task 1 has 4. "Untuned constants: Rs 10 crore and 35%" omits VOL_DAYS 126, TAIL 260, MIN_REGIME_DAYS 21, the 20% clip, 3 factors, min 10 names, count >= 40, 1e-6. (None of these except the factor count was ever varied: every variant file in research/variants has the same values.) |
| I5 | MEDIUM (explainability) | TAIL = 260 silently caps every lookback: `regime_days` or a horizon >= 260 would quietly use 259 rows. A live request "try regime_days 300" gives a wrong answer without error. |
| I6 | MEDIUM (corporate actions) | Synthetic -50% day on a held name: no crash, but the stop fills at the halved open, the day costs -4.2% of equity and later gains are lost (CAGR 52.0% -> 43.6% over Mar 2022-Dec 2023). README says "say what you did": the report says only that the 35% filter blocks buys and lists "stops gapped through" as a risk. |
| I7 | LOW (consistency) | failed_ideas.md T2 #11 lists "Raw + residual momentum blend" as a FAILED idea; the submitted T2 is that blend (on daily infrastructure). #13 explains, #11 does not cross-reference. An interviewer reading top-down sees a contradiction. |
| I8 | LOW (consistency) | CONTEXT.md is stale: "Loops 0 to 9 complete", "T1 has 9 failed ideas, T2 has 18" (now 10 / 23), honest expectation "T1 about 1 to 1.5; T2 1.0 to 1.4" vs report "0.6 to 1.3; 0.3 to 1.1". |
| I9 | LOW (report) | Two different "equal-weight liquid + regime" baselines: report section 2 says Sharpe 2.14 (final_eval, signal lag t-2), section 3 regresses on the audit's 2.30 version (lag t-1, research/audit/a1_t2_task2.json) without saying they differ. |
| I10 | LOW (report) | "0.2% a side looks credible only to about Rs 10 crore of capital" comes from no run or cited file. Label as judgement or drop. |
| I11 | LOW (report) | Values-tried column incomplete: t_out also tried 09:30 and 10:00 (RESULTS.md audit of R1) and the R1 09:15-open exit; DECISIONS D-008 lists hold_rank {15,20,30,45}, report {10,15,20,30,45}. |
| I12 | LOW (tooling) | Rulebook check T8 (odd sessions) passes with "values [0.0]": its synthetic sessions never put the strategy long, so it did not exercise the logic. My test below does. Rulebook/pipeline/final_eval use ProcessPoolExecutor(9-10); not re-run here per the no-pool instruction (saved outputs: 21/21 + 21/21 PASS). |

PASS checks: 30 (17 rule-compliance rows in section 1, 13 deliverable rows in section 2).

---

## 1. Rule compliance

| Check | Result | Evidence |
|---|---|---|
| T1 interface `positions(bars, params) -> pd.Series`, values in {-1,0,1}, no NaN | PASS | v_t1.json `values` = [0.0, 1.0]; harness validator accepted |
| T2 interface `orders(date, hist, portfolio, params, state) -> list` | PASS | 299 trades, harness ran clean (h2.txt) |
| <= 6 PARAMS, all in PARAMS | PASS (T1 4, T2 6) | h1.txt / h2.txt param echo |
| Every PARAMS entry genuinely varied | PASS | T1 n_fast {5..100}, n_slow {none,50,100,200}, t_in {1400,1430,1445,1500}, t_out {915,930,945,1000,1015}; T2 all six in grids (final_metrics.json, LOOPS.md) |
| No module-level constant tuned | **ISSUE I2** | LIQ_MIN, MAX_DAY_MOVE, VOL_DAYS, TAIL, MIN_REGIME_DAYS: one value in all 34 variant files (grep). But factor count 1 vs 3 was tried (LOOPS.md lines 168-193). |
| No hard-coded dates | PASS | grep of task1.py/task2.py: date strings only in docstrings |
| No file reads / external data | PASS | no open/read_/os imports; only numpy, pandas |
| Determinism | PASS | T1 two runs identical (v_t1.json `determinism`); T2 reproduces 2.117 exactly on a different numpy/pandas than requirements.txt pins |
| T1 look-ahead | PASS | harness check OK; my whole-prefix test on 119 cuts (random, first/last bar of day, 14:30 bars): 0 mismatches |
| T1 warm-up | PASS | NaN SMAs compare False, so flat until 100 completed days (first long 2017-09-01 per rulebook T6), far beyond the forced 200 bars |
| T2 warm-up | PASS | first call 2022-03-01 with 213 rows; 189-day horizon and 100-day regime fully defined; that day is risk-off, first entry 2022-04-04 (rulebook_t2.md U9). Short history: horizons that do not fit are dropped, regime needs 21 rows, nothing bought before 64 rows |
| T2 long-only, no adding, <= 15 open, <= 15% per buy, no leverage | PASS | weight = min(1/n_pos, 0.15) x scale <= 0.15; sells only for held names; v_t2.json max gross 1.0; rulebook_t2.md U2-U5 |
| T1 1x | PASS | values {0,1} |
| Runtime | PASS | T1 0.65 s wall, T2 18.3 s wall (h1.txt, h2.txt) |
| Real Muhurat 2021-11-04 | PASS | file has 3 flat bars stamped 14:45/15:00/15:15 (open = close = 17829.2); close not > day open, so flat. No trade |
| Synthetic short sessions | PASS (behaviour documented below) | history unchanged when appended |
| Corporate action -50% | PASS on "no blow-up"; **ISSUE I6** on cost/disclosure | below |
| requirements.txt | PASS | numpy==2.1.3, pandas==2.2.3; strategies import nothing else |

### Synthetic short sessions (appended after 2022-01-31, price 4% above the last close so the trend gate is on)
Exact `want` / `held` strings per bar (v_t1.json `synthetic`); a "held" bar is want of the previous bar.

| Session | want | held | What task1.positions does | Cost |
|---|---|---|---|---|
| Evening 3 bars 18:15-18:45, up, after a held night | 111 | 111 | On the 18:15 bar the exit (>= 09:15) and the entry (>= 14:30) both fire; the entry wins, so if the bar closed above its open the position is NEVER exited: held two nights, exit next day 09:30 | no extra trade cost; one extra night of carry (1.9 bp) and a second gap of risk. Trade booked +37.1 bp in the synthetic path |
| Evening 3 bars, down | 000 | 100 | exit filled 18:30 open, no re-entry | normal 2.5 bp exit side |
| Afternoon 4 bars 13:45-14:30, up | 0001 | 1000 | exits at 14:00 open; enters on the close of 14:30, the LAST bar, so the fill is next day's 09:15 open and the exit is 09:30 | a round trip over the 09:15 bar: 5 bp cost + the 09:15 bar's drift (dev mean -7.2 bp, research_log line 21), gap not earned. Synthetic trade +1.0 bp only because my bar drift was +4 bp |
| Saturday 3 bars 09:15-09:45 | 000 | 100 | exit only, no bar >= 14:30 | exit side only |
| 1 bar at 15:15 | 1 | 0 | same as the 4-bar case: next-day 09:15 -> 09:30 round trip | ~5 bp + 09:15 drift |

One-sentence answer: "Every rule is 'first bar at or after a clock time', so short days degrade gracefully; the only
cost is an afternoon session ending on the 14:30 bar, which turns into a 15-minute round trip next morning, about
-12 bp once."

### Synthetic -50% corporate action (v_t2_ca.json; data truncated at 2023-12-29 for speed)
TITAGARH (held since 2023-04-13 in the base run) has all OHLC halved from 2023-07-03 on (volume doubled):

| | Sharpe | Max DD | CAGR | Final equity | Event-day portfolio return |
|---|---|---|---|---|---|
| Base | 2.490 | -16.31% | 52.03% | 2.149 | +0.77% |
| -50% shock | 2.161 | -16.31% | 43.59% | 1.936 | **-4.17%** |

What happens: the stop order placed the previous evening triggers (low < trigger) and fills at min(open, trigger) =
the halved open, booking -13.3% on a trade that was +~73%; the 35% filter then keeps the name ineligible for 189
days, so the base run's Sep 2023 re-entry never happens. No exception, finite equity. In real life a demerger
leaves the holder with the spun-off shares, so this is a harness-booked phantom loss the code cannot avoid without
external data. Candidate's line: "We cannot detect a demerger before it happens; the stop caps it at one position's
weight times the gap, about 3 to 5% of equity, and the 35% filter stops us buying the distorted series back."

---

## 2. Submission contents and report-number reproduction

| Deliverable (email) | Result |
|---|---|
| Two strategy files from templates | PASS |
| report.pdf <= 3 pages | PASS (3 pages, pypdf) |
| Idea + economics, both tasks | PASS |
| >= 3x3 sensitivity table | PASS (two 3x3 per task) |
| Year-wise results | PASS |
| Turnover and cost drag | PASS |
| Best year removed | PASS (T1 1.56, T2 1.21) |
| Top-10 trade share (T2) | PASS (69%) |
| What would break it | PASS |
| 1-bar, 2-bar delay, 2x cost (T1) | PASS |
| Survivorship note + how to estimate | PASS |
| failed_ideas.md >= 3 with numbers and one-line why | PASS (10 + 23) |
| Parameters with ranges tested | PASS, with I4/I11 caveats |

### Numbers re-run (all matched to the printed precision)
T1 (v_t1.json, h1.txt): Sharpe 2.356, CAGR 16.06%, DD -4.14%, 314 trades, turnover 130.0, time in market 4.24%;
1-bar 2.175 / 15.31% / -3.76%; 2-bar 1.720 / 12.92% / -4.24%; 2x cost 1.497 / 12.20% / -4.50%; zero cost 3.176 /
20.05% / -3.77%; dev 2.490 / 15.43% / -1.56%; 2021+ 2.162 / 18.22% / -4.14%; ex-2020 1.562; 2017-2019 1.249; yearly
Sharpe 0.15 / 2.09 / 1.26 / 4.68 / 2.19 / 1.86 and returns 4.7 / 11.2 / 10.4 / 33.2 / 18.3 / 1.3%; always long 0.531 /
14.86% / -38.26%; carry 1.21%/yr on 65 nights/yr; all 314 entries fill 14:45, all exits 09:30; both 3x3 grids
identical cell by cell; t_in 14:45 with 2-bar delay **-2.52** (supports "collapses").
T2 (v_t2.json, h2.txt): 2.117 / 48.09% / -16.31%, 299 trades, 110 stop exits, win 49.2%, hold 21.3 days, turnover
16.85x; 2x cost 1.953 / 43.58% / -16.92%; zero cost 2.281 / 52.75% / -15.73%; Mar 2022-Sep 2023 2.074 / 40.67%;
Oct 2023+ 2.210 / 64.55%; ex-2023 1.206; yearly Sharpe 1.16 / 3.72 / 1.29; top 10 = 69.1%, top 5 TITAGARH +143%,
ANANDRATHI +132%, CUPID +130%, RECLTD +124%, JWL +96%; monthly 1.884 / 39.02% / -16.44%; liquid-at-start 317 names
1.823 / 36.69% / -14.20%; all 18 grid cells match (1.57 to 2.22, 13 >= 1.9, worst DD -23.97%); horizons 63d 1.96,
126d 2.21, 189d 1.81. Only STAR was ever traded among artifact names (2024-03-06 to 03-14, -10.7%), not on an event day.

### Numbers taken from cited files, not re-run (pools or long nulls)
Fair-null table (research/out/fairnull*.json), DSR and alpha t (research/audit/a1_t*.json), bootstrap CIs
(final_boot.json: [1.41, 3.26], [0.88, 3.51]), random-night null 1.26 / 1.74 / 2.35 (t1_nightnull.json), wf_oos 2.08
and neighbourhood 2.26 (scorecard_t1_submitted.json), Kelly 59.8x / 10.7x (pipeline.json), EW-regime 2.14 / 34.3% /
-10.0% (final_metrics.json), siblings 2.27 / 2.21 / 2.80 / 1.51 (LOOPS.md 357), gap stats +38.7% t 6.1, -25.3% t -3.0,
-7.2 bp (research_log.md 20-21), EW dev half 1.69 (research_log.md 64), 0.82-0.95 correlations and 85% churn
(LOOPS.md 243-259).
**Cannot reproduce / no source:** "credible only to about Rs 10 crore of capital" (I10). "+0.03 Sharpe" for vol
sizing is sourced (LOOPS.md 230, L1c) but contradicts the final model (I3).

---

## 3. Explainability

### task1.py, line by line (one sentence each)
- `_sma_of_completed_days`: daily close = last bar of each day, rolling n-day mean, `shift(1)` so today's still-forming
  close never enters, then broadcast to every bar of the next day.
- `hhmm`: integer clock time so params like 1430 compare directly.
- `new_day`: True on the first bar of each date; resets the once-per-day flags.
- `day_open = groupby(day).transform('first')`: today's first-bar open, already in the past at 14:30; transform is
  per-day, so later days cannot leak into earlier ones.
- `uptrend`: three conditions; NaN SMAs in warm-up compare False, so the strategy is flat until 100 days exist.
- Loop: `exit_done` first, then `entry_done`; "first bar at or after" means missing or short sessions still get one
  decision each. Exit before entry in code order means a session whose first bar is >= 14:30 decides both on one bar
  and the entry wins (see synthetic table).
- `want[i] = pos`: decided on bar i's close; the harness fills at bar i+1's open.
- Why 09:15 exit decided -> 09:30 fill: avoids the opening-auction print (R1 showed the 09:15 fill scores 2.70; kept
  out for realism, D-014).

### task2.py, opaque items and the sentence to give
- **LIQ_MIN 1e8**: the README's own liquidity definition (Rs 10 crore 60-day median traded value), never varied.
- **MAX_DAY_MOVE 0.35**: above the 20% circuit band, so in practice it only catches unadjusted corporate actions or bad
  prints (NMDC +85.7%); never varied.
- **VOL_DAYS 126**: six months, as in Barroso and Santa-Clara; never varied.
- **TAIL 260**: about one year of rows, enough for the 189-day horizon and the 100-day regime, keeps each call fast.
  Caveat (I5): any horizon or regime_days >= 260 silently truncates.
- **MIN_REGIME_DAYS 21**: with short history the regime uses what exists but needs at least a month; irrelevant in the
  official run (213 rows at the first call), matters only if hidden data comes without warm-up.
- **clip(-0.2, 0.2)**: caps any single day at the circuit-band size so one artifact cannot swing the regime index, the
  PCA or the basket volatility.
- **`traded.count() >= 40`**: same min_periods as the template's liquidity filter.
- **`rets.iloc[:, 0] > 0`**: absolute momentum: never buy (or keep) a name down over 63 days. Note: this also makes a
  holder ineligible, so the hold rule is "rank <= 30 AND eligible", not rank alone.
- **`r.shape[1] < 10`**: 3 factors need a reasonable cross-section; with fewer names the function returns no ranking
  and the book is kept (stops and regime still act).
- **PCA residual algebra**: X = demeaned returns; top-3 right singular vectors W are the loadings; F = R W are factor
  returns; B = OLS betas of each stock on the demeaned factors; `resid = R - F B` keeps each stock's intercept. Why
  that matters: plain OLS residuals `X - Fd B` sum to exactly zero over the estimation window (I checked numerically,
  max 8e-16), so the 189-day score would be identically zero; keeping the intercept makes the 189-day residual sum
  equal 189 x the stock's alpha. Volatility (`sd`) is identical either way. Score = sum / (sd sqrt(h)), a t-stat.
- **1e-6 tie-break**: blend values are averages of percentile ranks, multiples of about 1/(6N) (>= 4.7e-4 for N=352),
  and the tie term is at most 1e-6, so it only orders exact ties, by 189-day raw return instead of alphabetical
  column order. Measured: 6 to 35 exact ties per day on 3 sampled days (smallest post-break gap 8.5e-9).
- **Basket vol median of seen values**: "typical" basket volatility is the expanding median of what this run has
  seen, so it uses no future data; caveat: it depends on where the run starts (state starts empty, first scale = 1),
  and the ablation shows it costs about 0.035 Sharpe here (I3).
- **`intact` check**: refuse a buy that our own trailing stop would already treat as broken (D-010 fix; ablation:
  removing it gives 2.207 Sharpe but DD -17.4%).
- **Stop peak from `hist['close'][s].loc[entry_date:]`**: full history, not TAIL, so long holds keep the right peak.

### Ten most likely live-coding requests

| # | Request | Minimal edit | Rule / look-ahead risk | Result |
|---|---|---|---|---|
| 1 | T1 long-short | add `downtrend = (close < sma_fast) & (close < sma_slow) & (close < day_open)`; entry `pos = 1.0 if uptrend[i] else (-1.0 if downtrend[i] else 0.0)` | none; look-ahead OK | **RAN: Sharpe 1.767, DD -4.48%, CAGR 22.57%, 422 trades** (2020 +66.0%) |
| 2 | T1 add a stop | track `ref = close[i]` at entry; `elif pos == 1.0 and close[i] < ref*(1-x): pos = 0.0` after the entry branch | none; look-ahead OK. Only 3 bars exist between entry and the close; the overnight gap cannot be stopped | **RAN: x = 1%: 2.356 / -4.14% (never fires); x = 0.3%: 2.363 / -3.63%, CAGR 15.70%** |
| 3 | T1 change exit time | `PARAMS['t_out'] = 945` | keep t_out < t_in, else the position exits the same afternoon | grid 1.75 / -4.82% (v_t1.json) |
| 4 | T1 change entry time | `t_in = 1445` | none | 2.68 base but **-2.52 with 2-bar delay** (v_t1.json) |
| 5 | T1 drop the up-day / one SMA | delete `& (close > day_open)` or one SMA line | none | 1.733 / 2.187 / 2.200 (RESULTS.md Loop 11) |
| 6 | T2 monthly | `PARAMS['rebalance'] = 'monthly'` | none | 1.884 / -16.44% (v_t2.json) |
| 7 | T2 change n_pos | `PARAMS['n_pos'] = 10` | n_pos > 15: harness caps at 15 positions while weight is 1/n_pos, so under-invested; n_pos < 7: weight capped at 15%; hold_rank should stay >= n_pos | 10: 2.062 / -20.43% (v_t2.json) |
| 8 | T2 Nifty regime instead of EW | replace the `_risk_on` line with `nifty = hist['nifty']['close']; if len(nifty) < params['regime_days'] or nifty.iloc[-1] <= nifty.iloc[-params['regime_days']:].mean():` | none; `hist['nifty']` is sliced by the harness | **RAN: Sharpe 1.958, DD -16.88%, CAGR 43.46%, 397 trades** |
| 9 | T2 stop-buy entries | buy dict `'type': 'stop', 'trigger': float(hist['high'][s].iloc[-1])` | none; trigger uses today's high only | **RAN: Sharpe 2.049, DD -14.43%, CAGR 44.87%, 277 trades** |
| 10 | T2 sector cap | no sector data in the pack and external data is banned; honest proxy: cap names per correlation cluster, e.g. `cl = np.argmax(np.abs(W), axis=1)` per eligible name and skip a buy when its cluster already has k holdings | must not read a sector file inside orders() | not run; say it cannot be done faithfully without external data |

Also likely: "why does TAIL limit me?" (I5), "remove vol sizing" (2.152, RESULTS.md), "hold_rank 45" (2.221 but
delay 1.92 / 1.87, RESULTS.md).

---

## 4. Consistency across documents
Agree: official 2.356 / -4.14% and 2.117 / -16.31% in CLAUDE.md, CONTEXT.md, DECISIONS.md D-013/D-012, RESULTS.md,
report.pdf, and my runs. R1 2.702 not adopted (D-014, RESULTS.md, report). Rulebook 42/42 (CONTEXT) = 21 + 21 saved.
Contradictions: I3 (vol sizing +0.03 vs -0.035), I4 ("six parameters per task"), I7 (blend listed as failed), I8
(CONTEXT stale counts and expectations), I9 (2.14 vs 2.30 baselines), I11 (values-tried lists differ between D-008 and
report). CLAUDE.md status line omits Loop 11 / D-015 (minor).

## 5. What an interviewer could call dishonest or overfit (ranked)
1. **Clean holdout numbers missing from the report (I1).** T1 design scored 0.94 on 2021 before the up-day filter was
   added after unlock; the report's 2.16 "holdout (used)" is labelled but the clean number is not shown. Fix: one line.
2. **T2 in-sample margin bought with post-holdout loops.** 2.117 vs the 1.9 bar after > 80 configurations, rules v2/v3
   written after results, alpha t 0.79 vs EW + regime, 86% of log return from Apr 2023. All disclosed; the candidate
   must own it rather than defend the 2.12.
3. **"Compared, not tuned" (I2).** The README definition makes factor count a tried value; say "7th, structural
   choice, 1 vs 3 factors, sensitivity in section 3 table" instead.
4. **Keeping a component the own ablation says hurts (vol sizing) while the report says it helps (I3).**
5. **T1 is one regime deep**: 2020 = 52% of P&L, 2017-2019 Sharpe 1.25 (reproduced 1.249); disclosed.
6. **Corporate-action handling thin (I6)**; capacity claim unsourced (I10).
