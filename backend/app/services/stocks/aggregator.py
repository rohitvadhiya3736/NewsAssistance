"""Aggregates the 5 stock providers with priority-ordered fallback.

Unlike news (where we want the union of all sources), for quotes/OHLCV/
fundamentals we want a single authoritative answer per request — so this
aggregator tries providers in priority order and returns the first
successful result, while exposing a `get_quote_all_providers` for
cross-checking / the dashboard's "compare sources" view.
"""
import asyncio

from app.core.logging import get_logger
from app.schemas.stock import CompanyFundamentals, NormalizedQuote, OHLCVSeries
from app.services.stocks.alphavantage_client import AlphaVantageClient
from app.services.stocks.base import BaseStockClient
from app.services.stocks.finnhub_client import FinnhubStockClient
from app.services.stocks.polygon_client import PolygonClient
from app.services.stocks.twelvedata_client import TwelveDataClient
from app.services.stocks.yahoo_client import YahooFinanceClient

logger = get_logger(__name__)


class StockAggregator:
    """Priority order favors free/no-key Yahoo first, then rate-limit-friendly
    providers, so the system stays functional even with zero paid keys."""

    def __init__(self, clients: list[BaseStockClient] | None = None):
        self.clients: list[BaseStockClient] = clients or [
            YahooFinanceClient(),
            FinnhubStockClient(),
            TwelveDataClient(),
            PolygonClient(),
            AlphaVantageClient(),
        ]

    @property
    def configured_providers(self) -> list[str]:
        return [c.provider.value for c in self.clients if c.is_configured()]

    async def get_quote(self, ticker: str) -> NormalizedQuote | None:
        for client in self.clients:
            if not client.is_configured():
                continue
            quote = await client.safe_get_quote(ticker)
            if quote is not None:
                return quote
        logger.warning("No provider returned a quote for %s", ticker)
        return None

    async def get_quote_all_providers(self, ticker: str) -> dict[str, NormalizedQuote]:
        tasks = {c.provider.value: c.safe_get_quote(ticker) for c in self.clients if c.is_configured()}
        results = await asyncio.gather(*tasks.values())
        return {
            name: quote
            for name, quote in zip(tasks.keys(), results, strict=True)
            if quote is not None
        }

    async def get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        for client in self.clients:
            if not client.is_configured():
                continue
            series = await client.safe_get_ohlcv(ticker, outputsize=outputsize)
            if series is not None and series.bars:
                return series
        logger.warning("No provider returned OHLCV history for %s", ticker)
        return None

    async def get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        for client in self.clients:
            if not client.is_configured():
                continue
            fundamentals = await client.safe_get_fundamentals(ticker)
            if fundamentals is not None:
                return fundamentals
        logger.warning("No provider returned fundamentals for %s", ticker)
        return None
