from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
from textwrap import fill

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from matplotlib.backends.backend_pdf import PdfPages

from src.metrics import (
    coin_segment_summary,
    extended_statistical_tests,
    lag_vs_same_day_comparison,
    max_drawdown_by_regime_streak,
    merge_with_sentiment,
    robustness_comparison,
    trade_direction_summary,
)


BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DATA_DIR = PROJECT_DIR / "data"
TRADE_FILE = DATA_DIR / "historical_data.csv"
SENTIMENT_FILE = DATA_DIR / "fear_greed_index.csv"
SENTIMENT_ORDER = ["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]
SENTIMENT_COLORS = {
    "Extreme Fear": "#b91c1c",
    "Fear": "#ef4444",
    "Neutral": "#64748b",
    "Greed": "#f59e0b",
    "Extreme Greed": "#16a34a",
}

REPORT_TITLE = "Bitcoin Fear & Greed Sentiment vs Hyperliquid Trader Performance"
REPORT_SUBTITLE = "A quantitative research mini-project on sentiment regimes, trade direction, and risk-adjusted performance"
REPORT_AUTHOR = "Aayush Kulkarni"

FIGURE_METADATA = [
    {
        "key": "avg_pnl_by_sentiment",
        "filename": "avg_pnl_by_sentiment.png",
        "title": "Average Trade Performance Across Sentiment Regimes",
        "caption": "Average closed PnL per trade by sentiment bucket.",
        "interpretation": "This chart highlights whether returns are systematically different across fear and greed regimes. Higher bars indicate stronger average trade performance under that sentiment condition.",
    },
    {
        "key": "buy_sell_by_sentiment",
        "filename": "buy_sell_by_sentiment.png",
        "title": "Directional Trade Performance Across Sentiment Regimes",
        "caption": "Average closed PnL for BUY and SELL trades under each sentiment regime.",
        "interpretation": "This view helps separate sentiment effects from directional bias. It is useful for identifying whether buys or sells have historically performed better within each market regime.",
    },
    {
        "key": "correlation_heatmap",
        "filename": "correlation_heatmap.png",
        "title": "Daily Correlation Structure of Sentiment and Performance",
        "caption": "Correlation matrix for daily sentiment, PnL, win rate, and volatility features.",
        "interpretation": "The heatmap helps show how sentiment interacts with daily performance, trade frequency, and volatility. It is best read as a descriptive dependency map rather than a causal model.",
    },
    {
        "key": "cumulative_pnl_and_drawdown",
        "filename": "cumulative_pnl_and_drawdown.png",
        "title": "Cumulative Net PnL and Drawdown Profile",
        "caption": "Cumulative net PnL and drawdown curve over time.",
        "interpretation": "This figure shows whether performance was delivered steadily or in bursts and where capital experienced the largest drawdowns. It is a useful risk lens for portfolio evaluation.",
    },
    {
        "key": "rolling_volatility",
        "filename": "rolling_volatility.png",
        "title": "Rolling Daily Net PnL Volatility",
        "caption": "14-day and 30-day rolling volatility of daily net PnL.",
        "interpretation": "Rising rolling volatility can indicate a less stable trading environment or larger dispersion in outcomes. It helps contextualize return quality alongside raw profitability.",
    },
    {
        "key": "trade_distribution_histogram",
        "filename": "trade_distribution_histogram.png",
        "title": "Distribution of Trade-Level PnL",
        "caption": "Histogram of trade-level closed PnL after trimming extreme outliers for readability.",
        "interpretation": "The histogram reveals whether results are concentrated near zero, skewed to the right, or dominated by rare large winners and losers. Distribution shape matters for evaluating robustness.",
    },
    {
        "key": "pnl_boxplot_by_sentiment",
        "filename": "pnl_boxplot_by_sentiment.png",
        "title": "Trade PnL Dispersion by Sentiment Regime",
        "caption": "Boxplots of trade-level PnL across sentiment buckets.",
        "interpretation": "Boxplots summarize the median, interquartile range, and outlier behavior for each regime. They are useful for understanding both central tendency and tail risk.",
    },
    {
        "key": "win_rate_trend",
        "filename": "win_rate_trend.png",
        "title": "Win-Rate Trend Over Time",
        "caption": "Daily and rolling 14-day win rate through time.",
        "interpretation": "This chart highlights whether execution quality improved or deteriorated over time. A smoother rolling line helps distinguish persistent regime changes from daily noise.",
    },
    {
        "key": "sentiment_transition_heatmap",
        "filename": "sentiment_transition_heatmap.png",
        "title": "Sentiment Regime Transition Matrix",
        "caption": "Transition counts between consecutive sentiment regimes.",
        "interpretation": "The transition matrix shows which regimes tend to persist and where regime shifts occur. This is useful for identifying market state stickiness.",
    },
    {
        "key": "sentiment_persistence",
        "filename": "sentiment_persistence.png",
        "title": "Sentiment Persistence by Regime",
        "caption": "Average duration of consecutive sentiment regimes.",
        "interpretation": "Longer regime durations suggest more persistent market states, while shorter durations point to faster sentiment reversals. Persistence can inform how quickly a strategy should adapt.",
    },
    {
        "key": "top_10_accounts_pnl",
        "filename": "top_10_accounts_pnl.png",
        "title": "Account Concentration by Total PnL",
        "caption": "Top 10 accounts ranked by total closed PnL.",
        "interpretation": "This chart shows whether results are broadly distributed or concentrated in a small set of wallets. Concentration is important when judging whether the sample reflects a general edge or a few dominant participants.",
    },
    {
        "key": "risk_adjusted_sentiment",
        "filename": "risk_adjusted_sentiment.png",
        "title": "Risk-Adjusted Sentiment Regime Comparison",
        "caption": "Average PnL, standard deviation, and Sharpe-like ratio across sentiment buckets.",
        "interpretation": "This chart compares raw performance with variability-adjusted metrics so the strongest regime can be judged on both return and stability.",
    },
    {
        "key": "cumulative_pnl_regime_shading",
        "filename": "cumulative_pnl_regime_shading.png",
        "title": "Cumulative Net PnL with Sentiment Regime Shading",
        "caption": "Equity curve with background shading by same-day Fear & Greed classification.",
        "interpretation": "Shows when aggregate trader PnL accumulated relative to market sentiment states.",
    },
    {
        "key": "median_iqr_by_sentiment",
        "filename": "median_iqr_by_sentiment.png",
        "title": "Median Net PnL and IQR by Sentiment",
        "caption": "Median and interquartile range of trade-level net PnL per regime (less sensitive to whales than means).",
        "interpretation": "Medians near zero with wide IQRs indicate skewed, whale-influenced distributions.",
    },
    {
        "key": "same_day_vs_lag_sentiment",
        "filename": "same_day_vs_lag_sentiment.png",
        "title": "Same-Day vs Lag-1 Sentiment (Avg Net PnL)",
        "caption": "Average net PnL per trade using same-day labels vs prior-day sentiment (avoids intraday lookahead).",
        "interpretation": "A large gap suggests same-day joins may overstate predictability.",
    },
    {
        "key": "robustness_buy_sell",
        "filename": "robustness_buy_sell.png",
        "title": "BUY vs SELL Robustness (Full vs Ex-Top-3 Accounts)",
        "caption": "Extreme Greed SELL edge compared after removing the three largest PnL accounts.",
        "interpretation": "If the pattern collapses, conclusions should not be generalized to all traders.",
    },
    {
        "key": "btc_vs_non_btc",
        "filename": "btc_vs_non_btc.png",
        "title": "BTC vs Non-BTC Average Net PnL by Sentiment",
        "caption": "Performance split by whether the traded coin is BTC.",
        "interpretation": "Bitcoin sentiment may align more with BTC exposure than with altcoin trades.",
    },
    {
        "key": "activity_by_sentiment",
        "filename": "activity_by_sentiment.png",
        "title": "Trade Activity and Average Size by Sentiment",
        "caption": "Trade counts and average USD size per sentiment regime.",
        "interpretation": "Separates whether traders trade more or larger during certain sentiment states.",
    },
]

FIGURE_LOOKUP = {item["key"]: item for item in FIGURE_METADATA}


class AnalysisError(Exception):
    """Raised when the input data cannot be analyzed safely."""


@dataclass(slots=True)
class OutputPaths:
    """Container for the report output folders."""

    root: Path
    charts: Path
    csv: Path
    reports: Path


@dataclass(slots=True)
class AnalysisResult:
    """Holds the cleaned data and all derived analysis tables."""

    trade: pd.DataFrame
    sentiment: pd.DataFrame
    merged: pd.DataFrame
    daily: pd.DataFrame
    sentiment_summary: pd.DataFrame
    direction_summary: pd.DataFrame
    account_summary: pd.DataFrame
    transition_matrix: pd.DataFrame
    transition_stats: pd.DataFrame
    persistence_summary: pd.DataFrame
    volatility_summary: pd.DataFrame
    dataset_summary: pd.DataFrame
    statistical_test: pd.DataFrame
    merged_lag1: pd.DataFrame
    lag_comparison: pd.DataFrame
    robustness_summary: pd.DataFrame
    coin_summary: pd.DataFrame
    hyperliquid_direction_summary: pd.DataFrame
    activity_summary: pd.DataFrame
    quality_notes: list[str]


def set_plot_theme() -> None:
    """Apply a consistent Matplotlib style for all figures."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#d1d5db",
            "axes.grid": True,
            "grid.color": "#e5e7eb",
            "grid.linewidth": 0.8,
            "grid.alpha": 1.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titleweight": "bold",
            "axes.labelcolor": "#111827",
            "text.color": "#111827",
            "xtick.color": "#374151",
            "ytick.color": "#374151",
            "font.size": 10,
            "axes.titlesize": 14,
            "axes.labelsize": 11,
            "legend.frameon": False,
            "savefig.dpi": 220,
            "savefig.bbox": "tight",
        }
    )


def str_to_bool(value: str | bool | None) -> bool:
    """Parse user-friendly boolean CLI inputs."""
    if isinstance(value, bool):
        return value
    if value is None:
        return True

    normalized = value.strip().lower()
    if normalized in {"1", "true", "t", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "f", "no", "n", "off"}:
        return False
    raise argparse.ArgumentTypeError("Expected a boolean value such as true or false.")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Analyze Bitcoin Fear & Greed sentiment against Hyperliquid trader performance."
    )
    parser.add_argument(
        "--output",
        default="outputs",
        help="Output directory for charts, CSV files, markdown, and PDF reports.",
    )
    parser.add_argument(
        "--save-plots",
        nargs="?",
        const=True,
        default=True,
        type=str_to_bool,
        help="Save PNG charts to disk. Accepts true/false.",
    )
    parser.add_argument(
        "--generate-report",
        nargs="?",
        const=True,
        default=True,
        type=str_to_bool,
        help="Generate markdown and PDF reports. Accepts true/false.",
    )
    return parser.parse_args(argv)


def log(message: str) -> None:
    """Print a clean status message."""
    print(f"[info] {message}")


def warn(message: str) -> None:
    """Print a clean warning message."""
    print(f"[warn] {message}")


def fail(message: str) -> None:
    """Print a clean error message."""
    raise AnalysisError(message)


def ensure_output_paths(output_root: Path) -> OutputPaths:
    """Create the required output folders."""
    charts = output_root / "charts"
    csv_dir = output_root / "csv"
    reports = output_root / "reports"
    for folder in (output_root, charts, csv_dir, reports):
        folder.mkdir(parents=True, exist_ok=True)
    return OutputPaths(root=output_root, charts=charts, csv=csv_dir, reports=reports)


def validate_required_columns(frame: pd.DataFrame, required: set[str], label: str) -> None:
    """Ensure the input file contains the required columns."""
    missing = sorted(required.difference(frame.columns))
    if missing:
        fail(f"{label} is missing required columns: {', '.join(missing)}")


def coerce_datetime_column(frame: pd.DataFrame, column: str, label: str, *, dayfirst: bool) -> pd.Series:
    """Convert a column to pandas timestamps and raise if everything is invalid."""
    parsed = pd.to_datetime(frame[column], dayfirst=dayfirst, errors="coerce")
    if parsed.notna().sum() == 0:
        fail(f"{label} has no valid dates in column '{column}'.")
    return parsed


def load_trade_data(path: Path) -> tuple[pd.DataFrame, list[str]]:
    """Load and clean the Hyperliquid trade dataset."""
    if not path.exists():
        fail(f"Missing trade file: {path}")

    frame = pd.read_csv(path)
    if frame.empty:
        fail("The trade dataset is empty.")

    required = {
        "Account",
        "Coin",
        "Execution Price",
        "Size Tokens",
        "Size USD",
        "Side",
        "Timestamp IST",
        "Start Position",
        "Direction",
        "Closed PnL",
        "Fee",
    }
    validate_required_columns(frame, required, "historical_data.csv")

    notes: list[str] = []
    frame = frame.copy()
    frame["trade_date"] = coerce_datetime_column(frame, "Timestamp IST", "historical_data.csv", dayfirst=True)
    invalid_trade_dates = int(frame["trade_date"].isna().sum())
    if invalid_trade_dates:
        notes.append(f"Dropped {invalid_trade_dates} trade rows with invalid timestamps.")
    frame = frame.dropna(subset=["trade_date"])

    numeric_columns = ["Execution Price", "Size Tokens", "Size USD", "Start Position", "Closed PnL", "Fee"]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    essential_columns = ["Account", "Coin", "Side", "Size USD", "Closed PnL", "Fee"]
    before_drop = len(frame)
    frame = frame.dropna(subset=essential_columns)
    dropped_missing = before_drop - len(frame)
    if dropped_missing:
        notes.append(f"Dropped {dropped_missing} trade rows with missing critical values.")

    if frame.empty:
        fail("The trade dataset has no usable rows after cleaning.")

    frame["net_pnl"] = frame["Closed PnL"] - frame["Fee"]
    frame["win"] = frame["net_pnl"] > 0
    frame["trade_date"] = frame["trade_date"].dt.floor("D")
    frame = frame.sort_values(["trade_date", "Account", "Coin"]).reset_index(drop=True)
    return frame, notes


def load_sentiment_data(path: Path) -> tuple[pd.DataFrame, list[str]]:
    """Load and clean the Fear & Greed dataset."""
    if not path.exists():
        fail(f"Missing sentiment file: {path}")

    frame = pd.read_csv(path)
    if frame.empty:
        fail("The sentiment dataset is empty.")

    required = {"timestamp", "value", "classification", "date"}
    validate_required_columns(frame, required, "fear_greed_index.csv")

    notes: list[str] = []
    frame = frame.copy()
    frame["sentiment_date"] = coerce_datetime_column(frame, "date", "fear_greed_index.csv", dayfirst=False)
    invalid_dates = int(frame["sentiment_date"].isna().sum())
    if invalid_dates:
        notes.append(f"Dropped {invalid_dates} sentiment rows with invalid dates.")
    frame = frame.dropna(subset=["sentiment_date"])

    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    before_drop = len(frame)
    frame = frame.dropna(subset=["sentiment_date", "value", "classification"])
    dropped_missing = before_drop - len(frame)
    if dropped_missing:
        notes.append(f"Dropped {dropped_missing} sentiment rows with missing critical values.")

    if frame.empty:
        fail("The sentiment dataset has no usable rows after cleaning.")

    frame = frame.drop_duplicates(subset=["sentiment_date"], keep="last")
    frame["sentiment_date"] = frame["sentiment_date"].dt.floor("D")
    frame = frame.sort_values("sentiment_date").reset_index(drop=True)
    return frame, notes


def merge_data(trade: pd.DataFrame, sentiment: pd.DataFrame, *, lag_days: int = 0) -> pd.DataFrame:
    """Join trade rows to the daily sentiment label (optional lag in days)."""
    return merge_with_sentiment(trade, sentiment, lag_days=lag_days)


def compute_daily_metrics(merged: pd.DataFrame) -> pd.DataFrame:
    """Aggregate trade performance at the daily level."""
    daily = (
        merged.groupby("trade_date", as_index=False)
        .agg(
            classification=("classification", "first"),
            value=("value", "first"),
            daily_pnl=("Closed PnL", "sum"),
            daily_net_pnl=("net_pnl", "sum"),
            trades=("Closed PnL", "size"),
            wins=("win", "sum"),
            avg_size_usd=("Size USD", "mean"),
        )
        .sort_values("trade_date")
        .reset_index(drop=True)
    )
    daily["win_rate"] = daily["wins"] / daily["trades"]
    daily["cumulative_net_pnl"] = daily["daily_net_pnl"].cumsum()
    daily["drawdown"] = daily["cumulative_net_pnl"] - daily["cumulative_net_pnl"].cummax()
    daily["rolling_vol_14d"] = daily["daily_net_pnl"].rolling(14, min_periods=5).std()
    daily["rolling_vol_30d"] = daily["daily_net_pnl"].rolling(30, min_periods=10).std()
    daily["rolling_win_rate_14d"] = (
        daily["wins"].rolling(14, min_periods=5).sum() / daily["trades"].rolling(14, min_periods=5).sum()
    )
    return daily


def compute_max_drawdown(net_pnl: pd.Series) -> float:
    """Return the worst drawdown from a cumulative PnL series."""
    if net_pnl.empty:
        return 0.0
    cumulative = net_pnl.cumsum()
    drawdown = cumulative - cumulative.cummax()
    return float(drawdown.min())


def safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """Divide two aligned series while protecting against zero denominators."""
    clean_denominator = denominator.replace(0, pd.NA)
    return numerator / clean_denominator


def compute_dataset_summary(trade: pd.DataFrame, sentiment: pd.DataFrame, merged: pd.DataFrame) -> pd.DataFrame:
    """Build a compact dataset summary table for the report."""
    matched_rows = int(merged["_merge"].eq("both").sum())
    unmatched_rows = int(merged["_merge"].eq("left_only").sum())
    time_start = trade["trade_date"].min()
    time_end = trade["trade_date"].max()
    sentiment_start = sentiment["sentiment_date"].min()
    sentiment_end = sentiment["sentiment_date"].max()
    sentiment_classes = ", ".join(SENTIMENT_ORDER)

    summary = pd.DataFrame(
        {
            "metric": [
                "Total trades",
                "Accounts",
                "Symbols",
                "Trade date range",
                "Sentiment date range",
                "Sentiment classes",
                "Matched rows",
                "Unmatched rows",
            ],
            "value": [
                f"{len(trade):,}",
                f"{trade['Account'].nunique():,}",
                f"{trade['Coin'].nunique():,}",
                f"{time_start:%Y-%m-%d} to {time_end:%Y-%m-%d}",
                f"{sentiment_start:%Y-%m-%d} to {sentiment_end:%Y-%m-%d}",
                sentiment_classes,
                f"{matched_rows:,}",
                f"{unmatched_rows:,}",
            ],
        }
    )
    return summary


def one_way_anova_permutation(daily: pd.DataFrame, seed: int = 7, permutations: int = 999) -> pd.DataFrame:
    """Run a lightweight one-way ANOVA style permutation test on daily PnL by sentiment."""
    sample = daily.dropna(subset=["classification", "daily_net_pnl"]).copy()
    groups = [sample.loc[sample["classification"] == label, "daily_net_pnl"].to_numpy() for label in SENTIMENT_ORDER]
    groups = [group for group in groups if len(group) > 1]
    if len(groups) < 2:
        return pd.DataFrame(
            {
                "test": ["One-way ANOVA permutation test"],
                "f_statistic": [pd.NA],
                "anova_p_value": [pd.NA],
                "permutation_p_value": [pd.NA],
                "interpretation": ["Insufficient data for a sentiment comparison test."],
            }
        )

    all_values = np.concatenate(groups)
    group_sizes = np.array([len(group) for group in groups], dtype=float)
    group_means = np.array([group.mean() for group in groups], dtype=float)
    overall_mean = all_values.mean()

    between_ss = np.sum(group_sizes * (group_means - overall_mean) ** 2)
    within_ss = np.sum([np.sum((group - group.mean()) ** 2) for group in groups])
    df_between = len(groups) - 1
    df_within = len(all_values) - len(groups)
    f_stat = (between_ss / df_between) / (within_ss / df_within) if within_ss > 0 and df_within > 0 else pd.NA
    anova_p_value = float(stats.f_oneway(*groups).pvalue)

    rng = np.random.default_rng(seed)
    observed = all_values.copy()
    split_points = np.cumsum(group_sizes.astype(int))[:-1]
    hits = 0
    for _ in range(permutations):
        shuffled = rng.permutation(observed)
        perm_groups = np.split(shuffled, split_points)
        perm_group_means = np.array([group.mean() for group in perm_groups], dtype=float)
        perm_overall_mean = shuffled.mean()
        perm_between_ss = np.sum(group_sizes * (perm_group_means - perm_overall_mean) ** 2)
        perm_within_ss = np.sum([np.sum((group - group.mean()) ** 2) for group in perm_groups])
        perm_f = (perm_between_ss / df_between) / (perm_within_ss / df_within) if perm_within_ss > 0 else 0.0
        if perm_f >= f_stat:
            hits += 1

    p_value = (hits + 1) / (permutations + 1)
    interpretation = (
        "The permutation-based ANOVA suggests that average daily profitability differs across sentiment regimes."
        if p_value < 0.05
        else "The permutation-based ANOVA does not show a statistically strong difference in daily profitability across sentiment regimes at the 5% level."
    )
    return pd.DataFrame(
        {
            "test": ["One-way ANOVA permutation test"],
            "f_statistic": [float(f_stat)],
            "anova_p_value": [anova_p_value],
            "permutation_p_value": [float(p_value)],
            "interpretation": [interpretation],
        }
    )


def compute_sentiment_summary(merged: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame:
    """Summarize performance by sentiment bucket."""
    summary = (
        merged.dropna(subset=["classification"])
        .groupby("classification")
        .agg(
            trades=("Closed PnL", "size"),
            accounts=("Account", "nunique"),
            total_pnl=("Closed PnL", "sum"),
            total_net_pnl=("net_pnl", "sum"),
            avg_pnl=("Closed PnL", "mean"),
            median_pnl=("Closed PnL", "median"),
            std_pnl=("Closed PnL", "std"),
            avg_net_pnl=("net_pnl", "mean"),
            win_rate=("win", "mean"),
            total_fees=("Fee", "sum"),
            avg_size_usd=("Size USD", "mean"),
        )
        .reindex(SENTIMENT_ORDER)
    )

    daily_grouped = daily.dropna(subset=["classification"]).groupby("classification")
    daily_risk = daily_grouped.agg(
        daily_mean_net_pnl=("daily_net_pnl", "mean"),
        daily_std_net_pnl=("daily_net_pnl", "std"),
        avg_rolling_vol_14d=("rolling_vol_14d", "mean"),
        avg_rolling_vol_30d=("rolling_vol_30d", "mean"),
        daily_mean_win_rate=("win_rate", "mean"),
    ).reindex(SENTIMENT_ORDER)

    summary["daily_mean_net_pnl"] = daily_risk["daily_mean_net_pnl"]
    summary["daily_std_net_pnl"] = daily_risk["daily_std_net_pnl"]
    summary["avg_rolling_vol_14d"] = daily_risk["avg_rolling_vol_14d"]
    summary["avg_rolling_vol_30d"] = daily_risk["avg_rolling_vol_30d"]
    summary["sharpe_like"] = safe_divide(summary["daily_mean_net_pnl"], summary["daily_std_net_pnl"])
    summary["max_drawdown"] = max_drawdown_by_regime_streak(daily)
    summary["account_equal_weight_avg_net_pnl"] = (
        merged.dropna(subset=["classification"])
        .groupby(["classification", "Account"], as_index=False)
        .agg(account_avg=("net_pnl", "mean"))
        .groupby("classification")["account_avg"]
        .mean()
        .reindex(SENTIMENT_ORDER)
    )
    summary["risk_adjusted_return"] = safe_divide(summary["total_net_pnl"], summary["max_drawdown"].abs())
    return summary


def compute_direction_summary(merged: pd.DataFrame) -> pd.DataFrame:
    """Measure BUY vs SELL outcomes under each sentiment bucket."""
    direction = (
        merged.dropna(subset=["classification"])
        .groupby(["classification", "Side"], as_index=False)
        .agg(
            trades=("Closed PnL", "size"),
            total_pnl=("Closed PnL", "sum"),
            total_net_pnl=("net_pnl", "sum"),
            avg_pnl=("Closed PnL", "mean"),
            std_pnl=("Closed PnL", "std"),
            win_rate=("win", "mean"),
        )
    )
    direction["side_share"] = direction.groupby("classification")["trades"].transform(lambda x: x / x.sum())
    direction["sharpe_like"] = direction["avg_pnl"] / direction["std_pnl"]
    return direction


def compute_account_summary(merged: pd.DataFrame) -> pd.DataFrame:
    """Aggregate PnL by wallet/account."""
    return (
        merged.groupby("Account")
        .agg(
            trades=("Closed PnL", "size"),
            pnl=("Closed PnL", "sum"),
            net_pnl=("net_pnl", "sum"),
            win_rate=("win", "mean"),
        )
        .sort_values("pnl", ascending=False)
    )


def compute_transition_analysis(daily: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Analyze how sentiment moves from one day to the next."""
    sentiment_days = daily.dropna(subset=["classification"]).sort_values("trade_date").copy()
    sentiment_days["previous_classification"] = sentiment_days["classification"].shift(1)
    transitions = sentiment_days.dropna(subset=["previous_classification"]).copy()

    matrix = pd.crosstab(transitions["previous_classification"], transitions["classification"])
    matrix = matrix.reindex(index=SENTIMENT_ORDER, columns=SENTIMENT_ORDER, fill_value=0)

    stats = (
        transitions.groupby(["previous_classification", "classification"], as_index=False)
        .agg(
            days=("daily_net_pnl", "size"),
            avg_next_day_pnl=("daily_pnl", "mean"),
            avg_next_day_net_pnl=("daily_net_pnl", "mean"),
            avg_next_day_value=("value", "mean"),
        )
        .sort_values("days", ascending=False)
        .reset_index(drop=True)
    )
    return matrix, stats


def compute_persistence_analysis(daily: pd.DataFrame) -> pd.DataFrame:
    """Measure how long each sentiment regime tends to persist."""
    sentiment_days = daily.dropna(subset=["classification"]).sort_values("trade_date").copy()
    sentiment_days["regime_id"] = (
        sentiment_days["classification"].ne(sentiment_days["classification"].shift(1)).cumsum()
    )

    regimes = (
        sentiment_days.groupby(["regime_id", "classification"], as_index=False)
        .agg(duration_days=("trade_date", "size"))
        .reset_index(drop=True)
    )

    summary = (
        regimes.groupby("classification")
        .agg(
            regime_count=("duration_days", "size"),
            total_days=("duration_days", "sum"),
            avg_duration_days=("duration_days", "mean"),
            median_duration_days=("duration_days", "median"),
            max_duration_days=("duration_days", "max"),
        )
        .reindex(SENTIMENT_ORDER)
    )
    total_days = summary["total_days"].sum()
    summary["share_of_days"] = summary["total_days"] / total_days
    return summary


def build_analysis(trade: pd.DataFrame, sentiment: pd.DataFrame, quality_notes: list[str]) -> AnalysisResult:
    """Create all analysis tables from the cleaned inputs."""
    merged = merge_data(trade, sentiment)
    merged_lag1 = merge_data(trade, sentiment, lag_days=1)
    unmatched = int(merged["_merge"].eq("left_only").sum())
    if unmatched:
        quality_notes = quality_notes + [f"{unmatched} trade rows did not match any sentiment date."]
    lag_unmatched = int(merged_lag1["_merge"].eq("left_only").sum())
    if lag_unmatched:
        quality_notes = quality_notes + [
            f"{lag_unmatched} trade rows had no lag-1 sentiment match (first calendar days in range)."
        ]

    daily = compute_daily_metrics(merged)
    sentiment_summary = compute_sentiment_summary(merged, daily)
    direction_summary = compute_direction_summary(merged)
    account_summary = compute_account_summary(merged)
    transition_matrix, transition_stats = compute_transition_analysis(daily)
    persistence_summary = compute_persistence_analysis(daily)
    volatility_summary = (
        daily.dropna(subset=["classification"])
        .groupby("classification")
        .agg(
            daily_std_net_pnl=("daily_net_pnl", "std"),
            avg_rolling_vol_14d=("rolling_vol_14d", "mean"),
            avg_rolling_vol_30d=("rolling_vol_30d", "mean"),
        )
        .reindex(SENTIMENT_ORDER)
    )
    dataset_summary = compute_dataset_summary(trade, sentiment, merged)
    statistical_test = extended_statistical_tests(daily)
    lag_comparison = lag_vs_same_day_comparison(merged, merged_lag1)
    robustness_summary = robustness_comparison(merged)
    coin_summary = coin_segment_summary(merged)
    hyperliquid_direction_summary = trade_direction_summary(merged)
    activity_summary = (
        merged.dropna(subset=["classification"])
        .groupby("classification")
        .agg(trades=("net_pnl", "size"), avg_size_usd=("Size USD", "mean"))
        .reindex(SENTIMENT_ORDER)
        .reset_index()
    )

    return AnalysisResult(
        trade=trade,
        sentiment=sentiment,
        merged=merged,
        daily=daily,
        sentiment_summary=sentiment_summary,
        direction_summary=direction_summary,
        account_summary=account_summary,
        transition_matrix=transition_matrix,
        transition_stats=transition_stats,
        persistence_summary=persistence_summary,
        volatility_summary=volatility_summary,
        dataset_summary=dataset_summary,
        statistical_test=statistical_test,
        merged_lag1=merged_lag1,
        lag_comparison=lag_comparison,
        robustness_summary=robustness_summary,
        coin_summary=coin_summary,
        hyperliquid_direction_summary=hyperliquid_direction_summary,
        activity_summary=activity_summary,
        quality_notes=quality_notes,
    )


def save_csv_outputs(result: AnalysisResult, paths: OutputPaths) -> None:
    """Export the key tables to CSV files."""
    result.sentiment_summary.to_csv(paths.csv / "sentiment_summary.csv")
    result.direction_summary.to_csv(paths.csv / "direction_summary.csv", index=False)
    result.account_summary.to_csv(paths.csv / "account_summary.csv")
    result.daily.to_csv(paths.csv / "daily_metrics.csv", index=False)
    result.transition_matrix.to_csv(paths.csv / "sentiment_transition_matrix.csv")
    result.transition_stats.to_csv(paths.csv / "sentiment_transition_stats.csv", index=False)
    result.persistence_summary.to_csv(paths.csv / "sentiment_persistence_summary.csv")
    result.volatility_summary.to_csv(paths.csv / "volatility_summary.csv")
    result.dataset_summary.to_csv(paths.csv / "dataset_summary.csv", index=False)
    result.statistical_test.to_csv(paths.csv / "statistical_test.csv", index=False)
    result.lag_comparison.to_csv(paths.csv / "lag_sentiment_comparison.csv", index=False)
    result.robustness_summary.to_csv(paths.csv / "robustness_summary.csv", index=False)
    result.coin_summary.to_csv(paths.csv / "coin_segment_summary.csv", index=False)
    if not result.hyperliquid_direction_summary.empty:
        result.hyperliquid_direction_summary.to_csv(paths.csv / "trade_direction_summary.csv", index=False)
    result.activity_summary.to_csv(paths.csv / "activity_by_sentiment.csv", index=False)


def _save_figure(fig: plt.Figure, path: Path | None) -> None:
    """Save a figure if a path is provided."""
    if path is not None:
        fig.savefig(path, dpi=220, bbox_inches="tight")


def _draw_bar_labels(ax: plt.Axes, values: pd.Series) -> None:
    """Annotate bars with their values."""
    for index, value in enumerate(values):
        offset = 0.02 * max(abs(float(values.max())), 1.0)
        vertical = value + offset if value >= 0 else value - offset
        ax.text(index, vertical, f"{value:,.0f}", ha="center", va="bottom" if value >= 0 else "top", fontsize=9)


def figure_sentiment_pnl(result: AnalysisResult) -> plt.Figure:
    """Average PnL per sentiment bucket."""
    frame = result.sentiment_summary.reset_index().copy()
    frame["classification"] = pd.Categorical(frame["classification"], categories=SENTIMENT_ORDER, ordered=True)
    frame = frame.sort_values("classification")

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(
        frame["classification"].astype(str),
        frame["avg_pnl"],
        color=[SENTIMENT_COLORS[item] for item in frame["classification"].astype(str)],
    )
    ax.set_title(FIGURE_LOOKUP["avg_pnl_by_sentiment"]["title"])
    ax.set_xlabel("Sentiment")
    ax.set_ylabel("Average PnL")
    ax.axhline(0, color="#111827", linewidth=0.8)
    _draw_bar_labels(ax, frame["avg_pnl"])
    return fig


def figure_buy_sell_by_sentiment(result: AnalysisResult) -> plt.Figure:
    """Show BUY vs SELL average PnL under each sentiment bucket."""
    pivot = (
        result.direction_summary.pivot(index="classification", columns="Side", values="avg_pnl")
        .reindex(SENTIMENT_ORDER)
    )
    pivot = pivot.reindex(columns=["BUY", "SELL"])

    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(SENTIMENT_ORDER))
    width = 0.38
    buy = pivot["BUY"].fillna(0.0)
    sell = pivot["SELL"].fillna(0.0)
    ax.bar([i - width / 2 for i in x], buy, width=width, label="BUY", color="#2563eb")
    ax.bar([i + width / 2 for i in x], sell, width=width, label="SELL", color="#ef4444")
    ax.set_xticks(list(x))
    ax.set_xticklabels(SENTIMENT_ORDER, rotation=20)
    ax.set_title(FIGURE_LOOKUP["buy_sell_by_sentiment"]["title"])
    ax.set_xlabel("Sentiment")
    ax.set_ylabel("Average PnL")
    ax.legend()
    return fig


def figure_correlation_heatmap(result: AnalysisResult) -> plt.Figure:
    """Plot a correlation matrix for the daily aggregates."""
    cols = ["value", "daily_pnl", "daily_net_pnl", "trades", "win_rate", "avg_size_usd", "rolling_vol_14d"]
    corr = result.daily[cols].corr(numeric_only=True)

    fig, ax = plt.subplots(figsize=(9, 7))
    image = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=45, ha="right")
    ax.set_yticks(range(len(cols)))
    ax.set_yticklabels(cols)
    ax.set_title(FIGURE_LOOKUP["correlation_heatmap"]["title"])
    for row in range(len(cols)):
        for col in range(len(cols)):
            ax.text(col, row, f"{corr.iloc[row, col]:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    return fig


def figure_cumulative_and_drawdown(result: AnalysisResult) -> plt.Figure:
    """Plot the cumulative net PnL curve and drawdown curve."""
    daily = result.daily.copy()
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

    axes[0].plot(daily["trade_date"], daily["cumulative_net_pnl"], color="#0f766e", linewidth=2)
    axes[0].set_title(FIGURE_LOOKUP["cumulative_pnl_and_drawdown"]["title"])
    axes[0].set_ylabel("Cumulative Net PnL")

    axes[1].fill_between(daily["trade_date"], daily["drawdown"], 0, color="#ef4444", alpha=0.3)
    axes[1].plot(daily["trade_date"], daily["drawdown"], color="#b91c1c", linewidth=1.8)
    axes[1].set_title("Drawdown Curve")
    axes[1].set_xlabel("Date")
    axes[1].set_ylabel("Drawdown")

    for axis in axes:
        axis.grid(True, alpha=0.4)
    fig.tight_layout()
    return fig


def figure_rolling_volatility(result: AnalysisResult) -> plt.Figure:
    """Plot rolling PnL volatility through time."""
    daily = result.daily.copy()
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(daily["trade_date"], daily["rolling_vol_14d"], label="14-day rolling volatility", color="#7c3aed")
    ax.plot(daily["trade_date"], daily["rolling_vol_30d"], label="30-day rolling volatility", color="#2563eb", alpha=0.9)
    ax.set_title(FIGURE_LOOKUP["rolling_volatility"]["title"])
    ax.set_xlabel("Date")
    ax.set_ylabel("Rolling Std Dev of Daily Net PnL")
    ax.legend()
    return fig


def figure_trade_distribution(result: AnalysisResult) -> plt.Figure:
    """Show the distribution of trade PnL values."""
    pnl = result.merged["Closed PnL"].dropna()
    lower = pnl.quantile(0.01)
    upper = pnl.quantile(0.99)
    clipped = pnl.clip(lower=lower, upper=upper)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(clipped, bins=60, color="#0f766e", edgecolor="white", alpha=0.9)
    ax.set_title(FIGURE_LOOKUP["trade_distribution_histogram"]["title"])
    ax.set_xlabel("Closed PnL")
    ax.set_ylabel("Trade Count")
    return fig


def figure_boxplot_by_sentiment(result: AnalysisResult) -> plt.Figure:
    """Show trade PnL dispersion by sentiment."""
    values = [result.merged.loc[result.merged["classification"] == label, "Closed PnL"].dropna() for label in SENTIMENT_ORDER]

    fig, ax = plt.subplots(figsize=(11, 5))
    box = ax.boxplot(values, tick_labels=SENTIMENT_ORDER, showfliers=False, patch_artist=True)
    colors = [SENTIMENT_COLORS[label] for label in SENTIMENT_ORDER]
    for patch, color in zip(box["boxes"], colors, strict=False):
        patch.set_facecolor(color)
        patch.set_alpha(0.35)
    ax.set_title(FIGURE_LOOKUP["pnl_boxplot_by_sentiment"]["title"])
    ax.set_xlabel("Sentiment")
    ax.set_ylabel("Closed PnL")
    return fig


def figure_win_rate_trend(result: AnalysisResult) -> plt.Figure:
    """Plot rolling win rate over time."""
    daily = result.daily.copy()
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(daily["trade_date"], daily["win_rate"], color="#64748b", alpha=0.35, linewidth=1, label="Daily win rate")
    ax.plot(daily["trade_date"], daily["rolling_win_rate_14d"], color="#f59e0b", linewidth=2, label="14-day rolling win rate")
    ax.set_title(FIGURE_LOOKUP["win_rate_trend"]["title"])
    ax.set_xlabel("Date")
    ax.set_ylabel("Win Rate")
    ax.set_ylim(0, 1)
    ax.legend()
    return fig


def figure_transition_heatmap(result: AnalysisResult) -> plt.Figure:
    """Plot sentiment regime transitions."""
    matrix = result.transition_matrix
    fig, ax = plt.subplots(figsize=(8.5, 6.5))
    image = ax.imshow(matrix.values, cmap="Blues")
    ax.set_xticks(range(len(SENTIMENT_ORDER)))
    ax.set_xticklabels(SENTIMENT_ORDER, rotation=45, ha="right")
    ax.set_yticks(range(len(SENTIMENT_ORDER)))
    ax.set_yticklabels(SENTIMENT_ORDER)
    ax.set_title(FIGURE_LOOKUP["sentiment_transition_heatmap"]["title"])
    for row in range(len(SENTIMENT_ORDER)):
        for col in range(len(SENTIMENT_ORDER)):
            ax.text(col, row, int(matrix.iloc[row, col]), ha="center", va="center", fontsize=8)
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    return fig


def figure_persistence(result: AnalysisResult) -> plt.Figure:
    """Plot average sentiment regime duration."""
    frame = result.persistence_summary.reset_index().copy()
    frame["classification"] = pd.Categorical(frame["classification"], categories=SENTIMENT_ORDER, ordered=True)
    frame = frame.sort_values("classification")

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(frame["classification"].astype(str), frame["avg_duration_days"], color=[SENTIMENT_COLORS[label] for label in frame["classification"].astype(str)])
    ax.set_title(FIGURE_LOOKUP["sentiment_persistence"]["title"])
    ax.set_xlabel("Sentiment")
    ax.set_ylabel("Average Duration in Days")
    _draw_bar_labels(ax, frame["avg_duration_days"])
    return fig


def figure_account_concentration(result: AnalysisResult) -> plt.Figure:
    """Show the top accounts by total PnL."""
    frame = result.account_summary.head(10).reset_index().copy()
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.barh(frame["Account"], frame["pnl"], color="#0f766e")
    ax.invert_yaxis()
    ax.set_title(FIGURE_LOOKUP["top_10_accounts_pnl"]["title"])
    ax.set_xlabel("Total Closed PnL")
    ax.set_ylabel("Account")
    return fig


def figure_risk_adjusted_sentiment(result: AnalysisResult) -> plt.Figure:
    """Compare sentiment buckets using return and risk-adjusted metrics."""
    frame = result.sentiment_summary.reset_index().copy()
    frame["classification"] = pd.Categorical(frame["classification"], categories=SENTIMENT_ORDER, ordered=True)
    frame = frame.sort_values("classification")

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharex=True)
    plots = [
        ("avg_pnl", "Average PnL"),
        ("std_pnl", "Standard Deviation"),
        ("sharpe_like", "Sharpe-like Ratio"),
    ]

    for axis, (column, label) in zip(axes, plots, strict=False):
        axis.bar(
            frame["classification"].astype(str),
            frame[column],
            color=[SENTIMENT_COLORS[item] for item in frame["classification"].astype(str)],
        )
        axis.set_title(label)
        axis.tick_params(axis="x", rotation=20)
        axis.grid(True, axis="y", alpha=0.35)

    axes[0].set_ylabel("Value")
    fig.suptitle(FIGURE_LOOKUP["risk_adjusted_sentiment"]["title"], fontsize=15, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    return fig


def figure_cumulative_regime_shading(result: AnalysisResult) -> plt.Figure:
    """Cumulative net PnL with sentiment regime background shading."""
    daily = result.daily.dropna(subset=["classification"]).sort_values("trade_date").copy()
    fig, ax = plt.subplots(figsize=(12, 5))
    dates = daily["trade_date"]
    for idx in range(len(daily)):
        label = daily.iloc[idx]["classification"]
        start = dates.iloc[idx]
        end = dates.iloc[idx + 1] if idx + 1 < len(daily) else start + pd.Timedelta(days=1)
        ax.axvspan(start, end, color=SENTIMENT_COLORS.get(label, "#e5e7eb"), alpha=0.18)
    ax.plot(dates, daily["cumulative_net_pnl"], color="#0f766e", linewidth=2, zorder=3)
    ax.set_title(FIGURE_LOOKUP["cumulative_pnl_regime_shading"]["title"])
    ax.set_xlabel("Date")
    ax.set_ylabel("Cumulative Net PnL")
    return fig


def figure_median_iqr(result: AnalysisResult) -> plt.Figure:
    """Median net PnL with IQR error bars by sentiment."""
    frame = result.sentiment_summary.reset_index()
    medians = []
    iqrs = []
    for label in SENTIMENT_ORDER:
        pnl = result.merged.loc[result.merged["classification"] == label, "net_pnl"].dropna()
        medians.append(pnl.median())
        iqrs.append(pnl.quantile(0.75) - pnl.quantile(0.25))
    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(SENTIMENT_ORDER))
    ax.bar(
        x,
        medians,
        yerr=iqrs,
        capsize=4,
        color=[SENTIMENT_COLORS[l] for l in SENTIMENT_ORDER],
        alpha=0.85,
    )
    ax.set_xticks(list(x))
    ax.set_xticklabels(SENTIMENT_ORDER, rotation=20)
    ax.axhline(0, color="#111827", linewidth=0.8)
    ax.set_title(FIGURE_LOOKUP["median_iqr_by_sentiment"]["title"])
    ax.set_ylabel("Median Net PnL (IQR bars)")
    return fig


def figure_same_day_vs_lag(result: AnalysisResult) -> plt.Figure:
    """Side-by-side same-day vs lag-1 average net PnL."""
    frame = result.lag_comparison.copy()
    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(SENTIMENT_ORDER))
    width = 0.38
    ax.bar(
        [i - width / 2 for i in x],
        frame.set_index("classification").reindex(SENTIMENT_ORDER)["same_day_avg_net_pnl"],
        width=width,
        label="Same day",
        color="#2563eb",
    )
    ax.bar(
        [i + width / 2 for i in x],
        frame.set_index("classification").reindex(SENTIMENT_ORDER)["lag1_avg_net_pnl"],
        width=width,
        label="Lag 1 day",
        color="#94a3b8",
    )
    ax.set_xticks(list(x))
    ax.set_xticklabels(SENTIMENT_ORDER, rotation=20)
    ax.legend()
    ax.set_title(FIGURE_LOOKUP["same_day_vs_lag_sentiment"]["title"])
    ax.set_ylabel("Avg Net PnL per Trade")
    return fig


def figure_robustness_buy_sell(result: AnalysisResult) -> plt.Figure:
    """Extreme Greed BUY/SELL: full sample vs excluding top 3 accounts."""
    rob = result.robustness_summary
    subset = rob[rob["classification"] == "Extreme Greed"]
    fig, ax = plt.subplots(figsize=(8, 5))
    labels = ["BUY\n(full)", "SELL\n(full)", "BUY\n(ex-top-3)", "SELL\n(ex-top-3)"]
    values = []
    for sample, side in [("full_sample", "BUY"), ("full_sample", "SELL"), ("ex_top_3_accounts", "BUY"), ("ex_top_3_accounts", "SELL")]:
        row = subset[(subset["sample"] == sample) & (subset["Side"] == side)]
        values.append(row["avg_net_pnl"].iloc[0] if len(row) else 0.0)
    colors = ["#2563eb", "#ef4444", "#93c5fd", "#fca5a5"]
    ax.bar(labels, values, color=colors)
    ax.axhline(0, color="#111827", linewidth=0.8)
    ax.set_title(FIGURE_LOOKUP["robustness_buy_sell"]["title"])
    ax.set_ylabel("Avg Net PnL")
    return fig


def figure_btc_vs_non_btc(result: AnalysisResult) -> plt.Figure:
    """BTC vs non-BTC average net PnL by sentiment."""
    coin = result.coin_summary
    pivot = coin.pivot(index="classification", columns="segment", values="avg_net_pnl").reindex(SENTIMENT_ORDER)
    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(SENTIMENT_ORDER))
    width = 0.38
    if "BTC" in pivot.columns:
        ax.bar([i - width / 2 for i in x], pivot["BTC"], width=width, label="BTC", color="#f59e0b")
    if "Non-BTC" in pivot.columns:
        ax.bar([i + width / 2 for i in x], pivot["Non-BTC"], width=width, label="Non-BTC", color="#64748b")
    ax.set_xticks(list(x))
    ax.set_xticklabels(SENTIMENT_ORDER, rotation=20)
    ax.legend()
    ax.set_title(FIGURE_LOOKUP["btc_vs_non_btc"]["title"])
    ax.set_ylabel("Avg Net PnL")
    return fig


def figure_activity_by_sentiment(result: AnalysisResult) -> plt.Figure:
    """Trade count and average size by sentiment."""
    act = result.activity_summary.set_index("classification").reindex(SENTIMENT_ORDER)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].bar(SENTIMENT_ORDER, act["trades"], color=[SENTIMENT_COLORS[l] for l in SENTIMENT_ORDER])
    axes[0].set_title("Trade Count")
    axes[0].tick_params(axis="x", rotation=20)
    axes[1].bar(SENTIMENT_ORDER, act["avg_size_usd"], color=[SENTIMENT_COLORS[l] for l in SENTIMENT_ORDER])
    axes[1].set_title("Avg Size (USD)")
    axes[1].tick_params(axis="x", rotation=20)
    fig.suptitle(FIGURE_LOOKUP["activity_by_sentiment"]["title"], fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    return fig


def save_figures(result: AnalysisResult, paths: OutputPaths, save_plots: bool) -> dict[str, Path]:
    """Create all charts and optionally write them to disk."""
    saved_paths: dict[str, Path] = {}
    figure_builders = {
        "avg_pnl_by_sentiment.png": figure_sentiment_pnl,
        "buy_sell_by_sentiment.png": figure_buy_sell_by_sentiment,
        "correlation_heatmap.png": figure_correlation_heatmap,
        "cumulative_pnl_and_drawdown.png": figure_cumulative_and_drawdown,
        "rolling_volatility.png": figure_rolling_volatility,
        "trade_distribution_histogram.png": figure_trade_distribution,
        "pnl_boxplot_by_sentiment.png": figure_boxplot_by_sentiment,
        "win_rate_trend.png": figure_win_rate_trend,
        "sentiment_transition_heatmap.png": figure_transition_heatmap,
        "sentiment_persistence.png": figure_persistence,
        "top_10_accounts_pnl.png": figure_account_concentration,
        "risk_adjusted_sentiment.png": figure_risk_adjusted_sentiment,
        "cumulative_pnl_regime_shading.png": figure_cumulative_regime_shading,
        "median_iqr_by_sentiment.png": figure_median_iqr,
        "same_day_vs_lag_sentiment.png": figure_same_day_vs_lag,
        "robustness_buy_sell.png": figure_robustness_buy_sell,
        "btc_vs_non_btc.png": figure_btc_vs_non_btc,
        "activity_by_sentiment.png": figure_activity_by_sentiment,
    }

    for meta in FIGURE_METADATA:
        filename = meta["filename"]
        builder = figure_builders[filename]
        fig = builder(result)
        path = paths.charts / filename if save_plots else None
        _save_figure(fig, path)
        if path is not None:
            saved_paths[filename] = path
        plt.close(fig)
    return saved_paths


def dataframe_to_markdown_table(frame: pd.DataFrame, *, index: bool = False) -> str:
    """Render a small dataframe as a GitHub-flavored markdown table."""
    frame = frame.copy()
    if index:
        frame = frame.reset_index()
    frame = frame.fillna("")
    columns = [str(column) for column in frame.columns]
    rows = [[str(value) for value in row] for row in frame.itertuples(index=False, name=None)]
    widths = [len(column) for column in columns]
    for row in rows:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(value))

    def format_row(values: list[str]) -> str:
        return "| " + " | ".join(value.ljust(widths[i]) for i, value in enumerate(values)) + " |"

    header = format_row(columns)
    separator = "| " + " | ".join("-" * width for width in widths) + " |"
    body = "\n".join(format_row(row) for row in rows)
    return "\n".join([header, separator, body])


def build_title_page_md() -> str:
    """Create the markdown title page block."""
    today = pd.Timestamp.today().strftime("%B %d, %Y")
    return f"""<div align="center">

# {REPORT_TITLE}

**{REPORT_SUBTITLE}**

Author: `{REPORT_AUTHOR}`

Date: `{today}`

This report examines whether trader performance, risk, and directional behavior change across Bitcoin sentiment regimes using historical Hyperliquid execution data.

</div>

---
"""


def build_toc_md() -> str:
    """Create a markdown table of contents."""
    entries = [
        ("Executive Summary", "#executive-summary"),
        ("Research Questions", "#research-questions"),
        ("Dataset Summary", "#dataset-summary"),
        ("Methodology", "#methodology"),
        ("Key Findings", "#key-findings"),
        ("Robustness Checks", "#robustness-checks"),
        ("Risk-Adjusted Comparison", "#risk-adjusted-comparison"),
        ("Statistical Tests", "#statistical-tests"),
        ("Visualizations", "#visualizations"),
        ("Conclusion", "#conclusion"),
        ("Future Work", "#future-work"),
        ("Limitations", "#limitations"),
    ]
    lines = ["## Table of Contents"]
    for label, anchor in entries:
        lines.append(f"- [{label}]({anchor})")
    lines.append("")
    return "\n".join(lines)


def chart_section_md(chart_paths: dict[str, Path]) -> str:
    """Render the visualization section for the markdown report."""
    sections: list[str] = ["## Visualizations"]
    for figure_number, meta in enumerate(FIGURE_METADATA, start=1):
        filename = meta["filename"]
        image_markdown = ""
        if filename in chart_paths:
            image_markdown = f"![{meta['title']}](../charts/{filename})\n"
        sections.append(
            f"### Figure {figure_number}: {meta['title']}\n"
            f"{image_markdown}"
            f"**Caption:** {meta['caption']}\n\n"
            f"**Interpretation:** {meta['interpretation']}\n"
        )
    return "\n".join(sections)


def build_executive_summary_md(result: AnalysisResult, dataset_summary: pd.DataFrame) -> str:
    """Build a short executive summary suitable for quick reading."""
    summary = result.sentiment_summary
    best_bucket = summary["avg_pnl"].idxmax()
    best_sharpe = summary["sharpe_like"].idxmax()
    top_ten_share = result.account_summary.head(10)["pnl"].sum() / result.account_summary["pnl"].sum()

    return f"""## Executive Summary
This project evaluates the relationship between Bitcoin market sentiment and Hyperliquid trader performance over the sample period in the repository. The analysis combines daily Fear & Greed sentiment with historical trade executions, then measures profitability, volatility, drawdown, regime persistence, and directional behavior across sentiment buckets.

Dataset scope: {dataset_summary.loc[0, 'value']} trade rows, {dataset_summary.loc[1, 'value']} accounts, and {dataset_summary.loc[2, 'value']} symbols.

**Main findings**
- `Extreme Greed` produced the strongest average trade PnL at `{summary.loc['Extreme Greed', 'avg_pnl']:,.2f}` per trade.
- The strongest risk-adjusted bucket was `{best_sharpe}` in this sample, indicating that raw profitability should be interpreted alongside volatility and drawdown.
- The strongest average PnL bucket was `{best_bucket}`, reinforcing that the raw-return leader is not always the same as the most stable regime.
- SELL performance improved during greed regimes in the **full** sample, but weakens after excluding top accounts (see robustness chart).
- Trade outcomes were concentrated: the top 10 accounts accounted for `{top_ten_share:.1%}` of total PnL.
- Lag-1 sentiment and BTC-only splits are included to stress-test headline conclusions.

**High-level interpretation**
The sample suggests that sentiment is informative as a descriptive regime signal, but not as a standalone trading rule. The most defensible reading is that market stress and enthusiasm coincide with different directional and risk characteristics, while account-level concentration and regime persistence materially shape the observed results.
"""


def build_dataset_summary_md(dataset_summary: pd.DataFrame) -> str:
    """Render the dataset summary table."""
    return f"""## Dataset Summary
{dataframe_to_markdown_table(dataset_summary)}
"""


def build_methodology_md() -> str:
    """Explain the analysis workflow in concise research language."""
    return """## Methodology
- Cleaned timestamps in both datasets and aligned all records to daily dates.
- Converted trade PnL, fee, and size fields to numeric types and removed unusable rows.
- Win rate uses net PnL after fees (`net_pnl > 0`), not gross closed PnL.
- Joined daily Fear & Greed labels to trades (same-day and lag-1 prior day for lookahead checks).
- Aggregated performance by sentiment regime, account, coin segment (BTC vs non-BTC), and Hyperliquid `Direction`.
- Calculated rolling volatility, cumulative net PnL, and drawdown on the full daily equity curve.
- Regime-level drawdown uses worst drawdown within each **contiguous** sentiment streak (not scrambled calendar days).
- Ran ANOVA, permutation ANOVA, and Kruskal-Wallis on daily net PnL; reported max |Cohen's d| as effect size.
- Stress-tested greed-era SELL strength after excluding the top three PnL accounts.
"""


def build_key_findings_md(result: AnalysisResult) -> str:
    """Build the main findings section with cautious analytical language."""
    sentiment_summary = result.sentiment_summary
    direction_summary = result.direction_summary
    top_account = result.account_summary.head(1)
    top_ten_share = result.account_summary.head(10)["pnl"].sum() / result.account_summary["pnl"].sum()
    rob = result.robustness_summary
    greed_sell = rob[
        (rob["classification"] == "Greed") & (rob["Side"] == "SELL") & (rob["sample"] == "full_sample")
    ]["avg_net_pnl"].iloc[0]
    extreme_greed_sell = rob[
        (rob["classification"] == "Extreme Greed") & (rob["Side"] == "SELL") & (rob["sample"] == "full_sample")
    ]["avg_net_pnl"].iloc[0]

    best_sharpe = sentiment_summary["sharpe_like"].idxmax()
    eg_sell_full = rob[
        (rob["classification"] == "Extreme Greed") & (rob["Side"] == "SELL") & (rob["sample"] == "full_sample")
    ]["avg_net_pnl"].iloc[0]
    eg_sell_ex = rob[
        (rob["classification"] == "Extreme Greed") & (rob["Side"] == "SELL") & (rob["sample"] == "ex_top_3_accounts")
    ]["avg_net_pnl"].iloc[0]

    return f"""## Key Findings
1. `Extreme Greed` exhibited the highest average trade PnL in the sample at `{sentiment_summary.loc['Extreme Greed', 'avg_pnl']:,.2f}` (mean-driven; medians stay near zero).
2. `{best_sharpe}` showed the strongest day-level Sharpe-like ratio (`{sentiment_summary.loc[best_sharpe, 'sharpe_like']:.2f}`), not `Extreme Greed` — raw return and stability diverge.
3. SELL trades were stronger in greed regimes (avg net PnL `{greed_sell:,.2f}` in `Greed`, `{extreme_greed_sell:,.2f}` in `Extreme Greed`), but after excluding the top 3 accounts Extreme Greed SELL avg net PnL fell to `{eg_sell_ex:,.2f}` from `{eg_sell_full:,.2f}`.
4. Account-level concentration was material: the largest account generated `{top_account.iloc[0]['pnl']:,.2f}` in total PnL; top 10 accounts contributed `{top_ten_share:.1%}` of total PnL.
5. Lag-1 sentiment labeling changes regime rankings versus same-day joins — see robustness section (reduces intraday lookahead concern).
6. Median trade net PnL remained close to zero across buckets; outcomes are skewed with whale-driven tails.
"""


def build_risk_adjusted_md(result: AnalysisResult) -> str:
    """Build a dedicated risk-adjusted comparison section."""
    table = dataframe_to_markdown_table(
        result.sentiment_summary.reset_index()[[
            "classification",
            "avg_pnl",
            "std_pnl",
            "sharpe_like",
        ]].round(2)
    )
    best_bucket = result.sentiment_summary["sharpe_like"].idxmax()
    return f"""## Risk-Adjusted Comparison
The table below compares the raw return profile with outcome dispersion across sentiment regimes. In this sample, the best stability-adjusted result came from `{best_bucket}`.

{table}
"""


def build_research_questions_md() -> str:
    """Align the report with the assignment-style research questions."""
    return """## Research Questions
| Question | Answer in this sample |
| -------- | --------------------- |
| Does sentiment relate to trader performance? | **Partially, descriptively.** Regime means differ; permutation ANOVA on daily net PnL is near the 5% threshold. Effect sizes are modest. |
| Is the relationship causal / tradable? | **Not established.** Same-day joins can inflate signal; lag-1 labels weaken patterns. No out-of-sample or cost model. |
| Is it actionable? | **Not as a standalone rule.** Extreme Greed SELL strength largely shrinks after removing top accounts. Concentration dominates. |
| What should a desk do next? | Segment by account and coin, paper-trade lagged sentiment features, and validate on held-out dates. |
"""


def build_robustness_md(result: AnalysisResult) -> str:
    """Summarize lag, whale-exclusion, and coin splits."""
    lag_table = dataframe_to_markdown_table(result.lag_comparison.round(2))
    rob = result.robustness_summary
    eg = rob[rob["classification"] == "Extreme Greed"].pivot(index="Side", columns="sample", values="avg_net_pnl").round(2)
    coin_table = dataframe_to_markdown_table(
        result.coin_summary.pivot(index="classification", columns="segment", values="avg_net_pnl")
        .reindex(SENTIMENT_ORDER)
        .round(2)
        .reset_index()
    )
    return f"""## Robustness Checks

### Lag-1 vs same-day sentiment
Trades matched to **prior-day** sentiment reduce same-day lookahead (Fear & Greed is daily; intraday trades may not know the closing label).

{lag_table}

### Extreme Greed BUY/SELL — full sample vs ex-top-3 accounts
{dataframe_to_markdown_table(eg.reset_index())}

### BTC vs non-BTC (avg net PnL per trade)
{coin_table}
"""


def build_statistical_test_md(result: AnalysisResult) -> str:
    """Render the statistical test section."""
    test = result.statistical_test.round(4)
    perm_row = result.statistical_test.loc[
        result.statistical_test["test"] == "Permutation ANOVA F-test", "p_value"
    ]
    perm_p = float(perm_row.iloc[0]) if len(perm_row) else float("nan")
    note = (
        "Daily net PnL differs across regimes at ~5% under permutation ANOVA."
        if perm_p < 0.05
        else "Tests do not strongly reject equal daily net PnL across regimes at 5%."
    )
    return f"""## Statistical Tests
{dataframe_to_markdown_table(test)}

**Summary:** {note} Report Cohen's d alongside p-values; with ~5 buckets and persistent regimes, treat significance as suggestive only.
"""


def build_conclusion_md(result: AnalysisResult) -> str:
    """Create a concise but stronger conclusion."""
    summary = result.sentiment_summary
    volatility = result.volatility_summary
    max_dd_bucket = summary["max_drawdown"].abs().idxmax()
    best_bucket = summary["avg_pnl"].idxmax()
    best_sharpe = summary["sharpe_like"].idxmax()
    avg_drawdown = summary["max_drawdown"].abs().mean()

    return f"""## Conclusion
The analysis indicates that trader performance is not uniform across Bitcoin sentiment regimes. `Extreme Greed` produced the strongest average PnL, while `{best_sharpe}` had the strongest risk-adjusted profile in this sample. At the same time, `{best_bucket}` led on raw average PnL, which reinforces the distinction between return and stability.

Volatility widened most materially in stressed or highly reactive regimes, and the drawdown profile shows that profitability came with meaningful interim risk. The regime with the highest average rolling volatility was `{volatility['avg_rolling_vol_14d'].idxmax()}`, while the strongest drawdown regime in this sample was `{max_dd_bucket}` and the average absolute drawdown across sentiment buckets was approximately `{avg_drawdown:,.2f}`.

The account distribution is also highly concentrated, meaning the sample is influenced by a relatively small number of large participants. For that reason, the findings are best treated as descriptive research evidence rather than a trading rule that should be applied mechanically.

Overall, the project suggests that sentiment regimes can help explain when traders are more or less effective, but any live strategy would need additional validation, transaction cost modeling, and out-of-sample testing.
"""


def build_future_work_md() -> str:
    """List practical next steps for a portfolio project."""
    return """## Future Work
- Predictive modeling on top of the engineered sentiment features.
- Lightweight dashboard deployment for interactive exploration.
- Symbol-level performance segmentation.
- Leverage analysis to understand risk appetite by regime.
- Trader clustering based on behavior and PnL profiles.
- Real-time monitoring of sentiment shifts and regime changes.
"""


def build_limitations_md() -> str:
    """Summarize analytical limitations."""
    return """## Limitations
- **Sample period only** — results are not out-of-sample validated.
- **Account concentration** — a few wallets drive aggregate PnL; population inference is weak.
- **Same-day sentiment join** — may overstate predictability vs lag-1 labels (both reported).
- **BTC sentiment on altcoins** — Fear & Greed targets Bitcoin; non-BTC trades may not align.
- **Fees & win rate** — net PnL used for wins; slippage and funding not modeled.
- **Drawdown** — regime drawdowns are within contiguous streaks; portfolio drawdown uses the full daily curve.
- **Causality** — descriptive associations only; no instrument or event study.
"""


def _build_report_outputs_md(paths: OutputPaths) -> str:
    """Report output paths relative to the project root when possible."""
    try:
        root = paths.root.relative_to(PROJECT_DIR)
    except ValueError:
        root = Path("outputs")
    return f"""## Report Outputs
- Charts: `{root / 'charts'}`
- CSV exports: `{root / 'csv'}`
- Reports: `{root / 'reports'}`
"""


def build_markdown_report(result: AnalysisResult, chart_paths: dict[str, Path], paths: OutputPaths) -> str:
    """Create the final markdown report text."""
    dataset_summary = result.dataset_summary.copy()
    sentiment_summary = result.sentiment_summary.round(2)
    account_summary = result.account_summary.round(2)
    persistence_summary = result.persistence_summary.round(2)
    volatility_summary = result.volatility_summary.round(2)
    transition_stats = result.transition_stats.round(2)

    report_parts = [
        build_title_page_md(),
        build_toc_md(),
        build_executive_summary_md(result, dataset_summary),
        build_research_questions_md(),
        build_dataset_summary_md(dataset_summary),
        build_methodology_md(),
        build_key_findings_md(result),
        build_robustness_md(result),
        build_risk_adjusted_md(result),
        """## Sentiment Summary
{table}
""".format(table=dataframe_to_markdown_table(sentiment_summary[[
            "trades",
            "total_pnl",
            "avg_pnl",
            "median_pnl",
            "std_pnl",
            "sharpe_like",
            "risk_adjusted_return",
            "max_drawdown",
            "win_rate",
        ]].reset_index()))
        ,
        """## BUY vs SELL Performance
{table}
""".format(
            table=dataframe_to_markdown_table(
                result.direction_summary.pivot(index="classification", columns="Side", values="avg_pnl")
                .reindex(SENTIMENT_ORDER)
                .round(2)
                .reset_index()
            )
        ),
        """## Volatility Analysis
Average 14-day rolling volatility is highest when sentiment is `{bucket}`.

{table}
""".format(
            bucket=result.volatility_summary["avg_rolling_vol_14d"].idxmax(),
            table=dataframe_to_markdown_table(volatility_summary.reset_index()),
        ),
        """## Sentiment Persistence
{table}
""".format(table=dataframe_to_markdown_table(persistence_summary.reset_index())),
        """## Sentiment Transitions
{table}
""".format(
            table=dataframe_to_markdown_table(
                transition_stats.head(12)[
                    ["previous_classification", "classification", "days", "avg_next_day_pnl", "avg_next_day_net_pnl"]
                ].reset_index(drop=True)
            )
        ),
        build_statistical_test_md(result),
        chart_section_md(chart_paths),
        build_conclusion_md(result),
        build_future_work_md(),
        build_limitations_md(),
        _build_report_outputs_md(paths),
    ]

    report = "\n\n".join(report_parts)
    return report


def save_markdown_report(result: AnalysisResult, chart_paths: dict[str, Path], paths: OutputPaths) -> Path:
    """Write the markdown report to disk."""
    markdown = build_markdown_report(result, chart_paths, paths)
    report_path = paths.reports / "analysis_report.md"
    report_path.write_text(markdown, encoding="utf-8")
    return report_path


def wrap_lines(lines: list[str], width: int = 95) -> list[str]:
    """Wrap a list of prose lines for PDF output."""
    wrapped: list[str] = []
    for line in lines:
        if not line:
            wrapped.append("")
            continue
        wrapped.extend(fill(line, width=width).splitlines())
    return wrapped


def markdown_to_plain_lines(markdown: str) -> list[str]:
    """Convert a lightweight markdown block into plain text lines for PDF rendering."""
    cleaned = markdown.replace("**", "")
    cleaned = cleaned.replace("## ", "")
    return [line for line in cleaned.splitlines()]


def add_page_number(fig: plt.Figure, page_number: int) -> None:
    """Add a small page number footer to a PDF page."""
    fig.text(0.965, 0.03, str(page_number), fontsize=9.5, ha="right", va="bottom", color="#6b7280")


def add_text_page(pdf: PdfPages, title: str, lines: list[str], page_number: int) -> None:
    """Add a text-only page to the PDF report."""
    fig = plt.figure(figsize=(11, 8.5))
    fig.patch.set_facecolor("white")
    fig.text(0.06, 0.95, title, fontsize=18, fontweight="bold", ha="left", va="top")
    y = 0.90
    for line in wrap_lines(lines):
        if y < 0.09:
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)
            fig = plt.figure(figsize=(11, 8.5))
            fig.patch.set_facecolor("white")
            fig.text(0.06, 0.95, title, fontsize=18, fontweight="bold", ha="left", va="top")
            y = 0.90
        fig.text(0.06, y, line, fontsize=10.2, ha="left", va="top")
        y -= 0.033 if line else 0.016
    add_page_number(fig, page_number)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def add_title_page(pdf: PdfPages, page_number: int) -> None:
    """Add a report title page."""
    fig = plt.figure(figsize=(11, 8.5))
    fig.patch.set_facecolor("white")
    today = pd.Timestamp.today().strftime("%B %d, %Y")
    fig.text(0.5, 0.80, REPORT_TITLE, fontsize=22, fontweight="bold", ha="center", va="center")
    fig.text(0.5, 0.73, REPORT_SUBTITLE, fontsize=12.5, ha="center", va="center", color="#374151")
    fig.text(0.5, 0.62, f"Author: {REPORT_AUTHOR}", fontsize=11.5, ha="center", va="center")
    fig.text(0.5, 0.57, f"Date: {today}", fontsize=11.5, ha="center", va="center")
    fig.text(
        0.5,
        0.44,
        "This report evaluates how trader profitability, volatility, and directional behavior vary with Bitcoin sentiment regimes.",
        fontsize=11,
        ha="center",
        va="center",
        color="#111827",
        wrap=True,
    )
    fig.text(0.5, 0.30, "Prepared as an internship-ready analytical research project.", fontsize=10.5, ha="center", va="center", color="#6b7280")
    add_page_number(fig, page_number)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def add_toc_page(pdf: PdfPages, page_number: int) -> None:
    """Add a table of contents page."""
    lines = [
        "Executive Summary",
        "Dataset Summary",
        "Methodology",
        "Key Findings",
        "Statistical Test",
        "Visualizations",
        "Conclusion",
        "Future Work",
        "Limitations",
    ]
    fig = plt.figure(figsize=(11, 8.5))
    fig.patch.set_facecolor("white")
    fig.text(0.06, 0.95, "Table of Contents", fontsize=18, fontweight="bold", ha="left", va="top")
    y = 0.88
    for index, line in enumerate(lines, start=1):
        fig.text(0.08, y, f"{index}. {line}", fontsize=11.5, ha="left", va="top")
        y -= 0.06
    add_page_number(fig, page_number)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def add_figure_page(pdf: PdfPages, fig: plt.Figure, meta: dict[str, str], figure_number: int, page_number: int) -> None:
    """Add a chart page with title and caption."""
    fig.subplots_adjust(top=0.84, bottom=0.16)
    fig.text(0.06, 0.965, f"Figure {figure_number}: {meta['title']}", fontsize=14, fontweight="bold", ha="left", va="top")
    fig.text(0.06, 0.06, meta["caption"], fontsize=10.5, ha="left", va="bottom", color="#374151")
    fig.text(0.06, 0.03, meta["interpretation"], fontsize=9.5, ha="left", va="bottom", color="#4b5563")
    add_page_number(fig, page_number)
    pdf.savefig(fig, bbox_inches="tight")


def save_pdf_report(result: AnalysisResult, paths: OutputPaths) -> Path:
    """Create a polished PDF report with charts and narrative text."""
    pdf_path = paths.reports / "analysis_report.pdf"
    with PdfPages(pdf_path) as pdf:
        page_number = 1
        add_title_page(pdf, page_number)
        page_number += 1
        add_toc_page(pdf, page_number)
        page_number += 1
        add_text_page(
            pdf,
            "Executive Summary",
            markdown_to_plain_lines(build_executive_summary_md(result, result.dataset_summary)),
            page_number,
        )
        page_number += 1
        add_text_page(
            pdf,
            "Dataset Summary and Methodology",
            [
                "Dataset summary:",
                *result.dataset_summary.astype(str).to_string(index=False).splitlines(),
                "",
                "Methodology:",
                *build_methodology_md().replace("## Methodology\n", "").splitlines(),
            ],
            page_number,
        )
        page_number += 1
        add_text_page(
            pdf,
            "Key Findings and Statistical Test",
            markdown_to_plain_lines(build_key_findings_md(result))
            + ["", *markdown_to_plain_lines(build_risk_adjusted_md(result)), "", "Statistical test:", *markdown_to_plain_lines(build_statistical_test_md(result))],
            page_number,
        )
        page_number += 1

        figure_builders = {
            "avg_pnl_by_sentiment.png": figure_sentiment_pnl,
            "buy_sell_by_sentiment.png": figure_buy_sell_by_sentiment,
            "correlation_heatmap.png": figure_correlation_heatmap,
            "cumulative_pnl_and_drawdown.png": figure_cumulative_and_drawdown,
            "rolling_volatility.png": figure_rolling_volatility,
            "trade_distribution_histogram.png": figure_trade_distribution,
            "pnl_boxplot_by_sentiment.png": figure_boxplot_by_sentiment,
            "win_rate_trend.png": figure_win_rate_trend,
            "sentiment_transition_heatmap.png": figure_transition_heatmap,
            "sentiment_persistence.png": figure_persistence,
        "top_10_accounts_pnl.png": figure_account_concentration,
        "risk_adjusted_sentiment.png": figure_risk_adjusted_sentiment,
        "cumulative_pnl_regime_shading.png": figure_cumulative_regime_shading,
        "median_iqr_by_sentiment.png": figure_median_iqr,
        "same_day_vs_lag_sentiment.png": figure_same_day_vs_lag,
        "robustness_buy_sell.png": figure_robustness_buy_sell,
        "btc_vs_non_btc.png": figure_btc_vs_non_btc,
        "activity_by_sentiment.png": figure_activity_by_sentiment,
        }
        for figure_number, meta in enumerate(FIGURE_METADATA, start=1):
            fig = figure_builders[meta["filename"]](result)
            add_figure_page(pdf, fig, meta, figure_number, page_number)
            page_number += 1
            plt.close(fig)

        add_text_page(pdf, "Conclusion", markdown_to_plain_lines(build_conclusion_md(result)), page_number)
        page_number += 1
        add_text_page(pdf, "Future Work", markdown_to_plain_lines(build_future_work_md()), page_number)
        page_number += 1
        add_text_page(pdf, "Limitations", markdown_to_plain_lines(build_limitations_md()), page_number)
    return pdf_path


def print_summary(result: AnalysisResult) -> None:
    """Print a concise terminal summary."""
    summary = result.sentiment_summary
    best_bucket = summary["avg_pnl"].idxmax()
    best_sharpe = summary["sharpe_like"].idxmax()
    top_account = result.account_summary.head(1).index[0]
    perm = result.statistical_test.loc[
        result.statistical_test["test"] == "Permutation ANOVA F-test", "p_value"
    ]
    perm_p = float(perm.iloc[0]) if len(perm) else float("nan")

    log(f"Trade rows analyzed: {len(result.merged):,}")
    log(f"Sentiment buckets: {', '.join(summary.index.tolist())}")
    log(f"Best average PnL bucket: {best_bucket}")
    log(f"Best Sharpe-like bucket: {best_sharpe}")
    log(f"Top account by PnL: {top_account}")
    log(f"Permutation ANOVA p-value (daily net PnL): {perm_p:.4f}")


def run_pipeline(args: argparse.Namespace) -> int:
    """Execute the full analysis pipeline."""
    set_plot_theme()
    paths = ensure_output_paths(Path(args.output).resolve())

    trade, trade_notes = load_trade_data(TRADE_FILE)
    sentiment, sentiment_notes = load_sentiment_data(SENTIMENT_FILE)
    result = build_analysis(trade, sentiment, trade_notes + sentiment_notes)

    save_csv_outputs(result, paths)
    chart_paths = save_figures(result, paths, args.save_plots)

    report_path = None
    pdf_path = None
    if args.generate_report:
        report_path = save_markdown_report(result, chart_paths, paths)
        pdf_path = save_pdf_report(result, paths)

    print_summary(result)
    for note in result.quality_notes:
        warn(note)
    if report_path is not None:
        log(f"Markdown report saved to: {report_path}")
    if pdf_path is not None:
        log(f"PDF report saved to: {pdf_path}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Script entry point."""
    args = parse_args(argv)
    try:
        return run_pipeline(args)
    except AnalysisError as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
