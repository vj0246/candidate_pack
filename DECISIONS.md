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

## D-005 Version control (2026-10-28)
- **Decision:** local git repo on branch `dev`; `data/`, zips, caches and `.claude/` are gitignored. Push to the
  user's private GitHub repo once it exists and `gh` is authenticated.
- **Why:** audit trail for the walkthrough. The assignment materials must not be public (confidentiality).
