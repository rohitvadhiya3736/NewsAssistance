"""Price-direction prediction endpoints (LightGBM/XGBoost + heuristic fallback)."""
from fastapi import APIRouter, BackgroundTasks, Depends

from app.core.dependencies import get_prediction_service
from app.core.exceptions import AppException
from app.core.logging import get_logger
from app.schemas.prediction import PredictionResponse
from app.services.ml.predict import PredictionService

router = APIRouter(prefix="/predictions", tags=["predictions"])
logger = get_logger(__name__)


@router.get("/{ticker}", response_model=PredictionResponse)
async def get_prediction(
    ticker: str, prediction_service: PredictionService = Depends(get_prediction_service)
) -> PredictionResponse:
    try:
        return await prediction_service.predict(ticker)
    except ValueError as exc:
        raise AppException(str(exc)) from exc


async def _train_in_background(ticker: str) -> None:
    from app.services.ml.train import train

    try:
        result = await train(ticker=ticker)
        logger.info("Background training complete for %s: %s", ticker, result)
    except Exception:  # noqa: BLE001
        logger.exception("Background training failed for %s", ticker)


@router.post("/{ticker}/train", status_code=202)
async def train_model(ticker: str, background_tasks: BackgroundTasks) -> dict:
    """Kick off (re)training of the per-ticker model in the background.
    Requires enough persisted OHLCV history — run ingestion first."""
    background_tasks.add_task(_train_in_background, ticker)
    return {"status": "training_started", "ticker": ticker.upper()}
