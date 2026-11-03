# Decisions

One entry per decision: what, alternatives, evidence. Newest last.

## D-001 Library policy (2026-10-28)
- **Decision:** any library is allowed (email rule 4); the signal logic stays our own code. If the shipped strategy uses
  anything beyond numpy/pandas, ship `requirements.txt` with exact versions, fixed seeds, CPU-only, offline.
- **Alternatives:** numpy + pandas only (README minimum).
- **Why:** the email explicitly permits it. Simpler models are still preferred unless ML shows out-of-sample gain.

## D-002 Validation protocol (2026-10-28)
- **Decision:** locked holdout plus parameter plateaus.
  - Task 1: dev = 2017-04-03 to 2020-12-31 (about 3.75 years, includes the 2018 chop and the 2020 crash/rebound).
    Holdout = 2021-01-01 to 2022-01-31, locked.
  - Task 2: dev = symbol half A (crc32(symbol) even) on 2022-03-02 to 2023-09-30. valB = half B on the same dates.
    Holdout = 2023-10-01 to 2024-06-30, all symbols, locked.
  - Lock enforced in code: `research/common.py` raises unless `HOLDOUT_UNLOCK=1`.
- **Alternatives:** walk-forward folds only (no lock); full window with sensitivity only.
- **Why:** hidden-data performance is what counts. A locked tail is the only result we cannot have overfit to.
  Known weakness: both holdouts are bullish periods (2021 Nifty rally; late 2023 to mid 2024 small-cap rally), so a
  pass is weaker evidence for bear regimes. Bear robustness is judged on the dev data (2018, Mar 2020, 2022).

## D-003 Parameter cap (2026-10-28)
- **Decision:** at most 6 entries in PARAMS per task.
- **Why:** the email says "no hard cap, >6 needs sensitivity", but `harness_public.check_params` raises a
  ValueError above 6. The harness is binding.

## D-004 Stress tests without touching the harness (2026-10-28)
- **Decision:** 1-bar / 2-bar fill delay = shift `want` by 1 / 2 bars before `task1_backtest`; 2x costs = pass
  `cost=2*T1_COST` (Task 1) or `2*T2_COST` (Task 2) to the harness functions. Done in `research/common.py`.
- **Why:** the harness exposes these arguments; the scoring file stays untouched.

## D-006 No harness CLI on Task 1 until the final evaluation (2026-10-28)
- **Decision:** `python harness_public.py task1 task1.py` loads the whole file, including the 2021 holdout. Dev work
  goes through `research/common.py` (`t1_run` on dev bars, `strict_lookahead`). The CLI runs once, at the end.

## D-007 Task 1 architecture: trend-gated overnight hold (2026-10-28)
- **Decision:** if the index is above both its 20-day and 100-day SMA of completed daily closes at the 14:30 bar,
  go long (fill 14:45); exit on the 09:15 bar close (fill 09:30 open). Otherwise flat. Long-only.
- **Evidence (dev):** overnight gap +38.7%/yr vs intraday -25.3%/yr, same sign every year; gap +18 to +19 bp in
  uptrends (t 8.5 to 10.7) vs +10 bp (t about 1.7) in downtrends; rest of day -9.5 bp in uptrends.
  Candidate: Sharpe 2.08, DD -3.7%, 116 trades/yr; delays 1.87 / 1.50; 2x cost 0.92; 3x3 grid all 1.57 to 2.30.
- **Alternatives:** continuous trend hold (Sharpe 0.64 to 1.20); long-short trend (0.33 to 1.08, DD to -29%);
  daily overnight harvest without a trend gate (0.27, delay-fragile).
- **Parameter choices, from priors rather than the best cell:**
  - n_fast = 20 is the middle of a 5 to 100 day plateau.
  - n_slow = 100 comes from the EDA (gap insignificant below the 100-day SMA); the grid's best cell is 50.
  - t_in = 14:30 is the latest decision that still fills before the close with a 2-bar delay.
  - t_out = 09:15 exits after the opening-auction bar, at a continuous-trading price.
- **Known risks:** relies on the overnight premium persisting into 2022 to 2026; 2x costs halve the Sharpe;
  2017-style calm grind-ups earn about the cash rate.

## D-008 Task 2 architecture: multi-horizon momentum + breadth regime + trailing stop (2026-10-28)
- **Decision:** weekly, hold the top 15 liquid names by mean percentile rank of 63/126/189-day returns (positive
  63-day return required; keep while rank <= 30). Equal weight 1/15. If the equal-weight universe index is below its
  100-day SMA, sell everything. 15% trailing stop from the highest close since entry. No new buys on names with any
  |daily move| > 35% in the lookback (corporate-action artifacts such as NMDC +85.7% on 2022-10-27).
- **Evidence:** half A Sharpe 2.15, DD -12.2%; half B 1.98, DD -16.3%; 2x cost 2.01 / 1.85; 3x3 grids mostly 1.5 to
  2.4; regime_days 150 is clearly worse (too slow).
- **Parameters (6, all in PARAMS):** n_pos {10, 12, 15}, horizons {63}, {126}, {189}, {63,126,189}, hold_rank
  {15, 20, 30, 45}, regime_days {50, 100, 150}, trail_stop {0, 0.10, 0.12, 0.15, 0.20}, rebalance {monthly, weekly}.
  Structural alternatives (Nifty regime, soft regime, breakout entry, vol-adjusted score, own-trend filter) were
  tried and rejected; listed in failed_ideas.md with numbers.
- **Known risks:** profit is concentrated (top 10 trades = 83% / 97% of summed trade P&L); 2022 Sharpe < 1.3;
  rebalance-weekday luck about +-0.2 Sharpe; survivorship (D-009).

## D-009 Survivorship estimate (2026-10-28)
- **Finding:** restricting the universe to names already liquid at the window start drops Sharpe 2.15 to 1.66 (A)
  and 1.98 to 1.43 (B), and CAGR by about 14 points; DD unchanged.
- **Reading:** an upper bound on the "late bloomer" share. Part is a genuine effect (newly liquid names attract flows)
  and part is the smaller candidate pool; the rest is survivorship. Dead names cannot be added back without
  point-in-time delisting data.

## D-010 Task 2 post-holdout fix, pre-registered before coding (2026-10-28)
- **Context:** after the holdout unlock, Task 2 scored Sharpe 1.64 / DD -24.1% on the full window. The drawdown
  (Feb to Mar 2024) came from a stop-then-rebuy loop: names stopped out were still top-ranked and were bought back
  at the next weekly rebalance, then stopped out again.
- **Hypothesis:** buying a name that is already more than `trail_stop` below its recent high contradicts our own
  exit rule (the trailing stop says such a name is in a momentum break). Blocking those buys removes the loop.
- **Rule (exactly one change):** a NEW buy requires close >= (1 - trail_stop) x the highest close over the shortest
  momentum horizon (63 days). Held names keep the existing hold rules. No new parameter: reuses `trail_stop` and
  `horizons`.
- **Test order:** (1) dev half A and validation half B (pre-holdout dates); (2) the official harness on the full
  window, once. Accept the outcome whatever it is. No further Task 2 tuning on the full window after this.
- **User approval:** one disclosed, holdout-informed fix, reported as such. The hidden data remains the true test.
- **Outcome:**
  - Dev half A 2.15 -> 2.16 and half B 1.98 -> 1.99 (neutral: no cluster crash in dev).
  - Official harness, full window: Sharpe 1.644 -> 1.979, DD -24.10% -> -19.54%, CAGR 36.95% -> 47.18%.
  - Accepted; Task 2 frozen. Caveat: in the full-window grids the chosen cell is now near the top (neighbours
    1.42 to 2.01, most below 1.9), so the margin over the 1.9 bar is not robust to parameter changes.

## D-011 Improvement loops and final Task 2 choice (2026-10-28)
- **Process:** four loops judged on out-of-sample proxies (`research/scorecard.py`) under a rule written before the
  loops (LOOPS.md). Task 1: 3 ideas, all rejected; unchanged. Task 2: 8 candidates.
- **Decision (user objective: clear the in-sample bar AND be best out of sample):** submit L1c = residual momentum
  (Blitz, Huij and Martens 2011) + volatility-managed new-buy sizing (Barroso and Santa-Clara 2015), same 6 PARAMS.
  - Official harness: Sharpe 1.935, DD -16.36%.
  - Half-universe median 1.92 (was 1.64); offsets 2.05 (1.82); neighbourhood 1.92 (1.87); survivorship 1.73 (1.52).
- **Alternatives:** L0 (1.98 in-sample, weaker on every proxy); L2 = L1c + inverse-vol weights (best proxies, but
  1.895 in-sample, below the bar).
- **Honesty notes:** L1c missed the pre-registered neighbourhood threshold vs L0 by 0.0015; the in-sample margin over
  1.9 is 0.035. Both are stated in the report.

## D-012 Task 2 final: raw + residual blend, daily evaluation (2026-10-28)
- **Why the change after D-011:** independent reviews showed (a) our random-pick null churned the book (invalid) and
  (b) the robustness proxies never tested the time period. New tools: a fair persistent-rank null by period
  (`research/fairnull.py`) and Rule v2 (best worst-period skill among versions with Sharpe >= 1.9, DD > -25%).
- **Decision:** score = average of raw and residual (3 statistical factors) momentum ranks; daily evaluation with
  the rank buffer; fixes from both look-ahead audits.
  - Official Sharpe 2.117, DD -16.31%.
  - Skill over the fair null +0.41, by period +0.80 / +0.03 / +0.21.
- **Alternatives (worst-period skill):** L1c -0.12, L6raw -0.26, L0 -0.27, L6 -0.36.
- **Honesty notes:**
  - Rule v2 was defined after seeing four candidates' period results (in response to the review), then applied to
    all.
  - Equal-weight all-liquid + regime (not implementable) scores 2.14, so most of the return is universe beta.
  - Skeptic expectation on fresh data is materially lower than in-sample.

## D-013 Task 1 up-day condition; Task 2 month skip rejected; rule v3 (2026-10-29)
- **Task 1:** go long only if, besides the two trend filters, the 14:30 close is above today's first-bar open. No new
  parameter.
  - Evidence: rule v1 passes with large margins; every year and half-year improves.
  - The random-night null is beaten 100% of the time; sibling definitions work (2.21 to 2.80).
  - Official Sharpe 2.356, DD -4.14%, 65 trades/yr; 2x cost 1.50.
- **Task 2:** the month skip passed rule v2 by a noise-level margin but worsened delays, best-year-removed and the
  worst-case proxies, so it was reverted. task2.py is unchanged from D-012.
- **Rule v3:** primary criterion AND no pipeline robustness measure worse by more than 0.1.
- **Disclosure:** both changes were tested after the holdout unlock; neither holdout is clean evidence for them.

## D-014 Loop 10: R1 passed but not adopted; final audit disclosed in the report (2026-11-02)
- **Loop 10:** a research agent tested 7 pre-registered ideas (research/RESULTS.md). R2 to R7 failed rule v3
  (failed_ideas.md). R1 (Task 1 exit at the 09:15 open) passed: Sharpe 2.702 vs 2.356, DD -4.32% vs -4.14%, every
  rule v1 and robustness measure better; the audit cleared it of look-ahead (gain bootstrap 90% CI [+0.02, +0.73],
  no gain in 2021).
- **Decision (user):** keep task1.py. R1 fills at the spot index's 09:15 opening-auction print, which D-007
  deliberately avoided for realism; the expected hidden gain (0 to +0.3) does not justify reversing that.
- **Audit A1 (research/RESULTS.md, research/audit/):** no look-ahead or rule breach in either file. Task 2 selection
  skill is weak (alpha t 0.79 vs equal-weight + regime; fair-null period skill seed-sensitive; 86% of log return from
  Apr 2023 on). Deflated Sharpe and realistic hidden ranges (Task 1 about 0.6 to 1.3, Task 2 about 0.3 to 1.1) added
  to report.pdf section 3 and the expectation sentences, at the user's request.
- **Environment note:** report rebuilt in a cloud session with matplotlib 3.11.2 and reportlab 5.0.1 (3.9.0 does not
  build there); figures may differ cosmetically from the earlier local build.

## D-015 Loop 11 ablation for CAGR; no change (2026-11-02)
- **Question (user):** raise CAGR without hurting Sharpe or drawdown.
- **Evidence:** research/ablation.py removed one component at a time (16 variants x base, 1/2-step delay, 2x cost;
  table in research/RESULTS.md Loop 11). Task 1 CAGR is structurally capped (extra nights earn about zero net; best
  +3 points costs 0.16 Sharpe and 0.21 on the 2-bar delay). Task 2 is ~96% invested whenever risk-on, so idle cash is
  not the lever; regime, 15 names and the stop all earn their place; hold_rank 45 fails the delay tests.
- **Decision (user):** keep both files. Dropping volatility sizing (+1.9 CAGR points, Sharpe +0.035) is within noise
  and was rejected in loop 6; re-adopting it after seeing results would add a forking-paths disclosure for no
  reliable gain. One sentence on the ablation added to report.pdf section 3.

## D-016 Verification A2 fixes (2026-11-02)
- **Source:** research/audit/A2_explainability.md (rule-by-rule and explainability check; no breach, no look-ahead).
- **task2.py (no behaviour change, verified 2.117 / -16.31% / 299 trades):** the history window now extends when a
  lookback exceeds 260 rows (previously regime_days >= 260 would have been silently cut, a live-coding trap); the
  factor count is a named constant N_FACTORS = 3.
- **N_FACTORS is a 7th tried setting** (1 vs 3 compared), so the report lists it with a sensitivity check (email rule 2):
  1 factor 2.196, 2 factors 2.256, 3 factors 2.117 (submitted, lowest), 5 factors 2.194 (research/factor_sensitivity.py).
- **report.pdf:** clean holdout numbers (0.94 / 1.02) stated; vol-sizing sentence matches the ablation; correct
  parameter counts and full list of untuned constants; EW baseline versions labelled; corporate-action cost (-4.2% of
  equity for a synthetic -50% day on one holding); unsourced capacity claim relabelled as judgement.
- **failed_ideas.md T2 #11** cross-referenced to the submitted blend (#13, D-012).

## D-017 Loop 12: learning methods tried, none adopted; submission text rewritten in plain language (2026-11-03)
- **E1 (Task 1):** walk-forward OLS of the overnight return, trading only above the harness cost hurdle (6.87 bp).
  Sharpe 1.571 vs 2.356, CAGR 20.1% vs 16.1%, DD -8.4% vs -4.1%; fails every rule v1 test. The hard rule selects
  nights better than a fitted model with tiny R^2.
- **E2 (Task 2):** six signal ranks weighted by their past information coefficient (completed 21-day windows only).
  Sharpe 1.956 vs 2.117, CAGR 44.6% vs 48.1%. Equal weights win, as the literature predicts for short samples.
- **Bar reading confirmed with the user:** Task 2 is beaten on Sharpe > 1.9 AND DD better than -25%; the reference's
  51.6% CAGR is not part of the bar and the hidden period is judged risk-adjusted.
- **Submission text:** failed_ideas.md rewritten in plain first-person-plural prose (all numbers unchanged, internal
  labels removed, two new entries); report.pdf no longer refers to repository-only files or internal rule names.

## D-005 Version control (2026-10-28)
- **Decision:** local git repo on branch `dev`; `data/`, zips, caches and `.claude/` are gitignored. Push to the
  user's private GitHub repo once it exists and `gh` is authenticated.
- **Why:** audit trail for the walkthrough. The assignment materials must not be public (confidentiality).
