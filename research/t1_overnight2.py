"""Task 1 overnight variants (dev): premium-alive filter, dual-SMA regime, and best-year-removed check."""
import numpy as np
import pandas as pd

from research import common as C
from research.t1_overnight import B, YRS, prev_day_sma


def night_ret(bars):
    """Per completed day d: return from the 14:45 open of day d-1 to the 09:30 open of day d (the overnight trade),
    known after the 09:30 open of day d; aligned to bars of day d+1 onward via shift to stay causal."""
    hhmm = bars.index.strftime('%H:%M'); day = bars.index.normalize()
    o = bars.open
    o_in = o[hhmm == '14:45'].groupby(day[hhmm == '14:45']).first()
    o_out = o[hhmm == '09:30'].groupby(day[hhmm == '09:30']).first()
    r = (o_out / o_in.shift(1).reindex(o_out.index) - 1)
    return r


def overnight_v(bars, p):
    hhmm = bars.index.strftime('%H:%M'); day = bars.index.normalize()
    ok = (bars.close > prev_day_sma(bars, p['n'])).values
    if p.get('n2'):
        ok &= (bars.close > prev_day_sma(bars, p['n2'])).values
    if p.get('m'):
        prem = night_ret(bars).rolling(p['m'], min_periods=p['m']).mean().shift(1)   # completed nights before day d
        prem = pd.Series(prem.reindex(day).values, index=bars.index).fillna(-1)
        ok &= (prem > 0).values
    is_in = hhmm == '14:30'; is_out = hhmm == '09:15'
    w = np.zeros(len(bars)); s = 0.0
    for i in range(len(bars)):
        if is_in[i]: s = 1.0 if ok[i] else 0.0
        elif is_out[i]: s = 0.0
        w[i] = s
    return pd.Series(w, index=bars.index)


def row(p, start=None, end=None):
    s0, res, w = C.t1_run(overnight_v, p, 'dev', bars=B)
    sr = [C.t1_run(overnight_v, p, 'dev', bars=B, want=w, delay=d)[0]['sharpe'] for d in (1, 2)]
    s2 = C.t1_run(overnight_v, p, 'dev', bars=B, want=w, cost_mult=2)[0]['sharpe']
    yr = ' '.join('%+5.1f' % (100 * v) for v in s0['yearly'].values())
    return '%+5.2f | %+5.2f | %+5.2f | %+5.2f | %5.1f%% | %6.1f%% | %4.0f | %s' % (
        s0['sharpe'], sr[0], sr[1], s2, 100 * s0['cagr'], 100 * s0['max_dd'], s0['trades'] / YRS, yr), res


if __name__ == '__main__':
    print('cols: SR d0 | d1 | d2 | 2x | CAGR | DD | trades/yr | yearly')
    print('base n=20:            ', row({'n': 20})[0])
    for m in (20, 60, 120):
        print('premium filter m=%-3d: ' % m, row({'n': 20, 'm': m})[0])
    for n2 in (50, 100, 200):
        print('dual SMA 20 & %-3d:    ' % n2, row({'n': 20, 'n2': n2})[0])

    # best year removed: drop the best calendar year's daily returns, recompute Sharpe on the rest
    _, res = row({'n': 20})
    d = res['daily'] + 0.0                                   # daily return excl. cash
    yr = d.groupby(d.index.year).sum(); best = yr.idxmax()
    rest = d[d.index.year != best]
    print('\nbase n=20: best year %d; Sharpe without it = %.2f (excess daily mean/std*sqrt252); with = %.2f' % (
        best, rest.mean() / rest.std() * np.sqrt(252), d.mean() / d.std() * np.sqrt(252)))
    for y in sorted(set(d.index.year)):
        g = d[d.index.year == y]
        print('  %d Sharpe %.2f  excess %.1f%%' % (y, g.mean() / g.std() * np.sqrt(252), 100 * g.sum()))
