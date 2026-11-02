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
