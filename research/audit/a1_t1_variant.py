"""Audit of a Task 1 R-variant: look-ahead (truncation + future noise), official stats, paired block bootstrap of the
Sharpe difference vs task1.py, 09:15-print staleness check, deflated Sharpe. Single process.
Run: python -m research.audit.a1_t1_variant research/variants/t1_R1_exit915open.py"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import harness_public as H  # noqa: E402
from research.audit.a1_t1 import dsr, load, sr  # noqa: E402

OUT = os.path.join(ROOT, 'research', 'audit')


def lookahead(m, B, P, full, seed=11, n_trunc=300, n_noise=30):
    rng = np.random.default_rng(seed)
    day = B.index.normalize(); hh = B.index.hour * 100 + B.index.minute
    first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); last = np.r_[first[1:] - 1, len(B) - 1]
    special = np.flatnonzero(np.isin(hh, [1430, 1500, 1515]))
    cuts = sorted(set(int(x) for x in np.r_[rng.integers(250, len(B) - 1, n_trunc), rng.choice(first[first > 250], 40),
                                             rng.choice(last[last > 250], 40), rng.choice(special[special > 250], 60)]))
    fv = full.to_numpy(); bad = []
    for k in cuts:
        if not np.array_equal(H.task1_positions(m, B.iloc[:k + 1], P).to_numpy(), fv[:k + 1]): bad.append(str(B.index[k]))
    badn = []
    for k in sorted(rng.choice(np.arange(250, len(B) - 30), n_noise, replace=False)):
        Bn = B.copy(); n = len(B) - k - 1; lvl = B.close.iloc[k]
        walk = lvl * np.exp(np.cumsum(rng.normal(0, 0.01, n))); o = np.r_[lvl, walk[:-1]]
        Bn.iloc[k + 1:, :] = np.c_[o, np.maximum(o, walk), np.minimum(o, walk), walk]
        if not np.array_equal(H.task1_positions(m, Bn, P).to_numpy()[:k + 1], fv[:k + 1]): badn.append(str(B.index[k]))
    return dict(trunc_cuts=len(cuts), trunc_mismatch=bad[:5], n_trunc_bad=len(bad), noise_cuts=n_noise, noise_mismatch=badn)


def main(path):
    B = H.load_bars(os.path.join(ROOT, 'data', 'nifty50_15min_train_2017-04-03_2022-01-31.csv'))
    ex = H.load_expiries(os.path.join(ROOT, 'data', 'nifty_monthly_expiries_2017-01_2022-01.csv'))
    mv = load(path, 'v'); mb = load('task1.py', 'b')
    Pv, Pb = dict(mv.PARAMS), dict(mb.PARAMS)
    wv = H.task1_positions(mv, B, Pv); wb = H.task1_positions(mb, B, Pb)
    rv = H.task1_backtest(B, wv.values, ex); rb = H.task1_backtest(B, wb.values, ex)
    sv = H.task1_stats(rv)[0]; sb = H.task1_stats(rb)[0]
    R = {'file': path, 'official': {k: sv[k] for k in ('sharpe', 'cagr', 'max_dd', 'trades', 'win_rate')},
         'base_official_sharpe': sb['sharpe'], 'harness_lookahead_check': H.lookahead_check(mv, B, Pv, wv)}
    R['lookahead'] = lookahead(mv, B, Pv, wv)
    dv, db = rv['daily'], rb['daily']
    R['same_entries'] = sorted(t for t, _ in rv['trades']) == sorted(t for t, _ in rb['trades'])
    R['corr_daily'] = float(np.corrcoef(dv, db)[0, 1])
    # paired stationary block bootstrap of the Sharpe difference (20-day blocks)
    rng = np.random.default_rng(3); n = len(dv); X = np.c_[dv.to_numpy(), db.to_numpy()]; diffs = []
    for _ in range(2000):
        idx = []
        while len(idx) < n:
            s = rng.integers(0, n); idx.extend(range(s, min(s + 20, n)))
        Y = X[np.array(idx[:n])]
        diffs.append(sr(Y[:, 0]) - sr(Y[:, 1]))
    diffs = np.array(diffs)
    R['sharpe_diff'] = dict(point=sr(dv) - sr(db), boot_p05=float(np.percentile(diffs, 5)), boot_p50=float(np.median(diffs)),
                            boot_p95=float(np.percentile(diffs, 95)), frac_le0=float((diffs <= 0).mean()))
    # by-year difference
    R['year_diff'] = {str(y): sr(dv[dv.index.year == y]) - sr(db[db.index.year == y]) for y in sorted(set(dv.index.year))}
    # staleness of the 09:15 print on held nights: does the 09:15 bar continue (stale) or reverse (overshoot) the gap?
    o, c = B.open.to_numpy(), B.close.to_numpy(); hh = B.index.hour * 100 + B.index.minute
    day = B.index.normalize(); nd = np.r_[True, day[1:] != day[:-1]]
    held = np.r_[False, rb['pos'].to_numpy()[:-1] > 0] & nd       # first bar of a morning after a held night
    gap = o[held] / c[np.flatnonzero(held) - 1] - 1; bar = c[held] / o[held] - 1
    allm = nd.copy(); allm[0] = False
    gap_a = o[allm] / c[np.flatnonzero(allm) - 1] - 1; bar_a = c[allm] / o[allm] - 1
    R['bar0915_vs_gap'] = dict(held_n=int(held.sum()), held_corr=float(np.corrcoef(gap, bar)[0, 1]),
                               held_bar_mean_bp=float(bar.mean() * 1e4), held_bar_t=float(bar.mean() / bar.std() * np.sqrt(len(bar))),
                               held_bar_sd_bp=float(bar.std() * 1e4), held_gap_sd_bp=float(gap.std() * 1e4),
                               all_corr=float(np.corrcoef(gap_a, bar_a)[0, 1]),
                               all_bar_mean_bp=float(bar_a.mean() * 1e4),
                               bar_after_big_up_gap_bp=float(bar[gap > 0.005].mean() * 1e4), n_big_up=int((gap > 0.005).sum()),
                               bar_after_big_down_gap_bp=float(bar[gap < -0.005].mean() * 1e4), n_big_down=int((gap < -0.005).sum()))
    R['dsr'] = {('N=%d' % N): dsr(dv, N, 1.0 / (len(dv) - 1)) for N in (30, 100, 200)}
    json.dump(R, open(os.path.join(OUT, 'a1_' + os.path.basename(path)[:-3] + '.json'), 'w'), indent=1, default=str)
    print(json.dumps(R, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv[1])
