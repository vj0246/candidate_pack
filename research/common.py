"""Shared research utilities. Imports the harness read-only and enforces the locked holdout.

Splits
  Task 1: dev = bars up to T1_DEV_END. holdout = after T1_DEV_END to end of file (locked).
  Task 2: dev = days up to T2_DEV_END, symbol half 'A'. valB = half 'B' on dev dates (cross-sectional validation).
          holdout = after T2_DEV_END to end of file, all symbols (locked).
Locked splits raise unless the environment variable HOLDOUT_UNLOCK=1 is set (done once, at the end).
"""
import os
import sys
import types
import zlib

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import harness_public as H  # noqa: E402  (read-only use)

DATA = os.path.join(ROOT, 'data')
CACHE = os.path.join(ROOT, 'research', 'cache')
T1_DEV_END = '2020-12-31'
T2_DEV_END = '2023-09-30'
T1_BARS = os.path.join(DATA, 'nifty50_15min_train_2017-04-03_2022-01-31.csv')
T1_EXP = os.path.join(DATA, 'nifty_monthly_expiries_2017-01_2022-01.csv')
T2_STOCKS = os.path.join(DATA, 'stocks_daily_train_2021-04-26_2024-06-30.csv')
T2_NIFTY = os.path.join(DATA, 'nifty50_daily_2021-04-26_2024-06-30.csv')


def _guard(split):
    if split not in ('dev', 'valB', 'holdout', 'full'):
        raise ValueError('split must be dev / valB / holdout / full')
    if split in ('holdout', 'full') and os.environ.get('HOLDOUT_UNLOCK') != '1':
        raise PermissionError('holdout is locked; set HOLDOUT_UNLOCK=1 only for the final evaluation')


# ----------------------------------------------------------------------------------------------- task 1
def t1_bars(split='dev'):
    _guard(split)
    if split == 'valB':
        raise ValueError('valB is a Task 2 split')
    b = H.load_bars(T1_BARS)
    return b.loc[:T1_DEV_END] if split == 'dev' else b


def t1_expiries():
    return H.load_expiries(T1_EXP)


def as_module(fn):
    return types.SimpleNamespace(positions=fn)


def t1_run(fn, params, split='dev', delay=0, cost_mult=1.0, bars=None, want=None, start=None, end=None):
    """Backtest a positions() function. delay = extra bars between decision and fill (0 = harness default).
    Holdout stats cover the holdout window only, with earlier bars available for indicator history.
    Returns (stats, result, want)."""
    bars = t1_bars(split) if bars is None else bars
    if want is None:
        want = H.task1_positions(as_module(fn), bars, params)
    w = want.shift(delay).fillna(0.0) if delay else want
    res = H.task1_backtest(bars, w.values, t1_expiries(), cost=H.T1_COST * cost_mult)
    if split == 'holdout' and start is None:
        start = pd.Timestamp(T1_DEV_END) + pd.Timedelta(days=1)
    s, _ = H.task1_stats(res, start=start, end=end)
    return s, res, want


def strict_lookahead(fn, bars, params, full, n=40, seed=0):
    """Stronger than the harness check: n random cut points plus cuts at first and last bars of random days, comparing
    the whole position prefix (a last-value check misses leaks that rarely flip a thresholded signal)."""
    rng = np.random.default_rng(seed)
    day = bars.index.normalize()
    first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    last = np.r_[first[1:] - 1, len(bars) - 1]
    lo = H.T1_WARMUP + 50
    cand = np.r_[rng.integers(lo, len(bars) - 1, n), rng.choice(first[first > lo], 5), rng.choice(last[last > lo], 5)]
    bad = []
    for k in sorted(set(int(x) for x in cand)):
        p = H.task1_positions(as_module(fn), bars.iloc[:k + 1], params)
        if not np.array_equal(p.to_numpy(), full.to_numpy()[:k + 1]):   # whole prefix, not just the last value
            bad.append(str(bars.index[k]))
    return bad


# ----------------------------------------------------------------------------------------------- task 2
def half_of(sym):
    return 'A' if zlib.crc32(sym.encode()) % 2 == 0 else 'B'


def t2_all():
    os.makedirs(CACHE, exist_ok=True)
    pk = os.path.join(CACHE, 't2_D.pkl')
    if os.path.exists(pk):
        return pd.read_pickle(pk)
    D = H.load_stocks([T2_STOCKS], [T2_NIFTY])
    pd.to_pickle(D, pk)
    return D


def t2_data(split='dev'):
    """dev = half A up to T2_DEV_END; valB = half B up to T2_DEV_END; holdout/full = all symbols, all dates."""
    _guard(split)
    D = t2_all()
    if split in ('holdout', 'full'):
        return D
    keep = [s for s in D['close'].columns if half_of(s) == ('A' if split == 'dev' else 'B')]
    return {k: (v.loc[:T2_DEV_END] if k == 'nifty' else v.loc[:T2_DEV_END, keep]) for k, v in D.items()}


def t2_run(mod, params, split='dev', cost_mult=1.0, D=None, start=None, end=None):
    D = t2_data(split) if D is None else D
    res = H.task2_backtest(mod, D, params, H.T2_START, None, cost=H.T2_COST * cost_mult)
    if split == 'holdout' and start is None:
        start = pd.Timestamp(T2_DEV_END) + pd.Timedelta(days=1)
    s, _ = H.task2_stats(res, start=start, end=end)
    return s, res


PCT = ('cagr', 'max_dd', 'time_in_market', 'total_return', 'win_rate', 'avg_trade')


def fmt(s, keys=('cagr', 'max_dd', 'sharpe', 'calmar', 'trades', 'time_in_market', 'turnover_per_yr')):
    out = []
    for k in keys:
        if k in s:
            v = s[k]
            out.append('%s=%.2f%%' % (k, 100 * v) if k in PCT else ('%s=%d' % (k, v) if k == 'trades' else '%s=%.2f' % (k, v)))
    return '  '.join(out)
