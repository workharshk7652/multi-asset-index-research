import numpy as np
import pandas as pd
import pytest

from quant_engine.portfolio import rebalance, simulate
from quant_engine.rolling import evaluate


def test_lagged_weights_and_fixed_benchmark():
    dates = pd.bdate_range("2020-01-01", periods=100)
    daily = pd.DataFrame(np.random.default_rng(7).normal(0, .01, (100, 2)),
                         index=dates, columns=["A", "B"])
    cash = pd.Series(0., index=dates)
    start = dates[42]
    nav, w, _ = evaluate(daily, cash, start, window=30)
    benchmark = simulate(daily.loc[start:], pd.Series({"A": .5, "B": .5}))
    np.testing.assert_allclose(nav.Equal.iloc[1:], benchmark.nav)
    np.testing.assert_allclose(w[["A", "B", "Cash"]].sum(axis=1), 1)
    date = w.loc["Parity"].index[1]
    daily.loc[date:] *= 3
    changed = evaluate(daily, cash, start, window=30)[1]
    pd.testing.assert_frame_equal(w.xs(date, level="date"), changed.xs(date, level="date"))


def test_no_cash_fee():
    after, traded, cost = rebalance(np.array([100., 0.]), np.array([0., 1.]), .001,
                                    cash_last=True)
    assert traded == 100
    assert cost == pytest.approx(.1)
    assert after.sum() == pytest.approx(99.9)
