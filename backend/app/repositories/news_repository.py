"""Data access for `NewsArticle` rows."""
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.news import NewsArticle


class NewsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_dedup_hash(self, dedup_hash: str) -> NewsArticle | None:
        result = await self.session.execute(
            select(NewsArticle).where(NewsArticle.dedup_hash == dedup_hash)
        )
        return result.scalar_one_or_none()

    async def bulk_upsert(self, articles: Sequence[dict]) -> int:
        """Insert articles, skipping duplicates by `dedup_hash`. Returns rows inserted."""
        if not articles:
            return 0
        stmt = pg_insert(NewsArticle).values(list(articles))
        stmt = stmt.on_conflict_do_nothing(index_elements=["dedup_hash"])
        result = await self.session.execute(stmt)
        return result.rowcount or 0

    async def search(
        self,
        query: str | None = None,
        ticker: str | None = None,
        since: datetime | None = None,
        limit: int = 20,
    ) -> Sequence[NewsArticle]:
        stmt = select(NewsArticle).order_by(NewsArticle.published_at.desc()).limit(limit)
        if ticker:
            stmt = stmt.where(NewsArticle.tickers.any(ticker.upper()))
        if since:
            stmt = stmt.where(NewsArticle.published_at >= since)
        if query:
            like = f"%{query}%"
            stmt = stmt.where(NewsArticle.title.ilike(like))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_unembedded(self, limit: int = 100) -> Sequence[NewsArticle]:
        result = await self.session.execute(
            select(NewsArticle).where(NewsArticle.embedded.is_(False)).limit(limit)
        )
        return result.scalars().all()

    async def mark_embedded(self, article_ids: Sequence[int]) -> None:
        if not article_ids:
            return
        from sqlalchemy import update

        await self.session.execute(
            update(NewsArticle).where(NewsArticle.id.in_(article_ids)).values(embedded=True)
        )

    async def update_enrichment(
        self,
        article_id: int,
        *,
        tickers: list[str] | None = None,
        companies: list[str] | None = None,
        sentiment_label: str | None = None,
        sentiment_score: float | None = None,
    ) -> None:
        from sqlalchemy import update

        values = {}
        if tickers is not None:
            values["tickers"] = tickers
        if companies is not None:
            values["companies"] = companies
        if sentiment_label is not None:
            values["sentiment_label"] = sentiment_label
        if sentiment_score is not None:
            values["sentiment_score"] = sentiment_score
        if not values:
            return
        await self.session.execute(
            update(NewsArticle).where(NewsArticle.id == article_id).values(**values)
        )

    async def recent_for_ticker(self, ticker: str, limit: int = 25) -> Sequence[NewsArticle]:
        result = await self.session.execute(
            select(NewsArticle)
            .where(NewsArticle.tickers.any(ticker.upper()))
            .order_by(NewsArticle.published_at.desc())
            .limit(limit)
        )
        return result.scalars().all()
