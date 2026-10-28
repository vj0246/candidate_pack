"""Run pre-registered Task 2 variants on dev half A and valB half B."""
import sys
import time

from research import common as C
from research import t2_strat as S

BASE = dict(n=10, lb=126, reb='M', buf=1, trend=0, regime='none', stop=0)
VARIANTS = [
    ('V0 template-like (top10 R126 monthly)', {}),
    ('V1 + own trend SMA100', dict(trend=100)),
    ('V2 + nifty200 regime', dict(trend=100, regime='nifty200')),
    ('V2b + ew100 regime', dict(trend=100, regime='ew100')),
    ('V3 weekly, buffer 2', dict(trend=100, regime='ew100', reb='W', buf=2)),
    ('V4 + trailing stop 15%', dict(trend=100, regime='ew100', reb='W', buf=2, stop=0.15)),
    ('V5 n=15', dict(trend=100, regime='ew100', reb='W', buf=2, n=15)),
    ('V6 n=15 + stop 15%', dict(trend=100, regime='ew100', reb='W', buf=2, n=15, stop=0.15)),
]
V6 = dict(trend=100, regime='ew100', reb='W', buf=2, n=15, stop=0.15)
VARIANTS += [
    ('W1 V6 score volmom', dict(V6, score='volmom')),
    ('W2 V6 score blend', dict(V6, score='blend', lb=189)),
    ('W3 V6 regime nifty200', dict(V6, regime='nifty200')),
    ('W4 V6 regime both', dict(V6, regime='both')),
    ('W5 V6 stop 10%', dict(V6, stop=0.10)),
    ('W6 V6 stop 20%', dict(V6, stop=0.20)),
    ('W7 V6 lb 63', dict(V6, lb=63)),
    ('W8 V6 lb 189', dict(V6, lb=189)),
    ('W9 V6 soft regime', dict(V6, soft=1)),
    ('X1 V6 breakout 20d', dict(V6, entry='breakout', bo=20)),
    ('X2 V6 breakout 20d volmom', dict(V6, entry='breakout', bo=20, score='volmom')),
    ('X3 V6 breakout 20d soft', dict(V6, entry='breakout', bo=20, soft=1)),
]
W2 = dict(V6, score='blend', lb=189)
VARIANTS += [
    ('Y1 W2 no own-trend filter', dict(W2, trend=0)),
    ('Y2 W2 monthly, buffer 2', dict(W2, reb='M')),
    ('Y3 W2 monthly, buffer 1', dict(W2, reb='M', buf=1)),
    ('Y4 W2 weekly, buffer 1', dict(W2, buf=1)),
    ('Y5 W2 weekly, buffer 3', dict(W2, buf=3)),
]


def run(p, split):
    s, res = C.t2_run(S, p, split)
    return s, res


if __name__ == '__main__':
    sel = sys.argv[1:] or [v[0] for v in VARIANTS]
    D = {sp: C.t2_data(sp) for sp in ('dev', 'valB')}
    print('cols per half: Sharpe | CAGR | DD | trades/yr | in-mkt')
    for name, delta in VARIANTS:
        if name not in sel and not any(name.startswith(x) for x in sel):
            continue
        p = dict(BASE, **delta); t = time.time(); cells = []
        for sp in ('dev', 'valB'):
            s, res = C.t2_run(S, p, sp, D=D[sp])
            cells.append('%s %5.2f | %5.1f%% | %6.1f%% | %4.0f | %3.0f%%' % (
                'A' if sp == 'dev' else 'B', s['sharpe'], 100 * s['cagr'], 100 * s['max_dd'], s['trades'] / s['years'], 100 * s['time_in_market']))
        print('%-40s %s   ||   %s   (%.0fs)' % (name, cells[0], cells[1], time.time() - t))
