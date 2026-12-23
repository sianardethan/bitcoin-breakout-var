# Bitcoin Breakout Strategy under a VaR Limit

A long-only trend-following strategy on Bitcoin, backtested on daily data from 2014 to 2026, with a hard risk constraint: the **99% 10-day Value at Risk must stay below $100,000** on $1M of capital.

> Personal reimplementation of my part of a team project at ESIEA (*Computing for Finance*), where three trading robots had to respect the same VaR limit. I was responsible for the Bitcoin breakout robot.

## Strategy

| Rule | Detail |
|---|---|
| Entry | Close above the highest high of the previous 20 days (Donchian breakout) **and** above the 100-day average (trend filter) |
| Exit | Close below the lowest low of the previous 10 days, or 3 ATR below the highest close since entry (trailing stop) |
| Sizing | Position scaled so it behaves like a 40%-volatility asset, no leverage |
| Risk limit | VaR = max(historical, EWMA) × √10, checked before every order and every day; the position is cut if it exceeds $100k |
| Execution | Signal on the close, order filled at the next day's open, 0.1% cost per trade |

Parameters were fixed in advance and **not tuned on the test period** (2023–2026).

## Results

Full tables in [results/results.md](results/results.md).

| Test period 2023–2026 | CAGR | Sharpe | Max drawdown | Time invested |
|---|---|---|---|---|
| Breakout strategy | 4.2% | 0.95 | −4.9% | 39% |
| Always invested, same VaR limit | 4.4% | 0.69 | −14.0% | 100% |
| Buy and hold, no limit | 28.5% | 0.76 | −65.5% | 100% |

![Equity curve](results/equity.png)

**How to read this:**
- The VaR limit is the main driver of returns: it caps the Bitcoin position at roughly a third of the capital, so no strategy under this limit can match unconstrained buy and hold.
- Compared with holding Bitcoin under the **same** limit, the breakout rules give a similar return with a much smaller drawdown (−4.9% vs −14.0%) and a better Sharpe ratio, both in development and in test.
- The VaR model is conservative: no 10-day loss exceeded the forecast (about 5 to 11 were expected at 99%). Taking the maximum of two estimates and the √10 rule both add prudence.

## Run it

```bash
pip install -r requirements.txt
python run_backtest.py   # writes results/results.md and results/equity.png
pytest
```

## Project structure

```
src/breakout/indicators.py   Donchian channels, ATR, realized volatility
src/breakout/risk.py         Historical and EWMA VaR
src/breakout/backtest.py     Daily simulation, position sizing, statistics
run_backtest.py              Runs everything and writes the results
data/btc_usd_daily.csv       Daily OHLC built from Bitstamp 1-minute candles
```

## Data

Daily prices built from the [Bitstamp BTC/USD 1-minute dataset](https://github.com/ff137/bitstamp-btcusd-minute-data) (MIT licence, see `data/LICENSE-data-source.txt`), aggregated by UTC day.

## Limits

- One asset and one set of parameters: results may not hold on other periods or markets.
- Sharpe ratios ignore the risk-free rate.
- The square-root-of-time rule assumes independent daily returns, which is only an approximation for Bitcoin.
