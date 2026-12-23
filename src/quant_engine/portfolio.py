"""Fully invested, long-only ETF portfolios in USD."""

import numpy as np
import pandas as pd


def benchmarks():
    """Each column is an initial allocation and a standing target."""
    return pd.DataFrame({
        "SPY": [1., 0., 0.],
        "Equal weight": [1/3, 1/3, 1/3],
        "60/30/10": [.6, .3, .1],
    }, index=["SPY", "IEF", "GLD"])


def mark_to_market(holdings, returns):
    """Return gross portfolio return and closing dollars before trading."""
    beginning_weights = holdings / holdings.sum()
    return beginning_weights @ returns, holdings * (1 + returns)


def rebalance(holdings, target, fee):
    """Charge fee on purchases and sales, funding both from NAV."""
    gross = holdings.sum()
    net = gross
    # Solve net = gross - fee * gross traded dollars by fixed point.
    for _ in range(50):
        traded = np.abs(target * net - holdings).sum()
        updated = gross - fee * traded
        if abs(updated - net) <= 1e-12 * gross:
            return target * updated, traded, fee * traded
        net = updated
    raise ArithmeticError("Rebalance failed to converge")
