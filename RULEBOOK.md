# Rule book

Every rule from the assignment email, README.md and harness_public.py, with how it is checked. Automated checks
run with `python -m research.rulebook t1 task1.py` and `python -m research.rulebook t2 task2.py`; the full evidence
tables are in `research/out/rulebook_t1.md` and `research/out/rulebook_t2.md`. A strategy is reported only when
every box is ticked. Full profiles and stress tables: `python -m research.pipeline` -> `research/out/pipeline_report.md`.

## What we are scored on (email)
- Task 1: after-cost Sharpe (excess of 6% cash) > 1.0 AND max drawdown better than -15%, Apr 2017 to Jan 2022.
- Task 2: after-cost Sharpe (against 0) > 1.9 AND max drawdown better than -25%, 2 Mar 2022 to 30 Jun 2024.
- Hidden data counts more (Task 1 Feb 2022 to Oct 2026; Task 2 Jul 2024 to Oct 2026, "tougher", judged risk-adjusted),
  plus robustness, honest reporting, code quality and the live walkthrough.
- Every harness number is already after costs (Task 1: 0.025%/side, roll, carry; Task 2: 0.2%/side). We report only
  after-cost figures; gross numbers appear only labelled as such in the cost analysis (research/out/costs.json).

## Rules and their checks

| Rule (source) | Task 1 check | Task 2 check |
|---|---|---|
| At most 6 tunable parameters, all in PARAMS (README, harness) | S1 | S1 |
| Any library allowed, pinned in requirements.txt if used (email rule 4); we use numpy and pandas only | S2 | S2 |
| No external data, no file reads inside the strategy (README) | S3 | S3 |
| No hard-coded dates or date ranges (README, email rule 3) | S4 | S4 |
| Deterministic; seeds fixed if random (README, email) | S5, T10 | S5, U8 |
| Template interface | S6, T1 | S6, U1 |
| No look-ahead: decide on data up to t only (email rule 1) | T3 harness check, T4 whole-prefix truncations, T5 future-noise | U7 future-noise on prices and volumes, orders compared |
| Max 1x capital, no leverage (email) | T2 | U4 (gross at most 100 percent, cash never negative) |
| Long-only or long-short allowed for Nifty futures (email) | T7 declares direction | n/a |
| Long-only, no shorting (Task 2 email, README) | n/a | U3 |
| Max 15 positions, max 15 percent per new position, no adding (README) | n/a | U1, U2, U5 |
| Warm-up: first 200 bars flat (Task 1); 2021 for indicators only (Task 2) | T6 | U9, U10 |
| Short sessions / odd days must not break the code (README) | T8 | n/a |
| Hidden data run with code unchanged (train + hidden files concatenated) | T9 | U11 (short warm-up) |
| Corporate-action jumps must not blow up (README) | n/a | U12 |
| Runs end to end in under 10 minutes on a laptop (email rule 3) | T11 | U14 |
| Report 1-bar and 2-bar fill delay and 2x costs (email) | T13 | U15 (+ 1/2-day delays in the pipeline) |
| Accounting understood (results reconcile with an independent calculation) | T12 | U13 (column order) |

## Process rules (checked by hand, recorded in DECISIONS.md / LOOPS.md)
- [x] Harness never modified (the scorer is an identical copy; we only import it).
- [x] Every number in report.pdf and failed_ideas.md comes from an actual run (scripts in research/).
- [x] Locked holdout used once; every change after it is disclosed as holdout-informed (D-010, D-011, D-012).
- [x] Changes adopted only under rules written down before testing (LOOPS.md rule v1, rule v2).
- [x] No knowledge of market paths inside the hidden windows used for any design or parameter choice.
- [x] failed_ideas.md has at least 3 ideas with numbers (Task 1: 8, Task 2: 14).
- [x] report.pdf is at most 3 pages and covers every item the email asks for, plus the survivorship note.

## Latest automated results (2026-10-29)

### Task 1
21 of 21 checks pass.

| ID | Rule | Result | Evidence |
|---|---|---|---|
| S1 | PARAMS is a dict with at most 6 entries (README, harness check_params) | PASS | 4 entries: ['n_fast', 'n_slow', 't_in', 't_out'] |
| S2 | only numpy and pandas imported; requirements.txt pins them (email rule 4) | PASS | imports: ['numpy', 'pandas'] |
| S3 | no file reads, network, eval or subprocess anywhere in the file (README) | PASS | banned names found: none |
| S4 | no hard-coded dates or years in the logic (README, email rule 3) | PASS | year-like constants in code: none |
| S5 | deterministic: no randomness used (README) | PASS | random used: False |
| S6 | entry point positions exists with the template signature | PASS | positions |
| T1 | one value per bar, only -1/0/+1, no NaN (README interface) | PASS | 29803 values, set [0.0, 1.0] |
| T2 | max 1x capital, no leverage (email) | PASS | max /position/ = 1 |
| T3 | harness look-ahead check (4 truncations) | PASS | harness lookahead_check: OK |
| T4 | no look-ahead: whole position prefix identical on 249 truncations incl. first/last bar of days | PASS | mismatches: 0 |
| T5 | no look-ahead: replacing all future bars with noise leaves past positions unchanged (6 cutoffs) | PASS | mismatches: none |
| T6 | warm-up: flat for the first 200 bars (harness) and until all indicators exist (no position on partial indicators) | PASS | first non-zero want at bar 2596 (2017-09-01); longest SMA valid from bar 2500; harness forces bars 0-199 flat |
| T7 | direction declared: long-only or long-short both allowed for Task 1 (email) | PASS | long bars 1256, short bars 0 -> long-only |
| T8 | odd sessions (Saturday split, evening Muhurat, 1-bar day, missing 14:30 bar) run cleanly and leave history unchanged | PASS | 83 synthetic bars appended; values [0.0] |
| T9 | train + hidden files concatenated by the harness loader: train positions unchanged | PASS | load_bars(train, synthetic) -> 29886 bars |
| T10 | deterministic: two runs identical | PASS | identical |
| T11 | runtime well under 10 minutes (email rule 3) | PASS | positions() 0.02 s on 29803 bars |
| T12 | accounting reconciles: each harness round trip equals open(entry) -> open(exit) less 2 x 0.025% | PASS | 314 trades, max abs diff 6.7e-16 |
| T13 | required stress result computed: 1-bar delay (email) | PASS | Sharpe 2.18, CAGR 15.3%, DD -3.8% |
| T13 | required stress result computed: 2-bar delay (email) | PASS | Sharpe 1.72, CAGR 12.9%, DD -4.2% |
| T13 | required stress result computed: 2x cost (email) | PASS | Sharpe 1.50, CAGR 12.2%, DD -4.5% |

### Task 2
21 of 21 checks pass.

| ID | Rule | Result | Evidence |
|---|---|---|---|
| S1 | PARAMS is a dict with at most 6 entries (README, harness check_params) | PASS | 6 entries: ['n_pos', 'horizons', 'hold_rank', 'regime_days', 'trail_stop', 'rebalance'] |
| S2 | only numpy and pandas imported; requirements.txt pins them (email rule 4) | PASS | imports: ['numpy', 'pandas'] |
| S3 | no file reads, network, eval or subprocess anywhere in the file (README) | PASS | banned names found: none |
| S4 | no hard-coded dates or years in the logic (README, email rule 3) | PASS | year-like constants in code: none |
| S5 | deterministic: no randomness used (README) | PASS | random used: False |
| S6 | entry point orders exists with the template signature | PASS | orders |
| U1 | every order is well formed: buy/sell, market/stop, known symbol, weight in (0, 15%], finite trigger (README) | PASS | 6980 orders over 577 calls |
| U2 | never tries to add to an open position (README) | PASS | buy orders on held names: 0 |
| U3 | long-only: never sells a name it does not hold, no negative weights (email) | PASS | sells of unheld names: 0 |
| U4 | no leverage: gross exposure <= 100% and cash never negative on any day (email) | PASS | max gross 1.0000, min cash 0.000000 |
| U5 | at most 15 open positions at any time (README) | PASS | max open 15 |
| U6 | no duplicate orders on the same day | PASS | duplicates 0 |
| U7 | no look-ahead: replacing all prices and volumes after a cutoff with noise leaves equity and every order up to the cutoff identical (3 cutoffs) | PASS | mismatches: none |
| U8 | deterministic: two runs identical | PASS | identical equity |
| U9 | trading and scoring start only at the evaluation window; 2021 used as indicator warm-up only (email) | PASS | first equity date 2022-03-02, first entry 2022-04-04, history rows before start 213 |
| U10 | warm-up: full indicator definition available at the first decision (longest horizon 189, regime 100 days) | PASS | rows of history at the first call: 213 |
| U11 | short warm-up (hidden run with little history): runs without error, equity finite | PASS | starts with 1 and 31 rows of history: final equity 2.359 / 2.267 |
| U12 | a -50% corporate-action gap in a held name is survived (no crash, finite equity) | PASS | final equity 2.349 vs 2.491 without the gap |
| U13 | result does not depend on the column (ticker) order | PASS | max equity diff 0.0e+00 |
| U14 | runtime well under 10 minutes, also for a hidden file about 2x longer (email rule 3) | PASS | backtest 208 s (run in parallel with 8 others) |
| U15 | stress result computed: 2x costs | PASS | Sharpe 1.95, CAGR 43.6%, DD -16.9% |
