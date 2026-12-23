"""Daily simple returns with 252 sessions per year."""

import numpy as np
import pandas as pd


def estimates(r):
    if len(r) < 2 or not np.isfinite(r).all().all():
        raise ValueError("Need at least two complete return rows")
    mean = r.sum() / len(r)
    centered = r - mean
    cov = centered.T @ centered / (len(r) - 1)
    sigma = pd.Series(np.sqrt(np.diag(cov)), index=r.columns)
    corr = cov.div(sigma, axis=0).div(sigma, axis=1)
    summary = pd.DataFrame({
        "daily mean": mean,
        "annual growth": (1 + r).prod() ** (252 / len(r)) - 1,
        "annual volatility": sigma * np.sqrt(252),
    })
    return summary, cov * 252, corr


def rolling_volatility(r, window=63):
    return r.rolling(window).std(ddof=1) * np.sqrt(252)
