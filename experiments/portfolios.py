"""Compare three USD ETF allocations on the same dates."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, StrMethodFormatter
import numpy as np
import pandas as pd

from quant_engine.alignment import aligned_prices
from quant_engine.market_data import history
from quant_engine.performance import performance
from quant_engine.portfolio import benchmarks, simulate
from quant_engine.returns import simple


def main():
    targets = benchmarks()
    capital = 100_000
    prices = aligned_prices({s: history(s) for s in targets.index})
    daily = simple(prices).loc["2007":"2025"]
    nav = pd.DataFrame(index=prices.loc["2006"].tail(1).index.append(daily.index))
    for name, target in targets.items():
        path = simulate(daily, target, capital, monthly=name != "SPY")
        nav[name] = np.r_[capital, path.nav]
        np.testing.assert_allclose(nav[name].values[:-1] * (1 + path.gross_return),
                                   path.nav + path.cost)
        print(name, "trading days", (path.traded > 0).sum(), "fees", round(path.cost.sum(), 2))
    np.testing.assert_allclose(nav.SPY, capital * prices.SPY.loc[nav.index] / prices.SPY.loc[nav.index[0]])
    metrics, dd = performance(nav)
    print(nav.iloc[[0, -1]], metrics.to_string(), sep="\n")
    out = Path("reports/figures")
    out.mkdir(parents=True, exist_ok=True)
    for key, frame, title, fmt in [
        ("nav", nav, "Portfolio value after trading costs", StrMethodFormatter("${x:,.0f}")),
        ("drawdown", dd, "Decline from previous peak", PercentFormatter(1)),
    ]:
        fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
        for name, color in zip(frame, ["#185397", "#008679", "#b85917"]):
            ax.plot(frame.index, frame[name], label=name, color=color, lw=1.3)
        ax.set_title(title, loc="left", weight="bold", pad=38)
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncol=3, frameon=False)
        ax.yaxis.set_major_formatter(fmt)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
        ax.margins(x=0)
        fig.savefig(out / f"portfolio_{key}.png", dpi=160)
        plt.close(fig)


if __name__ == "__main__":
    main()
