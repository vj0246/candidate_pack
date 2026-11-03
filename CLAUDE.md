# candidate_pack

Cloud or new session: read `CONTEXT.md` first (full handover).

H TO H Partners LLP quant research intern take-home. Task 1: Nifty 50 futures strategy on 15-min bars. Task 2: long-only NSE stock portfolio on daily bars. Scored by an identical copy of `harness_public.py` on unseen data.

## Stack
- Python 3.10.11 (local), numpy 2.1.3, pandas 2.2.3. Also installed: scipy 1.15.3, sklearn 1.5.2, lightgbm 4.5.0, matplotlib 3.9.0, reportlab.
- Any library allowed (email rule 4); signal logic must be own code. Non-numpy/pandas deps in strategy -> pin in `requirements.txt`, fix seeds, CPU, offline.

## Run
```
python harness_public.py task1 task1.py
python harness_public.py task2 task2.py
python -m research.final_eval          # HOLDOUT_UNLOCK inside; writes research/out/final_metrics.json
python -m research.make_report --name "<name>"   # report.pdf (3 pages) from final_metrics.json
python research/make_zip.py "<name>"   # <name>.zip: task1.py task2.py report.pdf failed_ideas.md requirements.txt
```
Status (2026-11-03): SUBMITTED from dev; walkthrough prep in QUESTIONS.md. Loops 10-12 changed nothing (D-014 to D-017). Task 1 = trend-gated overnight hold on up days only (D-013, official Sharpe 2.356); Task 2 = raw + residual blend, daily (D-012, official 2.117). Before reporting run `python -m research.rulebook t1|t2 <file>` (all must PASS) and `python -m research.pipeline`. Adopt changes only under rule v3 (LOOPS.md).

## Directory map
- `harness_public.py`: backtest accounting for both tasks. DO NOT MODIFY.
- `task1_template.py`: `PARAMS` + `positions(bars, params) -> pd.Series` in {-1, 0, +1}. Example: MA crossover.
- `task2_template.py`: `PARAMS` + `orders(date, hist, portfolio, params, state) -> list`. Example: top-10 by 6-month return, monthly.
- `data/nifty50_15min_train_2017-04-03_2022-01-31.csv`: Task 1 spot bars (datetime = bar start, IST; `n_1min` column).
- `data/nifty_monthly_expiries_2017-01_2022-01.csv`: Task 1 roll dates.
- `data/stocks_daily_train_2021-04-26_2024-06-30.csv`: Task 2 OHLCV, 555 symbols (~21 MB).
- `data/nifty50_daily_2021-04-26_2024-06-30.csv`: Task 2 index OHLC (regime filter).
- `data/symbols.txt`: Task 2 universe.
- `research/`: experiments (not shipped). `research/common.py`: loaders, holdout lock, delay/cost stress helpers.
- `INIT.md` brief, `DECISIONS.md` decision records, `research_log.md` journal, `failed_ideas.md` (deliverable).

## Env vars
None.

## Deliverable
`<name>.zip`: `task1.py`, `task2.py`, `report.pdf`, `failed_ideas.md`, plus imported helper .py files. No data, no harness.

## Hard rules
- ABSOLUTE: zero cheating. Strict compliance with email + README. No look-ahead of any kind, ever, even if it costs performance.
- Locked holdout (DECISIONS.md D-002): T1 2021-01-01+, T2 2023-10-01+. Never look before final eval; `HOLDOUT_UNLOCK=1` gates it.
- Task 2: 2021 is indicator warm-up only, never an evaluation period.
- Every reported number must come from an actual harness run. Log research in `research_log.md`, failures in `failed_ideas.md`, choices in `DECISIONS.md`.
- Max 6 tunable params per task, all in `PARAMS`. Anything tried with >1 value counts.
- Deterministic; fix seeds. No hard-coded dates/ranges. No external data; no file reads inside `positions()`/`orders()`.
- Must run unchanged in a few minutes on a laptop.

## Gotchas
- Task 1: position at bar i decided on close of bar i, filled at open of bar i+1. Harness checks look-ahead by re-running on truncated data and comparing last value: any full-series op (centered windows, `bfill`, global normalisation, `shift(-k)`) fails.
- Task 1: first 200 bars forced flat. Days with <25 bars exist (Muhurat sessions, short bars); do not assume 25 bars/day.
- Task 1 costs: 0.025%/side on changes, roll 0.05% when held through expiry, carry `pos * 4.7%/252` per night (shorts receive), cash 6%/yr always. Sharpe is in excess of 6%.
- Task 2: eval window 2022-03-02 to 2024-06-30; ~10 months warm-up, so 252-day lookbacks are incomplete at start.
- Task 2: max 15% weight per new position, max 15 open, no adding to open positions, no leverage, 0.2%/side, idle cash earns 0.
- Task 2 execution order: market sells at open, buys in listed order, then stop sells. Stop sell skips same-day buys; stop-sell cash available next day. Orders on symbols with no price lapse.
- Task 2: prices split/bonus adjusted, not dividend adjusted. Survivorship-biased universe (liquid as of Oct 2026). Corporate-action jumps >45%: SPLPETRO 2022-06-07 in train; ABFRL, STAR, INDIAGLYCO, ALLCARGO in test. Code must not blow up on them.
