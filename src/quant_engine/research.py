"""Common month-end comparison using ETF shares and explicit cash flows."""

import numpy as np
import pandas as pd

from .analytics import attribution, report
from .overlay_simulation import simulate_overlay
from .overlays import Overlay
from .returns import simple
from .rolling import decisions


def compare(config, frames, inputs):
    """Return summary tables and detailed daily ledgers for selected strategies."""
    assets = ["SPY", "IEF", "GLD"]
    start, end = (pd.Period(config[k], freq="M") for k in ("start", "end"))
    dates = frames["SPY"].index
    if any(not dates.equals(frames[s].index) for s in assets):
        raise ValueError("Mismatched ETF sessions")
    months = dates.to_period("M")
    ends = dates[~months.duplicated(keep="last")]
    rolls = ends[(ends.to_period("M") >= start-1) & (ends.to_period("M") <= end)]
    if start > end or not rolls.to_period("M").equals(pd.period_range(start-1, end, freq="M")):
        raise ValueError("Need consecutive months and the preceding close")
    interval = config.get("interval_months", 1)
    if not isinstance(interval, int) or interval < 1 or (len(rolls)-1) % interval:
        raise ValueError("Require whole trading intervals")
    rolls = rolls[::interval]
    sample = slice(rolls[0], rolls[-1])

    def field(key):
        return pd.DataFrame({s: frames[s][key] for s in assets})

    if field("Stock Splits").loc[sample].ne(0).any().any():
        raise ValueError("Review share units before simulating splits")
    close = field("Close").loc[sample]
    income = (field("Dividends")+field("Capital Gains")).loc[sample]
    inputs = inputs.loc[sample]
    capital = config["capital"]
    selected = config["strategies"]
    if config["benchmark"] not in selected or len(set(selected)) != len(selected):
        raise ValueError("Select distinct strategies including the benchmark")
    plain = Overlay("Unhedged")
    plans = {"SPY": ([1., 0., 0.], plain), "Fixed": ([.6, .3, .1], plain)}
    for group, basket in [("Equity", [.98, 0., 0.]), ("Mixed", [.6, .3, .08])]:
        for name in ("Unhedged", "Covered call", "Protective put", "Collar"):
            plans[group+" "+name] = basket, Overlay(name, **config["options"])
    if set(selected)-plans.keys():
        returns = simple(field("Adj Close")).iloc[1:]
        schedule = list(decisions(returns, close.index[1], executions=rolls[:-1],
                                  **config["allocation"]))
        for name in schedule[0][1]:
            weights = pd.DataFrame([row[1][name] for row in schedule],
                                   index=rolls[:-1], columns=assets)
            plans[name] = weights, plain
    paths, pnl, risk = {}, {}, {}
    for name in selected:
        target, rule = plans[name]
        path = simulate_overlay(close, income, inputs, target, rule, capital,
                                config["etf_bps"], config["premium_bps"], interval)
        pnl[name], risk[name] = attribution(path, close, income, capital)
        paths[name] = path
    nav = pd.DataFrame({k: v.nav for k, v in paths.items()})
    nav.iloc[0] = capital
    days = nav.index.to_series().diff().dt.days
    cash = np.expm1(inputs.DGS3MO.shift(1)*days/365).iloc[1:]
    metrics, dd, corr = report(nav, cash, config["benchmark"], config["confidence"])
    risk = pd.DataFrame(risk).T
    totals = pd.DataFrame({name: table.sum() for name, table in pnl.items()}).T
    if (not np.allclose(totals.sum(axis=1), nav.iloc[-1]-capital, atol=1e-6, rtol=1e-10)
            or not np.allclose(risk.sum(axis=1), metrics.volatility, atol=1e-9)):
        raise ArithmeticError("Aggregate contributions do not reconcile")
    return {"metrics": metrics, "nav": nav, "drawdowns": dd, "correlations": corr,
            "volatility_contributions": risk, "attribution": totals,
            "daily_pnl": pd.concat(pnl), "ledger": pd.concat(paths)}
