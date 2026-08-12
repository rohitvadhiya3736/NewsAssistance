"""Pydantic schemas for the ML price-direction prediction pipeline."""
from datetime import date as date_type
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"


class PredictionRequest(BaseModel):
    ticker: str
    as_of: date_type | None = Field(default=None, description="Defaults to latest available trading day")


class PredictionResponse(BaseModel):
    ticker: str
    prediction_date: date_type
    direction: Direction
    confidence: float = Field(ge=0.0, le=1.0)
    probability_up: float = Field(ge=0.0, le=1.0)
    probability_down: float = Field(ge=0.0, le=1.0)
    model_version: str
    feature_snapshot: dict[str, float] = Field(default_factory=dict)
    generated_at: datetime
    disclaimer: str = (
        "This prediction is a probabilistic model output for research/educational "
        "purposes only and does not constitute financial advice."
    )
