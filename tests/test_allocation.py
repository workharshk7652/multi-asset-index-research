import numpy as np
import pytest

from quant_engine.allocation import contributions, covariance, exposure, markowitz, minimum_variance, risk_parity


def test_shrinkage():
    x = [[-.01, -.02], [0, 0], [.01, .02]]
    sample = covariance(x)
    np.testing.assert_allclose(sample, np.array([[1, 2], [2, 4]])*.0252)
    diagonal = covariance(x, 1)
    np.testing.assert_allclose(diagonal, np.diag(sample.diagonal()))
    assert np.linalg.cond(covariance(x, .2)) < np.linalg.cond(sample)


def test_two_asset_frontier():
    c = np.diag([.01, .04])
    means = np.array([.05, .10])
    np.testing.assert_allclose(minimum_variance(c), [.8, .2], atol=1e-6)
    np.testing.assert_allclose(markowitz(c, means), [.4, .6], atol=1e-6)
    np.testing.assert_allclose(minimum_variance(c, means, .10), [0, 1], atol=1e-7)
    with pytest.raises(ValueError):
        minimum_variance(c, means, .11)


def test_euler_and_parity():
    c = np.array([[.04, -.005], [-.005, .01]])
    w = risk_parity(c)
    np.testing.assert_allclose(w, [1/3, 2/3], atol=1e-6)
    marginal, parts = contributions(w, c)
    np.testing.assert_allclose(parts, marginal*w)
    assert parts.sum() == pytest.approx(np.sqrt(w @ c @ w))
    assert parts[0] == pytest.approx(parts[1])


def test_exposure_cap():
    assert exposure(.20) == .5
    assert exposure(0.) == exposure(1e-15) == 1
    assert exposure(.1, 0) == 0
    with pytest.raises(ValueError):
        exposure(-.1)
