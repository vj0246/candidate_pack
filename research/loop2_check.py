"""Loop 2 check: per random half-universe and per year, L0 (task2.py) vs candidate. Is the candidate's weaker first
window real, or was L0's first window inflated by being designed there?"""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from research import common as C
from research.scorecard import load, sr

PATHS = {'L0': 'task2.py', 'cand': 'research/variants/t2_L1c_invvol.py'}


def job(args):
    name, seed = args
    D = C.t2_data('full'); cols = list(D['close'].columns)
    if seed is not None:
        cols = sorted(np.random.default_rng(1000 + seed).choice(cols, len(cols) // 2, replace=False).tolist())
        D = {k: (v if k == 'nifty' else v[cols]) for k, v in D.items()}
    res = C.H.task2_backtest(load(PATHS[name]), D, load(PATHS[name]).PARAMS, C.H.T2_START, None)
    d = res['eq'].pct_change().dropna()
    return name, seed, {str(y): sr(g) for y, g in d.groupby(d.index.year)}, sr(d[d.index <= '2023-09-30']), sr(d[d.index > '2023-09-30'])


if __name__ == '__main__':
    jobs = [(n, s) for n in PATHS for s in [None] + list(range(8))]
    with ProcessPoolExecutor(10) as ex:
        R = list(ex.map(job, jobs))
    rows = pd.DataFrame([{'v': n, 'seed': 'full' if s is None else s, 'y2022': y.get('2022'), 'y2023': y.get('2023'), 'y2024': y.get('2024'), 'h1': a, 'h2': b} for n, s, y, a, b in R])
    print(rows.round(2).to_string(index=False))
    h = rows[rows.seed != 'full']
    print('\nmedian over 8 random halves:'); print(h.groupby('v')[['y2022', 'y2023', 'y2024', 'h1', 'h2']].median().round(2))
    piv = h.pivot(index='seed', columns='v', values='h1')
    print('\nh1: candidate beats L0 in %d of 8 halves' % (piv['cand'] > piv['L0']).sum())
    piv = h.pivot(index='seed', columns='v', values='y2022')
    print('2022: candidate beats L0 in %d of 8 halves' % (piv['cand'] > piv['L0']).sum())
