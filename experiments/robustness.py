"""Evaluate the fixed protocol using the unified research runner's local outputs."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from quant_engine.alignment import indicators
from quant_engine.analytics import tail_risk
from quant_engine.robustness import paired_intervals, regime_labels

MIXED = ["Mixed Unhedged", "Mixed Protective put", "Mixed Collar"]
PERIODS = {"Development": (2007, 2016), "Validation": (2017, 2020), "Test": (2021, 2025)}


def evaluate_period(nav, returns, ledger, pnl, volatility):
    dates = returns.index
    start = nav.index[nav.index.get_loc(dates[0])-1]
    levels = nav.loc[start:dates[-1]]
    years = (dates[-1]-start).days/365.25
    table = tail_risk(returns)
    table["cagr"] = (levels.iloc[-1]/levels.iloc[0])**(1/years)-1
    table["drawdown"] = (levels/levels.cummax()-1).min()
    table["volatility"] = returns.std()*np.sqrt(252)
    table["target_gap"] = (volatility.loc[dates]-.1).abs().mean()
    for name in ["Equal", "Parity"]:
        assets = pnl.loc[name].loc[dates, ["SPY", "IEF", "GLD"]]
        parts = assets.div(nav[name].shift(1).loc[dates], axis=0)
        cov = parts.apply(lambda x: x.cov(returns[name]))
        shares = cov/cov.sum()
        table.loc[name, "risk_range"] = shares.max()-shares.min()
    for name in MIXED:
        entries = levels.index[~levels.index.to_period("M").duplicated(keep="last")][:-1]
        trades = ledger.loc[name].loc[entries]
        table.loc[name, "net_outlay"] = (-trades.premium/(trades.nav+trades.fees)).mean()
    return table


def plot(annual, intervals):
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5), layout="constrained",
                                      gridspec_kw={"width_ratios": [1.6, 1]})
    colors = ["#156a85", "#b95623"]
    for i, name in enumerate(MIXED[1:]):
        gap = annual[name]-annual[MIXED[0]]
        left.bar(annual.index+(i-.5)*.4, gap*100, width=.38, color=colors[i], label=name[6:])
        row = intervals.loc[("ES", name)]
        right.hlines(1-i, 100*row.low, 100*row.high, color=colors[i], lw=3)
        right.scatter(100*row.gap, 1-i, s=75, color=colors[i])
    left.axhline(0, lw=.8, color="black")
    left.set_xticks(annual.index[::3])
    left.set_ylabel("Return difference (percentage points)")
    left.legend(frameon=False)
    left.set_title("Calendar return minus mixed baseline", loc="left", weight="bold")
    right.axvline(0, color="black", lw=.8)
    right.set_yticks([1, 0], ["Put", "Collar"])
    right.set_ylim(-.6, 1.6)
    right.set_title("2021-2025 tail loss difference", loc="left", weight="bold")
    right.set_xlabel("Daily 95% ES gap (percentage points)\nPaired 95% block intervals")
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig("reports/figures/robustness.png", dpi=160)


def main():
    source = Path("data/processed/research")
    if (source/"settings.toml").read_bytes() != Path("configs/research.toml").read_bytes():
        raise ValueError("Refresh the unified research outputs")
    out = source.parent/"robustness"
    out.mkdir(exist_ok=True)
    nav = pd.read_csv(source/"nav.csv", index_col=0, parse_dates=True)
    daily = nav.pct_change(fill_method=None).iloc[1:]
    volatility = daily.rolling(63).std()*np.sqrt(252)
    ledger, pnl = [pd.read_csv(source/f"{name}.csv", index_col=[0, 1], parse_dates=[1])
                   for name in ("ledger", "daily_pnl")]
    tables = {}
    for label, (first, last) in PERIODS.items():
        sample = daily.loc[str(first):str(last)]
        table = evaluate_period(nav, sample, ledger, pnl, volatility)
        print(label, len(sample))
        print(table.loc[MIXED, ["cagr", "drawdown", "expected_shortfall", "net_outlay"]].round(6))
        print(table.loc[["Equal", "Target", "Parity"], ["target_gap", "risk_range"]].round(6))
        tables[label] = table
    pd.concat(tables).to_csv(out/"periods.csv")
    annual = (daily+1).groupby(daily.index.year).prod()-1
    annual.to_csv(out/"annual.csv")
    print("Years ahead", annual[MIXED].gt(annual[MIXED[0]], axis=0).sum())
    intervals = paired_intervals(daily.loc["2021":"2025", MIXED])
    print(intervals.round(6))
    intervals.to_csv(out/"intervals.csv")
    labels = regime_labels(daily.SPY, indicators(daily.index).VIXCLS)
    regimes = daily.groupby(labels).mean()
    regimes.insert(0, "sessions", labels.value_counts())
    print(regimes[["sessions", *MIXED]].round(7))
    regimes.to_csv(out/"regimes.csv")
    plot(annual, intervals)


if __name__ == "__main__":
    main()
