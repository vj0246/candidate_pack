"""Task 1 EDA part 2 (dev only): what conditions the overnight gap and the intraday fade, and how simple
timing rules behave under the harness, fill delays and 2x costs."""
import numpy as np
import pandas as pd

from research import common as C

b = C.t1_bars('dev')
day = b.index.normalize()
dc = b.close.groupby(day).last(); do = b.open.groupby(day).first()
gap = (do / dc.shift(1) - 1).rename('gap'); intra = (dc / do - 1).rename('intra')
ld = np.log(dc).diff()

print('== next-night gap (bp) conditioned on today')
nxt_gap = gap.shift(-1)
conds = {
    'today intraday < 0': intra < 0, 'today intraday > 0': intra > 0,
    'close > 20d mean close': dc > dc.rolling(20).mean(), 'close < 20d mean close': dc < dc.rolling(20).mean(),
    'close > 100d mean close': dc > dc.rolling(100).mean(), 'close < 100d mean close': dc < dc.rolling(100).mean(),
    '20d vol above median': ld.rolling(20).std() > ld.rolling(20).std().expanding().median(),
    '20d vol below median': ld.rolling(20).std() <= ld.rolling(20).std().expanding().median(),
}
for k, m in conds.items():
    g = nxt_gap[m].dropna()
    print('  %-26s mean %+6.2f  t %+5.2f  hit %.2f  n %d' % (k, 1e4 * g.mean(), g.mean() / g.std() * np.sqrt(len(g)), (g > 0).mean(), len(g)))
print('  by weekday of the gap day:', {d: round(1e4 * v, 2) for d, v in gap.groupby(gap.index.dayofweek).mean().items()})
print('  corr(today intraday, next gap) = %+.3f' % intra.corr(nxt_gap))
print('  gap quantiles bp:', (1e4 * gap.quantile([.05, .25, .5, .75, .95])).round(1).to_dict())

print('\n== intraday fade: rest-of-day (09:45 open -> close) return by quintile of (gap + first 2 bars), bp')
f2 = b.close.groupby(day).nth(1); f2.index = f2.index.normalize()
o3 = b.open.groupby(day).nth(2); o3.index = o3.index.normalize()
x = (f2 / dc.shift(1) - 1).rename('x'); y = (dc / o3 - 1).rename('y')
d = pd.concat([x, y], axis=1).dropna(); d['q'] = pd.qcut(d.x, 5, labels=False)
for q, g in d.groupby('q'):
    print('  Q%d x~%+6.1f  rest-of-day %+6.2f  t %+5.2f  n %d' % (q, 1e4 * g.x.mean(), 1e4 * g.y.mean(), g.y.mean() / g.y.std() * np.sqrt(len(g)), len(g)))

print('\n== 15m bar lag-1 autocorrelation within the day (excluding first bar): %+.3f' % (
    lambda r: r.corr(r.groupby(r.index.normalize()).shift(1)))((b.close / b.open - 1)[b.index.strftime('%H:%M') != '09:15']))

# timing rules through the harness. hold windows are defined by bar-of-day position.
def window_rule(enter_k, exit_k, side=1):
    """want = side from bar enter_k of day d (0-based) through bar exit_k of day d+1 (exclusive), else 0.
    enter_k/exit_k count bars from the start of the day; negative enter_k counts from the end of the day."""
    def fn(bars, p):
        dd = bars.index.normalize()
        k = pd.Series(1, index=bars.index).groupby(dd).cumcount().values
        n = pd.Series(1, index=bars.index).groupby(dd).transform('size').values
        kk = np.where(enter_k < 0, n + enter_k, enter_k)
        # the last bar of a day is only known to be last once the next day starts, so "from the end" uses the
        # normal 25-bar session length; fine for this dev-only probe (all dev days have 25 bars)
        w = np.where((k >= kk) | (k < exit_k), side, 0)
        return pd.Series(w.astype(float), index=bars.index)
    return fn

print('\n== timing probes via harness (dev). want=+1 from decision bar e (from day end) to bar x next day')
print('   e=-2 -> filled 15:15 open; x=0 -> flat at 09:15 open (pure overnight); x=1 -> exit 09:30 open')
for e, x_, side, nm in [(-2, 0, 1, 'long close->open'), (-2, 1, 1, 'long close->09:30'), (-4, 1, 1, 'long 14:45->09:30'),
                        (-6, 2, 1, 'long 14:15->09:45'), (0, 0, -1, 'short all day (09:30 open -> close)')]:
    fn = window_rule(e, x_, side) if side > 0 else (lambda bars, p: pd.Series(np.where(
        (pd.Series(1, index=bars.index).groupby(bars.index.normalize()).cumcount().values >= 0)
        & (pd.Series(1, index=bars.index).groupby(bars.index.normalize()).cumcount(ascending=False).values >= 1), -1.0, 0.0), index=bars.index))
    out = []
    for delay, cm in ((0, 1), (1, 1), (2, 1), (0, 2)):
        s, _, w = C.t1_run(fn, {}, 'dev', delay=delay, cost_mult=cm)
        out.append('d%d c%dx SR %+.2f CAGR %5.1f%% DD %6.1f%%' % (delay, cm, s['sharpe'], 100 * s['cagr'], 100 * s['max_dd']))
    print('  %-34s ' % nm + ' | '.join(out))
