import numpy as np
import pandas as pd

from quant_engine.returns import cumulative, logarithmic, simple, total, wealth


def test_compounding_and_income():
    prices = pd.Series([100, 110, 99])
    r = simple(prices).iloc[1:]
    np.testing.assert_allclose(r, [.1, -.1])
    np.testing.assert_allclose(wealth(r), [110, 99])
    np.testing.assert_allclose(cumulative(r), [.1, -.01])
    np.testing.assert_allclose(logarithmic(prices).sum(), np.log(.99))
    np.testing.assert_allclose(total(prices, pd.Series([0, 0, 11])).iloc[1:], [.1, 0])


def test_gap_does_not_restart_wealth():
    assert wealth(pd.Series([.1, np.nan, .2])).iloc[1:].isna().all()
