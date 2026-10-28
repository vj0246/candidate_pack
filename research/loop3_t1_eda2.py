"""Loop 3 EDA, causal version: decide at the 09:15 bar close using only the trend at that moment.
Hold-through benefit per day = stretch return (09:30 open -> 14:45 open) + 5 bp if the 14:30 check re-enters."""
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np
import pandas as pd
from research import common as C
from research.scorecard import load

m = load('task1.py'); P = m.PARAMS; B = C.t1_bars('full')
w = C.H.task1_positions(m, B, P)
day = B.index.normalize(); hhmm = B.index.hour * 100 + B.index.minute
up = (B.close.to_numpy() > m._sma_of_completed_days(B, P['n_fast'])) & (B.close.to_numpy() > m._sma_of_completed_days(B, P['n_slow']))
up = pd.Series(up, index=B.index)
first = lambda mask, s: s[mask].groupby(day[mask]).first()
held_into = first(hhmm == 915, w.shift(1).fillna(0))                  # position held over the night into day d
up915 = first(hhmm == 915, up); reent = first(hhmm == 1430, w)
seg = first(hhmm == 1445, B.open) / first(hhmm == 930, B.open) - 1
df = pd.DataFrame({'held': held_into, 'up915': up915, 'reent': reent, 'seg': seg}).dropna()
cand = df[(df.held == 1) & df.up915.astype(bool)].copy()
cand['benefit_bp'] = 1e4 * cand.seg + 5.0 * cand.reent
print('days held into with trend still up at 09:15: %d; re-entered at 14:30: %.0f%%' % (len(cand), 100 * cand.reent.mean()))
print('stretch mean %.2f bp (t %.2f); mean benefit of holding through %.2f bp (t %.2f)' % (
    1e4 * cand.seg.mean(), cand.seg.mean() / cand.seg.std() * np.sqrt(len(cand)), cand.benefit_bp.mean(),
    cand.benefit_bp.mean() / cand.benefit_bp.std() * np.sqrt(len(cand))))
print('by year benefit bp:', {y: round(v, 1) for y, v in cand.groupby(cand.index.year).benefit_bp.mean().items()})
print('added daytime variance: stretch sd %.1f bp vs per-night trade sd ~45 bp' % (1e4 * cand.seg.std()))
