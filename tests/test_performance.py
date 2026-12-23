import pandas as pd
import pytest

from quant_engine.performance import performance


def test_first_loss_and_recovery():
    metrics, dd = performance(pd.DataFrame({"A": [100, 75, 120, 108]}))
    assert dd.A.tolist() == pytest.approx([0, -.25, 0, -.1])
    assert metrics.loc["A", "max drawdown"] == pytest.approx(-.25)
    assert metrics.loc["A", "cumulative"] == pytest.approx(.08)
