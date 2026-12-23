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


def rebalance(holdings, target, fee, *, cash_last=False):
    """Charge fee on purchases and sales, funding both from NAV."""
    gross = holdings.sum()
    net = gross
    # Solve net = gross - fee * gross traded dollars by fixed point.
    for _ in range(50):
        orders = np.abs(target * net - holdings)
        traded = orders[:-1].sum() if cash_last else orders.sum()
        updated = gross - fee * traded
        if abs(updated - net) <= 1e-12 * gross:
            return target * updated, traded, fee * traded
        net = updated
    raise ArithmeticError("Rebalance failed to converge")


def simulate(returns, target, capital=100_000, cost_bps=10, monthly=True):
    """Start invested before the first return. Trade after each month change."""
    dates = returns.index
    if (returns.empty or not isinstance(dates, pd.DatetimeIndex)
            or not dates.is_unique or not dates.is_monotonic_increasing):
        raise ValueError("Expected increasing unique session dates")
    if (not returns.columns.is_unique or not target.index.is_unique
            or set(returns.columns) != set(target.index)):
        raise ValueError("Target assets must match returns")
    weights = target.reindex(returns.columns).to_numpy(dtype=float)
    if (not np.isfinite(weights).all() or (weights < 0).any()
            or abs(weights.sum() - 1) > 1e-12):
        raise ValueError("Expected fully invested long-only weights")
    values = returns.to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values <= -1).any():
        raise ValueError("Expected complete ETF returns above -100%")
    if not np.isfinite(capital) or capital <= 0 or not 0 <= cost_bps <= 1000:
        raise ValueError("Check capital and cost in basis points")

    holdings = capital * weights
    months = dates.to_period("M")
    rows = []
    for i, daily in enumerate(values):
        gross_return, holdings = mark_to_market(holdings, daily)
        traded = cost = 0.
        if monthly and i and months[i] != months[i - 1]:
            holdings, traded, cost = rebalance(holdings, weights, cost_bps / 10000)
        nav = holdings.sum()
        rows.append([nav, gross_return, traded, cost, *(holdings / nav)])
    columns = ["nav", "gross_return", "traded", "cost"]
    return pd.DataFrame(rows, index=dates, columns=columns + [f"weight_{s}" for s in returns])
