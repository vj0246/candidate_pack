"""Task 2 EDA on dev split only (symbol half A, dates up to T2_DEV_END). Factor ICs use 2021 data only as
indicator history; forward returns start at the evaluation window."""
import numpy as np
import pandas as pd

from research import common as C

D = C.t2_data('dev')
c, o, v = D['close'], D['open'], D['volume']
n = D['nifty']['close']
start = pd.Timestamp('2022-03-01')
r = c.pct_change(fill_method=None)

print('== integrity (half A: %d symbols, %d days %s..%s)' % (c.shape[1], c.shape[0], c.index[0].date(), c.index[-1].date()))
first_px = c.apply(lambda s: s.first_valid_index())
print('listed after data start: %d symbols; listed after eval start: %d' % ((first_px > c.index[0]).sum(), (first_px > start).sum()))
gaps = c.notna() & c.shift(1).isna() & (c.expanding().count() > 1)
print('mid-history NaN gaps: %d' % int(gaps.sum().sum()))
big = r.stack(); big = big[big.abs() > 0.25]
print('|daily close-close| > 25%%: %d events' % len(big))
for (d, s), x in big.sort_values().items():
    print('   %s %-12s %+.1f%%' % (d.date(), s, 100 * x))
print('zero-volume stock-days: %d' % int((v == 0).sum().sum()))

turn = (c * v).rolling(60, min_periods=40).median()
liq = turn >= 1e8
print('\n== liquid (60d median traded value >= Rs 10 cr) count over time:')
for d in pd.date_range(start, c.index[-1], freq='QS'):
    i = c.index.searchsorted(d)
    print('   %s  %d of %d with price' % (c.index[i].date(), liq.iloc[i].sum(), c.iloc[i].notna().sum()))

print('\n== market: Nifty and equal-weight liquid universe, eval window up to dev end')
ew = r.where(liq.shift(1)).mean(axis=1).loc[start:]
nr = n.pct_change().loc[start:]
for nm, x in (('Nifty', nr), ('EW liquid', ew)):
    eq = (1 + x).cumprod()
    print('   %-10s total %+.1f%%  ann vol %.1f%%  Sharpe %.2f  maxDD %.1f%%' % (
        nm, 100 * (eq.iloc[-1] - 1), 100 * x.std() * np.sqrt(252), x.mean() / x.std() * np.sqrt(252), 100 * (eq / eq.cummax() - 1).min()))

# factors (all known at close t)
lr = np.log(c)
vol63 = r.rolling(63, min_periods=50).std()
F = {
    'R21': c / c.shift(21) - 1,
    'R63': c / c.shift(63) - 1,
    'R126': c / c.shift(126) - 1,
    'R189': c / c.shift(189) - 1,
    'R126 skip21': c.shift(21) / c.shift(126) - 1,
    'R126/vol': (c / c.shift(126) - 1) / (vol63 * np.sqrt(126)),
    'R63/vol': (c / c.shift(63) - 1) / (vol63 * np.sqrt(63)),
    'near 189d high': c / c.rolling(189, min_periods=150).max(),
    'low vol (-vol63)': -vol63,
    'reversal (-R5)': -(c / c.shift(5) - 1),
    'above 100d SMA %': c / c.rolling(100, min_periods=80).mean() - 1,
    'up-day share 126': (r > 0).rolling(126, min_periods=100).mean(),
}
fwd = c.shift(-21) / c - 1                                   # 21-day forward close-to-close (research only)
months = [c.index[c.index.searchsorted(d)] for d in pd.date_range(start, c.index[-1] - pd.Timedelta(days=35), freq='MS')]
print('\n== monthly cross-sectional tests, liquid names, %d month-starts. rank IC mean (t) | top-decile minus universe fwd 21d (t) | hit' % len(months))
for nm, f in F.items():
    ics, spr = [], []
    for d in months:
        x = f.loc[d]; y = fwd.loc[d]; m = liq.loc[d] & x.notna() & y.notna()
        if m.sum() < 30: continue
        ics.append(x[m].rank().corr(y[m].rank()))
        top = x[m] >= x[m].quantile(0.9)
        spr.append(y[m][top].mean() - y[m].mean())
    ics, spr = np.array(ics), np.array(spr)
    print('   %-18s IC %+.3f (%+.1f) | spread %+5.2f%% (%+.1f) | hit %.2f' % (
        nm, ics.mean(), ics.mean() / ics.std() * np.sqrt(len(ics)), 100 * spr.mean(), spr.mean() / spr.std() * np.sqrt(len(spr)), (spr > 0).mean()))
