"""Data access for aggregated ticker sentiment snapshots."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sentiment import TickerSentimentSnapshot


class SentimentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_snapshot(self, **fields) -> TickerSentimentSnapshot:
        snap = TickerSentimentSnapshot(**fields)
        self.session.add(snap)
        await self.session.flush()
        return snap

    async def latest_for_ticker(self, ticker: str) -> TickerSentimentSnapshot | None:
        result = await self.session.execute(
            select(TickerSentimentSnapshot)
            .where(TickerSentimentSnapshot.ticker == ticker.upper())
            .order_by(TickerSentimentSnapshot.window_end.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
