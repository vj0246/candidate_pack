"""Final evaluation of the frozen strategies on the full training files (holdout unlocked once, D-002).
Writes research/out/final_metrics.json and the daily equity curves used by the report. No design changes follow."""
import importlib.util
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

os.environ['HOLDOUT_UNLOCK'] = '1'
from research import common as C  # noqa: E402

OUT = os.path.join(C.ROOT, 'research', 'out')
os.makedirs(OUT, exist_ok=True)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(C.ROOT, name + '.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def sharpe(d):
    return float(d.mean() / d.std() * np.sqrt(252))


def slim(s):
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()}


_D2 = None


def _t2_variant(args):
    """Parallel worker: task2.py with parameter overrides, an optional symbol subset and a cost multiplier."""
    global _D2
    key, over, cols, cm = args
    if _D2 is None:
        _D2 = C.t2_data('full')
    D = _D2 if cols is None else {k: (x if k == 'nifty' else x[cols]) for k, x in _D2.items()}
    T2 = load('task2')
    return key, slim(C.t2_run(T2, dict(T2.PARAMS, **over), 'full', D=D, cost_mult=cm)[0])


def ew_regime_baseline(D, regime_days):
    """Reference only (needs ~300 names, not implementable under the 15-name cap): equal-weight all names liquid at
    t-2, held only while the equal-weight regime was on at t-2; 0.2% per side when switching the whole book."""
    T2 = load('task2'); c, v = D['close'], D['volume']
    r = c.pct_change(fill_method=None).clip(-0.2, 0.2)
    liq = ((c * v).rolling(60, min_periods=40).median() >= 1e8)
    ew = r.where(liq.shift(2)).mean(axis=1)
    on = pd.Series([T2._risk_on(c.iloc[:k + 1].iloc[-260:], regime_days) for k in range(len(c))], index=c.index).astype(float)
    pos = on.shift(2).fillna(0.0)
    d = (pos * ew - pos.diff().abs().fillna(0.0) * 0.002).loc['2022-03-01':]
    eq = (1 + d).cumprod()
    return {'sharpe': sharpe(d), 'cagr': float(eq.iloc[-1] ** (252 / len(d)) - 1), 'max_dd': float((eq / eq.cummax() - 1).min())}


def task1():
    T1 = load('task1'); P = dict(T1.PARAMS); B = C.t1_bars('full')
    t = time.time(); s, res, w = C.t1_run(T1.positions, P, 'full', bars=B); el = time.time() - t
    yrs = s['years']
    out = {'params': {k: v for k, v in P.items()}, 'full': slim(s), 'runtime_s': round(el, 2), 'trades_per_yr': s['trades'] / yrs}
    out['holdout'] = slim(C.t1_run(T1.positions, P, 'holdout', bars=B, want=w)[0])
    out['dev'] = slim(C.t1_run(T1.positions, P, 'full', bars=B, want=w, end=C.T1_DEV_END)[0])
    out['stress'] = {nm: slim(C.t1_run(T1.positions, P, 'full', bars=B, want=w, **kw)[0]) for nm, kw in
                     (('delay1', dict(delay=1)), ('delay2', dict(delay=2)), ('cost2x', dict(cost_mult=2)), ('cost0', dict(cost_mult=0)))}
    d = res['daily']
    yr = d.groupby(d.index.year).sum(); best = int(yr.idxmax())
    out['best_year'] = best
    out['sharpe_without_best_year'] = sharpe(d[d.index.year != best])
    out['yearly_sharpe'] = {str(y): sharpe(g) for y, g in d.groupby(d.index.year)}
    pos = res['pos']; day = pos.index.normalize(); newday = np.r_[True, day[1:] != day[:-1]]
    prev = np.r_[0.0, pos.values[:-1]]
    out['nights_held_per_yr'] = float((prev * newday).sum() / yrs)
    out['carry_drag_per_yr'] = float((prev * newday).sum() * (C.H.R_CASH - C.H.DIV_YIELD) / 252 / yrs)
    out['look_ahead_strict'] = C.strict_lookahead(T1.positions, B, P, w, n=40)
    grid = {}
    for nf in (10, 20, 40):
        for ns in (50, 100, 200):
            q = dict(P, n_fast=nf, n_slow=ns); g = C.t1_run(T1.positions, q, 'full', bars=B)[0]
            grid['%d_%d' % (nf, ns)] = [round(g['sharpe'], 2), round(g['max_dd'], 4), round(g['cagr'], 4)]
    out['grid_nfast_nslow'] = grid
    grid = {}
    for ti in (1400, 1430, 1445):
        for to in (915, 945, 1015):
            q = dict(P, t_in=ti, t_out=to); g = C.t1_run(T1.positions, q, 'full', bars=B)[0]
            grid['%d_%d' % (ti, to)] = [round(g['sharpe'], 2), round(g['max_dd'], 4), round(g['cagr'], 4)]
    out['grid_tin_tout'] = grid
    eq = (1 + d + C.H.R_CASH / 252).cumprod(); eq.to_csv(os.path.join(OUT, 't1_equity.csv'))
    bh = C.t1_run(lambda b, p: pd.Series(1.0, index=b.index), {}, 'full', bars=B)
    out['buy_hold'] = slim(bh[0]); (1 + bh[1]['daily'] + C.H.R_CASH / 252).cumprod().to_csv(os.path.join(OUT, 't1_buyhold.csv'))
    return out


def task2():
    T2 = load('task2'); P = dict(T2.PARAMS); D = C.t2_data('full')
    t = time.time(); s, res = C.t2_run(T2, P, 'full', D=D); el = time.time() - t
    out = {'params': {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}, 'full': slim(s), 'runtime_s': round(el, 2),
           'trades_per_yr': s['trades'] / s['years']}
    out['holdout'] = slim(C.H.task2_stats(res, start=pd.Timestamp(C.T2_DEV_END) + pd.Timedelta(days=1))[0])
    out['dev_window_all_names'] = slim(C.H.task2_stats(res, end=pd.Timestamp(C.T2_DEV_END))[0])
    eq = res['eq']; d = eq.pct_change().dropna()
    yr = d.groupby(d.index.year).apply(lambda x: (1 + x).prod() - 1); best = int(yr.idxmax())
    out['best_year'] = best; out['sharpe_without_best_year'] = sharpe(d[d.index.year != best])
    out['yearly_sharpe'] = {str(y): sharpe(g) for y, g in d.groupby(d.index.year)}
    T = res['trades'].copy()
    T['pnl'] = T.ret * (1.0 / P['n_pos'])
    top = T.sort_values('pnl', ascending=False)
    out['top10_share_of_trade_pnl'] = float(top.pnl.iloc[:10].sum() / T.pnl.sum())
    out['top10_trades'] = top.iloc[:10][['symbol', 'entry_date', 'exit_date', 'ret', 'why']].astype(str).to_dict('records')
    out['exit_reasons'] = T.why.value_counts().to_dict()
    out['win_rate'] = float((T.ret > 0).mean())
    arte = {'SPLPETRO', 'NMDC', 'ZEEL', 'ABFRL', 'STAR', 'INDIAGLYCO', 'ALLCARGO'}
    out['artifact_trades'] = T[T.symbol.isin(arte)][['symbol', 'entry_date', 'exit_date', 'ret']].astype(str).to_dict('records')
    c, v = D['close'], D['volume']; i = c.index.searchsorted(pd.Timestamp('2022-03-01')) - 1
    tv = (c * v).iloc[i - 59:i + 1]; early = list(tv.columns[(tv.median() >= 1e8) & (tv.count() >= 40)])
    jobs = [('cost2x', {}, None, 2.0), ('cost0', {}, None, 0.0), ('monthly', {'rebalance': 'monthly'}, None, 1.0),
            ('early', {}, early, 1.0)]
    jobs += [('g1_%d_%.2f' % (n, st), {'n_pos': n, 'trail_stop': st}, None, 1.0) for n in (10, 12, 15) for st in (0.12, 0.15, 0.20)]
    jobs += [('g2_%d_%d' % (rd, hr), {'regime_days': rd, 'hold_rank': hr}, None, 1.0) for rd in (50, 100, 150) for hr in (20, 30, 45)]
    jobs += [('hz_' + '_'.join(map(str, h)), {'horizons': h}, None, 1.0) for h in ((63,), (126,), (189,), (63, 126, 189))]
    with ProcessPoolExecutor(10) as ex:
        R = dict(ex.map(_t2_variant, jobs))
    out['stress'] = {'cost2x': R['cost2x'], 'cost0': R['cost0']}
    tri = lambda g: [round(g['sharpe'], 2), round(g['max_dd'], 4), round(g['cagr'], 4)]
    out['grid_npos_stop'] = {k[3:]: tri(g) for k, g in R.items() if k.startswith('g1_')}
    out['grid_regime_hold'] = {k[3:]: tri(g) for k, g in R.items() if k.startswith('g2_')}
    out['horizons'] = {k[3:]: tri(g) for k, g in R.items() if k.startswith('hz_')}
    out['monthly_rebalance'] = tri(R['monthly'])
    out['survivorship_liquid_at_start'] = {'names': int(len(early)), 'of': int(c.shape[1]), **R['early']}
    out['ew_liquid_regime_baseline'] = ew_regime_baseline(D, P['regime_days'])
    eq.to_csv(os.path.join(OUT, 't2_equity.csv'))
    n = D['nifty']['close'].loc[eq.index[0]:eq.index[-1]]; (n / n.iloc[0]).to_csv(os.path.join(OUT, 't2_nifty.csv'))
    nr = n.pct_change().dropna(); out['nifty'] = {'total': float(n.iloc[-1] / n.iloc[0] - 1), 'sharpe': sharpe(nr),
                                                  'max_dd': float((n / n.cummax() - 1).min())}
    return out


if __name__ == '__main__':
    R = {'task1': task1(), 'task2': task2()}
    with open(os.path.join(OUT, 'final_metrics.json'), 'w') as f:
        json.dump(R, f, indent=1, default=str)
    for k in ('task1', 'task2'):
        r = R[k]
        print('\n=== %s  (runtime %.1fs)' % (k, r['runtime_s']))
        for part in ('full', 'dev' if k == 'task1' else 'dev_window_all_names', 'holdout'):
            print('  %-22s %s' % (part, C.fmt(r[part])))
        for nm, s in r['stress'].items():
            print('  %-22s %s' % (nm, C.fmt(s, ('cagr', 'max_dd', 'sharpe'))))
        print('  yearly return:', {y: '%.1f%%' % (100 * v) for y, v in r['full']['yearly'].items()})
        print('  yearly sharpe:', {y: round(v, 2) for y, v in r['yearly_sharpe'].items()})
        print('  best year %s removed: Sharpe %.2f' % (r['best_year'], r['sharpe_without_best_year']))
        for gk in [g for g in r if g.startswith('grid') or g in ('horizons',)]:
            print('  %s: %s' % (gk, r[gk]))
    t1, t2 = R['task1'], R['task2']
    print('\ntask1 trades/yr %.0f, nights held/yr %.0f, carry drag %.2f%%/yr, strict look-ahead %s, buy&hold %s' % (
        t1['trades_per_yr'], t1['nights_held_per_yr'], 100 * t1['carry_drag_per_yr'], t1['look_ahead_strict'] or 'OK', C.fmt(t1['buy_hold'], ('cagr', 'max_dd', 'sharpe'))))
    print('task2 trades/yr %.0f, win %.0f%%, exits %s, top10 share %.0f%%, monthly %s, survivorship %s, nifty %s, artifacts %s' % (
        t2['trades_per_yr'], 100 * t2['win_rate'], t2['exit_reasons'], 100 * t2['top10_share_of_trade_pnl'], t2['monthly_rebalance'],
        {k: t2['survivorship_liquid_at_start'][k] for k in ('names', 'sharpe', 'cagr', 'max_dd')}, t2['nifty'], t2['artifact_trades']))
    print('top10 trades:', [(x['symbol'], x['entry_date'][:10], round(float(x['ret']), 2)) for x in t2['top10_trades']])
