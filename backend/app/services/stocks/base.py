"""Common interface every stock-data provider client implements.

Not every provider supports every capability (e.g. Yahoo has no formal API
key/rate-limit tier, Polygon's free tier lacks fundamentals) — subclasses
override only what they support and the aggregator falls back across
providers per capability.
"""
from abc import ABC, abstractmethod

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.redis_client import RedisCache
from app.schemas.stock import CompanyFundamentals, NormalizedQuote, OHLCVSeries, StockProvider
from app.utils.http import ProviderRequestError

logger = get_logger(__name__)
settings = get_settings()


class BaseStockClient(ABC):
    provider: StockProvider
    api_key_field: str = ""
    requires_key: bool = True

    def __init__(self):
        self.api_key: str | None = getattr(settings, self.api_key_field, None) if self.api_key_field else None
        self._cache = RedisCache(namespace=f"stock:{self.provider.value}")

    def is_configured(self) -> bool:
        return bool(self.api_key) or not self.requires_key

    @abstractmethod
    async def get_quote(self, ticker: str) -> NormalizedQuote | None:
        raise NotImplementedError

    async def get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        return None  # override where supported

    async def get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        return None  # override where supported

    async def safe_get_quote(self, ticker: str) -> NormalizedQuote | None:
        if not self.is_configured():
            return None
        cache_key = f"quote:{ticker.upper()}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return NormalizedQuote.model_validate(cached)
        try:
            quote = await self.get_quote(ticker)
        except ProviderRequestError as exc:
            logger.warning("Stock provider %s quote failed: %s", self.provider.value, exc)
            return None
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error fetching quote from %s", self.provider.value)
            return None
        if quote is not None:
            await self._cache.set(cache_key, quote.model_dump(mode="json"), settings.quote_cache_ttl_seconds)
        return quote

    async def safe_get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        if not self.is_configured():
            return None
        try:
            return await self.get_ohlcv(ticker, outputsize=outputsize)
        except ProviderRequestError as exc:
            logger.warning("Stock provider %s OHLCV failed: %s", self.provider.value, exc)
            return None
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error fetching OHLCV from %s", self.provider.value)
            return None

    async def safe_get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        if not self.is_configured():
            return None
        cache_key = f"fundamentals:{ticker.upper()}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return CompanyFundamentals.model_validate(cached)
        try:
            fundamentals = await self.get_fundamentals(ticker)
        except ProviderRequestError as exc:
            logger.warning("Stock provider %s fundamentals failed: %s", self.provider.value, exc)
            return None
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error fetching fundamentals from %s", self.provider.value)
            return None
        if fundamentals is not None:
            await self._cache.set(
                cache_key, fundamentals.model_dump(mode="json"), settings.fundamentals_cache_ttl_seconds
            )
        return fundamentals
