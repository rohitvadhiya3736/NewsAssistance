"""Agent tool: ML next-session direction prediction."""
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.ml.predict import PredictionService


class PredictionToolInput(BaseModel):
    ticker: str = Field(description="Stock ticker symbol, e.g. AAPL")


def build_prediction_tool(prediction_service: PredictionService) -> StructuredTool:
    async def _run(ticker: str) -> str:
        try:
            prediction = await prediction_service.predict(ticker)
        except Exception as exc:  # noqa: BLE001
            return f"Could not generate a prediction for {ticker.upper()}: {exc}"
        return (
            f"Model prediction for {prediction.ticker} (as of {prediction.prediction_date}): "
            f"direction={prediction.direction}, confidence={prediction.confidence:.0%}, "
            f"P(up)={prediction.probability_up:.0%}, P(down)={prediction.probability_down:.0%}, "
            f"model={prediction.model_version}. "
            f"IMPORTANT: this is a probabilistic model output, not financial advice."
        )

    return StructuredTool.from_function(
        name="predict_next_session_direction",
        description=(
            "Run the LightGBM/XGBoost price-direction model to estimate the probability the "
            "stock closes up vs. down next trading session, with a confidence score. Always "
            "present this as probabilistic, not a recommendation."
        ),
        coroutine=_run,
        args_schema=PredictionToolInput,
    )
