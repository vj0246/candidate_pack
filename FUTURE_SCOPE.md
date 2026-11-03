# Future scope: what we could research next, and where we fell short

Written after submission (2026-11-03). Three parts: where the project lagged, open questions we never answered, and a
ranked research agenda. Useful for the walkthrough ("what would you do with more time?") and for any follow-up work.

---

## 1. Where we lagged (honest self-review)

### Process
- **The holdout was spent too early.** We unlocked it once the first designs were frozen, then kept improving both
  strategies with the full window in view. The only clean out-of-sample numbers are the frozen designs' 0.94 (Task 1)
  and 1.02 (Task 2); everything after is holdout-informed. Better: keep a second, never-touched slice (e.g. the last six
  months) for one final check.
- **Some acceptance rules were written after seeing results.** The Task 2 rules (best weakest-period skill, then the
  robustness battery) were introduced in response to reviews of candidates already run. Better: write the full rule set
  on day one.
- **The selection metric was noisier than its threshold.** The random-pick benchmark moves 0.1 to 0.2 Sharpe per
  sub-period with the seed, yet we used a 0.05 materiality bar to accept or reject Task 2 changes. Several decisions
  (including rejecting "no volatility sizing" in loop 6) were made on noise. Better: many more random seeds, or a
  statistic with a known standard error (paired bootstrap of daily active returns).
- **Too many trials for the sample.** Well over 100 backtests per task. The deflated Sharpe for Task 2 (0.29 to 0.74
  with null-based dispersion) shows how much of the in-sample 2.12 that eats.
- **CAGR was treated as an afterthought.** The bar only asked for Sharpe and drawdown, but the reference's CAGR was
  visible and mattered to us. We tested CAGR levers late (loop 11) and concluded "no free lunch" without ever framing
  an explicit target such as "maximise CAGR subject to DD better than -20% and Sharpe above 2.0".
- **Environment drift.** Cloud runs used newer numpy/pandas/matplotlib than the pinned local stack; results matched, but
  the report was rebuilt with different plotting versions. A locked environment (requirements for research too, or a
  container) would remove the doubt.

### Task 1
- **One effect, one regime.** 52% of profit came from 2020; Sharpe over 2017 to 2019 is 1.25. We never found a second,
  independent source of return to diversify the overnight premium.
- **Spot data for a futures strategy.** The edge is measured on the spot index plus modelled carry. Real futures have
  their own pre-open auction, basis noise and bid-ask; the 09:15 vs 09:30 exit question (R1: 2.70 vs 2.36) can only be
  settled with futures data.
- **Binary positions.** The interface allows only -1/0/+1, so we could not size by confidence or volatility. Part of
  the "low CAGR, 4% time in market" story is this constraint.

### Task 2
- **Selection skill is weak.** Alpha against an equal-weight + regime benchmark has t = 0.79; 86% of the log return came
  from April 2023 on. The strategy is mostly regime-timed small and mid-cap beta.
- **Short history.** About 2.3 years of evaluation and 10 months of warm-up: one bull market, three risk-off events.
  Nothing about bear-market behaviour can be learned from it.
- **Survivorship only partly measured.** The late-bloomer channel is bounded (2.12 to 1.82); the dead-name channel was
  never measured.
- **No sector or size awareness.** No sector data, so no caps; the book can concentrate in one theme (2023 PSU/defence
  names were among the top trades).

---

## 2. Open questions we never answered

1. Does the Nifty overnight premium survive in **futures** prices (not spot), after the real futures pre-open auction
   and bid-ask, and after 2022 (weekly-expiry retail activity, SEBI's 2024 F&O rule changes)?
2. Is the overnight premium a **risk premium** (should persist) or a **flow effect** (retail intraday longs squared
   off, could be arbitraged)? A test: does it scale with India VIX or with overnight US moves?
3. How much of Task 2's return survives on a **point-in-time universe** including delisted names?
4. Is the "up-day" condition (close above today's open) a genuine **order-flow continuation** or a 2020 artefact?
   It was added after the holdout unlock and only checked with random-night nulls and sibling definitions.
5. Would the 15/30 rank buffer and the 15% stop be the right choices under **real NSE impact costs** for mid and small
   caps (which grow sharply with size)?
6. What is the strategy's **capacity**? We claimed "small capital" from judgement, not from an impact model.
7. Why did the regression (E1) choose worse nights than three hard rules: is it model misspecification (non-linear
   interactions) or pure estimation noise? A tree model on a much longer sample would tell.
8. Does the **expiry-day effect** matter more after the move to Tuesday expiries (September 2025) and weekly-expiry
   restrictions?

---

## 3. Research agenda (ranked by value for effort)

### High value, needs extra data
1. **Point-in-time NSE universe.** Rebuild daily constituents from NSE bhavcopy archives (including delisted symbols)
   or historical Nifty 500 membership; re-run Task 2 unchanged. Directly answers the biggest honesty question.
2. **Real Nifty futures data** (continuous front-month with actual expiry calendar, pre-open auction prints and
   1-minute bars). Re-measure the overnight premium, the 09:15 vs 09:30 exit, roll timing and basis drift.
3. **Longer history.** Extend Task 1 back to 2008 (covers the 2008 crash, 2011, 2015 to 2016, 2018 IL&FS) and Task 2
   to a full cycle; most of our robustness doubts come from one regime.
4. **Corporate-action and dividend-adjusted prices** for total-return momentum and clean stops.
5. **Sector classification** (NSE industry codes) for sector caps and sector-neutral residual momentum.

### Medium value, can be done with the current pack
6. **Better selection statistics.** Replace the 24-seed random-pick benchmark with a paired bootstrap of daily active
   returns versus the benchmark (standard errors), and pre-register a minimum detectable effect.
7. **Explicit CAGR-vs-drawdown frontier.** For Task 2, sweep exposure-related choices (stop width, vol sizing, cash
   fill) and plot CAGR against max drawdown and Sharpe across all execution scenarios; pick by a pre-declared utility
   (e.g. maximise CAGR subject to DD better than -20%).
8. **Regime-conditional analysis.** Split both strategies' returns by breadth, volatility and trend states to see where
   the edge lives, and whether the regime filters are timing or just reducing exposure.
9. **Turnover-aware ranking.** Trade only when the rank improvement of a new name beats its round-trip cost (a
   cost-aware buffer), instead of a fixed 15/30 rule.
10. **Second Task 1 sleeve.** Search for an edge uncorrelated with the overnight premium (e.g. expiry-week effects,
    post-gap continuation on high-volume days) and combine at the portfolio level, still within 1x.

### Exploratory (only with much more data)
11. **Machine learning with proper validation.** Gradient-boosted trees or ranking models with purged, embargoed
    walk-forward cross-validation (Lopez de Prado), trained on a long multi-cycle sample. On our short samples both
    learning attempts lost to simple rules.
12. **Options data.** India VIX, put-call ratios and option-implied skew as regime inputs for both tasks; Nifty
    options to express the overnight view with defined risk.
13. **Flow data.** FII/DII daily flows and delivery percentages as momentum confirmation (external data, so research
    only, not allowed in this take-home).
14. **Capacity and impact model.** Square-root impact on ADV for each trade to put a real number on how much capital
    the Task 2 strategy can run.

---

## 4. If we did this take-home again
- Lock two holdouts on day one; never touch the second until the very end.
- Write every acceptance rule and the robustness battery before the first backtest.
- Budget trials: decide up front how many ideas per task (say 20), and report the deflated Sharpe as we go.
- Treat CAGR as an explicit secondary objective from the start, so trade-offs are chosen, not discovered.
- Keep strategies at 3 to 4 parameters where possible; every extra choice costs explainability in the walkthrough.
- Pin the full research environment (not just the strategy dependencies) so local and cloud runs are identical.
