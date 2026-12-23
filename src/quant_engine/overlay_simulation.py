"""Daily accounting between scheduled monthly closing auctions."""

import numpy as np
import pandas as pd

from .pricing.risk import Greeks, greeks
from .overlays import fund, marks


def simulate_overlay(close, income, inputs, target, rule, capital=100000,
                     etf_bps=10, premium_bps=100, interval=1):
    """Use complete months bounded by an initial and final month-end close."""
    dates = close.index
    if (not isinstance(dates, pd.DatetimeIndex) or not dates.is_unique
            or not dates.is_monotonic_increasing or not close.columns.is_unique
            or not close.columns.equals(income.columns) or not dates.equals(income.index)
            or not dates.equals(inputs.index) or close.columns[0] != "SPY"):
        raise ValueError("Expected aligned observations with SPY first")
    schedule = target if isinstance(target, pd.DataFrame) else None
    if schedule is not None:
        if not schedule.columns.equals(close.columns) or schedule.empty:
            raise ValueError("Expected target columns in asset order")
        target = schedule.iloc[0]
    weights = np.asarray(target, dtype=float)
    if (weights.shape != (close.shape[1],) or not np.isfinite(weights).all()
            or weights.min() < 0 or weights.sum() > 1+1e-12 or not 0 < capital < np.inf
            or not 0 <= etf_bps <= 1000 or not 0 <= premium_bps <= 10000):
        raise ValueError("Invalid target, costs or starting capital")
    if (not np.isfinite(np.column_stack([close, income, inputs])).all()
            or (close <= 0).any().any() or (inputs.VIXCLS < 0).any()):
        raise ValueError("Check quotes and distributions")
    months = dates.to_period("M")
    rolls = dates[~months.duplicated(keep="last")]
    if len(rolls) < 2 or rolls[0] != dates[0] or (np.diff(months.asi8) > 1).any():
        raise ValueError("Start at prior month end and provide consecutive months")
    if not isinstance(interval, int) or interval < 1 or (len(rolls)-1) % interval:
        raise ValueError("Require whole trading intervals")
    rolls = rolls[::interval]
    next_expiry = dict(zip(rolls[:-1], rolls[1:]))
    if schedule is not None:
        if (not schedule.index.equals(rolls[:-1]) or not np.isfinite(schedule).all().all()
                or (schedule < 0).any().any() or (schedule.sum(axis=1) > 1+1e-12).any()):
            raise ValueError("Need one funded target per opening or roll date")
    rates = inputs.DGS3MO.to_numpy()
    vols = inputs.VIXCLS.to_numpy()
    payments = income.to_numpy()
    shares = np.zeros_like(weights)
    cash, legs, expiry = capital, [], dates[0]
    rows = []
    for i, (date, quotes) in enumerate(zip(dates, close.to_numpy())):
        days = (date-dates[i-1]).days if i else 0
        interest = cash*np.expm1(rates[i-1]*days/365) if i else 0.
        dividend = shares @ payments[i]
        cash += interest + dividend
        holdings = shares*quotes
        spot = quotes[0]

        def value(contracts, maturity):
            return marks(contracts, spot, (maturity-date).days, rates[i], vols[i], rule.yield_rate)

        prices = value(legs, expiry)
        premium = settlement = fees = 0.
        if date == expiry:
            settlement = shares[0]*sum(prices.values())
            cash += settlement
            prices, legs = {}, []
            if date in next_expiry:
                # Old liabilities and any ETF sales clear in one net transaction.
                nav = holdings.sum() + cash
                if schedule is not None:
                    weights = schedule.loc[date].to_numpy(dtype=float)
                expiry = next_expiry[date]
                legs = rule.legs(spot)
                prices = value(legs, expiry)
                holdings, cash, fees = fund(nav, holdings, weights, spot, prices,
                                             etf_bps/10000 if i else 0., premium_bps/10000)
                shares = holdings/quotes
                premium = -shares[0]*sum(prices.values())
        option = shares[0]*sum(prices.values())
        nav = holdings.sum() + cash + option
        if cash < -1e-8 and date == dates[-1]:
            # Final cash settlement can require a partial SPY sale.
            sale = -cash/(1-etf_bps/10000)
            if sale > holdings[0]:
                raise ArithmeticError("Unfunded final settlement")
            holdings[0] -= sale
            shares[0] = holdings[0]/spot
            fees += sale*etf_bps/10000
            cash = 0.
            nav = holdings.sum()
        if cash < -1e-8 or not np.isfinite(nav) or nav <= 0:
            raise ArithmeticError("Invalid portfolio balance")
        # Report signed positions and option-only Greeks after settlement and trading.
        sensitivity = np.zeros(5)
        positions = {"put": 0., "call": 0.}
        for contract, ratio in legs:
            units = shares[0]*ratio
            positions[contract.kind] = units
            if units:
                remaining = (expiry-date).days/365
                if vols[i] == 0:
                    sensitivity[:] = np.nan
                else:
                    sensitivity += units*np.array(greeks(contract, spot, remaining,
                                                         rates[i], vols[i], rule.yield_rate))
        rows.append([nav, cash, holdings.sum(), option, premium, settlement, fees,
                     dividend, interest, *shares, *positions.values(), *sensitivity])
    return pd.DataFrame(rows, index=dates, columns=[
        "nav", "cash", "etfs", "option", "premium", "settlement", "fees",
        "income", "interest", *(s.lower()+"_units" for s in close.columns),
        "put_units", "call_units", *Greeks._fields])
