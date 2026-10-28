"""Task 1 exploratory analysis on the dev window only (holdout locked). Prints stylized facts used to pick hypotheses."""
import numpy as np
import pandas as pd

from research import common as C

b = C.t1_bars('dev')
raw = pd.read_csv(C.T1_BARS, parse_dates=['datetime']).set_index('datetime').loc[:C.T1_DEV_END]
day = b.index.normalize()

print('== integrity')
per_day = b.groupby(day).size()
print('days %d, bars/day counts:' % len(per_day), per_day.value_counts().sort_index().to_dict())
print('n_1min<15 bars: %d (%.2f%%)' % ((raw.n_1min < 15).sum(), 100 * (raw.n_1min < 15).mean()))
print('bar start times:', sorted(set(b.index.strftime('%H:%M')))[:3], '...', sorted(set(b.index.strftime('%H:%M')))[-3:])

# daily series
dc = b.close.groupby(day).last(); do = b.open.groupby(day).first()
gap = do / dc.shift(1) - 1; intra = dc / do - 1; dret = dc.pct_change()
ann = lambda x: (x.mean() * 252, x.std() * np.sqrt(252))
print('\n== return decomposition (annualised mean, vol)')
for name, x in [('close-close', dret), ('overnight gap', gap), ('intraday open-close', intra)]:
    m, v = ann(x.dropna()); print('%-20s mean %6.2f%%  vol %6.2f%%  t=%.2f' % (name, 100 * m, 100 * v, x.mean() / x.std() * np.sqrt(x.count())))
print('by year (close-close, gap, intraday) annualised mean:')
for y, g in pd.DataFrame({'cc': dret, 'gap': gap, 'intra': intra}).groupby(dret.index.year):
    print('  %d  %7.2f%% %7.2f%% %7.2f%%  vol %5.1f%%' % (y, *(100 * 252 * g.mean()), 100 * g.cc.std() * np.sqrt(252)))

# bar returns by time of day (in-bar, open->close)
r_bar = b.close / b.open - 1
tod = r_bar.groupby(b.index.strftime('%H:%M')).agg(['mean', 'std', 'count'])
tod['t'] = tod['mean'] / tod['std'] * np.sqrt(tod['count'])
print('\n== in-bar return by bar start (mean bp, std bp, t)')
for k, row in tod.iterrows():
    print('  %s %6.2f %6.2f %6.2f' % (k, 1e4 * row['mean'], 1e4 * row['std'], row['t']))

# variance ratios on log close-to-close of the continuous bar series (includes gaps)
lr = np.log(b.close).diff().dropna()
print('\n== variance ratio VR(q) on 15m log returns (1 = random walk, >1 trending, <1 mean reverting)')
v1 = lr.var()
for q in (2, 4, 8, 16, 25, 50, 125, 250, 500):
    rq = np.log(b.close).diff(q).dropna().iloc[::q]
    print('  q=%4d bars  VR=%.3f  (n=%d)' % (q, rq.var() / (q * v1), len(rq)))
ld = np.log(dc).diff().dropna(); vd = ld.var()
print('daily VR:')
for q in (2, 5, 10, 20, 60):
    rq = np.log(dc).diff(q).dropna().iloc[::q]
    print('  q=%3d days  VR=%.3f  (n=%d)' % (q, rq.var() / (q * vd), len(rq)))

# daily TSMOM: sign of past k-day return vs next-day close-close return (overlapping, IC + t from non-overlap proxy)
print('\n== daily time-series momentum: corr(sign(past k-day ret), next day ret); next-day mean when past>0 vs <0 (bp)')
for k in (1, 2, 3, 5, 10, 20, 50, 100, 200):
    past = np.log(dc).diff(k); nxt = ld.shift(-1)
    d = pd.DataFrame({'s': np.sign(past), 'n': nxt}).dropna()
    up, dn = d.n[d.s > 0], d.n[d.s < 0]
    print('  k=%3d  IC=%+.3f  up %+6.2f (n=%d)  down %+6.2f (n=%d)' % (k, d.s.corr(d.n), 1e4 * up.mean(), len(up), 1e4 * dn.mean(), len(dn)))

# intraday momentum (Gao-Han-Li-Zhou): first 30 min incl. gap vs last 30 min
first2 = b.groupby(day).apply(lambda g: g.close.iloc[1] if len(g) > 2 else np.nan)
last2open = b.groupby(day).apply(lambda g: g.close.iloc[-3] if len(g) > 4 else np.nan)
r_first = first2 / dc.shift(1) - 1; r_last = dc / last2open - 1
d = pd.DataFrame({'f': r_first, 'l': r_last}).dropna()
print('\n== intraday momentum: corr(first 30m incl gap, last 30m) = %+.3f  n=%d' % (d.f.corr(d.l), len(d)))
r_mid = last2open / first2 - 1; d2 = pd.DataFrame({'f': r_first, 'm': r_mid}).dropna()
print('   corr(first 30m incl gap, 09:45->14:45) = %+.3f' % d2.f.corr(d2.m))

# volatility clustering and next-day return vs trailing vol
rv = ld.rolling(20).std() * np.sqrt(252)
d = pd.DataFrame({'rv': rv, 'n': ld.shift(-1), 'absn': ld.shift(-1).abs()}).dropna()
d['q'] = pd.qcut(d.rv, 5, labels=False)
print('\n== by trailing 20d realised vol quintile: next-day mean bp, next-day |ret| bp, Sharpe-ish')
for q, g in d.groupby('q'):
    print('  Q%d rv~%5.1f%%  mean %+6.2f  |r| %6.2f  ann SR %+.2f' % (q, 100 * g.rv.mean(), 1e4 * g.n.mean(), 1e4 * g.absn.mean(), g.n.mean() / g.n.std() * np.sqrt(252)))

# harness baselines: always long, always short
for v, nm in ((1, 'always long'), (-1, 'always short')):
    s, _, _ = C.t1_run(lambda bars, p, v=v: pd.Series(float(v), index=bars.index), {}, 'dev')
    print('\n%s: %s' % (nm, C.fmt(s)), {k: round(100 * x, 1) for k, x in s['yearly'].items()})
