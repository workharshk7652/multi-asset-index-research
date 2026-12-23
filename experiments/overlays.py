"""Compare theoretical monthly options against matched USD ETF portfolios."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, StrMethodFormatter
import numpy as np
import pandas as pd

from quant_engine.alignment import indicators
from quant_engine.market_data import history
from quant_engine.overlays import Overlay
from quant_engine.overlay_simulation import simulate_overlay
from quant_engine.performance import performance
from quant_engine.returns import simple


def reconcile(path, close):
    units = path[[s.lower()+"_units" for s in close]].shift(1).to_numpy()
    gains = np.sum(units*close.diff().to_numpy(), axis=1)
    pnl = (gains + path.income + path.interest + path.option.diff()
           + path.premium + path.settlement - path.fees)
    np.testing.assert_allclose(path.nav.diff().iloc[1:], pnl.iloc[1:], atol=1e-7)
    np.testing.assert_allclose(path.nav.iloc[0]+path.fees.iloc[0], 100000)
    assert path.option.iloc[-1] == 0 and path.cash.min() >= 0


def check_calls(path, close, inputs):
    """Cross-check each short call using the discounted forward formula."""
    from scipy.special import ndtr

    dates = close.index[~close.index.to_period("M").duplicated(keep="last")]
    t = (dates[1:]-dates[:-1]).days.to_numpy()/365
    spot = close.SPY.loc[dates].to_numpy()
    shares = path.spy_units.loc[dates[:-1]].to_numpy()
    rates = inputs.DGS3MO.loc[dates[:-1]].to_numpy()
    width = inputs.VIXCLS.loc[dates[:-1]].to_numpy()*np.sqrt(t)
    forward = spot[:-1]*np.exp((rates-.02)*t)
    strike = spot[:-1]*1.05
    d = np.log(forward/strike)/width + width/2
    premium = shares*np.exp(-rates*t)*(forward*ndtr(d)-strike*ndtr(d-width))
    np.testing.assert_allclose(path.premium.loc[dates[:-1]], premium, atol=1e-7)
    np.testing.assert_allclose(path.settlement.loc[dates[1:]],
                               -shares*np.maximum(spot[1:]-strike, 0), atol=1e-7)


def main():
    frames = {s: history(s).loc["2006-12-29":"2025-12-31"] for s in ["SPY", "IEF", "GLD"]}
    if any(f["Stock Splits"].ne(0).any() for f in frames.values()):
        raise ValueError("Review share units before using split histories")
    close = pd.DataFrame({s: f.Close for s, f in frames.items()})
    income = pd.DataFrame({s: f.Dividends + f["Capital Gains"] for s, f in frames.items()})
    inputs = indicators(close.index)
    local = Path("data/processed/overlays")
    local.mkdir(parents=True, exist_ok=True)
    out = Path("reports/figures")
    out.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(3, 2, figsize=(14, 11), layout="constrained", sharex=True)
    names = ["Unhedged", "Covered call", "Protective put", "Collar"]
    colors = ["#425468", "#c05a1a", "#1262ac", "#008573"]
    for col, (label, target) in enumerate([("Equity", [.98, 0, 0]), ("Multi-asset", [.6, .3, .08])]):
        paths = {}
        for name in names:
            path = simulate_overlay(close, income, inputs, target, Overlay(name))
            reconcile(path, close)
            paths[name] = path
            path.to_csv(local / f"{label}_{name}.csv")
        check_calls(paths["Covered call"], close, inputs)
        if label == "Equity":
            for scale in (.7, .85):
                stress = inputs.assign(VIXCLS=scale*inputs.VIXCLS)
                path = simulate_overlay(close, income, stress, target, Overlay("Covered call"))
                reconcile(path, close)
                check_calls(path, close, stress)
                print("Call volatility multiplier", scale, "annual growth",
                      (path.nav.iloc[-1]/100000)**(252/(len(path)-1))-1)
        nav = pd.DataFrame({k: p.nav for k, p in paths.items()})
        # Include opening option fees in the first holding period.
        nav.iloc[0] = 100000.
        metrics, dd = performance(nav)
        monthly = simple(nav.groupby(nav.index.to_period("M")).last()).iloc[1:]
        for key, mask in [("up", monthly.Unhedged > 0), ("down", monthly.Unhedged < 0)]:
            conditional = monthly.loc[mask].mean()
            metrics[key] = conditional / conditional.Unhedged
        flows = pd.DataFrame({name: p[["premium", "settlement", "fees"]].sum()
                              for name, p in paths.items()}).T
        metrics = metrics.join(flows)
        print(label, len(monthly), metrics.round(5).to_string(), sep="\n")
        metrics.to_csv(local / f"{label}_summary.csv")
        top, middle, bottom = axes[:, col]
        for name, color in zip(names, colors):
            top.plot(nav.index, nav[name], label=name, color=color, lw=1.3)
            middle.plot(dd.index, dd[name], color=color, lw=1)
            if name != "Unhedged":
                p = paths[name]
                bottom.plot(p.index, (p.premium+p.settlement).cumsum(), color=color, lw=1.2)
        top.set_title(label, weight="bold")
        top.legend(ncol=2, frameon=False, fontsize=9)
        top.set_ylabel("Portfolio value")
        middle.set_ylabel("Drawdown")
        bottom.set_ylabel("Cumulative net option cash flow")
        for ax in (top, middle, bottom):
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", alpha=.2)
            ax.yaxis.set_major_formatter(PercentFormatter(1) if ax is middle
                                         else StrMethodFormatter("${x:,.0f}"))
    fig.suptitle("Model-priced monthly SPY overlays | 2007-2025", weight="bold")
    fig.savefig(out / "overlays.png", dpi=150)


if __name__ == "__main__":
    main()
