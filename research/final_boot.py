"""Block-bootstrap 90% intervals for the submitted strategies (replaces the invalid random-pick null that used to
live in final_verify.json; the valid null is research/fairnull.py)."""
import json
import os
os.environ['HOLDOUT_UNLOCK'] = '1'
from research import common as C  # noqa: E402
from research.loop4_verify import block_boot  # noqa: E402
from research.scorecard import load, sr  # noqa: E402

if __name__ == '__main__':
    t1 = load('task1.py'); d1 = C.t1_run(t1.positions, t1.PARAMS, 'full', bars=C.t1_bars('full'))[1]['daily']
    t2 = load('task2.py'); d2 = C.H.task2_backtest(t2, C.t2_data('full'), t2.PARAMS, C.H.T2_START, None)['eq'].pct_change().dropna()
    out = {}
    for nm, d in (('t1', d1), ('t2', d2)):
        (lo, mid, hi), p = block_boot(d)
        out[nm] = {'sharpe': sr(d), 'lo90': float(lo), 'hi90': float(hi), 'p_pos': p}
    json.dump(out, open(os.path.join(C.ROOT, 'research', 'out', 'final_boot.json'), 'w'), indent=1)
    print(out)
