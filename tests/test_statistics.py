import numpy as np
import pandas as pd

from quant_engine.statistics import estimates, rolling_volatility


def test_sample_estimates():
    r = pd.DataFrame({"a": [-.01, 0, .01], "b": [.02, 0, -.02]})
    summary, cov, corr = estimates(r)
    np.testing.assert_allclose(cov, np.array([[1, -2], [-2, 4]]) * .0001 * 252)
    np.testing.assert_allclose(corr, [[1, -1], [-1, 1]])
    np.testing.assert_allclose(summary["annual volatility"], rolling_volatility(r, 3).iloc[-1])
    np.testing.assert_allclose(summary["annual growth"], [.9999**84 - 1, .9996**84 - 1])
