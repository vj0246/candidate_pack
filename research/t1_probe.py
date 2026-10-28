"""Task 1 family probes on dev data. Each family is tested at a few pre-chosen parameter values (not optimised),
with 0/1/2-bar fill delay and 2x costs. All signals are causal: rolling/ewm on past bars only."""
import numpy as np
import pandas as pd

from research import common as C

B = C.t1_bars('dev')
YRS = (B.index[-1] - B.index[0]).days / 365.25


def at_clock(sig, bars, hhmm):
    """Sample a bar-level signal only at bars starting at hhmm, hold it until the next sample (causal ffill)."""
    s = sig.where(bars.index.strftime('%H:%M') == hhmm)
    return s.ffill().fillna(0.0)


def sma_trend(bars, p):
    c = bars.close; ma = c.rolling(p['n'] * 25, min_periods=p['n'] * 25).mean()
    up = (c > ma).astype(float); dn = (c < ma).astype(float)
    sig = up - dn if p.get('short') else up
    sig = sig.where(ma.notna(), 0.0)
    return at_clock(sig, bars, p['clock']) if p.get('clock') else sig


def donchian(bars, p):
    """Enter on close beyond the prior n-bar channel, exit on close beyond the prior n/2-bar opposite channel."""
    n = p['n']; m = max(n // 2, 2)
    hi = bars.high.rolling(n).max().shift(1); lo = bars.low.rolling(n).min().shift(1)
    xlo = bars.low.rolling(m).min().shift(1); xhi = bars.high.rolling(m).max().shift(1)
    c = bars.close.values; out = np.zeros(len(c)); s = 0.0
    for i in range(len(c)):
        if s > 0 and c[i] < xlo.iat[i]: s = 0.0
        elif s < 0 and c[i] > xhi.iat[i]: s = 0.0
        if s == 0:
            if c[i] > hi.iat[i]: s = 1.0
            elif p.get('short') and c[i] < lo.iat[i]: s = -1.0
        out[i] = s
    return pd.Series(out, index=bars.index)


def ema_cross(bars, p):
    c = bars.close; f = c.ewm(span=p['fast'], adjust=False).mean(); s = c.ewm(span=p['slow'], adjust=False).mean()
    sig = (f > s).astype(float) - ((f < s).astype(float) if p.get('short') else 0.0)
    return sig


FAMILIES = [
    ('SMA long-only, every bar', sma_trend, [{'n': n} for n in (20, 50, 100)]),
    ('SMA long-only, 15:00 decision', sma_trend, [{'n': n, 'clock': '15:00'} for n in (20, 50, 100)]),
    ('SMA long-short, every bar', sma_trend, [{'n': n, 'short': 1} for n in (20, 50, 100)]),
    ('SMA long-short, 15:00 decision', sma_trend, [{'n': n, 'short': 1, 'clock': '15:00'} for n in (20, 50, 100)]),
    ('Donchian long-only', donchian, [{'n': n} for n in (25, 50, 100, 200)]),
    ('Donchian long-short', donchian, [{'n': n, 'short': 1} for n in (25, 50, 100, 200)]),
    ('EMA cross long-only', ema_cross, [{'fast': f, 'slow': 4 * f} for f in (25, 50, 100)]),
    ('EMA cross long-short', ema_cross, [{'fast': f, 'slow': 4 * f, 'short': 1} for f in (25, 50, 100)]),
]

if __name__ == '__main__':
    print('dev %s to %s, %.2f yrs. cols: SR d0 | SR d1 | SR d2 | SR 2x | CAGR | DD | trades/yr | in-mkt | yearly %%' % (
        B.index[0].date(), B.index[-1].date(), YRS))
    for name, fn, grid in FAMILIES:
        print('\n' + name)
        for p in grid:
            s0, _, w = C.t1_run(fn, p, 'dev', bars=B)
            sr = [C.t1_run(fn, p, 'dev', bars=B, want=w, delay=d)[0]['sharpe'] for d in (1, 2)]
            s2 = C.t1_run(fn, p, 'dev', bars=B, want=w, cost_mult=2)[0]['sharpe']
            yr = ' '.join('%+5.1f' % (100 * v) for v in s0['yearly'].values())
            print('  %-38s %+5.2f | %+5.2f | %+5.2f | %+5.2f | %5.1f%% | %6.1f%% | %5.0f | %3.0f%% | %s' % (
                p, s0['sharpe'], sr[0], sr[1], s2, 100 * s0['cagr'], 100 * s0['max_dd'], s0['trades'] / YRS,
                100 * s0['time_in_market'], yr))
