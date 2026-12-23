"""Monthly ETF allocation research. Run from the repository root."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

from quant_engine.alignment import aligned_prices, indicators
from quant_engine.allocation import minimum_variance
from quant_engine.market_data import history
from quant_engine.performance import performance
from quant_engine.returns import simple
from quant_engine.rolling import decisions, evaluate
from quant_engine.statistics import rolling_volatility


def main():
    assets = ["SPY", "IEF", "GLD"]
    prices = aligned_prices({s: history(s) for s in assets})
    daily = simple(prices).iloc[1:]
    days = prices.index.to_series().diff().dt.days
    cash = indicators(prices.index).DGS3MO.shift(1)*days/365
    start = "2007-01-01"
    nav, weights, stats = evaluate(daily, cash, start)
    print(performance(nav)[0].to_string())
    print(len(stats), stats.median())
    print("Mean one-way target change")
    for name in nav:
        w = weights.loc[name, assets + ["Cash"]]
        print(name, .5*w.diff().iloc[1:].abs().sum(axis=1).mean())
        np.testing.assert_allclose(w.sum(axis=1), 1, atol=1e-9)
        assert w.min().min() >= 0
    risk = ["risk_"+s for s in assets]
    rc = weights.loc["Parity", risk]
    print("Max parity error", (rc.div(rc.sum(axis=1), axis=0)-1/3).abs().max().max())
    realized = rolling_volatility(simple(nav).iloc[1:][["Equal", "Target"]]).dropna()
    print("Mean absolute deviation from 10%", (realized-.1).abs().mean())

    out = Path("reports/figures")
    out.mkdir(parents=True, exist_ok=True)
    colors = ["#165584", "#008576", "#cd831a", "#a3a8b3"]
    fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True, layout="constrained")
    for ax, name in zip(axes, nav.columns[1:]):
        w = weights.loc[name, assets + ["Cash"]]
        ax.stackplot(w.index, *w.to_numpy().T, labels=w.columns, colors=colors, step="post")
        ax.set_title(name, loc="left", weight="bold")
        ax.set_ylim(0, 1)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.margins(x=0)
    axes[0].legend(ncol=4, loc="lower right", bbox_to_anchor=(1, 1), frameon=False)
    fig.suptitle("Monthly target allocations", weight="bold")
    fig.savefig(out / "weights.png", dpi=150)
    plt.close(fig)

    fig, (front, bars, vol) = plt.subplots(1, 3, figsize=(16, 5), layout="constrained")
    date, targets, c, means, _ = list(decisions(daily, start))[-1]
    floors = np.linspace(targets["Min variance"] @ means, means.max(), 50)
    curve = np.array([minimum_variance(c, means, f) for f in floors])
    front.plot(np.sqrt(((curve @ c)*curve).sum(axis=1)), curve @ means, color=colors[0])
    for name in ["Min variance", "Markowitz", "Parity", "Equal"]:
        w = targets[name]
        front.scatter(np.sqrt(w @ c @ w), w @ means, label=name)
    front.set(title=f"Estimated frontier | {date.date()}", xlabel="Annual volatility",
              ylabel="Annual arithmetic mean")
    front.xaxis.set_major_formatter(PercentFormatter(1))
    front.legend(frameon=False)
    parts = weights[risk].groupby(level=0).mean().loc[nav.columns]
    parts.columns = assets
    parts.plot.bar(ax=bars, color=colors, rot=25)
    bars.set(title="Mean forecast risk contributions", ylabel="Annual volatility contribution")
    bars.legend(frameon=False)
    for name, color in zip(realized, colors):
        vol.plot(realized.index, realized[name], label=name, color=color, lw=1)
    vol.axhline(.10, ls="--", color="#555555", label="10% goal")
    vol.set_title("Trailing 63-session volatility")
    vol.legend(frameon=False)
    for ax in (front, bars, vol):
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    fig.savefig(out / "allocation_risk.png", dpi=150)


if __name__ == "__main__":
    main()
