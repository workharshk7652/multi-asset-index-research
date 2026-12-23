import numpy as np
import pandas as pd
import pytest

from quant_engine.portfolio import simulate


def test_first_close_of_month_and_no_lookahead():
    dates = pd.to_datetime(["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-04"])
    r = pd.DataFrame({"A": [1., 0., .1, .2], "B": [0.] * 4}, index=dates)
    w = pd.Series({"B": .4, "A": .6})
    path = simulate(r, w, capital=100)
    assert path.traded.gt(0).tolist() == [False, False, True, False]
    assert path.weight_A.iloc[1] == pytest.approx(.75)
    assert path.weight_A.iloc[2] == pytest.approx(.6)
    assert path.nav.iloc[2] == pytest.approx(172 - path.cost.iloc[2])
    assert path.nav.iloc[3] == pytest.approx(path.nav.iloc[2] * 1.12)
    pd.testing.assert_frame_equal(path.iloc[:3], simulate(r.iloc[:3], w, capital=100))
    assert simulate(r, w, 100, 0).nav.iloc[-1] > path.nav.iloc[-1]
    assert simulate(r, w, 100, monthly=False).nav.iloc[-1] == pytest.approx(198.4)
    with pytest.raises(ValueError):
        simulate(r, w * 2)
    with pytest.raises(ValueError):
        simulate(r.replace(.1, np.nan), w)
