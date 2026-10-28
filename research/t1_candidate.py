"""Evaluate task1.py on dev only: stats, stress tests, strict look-ahead check, sensitivity grids, synthetic edge cases."""
import importlib.util
import os
import time

import numpy as np
import pandas as pd

from research import common as C

spec = importlib.util.spec_from_file_location('task1', os.path.join(C.ROOT, 'task1.py'))
T1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(T1)
B = C.t1_bars('dev'); YRS = (B.index[-1] - B.index[0]).days / 365.25


def line(p):
    s0, res, w = C.t1_run(T1.positions, p, 'dev', bars=B)
    d1, d2 = (C.t1_run(T1.positions, p, 'dev', bars=B, want=w, delay=d)[0]['sharpe'] for d in (1, 2))
    c2 = C.t1_run(T1.positions, p, 'dev', bars=B, want=w, cost_mult=2)[0]['sharpe']
    return s0, res, w, (s0['sharpe'], d1, d2, c2)


if __name__ == '__main__':
    P = dict(T1.PARAMS)
    t = time.time(); s0, res, w, sr = line(P); el = time.time() - t
    print('task1.py %s on dev (%.1fs for 4 runs)' % (P, el))
    print('  ' + C.fmt(s0, ('cagr', 'max_dd', 'sharpe', 'calmar', 'trades', 'win_rate', 'avg_trade', 'time_in_market', 'turnover_per_yr')))
    print('  Sharpe d0 %.2f | 1-bar delay %.2f | 2-bar delay %.2f | 2x cost %.2f' % sr)
    print('  yearly:', {k: '%.1f%%' % (100 * v) for k, v in s0['yearly'].items()})
    print('  trades/yr %.0f' % (s0['trades'] / YRS))

    bad = C.strict_lookahead(T1.positions, B, P, w, n=40)
    print('strict look-ahead (50 cuts): %s' % ('OK' if not bad else 'FAILED ' + str(bad)))

    print('\nsensitivity n_fast x n_slow (SR d0 / 2-bar / 2x cost, DD):')
    for nf in (10, 20, 40):
        cells = []
        for ns in (50, 100, 200):
            q = dict(P, n_fast=nf, n_slow=ns); s, _, _, r = line(q)
            cells.append('%3d: %.2f/%.2f/%.2f %5.1f%%' % (ns, r[0], r[2], r[3], 100 * s['max_dd']))
        print('  n_fast %-3d ' % nf + ' | '.join(cells))
    print('\nsensitivity t_in x t_out (SR d0 / 2-bar / 2x cost):')
    for ti in (1400, 1430, 1445):
        cells = []
        for to in (915, 945, 1015):
            q = dict(P, t_in=ti, t_out=to); s, _, _, r = line(q)
            cells.append('%4d: %.2f/%.2f/%.2f' % (to, r[0], r[2], r[3]))
        print('  t_in %d  ' % ti + ' | '.join(cells))

    # synthetic edge cases: a 3-bar evening session, a missing 14:30 bar, a day with only morning bars
    e = B.iloc[-25 * 130:].copy()
    d0 = e.index.normalize().unique()
    drop = (e.index.normalize() == d0[-5]) & (e.index.strftime('%H:%M') == '14:30')
    morning = (e.index.normalize() == d0[-3]) & (e.index.hour >= 12)
    e = e[~drop & ~morning]
    ev = pd.DataFrame({'open': e.close.iloc[-1], 'high': e.close.iloc[-1], 'low': e.close.iloc[-1], 'close': e.close.iloc[-1]},
                      index=pd.DatetimeIndex([d0[-1] + pd.Timedelta(days=1, hours=18, minutes=15 * k) for k in range(3)]))
    e = pd.concat([e, ev])
    pe = T1.positions(e, P)
    print('\nedge cases: n=%d, values %s, NaN %d, muhurat-day positions %s' % (len(pe), sorted(pe.unique()), pe.isna().sum(), pe.iloc[-3:].tolist()))
