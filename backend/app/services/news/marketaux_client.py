"""Client for MarketAux (https://www.marketaux.com/documentation)."""
from datetime import datetime

from app.schemas.news import NewsProvider, NormalizedArticle
from app.services.news.base import BaseNewsClient
from app.utils.http import get_json

BASE_URL = "https://api.marketaux.com/v1/news/all"


class MarketAuxClient(BaseNewsClient):
    provider = NewsProvider.MARKETAUX
    api_key_field = "marketaux_key"

    async def fetch_latest(
        self, query: str | None = None, ticker: str | None = None, limit: int = 20
    ) -> list[NormalizedArticle]:
        params = {
            "language": "en",
            "limit": min(limit, 50),
            "api_token": self.api_key,
        }
        if ticker:
            params["symbols"] = ticker.upper()
        if query:
            params["search"] = query

        payload = await get_json(self.provider.value, BASE_URL, params=params)
        articles = []
        for item in payload.get("data", [])[:limit]:
            try:
                entities = item.get("entities") or []
                tickers = [e["symbol"] for e in entities if e.get("symbol")]
                companies = [e["name"] for e in entities if e.get("name")]
                articles.append(
                    NormalizedArticle(
                        title=item["title"],
                        description=item.get("description") or item.get("snippet"),
                        content=item.get("snippet"),
                        url=item["url"],
                        image_url=item.get("image_url"),
                        source_name=item.get("source", "MarketAux"),
                        provider=self.provider,
                        published_at=datetime.fromisoformat(item["published_at"].replace("Z", "+00:00")),
                        tickers=tickers or ([ticker.upper()] if ticker else []),
                        companies=companies,
                    )
                )
            except (KeyError, ValueError, TypeError):
                continue
        return articles
