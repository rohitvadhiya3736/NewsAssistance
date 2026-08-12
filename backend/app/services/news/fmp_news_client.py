"""Client for Financial Modeling Prep stock news (https://site.financialmodelingprep.com/developer/docs)."""
from datetime import datetime, timezone

from app.schemas.news import NewsProvider, NormalizedArticle
from app.services.news.base import BaseNewsClient
from app.utils.http import get_json

BASE_URL = "https://financialmodelingprep.com/api/v3/stock_news"


class FMPNewsClient(BaseNewsClient):
    provider = NewsProvider.FMP
    api_key_field = "fmp_key"

    async def fetch_latest(
        self, query: str | None = None, ticker: str | None = None, limit: int = 20
    ) -> list[NormalizedArticle]:
        params = {"limit": min(limit, 100), "apikey": self.api_key}
        if ticker:
            params["tickers"] = ticker.upper()

        payload = await get_json(self.provider.value, BASE_URL, params=params)
        articles = []
        for item in (payload or [])[:limit]:
            try:
                published = datetime.strptime(item["publishedDate"], "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc
                )
                articles.append(
                    NormalizedArticle(
                        title=item["title"],
                        description=item.get("text", "")[:500] if item.get("text") else None,
                        content=item.get("text"),
                        url=item["url"],
                        image_url=item.get("image"),
                        source_name=item.get("site", "Financial Modeling Prep"),
                        provider=self.provider,
                        published_at=published,
                        tickers=[item["symbol"]] if item.get("symbol") else ([ticker.upper()] if ticker else []),
                    )
                )
            except (KeyError, ValueError, TypeError):
                continue
        return articles
