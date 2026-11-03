# CONTEXT.md: full session handover

Written 2026-10-31 so work can continue from a cloud session or phone with the laptop off. Read this first, then
`CLAUDE.md`, `RULEBOOK.md`, and the tail of `LOOPS.md`. The local Claude Code transcript and memory do not travel;
this file replaces them.

## Final state (2026-11-03): SUBMITTED
The zip (task1.py, task2.py, report.pdf, failed_ideas.md, requirements.txt) was submitted on 2026-11-03 from branch
`dev`. Nothing in the submitted files should change now. Next step is the 45-minute live walkthrough: study
`QUESTIONS.md` (interview guide), then `research/audit/A2_explainability.md` (line-by-line explanations and live-edit
results). Final numbers: Task 1 Sharpe 2.356, CAGR 16.06%, DD -4.14%; Task 2 Sharpe 2.117, CAGR 48.09%, DD -16.31%.
Loops 10 to 12 (cloud session) changed no strategy; see DECISIONS.md D-014 to D-017.

## Who and how to work
- User: VJ, AI/ML engineer in Mumbai, applying for the H TO H Partners LLP Quant Research Intern role. Treat as a
  senior peer.
- Chat style: terse caveman prose, result first, no em-dashes, no closing offers. Docs and commits in full English.
- Report numbers after costs only. Gross figures must be labelled as gross. "Only talk to me after costs."
- Act as an expert Indian quant researcher: first-principles thinking, reviewer agents and web research are welcome.
- Ask when genuinely ambiguous. User builds the zip manually at the very end.

## Non-negotiables
- ABSOLUTE: no cheating, no look-ahead of any kind, strict compliance with the email and README, even at a
  performance cost. User's words: "I do not want to break any rules or any type of look ahead bias".
- Never modify `harness_public.py`. Never read or print `.env` files.
- This repo stays PRIVATE. It holds the firm's data and the solution. Never make it public or push it elsewhere.
- No knowledge of hidden-window market paths may inform design (T1 Feb 2022 to Oct 2026; T2 Jul 2024 to Oct 2026).
- Every reported number must come from an actual harness run.
- Log research in `research_log.md` and `LOOPS.md`, failures in `failed_ideas.md`, choices in `DECISIONS.md`.

## Status
Deadline: 5 days from receipt of the email, pack files dated 2026-10-27, so about 2026-11-01. Receipt date never
confirmed by the user. A 45-minute live walkthrough follows, in which the user must change the code on the spot, so
code must stay simple and explainable.

Both strategies are final unless something beats them under rule v3. Rule book: 42/42 PASS.

| After costs | Sharpe | Max DD | CAGR | Trades | 2x cost | 1 / 2 step delay | Bootstrap 90% | Bar |
|---|---|---|---|---|---|---|---|---|
| `task1.py` | 2.356 | -4.14% | 16.06% | 314 (65/yr) | 1.50 | 2.18 / 1.72 | [1.41, 3.26] | Sharpe > 1.0, DD > -15% |
| `task2.py` | 2.117 | -16.31% | 48.09% | 299 (129/yr) | 1.95 | 2.13 / 2.05 | [0.88, 3.51] | Sharpe > 1.9, DD > -25% |

Honest expectation on new data (final audit A1, 2026-11-02): T1 about 1.0 (0.6 to 1.3); T2 about 0.7 (0.3 to 1.1),
DD near -25% plausible. Only clean out-of-sample numbers: T1 frozen design 0.94 on 2021; T2 frozen design 1.02 on
Oct 2023 to Jun 2024.

Update 2026-11-02 (cloud session): loops 10 and 11 done, no strategy change (D-014, D-015). Audit A1 and verification
A2 (research/audit/) found no look-ahead or rule breach; report.pdf now discloses deflated Sharpe, the clean holdout
numbers, N_FACTORS as a 7th tried setting with sensitivity, and the ablation. task2.py gained a no-behaviour-change
fix (history window extends for longer lookbacks; N_FACTORS named). Results unchanged: 2.356 / 2.117. Work is on
branch claude/research-continuation-2fn90x (builds on dev).

### Remaining
1. User builds the zip: `python research/make_zip.py "<name>"` (task1.py, task2.py, report.pdf, failed_ideas.md,
   requirements.txt). Report has no name byline by user choice.
2. Confirm before submitting: the deadline; that the survivorship note in report.pdf satisfies deliverable 4.
3. Rehearse the walkthrough: explain both files, change parameters live.
4. Optional: result-skeptic review of the current T1 (up-day) and T2 versions. The last skeptic agent hit a rate
   limit; the random-night null and sibling checks were run by hand instead, and current T2 has had no skeptic pass.

## Strategies
**Task 1** (4 params: n_fast 20, n_slow 100, t_in 1430, t_out 915). Trend-gated overnight hold. At the first bar at or
after 14:30, go long if close is above both the 20-day and 100-day SMA of completed days AND above today's open. Flat
at the first bar at or after 09:15 on a new day (fill 09:30 open). Economics: the overnight premium, earned only in
uptrends. Per night: gross +21.0 bp vs 6.9 bp hurdle, net +14.2 bp.

**Task 2** (6 params: n_pos 15, horizons (63,126,189), hold_rank 30, regime_days 100, trail_stop 0.15, rebalance
'daily'). Sell everything when the equal-weight universe index is below its 100-day average. Score is the average of
the raw momentum rank and the PCA-3 residual momentum rank, with a tiny 189-day raw rank tie-break. Buy top 15, hold
until rank is below 30. Buy only names within 15% of their 63-day high. Buy weight is scaled down by basket
volatility. 15% trailing stop.

## Rules for adopting a change
Scored metric: the harness Sharpe and max DD, after all costs. Hidden data counts more.
- Rule v1 (T1): wf_oos and neigh_mean each up at least 0.05; cost2x not down more than 0.05; delay2 not down more
  than 0.10; year_min not lower.
- Rule v2 (T2): best worst-period fair-null skill (0.05 materiality); full Sharpe at least 1.9; DD better than -25%.
- Rule v3 (current): primary passes AND no pipeline robustness measure worse by more than 0.1 (delays, 2x cost, best
  year removed, worst half-universe, worst neighbour).
- Fair null means persistent random ranks keyed by symbol. Weekly or daily redraws are invalid: they measure churn.
- The locked holdout (T1 2021+, T2 Oct 2023+) is spent. All later changes are disclosed as holdout-informed.

## What has been tried (detail in failed_ideas.md, LOOPS.md)
- Loops 0 to 11 complete. T1 has 10 failed ideas, T2 has 23 (failed_ideas.md).
- Costs: T1 Sharpe gross 3.18, 1bp 2.85, 2.5bp 2.36, 3.75bp 1.93, 5bp 1.50, 7.5bp 0.61. T2 gross 2.28, 10bp 2.20,
  20bp 2.12, 40bp 1.95, 60bp 1.79; drag 4.7 CAGR points.
- T1 up-day condition halved trades (2x cost Sharpe 0.59 to 1.50). All strength terciles net positive (t 2 to 4), so
  a further confidence threshold cuts profitable nights.
- T2 exits: rank-out 152, stops 109, regime 37 (3 events). Churn: 55 trades held 5 days or less, -4.4% average.
- Rejected recently: re-entry block (identical results), no stop (2.198 but DD near -25%, worst-period skill -0.12),
  skip month (worse delays and best-year-removed), hysteresis (2.121 vs 2.117, one trade).
- Kelly: f* far above the 1x cap (T1 30 to 60x, T2 11x), so full size when edge is positive, cash otherwise.
- Conclusion so far: cost-aware levers look exhausted on this sample. More tuning risks fitting noise.

## Literature used
Overnight premium; residual momentum (Blitz); vol-managed momentum (Barroso and Santa-Clara); Novy-Marx and Velikov
buy/hold spread (our 15/30 buffer); Hoffstein rebalance timing luck; NSE Nifty200 Momentum 30 buffer (top 15 / below
45, semi-annual); Indian delivery statutory costs about 0.11 to 0.12% per side; momentum in India stronger after
up-markets. Evidence on stops is mixed for long-only.

## Running in the cloud
```
pip install numpy==2.1.3 pandas==2.2.3 scipy==1.15.3 scikit-learn==1.5.2 matplotlib==3.9.0 reportlab
python harness_public.py task1 task1.py        # expect Sharpe 2.356
python harness_public.py task2 task2.py        # expect Sharpe 2.117
python -m research.rulebook t1 task1.py        # all must PASS (t2 task2.py likewise)
python -m research.pipeline                    # stress tables
python -m research.costs                       # cost forensics
```
- `data/` is committed in this private repo only so the cloud can run. It must never enter the zip (make_zip excludes it).
- `requirements.txt` covers only what the submitted strategies need. Research scripts need the fuller list above.
- `research/cache/` is not committed and is rebuilt on demand. Pipeline and fairnull use 10 processes; lower it on a
  small cloud box.
- Local Python was 3.10.11. Branch is `dev`.

## Original assignment email (verbatim)
Thank you for applying for the Quant Research Intern role at H TO H PARTNERS LLP. The next step is a take-home assignment. You have 5 days from receipt of this email. Shortlisted candidates will do a 45-minute live walkthrough, in which we will ask you to change your own code on the spot.

What is attached (candidate_pack.zip)
- Nifty 50 spot 15-minute bars, 3 Apr 2017 to 31 Jan 2022, plus Nifty monthly expiry dates for the same period.
- Daily OHLCV for ~585 liquid NSE stocks and Nifty 50, 26 Apr 2021 to 30 Jun 2024. Prices are adjusted for splits and bonuses, but not for dividends.
- harness_public.py, the backtest engine we will use to score you. It handles fills, costs, carry and rolls, so you only write the signal logic.
- task1_template.py and task2_template.py, which show the exact interfaces with a deliberately naive example in each.
- README.md, which covers data details, known data quirks, interfaces and submission format. Read it first.

Task 1: Nifty futures trend/timing strategy
Build a systematic strategy on Nifty, using 15-minute bars or any coarser timeframe you build from them. Long-only or long-short is your choice, because we trade futures both ways. The signal is taken on the bar close and filled at the next bar's open. Overnight holds are allowed, with full capital and max 1x leverage.
Costs: 0.025% per side plus a roll cost on each monthly expiry. Futures carry, and 6% p.a. on cash when flat, are modelled by the harness. Use the first 200 bars for warm-up only.

Reference: our internal strategy, same window, after costs, made CAGR 23.3%, max drawdown -12.8%, Sharpe 1.22. It does ~88 trades a year and is in the market ~55% of the time. We do not disclose its rules.
Beating it means: Sharpe > 1.0 AND max drawdown better than -15% on Apr 2017 to Jan 2022. Your strategy must also hold up on our hidden data, which runs from Feb 2022 to Oct 2026 and which we run with your code unchanged.
Also report: results with a 1-bar and a 2-bar fill delay, and results at 2x costs.

Task 2: NSE stock momentum strategy (cash, long-only, positional)
Build a long-only stock strategy on the provided universe. You may hold at most 15 positions, at most 15% of equity per name, with no leverage. Any rebalance logic is fine, signal-driven or periodic. Entries can be at next-day open, or at a stop level you define (a stop fills at the higher of the open and your trigger). Use 2021 for indicator warm-up only. The evaluation window is 2 Mar 2022 to 30 Jun 2024.
Costs: 0.2% per side, all-in.

Reference: our internal strategy, same window, after costs, made CAGR 51.6%, max drawdown -23.9%, Sharpe 1.93, with ~100 trades a year. Nifty made +44.6% total in the same window. We do not disclose its rules.
Beating it means: Sharpe > 1.9 AND max drawdown better than -25% in the evaluation window. Your strategy must also hold up on our hidden data, which runs from Jul 2024 to Oct 2026. We know the hidden period is a tougher market, so we judge it on risk-adjusted terms, not raw return.
Note: a naive "buy last 6 months' top-10 performers" strategy already gets close to this bar in-sample, but it fails badly out-of-sample. Your job is to find something that survives.

Rules (both tasks)
1. No look-ahead. You may only use data up to bar/day t to decide what happens at t+1.
2. There is no hard cap on tunable parameters, but if you use more than 6, your report must include a sensitivity check for the extra ones. List each parameter with the range you tested.
3. No hard-coded dates. Your code must be deterministic and must run end-to-end through the harness on a laptop in under 10 minutes.
4. Any library is fine, including ML/DL libraries, but the signal logic must be your own code. If you use ML/DL: include a requirements.txt with exact versions, fix all random seeds, train only on the provided data, and make sure it runs offline on a CPU.

Submit one zip containing
1. Your two strategy files, filled in from the templates.
2. report.pdf, max 3 pages. It should cover: your idea and why it should work economically, a parameter sensitivity table of at least 3x3, year-wise results, turnover and cost drag, results with your best year removed, the share of profit from your top 10 trades (Task 2), and what would break the strategy.
3. failed_ideas.md: at least 3 ideas you tried that did not work, with their actual numbers and one line each on why.
4. A short note on survivorship bias in the Task 2 universe and how you would estimate its impact.

How we evaluate: performance on our hidden data counts more than in-sample results. We also look at robustness, honesty of reporting, code quality, and the live walkthrough. A high in-sample Sharpe that collapses on hidden data will rank below a modest strategy that holds up.
