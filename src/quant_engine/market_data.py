"""Daily observations. All request intervals are half open."""

from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf


def history(symbol, start="2006-01-01", end="2026-01-01", cache="data/raw"):
    """Cache Yahoo closes and distributions by symbol and requested dates."""
    if symbol not in {"SPY", "IEF", "GLD"} or pd.Timestamp(start) >= pd.Timestamp(end):
        raise ValueError("Invalid ETF or date range")
    path = Path(cache) / f"{symbol}_{pd.Timestamp(start):%Y%m%d}_{pd.Timestamp(end):%Y%m%d}.csv"
    if path.exists():
        frame = pd.read_csv(path, index_col=0, parse_dates=True)
    else:
        frame = yf.Ticker(symbol).history(
            start=start, end=end, auto_adjust=False, actions=True, raise_errors=True
        )
        frame.index = frame.index.tz_localize(None)
    prices = frame[["Close", "Adj Close"]]
    if frame.empty or not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError(f"Invalid dates for {symbol}")
    if not np.isfinite(prices).all().all() or (prices <= 0).any().any():
        raise ValueError(f"Missing or invalid prices for {symbol}")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(path)
    return frame
