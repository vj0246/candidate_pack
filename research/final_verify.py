"""Final verification of the submitted Task 2 (and Task 1): random-selection null and block-bootstrap intervals.
Writes research/out/final_verify.json for the report."""
import json
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from research import common as C
from research.loop4_verify import block_boot
from research.scorecard import _t2_job, load, sr

if __name__ == '__main__':
    P = load('task2.py').PARAMS
    jobs = [(mode, ('research/variants/t2_final_null.py', dict(P, null_seed=sd, null_mode=mode), None, 0, 1.0)) for mode in ('all', 'pos') for sd in range(24)]
    with ProcessPoolExecutor(10) as ex:
        res = list(ex.map(_t2_job, [j[1] for j in jobs]))
    eq = C.H.task2_backtest(load('task2.py'), C.t2_data('full'), P, C.H.T2_START, None)['eq']; d2 = eq.pct_change().dropna()
    out = {'t2_actual': sr(d2), 'null': {}}
    for mode in ('all', 'pos'):
        s = np.array([r['sharpe'] for (m, _), r in zip(jobs, res) if m == mode])
        out['null'][mode] = {'median': float(np.median(s)), 'p5': float(np.percentile(s, 5)), 'p95': float(np.percentile(s, 95)),
                             'beaten': int((s < out['t2_actual']).sum()), 'n': len(s)}
    t1 = load('task1.py'); d1 = C.t1_run(t1.positions, t1.PARAMS, 'full', bars=C.t1_bars('full'))[1]['daily']
    for nm, d in (('t1', d1), ('t2', d2)):
        (lo, mid, hi), p = block_boot(d)
        out['boot_' + nm] = {'sharpe': sr(d), 'lo90': float(lo), 'hi90': float(hi), 'p_pos': p}
    json.dump(out, open(os.path.join(C.ROOT, 'research', 'out', 'final_verify.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1))
