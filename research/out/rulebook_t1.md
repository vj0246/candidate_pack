# Rule book results: task1.py (t1)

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
| T11 | runtime well under 10 minutes (email rule 3) | PASS | positions() 0.05 s on 29803 bars |
| T12 | accounting reconciles: each harness round trip equals open(entry) -> open(exit) less 2 x 0.025% | PASS | 314 trades, max abs diff 6.7e-16 |
| T13 | required stress result computed: 1-bar delay (email) | PASS | Sharpe 2.18, CAGR 15.3%, DD -3.8% |
| T13 | required stress result computed: 2-bar delay (email) | PASS | Sharpe 1.72, CAGR 12.9%, DD -4.2% |
| T13 | required stress result computed: 2x cost (email) | PASS | Sharpe 1.50, CAGR 12.2%, DD -4.5% |
