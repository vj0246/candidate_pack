"""Audit A1: within the trend-gated nights of the previous version, net night return for up-day vs not-up-day, by year."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
import harness_public as H
from research.audit.a1_t1 import load
B = H.load_bars(os.path.join(ROOT, 'data', 'nifty50_15min_train_2017-04-03_2022-01-31.csv'))
ex = H.load_expiries(os.path.join(ROOT, 'data', 'nifty_monthly_expiries_2017-01_2022-01.csv'))
mp = load('research/variants/t1_prev_nodayup.py'); mc = load('task1.py')
wp = H.task1_positions(mp, B, dict(mp.PARAMS)); wc = H.task1_positions(mc, B, dict(mc.PARAMS))
rp = H.task1_backtest(B, wp.values, ex)
T = pd.DataFrame(rp['trades'], columns=['t', 'ret']); T['t'] = pd.to_datetime(T['t'])
entries_cur = set(pd.DatetimeIndex([t for t, _ in H.task1_backtest(B, wc.values, ex)['trades']]))
T['up'] = T.t.isin(entries_cur); T['y'] = T.t.dt.year
g = T.groupby(['y', 'up']).ret.agg(['mean', 'count', 'std'])
g['mean_bp'] = g['mean'] * 1e4; g['t'] = g['mean'] / g['std'] * np.sqrt(g['count'])
print(g[['mean_bp', 'count', 't']].round(2))
a, b = T[T.up].ret, T[~T.up].ret
print('all: up %.1f bp (n %d)  not-up %.1f bp (n %d)  diff t %.2f' % (a.mean()*1e4, len(a), b.mean()*1e4, len(b), (a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b))))
for lab, msk in [('2017-2019', T.y <= 2019), ('2020', T.y == 2020), ('2021+', T.y >= 2021)]:
    a, b = T[T.up & msk].ret, T[~T.up & msk].ret
    print(lab, 'up %.1f (n %d) not-up %.1f (n %d) diff t %.2f' % (a.mean()*1e4, len(a), b.mean()*1e4, len(b), (a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b))))
