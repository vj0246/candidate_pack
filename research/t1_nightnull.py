"""Fair null for a Task 1 night filter: keep a random subset of the submitted strategy's nights, the same number as the
filter keeps, and compare Sharpe. Tests whether the filter picks better nights or merely trades less."""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
import json
import sys
import numpy as np
import pandas as pd
from research import common as C
from research.scorecard import load, sr

if __name__ == '__main__':
    B = C.t1_bars('full'); ex = C.t1_expiries()
    base = load('task1.py'); filt = load(sys.argv[1] if len(sys.argv) > 1 else 'research/variants/t1_L7a_dayup.py')
    wb = C.H.task1_positions(C.as_module(base.positions), B, base.PARAMS).to_numpy()
    wf = C.H.task1_positions(C.as_module(filt.positions), B, filt.PARAMS).to_numpy()
    starts = np.flatnonzero((wb != 0) & (np.r_[0, wb[:-1]] == 0)); ends = np.r_[np.flatnonzero((wb == 0) & (np.r_[0, wb[:-1]] != 0)), len(wb)]
    runs = [(a, ends[ends > a][0]) for a in starts]
    kept = sum(1 for a, b in runs if wf[a:b].any())
    rng = np.random.default_rng(0); sh = []
    periods = {'dev 2017-20': ('2000', '2020-12-31'), 'holdout 2021+': ('2021-01-01', '2100'), 'all': ('2000', '2100')}
    act = C.H.task1_backtest(B, wf, ex)['daily']
    res_null = {k: [] for k in periods}
    for i in range(300):
        w = np.zeros_like(wb)
        for j in rng.choice(len(runs), kept, replace=False):
            a, b = runs[j]; w[a:b] = wb[a:b]
        d = C.H.task1_backtest(B, w, ex)['daily']
        for k, (lo, hi) in periods.items():
            res_null[k].append(sr(d.loc[lo:hi]))
    out = {'nights_base': len(runs), 'nights_kept': kept}
    for k, (lo, hi) in periods.items():
        a = sr(act.loc[lo:hi]); n = np.array(res_null[k])
        out[k] = {'actual': a, 'null_median': float(np.median(n)), 'null_p95': float(np.percentile(n, 95)), 'beats': float((n < a).mean())}
        print('%-14s filter %.2f | random same-size subsets: median %.2f, 95th pct %.2f | filter beats %.1f%%' % (k, a, np.median(n), np.percentile(n, 95), 100 * (n < a).mean()))
    print('nights: base %d, kept by filter %d' % (len(runs), kept))
    json.dump(out, open(os.path.join(C.ROOT, 'research', 'out', 't1_nightnull.json'), 'w'), indent=1)
