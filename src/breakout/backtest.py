"""Daily backtest of a long-only Bitcoin breakout strategy with a VaR limit.

Timing: signals use the close of day t; orders are filled at the open of day t+1.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .indicators import atr, donchian, realized_vol
from .risk import ewma_vol, var_per_dollar


@dataclass
class Params:
    capital: float = 1_000_000      # starting equity in USD
    var_limit: float = 100_000      # max 99% 10-day VaR in USD
    entry_window: int = 20          # Donchian breakout channel
    exit_window: int = 10           # Donchian exit channel
    trend_window: int = 100         # trend filter: only buy above the 100-day average
    atr_window: int = 14
    atr_stop: float = 3.0           # trailing stop at 3 ATR below the highest close since entry
    target_vol: float = 0.40        # position sized so that it moves like a 40%-vol asset
    max_weight: float = 1.0         # no leverage
    cost: float = 0.001             # 0.1% per trade (fees + slippage)
    var_lookback: int = 250
    always_in: bool = False         # benchmark: hold Bitcoin all the time, same sizing and VaR limit
    rebalance_band: float = 0.25    # resize only if the target differs by more than 25%


def run(df, p=Params()):
    df = df.copy()
    df["ret"] = df["close"].pct_change()
    df["upper"], df["lower"] = donchian(df, p.entry_window, p.exit_window)
    df["sma"] = df["close"].rolling(p.trend_window).mean()
    df["atr"] = atr(df, p.atr_window)
    df["vol"] = realized_vol(df["ret"])
    df["ewma"] = ewma_vol(df["ret"].fillna(0))

    cash, units = p.capital, 0.0
    in_trade, peak_close, pending = False, 0.0, None
    rows = []
    for i in range(len(df)):
        d = df.iloc[i]
        # 1. Fill the order decided yesterday, at today's open
        if pending is not None:
            target_units = pending / d["open"] if pending > 0 else 0.0
            trade_value = abs(target_units - units) * d["open"]
            cash -= (target_units - units) * d["open"] + p.cost * trade_value
            units = target_units
            pending = None

        equity = cash + units * d["close"]
        ready = i >= max(p.var_lookback, p.trend_window) and not np.isnan(d["upper"])
        var_now = 0.0
        if ready:
            hist = df["ret"].iloc[i - p.var_lookback + 1:i + 1].to_numpy()
            var_dollar = var_per_dollar(hist, d["ewma"])

            # 2. Decide tomorrow's target position from today's close
            if p.always_in:
                in_trade = True
            elif in_trade:
                peak_close = max(peak_close, d["close"])
                stop = peak_close - p.atr_stop * d["atr"]
                if d["close"] < d["lower"] or d["close"] < stop:
                    in_trade, pending = False, 0.0
            elif d["close"] > d["upper"] and d["close"] > d["sma"]:
                in_trade, peak_close = True, d["close"]

            if in_trade:
                weight = min(p.target_vol / d["vol"], p.max_weight)
                value = min(weight * equity, p.var_limit / var_dollar)   # VaR check before every order
                current = units * d["close"]
                if current == 0:                                         # new entry
                    pending = value
                elif current * var_dollar > p.var_limit:                 # daily check: cut if over the limit
                    pending = value
                elif abs(value - current) > p.rebalance_band * current:  # resize only on large drifts
                    pending = value
            held = pending if pending is not None else units * d["close"]
            var_now = held * var_dollar                                  # VaR of the position kept overnight
        rows.append((df.index[i], equity, units * d["close"], var_now, in_trade))

    out = pd.DataFrame(rows, columns=["date", "equity", "position", "var", "in_trade"]).set_index("date")
    return out


def stats(equity, position=None, periods_per_year=365):
    r = equity.pct_change().dropna()
    years = len(r) / periods_per_year
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1
    vol = r.std() * np.sqrt(periods_per_year)
    sharpe = r.mean() / r.std() * np.sqrt(periods_per_year) if r.std() > 0 else 0.0
    dd = (equity / equity.cummax() - 1).min()
    res = {"CAGR": cagr, "Volatility": vol, "Sharpe": sharpe, "Max drawdown": dd}
    if position is not None:
        res["Time invested"] = (position > 0).mean()
    return res


def var_exceptions(result, horizon=10):
    """Backtest of the VaR model: how often the real 10-day loss exceeded the VaR forecast."""
    loss = -(result["equity"].shift(-horizon) - result["equity"])
    mask = (result["var"] > 0) & loss.notna()
    return int((loss[mask] > result["var"][mask]).sum()), int(mask.sum())
