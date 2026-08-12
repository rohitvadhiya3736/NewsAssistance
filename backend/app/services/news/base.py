"""Common interface every news provider client implements."""
from abc import ABC, abstractmethod

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.redis_client import RedisCache
from app.schemas.news import NewsProvider, NormalizedArticle
from app.utils.http import ProviderRequestError

logger = get_logger(__name__)
settings = get_settings()


class BaseNewsClient(ABC):
    """Base class for news provider clients.

    Subclasses implement `fetch_latest`, returning a list of
    `NormalizedArticle` regardless of the shape of the underlying API.
    Callers should treat a missing API key or upstream failure as "no
    results from this provider" rather than a fatal error — the aggregator
    fans out across all five and tolerates individual failures.
    """

    provider: NewsProvider
    api_key_field: str = ""

    def __init__(self):
        self.api_key: str | None = getattr(settings, self.api_key_field, None) if self.api_key_field else None
        self._cache = RedisCache(namespace=f"news:{self.provider.value}")

    def is_configured(self) -> bool:
        return bool(self.api_key)

    @abstractmethod
    async def fetch_latest(
        self, query: str | None = None, ticker: str | None = None, limit: int = 20
    ) -> list[NormalizedArticle]:
        """Return normalized articles matching `query`/`ticker`, best-effort."""
        raise NotImplementedError

    async def safe_fetch_latest(
        self, query: str | None = None, ticker: str | None = None, limit: int = 20
    ) -> list[NormalizedArticle]:
        """Wraps `fetch_latest`, never raising — logs and returns [] on any failure."""
        if not self.is_configured():
            logger.info("%s skipped: no API key configured", self.provider.value)
            return []
        cache_key = f"{query or ''}:{ticker or ''}:{limit}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return [NormalizedArticle.model_validate(item) for item in cached]
        try:
            articles = await self.fetch_latest(query=query, ticker=ticker, limit=limit)
        except ProviderRequestError as exc:
            logger.warning("News provider %s failed: %s", self.provider.value, exc)
            return []
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error in %s news client", self.provider.value)
            return []
        await self._cache.set(
            cache_key, [a.model_dump(mode="json") for a in articles], settings.news_cache_ttl_seconds
        )
        return articles
