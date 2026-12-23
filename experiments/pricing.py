"""Independent reference checks and seeded numerical comparisons."""

from itertools import product
from math import exp, sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import QuantLib as ql

from quant_engine.pricing import Option
from quant_engine.pricing.hedging import hedge_errors
from quant_engine.pricing.models import bsm, crr
from quant_engine.pricing.risk import greeks, implied
from quant_engine.pricing.simulation import monte_carlo


def validate_grid():
    errors, recovery = [], []
    grid = product(["call", "put"], [80, 90, 100, 110, 120], [.25, .5, 1, 2],
                   [-.01, .02, .05], [.15, .25, .45], [0, .02])
    for kind, k, t, r, vol, q in grid:
        option = Option(kind, k)
        price = bsm(option, 100, t, r, vol, q)
        direction = ql.Option.Call if kind == "call" else ql.Option.Put
        ref = ql.blackFormula(direction, k, 100*exp((r-q)*t), vol*sqrt(t), exp(-r*t))
        errors.append(abs(price-ref))
        recovery.append([abs(implied(option, price, 100, t, r, q, m)-vol)
                         for m in ("newton", "bisection")])
    print("QuantLib", ql.__version__, len(errors), "max USD error", max(errors))
    print("Max IV errors (Newton, bisection)", np.max(recovery, axis=0))
    assert max(errors) < 1e-10 and np.max(recovery) < 1e-6


def main():
    validate_grid()
    call = Option("call", 100)
    args = call, 100, 1, .05, .2
    exact = bsm(*args)
    fig, axes = plt.subplots(3, 2, figsize=(12, 12), layout="constrained")
    payoff, delta, tree, mc, variance, hedge = axes.flat
    spots = np.linspace(50, 150, 201)
    for opt, color in [(call, "#155592"), (Option("put", 100), "#b45022")]:
        payoff.plot(spots, opt.payoff(spots), label=opt.kind, color=color)
        curve = [greeks(opt, x, 1, .05, .2).delta for x in spots]
        delta.plot(spots, curve, label=opt.kind, color=color)
    payoff.set(xlabel="Terminal stock ($)", ylabel="Payoff ($)")
    delta.set(xlabel="Stock ($)", ylabel="Delta")
    payoff.legend()
    delta.legend()

    steps = [10, 20, 50, 100, 200, 500, 1000]
    errors = [abs(crr(*args, steps=n)-exact) for n in steps]
    print("Tree errors", dict(zip(steps, map(float, errors))))
    tree.loglog(steps, errors, "o-")
    tree.set(xlabel="Tree steps", ylabel="Absolute error ($)")

    budgets = [500, 2000, 10000, 50000]
    for method, color in zip(["plain", "antithetic", "control"], ["#155592", "#008679", "#b45022"]):
        prices = np.array([[monte_carlo(*args, method=method, paths=n, seed=i).price
                            for i in range(100)] for n in budgets])
        rmse = np.sqrt(np.mean((prices-exact)**2, axis=1))
        var = prices.var(axis=1, ddof=1)
        print(method, "RMSE", rmse, "variance", var)
        mc.loglog(budgets, rmse, "o-", label=method, color=color)
        variance.bar(method, var[-1], color=color)
    mc.set(xlabel="Terminal paths", ylabel="RMSE ($)")
    mc.legend()
    variance.set(ylabel="Sample variance (USD squared)")

    shocks = np.random.default_rng(42).standard_normal((5000, 252))
    for interval, label in [(21, "21 sessions"), (5, "5 sessions"), (1, "Daily")]:
        error = hedge_errors(*args, shocks, every=interval)
        print(label, "mean and SD", error.mean(), error.std(ddof=1))
        hedge.bar(label, error.std(ddof=1), color="#155592")
    hedge.set(ylabel="Terminal error SD ($)")
    for ax, title in zip(axes.flat, ["Expiration payoff", "One-year sensitivity",
                                     "CRR convergence", "Monte Carlo accuracy",
                                     "Estimator variance at 50,000 paths", "Delta hedge dispersion"]):
        ax.set_title(title, loc="left", weight="bold")
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    out = Path("reports/figures")
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "pricing.png", dpi=160)


if __name__ == "__main__":
    main()
