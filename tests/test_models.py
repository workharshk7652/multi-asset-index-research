from math import exp

import pytest

from quant_engine.pricing import Option
from quant_engine.pricing.models import bounds, bsm, crr


def test_payoff_and_boundaries():
    assert Option("call", 100).payoff([90, 100, 110]).tolist() == [0, 0, 10]
    assert bsm(Option("put", 110), 100, 0, .05, .2) == 10
    assert bsm(Option("call", 100), 100, 1, .05, 0) == pytest.approx(100*(1-exp(-.05)))
    with pytest.raises(ValueError):
        bsm(Option("put", 100, True), 100, 1, .05, .2)


def test_parity_and_reference():
    call, put = Option("call", 100), Option("put", 100)
    args = 100, 1, .05, .2
    assert bsm(call, *args) == pytest.approx(10.45058357)
    gap = bsm(call, *args, .02) - bsm(put, *args, .02)
    assert gap == pytest.approx(100*(exp(-.02)-exp(-.05)))


@pytest.mark.parametrize("kind", ["call", "put"])
def test_tree(kind):
    eu, us = Option(kind, 100), Option(kind, 100, True)
    args = 100, 1, .05, .2
    low, high = bounds(eu, 100, 1, .05)
    assert low <= bsm(eu, *args) <= high
    price = crr(eu, *args, steps=500)
    assert abs(price - bsm(eu, *args)) < .005
    early = crr(us, *args, steps=500)
    if kind == "call":
        assert early == pytest.approx(price)
    else:
        assert early > price
