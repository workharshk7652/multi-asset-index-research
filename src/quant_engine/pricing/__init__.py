"""Vanilla option models. Time in years, rates and volatility in decimals."""

from dataclasses import dataclass
from math import isfinite

import numpy as np


@dataclass(frozen=True)
class Option:
    kind: str
    strike: float
    american: bool = False

    def __post_init__(self):
        if self.kind not in ("call", "put") or not isfinite(self.strike) or self.strike <= 0:
            raise ValueError("Expected call or put with positive strike")

    @property
    def sign(self):
        return 1 if self.kind == "call" else -1

    def payoff(self, spot):
        return np.maximum(self.sign * (np.asarray(spot) - self.strike), 0.)


def validate(option, s, t, r, vol, q, tree=False):
    if option.american and not tree:
        raise ValueError("Use the tree for American exercise")
    if not all(map(isfinite, (s, t, r, vol, q))) or s <= 0 or min(t, vol) < 0:
        raise ValueError("Check spot, expiry, rates and volatility")
