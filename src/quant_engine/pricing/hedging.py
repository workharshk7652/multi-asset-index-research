"""Discrete replication of one European contract on a non-dividend stock."""

from math import exp, sqrt

import numpy as np

from .models import bsm
from .risk import greeks


def hedge_errors(option, s, t, r, vol, shocks, every=1, cost_bps=0):
    """Return terminal hedge assets less payoff. Rows are independent paths."""
    shocks = np.asarray(shocks, dtype=float)
    paths, steps = shocks.shape
    if (not paths or not steps or not isinstance(every, int) or every < 1
            or not np.isfinite(shocks).all() or not 0 <= cost_bps <= 10000):
        raise ValueError("Check shocks, trading interval and costs")
    premium = bsm(option, s, t, r, vol)
    if t <= 0 or vol <= 0:
        raise ValueError("Positive time and volatility required")
    dt = t / steps
    stock = np.full(paths, s, dtype=float)
    cash, shares = premium, 0.
    fee = cost_bps / 10000
    for start in range(0, steps, every):
        end = min(start + every, steps)
        delta = np.fromiter((greeks(option, x, (steps-start)*dt, r, vol).delta
                             for x in stock), float, count=paths)
        trade = (delta - shares)*stock
        cash = cash - trade - fee*np.abs(trade)
        shares = delta
        duration = (end-start)*dt
        cash *= exp(r*duration)
        noise = shocks[:, start:end].sum(axis=1)
        stock *= np.exp((r - vol**2/2)*duration + vol*sqrt(dt)*noise)
    return cash + shares*stock - fee*np.abs(shares)*stock - option.payoff(stock)
