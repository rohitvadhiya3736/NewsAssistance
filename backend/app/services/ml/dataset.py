"""
Builds the feature matrix used to train/serve the price-direction model:

  - OHLCV-derived technical indicators (RSI, MACD, EMA, SMA, VWAP, Bollinger)
  - Volume + volume change
  - News sentiment (daily-aggregated average FinBERT score for the ticker;
    defaults to neutral (0.0) for days without a persisted sentiment
    snapshot rather than dropping the row)
  - Market index features (S&P 500 daily return + volatility, as a proxy
    for broad market regime)

Label: 1 if next trading day's close > current day's close, else 0
(binary "next-session direction").
"""
from __future__ import annotations

from datetime import date as date_type

import pandas as pd

from app.core.logging import get_logger
from app.services.ml.features import build_indicator_frame
from app.services.stocks.aggregator import StockAggregator

logger = get_logger(__name__)

MARKET_INDEX_TICKER = "^GSPC"

FEATURE_COLUMNS = [
    "rsi_14",
    "macd",
    "macd_signal",
    "macd_hist",
    "ema_20",
    "ema_50",
    "sma_20",
    "sma_50",
    "vwap",
    "bollinger_upper",
    "bollinger_lower",
    "bollinger_mid",
    "volume",
    "volume_change_pct",
    "daily_return",
    "volatility_10d",
    "sentiment_score",
    "market_return",
    "market_volatility_10d",
]


def _ohlcv_to_frame(bars) -> pd.DataFrame:
    df = pd.DataFrame([b.model_dump() for b in bars])
    if df.empty:
        return df
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df = df.sort_values("trade_date").set_index("trade_date")
    return df


class DatasetBuilder:
    def __init__(self, stock_aggregator: StockAggregator | None = None):
        self.stock_aggregator = stock_aggregator or StockAggregator()

    async def _sentiment_series(self, ticker: str, index: pd.DatetimeIndex) -> pd.Series:
        """Best-effort daily sentiment series from persisted snapshots; 0.0 (neutral) where absent."""
        try:
            from app.core.database import db_session_context
            from app.repositories.news_repository import NewsRepository

            scores = {}
            async with db_session_context() as session:
                repo = NewsRepository(session)
                articles = await repo.recent_for_ticker(ticker, limit=500)
                for article in articles:
                    if article.sentiment_score is None:
                        continue
                    day = pd.Timestamp(article.published_at.date())
                    scores.setdefault(day, []).append(article.sentiment_score)
            daily_avg = {day: sum(v) / len(v) for day, v in scores.items()}
            return pd.Series(index, index=index).map(lambda d: daily_avg.get(d, 0.0)).astype(float)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Sentiment enrichment unavailable, defaulting to neutral: %s", exc)
            return pd.Series(0.0, index=index)

    async def _market_frame(self, index: pd.DatetimeIndex) -> pd.DataFrame:
        series = await self.stock_aggregator.get_ohlcv(MARKET_INDEX_TICKER, outputsize=len(index) + 30)
        if series is None or not series.bars:
            return pd.DataFrame({"market_return": 0.0, "market_volatility_10d": 0.0}, index=index)
        mkt_df = _ohlcv_to_frame(series.bars)
        mkt_df["market_return"] = mkt_df["close"].pct_change()
        mkt_df["market_volatility_10d"] = mkt_df["market_return"].rolling(10, min_periods=10).std()
        aligned = mkt_df.reindex(index, method="ffill")[["market_return", "market_volatility_10d"]]
        return aligned.fillna(0.0)

    async def build_training_frame(self, ticker: str, lookback_days: int = 365) -> pd.DataFrame:
        series = await self.stock_aggregator.get_ohlcv(ticker, outputsize=lookback_days + 60)
        if series is None or len(series.bars) < 60:
            raise ValueError(f"Insufficient OHLCV history for {ticker} to build a training frame")

        ohlcv_df = _ohlcv_to_frame(series.bars)
        indicators = build_indicator_frame(ohlcv_df)

        sentiment = await self._sentiment_series(ticker, ohlcv_df.index)
        market = await self._market_frame(ohlcv_df.index)

        frame = indicators.copy()
        frame["sentiment_score"] = sentiment
        frame = frame.join(market)

        # Label: next-day direction relative to today's close.
        frame["future_close"] = ohlcv_df["close"].shift(-1)
        frame["close"] = ohlcv_df["close"]
        frame["label"] = (frame["future_close"] > frame["close"]).astype(int)

        frame = frame.dropna(subset=FEATURE_COLUMNS + ["label"])
        return frame

    async def build_latest_features(self, ticker: str) -> tuple[dict, date_type]:
        """Returns (feature_dict, as_of_date) for the most recent trading day."""
        series = await self.stock_aggregator.get_ohlcv(ticker, outputsize=260)
        if series is None or len(series.bars) < 60:
            raise ValueError(f"Insufficient OHLCV history for {ticker} to compute live features")

        ohlcv_df = _ohlcv_to_frame(series.bars)
        indicators = build_indicator_frame(ohlcv_df)
        sentiment = await self._sentiment_series(ticker, ohlcv_df.index)
        market = await self._market_frame(ohlcv_df.index)

        frame = indicators.copy()
        frame["sentiment_score"] = sentiment
        frame = frame.join(market)
        frame = frame.dropna(subset=FEATURE_COLUMNS)
        if frame.empty:
            raise ValueError(f"Could not compute a complete feature row for {ticker}")

        last_row = frame.iloc[-1]
        as_of = last_row.name.date()
        features = {col: float(last_row[col]) for col in FEATURE_COLUMNS}
        return features, as_of
