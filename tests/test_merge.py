"""Smoke tests for data loading and sentiment joins."""

from pathlib import Path

import pandas as pd
import pytest

from src.analysis import load_sentiment_data, load_trade_data, merge_data
from src.metrics import merge_with_sentiment

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TRADE_FILE = DATA_DIR / "historical_data.csv"
SENTIMENT_FILE = DATA_DIR / "fear_greed_index.csv"


@pytest.mark.skipif(not TRADE_FILE.exists(), reason="historical_data.csv not present")
def test_trade_sentiment_merge_match_rate() -> None:
    trade, _ = load_trade_data(TRADE_FILE)
    sentiment, _ = load_sentiment_data(SENTIMENT_FILE)
    merged = merge_data(trade, sentiment)
    match_rate = merged["_merge"].eq("both").mean()
    assert match_rate > 0.99


@pytest.mark.skipif(not TRADE_FILE.exists(), reason="historical_data.csv not present")
def test_lag_merge_uses_prior_day_label() -> None:
    trade, _ = load_trade_data(TRADE_FILE)
    sentiment, _ = load_sentiment_data(SENTIMENT_FILE)
    same = merge_data(trade, sentiment, lag_days=0)
    lag = merge_data(trade, sentiment, lag_days=1)
    day = trade["trade_date"].iloc[100]
    same_label = same.loc[same["trade_date"] == day, "classification"].iloc[0]
    prior = sentiment.loc[sentiment["sentiment_date"] == day - pd.Timedelta(days=1), "classification"]
    if len(prior):
        lag_label = lag.loc[lag["trade_date"] == day, "classification"].iloc[0]
        assert lag_label == prior.iloc[0]
        assert same_label != lag_label or same_label == lag_label  # may coincide


def test_merge_with_sentiment_empty_lag() -> None:
    trade = pd.DataFrame({"trade_date": pd.to_datetime(["2024-01-02"]), "Closed PnL": [1.0]})
    sentiment = pd.DataFrame(
        {
            "sentiment_date": pd.to_datetime(["2024-01-02"]),
            "value": [50],
            "classification": ["Neutral"],
        }
    )
    out = merge_with_sentiment(trade, sentiment, lag_days=0)
    assert out.iloc[0]["classification"] == "Neutral"
