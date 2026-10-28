"""Loop 5 EDA: does the morning (09:30 open -> 11:30 open) predict the afternoon (11:30 open -> 14:45 open)?
All data in-sample (holdout already spent); a candidate must still pass the walk-forward scorecard."""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np
import pandas as pd
from research import common as C

B = C.t1_bars('full'); day = B.index.normalize(); hhmm = B.index.hour * 100 + B.index.minute
op = lambda t: B.open[hhmm == t].groupby(day[hhmm == t]).first()
o930, o1130, o1445 = op(930), op(1130), op(1445)
df = pd.DataFrame({'A': o1130 / o930 - 1, 'Bx': o1445 / o1130 - 1}).dropna()
dc = B.close.groupby(day).last(); df['up'] = (dc > dc.rolling(20).mean()).shift(1).reindex(df.index)
t = lambda x: x.mean() / x.std() * np.sqrt(len(x))
print('days %d, corr(A, B) %+.3f, rank corr %+.3f' % (len(df), df.A.corr(df.Bx), df.A.rank().corr(df.Bx.rank())))
print('by year corr:', {y: round(g.A.corr(g.Bx), 3) for y, g in df.groupby(df.index.year)})
df['q'] = pd.qcut(df.A, 5, labels=False)
print('afternoon mean bp by morning quintile:', {int(q): '%+.1f (t %+.1f)' % (1e4 * g.Bx.mean(), t(g.Bx)) for q, g in df.groupby('q')})
sig = np.sign(df.A); pnl = sig * df.Bx - 0.0005
print('trade sign(A) every day: mean %+.2f bp/day (t %+.2f), hit %.2f' % (1e4 * pnl.mean(), t(pnl), (pnl > 0).mean()))
for thr in (0.003, 0.005):
    m = df.A.abs() > thr; p = (np.sign(df.A) * df.Bx - 0.0005)[m]
    print('  |A| > %.1f%%: days/yr %.0f, mean %+.2f bp (t %+.2f), by year %s' % (100 * thr, m.sum() / 4.83, 1e4 * p.mean(), t(p),
          {y: round(1e4 * g.mean(), 1) for y, g in p.groupby(p.index.year)}))
for st, g in df.groupby('up'):
    print('trend up=%s: corr %+.3f, afternoon mean %+.2f bp (t %+.2f)' % (st, g.A.corr(g.Bx), 1e4 * g.Bx.mean(), t(g.Bx)))
