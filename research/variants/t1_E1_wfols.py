"""
Loop 12, E1 (Task 1): walk-forward regression of the overnight trade return, traded only when the predicted return
beats the harness cost hurdle.

Same timing as task1.py (decide at the first bar at or after t_in, exit decided at the first bar at or after t_out
next day). For every day d we record features at the decision bar and, once the exit has FILLED, the trade return
(exit-fill open / entry-fill open - 1). At each decision bar an ordinary least-squares fit on every completed night so
far (intercept + 4 features) predicts tonight's return; go long only if it exceeds the hurdle
2 x 0.025% (two sides) + 4.7%/252 (one night of carry) = 6.87 bp, a number taken from the harness, not tuned.
Until MIN_TRAIN nights are complete the model has no data, so the submitted rule (both SMAs and the up-day condition)
is used as the prior. Features: close / SMA(n_fast) - 1, close / SMA(n_slow) - 1, close / today's open - 1, and the
20-day standard deviation of completed daily close returns.
"""
import numpy as np
import pandas as pd

PARAMS = {'n_fast': 20, 'n_slow': 100, 't_in': 1430, 't_out': 915}
HURDLE = 2 * 0.00025 + (0.06 - 0.013) / 252     # harness cost of one overnight round trip (not tuned)
MIN_TRAIN = 250                                 # about one year of completed nights before the model is used (not tuned)
VOL_DAYS = 20


def _daily(bars, n):
    day = bars.index.normalize()
    dc = bars['close'].groupby(day).last()
    return dc.rolling(n, min_periods=n).mean().shift(1).reindex(day).to_numpy()


def positions(bars: pd.DataFrame, params: dict) -> pd.Series:
    close, opn = bars['close'].to_numpy(), bars['open'].to_numpy()
    hhmm = bars.index.hour * 100 + bars.index.minute
    day = bars.index.normalize()
    new_day = np.r_[True, day[1:] != day[:-1]]
    day_open = bars['open'].groupby(day).transform('first').to_numpy()
    dc = bars['close'].groupby(day).last()
    vol = dc.pct_change().rolling(VOL_DAYS, min_periods=VOL_DAYS).std().shift(1).reindex(day).to_numpy()
    f_fast, f_slow = close / _daily(bars, params['n_fast']) - 1, close / _daily(bars, params['n_slow']) - 1
    f_up = close / day_open - 1
    prior = (f_fast > 0) & (f_slow > 0) & (f_up > 0)

    n = len(bars)
    want = np.zeros(n)
    X, y = [], []                  # completed nights
    open_rows = []                 # nights entered (as decision rows) but not yet completed: [x, entry_fill_bar]
    pending_exit = []              # [x, entry_fill_bar, exit_fill_bar or None]
    pos, exit_done, entry_done = 0.0, False, False
    for i in range(n):
        if new_day[i]:
            exit_done = entry_done = False
        # a night is complete once its exit fill bar has occurred (open of bar i is known at bar i)
        still = []
        for x, ef, xf in pending_exit:
            if xf is not None and xf <= i:
                X.append(x); y.append(opn[xf] / opn[ef] - 1)
            else:
                still.append([x, ef, xf])
        pending_exit = still
        if not exit_done and hhmm[i] >= params['t_out']:
            pos, exit_done = 0.0, True
            for r in pending_exit:          # nights waiting for an exit get theirs: filled at the next bar's open
                if r[2] is None and r[1] <= i:
                    r[2] = i + 1 if i + 1 < n else None
        if not entry_done and hhmm[i] >= params['t_in']:
            entry_done = True
            x = [1.0, f_fast[i], f_slow[i], f_up[i], vol[i]]
            ok = np.all(np.isfinite(x))
            if ok and len(y) >= MIN_TRAIN:
                beta = np.linalg.lstsq(np.asarray(X), np.asarray(y), rcond=None)[0]
                go = float(np.dot(beta, x)) > HURDLE
            else:
                go = bool(prior[i])
            pos = 1.0 if go else 0.0
            if ok and i + 1 < n:
                pending_exit.append([x, i + 1, None])
        want[i] = pos
    return pd.Series(want, index=bars.index)
