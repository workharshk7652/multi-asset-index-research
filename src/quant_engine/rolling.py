"""Monthly decisions and closing execution for dynamic allocations."""

import numpy as np
import pandas as pd

from .allocation import contributions, covariance, exposure, markowitz, minimum_variance, risk_parity
from .portfolio import mark_to_market, rebalance


def decisions(daily, start, window=126, shrink=.2, target=.10, executions=None):
    """Yield execution dates and weights using only earlier observations."""
    dates = daily.index
    if not dates.is_unique or not dates.is_monotonic_increasing or not daily.columns.is_unique:
        raise ValueError("Expected ordered unique sessions and assets")
    first = dates.searchsorted(pd.Timestamp(start))
    if first <= window or first >= len(dates):
        raise ValueError("Insufficient warm-up or no evaluation dates")
    months = dates.to_period("M")
    equal = np.full(daily.shape[1], 1/daily.shape[1])
    if executions is not None:
        positions = dates.get_indexer(executions)
        if (positions < first-1).any() or (np.diff(positions) <= 0).any():
            raise ValueError("Check execution dates and warm-up")
    else:
        positions = range(first-1, len(daily))
    for i in positions:
        if executions is None and i != first-1 and (i == first or months[i] == months[i-1]):
            continue
        history = daily.iloc[i-window:i]
        c = covariance(history, shrink)
        means = history.mean().to_numpy()*252
        scale = exposure(np.sqrt(equal @ c @ equal), target)
        weights = {
            "Equal": equal,
            "Min variance": minimum_variance(c),
            "Markowitz": markowitz(c, means),
            "Parity": risk_parity(c),
            "Target": scale*equal,
        }
        yield dates[i], weights, c, means, covariance(history)


def evaluate(daily, cash_returns, start, capital=100000, cost_bps=10, **settings):
    """Cash accrues separately and incurs no trading fees."""
    if not np.isfinite(capital) or capital <= 0 or not 0 <= cost_bps <= 1000:
        raise ValueError("Check capital and fees")
    schedule = list(decisions(daily, start, **settings))
    dates = daily.index[daily.index >= pd.Timestamp(start)]
    values = np.column_stack([daily.loc[dates], cash_returns.reindex(dates)])
    if not np.isfinite(values).all() or (values <= -1).any():
        raise ValueError("Missing or invalid returns")
    records, nav, diagnostics = [], {}, []
    previous = None
    for date, allocations, c, means, sample in schedule:
        change = np.nan if previous is None else np.linalg.norm(c - previous[0])
        raw_change = np.nan if previous is None else np.linalg.norm(sample - previous[1])
        diagnostics.append([date, np.linalg.cond(sample), np.linalg.cond(c), raw_change, change])
        previous = c, sample
    for name in schedule[0][1]:
        targets = {}
        for date, allocations, c, _, _ in schedule:
            w = allocations[name]
            targets[date] = np.r_[w, max(0., 1-w.sum())]
            parts = contributions(w, c)[1] if w.sum() else np.zeros_like(w)
            records.append([date, name, *targets[date], *parts])
        initial = schedule[0][0]
        holdings = capital * targets[initial]
        path = [capital]
        for date, row in zip(dates, values):
            _, holdings = mark_to_market(holdings, row)
            if date in targets:
                holdings, _, _ = rebalance(holdings, targets[date], cost_bps/10000, cash_last=True)
            path.append(holdings.sum())
        nav[name] = path
    columns = ["date", "strategy", *daily.columns, "Cash", *("risk_"+s for s in daily)]
    weights = pd.DataFrame(records, columns=columns).set_index(["strategy", "date"])
    stats = pd.DataFrame(diagnostics, columns=["date", "raw condition", "condition",
                                               "raw change", "change"]).set_index("date")
    return pd.DataFrame(nav, index=dates.insert(0, initial)), weights, stats
