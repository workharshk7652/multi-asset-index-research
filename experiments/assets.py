"""Run from the repository root."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

from quant_engine.alignment import aligned_prices, indicators
from quant_engine.market_data import history
from quant_engine.returns import simple, wealth
from quant_engine.statistics import estimates, rolling_volatility


def main():
    out = Path("reports/figures")
    out.mkdir(parents=True, exist_ok=True)
    prices = aligned_prices({s: history(s) for s in ("SPY", "IEF", "GLD")})
    inputs = indicators(prices.index)
    daily = simple(prices).iloc[1:]
    sample = daily.loc["2007":"2025"]
    summary, cov, corr = estimates(sample)
    levels = wealth(sample)
    np.testing.assert_allclose(levels.iloc[-1], 100 * prices.iloc[-1] / prices.loc["2006"].iloc[-1])
    print("Warm-up included", prices.index[0], len(prices), inputs.count().to_dict())
    print("Sample", sample.index[0], sample.index[-1], len(sample))
    print(summary, cov, corr, levels.iloc[-1], sep="\n")
    for name, values, title, unit in [
        ("wealth", levels, "Growth of $100 with distributions reinvested", "USD"),
        ("volatility", rolling_volatility(daily).loc[sample.index],
         "Trailing 63-session volatility", "Annualized volatility"),
    ]:
        fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
        for symbol, color in zip(values, ["#185397", "#008679", "#bd7309"]):
            ax.plot(values.index, values[symbol], label=symbol, color=color, lw=1.3)
        ax.set_title(title, loc="left", weight="bold", pad=14)
        ax.set_ylabel(unit)
        if name == "volatility":
            ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(ncol=3, frameon=False, loc="upper center")
        fig.savefig(out / f"{name}.png", dpi=160)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 4), layout="constrained")
    ax.imshow(corr, cmap="RdBu", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns)
    ax.set_yticks(range(len(corr)), corr.index)
    for (i, j), value in np.ndenumerate(corr.to_numpy()):
        ax.text(j, i, f"{value:.3f}", ha="center", va="center",
                color="white" if abs(value) > .6 else "#102339")
    ax.set_title("Daily return correlation | 2007-2025", weight="bold", pad=12)
    fig.savefig(out / "correlation.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
