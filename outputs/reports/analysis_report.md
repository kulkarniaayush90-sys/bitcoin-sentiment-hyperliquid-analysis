<div align="center">

# Bitcoin Fear & Greed Sentiment vs Hyperliquid Trader Performance

**A quantitative research mini-project on sentiment regimes, trade direction, and risk-adjusted performance**

Author: `Aayush Kulkarni`

Date: `May 20, 2026`

This report examines whether trader performance, risk, and directional behavior change across Bitcoin sentiment regimes using historical Hyperliquid execution data.

</div>

---


## Table of Contents
- [Executive Summary](#executive-summary)
- [Research Questions](#research-questions)
- [Dataset Summary](#dataset-summary)
- [Methodology](#methodology)
- [Key Findings](#key-findings)
- [Robustness Checks](#robustness-checks)
- [Risk-Adjusted Comparison](#risk-adjusted-comparison)
- [Statistical Tests](#statistical-tests)
- [Visualizations](#visualizations)
- [Conclusion](#conclusion)
- [Future Work](#future-work)
- [Limitations](#limitations)


## Executive Summary
This project evaluates the relationship between Bitcoin market sentiment and Hyperliquid trader performance over the sample period in the repository. The analysis combines daily Fear & Greed sentiment with historical trade executions, then measures profitability, volatility, drawdown, regime persistence, and directional behavior across sentiment buckets.

Dataset scope: 211,224 trade rows, 32 accounts, and 246 symbols.

**Main findings**
- `Extreme Greed` produced the strongest average trade PnL at `67.89` per trade.
- The strongest risk-adjusted bucket was `Extreme Fear` in this sample, indicating that raw profitability should be interpreted alongside volatility and drawdown.
- The strongest average PnL bucket was `Extreme Greed`, reinforcing that the raw-return leader is not always the same as the most stable regime.
- SELL performance improved during greed regimes in the **full** sample, but weakens after excluding top accounts (see robustness chart).
- Trade outcomes were concentrated: the top 10 accounts accounted for `84.2%` of total PnL.
- Lag-1 sentiment and BTC-only splits are included to stress-test headline conclusions.

**High-level interpretation**
The sample suggests that sentiment is informative as a descriptive regime signal, but not as a standalone trading rule. The most defensible reading is that market stress and enthusiasm coincide with different directional and risk characteristics, while account-level concentration and regime persistence materially shape the observed results.


## Research Questions
| Question | Answer in this sample |
| -------- | --------------------- |
| Does sentiment relate to trader performance? | **Partially, descriptively.** Regime means differ; permutation ANOVA on daily net PnL is near the 5% threshold. Effect sizes are modest. |
| Is the relationship causal / tradable? | **Not established.** Same-day joins can inflate signal; lag-1 labels weaken patterns. No out-of-sample or cost model. |
| Is it actionable? | **Not as a standalone rule.** Extreme Greed SELL strength largely shrinks after removing top accounts. Concentration dominates. |
| What should a desk do next? | Segment by account and coin, paper-trade lagged sentiment features, and validate on held-out dates. |


## Dataset Summary
| metric               | value                                             |
| -------------------- | ------------------------------------------------- |
| Total trades         | 211,224                                           |
| Accounts             | 32                                                |
| Symbols              | 246                                               |
| Trade date range     | 2023-05-01 to 2025-05-01                          |
| Sentiment date range | 2018-02-01 to 2025-05-02                          |
| Sentiment classes    | Extreme Fear, Fear, Neutral, Greed, Extreme Greed |
| Matched rows         | 211,218                                           |
| Unmatched rows       | 6                                                 |


## Methodology
- Cleaned timestamps in both datasets and aligned all records to daily dates.
- Converted trade PnL, fee, and size fields to numeric types and removed unusable rows.
- Win rate uses net PnL after fees (`net_pnl > 0`), not gross closed PnL.
- Joined daily Fear & Greed labels to trades (same-day and lag-1 prior day for lookahead checks).
- Aggregated performance by sentiment regime, account, coin segment (BTC vs non-BTC), and Hyperliquid `Direction`.
- Calculated rolling volatility, cumulative net PnL, and drawdown on the full daily equity curve.
- Regime-level drawdown uses worst drawdown within each **contiguous** sentiment streak (not scrambled calendar days).
- Ran ANOVA, permutation ANOVA, and Kruskal-Wallis on daily net PnL; reported max |Cohen's d| as effect size.
- Stress-tested greed-era SELL strength after excluding the top three PnL accounts.


## Key Findings
1. `Extreme Greed` exhibited the highest average trade PnL in the sample at `67.89` (mean-driven; medians stay near zero).
2. `Extreme Fear` showed the strongest day-level Sharpe-like ratio (`0.51`), not `Extreme Greed` — raw return and stability diverge.
3. SELL trades were stronger in greed regimes (avg net PnL `58.60` in `Greed`, `113.94` in `Extreme Greed`), but after excluding the top 3 accounts Extreme Greed SELL avg net PnL fell to `71.84` from `113.94`.
4. Account-level concentration was material: the largest account generated `2,143,382.60` in total PnL; top 10 accounts contributed `84.2%` of total PnL.
5. Lag-1 sentiment labeling changes regime rankings versus same-day joins — see robustness section (reduces intraday lookahead concern).
6. Median trade net PnL remained close to zero across buckets; outcomes are skewed with whale-driven tails.


## Robustness Checks

### Lag-1 vs same-day sentiment
Trades matched to **prior-day** sentiment reduce same-day lookahead (Fear & Greed is daily; intraday trades may not know the closing label).

| classification | same_day_avg_net_pnl | lag1_avg_net_pnl | delta_lag_minus_same |
| -------------- | -------------------- | ---------------- | -------------------- |
| Extreme Fear   | 33.42                | 50.72            | 17.3                 |
| Fear           | 52.8                 | 51.92            | -0.88                |
| Neutral        | 33.26                | 18.6             | -14.66               |
| Greed          | 41.49                | 58.18            | 16.69                |
| Extreme Greed  | 67.22                | 61.38            | -5.83                |

### Extreme Greed BUY/SELL — full sample vs ex-top-3 accounts
| Side | ex_top_3_accounts | full_sample |
| ---- | ----------------- | ----------- |
| BUY  | 10.21             | 9.78        |
| SELL | 71.84             | 113.94      |

### BTC vs non-BTC (avg net PnL per trade)
| classification | BTC   | Non-BTC |
| -------------- | ----- | ------- |
| Extreme Fear   | -3.75 | 36.76   |
| Fear           | 43.05 | 54.65   |
| Neutral        | 30.42 | 33.67   |
| Greed          | 10.79 | 46.65   |
| Extreme Greed  | 36.04 | 69.24   |


## Risk-Adjusted Comparison
The table below compares the raw return profile with outcome dispersion across sentiment regimes. In this sample, the best stability-adjusted result came from `Extreme Fear`.

| classification | avg_pnl | std_pnl | sharpe_like |
| -------------- | ------- | ------- | ----------- |
| Extreme Fear   | 34.54   | 1136.06 | 0.51        |
| Fear           | 54.29   | 935.36  | 0.38        |
| Neutral        | 34.31   | 517.12  | 0.5         |
| Greed          | 42.74   | 1116.03 | 0.17        |
| Extreme Greed  | 67.89   | 766.83  | 0.32        |


## Sentiment Summary
| classification | trades | total_pnl  | avg_pnl | median_pnl | std_pnl | sharpe_like | risk_adjusted_return | max_drawdown | win_rate |
| -------------- | ------ | ---------- | ------- | ---------- | ------- | ----------- | -------------------- | ------------ | -------- |
| Extreme Fear   | 21400  | 739110.25  | 34.54   | 0.0        | 1136.06 | 0.51        | 9.02                 | -79321.81    | 0.37     |
| Fear           | 61837  | 3357155.44 | 54.29   | 0.0        | 935.36  | 0.38        | 23.95                | -136334.29   | 0.41     |
| Neutral        | 37686  | 1292920.68 | 34.31   | 0.0        | 517.12  | 0.5         | 146.88               | -8534.35     | 0.4      |
| Greed          | 50303  | 2150129.27 | 42.74   | 0.0        | 1116.03 | 0.17        | 57.47                | -36317.49    | 0.39     |
| Extreme Greed  | 39992  | 2715171.31 | 67.89   | 0.0        | 766.83  | 0.32        | 19.27                | -139513.63   | 0.47     |


## BUY vs SELL Performance
| classification | BUY   | SELL   |
| -------------- | ----- | ------ |
| Extreme Fear   | 34.11 | 34.98  |
| Fear           | 63.93 | 45.05  |
| Neutral        | 29.23 | 39.46  |
| Greed          | 25.0  | 59.69  |
| Extreme Greed  | 10.5  | 114.58 |


## Volatility Analysis
Average 14-day rolling volatility is highest when sentiment is `Extreme Fear`.

| classification | daily_std_net_pnl | avg_rolling_vol_14d | avg_rolling_vol_30d |
| -------------- | ----------------- | ------------------- | ------------------- |
| Extreme Fear   | 101116.45         | 85966.0             | 87092.09            |
| Fear           | 95605.37          | 51836.65            | 59020.91            |
| Neutral        | 37652.95          | 44935.85            | 46694.66            |
| Greed          | 62428.84          | 24830.45            | 28554.13            |
| Extreme Greed  | 72717.63          | 28385.6             | 28145.87            |


## Sentiment Persistence
| classification | regime_count | total_days | avg_duration_days | median_duration_days | max_duration_days | share_of_days |
| -------------- | ------------ | ---------- | ----------------- | -------------------- | ----------------- | ------------- |
| Extreme Fear   | 7            | 14         | 2.0               | 2.0                  | 4                 | 0.03          |
| Fear           | 24           | 91         | 3.79              | 2.5                  | 13                | 0.19          |
| Neutral        | 33           | 67         | 2.03              | 1.0                  | 8                 | 0.14          |
| Greed          | 43           | 193        | 4.49              | 2.0                  | 24                | 0.4           |
| Extreme Greed  | 24           | 114        | 4.75              | 1.5                  | 29                | 0.24          |


## Sentiment Transitions
| previous_classification | classification | days | avg_next_day_pnl | avg_next_day_net_pnl |
| ----------------------- | -------------- | ---- | ---------------- | -------------------- |
| Greed                   | Greed          | 150  | 7948.3           | 7679.68              |
| Extreme Greed           | Extreme Greed  | 90   | 20788.39         | 20532.64             |
| Fear                    | Fear           | 67   | 29757.41         | 28816.11             |
| Neutral                 | Neutral        | 34   | 17389.91         | 17026.55             |
| Extreme Greed           | Greed          | 24   | 29653.22         | 29460.5              |
| Greed                   | Extreme Greed  | 24   | 35175.67         | 35008.45             |
| Greed                   | Neutral        | 17   | 9666.19          | 8864.73              |
| Neutral                 | Fear           | 16   | 30281.34         | 29498.79             |
| Neutral                 | Greed          | 16   | -10666.89        | -11561.52            |
| Fear                    | Neutral        | 15   | 34617.09         | 33736.43             |
| Extreme Fear            | Extreme Fear   | 7    | 67166.65         | 65084.32             |
| Fear                    | Extreme Fear   | 7    | 38420.53         | 37090.19             |


## Statistical Tests
| test                                | statistic          | p_value               | effect_size | interpretation                                                            |
| ----------------------------------- | ------------------ | --------------------- | ----------- | ------------------------------------------------------------------------- |
| One-way ANOVA (daily net PnL)       | 2.669005300270112  | 0.03171566258258038   | 0.4793      | Compares mean daily net PnL across sentiment regimes (same-day label).    |
| Permutation ANOVA F-test            | 2.669005300270112  | 0.043                 | 0.4793      | Label-shuffle robustness check for daily net PnL differences.             |
| Kruskal-Wallis (daily net PnL)      | 19.439924450063604 | 0.0006439724622988394 | 0.4793      | Non-parametric alternative; less sensitive to outliers than ANOVA.        |
| Max |Cohen's d| across regime pairs |                    |                       | 0.4793      | Effect size complement to p-values; |d| > 0.5 is often considered medium. |

**Summary:** Daily net PnL differs across regimes at ~5% under permutation ANOVA. Report Cohen's d alongside p-values; with ~5 buckets and persistent regimes, treat significance as suggestive only.


## Visualizations
### Figure 1: Average Trade Performance Across Sentiment Regimes
![Average Trade Performance Across Sentiment Regimes](../charts/avg_pnl_by_sentiment.png)
**Caption:** Average closed PnL per trade by sentiment bucket.

**Interpretation:** This chart highlights whether returns are systematically different across fear and greed regimes. Higher bars indicate stronger average trade performance under that sentiment condition.

### Figure 2: Directional Trade Performance Across Sentiment Regimes
![Directional Trade Performance Across Sentiment Regimes](../charts/buy_sell_by_sentiment.png)
**Caption:** Average closed PnL for BUY and SELL trades under each sentiment regime.

**Interpretation:** This view helps separate sentiment effects from directional bias. It is useful for identifying whether buys or sells have historically performed better within each market regime.

### Figure 3: Daily Correlation Structure of Sentiment and Performance
![Daily Correlation Structure of Sentiment and Performance](../charts/correlation_heatmap.png)
**Caption:** Correlation matrix for daily sentiment, PnL, win rate, and volatility features.

**Interpretation:** The heatmap helps show how sentiment interacts with daily performance, trade frequency, and volatility. It is best read as a descriptive dependency map rather than a causal model.

### Figure 4: Cumulative Net PnL and Drawdown Profile
![Cumulative Net PnL and Drawdown Profile](../charts/cumulative_pnl_and_drawdown.png)
**Caption:** Cumulative net PnL and drawdown curve over time.

**Interpretation:** This figure shows whether performance was delivered steadily or in bursts and where capital experienced the largest drawdowns. It is a useful risk lens for portfolio evaluation.

### Figure 5: Rolling Daily Net PnL Volatility
![Rolling Daily Net PnL Volatility](../charts/rolling_volatility.png)
**Caption:** 14-day and 30-day rolling volatility of daily net PnL.

**Interpretation:** Rising rolling volatility can indicate a less stable trading environment or larger dispersion in outcomes. It helps contextualize return quality alongside raw profitability.

### Figure 6: Distribution of Trade-Level PnL
![Distribution of Trade-Level PnL](../charts/trade_distribution_histogram.png)
**Caption:** Histogram of trade-level closed PnL after trimming extreme outliers for readability.

**Interpretation:** The histogram reveals whether results are concentrated near zero, skewed to the right, or dominated by rare large winners and losers. Distribution shape matters for evaluating robustness.

### Figure 7: Trade PnL Dispersion by Sentiment Regime
![Trade PnL Dispersion by Sentiment Regime](../charts/pnl_boxplot_by_sentiment.png)
**Caption:** Boxplots of trade-level PnL across sentiment buckets.

**Interpretation:** Boxplots summarize the median, interquartile range, and outlier behavior for each regime. They are useful for understanding both central tendency and tail risk.

### Figure 8: Win-Rate Trend Over Time
![Win-Rate Trend Over Time](../charts/win_rate_trend.png)
**Caption:** Daily and rolling 14-day win rate through time.

**Interpretation:** This chart highlights whether execution quality improved or deteriorated over time. A smoother rolling line helps distinguish persistent regime changes from daily noise.

### Figure 9: Sentiment Regime Transition Matrix
![Sentiment Regime Transition Matrix](../charts/sentiment_transition_heatmap.png)
**Caption:** Transition counts between consecutive sentiment regimes.

**Interpretation:** The transition matrix shows which regimes tend to persist and where regime shifts occur. This is useful for identifying market state stickiness.

### Figure 10: Sentiment Persistence by Regime
![Sentiment Persistence by Regime](../charts/sentiment_persistence.png)
**Caption:** Average duration of consecutive sentiment regimes.

**Interpretation:** Longer regime durations suggest more persistent market states, while shorter durations point to faster sentiment reversals. Persistence can inform how quickly a strategy should adapt.

### Figure 11: Account Concentration by Total PnL
![Account Concentration by Total PnL](../charts/top_10_accounts_pnl.png)
**Caption:** Top 10 accounts ranked by total closed PnL.

**Interpretation:** This chart shows whether results are broadly distributed or concentrated in a small set of wallets. Concentration is important when judging whether the sample reflects a general edge or a few dominant participants.

### Figure 12: Risk-Adjusted Sentiment Regime Comparison
![Risk-Adjusted Sentiment Regime Comparison](../charts/risk_adjusted_sentiment.png)
**Caption:** Average PnL, standard deviation, and Sharpe-like ratio across sentiment buckets.

**Interpretation:** This chart compares raw performance with variability-adjusted metrics so the strongest regime can be judged on both return and stability.

### Figure 13: Cumulative Net PnL with Sentiment Regime Shading
![Cumulative Net PnL with Sentiment Regime Shading](../charts/cumulative_pnl_regime_shading.png)
**Caption:** Equity curve with background shading by same-day Fear & Greed classification.

**Interpretation:** Shows when aggregate trader PnL accumulated relative to market sentiment states.

### Figure 14: Median Net PnL and IQR by Sentiment
![Median Net PnL and IQR by Sentiment](../charts/median_iqr_by_sentiment.png)
**Caption:** Median and interquartile range of trade-level net PnL per regime (less sensitive to whales than means).

**Interpretation:** Medians near zero with wide IQRs indicate skewed, whale-influenced distributions.

### Figure 15: Same-Day vs Lag-1 Sentiment (Avg Net PnL)
![Same-Day vs Lag-1 Sentiment (Avg Net PnL)](../charts/same_day_vs_lag_sentiment.png)
**Caption:** Average net PnL per trade using same-day labels vs prior-day sentiment (avoids intraday lookahead).

**Interpretation:** A large gap suggests same-day joins may overstate predictability.

### Figure 16: BUY vs SELL Robustness (Full vs Ex-Top-3 Accounts)
![BUY vs SELL Robustness (Full vs Ex-Top-3 Accounts)](../charts/robustness_buy_sell.png)
**Caption:** Extreme Greed SELL edge compared after removing the three largest PnL accounts.

**Interpretation:** If the pattern collapses, conclusions should not be generalized to all traders.

### Figure 17: BTC vs Non-BTC Average Net PnL by Sentiment
![BTC vs Non-BTC Average Net PnL by Sentiment](../charts/btc_vs_non_btc.png)
**Caption:** Performance split by whether the traded coin is BTC.

**Interpretation:** Bitcoin sentiment may align more with BTC exposure than with altcoin trades.

### Figure 18: Trade Activity and Average Size by Sentiment
![Trade Activity and Average Size by Sentiment](../charts/activity_by_sentiment.png)
**Caption:** Trade counts and average USD size per sentiment regime.

**Interpretation:** Separates whether traders trade more or larger during certain sentiment states.


## Conclusion
The analysis indicates that trader performance is not uniform across Bitcoin sentiment regimes. `Extreme Greed` produced the strongest average PnL, while `Extreme Fear` had the strongest risk-adjusted profile in this sample. At the same time, `Extreme Greed` led on raw average PnL, which reinforces the distinction between return and stability.

Volatility widened most materially in stressed or highly reactive regimes, and the drawdown profile shows that profitability came with meaningful interim risk. The regime with the highest average rolling volatility was `Extreme Fear`, while the strongest drawdown regime in this sample was `Extreme Greed` and the average absolute drawdown across sentiment buckets was approximately `80,004.31`.

The account distribution is also highly concentrated, meaning the sample is influenced by a relatively small number of large participants. For that reason, the findings are best treated as descriptive research evidence rather than a trading rule that should be applied mechanically.

Overall, the project suggests that sentiment regimes can help explain when traders are more or less effective, but any live strategy would need additional validation, transaction cost modeling, and out-of-sample testing.


## Future Work
- Predictive modeling on top of the engineered sentiment features.
- Lightweight dashboard deployment for interactive exploration.
- Symbol-level performance segmentation.
- Leverage analysis to understand risk appetite by regime.
- Trader clustering based on behavior and PnL profiles.
- Real-time monitoring of sentiment shifts and regime changes.


## Limitations
- **Sample period only** — results are not out-of-sample validated.
- **Account concentration** — a few wallets drive aggregate PnL; population inference is weak.
- **Same-day sentiment join** — may overstate predictability vs lag-1 labels (both reported).
- **BTC sentiment on altcoins** — Fear & Greed targets Bitcoin; non-BTC trades may not align.
- **Fees & win rate** — net PnL used for wins; slippage and funding not modeled.
- **Drawdown** — regime drawdowns are within contiguous streaks; portfolio drawdown uses the full daily curve.
- **Causality** — descriptive associations only; no instrument or event study.


## Report Outputs
- Charts: `outputs\charts`
- CSV exports: `outputs\csv`
- Reports: `outputs\reports`
