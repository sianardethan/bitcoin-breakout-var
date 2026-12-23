import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from breakout import Params, run
from breakout.indicators import donchian

DATA = Path(__file__).parents[1] / "data" / "btc_usd_daily.csv"


def load():
    return pd.read_csv(DATA, parse_dates=["date"], index_col="date")


def test_donchian_uses_only_past_days():
    df = pd.DataFrame({"high": np.arange(30.0), "low": np.arange(30.0)})
    upper, _ = donchian(df, 20, 10)
    # on day 25 the channel is the max of days 5..24, so 24, not today's 25
    assert upper.iloc[25] == 24


def test_var_never_above_limit():
    res = run(load())
    assert res["var"].max() <= Params().var_limit + 1e-6


def test_no_leverage():
    res = run(load())
    assert (res["position"] <= res["equity"] * 1.05).all()   # small slack for overnight moves


def test_always_invested_is_always_in():
    from dataclasses import replace
    res = run(load(), replace(Params(), always_in=True))
    assert res.loc["2016":, "in_trade"].all()
