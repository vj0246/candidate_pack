"""Automated rule book. Checks a strategy file against every rule in the assignment email, README.md and the harness,
and writes a tick list to research/out/rulebook_<task>.md.

Usage:  python -m research.rulebook t1 task1.py      python -m research.rulebook t2 task2.py
Every check prints PASS or FAIL with its evidence. A strategy is reportable only when every check passes."""
import ast
import io
import os
import sys
import time
import tokenize
from concurrent.futures import ProcessPoolExecutor

os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research import common as C  # noqa: E402
from research.scorecard import load  # noqa: E402

H = C.H
ALLOWED_IMPORTS = {'numpy', 'pandas'}
BANNED_NAMES = {'open', 'read_csv', 'read_pickle', 'read_parquet', 'read_excel', 'read_json', 'load', 'loadtxt',
                'genfromtxt', 'urlopen', 'requests', 'socket', 'subprocess', 'pickle', 'eval', 'exec', '__import__'}
RESULTS = []


def check(cid, rule, ok, evidence):
    RESULTS.append((cid, rule, bool(ok), evidence))
    print('%s %-5s %s | %s' % ('PASS' if ok else 'FAIL', cid, rule, evidence))


# ----------------------------------------------------------------------------------------------- static checks
def code_without_docstrings(src):
    """Source tokens with comments and string literals removed (docstrings may mention dates as prose)."""
    out = []
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type in (tokenize.COMMENT, tokenize.STRING):
            continue
        out.append(tok.string)
    return ' '.join(out)


def static_checks(path, fn_name):
    src = open(path, encoding='utf-8').read()
    tree = ast.parse(src)
    m = load(path)
    P = getattr(m, 'PARAMS', None)
    check('S1', 'PARAMS is a dict with at most 6 entries (README, harness check_params)', isinstance(P, dict) and len(P) <= 6,
          '%d entries: %s' % (len(P), list(P)))
    imps = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imps |= {a.name.split('.')[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            imps.add((n.module or '').split('.')[0])
    check('S2', 'only numpy and pandas imported; requirements.txt pins them (email rule 4)', imps <= ALLOWED_IMPORTS and
          all(x in open(os.path.join(C.ROOT, 'requirements.txt')).read() for x in ('numpy==', 'pandas==')), 'imports: %s' % sorted(imps))
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    bad = sorted(names & BANNED_NAMES)
    check('S3', 'no file reads, network, eval or subprocess anywhere in the file (README)', not bad, 'banned names found: %s' % (bad or 'none'))
    code = code_without_docstrings(src)
    import re
    dates = re.findall(r'(?<![\w.])(19[89]\d|20[0-4]\d)(?![\w.])', code)
    check('S4', 'no hard-coded dates or years in the logic (README, email rule 3)', not dates and 'Timestamp' not in code and 'datetime' not in code,
          'year-like constants in code: %s' % (dates or 'none'))
    rnd = 'random' in names
    check('S5', 'deterministic: no randomness used (README)', not rnd, 'random used: %s' % rnd)
    check('S6', 'entry point %s exists with the template signature' % fn_name, hasattr(m, fn_name), fn_name)
    return m


# ----------------------------------------------------------------------------------------------- task 1
def synth_days(last_ts, last_close, rng):
    """Synthetic future sessions: normal day, Saturday split session, evening Muhurat, 1-bar day, missing 14:30 bar."""
    rows, px = [], last_close
    d0 = (last_ts.normalize() + pd.Timedelta(days=3))

    def add(day, times):
        nonlocal px
        for t in times:
            o = px; c = o * (1 + rng.normal(0, 0.002)); hi = max(o, c) * 1.001; lo = min(o, c) * 0.999
            rows.append((day + pd.Timedelta(hours=t // 100, minutes=t % 100), o, hi, lo, c)); px = c
    normal = [915 + (k // 4) * 100 + (k % 4) * 15 for k in range(25)]
    normal = [t if t % 100 < 60 else t + 40 for t in normal]
    add(d0, normal)
    add(d0 + pd.Timedelta(days=1), [915, 930, 1115, 1130])                  # Saturday split session
    add(d0 + pd.Timedelta(days=3), [1815, 1830, 1845, 1900])                # evening Muhurat
    add(d0 + pd.Timedelta(days=4), [915])                                   # 1-bar day
    add(d0 + pd.Timedelta(days=5), [t for t in normal if t != 1430])        # missing 14:30 bar
    add(d0 + pd.Timedelta(days=6), normal)
    return pd.DataFrame(rows, columns=['datetime', 'open', 'high', 'low', 'close']).set_index('datetime')


def task1(path):
    m = static_checks(path, 'positions')
    P = dict(m.PARAMS); B = C.t1_bars('full'); ex = C.t1_expiries(); mod = C.as_module(m.positions)
    t = time.time(); w = H.task1_positions(mod, B, P); el = time.time() - t
    v = w.to_numpy()
    check('T1', 'one value per bar, only -1/0/+1, no NaN (README interface)', len(w) == len(B) and np.isin(v, [-1, 0, 1]).all(),
          '%d values, set %s' % (len(w), sorted(set(v.tolist()))))
    check('T2', 'max 1x capital, no leverage (email)', np.abs(v).max() <= 1, 'max |position| = %g' % np.abs(v).max())
    check('T3', 'harness look-ahead check (4 truncations)', not H.lookahead_check(mod, B, P, w), 'harness lookahead_check: OK')
    rng = np.random.default_rng(11)
    day = B.index.normalize(); first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); last = np.r_[first[1:] - 1, len(B) - 1]
    cuts = sorted(set(rng.integers(300, len(B) - 1, 150).tolist() + rng.choice(first[first > 300], 50).tolist() + rng.choice(last[last > 300], 50).tolist()))
    bad = [k for k in cuts if not np.array_equal(H.task1_positions(mod, B.iloc[:k + 1], P).to_numpy(), v[:k + 1])]
    check('T4', 'no look-ahead: whole position prefix identical on %d truncations incl. first/last bar of days' % len(cuts), not bad,
          'mismatches: %d' % len(bad))
    bad = []
    for k in rng.integers(1000, len(B) - 500, 6):
        B2 = B.copy(); n = len(B) - k - 1
        noise = B.close.iloc[k] * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
        for col in ('open', 'high', 'low', 'close'):
            B2.iloc[k + 1:, B2.columns.get_loc(col)] = noise * (1 + rng.normal(0, 0.002, n))
        if not np.array_equal(H.task1_positions(mod, B2, P).to_numpy()[:k + 1], v[:k + 1]):
            bad.append(str(B.index[k]))
    check('T5', 'no look-ahead: replacing all future bars with noise leaves past positions unchanged (6 cutoffs)', not bad, 'mismatches: %s' % (bad or 'none'))
    res = H.task1_backtest(B, v, ex)
    pos = res['pos'].to_numpy()
    first_long = int(np.flatnonzero(v != 0)[0]) if (v != 0).any() else -1
    sma_valid = int(np.flatnonzero(~np.isnan(m._sma_of_completed_days(B, max(P.get('n_fast', 0), P.get('n_slow', 0)))))[0]) if hasattr(m, '_sma_of_completed_days') else 0
    check('T6', 'warm-up: flat for the first 200 bars (harness) and until all indicators exist (no position on partial indicators)',
          (pos[:H.T1_WARMUP] == 0).all() and first_long >= sma_valid,
          'first non-zero want at bar %d (%s); longest SMA valid from bar %d; harness forces bars 0-199 flat' % (first_long, B.index[first_long].date(), sma_valid))
    longs, shorts = int((v > 0).sum()), int((v < 0).sum())
    check('T7', 'direction declared: long-only or long-short both allowed for Task 1 (email)', True,
          'long bars %d, short bars %d -> %s' % (longs, shorts, 'long-only' if shorts == 0 else 'long-short'))
    S = synth_days(B.index[-1], B.close.iloc[-1], np.random.default_rng(3))
    B3 = pd.concat([B, S]); w3 = H.task1_positions(mod, B3, P)
    check('T8', 'odd sessions (Saturday split, evening Muhurat, 1-bar day, missing 14:30 bar) run cleanly and leave history unchanged',
          np.isin(w3.to_numpy(), [-1, 0, 1]).all() and np.array_equal(w3.to_numpy()[:len(B)], v), '%d synthetic bars appended; values %s' % (len(S), sorted(set(w3.to_numpy()[len(B):].tolist()))))
    tmp = os.path.join(os.environ.get('CLAUDE_JOB_DIR', C.CACHE), 'tmp', 'synth_hidden.csv')
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    S.reset_index().assign(n_1min=15).to_csv(tmp, index=False)
    B4 = H.load_bars(C.T1_BARS, tmp); w4 = H.task1_positions(mod, B4, P)
    check('T9', 'train + hidden files concatenated by the harness loader: train positions unchanged', np.array_equal(w4.to_numpy()[:len(B)], v),
          'load_bars(train, synthetic) -> %d bars' % len(B4))
    w5 = H.task1_positions(mod, B, P)
    check('T10', 'deterministic: two runs identical', np.array_equal(w5.to_numpy(), v), 'identical')
    check('T11', 'runtime well under 10 minutes (email rule 3)', el < 60, 'positions() %.2f s on %d bars' % (el, len(B)))
    # independent trade reconciliation: every round trip = entry open -> exit open, both sides costed
    o = B.open.to_numpy(); prev = np.r_[0.0, pos[:-1]]
    ent = np.flatnonzero((pos != 0) & (prev == 0)); exi = np.flatnonzero((pos == 0) & (prev != 0))
    exi = exi[exi > ent[0]][:len(ent)]
    mine = [(1 - H.T1_COST) * (o[b] / o[a]) * (1 - H.T1_COST) - 1 if pos[a] > 0 else None for a, b in zip(ent, exi)]
    theirs = [r for _, r in res['trades']][:len(mine)]
    diff = np.nanmax(np.abs(np.array(mine, float) - np.array(theirs, float)))
    check('T12', 'accounting reconciles: each harness round trip equals open(entry) -> open(exit) less 2 x 0.025%', diff < 1e-12,
          '%d trades, max abs diff %.1e' % (len(mine), diff))
    for nm, kw in (('1-bar delay', dict(delay=1)), ('2-bar delay', dict(delay=2)), ('2x cost', dict(cost_mult=2))):
        s = C.t1_run(m.positions, P, 'full', bars=B, want=w, **kw)[0]
        check('T13', 'required stress result computed: %s (email)' % nm, np.isfinite(s['sharpe']),
              'Sharpe %.2f, CAGR %.1f%%, DD %.1f%%' % (s['sharpe'], 100 * s['cagr'], 100 * s['max_dd']))


# ----------------------------------------------------------------------------------------------- task 2
_D = None


def _data():
    global _D
    if _D is None:
        _D = C.t2_data('full')
    return _D


def _t2_run(args):
    """Worker: run the harness with an optional data transform; record every order list."""
    path, kind, k = args
    D = _data(); m = load(path); log = []
    if kind == 'noise':
        rng = np.random.default_rng(int(k))
        cut = D['close'].index[int(k)]
        D = {key: val.copy() for key, val in D.items()}
        for key in ('open', 'high', 'low', 'close'):
            x = D[key]; msk = x.index > cut
            x.loc[msk] = np.exp(rng.uniform(0, 8.5, (msk.sum(), x.shape[1])))
        D['volume'].loc[D['volume'].index > cut] = rng.uniform(0, 1e7, ((D['volume'].index > cut).sum(), D['volume'].shape[1]))
    elif kind == 'reverse':
        cols = list(D['close'].columns)[::-1]; D = {key: (val if key == 'nifty' else val[cols]) for key, val in D.items()}
    elif kind == 'jump':
        D = {key: val.copy() for key, val in D.items()}
    orig = m.orders

    def rec(date, hist, portfolio, params, state):
        out = orig(date, hist, portfolio, params, state)
        log.append((date, sorted(portfolio['positions']), out, portfolio['cash'], portfolio['value']))
        return out
    m.orders = rec
    start = H.T2_START
    if kind == 'short':
        idx = D['close'].index; s0 = int(idx.searchsorted(pd.Timestamp(H.T2_START))) - int(k) - 1   # k+1 rows before the eval start
        D = {key: val.iloc[s0:] for key, val in D.items()}
    if kind == 'jump':
        base = H.task2_backtest(load(path), _data(), load(path).PARAMS, H.T2_START, None)['trades']
        mid = base.iloc[len(base) // 2]; s = mid.symbol; d = mid.entry_date + (mid.exit_date - mid.entry_date) / 2
        msk = D['close'].index >= d
        for key in ('open', 'high', 'low', 'close'):
            D[key].loc[msk, s] = D[key].loc[msk, s] * 0.5
    t = time.time()
    res = H.task2_backtest(m, D, m.PARAMS, start, None)
    return kind, k, res, log, time.time() - t


def task2(path):
    m = static_checks(path, 'orders')
    P = dict(m.PARAMS); D = _data(); idx = D['close'].index
    cuts = [int(idx.searchsorted(pd.Timestamp(x))) for x in ('2022-08-01', '2023-04-18', '2024-01-31')]
    jobs = [(path, 'base', 0), (path, 'base2', 0), (path, 'reverse', 0), (path, 'jump', 0), (path, 'short', 0), (path, 'short', 30)]  # short: 1 / 31 rows before the eval start
    jobs += [(path, 'noise', c) for c in cuts]
    with ProcessPoolExecutor(9) as ex:
        R = {(k, x): (res, log, el) for k, x, res, log, el in ex.map(_t2_run, jobs)}
    res, log, el = R[('base', 0)]
    eq = res['eq']; T = res['trades']; g = res['gross']
    allo = [(d, held, o) for d, held, out, cash, val in log for o in out]
    okschema = all(o.get('side') in ('buy', 'sell') and o.get('type', 'market') in ('market', 'stop') and o.get('symbol') in D['close'].columns
                   and (o['side'] == 'sell' or (np.isfinite(o['weight']) and 0 < o['weight'] <= 0.15))
                   and (o.get('type') != 'stop' or (np.isfinite(o['trigger']) and o['trigger'] > 0)) for d, h, o in allo)
    check('U1', 'every order is well formed: buy/sell, market/stop, known symbol, weight in (0, 15%], finite trigger (README)', okschema,
          '%d orders over %d calls' % (len(allo), len(log)))
    addbuy = [(d, o['symbol']) for d, h, o in allo if o['side'] == 'buy' and o['symbol'] in h]
    check('U2', 'never tries to add to an open position (README)', not addbuy, 'buy orders on held names: %d' % len(addbuy))
    naked = [(d, o['symbol']) for d, h, o in allo if o['side'] == 'sell' and o['symbol'] not in h]
    check('U3', 'long-only: never sells a name it does not hold, no negative weights (email)', not naked and all(o.get('weight', 1) > 0 for _, _, o in allo),
          'sells of unheld names: %d' % len(naked))
    check('U4', 'no leverage: gross exposure <= 100% and cash never negative on any day (email)', g.max() <= 1 + 1e-9 and min(c for *_, c, v in log) >= -1e-12,
          'max gross %.4f, min cash %.6f' % (g.max(), min(c for *_, c, v in log)))
    npos = [len(h) for _, h, *_ in log]
    check('U5', 'at most 15 open positions at any time (README)', max(npos) <= 15, 'max open %d' % max(npos))
    dups = sum(len(out) - len({(o['symbol'], o['side'], o.get('type')) for o in out}) for _, _, out, _, _ in log)
    check('U6', 'no duplicate orders on the same day', dups == 0, 'duplicates %d' % dups)
    bad = []
    for c in cuts:
        r2, l2, _ = R[('noise', c)]; cd = idx[c]
        same_eq = np.array_equal(eq.loc[:cd].to_numpy(), r2['eq'].loc[:cd].to_numpy())
        same_orders = [repr(x[2]) for x in log if x[0] <= cd] == [repr(x[2]) for x in l2 if x[0] <= cd]
        if not (same_eq and same_orders):
            bad.append(str(cd.date()))
    check('U7', 'no look-ahead: replacing all prices and volumes after a cutoff with noise leaves equity and every order up to the cutoff identical (3 cutoffs)',
          not bad, 'mismatches: %s' % (bad or 'none'))
    check('U8', 'deterministic: two runs identical', np.array_equal(eq.to_numpy(), R[('base2', 0)][0]['eq'].to_numpy()), 'identical equity')
    check('U9', 'trading and scoring start only at the evaluation window; 2021 used as indicator warm-up only (email)',
          eq.index[0] >= pd.Timestamp('2022-03-01') and len(T) and T.entry_date.min() >= pd.Timestamp('2022-03-01'),
          'first equity date %s, first entry %s, history rows before start %d' % (eq.index[0].date(), T.entry_date.min().date(), int(idx.searchsorted(pd.Timestamp(H.T2_START)))))
    hmax = max(P['horizons']) if 'horizons' in P else 0
    check('U10', 'warm-up: full indicator definition available at the first decision (longest horizon %d, regime %d days)' % (hmax, P.get('regime_days', 0)),
          int(idx.searchsorted(pd.Timestamp(H.T2_START))) > max(hmax, P.get('regime_days', 0)), 'rows of history at the first call: %d' % int(idx.searchsorted(pd.Timestamp(H.T2_START))))
    sh = [R[('short', k)] for k in (0, 30)]
    check('U11', 'short warm-up (hidden run with little history): runs without error, equity finite', all(np.isfinite(r[0]['eq']).all() for r in sh),
          'starts with 1 and 31 rows of history: final equity %.3f / %.3f' % tuple(r[0]['eq'].iloc[-1] for r in sh))
    rj = R[('jump', 0)][0]
    check('U12', 'a -50% corporate-action gap in a held name is survived (no crash, finite equity)', np.isfinite(rj['eq']).all(),
          'final equity %.3f vs %.3f without the gap' % (rj['eq'].iloc[-1], eq.iloc[-1]))
    rr = R[('reverse', 0)][0]
    check('U13', 'result does not depend on the column (ticker) order', np.allclose(rr['eq'].to_numpy(), eq.to_numpy(), atol=1e-12),
          'max equity diff %.1e' % float(np.max(np.abs(rr['eq'].to_numpy() - eq.to_numpy()))))
    check('U14', 'runtime well under 10 minutes, also for a hidden file about 2x longer (email rule 3)', el < 240,
          'backtest %.0f s (run in parallel with 8 others)' % el)
    s2 = H.task2_stats(H.task2_backtest(load(path), D, P, H.T2_START, None, cost=2 * H.T2_COST))[0]
    check('U15', 'stress result computed: 2x costs', np.isfinite(s2['sharpe']), 'Sharpe %.2f, CAGR %.1f%%, DD %.1f%%' % (s2['sharpe'], 100 * s2['cagr'], 100 * s2['max_dd']))


def write(task, path):
    n_ok = sum(r[2] for r in RESULTS)
    lines = ['# Rule book results: %s (%s)' % (path, task), '', '%d of %d checks pass.' % (n_ok, len(RESULTS)), '',
             '| ID | Rule | Result | Evidence |', '|---|---|---|---|']
    lines += ['| %s | %s | %s | %s |' % (c, r, 'PASS' if ok else '**FAIL**', e.replace('|', '/')) for c, r, ok, e in RESULTS]
    open(os.path.join(C.ROOT, 'research', 'out', 'rulebook_%s.md' % task), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n%d of %d checks pass' % (n_ok, len(RESULTS)))


if __name__ == '__main__':
    task, path = sys.argv[1], sys.argv[2]
    (task1 if task == 't1' else task2)(path)
    write(task, path)
