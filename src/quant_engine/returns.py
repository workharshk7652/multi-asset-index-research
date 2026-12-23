"""Return inputs use consecutive dates and consistent split units."""

import numpy as np


def simple(prices):
    """Use adjusted close for reinvested total returns."""
    return prices / prices.shift(1) - 1


def total(close, distributions):
    """Cash per share on ex-date. Requires unadjusted-for-income close."""
    if not close.index.equals(distributions.index):
        raise ValueError("Distribution dates must match prices")
    return (close + distributions) / close.shift(1) - 1


def logarithmic(prices):
    return np.log(prices / prices.shift(1))


def cumulative(returns):
    """Pass realized returns, excluding the undefined initial observation."""
    return (1 + returns).cumprod(skipna=False) - 1


def wealth(returns, base=100):
    return base * (1 + cumulative(returns))
