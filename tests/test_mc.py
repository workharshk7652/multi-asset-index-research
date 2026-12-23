import numpy as np
import pytest

from quant_engine.pricing import Option
from quant_engine.pricing.models import bsm
from quant_engine.pricing.simulation import monte_carlo


@pytest.mark.parametrize("method", ["plain", "antithetic", "control"])
def test_estimator(method):
    args = Option("put", 100), 100, 1, .05, .2, .02
    result = monte_carlo(*args, method=method)
    assert result == monte_carlo(*args, method=method)
    assert abs(result.price - bsm(*args)) < 4 * result.stderr
    assert np.diff(result.interval95)[0] == pytest.approx(3.92 * result.stderr)


def test_variance_at_equal_budget():
    def variance(method):
        return np.var([monte_carlo(Option("call", 100), 100, 1, .05, .2,
                                   paths=2000, seed=i, method=method).price for i in range(60)])
    assert max(variance("control"), variance("antithetic")) < variance("plain")
