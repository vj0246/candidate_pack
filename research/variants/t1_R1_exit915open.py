"""
R1 VARIANT (research only): exit at the 09:15 open.
Task 1: trend-gated overnight hold on Nifty 50 futures.

Idea
  On Nifty, the return is earned overnight and given back during the session. On 2017-2020 bars the close-to-open
  gap averaged about +15 bp a night while open-to-close lost about 10 bp a day, with the same signs in every year.
  The overnight premium is concentrated in uptrends: about +19 bp a night when the index is above its 20-day
  average, about +10 bp below it (not significant). It is also larger after days that have risen: buying pressure
  during the session tends to carry into the next open, while after a falling day the night pays less for the same
  risk. So: late in the session, if the index is in an uptrend on both a short and a long horizon AND is above
  today's opening level, buy the future, hold it overnight, and sell after the first bar of the next morning.
  Otherwise stay in cash (which earns the 6% liquid-fund rate). Skipping the down days also halves the trading.

Timing
  - Entry is decided on the close of the first bar at or after `t_in` and filled at the next bar's open. 14:30 leaves
    two spare bars, so even a 2-bar fill delay still fills before the close.
  - Exit is decided on the close of the first bar at or after `t_out` (normally the 09:15 bar), so the exit fills at
    the 09:30 open, a continuous-trading price, not the 09:15 opening-auction print.

Causality
  The trend filter compares the current bar's close with averages of COMPLETED daily closes (days before today) and
  with today's first-bar open, which is already in the past at the decision bar. Nothing uses a later bar. The
  function gives the same value at bar i whether or not later bars exist.
"""
import numpy as np
import pandas as pd

PARAMS = {
    'n_fast': 20,      # short trend filter: days in the SMA of completed daily closes
    'n_slow': 100,     # long trend filter: days in the SMA of completed daily closes
    't_in': 1430,      # entry decision time (HHMM, bar start)
    't_out': 915,      # exit decision time (HHMM, bar start)
}


def _sma_of_completed_days(bars, n):
    """Mean of the last n completed daily closes, aligned to every bar of the following day (NaN in warm-up)."""
    day = bars.index.normalize()
    daily_close = bars['close'].groupby(day).last()
    sma = daily_close.rolling(n, min_periods=n).mean().shift(1)
    return sma.reindex(day).to_numpy()


SESSION_LAST = 1515    # start of NSE's last 15-minute bar (market structure, not tuned)


def positions(bars: pd.DataFrame, params: dict) -> pd.Series:
    close = bars['close'].to_numpy()
    hhmm = bars.index.hour * 100 + bars.index.minute
    day = bars.index.normalize()
    new_day = np.r_[True, day[1:] != day[:-1]]
    day_open = bars['open'].groupby(day).transform('first').to_numpy()     # today's first bar: known by 09:30
    uptrend = (close > _sma_of_completed_days(bars, params['n_fast'])) & \
              (close > _sma_of_completed_days(bars, params['n_slow'])) & \
              (close > day_open)                                           # NaN compares False: flat in warm-up

    want = np.zeros(len(bars))
    pos, exit_done, entry_done = 0.0, False, False
    for i in range(len(bars)):
        if new_day[i]:
            exit_done = entry_done = False
        if not exit_done and hhmm[i] >= params['t_out']:
            pos, exit_done = 0.0, True
        if not entry_done and hhmm[i] >= params['t_in']:
            pos, entry_done = (1.0 if uptrend[i] else 0.0), True
        if entry_done and hhmm[i] >= SESSION_LAST:
            pos = 0.0          # R1: flat from the next open = the 09:15 open; still earns the overnight gap
        want[i] = pos
    return pd.Series(want, index=bars.index)
