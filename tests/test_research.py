from pathlib import Path
import tomllib

import numpy as np
import pandas as pd

from quant_engine.research import compare


def test_configured_comparison_and_timing():
    config = tomllib.loads((Path(__file__).parents[1]/"configs/research.toml").read_text())
    config.update(start="2020-03", end="2020-05")
    config["allocation"]["window"] = 30
    dates = pd.bdate_range("2020-01-01", "2020-05-29")
    inputs = pd.DataFrame({"DGS3MO": .01, "VIXCLS": .25}, index=dates)
    rng = np.random.default_rng(45)
    frames = {}
    for asset in ["SPY", "IEF", "GLD"]:
        x = 100*np.exp(rng.normal(0, .01, len(dates)).cumsum())
        frames[asset] = pd.DataFrame({"Close": x, "Adj Close": x, "Dividends": 0.,
                                      "Capital Gains": 0., "Stock Splits": 0.}, index=dates)
    result = compare(config, frames, inputs)
    assert list(result["metrics"].index) == config["strategies"]
    assert result["ledger"].loc["Equity Collar"].iloc[-1].call_units == 0
    assert result["nav"].iloc[0].eq(config["capital"]).all()
    # Change the signal for the execution close and beyond, keeping execution prices.
    frames["SPY"].loc["2020-03-31":, "Adj Close"] *= 1.2
    config["strategies"] = ["SPY", "Parity"]
    other = compare(config, frames, inputs)
    pd.testing.assert_frame_equal(result["nav"].loc[:"2020-04-29", ["SPY", "Parity"]],
                                  other["nav"].loc[:"2020-04-29"])
    assert not np.isclose(result["ledger"].loc["Parity"].spy_units.loc["2020-04-30"],
                          other["ledger"].loc["Parity"].spy_units.loc["2020-04-30"])
