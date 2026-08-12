"""
Filesystem-backed model registry: persists trained LightGBM/XGBoost
boosters plus a metadata sidecar (feature list, training metrics, model
type, trained_at) per ticker, with a `GLOBAL` fallback model pooled across
the tracked universe for tickers that don't have their own model yet.

A real production deployment would swap this for a proper model registry
(MLflow, S3 + a metadata table, etc.) — the interface here is intentionally
narrow so that swap is a single-file change.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

GLOBAL_MODEL_KEY = "GLOBAL"


class ModelRegistry:
    def __init__(self, store_dir: str | None = None):
        self.store_dir = Path(store_dir or settings.model_store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)

    def _model_dir(self, key: str) -> Path:
        d = self.store_dir / key.upper()
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save(self, key: str, booster: Any, metadata: dict[str, Any], model_type: str) -> None:
        model_dir = self._model_dir(key)
        if model_type == "lightgbm":
            booster.save_model(str(model_dir / "model.txt"))
        else:  # xgboost
            booster.save_model(str(model_dir / "model.json"))
        metadata = {
            **metadata,
            "model_type": model_type,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        }
        (model_dir / "metadata.json").write_text(json.dumps(metadata, indent=2))
        logger.info("Saved %s model for %s (%s)", model_type, key, metadata.get("version"))

    def load(self, key: str) -> tuple | None:
        """Returns (booster, metadata, model_type) or None if not found."""
        model_dir = self._model_dir(key)
        metadata_path = model_dir / "metadata.json"
        if not metadata_path.exists():
            return None
        metadata = json.loads(metadata_path.read_text())
        model_type = metadata.get("model_type", "lightgbm")

        if model_type == "lightgbm":
            lgb_path = model_dir / "model.txt"
            if not lgb_path.exists():
                return None
            import lightgbm as lgb

            booster = lgb.Booster(model_file=str(lgb_path))
        else:
            xgb_path = model_dir / "model.json"
            if not xgb_path.exists():
                return None
            import xgboost as xgb

            booster = xgb.Booster()
            booster.load_model(str(xgb_path))

        return booster, metadata, model_type

    def load_with_fallback(self, ticker: str) -> tuple | None:
        model = self.load(ticker)
        if model is not None:
            return model
        logger.info("No per-ticker model for %s, falling back to GLOBAL model", ticker)
        return self.load(GLOBAL_MODEL_KEY)

    def has_model(self, key: str) -> bool:
        return (self._model_dir(key) / "metadata.json").exists()
