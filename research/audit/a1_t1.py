"""Audit A1, Task 1: independent look-ahead, odd-session, surface, concentration, data-artefact and DSR checks.
Run: python -m research.audit.a1_t1   (single process). Writes research/audit/a1_t1.json."""
import importlib.util
import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import harness_public as H  # noqa: E402

OUT = os.path.join(ROOT, 'research', 'audit')


def load(path, tag='a'):
    p = os.path.join(ROOT, path)
    spec = importlib.util.spec_from_file_location(os.path.basename(p)[:-3] + '_' + tag, p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def sr(d):
    d = pd.Series(d).dropna()
    return float(d.mean() / d.std() * np.sqrt(252)) if len(d) > 2 and d.std() > 0 else 0.0


def Phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def Phinv(p):
    # Acklam-free: bisection on erf, enough precision for this use
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if Phi(mid) < p: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def dsr(d, n_trials, v_sr_daily):
    """Bailey and Lopez de Prado (2014) deflated Sharpe ratio on daily excess returns d.
    v_sr_daily = variance of the (daily, non-annualised) Sharpe estimates across trials."""
    d = pd.Series(d).dropna(); T = len(d)
    s = d.mean() / d.std(ddof=1)
    g3 = float(((d - d.mean()) ** 3).mean() / d.std(ddof=0) ** 3)
    g4 = float(((d - d.mean()) ** 4).mean() / d.std(ddof=0) ** 4)
    gam = 0.5772156649
    sr0 = math.sqrt(v_sr_daily) * ((1 - gam) * Phinv(1 - 1 / n_trials) + gam * Phinv(1 - 1 / (n_trials * math.e))) if n_trials > 1 else 0.0
    z = (s - sr0) * math.sqrt(T - 1) / math.sqrt(1 - g3 * s + (g4 - 1) / 4 * s ** 2)
    return dict(T=T, sr_ann=s * math.sqrt(252), skew=g3, kurt=g4, sr0_ann=sr0 * math.sqrt(252),
                deflated_sr_ann=(s - sr0) * math.sqrt(252), dsr=Phi(z), psr0=Phi(s * math.sqrt(T - 1) / math.sqrt(1 - g3 * s + (g4 - 1) / 4 * s ** 2)))


def main():
    R = {}
    B = H.load_bars(os.path.join(ROOT, 'data', 'nifty50_15min_train_2017-04-03_2022-01-31.csv'))
    raw = pd.read_csv(os.path.join(ROOT, 'data', 'nifty50_15min_train_2017-04-03_2022-01-31.csv'), parse_dates=['datetime']).set_index('datetime')
    ex = H.load_expiries(os.path.join(ROOT, 'data', 'nifty_monthly_expiries_2017-01_2022-01.csv'))
    m = load('task1.py'); P = dict(m.PARAMS)
    full = H.task1_positions(m, B, P)
    res = H.task1_backtest(B, full.values, ex)
    s, _ = H.task1_stats(res)
    R['official'] = {k: s[k] for k in ('sharpe', 'cagr', 'max_dd', 'trades')}

    # ---------------------------------------------------------------- 1. truncation: whole prefix, 600 cuts
    rng = np.random.default_rng(20261102)
    day = B.index.normalize()
    first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); last = np.r_[first[1:] - 1, len(B) - 1]
    hhmm = B.index.hour * 100 + B.index.minute
    lo = 250
    entry_bars = np.flatnonzero((hhmm == 1430))
    cuts = np.r_[rng.integers(lo, len(B) - 1, 400), rng.choice(first[first > lo], 60), rng.choice(last[last > lo], 60),
                 rng.choice(entry_bars[entry_bars > lo], 80)]
    cuts = sorted(set(int(c) for c in cuts))
    bad = []
    fv = full.to_numpy()
    for k in cuts:
        p = H.task1_positions(m, B.iloc[:k + 1], P).to_numpy()
        if not np.array_equal(p, fv[:k + 1]): bad.append(str(B.index[k]))
    R['truncation'] = dict(cuts=len(cuts), mismatches=len(bad), first_bad=bad[:5])

    # ---------------------------------------------------------------- 2. future-noise injection (bars after t replaced)
    bad = []
    for j, k in enumerate(sorted(rng.choice(np.arange(lo, len(B) - 30), 40, replace=False))):
        Bn = B.copy()
        n = len(B) - k - 1
        lvl = B.close.iloc[k]
        walk = lvl * np.exp(np.cumsum(rng.normal(0, 0.01, n)))      # wild noise, 1% per bar
        o = np.r_[lvl, walk[:-1]] * (1 + rng.normal(0, 0.005, n))
        Bn.iloc[k + 1:, :] = np.c_[o, np.maximum(o, walk) * 1.002, np.minimum(o, walk) * 0.998, walk]
        p = H.task1_positions(m, Bn, P).to_numpy()
        if not np.array_equal(p[:k + 1], fv[:k + 1]): bad.append(str(B.index[k]))
        # variant: drop the rest of the cut day and all later days except 3 random bars with odd timestamps
        if j % 4 == 0:
            tail = B.iloc[k + 1:].sample(3, random_state=j).sort_index()
            Bx = pd.concat([B.iloc[:k + 1], tail])
            p = H.task1_positions(m, Bx, P).to_numpy()
            if not np.array_equal(p[:k + 1], fv[:k + 1]): bad.append('drop@' + str(B.index[k]))
    R['future_noise'] = dict(cutoffs=40, extra_drop_tests=10, mismatches=bad)

    # ---------------------------------------------------------------- 3. odd sessions appended to the train file
    def sess(date, times):
        idx = pd.DatetimeIndex([pd.Timestamp(date + ' ' + t) for t in times])
        lvl = B.close.iloc[-1]
        return pd.DataFrame({'open': lvl, 'high': lvl * 1.001, 'low': lvl * 0.999, 'close': lvl * 1.0005}, index=idx)
    normal = ['%02d:%02d' % divmod(9 * 60 + 15 + 15 * i, 60) for i in range(25)]
    odd = pd.concat([
        sess('2022-02-01', normal),                                   # normal day (uptrend? depends on SMAs)
        sess('2022-02-02', normal[:6] + normal[7:]),                  # missing 10:45 bar
        sess('2022-02-03', [t for t in normal if t != '14:30']),       # missing 14:30 bar -> decide at 14:45
        sess('2022-02-04', ['13:45', '14:00', '14:15', '14:30']),     # 2025-style afternoon Muhurat
        sess('2022-02-05', ['09:15', '09:30', '09:45', '11:30', '11:45', '12:00', '12:15']),  # Saturday special session
        sess('2022-02-07', ['18:15', '18:30', '18:45', '19:00']),     # evening Muhurat
        sess('2022-02-08', ['15:15']),                                # one-bar day
        sess('2022-02-09', normal)])
    odd.loc[odd.index.normalize() == pd.Timestamp('2022-02-04'), 'close'] *= 1.01   # make the Muhurat bars 'up days'
    Bo = pd.concat([B, odd])
    po = H.task1_positions(m, Bo, P)
    ok_hist = np.array_equal(po.to_numpy()[:len(B)], fv)
    pos_o = pd.Series(np.r_[0.0, po.to_numpy()[:-1]], index=Bo.index)  # held position per bar
    R['odd_sessions'] = dict(history_unchanged=ok_hist,
                             want=[(str(t), float(v)) for t, v in po.iloc[len(B) - 1:].items() if True][:80])
    # what the harness charges for the afternoon-Muhurat pattern: entry at 14:30 of a session with no later bar
    ro = H.task1_backtest(Bo, po.values, ex)
    R['odd_sessions']['daily_after'] = {str(k.date()): float(v) for k, v in ro['daily'].iloc[-9:].items()}

    # ---------------------------------------------------------------- 4. parameter surface (up-day version)
    grid = {}
    for nf in (5, 10, 15, 20, 30, 40, 60):
        for ns in (50, 75, 100, 150, 200):
            q = dict(P, n_fast=nf, n_slow=ns)
            w = H.task1_positions(m, B, q)
            grid['%d/%d' % (nf, ns)] = H.task1_stats(H.task1_backtest(B, w.values, ex))[0]['sharpe']
    tgrid = {}
    for ti in (1330, 1400, 1415, 1430, 1445, 1500):
        for to in (915, 930, 945, 1000):
            q = dict(P, t_in=ti, t_out=to)
            w = H.task1_positions(m, B, q)
            tgrid['%d/%d' % (ti, to)] = H.task1_stats(H.task1_backtest(B, w.values, ex))[0]['sharpe']
    R['grid_sma'] = grid; R['grid_time'] = tgrid

    # ---------------------------------------------------------------- 5. concentration
    d = res['daily']
    R['year_sharpe'] = {str(y): sr(g) for y, g in d.groupby(d.index.year)}
    hy = d.groupby([d.index.year, (d.index.month > 6).astype(int)])
    R['halfyear_sharpe'] = {'%dH%d' % (y, h + 1): sr(g) for (y, h), g in hy if len(g) > 20}
    tot = d.sum()
    R['share_2020H2'] = float(d.loc['2020-07-01':'2020-12-31'].sum() / tot)
    R['share_2020'] = float(d.loc['2020'].sum() / tot)
    R['sharpe_ex2020'] = sr(d[d.index.year != 2020])
    R['sharpe_ex2020H2'] = sr(d[~((d.index >= '2020-07-01') & (d.index <= '2020-12-31'))])
    R['sharpe_2017_2019'] = sr(d.loc[:'2019-12-31']); R['sharpe_2021_on'] = sr(d.loc['2021-01-01':])
    tr = np.array([r for _, r in res['trades']])
    srt = np.sort(tr)[::-1]
    R['trades_n'] = len(tr); R['top10_trade_share'] = float(srt[:10].sum() / tr.sum())
    R['top20_trade_share'] = float(srt[:20].sum() / tr.sum())
    R['sharpe_drop_top10_days'] = sr(d.drop(d.nlargest(10).index))
    R['sharpe_drop_top20_days'] = sr(d.drop(d.nlargest(20).index))
    R['trade_tstat'] = float(tr.mean() / tr.std(ddof=1) * np.sqrt(len(tr)))

    # ---------------------------------------------------------------- 6. spot artefacts
    o, c = B.open.values, B.close.values
    nd = np.r_[True, day[1:] != day[:-1]]
    intra_gap = (o[1:] / c[:-1] - 1)[~nd[1:]]
    R['intraday_open_vs_prev_close_bp'] = dict(mean=float(intra_gap.mean() * 1e4), mad=float(np.abs(intra_gap).mean() * 1e4),
                                               p99=float(np.percentile(np.abs(intra_gap), 99) * 1e4))
    first_open = o[nd]; prev_close = np.r_[np.nan, c[np.flatnonzero(nd)[1:] - 1]]
    R['first_open_equals_prev_close_frac'] = float(np.nanmean(np.isclose(first_open[1:], prev_close[1:], rtol=0, atol=0.01)))
    n1 = raw['n_1min'].reindex(B.index)
    R['n_1min_by_hhmm_lt15'] = {int(k): int(v) for k, v in (n1 < 15).groupby(hhmm).sum().items() if v > 0}
    # P&L of the held position by segment: 14:45 -> 15:30 close, close -> 09:15 open, 09:15 bar, 09:15 close -> 09:30 open
    pos = res['pos'].to_numpy(); prev = np.r_[0.0, pos[:-1]]; pc = np.r_[c[0], c[:-1]]
    gap_c = prev * (o / pc - 1); bar_c = pos * (c / o - 1)
    seg = {'session_after_entry': float(bar_c[(hhmm >= 1445)].sum() + gap_c[(hhmm >= 1445) & ~nd].sum()),
           'overnight_gap': float(gap_c[nd].sum()),
           'bar_0915': float(bar_c[hhmm == 915].sum()),
           'gap_0915close_to_0930open': float(gap_c[(hhmm == 930)].sum())}
    R['pnl_segments_sum'] = seg
    # overnight gap size where held: share of gap P&L from nights with |gap| > 1%
    held_night = (prev > 0) & nd
    g = (o / pc - 1)[held_night]
    R['held_nights'] = int(held_night.sum()); R['held_gap_mean_bp'] = float(g.mean() * 1e4)
    R['held_gap_share_abs_gt_1pct'] = float(g[np.abs(g) > 0.01].sum() / g.sum())

    # ---------------------------------------------------------------- 7. deflated Sharpe
    allsr = np.array(list(grid.values()) + list(tgrid.values()))
    v_emp = (allsr.std(ddof=1) / np.sqrt(252)) ** 2
    v_null = 1.0 / (len(d) - 1)     # sampling variance of a daily SR estimate under SR = 0
    out = {}
    for N in (10, 30, 100, 200):
        out['N=%d, V=null sampling' % N] = dsr(d, N, v_null)
        out['N=%d, V=grid dispersion' % N] = dsr(d, N, v_emp)
    R['dsr'] = out; R['grid_sr_std_ann'] = float(allsr.std(ddof=1))
    # previous version (no up-day) for comparison
    mp = load('research/variants/t1_prev_nodayup.py')
    wp = H.task1_positions(mp, B, dict(mp.PARAMS)); rp = H.task1_backtest(B, wp.values, ex)
    R['prev_nodayup_sharpe'] = H.task1_stats(rp)[0]['sharpe']
    R['corr_daily_vs_prev'] = float(np.corrcoef(d, rp['daily'])[0, 1])
    json.dump(R, open(os.path.join(OUT, 'a1_t1.json'), 'w'), indent=1, default=str)
    print(json.dumps(R, indent=1, default=str))


if __name__ == '__main__':
    main()
