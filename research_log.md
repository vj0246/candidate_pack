# Research log

Chronological. Each entry: hypothesis, test, numbers, conclusion. Every number comes from a run in `research/`.

## 2026-10-28: setup
- Read README, email and harness. Built `research/common.py` (holdout lock, delay and cost stress helpers).
- First-principles arithmetic, before touching data:
  - Task 1: a round trip costs 0.05%. At the reference's 88 round trips a year that is about 4.4%/yr of drag, plus
    about 0.3%/yr of roll. Longs earn spot - 4.7%/yr over cash (carry); shorts earn -spot + 4.7%/yr.
  - Task 2: a round trip costs 0.4%; about 100 trades a year at roughly 1/15 weight is about 2.7%/yr of drag.
- Template baselines (dev splits, unmodified harness):
  - Task 1 MA(50,200) long-only: Sharpe 0.48, CAGR 11.15%, MaxDD -18.60%, 64 round trips, 60.5% in market.
  - Task 2 top-10 by 126-day return, monthly: half A Sharpe 1.20, CAGR 32.34%, MaxDD -25.34%;
    half B Sharpe 1.64, CAGR 52.10%, MaxDD -24.11%.
- Takeaway: the same rule swings by 0.44 Sharpe between two random halves of the universe. For Task 2, in-sample Sharpe
  differences below about 0.4 are within cross-sectional noise; a candidate must win on both halves and sit on a plateau.
