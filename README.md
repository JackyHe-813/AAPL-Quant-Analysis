# AAPL Quantitative Analysis

An educational comparison of a moving-average trend-following strategy and a buy-and-hold benchmark for Apple Inc. (AAPL).

> **Project status:** This repository contains a cleaned, extended reconstruction of the workflow described in the author's project notes and CV. It is not the original notebook or an exact reproduction of previously reported results. The sample period, assumptions and outputs should be checked against the original work before citing specific numerical findings.

## Research question

How does a simple moving-average trend rule compare with buy-and-hold in return and risk over a selected AAPL sample period?

## Method

1. Download adjusted historical prices using yfinance.
2. Calculate daily returns and 20-/50-day moving averages.
3. Generate a long/cash signal when the short moving average is above the long moving average.
4. Shift the signal by one trading day before applying it to returns, avoiding same-day look-ahead.
5. Optionally deduct transaction costs when positions change.
6. Compare total and annualized return, annualized volatility, Sharpe ratio and maximum drawdown.

## Assumptions and limitations

- 252 trading days per year.
- Default annual risk-free rate and transaction costs are zero; both are configurable.
- Long/cash only; no short selling or leverage.
- No taxes, slippage, market impact or portfolio constraints.
- Results depend on the sample period and parameter choices. A single-stock backtest does not establish general strategy effectiveness.
- Educational project, not investment advice.

## Structure

    AAPL-Quant-Analysis/
    ├── README.md
    ├── requirements.txt
    ├── .gitignore
    └── src/
        └── aapl_analysis.py

## Setup

Python 3.10+ recommended.

    python -m venv .venv
    # Windows: .venv\\Scripts\\activate
    # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt

## Run

    python src/aapl_analysis.py --start 2018-01-01 --end 2025-01-01

Optional parameters:

    python src/aapl_analysis.py --short-window 20 --long-window 50 --risk-free-rate 0.02 --transaction-cost-bps 5

The risk-free rate is an annual decimal (0.02 = 2%). Transaction cost is in basis points per one-way position change (5 bps = 0.05%).

The script writes daily results, a metrics table, an equity-curve chart and a drawdown chart to outputs/.

## Further research

- Test parameter sensitivity without selecting parameters on the final test period.
- Separate training and untouched out-of-sample periods.
- Document a risk-free proxy and align its frequency with daily returns.
- Add realistic commissions, bid-ask spread and execution assumptions.
- Extend the framework to multiple ETFs or stocks with a clear benchmark.

Market data are not redistributed. Check the provider's terms and data suitability before formal research use.
