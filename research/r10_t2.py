"""Loop 10 Task 2 driver: one variant through the pipeline stress runs, the scorecard proxies (8 half-universes,
one-step neighbours, 2x cost, early-liquid universe) and the fair null (24 persistent-rank seeds), in one pool of 3
workers. Rebalance-offset runs are skipped: with daily evaluation they are identical to the base run.
Usage: python -m research.r10_t2 research/variants/<file>.py
Baseline numbers come from research/out/pipeline.json, scorecard_t2_final.json and fairnull_final.json (same code,
same seeds). All numbers after harness costs."""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np  # noqa: E402

from research import common as C  # noqa: E402
from research import fairnull as FN  # noqa: E402
from research import pipeline as PL  # noqa: E402
from research import scorecard as SC  # noqa: E402

_D = None


def _trades_job(path):
    global _D
    if _D is None:
        _D = C.t2_data('full')
    m = SC.load(path)
    res = C.H.task2_backtest(m, _D, m.PARAMS, C.H.T2_START, None)
    T = res['trades']
    out = {'n': len(T), 'by_why': {k: {'n': int(len(g)), 'mean_ret': float(g.ret.mean()), 'median_days': float(g.days.median())}
                                   for k, g in T.groupby('why')},
           'held_le5': int((T.days <= 5).sum()), 'held_le5_mean_ret': float(T[T.days <= 5].ret.mean()),
           'avg_hold_days': float(T.days.mean())}
    return out


def run(kind, args):
    if kind == 'pl':
        return PL._t2_job(args)
    if kind == 'sc':
        return SC._t2_job(args)
    if kind == 'fn':
        return FN._job(args)
    return _trades_job(args)


def _run(x):
    return x[0], x[1], run(x[1], x[2])


def main(path, workers=3):
    C.t2_all()                                     # build the cache once, before the pool
    m = SC.load(path); P = dict(m.PARAMS)
    D = C.t2_data('full'); cols = list(D['close'].columns)
    c, v = D['close'], D['volume']; i = c.index.searchsorted(np.datetime64('2022-03-01')) - 1
    tv = (c * v).iloc[i - 59:i + 1]; early = list(tv.columns[(tv.median() >= 1e8) & (tv.count() >= 40)])
    jobs = [('trades', 'tr', path)]
    for lab, k, cm in (('base', 0, 1), ('delay1', 1, 1), ('delay2', 2, 1), ('cost2x', 0, 2), ('cost0', 0, 0)):
        jobs.append((lab, 'pl', ('v', path, lab, k, cm)))
    jobs.append(('early', 'sc', (path, P, early, 0, 1.0)))
    for sd in range(8):
        rng = np.random.default_rng(1000 + sd)
        jobs.append(('half%d' % sd, 'sc', (path, P, sorted(rng.choice(cols, len(cols) // 2, replace=False).tolist()), 0, 1.0)))
    for j, q in enumerate(SC.neighbours(P, getattr(m, 'NEIGHBORS', SC.T2_NEIGH))[1:]):
        jobs.append(('nb%d' % j, 'sc', (path, q, None, 0, 1.0)))
    jobs.append(('null_act', 'fn', ('v', path, None)))
    for s in range(FN.SEEDS):
        jobs.append(('null%d' % s, 'fn', ('v', path, s)))
    t = time.time()
    with ProcessPoolExecutor(workers) as ex:
        R = {k: r for k, _, r in ex.map(_run, jobs)}
    pl = {lab: R[lab][2] for lab in ('base', 'delay1', 'delay2', 'cost2x', 'cost0')}
    extra = R['base'][3]
    halves = [R['half%d' % s] for s in range(8)]
    nbs = [k for k in R if k.startswith('nb')]
    FN.CANDS = {'v': path}
    nul = FN.summarize([R['null_act']] + [R['null%d' % s] for s in range(FN.SEEDS)])['v']
    out = {'pipeline': pl, 'extra': extra, 'trades': R['trades'],
           'early': R['early']['sharpe'],
           'halves_median': float(np.median([x['sharpe'] for x in halves])), 'halves_min': float(min(x['sharpe'] for x in halves)),
           'halves_worst_dd': float(min(x['max_dd'] for x in halves)),
           'neigh_mean': float(np.mean([pl['base']['sharpe']] + [R[k]['sharpe'] for k in nbs])),
           'neigh_min': float(min([pl['base']['sharpe']] + [R[k]['sharpe'] for k in nbs])),
           'neigh_worst_dd': float(min([pl['base']['max_dd']] + [R[k]['max_dd'] for k in nbs])),
           'fairnull': nul, 'seconds': time.time() - t}
    return out


def baseline():
    P = json.load(open(os.path.join(SC.OUT, 'pipeline.json')))['task2'][0]
    S = json.load(open(os.path.join(SC.OUT, 'scorecard_t2_final.json')))
    F = json.load(open(os.path.join(SC.OUT, 'fairnull_final.json')))['final']
    return {'pipeline': {k: P[k] for k in ('base', 'delay1', 'delay2', 'cost2x', 'cost0')},
            'extra': {k: P[k] for k in ('turnover_per_yr', 'yearly_return', 'yearly_sharpe', 'best_year', 'sharpe_ex_best_year',
                                        'h1_sharpe', 'h2_sharpe', 'top10_trade_share', 'stop_exit_share', 'avg_gross')},
            'early': S['early'], 'halves_median': S['halves_median'], 'halves_min': S['halves_min'], 'halves_worst_dd': S['halves_worst_dd'],
            'neigh_mean': S['neigh_mean'], 'neigh_min': S['neigh_min'], 'neigh_worst_dd': S['neigh_worst_dd'], 'fairnull': F}


def table(b, v):
    def g(r, k):
        p, e = r['pipeline'], r['extra']
        if k in ('base', 'delay1', 'delay2', 'cost2x', 'cost0'):
            return p[k]['sharpe']
        if k in ('cagr', 'max_dd', 'trades', 'time_in_market', 'avg_hold_days', 'win_rate', 'avg_trade'):
            return p['base'][k]
        if k == 'cost_drag_pts':
            return 100 * (p['cost0']['cagr'] - p['base']['cagr'])
        if k in e:
            return e[k]
        if k.startswith('fn_'):
            lab = k[3:]
            return r['fairnull'][lab]['increment']
        if k == 'fn_worst':
            pass
        return r[k]
    keys = ['base', 'cagr', 'max_dd', 'trades', 'avg_hold_days', 'time_in_market', 'win_rate', 'avg_trade', 'turnover_per_yr',
            'cost_drag_pts', 'delay1', 'delay2', 'cost2x', 'sharpe_ex_best_year', 'halves_median', 'halves_min', 'halves_worst_dd',
            'neigh_mean', 'neigh_min', 'neigh_worst_dd', 'early', 'h1_sharpe', 'h2_sharpe', 'top10_trade_share', 'stop_exit_share']
    rows = [(k, g(b, k), g(v, k)) for k in keys]
    for lab in ['full'] + ['%s..%s' % p for p in FN.PERIODS]:
        rows.append(('null inc ' + lab, b['fairnull'][lab]['increment'], v['fairnull'][lab]['increment']))
    wb = min(b['fairnull']['%s..%s' % p]['increment'] for p in FN.PERIODS)
    wv = min(v['fairnull']['%s..%s' % p]['increment'] for p in FN.PERIODS)
    rows.append(('null worst period', wb, wv))
    for k, x, y in rows:
        print('%-30s base %9.4f   var %9.4f   diff %+8.4f' % (k, x, y, y - x))
    print('yearly ret base', b['extra']['yearly_return'], 'sharpe', b['extra']['yearly_sharpe'])
    print('yearly ret var ', v['extra']['yearly_return'], 'sharpe', v['extra']['yearly_sharpe'])


if __name__ == '__main__':
    path = sys.argv[1]
    v = main(path)
    name = os.path.splitext(os.path.basename(path))[0]
    json.dump(v, open(os.path.join(SC.OUT, 'r10_t2_%s.json' % name), 'w'), indent=1, default=str)
    print('trades:', json.dumps(v['trades']))
    print('null trades actual %d, null median %.0f' % (v['fairnull']['trades_actual'], v['fairnull']['trades_null_median']))
    table(baseline(), v)
    print('(%.0f s)' % v['seconds'])
