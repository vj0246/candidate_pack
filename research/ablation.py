"""Loop 11: ablation of every component of task1.py and task2.py, plus sizing levers aimed at CAGR.

Each variant removes or changes ONE component of the submitted strategy and runs through the unmodified harness at
base cost, 1- and 2-step fill delay and 2x cost. All numbers are after costs. The submitted files are not changed.

    python -m research.ablation            # writes research/out/ablation.json and prints tables
"""
import json
import multiprocessing as mp
import os
import time
import types
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import harness_public as H
import task1
import task2
from research import common as C
from research.pipeline import delayed

OUT = os.path.join(os.path.dirname(__file__), 'out')


# ------------------------------------------------------------------------------------------------ Task 1 variants
def t1_positions(fast=True, slow=True, upday=True, gate=True):
    """task1.positions with components switchable. gate=False holds every night (ignores all filters)."""
    def positions(bars, params):
        close = bars['close'].to_numpy()
        hhmm = bars.index.hour * 100 + bars.index.minute
        day = bars.index.normalize()
        new_day = np.r_[True, day[1:] != day[:-1]]
        day_open = bars['open'].groupby(day).transform('first').to_numpy()
        ok = np.ones(len(bars), bool)
        if gate:
            if fast:
                ok &= close > task1._sma_of_completed_days(bars, params['n_fast'])
            if slow:
                ok &= close > task1._sma_of_completed_days(bars, params['n_slow'])
            if upday:
                ok &= close > day_open
        want = np.zeros(len(bars)); pos, exit_done, entry_done = 0.0, False, False
        for i in range(len(bars)):
            if new_day[i]:
                exit_done = entry_done = False
            if not exit_done and hhmm[i] >= params['t_out']:
                pos, exit_done = 0.0, True
            if not entry_done and hhmm[i] >= params['t_in']:
                pos, entry_done = (1.0 if ok[i] else 0.0), True
            want[i] = pos
        return pd.Series(want, index=bars.index)
    return positions


T1_VARIANTS = {
    'submitted': {},
    'no up-day condition': dict(upday=False),
    'no 20-day SMA': dict(fast=False),
    'no 100-day SMA': dict(slow=False),
    'up-day only (no trend)': dict(fast=False, slow=False),
    'every night (no filter)': dict(gate=False),
}


def t1_table():
    bars, exp = C.t1_bars('full'), C.t1_expiries()
    rows = {}
    for name, kw in T1_VARIANTS.items():
        fn = t1_positions(**kw); P = dict(task1.PARAMS)
        want = H.task1_positions(types.SimpleNamespace(positions=fn), bars, P)
        r = {}
        for lab, k, cm in (('base', 0, 1), ('delay1', 1, 1), ('delay2', 2, 1), ('cost2x', 0, 2)):
            w = want.shift(k).fillna(0.0) if k else want
            res = H.task1_backtest(bars, w.values, exp, cost=H.T1_COST * cm)
            s, _ = H.task1_stats(res)
            r[lab] = {x: s[x] for x in ('sharpe', 'cagr', 'max_dd', 'trades', 'time_in_market')}
        rows[name] = r
    return rows


# ------------------------------------------------------------------------------------------------ Task 2 variants
def t2_module(volscale=True, intact=True, stop=True, regime=True, sizing='base', params=None):
    """task2.orders with one component switchable. sizing='fill' spreads free cash over the free slots (<= 15%)."""
    P0 = dict(task2.PARAMS, **(params or {}))

    def orders(date, hist, portfolio, params, state):
        close = hist['close'].iloc[-task2.TAIL:]
        held = portfolio['positions']
        if regime and not task2._risk_on(close, params['regime_days']):
            return [{'symbol': s, 'side': 'sell', 'type': 'market'} for s in held]
        out, sells = [], set()
        rank = task2._scores(close, hist['volume'].iloc[-task2.TAIL:], params['horizons']).rank(ascending=False, method='first')
        top = list(rank[rank <= params['n_pos']].index)
        sells = {s for s in held if rank.get(s, np.inf) > params['hold_rank']} if len(rank) else set()
        n_free = params['n_pos'] - len(held) + len(sells)
        recent_high = close.iloc[-min(params['horizons']):].max()
        ok = close.iloc[-1] >= (1 - params['trail_stop']) * recent_high
        buys = [s for s in rank[rank <= params['n_pos']].sort_values().index
                if s not in held and (ok[s] or not intact)][:max(n_free, 0)]
        scale = task2._basket_vol_scale(close, top, state) if volscale else 1.0
        base_w = min(1.0 / params['n_pos'], 0.15)
        if sizing == 'fill' and n_free > 0:
            # cash expected after tomorrow's sells, valued at today's close, spread over the free slots
            free = portfolio['cash'] + sum(held[s]['value'] for s in sells)
            base_w = min(0.15, max(base_w, free / portfolio['value'] / n_free))
        weight = base_w * scale
        out += [{'symbol': s, 'side': 'sell', 'type': 'market'} for s in sorted(sells)]
        out += [{'symbol': s, 'side': 'buy', 'type': 'market', 'weight': weight} for s in buys]
        if stop:
            for s, p in held.items():
                if s not in sells:
                    peak = hist['close'][s].loc[p['entry_date']:].max()
                    out.append({'symbol': s, 'side': 'sell', 'type': 'stop', 'trigger': float(peak * (1 - params['trail_stop']))})
        return out
    return types.SimpleNamespace(orders=orders, PARAMS=P0)


T2_VARIANTS = {
    'submitted': {},
    'no volatility sizing': dict(volscale=False),
    'fill free cash (with vol sizing)': dict(sizing='fill'),
    'fill free cash (no vol sizing)': dict(sizing='fill', volscale=False),
    'no near-high entry check': dict(intact=False),
    'no trailing stop': dict(stop=False),
    'no regime switch': dict(regime=False),
    'n_pos 10 (weight 10%)': dict(params={'n_pos': 10, 'hold_rank': 20}),
    'n_pos 12 (weight 8.3%)': dict(params={'n_pos': 12, 'hold_rank': 24}),
    'hold_rank 45': dict(params={'hold_rank': 45}),
}

_D = None


def _t2_job(args):
    global _D
    name, lab, k, cm = args
    if _D is None:
        _D = C.t2_data('full')
    m = t2_module(**T2_VARIANTS[name])
    res = H.task2_backtest(delayed(m, k), _D, dict(m.PARAMS), H.T2_START, None, cost=H.T2_COST * cm)
    s, eq = H.task2_stats(res)
    out = {x: s[x] for x in ('sharpe', 'cagr', 'max_dd', 'trades', 'time_in_market')}
    if lab == 'base':
        d = eq.pct_change().dropna()
        g = res['gross']
        out['turnover_per_yr'] = s.get('turnover_per_yr')
        out['yearly'] = s['yearly']
        out['gross_when_invested'] = float(g[g > 0.01].mean())
        out['sharpe_ex_2023'] = float(d[d.index.year != 2023].mean() / d[d.index.year != 2023].std() * np.sqrt(252))
    return name, lab, out


def main():
    t = time.time()
    t1 = t1_table()
    jobs = [(n, lab, k, cm) for n in T2_VARIANTS
            for lab, k, cm in (('base', 0, 1), ('delay1', 1, 1), ('delay2', 2, 1), ('cost2x', 0, 2))]
    t2 = {}
    with ProcessPoolExecutor(3, mp_context=mp.get_context('spawn')) as ex:
        for name, lab, out in ex.map(_t2_job, jobs):
            t2.setdefault(name, {})[lab] = out
    json.dump({'task1': t1, 'task2': t2}, open(os.path.join(OUT, 'ablation.json'), 'w'), indent=1, default=float)
    for task, rows in (('Task 1', t1), ('Task 2', t2)):
        print('\n%s | Sharpe | CAGR | MaxDD | trades | delay1 | delay2 | 2x cost' % task)
        for n, r in rows.items():
            b = r['base']
            print('%-34s %6.3f %7.2f%% %7.2f%% %5d %6.2f %6.2f %6.2f' % (
                n, b['sharpe'], 100 * b['cagr'], 100 * b['max_dd'], b['trades'],
                r['delay1']['sharpe'], r['delay2']['sharpe'], r['cost2x']['sharpe']))
    print('\nruntime %.0f s' % (time.time() - t))


if __name__ == '__main__':
    main()
