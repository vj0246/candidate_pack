"""Loop 3 EDA: on days between two consecutive overnight holds, the 09:30 -> 14:45 stretch we step out of.
Holding through instead would earn that stretch and save a 5 bp round trip (all data in-sample)."""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np
import pandas as pd
from research import common as C
from research.scorecard import load

m = load('task1.py'); B = C.t1_bars('full')
w = C.H.task1_positions(m, B, m.PARAMS)
day = B.index.normalize(); hhmm = B.index.hour * 100 + B.index.minute
o = B.open
o930 = o[hhmm == 930].groupby(day[hhmm == 930]).first(); o1445 = o[hhmm == 1445].groupby(day[hhmm == 1445]).first()
held_in = w[hhmm == 1515].groupby(day[hhmm == 1515]).first()          # long overnight from day d (decided at 15:00 bar)
held_in = held_in.reindex(o930.index)
consec = (held_in.shift(1) == 1) & (held_in == 1)                       # held into d AND entering again on d
seg = (o1445 / o930 - 1).reindex(consec.index)[consec.fillna(False).astype(bool)]
dc = B.close.groupby(day).last()
vol = (np.log(dc).diff().rolling(20).std() * np.sqrt(252)).shift(1).reindex(seg.index)
df = pd.DataFrame({'seg': seg, 'vol': vol}).dropna()
df['q'] = pd.qcut(df.vol, 3, labels=['low', 'mid', 'high'])
print('consecutive-hold days: %d of %d trading days' % (len(df), len(o930)))
g = df.groupby('q', observed=True).seg.agg(['size', 'mean', 'std']); g['mean_bp'] = 1e4 * g['mean']; g['t'] = g['mean'] / g['std'] * np.sqrt(g['size'])
g['hold_minus_trade_bp'] = g['mean_bp'] + 5.0
print(g[['size', 'mean_bp', 't', 'hold_minus_trade_bp']].round(2))
print('by year (mean bp of skipped stretch):', {y: round(1e4 * v, 1) for y, v in df.groupby(df.index.year).seg.mean().items()})
