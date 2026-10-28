"""Task 1 probe 3 (dev): day components (gap, 09:15 bar, rest of day) conditioned on the trend state known at the
previous close. State = previous close vs its n-day SMA of daily closes (completed days only)."""
import numpy as np
import pandas as pd

from research import common as C

b = C.t1_bars('dev')
day = b.index.normalize()
dc = b.close.groupby(day).last(); do = b.open.groupby(day).first()
c1 = b.close.groupby(day).first()                       # close of the 09:15 bar
gap = do / dc.shift(1) - 1; bar1 = c1 / do - 1; rest = dc / c1 - 1
comp = pd.DataFrame({'gap': gap, 'bar1': bar1, 'rest': rest}).dropna()


def t(x):
    return x.mean() / x.std() * np.sqrt(len(x))


for n in (5, 10, 20, 50, 100):
    up = (dc > dc.rolling(n).mean()).shift(1)            # state at previous close
    r20 = np.log(dc).diff(n).shift(1)
    print('\nstate: prev close vs %d-day SMA (bp/day; t in brackets)' % n)
    for nm, m in (('UP', up == True), ('DOWN', up == False)):  # noqa: E712
        g = comp[m.reindex(comp.index).fillna(False).astype(bool)]
        print('  %-5s n=%4d  gap %+6.2f (%+5.1f)  bar1 %+6.2f (%+5.1f)  rest %+6.2f (%+5.1f)  intraday %+6.2f (%+5.1f)  day %+6.2f' % (
            nm, len(g), 1e4 * g.gap.mean(), t(g.gap), 1e4 * g.bar1.mean(), t(g.bar1), 1e4 * g.rest.mean(), t(g.rest),
            1e4 * (g.bar1 + g.rest).mean(), t(g.bar1 + g.rest), 1e4 * g.sum(axis=1).mean()))

print('\nby year, state = prev close vs 10-day SMA:')
up = (dc > dc.rolling(10).mean()).shift(1).reindex(comp.index)
for y in sorted(set(comp.index.year)):
    for nm, val in (('UP', True), ('DOWN', False)):
        g = comp[(comp.index.year == y) & (up == val)]
        print('  %d %-5s n=%3d gap %+6.2f  bar1 %+6.2f  rest %+6.2f' % (y, nm, len(g), 1e4 * g.gap.mean(), 1e4 * g.bar1.mean(), 1e4 * g.rest.mean()))
