"""Audit A1: odd sessions with the trend filter ON (synthetic level 8% above the last close)."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
import harness_public as H
from research.audit.a1_t1 import load
B = H.load_bars(os.path.join(ROOT, 'data', 'nifty50_15min_train_2017-04-03_2022-01-31.csv'))
ex = H.load_expiries(os.path.join(ROOT, 'data', 'nifty_monthly_expiries_2017-01_2022-01.csv'))
m = load('task1.py'); P = dict(m.PARAMS)
lvl = B.close.iloc[-1] * 1.08
normal = ['%02d:%02d' % divmod(9 * 60 + 15 + 15 * i, 60) for i in range(25)]
def sess(date, times, drift=0.0005):
    idx = pd.DatetimeIndex([pd.Timestamp(date + ' ' + t) for t in times]); n = len(idx)
    c = lvl * (1 + drift * np.arange(1, n + 1)); o = np.r_[lvl, c[:-1]]
    return pd.DataFrame({'open': o, 'high': np.maximum(o, c) * 1.0002, 'low': np.minimum(o, c) * 0.9998, 'close': c}, index=idx)
days = [('2022-02-01', normal), ('2022-02-02', [t for t in normal if t != '14:30']), ('2022-02-03', ['13:45', '14:00', '14:15', '14:30']),
        ('2022-02-04', normal), ('2022-02-05', ['09:15', '09:30', '09:45', '11:30', '11:45', '12:00', '12:15']),
        ('2022-02-07', ['18:15', '18:30', '18:45', '19:00']), ('2022-02-08', normal), ('2022-02-09', ['15:15']), ('2022-02-10', normal)]
odd = pd.concat([sess(d, t) for d, t in days])
Bo = pd.concat([B, odd]); w = H.task1_positions(m, Bo, P)
print('history unchanged:', np.array_equal(w.to_numpy()[:len(B)], H.task1_positions(m, B, P).to_numpy()))
hh = Bo.index[len(B):]; ww = w.iloc[len(B):]; held = pd.Series(np.r_[w.iloc[len(B) - 1], ww.to_numpy()[:-1]], index=hh)
for t in hh:
    if ww[t] != 0 or held[t] != 0: print(t, 'want', ww[t], 'held', held[t])
