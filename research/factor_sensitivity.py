"""Sensitivity of task2.py to the number of statistical factors removed (N_FACTORS), the 7th tried setting.
After costs, unmodified harness. Writes research/out/factor_sensitivity.json."""
import json
import os

import harness_public as H
import task2
from research import common as C

if __name__ == '__main__':
    D = C.t2_data('full'); out = {}
    for k in (1, 2, 3, 5):
        task2.N_FACTORS = k
        s, _ = H.task2_stats(H.task2_backtest(task2, D, dict(task2.PARAMS), H.T2_START, None))
        out[k] = {x: s[x] for x in ('sharpe', 'cagr', 'max_dd', 'trades')}
        print(k, {x: round(v, 4) for x, v in out[k].items()}, flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), 'out', 'factor_sensitivity.json'), 'w'), indent=1)
