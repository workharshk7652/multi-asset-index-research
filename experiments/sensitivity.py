"""Run predeclared full-sample changes independently of split evaluation."""

import tomllib
from copy import deepcopy
from pathlib import Path

import numpy as np
import pandas as pd

from quant_engine.alignment import indicators
from quant_engine.market_data import history
from quant_engine.research import compare


def main():
    config = tomllib.loads(Path("configs/research.toml").read_text())
    frames = {s: history(s) for s in ["SPY", "IEF", "GLD"]}
    close = pd.DataFrame({s: f.Close for s, f in frames.items()})
    inputs = indicators(close.index)
    mixed = ["Mixed Unhedged", "Mixed Collar"]
    cases = {
        "Base": ["Parity", "Target", *mixed],
        "63 days": ["Parity"],
        "No shrinkage": ["Parity"],
        "Quarterly": ["Parity", *mixed],
        "8% target": ["Target"],
        "90/110": mixed,
        "Double fees": mixed,
        "70% VIX": mixed,
    }
    rows = []
    for case, names in cases.items():
        cfg = deepcopy(config)
        cfg.update(strategies=names, benchmark=names[0])
        signals = inputs.copy()
        if case == "63 days":
            cfg["allocation"]["window"] = 63
        elif case == "No shrinkage":
            cfg["allocation"]["shrink"] = 0
        elif case == "Quarterly":
            cfg["interval_months"] = 3
        elif case == "8% target":
            cfg["allocation"]["target"] = .08
        elif case == "90/110":
            cfg["options"].update(put=.90, call=1.10)
        elif case == "Double fees":
            cfg["etf_bps"] *= 2
            cfg["premium_bps"] *= 2
        elif case == "70% VIX":
            signals["VIXCLS"] *= .7
        result = compare(cfg, frames, signals)
        table = result["metrics"][["cagr", "volatility", "max drawdown", "expected_shortfall"]].copy()
        table["weight_distance"] = np.nan
        if "Parity" in names:
            path = result["ledger"].loc["Parity"]
            dates = path.index
            dates = dates[~dates.to_period("M").duplicated(keep="last")][:-1:cfg.get("interval_months", 1)]
            units = path.loc[dates, ["spy_units", "ief_units", "gld_units"]]
            dollars = units.to_numpy()*close.loc[dates].to_numpy()
            weights = pd.DataFrame(dollars/dollars.sum(axis=1, keepdims=True), index=dates)
            if case == "Base":
                base = weights
            table.loc["Parity", "weight_distance"] = .5*(weights-base.loc[dates]).abs().sum(axis=1).mean()
        rows.append(table)
    output = pd.concat(rows, keys=cases.keys(), names=["case", "strategy"])
    print(output.round(5).to_string())
    folder = Path("data/processed/robustness")
    folder.mkdir(parents=True, exist_ok=True)
    output.to_csv(folder/"sensitivity.csv")


if __name__ == "__main__":
    main()
