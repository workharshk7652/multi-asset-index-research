import numpy as np
import pandas as pd
import pytest

from quant_engine.analytics import attribution, report, tail_risk
from quant_engine.overlay_simulation import simulate_overlay
from quant_engine.overlays import Overlay


def test_fractional_tail_and_sign():
    r = pd.DataFrame({"A": [-.2, -.1, 0, .05, .1]})
    row = tail_risk(r, .7).loc["A"]
    assert row.historical_var == pytest.approx(.1)
    assert row.expected_shortfall == pytest.approx(.25/1.5)
    assert tail_risk(r, .8).loc["A", "expected_shortfall"] == pytest.approx(.2)


def test_excess_ratios_and_benchmark():
    dates = pd.date_range("2020-01-01", periods=4)
    r = np.array([.02, -.01, .02])
    nav = pd.DataFrame({"A": np.r_[1, (1+r).cumprod()],
                        "B": np.r_[1, (1+2*r).cumprod()]}, index=dates)
    rf = pd.Series(.005, index=dates[1:])
    metrics, _, corr = report(nav, rf, "A")
    assert metrics.loc["B", "beta"] == pytest.approx(2)
    assert corr.loc["A", "B"] == pytest.approx(1)
    assert metrics.loc["A", "sharpe"] == pytest.approx(.005*np.sqrt(252)/r.std(ddof=1))
    assert metrics.loc["A", "sortino"] == pytest.approx(.005*np.sqrt(252*3)/.015)
    assert metrics.loc["A", "calmar"] == pytest.approx(metrics.loc["A", "cagr"]/.01)


def test_daily_attribution_and_risk_sum():
    dates = pd.to_datetime(["2021-01-29", "2021-02-12", "2021-02-26"])
    close = pd.DataFrame({"SPY": [100, 98, 88]}, index=dates)
    income = pd.DataFrame({"SPY": [0, 1, 0]}, index=dates)
    inputs = pd.DataFrame({"DGS3MO": .01, "VIXCLS": .2}, index=dates)
    path = simulate_overlay(close, income, inputs, [.9], Overlay("Protective put"))
    pnl, risk = attribution(path, close, income, 100000)
    assert pnl.options.iloc[0] == pytest.approx(0)
    assert pnl.options.sum() == pytest.approx(path.premium.sum()+path.settlement.sum())
    assert pnl.sum().sum() == pytest.approx(path.nav.iloc[-1]-100000)
    nav = path.nav.copy()
    nav.iloc[0] = 100000
    assert risk.sum() == pytest.approx(nav.pct_change().std()*np.sqrt(252))
    path.loc[dates[1], "cash"] += 1
    with pytest.raises(ArithmeticError):
        attribution(path, close, income, 100000)
