"""Configurable Task 2 research strategy (harness interface). Every input is from `hist` (data up to `date`).

params
  n       target number of positions (weight 1/n, capped at 15%)
  lb      momentum lookback in days (score = close / close lb days ago - 1)
  reb     'M' monthly (first trading day of the month) or 'W' weekly (first trading day of the week)
  buf     hold while rank <= buf * n (rank buffer); buy only ranks <= n
  trend   own-trend SMA days: candidates must close above it; held names exit on a close below it (0 = off)
  regime  'none' | 'nifty200' (Nifty close above its 200-day SMA) | 'ew100' (equal-weight universe above its 100-day SMA)
  stop    trailing stop: sell if price falls this fraction below the highest close since entry (0 = off)
  score   'mom' raw return | 'volmom' return / (63d vol * sqrt(lb)) | 'blend' mean rank of 63/126/189-day returns
  entry   'market' (buy at next open on rebalance days) | 'breakout' (daily stop-buy at the prior bo-day high)
  bo      breakout channel length in days (entry='breakout')
  soft    1 = regime off blocks new buys but does not force-sell (stops and trend exits still apply)
"""
import numpy as np
import pandas as pd

LIQ = 1e8        # Rs 10 crore 60-day median traded value (README liquidity definition)
JUMP = 0.35      # any |daily return| above this in the lookback marks a data/corporate-action artifact (NSE bands are <= 20%)
TAIL = 260


def _new_period(idx, reb):
    if len(idx) < 2:
        return False
    a, b = idx[-2], idx[-1]
    return a.month != b.month if reb == 'M' else b.weekday() < a.weekday() or (b - a).days >= 7


def _risk_on(hist, regime):
    if regime == 'nifty200':
        nc = hist['nifty']['close'].iloc[-TAIL:]
        return len(nc) >= 200 and nc.iloc[-1] > nc.iloc[-200:].mean()
    if regime == 'ew100':
        r = hist['close'].iloc[-101:].pct_change(fill_method=None).iloc[1:].clip(-0.2, 0.2).mean(axis=1)
        idx = (1 + r.fillna(0)).cumprod()
        return len(idx) >= 100 and idx.iloc[-1] > idx.mean()
    if regime == 'both':
        return _risk_on(hist, 'nifty200') and _risk_on(hist, 'ew100')
    return True


def _score(c, lb, kind):
    last = c.iloc[-1]
    if kind == 'volmom':
        vol = c.iloc[-64:].pct_change(fill_method=None).std()
        return (last / c.iloc[-1 - lb] - 1) / (vol * np.sqrt(lb))
    if kind == 'blend':
        rs = [(last / c.iloc[-1 - k] - 1) for k in (63, 126, 189) if len(c) > k]
        return pd.concat([r.rank(pct=True) for r in rs], axis=1).mean(axis=1).where(rs[0] > 0)
    return last / c.iloc[-1 - lb] - 1


def orders(date, hist, portfolio, params, state):
    c = hist['close'].iloc[-TAIL:]
    v = hist['volume'].iloc[-TAIL:]
    held = portfolio['positions']
    n, lb = params['n'], params['lb']
    if len(c) <= lb:
        return []
    last = c.iloc[-1]
    out = []

    on = _risk_on(hist, params['regime'])
    sma = c.iloc[-params['trend']:].mean() if params['trend'] else None

    # daily exits: regime off -> sell everything; own-trend break -> sell that name
    sells = set()
    if not on and not params.get('soft'):
        sells |= set(held)
    if sma is not None:
        sells |= {s for s in held if last[s] < sma[s]}

    breakout = params.get('entry') == 'breakout'
    rebalance = _new_period(c.index, params['reb'])
    buys = []
    if rebalance or (breakout and on):
        tv = (c.iloc[-60:] * v.iloc[-60:])
        liq = (tv.median() >= LIQ) & (tv.count() >= 40)
        mom = _score(c, lb, params.get('score', 'mom'))
        clean = c.iloc[-lb - 1:].pct_change(fill_method=None).abs().max() <= JUMP
        ok = liq & clean & mom.notna() & (mom > 0)
        if sma is not None:
            ok &= last > sma
        rank = mom[ok].rank(ascending=False)
        if rebalance:
            keep = set(rank.index[rank <= params['buf'] * n])
            sells |= {s for s in held if s not in keep}
        if on:
            slots = n - (len(held) - len(sells & set(held)))
            cand = [s for s in rank.sort_values().index if rank[s] <= n and s not in held]
            buys = cand if breakout else cand[:max(slots, 0)]

    out += [{'symbol': s, 'side': 'sell', 'type': 'market'} for s in sorted(sells)]
    w = min(1.0 / n, 0.15)
    if breakout:
        hi = hist['high'].iloc[-params['bo']:]
        out += [{'symbol': s, 'side': 'buy', 'type': 'stop', 'trigger': float(hi[s].max()), 'weight': w, 'max_positions': n}
                for s in buys if np.isfinite(hi[s].max())]
    else:
        out += [{'symbol': s, 'side': 'buy', 'type': 'market', 'weight': w} for s in buys]

    if params['stop']:
        for s, p in held.items():
            if s in sells:
                continue
            peak = c[s].loc[p['entry_date']:].max()
            out.append({'symbol': s, 'side': 'sell', 'type': 'stop', 'trigger': float(peak * (1 - params['stop']))})
    return out
