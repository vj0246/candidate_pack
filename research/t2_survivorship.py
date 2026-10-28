"""Survivorship probe (dev splits): re-run task2.py on the subset of names already listed and liquid at the start of
the evaluation window. Names that only listed or became liquid later are, by construction of an Oct-2026 liquid
universe, future successes; dropping them bounds part of the bias. Dead names cannot be added back (no data)."""
import numpy as np
import pandas as pd

from research import common as C
from research.t2_candidate import T2, DATA

P = dict(T2.PARAMS)
start = pd.Timestamp('2022-03-01')
for sp in ('dev', 'valB'):
    D = DATA[sp]; c, v = D['close'], D['volume']
    i = c.index.searchsorted(start) - 1
    tv = (c * v).iloc[i - 59:i + 1]
    early = tv.columns[(tv.median() >= 1e8) & (tv.count() >= 40)]
    Ds = {k: (x if k == 'nifty' else x[early]) for k, x in D.items()}
    s_all, _ = C.t2_run(T2, P, sp, D=D)
    s_e, res = C.t2_run(T2, P, sp, D=Ds)
    print('[%s] all %d names: SR %.2f CAGR %.1f%% DD %.1f%% | liquid-at-start %d names: SR %.2f CAGR %.1f%% DD %.1f%%' % (
        sp, c.shape[1], s_all['sharpe'], 100 * s_all['cagr'], 100 * s_all['max_dd'], len(early), s_e['sharpe'], 100 * s_e['cagr'], 100 * s_e['max_dd']))
