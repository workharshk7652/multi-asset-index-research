import pandas as pd
import pytest

from quant_engine.market_data import history


def test_cache_and_invalid_quotes(tmp_path, monkeypatch):
    quotes = pd.DataFrame({"Close": [10, 11], "Adj Close": [9, 11]},
                          index=pd.date_range("2020-01-02", periods=2, tz="US/Eastern"))
    monkeypatch.setattr("yfinance.Ticker.history", lambda *a, **kw: quotes.copy())
    first = history("SPY", cache=tmp_path)
    quotes.iloc[0, 0] = 0
    pd.testing.assert_frame_equal(first, history("SPY", cache=tmp_path), check_freq=False)
    with pytest.raises(ValueError):
        history("IEF", cache=tmp_path)
