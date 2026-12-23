"""Daily risk and dollar attribution for reconciled portfolios."""

from statistics import NormalDist

import numpy as np
import pandas as pd

from .performance import performance
from .returns import simple
from .statistics import estimates


def tail_risk(returns, confidence=.95):
    """One-day losses. Integrate the worst tail including fractional observations."""
    if not .5 < confidence < 1 or len(returns) < 2 or not np.isfinite(returns).all().all():
        raise ValueError("Check returns and confidence")
    losses = np.sort(-returns.to_numpy(), axis=0)[::-1]
    mass = len(losses)*(1-confidence)
    if abs(mass-round(mass)) < 1e-12 and mass >= .5:
        mass = round(mass)
    whole = int(mass)
    cutoff = losses[int(np.ceil(mass))-1]
    tail = losses[:whole].sum(axis=0) + (mass-whole)*losses[whole]
    gaussian = NormalDist().inv_cdf(confidence)*returns.std(ddof=1)-returns.mean()
    return pd.DataFrame({"historical_var": cutoff, "normal_var": gaussian,
                         "expected_shortfall": tail/mass}, index=returns.columns)


def report(nav, cash_returns, benchmark, confidence=.95):
    """NAV starts at pre-trade capital. Cash returns cover subsequent sessions."""
    if (not nav.index.is_unique or not nav.index.is_monotonic_increasing
            or not cash_returns.index.equals(nav.index[1:])
            or not np.isfinite(cash_returns).all()):
        raise ValueError("Check ordered NAV and matched cash intervals")
    metrics, drawdowns = performance(nav)
    daily = simple(nav).iloc[1:]
    years = (nav.index[-1]-nav.index[0]).days/365.25
    metrics["cagr"] = (nav.iloc[-1]/nav.iloc[0])**(1/years)-1
    excess = daily.sub(cash_returns, axis=0)
    downside = np.sqrt((excess.clip(upper=0)**2).mean())
    numerator = excess.mean()*np.sqrt(252)
    metrics["sharpe"] = numerator/excess.std().replace(0, np.nan)
    metrics["sortino"] = numerator/downside.replace(0, np.nan)
    metrics["calmar"] = metrics.cagr/(-metrics["max drawdown"]).replace(0, np.nan)
    _, cov, corr = estimates(daily)
    variance = cov.loc[benchmark, benchmark]
    metrics["beta"] = cov[benchmark]/variance if variance > 0 else np.nan
    metrics["correlation"] = corr[benchmark]
    return metrics.join(tail_risk(daily, confidence)), drawdowns, corr


def attribution(path, close, income, capital):
    """Reconcile USD P&L. Combined options include premium, mark and settlement once."""
    if not path.index.equals(close.index) or not close.index.equals(income.index):
        raise ValueError("Mismatched attribution dates")
    units = path[[s.lower()+"_units" for s in close]].copy()
    units.columns = close.columns
    previous = units.shift(1, fill_value=0)
    pnl = previous*(close.diff().fillna(0)+income[close.columns])
    pnl["cash"] = path.interest
    pnl["options"] = path.premium + path.settlement + path.option - path.option.shift(1, fill_value=0)
    pnl["costs"] = -path.fees
    checks = [(path.etfs, (units*close).sum(axis=1)),
              (path.nav, path.etfs+path.cash+path.option),
              (path.income, (previous*income).sum(axis=1)),
              (path.nav-path.nav.shift(1, fill_value=capital), pnl.sum(axis=1))]
    for actual, expected in checks:
        if not np.allclose(actual, expected, rtol=1e-10, atol=1e-7):
            raise ArithmeticError("Unreconciled positions or cash flows")
    # Opening fees belong to the first measured interval.
    intervals = pnl.iloc[1:].copy()
    intervals.iloc[0] += pnl.iloc[0]
    base = path.nav.shift(1).iloc[1:].copy()
    base.iloc[0] = capital
    components = intervals.div(base, axis=0)
    total = components.sum(axis=1)
    centered = components-components.mean()
    risk = centered.mul(total-total.mean(), axis=0).sum()/(len(total)-1)
    risk = risk*np.sqrt(252)/total.std() if total.std() > 0 else risk*np.nan
    return pnl, risk
