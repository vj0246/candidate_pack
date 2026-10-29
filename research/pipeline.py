"""Full backtest pipeline: profiles every strategy with the unmodified harness and writes
research/out/pipeline_report.md (and pipeline.json).

For each strategy: headline stats, base / 1-bar (Task 2: 1-day) delay / 2-bar (2-day) delay / 2x cost, trades,
time in market, overnight exposure (Task 1), holding periods, turnover, cost and carry drag, year-wise results,
best year removed, concentration, Kelly fraction.

Delays: Task 1 shifts the position series by 1 or 2 extra bars before the harness fills it. Task 2 executes each
day's orders 1 or 2 trading days late (a FIFO queue in `state`)."""
import json
import os
import time
import types
from concurrent.futures import ProcessPoolExecutor

os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research import common as C  # noqa: E402
from research.scorecard import load, sr  # noqa: E402

H = C.H
OUT = os.path.join(C.ROOT, 'research', 'out')


# ----------------------------------------------------------------------------------------------- task 1
def _overnight_ungated(bars, p):
    """Baseline: the submitted timing (in at 14:30 decision, out at 09:15 decision) every night, no trend filter."""
    hhmm = bars.index.hour * 100 + bars.index.minute; day = bars.index.normalize()
    nd = np.r_[True, day[1:] != day[:-1]]; w = np.zeros(len(bars)); pos = 0.0; xo = xi = False
    for i in range(len(bars)):
        if nd[i]: xo = xi = False
        if not xo and hhmm[i] >= 915: pos, xo = 0.0, True
        if not xi and hhmm[i] >= 1430: pos, xi = 1.0, True
        w[i] = pos
    return pd.Series(w, index=bars.index)


T1_STRATS = [
    ('T1 submitted: trend-gated overnight hold, up days only', 'task1.py', None),
    ('T1 previous: without the up-day condition', 'research/variants/t1_prev_nodayup.py', None),
    ('T1 alt: single 20-day gate (rejected)', 'research/variants/t1_L5_single20.py', None),
    ('T1 baseline: same timing, every night', None, _overnight_ungated),
    ('T1 baseline: template MA 50/200 crossover', 'task1_template.py', None),
    ('T1 baseline: always long', None, lambda b, p: pd.Series(1.0, index=b.index)),
]


def t1_profile(name, path, fn):
    B = C.t1_bars('full'); ex = C.t1_expiries()
    if path:
        m = load(path); fn, P = m.positions, dict(m.PARAMS)
    else:
        P = {}
    w = H.task1_positions(C.as_module(fn), B, P)
    row = {'name': name, 'params': {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}}
    for lab, kw in (('base', {}), ('delay1', {'delay': 1}), ('delay2', {'delay': 2}), ('cost2x', {'cost_mult': 2}), ('cost0', {'cost_mult': 0})):
        s, res, _ = C.t1_run(fn, P, 'full', bars=B, want=w, **kw)
        row[lab] = {k: s[k] for k in ('sharpe', 'cagr', 'max_dd', 'calmar', 'trades', 'win_rate', 'avg_trade', 'time_in_market', 'turnover_per_yr')}
        if lab == 'base':
            base_res, base_s = res, s
    s, res = base_s, base_res
    d = res['daily']; pos = res['pos'].to_numpy(); yrs = s['years']
    day = res['pos'].index.normalize(); nd = np.r_[True, day[1:] != day[:-1]]; prev = np.r_[0.0, pos[:-1]]
    nights = int((prev[nd] != 0).sum()); n_nights = int(nd.sum()) - 1
    o, c = B.open.to_numpy(), B.close.to_numpy(); pc = np.r_[c[0], c[:-1]]
    gap = np.where(nd, prev * (o / pc - 1), 0.0).sum(); intra = (pos * (c / o - 1)).sum() + np.where(nd, 0.0, prev * (o / pc - 1)).sum()
    runs = np.diff(np.r_[0, (pos != 0).astype(int), 0]); lengths = np.flatnonzero(runs == -1) - np.flatnonzero(runs == 1)
    yr = d.groupby(d.index.year).sum(); best = int(yr.idxmax())
    row.update({
        'years': yrs, 'trades_per_yr': s['trades'] / yrs, 'long_bar_share': float((pos > 0).mean()), 'short_bar_share': float((pos < 0).mean()),
        'nights_held_per_yr': nights / yrs, 'nights_held_share': nights / max(n_nights, 1),
        'avg_hold_bars': float(lengths.mean()) if len(lengths) else 0.0,
        'pnl_overnight_gap': float(gap), 'pnl_intraday': float(intra),
        'carry_drag_per_yr': nights * (H.R_CASH - H.DIV_YIELD) / 252 / yrs,
        'cost_drag_cagr_pts': row['cost0']['cagr'] - row['base']['cagr'],
        'yearly_return': s['yearly'], 'yearly_sharpe': {str(y): sr(g) for y, g in d.groupby(d.index.year) if len(g) > 20},
        'best_year': best, 'sharpe_ex_best_year': sr(d[d.index.year != best]),
        'holdout_2021_sharpe': sr(d[d.index >= '2021-01-01']),
        'kelly_multiple': float(d.mean() / d.var()) if d.var() > 0 else 0.0,
    })
    return row


# ----------------------------------------------------------------------------------------------- task 2
T2_STRATS = [
    ('T2 submitted: raw+residual blend, daily', 'task2.py'),
    ('T2 alt: + skip last month (rejected, rule v3)', 'research/variants/t2_L7b_skip.py'),
    ('T2 alt: residual momentum, weekly (L1c)', 'research/variants/t2_L1c.py'),
    ('T2 alt: raw momentum, weekly, after the fix (L0)', 'research/variants/t2_L0.py'),
    ('T2 baseline: template top-10 by 6-month return, monthly', 'task2_template.py'),
]


def delayed(m, k):
    """Wrap a Task 2 module so each day's orders are executed k trading days later than intended."""
    if k == 0:
        return m

    def orders(date, hist, portfolio, params, state):
        out = m.orders(date, hist, portfolio, params, state.setdefault('inner', {}))
        q = state.setdefault('queue', []); q.append(out)
        return q.pop(0) if len(q) > k else []
    return types.SimpleNamespace(orders=orders, PARAMS=m.PARAMS)


_D = None


def _t2_job(args):
    global _D
    name, path, lab, k, cm = args
    if _D is None:
        _D = C.t2_data('full')
    m = load(path); P = dict(m.PARAMS)
    t = time.time()
    res = H.task2_backtest(delayed(m, k), _D, P, H.T2_START, None, cost=H.T2_COST * cm)
    el = time.time() - t
    s, _ = H.task2_stats(res)
    keep = {k2: s[k2] for k2 in ('sharpe', 'cagr', 'max_dd', 'calmar', 'trades', 'win_rate', 'avg_trade', 'time_in_market', 'avg_hold_days')}
    extra = {}
    if lab == 'base':
        eq = res['eq']; d = eq.pct_change().dropna(); T = res['trades']
        yr = d.groupby(d.index.year).apply(lambda x: (1 + x).prod() - 1); best = int(yr.idxmax())
        pnl = (T.ret / P.get('n_pos', P.get('n_stocks', 15))).sort_values(ascending=False)
        extra = {'turnover_per_yr': s.get('turnover_per_yr'), 'yearly_return': s['yearly'], 'yearly_sharpe': {str(y): sr(g) for y, g in d.groupby(d.index.year)},
                 'best_year': best, 'sharpe_ex_best_year': sr(d[d.index.year != best]),
                 'h1_sharpe': sr(d[d.index <= '2023-09-30']), 'h2_sharpe': sr(d[d.index > '2023-09-30']),
                 'top10_trade_share': float(pnl.iloc[:10].sum() / pnl.sum()) if pnl.sum() else np.nan,
                 'stop_exit_share': float((T.why == 'stop').mean()) if len(T) else 0.0,
                 'avg_gross': float(res['gross'].mean()), 'max_gross': float(res['gross'].max()),
                 'kelly_multiple': float(d.mean() / d.var()), 'runtime_s': el}
    return name, lab, keep, extra


def ew_regime_reference():
    from research.final_eval import ew_regime_baseline
    return ew_regime_baseline(C.t2_data('full'), 100)


# ----------------------------------------------------------------------------------------------- report
def pct(x):
    return '%.1f%%' % (100 * x)


def stress_table(rows, delays=('1-bar delay', '2-bar delay')):
    out = ['| Strategy | Base Sharpe / CAGR / DD | %s | %s | 2x cost | Trades/yr |' % delays, '|---|---|---|---|---|---|']
    for r in rows:
        cell = lambda k: '%.2f / %s / %s' % (r[k]['sharpe'], pct(r[k]['cagr']), pct(r[k]['max_dd']))
        out.append('| %s | %s | %s | %s | %s | %.0f |' % (r['name'], cell('base'), cell('delay1'), cell('delay2'), cell('cost2x'), r['trades_per_yr']))
    return out


if __name__ == '__main__':
    t0 = time.time()
    T1 = [t1_profile(*x) for x in T1_STRATS]
    jobs = [(nm, p, lab, k, cm) for nm, p in T2_STRATS for lab, k, cm in (('base', 0, 1), ('delay1', 1, 1), ('delay2', 2, 1), ('cost2x', 0, 2), ('cost0', 0, 0))]
    with ProcessPoolExecutor(10) as ex:
        R = list(ex.map(_t2_job, jobs))
    T2 = []
    for nm, p in T2_STRATS:
        row = {'name': nm, 'params': {k: (list(v) if isinstance(v, tuple) else v) for k, v in load(p).PARAMS.items()}}
        for name, lab, keep, extra in R:
            if name == nm:
                row[lab] = keep; row.update(extra)
        row['trades_per_yr'] = row['base']['trades'] / 2.32
        row['cost_drag_cagr_pts'] = row['cost0']['cagr'] - row['base']['cagr']
        T2.append(row)
    ew = ew_regime_reference()
    json.dump({'task1': T1, 'task2': T2, 'ew_reference': ew}, open(os.path.join(OUT, 'pipeline.json'), 'w'), indent=1, default=str)

    L = ['# Backtest pipeline report', '', 'Generated by `python -m research.pipeline` from the unmodified harness on the full training files '
         '(Task 1: Apr 2017 to Jan 2022; Task 2: 2 Mar 2022 to 30 Jun 2024). Sharpe as in the harness (Task 1 in excess of 6% '
         'cash; Task 2 against 0). Kelly multiple = mean / variance of daily returns: the leverage that would maximise log growth '
         'if the in-sample mean were known (the rules cap exposure at 1x).', '',
         '## Task 1: stress table (delay = extra 15-minute bars between decision and fill)', ''] + stress_table(T1)
    L += ['', '## Task 1: profile', '', '| Strategy | Direction | Time in market (bars) | Nights held / yr (share) | Avg hold (bars) | Overnight gap P&L | Intraday P&L | Carry drag /yr | Cost drag (CAGR pts) | Win rate | Avg trade | Without best year | 2021 holdout | Kelly multiple |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in T1:
        dr = 'long-only' if r['short_bar_share'] == 0 else 'long-short'
        L.append('| %s | %s | %s | %.0f (%s) | %.1f | %s | %s | %s | %.1f | %s | %s | %.2f (%s) | %.2f | %.0fx |' % (
            r['name'], dr, pct(r['base']['time_in_market']), r['nights_held_per_yr'], pct(r['nights_held_share']), r['avg_hold_bars'],
            pct(r['pnl_overnight_gap']), pct(r['pnl_intraday']), pct(r['carry_drag_per_yr']), 100 * r['cost_drag_cagr_pts'],
            pct(r['base']['win_rate']), '%.2f%%' % (100 * r['base']['avg_trade']), r['sharpe_ex_best_year'], r['best_year'], r['holdout_2021_sharpe'], r['kelly_multiple']))
    L += ['', '## Task 1: year-wise return (Sharpe)', '', '| Strategy | ' + ' | '.join(T1[0]['yearly_return']) + ' |', '|---|' + '---|' * len(T1[0]['yearly_return'])]
    for r in T1:
        L.append('| %s | %s |' % (r['name'], ' | '.join('%s (%.2f)' % (pct(v), r['yearly_sharpe'].get(y, np.nan)) for y, v in r['yearly_return'].items())))
    L += ['', '## Task 2: stress table (delay = orders executed 1 or 2 trading days late)', ''] + stress_table(T2, ('1-day delay', '2-day delay'))
    L += ['| Reference (not implementable, ~300 names): equal-weight all liquid + same regime | %.2f / %s / %s | n/a | n/a | n/a | n/a |' % (ew['sharpe'], pct(ew['cagr']), pct(ew['max_dd']))]
    L += ['', '## Task 2: profile', '', '| Strategy | Avg exposure (max) | Avg hold (days) | Stop exits | Win rate | Avg trade | Turnover /yr | Cost drag (CAGR pts) | Top-10 trade share | Mar 2022-Sep 2023 / Oct 2023-Jun 2024 | Without best year | Kelly multiple | Runtime |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in T2:
        L.append('| %s | %s (%s) | %.0f | %s | %s | %s | %.1fx | %.1f | %s | %.2f / %.2f | %.2f (%s) | %.0fx | %.0f s |' % (
            r['name'], pct(r['avg_gross']), pct(r['max_gross']), r['base']['avg_hold_days'], pct(r['stop_exit_share']), pct(r['base']['win_rate']),
            pct(r['base']['avg_trade']), r['turnover_per_yr'] or 0, 100 * r['cost_drag_cagr_pts'], pct(r['top10_trade_share']),
            r['h1_sharpe'], r['h2_sharpe'], r['sharpe_ex_best_year'], r['best_year'], r['kelly_multiple'], r['runtime_s']))
    L += ['', '## Task 2: year-wise return (Sharpe)', '', '| Strategy | 2022 (from Mar) | 2023 | 2024 (to Jun) |', '|---|---|---|---|']
    for r in T2:
        L.append('| %s | %s |' % (r['name'], ' | '.join('%s (%.2f)' % (pct(v), r['yearly_sharpe'].get(y, np.nan)) for y, v in r['yearly_return'].items())))
    open(os.path.join(OUT, 'pipeline_report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('\n'.join(L)); print('\n(%.0f s)' % (time.time() - t0))
