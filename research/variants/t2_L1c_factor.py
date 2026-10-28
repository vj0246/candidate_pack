"""
Task 2: multi-horizon momentum with a breadth regime switch and trailing stops (long-only, daily bars).

Idea
  Stocks that have outperformed over the last 3 to 9 months tend to keep outperforming for a while (momentum:
  information diffuses slowly, investors under-react, and institutional buying builds up over months). We hold the
  15 liquid stocks with the best blend of 63/126/189-day returns; blending horizons avoids betting on one lookback.
  Momentum's known weakness is a broad sell-off, when yesterday's winners fall hardest. So we only hold stocks while
  the broad market (an equal-weight index of the whole universe) is above its 100-day average, and every position
  carries a trailing stop. Cash earns nothing here, but Sharpe is measured against zero, so sitting out a falling
  market costs no Sharpe.

Rules, evaluated after each close (orders fill the next trading day)
  1. Regime: build an equal-weight index from the universe's daily returns (clipped at +-20%). If it is below its
     `regime_days` simple average, sell everything at the next open and buy nothing.
  2. On the first trading day of each week (or month), score eligible stocks: the mean percentile rank of their
     returns over each horizon. Eligible = 60-day median traded value >= Rs 10 crore, full history for the horizons,
     positive return over the shortest horizon, and no single-day move above 35% inside the lookback (that can only
     be a corporate action or bad data: NSE price bands are at most 20%).
  3. Sell holdings ranked worse than `hold_rank` (or no longer eligible). Buy the best-ranked names inside the top
     `n_pos` that we do not hold, until `n_pos` positions are open, each at 1/n_pos of portfolio value. A new buy
     must trade within `trail_stop` of its high over the shortest horizon: we never buy a name that our own
     trailing stop would treat as broken (this stops the stop-out / buy-back loop in momentum-cluster sell-offs).
  4. Every day, place a stop-sell `trail_stop` below the highest close since entry.

Causality: everything is computed from `hist`, which the harness slices to data up to `date`.
"""
import numpy as np
import pandas as pd

PARAMS = {
    'n_pos': 15,                    # positions held, equal weight 1/n_pos (<= 15%)
    'horizons': (63, 126, 189),     # momentum lookbacks in trading days
    'hold_rank': 30,                # keep a holding while its rank is within this many
    'regime_days': 100,             # SMA length for the equal-weight universe regime filter
    'trail_stop': 0.15,             # trailing stop below the highest close since entry
    'rebalance': 'weekly',          # 'weekly' or 'monthly'
}

LIQ_MIN = 1e8           # Rs 10 crore median traded value: the README's liquidity definition (not tuned)
MAX_DAY_MOVE = 0.35     # above NSE's 20% band, so a corporate-action or data artifact (not tuned)
TAIL = 260              # rows of history used: longest horizon + margin


def _is_rebalance_day(idx, freq):
    if len(idx) < 2:
        return False
    prev, today = idx[-2], idx[-1]
    if freq == 'monthly':
        return today.month != prev.month
    return today.weekday() < prev.weekday() or (today - prev).days >= 7


def _risk_on(close, days):
    """Equal-weight universe index above its `days`-day simple average. False until enough history exists."""
    r = close.iloc[-days - 1:].pct_change(fill_method=None).iloc[1:]
    if len(r) < days:
        return False
    index = (1 + r.clip(-0.2, 0.2).mean(axis=1).fillna(0.0)).cumprod()
    return bool(index.iloc[-1] > index.mean())


def _scores(close, volume, horizons):
    """Mean percentile rank of the horizon returns among eligible stocks (higher = stronger momentum)."""
    hs = [h for h in horizons if len(close) > h]
    if not hs:
        return pd.Series(dtype=float)
    last = close.iloc[-1]
    traded = close.iloc[-60:] * volume.iloc[-60:]
    liquid = (traded.median() >= LIQ_MIN) & (traded.count() >= 40)
    clean = close.iloc[-max(hs) - 1:].pct_change(fill_method=None).abs().max() <= MAX_DAY_MOVE
    rets = pd.concat([last / close.iloc[-1 - h] - 1 for h in hs], axis=1)
    ok = liquid & clean & rets.notna().all(axis=1) & (rets.iloc[:, 0] > 0)
    # LOOP1 residual momentum: daily returns net of beta x equal-weight market, scaled by residual volatility
    r = close.iloc[-max(hs) - 1:].pct_change(fill_method=None).iloc[1:][rets.index[ok]]
    mkt = close.iloc[-max(hs) - 1:].pct_change(fill_method=None).iloc[1:].clip(-0.2, 0.2).mean(axis=1)
    rf, mf = r.fillna(0.0), mkt - mkt.mean()
    beta = (rf.mul(mf, axis=0)).sum() / (mf ** 2).sum()
    resid = rf - np.outer(mkt.to_numpy(), beta.to_numpy())
    sd = resid.std()
    score = pd.concat([resid.iloc[-h:].sum() / (sd * np.sqrt(h)) for h in hs], axis=1)
    return score.rank(pct=True).mean(axis=1)


def _vol_scale(close, rank, n, state):
    """LOOP1: realised vol of today's top-n momentum basket over 126 days vs the median of its own history."""
    top = list(rank[rank <= n].index)
    if not top:
        return 1.0
    r = close.iloc[-127:][top].pct_change(fill_method=None).iloc[1:].clip(-0.2, 0.2).mean(axis=1)
    vol = float(r.std() * np.sqrt(252))
    hist_v = state.setdefault('basket_vol', [])
    hist_v.append(vol)
    return float(min(1.0, np.median(hist_v) / vol)) if vol > 0 else 1.0


def _factor_on(hist, params, state):
    """LOOP2 factor momentum (Ehsani & Linnainmaa): walk-forward index of our own top-n basket, formed at each close
    and held the next day; risk-off while it is below its regime_days average. Inactive until enough history."""
    need = params['regime_days']
    close = hist['close'].iloc[-(TAIL + need + 1):]; volume = hist['volume'].iloc[-(TAIL + need + 1):]
    f = state.setdefault('factor', {})
    first = max(len(close) - need, max(params['horizons']) + 2)
    for j in range(first, len(close)):
        d = close.index[j]
        if d in f:
            continue
        c0, v0 = close.iloc[max(0, j - TAIL):j], volume.iloc[max(0, j - TAIL):j]
        rank = _scores(c0, v0, params['horizons']).rank(ascending=False, method='first')
        top = list(rank[rank <= params['n_pos']].index)
        f[d] = float((close.iloc[j][top] / close.iloc[j - 1][top] - 1).clip(-0.2, 0.2).mean()) if top else 0.0
    s = pd.Series([f[d] for d in close.index[-need:] if d in f])
    if len(s) < need:
        return True
    idx = (1 + s.fillna(0.0)).cumprod()
    return bool(idx.iloc[-1] > idx.mean())


def orders(date, hist, portfolio, params, state):
    close = hist['close'].iloc[-TAIL:]
    held = portfolio['positions']

    if not _risk_on(close, params['regime_days']) or not _factor_on(hist, params, state):
        return [{'symbol': s, 'side': 'sell', 'type': 'market'} for s in held]

    out, sells = [], set()
    if _is_rebalance_day(close.index, params['rebalance']):
        rank = _scores(close, hist['volume'].iloc[-TAIL:], params['horizons']).rank(ascending=False, method='first')
        sells = {s for s in held if rank.get(s, np.inf) > params['hold_rank']}
        n_free = params['n_pos'] - len(held) + len(sells)
        recent_high = close.iloc[-min(params['horizons']):].max()
        intact = close.iloc[-1] >= (1 - params['trail_stop']) * recent_high
        buys = [s for s in rank[rank <= params['n_pos']].sort_values().index
                if s not in held and intact[s]][:max(n_free, 0)]
        weight = min(1.0 / params['n_pos'], 0.15) * _vol_scale(close, rank, params['n_pos'], state)
        out += [{'symbol': s, 'side': 'sell', 'type': 'market'} for s in sorted(sells)]
        out += [{'symbol': s, 'side': 'buy', 'type': 'market', 'weight': weight} for s in buys]

    for s, p in held.items():
        if s not in sells:
            peak = close[s].loc[p['entry_date']:].max()
            out.append({'symbol': s, 'side': 'sell', 'type': 'stop', 'trigger': float(peak * (1 - params['trail_stop']))})
    return out
