"""Runs the strategy and the benchmarks, then writes results/results.md and results/equity.png.

Parameters are fixed in advance (see Params). They were not tuned on the test period:
results are reported separately for 2015-2022 (development) and 2023-2026 (test).
"""
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))
from breakout import Params, run, stats, var_exceptions

df = pd.read_csv("data/btc_usd_daily.csv", parse_dates=["date"], index_col="date")
p = Params()
strategy = run(df, p)
always = run(df, replace(p, always_in=True))
periods = {"Development 2015-2022": ("2015-01-01", "2022-12-31"),
           "Test 2023-2026": ("2023-01-01", str(df.index[-1].date()))}

lines = ["# Results", "",
         f"Data: Bitstamp BTC/USD daily prices, {df.index[0].date()} to {df.index[-1].date()}. "
         f"Capital ${p.capital:,.0f}, 99% 10-day VaR limit ${p.var_limit:,.0f}, costs {p.cost:.1%} per trade.", ""]
for name, (a, b) in periods.items():
    rows = [("Breakout strategy", stats(strategy.loc[a:b, "equity"], strategy.loc[a:b, "position"])),
            ("Always invested, same VaR limit", stats(always.loc[a:b, "equity"], always.loc[a:b, "position"])),
            ("Buy and hold, no limit", stats(df.loc[a:b, "close"]))]
    lines += [f"## {name}", "", "| | CAGR | Volatility | Sharpe | Max drawdown | Time invested |",
              "|---|---|---|---|---|---|"]
    for label, s in rows:
        inv = f"{s['Time invested']:.0%}" if "Time invested" in s else "100%"
        lines.append(f"| {label} | {s['CAGR']:.1%} | {s['Volatility']:.1%} | {s['Sharpe']:.2f} | "
                     f"{s['Max drawdown']:.1%} | {inv} |")
    exc, n = var_exceptions(strategy.loc[a:b])
    lines += ["", f"Highest VaR held overnight: ${strategy.loc[a:b, 'var'].max():,.0f}. "
              f"Real 10-day losses above the VaR forecast: {exc} out of {n} invested days "
              f"(about {n // 100} expected at 99%).", ""]

fig, ax = plt.subplots(figsize=(8, 4))
for label, res in [("Breakout strategy", strategy), ("Always invested, same VaR limit", always)]:
    eq = res.loc["2015-01-01":, "equity"]
    ax.plot(eq.index, eq / 1e6, label=label)
ax.axvline(pd.Timestamp("2023-01-01"), color="grey", ls="--", lw=1)
ax.text(pd.Timestamp("2023-02-01"), ax.get_ylim()[1] * 0.95, "test period", color="grey", va="top")
ax.set_ylabel("Equity ($M)"); ax.set_title("Bitcoin breakout under a $100k VaR limit")
ax.legend(); ax.grid(alpha=0.3); fig.tight_layout()
Path("results").mkdir(exist_ok=True)
fig.savefig("results/equity.png", dpi=120)
Path("results/results.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
