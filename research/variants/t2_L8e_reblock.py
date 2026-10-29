"""
Task 2: blended raw + residual momentum with a breadth regime switch, daily evaluation, volatility-managed sizing
and trailing stops (long-only, daily bars).

Idea
  Stocks that have outperformed over the last 3 to 9 months tend to keep outperforming for a while (momentum:
  information diffuses slowly, investors under-react, institutional buying builds up over months). Two versions of
  the signal fail at different times. Raw momentum rides broad leadership but crashes when a crowded cluster of
  winners sells off together; residual momentum (the part of a stock's return not explained by common factors;
  Blitz, Huij and Martens 2011) avoids those cluster crashes but lags rallies led by high-beta names. Against a fair
  random-pick benchmark on our data, each version added skill in two of three periods, in different periods, so we
  rank on the average of the two.
  Momentum's known weakness is a broad sell-off, when yesterday's winners fall hardest, so
    - we hold nothing while the broad market (an equal-weight index of the whole universe) is below its average,
    - new positions are sized down when the momentum basket is unusually volatile (Barroso and Santa-Clara 2015),
    - every position carries a trailing stop, and
    - the book is re-evaluated every day with a rank buffer, so results do not hinge on which weekday we trade.
  Cash earns nothing here, but Sharpe is measured against zero, so sitting out a falling market costs no Sharpe.

Rules, evaluated after each close (orders fill the next trading day)
  1. Regime: build an equal-weight index from the universe's daily returns (clipped at +-20%). If it is below its
     `regime_days` simple average, sell everything at the next open and buy nothing. With a short history the regime
     uses what exists (at least 21 days) and the score uses only the horizons that fit, so nothing is bought before
     64 days of history; the full definition applies from 190 days.
  2. Score eligible stocks. Eligible = 60-day median traded value >= Rs 10 crore, full history for the horizons,
     positive return over the shortest horizon, and no single-day move above 35% inside the lookback. Such moves
     are mostly unadjusted corporate actions or bad data (e.g. NMDC +85.7% on 2022-10-27); a genuine one (ZEEL +40%
     in Sep 2021) also excludes the name for one lookback, a deliberately conservative trade-off. Returns use the
     last traded price, so a missing day can neither hide such a jump nor void a lookback anchor.
     Score = average of two percentile ranks, each averaged over the horizons:
       raw momentum       = return over the horizon,
       residual momentum  = sum of daily residual returns over the horizon / their volatility, where residuals
                            strip out the top 3 statistical factors (principal components) of the eligible names'
                            daily returns over the longest horizon.
  3. Sell holdings ranked worse than `hold_rank` (or no longer eligible). Buy the best-ranked names inside the top
     `n_pos` that we do not hold, until `n_pos` positions are open. A new buy must trade within `trail_stop` of its
     high over the shortest horizon: we never buy a name our own trailing stop would treat as broken.
  4. New-buy weight = 1/n_pos x min(1, typical basket volatility / current basket volatility), capped at 15%.
     Basket = today's top n_pos names, volatility over 126 days; "typical" = the median of the values this strategy
     has seen so far.
  5. Every day, place a stop-sell `trail_stop` below the highest close since entry.

Causality: everything is computed from `hist`, which the harness slices to data up to `date`; `state` only stores
values computed on earlier days.
"""
import numpy as np
import pandas as pd

PARAMS = {
    'n_pos': 15,                    # positions held (base weight 1/n_pos, <= 15%)
    'horizons': (63, 126, 189),     # momentum lookbacks in trading days
    'hold_rank': 30,                # keep a holding while its rank is within this many
    'regime_days': 100,             # SMA length for the equal-weight universe regime filter
    'trail_stop': 0.15,             # trailing stop below the highest close since entry
    'rebalance': 'daily',           # 'daily', 'weekly' or 'monthly'
}

LIQ_MIN = 1e8           # Rs 10 crore median traded value: the README's liquidity definition (not tuned)
MAX_DAY_MOVE = 0.35     # above NSE's 20% band, so a corporate-action or data artifact (not tuned)
VOL_DAYS = 126          # basket volatility window, 6 months as in Barroso and Santa-Clara (not tuned)
TAIL = 260              # rows of history used: longest horizon + margin
MIN_REGIME_DAYS = 21    # with short history the regime uses what exists, but at least one month (not tuned)


def _is_rebalance_day(idx, freq):
    if len(idx) < 2:
        return False
    prev, today = idx[-2], idx[-1]
    if freq == 'daily':
        return True
    if freq == 'monthly':
        return today.month != prev.month
    return today.weekday() < prev.weekday() or (today - prev).days >= 7


def _risk_on(close, days):
    """Equal-weight universe index above its `days`-day simple average. False until enough history exists."""
    r = close.iloc[-days - 1:].pct_change(fill_method=None).iloc[1:]
    if len(r) < MIN_REGIME_DAYS:
        return False
    index = (1 + r.clip(-0.2, 0.2).mean(axis=1).fillna(0.0)).cumprod()
    return bool(index.iloc[-1] > index.mean())


def _scores(close, volume, horizons):
    """Average of raw and residual momentum percentile ranks among eligible stocks (higher = stronger)."""
    hs = [h for h in horizons if len(close) > h]
    if not hs:
        return pd.Series(dtype=float)
    traded = close.iloc[-60:] * volume.iloc[-60:]
    liquid = (traded.median() >= LIQ_MIN) & (traded.count() >= 40)
    px = close.ffill()                 # last traded price: a missing day can neither hide a jump nor void an anchor
    last = px.iloc[-1]
    window = px.iloc[-max(hs) - 1:].pct_change(fill_method=None).iloc[1:]
    clean = window.abs().max() <= MAX_DAY_MOVE
    rets = pd.concat([last / px.iloc[-1 - h] - 1 for h in hs], axis=1)
    ok = liquid & clean & rets.notna().all(axis=1) & (rets.iloc[:, 0] > 0)

    r = window[rets.index[ok]].fillna(0.0).clip(-0.2, 0.2)
    if r.shape[1] < 10:
        return pd.Series(dtype=float)
    # residual returns: strip the top 3 statistical factors (principal components of eligible names' returns)
    R = r.to_numpy(); X = R - R.mean(axis=0)
    W = np.linalg.svd(X, full_matrices=False)[2][:3].T            # N x 3 loadings
    F = R @ W; Fd = F - F.mean(axis=0)
    B = np.linalg.lstsq(Fd, X, rcond=None)[0]                     # 3 x N exposures
    resid = pd.DataFrame(R - F @ B, index=r.index, columns=r.columns)
    sd = resid.std().replace(0.0, np.nan)
    score = pd.concat([resid.iloc[-h:].sum() / (sd * np.sqrt(h)) for h in hs], axis=1)
    blend = (score.rank(pct=True).mean(axis=1) + rets[ok].rank(pct=True).mean(axis=1)) / 2
    # exact ties are common in an average of ranks; break them by the longest-horizon raw return, not by ticker order
    return blend + 1e-6 * rets[ok].iloc[:, -1].rank(pct=True)


def _basket_vol_scale(close, top, state):
    """min(1, median of past basket volatilities / today's basket volatility); 1 when undefined."""
    r = close.iloc[-VOL_DAYS - 1:][top].pct_change(fill_method=None).iloc[1:].clip(-0.2, 0.2).mean(axis=1)
    vol = float(r.std() * np.sqrt(252)) if len(top) else np.nan
    if not np.isfinite(vol) or vol <= 0:
        return 1.0
    seen = state.setdefault('basket_vol', [])
    seen.append(vol)
    return float(min(1.0, np.median(seen) / vol))


def orders(date, hist, portfolio, params, state):
    close = hist['close'].iloc[-TAIL:]
    held = portfolio['positions']
    # L8e: a name that left the book without a market sell from us was stopped out: block it until it closes back
    # above its stop level
    block = state.setdefault('block', {})
    for s in set(state.get('prev_held', ())) - set(held) - set(state.get('mkt_sold', ())):
        if s in state.get('triggers', {}):
            block[s] = state['triggers'][s]
    for s in [x for x in block if np.isfinite(close[x].iloc[-1]) and close[x].iloc[-1] > block[x]]:
        del block[s]
    out = _orders(date, hist, portfolio, params, state, close, held, block)
    state['prev_held'] = list(held)
    state['mkt_sold'] = [o['symbol'] for o in out if o['side'] == 'sell' and o.get('type', 'market') == 'market']
    state['triggers'] = {o['symbol']: o['trigger'] for o in out if o.get('type') == 'stop'}
    return out


def _orders(date, hist, portfolio, params, state, close, held, block):

    if not _risk_on(close, params['regime_days']):
        return [{'symbol': s, 'side': 'sell', 'type': 'market'} for s in held]

    out, sells = [], set()
    if _is_rebalance_day(close.index, params['rebalance']):
        rank = _scores(close, hist['volume'].iloc[-TAIL:], params['horizons']).rank(ascending=False, method='first')
        top = list(rank[rank <= params['n_pos']].index)
        # no valid ranking (too few eligible names): keep holdings, rely on the regime and the stops
        sells = {s for s in held if rank.get(s, np.inf) > params['hold_rank']} if len(rank) else set()
        n_free = params['n_pos'] - len(held) + len(sells)
        recent_high = close.iloc[-min(params['horizons']):].max()
        intact = close.iloc[-1] >= (1 - params['trail_stop']) * recent_high
        buys = [s for s in rank[rank <= params['n_pos']].sort_values().index
                if s not in held and intact[s] and s not in block][:max(n_free, 0)]

        weight = min(1.0 / params['n_pos'], 0.15) * _basket_vol_scale(close, top, state)
        out += [{'symbol': s, 'side': 'sell', 'type': 'market'} for s in sorted(sells)]
        out += [{'symbol': s, 'side': 'buy', 'type': 'market', 'weight': weight} for s in buys]

    for s, p in held.items():
        if s not in sells:
            peak = hist['close'][s].loc[p['entry_date']:].max()
            out.append({'symbol': s, 'side': 'sell', 'type': 'stop', 'trigger': float(peak * (1 - params['trail_stop']))})
    return out
