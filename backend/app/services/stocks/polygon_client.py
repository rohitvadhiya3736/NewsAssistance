"""Client for Polygon.io (https://polygon.io/docs/stocks)."""
from datetime import datetime, timedelta, timezone

from app.schemas.stock import CompanyFundamentals, NormalizedQuote, OHLCVBar, OHLCVSeries, StockProvider
from app.services.stocks.base import BaseStockClient
from app.utils.http import get_json

PREV_CLOSE_URL = "https://api.polygon.io/v2/aggs/ticker/{ticker}/prev"
AGGS_URL = "https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/{start}/{end}"
DETAILS_URL = "https://api.polygon.io/v3/reference/tickers/{ticker}"


class PolygonClient(BaseStockClient):
    provider = StockProvider.POLYGON
    api_key_field = "polygon_key"

    async def get_quote(self, ticker: str) -> NormalizedQuote | None:
        url = PREV_CLOSE_URL.format(ticker=ticker.upper())
        data = await get_json(self.provider.value, url, params={"apiKey": self.api_key})
        results = (data or {}).get("results") or []
        if not results:
            return None
        bar = results[0]
        price = float(bar["c"])
        return NormalizedQuote(
            ticker=ticker.upper(),
            price=price,
            open=bar.get("o"),
            high=bar.get("h"),
            low=bar.get("l"),
            previous_close=bar.get("o"),
            change=None,
            change_percent=None,
            volume=int(bar["v"]) if bar.get("v") else None,
            provider=self.provider,
            fetched_at=datetime.now(timezone.utc),
        )

    async def get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        end = datetime.now(timezone.utc).date()
        start = end - timedelta(days=int(outputsize * 1.6) + 10)
        url = AGGS_URL.format(ticker=ticker.upper(), start=start.isoformat(), end=end.isoformat())
        data = await get_json(
            self.provider.value, url, params={"adjusted": "true", "sort": "asc", "limit": 5000, "apiKey": self.api_key}
        )
        results = (data or {}).get("results") or []
        if not results:
            return None
        bars = [
            OHLCVBar(
                trade_date=datetime.fromtimestamp(r["t"] / 1000, tz=timezone.utc).date(),
                open=r["o"],
                high=r["h"],
                low=r["l"],
                close=r["c"],
                volume=int(r["v"]),
            )
            for r in results
        ][-outputsize:]
        return OHLCVSeries(ticker=ticker.upper(), provider=self.provider, bars=bars)

    async def get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        url = DETAILS_URL.format(ticker=ticker.upper())
        data = await get_json(self.provider.value, url, params={"apiKey": self.api_key})
        result = (data or {}).get("results")
        if not result:
            return None
        return CompanyFundamentals(
            ticker=ticker.upper(),
            company_name=result.get("name"),
            sector=result.get("sic_description"),
            industry=result.get("sic_description"),
            market_cap=result.get("market_cap"),
            pe_ratio=None,
            eps=None,
            dividend_yield=None,
            fifty_two_week_high=None,
            fifty_two_week_low=None,
            beta=None,
            description=result.get("description"),
            provider=self.provider,
        )
