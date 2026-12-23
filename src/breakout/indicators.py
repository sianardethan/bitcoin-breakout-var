"""Technical indicators, all computed with past data only (no look-ahead)."""
import numpy as np
import pandas as pd


def donchian(df, entry_window=20, exit_window=10):
    """Highest high of the previous `entry_window` days and lowest low of the previous `exit_window` days.

    shift(1) excludes today, so a breakout means today's close beats the past channel.
    """
    upper = df["high"].rolling(entry_window).max().shift(1)
    lower = df["low"].rolling(exit_window).min().shift(1)
    return upper, lower


def atr(df, window=14):
    """Average True Range: average daily range, including overnight gaps."""
    prev_close = df["close"].shift(1)
    true_range = pd.concat([df["high"] - df["low"],
                            (df["high"] - prev_close).abs(),
                            (df["low"] - prev_close).abs()], axis=1).max(axis=1)
    return true_range.rolling(window).mean()


def realized_vol(returns, window=30, periods_per_year=365):
    """Annualized volatility of daily returns (Bitcoin trades every day, so 365)."""
    return returns.rolling(window).std() * np.sqrt(periods_per_year)
