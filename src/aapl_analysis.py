"""AAPL moving-average trend-following vs buy-and-hold.
Educational reconstructed implementation, not the author's original source code."""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

TRADING_DAYS = 252
OUTPUT_DIR = Path("outputs")

@dataclass(frozen=True)
class BacktestConfig:
    ticker: str = "AAPL"
    start: str = "2018-01-01"
    end: str = "2025-01-01"
    short_window: int = 20
    long_window: int = 50
    annual_risk_free_rate: float = 0.0
    transaction_cost_bps: float = 0.0

def download_prices(ticker: str, start: str, end: str) -> pd.DataFrame:
    raw = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
    if raw.empty:
        raise ValueError("No price data returned; check ticker, dates and connection.")
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    if "Close" not in raw.columns:
        raise ValueError("Downloaded data do not contain a Close price column.")
    prices = raw[["Close"]].rename(columns={"Close": "price"}).copy()
    prices["price"] = pd.to_numeric(prices["price"], errors="coerce")
    prices = prices.dropna()
    prices = prices[~prices.index.duplicated(keep="last")].sort_index()
    if len(prices) < 3 or (prices["price"] <= 0).any():
        raise ValueError("Insufficient or invalid price observations.")
    return prices

def build_backtest_frame(prices: pd.DataFrame, config: BacktestConfig) -> pd.DataFrame:
    if config.short_window <= 0 or config.long_window <= 0:
        raise ValueError("Moving-average windows must be positive.")
    if config.short_window >= config.long_window:
        raise ValueError("Short window must be smaller than long window.")
    if config.transaction_cost_bps < 0:
        raise ValueError("Transaction costs cannot be negative.")
    frame = prices.copy()
    frame["asset_return"] = frame["price"].pct_change()
    frame["short_ma"] = frame["price"].rolling(config.short_window).mean()
    frame["long_ma"] = frame["price"].rolling(config.long_window).mean()
    frame["signal"] = (frame["short_ma"] > frame["long_ma"]).astype(float)
    frame.loc[frame["long_ma"].isna(), "signal"] = np.nan
    frame["position"] = frame["signal"].shift(1)  # prevent same-day look-ahead
    frame["turnover"] = frame["position"].diff().abs()
    # Count the first valid long position as an initial entry from cash.
    first_valid = frame["position"].first_valid_index()
    if first_valid is not None:
        frame.loc[first_valid, "turnover"] = abs(float(frame.loc[first_valid, "position"]))
    frame["turnover"] = frame["turnover"].fillna(0.0)
    cost_rate = config.transaction_cost_bps / 10_000
    frame["transaction_cost"] = frame["turnover"] * cost_rate
    frame["strategy_return"] = frame["position"] * frame["asset_return"] - frame["transaction_cost"]
    frame["benchmark_return"] = frame["asset_return"]
    frame = frame.dropna(subset=["asset_return", "position", "strategy_return", "benchmark_return"]).copy()
    if frame.empty:
        raise ValueError("No valid backtest rows; use a longer period or shorter windows.")
    frame["strategy_equity"] = (1 + frame["strategy_return"]).cumprod()
    frame["benchmark_equity"] = (1 + frame["benchmark_return"]).cumprod()
    frame["strategy_peak"] = frame["strategy_equity"].cummax().clip(lower=1.0)
    frame["benchmark_peak"] = frame["benchmark_equity"].cummax().clip(lower=1.0)
    frame["strategy_drawdown"] = frame["strategy_equity"] / frame["strategy_peak"] - 1
    frame["benchmark_drawdown"] = frame["benchmark_equity"] / frame["benchmark_peak"] - 1
    return frame

def performance_metrics(returns: pd.Series, annual_risk_free_rate: float) -> dict[str, float]:
    returns = returns.dropna()
    if returns.empty:
        raise ValueError("Cannot calculate metrics from an empty return series.")
    equity = (1 + returns).cumprod()
    n = len(returns)
    total_return = float(equity.iloc[-1] - 1)
    annualized_return = float(equity.iloc[-1] ** (TRADING_DAYS / n) - 1)
    annualized_volatility = float(returns.std(ddof=1) * np.sqrt(TRADING_DAYS))
    daily_rf = (1 + annual_risk_free_rate) ** (1 / TRADING_DAYS) - 1
    excess = returns - daily_rf
    excess_std = float(excess.std(ddof=1))
    sharpe = float(excess.mean() / excess_std * np.sqrt(TRADING_DAYS)) if excess_std > 0 else float("nan")
    initial_date = returns.index[0] - pd.Timedelta(days=1)
    peak = pd.concat([pd.Series([1.0], index=[initial_date]), equity]).cummax().iloc[1:]
    max_drawdown = float((equity / peak - 1).min())
    return {"total_return": total_return, "annualized_return": annualized_return,
            "annualized_volatility": annualized_volatility, "sharpe_ratio": sharpe,
            "max_drawdown": max_drawdown, "observations": float(n)}

def create_metrics_table(frame: pd.DataFrame, annual_risk_free_rate: float) -> pd.DataFrame:
    rows = {
        "Trend-following": performance_metrics(frame["strategy_return"], annual_risk_free_rate),
        "Buy-and-hold": performance_metrics(frame["benchmark_return"], annual_risk_free_rate),
    }
    return pd.DataFrame.from_dict(rows, orient="index")

def save_charts(frame: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(frame.index, frame["strategy_equity"], label="Trend-following")
    ax.plot(frame.index, frame["benchmark_equity"], label="Buy-and-hold")
    ax.set(title="AAPL: Growth of $1", xlabel="Date", ylabel="Portfolio value")
    ax.legend(); ax.grid(alpha=0.25); fig.tight_layout()
    fig.savefig(output_dir / "aapl_equity_curves.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(frame.index, frame["strategy_drawdown"], label="Trend-following")
    ax.plot(frame.index, frame["benchmark_drawdown"], label="Buy-and-hold")
    ax.set(title="AAPL: Drawdown Comparison", xlabel="Date", ylabel="Drawdown")
    ax.legend(); ax.grid(alpha=0.25); fig.tight_layout()
    fig.savefig(output_dir / "aapl_drawdowns.png", dpi=160); plt.close(fig)

def run_analysis(config: BacktestConfig):
    prices = download_prices(config.ticker, config.start, config.end)
    frame = build_backtest_frame(prices, config)
    metrics = create_metrics_table(frame, config.annual_risk_free_rate)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUTPUT_DIR / "aapl_strategy_comparison.csv", index_label="date")
    metrics.to_csv(OUTPUT_DIR / "aapl_performance_metrics.csv")
    save_charts(frame, OUTPUT_DIR)
    return frame, metrics

def parse_args() -> BacktestConfig:
    parser = argparse.ArgumentParser(description="Compare AAPL trend-following with buy-and-hold.")
    parser.add_argument("--ticker", default="AAPL")
    parser.add_argument("--start", default="2018-01-01")
    parser.add_argument("--end", default="2025-01-01")
    parser.add_argument("--short-window", type=int, default=20)
    parser.add_argument("--long-window", type=int, default=50)
    parser.add_argument("--risk-free-rate", type=float, default=0.0)
    parser.add_argument("--transaction-cost-bps", type=float, default=0.0)
    a = parser.parse_args()
    return BacktestConfig(a.ticker, a.start, a.end, a.short_window, a.long_window,
                          a.risk_free_rate, a.transaction_cost_bps)

def main():
    config = parse_args()
    _, metrics = run_analysis(config)
    print("\nPerformance comparison")
    print(metrics.to_string(float_format=lambda value: f"{value:,.4f}"))
    print(f"\nOutputs saved to: {OUTPUT_DIR.resolve()}")

if __name__ == "__main__":
    main()
