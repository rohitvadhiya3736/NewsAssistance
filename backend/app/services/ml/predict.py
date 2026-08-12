"""
Inference service for next-session direction prediction.

If a trained LightGBM/XGBoost model exists (per-ticker, else the pooled
GLOBAL fallback), it's used directly. If no model has been trained yet,
falls back to a transparent rule-of-thumb heuristic (RSI + MACD histogram +
sentiment momentum) so the `/predictions` endpoint and the agent's
prediction tool never hard-fail — the response's `model_version` is set to
`"heuristic-v1"` in that case so callers can distinguish it from a real
trained model.

Every response is explicit that this is a probabilistic estimate, not
financial advice (see `PredictionResponse.disclaimer`).
"""
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.schemas.prediction import Direction, PredictionResponse
from app.services.ml.dataset import FEATURE_COLUMNS, DatasetBuilder
from app.services.ml.model_registry import ModelRegistry
from app.services.stocks.aggregator import StockAggregator

logger = get_logger(__name__)


class PredictionService:
    def __init__(self, registry: ModelRegistry | None = None, dataset_builder: DatasetBuilder | None = None):
        self.registry = registry or ModelRegistry()
        self.dataset_builder = dataset_builder or DatasetBuilder(StockAggregator())

    async def predict(self, ticker: str) -> PredictionResponse:
        ticker = ticker.upper()
        features, as_of = await self.dataset_builder.build_latest_features(ticker)

        model = self.registry.load_with_fallback(ticker)
        if model is not None:
            probability_up, model_version = self._predict_with_model(model, features)
        else:
            probability_up = self._heuristic_probability(features)
            model_version = "heuristic-v1"
            logger.info("No trained model for %s; used heuristic fallback", ticker)

        probability_down = 1.0 - probability_up
        direction = Direction.UP if probability_up >= 0.5 else Direction.DOWN
        confidence = max(probability_up, probability_down)

        return PredictionResponse(
            ticker=ticker,
            prediction_date=as_of,
            direction=direction,
            confidence=round(confidence, 4),
            probability_up=round(probability_up, 4),
            probability_down=round(probability_down, 4),
            model_version=model_version,
            feature_snapshot={k: round(v, 4) for k, v in features.items()},
            generated_at=datetime.now(timezone.utc),
        )

    def _predict_with_model(self, model, features: dict) -> tuple[float, str]:
        booster, metadata, model_type = model
        feature_columns = metadata.get("feature_columns", FEATURE_COLUMNS)
        row = [[features.get(col, 0.0) for col in feature_columns]]

        if model_type == "lightgbm":
            proba = booster.predict(row, num_iteration=getattr(booster, "best_iteration", None))[0]
        else:
            import xgboost as xgb

            proba = booster.predict(xgb.DMatrix(row))[0]

        version = f"{metadata.get('ticker', 'GLOBAL')}-{metadata.get('version', 'unknown')}"
        return float(proba), version

    def _heuristic_probability(self, features: dict) -> float:
        """Simple, transparent momentum heuristic used only when no trained
        model is available yet. Combines RSI mean-reversion signal, MACD
        histogram momentum, and news sentiment into a bounded [0,1] score."""
        rsi = features.get("rsi_14", 50.0) or 50.0
        macd_hist = features.get("macd_hist", 0.0) or 0.0
        sentiment = features.get("sentiment_score", 0.0) or 0.0

        rsi_signal = (50.0 - rsi) / 50.0  # oversold (<50) -> positive tilt toward "up"
        macd_signal = max(min(macd_hist, 5.0), -5.0) / 5.0
        sentiment_signal = max(min(sentiment, 1.0), -1.0)

        combined = 0.4 * rsi_signal + 0.4 * macd_signal + 0.2 * sentiment_signal
        probability_up = 0.5 + (combined * 0.25)  # dampened, stays away from overconfident extremes
        return max(0.05, min(0.95, probability_up))
