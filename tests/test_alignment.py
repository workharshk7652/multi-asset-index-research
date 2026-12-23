import pandas as pd
import pytest

from quant_engine.alignment import aligned_prices, prior_values


def test_reject_unmatched_prices():
    a = pd.DataFrame({"Adj Close": [1, 2]})
    with pytest.raises(ValueError):
        aligned_prices({"A": a, "B": a.iloc[:1]})


def test_prior_only_and_staleness():
    dates = pd.date_range("2020-01-01", periods=10)
    data = pd.Series([1, None, 3], index=dates[:3])
    assert prior_values(data, dates[1:4]).tolist() == [1, 1, 3]
    with pytest.raises(ValueError):
        prior_values(data.iloc[:1], dates[-1:])
