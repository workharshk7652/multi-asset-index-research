"""Paired inference on realized daily strategy returns."""

import numpy as np
import pandas as pd


def hac_mean_se(series, lags=20):
    """Bartlett long-run variance estimate for the annualized sample mean."""
    x = np.asarray(series, dtype=float)
    n = len(x)
    if x.ndim != 1 or not 0 <= lags < n or not np.isfinite(x).all():
        raise ValueError("Check series and HAC lag count")
    x = x - x.mean()
    variance = x @ x
    for k in range(1, lags+1):
        variance += 2*(1-k/(lags+1))*(x[k:] @ x[:-k])
    return 252*np.sqrt(max(0., variance))/n


def circular_indices(n, block, rng):
    """Wrap blocks around the sample boundary and trim to the original length."""
    if not 1 <= block <= n:
        raise ValueError("Invalid block length")
    starts = rng.integers(0, n, size=(n+block-1)//block)
    return ((starts[:, None]+np.arange(block)) % n).ravel()[:n]


def paired_intervals(returns, repetitions=2000, block=21, seed=42):
    """Compare each subsequent column to the first, retaining same-day dependence."""
    x = returns.to_numpy()
    if x.shape[1] < 2 or repetitions < 2 or not np.isfinite(x).all():
        raise ValueError("Need paired complete observations and repeated samples")
    n = len(x)
    mass = .05*n
    whole = int(mass)

    def gaps(sample):
        ordered = np.partition(sample, whole, axis=0)
        es = -(ordered[:whole].sum(axis=0)+(mass-whole)*ordered[whole])/mass
        values = np.stack([252*sample.mean(axis=0), es])
        return values[:, 1:]-values[:, :1]

    rng = np.random.default_rng(seed)
    draws = np.array([gaps(x[circular_indices(n, block, rng)]) for _ in range(repetitions)])
    low, high = np.quantile(draws, [.025, .975], axis=0)
    index = pd.MultiIndex.from_product([["mean", "ES"], returns.columns[1:]])
    result = pd.DataFrame({"gap": gaps(x).ravel(), "low": low.ravel(),
                           "high": high.ravel()}, index=index)
    result["hac_se"] = np.nan
    for j, name in enumerate(returns.columns[1:], 1):
        result.loc[("mean", name), "hac_se"] = hac_mean_se(x[:, j]-x[:, 0], block-1)
    return result


def regime_labels(spy, vix):
    """Retrospective month direction with a daily high-volatility override."""
    aligned = vix.reindex(spy.index)
    if aligned.isna().any() or spy.isna().any():
        raise ValueError("Missing regime inputs")
    growth = (1+spy).groupby(spy.index.to_period("M")).transform("prod")
    labels = pd.Series(np.select([growth > 1, growth < 1], ["Bull", "Bear"], "Flat"),
                       index=spy.index)
    return labels.mask(aligned >= .30, "High VIX")
