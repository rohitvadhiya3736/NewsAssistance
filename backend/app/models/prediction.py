"""Persisted ML prediction records (for audit trail + backtesting)."""
from datetime import date as date_type
from datetime import datetime, timezone

from sqlalchemy import JSON, Date, DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(16))
    prediction_date: Mapped[date_type] = mapped_column(Date)  # the trading day being predicted
    direction: Mapped[str] = mapped_column(String(8))  # "up" | "down"
    confidence: Mapped[float] = mapped_column(Float)  # 0..1, max(P(up), P(down))
    probability_up: Mapped[float] = mapped_column(Float)  # 0..1
    model_version: Mapped[str] = mapped_column(String(64))
    feature_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    actual_direction: Mapped[str | None] = mapped_column(String(8), nullable=True)  # backfilled later
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
