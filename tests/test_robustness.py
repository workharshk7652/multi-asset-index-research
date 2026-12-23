import numpy as np
import pandas as pd
import pytest

from quant_engine.robustness import circular_indices, hac_mean_se, paired_intervals, regime_labels


def test_paired_constant_difference_and_wrapping():
    x = np.linspace(-.02, .02, 53)
    sample = pd.DataFrame({"base": x, "other": x+.001})
    result = paired_intervals(sample, repetitions=50, block=7)
    np.testing.assert_allclose(result.loc[("mean", "other")].iloc[:3], .252)
    np.testing.assert_allclose(result.loc[("ES", "other")].iloc[:3], -.001)
    idx = circular_indices(53, 7, np.random.default_rng(4))
    assert len(idx) == 53
    assert (np.diff(idx[:49].reshape(-1, 7), axis=1) % 53 == 1).all()


def test_bartlett_and_regime_override():
    assert hac_mean_se([1., -1.], 1) == pytest.approx(126)
    dates = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-02-03"])
    labels = regime_labels(pd.Series([.1, -.05, -.1], index=dates),
                           pd.Series([.2, .3, .1], index=dates))
    assert labels.tolist() == ["Bull", "High VIX", "Bear"]
