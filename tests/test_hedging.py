import numpy as np

from quant_engine.pricing import Option
from quant_engine.pricing.hedging import hedge_errors
from quant_engine.pricing.models import bsm
from quant_engine.pricing.risk import greeks


def test_single_trade_and_financing():
    args = Option("call", 100), 100, 1, .05, .2
    shocks = np.array([[0.], [-1.]])
    terminal = 100*np.exp(.03 + .2*shocks[:, 0])
    shares = greeks(*args).delta
    bank = (bsm(*args) - 100*shares)*np.exp(.05)
    expected = bank + shares*terminal - np.maximum(terminal-100, 0)
    np.testing.assert_allclose(hedge_errors(*args, shocks), expected)
    paid = hedge_errors(*args, shocks, cost_bps=10)
    np.testing.assert_allclose(expected-paid, .001*shares*(100*np.exp(.05)+terminal))
