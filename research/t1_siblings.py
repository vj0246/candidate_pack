"""Sibling-filter check for the Task 1 day-up condition (skeptic attack: is it real or a 09:15 auction-print artifact?).
Each sibling replaces 'close > today's 09:15 open' with a related measure of the day's direction, known at decision time."""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np
import pandas as pd
from research import common as C
from research.scorecard import load, sr

B = C.t1_bars('full'); base = load('task1.py'); P = dict(base.PARAMS)
day = B.index.normalize(); hhmm = B.index.hour * 100 + B.index.minute


def make(ref_fn):
    def positions(bars, p):
        day = bars.index.normalize(); hhmm = bars.index.hour * 100 + bars.index.minute
        close = bars['close'].to_numpy(); new_day = np.r_[True, day[1:] != day[:-1]]
        up = (close > base._sma_of_completed_days(bars, p['n_fast'])) & (close > base._sma_of_completed_days(bars, p['n_slow']))
        ref = ref_fn(bars, day, hhmm)
        up &= close > ref
        want = np.zeros(len(bars)); pos, xo, xi = 0.0, False, False
        for i in range(len(bars)):
            if new_day[i]: xo = xi = False
            if not xo and hhmm[i] >= p['t_out']: pos, xo = 0.0, True
            if not xi and hhmm[i] >= p['t_in']: pos, xi = (1.0 if up[i] else 0.0), True
            want[i] = pos
        return pd.Series(want, index=bars.index)
    return positions


def first_at_or_after(bars, day, hhmm, t, col):
    s = bars[col].where(hhmm >= t); return s.groupby(day).transform(lambda x: x.dropna().iloc[0] if x.notna().any() else np.nan).to_numpy()


SIBS = {
    "today's 09:15 open (proposed)": lambda b, d, h: b['open'].groupby(d).transform('first').to_numpy(),
    "today's 09:30 open (no auction print)": lambda b, d, h: first_at_or_after(b, d, h, 930, 'open'),
    "yesterday's close": lambda b, d, h: pd.Series(b['close'].groupby(d).last().shift(1).reindex(d).to_numpy(), index=b.index).to_numpy(),
    "mean of today's closes so far": lambda b, d, h: b['close'].groupby(d).expanding().mean().reset_index(level=0, drop=True).to_numpy(),
    "today's 14:00 close (last 30 min up)": lambda b, d, h: first_at_or_after(b, d, h, 1400, 'close'),
}
s0, r0, _ = C.t1_run(base.positions, P, 'full', bars=B); d0 = r0['daily']
print('%-40s full  dev   2021  ex20  d1    d2    2x    trades/yr' % 'filter')
print('%-40s %.2f  %.2f  %.2f  %.2f  %.2f  %.2f  %.2f  %.0f' % ('none (submitted)', s0['sharpe'], sr(d0[:'2020-12-31']), sr(d0['2021-01-01':]), sr(d0[d0.index.year != 2020]),
      C.t1_run(base.positions, P, 'full', bars=B, delay=1)[0]['sharpe'], C.t1_run(base.positions, P, 'full', bars=B, delay=2)[0]['sharpe'],
      C.t1_run(base.positions, P, 'full', bars=B, cost_mult=2)[0]['sharpe'], s0['trades'] / s0['years']))
for nm, fn in SIBS.items():
    f = make(fn); s, r, w = C.t1_run(f, P, 'full', bars=B); d = r['daily']
    bad = C.strict_lookahead(f, B, P, w, n=30)
    print('%-40s %.2f  %.2f  %.2f  %.2f  %.2f  %.2f  %.2f  %.0f  look-ahead %s' % (nm, s['sharpe'], sr(d[:'2020-12-31']), sr(d['2021-01-01':]), sr(d[d.index.year != 2020]),
          C.t1_run(f, P, 'full', bars=B, want=w, delay=1)[0]['sharpe'], C.t1_run(f, P, 'full', bars=B, want=w, delay=2)[0]['sharpe'],
          C.t1_run(f, P, 'full', bars=B, want=w, cost_mult=2)[0]['sharpe'], s['trades'] / s['years'], 'OK' if not bad else 'FAIL'))
