"""Evaluate task2.py on dev half A and validation half B only (holdout locked): stats, 2x cost, yearly, trade
concentration, best year removed, artifact exposure, rebalance-weekday robustness and 3x3 sensitivity grids."""
import importlib.util
import os
import sys
import time

import numpy as np
import pandas as pd

from research import common as C

spec = importlib.util.spec_from_file_location('task2', os.path.join(C.ROOT, 'task2.py'))
T2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(T2)
DATA = {sp: C.t2_data(sp) for sp in ('dev', 'valB')}
ARTIFACTS = {'SPLPETRO', 'NMDC', 'ZEEL', 'ABFRL', 'STAR', 'INDIAGLYCO', 'ALLCARGO'}


def both(p, cost_mult=1.0):
    return {sp: C.t2_run(T2, p, sp, D=DATA[sp], cost_mult=cost_mult) for sp in ('dev', 'valB')}


def short(s):
    return 'SR %.2f CAGR %5.1f%% DD %6.1f%%' % (s['sharpe'], 100 * s['cagr'], 100 * s['max_dd'])


if __name__ == '__main__':
    P = dict(T2.PARAMS)
    t = time.time(); R = both(P); el = time.time() - t
    print('task2.py %s  (%.1fs for both halves)' % (P, el))
    for sp, (s, res) in R.items():
        T = res['trades']; eq = res['eq']; d = eq.pct_change().dropna()
        print('\n[%s] %s' % ('A dev' if sp == 'dev' else 'B valB', C.fmt(s, ('cagr', 'max_dd', 'sharpe', 'calmar', 'trades', 'win_rate', 'avg_trade', 'time_in_market', 'turnover_per_yr'))))
        print('  trades/yr %.0f, avg hold %.0f days, exits: %s' % (s['trades'] / s['years'], s['avg_hold_days'], T.why.value_counts().to_dict()))
        print('  yearly:', {k: '%.1f%%' % (100 * v) for k, v in s['yearly'].items()})
        pnl = T.ret * 0  # profit share of top 10 trades, in currency terms: (exit value - cost) per trade
        prof = (T.ret * (1.0 / P['n_pos']))
        top = prof.sort_values(ascending=False)
        print('  top-10 trades share of summed trade P&L: %.0f%%  (sum of all %.3f, top10 %.3f)' % (
            100 * top.iloc[:10].sum() / prof.sum(), prof.sum(), top.iloc[:10].sum()))
        yr = d.groupby(d.index.year).apply(lambda x: (1 + x).prod() - 1); best = yr.idxmax(); rest = d[d.index.year != best]
        print('  best year %d removed: Sharpe %.2f (all %.2f)' % (best, rest.mean() / rest.std() * np.sqrt(252), d.mean() / d.std() * np.sqrt(252)))
        hit = T[T.symbol.isin(ARTIFACTS)]
        print('  trades in artifact names: %s' % (hit[['symbol', 'entry_date', 'exit_date', 'ret']].to_dict('records') if len(hit) else 'none'))
    R2 = both(P, cost_mult=2.0)
    print('\n2x costs: A %s | B %s' % (short(R2['dev'][0]), short(R2['valB'][0])))

    # rebalance weekday robustness: rebalance on the k-th trading day of the week instead of the first
    orig = T2._is_rebalance_day
    for k in (1, 2):
        def shifted(idx, freq, k=k):
            if len(idx) < k + 2:
                return False
            return orig(idx[:len(idx) - k], freq)
        T2._is_rebalance_day = shifted
        Rk = both(P)
        print('rebalance %d trading day(s) later: A %s | B %s' % (k, short(Rk['dev'][0]), short(Rk['valB'][0])))
    T2._is_rebalance_day = orig

    if '--grid' in sys.argv:
        for (ka, va), (kb, vb) in ((('n_pos', (10, 12, 15)), ('trail_stop', (0.12, 0.15, 0.20))),
                                   (('regime_days', (50, 100, 150)), ('hold_rank', (20, 30, 45)))):
            print('\nsensitivity %s x %s  (Sharpe A/B, worse DD of the two halves)' % (ka, kb))
            for a in va:
                cells = []
                for b in vb:
                    r = both(dict(P, **{ka: a, kb: b}))
                    cells.append('%s=%-5s %.2f/%.2f %5.1f%%' % (kb, b, r['dev'][0]['sharpe'], r['valB'][0]['sharpe'],
                                                                100 * min(r['dev'][0]['max_dd'], r['valB'][0]['max_dd'])))
                print('  %s=%-4s ' % (ka, a) + ' | '.join(cells))
