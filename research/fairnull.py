"""Fair random-selection null (Task 2 skeptic finding). Same module, same eligible pool, same regime, stops, sizing and
costs, but each eligible stock's score is a persistent random number keyed by its symbol (constant for the whole
run), so the random book turns over like a real signal. Selection skill = actual Sharpe - null median, by period.

The earlier nulls (weekly or daily redraws) churned the book about 5x more than the strategy and are invalid.
Usage: python -m research.fairnull  (runs the candidates listed in CANDS, 24 seeds each)."""
import json
import os
import zlib
from concurrent.futures import ProcessPoolExecutor

os.environ['HOLDOUT_UNLOCK'] = '1'
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research import common as C  # noqa: E402
from research.scorecard import load, sr  # noqa: E402

PERIODS = [('2022-03-01', '2022-12-31'), ('2023-01-01', '2023-09-30'), ('2023-10-01', '2024-06-30')]
CANDS = {
    'L0': 'research/variants/t2_L0.py',
    'L1c': 'research/variants/t2_L1c.py',
    'L6': 'research/variants/t2_L6_final.py',
    'L6raw': 'research/variants/t2_L6_raw.py',
    'L6blend': 'research/variants/t2_L6_blend.py',
    'final': 'task2.py',
    'L6a': 'research/variants/t2_L6a_tranche.py',
    'L6b': 'research/variants/t2_L6b_novol.py',
    'L7a': 'research/variants/t2_L7a_voladj.py',
    'L7b': 'research/variants/t2_L7b_skip.py',
    'L8d': 'research/variants/t2_L8d_nostop.py',
    'L8e': 'research/variants/t2_L8e_reblock.py',
}
SEEDS = 24
_D = None


def _job(args):
    global _D
    name, path, seed = args
    if _D is None:
        _D = C.t2_data('full')
    m = load(path)
    if seed is not None:
        orig = m._scores

        def rnd(*a, **k):
            s = orig(*a, **k)
            return pd.Series([np.random.default_rng([seed, zlib.crc32(x.encode())]).random() for x in s.index], index=s.index, dtype=float)
        m._scores = rnd
    res = C.H.task2_backtest(m, _D, m.PARAMS, C.H.T2_START, None)
    d = res['eq'].pct_change().dropna()
    return name, seed, d, len(res['trades'])


def summarize(R):
    out = {}
    for name in CANDS:
        act = [x for x in R if x[0] == name and x[1] is None][0]
        nul = [x for x in R if x[0] == name and x[1] is not None]
        row = {'trades_actual': act[3], 'trades_null_median': float(np.median([x[3] for x in nul]))}
        for lab, (a, b) in [('full', ('2000', '2100'))] + [('%s..%s' % p, p) for p in PERIODS]:
            sa = sr(act[2].loc[a:b]); sn = np.array([sr(x[2].loc[a:b]) for x in nul])
            row[lab] = {'actual': sa, 'null_median': float(np.median(sn)), 'increment': sa - float(np.median(sn)),
                        'pct_rank': float((sn < sa).mean())}
        out[name] = row
    return out


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        CANDS = {k: v for k, v in CANDS.items() if k in sys.argv[1:]}
    jobs = [(n, p, s) for n, p in CANDS.items() for s in [None] + list(range(SEEDS))]
    with ProcessPoolExecutor(10) as ex:
        R = list(ex.map(_job, jobs))
    S = summarize(R)
    json.dump(S, open(os.path.join(C.ROOT, 'research', 'out', 'fairnull_%s.json' % '_'.join(CANDS)), 'w'), indent=1)
    for name, row in S.items():
        print('%-6s trades %d (null median %.0f)' % (name, row['trades_actual'], row['trades_null_median']))
        for lab in ['full'] + ['%s..%s' % p for p in PERIODS]:
            r = row[lab]
            print('   %-22s actual %5.2f | null median %5.2f | increment %+5.2f | beats %3.0f%% of null' % (
                lab, r['actual'], r['null_median'], r['increment'], 100 * r['pct_rank']))
