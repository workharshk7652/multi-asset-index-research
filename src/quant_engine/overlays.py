"""European cash-settled overlay rules. All cash flows use the holder's sign."""

from dataclasses import dataclass

import numpy as np

from .pricing import Option
from .pricing.models import bsm


@dataclass(frozen=True)
class Overlay:
    strategy: str
    put: float = .95
    call: float = 1.05
    coverage: float = 1.
    yield_rate: float = .02

    def __post_init__(self):
        if self.strategy not in ("Unhedged", "Covered call", "Protective put", "Collar"):
            raise ValueError("Unknown overlay")
        if not (0 <= self.coverage <= 1 and 0 < self.put <= 1 <= self.call):
            raise ValueError("Check coverage and moneyness")
        if not np.isfinite([self.put, self.call, self.yield_rate]).all():
            raise ValueError("Expected finite parameters")

    def legs(self, spot):
        """Signed contracts per SPY share, each on one unit."""
        legs = []
        if self.strategy in ("Protective put", "Collar"):
            legs.append((Option("put", self.put*spot), self.coverage))
        if self.strategy in ("Covered call", "Collar"):
            legs.append((Option("call", self.call*spot), -self.coverage))
        return legs


def marks(legs, spot, days, rate, volatility, yield_rate):
    """Signed per-share values by leg. At zero days these are settlements."""
    return {opt.kind: qty*bsm(opt, spot, days/365, rate, volatility, yield_rate)
            for opt, qty in legs}


def fund(nav, holdings, target, spot, prices, etf_fee, option_fee):
    """Use the largest affordable fraction of the scheduled ETF basket."""
    basket = nav*target
    premium = sum(prices.values())
    friction = option_fee*sum(abs(v) for v in prices.values())

    def trade(scale):
        dollars = basket*scale
        shares = dollars[0]/spot
        fees = etf_fee*np.abs(dollars-holdings).sum() + friction*shares
        cash = nav - dollars.sum() - premium*shares - fees
        return dollars, cash, fees

    full = trade(1.)
    if full[1] >= 0:
        return full
    lo, hi = 0., 1.
    if trade(lo)[1] < 0:
        raise ArithmeticError("Cannot finance liquidation")
    for _ in range(50):
        mid = (lo+hi)/2
        if trade(mid)[1] >= 0:
            lo = mid
        else:
            hi = mid
    return trade(lo)
