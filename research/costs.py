"""Cost forensics for the submitted strategies (all numbers from the unmodified harness, after costs unless labelled
gross). Writes research/out/costs.json.

Task 1: Sharpe/CAGR across cost levels, breakeven cost, per-night gross edge vs the cost + carry hurdle, split by
signal strength (how far the 14:30 close is above the day's open and above the 20-day average).
Task 2: Sharpe/CAGR across cost levels, breakeven cost, where the turnover comes from (rank-outs, stops, regime
sell-offs, short holds), and how much each costs."""
import json
import os
import types

os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research import common as C  # noqa: E402
from research.scorecard import load, sr  # noqa: E402

H = C.H
OUT = os.path.join(C.ROOT, 'research', 'out')


def task1():
    m = load('task1.py'); P = dict(m.PARAMS); B = C.t1_bars('full'); ex = C.t1_expiries()
    w = H.task1_positions(C.as_module(m.positions), B, P)
    curve = {}
    for bp in (0, 1.0, 1.5, 2.5, 3.75, 5.0, 7.5):
        s = H.task1_stats(H.task1_backtest(B, w.to_numpy(), ex, cost=bp / 1e4))[0]
        curve[bp] = {'sharpe': s['sharpe'], 'cagr': s['cagr'], 'max_dd': s['max_dd']}
    bps = sorted(curve); shs = [curve[b]['sharpe'] for b in bps]
    breakeven = float(np.interp(0.0, shs[::-1], bps[::-1])) if min(shs) < 0 else None
    # per night: entry fill 14:45 open -> exit fill 09:30 open (gross of cost and carry)
    v = w.to_numpy(); o = B.open.to_numpy(); prev = np.r_[0.0, v[:-1]]
    ent = np.flatnonzero((v != 0) & (prev == 0)) + 1; ext = np.flatnonzero((v == 0) & (prev != 0)) + 1
    ext = ext[ext > ent[0]][:len(ent)]; ent = ent[:len(ext)]
    gross = o[ext] / o[ent] - 1
    dec = ent - 2                                    # decision bar = the bar before the entry fill
    day = B.index.normalize(); dopen = B.open.groupby(day).transform('first').to_numpy()
    strength = B.close.to_numpy()[dec] / dopen[dec] - 1
    sma20 = m._sma_of_completed_days(B, P['n_fast']); trend = B.close.to_numpy()[dec] / sma20[dec] - 1
    hurdle = 2 * H.T1_COST + (H.R_CASH - H.DIV_YIELD) / 252
    df = pd.DataFrame({'gross': gross, 'strength': strength, 'trend': trend})
    out = {'cost_curve': curve, 'breakeven_bp_per_side': breakeven, 'nights': len(df), 'hurdle_bp': 1e4 * hurdle,
           'gross_mean_bp': 1e4 * df.gross.mean(), 'net_mean_bp': 1e4 * (df.gross.mean() - hurdle),
           'share_nights_gross_below_hurdle': float((df.gross < hurdle).mean())}
    for col in ('strength', 'trend'):
        q = pd.qcut(df[col], 3, labels=['weak', 'mid', 'strong'])
        g = df.groupby(q, observed=True).gross
        out['by_' + col] = {k: {'n': int(x.size), 'gross_bp': 1e4 * x.mean(), 'net_bp': 1e4 * (x.mean() - hurdle),
                                't_net': (x.mean() - hurdle) / x.std() * np.sqrt(x.size)} for k, x in g}
    return out


def task2():
    m = load('task2.py'); P = dict(m.PARAMS); D = C.t2_data('full')
    risk_log = {}
    orig = m.orders

    def rec(date, hist, portfolio, params, state):
        risk_log[date] = m._risk_on(hist['close'].iloc[-m.TAIL:], params['regime_days'])
        return orig(date, hist, portfolio, params, state)
    mod = types.SimpleNamespace(orders=rec, PARAMS=P)
    res = H.task2_backtest(mod, D, P, H.T2_START, None)
    s = H.task2_stats(res)[0]
    curve = {}
    for bp in (0, 10, 20, 30, 40, 60):
        r = H.task2_backtest(m, D, P, H.T2_START, None, cost=bp / 1e4)
        x = H.task2_stats(r)[0]; curve[bp] = {'sharpe': x['sharpe'], 'cagr': x['cagr'], 'max_dd': x['max_dd']}
    T = res['trades'].copy(); idx = D['close'].index
    prev_day = {idx[i]: idx[i - 1] for i in range(1, len(idx))}
    T['decision'] = T.exit_date.map(prev_day)
    T['kind'] = np.where(T.why == 'stop', 'stop',
                         np.where(T.decision.map(risk_log).fillna(True).astype(bool), 'rank-out (market sell)', 'regime off (sell all)'))
    T.loc[T.exit_date == idx[-1], 'kind'] = 'still open at end'
    rt_cost = 2 * H.T2_COST
    kinds = {}
    for k, g in T.groupby('kind'):
        kinds[k] = {'n': int(len(g)), 'share': len(g) / len(T), 'mean_ret_net': float(g.ret.mean()), 'median_days': float(g.days.median()),
                    'held_5d_or_less': int((g.days <= 5).sum())}
    flips = pd.Series(risk_log).sort_index(); n_off = int(((flips.shift(1) == True) & (flips == False)).sum())  # noqa: E712
    short = T[T.days <= 5]
    out = {'sharpe': s['sharpe'], 'cagr': s['cagr'], 'trades': len(T), 'trades_per_yr': len(T) / s['years'],
           'cost_curve': curve, 'cost_drag_cagr_pts': 100 * (curve[0]['cagr'] - curve[20]['cagr']),
           'by_exit': kinds, 'regime_off_events': n_off,
           'short_holds': {'n': int(len(short)), 'share': len(short) / len(T), 'mean_ret_net': float(short.ret.mean())},
           'round_trip_cost_pct': 100 * rt_cost}
    bps = sorted(curve); shs = [curve[b]['sharpe'] for b in bps]
    out['breakeven_bp_per_side'] = float(np.interp(0.0, shs[::-1], bps[::-1])) if min(shs) < 0 else '> 60'
    return out


if __name__ == '__main__':
    R = {'task1': task1(), 'task2': task2()}
    json.dump(R, open(os.path.join(OUT, 'costs.json'), 'w'), indent=1, default=str)
    print(json.dumps(R, indent=1, default=str))
