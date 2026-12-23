from math import exp, isfinite, sqrt
from typing import NamedTuple

from . import validate
from .models import bounds, bsm, d_terms, normal


class Greeks(NamedTuple):
    delta: float
    gamma: float
    vega: float
    theta: float
    rho: float


def greeks(option, s, t, r, vol, q=0):
    """Vega and rho per unit decimal change. Theta per year elapsed."""
    validate(option, s, t, r, vol, q)
    if not t or not vol:
        raise ValueError("Greeks require positive time and volatility")
    a = option.sign
    d1, d2 = d_terms(option, s, t, r, vol, q)
    delta = a * exp(-q*t) * normal.cdf(a*d1)
    density = exp(-q*t) * normal.pdf(d1)
    gamma = density / (s*vol*sqrt(t))
    vega = density * s * sqrt(t)
    rho = a * t * option.strike * exp(-r*t) * normal.cdf(a*d2)
    theta = q*s*delta - r*rho/t - vega*vol/(2*t)
    return Greeks(delta, gamma, vega, theta, rho)


def numerical(option, s, t, r, vol, q=0):
    """Centered differences with bumps inside the model domain."""
    args = [s, t, r, vol, q]
    base = bsm(option, *args)
    if not t or not vol:
        raise ValueError("Need positive time and volatility")

    def bump(i, h):
        shifted = args.copy()
        shifted[i] += h
        return bsm(option, *shifted)

    def slope(i, h):
        return (bump(i, h) - bump(i, -h)) / (2*h)

    ds = s * 1e-4
    gamma = (bump(0, ds) - 2*base + bump(0, -ds)) / ds**2
    return Greeks(slope(0, ds), gamma, slope(3, min(1e-5, vol/2)),
                  -slope(1, min(1e-5, t/2)), slope(2, 1e-5))


def implied(option, price, s, t, r, q=0, method="newton", tol=1e-10, iterations=100):
    """Bracketed Newton with midpoint fallback or pure bisection."""
    lower, upper = bounds(option, s, t, r, q)
    if not t or not lower <= price < upper or not isfinite(tol) or tol <= 0:
        raise ValueError("Check price bounds, maturity and tolerance")
    if method not in ("newton", "bisection"):
        raise ValueError("Unknown solver")
    if price == lower:
        return 0.
    lo, hi = 0., 1.
    while bsm(option, s, t, r, hi, q) < price:
        hi *= 2
        if hi > 1024:
            raise ArithmeticError("Cannot bracket implied volatility")
    vol = .2 if method == "newton" else hi/2
    for _ in range(iterations):
        error = bsm(option, s, t, r, vol, q) - price
        if abs(error) <= tol:
            return vol
        if error > 0:
            hi = vol
        else:
            lo = vol
        candidate = (lo + hi)/2
        if method == "newton":
            vega = greeks(option, s, t, r, vol, q).vega
            if vega > 1e-12 and lo < vol - error/vega < hi:
                candidate = vol - error/vega
        vol = candidate
    raise ArithmeticError("Implied volatility did not converge")
