"""Loop 4 verification: (1) random-selection null for Task 2 (same regime, stops, liquidity filter and sizing; stocks
picked at random), (2) 20-day block-bootstrap 90% intervals for the Sharpe of both tasks."""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from research import common as C
from research.scorecard import _t2_job, load, sr

SEEDS = 24


def block_boot(d, n=4000, block=20, seed=0):
    d = np.asarray(d); T = len(d); rng = np.random.default_rng(seed); out = np.empty(n)
    for i in range(n):
        starts = rng.integers(0, T, T // block + 1)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:T] % T
        x = d[idx]; out[i] = x.mean() / x.std() * np.sqrt(252)
    return np.percentile(out, [5, 50, 95]), float((out > 0).mean())


if __name__ == '__main__':
    jobs = []
    for name, path, base in (('L2', 'research/variants/t2_null.py', load('task2.py').PARAMS),
                             ('L0', 'research/variants/t2_L0_null.py', load('research/variants/t2_L0.py').PARAMS)):
        for mode in ('all', 'pos'):
            for sd in range(SEEDS):
                jobs.append(((name, mode), (path, dict(base, null_seed=sd, null_mode=mode), None, 0, 1.0)))
    with ProcessPoolExecutor(10) as ex:
        res = list(ex.map(_t2_job, [j[1] for j in jobs]))
    actual = {'L2': 1.8947, 'L0': 1.9793}
    df = pd.DataFrame([{'v': k[0], 'mode': k[1], 'sharpe': r['sharpe'], 'dd': r['max_dd'], 'cagr': r['cagr']} for (k, _), r in zip(jobs, res)])
    for (v, mode), g in df.groupby(['v', 'mode']):
        print('%s random picks (%s): Sharpe median %.2f [5%%-95%%: %.2f to %.2f], DD median %.1f%%, CAGR median %.1f%% | actual %.2f beats %d/%d' % (
            v, 'all liquid names' if mode == 'all' else 'positive 63d return', g.sharpe.median(), g.sharpe.quantile(.05), g.sharpe.quantile(.95),
            100 * g.dd.median(), 100 * g.cagr.median(), actual[v], (g.sharpe < actual[v]).sum(), len(g)))
    t1 = load('task1.py'); B = C.t1_bars('full')
    d1 = C.t1_run(t1.positions, t1.PARAMS, 'full', bars=B)[1]['daily']
    eq2 = C.H.task2_backtest(load('task2.py'), C.t2_data('full'), load('task2.py').PARAMS, C.H.T2_START, None)['eq']
    eq0 = C.H.task2_backtest(load('research/variants/t2_L0.py'), C.t2_data('full'), load('research/variants/t2_L0.py').PARAMS, C.H.T2_START, None)['eq']
    for nm, d in (('Task 1', d1), ('Task 2 L2', eq2.pct_change().dropna()), ('Task 2 L0', eq0.pct_change().dropna())):
        (lo, mid, hi), p = block_boot(d)
        print('%-10s Sharpe %.2f, block-bootstrap 90%% interval %.2f to %.2f (P(Sharpe>0) %.3f), %d days' % (nm, sr(d), lo, hi, p, len(d)))
