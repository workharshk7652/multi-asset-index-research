from math import exp, log, sqrt
from statistics import NormalDist

import numpy as np

from . import validate

normal = NormalDist()


def bounds(option, s, t, r, q=0):
    validate(option, s, t, r, 0, q)
    stock, strike = s * exp(-q*t), option.strike * exp(-r*t)
    return max(option.sign * (stock - strike), 0.), stock if option.sign == 1 else strike


def d_terms(option, s, t, r, vol, q):
    width = vol * sqrt(t)
    d1 = (log(s / option.strike) + (r - q + vol**2 / 2)*t) / width
    return d1, d1 - width


def bsm(option, s, t, r, vol, q=0):
    validate(option, s, t, r, vol, q)
    if not t or not vol:
        return bounds(option, s, t, r, q)[0]
    a = option.sign
    d1, d2 = d_terms(option, s, t, r, vol, q)
    return a * (s * exp(-q*t) * normal.cdf(a*d1)
                - option.strike * exp(-r*t) * normal.cdf(a*d2))


def crr(option, s, t, r, vol, q=0, steps=200):
    validate(option, s, t, r, vol, q, tree=True)
    if not isinstance(steps, int) or steps < 1:
        raise ValueError("Expected positive step count")
    dt = t / steps
    if not vol or not t:
        times = np.linspace(0, t, steps + 1)
        values = np.exp(-r*times) * option.payoff(s * np.exp((r-q)*times))
        return values.max() if option.american else values[-1]
    jump = vol * sqrt(dt)
    up, down = exp(jump), exp(-jump)
    p = (exp((r-q)*dt) - down) / (up - down)
    if not 0 < p < 1:
        raise ValueError("Increase steps for a valid risk-neutral probability")
    spots = s * np.exp(jump * (2*np.arange(steps + 1) - steps))
    values = option.payoff(spots)
    for _ in range(steps):
        values = exp(-r*dt) * ((1-p)*values[:-1] + p*values[1:])
        if option.american:
            spots = spots[:-1] * up
            values = np.maximum(values, option.payoff(spots))
    return values[0]
