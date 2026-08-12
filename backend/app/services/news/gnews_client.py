"""Client for GNews.io (https://gnews.io/docs/v4)."""
from datetime import datetime

from app.schemas.news import NewsProvider, NormalizedArticle
from app.services.news.base import BaseNewsClient
from app.utils.http import get_json

BASE_URL = "https://gnews.io/api/v4/search"


class GNewsClient(BaseNewsClient):
    provider = NewsProvider.GNEWS
    api_key_field = "gnews_key"

    async def fetch_latest(
        self, query: str | None = None, ticker: str | None = None, limit: int = 20
    ) -> list[NormalizedArticle]:
        params = {
            "q": query or ticker or "stock market",
            "lang": "en",
            "max": min(limit, 25),
            "sortby": "publishedAt",
            "token": self.api_key,
        }
        payload = await get_json(self.provider.value, BASE_URL, params=params)
        articles = []
        for item in payload.get("articles", [])[:limit]:
            try:
                articles.append(
                    NormalizedArticle(
                        title=item["title"],
                        description=item.get("description"),
                        content=item.get("content"),
                        url=item["url"],
                        image_url=item.get("image"),
                        source_name=(item.get("source") or {}).get("name", "GNews"),
                        provider=self.provider,
                        published_at=datetime.fromisoformat(item["publishedAt"].replace("Z", "+00:00")),
                        tickers=[ticker.upper()] if ticker else [],
                    )
                )
            except (KeyError, ValueError, TypeError):
                continue
        return articles
