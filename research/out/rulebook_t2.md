# Rule book results: task2.py (t2)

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
