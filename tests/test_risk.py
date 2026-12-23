import numpy as np
import pytest

from quant_engine.pricing import Option
from quant_engine.pricing.models import bsm
from quant_engine.pricing.risk import greeks, implied, numerical


@pytest.mark.parametrize("kind", ["call", "put"])
@pytest.mark.parametrize("vol", [.15, .4, 1.25])
def test_sensitivities_and_recovery(kind, vol):
    opt = Option(kind, 105)
    args = opt, 100, .7, .035, vol, .012
    np.testing.assert_allclose(greeks(*args), numerical(*args), atol=1e-6, rtol=1e-5)
    for method in ("newton", "bisection"):
        assert implied(opt, bsm(*args), 100, .7, .035, .012, method) == pytest.approx(vol)


def test_invalid_prices_and_nonconvergence():
    opt = Option("call", 80)
    for price in [19, 100]:
        with pytest.raises(ValueError):
            implied(opt, price, 100, 1, 0)
    with pytest.raises(ArithmeticError):
        implied(opt, 25, 100, 1, 0, iterations=1)
