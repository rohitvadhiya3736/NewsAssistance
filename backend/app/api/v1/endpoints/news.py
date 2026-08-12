"""News endpoints: browse ingested/enriched articles, or trigger a live refresh."""
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_news_aggregator
from app.repositories.news_repository import NewsRepository
from app.schemas.news import ArticleOut, NewsListResponse
from app.services.news.aggregator import NewsAggregator

router = APIRouter(prefix="/news", tags=["news"])


@router.get("", response_model=NewsListResponse)
async def list_news(
    query: str | None = Query(default=None),
    ticker: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    since: datetime | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> NewsListResponse:
    """Browse previously ingested + sentiment-enriched articles from Postgres."""
    repo = NewsRepository(db)
    rows = await repo.search(query=query, ticker=ticker, since=since, limit=limit)
    articles = [ArticleOut.model_validate(row) for row in rows]
    return NewsListResponse(count=len(articles), articles=articles)


@router.get("/live", response_model=NewsListResponse)
async def live_news(
    query: str | None = Query(default=None),
    ticker: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=50),
    aggregator: NewsAggregator = Depends(get_news_aggregator),
) -> NewsListResponse:
    """Bypass the DB and pull fresh results directly from the 5 providers
    (useful immediately after startup, before the scheduler's first run)."""
    articles = await aggregator.get_latest_news(query=query, ticker=ticker, limit=limit)
    out = [
        ArticleOut(id=0, **article.model_dump())
        for article in articles
    ]
    return NewsListResponse(count=len(out), articles=out)
