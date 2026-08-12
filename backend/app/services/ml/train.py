"""
Training entry point for the next-session direction classifier.

Usage (from `backend/`):
    python -m app.services.ml.train --ticker AAPL
    python -m app.services.ml.train --global-model   # pools all tracked tickers

Trains LightGBM by default; falls back to XGBoost automatically if
`lightgbm` isn't importable in the environment (both are listed in
requirements.txt, but this keeps the module resilient).
"""
import argparse
import asyncio
import json

import pandas as pd
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.services.ml.dataset import FEATURE_COLUMNS, DatasetBuilder
from app.services.ml.model_registry import GLOBAL_MODEL_KEY, ModelRegistry
from app.services.stocks.aggregator import StockAggregator

logger = get_logger(__name__)
settings = get_settings()


def _train_lightgbm(X_train, y_train, X_val, y_val):
    import lightgbm as lgb

    train_set = lgb.Dataset(X_train, label=y_train)
    val_set = lgb.Dataset(X_val, label=y_val, reference=train_set)
    params = {
        "objective": "binary",
        "metric": "auc",
        "boosting_type": "gbdt",
        "learning_rate": 0.05,
        "num_leaves": 31,
        "max_depth": -1,
        "min_data_in_leaf": 10,
        "feature_fraction": 0.9,
        "bagging_fraction": 0.8,
        "bagging_freq": 5,
        "verbose": -1,
    }
    booster = lgb.train(
        params,
        train_set,
        num_boost_round=300,
        valid_sets=[val_set],
        callbacks=[lgb.early_stopping(stopping_rounds=25, verbose=False)],
    )
    return booster, "lightgbm"


def _train_xgboost(X_train, y_train, X_val, y_val):
    import xgboost as xgb

    dtrain = xgb.DMatrix(X_train, label=y_train)
    dval = xgb.DMatrix(X_val, label=y_val)
    params = {"objective": "binary:logistic", "eval_metric": "auc", "eta": 0.05, "max_depth": 5}
    booster = xgb.train(
        params, dtrain, num_boost_round=300, evals=[(dval, "val")], early_stopping_rounds=25, verbose_eval=False
    )
    return booster, "xgboost"


def _predict_proba(booster, model_type: str, X):
    if model_type == "lightgbm":
        return booster.predict(X, num_iteration=booster.best_iteration)
    import xgboost as xgb

    return booster.predict(xgb.DMatrix(X), iteration_range=(0, booster.best_iteration + 1))


async def _build_pooled_frame(tickers: list[str], lookback_days: int) -> pd.DataFrame:
    builder = DatasetBuilder(StockAggregator())
    frames = []
    for ticker in tickers:
        try:
            frame = await builder.build_training_frame(ticker, lookback_days=lookback_days)
            frame["ticker"] = ticker
            frames.append(frame)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Skipping %s in pooled training set: %s", ticker, exc)
    if not frames:
        raise RuntimeError("Could not build a training frame for any tracked ticker")
    return pd.concat(frames, axis=0)


async def train(ticker: str | None = None, lookback_days: int | None = None) -> dict:
    configure_logging()
    lookback_days = lookback_days or settings.prediction_lookback_days
    registry = ModelRegistry()

    if ticker:
        builder = DatasetBuilder(StockAggregator())
        frame = await builder.build_training_frame(ticker, lookback_days=lookback_days)
        key = ticker.upper()
    else:
        frame = await _build_pooled_frame(settings.tracked_ticker_list, lookback_days)
        key = GLOBAL_MODEL_KEY

    X = frame[FEATURE_COLUMNS].values
    y = frame["label"].values

    if len(frame) < 40:
        raise ValueError(f"Not enough rows ({len(frame)}) to train a reliable model for {key}")

    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, shuffle=False)

    try:
        booster, model_type = _train_lightgbm(X_train, y_train, X_val, y_val)
    except ImportError:
        logger.warning("lightgbm not available, falling back to xgboost")
        booster, model_type = _train_xgboost(X_train, y_train, X_val, y_val)

    val_probs = _predict_proba(booster, model_type, X_val)
    val_preds = (val_probs >= 0.5).astype(int)
    metrics = {
        "accuracy": float(accuracy_score(y_val, val_preds)),
        "roc_auc": float(roc_auc_score(y_val, val_probs)) if len(set(y_val)) > 1 else None,
        "n_train": int(len(X_train)),
        "n_val": int(len(X_val)),
    }

    metadata = {
        "version": pd.Timestamp.utcnow().strftime("%Y%m%d%H%M%S"),
        "feature_columns": FEATURE_COLUMNS,
        "metrics": metrics,
        "ticker": key,
    }
    registry.save(key, booster, metadata, model_type)
    logger.info("Trained %s model for %s: %s", model_type, key, metrics)
    return metadata


def main():
    parser = argparse.ArgumentParser(description="Train the price-direction model")
    parser.add_argument("--ticker", type=str, default=None, help="Train a per-ticker model")
    parser.add_argument("--global-model", action="store_true", help="Train the pooled/global fallback model")
    parser.add_argument("--lookback-days", type=int, default=None)
    args = parser.parse_args()

    if not args.ticker and not args.global_model:
        parser.error("Specify --ticker SYMBOL or --global-model")

    result = asyncio.run(train(ticker=args.ticker, lookback_days=args.lookback_days))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
