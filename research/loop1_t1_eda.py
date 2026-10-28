"""Loop 1 EDA: Task 1 per-night trade return by trailing realised volatility at entry (all data in-sample)."""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np
import pandas as pd
from research import common as C
from research.scorecard import load

m = load('task1.py'); B = C.t1_bars('full')
s, res, w = C.t1_run(m.positions, m.PARAMS, 'full', bars=B)
tr = pd.DataFrame(res['trades'], columns=['t', 'ret']); tr['day'] = tr.t.dt.normalize()
dc = B.close.groupby(B.index.normalize()).last()
vol = np.log(dc).diff().rolling(20).std().shift(1) * np.sqrt(252)      # known before the entry day
tr['vol'] = tr.day.map(vol)
tr['q'] = pd.qcut(tr.vol, 3, labels=['low', 'mid', 'high'])
print('per-night net trade return (bp) by trailing 20d vol tercile at entry')
g = tr.groupby('q', observed=True).agg(n=('ret', 'size'), vol=('vol', 'mean'), mean=('ret', 'mean'), sd=('ret', 'std'))
g['mean'] *= 1e4; g['sd'] *= 1e4; g['t'] = g['mean'] / g['sd'] * np.sqrt(g.n); g['vol'] *= 100
print(g.round(2))
print('\nby year x tercile, mean bp (n):')
print(tr.assign(y=tr.day.dt.year).pivot_table(index='y', columns='q', values='ret', aggfunc=lambda x: '%+.1f (%d)' % (1e4 * x.mean(), len(x)), observed=True))
for thr in (0.10, 0.12, 0.14, 0.16):
    k = tr[tr.vol >= thr]
    print('vol >= %.0f%%: nights/yr %.0f mean %+.1f bp t %.1f | below: mean %+.1f bp' % (100 * thr, len(k) / 4.83, 1e4 * k.ret.mean(), k.ret.mean() / k.ret.std() * np.sqrt(len(k)), 1e4 * tr[tr.vol < thr].ret.mean()))
