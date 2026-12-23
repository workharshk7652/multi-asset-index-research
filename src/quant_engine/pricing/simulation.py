from math import exp, sqrt
from typing import NamedTuple

import numpy as np

from . import validate


class Estimate(NamedTuple):
    price: float
    stderr: float
    interval95: tuple[float, float]


def monte_carlo(option, s, t, r, vol, q=0, *, paths=10000, seed=42, method="plain"):
    """Exact GBM terminal draws. Antithetic pairs count as one independent unit."""
    validate(option, s, t, r, vol, q)
    if method not in ("plain", "antithetic", "control") or paths < 4:
        raise ValueError("Check method and path count")
    paired = method == "antithetic"
    if paired and paths % 2:
        raise ValueError("Use an even path count for pairs")
    z = np.random.default_rng(seed).standard_normal(paths // 2 if paired else paths)
    if paired:
        z = np.concatenate([z, -z])
    terminal = s * np.exp((r - q - vol**2/2)*t + vol*sqrt(t)*z)
    samples = exp(-r*t) * option.payoff(terminal)
    if paired:
        samples = samples.reshape(2, -1).mean(axis=0)
    if method == "control":
        # Fixed slope avoids estimating a coefficient on the pricing sample.
        residual = exp(-r*t)*terminal - s*exp(-q*t)
        samples -= .5 * option.sign * residual
    price = samples.mean()
    se = samples.std(ddof=1) / sqrt(len(samples))
    return Estimate(price, se, (price - 1.96*se, price + 1.96*se))
