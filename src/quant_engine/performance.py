"""Evaluate closing NAV including the initial capital as the first row."""

import numpy as np
import pandas as pd

from .returns import simple
from .statistics import estimates


def performance(nav):
    if not np.isfinite(nav).all().all() or (nav <= 0).any().any():
        raise ValueError("NAV must be positive and complete")
    drawdown = nav / nav.cummax() - 1
    summary, _, _ = estimates(simple(nav).iloc[1:])
    metrics = pd.DataFrame({
        "cumulative": nav.iloc[-1] / nav.iloc[0] - 1,
        "annual growth": summary["annual growth"],
        "volatility": summary["annual volatility"],
        "max drawdown": drawdown.min(),
    })
    return metrics, drawdown
