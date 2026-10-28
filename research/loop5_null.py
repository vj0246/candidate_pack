"""Random-selection null (random scores held constant within each week, so turnover is signal-like) for the loop-5 candidate (PCA-3 residual, daily evaluation): same rules, random picks."""
import json
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from research.scorecard import _t2_job, load

if __name__ == '__main__':
    P = load('research/variants/t2_L5_pca3_daily.py').PARAMS
    jobs = [(m, ('research/variants/t2_L5_pca3_daily_null.py', dict(P, null_seed=sd, null_mode=m), None, 0, 1.0)) for m in ('all', 'pos') for sd in range(24)]
    with ProcessPoolExecutor(8) as ex:
        res = list(ex.map(_t2_job, [j[1] for j in jobs]))
    out = {}
    for m in ('all', 'pos'):
        s = np.array([r['sharpe'] for (k, _), r in zip(jobs, res) if k == m])
        out[m] = dict(median=float(np.median(s)), p5=float(np.percentile(s, 5)), p95=float(np.percentile(s, 95)), beaten=int((s < 2.241).sum()), n=len(s))
    json.dump(out, open('research/out/loop5_null_weekly.json', 'w'), indent=1); print(out)
