# INIT: project brief

H TO H Partners LLP, Quant Research Intern take-home. 5 days from receipt, then a 45-minute live walkthrough
where we must modify our own code on the spot.

## Targets (must beat on the training window AND hold up on hidden data, unchanged code)

| | Reference (theirs) | Bar to beat | Training window | Hidden window |
|---|---|---|---|---|
| Task 1: Nifty futures, 15-min bars | CAGR 23.3%, MaxDD -12.8%, Sharpe 1.22, ~88 trades/yr, ~55% in market | Sharpe > 1.0 AND MaxDD better than -15% | Apr 2017 to Jan 2022 | Feb 2022 to Oct 2026 |
| Task 2: NSE long-only stocks, daily | CAGR 51.6%, MaxDD -23.9%, Sharpe 1.93, ~100 trades/yr | Sharpe > 1.9 AND MaxDD better than -25% | eval 2 Mar 2022 to 30 Jun 2024 | Jul 2024 to Oct 2026 (tougher, judged risk-adjusted) |

Hidden-data performance counts more than in-sample. A modest strategy that holds up beats a high in-sample Sharpe.

## Absolute rules (from the email and README; never bent)
1. No look-ahead. Decisions at t use data up to t only. Task 1: positions at bar i from bars 0..i, filled at open i+1.
2. At most 6 entries in PARAMS (the harness enforces it). Anything tried with more than one value counts as tunable.
3. No hard-coded dates or date ranges. Calendar only through the data. Deterministic; seeds fixed.
4. No external data. No file reads inside `positions()` / `orders()`.
5. Signal logic is our own code. Any library allowed; if beyond numpy/pandas: `requirements.txt` with exact versions, CPU, offline.
6. Runs end-to-end through the unmodified harness on a laptop in under 10 minutes (target under 2).
7. Task 2: 2021 data is indicator warm-up only; it is never used to evaluate a strategy.
8. Honest reporting: every number in the report and in `failed_ideas.md` comes from an actual run.

## Validation protocol (see DECISIONS.md D-002)
- Task 1: develop on Apr 2017 to Dec 2020. Jan 2021 to Jan 2022 is locked until the final evaluation.
- Task 2: develop on symbol half A, Mar 2022 to Sep 2023. Half B on the same dates = cross-sectional validation.
  Oct 2023 to Jun 2024 (all symbols) is locked until the final evaluation.
- Parameters chosen from flat plateaus, not peaks. Locks enforced in `research/common.py` (`HOLDOUT_UNLOCK=1`).

## Deliverables (one zip, `<name>.zip`)
- `task1.py`, `task2.py` (+ any helper .py they import)
- `report.pdf`, max 3 pages: economic idea, >=3x3 sensitivity table, year-wise results, turnover and cost drag,
  results without best year, top-10 trade profit share (Task 2), what breaks it, Task 1 1-bar/2-bar delay and 2x costs,
  survivorship-bias note for Task 2
- `failed_ideas.md`: >= 3 ideas with actual numbers and one line on why each failed
- `requirements.txt` if anything beyond numpy/pandas is used

## File map
- `task1.py`, `task2.py`: deliverable strategies
- `harness_public.py`: scoring engine, never modified
- `research/`: experiment scripts (not shipped). `research/common.py` = loaders, holdout lock, stress helpers
- `research_log.md`: chronological research journal
- `failed_ideas.md`: rejected ideas with numbers (deliverable)
- `DECISIONS.md`: decision records
