"""Data access for stock quotes and OHLCV bars."""
from collections.abc import Sequence
from datetime import date as date_type

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.stock import StockOHLCV, StockQuote


class StockRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_quote(self, quote: dict) -> StockQuote:
        row = StockQuote(**quote)
        self.session.add(row)
        await self.session.flush()
        return row

    async def latest_quote(self, ticker: str) -> StockQuote | None:
        result = await self.session.execute(
            select(StockQuote)
            .where(StockQuote.ticker == ticker.upper())
            .order_by(StockQuote.fetched_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def bulk_upsert_ohlcv(self, bars: Sequence[dict]) -> int:
        if not bars:
            return 0
        stmt = pg_insert(StockOHLCV).values(list(bars))
        stmt = stmt.on_conflict_do_update(
            index_elements=["ticker", "trade_date"],
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "volume": stmt.excluded.volume,
                "provider": stmt.excluded.provider,
            },
        )
        result = await self.session.execute(stmt)
        return result.rowcount or 0

    async def get_ohlcv_series(
        self, ticker: str, start: date_type | None = None, limit: int = 500
    ) -> Sequence[StockOHLCV]:
        stmt = (
            select(StockOHLCV)
            .where(StockOHLCV.ticker == ticker.upper())
            .order_by(StockOHLCV.trade_date.asc())
        )
        if start:
            stmt = stmt.where(StockOHLCV.trade_date >= start)
        stmt = stmt.limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()
