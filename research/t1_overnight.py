"""Task 1 candidate: trend-gated overnight hold (dev only).

At decision bar T_in (clock time), if the current close is above the n-day SMA of completed daily closes, go long.
Hold overnight; go flat at decision bar T_out next morning (filled at the following bar's open).
Control: same state, but hold continuously while UP (re-check at T_in each day)."""
import numpy as np
import pandas as pd

from research import common as C
from research.t1_probe import B, YRS


def prev_day_sma(bars, n):
    """SMA of the last n COMPLETED daily closes, aligned to every bar of the following day (causal)."""
    day = bars.index.normalize()
    dc = bars.close.groupby(day).last()
    sma = dc.rolling(n, min_periods=n).mean().shift(1)    # day d sees days < d only
    return pd.Series(sma.reindex(day).values, index=bars.index)


def overnight(bars, p):
    hhmm = bars.index.strftime('%H:%M')
    day = bars.index.normalize()
    up = (bars.close > prev_day_sma(bars, p['n'])).values
    is_in = hhmm == p['t_in']; is_out = hhmm == p['t_out']
    w = np.zeros(len(bars)); s = 0.0; dnum = day.values
    for i in range(len(bars)):
        if is_in[i]:
            s = 1.0 if up[i] else 0.0
        elif is_out[i] and not p.get('hold'):
            s = 0.0
        w[i] = s
    return pd.Series(w, index=bars.index)


def row(p):
    s0, res, w = C.t1_run(overnight, p, 'dev', bars=B)
    sr = [C.t1_run(overnight, p, 'dev', bars=B, want=w, delay=d)[0]['sharpe'] for d in (1, 2)]
    s2 = C.t1_run(overnight, p, 'dev', bars=B, want=w, cost_mult=2)[0]['sharpe']
    yr = ' '.join('%+5.1f' % (100 * v) for v in s0['yearly'].values())
    return '%+5.2f | %+5.2f | %+5.2f | %+5.2f | %5.1f%% | %6.1f%% | %4.0f | %3.0f%% | %s' % (
        s0['sharpe'], sr[0], sr[1], s2, 100 * s0['cagr'], 100 * s0['max_dd'], s0['trades'] / YRS, 100 * s0['time_in_market'], yr)


if __name__ == '__main__':
    print('cols: SR d0 | d1 | d2 | 2x | CAGR | DD | trades/yr | in-mkt | yearly')
    print('\npre-registered timing t_in=14:30, t_out=09:15; trend lookback n days:')
    for n in (5, 10, 20, 50, 100):
        print('  n=%-3d overnight  %s' % (n, row({'n': n, 't_in': '14:30', 't_out': '09:15'})))
        print('  n=%-3d hold(ctrl) %s' % (n, row({'n': n, 't_in': '14:30', 't_out': '09:15', 'hold': 1})))
    print('\ntiming sensitivity at n=20 (rows t_in, cols t_out -> SR d0 / d2 / 2x):')
    for ti in ('14:00', '14:30', '15:00'):
        cells = []
        for to in ('09:15', '09:45', '10:15'):
            p = {'n': 20, 't_in': ti, 't_out': to}
            s0, _, w = C.t1_run(overnight, p, 'dev', bars=B)
            d2 = C.t1_run(overnight, p, 'dev', bars=B, want=w, delay=2)[0]['sharpe']
            c2 = C.t1_run(overnight, p, 'dev', bars=B, want=w, cost_mult=2)[0]['sharpe']
            cells.append('%s: %+.2f/%+.2f/%+.2f' % (to, s0['sharpe'], d2, c2))
        print('  t_in %s  ' % ti + '   '.join(cells))
