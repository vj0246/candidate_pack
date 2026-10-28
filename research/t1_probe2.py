"""Task 1 probe 2 (dev): lookback plateau check for channel/SMA long-only, multi-horizon ensemble, and where the
P&L of a long-only trend position comes from (overnight gap vs first bar vs rest of day)."""
import numpy as np
import pandas as pd

from research import common as C
from research.t1_probe import B, YRS, donchian, sma_trend


def ensemble(bars, p):
    """Long when at least `k` of the horizon votes are up. Vote h: close above its h-bar SMA."""
    c = bars.close
    votes = sum((c > c.rolling(h, min_periods=h).mean()).astype(float) for h in p['hs'])
    return (votes >= p['k']).astype(float)


def row(fn, p):
    s0, res, w = C.t1_run(fn, p, 'dev', bars=B)
    sr = [C.t1_run(fn, p, 'dev', bars=B, want=w, delay=d)[0]['sharpe'] for d in (1, 2)]
    s2 = C.t1_run(fn, p, 'dev', bars=B, want=w, cost_mult=2)[0]['sharpe']
    yr = ' '.join('%+5.1f' % (100 * v) for v in s0['yearly'].values())
    return '%+5.2f | %+5.2f | %+5.2f | %+5.2f | %5.1f%% | %6.1f%% | %4.0f | %3.0f%% | %s' % (
        s0['sharpe'], sr[0], sr[1], s2, 100 * s0['cagr'], 100 * s0['max_dd'], s0['trades'] / YRS, 100 * s0['time_in_market'], yr), res


print('cols: SR d0 | d1 | d2 | 2x | CAGR | DD | trades/yr | in-mkt | yearly')
print('\nDonchian long-only lookback plateau (bars):')
for n in (40, 60, 75, 90, 100, 110, 125, 150, 175, 200, 250, 300):
    print('  n=%-4d %s' % (n, row(donchian, {'n': n})[0]))
print('\nSMA long-only lookback plateau (days x 25 bars):')
for n in (3, 5, 8, 10, 15, 20, 30):
    print('  n=%-4d %s' % (n, row(sma_trend, {'n': n})[0]))
print('\nEnsemble long-only, horizons 25..800 bars (1..32 days), k of 6 votes:')
HS = (25, 50, 100, 200, 400, 800)
for k in (2, 3, 4, 5, 6):
    print('  k=%d    %s' % (k, row(ensemble, {'hs': HS, 'k': k})[0]))

# P&L decomposition for Donchian-100 long-only: overnight gap vs 09:15 bar vs rest of day, per position-day
_, res = row(donchian, {'n': 100})
pos = res['pos']; o, c = B.open.values, B.close.values
prev = np.r_[0.0, pos.values[:-1]]; pc = np.r_[c[0], c[:-1]]
first = np.r_[True, B.index.normalize()[1:] != B.index.normalize()[:-1]]
gap = np.where(first, prev * (o / pc - 1), 0.0)
inbar = pos.values * (c / o - 1)
is915 = B.index.strftime('%H:%M') == '09:15'
cost = np.abs(pos.values - prev) * 0.00025
print('\nDonchian-100 long-only P&L split (sum of bar contributions, %% of capital over dev):')
print('  overnight gaps %+.1f%% | 09:15 bars %+.1f%% | other intraday bars %+.1f%% | costs -%.1f%% | gross-in-bar intraday avg %+.2f bp/day held' % (
    100 * gap.sum(), 100 * inbar[is915].sum(), 100 * inbar[~is915].sum(), 100 * cost.sum(),
    1e4 * inbar.sum() / max((pos.values * first).sum(), 1)))
