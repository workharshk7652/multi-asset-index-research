import numpy as np
import pandas as pd
import pytest

from quant_engine.overlay_simulation import simulate_overlay
from quant_engine.overlays import Overlay


def run(name, end=90, fee=0):
    dates = pd.to_datetime(["2020-01-31", "2020-02-12", "2020-02-28"])
    quotes = pd.DataFrame({"SPY": [100, 95, end], "IEF": [100, 100, 102]}, index=dates)
    income = pd.DataFrame({"SPY": [5, 1, 0], "IEF": [0, 0, 0]}, index=dates)
    inputs = pd.DataFrame({"DGS3MO": 0., "VIXCLS": .2}, index=dates)
    return simulate_overlay(quotes, income, inputs, [.6, .3], Overlay(name),
                            capital=1000, etf_bps=10, premium_bps=fee)


def test_put_mark_and_settlement():
    path = run("Protective put", fee=100)
    first, mid, last = path.iloc
    assert first.premium == pytest.approx(-first.option)
    assert first.nav == pytest.approx(1000-first.fees)
    assert first.fees == pytest.approx(-.01*first.premium)
    assert mid.option > 0 and mid.income == 6
    assert last.settlement == pytest.approx(30)
    assert last.option == 0
    assert last.nav == pytest.approx(540+306+100+6+30+first.premium-first.fees)
    np.testing.assert_allclose(path.nav, path.cash+path.etfs+path.option)


def test_final_call_funded_by_sale():
    path = run("Covered call", end=150)
    last = path.iloc[-1]
    assert last.settlement == pytest.approx(-270)
    assert last.cash == 0 and last.fees > 0
    assert last.nav == pytest.approx(900+306+106+path.premium.sum()-270-last.fees)


def test_roll_settles_old_position_before_opening_new_one():
    dates = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-03-31"])
    quotes = pd.DataFrame({"SPY": [100, 80, 80]}, index=dates)
    inputs = pd.DataFrame({"DGS3MO": 0., "VIXCLS": .2}, index=dates)
    path = simulate_overlay(quotes, quotes*0, inputs, [.9], Overlay("Collar"), capital=1000)
    first, roll, last = path.iloc
    assert roll.settlement == pytest.approx(135)
    assert roll.option == pytest.approx(-roll.premium)
    assert roll.nav == pytest.approx(first.cash + 720 + 135 - roll.fees)
    assert last.settlement == last.premium == last.option == 0


def test_scheduled_positions_and_signed_greeks():
    from quant_engine.pricing import Option
    from quant_engine.pricing.risk import greeks, Greeks

    dates = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-03-31"])
    quotes = pd.DataFrame({"SPY": [100, 110, 120]}, index=dates)
    inputs = pd.DataFrame({"DGS3MO": 0., "VIXCLS": .2}, index=dates)
    targets = pd.DataFrame({"SPY": [.5, 0.]}, index=dates[:-1])
    rule = Overlay("Covered call")
    path = simulate_overlay(quotes, quotes*0, inputs, targets, rule, capital=1000)
    np.testing.assert_allclose(path.call_units, [-5, 0, 0])
    expected = -5*np.array(greeks(Option("call", 105), 100, 28/365, 0, .2, .02))
    np.testing.assert_allclose(path[list(Greeks._fields)].iloc[0], expected)
    assert path.settlement.iloc[1] == pytest.approx(-25)
    assert path.nav.iloc[-1] == path.cash.iloc[1]
    with pytest.raises(ValueError):
        simulate_overlay(quotes, quotes*0, inputs, targets.iloc[:1], rule)


def test_quarterly_roll_does_not_settle_each_month():
    dates = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-03-31", "2020-04-30"])
    quotes = pd.DataFrame({"SPY": [100, 80, 90, 85]}, index=dates)
    inputs = pd.DataFrame({"DGS3MO": 0., "VIXCLS": .2}, index=dates)
    path = simulate_overlay(quotes, quotes*0, inputs, [.5], Overlay("Protective put"),
                            capital=1000, interval=3)
    np.testing.assert_allclose(path.settlement, [0, 0, 0, 50])
    assert (path.premium != 0).sum() == 1
