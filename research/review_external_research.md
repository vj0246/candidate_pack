# Review of external research note "Indian Equities Quant Strategy Research" (2026-11-02)

The note was written by another model from the README, the harness and our two strategy files. Each claim was
checked against `harness_public.py`, our code and our own logged runs before any use. Verdicts: VERIFIED (checked
here), PARTLY TRUE, WRONG, UNVERIFIED (cannot be checked from repo data; not used), CONTAMINATED (describes the hidden
windows; must not inform design under CONTEXT.md's non-negotiables).

## Contamination warning (read first)
The note narrates market paths inside both hidden windows: Nifty levels and monthly moves for 2024 to 2026, the
Sep 2024 peak, the Feb 2025 and Mar 2026 drawdowns, Midcap 100 returns to Oct 2026, and claims about how task2.py
"survives" those months. None of this may inform any design or parameter choice (CONTEXT.md: "No knowledge of
hidden-window market paths may inform design"). Nothing below is selected or motivated by that material, and the
claims about how our code behaves in 2024-2026 are speculation: no one has run it on that data.

## Harness and accounting claims
| Claim | Verdict | Note |
|---|---|---|
| T1 carry (6% - 1.3%)/252 per night on pos, roll 2 x cost on expiry, cash 6%/252 daily, Sharpe in excess of cash = mean(d)/sd(d) | VERIFIED | harness lines 18-20, 115-129, 147. Flat days have zero excess return. |
| MAX_PARAMS = 6 is a hard ValueError despite the email allowing more with a sensitivity check | VERIFIED | harness line 40. Already respected (T1 4, T2 6). |
| T2 order of execution, stop-buy fill max(open, trigger), buy amount min(min(w, 15%) x V_prev, cash), stop-sell skips same-day buys | VERIFIED | harness lines 191-245; matches CLAUDE.md gotchas. |
| Friction hurdle for the reference T1 profile about 7.3%/yr | PARTLY TRUE | Arithmetic holds only if "88 trades" means round trips and 55% time in market means 55% of nights held. Illustrative only. |
| Residual algebra: B = W', resid = R(I - WW'); using X - Fd B would zero the 189-day residual sum | VERIFIED (mostly) | Correct for the full 189-day window; the 63- and 126-day sums would not be zero, so the signal is degraded, not "completely destroyed". |
| Dividing residual momentum by residual vol does "exactly the same" as Information Discreteness | WRONG | ID counts the share of up vs down days; vol scaling penalises dispersion. Many small up days plus a few large down days has good ID and high vol. They are related, not equivalent. |
| Muhurat sessions on 2024-03-02 and 2024-05-18 | WRONG | Those were special Saturday (DR drill) sessions, and are in the hidden window anyway. Our code handles any short day (rule book T8). |
| Overnight +15 bp vs intraday -10 bp; gap +19 bp above SMA vs +10 bp below | VERIFIED | Matches our own D-007 numbers on dev data. |
| Delay table for task1.py (entry 14:45 / 15:00 / 15:15 fills, all before the close) | VERIFIED | That is why t_in = 14:30 (D-007). |
| Long-term NSE factor tables (2006-2025), "naive top-10 Sharpe ~1.72, DD -27.8%", failed-ideas numbers in its blueprint | UNVERIFIED | Not from our runs. Never copied into failed_ideas.md or the report (hard rule: every number from an actual run). |

## Survivorship section
- WRONG: "the point-in-time Rs 10 crore filter eliminates Channel B". It only blocks a name until it becomes
  liquid; a name that was liquid in 2022 to 2024 and still liquid in Oct 2026 was still selected on survival, which
  correlates with its 2022 to 2024 returns. Our own R5 shows the bias directly: 67% of R5's gain came from two small
  caps (ELECTCAST, CUPID), and on names liquid at the start the result was unchanged.
- UNVERIFIED: the hazard-rate bound (decay 3%/yr, hit 1.5%, gap -25%) uses assumed inputs, and its stated range
  (0.375% to 1.20%) does not follow from its own formula (which gives 0.375%).
- Better estimates already in hand: the liquid-at-start probe (317 names, Sharpe 1.52 vs full-universe figure) and
  the worst half-universe test. A Nifty 500 equal-weight comparison would need external data; usable only as a
  written suggestion in the report, never in the code.

## Strategy ideas: test or not
| Idea from the note | Decision | Why |
|---|---|---|
| T1 panic-range gate (skip if today's range > 2.5x 20-day average) | DO NOT TEST | Two new constants; our vol gate (loop 1, L1a) already failed. |
| T1 intraday short sleeve on downtrend days when the morning gap fails (09:30 to 15:15) | TEST (R6) | New mechanism, not in failed_ideas (#2 was overnight shorts, #8 was holding longs through the day). Intraday drift is negative on our dev data. Zero new parameters if it reuses the SMAs. Expected risk: 2x cost and delays, because it adds roughly a round trip per downtrend day. Also answers the likely walkthrough question "make it long-short". |
| T1 long-short overnight | ALREADY FAILED | failed_ideas T1 #2. |
| T2 Frog-in-the-Pan (ID) | TEST (R7) | Not tried; not redundant with vol scaling (see above). Pre-registered as a zero-parameter entry filter: buy only if the stock had more up days than down days over the shortest horizon. Indian evidence on continuous-information momentum is thin, so prior is weak. |
| T2 volume-ratio speculative penalty | DO NOT TEST | Agree with the note: it would also filter genuine accumulation, and it adds a constant. |
| T2 skip month | ALREADY FAILED | LOOPS loop 7 (T2-L7b). |
| T2 volatility-scaled trailing stop | DO NOT TEST NOW | Replaces trail_stop with k plus two clip bounds (three numbers for one); stop changes in R2 moved the fair null as much as the strategy. |
| T2 inverse-vol weights, stop-buy breakouts, Nifty-50 regime | ALREADY FAILED | failed_ideas T2 #12, #5, #3. |

## Bearing on R1 (exit at the 09:15 open)
The note sides with D-007: exiting at 09:30 avoids the opening-auction print. That is a realism argument, not a
harness argument; the scorer fills at the 09:15 open of the spot bar. It does not change the R1 decision, which stays
with the user after the audit.
