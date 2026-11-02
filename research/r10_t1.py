"""Loop 10 Task 1 driver: profile a variant against task1.py with the existing pipeline and scorecard functions.
Usage: python -m research.r10_t1 research/variants/<file>.py
Prints the rule v1 measures, the rule v3 robustness measures and the profile, for baseline and variant; also the
neighbourhood without t_out (for variants where the t_out neighbour is moot). All numbers after harness costs."""
import json
import os
import sys

os.environ['HOLDOUT_UNLOCK'] = '1'
from research import scorecard as SC  # noqa: E402
from research.pipeline import t1_profile  # noqa: E402

NO_TOUT = {k: v for k, v in SC.T1_NEIGH.items() if k != 't_out'}


def one(path):
    r = SC.task1(path)
    m = SC.load(path)
    old = getattr(m, 'NEIGHBORS', None)
    # neighbourhood without t_out: temporarily override via a module attribute on a fresh load inside task1
    SC_T1 = SC.T1_NEIGH
    SC.T1_NEIGH = NO_TOUT
    try:
        r2 = SC.task1(path)
    finally:
        SC.T1_NEIGH = SC_T1
    r['neigh_mean_no_tout'], r['neigh_min_no_tout'] = r2['neigh_mean'], r2['neigh_min']
    p = t1_profile(os.path.basename(path), path, None)
    r['profile'] = p
    return r


def row(r):
    p = r['profile']
    return {
        'sharpe': r['sharpe'], 'cagr': r['cagr'], 'max_dd': r['max_dd'], 'trades': p['base']['trades'],
        'trades_yr': r['trades_yr'], 'time_in_mkt': p['base']['time_in_market'], 'turnover_yr': p['base']['turnover_per_yr'],
        'cost_drag_pts': 100 * p['cost_drag_cagr_pts'], 'avg_trade': p['base']['avg_trade'], 'win': p['base']['win_rate'],
        'wf_oos': r['wf_oos'], 'neigh_mean': r['neigh_mean'], 'neigh_min': r['neigh_min'],
        'neigh_mean_no_tout': r['neigh_mean_no_tout'], 'neigh_min_no_tout': r['neigh_min_no_tout'],
        'year_min': r['year_min'], 'delay1': r['delay1'], 'delay2': r['delay2'], 'cost2x': r['cost2x'],
        'ex_best_year': p['sharpe_ex_best_year'], 'gap_pnl': p['pnl_overnight_gap'], 'intraday_pnl': p['pnl_intraday'],
        'year_ret': p['yearly_return'], 'year_sharpe': r['year_sharpe'],
    }


if __name__ == '__main__':
    base, var = row(one('task1.py')), row(one(sys.argv[1]))
    for k in base:
        b, v = base[k], var[k]
        if isinstance(b, dict):
            print('%-20s base %s' % (k, {a: round(x, 3) for a, x in b.items()}))
            print('%-20s var  %s' % ('', {a: round(x, 3) for a, x in v.items()}))
        else:
            print('%-20s base %9.4f   var %9.4f   diff %+8.4f' % (k, b, v, v - b))
    json.dump({'base': base, 'variant': var}, open(os.path.join(SC.OUT, 'r10_t1_%s.json' % os.path.splitext(os.path.basename(sys.argv[1]))[0]), 'w'), indent=1)
