import numpy as np
import pytest

from quant_engine.portfolio import benchmarks, mark_to_market, rebalance


def test_targets_and_weight_drift():
    targets = benchmarks()
    np.testing.assert_allclose(targets.sum(), 1)
    assert (targets >= 0).all().all()
    np.testing.assert_equal(targets["SPY"].to_numpy(), [1, 0, 0])
    r, dollars = mark_to_market(np.array([60., 40.]), np.array([.1, -.1]))
    assert r == pytest.approx(.02)
    np.testing.assert_allclose(dollars, [66, 36])
    next_r, _ = mark_to_market(dollars, np.array([.1, 0]))
    assert next_r == pytest.approx(6.6 / 102)


def test_self_financing_trade():
    before = np.array([80., 20.])
    after, traded, cost = rebalance(before, np.array([.6, .4]), .001)
    np.testing.assert_allclose(after / after.sum(), [.6, .4])
    assert traded == pytest.approx(np.abs(after - before).sum())
    assert after.sum() + cost == pytest.approx(100)
    assert cost == pytest.approx(.001 * traded)
