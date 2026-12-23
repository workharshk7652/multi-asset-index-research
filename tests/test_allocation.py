import numpy as np
import pytest

from quant_engine.allocation import covariance, markowitz, minimum_variance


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
