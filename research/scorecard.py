"""Out-of-sample-proxy scorecard. After the holdout unlock every training bar is in-sample, so a change is judged
on how it generalises, not on its full-window Sharpe:

Task 1  walk-forward: each year, pick the best config among (centre + one-step neighbours) using only earlier
        years, then score the next year; neighbourhood mean/min Sharpe; per-year Sharpe; delay and 2x-cost stress.
Task 2  8 random half-universes (seeded); 5 rebalance-weekday offsets; the two time halves; one-step
        neighbourhood; 2x costs; universe of names already liquid at the window start (survivorship-robust).

Usage: python -m research.scorecard t1 task1.py [name]   |   python -m research.scorecard t2 task2.py [name]
Variants may define NEIGHBORS = {param: [alternative values]} to override the default neighbourhood."""
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

os.environ['HOLDOUT_UNLOCK'] = '1'
from research import common as C  # noqa: E402

OUT = os.path.join(C.ROOT, 'research', 'out')
T1_NEIGH = {'n_fast': [10, 40], 'n_slow': [50, 200], 't_in': [1400], 't_out': [945]}
T2_NEIGH = {'n_pos': [12], 'horizons': [(42, 126, 189), (84, 126, 189)], 'hold_rank': [20, 45],
            'regime_days': [75, 125], 'trail_stop': [0.12, 0.20]}
H1_END = '2023-09-30'


def load(path):
    path = path if os.path.isabs(path) else os.path.join(C.ROOT, path)
    spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0] + '_sc', path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def sr(d):
    d = pd.Series(d).dropna()
    return float(d.mean() / d.std() * np.sqrt(252)) if len(d) > 2 and d.std() > 0 else 0.0


def neighbours(center, spec):
    out = [dict(center)]
    for k, vals in spec.items():
        for v in vals:
            if k in center and v != center[k]:
                out.append(dict(center, **{k: v}))
    return out


# ----------------------------------------------------------------------------------------------- task 1
def task1(path):
    m = load(path); P = dict(m.PARAMS); B = C.t1_bars('full')
    spec = getattr(m, 'NEIGHBORS', T1_NEIGH)
    s, res, w = C.t1_run(m.positions, P, 'full', bars=B)
    out = {'sharpe': s['sharpe'], 'cagr': s['cagr'], 'max_dd': s['max_dd'], 'trades_yr': s['trades'] / s['years']}
    for nm, kw in (('delay1', dict(delay=1)), ('delay2', dict(delay=2)), ('cost2x', dict(cost_mult=2))):
        out[nm] = C.t1_run(m.positions, P, 'full', bars=B, want=w, **kw)[0]['sharpe']
    d = res['daily']
    ys = {str(y): sr(g) for y, g in d.groupby(d.index.year) if len(g) > 60}
    out['year_sharpe'] = ys; out['year_min'] = min(ys.values()); out['year_median'] = float(np.median(list(ys.values())))
    cfgs = neighbours(P, spec)
    daily = [C.t1_run(m.positions, q, 'full', bars=B)[1]['daily'] for q in cfgs]
    nsr = [sr(x) for x in daily]
    out['neigh_mean'], out['neigh_min'], out['neigh_n'] = float(np.mean(nsr)), float(np.min(nsr)), len(nsr)
    years = sorted(set(d.index.year))[1:]
    wf, fixed = [], []
    for y in years:
        prior = [sr(x[x.index.year < y]) for x in daily]
        best = int(np.argmax(prior))
        wf.append(daily[best][daily[best].index.year == y]); fixed.append(d[d.index.year == y])
    out['wf_oos'] = sr(pd.concat(wf)); out['fixed_oos'] = sr(pd.concat(fixed))
    return out


# ----------------------------------------------------------------------------------------------- task 2
_D = None


def _t2_job(args):
    global _D
    path, params, cols, offset, cost_mult = args
    if _D is None:
        _D = C.t2_data('full')
    D = _D if cols is None else {k: (v if k == 'nifty' else v[cols]) for k, v in _D.items()}
    m = load(path)
    if offset:
        orig = m._is_rebalance_day
        m._is_rebalance_day = lambda idx, freq, k=offset: len(idx) >= k + 2 and orig(idx[:len(idx) - k], freq)
    res = C.H.task2_backtest(m, D, params, C.H.T2_START, None, cost=C.H.T2_COST * cost_mult)
    eq = res['eq']; d = eq.pct_change().dropna()
    h1, h2 = d[d.index <= H1_END], d[d.index > H1_END]
    T = res['trades']
    return {'sharpe': sr(d), 'max_dd': float((eq / eq.cummax() - 1).min()), 'cagr': float((eq.iloc[-1] / eq.iloc[0]) ** (252 / len(d)) - 1),
            'h1': sr(h1), 'h2': sr(h2), 'trades_yr': len(T) / (len(d) / 252)}


def task2(path, workers=10):
    m = load(path); P = dict(m.PARAMS)
    spec = getattr(m, 'NEIGHBORS', T2_NEIGH)
    D = C.t2_data('full'); cols = list(D['close'].columns)
    c, v = D['close'], D['volume']; i = c.index.searchsorted(pd.Timestamp('2022-03-01')) - 1
    tv = (c * v).iloc[i - 59:i + 1]; early = list(tv.columns[(tv.median() >= 1e8) & (tv.count() >= 40)])
    jobs = {'base': (path, P, None, 0, 1.0), 'cost2x': (path, P, None, 0, 2.0), 'early': (path, P, early, 0, 1.0)}
    for k in range(1, 5):
        jobs['off%d' % k] = (path, P, None, k, 1.0)
    for sd in range(8):
        rng = np.random.default_rng(1000 + sd)
        jobs['half%d' % sd] = (path, P, sorted(rng.choice(cols, len(cols) // 2, replace=False).tolist()), 0, 1.0)
    for j, q in enumerate(neighbours(P, spec)[1:]):
        jobs['nb%d' % j] = (path, q, None, 0, 1.0)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        R = dict(zip(jobs, ex.map(_t2_job, jobs.values())))
    b = R['base']
    halves = [R['half%d' % s] for s in range(8)]
    offs = [b] + [R['off%d' % k] for k in range(1, 5)]
    nbs = [b] + [R[k] for k in R if k.startswith('nb')]
    return {'sharpe': b['sharpe'], 'cagr': b['cagr'], 'max_dd': b['max_dd'], 'trades_yr': b['trades_yr'],
            'h1': b['h1'], 'h2': b['h2'], 'cost2x': R['cost2x']['sharpe'], 'early': R['early']['sharpe'],
            'halves_median': float(np.median([x['sharpe'] for x in halves])), 'halves_min': float(min(x['sharpe'] for x in halves)),
            'halves_worst_dd': float(min(x['max_dd'] for x in halves)),
            'offset_mean': float(np.mean([x['sharpe'] for x in offs])), 'offset_min': float(min(x['sharpe'] for x in offs)),
            'neigh_mean': float(np.mean([x['sharpe'] for x in nbs])), 'neigh_min': float(min(x['sharpe'] for x in nbs)),
            'neigh_worst_dd': float(min(x['max_dd'] for x in nbs)), 'neigh_n': len(nbs)}


def show(task, name, r):
    keys = (['sharpe', 'wf_oos', 'fixed_oos', 'neigh_mean', 'neigh_min', 'year_min', 'year_median', 'delay1', 'delay2', 'cost2x', 'max_dd', 'cagr', 'trades_yr']
            if task == 't1' else
            ['sharpe', 'halves_median', 'halves_min', 'offset_mean', 'offset_min', 'neigh_mean', 'neigh_min', 'h1', 'h2', 'cost2x', 'early',
             'max_dd', 'halves_worst_dd', 'neigh_worst_dd', 'cagr', 'trades_yr'])
    print('%s %s: ' % (task, name) + '  '.join('%s=%s' % (k, ('%.1f%%' % (100 * r[k])) if k in ('max_dd', 'cagr', 'halves_worst_dd', 'neigh_worst_dd') else '%.2f' % r[k]) for k in keys))


if __name__ == '__main__':
    task, path = sys.argv[1], sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else os.path.splitext(os.path.basename(path))[0]
    t = time.time()
    r = task1(path) if task == 't1' else task2(path)
    r['seconds'] = round(time.time() - t, 1)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'scorecard_%s_%s.json' % (task, name)), 'w') as f:
        json.dump(r, f, indent=1)
    show(task, name, r)
    print('(%.0fs)' % r['seconds'])
