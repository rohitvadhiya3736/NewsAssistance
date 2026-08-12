"""Fan out to all 5 news providers concurrently, merge, and deduplicate."""
import asyncio

from app.core.logging import get_logger
from app.schemas.news import NormalizedArticle
from app.services.news.base import BaseNewsClient
from app.services.news.deduplication import deduplicate_articles
from app.services.news.finnhub_news_client import FinnhubNewsClient
from app.services.news.fmp_news_client import FMPNewsClient
from app.services.news.gnews_client import GNewsClient
from app.services.news.marketaux_client import MarketAuxClient
from app.services.news.newsapi_client import NewsAPIClient

logger = get_logger(__name__)


class NewsAggregator:
    """Aggregates + deduplicates news across NewsAPI, GNews, Finnhub, MarketAux, FMP."""

    def __init__(self, clients: list[BaseNewsClient] | None = None):
        self.clients: list[BaseNewsClient] = clients or [
            NewsAPIClient(),
            GNewsClient(),
            FinnhubNewsClient(),
            MarketAuxClient(),
            FMPNewsClient(),
        ]

    @property
    def configured_providers(self) -> list[str]:
        return [c.provider.value for c in self.clients if c.is_configured()]

    async def get_latest_news(
        self, query: str | None = None, ticker: str | None = None, limit: int = 20
    ) -> list[NormalizedArticle]:
        """Query all configured providers concurrently and return a merged,
        deduplicated, recency-sorted list capped at `limit`."""
        per_provider_limit = max(limit, 10)
        tasks = [
            client.safe_fetch_latest(query=query, ticker=ticker, limit=per_provider_limit)
            for client in self.clients
        ]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        merged: list[NormalizedArticle] = [article for batch in results for article in batch]

        if not merged:
            logger.info(
                "No news returned for query=%s ticker=%s (configured providers=%s)",
                query,
                ticker,
                self.configured_providers,
            )

        deduped = deduplicate_articles(merged)
        deduped.sort(key=lambda a: a.published_at, reverse=True)
        return deduped[:limit]
