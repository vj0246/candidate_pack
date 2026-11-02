"""
R6 VARIANT (research only): intraday short sleeve on failing downtrend mornings.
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


SHORT_COVER = 1500     # R6: cover decision on the 15:00 bar, fill at the 15:15 open (market structure, not tuned)


def positions(bars: pd.DataFrame, params: dict) -> pd.Series:
    close = bars['close'].to_numpy()
    hhmm = bars.index.hour * 100 + bars.index.minute
    day = bars.index.normalize()
    new_day = np.r_[True, day[1:] != day[:-1]]
    day_open = bars['open'].groupby(day).transform('first').to_numpy()     # today's first bar: known by 09:30
    sma_f, sma_s = _sma_of_completed_days(bars, params['n_fast']), _sma_of_completed_days(bars, params['n_slow'])
    uptrend = (close > sma_f) & (close > sma_s) & (close > day_open)       # NaN compares False: flat in warm-up
    # R6: downtrend on both horizons and the deciding bar closes below its own open (the morning move is failing)
    weak = (close < sma_f) & (close < sma_s) & (close < bars['open'].to_numpy())

    want = np.zeros(len(bars))
    pos, exit_done, entry_done = 0.0, False, False
    for i in range(len(bars)):
        if new_day[i]:
            exit_done = entry_done = False
        if not exit_done and hhmm[i] >= params['t_out']:
            pos, exit_done = 0.0, True
            if weak[i] and hhmm[i] < SHORT_COVER:
                pos = -1.0                                   # R6: intraday short, fill at the next open
        if not entry_done and hhmm[i] >= params['t_in']:
            pos, entry_done = (1.0 if uptrend[i] else min(pos, 0.0)), True
        if pos < 0 and hhmm[i] >= SHORT_COVER:
            pos = 0.0                                        # R6: cover, fill at the 15:15 open (before the close)
        want[i] = pos
    return pd.Series(want, index=bars.index)
