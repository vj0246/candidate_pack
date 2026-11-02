"""Audit A1, Task 2: future-listing / future-noise causality, parameter surface, concentration, survivorship,
corporate actions, fair null, EW+regime benchmark and DSR. Uses at most 2 worker processes.
Run: python -m research.audit.a1_t2 [path]   (default task2.py). Writes research/audit/a1_t2_<name>.json."""
import copy
import importlib.util
import json
import math
import os
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import harness_public as H  # noqa: E402
from research.audit.a1_t1 import dsr, sr  # noqa: E402

OUT = os.path.join(ROOT, 'research', 'audit')
PATH = 'task2.py'
_D = None


def D_full():
    global _D
    if _D is None:
        pk = os.path.join(OUT, '_t2_D.pkl')
        if os.path.exists(pk):
            _D = pd.read_pickle(pk)
        else:
            _D = H.load_stocks([os.path.join(ROOT, 'data', 'stocks_daily_train_2021-04-26_2024-06-30.csv')],
                               [os.path.join(ROOT, 'data', 'nifty50_daily_2021-04-26_2024-06-30.csv')])
            pd.to_pickle(_D, pk)
    return _D


def load(path, tag):
    p = path if os.path.isabs(path) else os.path.join(ROOT, path)
    spec = importlib.util.spec_from_file_location(os.path.basename(p)[:-3] + '_' + tag, p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def run(job):
    """job = dict(kind, path, params?, cols?, end?, seed?, perturb?)"""
    D = D_full()
    m = load(job['path'], str(abs(hash(json.dumps(job, default=str))) % 10 ** 8))
    P = dict(m.PARAMS); P.update(job.get('params', {}))
    if 'horizons' in P: P['horizons'] = tuple(P['horizons'])
    if job.get('cols') is not None:
        D = {k: (v if k == 'nifty' else v[job['cols']]) for k, v in D.items()}
    if job.get('perturb'):
        cut = pd.Timestamp(job['perturb']); rng = np.random.default_rng(5)
        D = {k: v.copy() for k, v in D.items()}
        after = D['close'].index > cut
        for k in ('open', 'high', 'low', 'close'):
            D[k].loc[after] = D[k].loc[after].to_numpy() * np.exp(rng.normal(0, 0.2, D[k].loc[after].shape))
        D['volume'].loc[after] = D['volume'].loc[after].to_numpy() * rng.uniform(0, 3, D['volume'].loc[after].shape)
        # a brand-new symbol that only exists after the cutoff, very liquid and trending hard
        for k in ('open', 'high', 'low', 'close', 'volume'):
            D[k]['ZZFAKE'] = np.nan
        n = after.sum(); px = 100 * np.exp(np.cumsum(np.full(n, 0.01)))
        for k in ('open', 'high', 'low', 'close'):
            D[k].loc[after, 'ZZFAKE'] = px
        D['volume'].loc[after, 'ZZFAKE'] = 1e8
    if job.get('seed') is not None:
        orig = m._scores; seed = job['seed']

        def rnd(*a, **k):
            s = orig(*a, **k)
            return pd.Series([np.random.default_rng([seed, zlib.crc32(x.encode())]).random() for x in s.index], index=s.index, dtype=float)
        m._scores = rnd
    log = []
    if job.get('record'):
        o = m.orders

        def rec(date, hist, portfolio, params, state):
            out = o(date, hist, portfolio, params, state)
            log.append((str(date.date()), copy.deepcopy(out)))
            return out
        m.orders = rec
    res = H.task2_backtest(m, D, P, H.T2_START, job.get('end'))
    eq = res['eq']; d = eq.pct_change().dropna()
    T = res['trades']
    return dict(name=job['name'], d=d, eq=eq, trades=T, log=log)


def main(path):
    global PATH
    PATH = path; name = os.path.splitext(os.path.basename(path))[0]
    D = D_full(); cols = list(D['close'].columns); R = {'file': path}
    first = D['close'].apply(lambda s: s.first_valid_index())
    jobs = [dict(name='base', path=path, record=True)]
    # causality: drop symbols that list after the cutoff (column existence must carry no information)
    for cut in ('2022-09-30', '2023-09-29'):
        keep = [c for c in cols if first[c] is not None and first[c] <= pd.Timestamp(cut)]
        jobs.append(dict(name='nofuture_' + cut, path=path, cols=keep, end=cut, record=True))
        jobs.append(dict(name='trunc_' + cut, path=path, end=cut, record=True))
    jobs.append(dict(name='noise_2023-03-31', path=path, perturb='2023-03-31', record=True))
    # parameter surface
    for hr in (20, 30, 45):
        for ts in (0.12, 0.15, 0.20):
            jobs.append(dict(name='g1_hr%d_ts%.2f' % (hr, ts), path=path, params=dict(hold_rank=hr, trail_stop=ts)))
    for npos in (10, 12, 15):
        for rd in (75, 100, 125):
            jobs.append(dict(name='g2_np%d_rd%d' % (npos, rd), path=path, params=dict(n_pos=npos, regime_days=rd)))
    for hz in ((42, 126, 189), (84, 126, 189), (63, 126, 252), (63, 126), (126, 189)):
        jobs.append(dict(name='hz_' + '-'.join(map(str, hz)), path=path, params=dict(horizons=list(hz))))
    # survivorship: names already liquid at the window start
    c, v = D['close'], D['volume']; i = c.index.searchsorted(pd.Timestamp('2022-03-01')) - 1
    tv = (c * v).iloc[i - 59:i + 1]; early = list(tv.columns[(tv.median() >= 1e8) & (tv.count() >= 40)])
    jobs.append(dict(name='early', path=path, cols=early))
    R['early_universe_n'] = len(early)
    # fair null: persistent random ranks keyed by symbol
    for sd in range(16):
        jobs.append(dict(name='null%d' % sd, path=path, seed=sd + 100))
    with ProcessPoolExecutor(2) as ex:
        out = {r['name']: r for r in ex.map(run, jobs)}

    b = out['base']; d = b['d']; eq = b['eq']; T = b['trades']
    R['official'] = dict(sharpe=sr(d), max_dd=float((eq / eq.cummax() - 1).min()), trades=len(T))
    # causality comparisons
    caus = {}
    for nm in [k for k in out if k.startswith(('nofuture', 'trunc', 'noise'))]:
        x = out[nm]; L = dict(x['log']); Lb = dict(b['log'])
        cut = nm.split('_')[1]
        days = [k for k in L if k <= cut]
        mism = [k for k in days if json.dumps(L[k], sort_keys=True, default=str) != json.dumps(Lb.get(k), sort_keys=True, default=str)]
        e1 = x['eq'][x['eq'].index <= cut]; e0 = b['eq'].reindex(e1.index)
        caus[nm] = dict(days=len(days), order_mismatch=len(mism), first=mism[:3], max_eq_diff=float((e1 - e0).abs().max()))
    R['causality'] = caus
    # surface
    R['grid'] = {k: dict(sharpe=sr(x['d']), max_dd=float((x['eq'] / x['eq'].cummax() - 1).min())) for k, x in out.items()
                 if k.startswith(('g1', 'g2', 'hz'))}
    R['early'] = dict(sharpe=sr(out['early']['d']), max_dd=float((out['early']['eq'] / out['early']['eq'].cummax() - 1).min()))
    # concentration
    tr = T.ret.to_numpy(); srt = np.sort(tr)[::-1]
    R['top10_trade_share'] = float(srt[:10].sum() / tr.sum())
    pnl = (T.ret * 1.0)  # per-trade return; symbol P&L share by summed returns (weights roughly equal)
    bysym = T.groupby('symbol').ret.sum().sort_values(ascending=False)
    R['top5_symbols'] = {k: float(v) for k, v in bysym.head(5).items()}
    R['top5_symbol_share'] = float(bysym.head(5).sum() / bysym.sum())
    R['year_sharpe'] = {str(y): sr(g) for y, g in d.groupby(d.index.year)}
    R['sharpe_ex2023'] = sr(d[d.index.year != 2023])
    R['sharpe_before_2023-04'] = sr(d[:'2023-03-31']); R['sharpe_from_2023-04'] = sr(d['2023-04-01':])
    lr = np.log1p(d)
    R['logret_share_2023-04_on'] = float(lr['2023-04-01':].sum() / lr.sum())
    R['sharpe_drop_top10_days'] = sr(d.drop(d.nlargest(10).index))
    entry_day = T.groupby('entry_date').ret.sum().sort_values(ascending=False)
    R['top_entry_days'] = {str(k.date()): float(v) for k, v in entry_day.head(3).items()}
    R['exits_by_reason'] = T.why.value_counts().to_dict()
    # corporate actions
    R['SPLPETRO_trades'] = T[T.symbol == 'SPLPETRO'][['entry_date', 'exit_date', 'ret']].astype(str).to_dict('records')
    R['worst_trades'] = T.nsmallest(5, 'ret')[['symbol', 'entry_date', 'exit_date', 'ret', 'why']].astype(str).to_dict('records')
    # stop exits that gapped through the trigger (open below trigger): the exposure to overnight jumps incl. ex-dividend
    O = D['open']; gaps = 0; gap_list = []
    for _, t in T[T.why == 'stop'].iterrows():
        e = t.exit_date; s = t.symbol
        prev = D['close'][s].loc[:e].iloc[-2]
        if O.at[e, s] / prev - 1 < -0.05: gaps += 1; gap_list.append((s, str(e.date()), float(O.at[e, s] / prev - 1)))
    R['stop_exits_with_open_gap_below_-5pct'] = dict(n=gaps, of=int((T.why == 'stop').sum()), examples=gap_list[:8])
    # fair null
    nulls = [out[k] for k in out if k.startswith('null')]
    per = [('full', '2000', '2100'), ('2022', '2022-03-01', '2022-12-31'), ('2023Q1-Q3', '2023-01-01', '2023-09-30'), ('2023Q4-2024', '2023-10-01', '2024-06-30')]
    fn = {}
    for lab, a, z in per:
        sa = sr(d[a:z]); sn = np.array([sr(x['d'][a:z]) for x in nulls])
        diffs = np.array([sr(d[a:z]) - sr(x['d'][a:z]) for x in nulls])
        fn[lab] = dict(actual=sa, null_median=float(np.median(sn)), null_p90=float(np.percentile(sn, 90)), increment=sa - float(np.median(sn)),
                       frac_null_below=float((sn < sa).mean()))
    R['fair_null'] = fn; R['null_trades_median'] = float(np.median([len(x['trades']) for x in nulls]))
    # active vs the median null path (daily): t-stat of the increment
    nm = pd.concat([x['d'] for x in nulls], axis=1).mean(axis=1)
    act = d - nm
    R['active_vs_mean_null'] = dict(ir_ann=sr(act), tstat=float(act.mean() / act.std() * np.sqrt(len(act))), corr=float(np.corrcoef(d, nm)[0, 1]))
    # EW all-liquid + same regime benchmark (close to close, signal at t-1: NOT implementable, a beta reference)
    m = load(path, 'bench'); C = D['close']; V = D['volume']
    rets = C.pct_change(fill_method=None)
    dates = C.index[C.index >= pd.Timestamp('2022-03-01')]
    bench = []
    for t in dates:
        j = C.index.get_loc(t)
        cl = C.iloc[max(0, j - 260):j]; vl = V.iloc[max(0, j - 260):j]
        on = m._risk_on(cl, 100)
        tvv = (cl.iloc[-60:] * vl.iloc[-60:]); liq = (tvv.median() >= 1e8) & (tvv.count() >= 40)
        bench.append(float(rets.iloc[j][liq[liq].index].clip(-0.2, 0.2).mean()) if on else 0.0)
    bench = pd.Series(bench, index=dates).reindex(d.index).fillna(0.0)
    X = np.c_[np.ones(len(d)), bench.to_numpy()]; beta = np.linalg.lstsq(X, d.to_numpy(), rcond=None)[0]
    resid = d.to_numpy() - X @ beta
    se = np.sqrt(np.sum(resid ** 2) / (len(d) - 2) * np.linalg.inv(X.T @ X)[0, 0])
    R['ew_regime_bench'] = dict(sharpe=sr(bench), corr=float(np.corrcoef(d, bench)[0, 1]), beta=float(beta[1]),
                                alpha_ann=float(beta[0] * 252), alpha_t=float(beta[0] / se), ir_vs_bench=sr(d - bench))
    # DSR
    gsr = np.array([v['sharpe'] for v in R['grid'].values()])
    R['grid_sr_std_ann'] = float(gsr.std(ddof=1))
    v_null = 1.0 / (len(d) - 1); v_emp = (gsr.std(ddof=1) / np.sqrt(252)) ** 2
    R['dsr'] = {}
    for N in (30, 100, 200):
        R['dsr']['N=%d, V=null sampling' % N] = dsr(d, N, v_null)
        R['dsr']['N=%d, V=grid dispersion' % N] = dsr(d, N, v_emp)
    act_b = d - bench
    for N in (30, 100):
        R['dsr']['active vs EW+regime, N=%d, V=null' % N] = dsr(act_b, N, 1.0 / (len(d) - 1))
    fnm = os.path.join(OUT, 'a1_t2_%s.json' % name)
    json.dump(R, open(fnm, 'w'), indent=1, default=str)
    print(json.dumps(R, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'task2.py')
