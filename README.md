# Bitcoin Fear & Greed vs Hyperliquid Trader Performance

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![pandas](https://img.shields.io/badge/pandas-data%20analysis-150458)
![matplotlib](https://img.shields.io/badge/matplotlib-visualization-11557c)
![PDF](https://img.shields.io/badge/report-PDF%20%2B%20Markdown-success)

## Overview

Quantitative case study linking **Bitcoin Fear & Greed** sentiment to **Hyperliquid** trader performance: profitability, volatility, drawdown, regime persistence, directional bias, and **robustness checks** (lag-1 sentiment, whale exclusion, BTC vs alt segmentation).

Reproducible CLI pipeline → charts, CSV tables, Markdown + PDF report.

## Research objective

- Does trader profitability change across sentiment regimes?
- How do volatility and drawdown behave in fear vs greed?
- Do BUY/SELL outcomes differ by regime — and do they survive excluding top accounts?
- Does **lag-1** sentiment (prior day) tell a different story than same-day joins?
- Is performance driven by a few wallets or broad behavior?

## Data

| File | Location |
| ---- | -------- |
| Fear & Greed | `data/fear_greed_index.csv` |
| Hyperliquid trades | `data/historical_data.csv` (see [data/README.md](data/README.md)) |

## How to run

```bash
pip install -r requirements.txt
python main.py
```

Optional:

```bash
python main.py --output outputs --save-plots true --generate-report true
```

Tests (requires `historical_data.csv`):

```bash
pip install pytest
pytest tests/ -q
```

## Methodology (summary)

1. Clean timestamps; win rate on **net PnL after fees**.
2. Same-day and **lag-1** sentiment joins.
3. Regime drawdown on **contiguous** sentiment streaks.
4. ANOVA, permutation ANOVA, Kruskal–Wallis, Cohen's d on daily net PnL.
5. Robustness: ex-top-3 accounts, BTC vs non-BTC, account-equal-weight metrics.

## Key outputs

| Path | Contents |
| ---- | -------- |
| `outputs/charts/` | 18 PNG figures |
| `outputs/csv/` | Summary + robustness tables |
| `outputs/reports/` | `analysis_report.md`, `analysis_report.pdf` |

### Highlight charts

**Same-day vs lag-1 sentiment**

![Same day vs lag](outputs/charts/same_day_vs_lag_sentiment.png)

**Robustness: Extreme Greed BUY/SELL**

![Robustness](outputs/charts/robustness_buy_sell.png)

**Cumulative PnL with regime shading**

![Regime shading](outputs/charts/cumulative_pnl_regime_shading.png)

## Project layout

```text
prime.ai/
├── data/
├── outputs/
│   ├── charts/
│   ├── csv/
│   └── reports/
├── src/
│   ├── analysis.py    # pipeline, plots, report
│   └── metrics.py     # robustness & extended stats
├── tests/
├── main.py
└── requirements.txt
```

## Author

**Aayush Kulkarni**
