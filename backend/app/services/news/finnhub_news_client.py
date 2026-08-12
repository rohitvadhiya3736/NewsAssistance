"""Client for Finnhub company/general news (https://finnhub.io/docs/api/company-news)."""
from datetime import datetime, timedelta, timezone

from app.schemas.news import NewsProvider, NormalizedArticle
from app.services.news.base import BaseNewsClient
from app.utils.http import get_json

COMPANY_NEWS_URL = "https://finnhub.io/api/v1/company-news"
GENERAL_NEWS_URL = "https://finnhub.io/api/v1/news"


class FinnhubNewsClient(BaseNewsClient):
    provider = NewsProvider.FINNHUB
    api_key_field = "finnhub_key"

    async def fetch_latest(
        self, query: str | None = None, ticker: str | None = None, limit: int = 20
    ) -> list[NormalizedArticle]:
        if ticker:
            today = datetime.now(timezone.utc).date()
            params = {
                "symbol": ticker.upper(),
                "from": (today - timedelta(days=14)).isoformat(),
                "to": today.isoformat(),
                "token": self.api_key,
            }
            payload = await get_json(self.provider.value, COMPANY_NEWS_URL, params=params)
        else:
            params = {"category": "general", "token": self.api_key}
            payload = await get_json(self.provider.value, GENERAL_NEWS_URL, params=params)

        articles = []
        for item in (payload or [])[:limit]:
            try:
                articles.append(
                    NormalizedArticle(
                        title=item["headline"],
                        description=item.get("summary"),
                        content=item.get("summary"),
                        url=item["url"],
                        image_url=item.get("image") or None,
                        source_name=item.get("source", "Finnhub"),
                        provider=self.provider,
                        published_at=datetime.fromtimestamp(item["datetime"], tz=timezone.utc),
                        tickers=[ticker.upper()] if ticker else (
                            [item["related"]] if item.get("related") else []
                        ),
                    )
                )
            except (KeyError, ValueError, TypeError):
                continue
        return articles
