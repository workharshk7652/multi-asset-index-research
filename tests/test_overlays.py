import numpy as np
import pytest

from quant_engine.overlays import Overlay, fund, marks


@pytest.mark.parametrize("name,low,high", [
    ("Unhedged", 0, 0), ("Covered call", 0, -5),
    ("Protective put", 5, 0), ("Collar", 5, -5)])
def test_signed_expiry(name, low, high):
    legs = Overlay(name, coverage=.5).legs(100)
    for spot, expected in [(85, low), (100, 0), (115, high)]:
        assert sum(marks(legs, spot, 0, .03, .2, .02).values()) == pytest.approx(expected)


def test_premium_funding_and_no_hidden_leverage():
    target = np.array([.6, .3, .08])
    for price in [10., -10.]:
        dollars, cash, fees = fund(100, np.zeros(3), target, 100, {"put": price}, .001, .01)
        assert cash >= 0
        assert dollars.sum() <= 98
        assert dollars.sum()+cash+fees+price*dollars[0]/100 == pytest.approx(100)
        if price > 0:
            assert dollars.sum() < 98
        else:
            np.testing.assert_allclose(dollars, [60, 30, 8])
    with pytest.raises(ValueError):
        Overlay("Covered call", coverage=1.1)
