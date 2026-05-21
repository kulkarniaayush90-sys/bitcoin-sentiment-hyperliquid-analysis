"""Extended metrics: robustness, lagged sentiment, coin splits, and statistical tests."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

SENTIMENT_ORDER = ["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]


def compute_max_drawdown(net_pnl: pd.Series) -> float:
    if net_pnl.empty:
        return 0.0
    cumulative = net_pnl.cumsum()
    drawdown = cumulative - cumulative.cummax()
    return float(drawdown.min())


def safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    clean_denominator = denominator.replace(0, pd.NA)
    return numerator / clean_denominator


def merge_with_sentiment(
    trade: pd.DataFrame,
    sentiment: pd.DataFrame,
    *,
    lag_days: int = 0,
) -> pd.DataFrame:
    """Join trades to sentiment; lag_days=1 uses prior calendar day's label."""
    sent = sentiment[["sentiment_date", "value", "classification"]].copy()
    if lag_days:
        sent = sent.rename(
            columns={
                "value": "value_lag",
                "classification": "classification_lag",
            }
        )
        sent["trade_date"] = sent["sentiment_date"] + pd.Timedelta(days=lag_days)
        merged = trade.merge(sent.drop(columns=["sentiment_date"]), on="trade_date", how="left", indicator=True)
        merged = merged.rename(columns={"value_lag": "value", "classification_lag": "classification"})
        return merged

    return trade.merge(
        sent,
        left_on="trade_date",
        right_on="sentiment_date",
        how="left",
        indicator=True,
    )


def max_drawdown_by_regime_streak(daily: pd.DataFrame) -> pd.Series:
    """Worst drawdown within each contiguous sentiment streak, aggregated by regime label."""
    frame = daily.dropna(subset=["classification"]).sort_values("trade_date").copy()
    frame["regime_id"] = frame["classification"].ne(frame["classification"].shift(1)).cumsum()

    streak_dd = frame.groupby("regime_id", group_keys=False).apply(
        lambda g: compute_max_drawdown(g["daily_net_pnl"]),
        include_groups=False,
    )
    streak_class = frame.groupby("regime_id")["classification"].first()
    streaks = pd.DataFrame({"max_drawdown": streak_dd.values, "classification": streak_class.values})
    return streaks.groupby("classification")["max_drawdown"].min().reindex(SENTIMENT_ORDER)


def summarize_by_classification(merged: pd.DataFrame) -> pd.DataFrame:
    """Trade-level summary by sentiment bucket."""
    summary = (
        merged.dropna(subset=["classification"])
        .groupby("classification")
        .agg(
            trades=("net_pnl", "size"),
            avg_pnl=("Closed PnL", "mean"),
            median_pnl=("Closed PnL", "median"),
            avg_net_pnl=("net_pnl", "mean"),
            win_rate=("win", "mean"),
            avg_size_usd=("Size USD", "mean"),
            avg_abs_position=("Start Position", lambda s: s.abs().mean()),
        )
        .reindex(SENTIMENT_ORDER)
    )
    account_equal = (
        merged.dropna(subset=["classification"])
        .groupby(["classification", "Account"], as_index=False)
        .agg(account_avg_net_pnl=("net_pnl", "mean"))
        .groupby("classification")["account_avg_net_pnl"]
        .mean()
        .reindex(SENTIMENT_ORDER)
    )
    summary["account_equal_weight_avg_net_pnl"] = account_equal
    return summary


def summarize_direction(merged: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    frame = (
        merged.dropna(subset=["classification"])
        .groupby(group_cols, as_index=False)
        .agg(
            trades=("net_pnl", "size"),
            avg_pnl=("Closed PnL", "mean"),
            avg_net_pnl=("net_pnl", "mean"),
            win_rate=("win", "mean"),
        )
    )
    if "Side" in group_cols:
        frame["side_share"] = frame.groupby("classification")["trades"].transform(lambda x: x / x.sum())
    return frame


def top_account_ids(merged: pd.DataFrame, n: int = 3) -> list[str]:
    return merged.groupby("Account")["net_pnl"].sum().nlargest(n).index.tolist()


def robustness_comparison(merged: pd.DataFrame) -> pd.DataFrame:
    """Compare full-sample vs ex-top-3-account BUY/SELL avg net PnL by sentiment."""
    rows: list[dict] = []
    exclude = top_account_ids(merged, 3)
    for label, frame in [
        ("full_sample", merged),
        ("ex_top_3_accounts", merged[~merged["Account"].isin(exclude)]),
    ]:
        sub = summarize_direction(frame, ["classification", "Side"])
        for _, row in sub.iterrows():
            rows.append(
                {
                    "sample": label,
                    "classification": row["classification"],
                    "Side": row["Side"],
                    "trades": row["trades"],
                    "avg_net_pnl": row["avg_net_pnl"],
                    "win_rate": row["win_rate"],
                }
            )
    return pd.DataFrame(rows)


def coin_segment_summary(merged: pd.DataFrame) -> pd.DataFrame:
    merged = merged.copy()
    merged["segment"] = np.where(merged["Coin"].astype(str).str.upper() == "BTC", "BTC", "Non-BTC")
    return (
        merged.dropna(subset=["classification"])
        .groupby(["segment", "classification"], as_index=False)
        .agg(
            trades=("net_pnl", "size"),
            avg_net_pnl=("net_pnl", "mean"),
            median_net_pnl=("net_pnl", "median"),
            win_rate=("win", "mean"),
            avg_size_usd=("Size USD", "mean"),
        )
    )


def trade_direction_summary(merged: pd.DataFrame) -> pd.DataFrame:
    if "Direction" not in merged.columns:
        return pd.DataFrame()
    return (
        merged.dropna(subset=["classification", "Direction"])
        .groupby(["classification", "Direction"], as_index=False)
        .agg(
            trades=("net_pnl", "size"),
            avg_net_pnl=("net_pnl", "mean"),
            win_rate=("win", "mean"),
        )
    )


def lag_vs_same_day_comparison(
    merged_same: pd.DataFrame,
    merged_lag: pd.DataFrame,
) -> pd.DataFrame:
    same = summarize_by_classification(merged_same)[["avg_net_pnl"]].rename(columns={"avg_net_pnl": "same_day_avg_net_pnl"})
    lag = summarize_by_classification(merged_lag)[["avg_net_pnl"]].rename(columns={"avg_net_pnl": "lag1_avg_net_pnl"})
    out = same.join(lag)
    out["delta_lag_minus_same"] = out["lag1_avg_net_pnl"] - out["same_day_avg_net_pnl"]
    return out.reset_index()


def cohens_d_between_groups(groups: list[np.ndarray]) -> float:
    """Largest absolute Cohen's d between any pair of non-empty groups."""
    effects: list[float] = []
    for i, a in enumerate(groups):
        for b in groups[i + 1 :]:
            if len(a) < 2 or len(b) < 2:
                continue
            pooled = np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
            if pooled > 0:
                effects.append(abs((a.mean() - b.mean()) / pooled))
    return float(max(effects)) if effects else float("nan")


def extended_statistical_tests(daily: pd.DataFrame, seed: int = 7, permutations: int = 999) -> pd.DataFrame:
    """ANOVA permutation, Kruskal-Wallis, and lag-1 daily series comparison."""
    sample = daily.dropna(subset=["classification", "daily_net_pnl"]).copy()
    groups = [
        sample.loc[sample["classification"] == label, "daily_net_pnl"].to_numpy()
        for label in SENTIMENT_ORDER
    ]
    groups = [g for g in groups if len(g) > 1]
    rows: list[dict] = []

    if len(groups) < 2:
        return pd.DataFrame(
            {
                "test": ["insufficient_data"],
                "statistic": [pd.NA],
                "p_value": [pd.NA],
                "effect_size": [pd.NA],
                "interpretation": ["Not enough daily observations per sentiment bucket."],
            }
        )

    all_values = np.concatenate(groups)
    group_sizes = np.array([len(g) for g in groups], dtype=float)
    group_means = np.array([g.mean() for g in groups], dtype=float)
    overall_mean = all_values.mean()
    between_ss = np.sum(group_sizes * (group_means - overall_mean) ** 2)
    within_ss = np.sum([np.sum((g - g.mean()) ** 2) for g in groups])
    df_between = len(groups) - 1
    df_within = len(all_values) - len(groups)
    f_stat = (between_ss / df_between) / (within_ss / df_within) if within_ss > 0 and df_within > 0 else np.nan
    anova_p = float(stats.f_oneway(*groups).pvalue)
    kw_stat, kw_p = stats.kruskal(*groups)

    rng = np.random.default_rng(seed)
    split_points = np.cumsum(group_sizes.astype(int))[:-1]
    hits = 0
    for _ in range(permutations):
        shuffled = rng.permutation(all_values)
        perm_groups = np.split(shuffled, split_points)
        perm_means = np.array([g.mean() for g in perm_groups], dtype=float)
        perm_between = np.sum(group_sizes * (perm_means - shuffled.mean()) ** 2)
        perm_within = np.sum([np.sum((g - g.mean()) ** 2) for g in perm_groups])
        perm_f = (perm_between / df_between) / (perm_within / df_within) if perm_within > 0 else 0.0
        if perm_f >= f_stat:
            hits += 1
    perm_p = (hits + 1) / (permutations + 1)
    effect = cohens_d_between_groups(groups)

    rows.append(
        {
            "test": "One-way ANOVA (daily net PnL)",
            "statistic": float(f_stat),
            "p_value": anova_p,
            "effect_size": effect,
            "interpretation": "Compares mean daily net PnL across sentiment regimes (same-day label).",
        }
    )
    rows.append(
        {
            "test": "Permutation ANOVA F-test",
            "statistic": float(f_stat),
            "p_value": float(perm_p),
            "effect_size": effect,
            "interpretation": "Label-shuffle robustness check for daily net PnL differences.",
        }
    )
    rows.append(
        {
            "test": "Kruskal-Wallis (daily net PnL)",
            "statistic": float(kw_stat),
            "p_value": float(kw_p),
            "effect_size": effect,
            "interpretation": "Non-parametric alternative; less sensitive to outliers than ANOVA.",
        }
    )
    rows.append(
        {
            "test": "Max |Cohen's d| across regime pairs",
            "statistic": pd.NA,
            "p_value": pd.NA,
            "effect_size": effect,
            "interpretation": "Effect size complement to p-values; |d| > 0.5 is often considered medium.",
        }
    )
    return pd.DataFrame(rows)
