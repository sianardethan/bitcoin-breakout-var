"""Value at Risk (VaR) of the Bitcoin position.

VaR 99% over 10 days = the loss that should be exceeded only 1% of the time over 10 days.
Two estimates are computed and the more prudent (larger) one is kept:
  - historical: 1st percentile of the last 250 daily returns;
  - EWMA: normal distribution with a volatility that gives more weight to recent days (lambda = 0.94).
The 1-day VaR is scaled to 10 days with the square-root-of-time rule.
"""
import numpy as np
from scipy.stats import norm

Z99 = norm.ppf(0.99)


def ewma_vol(returns, lam=0.94):
    """Daily EWMA volatility, using returns up to and including each day."""
    return np.sqrt((returns**2).ewm(alpha=1 - lam, adjust=False).mean())


def var_per_dollar(hist_returns, ewma_sigma, horizon=10):
    """Loss per dollar invested, at 99%, over `horizon` days."""
    hist = -np.quantile(hist_returns, 0.01)
    ewma = Z99 * ewma_sigma
    return max(hist, ewma) * np.sqrt(horizon)
