"""Data access for persisted ML predictions."""
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.prediction import Prediction


class PredictionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, **fields) -> Prediction:
        pred = Prediction(**fields)
        self.session.add(pred)
        await self.session.flush()
        return pred

    async def latest_for_ticker(self, ticker: str) -> Prediction | None:
        result = await self.session.execute(
            select(Prediction)
            .where(Prediction.ticker == ticker.upper())
            .order_by(Prediction.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def history_for_ticker(self, ticker: str, limit: int = 30) -> Sequence[Prediction]:
        result = await self.session.execute(
            select(Prediction)
            .where(Prediction.ticker == ticker.upper())
            .order_by(Prediction.prediction_date.desc())
            .limit(limit)
        )
        return result.scalars().all()
